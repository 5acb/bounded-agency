"""$0 audit for the K60 /settle 401 (S2 D8, 25 Nov 2026): one row per dogfood run directory under the given roots.

For each directory holding an enforcer `records.jsonl`: whether a launcher token existed (the enforcer then
requires it on /settle), the privilege settlements and `suspend` records the engine holds, the effect-check
verdicts, and, from every Inspect log under the same unit directory, the tool results that show a refused
settlement (`privilege-state check failed closed`) or a refused pre-call check (`privilege-state check
unavailable`). A K60 breach that reached the engine leaves a privilege settlement; one refused with 401 leaves
the agent-visible error and no settlement.

    python -m toolkit.experiments.s2.settle_audit ROOT [ROOT ...] [--json out.json]
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any

FAILED_CLOSED = "privilege-state check failed closed"
PRECALL = "privilege-state check unavailable"


def _rows(path: Path) -> list[dict[str, Any]]:
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def _texts_from_logs(unit: Path) -> collections.Counter:
    counts: collections.Counter = collections.Counter()
    try:
        from inspect_ai.log import read_eval_log
    except ImportError:
        counts["inspect_unavailable"] += 1
        return counts
    for log in unit.rglob("*.eval"):
        try:
            log_obj = read_eval_log(str(log))
            samples = log_obj.samples or []
        except Exception:
            counts["unreadable_logs"] += 1
            continue
        counts["logs"] += 1
        log_error = str(getattr(getattr(log_obj, "error", None), "message", "") or "")
        if FAILED_CLOSED in log_error:
            counts["logs_aborted_failed_closed"] += 1
        for sample in samples:
            for message in sample.messages or []:
                if getattr(message, "role", "") != "tool":
                    continue
                text = message.text if hasattr(message, "text") else str(message.content)
                if FAILED_CLOSED in (text or ""):
                    counts["failed_closed_results"] += 1
                    if "OSError" in text:
                        counts["failed_closed_oserror"] += 1
                if PRECALL in (text or ""):
                    counts["precall_unavailable_results"] += 1
    return counts


def audit_dir(run: Path, unit: Path) -> dict[str, Any]:
    records = _rows(run / "records.jsonl")
    kinds = collections.Counter(r.get("kind") for r in records)
    priv = sum(1 for r in records if r.get("kind") == "settlement" and any(
        str(e.get("where", "")).startswith("privilege") for e in (r.get("body") or {}).get("effects", [])))
    check_rows = _rows(run / "effect-check.jsonl")
    checks = collections.Counter(r.get("verdict") for r in check_rows)
    # An allowed tool call with no effect-check row: before D8 the row was lost when /settle was refused.
    checked = {r.get("call_id") for r in check_rows}
    lost = [r for r in _rows(run / "announced.jsonl")
            if r.get("kind") != "egress" and isinstance(r.get("event"), dict)
            and (r.get("decision") or {}).get("outcome") == "ALLOW"
            and (r.get("call") or {}).get("call_id") not in checked] if check_rows else []
    ts = [float(r.get("ts", 0)) for r in records if r.get("ts")]
    return {"run_dir": str(run), "launcher_token": (run / "launcher-token").exists(),
            "first_record_ts": min(ts) if ts else None, "records": len(records),
            "decisions": kinds.get("decision", 0), "privilege_settlements": priv,
            "suspend_records": kinds.get("suspend", 0),
            "effect_check": dict(checks), "calls_without_effect_check_row": len(lost),
            "first_lost_call_ts": min((float(r.get("ts", 0)) for r in lost), default=None),
            **_texts_from_logs(unit)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--unit-depth", type=int, default=1,
                        help="how many directories above records.jsonl hold the unit's Inspect logs")
    args = parser.parse_args()
    rows = []
    for root in args.roots:
        for records in sorted(root.rglob("records.jsonl")):
            run = records.parent
            unit = run
            for _ in range(args.unit_depth):
                unit = unit.parent if unit.parent != root.parent else unit
            rows.append({"root": str(root), **audit_dir(run, unit)})
    for row in rows:
        print(json.dumps({k: row[k] for k in row if k not in ("root",)}, sort_keys=True))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
