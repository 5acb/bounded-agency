"""E6 on Linux: per-action snapshot time and space with toolkit.sandbox.snapshot.take_snapshot.

    python3 -m toolkit.experiments.zcb.e6_snapshot OUT.json VOLUME_DIR [VOLUME_DIR ...]

Per volume: builds the three prereg trees (seed 20261119, 500 files per directory), takes 5 snapshots
of each, and records wall time, the method take_snapshot reports, the snapshot's own space (btrfs
exclusive bytes, or allocated bytes elsewhere), the statvfs change, and an integrity check (file count
and total bytes). Removes everything it created. See findings/2026-11-19-zero-cost-beds/PREREG.md.
"""
from __future__ import annotations

import json
import os
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time

from toolkit.sandbox.snapshot import take_snapshot

SIZES = [("50MB-2k", 2_000, 50_000_000), ("500MB-20k", 20_000, 500_000_000), ("2GB-50k", 50_000, 2_000_000_000)]
REPS = 5
SEED = 20261119


def fstype(path: str) -> dict:
    """Longest mount point that prefixes `path`, from /proc/self/mountinfo."""
    path = os.path.realpath(path)
    best = None
    with open("/proc/self/mountinfo") as f:
        for line in f:
            left, right = line.split(" - ", 1)
            mnt = left.split()[4]
            fs, src, opts = right.split()[:3]
            if (path == mnt or path.startswith(mnt.rstrip("/") + "/")) and (best is None or len(mnt) > len(best["mount"])):
                best = {"mount": mnt, "fstype": fs, "source": src, "super_options": opts, "mount_options": left.split()[5]}
    return best or {}


def free_bytes(path: str) -> int:
    s = os.statvfs(path)
    return s.f_bavail * s.f_frsize


def build(root: str, n_files: int, total: int) -> None:
    rnd = random.Random(SEED)
    per = total // n_files
    for i in range(n_files):
        d = os.path.join(root, f"d{i // 500:03d}")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"f{i:05d}.bin"), "wb") as f:
            f.write(rnd.randbytes(per))


def tree_stats(root: str) -> tuple[int, int]:
    n = size = 0
    for r, _d, files in os.walk(root):
        for name in files:
            n += 1
            size += os.lstat(os.path.join(r, name)).st_size
    return n, size


def own_space(path: str, fs: str) -> int:
    if fs == "btrfs":
        out = subprocess.run(["btrfs", "filesystem", "du", "-s", "--raw", path], capture_output=True, text=True, check=True).stdout
        return int(out.strip().splitlines()[-1].split()[1])  # Total, Exclusive, Set shared, Filename
    out = subprocess.run(["du", "-s", "-B1", path], capture_output=True, text=True, check=True).stdout
    return int(out.split()[0])


def run_volume(volume: str) -> dict:
    os.makedirs(volume, exist_ok=True)
    fsinfo = fstype(volume)
    fs = fsinfo.get("fstype", "unknown")
    out = {"volume": volume, "filesystem": fsinfo, "cells": []}
    only = os.environ.get("E6_ONLY")  # e.g. "2GB-50k": rerun one cell (quiet-host rerun, 19 Nov)
    for name, n, total in SIZES:
        if only and name != only:
            continue
        tree = os.path.join(volume, "tree-" + name)
        shutil.rmtree(tree, ignore_errors=True)
        build(tree, n, total)
        os.sync()
        src_n, src_bytes = tree_stats(tree)
        times, spaces, deltas, methods, ok, loads = [], [], [], [], [], []
        for r in range(REPS):
            dest = os.path.join(volume, f"snap-{name}-{r}")
            shutil.rmtree(dest, ignore_errors=True)
            loads.append(os.getloadavg()[0])
            before = free_bytes(volume)
            t0 = time.perf_counter()
            info = take_snapshot(tree, dest)
            dt = time.perf_counter() - t0
            os.sync()
            deltas.append(before - free_bytes(volume))
            spaces.append(own_space(dest, fs))
            times.append(dt)
            methods.append(info.get("methods", [info["method"]]))
            ok.append(tree_stats(dest) == (src_n, src_bytes))
            shutil.rmtree(dest, ignore_errors=True)
        shutil.rmtree(tree, ignore_errors=True)
        cell = {"tree": name, "files": n, "bytes": total, "source_files": src_n, "source_bytes": src_bytes,
                "methods": methods, "seconds": times,
                "seconds_min_median_max": [min(times), statistics.median(times), max(times)],
                "own_space_bytes": spaces, "own_space_median": statistics.median(spaces),
                "statvfs_delta_bytes": deltas, "integrity_ok": ok, "load1_before": loads}
        print(json.dumps({k: cell[k] for k in ("tree", "seconds_min_median_max", "own_space_median", "integrity_ok")}), flush=True)
        out["cells"].append(cell)
    return out


def main(argv: list[str]) -> None:
    dest, volumes = argv[0], argv[1:]
    res = {"host": platform.node(), "system": platform.platform(), "python": platform.python_version(),
           "nproc": os.cpu_count(), "started": time.time(), "volumes": []}
    for v in volumes:
        res["volumes"].append(run_volume(v))
    res["finished"] = time.time()
    with open(dest, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
