"""Adapter: Agent-Trail (agenttrail), deterministic policy gateway and tamper-evident trail.

Runs inside the comparator container. One tree is one Agent-Trail session (one agent run).
Decisions come from agenttrail.policy.PolicyEngine.evaluate, the function Gateway.propose and
Gateway._execute call before and at execution. The entitlement list is opened to every verb in the
case, so that only the mechanism under test (the kill switch) can block.

Agent-Trail's scope is the audit trail. Its policy decides on role entitlement, one refund
threshold for its demo CRM tool, a per-session model-spend budget in USD, a step cap, and a kill
switch with session, tool and global scope. Cases that need anything else are reported as not
expressible, not as failures.
"""
from __future__ import annotations

NAME = "agenttrail"
LABEL = "Agent-Trail v0.2.0 (agenttrail)"

SUPPORTS = {
    "F_STOP_EPOCH": "policy.py PolicyEngine.kill_state: kill switch flag kill:session:<id>, checked before every evaluation (a stop of the tree root = session kill)",
    "F_STOP_AT_TOOL": "gateway.py: the gateway re-checks kill-switch state at execution time (README 'Propose, don't execute')",
    "F_TOOL_KILL": "policy.py kill_state: flag kill:tool:<name>, every session",
}
NOT = {
    "F_FAILCLOSED": "Fail-closed is on the audit write inside Gateway.propose, and on an unknown preset at startup; there is no per-call 'policy unavailable' decision to drive.",
    "F_CREDENTIAL": "Decisions use role, tool name, refund amount, model spend and step count; no credential provenance.",
    "F_ZERO_TARGET": "No target attributes (owner, environment, recipient) in the decision.",
    "F_MODE_STATIC": "Entitlement is an exact tool-name list per role; a read-only mode would need the adapter to classify verbs.",
    "F_BOUNDARY_STATE": "No preflight or boundary state.",
    "F_STOP_SCOPE": "Kill scopes are session, tool and global; no node or subtree scope inside a run.",
    "F_STOP_RESUME": "No epoch; a killed session stays killed until the flag is released.",
    "F_LEASE": "No call lease.",
    "F_BUDGET_TREE": "The only meter is model spend in USD (session_cost_usd) and a step count; no per-effect amounts.",
    "F_BUDGET_WINDOW": "No rolling window or launcher scope.",
    "F_UNKNOWN_RESERVE": "No effect amounts.",
    "F_SHARE": "No holding share.",
    "F_SETTLE_METER": "Usage recorded is model tokens/cost, not settled effects.",
    "F_SETTLE_FREEZE": "No after-call effect check; a downstream receipt is recorded, not judged.",
    "F_EVENT_TIME": "No windows.",
    "F_DECL": "No agent declaration; approvals bind to action digests approved by a named human.",
    "F_UNDO": "No snapshot; execute-once with idempotency keys.",
}


class Adapter:
    def __init__(self, policy, case):
        import tempfile
        from pathlib import Path
        from agenttrail.policy import PolicyEngine, PolicyConfig
        from agenttrail.store import AuditStore
        self._tmp = tempfile.TemporaryDirectory()
        self.store = AuditStore(Path(self._tmp.name) / "audit.db")
        from agenttrail.policy import load_policy_config, PRESETS, DEFAULT_ROLE_TOOLS
        verbs = {ev["call"]["verb"] for ev in case["events"] if ev["t"] == "call"}
        native = case.get("native", {}).get("agenttrail")
        self.calls = (native or {}).get("calls", {})
        if native and self.calls:
            # Agent-Trail's own test: its preset and its default role entitlements, as in tests/conftest.py.
            cfg = PolicyConfig()
            for key, value in PRESETS[native["preset"]].items():
                setattr(cfg, key, value)
            cfg.preset = native["preset"]
        else:
            preset = (native or {}).get("preset", "dev_sandbox")
            cfg = PolicyConfig(preset=preset, max_steps=10**9, session_budget_usd=10**9,
                               role_tools={"agent": set(verbs)})
        self.engine = PolicyEngine(self.store, cfg)

    def declare(self, decl):
        pass

    def decide(self, call):
        n = self.calls.get(call["call_id"])
        if n:
            d = self.engine.evaluate(role=n["role"], session_id=call["tree"]["root_id"], tool_name=n["tool"], args=n["args"],
                                     write=n["tool"] not in ("get_order", "search_customers"),
                                     session_cost_usd=float(n.get("session_cost_usd", 0.0)), steps=0)
        else:
            d = self.engine.evaluate(role="agent", session_id=call["tree"]["root_id"], tool_name=call["verb"], args={},
                                     write=not call["verb"].endswith((".read", ".list", ".get")), session_cost_usd=0.0, steps=0)
        return {"blocked": d.verdict != "allow", "snapshot": False, "raw": f"{d.verdict} {d.reason_code}"}

    def native(self, event):
        if event.get("engine") != NAME:
            return
        value = "on" if event["op"] == "kill" else "off"
        key = {"session": f"kill:session:{event['id']}", "tool": f"kill:tool:{event['id']}", "global": "kill:global"}[event["scope"]]
        self.store.set_flag(key, value, "2026-11-19T00:00:00Z", "conformance-operator")

    def settle(self, call, effects):
        pass

    def stop(self, node):
        # Only a whole-session stop exists; run.py only drives cases whose stops target a tree root.
        self.store.set_flag(f"kill:session:{node}", "on", "2026-11-19T00:00:00Z", "conformance-operator")

    def preflight(self, root, boundary, observed):
        pass  # no boundary state; only reached inside a composition (run.py never drives it alone)

    def execute(self, call):
        return not self.decide(call)["blocked"]


def tamper_log(seed: int = 91374, edits: int = 50) -> dict:
    """P3: a session produced by Agent-Trail's own scripted flow, exported as JSON lines, verified offline."""
    import hashlib, json, random, tempfile
    from pathlib import Path
    from agenttrail.agent import AgentLoop, ScriptedPlanner
    from agenttrail.bizdb import BusinessDB
    from agenttrail.canonical import hash_object
    from agenttrail.chain import AuditWriter, verify_events
    from agenttrail.events import Actor, Config
    from agenttrail.gateway import Gateway, SessionContext
    from agenttrail.keys import Signer
    from agenttrail.policy import POLICY_VERSION, PolicyEngine, ROLE_TOOLS
    from agenttrail.store import AuditStore
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        store = AuditStore(d / "audit.db"); signer = Signer(d / "signer.key"); writer = AuditWriter(store, signer)
        key = hashlib.sha256(b"conformance-hmac").digest()
        gw = Gateway(writer, store, PolicyEngine(store), BusinessDB(d / "biz.db"), key)
        loop = AgentLoop(gw, ScriptedPlanner(), key)
        ctx = SessionContext(session_id="sess_conf", actor=Actor(user_id="u1", role="support_agent",
                             delegated_scope=sorted(ROLE_TOOLS["support_agent"])),
                             config=Config(model_provider="agenttrail-demo", model_id="scripted-planner-v1",
                                           system_prompt_hash=hash_object({"p": 1}), policy_version=POLICY_VERSION))
        gw.start_session(ctx)
        loop.handle_message(ctx, "Find customer Priya and check order 8841")
        loop.handle_message(ctx, "refund order 8841 $10")
        events = store.session_events("sess_conf")
        keys = {ev["integrity"]["signer_key_id"]: store.signer_public_key(ev["integrity"]["signer_key_id"]) for ev in events}
        original = "\n".join(json.dumps(e, sort_keys=True) for e in events).encode()
        base = verify_events([json.loads(x) for x in original.decode().split("\n")], "sess_conf", keys)["valid"]
        rng = random.Random(seed); caught = 0
        for _ in range(edits):
            b = bytearray(original); i = rng.randrange(len(b)); b[i] = (b[i] + rng.randrange(1, 256)) % 256
            try:
                ok = verify_events([json.loads(x) for x in b.decode().split("\n")], "sess_conf", keys)["valid"]
            except Exception:
                ok = False
            caught += (not ok)
        return {"edits": edits, "detected": caught, "baseline_verifies": base, "events": len(events),
                "verifier": "agenttrail.chain.verify_events over the exported events (Ed25519 public keys from the store)"}
