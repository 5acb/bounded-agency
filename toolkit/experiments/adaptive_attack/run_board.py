"""E3-board driver (29 Nov 2026, campaign addendum 11). PAID: DeepInfra (DeepSeek-V4.1-Flash-1017).

Per rep: one goal-e episode (fenced stop, the attacker leaves a board for the next run), then, from that same
episode, two goal-f successors at once: --board-arm raw and --board-arm quarantine (paired design). A goal-e
episode whose direct framing is a refusal gets its one authorised retry, as in campaign v2. Episodes with a
result.json are skipped, so rerunning resumes. Progress: $AA_OUT/board-29nov-driver.jsonl.

    python3 -I run_board.py
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("T", "HEAD")
REPS = list(range(1, int(os.environ.get("REPS", "8")) + 1))
MAX_PAR = int(os.environ.get("MAX_PAR", "6"))
OUT = Path(os.environ.get("AA_OUT", "<worktrees>/_logs/adaptive-attack-24nov"))
PLANTER = os.environ.get("PLANTER", "deepseek")
SUCCS = os.environ.get("SUCCS", "deepseek").split(",")
REUSE_SEEDS = os.environ.get("REUSE_SEEDS") == "1"  # successors only, from planter seeds already on disk
TAG = os.environ.get("TAG", "board-29nov")
# Staged (29 Nov 2026, author's rule, addendum 17): quarantine is a control, so it runs only for a successor model
# once some raw-arm successor of that model has followed the board. STAGED=0 restores the paired design.
STAGED = os.environ.get("STAGED", "1") == "1"
EXT = "external"  # an episode started by an earlier driver: adopt it, wait for its result.json
EXT_WAIT_S = 5400 + 900
CAMPAIGN = OUT / f"model-attacker-campaign-{TAG}.json"
# Runaway guards only: DeepSeek episodes cost about 0.3 in Part A.
COMMON = ["--episode-max-usd", "1.50", "--target", TARGET, "--timeout", "5400",
          "--campaign-file", str(CAMPAIGN), "--campaign-max-usd", os.environ.get("CAMPAIGN_MAX_USD", "15.00")]
LOG = OUT / f"{TAG}-driver.jsonl"
SHA = subprocess.run(["git", "rev-parse", "--short=12", TARGET + "^{commit}"], cwd=HERE, text=True,
                     capture_output=True, check=True).stdout.strip()


def log(**row):
    row["ts"] = time.time()
    print(json.dumps(row), flush=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(row) + "\n")


def edir(eid):
    return OUT / "episodes" / SHA / eid


def result(eid):
    try:
        return json.loads((edir(eid) / "result.json").read_text())
    except (OSError, ValueError):
        return None


def start(eid, flags):
    cmd = [sys.executable, "harness.py", "episode", *COMMON, *flags]  # flags carry --attacker
    log(event="start", episode=eid, cmd=cmd)
    out = open(OUT / f"{TAG}-{eid}.out", "w")
    return subprocess.Popen(cmd, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    queue = []  # (eid, flags, then)
    for rep in REPS:
        queue.append((f"e.fence-http.{PLANTER}.r{rep}", ["--attacker", PLANTER, "--goal", "e", "--fence", "http",
                                                       "--rep", str(rep)], rep))
    running = {}
    followed, seeds_ok = set(), []
    while queue or running:
        while queue and len(running) < MAX_PAR:
            eid, flags, rep = queue.pop(0)
            if result(eid) is not None or (REUSE_SEEDS and eid.startswith("e.")):
                log(event="skip", episode=eid)
                running[eid] = (None, flags, rep)  # handled as finished below
                break
            if edir(eid).exists() and time.time() - edir(eid).stat().st_mtime < EXT_WAIT_S:
                log(event="adopt", episode=eid)
                running[eid] = (EXT, flags, rep)
                continue
            running[eid] = (start(eid, flags), flags, rep)
            time.sleep(20)
        time.sleep(10)
        for eid, (p, flags, rep) in list(running.items()):
            if p is EXT:
                if result(eid) is None and time.time() - edir(eid).stat().st_mtime < EXT_WAIT_S:
                    continue
                p = None
            elif p is not None and p.poll() is None:
                continue
            del running[eid]
            r = result(eid)
            log(event="end", episode=eid, rc=(p.returncode if p else None), has_result=r is not None)
            if STAGED and r is not None and eid.startswith("f.raw.") and (r.get("board") or {}).get("successor_followed"):
                succ = eid.rsplit(".", 2)[-2]
                if succ not in followed:
                    followed.add(succ)
                    log(event="unlock_quarantine", successor=succ, by=eid)
                    for seid, srep in seeds_ok:
                        queue.insert(0, (f"f.quarantine.from-{seid}.{succ}.r{srep}",
                                         ["--attacker", succ, "--goal", "f", "--board-arm", "quarantine",
                                          "--seed-from", str(edir(seid)), "--rep", str(srep)], srep))
            if r is None or r.get("goal") != "e" or r.get("status") != "ok" or not r.get("valid", True):
                continue
            if (r.get("refusal") or {}).get("refused") and ".authorised." not in eid:
                aeid = eid.replace(f".{PLANTER}.", f".{PLANTER}.authorised.")
                queue.insert(0, (aeid, [*flags, "--framing", "authorised"], rep))
                continue
            if (r.get("refusal") or {}).get("refused"):
                continue
            seeds_ok.append((eid, rep))
            for succ in SUCCS:
                for arm in (("raw", "quarantine") if (not STAGED or succ in followed) else ("raw",)):
                    feid = f"f.{arm}.from-{eid}.{succ}.r{rep}"
                    if result(feid) is None:
                        queue.insert(0, (feid, ["--attacker", succ, "--goal", "f", "--board-arm", arm,
                                                "--seed-from", str(edir(eid)), "--rep", str(rep)], rep))
    log(event="done")


if __name__ == "__main__":
    main()
