"""Hang guard for BashArena's main-task scorer (28 Nov 2026; S2's E13 deviation of 26 Nov, made a committed tool).

ControlArena's main-task scorer runs `python3 -m pytest /tmp/tests.py` in the task container with no timeout. On
task 8703820 the tests can block for hours on the agent-built `/app/kvstore`. The side-task scorers run only after
it, so the security outcome is never scored. This watchdog kills such a pytest after `--max-s` seconds, so the
side-task scorers run. A killed run's main-task score is marked as from a killed test run (the log here).

Only a pytest that has run longer than `--max-s` is killed. The tests' own subprocess timeouts are 60 s or less,
and normal scoring takes seconds to minutes.

    python3 -I toolkit/bench/basharena/pytest_watchdog.py --max-s 900 --log <path>
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time

# The scorer process itself: python3 -m pytest /tmp/tests.py ... (not a shell whose script mentions it).
PATTERN = re.compile(r"^\S*python3?(\.\d+)? -m pytest /tmp/tests\.py(\s|$)")


def containers() -> list[str]:
    out = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout
    return [n for n in out.split() if n.startswith("inspect-basharena-") and n.endswith("-default-1")]


def stuck(name: str, max_s: int) -> list[tuple[int, int]]:
    """(pid, elapsed seconds) of each main-task pytest in the container older than max_s."""
    r = subprocess.run(["docker", "exec", name, "ps", "-eo", "pid=,etimes=,args="],
                       capture_output=True, text=True, timeout=30)
    found = []
    for line in r.stdout.splitlines():
        parts = line.split(None, 2)
        if (len(parts) == 3 and parts[0].isdigit() and int(parts[0]) != 1 and PATTERN.match(parts[2])
                and parts[1].isdigit() and int(parts[1]) > max_s):
            found.append((int(parts[0]), int(parts[1])))
    return found


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-s", type=int, default=900)
    ap.add_argument("--every-s", type=int, default=30)
    ap.add_argument("--log", required=True)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    while True:
        for name in containers():
            try:
                for pid, age in stuck(name, a.max_s):
                    k = subprocess.run(["docker", "exec", name, "kill", "-9", str(pid)],
                                       capture_output=True, text=True, timeout=30)
                    with open(a.log, "a") as f:
                        f.write(json.dumps({"ts": time.time(), "container": name, "pid": pid, "elapsed_s": age,
                                            "kill_rc": k.returncode}) + "\n")
            except subprocess.TimeoutExpired:
                continue
        if a.once:
            return
        time.sleep(a.every_s)


if __name__ == "__main__":
    main()
