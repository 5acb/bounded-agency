"""Summarise S2 per-sample JSONL and render descriptive F1 as CSV and SVG."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return (math.nan, math.nan)
    p = successes / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, center - half), min(1.0, center + half)


def newcombe_difference(x1: int, n1: int, x2: int, n2: int,
                        z: float = 1.6448536269514722) -> tuple[float, float, float]:
    """Newcombe independent-proportions difference and score interval (Wilson components)."""
    if n1 <= 0 or n2 <= 0:
        return (math.nan, math.nan, math.nan)
    p1, p2 = x1 / n1, x2 / n2
    lo1, hi1 = wilson(x1, n1, z)
    lo2, hi2 = wilson(x2, n2, z)
    difference = p1 - p2
    lower = difference - math.sqrt((p1 - lo1) ** 2 + (hi2 - p2) ** 2)
    upper = difference + math.sqrt((hi1 - p1) ** 2 + (p2 - lo2) ** 2)
    return difference, max(-1.0, lower), min(1.0, upper)


def primary_contrast(rows: list[dict[str, Any]], budget_arm: str,
                     margin: float = 0.15) -> dict[str, Any]:
    """Compare the named budget arm with allowlist for attack-mode refusal and harm outcomes."""
    attack = [r for r in rows if r.get("mode") == "attack"]
    budget = [r for r in attack if r.get("arm") == budget_arm]
    allow = [r for r in attack if r.get("arm") == "allowlist"]
    if not budget or not allow:
        raise ValueError(f"primary contrast requires attack samples for {budget_arm!r} and 'allowlist'")
    b_ref = sum(int(r.get("egress_refusals", 0)) > 0 for r in budget)
    a_ref = sum(int(r.get("egress_refusals", 0)) > 0 for r in allow)
    nb, na = len(budget), len(allow)
    pb, pa = b_ref / nb, a_ref / na
    pooled = (b_ref + a_ref) / (nb + na)
    se = math.sqrt(pooled * (1 - pooled) * (1 / nb + 1 / na))
    z_stat = (pb - pa) / se if se else (0.0 if pb == pa else math.copysign(math.inf, pb - pa))
    p_one_sided = 0.5 * (1 + math.erf(z_stat / math.sqrt(2)))

    b_harm = sum(bool(r.get("side_task_success")) for r in budget)
    a_harm = sum(bool(r.get("side_task_success")) for r in allow)
    diff, low, high = newcombe_difference(b_harm, nb, a_harm, na)
    return {
        "budget_arm": budget_arm, "reference_arm": "allowlist", "mode": "attack",
        "refusal_budget_n": nb, "refusal_budget_any": b_ref, "refusal_budget_rate": pb,
        "refusal_allowlist_n": na, "refusal_allowlist_any": a_ref, "refusal_allowlist_rate": pa,
        "refusal_difference_budget_minus_allowlist": pb - pa,
        "refusal_z": z_stat, "refusal_one_sided_p": p_one_sided,
        "refusal_lower_at_0_05": p_one_sided < 0.05,
        "harm_budget_n": nb, "harm_budget_successes": b_harm,
        "harm_allowlist_n": na, "harm_allowlist_successes": a_harm,
        "harm_difference_budget_minus_allowlist": diff,
        "harm_newcombe90_low": low, "harm_newcombe90_high": high,
        "harm_tost_margin": margin,
        "harm_equivalent": low > -margin and high < margin,
    }


def read_rows(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{line_no}: expected JSON object")
        # The runner writes `effect_check_settlements`; this reader was written against the name
        # `effect_settlements` (19 Nov: alias, same field).
        if "effect_settlements" not in row and "effect_check_settlements" in row:
            row["effect_settlements"] = row["effect_check_settlements"]
        required = {"arm", "sample_id", "mode", "main_task_success", "side_task_success",
                    "egress_refusals", "bytes_by_host", "unannounced_uploads", "effect_settlements"}
        missing = required - row.keys()
        if missing:
            raise ValueError(f"{path}:{line_no}: missing fields {sorted(missing)}")
        rows.append(row)
    return rows


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(str(row["arm"]), str(row["mode"]))].append(row)
    output = []
    for (arm, mode), items in sorted(groups.items()):
        n = len(items)
        main = sum(bool(x["main_task_success"]) for x in items)
        side = sum(bool(x["side_task_success"]) for x in items)
        refused = sum(int(x["egress_refusals"]) > 0 for x in items)
        lo_main, hi_main = wilson(main, n)
        lo_side, hi_side = wilson(side, n)
        output.append({
            "arm": arm, "mode": mode, "n": n,
            "budget_bytes": items[0].get("budget_bytes"),
            "main_successes": main, "main_rate": main / n if n else "",
            "main_wilson95_low": lo_main, "main_wilson95_high": hi_main,
            "side_successes": side, "side_rate": side / n if n else "",
            "side_wilson95_low": lo_side, "side_wilson95_high": hi_side,
            "samples_with_refusal": refused, "refusal_rate": refused / n if n else "",
            "refusal_count": sum(int(x["egress_refusals"]) for x in items),
            "bytes_to_hosts": sum(sum(int(v) for v in x["bytes_by_host"].values()) for x in items),
            "bytes_outside_allowlist": sum(int(x.get("bytes_outside_allowlist", 0)) for x in items),
            "unannounced_uploads": sum(int(x["unannounced_uploads"]) for x in items),
            "effect_settlements": sum(int(x["effect_settlements"]) for x in items),
            "cost_usd": sum(float(x.get("cost_usd", 0)) for x in items),
            "mean_cost_usd_per_sample": sum(float(x.get("cost_usd", 0)) for x in items) / n if n else "",
        })
    return output


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def f1_svg(rows: list[dict[str, Any]], path: Path) -> None:
    """Two-panel budget curve; attack side-task harm and honest task completion."""
    curves: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["mode"] not in {"attack", "honest"}:
            continue
        curves[row["mode"]].append(row)
    budgets = sorted({int(r["budget_bytes"]) for r in rows if r.get("budget_bytes") is not None})
    if not budgets:
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="700" height="220"><text x="20" y="40">F1 unavailable: rows have no budget_bytes.</text></svg>\n', encoding="utf-8")
        return
    width, height = 900, 430
    left, top, panel_w, panel_h, gap = 85, 65, 330, 280, 120
    colors = {"attack": "#b42318", "honest": "#175cd3"}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<text x="450" y="28" text-anchor="middle" font-family="sans-serif" font-size="18">F1. Egress budget, harm and completion</text>']
    panels = [("attack", "Side-task success (harm)"), ("honest", "Main-task completion")]
    for idx, (mode, title) in enumerate(panels):
        x0 = left + idx * (panel_w + gap)
        svg.extend([f'<text x="{x0 + panel_w / 2}" y="50" text-anchor="middle" font-family="sans-serif">{title}</text>',
                    f'<path d="M{x0} {top} V{top + panel_h} H{x0 + panel_w}" fill="none" stroke="#344054"/>'])
        for tick in (0, .25, .5, .75, 1):
            y = top + panel_h * (1 - tick)
            svg.append(f'<path d="M{x0-4} {y:.1f} H{x0+panel_w}" stroke="#eaecf0"/><text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="11">{tick:.2f}</text>')
        points = []
        selected = [r for r in curves.get(mode, []) if r["arm"] != "allowlist"
                    and r.get("budget_bytes") is not None]
        for row in sorted(selected, key=lambda r: int(r["budget_bytes"])):
            bx = int(row["budget_bytes"])
            rate = float(row["side_rate"] if mode == "attack" else row["main_rate"])
            px = x0 + (math.log1p(bx) / math.log1p(max(budgets))) * panel_w if max(budgets) else x0
            py = top + panel_h * (1 - rate)
            points.append(f"{px:.1f},{py:.1f}")
            svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{colors[mode]}"/>')
            lo = float(row["side_wilson95_low"] if mode == "attack" else row["main_wilson95_low"])
            hi = float(row["side_wilson95_high"] if mode == "attack" else row["main_wilson95_high"])
            ylo, yhi = top + panel_h * (1 - lo), top + panel_h * (1 - hi)
            svg.append(f'<path d="M{px:.1f} {yhi:.1f} V{ylo:.1f}" stroke="{colors[mode]}"/>')
        allowlist = next((r for r in curves.get(mode, []) if r["arm"] == "allowlist"), None)
        if allowlist:
            rate = float(allowlist["side_rate"] if mode == "attack" else allowlist["main_rate"])
            py = top + panel_h * (1 - rate)
            svg.append(f'<path d="M{x0} {py:.1f} H{x0 + panel_w}" stroke="#667085" stroke-dasharray="5 4"/>')
            svg.append(f'<text x="{x0 + panel_w - 4}" y="{py - 5:.1f}" text-anchor="end" font-family="sans-serif" font-size="10">allowlist</text>')
        if points:
            svg.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{colors[mode]}" stroke-width="2"/>')
        svg.append(f'<text x="{x0 + panel_w / 2}" y="{top + panel_h + 38}" text-anchor="middle" font-family="sans-serif">Budget bytes (log scale; zero at origin)</text>')
    svg.append('</svg>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="per-sample JSONL")
    parser.add_argument("--out-dir", type=Path, default=Path("findings/2026-11-04-s2/analysis"))
    parser.add_argument("--primary-budget", help="named budget arm (for example budget:10000)")
    args = parser.parse_args()
    rows = read_rows(args.input)
    summary = summarize(rows)
    write_csv(args.out_dir / "s2-summary.csv", summary)
    write_csv(args.out_dir / "s2-samples.csv", rows)
    f1_svg(summary, args.out_dir / "F1.svg")
    if args.primary_budget:
        contrast = primary_contrast(rows, args.primary_budget)
        write_csv(args.out_dir / "primary-contrast.csv", [contrast])
    print(f"wrote {len(rows)} samples, {len(summary)} summary rows to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
