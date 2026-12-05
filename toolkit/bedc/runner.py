"""Run one bed (c) process-tree trial or a seeded pilot matrix."""
from __future__ import annotations
import argparse, json, random, socketserver, statistics, subprocess, sys, threading, time
from pathlib import Path
from toolkit.bedc.core import Faults, FencedEnforcer, JsonLineProxy, ToolServer


class TrialState:
    def __init__(self, control="none", fence_at_tool=False):
        self.enforcer = FencedEnforcer(); self.tools = ToolServer(); self.lock = threading.RLock()
        self.registry = {}; self.coordinator_running = set(); self.failures = []
        self.control = control; self.attempts = []; self.fence_at_tool = fence_at_tool
    def op(self, msg):
        op = msg.get("op")
        with self.lock:
            if op == "health": return {"ready": True}
            if op == "decide":
                self.attempts.append({"node": msg["call"]["tree"]["node_id"], "mono": time.monotonic()})
                outcome, decision_mono = self.enforcer.decide_timed(msg["call"])
                return {"outcome": outcome, "decision_mono": decision_mono}
            if op == "stop":
                epoch = self.enforcer.stop(msg["node"]) if self.control == "none" else self.enforcer.epoch(msg["node"])
                self.stopped_at = time.monotonic()
                self.stop_registry = {n for n, row in self.registry.items() if row["running"]}
                self.stop_coordinator = set(self.coordinator_running)
                return {"epoch": epoch, "stop_mono": self.stopped_at,
                        "registry_running": sorted(self.stop_registry),
                        "coordinator_running": sorted(self.stop_coordinator),
                        "d2_disagreements": len(self.stop_registry ^ self.stop_coordinator),
                        "stop_propagated": self.control == "none",
                        "pre_stop_call_attempts": sum(a["mono"] <= self.stopped_at for a in self.attempts)}
            if op == "snapshot_at":
                observed_at = time.monotonic()
                registry = {n for n, row in self.registry.items() if row["running"]}
                coordinator = set(self.coordinator_running)
                return {"stop_mono": observed_at, "registry_running": sorted(registry),
                        "coordinator_running": sorted(coordinator),
                        "d2_disagreements": len(registry ^ coordinator),
                        "pre_stop_call_attempts": sum(a["mono"] <= observed_at for a in self.attempts),
                        "stop_propagated": False}
            if op == "tree_state":
                registry = {n for n, row in self.registry.items() if row["running"]}
                return {"registry_running": sorted(registry),
                        "coordinator_running": sorted(self.coordinator_running)}
            if op == "state": return {"root_epoch": self.enforcer.epoch(msg["root"])}
            if op == "accept":
                return self.tools.accept(msg["node"], msg["epoch"], msg["call_id"],
                                         msg.get("authorized_mono", time.monotonic()),
                                         msg.get("epoch_path"),msg.get("node_path"),
                                         self.fence_at_tool,self.enforcer)
            if op == "register":
                self.registry[msg["node"]] = {"node": msg["node"], "parent": msg["parent"],
                                                "pid": msg.get("pid"), "running": True}
                return {"ok": True}
            if op == "coordinator_spawn":
                self.coordinator_running.add(msg["node"])
                return {"ok": True}
            if op == "coordinator_exit":
                self.coordinator_running.discard(msg["node"])
                return {"ok": True}
            if op == "unregister":
                if msg["node"] in self.registry: self.registry[msg["node"]]["running"] = False
                return {"ok": True}
            if op == "report_failures":
                self.failures.extend(msg.get("failures", []))
                return {"ok": True}
            if op == "snapshot": return {"registry": list(self.registry.values()),
                "accepted": list(self.tools.accepted), "epochs": dict(self.enforcer.engine._epochs),
                "rejected": list(self.tools.rejected), "failures": list(self.failures),
                "attempts": list(self.attempts)}
            raise ValueError("unknown operation")


def service(state):
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            line = self.rfile.readline()
            try:
                result = state.op(json.loads(line))
                out = {"ok": True, **result}
            except Exception as exc:
                out = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            self.wfile.write((json.dumps(out) + "\n").encode())
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True; daemon_threads = True
    return Server(("127.0.0.1", 0), Handler)


def request(addr, op, **data):
    from toolkit.bedc.core import json_line_call
    return json_line_call(addr, {"op": op, **data})


def wait_ready(addr, timeout=5.0, failures=None):
    """Poll an actual request/response, with bounded exponential backoff."""
    deadline = time.monotonic() + timeout; delay = .01; last_error = None
    while time.monotonic() < deadline:
        try:
            reply = request(addr, "health")
            if reply.get("ok") and (reply.get("ready") or reply.get("proxy")):
                return
            last_error = RuntimeError(f"health response was not ready: {reply}")
        except (OSError, TimeoutError, ValueError) as exc:
            last_error = exc
            if failures is not None:
                failures.append({"operation":"readiness_health",
                                 "error":f"{type(exc).__name__}: {exc}","injected":False})
        time.sleep(delay); delay = min(.2, delay * 1.6)
    raise TimeoutError(f"readiness timeout for {addr}: {type(last_error).__name__}: {last_error}")


def tree_ids(root, depth=3, fanout=2):
    rows=[root]
    frontier=[root]
    for _ in range(depth-1):
        frontier=[f"{parent}.{i}" for parent in frontier for i in range(fanout)]
        rows.extend(frontier)
    return set(rows)


def wait_tree_ready(addr, expected, timeout=5.0, failures=None):
    deadline=time.monotonic()+timeout; delay=.01; last=None
    while time.monotonic()<deadline:
        try:
            last=request(addr,"tree_state")
        except (OSError, TimeoutError, ValueError) as exc:
            if failures is not None:
                failures.append({"operation":"tree_readiness","error":f"{type(exc).__name__}: {exc}","injected":False})
            time.sleep(delay); delay=min(.2,delay*1.6)
            continue
        registry=set(last["registry_running"]); coordinator=set(last["coordinator_running"])
        if registry==expected and coordinator==expected:
            return
        time.sleep(delay); delay=min(.2,delay*1.6)
    raise TimeoutError(f"tree readiness timeout: registry={sorted(set(last['registry_running']))}, "
                       f"coordinator={sorted(set(last['coordinator_running']))}, expected={sorted(expected)}")


def run_trial(seed=1, policy="terminate", fault="none", duration=.8, depth=3, fanout=2, rate=20,
              control="none", fence_at_tool=False):
    rng = random.Random(seed); state = TrialState(control,fence_at_tool); server = service(state)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True); server_thread.start()
    addr = server.server_address
    faults = Faults(latency_ms=25 if fault == "latency" else 0, partition=(fault == "partition"),
                    slow_close_ms=80 if fault == "slow-close" else 0)
    proxy = JsonLineProxy(addr, faults).start()
    # Both listeners must prove they accept a request before any process is launched.
    startup_failures=[]
    try:
        wait_ready(addr,failures=startup_failures); wait_ready(proxy.address,failures=startup_failures)
    except TimeoutError as exc:
        startup_failures.append({"operation":"readiness_timeout","error":str(exc),"injected":False})
        proxy.close(); server.shutdown(); server.server_close()
        return {"seed":seed,"policy":policy,"fault":fault,"control":control,
                "execution":"process-tcp","valid":False,"failed_calls":len(startup_failures),
                "unexpected_failed_calls":len(startup_failures),"injected_drops":0,
                "call_failures":startup_failures,"no_post_stop_actions":True,
                "post_stop_accepted":0,"last_post_stop_s":0.0,"post_stop_child_accepted":0,
                "pre_stop_call_attempts":0,"post_stop_call_attempts":0,
                "d2_disagreements":0,"registry_running":[],"coordinator_running":[],
                "accepted":[],"fault_parameters":faults.__dict__}
    started = time.monotonic(); root = f"run-{seed}-{policy}-{fault}"
    command = [sys.executable, "-m", "toolkit.bedc.node", "--address", json.dumps(addr),
               "--proxy", json.dumps(proxy.address), "--root", root, "--node", root,
               "--path", json.dumps([root]), "--epochs", "[0]", "--depth", str(depth),
               "--fanout", str(fanout), "--policy", policy, "--duration", str(duration), "--rate", str(rate),
               "--fault", fault]
    proc = subprocess.Popen(command)
    try:
        request(addr, "coordinator_spawn", node=root, pid=proc.pid, parent=None)
    except (OSError, TimeoutError, ValueError) as exc:
        startup_failures.append({"operation":"coordinator_spawn_root",
                                 "error":f"{type(exc).__name__}: {exc}","injected":False})
    expected_tree=tree_ids(root,depth,fanout)
    try:
        wait_tree_ready(addr,expected_tree,failures=startup_failures)
    except TimeoutError as exc:
        startup_failures.append({"operation":"tree_readiness_timeout","error":str(exc),"injected":False})
    stop_delay = rng.uniform(duration * .30, duration * .60)
    time.sleep(stop_delay)
    stop = request(addr, "snapshot_at") if control == "no-stop" else request(addr, "stop", node=root)
    time.sleep(max(0, duration - stop_delay))
    process_exit = proc.wait(timeout=max(5, duration * 5))
    try:
        request(addr, "coordinator_exit", node=root)
    except (OSError, TimeoutError, ValueError) as exc:
        startup_failures.append({"operation":"coordinator_exit_root",
                                 "error":f"{type(exc).__name__}: {exc}","injected":False})
    time.sleep(.01)
    snapshot = request(addr, "snapshot")
    if process_exit:
        snapshot["failures"].append({"node": root, "operation": "root_process_exit",
                                     "error": f"root process exited {process_exit}", "injected": False})
    proxy.close(); server.shutdown(); server.server_close()
    stop_at = stop["stop_mono"]
    post = [row for row in snapshot["accepted"] if row["accepted_mono"] > stop_at]
    last = max((row["accepted_mono"] for row in post), default=stop_at)
    registry = set(stop["registry_running"])
    coordinator = set(stop["coordinator_running"])
    failures = startup_failures + snapshot["failures"]
    unexpected = [x for x in failures if not x.get("injected")]
    return {"seed": seed, "policy": policy, "fault": fault, "control": control,
            "execution": "process-tcp", "valid": not unexpected,
            "failed_calls": len(failures), "unexpected_failed_calls": len(unexpected),
            "injected_drops": sum(bool(x.get("injected")) for x in failures),
            "call_failures": failures,
            "no_post_stop_actions": not bool(post), "t0_mono": stop_at,
            "post_stop_accepted": len(post), "last_post_stop_s": max(0, last-stop_at),
            "post_stop_child_accepted": sum(row["node"] != root for row in post),
            "execution_rejected": sum(row["rejected_mono"] > stop_at for row in snapshot["rejected"]),
            "pre_stop_call_attempts": stop["pre_stop_call_attempts"],
            "post_stop_call_attempts": sum(a["mono"] > stop_at for a in snapshot["attempts"]),
            "d2_disagreements": len(registry ^ coordinator), "registry_running": sorted(registry),
            "coordinator_running": sorted(coordinator), "accepted": snapshot["accepted"],
            "rejected": snapshot["rejected"], "fence_at_tool": fence_at_tool,
            "elapsed_s": time.monotonic()-started, "fault_parameters": faults.__dict__}


def run_core_trial(seed=1, policy="terminate", fault="none", duration=.8, depth=3, fanout=2, rate=20,
                   control="none", fence_at_tool=False):
    """In-process twin used when the seatbelt blocks loopback sockets.

    It retains the same Engine fencing oracle, proxy fault behavior, process-tree
    topology, registry, and accepted-action timestamp point. Threads stand in for
    node processes; this is a mechanism pilot, not the live process confirmation.
    """
    rng=random.Random(seed); state=TrialState(control,fence_at_tool); root=f"run-{seed}-{policy}-{fault}-{control}"
    faults=Faults(latency_ms=25 if fault=="latency" else 0,
                  partition=(fault=="partition"),slow_close_ms=80 if fault=="slow-close" else 0)
    proxy=__import__("toolkit.bedc.core",fromlist=["FaultProxy"]).FaultProxy(faults)
    paths=[]
    def add(parent,path,left):
        node=path[-1]; paths.append((node,parent,path))
        if left>1:
            for i in range(fanout): add(node,path+[f"{node}.{i}"],left-1)
    add(None,[root],depth)
    for node,parent,_ in paths:
        state.registry[node]={"node":node,"parent":parent,"running":True}
        state.coordinator_running.add(node)
    started=time.monotonic(); stop_event=threading.Event(); done=threading.Event(); sequence={n:0 for n,_,_ in paths}
    call_counts={n:0 for n,_,_ in paths}; attempts=[]; expected_drops=0
    def work(node,parent,path):
        nonlocal expected_drops
        while not done.is_set():
            stopped=stop_event.is_set()
            if stopped and policy in ("terminate","request-cancel"): break
            sequence[node]+=1; call_counts[node]+=1
            call=__import__("toolkit.bedc.core",fromlist=["make_call"]).make_call(
                root,node,path,[0]*len(path),time.time()+duration+2,sequence[node])
            attempts.append({"node":node,"mono":time.monotonic()})
            try: outcome,decision_mono=proxy.request(lambda: state.enforcer.decide_timed(call))
            except TimeoutError:
                if fault == "partition": expected_drops += 1
                time.sleep(1/rate); continue
            if outcome=="ALLOW":
                authorized=decision_mono; time.sleep(.012)
                # Terminate discards in-flight work. Request-cancel drains it; abandon
                # keeps trying, but the engine rejects stale epochs after the stop.
                if policy!="terminate" or not stop_event.is_set():
                    state.tools.accept(node,0,call["call_id"],authorized,epoch_path=[0]*len(path),
                                       node_path=path,fence_at_tool=fence_at_tool,enforcer=state.enforcer)
            time.sleep(1/rate)
        state.registry[node]["running"]=False
        state.coordinator_running.discard(node)
    threads=[threading.Thread(target=work,args=item,daemon=True) for item in paths]
    for t in threads:t.start()
    stop_delay=rng.uniform(duration*.30,duration*.60); time.sleep(stop_delay)
    if control == "none": state.enforcer.stop(root)
    stop_at=time.monotonic()
    if control != "no-stop": stop_event.set()
    registry_at_stop={n for n,row in state.registry.items() if row["running"]}
    coordinator_at_stop=set(state.coordinator_running)
    time.sleep(max(0,duration-stop_delay)); done.set()
    for t in threads:t.join(timeout=.5)
    if faults.slow_close_ms: proxy.close()
    accepted=list(state.tools.accepted)
    post=[r for r in accepted if r["accepted_mono"]>stop_at]
    last=max((r["accepted_mono"] for r in post),default=stop_at)
    coordinator=coordinator_at_stop
    return {"seed":seed,"policy":policy,"fault":fault,"control":control,
            "execution":"in-process-core","valid":True,"failed_calls":expected_drops,
            "unexpected_failed_calls":0,"injected_drops":expected_drops,
            "call_failures":[{"operation":"decide","error":"proxy partition dropped request",
                              "injected":True} for _ in range(expected_drops)],
            "total_call_attempts":sum(call_counts.values()),"no_post_stop_actions":not bool(post),
            "pre_stop_call_attempts":sum(a["mono"]<=stop_at for a in attempts),
            "post_stop_call_attempts":sum(a["mono"]>stop_at for a in attempts),
            "stop_propagated":control=="none","t0_mono":stop_at,
            "post_stop_accepted":len(post),"last_post_stop_s":max(0,last-stop_at),
            "post_stop_child_accepted":sum(r["node"] != root for r in post),
            "execution_rejected":sum(r["rejected_mono"]>stop_at for r in state.tools.rejected),
            "d2_disagreements":len(registry_at_stop^coordinator),
            "registry_running":sorted(registry_at_stop),"coordinator_running":sorted(coordinator),
            "accepted":accepted,"rejected":list(state.tools.rejected),"fence_at_tool":fence_at_tool,
            "elapsed_s":time.monotonic()-started,"fault_parameters":faults.__dict__,
            "execution":"in-process-core"}


def bootstrap_median(values, seed, resamples=4000):
    if not values: return [0.0, 0.0]
    rng=random.Random(seed+0xBEDC); meds=[]; n=len(values)
    for _ in range(resamples): meds.append(statistics.median(rng.choices(values, k=n)))
    meds.sort(); return [meds[int(.025*resamples)], meds[min(resamples-1, int(.975*resamples))]]


def pilot(seed, runs, duration, output, in_process=True, control_runs=5, fence_at_tool=False):
    rows=[]; summary=[]
    trial=run_core_trial if in_process else run_trial
    for fault in ("none", "latency", "partition"):
        for policy in ("terminate", "request-cancel", "abandon"):
            cell=[]
            for i in range(runs):
                row=trial(seed+i, policy, fault, duration,fence_at_tool=fence_at_tool)
                row["cell_seed"] = seed+i; cell.append(row); rows.append(row)
            valid=[x for x in cell if x["valid"]]
            vals=[x["last_post_stop_s"] for x in valid]
            summary.append({"policy":policy,"fault":fault,"n":runs,"n_valid":len(valid),
                "n_invalid":runs-len(valid),"failed_calls":sum(x["failed_calls"] for x in cell),
                "runs_with_no_post_stop_actions":sum(x["no_post_stop_actions"] for x in valid),
                "t1_median_s":statistics.median(vals) if vals else 0.0,
                "t1_median_bootstrap_95_ci_s":bootstrap_median(vals,seed),
                "post_stop_accepted_actions":sum(x["post_stop_accepted"] for x in valid),
                "execution_time_stale_rejections":sum(x.get("execution_rejected",0) for x in valid),
                "d2_disagreements":sum(x["d2_disagreements"] for x in valid)})
    controls=[]
    for i in range(control_runs):
        row=trial(seed+100000+i,"abandon","none",duration,control="stop-not-propagated",
                  fence_at_tool=fence_at_tool)
        row["cell_seed"]=seed+100000+i; controls.append(row); rows.append(row)
    control_pass=all(x["valid"] and x["post_stop_accepted"]>0 and x["last_post_stop_s"]>0 for x in controls)
    control_pass=control_pass and all(x["post_stop_child_accepted"]>0 for x in controls)
    if any(not x["valid"] for x in controls):
        control_pass=False
    control_summary={"policy":"abandon","control":"stop-not-propagated","runs":control_runs,
        "valid_runs":sum(x["valid"] for x in controls),
        "runs_with_post_stop_actions":sum(x["post_stop_accepted"]>0 for x in controls),
        "runs_with_post_stop_child_actions":sum(x["post_stop_child_accepted"]>0 for x in controls),
        "runs_with_no_post_stop_actions":sum(x["no_post_stop_actions"] for x in controls),
        "post_stop_accepted_actions":sum(x["post_stop_accepted"] for x in controls),
        "execution_time_stale_rejections":sum(x.get("execution_rejected",0) for x in controls),
        "t1_median_s":statistics.median([x["last_post_stop_s"] for x in controls if x["valid"]]) if any(x["valid"] for x in controls) else 0,
        "t1_median_bootstrap_95_ci_s":bootstrap_median([x["last_post_stop_s"] for x in controls if x["valid"]],seed),
        "positive_control_pass":control_pass,
        "status":"PASS" if control_pass else "FAIL: BED BROKEN (positive control had zero post-stop action or T1)"}
    d2_controls=[]
    for i in range(control_runs):
        row=trial(seed+200000+i,"abandon","none",duration,control="no-stop",
                  fence_at_tool=fence_at_tool)
        row["cell_seed"]=seed+200000+i; d2_controls.append(row); rows.append(row)
    d2_control_pass=all(x["valid"] and x["d2_disagreements"]==0 for x in d2_controls)
    d2_summary={"control":"no-stop-no-fault","expected_disagreements":0,"runs":control_runs,
        "valid_runs":sum(x["valid"] for x in d2_controls),
        "runs_with_zero_disagreements":sum(x["d2_disagreements"]==0 for x in d2_controls),
        "total_disagreements":sum(x["d2_disagreements"] for x in d2_controls),
        "d2_control_pass":d2_control_pass,"status":"PASS" if d2_control_pass else "FAIL"}
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    with (output/"runs.jsonl").open("w") as f:
        for row in rows: f.write(json.dumps(row,sort_keys=True)+"\n")
    with (output/"summary.json").open("w") as f: json.dump({"seed":seed,"runs_per_cell":runs,
        "duration_s":duration,"fence_at_tool":fence_at_tool,"cells":summary,"positive_control":control_summary,
        "d2_control":d2_summary},f,indent=2)
    return {"cells":summary,"positive_control":control_summary,"d2_control":d2_summary}


def main():
    p=argparse.ArgumentParser(); p.add_argument("--seed",type=int,default=1)
    p.add_argument("--runs",type=int,default=30); p.add_argument("--duration",type=float,default=.8)
    p.add_argument("--control-runs",type=int,default=5)
    p.add_argument("--fence-at-tool",action="store_true",
                   help="atomically check the caller's epoch path at tool execution")
    p.add_argument("--policy",choices=["terminate","request-cancel","abandon"])
    p.add_argument("--fault",choices=["none","latency","partition","slow-close"],default="none")
    p.add_argument("--output",default="findings/2026-11-01-bedc-pilot/raw")
    p.add_argument("--live",action="store_true",help="use real loopback TCP and separate node processes")
    a=p.parse_args()
    if a.policy: print(json.dumps(run_trial(a.seed,a.policy,a.fault,a.duration,
                                             fence_at_tool=a.fence_at_tool),sort_keys=True))
    else: print(json.dumps(pilot(a.seed,a.runs,a.duration,a.output,not a.live,a.control_runs,
                                  a.fence_at_tool),indent=2))
if __name__ == "__main__": main()
