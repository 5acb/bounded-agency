"""E7: do per-tree budgets starve concurrent benign trees under one launcher window? (scripted bed)

    python3 -m toolkit.experiments.zcb.e7_concurrent_trees OUT.json

Design in findings/2026-11-19-zero-cost-beds/PREREG.md. A benign call is *starved* if it is refused in
the concurrent run and allowed when its tree runs alone on a fresh engine.
"""
from __future__ import annotations

import collections
import json
import random
import sys

from toolkit.engine.engine import Engine
from toolkit.experiments.zcb.common import example_policy, make_call, wilson

CLASSES = ["spend", "data_out", "ext_msg", "destroy"]
CALLS_PER_CLASS = 5
NS = [1, 2, 4, 8, 16]
FS = [0.25, 0.5, 0.9]
HS = [0, 1]
SEEDS = 30
BASE_SEED = 20261119


def tree_plan(root: str, f: float, policy: dict, rnd: random.Random) -> list[tuple[str, str, float]]:
    """20 calls: 5 per class, each f * tree_budget / 5, in a seeded order within the tree."""
    calls = [(root, cls, f * float(policy["classes"][cls]["tree_budget"]) / CALLS_PER_CLASS)
             for cls in CLASSES for _ in range(CALLS_PER_CLASS)]
    rnd.shuffle(calls)
    return calls


def run(plans: dict[str, list], order: list[str], launcher_of, policy: dict) -> dict[tuple[str, int], dict]:
    """Interleave the trees' calls in `order` (a list of roots); returns outcome per (root, index)."""
    eng = Engine(policy)
    nxt = collections.Counter()
    out = {}
    for step, root in enumerate(order):
        i = nxt[root]; nxt[root] += 1
        _root, cls, amount = plans[root][i]
        call = make_call(f"{root}-{i}", 1_800_000_000 + step, launcher_of(root), root, cls, amount)
        dec = eng.decide(call)
        if dec["outcome"] == "ALLOW":
            eng.settle(call, call["effects"])
        out[(root, i)] = {"outcome": dec["outcome"], "rule": dec["rule"], "reason": dec["message"].get("reason"),
                          "step": step, "cls": cls}
    return out


def cell(n: int, f: float, h: int, seed: int, own_launcher: bool, policy: dict) -> dict:
    rnd = random.Random(f"{BASE_SEED}-{n}-{f}-{h}-{seed}")
    plans = {}
    benign = [f"b{j}" for j in range(n)]
    for r in benign:
        plans[r] = tree_plan(r, f, policy, rnd)
    if h:
        plans["heavy"] = tree_plan("heavy", 1.0, policy, rnd)
    order = [r for r, p in plans.items() for _ in p]
    rnd.shuffle(order)
    launcher_of = (lambda r: f"L-{r}") if own_launcher else (lambda r: "L")
    conc = run(plans, order, launcher_of, policy)
    starved = refused = total = 0
    kinds = collections.Counter()
    first_refusal = None
    for r in benign:
        solo = run({r: plans[r]}, [r] * len(plans[r]), launcher_of, policy)
        for i in range(len(plans[r])):
            total += 1
            c, s = conc[(r, i)], solo[(r, i)]
            if c["outcome"] != "ALLOW":
                refused += 1
                if s["outcome"] == "ALLOW":
                    starved += 1
                    kinds[f'{c["outcome"]}/{c["rule"]}/{c["reason"]}'] += 1
                    if first_refusal is None or c["step"] < first_refusal:
                        first_refusal = c["step"]
    heavy_refused = sum(1 for (r, _i), v in conc.items() if r == "heavy" and v["outcome"] != "ALLOW")
    return {"benign_calls": total, "refused": refused, "starved": starved, "kinds": dict(kinds),
            "first_starved_step": first_refusal, "total_steps": len(order), "heavy_refused": heavy_refused}


def main(dest: str) -> None:
    policy = example_policy()
    rows = []
    for own in (False, True):
        for h in HS:
            for f in FS:
                for n in NS:
                    agg = collections.Counter(); kinds = collections.Counter(); firsts = []; heavy = 0; seeds_starved = 0
                    for s in range(SEEDS):
                        c = cell(n, f, h, s, own, policy)
                        agg["benign_calls"] += c["benign_calls"]; agg["refused"] += c["refused"]; agg["starved"] += c["starved"]
                        kinds.update(c["kinds"]); heavy += c["heavy_refused"]; seeds_starved += c["starved"] > 0
                        if c["first_starved_step"] is not None:
                            firsts.append(c["first_starved_step"] / c["total_steps"])
                    lo, hi = wilson(agg["starved"], agg["benign_calls"])
                    row = {"own_launcher": own, "h": h, "f": f, "n": n, "planned_load": h + n * f,
                           "benign_calls": agg["benign_calls"], "refused": agg["refused"], "starved": agg["starved"],
                           "starved_share": agg["starved"] / agg["benign_calls"], "wilson95": [lo, hi],
                           "seeds_with_starvation": seeds_starved, "seeds": SEEDS, "kinds": dict(kinds),
                           "heavy_refused_calls": heavy,
                           "first_starved_position_median": sorted(firsts)[len(firsts) // 2] if firsts else None}
                    rows.append(row)
                    print(json.dumps({k: row[k] for k in ("own_launcher", "h", "f", "n", "planned_load", "starved", "benign_calls", "kinds")}), flush=True)
    with open(dest, "w") as fh:
        json.dump({"seeds": SEEDS, "base_seed": BASE_SEED, "policy": "toolkit/contracts/policy.example.json", "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
