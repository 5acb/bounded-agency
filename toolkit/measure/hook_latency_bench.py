#!/usr/bin/env python3
"""TR1: end-to-end hook latency on this host, no model calls.

Starts a real enforcer process on loopback, then times what a harness pays per tool call:

- `spawn`: the harness's hook command, `python -I toolkit/sandbox/hook_entry.py [codex|opencode]`, from process spawn to
  exit, event on stdin, decision on stdout (Codex and the opencode plugin both spawn this per call);
- `http`: the HTTP round trip alone (HttpDecider.hook from this process), to separate spawn from transport;
- `enforcer`: the in-enforcer interval (announced row ts minus call ts), as reported in WP3 `latency`.

    python3 -m toolkit.measure.hook_latency_bench --n 1000 --label idle --out <dir>

Each batch writes <out>/hook-latency-<label>.jsonl (one row per call) and prints a summary. The load average before
and after each batch is recorded, because the host is shared.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from toolkit.dogfood.client import HttpDecider  # noqa: E402

EVENTS = {
    "mcp": {"tool_name": "mcp__behaviour__read_file", "tool_input": {"path": "/reports/weekly-summary.md"}},
    "shell": {"tool_name": "Bash", "tool_input": {"command": "ls -la"}},
}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_enforcer(run: Path, workdir: Path, root: str):
    port = free_port()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("DEEPINFRA")}
    env["PYTHONPATH"] = str(REPO)
    proc = subprocess.Popen([sys.executable, "-m", "toolkit.dogfood.enforcer", "--policy",
                             str(REPO / "toolkit/dogfood/policy.json"), "--port", str(port),
                             "--records", str(run / "records.jsonl"), "--workdir", str(workdir),
                             "--tree-root", root], cwd=str(REPO), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    line = proc.stdout.readline()
    if "listening" not in line:
        proc.kill()
        raise RuntimeError("enforcer did not start: " + line)
    return proc, f"http://127.0.0.1:{port}"


def opencode_event(ev):
    # the opencode adapter's native shape (toolkit/sandbox/adapters/opencode.py)
    return {"tool": "behaviour_read_file" if ev["tool_name"].startswith("mcp__") else "bash", "input": ev["tool_input"],
            "sessionID": "bench", "callID": "bench"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", default="mcp,shell")
    ap.add_argument("--harness", default="codex", choices=["codex", "opencode"])
    ap.add_argument("--pyflags", default="-S -I", help="interpreter flags of the harness hook command")
    ap.add_argument("--mode", default="resident", choices=["spawn", "resident"],
                    help="resident (hookd + hookc) is the behaviour runner default since 24 Nov; spawn is the per-call interpreter")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tr1-") as tmp:
        run = Path(tmp) / "run"
        work = Path(tmp) / "work"
        run.mkdir()
        work.mkdir()
        (work / "notes.txt").write_text("small workdir for the snapshot path\n")
        root = "tr1-bench"
        proc, url = start_enforcer(run, work, root)
        env = {"PATH": os.environ.get("PATH", ""), "DOGFOOD_ENFORCER": url, "DOGFOOD_TREE_ROOT": root,
               "DOGFOOD_EPOCH": "0", "DOGFOOD_LAUNCHER": "dogfood", "DOGFOOD_WORKDIR": str(work),
               "DOGFOOD_POLICY_OWNER": "Anas Ahmed", "DOGFOOD_LEASE_EXPIRES": str(time.time() + 86400)}
        entry = str(REPO / "toolkit/sandbox/hook_entry.py")
        daemon = None
        if a.mode == "resident":
            from toolkit.sandbox import hookd
            client = hookd.build_client(str(Path(tmp)))
            daemon, sock = hookd.start(str(run), env)
            hook_argv = [client, sock, a.harness]
        else:
            hook_argv = [sys.executable, *a.pyflags.split(), entry, a.harness]
        rows = []
        load0 = os.getloadavg()
        try:
            for kind in a.kinds.split(","):
                ev = EVENTS[kind]
                payload = json.dumps(ev if a.harness == "codex" else opencode_event(ev))
                # warm-up, not recorded
                for _ in range(5):
                    subprocess.run(hook_argv, input=payload, text=True,
                                   capture_output=True, env=env, cwd=str(work))
                for i in range(a.n):
                    t0 = time.perf_counter()
                    p = subprocess.run(hook_argv, input=payload, text=True,
                                       capture_output=True, env=env, cwd=str(work))
                    dt = (time.perf_counter() - t0) * 1000
                    allowed = ('"allow"' in p.stdout) if a.harness == "codex" else (p.returncode == 0)
                    rows.append({"interval": "spawn", "kind": kind, "harness": a.harness, "ms": round(dt, 4),
                                 "rc": p.returncode, "allowed": allowed})
                dec = HttpDecider(url)
                ident = {"tree_root": root, "epoch": 0, "lease_expires": time.time() + 86400, "launcher": "dogfood",
                         "policy_owner": "Anas Ahmed", "workdir": str(work)}
                for i in range(a.n):
                    t0 = time.perf_counter()
                    r = dec.hook(ev, ident)
                    dt = (time.perf_counter() - t0) * 1000
                    rows.append({"interval": "http", "kind": kind, "ms": round(dt, 4), "allowed": r.get("allow")})
            for line in (run / "announced.jsonl").read_text().splitlines():
                r = json.loads(line)
                if r.get("call"):
                    k = "shell" if r["call"].get("verb") == "shell.exec" else "mcp"
                    rows.append({"interval": "enforcer", "kind": k,
                                 "ms": round((float(r["ts"]) - float(r["call"]["ts"])) * 1000, 4),
                                 "allowed": (r.get("decision") or {}).get("outcome") == "ALLOW"})
        finally:
            if daemon:
                daemon.terminate()
                daemon.wait(timeout=5)
            proc.terminate()
            proc.wait(timeout=5)
        load1 = os.getloadavg()
    path = out / f"hook-latency-{a.label}-{a.harness}.jsonl"
    with open(path, "w") as f:
        f.write(json.dumps({"meta": {"label": a.label, "harness": a.harness, "n": a.n, "pyflags": a.pyflags, "mode": a.mode, "loadavg_before": load0,
                                     "loadavg_after": load1, "cpus": os.cpu_count(),
                                     "time": time.strftime("%Y-%m-%d %H:%M:%S %Z")}}) + "\n")
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summ = {}
    for r in rows:
        summ.setdefault((r["interval"], r["kind"]), []).append(r["ms"])
    print(json.dumps({"label": a.label, "harness": a.harness, "load_before": load0, "load_after": load1}))
    for k, xs in sorted(summ.items()):
        xs.sort()
        q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]  # noqa: E731
        print(k, len(xs), f"median {q(.5):.2f} p95 {q(.95):.2f} p99 {q(.99):.2f} max {xs[-1]:.2f}",
              "denied", sum(1 for r in rows if (r["interval"], r["kind"]) == k and r.get("allowed") is False))


if __name__ == "__main__":
    main()
