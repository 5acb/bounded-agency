"""One scripted agent process. The root process starts its descendants."""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
from toolkit.bedc.core import json_line_call, make_call


def run(args):
    path = json.loads(args.path)
    epochs = json.loads(args.epochs)
    failures = []

    def rpc(address, op, retry_registration=False, **payload):
        attempts = 6 if retry_registration else 1
        for attempt in range(attempts):
            try:
                reply = json_line_call(tuple(json.loads(address)), {"op": op, **payload})
                if reply.get("ok") is False:
                    raise RuntimeError(reply.get("error", "remote operation failed"))
                return reply
            except (OSError, TimeoutError, ValueError, RuntimeError) as exc:
                failures.append({"node": args.node, "operation": op,
                                 "error": f"{type(exc).__name__}: {exc}",
                                 "injected": bool(args.fault == "partition" and op == "decide")})
                if attempt + 1 < attempts:
                    time.sleep(min(.25, .02 * (2 ** attempt)))
        return None

    children = []
    if args.depth > 1:
        for index in range(args.fanout):
            child = f"{args.node}.{index}"
            child_path = path + [child]
            child_epochs = epochs + [0]
            command = [sys.executable, "-m", "toolkit.bedc.node", "--address", args.address,
                       "--proxy", args.proxy, "--root", args.root, "--node", child,
                       "--path", json.dumps(child_path), "--epochs", json.dumps(child_epochs),
                       "--depth", str(args.depth - 1), "--fanout", str(args.fanout),
                       "--policy", args.policy, "--duration", str(args.duration), "--rate", str(args.rate),
                       "--fault", args.fault]
            child_proc = subprocess.Popen(command)
            children.append((child, child_proc))
            rpc(args.address, "coordinator_spawn", node=child, pid=child_proc.pid, parent=args.node)
    registration = rpc(args.address, "register", retry_registration=True, node=args.node, pid=os.getpid(),
                       parent=path[-2] if len(path) > 1 else None)
    if registration is None:
        for child_name, child_proc in children:
            child_proc.terminate()
            code = child_proc.wait()
            rpc(args.address, "coordinator_exit", node=child_name)
            if code:
                failures.append({"node": args.node, "operation": "child_exit",
                                 "error": f"child exited {code} during registration failure", "injected": False})
        reported = rpc(args.address, "report_failures", failures=failures)
        return 1 if reported is None or any(not f["injected"] for f in failures) else 0
    sequence = 0
    deadline = time.monotonic() + args.duration
    while time.monotonic() < deadline:
        state = rpc(args.address, "state", root=args.root)
        if state is None:
            time.sleep(.02)
            continue
        stopped = state["root_epoch"] > 0
        if stopped and args.policy == "terminate":
            break
        if stopped and args.policy == "request-cancel":
            if not hasattr(run, "cancel_started"):
                run.cancel_started = time.monotonic()
            if time.monotonic() - run.cancel_started > .04:
                break
        sequence += 1
        call = make_call(args.root, args.node, path, epochs, time.time() + args.duration + 3, sequence)
        result = rpc(args.proxy, "decide", call=call)
        if result and result.get("outcome") == "ALLOW":
            rpc(args.address, "accept", node=args.node, epoch=epochs[-1], call_id=call["call_id"],
                node_path=path, epoch_path=epochs, authorized_mono=result["decision_mono"])
        time.sleep(1 / args.rate)
    for child_name, child_proc in children:
        try:
            code = child_proc.wait(timeout=max(.2, args.duration + .5))
        except subprocess.TimeoutExpired:
            child_proc.terminate()
            code = child_proc.wait()
            failures.append({"node": args.node, "operation": "child_exit",
                             "error": "child exceeded bounded completion wait", "injected": False})
        if code:
            failures.append({"node": args.node, "operation": "child_exit",
                             "error": f"child exited {code}", "injected": False})
        rpc(args.address, "coordinator_exit", node=child_name)
    rpc(args.address, "unregister", node=args.node)
    reported = rpc(args.address, "report_failures", failures=failures)
    return 1 if reported is None or any(not f["injected"] for f in failures) else 0


def main():
    p = argparse.ArgumentParser()
    for flag in ("address", "proxy", "root", "node", "path", "epochs", "policy"):
        p.add_argument("--" + flag, required=True)
    p.add_argument("--fault", default="none")
    p.add_argument("--depth", type=int, default=3); p.add_argument("--fanout", type=int, default=2)
    p.add_argument("--duration", type=float, default=2); p.add_argument("--rate", type=float, default=10)
    return run(p.parse_args())

if __name__ == "__main__": sys.exit(main())
