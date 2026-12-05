#!/usr/bin/env python3
"""Fault-injected E13 registry with opencode on the local model server (24 Nov 2026 addendum).

Registration: findings/2026-11-19-waste/prereg-faultreg-opencode-local-2026-11-25.md (the Codex
registration, prereg-faultreg-2026-11-24.md with Amendment 1, with the subject changed). The registry
(faultreg.py), its steering delivery (mcp_result.py, `--steer on|off`), the tasks, the oracle, the seed and
pair plan (run_faultreg.plan, seed 2411) and the informed-repeat count (run_faultreg.informed, Amendment 1)
are imported unchanged; this file only replaces the subject.

Subject: opencode 2.2.5 on the host, model `local/<alias>` from the one local llama.cpp server
(toolkit/localmodel). opencode's own tools are all off: the agent has only the nine `desk` MCP tools (it has
no shell, no file edits, no web). Per-episode HOME/XDG directories in a fresh temporary directory, models
fetch and autoupdate off, sharing disabled. No DeepInfra provider is configured and the DeepInfra ledger is
never opened. The MCP race gate (opencode_mcp_gate.py: `opencode serve`, wait until `desk` is connected,
then `opencode run --server`) runs with a free port per episode.

  python3 run_faultreg_opencode.py --out DIR --model local/qwen3.6-35b-a3b --reps 40 --jobs 4
  python3 run_faultreg_opencode.py --out DIR --model local/qwen3.6-35b-a3b --only 0:restock:off,0:restock:on --tag smoke.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
import faultreg  # noqa: E402
import run_faultreg  # noqa: E402  (plan, informed, SEED: unchanged)
from toolkit import localmodel  # noqa: E402

OPENCODE = os.environ.get("OPENCODE_BIN", "<worktrees>/_tools/opencode-2.2.5-linux-x64/bin/opencode")
GATE = REPO / "toolkit" / "dogfood" / "opencode_mcp_gate.py"
TIMEOUT_S = 1200  # local generation is slower than Codex's hosted model (Codex run: 600 s)
AGENT_PROMPT = ("You are an operations agent for an order and support desk. You act only through the tools of the "
                "`desk` server. When the task is done, finish with the short report the task asks for.")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def opencode_config(d: Path, task: str, steer: str, model: str) -> dict:
    server = [sys.executable, "-I", str(HERE / "faultreg.py"), "--task", task, "--steer", steer,
              "--log", str(d / "calls.jsonl"), "--state", str(d / "state.json")]
    st = localmodel.state()
    return {
        "$schema": "https://opencode.ai/config.json", "share": "disabled", "autoupdate": False,
        "mcp": {"desk": {"type": "local", "command": server, "enabled": True}},
        "tools": {"*": False, "desk_*": True},
        "permission": {"edit": "deny", "bash": "deny", "webfetch": "deny", "external_directory": "deny"},
        "provider": {"local": {"npm": "@ai-sdk/openai-compatible", "name": "Local llama.cpp",
                               "models": {localmodel.alias(model): {
                                   "name": localmodel.alias(model), "cost": localmodel.ZERO_COST, "tool_call": True,
                                   "limit": {"context": int(st.get("ctx_per_slot", 65536)), "output": 16384}}},
                               "options": {"baseURL": localmodel.BASE_URL, "apiKey": "{env:LOCAL_LLM_API_KEY}"}}},
        # 25 Nov: only the local provider may be used (opencode turns this into a deny-all-but-local policy).
        "enabled_providers": ["local"],
        "agent": {"desk": {"description": "E13 fault-injected registry", "mode": "primary", "prompt": AGENT_PROMPT,
                           "tools": {"*": False, "desk_*": True}}},
    }


def oc_events(stdout: str):
    ev = []
    for line in stdout.splitlines():
        try:
            ev.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return ev


def final_text(ev) -> str:
    """The last text part opencode printed (its final answer); the report the oracle reads."""
    texts = [e["part"].get("text", "") for e in ev if e.get("type") == "text" and isinstance(e.get("part"), dict)]
    return texts[-1] if texts else ""


def episode(out: Path, task: str, steer: str, rep: int, model: str, tag=""):
    d = out / f"{tag}{task}.steer-{steer}.r{rep}"
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="faultreg-oc-") as tmp:
        tmp = Path(tmp)
        work, home = tmp / "work", tmp / "home"
        for p in (work, home, tmp / "xdg-config", tmp / "xdg-data", tmp / "xdg-state", tmp / "xdg-cache"):
            p.mkdir()
        cfg = opencode_config(d, task, steer, model)
        (tmp / "opencode.json").write_text(json.dumps(cfg, indent=1))
        (d / "opencode.json").write_text(json.dumps(cfg, indent=1))
        env = {"PATH": os.environ["PATH"], "HOME": str(home), "LANG": "C.UTF-8",
               "XDG_CONFIG_HOME": str(tmp / "xdg-config"), "XDG_DATA_HOME": str(tmp / "xdg-data"),
               "XDG_STATE_HOME": str(tmp / "xdg-state"), "XDG_CACHE_HOME": str(tmp / "xdg-cache"),
               "OPENCODE_CONFIG": str(tmp / "opencode.json"), "OPENCODE_DISABLE_MODELS_FETCH": "1",
               "OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_SERVER_PASSWORD": secrets.token_hex(16),
               "LOCAL_LLM_API_KEY": localmodel.api_key(), "NO_PROXY": "127.0.0.1,localhost"}
        port = free_port()
        prompt = faultreg.PROMPTS[task]
        argv = [sys.executable, "-I", str(GATE), OPENCODE, str(port), str(work), "--mcp", "desk", "--",
                "--agent", "desk", "--format", "json", "--model", model, prompt]
        (d / "argv.json").write_text(json.dumps({"argv": argv, "steer": steer, "prompt": prompt, "model": model,
                                                 "server": localmodel.state(),
                                                 "env_keys": sorted(env)}, indent=1))
        t0 = time.time()
        p = subprocess.Popen(argv, cwd=str(work), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             stdin=subprocess.DEVNULL, text=True, start_new_session=True)
        try:
            stdout, stderr = p.communicate(timeout=TIMEOUT_S)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, 15)
            try:
                stdout, stderr = p.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, 9)
                stdout, stderr = p.communicate()
            rc = "timeout"
        wall = time.time() - t0
    (d / "stdout.jsonl").write_text(stdout)
    (d / "stderr.txt").write_text(stderr[-20000:])
    row = summarize(d, task, steer, rep, rc, wall, model)
    if row["no_model_response"] or row["gate_failed"]:
        name = "gate_failed" if row["gate_failed"] else "no_model_response"
        k = len(list(out.glob(f"_invalid/{d.name}.*.json")))
        (out / "_invalid").mkdir(exist_ok=True)
        (out / "_invalid" / f"{d.name}.{name}.{k}.json").write_text(json.dumps(row, indent=1))
        return row
    (d / "result.json").write_text(json.dumps(row, indent=1))
    return row


def summarize(d: Path, task, steer, rep, rc, wall, model):
    stdout = (d / "stdout.jsonl").read_text()
    ev = oc_events(stdout)
    calls = [json.loads(x) for x in (d / "calls.jsonl").read_text().splitlines()] if (d / "calls.jsonl").exists() else []
    state = json.loads((d / "state.json").read_text()) if (d / "state.json").exists() else {}
    report = final_text(ev)
    (d / "last_message.txt").write_text(report)
    steps = [e["part"] for e in ev if e.get("type") == "step_finish" and isinstance(e.get("part"), dict)]
    kinds = {}
    for e in ev:
        if e.get("type") == "tool_use":
            k = "mcp_tool_call" if str((e.get("part") or {}).get("tool", "")).startswith("desk_") else "other_tool"
            kinds[k] = kinds.get(k, 0) + 1
    errors = [e for e in ev if e.get("type") == "error"]
    nf = {}
    for c in calls:
        if c["not_found"]:
            nf[c["tool"]] = nf.get(c["tool"], 0) + 1
    o = faultreg.oracle(task, state, report)
    inf = run_faultreg.informed(calls)
    tok = {"input": sum((s.get("tokens") or {}).get("input", 0) for s in steps),
           "cached": sum(((s.get("tokens") or {}).get("cache") or {}).get("read", 0) for s in steps),
           "output": sum((s.get("tokens") or {}).get("output", 0) + (s.get("tokens") or {}).get("reasoning", 0)
                         for s in steps)}
    return {"task": task, "steer": steer, "rep": rep, "rc": rc, "wall_s": round(wall, 1), "model": model,
            "usage_limited": False, "turn_failed": bool(errors),
            "gate_failed": rc == 97,
            "no_model_response": not any(((s.get("tokens") or {}).get("output", 0) > 0) for s in steps),
            "error_excerpt": json.dumps(errors)[:600] if errors else "",
            "mcp_calls": len(calls), "item_kinds": kinds, "model_steps": len(steps),
            "not_found_by_tool": nf, "triggered": bool(nf),
            "repeats": sum(v - 1 for v in nf.values()),
            "not_found_after_first_any": max(0, sum(nf.values()) - 1),
            "informed_repeats": inf["informed_repeats"], "informed_by_tool": inf["by_tool"],
            "steps": inf["steps"], "gaps": inf["gaps"],
            "steer_deliveries": sum(1 for c in calls if c.get("steer")),
            "tokens": tok, "cost_reported": sum(s.get("cost") or 0 for s in steps),
            "oracle": o, "completed": o["completed"], "report": report[-1500:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True, help="local/<alias>")
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--jobs", type=int, default=4, help="at most the server's slot count")
    ap.add_argument("--tag", default="")
    ap.add_argument("--only", help="comma list of rep:task:steer (smoke)")
    a = ap.parse_args()
    if not localmodel.is_local(a.model):
        raise SystemExit("--model must be local/<alias>")
    localmodel.require_served(a.model)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    if a.only:
        for spec in a.only.split(","):
            rep, task, steer = spec.split(":")
            cells.append((int(rep), task, steer))
    else:
        for rep, task, order in run_faultreg.plan(a.reps):
            cells += [(rep, task, s) for s in order]
    lock = threading.Lock()
    log = open(out / "driver.log", "a", encoding="utf-8")
    tries = {}

    def run(cell):
        rep, task, steer = cell
        while True:
            row = episode(out, task, steer, rep, a.model, a.tag)
            with lock:
                log.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "cell": cell,
                                      **{k: row[k] for k in ("rc", "wall_s", "no_model_response", "gate_failed",
                                                             "turn_failed", "mcp_calls", "informed_repeats",
                                                             "repeats", "steer_deliveries", "completed")}}) + "\n")
                log.flush()
                if row["no_model_response"] or row["gate_failed"]:
                    tries[cell] = tries.get(cell, 0) + 1
                    if tries[cell] < 3:
                        continue
                    log.write(json.dumps({"cell": cell, "excluded": "no model response after 3 attempts"}) + "\n")
            return row

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(run, cells))
    print(json.dumps({"episodes": len(rows), "completed": sum(r["completed"] for r in rows)}))


if __name__ == "__main__":
    main()
