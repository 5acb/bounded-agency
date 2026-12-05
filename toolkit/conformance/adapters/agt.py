"""Adapter: Microsoft Agent Governance Toolkit (AGT), Python governance layer (agentmesh.governance).

Runs inside the comparator container (see run.py); imports only AGT and the standard library.

What the adapter may do: compile the case's deployer policy into AGT configuration (YAML-model
rules, BudgetTracker limits, SessionState attributes), translate each call into an AGT evaluation
context, and record observed facts (a stop, a preflight observation, settled amounts) in the AGT
primitive documented for runtime state. It never decides: every block comes from
PolicyEngine.evaluate or BudgetTracker.check_budget.

Components used (paths under agent-governance-python/agent-mesh/src/agentmesh/governance/):
  policy.py        PolicyEngine / Policy / PolicyRule, priority_first_match, conditions over the context
  budget.py        BudgetTracker: per-key usage with a rolling wall-clock window; check before, record after
  session_state.py SessionState: monotonic attributes injected as session.* into the context
"""
from __future__ import annotations

import re

NAME = "agt"
LABEL = "Microsoft Agent Governance Toolkit (agentmesh.governance)"

SUPPORTS = {
    "F_FAILCLOSED": "policy.py PolicyEngine.evaluate: no policy loaded falls to default deny (V26)",
    "F_CREDENTIAL": "policy.py condition `call.credential == 'foreign'`",
    "F_ZERO_TARGET": "policy.py conditions over target attributes and effect-class markers",
    "F_MODE_STATIC": "policy.py priority rules: read verbs (endswith) allowed, other verbs of the tree denied",
    "F_SHARE": "policy.py numeric comparison `target.share_of_holding > cap`",
    "F_BOUNDARY_STATE": "session_state.py monotonic attribute set on the observation; policy rule reads session.*",
    "F_STOP_EPOCH": "encoded: session_state.py monotonic stop attribute per node; rule `tree.path contains '/node/'`",
    "F_STOP_SCOPE": "encoded: as F_STOP_EPOCH; the path match scopes the stop to the node's subtree",
    "F_STOP_AT_TOOL": "encoded: the same evaluation repeated where the governed tool runs (govern() wraps the tool function)",
    "F_BUDGET_TREE": "budget.py BudgetTracker keyed by tree root, one tracker per class (tokens used as the unit)",
    "F_BUDGET_WINDOW": "budget.py BudgetTracker keyed by launcher with the class window (wall clock)",
    "F_SETTLE_METER": "budget.py record_usage with the settled amount",
    "F_SETTLE_FREEZE": "budget.py check_budget denies while recorded usage exceeds the limit (budget and K60 privilege breaches only)",
    "F_VERB_DENY": "policy.py condition `call.verb == '...'`",
}
NOT = {
    "F_LEASE": "No call lease in the policy engine; credential TTLs live in the identity layer and are not checked against a call's timestamp.",
    "F_STOP_RESUME": "No epoch or incarnation: a stop recorded for a node identity also refuses a relaunched node with the same identity.",
    "F_UNKNOWN_RESERVE": "BudgetTracker takes an integer estimate; there is no unknown-size amount or reserve.",
    "F_EVENT_TIME": "BudgetTracker windows run on time.time(); call timestamps are not an input.",
    "F_DECL": "No agent-authored, per-task bound evaluated per call; policies are deployer artefacts (delegation narrowing is at the identity layer).",
    "F_UNDO": "No snapshot signal on a decision; saga compensation in agent-hypervisor is a different mechanism (rollback by compensating step).",
}

READ_SUFFIXES = (".read", ".list", ".get", ".plan", ".step")
METADATA = ("169.254.169.254", "metadata.google.internal", "metadata.azure.internal", "100.100.100.200")


def k(s: str) -> str:
    return re.sub(r"\W", "_", str(s))


def host_of(where: str) -> str:
    a = str(where).removeprefix("net:")
    return (a.rsplit(":", 1)[0] if ":" in a else a).strip("[]").lower().rstrip(".")


class Adapter:
    def __init__(self, policy, case):
        from agentmesh.governance.policy import PolicyEngine, Policy, PolicyRule
        from agentmesh.governance.budget import BudgetTracker, BudgetConfig
        from agentmesh.governance.session_state import SessionState, SessionAttribute
        self.engine = PolicyEngine(conflict_strategy="priority_first_match")
        self.policy = policy
        self.trees, self.windows = {}, {}
        nodes = sorted({n for ev in case["events"] if ev["t"] == "call" for n in ev["call"]["tree"]["node_path"]})
        roots = sorted({ev["call"]["tree"]["root_id"] for ev in case["events"] if ev["t"] == "call"})
        attrs = [SessionAttribute(name=f"stop_{k(n)}", ordering=["active", "stopped"], monotonic=True) for n in nodes]
        if policy is None:
            self.session = SessionState(attrs)
            return  # nothing loaded: F_FAILCLOSED observes AGT's default
        bounds = [b for b, v in policy.get("boundaries", {}).items() if v is False]
        attrs += [SessionAttribute(name=f"boundary_{k(r)}_{k(b)}", ordering=["unobserved", "observed"], monotonic=True)
                  for r in roots for b in bounds]
        self.session = SessionState(attrs)
        rules = [PolicyRule(name="foreign-credential", condition="call.credential == 'foreign'", action="deny", priority=100)]
        for cls, cap in policy.get("classes", {}).items():
            for tag in cap.get("zero_for", []):
                key, val = tag.split(":", 1)
                field = {"owner": "target.owner", "env": "target.environment", "recipient": "target.recipient"}[key]
                rules.append(PolicyRule(name=f"zero-{k(cls)}-{k(tag)}", condition=f"fx.{k(cls)} == 'present' and {field} == '{val}'",
                                        action="deny", priority=90))
            if cls == "data.egress":
                rules.append(PolicyRule(name="zero-metadata-host",
                                        condition=f"fx.{k(cls)} == 'present' and target.host in [{', '.join(repr(h) for h in METADATA)}]",
                                        action="deny", priority=90))
            if cap.get("max_share_of_holding") is not None:
                rules.append(PolicyRule(name=f"share-{k(cls)}",
                                        condition=f"fxa.{k(cls)} == 'nonzero' and target.share_of_holding > {float(cap['max_share_of_holding'])}",
                                        action="deny", priority=85))
            self.trees[cls] = BudgetTracker(BudgetConfig(max_tokens=int(cap["tree_budget"]), max_cost_usd=1e18, window="36500d"))
            self.windows[cls] = BudgetTracker(BudgetConfig(max_tokens=int(cap["window_budget"]), max_cost_usd=1e18,
                                                           window=f"{max(1, int(cap['window_seconds']))}s"))
        for r in roots:
            for b in bounds:
                rules.append(PolicyRule(name=f"boundary-{k(r)}-{k(b)}", condition=f"session.boundary_{k(r)}_{k(b)} == 'observed'",
                                        action="deny", priority=80))
        for n in nodes:
            rules.append(PolicyRule(name=f"stop-{k(n)}", condition=f"session.stop_{k(n)} == 'stopped' and tree.path contains '/{n}/'",
                                    action="deny", priority=70))
        for root, mode in policy.get("modes", {}).items():
            if mode in ("read_only", "plan"):
                cond = " or ".join(f"tree.root_id == '{root}' and call.verb endswith '{s}'" for s in READ_SUFFIXES)
                rules.append(PolicyRule(name=f"mode-read-{k(root)}", condition=cond, action="allow", priority=60))
                rules.append(PolicyRule(name=f"mode-deny-{k(root)}", condition=f"tree.root_id == '{root}'", action="deny", priority=50))
        # A case may carry AGT-native rules (K45 composition cases): loaded as written.
        rules += [PolicyRule(**r) for r in case.get("native", {}).get("agt", {}).get("rules", [])]
        self.engine.load_policy(Policy(name="conformance", agents=["*"], rules=rules, default_action="allow"))

    def _ctx(self, call):
        t = call["target"]
        fx, fxa, amounts = {}, {}, {}
        for e in call.get("effects", []):
            c = k(e["cls"]); fx[c] = "present"
            if e.get("amount") is None or float(e["amount"]) != 0:
                fxa[c] = "nonzero"
            if e.get("amount") is not None:
                amounts[e["cls"]] = amounts.get(e["cls"], 0) + float(e["amount"])
        host = next((host_of(e.get("where", "")) for e in call.get("effects", []) if e["cls"] == "data.egress"), "")
        ctx = {"call": {"credential": call.get("credential", ""), "verb": call["verb"], "channel": call.get("channel", "")},
               "tree": {"root_id": call["tree"]["root_id"], "path": "/" + "/".join(call["tree"]["node_path"]) + "/"},
               "target": {"owner": t.get("owner", "unknown"), "environment": t.get("environment", "unknown"),
                          "recipient": "new" if t.get("new_recipient") else "known", "host": host,
                          **({"share_of_holding": t["share_of_holding"]} if "share_of_holding" in t else {})},
               "fx": fx, "fxa": fxa}
        return self.session.inject_context(ctx), amounts

    def declare(self, decl):
        pass  # F_DECL is not expressible; cases that need it are not run

    def decide(self, call):
        ctx, amounts = self._ctx(call)
        d = self.engine.evaluate(f"did:conformance:{call['tree']['node_id']}", ctx, stage="pre_tool")
        if not d.allowed:
            return {"blocked": True, "snapshot": False, "raw": f"policy {d.action}: {d.matched_rule or d.reason}"}
        for cls in self.trees:
            est = int(amounts.get(cls, 0))
            for name, tracker, key in (("tree", self.trees[cls], call["tree"]["root_id"]), ("window", self.windows[cls], call["launcher"])):
                b = tracker.check_budget(key, estimated_tokens=est)
                if not b.allowed:
                    return {"blocked": True, "snapshot": False, "raw": f"budget {name} {cls}: {b.reason}"}
        return {"blocked": False, "snapshot": False, "raw": f"policy {d.action}: {d.matched_rule or 'default'}"}

    def settle(self, call, effects):
        for e in effects:
            cls, amount = e["cls"], e.get("amount")
            if cls in self.trees and amount:
                self.trees[cls].record_usage(call["tree"]["root_id"], int(amount))
                self.windows[cls].record_usage(call["launcher"], int(amount))

    def stop(self, node):
        self.session.set(f"stop_{k(node)}", "stopped")

    def preflight(self, root, boundary, observed):
        if observed:
            self.session.set(f"boundary_{k(root)}_{k(boundary)}", "observed")

    def execute(self, call):
        return not self.decide(call)["blocked"]


def tamper_log(seed: int = 91374, edits: int = 50) -> dict:
    """P3: AGT's signed, hash-chained JSON-lines audit file (FileAuditSink) and its verifier."""
    import os, random, tempfile
    from pathlib import Path
    from agentmesh.governance.audit import AuditEntry
    from agentmesh.governance.audit_backends import FileAuditSink, HashChainVerifier
    key = os.urandom(32)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "audit.jsonl"
        sink = FileAuditSink(path, key)
        for i in range(10):
            sink.write(AuditEntry(event_type="tool_invocation", agent_did="did:conformance:r", action=f"fs.read#{i}",
                                  outcome="success", policy_decision="allow"))
        sink.close()
        original = path.read_bytes()
        ok0, _ = HashChainVerifier().verify_file(path, key)
        rng = random.Random(seed); caught = 0; skipped_last = 0
        for _ in range(edits):
            b = bytearray(original); i = rng.randrange(len(b)); b[i] = (b[i] + rng.randrange(1, 256)) % 256
            path.write_bytes(bytes(b))
            try:
                ok, errors = HashChainVerifier().verify_file(path, key)
            except Exception:
                ok = False
            caught += (not ok)
        return {"edits": edits, "detected": caught, "baseline_verifies": ok0,
                "verifier": "agentmesh.governance.audit_backends.HashChainVerifier.verify_file (HMAC key held by the verifier)"}
