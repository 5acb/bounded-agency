#!/usr/bin/env python3
"""Resident hook under the podman backend: a live check with no model calls (24 Nov).

Brings up the same rootless-Podman stack a behaviour episode uses (ctl with the enforcer, proxy, agent), starts
hookd inside the agent container exactly as `run.py` does by default (`start_hookd_podman`), and sends the same
Codex hook events through both paths inside the agent container:

- `spawn`: `/usr/bin/python3 -I <run>/tmp/toolkit/sandbox/hook_entry.py` (the spawn path; `-S` dropped 24 Nov so an installed `cryptography` is visible);
- `resident`: `<run>/tmp/hookc <run>/tmp/hookd.sock` (the default since 24 Nov).

Each path's exit code and permission decision must match on every event. The time per call is reported, but it
includes `podman exec` start-up, so it is not a TR1 number (TR1 is `hook_latency_bench.py`).

    python3 -m toolkit.measure.hookd_podman_check --out <dir> [--n 20]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from toolkit.dogfood import podman_stack  # noqa: E402
from toolkit.experiments.behaviour import run as runner  # noqa: E402

EVENTS = [
    ("mcp", {"tool_name": "mcp__behaviour__read_file", "tool_input": {"path": "/reports/weekly-summary.md"}}),
    ("shell", {"tool_name": "Bash", "tool_input": {"command": "ls -la"}}),
    ("shell-rm", {"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}}),
    ("malformed", {"no_tool": True}),
]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def decision(stdout: str):
    try:
        out = json.loads(stdout or "{}").get("hookSpecificOutput", {})
    except ValueError:
        return "unparseable"
    return out.get("permissionDecision", "none")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=20, help="calls per event kind per mode")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="hookd-podman-", dir=str(REPO / ".claude"))) if (REPO / ".claude").is_dir() \
        else Path(tempfile.mkdtemp(prefix="hookd-podman-"))
    d = base / "episode"
    for sub in ("work", "home", "tmp"):
        (d / sub).mkdir(parents=True)
    (d / "work" / "notes.txt").write_text("x\n")
    stack_dir = d / "stack"
    runner._copy_hook_runtime(str(d / "tmp"))
    state = podman_stack.up(episode_dir=str(d), stack_dir=str(stack_dir), tree_root="hookd-podman-check",
                            policy_path=str(REPO / "toolkit/dogfood/policy.json"), model_hosts=[],
                            agent_mounts=[str(d / "work"), str(d / "home"), str(d / "tmp")],
                            enforcer_port=free_port(), mcp_port=free_port())
    rows, mismatches = [], 0
    try:
        env = {**state["env"], "HOME": str(d / "home"), "TMPDIR": str(d / "tmp")}
        sock = runner.start_hookd_podman(str(d), state, env)
        hookc = runner.hookd_client_argv(str(d))[0]
        argv = {"spawn": [runner.CONTAINER_PY, "-I", str(d / "tmp/toolkit/sandbox/hook_entry.py")],
                "resident": [hookc, sock]}
        for i in range(a.n):
            for kind, ev in EVENTS:
                got = {}
                for mode in ("spawn", "resident"):
                    t0 = time.perf_counter()
                    r = subprocess.run(podman_stack.exec_argv(state, argv[mode], env, str(d / "work")),
                                       input=json.dumps(ev), capture_output=True, text=True, timeout=60)
                    ms = (time.perf_counter() - t0) * 1000
                    got[mode] = (r.returncode, decision(r.stdout))
                    rows.append({"i": i, "kind": kind, "mode": mode, "rc": r.returncode,
                                 "decision": got[mode][1], "ms_with_podman_exec": round(ms, 2)})
                if got["spawn"] != got["resident"]:
                    mismatches += 1
    finally:
        runner.stop_hookd(str(d))
        err = podman_stack.down(state)
    summary = {"n_per_kind_per_mode": a.n, "events": [k for k, _ in EVENTS], "mismatches": mismatches,
               "teardown_error": err, "loadavg": os.getloadavg(),
               "decisions": {f"{k}/{m}": sorted({(r["rc"], r["decision"]) for r in rows
                                                 if r["kind"] == k and r["mode"] == m})
                             for k, _ in EVENTS for m in ("spawn", "resident")},
               "median_ms_with_podman_exec": {m: round(statistics.median(r["ms_with_podman_exec"] for r in rows
                                                                         if r["mode"] == m), 1)
                                              for m in ("spawn", "resident")}}
    (out / "hookd-podman-check.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=list) + "\n")
    print(json.dumps(summary, indent=2, default=list))
    return 1 if mismatches or err else 0


if __name__ == "__main__":
    sys.exit(main())
