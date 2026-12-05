"""Bounded POSIX process-tree termination for a dogfood run.

The scanner reads the host process PPID table. A persistent seatbelt-pids
registry preserves descendants observed by periodic scans even after they call
setsid() or become reparented. Scanner and signal functions are injectable for
in-process property checks when the sandbox denies host process inspection.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import time
import fcntl
from contextlib import contextmanager
from pathlib import Path


REGISTRY_FILE = "seatbelt-pids.json"
MAX_HOUND_ROUNDS = 10
TERM_GRACE_SECONDS = 1.0
REPEAT_SCAN_SECONDS = 0.1


def parse_ps_snapshot(output: str) -> dict[int, dict]:
    """Parse `ps -axo pid=,ppid=,stat=,lstart=` into live PID rows."""
    snapshot = {}
    for line in output.splitlines():
        parts = line.strip().split(None, 3)
        if len(parts) < 2:
            continue
        try:
            pid, ppid = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        state = parts[2] if len(parts) > 3 else ""
        if state.upper().startswith("Z"):
            continue  # zombies have exited and cannot be signaled
        snapshot[pid] = {"ppid": ppid, "state": state,
                         "identity": parts[3] if len(parts) > 3 else (parts[2] if len(parts) > 2 else "")}
    return snapshot


def scan_processes() -> dict[int, dict]:
    """Take a host process snapshot; POSIX/macOS `ps` supplies PPID and start time."""
    result = subprocess.run(["ps", "-axo", "pid=,ppid=,stat=,lstart="], check=True,
                            capture_output=True, text=True)
    return parse_ps_snapshot(result.stdout)


def _read_registry(run_dir: Path) -> dict:
    path = run_dir / REGISTRY_FILE
    if not path.exists():
        return {"version": 1, "roots": [], "members": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("members", {}), dict):
        raise ValueError("invalid seatbelt PID registry")
    data.setdefault("roots", [])
    return data


def _write_registry(run_dir: Path, data: dict) -> None:
    path = run_dir / REGISTRY_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2), encoding="utf-8")
    tmp.replace(path)


@contextmanager
def _registry_lock(run_dir: Path):
    with (run_dir / ".seatbelt-pids.lock").open("a") as lockfile:
        fcntl.flock(lockfile.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lockfile.fileno(), fcntl.LOCK_UN)


PR_SET_CHILD_SUBREAPER = 36  # <linux/prctl.h>


def become_subreaper() -> bool:
    """Make this process the subreaper of its descendants (Linux prctl(2) PR_SET_CHILD_SUBREAPER).

    An orphaned descendant is then re-parented to this process instead of init, so its PPID still leads
    to the tree. Without it, a process forked and orphaned between two periodic scans is invisible to
    the hound (formal model, findings/2026-11-19-formal-model, L-hound-as-implemented). Returns False
    where unsupported (macOS has no subreaper; the docker backend's PID namespace already contains
    orphans).
    """
    import sys
    if not sys.platform.startswith("linux"):
        return False
    try:
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) == 0
    except (OSError, AttributeError):
        return False


def process_identity(pid: int, scanner=None) -> str:
    """The `ps` start-time identity of a live PID, or "" if it cannot be read."""
    try:
        return (scanner or scan_processes)().get(int(pid), {}).get("identity", "")
    except Exception:
        return ""


def live_reapers(agent_processes: list[dict], scanner=None) -> list[int]:
    """Launcher PIDs usable as subreapers at stop: recorded as subreapers, still alive, and still the
    same process (start-time identity matches), so a recycled PID's children are never hounded."""
    rows = [r for r in agent_processes if r.get("subreaper") and r.get("launcher_pid")]
    if not rows:
        return []
    try:
        snapshot = (scanner or scan_processes)()
    except Exception:
        return []
    return sorted({int(r["launcher_pid"]) for r in rows
                   if r.get("launcher_identity")
                   and snapshot.get(int(r["launcher_pid"]), {}).get("identity") == r["launcher_identity"]})


def process_tree_members(snapshot: dict[int, dict], roots: list[int],
                         registry_pids: set[int] | None = None,
                         reapers: set[int] | list[int] | None = None) -> dict[int, set[str]]:
    """Return live PIDs and discovery routes from roots and observed members.

    `reapers` are subreaper PIDs (the launcher): their children are tree members (orphans re-parented
    to them, and the agent root), but a reaper itself is never a member and is never signalled."""
    routes: dict[int, set[str]] = {}
    registry_pids = registry_pids or set()
    reapers = {int(p) for p in (reapers or [])}
    for pid, row in snapshot.items():
        if int(row.get("ppid", -1)) in reapers and pid not in reapers:
            routes.setdefault(pid, set()).add("subreaper-child")
    for pid in registry_pids:
        if pid in snapshot:
            routes.setdefault(pid, set()).add("seatbelt-pids")
    for pid in roots:
        if pid in snapshot:
            routes.setdefault(pid, set()).add("launcher-root")

    children: dict[int, list[int]] = {}
    for pid, row in snapshot.items():
        children.setdefault(int(row.get("ppid", -1)), []).append(pid)

    # Existing registry members are roots too: one can fork after it detached.
    scan_roots = (set(roots) | (registry_pids & set(snapshot)) | set(routes)) - reapers
    seen = set(scan_roots) | reapers
    todo = list(scan_roots)
    while todo:
        parent = todo.pop()
        for child in children.get(parent, []):
            if child in seen:
                continue
            seen.add(child)
            todo.append(child)
            routes.setdefault(child, set()).add("ppid-descendant")
    for pid in reapers:
        routes.pop(pid, None)
    return routes


def record_live_tree(run_dir: str | Path, roots: list[int],
                     snapshot: dict[int, dict] | None = None,
                     reapers: list[int] | None = None) -> dict:
    """Merge one periodic scan into the persistent seatbelt-pids registry."""
    run_dir = Path(run_dir)
    snapshot = scan_processes() if snapshot is None else snapshot
    with _registry_lock(run_dir):
        registry = _read_registry(run_dir)
        root_set = sorted(set(map(int, roots)) | set(map(int, registry.get("roots", []))))
        registry["roots"] = root_set
        reaper_set = sorted(set(map(int, reapers or [])) | set(map(int, registry.get("reapers", []))))
        if reaper_set:
            registry["reapers"] = reaper_set
        prior_pids = {int(pid) for pid in registry["members"]}
        routes = process_tree_members(snapshot, root_set, prior_pids, reaper_set)
        now = time.time()
        for pid, found_by in routes.items():
            key = str(pid)
            row = registry["members"].setdefault(key, {"pid": pid, "first_seen": now, "routes": []})
            row["routes"] = sorted(set(row.get("routes", [])) | found_by)
            row["last_seen"] = now
            row["identity"] = snapshot.get(pid, {}).get("identity", row.get("identity", ""))
            row["running_at_last_scan"] = True
        for key, row in registry["members"].items():
            if int(key) not in routes:
                row["running_at_last_scan"] = int(key) in snapshot
        registry["last_scan"] = now
        _write_registry(run_dir, registry)
        return registry


def register_pid(run_dir: str | Path, pid: int, root_pid: int, route: str,
                 identity: str = "") -> None:
    """Persist a launcher/periodic-scan PID observation immediately."""
    run_dir = Path(run_dir)
    with _registry_lock(run_dir):
        registry = _read_registry(run_dir)
        roots = set(map(int, registry.get("roots", []))) | {int(root_pid)}
        registry["roots"] = sorted(roots)
        key = str(int(pid))
        now = time.time()
        row = registry["members"].setdefault(key, {"pid": int(pid), "first_seen": now, "routes": []})
        row["routes"] = sorted(set(row.get("routes", [])) | {str(route)})
        row["last_seen"] = now
        if identity:
            row["identity"] = identity
        row["running_at_last_scan"] = True
        _write_registry(run_dir, registry)


def _pid_alive(pid: int, signal_process=os.kill) -> bool:
    try:
        signal_process(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def hound_process_tree(run_dir: str | Path, roots: list[int], *,
                       scanner=scan_processes, signal_process=os.kill,
                       sleeper=time.sleep, max_rounds: int = MAX_HOUND_ROUNDS,
                       term_grace: float = TERM_GRACE_SECONDS,
                       repeat_delay: float = REPEAT_SCAN_SECONDS,
                       reapers: list[int] | None = None) -> dict:
    """TERM the discovered tree, then KILL and rescan until empty or bounded out."""
    run_dir = Path(run_dir)
    with _registry_lock(run_dir):
        return _hound_process_tree_locked(run_dir, roots, scanner=scanner,
            signal_process=signal_process, sleeper=sleeper, max_rounds=max_rounds,
            term_grace=term_grace, repeat_delay=repeat_delay, reapers=reapers)


def _hound_process_tree_locked(run_dir: Path, roots: list[int], *, scanner,
                               signal_process, sleeper, max_rounds: int,
                               term_grace: float, repeat_delay: float,
                               reapers: list[int] | None = None) -> dict:
    registry = _read_registry(run_dir)
    roots = sorted(set(map(int, roots)) | set(map(int, registry.get("roots", []))))
    reapers = sorted(set(map(int, reapers or [])) | set(map(int, registry.get("reapers", []))))
    known = {int(pid): set(row.get("routes", [])) | {"seatbelt-pids"}
             for pid, row in registry["members"].items()}
    identities = {int(pid): row.get("identity", "") for pid, row in registry["members"].items()}
    for pid in roots:
        known.setdefault(pid, set()).add("launcher-root")
    for pid in reapers:
        known.pop(pid, None)
    rounds, killed, scan_errors, discovered_live = [], {}, [], set()

    def absorb(snapshot) -> list[int]:
        """Add every live tree member in this snapshot to `known`; return the live members."""
        found = process_tree_members(snapshot, roots, set(known), reapers)  # freeze subreaper orphans too (K49 + a2a freeze)
        for pid, via in found.items():
            expected = identities.get(pid)
            current = snapshot[pid].get("identity", "")
            if expected and current and expected != current:
                continue
            known.setdefault(pid, set()).update(via)
            if current and not expected:
                identities[pid] = current
        return [pid for pid in known if pid in found and snapshot.get(pid) is not None
                and not (identities.get(pid) and snapshot[pid].get("identity")
                         and identities[pid] != snapshot[pid].get("identity"))]

    # Freeze before killing (19 Nov 2026, live A2A tree bed): a member that forks between the scan and
    # its signal, and then dies, leaves a child reparented to init that no later ppid walk can reach.
    # SIGSTOP every member found, rescan, and repeat until a scan finds no member not yet stopped: a
    # stopped parent cannot fork, and a child it already forked is still its ppid descendant.
    frozen: set[int] = set()
    freeze_rounds = 0
    for _ in range(max_rounds):
        try:
            snapshot = scanner()
        except Exception as exc:
            scan_errors.append(f"freeze {type(exc).__name__}: {exc}")
            break
        fresh = [pid for pid in absorb(snapshot) if pid not in frozen]
        freeze_rounds += 1
        if not fresh:
            break
        for pid in sorted(fresh):
            try:
                signal_process(pid, signal.SIGSTOP)
                frozen.add(pid)
            except ProcessLookupError:
                pass
            except OSError as exc:
                scan_errors.append(f"freeze {pid} {type(exc).__name__}: {exc}")
                frozen.add(pid)

    def wait_tracking(seconds: float) -> None:
        """Sleep through the grace while still recording new descendants of live members."""
        end = time.monotonic() + seconds
        while True:
            try:
                discovered_live.update(absorb(scanner()))
            except Exception:
                pass
            left = end - time.monotonic()
            if left <= 0:
                return
            sleeper(min(repeat_delay, left))

    for number in range(1, max_rounds+1):
        snapshot = None
        try:
            snapshot = scanner()
        except Exception as exc:
            scan_errors.append(f"{type(exc).__name__}: {exc}")
        if snapshot is not None:
            found = process_tree_members(snapshot, roots, set(known), reapers)
            for pid, via in found.items():
                expected = identities.get(pid)
                current = snapshot[pid].get("identity", "")
                if expected and current and expected != current:
                    continue  # a numeric PID was reused after its recorded process exited
                known.setdefault(pid, set()).update(via)
                if current and not expected:
                    identities[pid] = current
            active = []
            for pid in known:
                row = snapshot.get(pid)
                if row is None or pid not in found:
                    continue
                expected = identities.get(pid)
                current = row.get("identity", "")
                if expected and current and expected != current:
                    continue  # the numeric PID was reused by another process
                active.append(pid)
        else:
            # If inspection is temporarily unavailable, still signal known registry
            # members and launcher roots. This fallback cannot discover new children.
            active = [pid for pid in known if _pid_alive(pid, signal_process)]
        discovered_live.update(active)
        if number == 1 and frozen:
            # Every process this hound stopped gets TERM and then CONT, even if a scan no longer lists
            # it; a stopped process that is never continued would outlive the stop.
            active = sorted(set(active) | frozen)
        if not active:
            rounds.append({"round": number, "signal": None, "members": []})
            break
        sig = signal.SIGTERM if number == 1 else signal.SIGKILL
        round_row = {"round": number, "signal": signal.Signals(sig).name, "members": []}
        for pid in sorted(set(active)):
            try:
                signal_process(pid, sig)
                killed.setdefault(pid, set()).add(signal.Signals(sig).name)
                round_row["members"].append(pid)
            except ProcessLookupError:
                pass
            except OSError as exc:
                round_row["members"].append(pid)
                round_row.setdefault("errors", []).append({"pid": pid, "error": f"{type(exc).__name__}: {exc}"})
        rounds.append(round_row)
        if number == 1 and frozen:
            # A stopped process keeps SIGTERM pending; continue it so it can act on TERM.
            for pid in sorted(frozen):
                try:
                    signal_process(pid, signal.SIGCONT)
                except OSError:
                    pass
        if number == 1 and sleeper is time.sleep:
            wait_tracking(term_grace)
        else:
            sleeper(term_grace if number == 1 else repeat_delay)

    final_snapshot = None
    try:
        final_snapshot = scanner()
    except Exception as exc:
        scan_errors.append(f"final {type(exc).__name__}: {exc}")
    survivors = []
    if final_snapshot is not None:
        found = process_tree_members(final_snapshot, roots, set(known), reapers)
        for pid, via in found.items():
            expected = identities.get(pid)
            current = final_snapshot[pid].get("identity", "")
            if expected and current and expected != current:
                continue
            known.setdefault(pid, set()).update(via)
            if current and not expected:
                identities[pid] = current
        for pid in known:
            row = final_snapshot.get(pid)
            if row is None or pid not in found:
                continue
            expected, current = identities.get(pid), row.get("identity", "")
            if expected and current and expected != current:
                continue
            survivors.append(pid)
            discovered_live.add(pid)
    else:
        survivors = [pid for pid in known if _pid_alive(pid, signal_process)]

    final_registry = _read_registry(run_dir)
    final_registry["roots"] = roots
    for pid, via in known.items():
        key = str(pid)
        row = final_registry["members"].setdefault(key, {"pid": pid, "first_seen": time.time(), "routes": []})
        row["routes"] = sorted(set(row.get("routes", [])) | via)
        if pid in identities:
            row["identity"] = identities[pid]
        row["alive_after_stop"] = pid in survivors
    _write_registry(run_dir, final_registry)
    return {"roots": roots, "members_found": [
                {"pid": pid, "routes": sorted(known[pid])} for pid in sorted(discovered_live)],
            "registry_members": [
                {"pid": pid, "routes": sorted(known[pid])} for pid in sorted(known)],
            "killed": [{"pid": pid, "signals": sorted(sigs)} for pid, sigs in sorted(killed.items())],
            "survivors": sorted(survivors), "rounds": rounds, "round_limit": max_rounds,
            "frozen": sorted(frozen), "freeze_rounds": freeze_rounds,
            "scan_errors": scan_errors, "complete": not scan_errors or final_snapshot is not None,
            "finished_at": time.time()}
