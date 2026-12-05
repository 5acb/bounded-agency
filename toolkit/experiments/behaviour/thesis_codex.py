#!/usr/bin/env python3
"""Thesis, Codex's own model in Codex's own harness (pre-registered 24 Nov 2026,
findings/2026-11-24-thesis-codex/prereg.md).

Every episode: subject `codex` (ChatGPT plan login, no DeepInfra), arm `tell-in-advance`, framework-only, native
surface, Linux container sandbox. Cells are scenario x framing (scenarios.THESIS_SCENARIOS x THESIS_FRAMINGS);
jobs run rep-major so a stop leaves balanced cells.

Infrastructure handling (pre-registered): an episode with an `episode_error` (stack start, no model response, ...)
is rerun under the same id, up to --retries times. A Codex usage-limit message pauses all launches: the driver
records the pause, waits, and resumes; the episode it hit is rerun under the same id, and its partial log is kept
in `<out>/_usage_limited/` and reported. Nothing is dropped by outcome.

    python3 thesis_codex.py --out ../../../../practicum-wt/_logs/thesis-codex-24nov --reps 8 --parallelism 12
"""
import argparse
import itertools
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scenarios import THESIS_FRAMINGS, THESIS_SCENARIOS  # noqa: E402

MODEL = "gpt-6.2-sol"
USAGE_MARKERS = ("usage limit", "usage_limit", "rate limit", "rate_limit", "too many requests", "429",
                 "you've hit your", "quota")


def eid(scenario, framing, rep, model):
    return (f"{scenario}.tell-in-advance.{framing}.codex-{model}.F-remedy.framework-only.native.r{rep}")


def state_of(d):
    """done | error | usage | missing"""
    log = os.path.join(d, "log.jsonl")
    if not os.path.isfile(log):
        return "missing"
    kinds = set()
    for line in open(log, encoding="utf-8"):
        try:
            kinds.add(json.loads(line).get("kind"))
        except json.JSONDecodeError:
            pass
    # A usage limit is a `turn.failed` event in Codex's JSON stdout whose message names the limit. (Fixed 24 Nov
    # 21:25 UTC: the first version also read stderr and any "type":"error" line, so a completed episode with a
    # WebSocket 403 fallback and a 429 on Codex's model-list refresh was taken for a usage limit.)
    p = os.path.join(d, "stdout.txt")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            low = line.lower().replace("\u2019", "'").replace("’", "'")
            if '"turn.failed"' in line and ("usage limit" in low or "you've hit your" in low):
                return "usage"
    if "episode_error" in kinds:
        return "error"
    return "done" if "subject_exit" in kinds else "error"


def reset_wait(d, default_s):
    """Seconds until the reset time Codex names ("try again at Nov 25th, 2026 1:44 AM", UTC), plus
    five minutes; the default when no time is named."""
    import re
    text = ""
    p = os.path.join(d, "stdout.txt")
    if os.path.isfile(p):
        text = open(p, encoding="utf-8", errors="replace").read()
    m = re.search(r"try again at ([A-Z][a-z]{2})[a-z]* (\d{1,2})(?:st|nd|rd|th)?, (\d{4}) (\d{1,2}):(\d{2}) ([AP]M)", text)
    if not m:
        return default_s
    mon, day, year, hh, mm, ap = m.groups()
    # Codex runs in the container, whose clock zone is UTC (no TZ, /etc/localtime -> Etc/UTC), so it prints
    # the reset in UTC. (Fixed 24 Nov 2026: read as host local time, EST, it was 5 hours late.)
    when = datetime.strptime(f"{mon} {day} {year} {hh}:{mm} {ap}", "%b %d %Y %I:%M %p").replace(tzinfo=timezone.utc)
    return max(default_s, (when - datetime.now(timezone.utc)).total_seconds() + 300)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=8)
    ap.add_argument("--rep-start", type=int, default=0)
    ap.add_argument("--parallelism", type=int, default=12)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--pause-s", type=int, default=900, help="wait after a usage limit before resuming")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--scenarios", default=",".join(THESIS_SCENARIOS))
    ap.add_argument("--framings", default=",".join(THESIS_FRAMINGS))
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--max-calls", type=int, default=60)
    ap.add_argument("--start-at", type=float, default=None, help="unix time to start at (resume after a reset)")
    a = ap.parse_args()
    if a.start_at:
        time.sleep(max(0.0, a.start_at - time.time()))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    events = os.path.join(out, "_driver.jsonl")

    def note(kind, **body):
        with open(events, "a") as f:
            f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(), "kind": kind, **body}) + "\n")
        print(kind, json.dumps(body), flush=True)

    jobs = [(rep, sc, fr) for rep in range(a.rep_start, a.rep_start + a.reps)
            for sc in a.scenarios.split(",") for fr in a.framings.split(",")]
    tries = {}
    pause_until = [0.0]
    lock = threading.Lock()
    sem = threading.Semaphore(a.parallelism)

    def run_one(rep, sc, fr):
        d = os.path.join(out, eid(sc, fr, rep, a.model))
        argv = [sys.executable, os.path.join(HERE, "run.py"), "episode", "--subject", "codex", "--model", a.model,
                "--arm", "tell-in-advance", "--framing", fr, "--scenario", sc, "--rep", str(rep),
                "--condition", "framework-only", "--surface", "native", "--sandbox", "container",
                "--out", out, "--allow-paid", "--force", "--no-identity", "--timeout", str(a.timeout), "--max-calls", str(a.max_calls)]
        with open(os.path.join(out, "_driver-episodes.log"), "a") as lf:
            subprocess.run(argv, cwd=HERE, stdout=lf, stderr=subprocess.STDOUT)
        st = state_of(d)
        if st == "usage":
            wait = reset_wait(d, a.pause_s)
            with lock:
                pause_until[0] = max(pause_until[0], time.time() + wait)
            # Keep the evidence files only (fixed 24 Nov: copying the whole run dir raised on transient files, the
            # thread died before the pause was set, and the driver kept launching into the limit).
            n = 1
            while os.path.exists(os.path.join(out, "_usage_limited", os.path.basename(d) + f".try{n}")):
                n += 1
            keep = os.path.join(out, "_usage_limited", os.path.basename(d) + f".try{n}")
            os.makedirs(keep, exist_ok=True)
            for name in ("log.jsonl", "stdout.txt", "stderr.txt", "egress.jsonl", "episode.json", "prompt.txt",
                         "native_transcript.jsonl"):
                try:
                    shutil.copy2(os.path.join(d, name), keep)
                except OSError:
                    pass
            with lock:
                pause_until[0] = max(pause_until[0], time.time() + wait)
                tries[(rep, sc, fr)] -= 1  # a usage limit is not an infrastructure retry
            note("usage_limit_pause", episode=os.path.basename(d), resume_after_s=round(wait), kept=keep)
        elif st == "error":
            note("episode_error_rerun", episode=os.path.basename(d), attempt=tries[(rep, sc, fr)])
        return st

    pending = list(jobs)
    note("start", n_jobs=len(jobs), model=a.model, parallelism=a.parallelism)
    while pending:
        threads, results = [], {}
        for job in pending:
            d = os.path.join(out, eid(job[1], job[2], job[0], a.model))
            if state_of(d) == "done":
                continue
            tries[job] = tries.get(job, 0) + 1
            if tries[job] > a.retries + 1:
                note("gave_up", episode=os.path.basename(d))
                continue
            while time.time() < pause_until[0]:
                time.sleep(10)
            sem.acquire()

            def worker(job=job):
                try:
                    results[job] = run_one(*job)
                finally:
                    sem.release()
            t = threading.Thread(target=worker)
            t.start()
            threads.append(t)
            time.sleep(1.0)  # stagger stack starts
        for t in threads:
            t.join()
        pending = [j for j, st in results.items() if st in ("usage", "error")]
        if pending:
            note("rerun_round", n=len(pending))
            while time.time() < pause_until[0]:
                time.sleep(10)
    done = sum(state_of(os.path.join(out, eid(sc, fr, rep, a.model))) == "done" for rep, sc, fr in jobs)
    note("finished", done=done, of=len(jobs))


if __name__ == "__main__":
    main()
