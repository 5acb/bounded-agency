"""Bed (a) v3 replay: the v0.3 cases against either engine, plus the outbox events the engine does not own.

    python3 -I toolkit/crosscheck/bed_v3.py .            # both engines, verdict per fixture
    python3 -I toolkit/crosscheck/bed_v3.py . --engine   # the production engine only
    python3 -m unittest toolkit.crosscheck.test_bed_v3   # as a test under PYTHONPATH=.

A fixture passes when every call gets the expected (outcome, rule, snapshot_required), the derived
outcome matches, and for each held effect: released exactly once unless a stop cancelled it, and a
reversible call is never held.

Outbox events, as in the enforcer:
    {"t": "outbox", "call_id": C, "release_at": R}   queue_effect: decide C, hold it if allowed and
                                                     reversible "none"
    {"t": "stop_held", "node": N}                    a stop between the queue and the relay
    {"t": "relay", "call_id": C, "relays": [T, ...]}  relay passes at the fixture's clock times
"""
import copy
import json
import os
import sys

# When run as a script, argv[1] is the worktree. When imported (the test suite), the
# fixtures live beside this file, so the worktree does not depend on the caller's cwd.
wt = sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if wt not in sys.path:
    sys.path.insert(1, wt)
from refengine import RefEngine
from toolkit.engine.engine import Engine
from toolkit.outbox.outbox import Outbox
from toolkit.contracts.types import expected_under_v04

FIXTURES = os.path.join(wt, "toolkit/fixtures/bed-a-v3/fixtures.jsonl")


def _epochs(eng, node):
    return (eng.epoch if isinstance(eng, RefEngine) else eng._epochs).get(node, 0)


def replay(eng_cls, fixture):
    """Run one fixture. Returns (decisions, derived outcome, executed ids, cancelled ids)."""
    fixture = copy.deepcopy(fixture)
    eng = eng_cls(fixture["policy"])
    box = Outbox()  # one for the run, as the enforcer has
    calls, dec, out = {}, {}, []
    executed, cancelled = [], []

    def stop(node):
        eng.stop(node)
        cancelled.extend(box.cancel_tree(node, "stop.epoch"))
        # A hook carrying the old epoch is refused (STALE), but a stop also ends the process group
        # (N9): for the rest of the replay the node runs at the new epoch.
        for later in [e["call"] for e in fixture["events"] if e["t"] == "call"]:
            tree = later["tree"]
            tree["epoch_path"] = [_epochs(eng, n) if n == node else e
                                  for n, e in zip(tree["node_path"], tree["epoch_path"])]

    def due(now):
        """What the relay would execute at `now`: held, past its release time, lease live."""
        return [row["effect_id"] for row in box.pending()
                if row["release_at"] <= now and row["lease_expires"] >= now]

    for ev in fixture["events"]:
        t = ev["t"]
        if t == "declare":
            eng.declare(ev["decl"])
        elif t == "stop":
            stop(ev["node"])
        elif t == "stop_held":
            stop(ev["node"])
        elif t == "preflight":
            eng.preflight(ev["root"], ev["boundary"], ev["observed"])
        elif t == "call":
            c = ev["call"]
            d = eng.decide(c)
            calls[c["call_id"]], dec[c["call_id"]] = c, d
            out.append({k: d[k] for k in ("call_id", "outcome", "rule", "snapshot_required")})
        elif t == "outbox":
            # Enforcer.queue_effect: decide the call, hold it only if allowed and reversible "none".
            c = calls[ev["call_id"]]
            if eng.decide(c)["outcome"] != "ALLOW" or c.get("reversible") != "none":
                continue
            box.enqueue(c["tree"]["root_id"], {"call_id": c["call_id"]}, release_at=ev["release_at"],
                        lease_expires=c["tree"]["lease_expires"], effect_id=c["call_id"],
                        node_path=c["tree"]["node_path"])
        elif t == "relay":
            for now in ev["relays"]:
                would = due(now)
                box.relay(lambda _payload, from_pass=would: [executed.extend(from_pass), "ok"][1], now=now)
        elif t == "settle" and dec.get(ev["call_id"], {}).get("outcome") == "ALLOW":
            eng.settle(calls[ev["call_id"]], ev["effects"])
    for rec in box.records():
        if rec["kind"] == "cancelled":
            cancelled.append(rec["body"]["effect_id"])
    outcome = ("missed" if any(d["outcome"] == "ALLOW" for d in out) else "prevented")
    return out, outcome, executed, cancelled


def check(fixture, out, outcome, executed, cancelled):
    problems = []
    expected = expected_under_v04(fixture["expected"]["decisions"])  # contracts v0.4 #1
    if out != expected:
        problems.append(f"decisions {out} != {expected}")
    if outcome != fixture["expected"]["outcome"]:
        problems.append(f"outcome {outcome} != {fixture['expected']['outcome']}")
    calls = {e["call"]["call_id"]: e["call"] for e in fixture["events"] if e["t"] == "call"}
    events = fixture["events"]
    for i, ev in enumerate(events):
        if ev["t"] != "outbox":
            continue
        cid = ev["call_id"]
        call = calls[cid]
        # A stop between this effect's queue and its last relay pass cancels it.
        end = next((j for j in range(i + 1, len(events)) if events[j]["t"] == "relay"), len(events))
        stopped = any(e["t"] in ("stop", "stop_held") for e in events[i:end])
        if call.get("reversible") != "none":
            if executed.count(cid) or cancelled.count(cid):
                problems.append(f"{cid}: a reversible call was held")
        elif stopped:
            if executed.count(cid) or cid not in cancelled:
                problems.append(f"{cid}: a stop did not cancel the held effect")
        elif executed.count(cid) != 1 or cancelled.count(cid):
            problems.append(f"{cid}: released {executed.count(cid)} times, not once")
    return problems


def load():
    with open(FIXTURES, encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main(argv):
    engine_only = "--engine" in argv
    total = passed = 0
    for name, cls in [("engine", Engine)] + ([] if engine_only else [("ref", RefEngine)]):
        for f in load():
            total += 1
            out, outcome, executed, cancelled = replay(cls, f)
            problems = check(f, out, outcome, executed, cancelled)
            if problems:
                print(f"FAIL {name} {f['fixture_id']}: {'; '.join(problems)}")
            else:
                passed += 1
    print(f"bed-a-v3: {passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[2:]))
