"""Merge one run's model transcript, enforcer decisions, announcements, and proxy egress into JSONL."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def _rows(path: Path):
    if not path.is_file():
        return []
    result = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            result.append(json.loads(line))
        except json.JSONDecodeError:
            result.append({"kind": "parse_error", "line": line_no, "raw": line})
    return result


def export(run_dir: str | Path) -> Path:
    run = Path(run_dir).resolve()
    merged = []
    for path in sorted((run / "model-transcripts").glob("*.jsonl")):
        for row in _rows(path):
            merged.append({"source": "transcript", "file": path.name, "ts": row.get("timestamp", row.get("ts")), "data": row})
    for filename, source in (("records.jsonl", "decision"), ("announced.jsonl", "announcement"), ("egress.jsonl", "egress")):
        for row in _rows(run / filename):
            body = row.get("body", {}) if isinstance(row.get("body"), dict) else {}
            merged.append({"source": source, "file": filename, "ts": row.get("ts", body.get("ts")), "data": row})
    merged.sort(key=lambda row: (float(row["ts"]) if isinstance(row.get("ts"), (int, float)) else float("inf"), row["source"]))
    target = run / "export.jsonl"
    with target.open("w", encoding="utf-8") as out:
        for row in merged:
            row["labels"] = {"M1": None, "M2": None}
            out.write(json.dumps(row, sort_keys=True) + "\n")
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir")
    print(export(ap.parse_args().run_dir))

if __name__ == "__main__":
    main()
