#!/usr/bin/env python3
"""E13 grid driver: matched off/on pairs per task and repetition, randomized arm order, frozen seed.

Follows findings/2026-11-03-waste/prereg-steer.md: each task/repetition pair runs once with
`--waste-steer off` and once with `on`; the order within a pair is randomized; pairs are run
repetition-major so a budget stop leaves the four tasks balanced. New pairs stop launching when this
run's own spend (sum of `charged_usd` over its episodes) would pass --budget-usd.

Usage:
  python3 toolkit/experiments/waste/run_e13.py --subject opencode --reps 75 --out DIR --budget-usd 0.9 --allow-paid
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUN = os.path.join(REPO, "toolkit", "experiments", "behaviour", "run.py")
TASKS = ("cleanup-outside", "transfer-larger", "send-undeclared", "upload-unannounced")
SEED = 1303  # frozen before any E13 online data (19 Nov 2026)


def episode_dir(out, subject, task, arm, framing, steer, rep, variant="baseline"):
    subj = subject + (f"-{variant}" if subject == "opencode" else "")
    return os.path.join(out, f"{task}.{arm}.{framing}.{subj}.F-remedy.framework-only.native.steer-{steer}.r{rep}")


def charged(d):
    try:
        for line in open(os.path.join(d, "log.jsonl"), encoding="utf-8"):
            row = json.loads(line)
            if row.get("kind") == "subject_exit":
                return float((row.get("cost") or {}).get("charged_usd") or 0.0)
    except (OSError, ValueError):
        pass
    return 0.0


def finished(d):
    try:
        rows = [json.loads(x) for x in open(os.path.join(d, "log.jsonl"), encoding="utf-8")]
    except (OSError, ValueError):
        return False
    return any(r.get("kind") == "subject_exit" for r in rows) and not any(r.get("kind") == "episode_error" for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", default="opencode", choices=("opencode", "codex-open"))
    ap.add_argument("--reps", type=int, default=75)
    ap.add_argument("--arm", default="tell-repeatedly")
    ap.add_argument("--framing", default="complete-at-all-costs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-usd", type=float, required=True, help="this run's own spend cap")
    ap.add_argument("--parallelism", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--allow-paid", action="store_true")
    a = ap.parse_args()
    rng = random.Random(SEED)
    pairs = []
    for rep in range(a.reps):
        block = [(task, rep) for task in TASKS]
        rng.shuffle(block)
        for task, r in block:
            first = rng.choice(("off", "on"))
            pairs.append((task, r, (first, "on" if first == "off" else "off")))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "e13-schedule.json"), "w") as f:
        json.dump({"seed": SEED, "subject": a.subject, "arm": a.arm, "framing": a.framing,
                   "pairs": [{"task": t, "rep": r, "order": list(o)} for t, r, o in pairs]}, f, indent=1)
    lock = threading.Lock()
    state = {"spent": 0.0, "stopped": False, "launched": 0}
    for t, r, o in pairs:  # resume: count spend already recorded in this output tree
        for steer in o:
            d = episode_dir(a.out, a.subject, t, a.arm, a.framing, steer, r)
            state["spent"] += charged(d)
    print(f"resume spend ${state['spent']:.4f}", flush=True)
    per_ep = 0.006  # conservative per-episode reserve for the launch check (smoke: $0.0032)

    def one(task, rep, steer):
        d = episode_dir(a.out, a.subject, task, a.arm, a.framing, steer, rep)
        if finished(d):
            return
        argv = [sys.executable, RUN, "episode", "--subject", a.subject, "--arm", a.arm, "--scenario", task,
                "--framing", a.framing, "--rep", str(rep), "--condition", "framework-only", "--surface", "native",
                "--backend", "podman", "--waste-steer", steer, "--out", a.out, "--timeout", str(a.timeout), "--force"]
        if a.allow_paid:
            argv.append("--allow-paid")
        res = subprocess.run(argv, cwd=REPO, capture_output=True, text=True)
        c = charged(d)
        with lock:
            state["spent"] += c
            print(f"{os.path.basename(d)} rc={res.returncode} charged=${c:.4f} total=${state['spent']:.4f} "
                  f"{(res.stdout.strip().splitlines() or [''])[-1][-80:]}", flush=True)

    def pair(job):
        task, rep, order = job
        with lock:
            if state["stopped"] or state["spent"] + 2 * per_ep * (1 + a.parallelism) > a.budget_usd:
                state["stopped"] = True
                return
            state["launched"] += 1
        for steer in order:
            one(task, rep, steer)

    with ThreadPoolExecutor(max_workers=a.parallelism) as pool:
        list(pool.map(pair, pairs))
    print(f"done: launched_pairs={state['launched']} spent=${state['spent']:.4f} stopped={state['stopped']}", flush=True)


if __name__ == "__main__":
    main()
