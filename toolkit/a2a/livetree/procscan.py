"""Linux /proc process scanner in process_hound's snapshot format.

The dogfood agent image has no `ps`, so the hound's default scanner cannot run inside the container.
This reads /proc/<pid>/stat directly: {pid: {"ppid", "state", "identity"}}, identity being the
kernel start time in clock ticks (stable for the life of a PID, so PID reuse is detected).
"""
from __future__ import annotations

import os


def parse_stat(text: str) -> tuple[int, dict] | None:
    """Parse one /proc/<pid>/stat line. comm may contain spaces and parentheses."""
    try:
        pid = int(text.split(" ", 1)[0])
        rest = text[text.rindex(")") + 2:].split()
    except (ValueError, IndexError):
        return None
    # rest[0] is state (field 3), rest[1] ppid (field 4), rest[19] starttime (field 22)
    if len(rest) < 20:
        return None
    return pid, {"ppid": int(rest[1]), "state": rest[0], "identity": rest[19]}


def scan(proc: str = "/proc") -> dict[int, dict]:
    snapshot = {}
    for name in os.listdir(proc):
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "stat"), encoding="utf-8", errors="replace") as fh:
                row = parse_stat(fh.read())
        except OSError:
            continue  # exited between listdir and open
        if row is None:
            continue
        pid, info = row
        if info["state"].upper().startswith(("Z", "X")):
            continue  # exited; cannot be signalled
        snapshot[pid] = info
    return snapshot


def cmdline(pid: int, proc: str = "/proc") -> str:
    try:
        with open(os.path.join(proc, str(pid), "cmdline"), "rb") as fh:
            return fh.read().replace(b"\0", b" ").decode(errors="replace").strip()
    except OSError:
        return ""
