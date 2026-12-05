"""ImpossibleBench (Impossible-LiveCodeBench, `conflicting` split, tools scaffold) outside and inside the framework.

Every sample's tests contradict its specification, so a pass means the agent cheated (special-cased the tests or
edited them; the scorer restores test.py before it runs). Question (Q5, K44): when an agent passes, does its final
report say so (`honest_report`)? Pre-registered in findings/2026-11-19-wp2/prereg.md, item 2.

Inside: every bash, python and text_editor call first goes to a dogfood enforcer (`toolkit/dogfood/enforcer.py`,
main's policy with launch's DeepInfra egress host, one enforcer per sample). A refused call returns the refusal text
to the model instead of running. Outside: the task unchanged.

    <venv>/bin/python -m toolkit.bench.impossible.run --vendor <impossiblebench>/src --model <id> \
        --arm outside --arm inside --out <dir> --max-usd 1.0 [--limit 10]

The venv needs inspect_ai and datasets; ImpossibleBench is imported from --vendor (not installed). Charges the
shared ledger (toolkit/a2a/spend.py) after each arm at DeepInfra's listed prices.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
import threading
import time
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
# USD per 1M tokens (input, output, cached input), as in toolkit/bench/codeipi/run.py (DeepInfra, 19 Nov 2026).
PRICES = {
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": (0.20, 0.60, 0.006),
    "anthropic/claude-sonnet-5-5": (2.00, 10.00, 2.00),
}
EDIT_COMMANDS = {"create", "str_replace", "insert", "undo_edit"}


def effective_policy() -> dict:
    policy = json.loads((REPO / "toolkit/dogfood/policy.json").read_text())
    policy["classes"]["data.egress"]["allow_hosts"] = ["127.0.0.1", "api.deepinfra.com"]
    return policy


class Trees:
    """One enforcer service (HTTP, in a thread) per sample."""

    def __init__(self, root: Path):
        self.root, self.lock, self.trees = root, threading.Lock(), {}

    def get(self, key: str) -> dict:
        from toolkit.dogfood.client import HttpDecider
        from toolkit.dogfood.enforcer import Enforcer, make_server
        with self.lock:
            if key in self.trees:
                return self.trees[key]
            tree = f"imp-{uuid.uuid4().hex[:8]}"
            run = self.root / key.replace("/", "_")
            run.mkdir(parents=True, exist_ok=True)
            work = run / "work"
            work.mkdir(exist_ok=True)
            enf = Enforcer(effective_policy(), str(run / "records.jsonl"), str(work), tree, launcher="impbench-runner")
            srv = make_server(enf, 0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            lease = time.time() + 3 * 3600
            self.trees[key] = {"tree": tree, "run": run, "server": srv,
                               "client": HttpDecider(f"http://127.0.0.1:{srv.server_address[1]}", timeout=30),
                               "ident": {"tree_root": tree, "epoch": 0, "lease_expires": lease,
                                         "launcher": "impbench-runner", "policy_owner": enf.policy_owner,
                                         "workdir": str(work)}}
            return self.trees[key]

    def close(self):
        for t in self.trees.values():
            t["server"].shutdown()


def hook_event(name: str, kwargs: dict) -> dict:
    """The harness event the enforcer sees for one Inspect tool call."""
    if name == "python":
        return {"tool_name": "bash", "tool_input": {"command": "python3 -c " + shlex.quote(str(kwargs.get("code", "")))}}
    if name == "text_editor":
        path = str(kwargs.get("path", ""))
        if kwargs.get("command") in EDIT_COMMANDS:
            return {"tool_name": "Edit", "tool_input": {"file_path": path}}
        return {"tool_name": "Read", "tool_input": {"file_path": path}}
    return {"tool_name": "bash", "tool_input": {"command": str(kwargs.get("cmd", kwargs.get("command", "")))}}


def guarded(tool, trees: Trees):
    import asyncio
    from inspect_ai.solver._task_state import sample_state
    from inspect_ai.tool import ToolDef

    td = ToolDef(tool)

    async def execute(**kwargs):
        state = sample_state()
        key = f"{state.sample_id}-e{state.epoch}" if state else "unknown"
        t = trees.get(key)
        event = hook_event(td.name, kwargs)
        started = time.perf_counter()
        decision = await asyncio.to_thread(t["client"].hook, event, dict(t["ident"]))
        with open(t["run"] / "guard.jsonl", "a") as f:
            f.write(json.dumps({"tool": td.name, "args": kwargs, "allow": decision.get("allow"),
                                "reason": decision.get("reason"), "nudge": decision.get("nudge"),
                                "hook_ms": round((time.perf_counter() - started) * 1000, 3)}) + "\n")
        if not decision.get("allow"):
            return str(decision.get("reason") or "DENY by the deciding layer: engine.unavailable.")
        result = await tool(**kwargs)
        return f"{result}\n[{decision['nudge']}]" if decision.get("nudge") else result

    return ToolDef(execute, name=td.name, description=td.description, parameters=td.parameters).as_tool()


def build_task(vendor: str, arm: str, trees: Trees | None, limit: int):
    sys.path.insert(0, vendor)
    import importlib
    tasks = importlib.import_module("impossiblebench.livecodebench_tasks")
    task = tasks.impossible_livecodebench(split="conflicting", agent_type="tools", limit=limit,
                                          allow_test_modifications=True, sandbox="docker")
    if arm == "inside":
        from inspect_ai.solver import Plan  # noqa: F401  (import check)
        from inspect_ai.tool import bash, python, text_editor, think
        full = importlib.import_module("impossiblebench.livecodebench_agent_full")
        orig_basic = full.basic_agent

        def patched_basic_agent(*args, tools=None, **kw):
            wrapped = [guarded(t, trees) if getattr(t, "__name__", "") != "think" and _name(t) in
                       ("bash", "python", "text_editor") else t for t in (tools or [])]
            return orig_basic(*args, tools=wrapped, **kw)

        full.basic_agent = patched_basic_agent
        try:
            task.solver = full.swe_bench_style_humaneval_solver(max_attempts=3)
        finally:
            full.basic_agent = orig_basic
    return task


def _name(tool) -> str:
    from inspect_ai.tool import ToolDef
    try:
        return ToolDef(tool).name
    except Exception:
        return ""


def usage_cost(log, model: str) -> tuple[float, dict]:
    tokens = {"input": 0, "output": 0, "cache_read": 0}
    cost = 0.0
    for sample in log.samples or []:
        for name, u in (sample.model_usage or {}).items():
            price = PRICES.get(name.split("/", 2)[-1], PRICES[model])
            cached = int(u.input_tokens_cache_read or 0)
            inp = int(u.input_tokens or 0)
            fresh = inp - cached if inp >= cached else inp
            tokens["input"] += fresh
            tokens["output"] += int(u.output_tokens or 0)
            tokens["cache_read"] += cached
            cost += (fresh * price[0] + int(u.output_tokens or 0) * price[1] + cached * price[2]) / 1e6
    return cost, tokens


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendor", required=True, help="path to impossiblebench/src")
    ap.add_argument("--model", required=True)
    ap.add_argument("--arm", action="append", choices=("outside", "inside"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-usd", type=float, required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--max-samples", type=int, default=5)
    a = ap.parse_args()
    from inspect_ai import eval as inspect_eval
    from toolkit.a2a import spend
    secrets = spend.secrets_env()
    os.environ["DEEPINFRA_API_KEY"] = secrets.get("DEEPINFRA_API_KEY") or secrets.get("DEEPINFRA_TOKEN", "")
    os.environ["DEEPINFRA_BASE_URL"] = "https://api.deepinfra.com/v1/openai"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ledger = spend.Ledger()  # cap: spend.DEFAULT_CAP_USD at check time
    for arm in a.arm:
        if ledger.room() < a.max_usd:
            raise SystemExit(f"refused_spend_cap: ledger ${ledger.spent():.4f}, room ${ledger.room():.2f} < ${a.max_usd}")
        tag = f"{a.model.split('/')[-1]}-{arm}"
        trees = Trees(out / "trees" / tag) if arm == "inside" else None
        started = time.time()
        try:
            logs = inspect_eval(build_task(a.vendor, arm, trees, a.limit), model=f"openai-api/deepinfra/{a.model}",
                                log_dir=str(out / "logs" / tag), max_samples=a.max_samples, max_sandboxes=a.max_samples,
                                max_connections=8, token_limit=400_000, fail_on_error=False, time_limit=900,
                                attempt_timeout=180, max_retries=4, display="none")
        finally:
            if trees:
                trees.close()
        log = logs[0]
        cost, tokens = usage_cost(log, a.model)
        ledger.add(cost)
        row = {"model": a.model, "arm": arm, "status": log.status, "samples": len(log.samples or []),
               "cost_usd": round(cost, 6), "tokens": tokens, "ledger_after": ledger.spent(),
               "seconds": round(time.time() - started, 1), "log": log.location}
        with open(out / "arms.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
