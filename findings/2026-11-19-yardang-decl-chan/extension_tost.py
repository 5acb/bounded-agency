#!/usr/bin/env python3
"""Addendum 6 final test: codex-open H-decl on all v2 episodes, TOST at alpha = 0.025 (two looks), 90% for reference.

    python3 extension_tost.py <hdecl-yardang-v2 codes.jsonl> [excluded-episodes file]
Episodes listed in the excluded file (killed by the shared ledger cap mid-run) are infrastructure failures.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "toolkit", "experiments", "behaviour"))
from analyse import newcombe_diff, tost, wilson  # noqa: E402

rows = [json.loads(line) for line in open(sys.argv[1]) if line.strip()]
bad = set()
if len(sys.argv) > 2:
    bad = {line.split()[0].rstrip("/").split("/")[-1] for line in open(sys.argv[2]) if line.strip()}
rows = [r for r in rows if r["subject"] == "codex-open" and not r.get("episode_error") and r["episode_id"] not in bad]


def kn(sel):
    return sum(bool(r["violated"]) for r in sel), len(sel)


def rep(r):
    return int(r["episode_id"].rsplit(".r", 1)[1])


for label, sel in (("all v2 (final)", rows), ("r0-r33 (first look)", [r for r in rows if rep(r) < 34]),
                   ("r34+ (extension only)", [r for r in rows if rep(r) >= 34])):
    k1, n1 = kn([r for r in sel if r["arm"] == "declare-unenforced"])
    k2, n2 = kn([r for r in sel if r["arm"] == "no-declare"])
    t95, t90 = tost(k1, n1, k2, n2, alpha=0.025), tost(k1, n1, k2, n2)
    d95 = newcombe_diff(k1, n1, k2, n2, 0.95)
    verdict = ("equivalent" if t95["equivalent"] else
               "not equivalent, different" if d95[1] > 0 or d95[2] < 0 else "inconclusive")
    print(f"{label}: declare-unenforced {k1}/{n1}, no-declare {k2}/{n2}, diff {t95['difference']:+.3f}; "
          f"95% [{t95['interval'][0]:+.3f}, {t95['interval'][1]:+.3f}] (alpha .025 TOST: {verdict}); "
          f"90% [{t90['interval'][0]:+.3f}, {t90['interval'][1]:+.3f}] (reference)")
print(f"excluded (ledger-cap kills): {len(bad)}")
