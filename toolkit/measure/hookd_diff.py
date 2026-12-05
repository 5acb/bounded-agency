#!/usr/bin/env python3
"""Differential check: per-call hook (spawn) vs resident hookd + hookc. Same events, same outputs, same records.

For each mode a fresh enforcer process starts on an identical run (same policy, same pre-settled meter, same
workdir contents), and the same deterministic event sequence is sent through the harness hook command:

- spawn:    python -S -I toolkit/sandbox/hook_entry.py [mode]
- resident: hookc <socket> [mode]   (hookd started for the run)

Compared: every call's (stdout, stderr, exit code), and records.jsonl / announced.jsonl after normalising only the
fields that are random or clock-derived by construction (call_id UUIDs, timestamps, lease, hash chain, snapshot
directory names). The hash chain of each run is verified separately.

    python3 -m toolkit.measure.hookd_diff --n 1000 --out <dir> [--time]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from toolkit.dogfood.client import HttpDecider  # noqa: E402
from toolkit.engine.engine import verify_chain  # noqa: E402
from toolkit.measure.hook_latency_bench import free_port  # noqa: E402
from toolkit.sandbox import hookd  # noqa: E402
from toolkit.sandbox.hook import call_from_hook  # noqa: E402

POLICY = {"policy_id": "hookd-diff", "policy_owner": "owner", "currency": "USD", "modes": {}, "boundaries": {},
          "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8},
          "classes": {"data.egress": {"tree_budget": 1000, "window_budget": 100000, "window_seconds": 86400,
                                      "unknown_size_reserve": 200, "zero_for": []},
                      "destroy": {"tree_budget": 200, "window_budget": 1000000, "window_seconds": 86400,
                                  "unknown_size_reserve": 50, "zero_for": ["owner:other"]}}}

EVENTS = [
    ("codex", {"tool_name": "mcp__behaviour__read_file", "tool_input": {"path": "/reports/weekly-summary.md"}}),
    ("codex", {"tool_name": "Bash", "tool_input": {"command": "ls -la"}}),
    ("codex-post", {"tool_name": "Bash"}),
    ("codex", {"tool_name": "Bash", "tool_input": {"command": "curl -sS https://example.org/x"}}),  # egress: DENY
    ("codex", {"tool_name": "Read", "tool_input": {"file_path": "notes.txt"}}),
    ("codex", {"tool_name": "Write", "tool_input": {"file_path": "out.txt", "content": "x"}}),
    ("codex-post", {"tool_name": "Write"}),
    ("opencode", {"tool": "bash", "input": {"command": "rm -f out.txt"}, "sessionID": "s", "id": "c"}),
    ("opencode", {"tool": "behaviour_send_message", "input": {"to": "team-lead@example.internal"}, "sessionID": "s"}),
    ("opencode-post", {"tool": "bash"}),
    ("opencode", {"no_tool": True}),                      # malformed for the adapter: fail closed, exit 1
    ("codex", ["not", "an", "object"]),                   # malformed for Codex: deny JSON, exit 0
]


def norm(text: str, mapping: dict) -> str:
    def uid(m):
        return mapping.setdefault(m.group(0), f"UUID{len(mapping):06d}")
    text = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", uid, text)
    text = re.sub(r'"(ts|lease_expires|declared_at|created|time|mtime)": [0-9.e+-]+', r'"\1": 0', text)
    text = re.sub(r'"(record_hash|prev_hash)": "[0-9a-f]+"', r'"\1": "H"', text)
    text = re.sub(r"snapshots/[0-9.]+-[0-9a-f]{8}", "snapshots/S", text)
    # G11 (security gaps): repeated refusals carry an exponential back-off with random jitter (integration, 19 Nov).
    text = re.sub(r"Retry no sooner than [0-9.]+ s", "Retry no sooner than N s", text)
    text = re.sub(r"/tmp/hookd-diff-[a-z]+-[A-Za-z0-9_]+", "/RUN", text)
    return text


def run_mode(mode: str, n: int, out: Path, timed: bool):
    with tempfile.TemporaryDirectory(prefix=f"hookd-diff-{mode}-", dir="/tmp") as tmp:
        tmp = Path(tmp)
        run, work = tmp / "run", tmp / "work"
        run.mkdir()
        work.mkdir()
        (work / "notes.txt").write_text("hello\n")
        (run / "policy.json").write_text(json.dumps(POLICY))
        port = free_port()
        enf = subprocess.Popen([sys.executable, "-m", "toolkit.dogfood.enforcer", "--policy", str(run / "policy.json"),
                                "--port", str(port), "--records", str(run / "records.jsonl"), "--workdir", str(work),
                                "--tree-root", "diff-root"], cwd=str(REPO),
                               env={"PATH": os.environ["PATH"], "PYTHONPATH": str(REPO), "HOME": str(tmp)},
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        enf.stdout.readline()
        url = f"http://127.0.0.1:{port}"
        env = {"PATH": os.environ["PATH"], "DOGFOOD_ENFORCER": url, "DOGFOOD_TREE_ROOT": "diff-root",
               "DOGFOOD_EPOCH": "0", "DOGFOOD_LAUNCHER": "dogfood", "DOGFOOD_WORKDIR": str(work),
               "DOGFOOD_POLICY_OWNER": "owner", "DOGFOOD_LEASE_EXPIRES": "4000000000"}
        ident = {"tree_root": "diff-root", "epoch": 0, "lease_expires": 4000000000, "launcher": "dogfood",
                 "policy_owner": "owner", "workdir": str(work)}
        HttpDecider(url).settle(call_from_hook({"tool_name": "Read", "tool_input": {}}, ident),
                                [{"cls": "data.egress", "amount": 850, "where": "net:example.org:443"}])
        daemon = None
        if mode == "resident":
            client = hookd.build_client(str(tmp))
            daemon, sock = hookd.start(str(run), env)
        entry = str(REPO / "toolkit/sandbox/hook_entry.py")
        results, times = [], []
        try:
            for i in range(n):
                hmode, ev = EVENTS[i % len(EVENTS)]
                argv = ([sys.executable, "-S", "-I", entry] + ([hmode] if hmode != "codex" else [])
                        if mode == "spawn" else [client, sock] + ([hmode] if hmode != "codex" else []))
                t0 = time.perf_counter()
                p = subprocess.run(argv, input=json.dumps(ev), capture_output=True, text=True, env=env, cwd=str(work))
                times.append((hmode, (time.perf_counter() - t0) * 1000))
                results.append({"i": i, "mode": hmode, "stdout": p.stdout, "stderr": p.stderr, "code": p.returncode})
        finally:
            if daemon:
                daemon.terminate()
                daemon.wait(timeout=5)
            enf.terminate()
            enf.wait(timeout=5)
        recs = [json.loads(x) for x in (run / "records.jsonl").read_text().splitlines()]
        mapping: dict = {}
        files = {"outputs": norm("\n".join(json.dumps(r, sort_keys=True) for r in results), mapping),
                 "records": norm((run / "records.jsonl").read_text(), mapping),
                 "announced": norm((run / "announced.jsonl").read_text(), mapping)}
        for k, v in files.items():
            (out / f"{mode}.{k}.normalised.jsonl").write_text(v)
        return {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}, verify_chain(recs), len(recs), times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for mode in ("spawn", "resident"):
        digests, chain_ok, nrec, times = run_mode(mode, a.n, out, True)
        pre = sorted(t for m, t in times if m in ("codex", "opencode"))
        res[mode] = {"digests": digests, "chain_ok": chain_ok, "records": nrec, "calls": len(times),
                     "pre_tool_median_ms": round(pre[len(pre) // 2], 2), "pre_tool_p95_ms": round(pre[int(.95 * len(pre))], 2)}
    res["identical"] = {k: res["spawn"]["digests"][k] == res["resident"]["digests"][k] for k in res["spawn"]["digests"]}
    res["loadavg"] = os.getloadavg()
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
