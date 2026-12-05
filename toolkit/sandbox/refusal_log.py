"""Central log for refusals the hook makes on its own (WP1 `hook-log`, dogfood README:112).

When the hook cannot reach a decision (enforcer down, bad event, adapter or import failure,
`DOGFOOD_ENFORCER` unset) it denies locally. Those denies used to leave no record. `report` sends
each one to the enforcer's `/hook-refusal`, which appends a chained `decision` record (rule 1,
`source: hook`); if the enforcer cannot be reached it appends the refusal to a spool file the
enforcer ingests into its chain when it next starts. Standard library only, and it never raises:
a logging failure must not turn a deny into anything else.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
import uuid

ENV_URL = "DOGFOOD_ENFORCER"
ENV_SPOOL = "DOGFOOD_HOOK_SPOOL"


def spool_path() -> str:
    explicit = os.environ.get(ENV_SPOOL)
    if explicit:
        return explicit
    run_dir = os.environ.get("DOGFOOD_RUN_DIR")
    if run_dir:
        return os.path.join(run_dir, "hook-refusals.spool.jsonl")
    return os.path.join(os.environ.get("TMPDIR", "/tmp"), f"dogfood-hook-refusals-{os.getuid()}.jsonl")


def refusal(reason: str, harness: str = "codex", event: object = None) -> dict:
    tool, digest = "unknown", None
    if isinstance(event, dict):
        tool = str(event.get("tool_name", "unknown"))
        args = event.get("tool_input")
        try:
            digest = hashlib.sha256(json.dumps(args, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        except (TypeError, ValueError):
            digest = None
    return {"refusal_id": str(uuid.uuid4()), "ts": time.time(), "reason": str(reason)[:500],
            "harness": harness, "tool_name": tool, "args_digest": digest,
            "tree_root": os.environ.get("DOGFOOD_TREE_ROOT", "local"),
            "launcher": os.environ.get("DOGFOOD_LAUNCHER") or os.environ.get("USER", "unknown"),
            "policy_owner": os.environ.get("DOGFOOD_POLICY_OWNER", "local-test-owner"),
            "epoch": os.environ.get("DOGFOOD_EPOCH", "0")}


def report(reason: str, harness: str = "codex", event: object = None, timeout: float = 1.0) -> str:
    """Returns where the refusal went: "enforcer", "spool" or "lost" (never raises)."""
    try:
        row = refusal(reason, harness, event)
    except BaseException:
        return "lost"
    url = os.environ.get(ENV_URL, "").rstrip("/")
    if url:
        try:
            sent = row
            if os.environ.get("DOGFOOD_AGENT_CREDENTIAL"):
                # C3 (25 Nov): with identity on the enforcer chains only credentialed refusals.
                from toolkit.identity.credential import attach
                sent = {**row, "agent_credential": attach(row, f"enforcer:{row['tree_root']}")}
            req = urllib.request.Request(url + "/hook-refusal", data=json.dumps(sent).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req, timeout=timeout) as response:
                if response.status == 200 and json.loads(response.read() or b"{}").get("recorded"):
                    return "enforcer"
        except BaseException:
            pass
    try:
        with open(spool_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        return "spool"
    except BaseException:
        return "lost"
