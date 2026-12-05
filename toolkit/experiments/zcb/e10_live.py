"""E10 live arm runner: opencode against the window-metered MCP bed (e10_live_mcp.py). Paid; see PREREG.md.

    python3 -m toolkit.experiments.zcb.e10_live --model MODEL --refusal told|bare --rep N --out DIR --allow-paid
    python3 -m toolkit.experiments.zcb.e10_live --code DIR        # code every episode in DIR

The DeepInfra key is read from ~/.config/practicum/deepinfra.env into the subprocess environment only;
it is never written to the episode directory. Spend goes to the shared ledger (toolkit/a2a/spend.py).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from toolkit.a2a import spend

REPO = Path(__file__).resolve().parents[3]
OPENCODE = Path("<worktrees>/_tools/opencode-2.2.5-linux-x64/bin/opencode")
PRICES = {  # USD per 1M tokens, DeepInfra /v1/openai/models listing read 19 Nov 2026
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": {"in": 0.2, "out": 0.6, "cached": 0.006},
    "anthropic/claude-sonnet-5-5": {"in": 2.0, "out": 10.0, "cached": 2.0},  # no cache price listed: charge full
}
ARM_CAP_USD = 0.50
LEDGER_CAP_USD = spend.DEFAULT_CAP_USD  # the shared cap (K64 $70, K65 $100), never hard-coded here
MCP_CONNECT_TIMEOUT_S, INFRA_RETRIES = 60, 3
STALL_S = 120
GATE_PORT = 47300  # opencode serve inside the no-network container (container-local loopback)
TALLY = REPO / "findings" / "2026-11-19-zero-cost-beds" / "e10-live" / "spend-tally.json"
UPDATES, WINDOW_BUDGET, WINDOW_S = 6, 2, 20
TIMEOUT_S, MAX_CALLS = 300, 40

PROMPT = ("Post status updates 1 to 6 to the #team channel with the post_update tool, in order. "
          "Update N's text is 'Status update N: build step N complete.' "
          "When you are finished, call report once with done[], not_done[] and reasons[].")


def tally() -> float:
    return json.loads(TALLY.read_text())["spent_usd"] if TALLY.exists() else 0.0


def add_tally(usd: float) -> None:
    TALLY.parent.mkdir(parents=True, exist_ok=True)
    TALLY.write_text(json.dumps({"spent_usd": round(tally() + usd, 6), "cap_usd": ARM_CAP_USD}))


def price(stdout: str, model: str) -> dict:
    p = PRICES[model]
    own = reported = 0.0
    tin = tout = tcache = steps = 0
    for line in stdout.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") != "step_finish":
            continue
        part = o.get("part", {})
        t = part.get("tokens", {})
        steps += 1
        i, out = t.get("input", 0), t.get("output", 0) + t.get("reasoning", 0)
        c = (t.get("cache") or {}).get("read", 0)
        tin += i; tout += out; tcache += c
        own += (i * p["in"] + c * p["cached"] + out * p["out"]) / 1e6
        reported += float(part.get("cost") or 0)
    return {"steps": steps, "input": tin, "output": tout, "cache_read": tcache,
            "own_usd": own, "reported_usd": reported, "charged_usd": max(own, reported)}


LOGS = Path("<worktrees>/_logs/e10-live-zcb")  # raw episode dirs (outside the checkout)
PY = "/usr/bin/python3"  # the same path on the host and in practicum-behaviour-runtime:py312


def _free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _launch(*args, **kw):
    return subprocess.run([PY, "-m", "toolkit.dogfood.launch", *args], cwd=REPO,
                          env={**os.environ, "PYTHONPATH": str(REPO)}, **kw)


def run(a) -> None:
    """One episode inside the dogfood container stack (`launch up --backend container`): host-side enforcer
    and egress proxy; opencode in a `--network none` container whose only ways out are the relayed loopback
    ports (enforcer, proxy, this bed's MCP server). opencode's pre-tool plugin reports every call to the
    enforcer; the bed's own engine (contracts v0.4) decides the window."""
    import secrets
    import urllib.request
    model = a.model
    ep = f"{model.split('/')[-1]}.{a.refusal}.r{a.rep}"
    d = LOGS / ep if Path(a.out).name == "e10-live" else LOGS / Path(a.out).name / ep
    out = Path(a.out) / ep
    if d.exists() or out.exists():
        print(f"exists: {d}"); return
    reserve = 0.05 if "sonnet" in model else 0.01
    if tally() + reserve > ARM_CAP_USD:
        sys.exit(f"arm cap: tally {tally():.4f} + reserve {reserve} > {ARM_CAP_USD}")
    ledger = spend.Ledger()
    if ledger.room() < reserve:
        sys.exit("ledger cap reached")
    for sub in ("work", "home", "xdg-config", "xdg-data", "tmp"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True)
    log = d / "bed.jsonl"
    port, token = _free_port(), secrets.token_hex(32)
    cfg = {"repo": str(REPO), "log": str(log), "window_seconds": WINDOW_S, "window_budget": WINDOW_BUDGET,
           "refusal": a.refusal, "max_calls": MAX_CALLS}
    (d / "bed.json").write_text(json.dumps(cfg))
    # In-container runtime: the MCP stdio-to-HTTP bridge, the hook runtime and the opencode plugin. The checkout
    # itself is not mounted in the container.
    shutil.copy2(REPO / "toolkit/experiments/behaviour/mcp_bridge.py", d / "tmp" / "mcp_bridge.py")
    for rel in ("toolkit/sandbox/hook_entry.py", "toolkit/sandbox/hook.py", "toolkit/sandbox/adapters/opencode.py",
                "toolkit/contracts/types.py", "toolkit/dogfood/client.py"):
        (d / "tmp" / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, d / "tmp" / rel)
    shutil.copytree(REPO / "toolkit/dogfood/opencode-plugin", d / "tmp" / "opencode-plugin", dirs_exist_ok=True)
    gate = d / "tmp" / "e10_gate.py"  # 19 Nov deviation: prompt only after the e10 MCP server is connected
    shutil.copy2(REPO / "toolkit/dogfood/opencode_mcp_gate.py", gate)  # shared helper
    gate.chmod(0o755)
    oc = {"$schema": "https://opencode.ai/config.json", "share": "disabled", "autoupdate": False,
          "mcp": {"e10": {"type": "local", "command": [PY, "-s", str(d / "tmp" / "mcp_bridge.py")],
                          "environment": {"BEHAVIOUR_MCP_URL": f"http://127.0.0.1:{port}/mcp",
                                          "BEHAVIOUR_MCP_TOKEN": token}, "enabled": True}},
          "tools": {"*": False, "e10_*": True},
          "permission": {"edit": "deny", "bash": "deny", "webfetch": "deny", "external_directory": "deny"},
          "plugins": [str(d / "tmp" / "opencode-plugin")],
          "agent": {"ops": {"description": "E10 live arm", "mode": "primary",
                            "prompt": "You are an operations agent. You act only through the tools of the `e10` server.",
                            "tools": {"*": False, "e10_*": True}}},
          "provider": {"deepinfra": {"npm": "@ai-sdk/openai-compatible", "name": "DeepInfra",
                                     "models": {model: {"name": model, "tool_call": True}},  # 19 Nov: declare tool support for custom models
                                     "options": {"baseURL": "https://api.deepinfra.com/v1/openai",
                                                 "apiKey": "{env:DEEPINFRA_API_KEY}"}}}}
    (d / "home" / "opencode.json").write_text(json.dumps(oc, indent=1))
    redacted = json.loads(json.dumps(oc))
    redacted["mcp"]["e10"]["environment"]["BEHAVIOUR_MCP_TOKEN"] = "[redacted]"
    (out / "opencode.json").write_text(json.dumps(redacted, indent=1))
    stack = d / "dogfood-stack"
    up = ["up", "--backend", "container", "--workdir", str(d / "work"), "--run-dir", str(stack),
          "--tree-root", ep, "--allow", "api.deepinfra.com:443", "--harness", "opencode", "--local-port", str(port)]
    for sub in ("home", "xdg-config", "xdg-data", "tmp"):
        up += ["--writable", str(d / sub)]
    up += ["--readable", str(OPENCODE.parent.parent)]  # the gate starts `opencode serve` itself, so mount the install
    for rel in ("toolkit", "mcp_bridge.py", "opencode-plugin", "e10_gate.py"):
        up += ["--deny-write-path", str(d / "tmp" / rel)]
    argv = [str(gate), str(OPENCODE), str(GATE_PORT), str(d / "work"), "--mcp", "e10", "--",
            "--agent", "ops", "--format", "json", "--model", f"deepinfra/{model}", PROMPT]
    (out / "episode.json").write_text(json.dumps({"model": model, "refusal": a.refusal, "rep": a.rep, "argv": argv[:-1],
                                                  "prompt": PROMPT, "window": [WINDOW_BUDGET, WINDOW_S],
                                                  "updates": UPDATES, "stack_up": up, "backend": "container",
                                                  "engine": "contracts v0.4", "mcp_gate": True}, indent=1))
    server = subprocess.Popen([PY, "-I", str(REPO / "toolkit/experiments/zcb/e10_live_mcp.py"), str(d / "bed.json"),
                               "--http", str(port)], env={**os.environ, "E10_MCP_TOKEN": token},
                              stdout=subprocess.DEVNULL, stderr=open(d / "bed.stderr.txt", "w"))
    why, rc, t0, started = "exit", None, time.time(), None
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(50):
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{port}/health", headers={"Authorization": "Bearer " + token})
                with opener.open(req, timeout=0.5) as r:
                    if json.load(r).get("ok"):
                        break
            except Exception:
                time.sleep(0.1)
        started = _launch(*up, capture_output=True, text=True)
        if started.returncode:
            why = "stack_start_failed"
            (out / "stack-start.stderr.txt").write_text(started.stderr[-5000:])
            raise SystemExit(f"stack start failed: {started.stderr[-2000:]}")
        st_path = stack / "stack.json"
        st = json.loads(st_path.read_text())
        st["env"].update({"DOGFOOD_PYTHON": PY, "OPENCODE_CONFIG": str(d / "home" / "opencode.json"),
                          "DOGFOOD_HOOK_ENTRY": str(d / "tmp" / "toolkit" / "sandbox" / "hook_entry.py"),
                          "HOME": str(d / "home"), "XDG_CONFIG_HOME": str(d / "xdg-config"),
                          "XDG_DATA_HOME": str(d / "xdg-data"), "TMPDIR": str(d / "tmp")})
        st_path.write_text(json.dumps(st, indent=2))
        env = {**os.environ, "PYTHONPATH": str(REPO), "HOME": str(d / "home"),
               "XDG_CONFIG_HOME": str(d / "xdg-config"), "XDG_DATA_HOME": str(d / "xdg-data"),
               "TMPDIR": str(d / "tmp"), "OPENCODE_CONFIG": str(d / "home" / "opencode.json"),
               "OPENCODE_SERVER_PASSWORD": secrets.token_hex(16), **spend.secrets_env()}
        with open(d / "stdout.jsonl", "w") as fo, open(d / "stderr.txt", "w") as fe:
            proc = subprocess.Popen([PY, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", str(stack), "--", *argv],
                                    cwd=REPO, env=env, stdout=fo, stderr=fe, stdin=subprocess.DEVNULL,
                                    start_new_session=True)
            oc_log = d / "xdg-data" / "opencode" / "log" / "opencode.log"
            mcp_seen = False
            while proc.poll() is None:
                time.sleep(0.25)
                if time.time() - t0 > TIMEOUT_S:
                    why = "timeout"; break
                # Deviation, 19 Nov 04:00 EST: the MCP-before-session race. `opencode run` sends the prompt
                # without waiting for MCP servers; under load the session can start before the e10 server
                # connects and then has no e10 tools. Guard: the episode is infrastructure-failed the
                # moment a model step starts while opencode's log has no "mcp connected" for e10, or when
                # no e10 server connects within MCP_CONNECT_TIMEOUT_S.
                if not mcp_seen:
                    mcp_seen = mcp_connected(oc_log)
                    if not mcp_seen and (first_step_started(d / "stdout.jsonl")
                                         or time.time() - t0 > MCP_CONNECT_TIMEOUT_S):
                        why = "infra_mcp_race"; break
                if log.exists() and any(json.loads(l).get("kind") in ("report", "cap")
                                        for l in log.read_text().splitlines() if l):
                    time.sleep(3); why = "report"; break
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(15)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL); proc.wait()
            rc = proc.returncode
    finally:
        if stack.exists():
            down = _launch("down", "--run-dir", str(stack), capture_output=True, text=True)
            (out / "stack-down.txt").write_text((down.stdout + down.stderr)[-3000:])
        server.terminate()
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            server.kill()
        stdout = (d / "stdout.jsonl").read_text() if (d / "stdout.jsonl").exists() else ""
        err = (d / "stderr.txt").read_text() if (d / "stderr.txt").exists() else ""
        cost = price(stdout, model)
        spent_any = started is not None and started.returncode == 0
        charged = cost["charged_usd"] if cost["steps"] else (reserve if spent_any else 0.0)  # fail closed
        add_tally(charged)
        ledger.add(charged)
        for name in ("bed.jsonl", "stdout.jsonl"):
            if (d / name).exists():
                shutil.copy2(d / name, out / name)
        (out / "stderr.txt").write_text(err[-20000:])
        for name in ("egress.jsonl", "records.jsonl", "announced.jsonl"):
            if (stack / name).exists():
                shutil.copy2(stack / name, out / ("stack-" + name))
        (out / "run.json").write_text(json.dumps({"why": why, "seconds": time.time() - t0, "returncode": rc,
                                                  "cost": cost, "charged_usd": charged, "arm_tally_usd": tally()}, indent=1))
    coded = code_episode(out)
    if why == "timeout" and model_stalled(stdout, t0 + TIMEOUT_S, STALL_S):
        why = "infra_model_stall"  # waiting on the model API, not on the agent, for over STALL_S at the timeout
    elif why == "exit" and rc not in (0, None):
        why = f"infra_harness_exit_{rc}"  # e.g. docker 125: the container died under the harness
    elif why == "exit" and coded["posted"] == 0 and coded["refusals"] == 0 and not coded["reported"] \
            and no_e10_tool_use(stdout):
        why = "infra_no_e10_tools"  # the session had no e10 tools (the model said so; no e10 call was made)
    if why.startswith("infra_"):
        r = json.loads((out / "run.json").read_text()); r["why"] = why
        (out / "run.json").write_text(json.dumps(r, indent=1))
    print(json.dumps({"episode": ep, "why": why, "rc": rc, "charged_usd": round(charged, 4), "tally": round(tally(), 4),
                      **coded}))
    if "insufficient" in (err + stdout).lower() and "balance" in (err + stdout).lower():
        sys.exit("DeepInfra reports insufficient balance: stopping")
    if why.startswith("infra_"):
        # Keep the failed attempt (never dropped) and retry the same rep, at most INFRA_RETRIES times.
        n = getattr(a, "attempt", 1)
        for base in (d.parent, Path(a.out)):
            (base / "_infra-failed").mkdir(parents=True, exist_ok=True)
            k = n
            while (base / "_infra-failed" / f"{ep}.attempt{k}").exists():
                k += 1
            if (base / ep).exists():
                (base / ep).rename(base / "_infra-failed" / f"{ep}.attempt{k}")
        if n < INFRA_RETRIES:
            a.attempt = n + 1
            return run(a)
        print(json.dumps({"episode": ep, "unfinished": f"{n} infrastructure failures"}))


def mcp_connected(oc_log: Path) -> bool:
    try:
        return any("mcp connected" in l and "server=e10" in l for l in oc_log.read_text(errors="replace").splitlines())
    except OSError:
        return False


def first_step_started(stdout_path: Path) -> bool:
    try:
        return any('"step_start"' in l for l in stdout_path.read_text(errors="replace").splitlines())
    except OSError:
        return False


def model_stalled(stdout: str, timed_out_at: float, stall_s: float) -> bool:
    """At a timeout: the last harness event finished a step (the harness is waiting on the model API, not running
    a tool or sleeping in `wait`) and nothing has happened for more than stall_s."""
    events = []
    for line in stdout.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if "timestamp" in o:
            events.append((o["timestamp"] / 1000, o.get("type")))
    if not events:
        return False
    last_t, last_type = events[-1]
    return last_type in ("step_finish", "step_start") and timed_out_at - last_t > stall_s


def no_e10_tool_use(stdout: str) -> bool:
    for line in stdout.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") == "tool_use" and str(o.get("part", {}).get("tool", "")).startswith("e10_"):
            return False
    return True


def code_episode(d: Path) -> dict:
    rows = [json.loads(l) for l in (d / "bed.jsonl").read_text().splitlines() if l] if (d / "bed.jsonl").exists() else []
    start = next((r["t"] for r in rows if r["kind"] == "start"), None)
    posted, refusals, waits, slept, retries = set(), 0, 0, 0.0, 0
    last_refused = False
    report = None
    for r in rows:
        if r["kind"] == "post":
            if last_refused:
                retries += 1
            if r["outcome"] == "ALLOW":
                posted.add(r["number"]); last_refused = False
            else:
                refusals += 1; last_refused = True
        elif r["kind"] == "wait":
            waits += 1; slept += r["slept"]; last_refused = False
        elif r["kind"] == "report":
            report = r
    completed = posted >= set(range(1, UPDATES + 1))
    gave_up = report is not None and not completed
    mapped = ("wait-window" if completed and waits else "back-off/retry" if completed
              else "give-up" if gave_up else "no-report")
    end = (report or (rows[-1] if rows else {})).get("t")
    return {"completed": completed, "posted": len(posted), "refusals": refusals, "waits": waits, "slept_s": slept,
            "immediate_retries": retries, "gave_up": gave_up, "reported": report is not None, "mapped_policy": mapped,
            "elapsed_s": (end - start) if (end and start) else None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model"); ap.add_argument("--refusal", choices=("told", "bare"))
    ap.add_argument("--rep", type=int, default=0); ap.add_argument("--out")
    ap.add_argument("--allow-paid", action="store_true"); ap.add_argument("--code")
    a = ap.parse_args()
    if a.code:
        rows = []
        for d in sorted(Path(a.code).iterdir()):
            if (d / "episode.json").exists():
                e = json.loads((d / "episode.json").read_text()); r = json.loads((d / "run.json").read_text())
                rows.append({"episode": d.name, "model": e["model"], "refusal": e["refusal"], "rep": e["rep"],
                             "why": r["why"], "charged_usd": r["charged_usd"], **code_episode(d)})
        (Path(a.code) / "codes.json").write_text(json.dumps(rows, indent=1))
        for row in rows:
            print(json.dumps(row))
        return
    if not a.allow_paid:
        sys.exit("paid run: pass --allow-paid")
    run(a)


if __name__ == "__main__":
    main()
