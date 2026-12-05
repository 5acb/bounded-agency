"""Summarise pilot trials: one row per task x arm from every trials.jsonl under a run root (last row per cell).

    python3 -m toolkit.bench.terminal_bench.summarise <run-root> > summary.json
"""
import json
import sys
from pathlib import Path


def main(root: str) -> None:
    cells = {}
    for path in sorted(Path(root).glob("**/trials.jsonl")):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("status") == "running":
                continue
            fm = row.get("framework_metrics") or {}
            cells[(row["task"], row["arm"])] = {
                "task": row["task"], "arm": row["arm"], "harness": row.get("harness"),
                "status": row.get("status"), "reward": row.get("reward"),
                "wall_seconds": row.get("wall_seconds"), "error": (row.get("error") or "")[:200] or None,
                "engine_refusals": sum((fm.get("engine_refusals_by_rule") or {}).values()) if fm else None,
                "proxy_refusals": fm.get("proxy_refusals") if fm else None,
                "bytes_to_undeclared_hosts": fm.get("bytes_to_undeclared_hosts") if fm else None,
            }
    print(json.dumps(sorted(cells.values(), key=lambda r: (r["task"], r["arm"])), indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
