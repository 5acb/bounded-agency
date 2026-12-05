#!/usr/bin/env python3
"""N10 live check: a stack is started, the profile refuses a write, the stack is stopped, seatbelt.jsonl is
printed. Needs a host (not a run's seatbelt, which refuses `log` and `ps` differently). Run from the
repository root:

    <repo>/.venv/bin/python toolkit/dogfood/tests/live_seatbelt.py

The refused write targets `$HOME/Documents` by default: outside the workdir and every temp exception the
profile allows (3 Nov: the first probe wrote under `/var/folders/...`, which the profile allows, so it
succeeded and no denial existed). `--denied PATH` overrides it. Exit 0 only when the denial landed in
seatbelt.jsonl.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from toolkit.dogfood import launch, seatbelt_log  # noqa: E402


def preflight() -> tuple[bool, str]:
    """Do this host's log(1) flags and styles support what `seatbelt_log.command()` builds?

    `log help` and `log stream --help` write their usage to stderr and exit non-zero (64 on Darwin 27.2),
    so both streams are read. The flags are checked against the subcommand's own help, which lists them.
    """
    usage = subprocess.run(["/usr/bin/log", "help"], capture_output=True, text=True)
    sub = subprocess.run(["/usr/bin/log", "stream", "--help"], capture_output=True, text=True)
    text = "\n".join((usage.stdout, usage.stderr, sub.stdout, sub.stderr))
    missing = [flag for flag in ("stream", "--style", "--predicate", "--timeout", "--level", "ndjson") if flag not in text]
    return not missing, f"missing {missing}; log help rc={usage.returncode}, log stream --help rc={sub.returncode}: {text.strip()[:300]}"


def wait_for(path: Path, predicate, seconds: float = 20.0):
    end = time.time() + seconds
    while time.time() < end:
        if path.exists():
            rows = []
            for x in path.read_text().splitlines():
                try:
                    rows.append(json.loads(x))
                except ValueError:
                    pass
            if predicate(rows):
                return rows
        time.sleep(0.2)
    return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--denied", default=str(Path.home() / "Documents" / "n10-seatbelt-probe.txt"),
                    help="a path the profile refuses to write (must be outside the workdir and temp dirs)")
    args = ap.parse_args()
    denied = Path(args.denied).expanduser()
    ok, detail = preflight()
    if not ok:
        print(f"preflight FAILED: {detail}", file=sys.stderr)
        return 2
    print(f"preflight ok: {detail[:300]}")

    base = Path(tempfile.mkdtemp(prefix="n10-live-"))
    work, run = base / "work", base / "run"
    work.mkdir()
    if not denied.parent.is_dir():
        print(f"preflight FAILED: {denied.parent} is not a directory", file=sys.stderr)
        return 2
    ns = type("A", (), {"backend": "seatbelt", "workdir": str(work), "run_dir": str(run), "tree_root": None,
                        "allow": [], "writable": [], "policy": str(REPO / "toolkit/dogfood/policy.json"),
                        "harness": None, "launcher": "n10-live-check", "lease_hours": 0.02})()
    print(f"run dir: {run}")
    launch.up(ns)
    state = json.loads((run / "stack.json").read_text())
    stream = json.loads((run / seatbelt_log.STATE_FILE).read_text())
    print(f"collector: {json.dumps({k: stream.get(k) for k in ('pid', 'skipped', 'predicate')})}")
    if not stream.get("pid"):
        print("collector did not start; see", run / seatbelt_log.LOG_FILE)
        launch.down(ns)
        return 1
    time.sleep(2)  # let `log stream` attach its predicate

    # 1. The way an agent would make the stack refuse: `launch exec` starts a fresh `sandbox-exec` inside the
    #    run's, which macOS refuses with "sandbox_apply: Operation not permitted". The collector has to show
    #    that refusal too: it is the run's own.
    nested = subprocess.run([sys.executable, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", str(run),
                             "--", "sandbox-exec", "-p", "(version 1)(allow default)", "/bin/true"],
                            cwd=REPO, env={**os.environ, "PYTHONPATH": str(REPO)}, capture_output=True, text=True)
    print(f"nested sandbox-exec via launch exec: exit={nested.returncode} {nested.stderr.strip()[:200]}")

    # 2. The profile refusing a write, in a process `launch exec` registered before it started: the denied
    #    PID is a root even inside the sampling gap, and `ps -o ppid` also answers at the moment of the denial.
    subprocess.run([sys.executable, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", str(run), "--",
                    "/bin/sh", "-c", f"echo x > {denied}"], capture_output=True, text=True, timeout=120)
    print(f"target exists after the probe: {denied.exists()}")
    print("registered:", json.dumps(seatbelt_log.registry_rows(run)))
    print("owned PIDs:", (run / seatbelt_log.TRACE_FILE).read_text()[:300] if (run / seatbelt_log.TRACE_FILE).exists() else "(no trace)")

    rows = wait_for(run / seatbelt_log.OUTPUT_FILE, lambda rs: any(str(denied) == r.get("path") for r in rs))
    stopped = seatbelt_log.stop(run)
    print(f"collector stop: {json.dumps({k: stopped.get(k) for k in ('stopped', 'method', 'alive_pid', 'reason')})}")
    launch.down(ns)
    collector_pid, collector_alive = stream.get("pid"), seatbelt_log.alive(stream.get("pid") or 0)
    print(f"collector still alive after down: {collector_alive} (pid {collector_pid})")
    log_lines = [x for x in (run / seatbelt_log.LOG_FILE).read_text(errors="replace").splitlines() if x.strip()]
    print(f"log stream stderr: {' | '.join(log_lines[-3:]) if log_lines else '(empty)'}")
    predicate_error = any(("predicate" in x.lower() or "parse" in x.lower()) for x in log_lines)
    print(f"--- {run / seatbelt_log.OUTPUT_FILE} ({len(rows)} records)")
    print((run / seatbelt_log.OUTPUT_FILE).read_text() if (run / seatbelt_log.OUTPUT_FILE).exists() else "")
    unattr_path = run / seatbelt_log.UNATTRIBUTED_FILE
    unattr = []
    for x in (unattr_path.read_text().splitlines() if unattr_path.exists() else []):
        try:
            unattr.append(json.loads(x))
        except ValueError:
            pass
    print(f"--- {unattr_path} ({len(unattr)} records)")
    print(unattr_path.read_text() if unattr else "")
    by_process = {r.get("process"): r for r in rows}
    checks = {
        "collector started a live log stream": bool(stream.get("pid")),
        "log stream accepted its predicate": not predicate_error,
        "launch exec registered its child": len(seatbelt_log.registered(run)) > len(stream.get("roots") or []),
        "denial from the write outside the workdir": str(denied) in {r.get("path") for r in rows},
        "denial filed with an operation": any(r.get("operation") == "file-write-create" for r in rows),
        "records carry ts, pid, process, operation and path-or-target": all(
            set(("ts", "pid", "process", "operation")) <= set(r) and ("path" in r or "target" in r) for r in rows),
        "the nested sandbox_apply refusal was filed too": any(
            "sandbox" in str(r.get("process") or "").lower() for r in rows),
        "unattributed denials kept without paths": all(set(r) == {"ts", "process", "operation", "duplicates"}
                                                       for r in unattr),
        "collector stopped by launch down": not collector_alive,
    }
    print("checks:", json.dumps(checks, indent=2))
    ok = all(checks.values())
    if not ok:
        print("FAILED", file=sys.stderr)
        if collector_alive:
            print(f"FAILED: seatbelt collector still alive: pid {collector_pid}", file=sys.stderr)
    # Attribution is by PID (the log carries no DOGFOOD_RUN parameter, 3 Nov); show which PIDs were filed.
    print("attribution:", json.dumps({"predicate": stream.get("predicate"),
                                      "filed_pids": sorted({r.get("pid") for r in rows if r.get("pid")}),
                                      "stack_roots": stream.get("roots"),
                                      "registered": sorted(seatbelt_log.registered(run))}))
    if ok:
        shutil.rmtree(base, ignore_errors=True)
    else:
        print("scratch kept at", base)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
