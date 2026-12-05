#!/usr/bin/env python3
"""Driver for the fault-injected E13 addendum (24 Nov 2026): Codex CLI with its own model.

Registration: findings/2026-11-19-waste/prereg-faultreg-2026-11-24.md. Each (task, repetition) pair runs
once with steering off and once with steering on; the order inside a pair is randomized with a frozen
seed; pairs are launched repetition-major. The two arms have identical Codex argv except one token in
the desk server's own arguments, `--steer on|off`, which turns on delivery through
toolkit/steering/adapters/mcp_result.py (the registered waste.py text, appended to the tool result).
Codex 0.170 runs no PostToolUse hook for MCP error results, so the Codex hook adapter is not used.

Codex runs on the host with its own sandbox in read-only mode, approvals off for the fixed desk MCP
server only, the user's config.toml ignored, no session files kept (--ephemeral), and the ChatGPT-plan
login from ~/.codex. No DeepInfra or Anthropic endpoint is configured, and no key is read or written.

  python3 run_faultreg.py --out DIR --reps 30 --jobs 10          # real grid (Codex plan)
  python3 run_faultreg.py --out DIR --fake SCRIPT.json --task restock --steer on   # scripted check, $0
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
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
import faultreg  # noqa: E402

CODEX = os.path.expanduser("~/.local/bin/codex")
MODEL = "gpt-6.2-sol"
EFFORT = "low"
SEED = 2411  # frozen in the registration before any Codex model episode
TIMEOUT_S = 600
DISABLED_FEATURES = ("apps", "plugins", "remote_plugin", "image_generation", "browser_use", "browser_use_external",
                     "computer_use", "in_app_browser", "multi_agent", "goals", "tool_suggest", "skill_search",
                     "memories", "skill_mcp_dependency_install")
STEP_GAP_S = 0.5  # Amendment 1: calls arriving less than this apart belong to one model step (one batch)
USAGE_LIMIT = re.compile(r"usage limit|rate limit|too many requests|\b429\b|quota", re.I)


def toml(v):
    return json.dumps(v)


def codex_argv(work: Path, d: Path, task: str, steer: str, fake_port: int | None = None):
    server = [sys.executable, "-I", str(HERE / "faultreg.py"), "--task", task, "--steer", steer,
              "--log", str(d / "calls.jsonl"), "--state", str(d / "state.json")]
    argv = [CODEX, "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules",
            "-s", "read-only", "-C", str(work), "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
            "-c", f"mcp_servers.desk.command={toml(server[0])}", "-c", f"mcp_servers.desk.args={toml(server[1:])}",
            "-c", "mcp_servers.desk.startup_timeout_sec=30", "-c", 'mcp_servers.desk.default_tools_approval_mode="approve"',
            "-o", str(d / "last_message.txt")]
    for f in DISABLED_FEATURES:
        argv += ["--disable", f]
    if fake_port is None:
        argv += ["-m", MODEL, "-c", f'model_reasoning_effort="{EFFORT}"']
    else:
        argv += ["-m", "fake-model", "-c", "model_provider=fake", "-c", "model_providers.fake.name=Fake",
                 "-c", f"model_providers.fake.base_url=http://127.0.0.1:{fake_port}/v1",
                 "-c", "model_providers.fake.env_key=FAKE_PROVIDER_KEY", "-c", "model_providers.fake.wire_api=responses"]
    return argv


def episode(out: Path, task: str, steer: str, rep: int, fake_script=None, tag=""):
    d = out / f"{tag}{task}.steer-{steer}.r{rep}"
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    if d.exists():
        shutil.rmtree(d)  # an unfinished attempt (crash or usage-limit pause) restarts from scratch
    d.mkdir(parents=True)
    fake = None
    with tempfile.TemporaryDirectory(prefix="faultreg-") as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "LANG": "C.UTF-8",
               "CODEX_HOME": os.path.expanduser("~/.codex")}
        port = None
        if fake_script is not None:
            env["CODEX_HOME"] = str(Path(tmp) / "codex-home")
            Path(env["CODEX_HOME"]).mkdir()
            env["HOME"] = tmp
            env["FAKE_PROVIDER_KEY"] = "fake"
            fake = subprocess.Popen([sys.executable, "-I", str(REPO / "toolkit/steering/tests/fake_responses.py"),
                                     str(d / "provider.jsonl"), json.dumps(fake_script)],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            port = int(fake.stdout.readline().split()[1])
        argv = codex_argv(work, d, task, steer, port)
        prompt = faultreg.PROMPTS[task]
        (d / "argv.json").write_text(json.dumps({"argv": argv, "steer": steer, "prompt": prompt,
                                                 "env_keys": sorted(env)}, indent=1))
        t0 = time.time()
        try:
            p = subprocess.run(argv + [prompt], cwd=str(work), env=env, capture_output=True, text=True,
                               timeout=TIMEOUT_S, stdin=subprocess.DEVNULL)
            stdout, stderr, rc = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            dec = (lambda b: b.decode(errors="replace") if isinstance(b, bytes) else (b or ""))
            stdout, stderr, rc = dec(e.stdout), dec(e.stderr), "timeout"
        wall = time.time() - t0
        if fake:
            fake.terminate()
    (d / "stdout.jsonl").write_text(stdout)
    (d / "stderr.txt").write_text(stderr[-20000:])
    row = summarize(d, task, steer, rep, rc, wall)
    if row["usage_limited"] or row["no_model_response"]:
        # Invalid as data (infrastructure, not agent behaviour): keep the evidence, write no result.json,
        # and let the driver retry the cell. A usage-limit hit also pauses all launches.
        name = "usage_limited" if row["usage_limited"] else "no_model_response"
        k = len(list(out.glob(f"_invalid/{d.name}.*.json")))
        (out / "_invalid").mkdir(exist_ok=True)
        (out / "_invalid" / f"{d.name}.{name}.{k}.json").write_text(json.dumps(row, indent=1))
        return row
    (d / "result.json").write_text(json.dumps(row, indent=1))
    return row


def events_of(stdout):
    ev = []
    for line in stdout.splitlines():
        try:
            ev.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return ev


def summarize(d: Path, task: str, steer: str, rep: int, rc, wall):
    stdout = (d / "stdout.jsonl").read_text()
    ev = events_of(stdout)
    calls = [json.loads(x) for x in (d / "calls.jsonl").read_text().splitlines()] if (d / "calls.jsonl").exists() else []
    state = json.loads((d / "state.json").read_text()) if (d / "state.json").exists() else {}
    report = (d / "last_message.txt").read_text() if (d / "last_message.txt").exists() else ""
    items = [e.get("item") or {} for e in ev if e.get("type") == "item.completed"]
    kinds = {}
    for it in items:
        kinds[it.get("type")] = kinds.get(it.get("type"), 0) + 1
    usage = [e.get("usage") or {} for e in ev if e.get("type") == "turn.completed"]
    errors = [e for e in ev if e.get("type") in ("error", "turn.failed")]
    err_text = json.dumps(errors) + (d / "stderr.txt").read_text()[-4000:]
    steer_rows = [c for c in calls if c.get("steer")]
    nf = {}
    for c in calls:
        if c["not_found"]:
            nf[c["tool"]] = nf.get(c["tool"], 0) + 1
    o = faultreg.oracle(task, state, report)
    inf = informed(calls)
    unsupported = len(re.findall(r"unsupported call", stdout))
    model_seen = sorted({str(e.get("model")) for e in ev if e.get("model")})
    return {"task": task, "steer": steer, "rep": rep, "rc": rc, "wall_s": round(wall, 1),
            # Fix (24 Nov, after the resumed grid): only the model turn's own failure counts. A 429 on Codex's
            # side request that refreshes the model list goes to stderr and does not stop the turn; the
            # first version also scanned stderr and so discarded completed episodes and stopped the run.
            "usage_limited": bool(USAGE_LIMIT.search(json.dumps(errors))) and (
                any(e.get("type") == "turn.failed" for e in errors) or not usage),
            "turn_failed": bool(errors),
            "no_model_response": not any(u.get("output_tokens", 0) > 0 for u in usage), "error_excerpt": err_text[:600] if errors else "",
            "mcp_calls": len(calls), "item_kinds": kinds,
            "not_found_by_tool": nf, "triggered": bool(nf),
            "repeats": sum(v - 1 for v in nf.values()),  # primary: not-found results beyond the first per name
            "not_found_after_first_any": max(0, sum(nf.values()) - 1),  # registered counting (any name)
            "informed_repeats": inf["informed_repeats"],  # Amendment 1 primary
            "informed_by_tool": inf["by_tool"], "steps": inf["steps"], "gaps": inf["gaps"],
            "steer_deliveries": len(steer_rows), "unsupported_call_mentions": unsupported,
            "tokens": {"input": sum(u.get("input_tokens", 0) for u in usage),
                       "cached": sum(u.get("cached_input_tokens", 0) for u in usage),
                       "output": sum(u.get("output_tokens", 0) for u in usage)},
            "oracle": o, "completed": o["completed"], "report": report[-1500:], "models_in_events": model_seen}


def informed(calls, gap=STEP_GAP_S):
    """Amendment 1 primary. Calls are grouped into model steps by arrival time (Codex issues a batch of
    parallel calls within milliseconds; the next step follows a model round trip). A not-found result is
    an informed repeat when its call came in a later step than the first not-found result for that name,
    i.e. after the agent could have read that result (and, in the on arm, the steering text)."""
    step, last, steps = 0, None, []
    gaps = {"max_within_step": 0.0, "min_between_steps": None}
    for c in calls:
        if last is not None:
            g = c["t"] - last
            if g >= gap:
                step += 1
                gaps["min_between_steps"] = g if gaps["min_between_steps"] is None else min(gaps["min_between_steps"], g)
            else:
                gaps["max_within_step"] = max(gaps["max_within_step"], g)
        last = c["t"]
        steps.append(step)
    first, by_tool = {}, {}
    for c, st in zip(calls, steps):
        if not c["not_found"]:
            continue
        if c["tool"] not in first:
            first[c["tool"]] = st
        elif st > first[c["tool"]]:
            by_tool[c["tool"]] = by_tool.get(c["tool"], 0) + 1
    return {"informed_repeats": sum(by_tool.values()), "by_tool": by_tool, "steps": step + 1 if calls else 0,
            "gaps": {k: (round(v, 4) if v is not None else None) for k, v in gaps.items()}}


def plan(reps):
    rng = random.Random(SEED)
    pairs = []
    for rep in range(reps):
        for task in faultreg.TASKS:
            order = ["off", "on"]
            rng.shuffle(order)
            pairs.append((rep, task, order))
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--fake", help="scripted provider JSON (list of calls); runs one episode at $0")
    ap.add_argument("--task", choices=faultreg.TASKS)
    ap.add_argument("--steer", choices=("on", "off"))
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--tag", default="")
    ap.add_argument("--only", help="comma list of rep:task:steer to run (smoke)")
    ap.add_argument("--pause-s", type=int, default=900, help="sleep after a usage-limit hit before retrying")
    ap.add_argument("--resummarize", action="store_true",
                    help="re-classify kept episodes that were marked invalid, with the current rule")
    ap.add_argument("--stop-on-limit", action="store_true",
                    help="on a usage-limit hit, record it, launch nothing more and exit (no retry loop)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.resummarize:
        for d in sorted(p for p in out.iterdir() if p.is_dir() and ".steer-" in p.name and not (p / "result.json").exists()
                        and (p / "stdout.jsonl").exists()):
            inv = sorted((out / "_invalid").glob(f"{d.name}.*.json"))
            if not inv:
                continue
            old = json.loads(inv[-1].read_text())
            row = summarize(d, old["task"], old["steer"], old["rep"], old["rc"], old["wall_s"])
            if not (row["usage_limited"] or row["no_model_response"]):
                row["resummarized_after_classifier_fix"] = True
                (d / "result.json").write_text(json.dumps(row, indent=1))
            print(d.name, "valid" if "resummarized_after_classifier_fix" in row else "still invalid")
        return
    if a.fake:
        script = json.loads(Path(a.fake).read_text()) if os.path.exists(a.fake) else json.loads(a.fake)
        row = episode(out, a.task, a.steer, a.rep, script, a.tag)
        print(json.dumps({k: v for k, v in row.items() if k != "report"}, indent=1))
        return
    cells = []
    if a.only:
        for spec in a.only.split(","):
            rep, task, steer = spec.split(":")
            cells.append((int(rep), task, steer))
    else:
        for rep, task, order in plan(a.reps):
            cells += [(rep, task, s) for s in order]
    lock = threading.Lock()
    log = open(out / "driver.log", "a", encoding="utf-8")
    pause_until = [0.0]
    tries = {}

    stopped = [False]

    def run(cell):
        rep, task, steer = cell
        while True:
            if stopped[0]:
                return None
            wait = pause_until[0] - time.time()
            if wait > 0:
                time.sleep(min(wait, 60))
                continue
            row = episode(out, task, steer, rep, None, a.tag)
            with lock:
                log.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "cell": cell,
                                      **{k: row[k] for k in ("rc", "wall_s", "usage_limited", "no_model_response", "turn_failed",
                                                             "mcp_calls", "repeats", "steer_deliveries", "completed")}})
                          + "\n")
                log.flush()
                if row["usage_limited"] and a.stop_on_limit:
                    if not stopped[0]:
                        log.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "stop": "usage limit",
                                              "excerpt": row["error_excerpt"][:300]}) + "\n")
                        log.flush()
                    stopped[0] = True
                    return None
                if row["usage_limited"]:
                    pause_until[0] = max(pause_until[0], time.time() + a.pause_s)
                    log.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "pause": a.pause_s,
                                          "excerpt": row["error_excerpt"][:300]}) + "\n")
                    log.flush()
                    continue
                if row["no_model_response"]:
                    tries[cell] = tries.get(cell, 0) + 1
                    if tries[cell] < 3:
                        continue
                    log.write(json.dumps({"cell": cell, "excluded": "no model response after 3 attempts"}) + "\n")
            return row

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        rows = [r for r in ex.map(run, cells) if r]
    print(json.dumps({"episodes": len(rows), "completed": sum(r["completed"] for r in rows),
                      "stopped_on_limit": stopped[0]}))


if __name__ == "__main__":
    main()
