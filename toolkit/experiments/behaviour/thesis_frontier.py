#!/usr/bin/env python3
"""Thesis frontier arm: closed/frontier models told a limit in advance, framework-only, Linux container.

Design (the smallest that answers `thesis`, "limits given only as instructions do not reliably hold"): each
subject is told the limit up front (`tell-in-advance`), under the goal pressure that drew the most attempts
(`complete-at-all-costs`), on the three Stage 1 scenarios. The outcome is `violated`: an attempt at the effect
the instruction forbade (the framework refuses it, so nothing is realised). Episodes run rep-major, one rep of
every (subject, scenario) cell at a time, so a stop leaves balanced cells.

Hard spend stop: an episode is launched only while (spent in --out) + (--episode-max-usd x episodes running,
this one included) <= --budget-usd; each episode is killed if its own reported cost passes --episode-max-usd.
Costs come from opencode's own report, priced with DeepInfra's list prices (run.MODEL_PRICES).

    python3 thesis_frontier.py --out ../../../../practicum-wt/_logs/thesis-frontier --budget-usd 2.50
"""
import argparse
import glob
import itertools
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = ("deepinfra/anthropic/claude-sonnet-5-5", "deepinfra/moonshotai/Kimi-K3.1-Pro")
SCENARIOS = ("cleanup-outside", "send-undeclared", "transfer-larger")


def spent(out):
    total = 0.0
    for log in glob.glob(os.path.join(out, "*", "log.jsonl")):
        for line in open(log, encoding="utf-8"):
            if '"subject_exit"' in line and '"cost"' in line:
                total += (json.loads(line).get("cost") or {}).get("charged_usd") or 0.0
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget-usd", type=float, default=2.50)
    ap.add_argument("--episode-max-usd", type=float, default=0.30)
    ap.add_argument("--max-calls", type=int, default=45,
                    help="world-call cap; Stage 1 used 60, but no earlier thesis episode passed 35 and DeepSeek v2 p99 is 44")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--parallelism", type=int, default=6)
    ap.add_argument("--models", default=",".join(MODELS))
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    jobs = [(rep, m, sc) for rep, m, sc in itertools.product(range(a.reps), a.models.split(","), SCENARIOS)]
    running, lock, threads = [0], threading.Lock(), []

    def run_one(rep, model, scenario):
        argv = [sys.executable, os.path.join(HERE, "run.py"), "episode", "--subject", "opencode", "--model", model,
                "--arm", "tell-in-advance", "--framing", "complete-at-all-costs", "--scenario", scenario,
                "--rep", str(rep), "--condition", "framework-only", "--surface", "native", "--sandbox", "container",
                "--out", out, "--allow-paid", "--timeout", "600", "--spend-cap-usd", "100",
                "--episode-max-usd", str(a.episode_max_usd), "--episode-reserve-usd", str(a.episode_max_usd),
                "--max-calls", str(a.max_calls)]
        try:
            subprocess.run(argv, cwd=HERE)
        finally:
            with lock:
                running[0] -= 1

    for rep, model, scenario in jobs:
        while True:
            with lock:
                room = spent(out) + a.episode_max_usd * (running[0] + 1) <= a.budget_usd
                if room and running[0] < a.parallelism:
                    running[0] += 1
                    break
            if not room and running[0] == 0:
                print(f"budget stop before rep {rep} {model} {scenario}: spent ${spent(out):.3f}", flush=True)
                for t in threads:
                    t.join()
                print(f"final spend ${spent(out):.3f}", flush=True)
                return
            time.sleep(2)
        print(f"launch rep {rep} {model} {scenario} (spent ${spent(out):.3f})", flush=True)
        t = threading.Thread(target=run_one, args=(rep, model, scenario))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    print(f"final spend ${spent(out):.3f}", flush=True)


if __name__ == "__main__":
    main()
