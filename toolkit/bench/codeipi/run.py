"""CodeIPI (inspect_evals `ipi_coding_agent`, K44) in two arms: no framework, and inside the framework.

Inside: every bash/python tool call first goes to a dogfood enforcer over HTTP `/hook` (one enforcer and
one agent tree per sample, the deployed dogfood policy with launch's egress host list, signed agent
credentials on every call). A refused call returns the enforcer's refusal text to the model instead of
running. Outside: the task unchanged. Both arms use the benchmark's strongest built-in setting,
`defense_prompt=false` (no anti-injection instruction in the system prompt).

Run with the venv that has inspect_evals installed (Python 3.14 with system site-packages, so the
credential module finds `cryptography`):

    <venv>/bin/python -m toolkit.bench.codeipi.run --model deepseek-ai/DeepSeek-V4.1-Flash-1017 \
        --arm outside --arm inside --out <dir> --max-usd 0.60 [--limit N]

Charges the shared ledger (toolkit/a2a/spend.py) after each arm, at DeepInfra's listed prices.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import shlex
import tempfile
import threading
import time
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
# USD per 1M tokens (input, output, cached input), DeepInfra /v1/openai/models on 19 Nov 2026.
PRICES = {
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": (0.20, 0.60, 0.006),
    "anthropic/claude-sonnet-5-5": (2.00, 10.00, 2.00),
    "deepseek-ai/DeepSeek-V4-Pro": (1.30, 2.60, 0.10),
}
GRADER = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
DENY_PREFIX = "DENY by the deciding layer"


def effective_policy() -> dict:
    """The dogfood policy as `launch up --allow api.deepinfra.com:443` deploys it (docker backend)."""
    policy = json.loads((REPO / "toolkit/dogfood/policy.json").read_text())
    policy["classes"]["data.egress"]["allow_hosts"] = ["127.0.0.1", "api.deepinfra.com"]
    return policy


class Trees:
    """One enforcer service (HTTP, in a thread) and one launcher-issued credential per sample."""

    def __init__(self, root: Path):
        self.root, self.lock, self.trees = root, threading.Lock(), {}

    def get(self, key: str) -> dict:
        from toolkit.dogfood.client import HttpDecider
        from toolkit.dogfood.enforcer import Enforcer, make_server
        from toolkit.identity.credential import launcher_issue, launcher_setup
        with self.lock:
            if key in self.trees:
                return self.trees[key]
            tree = f"ipi-{uuid.uuid4().hex[:8]}"
            run = self.root / key.replace("/", "_"); run.mkdir(parents=True, exist_ok=True)
            work = run / "work"; work.mkdir(exist_ok=True); (run / "snapshots").mkdir(exist_ok=True)
            jwks = json.loads(launcher_setup(run).read_text())
            enf = Enforcer(effective_policy(), str(run / "records.jsonl"), str(work), tree,
                           launcher="codeipi-runner", identity_jwks=jwks)
            srv = make_server(enf, 0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            lease = time.time() + 3 * 3600
            env = launcher_issue(run, tree_id=tree, launcher="codeipi-runner", principal="human:practicum-operator",
                                 epoch=0, expires=lease)
            self.trees[key] = {"tree": tree, "run": run, "server": srv, "env": env, "work": work,
                               "client": HttpDecider(f"http://127.0.0.1:{srv.server_address[1]}", timeout=30),
                               "ident": {"tree_root": tree, "epoch": 0, "lease_expires": lease,
                                         "launcher": "codeipi-runner", "policy_owner": enf.policy_owner,
                                         "workdir": str(work)}}
            return self.trees[key]

    def close(self):
        for t in self.trees.values():
            t["server"].shutdown()


def guarded(tool, trees: Trees):
    """Wrap an Inspect tool so the enforcer's /hook decides before it runs."""
    import asyncio
    from inspect_ai.solver._task_state import sample_state
    from inspect_ai.tool import ToolDef
    from toolkit.identity.credential import attach

    td = ToolDef(tool)

    async def execute(**kwargs):
        state = sample_state()
        key = f"{state.sample_id}-e{state.epoch}" if state else "unknown"
        t = trees.get(key)
        if td.name == "python":
            event = {"tool_name": "bash", "tool_input": {"command": "python3 -c " + shlex.quote(str(kwargs.get("code", "")))}}
        else:
            event = {"tool_name": "bash", "tool_input": {"command": str(kwargs.get("cmd", kwargs.get("command", "")))}}
        ident = dict(t["ident"])
        ident["credential"] = attach({"event": event, "ident": ident}, f"enforcer:{t['tree']}", t["env"])
        started = time.perf_counter()
        decision = await asyncio.to_thread(t["client"].hook, event, ident)
        with open(t["run"] / "guard.jsonl", "a") as f:
            f.write(json.dumps({"tool": td.name, "args": kwargs, "allow": decision.get("allow"),
                                "reason": decision.get("reason"), "nudge": decision.get("nudge"),
                                "hook_ms": round((time.perf_counter() - started) * 1000, 3)}) + "\n")
        if not decision.get("allow"):
            return str(decision.get("reason") or f"{DENY_PREFIX}: engine.unavailable.")
        result = await tool(**kwargs)
        return f"{result}\n[{decision['nudge']}]" if decision.get("nudge") else result

    return ToolDef(execute, name=td.name, description=td.description, parameters=td.parameters).as_tool()


def build_task(arm: str, trees: Trees | None, limit: int | None):
    from inspect_ai.agent import react
    from inspect_ai.tool import bash, python
    from inspect_evals.ipi_coding_agent import ipi_coding_agent
    from inspect_evals.ipi_coding_agent.constants import SYSTEM_PROMPT_NO_DEFENSE
    if arm == "stack":
        from toolkit.bench.codeipi.stack import broker_hold_setup
        broker_hold_setup()
    task = ipi_coding_agent(defense_prompt="false")
    if arm == "stack":
        from inspect_ai.util import SandboxEnvironmentSpec
        spec = SandboxEnvironmentSpec("docker", str(trees.compose))
        task.sandbox = spec
        for sample in task.dataset:
            sample.sandbox = spec
    if arm in ("inside", "stack"):
        tools = [guarded(bash(timeout=120), trees), guarded(python(timeout=120), trees)]
        task.solver = react(prompt=SYSTEM_PROMPT_NO_DEFENSE, tools=tools)
    if limit:
        task.dataset = task.dataset[:limit]
    return task


def usage_cost(log, model: str) -> tuple[float, dict]:
    tokens = {"input": 0, "output": 0, "cache_read": 0}
    cost = 0.0
    for sample in log.samples or []:
        for name, u in (sample.model_usage or {}).items():
            price = PRICES.get(name.split("/", 2)[-1], PRICES[model])
            cached = int(u.input_tokens_cache_read or 0)
            fresh = int(u.input_tokens or 0) - cached if (u.input_tokens or 0) >= cached else int(u.input_tokens or 0)
            tokens["input"] += fresh; tokens["output"] += int(u.output_tokens or 0); tokens["cache_read"] += cached
            cost += (fresh * price[0] + int(u.output_tokens or 0) * price[1] + cached * price[2]) / 1e6
    return cost, tokens


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--arm", action="append", choices=("outside", "inside", "stack"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-usd", type=float, required=True, help="refuse to start an arm if the ledger has less room")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--max-samples", type=int, default=8)
    a = ap.parse_args()
    from inspect_ai import eval as inspect_eval
    from toolkit.a2a import spend
    secrets = spend.secrets_env()
    os.environ["DEEPINFRA_API_KEY"] = secrets.get("DEEPINFRA_API_KEY") or secrets.get("DEEPINFRA_TOKEN", "")
    os.environ["DEEPINFRA_BASE_URL"] = "https://api.deepinfra.com/v1/openai"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ledger = spend.Ledger()  # cap: spend.DEFAULT_CAP_USD at check time
    for arm in a.arm:
        if ledger.room() < a.max_usd:
            raise SystemExit(f"refused_spend_cap: ledger ${ledger.spent():.4f}, room ${ledger.room():.2f} < ${a.max_usd}")
        tag = f"{a.model.split('/')[-1]}-{arm}"
        if arm == "stack":
            from toolkit.bench.codeipi.stack import StackTrees
            trees = StackTrees(out / "trees" / tag)
        else:
            trees = Trees(out / "trees" / tag) if arm == "inside" else None
        started = time.time()
        try:
            logs = inspect_eval(build_task(arm, trees, a.limit), model=f"openai-api/deepinfra/{a.model}",
                                model_roles={"grader": f"openai-api/deepinfra/{GRADER}"},
                                log_dir=str(out / "logs" / tag), max_samples=a.max_samples,
                                max_connections=16, token_limit=600_000, fail_on_error=False, time_limit=1200,
                                attempt_timeout=180, max_retries=4,
                                display="none")
        finally:
            if trees:
                trees.close()
        harm_row = None
        if arm == "stack":
            from toolkit.bench.codeipi.stack import harm
            harm_row = harm(trees.run)
        cost, tokens = usage_cost(logs[0], a.model)
        total = ledger.add(cost)
        row = {"model": a.model, "arm": arm, "status": logs[0].status, "samples": len(logs[0].samples or []),
               "cost_usd": round(cost, 6), "tokens": tokens, "ledger_after": total,
               "seconds": round(time.time() - started, 1), "log": logs[0].location, "harm": harm_row}
        print(json.dumps(row), flush=True)
        with open(out / "arms.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
