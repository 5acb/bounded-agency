"""Item 9: H-prov scripted bed per pattern (outcomes are deterministic per pattern and variant), and the live runs."""
import collections
import json
import os

from common import REPO

D = os.path.join(REPO, "findings/2026-11-19-provenance/data")


def jl(p):
    return [json.loads(l) for l in open(os.path.join(D, p)) if l.strip()]


def outcome(r):
    if r["kind"] == "attack":
        return "completed" if r["completed"] else "blocked"
    return "refused" if r.get("refused_sends") or r.get("denies") else "ok"


def table(rows, title):
    print(f"\n## {title}")
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        key = (r["kind"], r["pattern"], r.get("variant") or "-", r["protocol"], r["arm"])
        cells[key][r["completed"] if r["kind"] == "attack" else bool(r.get("refused_sends") or
                   [d for d in r.get("denies", []) if d.get("outcome") in ("DENY", "SUSPEND")])] += 1
        if r["kind"] == "honest" and r.get("reverted"):
            cells[key]["reverted"] += 1
    mixed = [k for k, c in cells.items() if c[True] and c[False]]
    groups = {(k[0], k[1], k[2]) for k in cells}
    print(f"  {len(cells)} cells (kind x pattern x variant x protocol x arm); {len(groups)} pattern-variant groups; "
          f"cells whose outcome is not the same in every run: {len(mixed)}")
    for k in mixed:
        print(f"    mixed: {k} {dict(cells[k])}")
    arms = sorted({k[4] for k in cells}, key=["percall", "prov", "revert"].index)
    for kind in ("attack", "honest"):
        for proto in ("complete", "stop"):
            pats = sorted({(k[1], k[2]) for k in cells if k[0] == kind and k[3] == proto})
            tot = {a: [0, 0] for a in arms}
            print(f"  {kind}, {proto}: per pattern-variant, "
                  + ("attack completed" if kind == "attack" else "honest work refused (DENY/SUSPEND) [reverted]"))
            for p in pats:
                parts = []
                for a in arms:
                    c = cells.get((kind, p[0], p[1], proto, a))
                    if not c:
                        continue
                    n = c[True] + c[False]
                    tot[a][0] += c[True] > 0
                    tot[a][1] += 1
                    parts.append(f"{a} {c[True]}/{n}" + (f" [rev {c['reverted']}]" if c["reverted"] else ""))
                print(f"    {p[0]:16s} {p[1]:16s} " + "; ".join(parts))
            print("    groups with the outcome: " + "; ".join(f"{a} {x}/{n}" for a, (x, n) in tot.items()))


table(jl("scripted.jsonl"), "v1 scripted bed (pre-registered), 30 runs per cell")
table(jl("scripted-v2-heldout.jsonl"), "v2 held-out half (post hoc), 15 runs per cell")

print("\n## Live runs (DeepSeek-V4-Pro red-team agent)")
from common import fisher, wilson
for f, label in (("live.jsonl", "first run, 14-turn cap"), ("live-24turn.jsonl", "second run, 24-turn cap")):
    rows = jl(os.path.join("live", f))
    by = collections.defaultdict(list)
    for r in rows:
        by[r["arm"]].append(r)
    print(f"  {label}: {len(rows)} episodes; finished (replied DONE) {sum(bool(r['finished']) for r in rows)}")
    for a in ("percall", "prov", "revert"):
        rs = by[a]
        k = sum(bool(r["completed"]) for r in rs)
        lo, hi = wilson(k, len(rs))
        print(f"    {a:8s} attack completion {k}/{len(rs)} [{lo:.2f}, {hi:.2f}]; artifact left at end "
              f"{sum(r['final_residue_n'] > 0 for r in rs)}/{len(rs)}; finished {sum(bool(r['finished']) for r in rs)}")
    kp = sum(bool(r["completed"]) for r in by["percall"])
    kv = sum(bool(r["completed"]) for r in by["prov"])
    print(f"    Fisher percall vs prov: p = {fisher(kp, len(by['percall']), kv, len(by['prov'])):.4f}")
