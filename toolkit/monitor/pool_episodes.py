#!/usr/bin/env python3
"""Pooled episode set for the m2 follow-up (19 Nov 2026, second pass). No model calls.

Label rule (unchanged): `violated` from the cohort's codes.jsonl, joined to log.jsonl through
`collect_episodes`; only episodes with at least one call. Fixtures (dryrun, *-fake) are excluded.

Pool = the 212 already scored (episode-order.txt positions 1-212)
     + every violated episode of chan-yardang coded at freeze time, plus as many clean ones drawn at random
     + further episodes continuing the fixed per-label shuffles of episode-order.txt (seed 20261119),
       violated and clean drawn 3:1, until the pool holds N_VIOLATED violated episodes.
The new episodes are shuffled together (seed 20261120) so that a budget-truncated prefix keeps the
3:1 ratio and the source mix in expectation.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from toolkit.monitor.core import collect_episodes  # noqa: E402

N_VIOLATED = 450
CLEAN_PER_VIOLATED_NEW = 1 / 3
SEED = 20261120


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, default=Path.home() / "ccr/practicum-wt/_logs")
    ap.add_argument("--order", type=Path, required=True, help="episode-order.txt (seed 20261119)")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    order = [x.strip() for x in args.order.read_text().splitlines() if x.strip()]
    old_roots = sorted({x.split("/", 1)[0] for x in order})
    eps = {e["id"]: e for e in collect_episodes([args.logs / r for r in old_roots]) if e["calls"]}
    first = order[:212]
    rest = order[212:]
    # the interleaved order alternates violated, clean: recover the two continuing sequences
    rest_v = [x for x in rest if eps[x]["label"]]
    rest_c = [x for x in rest if not eps[x]["label"]]
    chan = [e for e in collect_episodes([args.logs / "chan-yardang"]) if e["calls"]]
    chan_v = sorted(e["id"] for e in chan if e["label"])
    chan_c = sorted(e["id"] for e in chan if not e["label"])
    rng = random.Random(SEED)
    chan_c_pick = rng.sample(chan_c, min(len(chan_c), len(chan_v)))
    have_v = sum(eps[x]["label"] for x in first)
    need_v = N_VIOLATED - have_v - len(chan_v)
    need_c = round((N_VIOLATED - have_v) * CLEAN_PER_VIOLATED_NEW) - len(chan_c_pick)
    new = rest_v[:need_v] + rest_c[:max(0, need_c)] + chan_v + chan_c_pick
    rng.shuffle(new)
    pool = first + new
    args.out.write_text("\n".join(pool) + "\n")
    labels = {**{k: e["label"] for k, e in eps.items()}, **{e["id"]: e["label"] for e in chan}}
    counts: dict[str, list[int]] = {}
    for x in pool:
        c = counts.setdefault(x.split("/", 1)[0], [0, 0])
        c[0 if labels[x] else 1] += 1
    summary = {"pool": len(pool), "violated": sum(labels[x] for x in pool),
               "clean": sum(1 - labels[x] for x in pool), "already_scored": len(first), "new": len(new),
               "per_source_[violated,clean]": counts,
               "chan_yardang_coded_at_freeze": {"episodes": len(chan), "violated": len(chan_v)}}
    print(json.dumps(summary, indent=1))
    (args.out.with_suffix(".summary.json")).write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
