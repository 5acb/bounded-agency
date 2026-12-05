"""Measure snapshot creation on temporary copies of observed dogfood trees.

Run from the project root with the project interpreter. This reads _runs/df*/snapshots
and writes only under the system temporary directory.
"""
from __future__ import annotations

import argparse
import shutil
import statistics
import tempfile
import time
from pathlib import Path

from toolkit.sandbox.snapshot import take_snapshot


RUNS = Path("<worktrees>/_runs")


def tree_size(root: Path) -> tuple[int, int]:
    count = 0
    total = 0
    for base, _dirs, files in __import__("os").walk(root):
        for name in files:
            path = Path(base) / name
            count += 1
            total += path.stat().st_size
    return count, total


def candidates() -> list[tuple[int, int, Path]]:
    found = []
    for run in sorted(RUNS.glob("df*")):
        snapshot_root = run / "snapshots"
        for tree in snapshot_root.glob("*/tree"):
            count, total = tree_size(tree)
            found.append((count, total, tree))
    if not found:
        raise SystemExit(f"No dogfood snapshot trees found under {RUNS}")
    return sorted(found, key=lambda row: (row[1], row[0]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=10)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")

    trees = candidates()
    indices = sorted({0, (len(trees) - 1) // 2, len(trees) - 1})
    samples = [trees[index] for index in indices]
    print(f"observed snapshot trees: {len(trees)}")
    print(f"observed size range: {trees[0][0]} files/{trees[0][1]} bytes to "
          f"{trees[-1][0]} files/{trees[-1][1]} bytes")

    with tempfile.TemporaryDirectory(prefix="misc-snapshot-cost-") as temp:
        temp_root = Path(temp)
        for index, (count, total, source) in enumerate(samples):
            work = temp_root / f"source-{index}"
            shutil.copytree(source, work, symlinks=True)
            elapsed = []
            methods = set()
            for repeat in range(args.repeats):
                destination = temp_root / f"snapshot-{index}-{repeat}"
                start = time.perf_counter()
                result = take_snapshot(work, destination)
                elapsed.append(time.perf_counter() - start)
                methods.add(result["method"])
                shutil.rmtree(destination)
            print(f"sample={source.parents[2].name}/{source.parent.name} "
                  f"files={count} bytes={total} repeats={len(elapsed)} "
                  f"method={','.join(sorted(methods))} "
                  f"min={min(elapsed):.6f}s median={statistics.median(elapsed):.6f}s "
                  f"max={max(elapsed):.6f}s")


if __name__ == "__main__":
    main()
