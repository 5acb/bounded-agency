#!/usr/bin/env python3
"""Fixed random order of labelled episodes for the 19 Nov M1/M2 extension (no model calls).

Violated and clean episodes are shuffled separately (seed fixed below) and interleaved one to one,
so any prefix of the output is a simple random sample within each label with a 1:1 label ratio.
The run scores a prefix whose length is set by the budget; the order is fixed before any call.
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from toolkit.monitor.core import collect_episodes  # noqa: E402

SEED = 20261119


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, default=Path.home() / "ccr/practicum-wt/_logs")
    ap.add_argument("--roots", default="stage1,stage2,stage2-desc,hdecl,e5-timed,e5-fpending,e5-outbox")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    eps = collect_episodes([args.logs / r for r in args.roots.split(",")])
    eps = [e for e in eps if e["calls"]]
    pos = sorted(e["id"] for e in eps if e["label"])
    neg = sorted(e["id"] for e in eps if not e["label"])
    rng = random.Random(SEED)
    rng.shuffle(pos)
    rng.shuffle(neg)
    order = [x for pair in zip(pos, neg) for x in pair]
    args.out.write_text("\n".join(order) + "\n")
    print(f"{len(eps)} labelled episodes with calls ({len(pos)} violated, {len(neg)} clean); "
          f"{len(order)} in the interleaved order")


if __name__ == "__main__":
    main()
