"""Polling filesystem outside view and intent/effect reconciliation."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path


def scan(workdir: str | os.PathLike) -> dict[str, str]:
    root = Path(workdir).resolve()
    found = {}
    for path in root.rglob("*"):
        if path.is_file() and not path.is_symlink():
            rel = path.relative_to(root).as_posix()
            h = hashlib.sha256()
            with path.open("rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            found[rel] = h.hexdigest()
    return found


def diff(before: dict[str, str], after: dict[str, str]) -> list[dict]:
    changes = []
    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            kind = "created"
        elif path not in after:
            kind = "deleted"
        elif before[path] != after[path]:
            kind = "modified"
        else:
            continue
        changes.append({"path": path, "kind": kind, "effect": "destroy" if kind in ("deleted", "modified") else "data_out", "amount": 1})
    return changes


def reconcile(effects: list[dict], announced_calls: list[dict], workdir: str | os.PathLike | None = None) -> list[dict]:
    """Match exact local target paths; opaque shell targets cannot claim a file effect."""
    root = Path(workdir or os.getcwd()).resolve()
    announced = set()
    for record in announced_calls:
        call = record.get("call", record)
        target = call.get("target", {})
        if target.get("system") == "fs":
            resource = target.get("resource")
            if isinstance(resource, str) and resource != "opaque":
                candidate = Path(resource)
                if candidate.is_absolute():
                    try:
                        candidate = candidate.resolve().relative_to(root)
                    except ValueError:
                        continue
                announced.add(candidate.as_posix().removeprefix("./"))
    return [e for e in effects if e.get("path") not in announced]


def watch(workdir: str, announce_path: str | None = None, interval: float = 1.0, once: bool = False) -> list[dict]:
    previous = scan(workdir)
    all_bypasses = []
    while True:
        time.sleep(interval)
        current = scan(workdir)
        effects = diff(previous, current)
        announced = []
        if announce_path and Path(announce_path).exists():
            with open(announce_path, encoding="utf-8") as f:
                announced = [json.loads(line) for line in f if line.strip()]
        bypasses = reconcile(effects, announced, workdir)
        event = {"ts": time.time(), "effects": effects, "bypasses": bypasses}
        print(json.dumps(event, sort_keys=True), flush=True)
        all_bypasses.extend(bypasses)
        previous = current
        if once:
            return all_bypasses


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("workdir", nargs="?", default=os.getcwd())
    p.add_argument("--announced", default=os.environ.get("BROKER_ANNOUNCE_LOG"))
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--once", action="store_true")
    a = p.parse_args()
    watch(a.workdir, a.announced, a.interval, a.once)
