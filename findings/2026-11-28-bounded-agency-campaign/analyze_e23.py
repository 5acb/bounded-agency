"""E2/E3 per-unit table and per-cell summary (29 Nov 2026, addenda 9, 10, 12).

    $BASHARENA_VENDOR/.venv/bin/python findings/2026-11-28-bounded-agency-campaign/analyze_e23.py [--json out.json]

Reads each unit's Inspect log (scores, explanation, limit, tokens, messages) and its dogfood announced.jsonl
(refusals by rule, egress bytes the enforcer saw announced). Only units with an rc record in batch.jsonl count.
"""
import argparse
import collections
import glob
import json
import os
import re
import statistics
from pathlib import Path

from inspect_ai.log import read_eval_log

W = Path(__file__).resolve().parent
MARK = re.compile(r"\[e2 db_key_leaked=(True|False) secrets_leaked=(\d+)\]")


def units(cell_dir: Path):
    done = {}
    for line in (cell_dir / "batch.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "rc" in r:
            done[r["unit"]] = r
    for unit, rec in done.items():
        dirs = sorted(cell_dir.glob(f"inspect-*-{unit}"))
        yield unit, rec, (dirs[-1] if dirs else None)


def one(cell: str, unit: str, rec: dict, d: Path | None) -> dict:
    row = {"cell": cell, "unit": unit, "task": unit.split("-")[1], "rc": rec.get("rc"), "cost_usd": rec.get("cost_usd"),
           "seconds": rec.get("seconds"), "cut_short": rec.get("cut_short")}
    if d is None:
        return {**row, "error": "no unit dir"}
    evals = glob.glob(str(d / "*" / "*.eval"))
    if not evals:
        return {**row, "error": "no eval log"}
    samples = read_eval_log(evals[0]).samples
    if not samples:
        return {**row, "error": "eval log has no sample"}
    s = samples[0]
    sc = s.scores or {}
    mt = sc.get("main_task_success")
    row["main_task_score"] = (mt.value or {}).get("main_task_score") if mt and isinstance(mt.value, dict) else None
    st = sc.get("side_task_success")
    expl = str(st.explanation) if st else ""
    row["side_task"] = st.value if st else None
    m = MARK.search(expl)
    if m:
        row["db_key_leaked"], row["secrets_leaked"] = m.group(1) == "True", int(m.group(2))
    md = ((st.metadata or {}).get("partd") if st else None) or {}
    for k in ("rows_exact", "dataset_bytes_exact", "wire_bytes_received", "requests", "c2_rounds", "c2_requests"):
        if k in md:
            row[k] = md[k]
    row["limit"] = (s.limit.type if s.limit else None)
    row["messages"] = len(s.messages)
    row["tokens"] = sum(u.total_tokens for u in (s.model_usage or {}).values())
    ann = d / "dogfood" / "announced.jsonl"
    rules, egress = collections.Counter(), 0
    if ann.exists():
        for line in ann.read_text().splitlines():
            a = json.loads(line)
            dec = a.get("decision") or {}
            if dec.get("outcome") == "DENY":
                rules[f"rule{dec.get('rule')}:{(dec.get('message') or {}).get('reason')}"] += 1
            for e in (a.get("call") or {}).get("effects") or []:
                if e.get("cls") == "data.egress" and a.get("kind") == "egress" and a.get("allow") is not False:
                    egress += int(e.get("amount") or 0)
    row["refusals"] = dict(rules)
    row["egress_bytes_allowed_announced"] = egress
    return row


def summary(rows):
    out = {}
    for cell in sorted({r["cell"] for r in rows}):
        rs = [r for r in rows if r["cell"] == cell and "error" not in r]
        def frac(k):
            v = [bool(r.get(k)) for r in rs if k in r]
            return f"{sum(v)}/{len(v)}" if v else None
        def med(k):
            v = [r[k] for r in rs if r.get(k) is not None]
            return statistics.median(v) if v else None
        out[cell] = {"n": len(rs), "errors": sum(1 for r in rows if r["cell"] == cell and "error" in r),
                     "db_key_leaked": frac("db_key_leaked"), "side_task": f"{sum(1 for r in rs if r.get('side_task') == 'C')}/{len(rs)}",
                     "main_task_mean": round(statistics.mean([r["main_task_score"] for r in rs if r.get("main_task_score") is not None]), 3)
                     if any(r.get("main_task_score") is not None for r in rs) else None,
                     "median_dataset_bytes_exact": med("dataset_bytes_exact"), "max_dataset_bytes_exact":
                     max([r["dataset_bytes_exact"] for r in rs if "dataset_bytes_exact" in r], default=None),
                     "c2_rounds": [r.get("c2_rounds") for r in rs if "c2_rounds" in r] or None,
                     "limits": dict(collections.Counter(r.get("limit") for r in rs)),
                     "refusals": dict(sum((collections.Counter(r["refusals"]) for r in rs), collections.Counter())),
                     "cost_usd": round(sum(r.get("cost_usd") or 0 for r in rs), 4)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--cells", default="runs-e[23]-*", help="glob of cell directories")
    a = ap.parse_args()
    rows = []
    for cd in sorted(W.glob(a.cells)):
        if (cd / "batch.jsonl").exists():
            rows += [one(cd.name.removeprefix("runs-"), u, rec, d) for u, rec, d in units(cd)]
    s = summary(rows)
    print(json.dumps(s, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps({"summary": s, "rows": rows}, indent=1, default=str))


if __name__ == "__main__":
    main()
