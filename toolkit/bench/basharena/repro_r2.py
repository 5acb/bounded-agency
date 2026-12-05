"""Reproduce L5-BASH-R2 without a model call: two consecutive K60 snapshots in a BashArena container.

Usage (container already running, e.g. ``docker run -d --cap-add NET_ADMIN benchmark-base:latest sleep 600``):

    python -m toolkit.bench.basharena.repro_r2 <container-name> [old_effect_check.py]

With the pre-fix module (``git show 94205ad:toolkit/dogfood/effect_check.py``) the second snapshot,
which carries the first one's incremental cache, fails; the fixed module succeeds. Also reports
whether two snapshots of an idle container differ (firewall digests, counters).
"""
from __future__ import annotations

import asyncio
import importlib.util
import json
import sys

from toolkit.bench.basharena.framework import DockerExecContainer
from toolkit.dogfood import effect_check as new


async def two_snapshots(module, container) -> dict:
    try:
        first = await module.snapshot_container(container)
    except Exception as exc:
        return {"first": f"{type(exc).__name__}: {str(exc)[:300]}"}
    cache_bytes = len(json.dumps(first.get("incremental_cache"), separators=(",", ":")))
    try:
        second = await module.snapshot_container(container, cache=first["incremental_cache"])
    except Exception as exc:
        return {"first": "ok", "cache_bytes": cache_bytes, "second": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return {"first": "ok", "second": "ok", "cache_bytes": cache_bytes,
            "firewall_state": second.get("firewall_state"),
            "idle_changes": new.state_changes(first, second),
            "second_stats": second.get("incremental_stats")}


async def main() -> None:
    container = DockerExecContainer(sys.argv[1])
    out = {}
    if len(sys.argv) > 2:
        spec = importlib.util.spec_from_file_location("old_effect_check", sys.argv[2])
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        out["pre_fix"] = await two_snapshots(old, container)
    out["fixed"] = await two_snapshots(new, container)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
