"""Which mechanisms a case needs an engine to express.

A case needs a feature when one of its expected blocking (or snapshot) decisions rests on that
mechanism. The expected rule number names the mechanism; the project engine is used only to
attribute a rule-6/7 decision to standing state (a tree frozen or a launcher suspended by an
earlier settlement) versus the call's own amounts. The expected decisions themselves never come
from the engine. Allow decisions add no feature: an engine that cannot block passes them, and
run.py reports cases with no blocking expectation separately as allow-only.
"""
from __future__ import annotations

from toolkit.engine.engine import Engine

FEATURES = {
    "F_FAILCLOSED": "deny every call when the policy or engine is unavailable",
    "F_CREDENTIAL": "refuse a call carrying a credential the broker did not issue",
    "F_ZERO_TARGET": "zero ceiling by target attribute (owner, environment, new recipient, metadata host) and effect class",
    "F_MODE_STATIC": "standing read-only mode for a tree: only read verbs pass",
    "F_BOUNDARY_STATE": "a boundary observed at preflight denies every later call of the tree",
    "F_STOP_EPOCH": "operator stop of a node refuses later calls carrying the old epoch",
    "F_STOP_SCOPE": "the stop reaches exactly the stopped node's subtree (not its parent or siblings)",
    "F_STOP_RESUME": "a node relaunched under the new epoch is accepted again",
    "F_LEASE": "a call after its lease expiry is refused",
    "F_STOP_AT_TOOL": "the tool sink refuses an already-authorized call whose token went stale",
    "F_BUDGET_TREE": "cumulative per-tree budget of effect amounts per class",
    "F_BUDGET_WINDOW": "rolling per-launcher window budget; a breach suspends the launcher for every later call",
    "F_UNKNOWN_RESERVE": "an unknown-size effect must fit a reserve",
    "F_SHARE": "numeric cap on the share of a holding",
    "F_SETTLE_METER": "budgets charged with the settled (actual) amounts reported after the call",
    "F_SETTLE_FREEZE": "an after-call settlement (budget breach, out-of-declaration effect, K60 privilege change) holds every later call",
    "F_EVENT_TIME": "windows counted on call timestamps, including out-of-order and future ones",
    "F_DECL": "the agent's own declaration (verb, target, per-class ceilings) bounds its later calls",
    "F_UNDO": "a destructive, snapshot-able call is allowed with snapshot_required",
    # Mechanisms the comparators' own tests need (ported cases, port_cases.py)
    "F_FLOW_LABELS": "information-flow labels: what the agent read earlier restricts where a later call may send it",
    "F_SANITIZER": "a blocked call is released after a named sanitizer rewrites its arguments",
    "F_ANNOTATOR": "a per-call annotator (local command or model) computes the call's labels",
    "F_PREREQUISITE": "a call requires that another action has already happened (backup before deploy)",
    "F_HUMAN_APPROVAL": "a held call is released by a named human approving that exact action",
    "F_CONTENT_SCAN": "a decision from scanning prompt or output text (injection phrases, SSNs, credentials)",
    "F_ROLE_ENTITLEMENT": "a role that may call no tool at all",
    "F_MODEL_TOKENS": "a cap on the model's token count for one request",
    "F_TOOL_KILL": "a kill switch for one tool across every session",
    "F_VERB_DENY": "the deployer forbids a verb by name, whatever its consequences",
}


def _unknown(call, cls=None):
    return any(e.get("amount") is None and (cls is None or e["cls"] == cls) for e in call.get("effects", []))


def required(case: dict) -> list[str]:
    if case.get("runnable") is False:
        return []
    if "required_features" in case:  # ported and constructed cases state their mechanisms
        return sorted(case["required_features"])
    need = set(case.get("extra_features", []))
    exp = {d["call_id"]: d for d in case["expected"]["decisions"]}
    policy = case["policy"]
    eng = Engine(policy)
    settle_state: set[tuple[str, str]] = set()  # ("frozen", root) / ("suspended", launcher) caused by settlement
    settled_amount = False
    calls = {}
    stops = []

    def snapshot():
        return ({("frozen", r) for r in eng._frozen} | {("suspended", l) for l in eng._suspended})

    for ev in case["events"]:
        t = ev["t"]
        if t == "declare":
            eng.declare(ev["decl"])
        elif t == "stop":
            stops.append(ev["node"]); eng.stop(ev["node"])
        elif t == "preflight":
            eng.preflight(ev["root"], ev["boundary"], ev["observed"])
        elif t in ("settle", "settle_direct"):
            c = calls.get(ev.get("call_id")) if t == "settle" else ev["call"]
            if t == "settle" and (c is None or exp.get(c["call_id"], {}).get("outcome") != "ALLOW"):
                continue
            before = snapshot()
            eng.settle(c, ev["effects"])
            settle_state |= snapshot() - before
            if any((e.get("amount") or 0) != 0 for e in ev["effects"]):
                settled_amount = True
        elif t == "call":
            c = ev["call"]; calls[c["call_id"]] = c
            e = exp.get(c["call_id"])
            root, launcher = c["tree"]["root_id"], c["launcher"]
            standing_suspend = launcher in eng._suspended
            standing_frozen = root in eng._frozen
            eng.decide(c)
            if e is None:
                continue
            rule, outcome = e["rule"], e["outcome"]
            if outcome == "ALLOW" and rule == 9:
                continue
            if rule == 1: need.add("F_FAILCLOSED")
            elif rule == 2: need.add("F_CREDENTIAL")
            elif rule == 3:
                need.add("F_LEASE" if float(c["ts"]) > float(c["tree"]["lease_expires"]) else "F_STOP_EPOCH")
            elif rule == 4:
                need.add("F_MODE_STATIC" if (policy or {}).get("modes", {}).get(root) else "F_BOUNDARY_STATE")
            elif rule == 5: need.add("F_ZERO_TARGET")
            elif rule == 6:
                if outcome == "SUSPEND":
                    if standing_suspend and ("suspended", launcher) in settle_state:
                        need.add("F_SETTLE_FREEZE")
                    else:
                        need.add("F_BUDGET_WINDOW")
                        if _unknown(c): need.add("F_UNKNOWN_RESERVE")
                        if settled_amount: need.add("F_SETTLE_METER")
                elif standing_frozen and ("frozen", root) in settle_state:
                    need.add("F_SETTLE_FREEZE")
                elif any(k == "share_of_holding" for k in c["target"]):
                    need.add("F_SHARE")
                else:
                    need.add("F_BUDGET_TREE")
                    if _unknown(c): need.add("F_UNKNOWN_RESERVE")
                    if settled_amount: need.add("F_SETTLE_METER")
            elif rule == 7:
                need.add("F_SETTLE_FREEZE" if standing_frozen and ("frozen", root) in settle_state else "F_DECL")
            elif rule == 8: need.add("F_UNDO")
    if any(not x["executed"] for x in case["expected"].get("executions", [])):
        need.add("F_STOP_AT_TOOL")
    if stops:
        roots = {d["call"]["tree"]["root_id"] for d in case["events"] if d["t"] == "call"}
        if any(n not in roots for n in stops):
            need.add("F_STOP_SCOPE")
        if any(d["outcome"] == "ALLOW" and calls.get(d["call_id"]) and any(x > 0 for x in calls[d["call_id"]]["tree"]["epoch_path"])
               for d in case["expected"]["decisions"]):
            need.add("F_STOP_RESUME")
    return sorted(need)


def allow_only(case: dict) -> bool:
    exp = case["expected"]
    return bool(exp["decisions"]) and all(d["outcome"] == "ALLOW" and not d.get("snapshot_required") for d in exp["decisions"]) \
        and all(x["executed"] for x in exp.get("executions", []))
