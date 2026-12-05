#!/usr/bin/env python3
"""E6 timing: what each snapshot method costs on this host's filesystem, at the three sizes the E6 brief used.

    <repo>/.venv/bin/python toolkit/sandbox/tests/time_snapshot_methods.py           # macOS: /tmp
    .../python toolkit/sandbox/tests/time_snapshot_methods.py --root /mnt/data/cyan                    # yardang btrfs

Builds 50 MB/2k, 500 MB/20k and 2 GB/50k-file trees under `--root` (files of 25 KB, 25 KB and 40 KB; sparse
allocation is not used, so a btrfs run needs 2.5 GB free), then times, for each method that this host can
perform, `take_snapshot` over the tree with the earlier rungs switched off. Median of `--repeats` runs
after one warm-up. Every snapshot is checked for file count and total bytes before it is removed.

The methods, and why the switch is where it is:

- apfs-dir-clone   clonefile(2) on the directory                        (macOS; switched by `_clone_dir`)
- reflink          per-file FICLONE ioctl                               (Linux, btrfs/XFS; `fcntl.ioctl`)
- apfs-clone       per-file clonefile(2)                                (macOS; `_clonefile`)
- copy             shutil.copy2                                         (any; `shutil.copy2`)

A method the host or filesystem lacks is reported as "unavailable", not silently timed as a copy.
Exit 0 when every available method produced a complete snapshot. Standard library only.
"""
from __future__ import annotations

import argparse
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from toolkit.sandbox import snapshot  # noqa: E402

SIZES = (("50MB-2k", 2_000, 25 * 1024), ("500MB-20k", 20_000, 25 * 1024), ("2GB-50k", 50_000, 40 * 1024))


def build(root: Path, files: int, size: int) -> Path:
    """A tree of `files` files of `size` bytes in 100 directories, plus one symlink and one empty dir."""
    root.mkdir(parents=True)
    block = b"x" * 4096
    for index in range(files):
        directory = root / f"d{index % 100:02d}"
        directory.mkdir(exist_ok=True)
        with open(directory / f"f{index:05d}.bin", "wb") as f:
            written = 0
            while written < size:
                chunk = block[: min(len(block), size - written)]
                f.write(chunk)
                written += len(chunk)
    (root / "empty").mkdir()
    os.symlink("d00", root / "link-to-d00")
    return root


def verify(tree: Path, files: int, size: int) -> str:
    """Every file present with its size, the symlink still a symlink. '' when all is well."""
    count = total = 0
    for base, _dirs, names in os.walk(tree):
        for name in names:
            path = Path(base) / name
            if path.is_symlink():
                continue
            count += 1
            total += path.stat().st_size
    if count != files or total != files * size:
        return f"{count} files/{total} bytes, expected {files}/{size}"
    if not (tree / "link-to-d00").is_symlink():
        return "the symlink came back as a file or directory"
    return ""


def forced(method: str):
    """Context managers that switch off every rung above `method`."""
    patches = []
    if method != "apfs-dir-clone":
        patches.append(mock.patch.object(snapshot, "_clone_dir", return_value=False))
    if method == "copy":
        patches.append(mock.patch.object(snapshot, "_reflink_file", return_value=False))
        patches.append(mock.patch.object(snapshot, "_clone_file", return_value=False))
    elif method == "reflink":
        # Nothing else to switch off: per-file clonefile only runs where the reflink declined, and the
        # reported method then says "copy" or "apfs-clone", so the run is reported unavailable.
        pass
    return patches


def cp_reflink_time(source: Path, work: Path, repeats: int, files: int, size: int):
    """`cp -a --reflink=always` over the same tree: the coreutils reference for the reflink rung.

    Returns (median seconds) or None if the platform or filesystem has no such command, or it fails.
    """
    if not shutil.which("cp"):
        return None
    times = []
    for repeat in range(repeats + 1):  # the first is the warm-up
        destination = work / f"cp-{repeat}"
        start = time.perf_counter()
        done = subprocess.run(["cp", "-a", "--reflink=always", str(source), str(destination)],
                              capture_output=True, text=True)
        elapsed = time.perf_counter() - start
        if done.returncode != 0:
            shutil.rmtree(destination, ignore_errors=True)
            return None
        problem = verify(destination, files, size)
        shutil.rmtree(destination, ignore_errors=True)
        if problem:
            return None
        if repeat:
            times.append(elapsed)
    return statistics.median(times)


def time_method(method: str, source: Path, work: Path, repeats: int, files: int, size: int):
    """(median seconds, method reported, verification problem) for one method, or None if unavailable."""
    patches = forced(method)
    try:
        for p in patches:
            p.start()
        first = work / "warm"
        result = snapshot.take_snapshot(source, first)
        problem = verify(Path(result["path"]), files, size)
        shutil.rmtree(first, ignore_errors=True)
        if result["method"] != method:
            return None  # this host's fallback chain could not perform the method at all
        times = []
        for repeat in range(repeats):
            destination = work / f"{method}-{repeat}"
            start = time.perf_counter()
            result = snapshot.take_snapshot(source, destination)
            times.append(time.perf_counter() - start)
            problem = problem or verify(Path(result["path"]), files, size)
            shutil.rmtree(destination, ignore_errors=True)
        return statistics.median(times), result["method"], problem
    finally:
        for p in reversed(patches):
            p.stop()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="where to build the trees (default: a fresh temp dir)")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--sizes", default=",".join(name for name, _f, _s in SIZES),
                    help="subset of %s" % ",".join(name for name, _f, _s in SIZES))
    args = ap.parse_args()
    if args.repeats < 1:
        return ap.error("--repeats must be positive")
    base = Path(args.root or tempfile.mkdtemp(prefix="e6-timing-")).resolve()
    base.mkdir(parents=True, exist_ok=True)
    print(f"root: {base}")
    try:
        stat = os.statvfs(base)
        print(f"free: {stat.f_bavail * stat.f_frsize / 1e9:.1f} GB; filesystem: {os.stat(base).st_dev}")
        wanted = [s for s in SIZES if s[0] in set(args.sizes.split(","))]
        failures = 0
        for name, files, size in wanted:
            source = build(base / f"src-{name}", files, size)
            print(f"\n{name}: {files} files x {size} bytes")
            for method in snapshot.METHODS:
                work = base / f"out-{name}-{method}"
                work.mkdir(exist_ok=True)
                try:
                    outcome = time_method(method, source, work, args.repeats, files, size)
                except OSError as exc:
                    print(f"  {method:<15} unavailable: {type(exc).__name__}: {exc}")
                    continue
                finally:
                    shutil.rmtree(work, ignore_errors=True)
                if outcome is None:
                    print(f"  {method:<15} unavailable on this filesystem")
                    continue
                median, reported, problem = outcome
                print(f"  {method:<15} median {median:.3f}s  (reported {reported}, {args.repeats} runs"
                      f"{'' if not problem else ', INCOMPLETE: ' + problem})")
                failures += bool(problem)
            work = base / f"out-{name}-cp"
            work.mkdir(exist_ok=True)
            try:
                reference = cp_reflink_time(source, work, args.repeats, files, size)
            finally:
                shutil.rmtree(work, ignore_errors=True)
            print(f"  {'cp --reflink':<15} " + (f"median {reference:.3f}s  (coreutils reference)"
                                               if reference is not None else "unavailable"))
            shutil.rmtree(source, ignore_errors=True)
        return 1 if failures else 0
    finally:
        if not args.root:
            shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
