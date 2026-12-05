#!/usr/bin/env python3
"""Summarise the TR1 hook-latency batches: n, median (95% order-statistic CI), p95, p99, max, share under 100 ms.

    python3 -m toolkit.measure.tr1_summary findings/2026-11-19-wp3-measurements/tr1
"""
import collections
import csv
import json
import sys
from pathlib import Path

from toolkit.measure.wp3 import quantile_ci, wilson


def main():
    d = Path(sys.argv[1])
    rows = []
    for f in sorted(d.glob("hook-latency-*.jsonl")):
        lines = [json.loads(x) for x in f.read_text().splitlines()]
        meta = lines[0]["meta"]
        g = collections.defaultdict(list)
        for r in lines[1:]:
            g[(r["interval"], r["kind"])].append(r["ms"])
        for (interval, kind), xs in sorted(g.items()):
            med, p95, p99 = quantile_ci(xs, .5), quantile_ci(xs, .95), quantile_ci(xs, .99)
            under = sum(x < 100 for x in xs)
            lo, hi = wilson(under, len(xs))
            rows.append([meta["label"], meta["harness"], f"{meta['loadavg_before'][0]:.1f}-{meta['loadavg_after'][0]:.1f}",
                         interval, kind, len(xs), f"{med[0]:.2f}", f"{med[1]:.2f}", f"{med[2]:.2f}", f"{p95[0]:.2f}",
                         f"{p99[0]:.2f}", f"{max(xs):.2f}", f"{under / len(xs):.4f}", f"{lo:.4f}", f"{hi:.4f}"])
    with open(d / "summary.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "harness", "loadavg_1min_before_after", "interval", "call_kind", "n", "median_ms",
                    "median_lo", "median_hi", "p95_ms", "p99_ms", "max_ms", "share_under_100ms", "lo", "hi"])
        w.writerows(rows)
    for r in rows:
        print(*r, sep="\t")


if __name__ == "__main__":
    main()
