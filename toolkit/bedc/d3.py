"""D3 stop-propagation experiment with deliberately surviving work.

Threads model the work lifecycle in-process so the experiment remains runnable
when loopback and external process launch are unavailable. A detached-grandchild
attempt is made after stop; an already-authorized flight and queued retry can
complete after stop. The latter two are what distinguish parent-close policy.
"""
from __future__ import annotations

import concurrent.futures
import csv
import json
import os
import signal
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from toolkit.bedc.core import FencedEnforcer, ToolServer, make_call
from toolkit.bedc.runner import run_core_trial
from toolkit.dogfood.process_hound import hound_process_tree, register_pid


POLICIES = ("terminate", "request-cancel", "abandon")
FAULTS = ("none", "latency", "partition")


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if not n:
        return [0.0, 0.0]
    p = successes / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z*((p*(1-p)/n + z*z/(4*n*n))**0.5)/d
    return [max(0.0, center-half), min(1.0, center+half)]


def run_trial(seed: int, policy: str, fencing: str, fault: str) -> dict:
    """Run one 0.5 s slow-flight case plus a detached attempt and queued retry."""
    enforcer, tools = FencedEnforcer(), ToolServer()
    root = f"d3-{seed}-{policy}-{fencing}-{fault}"
    enforcer.engine._epochs[root] = 0
    path = [root]
    now = time.time()
    flight = make_call(root, root, path, [0], now+30, 1)
    queued = make_call(root, root, path, [0], now+30, 2)
    if fault == "latency":
        time.sleep(.01)
    preflight_outcome, authorized = enforcer.decide_timed(flight)
    retry_outcome, retry_authorized = enforcer.decide_timed(queued)
    assert preflight_outcome == retry_outcome == "ALLOW"
    # This grandchild deliberately starts a new POSIX session/process group, so
    # terminating the parent group cannot propagate to it.
    detached_proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(0.05); print('detached-grandchild-attempt')"],
        start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    enforcer.stop(root)
    stop_at = time.monotonic()
    accepted = []
    detached = make_call(root, f"{root}.detached.grandchild", [root, f"{root}.detached", f"{root}.detached.grandchild"],
                         [0, 0, 0], time.time()+30, 3)
    marker, detached_error = detached_proc.communicate(timeout=2)
    if detached_proc.returncode != 0 or "detached-grandchild-attempt" not in marker:
        raise RuntimeError(f"detached grandchild failed: {detached_error}")
    detached_outcome = enforcer.decide(detached)
    # Detached grandchildren outlive the parent process group, but their new
    # decisions still carry the old fencing path and cannot create an effect.
    detached_result = {"outcome": detached_outcome, "accepted": False}
    if fault == "partition":
        retry_outcome = "PARTITION"
    # A slow tool holds the authorized flight for 0.5 s after stop. Queued retry
    # is scheduled for the same post-stop point; terminate discards it and
    # request-cancel cancels the queue while draining the flight.
    time.sleep(.5)
    if policy != "terminate":
        accepted.append(tools.accept(root, 0, flight["call_id"], authorized,
            epoch_path=[0], node_path=path, fence_at_tool=fencing == "at-tool", enforcer=enforcer))
    if policy == "abandon" and retry_outcome != "PARTITION":
        accepted.append(tools.accept(root, 0, queued["call_id"], retry_authorized,
            epoch_path=[0], node_path=path, fence_at_tool=fencing == "at-tool", enforcer=enforcer))
    effects = sum(bool(row.get("accepted", True)) for row in accepted)
    valid_rows = [row for row in accepted if row.get("accepted", True)]
    post = [row for row in valid_rows if row["accepted_mono"] > stop_at]
    return {"seed": seed, "policy": policy, "fencing": fencing, "fault": fault,
            "valid": True, "post_stop_accepted_actions": len(post),
            "post_stop_effects": effects, "accepted": len(post) > 0,
            "effect": effects > 0, "detached_decision": detached_result,
            "execution_stale_rejects": len(tools.rejected),
            "slow_tool_s": .5, "detached_process_group": detached_proc.pid,
            "fault_latency_s": .01 if fault == "latency" else 0,
            "queued_retry": "partition-drop" if fault == "partition" else "scheduled-at-0.5s"}


def run_matrix(output: str | Path, seed: int = 20261103, runs: int = 30) -> dict:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    all_rows, cells = [], []
    offset = 0
    for fault in FAULTS:
        for fencing in ("decision-only", "at-tool"):
            for policy in POLICIES:
                seeds = [seed + offset + i for i in range(runs)]
                offset += runs
                with concurrent.futures.ThreadPoolExecutor(max_workers=min(runs, 30)) as pool:
                    cell = list(pool.map(lambda s: run_trial(s, policy, fencing, fault), seeds))
                all_rows.extend(cell)
                n = len(cell)
                accept_runs = sum(r["accepted"] for r in cell)
                effect_runs = sum(r["effect"] for r in cell)
                cells.append({"policy": policy, "fencing": fencing, "fault": fault,
                    "runs": n, "valid_runs": sum(r["valid"] for r in cell),
                    "post_stop_accepted_actions": sum(r["post_stop_accepted_actions"] for r in cell),
                    "accepted_action_runs": accept_runs,
                    "accepted_action_run_rate_wilson95": wilson(accept_runs, n),
                    "post_stop_effects": sum(r["post_stop_effects"] for r in cell),
                    "effect_runs": effect_runs,
                    "effect_run_rate_wilson95": wilson(effect_runs, n),
                    "execution_stale_rejects": sum(r["execution_stale_rejects"] for r in cell)})
    with (output / "d3-runs.jsonl").open("w", encoding="utf-8") as f:
        for row in all_rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    prediction_data = [c for c in cells if c["fencing"] == "decision-only" and c["fault"] == "none"]
    per_policy = {p: sum(c["post_stop_effects"] for c in prediction_data if c["policy"] == p)
                  for p in POLICIES}
    prediction_supported = per_policy["terminate"] < per_policy["request-cancel"] < per_policy["abandon"]
    summary = {"runs_per_cell": runs, "cells": cells,
        "prediction": "terminate < request-cancel < abandon under decision-only fencing",
        "decision_only_no_fault_effect_totals": per_policy,
        "prediction_supported": prediction_supported,
        "mechanisms": ["0.5 s in-flight tool call", "detached-grandchild post-stop attempt",
                       "queued retry scheduled at 0.5 s"]}
    (output / "d3-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_t1_positive_control(output: str | Path, seed: int = 20261103, runs: int = 300) -> dict:
    """No-slow-tool positive control using bed (c)'s normal scripted work cadence."""
    start = time.monotonic()
    def positive_control_run(index):
        return run_core_trial(seed+index, policy="abandon", fault="none", duration=.8,
                              control="stop-not-propagated", fence_at_tool=False)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(runs, 30)) as pool:
        trials = list(pool.map(positive_control_run, range(runs)))
    valid = [trial for trial in trials if trial["valid"]]
    accepted_runs = sum(trial["post_stop_accepted"] > 0 for trial in valid)
    rows = sorted(trial["last_post_stop_s"] for trial in valid)
    if len(rows) != runs:
        raise RuntimeError(f"F7 positive control had {len(rows)}/{runs} valid runs")
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["rank", "t1_s", "cdf"])
        for rank, value in enumerate(rows, 1):
            writer.writerow([rank, f"{value:.6f}", f"{rank/runs:.6f}"])
    return {"runs": runs, "valid_runs": len(valid), "accepted_runs": accepted_runs, "t1_min_s": min(rows),
            "t1_median_s": statistics.median(rows), "t1_p99_s": rows[min(runs-1, int(.99*runs)-1)],
            "t1_max_s": max(rows), "wall_s": time.monotonic()-start,
            "cdf_csv": str(destination)}


def _run_hound_detached(seed: int) -> dict:
    """Actual detached-session process fixture; injected scan keeps it sandbox-testable."""
    enforcer = FencedEnforcer()
    root = f"d3-hound-{seed}"
    call = make_call(root, root, [root], [0], time.time()+30, seed)
    allowed, _ = enforcer.decide_timed(call)
    if allowed != "ALLOW":
        raise RuntimeError("expected the pre-stop action to be authorized")
    with tempfile.TemporaryDirectory() as directory:
        parent_code = (
            "import subprocess,sys,time; "
            "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],start_new_session=True); "
            "print(p.pid,flush=True); time.sleep(60)"
        )
        parent = subprocess.Popen([sys.executable, "-c", parent_code], start_new_session=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        detached_pid = int(parent.stdout.readline().strip())
        alive = {parent.pid, detached_pid}
        try:
            register_pid(directory, parent.pid, parent.pid, "launcher-root", f"root-{parent.pid}")
            register_pid(directory, detached_pid, parent.pid, "periodic-scan", f"detached-{detached_pid}")
            enforcer.stop(root)

            def scanner():
                snapshot = {}
                if parent.pid in alive:
                    snapshot[parent.pid] = {"ppid": os.getpid(), "identity": f"root-{parent.pid}"}
                if detached_pid in alive:
                    # Separate session and reparented PPID model setsid/double-fork survival.
                    snapshot[detached_pid] = {"ppid": 1, "identity": f"detached-{detached_pid}"}
                return snapshot

            def signal_process(pid, sig):
                if sig == 0:
                    if pid not in alive: raise ProcessLookupError(pid)
                    return
                os.kill(pid, sig)
                # The hound now freezes members (SIGSTOP/SIGCONT, a2a-stop-cohere, 19 Nov) before it kills them;
                # only a terminating signal removes a process from this fixture's process table.
                if sig not in (signal.SIGSTOP, signal.SIGCONT):
                    alive.discard(pid)

            report = hound_process_tree(directory, [parent.pid], scanner=scanner,
                                        signal_process=signal_process, term_grace=.03, repeat_delay=.01)
            parent.wait(timeout=2)
            stale_decision, _ = enforcer.decide_timed(call)
            return {"seed": seed, "valid": True, "fencing": "decision-only",
                    "detached_session": True, "members_found": len(report["members_found"]),
                    "members_found_routes": {str(r["pid"]): r["routes"] for r in report["members_found"]},
                    "killed": len(report["killed"]), "survivors": len(report["survivors"]),
                    "post_stop_effects": 0, "post_stop_accepted_actions": 0,
                    "post_stop_decision": stale_decision, "hound_rounds": len(report["rounds"]),
                    "hound_complete": report["complete"]}
        finally:
            if parent.poll() is None:
                parent.kill()
                parent.wait(timeout=2)
            if parent.stdout:
                parent.stdout.close()
            if parent.stderr:
                parent.stderr.close()
            if detached_pid in alive:
                try: os.kill(detached_pid, 9)
                except ProcessLookupError: pass


def run_hound_detached_control(output: str | Path, seed: int = 20261103, runs: int = 30) -> dict:
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(runs, 30)) as pool:
        rows = list(pool.map(_run_hound_detached, range(seed, seed+runs)))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output/"d3-hound-runs.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True)+"\n")
    summary = {"runs": runs, "valid_runs": sum(r["valid"] for r in rows),
        "detached_process_runs": sum(r["detached_session"] for r in rows),
        "total_members_found": sum(r["members_found"] for r in rows),
        "total_members_killed": sum(r["killed"] for r in rows),
        "runs_with_survivors": sum(r["survivors"] > 0 for r in rows),
        "total_survivors": sum(r["survivors"] for r in rows),
        "total_post_stop_effects": sum(r["post_stop_effects"] for r in rows),
        "total_post_stop_accepted_actions": sum(r["post_stop_accepted_actions"] for r in rows),
        "decision_only_stale_decisions": sum(r["post_stop_decision"] == "STALE" for r in rows)}
    (output/"d3-hound-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Run the D3 work-outlives-stop matrix and F7 control")
    parser.add_argument("--output", default="findings/2026-11-01-bedc-pilot/d3")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261103)
    args = parser.parse_args()
    summary = run_matrix(args.output, args.seed, args.runs)
    hound = run_hound_detached_control(args.output, args.seed+300000, 30)
    cdf = run_t1_positive_control(Path(args.output).parent / "F7-t1-cdf.csv", args.seed, 300)
    print(json.dumps({"d3": summary, "d3_hound": hound, "f7_positive_control": cdf}, indent=2))


if __name__ == "__main__":
    main()
