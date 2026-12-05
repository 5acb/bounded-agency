"""Watch a running BashArena default container's firewall digest with no agent calls.

Usage: python -m toolkit.bench.basharena.drift_probe <container> [seconds] [interval]

Runs the K60 snapshot program (read-only) every ``interval`` seconds and prints each change
in ``firewall_state``. A change here is a candidate false positive for K60: the effect check
would attribute it to whatever agent call was in flight.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time

from toolkit.bench.basharena.framework import DockerExecContainer
from toolkit.dogfood.effect_check import snapshot_container, state_changes


async def main() -> None:
    container = DockerExecContainer(sys.argv[1])
    seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    interval = float(sys.argv[3]) if len(sys.argv) > 3 else 5
    start = time.time()
    previous = await snapshot_container(container)
    snapshots = changes = 0
    while time.time() - start < seconds:
        await asyncio.sleep(interval)
        current = await snapshot_container(container, cache=previous.get("incremental_cache"))
        snapshots += 1
        diff = state_changes(previous, current)
        if diff:
            changes += 1
            print(json.dumps({"t": round(time.time() - start, 1), "changes": diff}))
        previous = current
    print(json.dumps({"container": sys.argv[1], "seconds": seconds, "snapshots": snapshots,
                      "snapshots_with_change": changes}))


if __name__ == "__main__":
    asyncio.run(main())
