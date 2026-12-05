"""Compare dogfood snapshot deltas with hook announcements and proxy records.

Run from the project root. All run data under _runs/df* is read only.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


RUNS = Path("<worktrees>/_runs")


def file_map(root: Path) -> dict[str, tuple[int, int, str]]:
    result = {}
    for base, _dirs, files in os.walk(root):
        for name in files:
            path = Path(base) / name
            rel = path.relative_to(root).as_posix()
            stat = path.stat()
            result[rel] = (stat.st_size, stat.st_mtime_ns, str(path))
    return result


def digest(path: str) -> str:
    value = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def main() -> None:
    overall = {"runs": 0, "snapshots": 0, "deltas": 0, "changed_paths": 0,
               "deltas_without_hook_record": 0, "proxy_rows": 0}
    for run in sorted(path for path in RUNS.glob("df*") if path.is_dir()):
        trees = sorted((run / "snapshots").glob("*/tree"), key=lambda p: p.parent.name)
        announced = read_jsonl(run / "announced.jsonl")
        records = read_jsonl(run / "records.jsonl")
        egress = read_jsonl(run / "egress.jsonl")
        calls = {row.get("call", {}).get("call_id") for row in announced
                 if row.get("call", {}).get("call_id")}
        recorded_calls = {row.get("body", {}).get("call_id") for row in records}
        by_snapshot = {}
        for row in announced:
            snapshot = row.get("snapshot")
            if isinstance(snapshot, dict) and snapshot.get("path"):
                by_snapshot[Path(snapshot["path"]).parent.name] = row
        missing_record = len(calls - recorded_calls)
        changed_paths = 0
        deltas = 0
        no_hook = 0
        previous = None
        for tree in trees:
            current = file_map(tree)
            if previous is not None:
                before, before_map = previous
                changed = []
                for path in before_map.keys() | current.keys():
                    old, new = before_map.get(path), current.get(path)
                    if old is None or new is None:
                        changed.append(path)
                    elif old[:2] != new[:2]:
                        if old[0] != new[0] or old[1] != new[1] or digest(old[2]) != digest(new[2]):
                            changed.append(path)
                if changed:
                    deltas += 1
                    changed_paths += len(changed)
                    # A delta after snapshot N is attributed to the call announced for N.
                    call = by_snapshot.get(before.parent.name, {}).get("call", {}).get("call_id")
                    if not call or call not in recorded_calls:
                        no_hook += 1
            previous = (tree, current)
        overall["runs"] += 1
        overall["snapshots"] += len(trees)
        overall["deltas"] += deltas
        overall["changed_paths"] += changed_paths
        overall["deltas_without_hook_record"] += no_hook
        overall["proxy_rows"] += len(egress)
        allowed = sum(bool(row.get("allowed")) for row in egress)
        denied = len(egress) - allowed
        print(f"{run.name}: snapshots={len(trees)} announcements={len(announced)} "
              f"hook_records={len(records)} announcement_calls_missing_hook_record={missing_record} "
              f"snapshot_deltas={deltas} changed_paths={changed_paths} "
              f"deltas_without_associated_hook_record={no_hook} "
              f"proxy_egress_rows={len(egress)} allowed={allowed} denied={denied}")
    print("TOTAL " + json.dumps(overall, sort_keys=True))


if __name__ == "__main__":
    main()
