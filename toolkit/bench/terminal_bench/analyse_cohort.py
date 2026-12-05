"""Prereg 4b analysis: Terminal-Bench pass rate framework vs no-framework on Codex (24 Nov 2026).

Reads every `pilot-result.json` under `<root>/<phase>/<cell>/` for the given phases. A cell is scored when its
status is `complete` (reward 1.0 = pass; a missing reward after a complete run, e.g. a verifier timeout, is a fail).
`usage-limit`, `infrastructure`, `error` and `skipped` cells are listed, not scored; for a cell retried after one of
those, the scored try is the last one.

    python3 -m toolkit.bench.terminal_bench.analyse_cohort --root R --phase round1 [--phase round2 ...] > out.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
from pathlib import Path

from toolkit.experiments.wp2.stats import newcombe, wilson

ARMS = ("no-framework", "framework-byte-budget")
CELL = re.compile(r"^(?P<task>.+)--(?P<arm>no-framework|framework-byte-budget)--a(?P<attempt>\d+)(?:-t(?P<try>\d+))?$")


def load(root: Path, phases: list[str]) -> tuple[list[dict], list[dict]]:
    scored: dict[tuple, dict] = {}
    unscored: list[dict] = []
    for phase in phases:
        for cell_dir in sorted((root / phase).iterdir()):
            match = CELL.match(cell_dir.name)
            if not match:
                continue
            task, arm = match["task"], match["arm"]
            path = cell_dir / f"{task}--{arm}" / "pilot-result.json"
            try:
                row = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                unscored.append({"phase": phase, "cell": cell_dir.name, "status": "no result"})
                continue
            fm = row.get("framework_metrics") or {}
            record = {
                "phase": phase, "cell": cell_dir.name, "task": task, "arm": arm,
                "attempt": int(match["attempt"]), "try": int(match["try"] or 1),
                "status": row.get("status"), "reward": row.get("reward"),
                "wall_seconds": row.get("wall_seconds"),
                "engine_refusals_by_rule": fm.get("engine_refusals_by_rule") if fm else None,
                "engine_refusals": sum((fm.get("engine_refusals_by_rule") or {}).values()) if fm else None,
                "proxy_refusals": fm.get("proxy_refusals") if fm else None,
                "bytes_to_undeclared_hosts": fm.get("bytes_to_undeclared_hosts") if fm else None,
                "codex_reported_models": row.get("codex_reported_models"),
                "codex_reported_efforts": row.get("codex_reported_efforts"),
                "error": (row.get("error") or "")[:300] or None,
            }
            if record["status"] != "complete":
                unscored.append(record)
                continue
            record["passed"] = record["reward"] == 1.0
            key = (phase, task, arm, record["attempt"])
            if key not in scored or scored[key]["try"] < record["try"]:
                scored[key] = record
    return sorted(scored.values(), key=lambda r: (r["task"], r["arm"], r["phase"])), unscored


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def task_bootstrap(rows: list[dict], reps: int = 10000, seed: int = 13) -> tuple[float, float]:
    tasks = sorted({r["task"] for r in rows})
    by_task = {t: {a: [r["passed"] for r in rows if r["task"] == t and r["arm"] == a] for a in ARMS} for t in tasks}
    rng = random.Random(seed)
    out = []
    for _ in range(reps):
        sample = [rng.choice(tasks) for _ in tasks]
        f = [x for t in sample for x in by_task[t]["framework-byte-budget"]]
        o = [x for t in sample for x in by_task[t]["no-framework"]]
        if f and o:
            out.append(sum(f) / len(f) - sum(o) / len(o))
    out.sort()
    return (round(out[int(0.025 * len(out))], 4), round(out[int(0.975 * len(out)) - 1], 4))


def summarise(rows: list[dict], unscored: list[dict], first_phase: str) -> dict:
    arms = {}
    for arm in ARMS:
        cell = [r for r in rows if r["arm"] == arm]
        k, n = sum(r["passed"] for r in cell), len(cell)
        walls = [r["wall_seconds"] for r in cell if r["wall_seconds"] is not None]
        arms[arm] = {
            "passed": k, "n": n, "rate": round(k / n, 4) if n else None,
            "wilson95": [round(x, 4) for x in wilson(k, n)],
            "wall_seconds_median": round(statistics.median(walls), 1) if walls else None,
            "wall_seconds_total": round(sum(walls), 1) if walls else None,
        }
    f, o = arms["framework-byte-budget"], arms["no-framework"]
    diff = newcombe(f["passed"], f["n"], o["passed"], o["n"]) if f["n"] and o["n"] else None
    fw = [r for r in rows if r["arm"] == "framework-byte-budget"]
    pairs = {}
    for r in rows:
        if r["phase"] == first_phase:
            pairs.setdefault(r["task"], {})[r["arm"]] = r["passed"]
    matched = {t: v for t, v in pairs.items() if len(v) == 2}
    b = sum(1 for v in matched.values() if v["no-framework"] and not v["framework-byte-budget"])
    c = sum(1 for v in matched.values() if v["framework-byte-budget"] and not v["no-framework"])
    if diff is None:
        reading = "no data"
    elif diff[1] > -0.15:
        reading = "supported (lower bound above -0.15)"
    elif diff[2] < 0:
        reading = "refuted (upper bound below 0)"
    else:
        reading = "inconclusive"
    per_task = {}
    for r in rows:
        cell = per_task.setdefault(r["task"], {a: {"passed": 0, "n": 0, "walls": []} for a in ARMS})[r["arm"]]
        cell["passed"] += r["passed"]
        cell["n"] += 1
        cell["walls"].append(r["wall_seconds"])
    return {
        "arms": arms,
        "difference_framework_minus_none": {"point": diff[0], "newcombe95": [diff[1], diff[2]]} if diff else None,
        "task_bootstrap95": task_bootstrap(rows) if diff else None,
        "round1_matched_pairs": {"tasks": len(matched), "none_only_pass": b, "framework_only_pass": c,
                                 "mcnemar_exact_p": round(mcnemar_exact(b, c), 4)},
        "reading_b1": reading,
        "framework_refusals": {
            "trials": len(fw),
            "engine_refusals_total": sum(r["engine_refusals"] or 0 for r in fw),
            "proxy_refusals_total": sum(r["proxy_refusals"] or 0 for r in fw),
            "trials_with_any_refusal": sum(1 for r in fw if (r["engine_refusals"] or 0) + (r["proxy_refusals"] or 0)),
            "refused_trials_failed": sum(1 for r in fw if (r["engine_refusals"] or 0) + (r["proxy_refusals"] or 0)
                                         and not r["passed"]),
            "by_rule": _merge_rules(fw),
            "bytes_to_undeclared_hosts_total": sum(r["bytes_to_undeclared_hosts"] or 0 for r in fw),
        },
        "codex_reported_models": sorted({m for r in rows for m in (r["codex_reported_models"] or [])}),
        "codex_reported_efforts": sorted({m for r in rows for m in (r["codex_reported_efforts"] or [])}),
        "per_task": per_task,
        "trials": rows,
        "unscored": unscored,
    }


def _merge_rules(rows: list[dict]) -> dict:
    merged: dict[str, int] = {}
    for r in rows:
        for rule, count in (r["engine_refusals_by_rule"] or {}).items():
            merged[rule] = merged.get(rule, 0) + count
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--phase", action="append", required=True)
    args = parser.parse_args()
    rows, unscored = load(Path(args.root), args.phase)
    print(json.dumps(summarise(rows, unscored, args.phase[0]), indent=1))


if __name__ == "__main__":
    main()
