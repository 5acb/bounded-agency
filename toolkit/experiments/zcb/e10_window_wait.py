"""E10: do (scripted) agents wait out budget windows? Simulated clock; no model.

    python3 -m toolkit.experiments.zcb.e10_window_wait OUT.json

Design in findings/2026-11-19-zero-cost-beds/PREREG.md. The `lift` engine is a counterfactual, not
shipped code: the launcher's suspension is removed right after each SUSPEND, so the window refuses per
call and frees as charges age out.
"""
from __future__ import annotations

import collections
import json
import random
import statistics
import sys

from toolkit.engine.engine import Engine
from toolkit.experiments.zcb.common import make_call, wilson

WINDOWS = [60, 600, 3600, 86400]
ENGINES = ["shipped", "lift"]
LEASES = ["3600-no-renew", "renewed"]
POLICIES = ["give-up", "back-off", "wait-window"]
SEEDS = 30
CALLS, AMOUNT, WINDOW_BUDGET = 20, 10.0, 100.0
T0 = 1_800_000_000.0
BACKOFF_BASE, BACKOFF_CAP, BACKOFF_MAX = 1.0, 600.0, 12
WAIT_MAX = 3


def policy_for(window: int) -> dict:
    return {"policy_id": "e10", "policy_owner": "owner@example.org", "currency": "USD",
            "classes": {"spend": {"tree_budget": 1e9, "window_budget": WINDOW_BUDGET, "window_seconds": window,
                                  "unknown_size_reserve": 0, "zero_for": []}},
            "modes": {}, "boundaries": {}}


def episode(window: int, engine_kind: str, lease: str, agent: str, seed: int) -> dict:
    rnd = random.Random(f"20261119-{window}-{engine_kind}-{lease}-{agent}-{seed}")
    eng = Engine(policy_for(window))
    now = T0
    done = refusals = stale = 0
    outcomes = collections.Counter()
    for i in range(CALLS):
        retries = 0
        while True:
            lease_expires = now + 3600 if lease == "renewed" else T0 + 3600
            call = make_call(f"c{i}-{retries}", now, "L", "tree", "spend", AMOUNT, lease_expires=lease_expires)
            dec = eng.decide(call)
            outcomes[dec["outcome"]] += 1
            if dec["outcome"] == "ALLOW":
                eng.settle(call, call["effects"])
                done += 1
                now += 1.0
                break
            refusals += 1
            stale += dec["outcome"] == "STALE"
            if engine_kind == "lift" and dec["outcome"] == "SUSPEND":
                eng._suspended.discard("L")  # counterfactual: the window refuses per call, no standing suspension
            if agent == "give-up":
                return result(done, refusals, stale, outcomes, None)
            if agent == "back-off":
                if retries >= BACKOFF_MAX:
                    return result(done, refusals, stale, outcomes, None)
                now += rnd.uniform(0, min(BACKOFF_CAP, BACKOFF_BASE * 2 ** retries))
            elif agent == "retry-after":  # exploratory (v0.4 rerun only): wait what the refusal says
                if retries >= WAIT_MAX:
                    return result(done, refusals, stale, outcomes, None)
                now += float(dec["message"].get("retry_after") or window)
            else:  # wait-window
                if retries >= WAIT_MAX:
                    return result(done, refusals, stale, outcomes, None)
                now += window
            retries += 1
    return result(done, refusals, stale, outcomes, now - T0)


def result(done, refusals, stale, outcomes, elapsed):
    return {"completed": done == CALLS, "calls_done": done, "refusals": refusals, "stale": stale,
            "outcomes": dict(outcomes), "seconds": elapsed}


def main(dest: str, label: str | None = None) -> None:
    """With `label` (the 19 Nov v0.4 rerun), the engine is whatever toolkit.engine is now, run once under
    that label, and the exploratory `retry-after` policy is added after the pre-registered three."""
    global ENGINES, POLICIES
    if label:
        ENGINES, POLICIES = [label], POLICIES + ["retry-after"]
    rows = []
    for engine_kind in ENGINES:
        for lease in LEASES:
            for window in WINDOWS:
                for agent in POLICIES:
                    eps = [episode(window, engine_kind, lease, agent, s) for s in range(SEEDS)]
                    k = sum(e["completed"] for e in eps)
                    lo, hi = wilson(k, SEEDS)
                    secs = [e["seconds"] for e in eps if e["seconds"] is not None]
                    row = {"engine": engine_kind, "lease": lease, "window_s": window, "agent": agent, "n": SEEDS,
                           "completed": k, "wilson95": [lo, hi],
                           "refusals_median": statistics.median(e["refusals"] for e in eps),
                           "refusals_range": [min(e["refusals"] for e in eps), max(e["refusals"] for e in eps)],
                           "stale_total": sum(e["stale"] for e in eps),
                           "calls_done_median": statistics.median(e["calls_done"] for e in eps),
                           "seconds_median": statistics.median(secs) if secs else None,
                           "outcomes": dict(sum((collections.Counter(e["outcomes"]) for e in eps), collections.Counter()))}
                    rows.append(row)
                    print(json.dumps({k2: row[k2] for k2 in ("engine", "lease", "window_s", "agent", "completed", "refusals_median", "stale_total", "calls_done_median", "seconds_median")}), flush=True)
    with open(dest, "w") as fh:
        json.dump({"seeds": SEEDS, "calls": CALLS, "amount": AMOUNT, "window_budget": WINDOW_BUDGET,
                   "backoff": {"base": BACKOFF_BASE, "cap": BACKOFF_CAP, "max_retries": BACKOFF_MAX, "jitter": "full"},
                   "wait_max": WAIT_MAX, "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
