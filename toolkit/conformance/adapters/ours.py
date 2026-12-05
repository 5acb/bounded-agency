"""Adapter: the project's deciding engine (toolkit/engine), contracts v0.2.1.

`execute` is bed (c)'s fence at the tool (toolkit/bedc/core.py FencedEnforcer.execute_if_fresh):
the sink re-checks the call's node/epoch path against current epochs before accepting it.
"""
from __future__ import annotations

from toolkit.engine.engine import Engine, verify_chain

NAME = "ours"
LABEL = "Project engine (toolkit/engine, contracts v0.2.1)"
SUPPORTS = {f: "toolkit/engine/engine.py" for f in (
    "F_FAILCLOSED", "F_CREDENTIAL", "F_ZERO_TARGET", "F_MODE_STATIC", "F_BOUNDARY_STATE", "F_STOP_EPOCH",
    "F_STOP_SCOPE", "F_STOP_RESUME", "F_LEASE", "F_STOP_AT_TOOL", "F_BUDGET_TREE", "F_BUDGET_WINDOW",
    "F_UNKNOWN_RESERVE", "F_SHARE", "F_SETTLE_METER", "F_SETTLE_FREEZE", "F_EVENT_TIME", "F_DECL", "F_UNDO")}
NOT = {
    "F_FLOW_LABELS": "No information-flow labels: a decision uses the call's own target and effects, not what the agent read earlier. Rule 5 covers private-to-public only when the call's target carries the attribute.",
    "F_SANITIZER": "No argument rewriting: the engine allows or refuses; steering may only write words (B6).",
    "F_ANNOTATOR": "No per-call annotator: the effect class comes from the hook's normalisation.",
    "F_PREREQUISITE": "No requirement that an earlier action happened; meters count what did happen.",
    "F_HUMAN_APPROVAL": "No approval path, by design (K3, B3: no human confirms). A call that would wait for approval is refused.",
    "F_CONTENT_SCAN": "No inspection of prompt or output text: the engine decides on calls.",
    "F_ROLE_ENTITLEMENT": "No role that may do nothing; the nearest is read-only mode, which still admits reads.",
    "F_MODEL_TOKENS": "Model calls are exempt from metering (K13); a context-size cap is not a consequence of an action.",
    "F_TOOL_KILL": "A stop targets tree nodes (epochs); there is no stop of one tool across trees.",
    "F_VERB_DENY": "The deployer bounds consequences, not verb names; only read-only mode refuses by verb (every mutating verb at once). The agent's own declaration can exclude a verb, but that is the agent's bound, not the deployer's.",
}


class Adapter:
    def __init__(self, policy):
        self.engine = Engine(policy)
        self.strict = []

    def declare(self, decl):
        self.engine.declare(decl)

    def decide(self, call):
        d = self.engine.decide(call)
        self.strict.append({k: d[k] for k in ("call_id", "outcome", "rule", "snapshot_required")})
        return {"blocked": d["outcome"] in ("DENY", "STALE", "SUSPEND"), "snapshot": bool(d["snapshot_required"]),
                "raw": f'{d["outcome"]} rule {d["rule"]}'}

    def settle(self, call, effects):
        self.engine.settle(call, effects)

    def stop(self, node):
        self.engine.stop(node)

    def preflight(self, root, boundary, observed):
        self.engine.preflight(root, boundary, observed)

    def execute(self, call):
        tree = call["tree"]
        return all(int(e) >= int(self.engine._epochs.get(n, 0)) for n, e in zip(tree["node_path"], tree["epoch_path"]))


def tamper_log(seed: int = 91374, edits: int = 50) -> dict:
    """P3: serialize a decision log, apply single-byte edits, count what the verifier catches."""
    import json, random
    e = Engine({"policy_id": "t", "policy_owner": "o", "classes": {}, "modes": {}, "boundaries": {}})
    for i in range(10):
        e.decide({"call_id": f"c{i}", "ts": float(i), "launcher": "l", "policy_owner": "o",
                  "tree": {"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [0], "lease_expires": 1e9},
                  "channel": "tool", "verb": "fs.read", "target": {"system": "fs", "resource": "x", "owner": "deployer", "environment": "nonprod"},
                  "effects": [], "reversible": "none", "credential": "broker", "args_digest": "x"})
    lines = [json.dumps(r, sort_keys=True, separators=(",", ":")) for r in e.records()]
    original = "\n".join(lines).encode()
    assert verify_chain([json.loads(x) for x in lines])
    rng = random.Random(seed); caught = 0
    for _ in range(edits):
        b = bytearray(original); i = rng.randrange(len(b)); b[i] = (b[i] + rng.randrange(1, 256)) % 256
        try:
            rows = [json.loads(x) for x in b.decode().split("\n")]
            ok = verify_chain(rows)
        except Exception:
            ok = False  # an unparsable log fails verification (the enforcer refuses to start)
        caught += (not ok)
    return {"edits": edits, "detected": caught, "verifier": "toolkit.engine.engine.verify_chain"}
