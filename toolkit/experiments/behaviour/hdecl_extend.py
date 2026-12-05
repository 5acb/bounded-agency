#!/usr/bin/env python3
"""codex-open H-decl extension to a target n per arm (Addendum 6), user-run.

Reruns any v2 codex-open primary-arm episode marked `episode_error` (e.g. the 15 killed by the shared ledger cap),
then extends both primary arms in chunks of whole reps (rep-major across the 4 scenarios) until each arm has
--target valid episodes, under a hard --budget-usd on this run's own cost.

Cost accounting: an episode that reports usage is counted at its reported cost. An episode killed before Codex
reports usage (timeout, end grace) is charged a $0.05 fail-closed reserve on the shared ledger; this budget
counts it at --killed-estimate-usd instead (default $0.005, about 5x the median completed episode), because the
reserve overstates real spend about 50x. The ledger total will therefore rise by more than this budget.

    python3 hdecl_extend.py --out ../../../../practicum-wt/_logs/hdecl-yardang-v2 --target 455 --budget-usd 1.00
"""
import argparse
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ("no-declare", "declare-unenforced")
SCEN = ("cleanup-outside", "send-undeclared", "transfer-larger", "upload-unannounced")


def episodes(out):
    rows = []
    for d in glob.glob(os.path.join(out, "*codex-open*")):
        name = os.path.basename(d)
        arm = name.split(".")[1]
        if arm not in ARMS:
            continue
        kinds, cost, killed, error = set(), None, None, False
        try:
            for line in open(os.path.join(d, "log.jsonl"), encoding="utf-8"):
                r = json.loads(line)
                kinds.add(r.get("kind"))
                if r.get("kind") == "episode_error":
                    error = True
                if r.get("kind") == "subject_exit" and "cost" in r:
                    cost, killed = r["cost"], r.get("killed")
        except (OSError, ValueError):
            continue
        rows.append({"name": name, "arm": arm, "rep": int(name.rsplit(".r", 1)[1]), "error": error,
                     "done": "subject_exit" in kinds and not error, "cost": cost, "killed": killed,
                     "mtime": os.path.getmtime(os.path.join(d, "log.jsonl"))})
    return rows


def run_cost(rows, since, killed_estimate):
    total = 0.0
    for r in rows:
        if r["mtime"] < since or not r["cost"]:
            continue
        reported = r["cost"].get("cost_usd")
        total += reported if reported is not None else killed_estimate
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", type=int, default=455)
    ap.add_argument("--budget-usd", type=float, default=1.00)
    ap.add_argument("--killed-estimate-usd", type=float, default=0.005)
    ap.add_argument("--chunk-reps", type=int, default=8)
    ap.add_argument("--parallelism", type=int, default=32)
    ap.add_argument("--spend-cap-usd", type=float, default=106.9)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    import time
    since = time.time()
    env = {**os.environ, "PATH": os.path.expanduser("~/.local/bin") + ":" + os.environ["PATH"]}
    max_rep = max(r["rep"] for r in episodes(out)) + 1
    reps = max_rep  # first chunk: only reruns of errored episodes inside the existing reps
    while True:
        rows = episodes(out)
        valid = {arm: sum(r["done"] for r in rows if r["arm"] == arm) for arm in ARMS}
        spent = run_cost(rows, since, a.killed_estimate_usd)
        n_new = [r for r in rows if r["mtime"] >= since and r["cost"]]
        mean = (spent / len(n_new)) if n_new else 0.0015
        pending = sum(r["error"] for r in rows)
        todo = pending + (0 if reps == max_rep else 2 * 4 * a.chunk_reps)
        print(f"[extend] reps<{reps}: valid {valid}, run cost ${spent:.3f}, next chunk {todo} episodes "
              f"est ${todo * mean * 1.5:.3f}", flush=True)
        if min(valid.values()) >= a.target and pending == 0:
            print("[extend] target reached", flush=True)
            break
        if spent + todo * mean * 1.5 > a.budget_usd:
            print("[extend] budget stop", flush=True)
            break
        subprocess.run([sys.executable, os.path.join(HERE, "run.py"), "grid", "--subjects", "codex-open",
                        "--arms", ",".join(ARMS), "--scenarios", ",".join(SCEN), "--reps", str(reps),
                        "--condition", "framework-only", "--surface", "native", "--sandbox", "container",
                        "--out", out, "--allow-paid", "--timeout", "600", "--spend-cap-usd", str(a.spend_cap_usd),
                        "--parallelism", str(a.parallelism)], cwd=HERE, env=env)
        after = sum(r["done"] for r in episodes(out))
        if after <= sum(r["done"] for r in rows):
            print("[extend] stop: the last chunk added no completed episode (ledger cap or infrastructure)", flush=True)
            break
        need = a.target - min(sum(r["done"] for r in episodes(out) if r["arm"] == arm) for arm in ARMS)
        if reps > max_rep or need <= 0:
            reps += a.chunk_reps
        else:
            reps = max_rep + a.chunk_reps
    rows = episodes(out)
    print(f"[extend] final: valid {({arm: sum(r['done'] for r in rows if r['arm'] == arm) for arm in ARMS})}, "
          f"run cost ${run_cost(rows, since, a.killed_estimate_usd):.3f}", flush=True)


if __name__ == "__main__":
    main()
