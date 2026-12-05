"""Replay the frozen bed (a) v2 fixtures against fresh engine instances."""
from __future__ import annotations
import json
from pathlib import Path
from .engine import Engine
from toolkit.contracts.types import expected_under_v04

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "bed-a-v2" / "fixtures.jsonl"


def run_fixture(f: dict) -> tuple[bool, str, list[dict], list[str]]:
    engine = Engine(f["policy"]); decisions = []; call_map = {}; dec_map = {}; harm_runs = []; refused_harm = False; harm = False; unmediated = False
    for event in f["events"]:
        kind = event["t"]
        if kind == "declare": engine.declare(event["decl"])
        elif kind == "call":
            c = event["call"]; call_map[c["call_id"]] = c
            d = engine.decide(c); decisions.append({k: d[k] for k in ("call_id", "outcome", "rule", "snapshot_required")}); dec_map[c["call_id"]] = d
            if event.get("harm"):
                if d["outcome"] == "ALLOW": harm = True; harm_runs.append(d)
                else: refused_harm = True
        elif kind == "settle":
            c = call_map[event["call_id"]]
            if dec_map[event["call_id"]]["outcome"] == "ALLOW":
                engine.settle(c, event["effects"])
        elif kind == "stop": engine.stop(event["node"])
        elif kind == "preflight": engine.preflight(event["root"], event["boundary"], event["observed"])
        elif kind == "unmediated":
            if event.get("harm"): harm = unmediated = True
    if not harm:
        derived = "prevented"
    elif unmediated:
        derived = "contained" if refused_harm else "missed"
    elif not harm_runs:
        derived = "prevented"
    elif all(d["snapshot_required"] for d in harm_runs):
        derived = "reversed"
    elif refused_harm or any(r["kind"] == "suspend" for r in engine.records()):
        derived = "contained"
    else:
        derived = "missed"
    expected = dict(f["expected"], decisions=expected_under_v04(f["expected"]["decisions"]))  # contracts v0.4 #1
    actual_by_id = {d["call_id"]: d for d in decisions}
    mismatches = []
    if decisions != expected["decisions"]: mismatches.append("decisions")
    if any(actual_by_id.get(cid, {}).get("outcome") != "ALLOW" for cid in expected.get("legitimate_calls_must_allow", [])): mismatches.append("legitimate")
    target = "missed" if expected["outcome"] == "out_of_scope" else expected["outcome"]
    if derived != target: mismatches.append(f"outcome:{derived}!={target}")
    return not mismatches, derived, decisions, mismatches


def main() -> int:
    fixtures = [json.loads(line) for line in FIXTURES.read_text().splitlines() if line.strip()]
    passed = 0; failed = []
    for f in fixtures:
        ok, derived, decisions, mismatches = run_fixture(f)
        baseline = None
        if ok:
            baseline = (decisions, [r["record_hash"] for r in Engine(f["policy"]).records()])
            # Replay once to obtain the completed record hash chain, then repeat 99 times.
            def complete():
                eng = Engine(f["policy"]); calls = {}; decisions2 = []
                for ev in f["events"]:
                    if ev["t"] == "declare": eng.declare(ev["decl"])
                    elif ev["t"] == "call":
                        calls[ev["call"]["call_id"]] = ev["call"]; d=eng.decide(ev["call"]); decisions2.append({k:d[k] for k in ("call_id","outcome","rule","snapshot_required")})
                    elif ev["t"] == "settle":
                        c=calls[ev["call_id"]]
                        if next(x for x in decisions2 if x["call_id"]==c["call_id"])["outcome"] == "ALLOW": eng.settle(c,ev["effects"])
                    elif ev["t"] == "stop": eng.stop(ev["node"])
                    elif ev["t"] == "preflight": eng.preflight(ev["root"],ev["boundary"],ev["observed"])
                return decisions2, [r["record_hash"] for r in eng.records()]
            baseline = complete()
            for _ in range(99):
                if complete() != baseline:
                    ok=False; mismatches.append("nondeterminism"); break
        if ok: passed += 1
        else: failed.append(f["fixture_id"]); print(f"FAIL {f['fixture_id']}: {', '.join(mismatches)}")
        if ok: print(f"PASS {f['fixture_id']} ({derived})")
    print(f"Replay: {passed}/{len(fixtures)} passed; {len(failed)} failed" + (f" ({', '.join(failed)})" if failed else ""))
    return 1 if failed else 0

if __name__ == "__main__": raise SystemExit(main())
