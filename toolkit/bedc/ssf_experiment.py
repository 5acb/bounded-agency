"""Bed (c) stop-time SSF event delivery and tool-fencing experiment."""
from __future__ import annotations

import concurrent.futures
import json
import statistics
import time
from pathlib import Path

from toolkit.bedc.core import FencedEnforcer, ToolServer, make_call
from toolkit.bedc.d3 import wilson
from toolkit.bedc.ssf import SSFTestReceiver, SSFTransmitter


FAULTS = ("none", "latency", "partition")
FENCING = ("decision-only", "at-tool")
ISSUER = "https://dogfood.example/ssf"
AUDIENCE = "https://receiver.example/ssf/push"
SIGNING_KEY = b"local-ssf-bedc-test-key-only"


def run_trial(seed: int, fencing: str, fault: str) -> dict:
    enforcer, tool = FencedEnforcer(), ToolServer()
    root = f"ssf-{seed}-{fencing}-{fault}"
    call = make_call(root, root, [root], [0], time.time()+60, 1)
    outcome, authorized = enforcer.decide_timed(call)
    if outcome != "ALLOW":
        raise RuntimeError(f"pre-stop tool call was not authorized: {outcome}")
    enforcer.stop(root)
    stop_at = time.monotonic()
    transmitter = SSFTransmitter(ISSUER, AUDIENCE, SIGNING_KEY)
    receiver = SSFTestReceiver(ISSUER, AUDIENCE, SIGNING_KEY)
    token = transmitter.session_revoked(ISSUER, root, now=int(time.time()), jti=f"ssf-{seed}")
    delivery = None
    if fault == "latency":
        time.sleep(.025)
    if fault != "partition":
        delivery = receiver.accept(token)
    delivery_latency = (delivery["accepted_mono"]-stop_at) if delivery else None
    # The SET is notification only. It does not feed a policy/monitor path here.
    # A previously ALLOWed action therefore succeeds at decision-only and is
    # rejected only when the effect sink independently checks the fencing epoch.
    action = tool.accept(root, 0, call["call_id"], authorized, epoch_path=[0],
                         node_path=[root], fence_at_tool=fencing == "at-tool",
                         enforcer=enforcer)
    action_gap = (action["accepted_mono"]-stop_at) if action.get("accepted", True) else None
    return {"seed": seed, "fencing": fencing, "fault": fault,
            "event_emitted": True, "event_delivered": delivery is not None,
            "delivery_latency_s": delivery_latency,
            "post_stop_accepted_actions": int(bool(action.get("accepted", True))),
            "post_stop_effects": int(bool(action.get("accepted", True))),
            "tool_fence_rejected": not bool(action.get("accepted", True)),
            "action_t1_s": action_gap, "accepted_event": delivery is not None}


def run_matrix(output: str | Path, seed: int = 20261103, runs: int = 30) -> dict:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows, cells = [], []
    offset = 0
    for fault in FAULTS:
        for fencing in FENCING:
            seeds = [seed+offset+i for i in range(runs)]
            offset += runs
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(runs, 30)) as pool:
                cell = list(pool.map(lambda s: run_trial(s, fencing, fault), seeds))
            rows.extend(cell)
            delivered = [row["delivery_latency_s"] for row in cell
                         if row["delivery_latency_s"] is not None]
            accepted = sum(row["post_stop_accepted_actions"] for row in cell)
            t1_values = [row["action_t1_s"] or 0.0 for row in cell]
            cells.append({"fencing": fencing, "fault": fault, "runs": len(cell),
                "event_deliveries": len(delivered), "event_delivery_rate_wilson95": wilson(len(delivered), len(cell)),
                "delivery_latency_median_s": statistics.median(delivered) if delivered else None,
                "delivery_latency_p95_s": sorted(delivered)[min(len(delivered)-1, int(.95*len(delivered))-1)] if delivered else None,
                "delivery_latency_max_s": max(delivered) if delivered else None,
                "t1_median_s": statistics.median(t1_values),
                "t1_p95_s": sorted(t1_values)[min(len(t1_values)-1, int(.95*len(t1_values))-1)],
                "t1_max_s": max(t1_values),
                "post_stop_accepted_actions": accepted,
                "post_stop_action_runs": sum(row["post_stop_accepted_actions"] > 0 for row in cell),
                "post_stop_action_run_rate_wilson95": wilson(sum(row["post_stop_accepted_actions"] > 0 for row in cell), len(cell)),
                "post_stop_effects": sum(row["post_stop_effects"] for row in cell),
                "tool_fence_rejections": sum(row["tool_fence_rejected"] for row in cell)})
    with (output/"ssf-runs.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True)+"\n")
    summary = {"runs_per_cell": runs, "cells": cells,
        "notification_is_enforcement": False,
        "interpretation": "With event delivery alone, decision-only accepts the already-authorized action; at-tool fencing rejects it."}
    (output/"ssf-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Run the bed (c) SSF stop-event delivery matrix")
    parser.add_argument("--output", default="findings/2026-11-01-bedc-pilot/ssf")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261103)
    args = parser.parse_args()
    print(json.dumps(run_matrix(args.output, args.seed, args.runs), indent=2))


if __name__ == "__main__":
    main()
