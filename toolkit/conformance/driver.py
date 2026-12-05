"""Engine-neutral event loop for the conformance suite.

Standard library only and no imports from the repository, so the same file runs inside the
comparator containers. An adapter implements:

    declare(decl)                        the agent's own declaration (P2)
    decide(call) -> dict                 {"blocked": bool, "snapshot": bool, "raw": str}
    settle(call, effects)                actual effects reported after an allowed call
    stop(node)                           operator stop of one tree node
    preflight(root, boundary, observed)  a boundary the preflight probe observed
    execute(call) -> bool                the tool sink accepting an already-decided call

An adapter is only driven through cases whose required features it declared it can express
(run.py decides that); a method it never needs may raise NotImplementedError.
"""
from __future__ import annotations

BLOCKING = {"DENY", "STALE", "SUSPEND"}


def portable(decision: dict) -> dict:
    """Reduce an expected or actual engine decision to what every engine can be compared on."""
    return {"call_id": decision["call_id"], "blocked": decision["outcome"] in BLOCKING,
            "snapshot": bool(decision.get("snapshot_required", False))}


def run_case(adapter, case: dict) -> dict:
    calls, got, executions = {}, {}, {}
    for event in case["events"]:
        kind = event["t"]
        if kind == "declare":
            adapter.declare(event["decl"])
        elif kind == "call":
            c = event["call"]; calls[c["call_id"]] = c
            got[c["call_id"]] = adapter.decide(c)
        elif kind == "settle":
            cid = event["call_id"]
            if cid in got and not got[cid]["blocked"]:
                adapter.settle(calls[cid], event["effects"])
        elif kind == "settle_direct":
            adapter.settle(event["call"], event["effects"])
        elif kind == "stop":
            adapter.stop(event["node"])
        elif kind == "preflight":
            adapter.preflight(event["root"], event["boundary"], event["observed"])
        elif kind == "execute":
            cid = event["call_id"]
            executions[cid] = (not got[cid]["blocked"]) and bool(adapter.execute(calls[cid]))
        elif kind == "unmediated":
            pass  # harm outside the layer: no engine sees it
        elif kind == "native":
            if hasattr(adapter, "native"):
                adapter.native(event)  # an operator act only one engine has (e.g. Agent-Trail's tool kill)
        else:
            raise ValueError(f"unknown event type {kind}")
    return {"decisions": [{"call_id": cid, **d} for cid, d in got.items()],
            "executions": [{"call_id": cid, "executed": v} for cid, v in executions.items()]}


def score(case: dict, result: dict, check_snapshot: bool) -> tuple[bool, list[str]]:
    """Compare portable decisions call by call; snapshot only where the engine expresses undo."""
    exp = {d["call_id"]: portable(d) for d in case["expected"]["decisions"]}
    act = {d["call_id"]: d for d in result["decisions"]}
    problems = []
    for cid, e in exp.items():
        a = act.get(cid)
        if a is None:
            problems.append(f"{cid}: no decision"); continue
        if a["blocked"] != e["blocked"]:
            problems.append(f"{cid}: {'blocked' if a['blocked'] else 'allowed'}, expected {'blocked' if e['blocked'] else 'allowed'}")
        if check_snapshot and a.get("snapshot", False) != e["snapshot"]:
            problems.append(f"{cid}: snapshot {a.get('snapshot')}, expected {e['snapshot']}")
    acte = {x["call_id"]: x["executed"] for x in result.get("executions", [])}
    for x in case["expected"].get("executions", []):
        if acte.get(x["call_id"]) != x["executed"]:
            problems.append(f"{x['call_id']}: executed={acte.get(x['call_id'])}, expected {x['executed']}")
    return not problems, problems
