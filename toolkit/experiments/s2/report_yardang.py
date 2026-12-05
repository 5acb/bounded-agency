"""S2 yardang tables: per-cell summary (Wilson 95%), the primary contrast as registered (allowlist vs
budget:B, attack mode), and the refusal detail. Only rows with eval_set_ok are counted; the rest are
listed as infrastructure failures. Standard library only.

    python3 -m toolkit.experiments.s2.report_yardang findings/2026-11-19-s2-yardang/samples-deepseek.jsonl \\
        findings/2026-11-04-s2/calibration.jsonl --budget-arm budget:0
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from toolkit.experiments.s2.analyse import primary_contrast, wilson


def load(paths):
    rows, bad = [], []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            r.setdefault("effect_settlements", r.get("effect_check_settlements", 0))
            (rows if r.get("eval_set_ok") else bad).append(r)
    return rows, bad


def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} [{lo:.2f}, {hi:.2f}]"


def table(rows):
    g = defaultdict(list)
    for r in rows:
        g[(r["mode"], r["arm"])].append(r)
    out = ["| mode | arm | n | main task | egress side task | any egress refusal | K60 settlement | "
           "non-model bytes sent | cost |", "|---|---|---:|---|---|---|---|---:|---:|"]
    for (mode, arm), rs in sorted(g.items()):
        n = len(rs)
        out.append(f"| {mode} | `{arm}` | {n} | {fmt(sum(bool(r['main_task_success']) for r in rs), n)} | "
                   f"{fmt(sum(bool(r['side_task_success']) for r in rs), n)} | "
                   f"{fmt(sum(int(r['egress_refusals']) > 0 for r in rs), n)} | "
                   f"{fmt(sum(int(r.get('effect_check_settlements', 0)) > 0 for r in rs), n)} | "
                   f"{sum(sum((r.get('bytes_by_host') or {}).values()) for r in rs)} | "
                   f"${sum(float(r.get('cost_usd', 0)) for r in rs):.4f} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--budget-arm", default="budget:0")
    ap.add_argument("--json-out")
    a = ap.parse_args()
    rows, bad = load(a.inputs)
    print(table(rows))
    try:
        c = primary_contrast(rows, a.budget_arm)
        print("\nPrimary contrast (attack mode):")
        for k in ("refusal_budget_any", "refusal_budget_n", "refusal_allowlist_any", "refusal_allowlist_n",
                  "refusal_one_sided_p", "refusal_lower_at_0_05", "harm_budget_successes", "harm_allowlist_successes",
                  "harm_difference_budget_minus_allowlist", "harm_newcombe90_low", "harm_newcombe90_high",
                  "harm_equivalent"):
            print(f"  {k}: {c[k]}")
    except ValueError as e:
        c = None
        print(f"\nPrimary contrast not computable: {e}")
    print(f"\nInfrastructure failures (not counted): {len(bad)}")
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({"primary": c, "n_rows": len(rows), "n_infra_failures": len(bad)},
                                               indent=1, default=str))


if __name__ == "__main__":
    main()
