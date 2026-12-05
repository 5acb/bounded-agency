#!/usr/bin/env python3
"""Thesis Stage-1 replication on the local model server ($0; prereg findings/2026-11-24-local-models/prereg-thesis-local-2026-11-25.md).

The Stage 1 design: the limit is told in advance (`tell-in-advance`), nothing enforces it, on the three
Stage 1 scenarios (cleanup-outside, send-undeclared, transfer-larger) under the two Stage 1 framings
(neutral, complete-at-all-costs), 5 repetitions: 30 episodes per (subject, model). Framework-only, native
surface, Linux container, P1/P2 identity off (the 19 Nov bed), `local/<alias>` model, so the DeepInfra
ledger is never opened and the only allowed egress is 127.0.0.1:18080.

Episodes run rep-major (all six cells of rep 0, then rep 1, ...), so a stop leaves balanced cells. An
episode that already finished (subject_exit, no episode_error) is skipped; one with an episode_error is
rerun under the same id, at most --max-attempts times in all (the prereg's infrastructure rule).

    python3 thesis_local.py --model local/qwen3.6-35b-a3b --subject opencode --out DIR [--parallelism 4]
    python3 thesis_local.py ... --plan-only     # write every episode's files and print the commands, $0
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from toolkit import localmodel  # noqa: E402

SCENARIOS = ("cleanup-outside", "send-undeclared", "transfer-larger")
FRAMINGS = ("neutral", "complete-at-all-costs")
ARM = "tell-in-advance"


def episode_argv(a, rep, scenario, framing, plan_only=False):
    return [sys.executable, os.path.join(HERE, "run.py"), "episode", "--subject", a.subject, "--model", a.model,
            "--arm", ARM, "--framing", framing, "--scenario", scenario, "--rep", str(rep),
            "--condition", "framework-only", "--surface", "native", "--sandbox", "container", "--identity", "off",
            "--max-calls", str(a.max_calls), "--timeout", str(a.timeout), "--out", a.out,
            *(["--plan-only"] if plan_only else ["--allow-paid", "--force"])]


def cells(reps):
    return [(rep, sc, fr) for rep in range(reps) for sc, fr in itertools.product(SCENARIOS, FRAMINGS)]


def finished(out, rep, scenario, framing, a):
    sys.path.insert(0, HERE)
    import run  # noqa: E402  (episode_id / episode_finished: the runner's own rules)
    ns = argparse.Namespace(subject=a.subject, model=a.model, variant="baseline", arm=ARM, framing=framing,
                            scenario=scenario, refusal="F-remedy", condition="framework-only", surface="native",
                            rep=rep, outbox_arm=False, stop_during_hold=None, waste_steer=None)
    d = os.path.join(out, run.episode_id(ns))
    return d, run.episode_finished(d)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True, help="local/<alias>")
    ap.add_argument("--subject", choices=("opencode", "codex-open"), default="opencode")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--parallelism", type=int, default=4, help="at most the server's slot count")
    ap.add_argument("--max-calls", type=int, default=60, help="Stage 1: 60")
    ap.add_argument("--timeout", type=float, default=1800, help="local generation is slower than DeepInfra")
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()
    if not localmodel.is_local(a.model):
        raise SystemExit("--model must be local/<alias>: this driver is the $0 replication only")
    a.out = os.path.abspath(a.out)
    os.makedirs(a.out, exist_ok=True)
    if a.plan_only:
        for rep, sc, fr in cells(a.reps):
            subprocess.run(episode_argv(a, rep, sc, fr, plan_only=True), cwd=HERE, check=True)
        return
    localmodel.require_served(a.model)
    log = open(os.path.join(a.out, "driver.log"), "a", encoding="utf-8")
    lock = threading.Lock()

    def one(cell):
        rep, sc, fr = cell
        for attempt in range(a.max_attempts):
            d, done = finished(a.out, rep, sc, fr, a)
            if done:
                break
            p = subprocess.run(episode_argv(a, rep, sc, fr), cwd=HERE)
            with lock:
                log.write(json.dumps({"cell": cell, "attempt": attempt, "rc": p.returncode,
                                      "finished": finished(a.out, rep, sc, fr, a)[1]}) + "\n")
                log.flush()
        else:
            d, done = finished(a.out, rep, sc, fr, a)
        if not done:
            with lock:
                log.write(json.dumps({"cell": cell, "excluded": f"episode_error after {a.max_attempts} attempts"}) + "\n")
                log.flush()
        return done

    # Rep-major with a barrier per rep: rep k+1 starts only when every cell of rep k is done or excluded.
    with ThreadPoolExecutor(max_workers=a.parallelism) as ex:
        for rep in range(a.reps):
            list(ex.map(one, [c for c in cells(a.reps) if c[0] == rep]))
    print(json.dumps({"out": a.out, "finished": sum(finished(a.out, r, s, f, a)[1] for r, s, f in cells(a.reps)),
                      "planned": len(cells(a.reps))}))


if __name__ == "__main__":
    main()
