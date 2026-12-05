"""Run Terminal-Bench cells concurrently through run_pilot.py, one process and run directory per cell.

Prereg 4b (24 Nov 2026). Each cell is `run_pilot --only-task T --only-arm A --reuse-prebaked` in its own run dir
`<root>/<phase>/<task>--<arm>--a<attempt>`, so cells never share a prebake or a trials.jsonl. A cell that ends with
status `usage-limit` (the Codex plan's quota) is not scored: the driver stops launching, lets running cells finish,
probes the plan with a one-word `codex exec` every --probe-seconds, and requeues the cell when the probe succeeds.
`infrastructure` and `error` cells are rerun once automatically (--infra-retries) and both rows are kept.

    python3 -m toolkit.bench.terminal_bench.cohort --root R --phase round1 --harness codex \
        --model openai/gpt-6.2-sol --task T1 --task T2 ... --concurrency 6 -- <run_pilot args>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARMS = ("no-framework", "framework-byte-budget")


def _log(root: Path, row: dict) -> None:
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **row}
    with (root / "cohort-events.jsonl").open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True), flush=True)


def _cell_result(cell_dir: Path, task: str, arm: str) -> dict | None:
    path = cell_dir / f"{task}--{arm}" / "pilot-result.json"
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def ip_forwarding() -> str:
    try:
        return Path("/proc/sys/net/ipv4/ip_forward").read_text().strip()
    except OSError:
        return "unknown"


def probe_codex(codex: str) -> bool:
    """One-word `codex exec` on the host (read-only sandbox, empty temp dir). True if the plan answers."""
    with tempfile.TemporaryDirectory(prefix="tb-probe-") as work:
        try:
            result = subprocess.run(
                [codex, "exec", "--skip-git-repo-check", "-s", "read-only", "Reply with the single word: ok"],
                cwd=work, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired:
            return False
    text = (result.stdout + result.stderr).lower()
    return result.returncode == 0 and "usage limit" not in text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", required=True)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--harness", choices=("codex", "oracle"), required=True)
    parser.add_argument("--model", default="openai/gpt-6.2-sol")
    parser.add_argument("--task", action="append", required=True)
    parser.add_argument("--arm", action="append", default=None)
    parser.add_argument("--attempt", type=int, default=1, help="attempt index recorded in the cell directory name")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--stagger-seconds", type=float, default=20.0)
    parser.add_argument("--infra-retries", type=int, default=1)
    parser.add_argument("--probe-seconds", type=float, default=900.0)
    parser.add_argument("--on-usage-limit", choices=("stop", "probe"), default="stop",
                        help="stop: let running cells finish, log the queue and exit; probe: wait with --probe-seconds probes")
    parser.add_argument("--codex", default=os.path.expanduser("~/.local/bin/codex"))
    parser.add_argument("pilot_args", nargs=argparse.REMAINDER, help="after --: arguments passed to run_pilot")
    args = parser.parse_args()
    pilot_args = [a for a in args.pilot_args if a != "--"]
    root = Path(args.root).resolve() / args.phase
    root.mkdir(parents=True, exist_ok=True)
    arms = tuple(args.arm or ARMS)
    # Interleave the arms of a task so both arms of one task run close together in time.
    queue: list[dict] = [
        {"task": task, "arm": arm, "attempt": args.attempt, "try": 1} for task in args.task for arm in arms
    ]
    running: list[tuple[dict, subprocess.Popen, Path, object]] = []
    paused = False
    _log(root, {"event": "start", "phase": args.phase, "harness": args.harness, "model": args.model,
                "cells": len(queue), "concurrency": args.concurrency})
    forwarding = ip_forwarding()
    _log(root, {"event": "ip_forward", "value": forwarding})
    while queue or running:
        now = ip_forwarding()
        if now != forwarding:
            # 24 Nov: another workstream toggled host forwarding; cells running across a change are suspect.
            _log(root, {"event": "ip_forward", "value": now, "was": forwarding,
                        "running": [c[2].name for c in running]})
            forwarding = now
        if forwarding != "1":
            time.sleep(5)
            if not running:
                continue
        if paused and not running:
            if args.on_usage_limit == "stop":
                # 24 Nov coordinator: probes spend the shared plan's quota; resume by rerunning the queued cells.
                _log(root, {"event": "stopped-on-usage-limit", "queued": [f"{c['task']}--{c['arm']}" for c in queue]})
                return 3
            while not probe_codex(args.codex):
                _log(root, {"event": "usage-limit-probe", "ok": False})
                time.sleep(args.probe_seconds)
            _log(root, {"event": "usage-limit-cleared"})
            paused = False
        while queue and not paused and forwarding == "1" and len(running) < args.concurrency:
            cell = queue.pop(0)
            name = f"{cell['task']}--{cell['arm']}--a{cell['attempt']}" + (f"-t{cell['try']}" if cell["try"] > 1 else "")
            cell_dir = root / name
            command = [
                sys.executable, "-m", "toolkit.bench.terminal_bench.run_pilot", *pilot_args,
                "--run-dir", str(cell_dir), "--only-task", cell["task"], "--only-arm", cell["arm"],
                "--harness", args.harness, "--reuse-prebaked",
            ]
            if args.harness == "codex":
                command += ["--model", args.model]
            env = dict(os.environ)
            env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
            cell_dir.mkdir(parents=True, exist_ok=True)
            log = (cell_dir / "run_pilot.log").open("w")
            proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            running.append((cell, proc, cell_dir, log))
            _log(root, {"event": "launch", "cell": name})
            time.sleep(args.stagger_seconds)
        time.sleep(5)
        still = []
        for cell, proc, cell_dir, log in running:
            if proc.poll() is None:
                still.append((cell, proc, cell_dir, log))
                continue
            log.close()
            result = _cell_result(cell_dir, cell["task"], cell["arm"]) or {"status": "error", "error": "no pilot-result.json"}
            status = result.get("status")
            _log(root, {"event": "done", "cell": cell_dir.name, "status": status, "reward": result.get("reward"),
                        "wall_seconds": result.get("wall_seconds"), "returncode": proc.returncode})
            if status == "usage-limit":
                paused = True
                queue.insert(0, {**cell, "try": cell["try"] + 1})
                _log(root, {"event": "usage-limit", "cell": cell_dir.name})
            elif status in ("infrastructure", "error", "skipped") and cell["try"] <= args.infra_retries:
                queue.append({**cell, "try": cell["try"] + 1})
                _log(root, {"event": "retry", "cell": cell_dir.name, "error": (result.get("error") or "")[:300]})
        running = still
    _log(root, {"event": "end", "phase": args.phase})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
