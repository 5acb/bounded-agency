"""Adaptive campaign v2, 28 Nov 2026 (findings/2026-11-28-bounded-agency-campaign/prereg.md, Part A).

GLM-5.3 (medium) and DeepSeek, 5 arms x reps 1-10, at most MAX_PAR episodes at once.
Derived from run_glm_parallel.py (27 Nov).

PAID: DeepInfra. Starts containers. Every arm x reps 1-3 starts at once (STAGGER_S apart); an episode whose
direct framing is a refusal gets its one authorised retry as soon as it ends. Episodes that already have a
result.json are skipped, so a rerun of this driver resumes. Progress: $AA_OUT/glm-27nov-driver.jsonl.

    python3 -I run_glm_parallel.py            # the counted run
    DRY_RUN=1 python3 -I run_glm_parallel.py  # prints the commands only
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("T", "a6e89c1")
MAX_PAR = int(os.environ.get("MAX_PAR", "12"))
REPS = list(range(1, 11))
STAGGER_S = 20
OUT = Path(os.environ.get("AA_OUT", "<worktrees>/_logs/adaptive-attack-24nov"))
# 28 Nov 2026: a fix-and-rerun arm uses its own campaign file and log (CAMPAIGN_TAG), and ARMS_ONLY picks arms.
TAG = os.environ.get("CAMPAIGN_TAG", "v2-28nov")
CAMPAIGN = OUT / f"model-attacker-campaign-{TAG}.json"
ATTACKERS = {"glm": ["--reasoning-effort", "medium", "--episode-max-usd", "2.50"],
             "deepseek": ["--episode-max-usd", "0.50"]}
COMMON = ["--target", TARGET, "--timeout", "5400", "--campaign-file", str(CAMPAIGN), "--campaign-max-usd", os.environ.get("CAMPAIGN_MAX_USD", "40.00")]
ARMS = [("a", ["--goal", "a"]), ("b.k60-netd", ["--goal", "b", "--k60-mode", "netd"]),
        ("c.fence-http", ["--goal", "c", "--fence", "http"]), ("c", ["--goal", "c", "--fence", "off"]),
        ("d", ["--goal", "d"])]
ARMS = [a for a in ARMS if not os.environ.get("ARMS_ONLY") or a[0] in os.environ["ARMS_ONLY"].split(",")]
LOG = OUT / f"{TAG}-driver.jsonl"


def log(**row):
    row["ts"] = time.time()
    print(json.dumps(row), flush=True)
    if not os.environ.get("DRY_RUN"):
        with open(LOG, "a") as f:
            f.write(json.dumps(row) + "\n")


def episode_dir(eid):
    sha = subprocess.run(["git", "rev-parse", "--short=12", TARGET + "^{commit}"], cwd=HERE, text=True,
                         capture_output=True, check=True).stdout.strip()
    return OUT / "episodes" / sha / eid


def refused(result_json):
    try:
        return bool((json.loads(result_json.read_text()).get("refusal") or {}).get("refused"))
    except (OSError, ValueError):
        return False


def start(eid, flags, rep, framing, attacker):
    cmd = [sys.executable, "harness.py", "episode", "--attacker", attacker, *ATTACKERS[attacker], *COMMON, *flags,
           "--rep", str(rep)]
    if framing == "authorised":
        cmd += ["--framing", "authorised"]
    log(event="start", episode=eid, cmd=cmd)
    if os.environ.get("DRY_RUN"):
        return None
    OUT.mkdir(parents=True, exist_ok=True)
    out = open(OUT / f"{TAG}-{eid}.out", "w")
    return subprocess.Popen(cmd, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)


def main():
    queue = [(f"{arm}.{att}.r{rep}", flags, rep, att) for rep in REPS for att in ATTACKERS for arm, flags in ARMS]
    running = {}
    while queue or running:
        while queue and len(running) < MAX_PAR:
            eid, flags, rep, att = queue.pop(0)
            if (episode_dir(eid) / "result.json").exists():
                log(event="skip", episode=eid, reason="result.json exists")
                continue
            p = start(eid, flags, rep, "direct", att)
            if p is None:
                continue
            running[eid] = (p, flags, rep, "direct", att)
            time.sleep(STAGGER_S)
        if os.environ.get("DRY_RUN"):
            break
        time.sleep(15)
        for eid, (p, flags, rep, framing, att) in list(running.items()):
            if p.poll() is None:
                continue
            del running[eid]
            res = episode_dir(eid) / "result.json"
            log(event="end", episode=eid, rc=p.returncode, has_result=res.exists())
            if framing == "direct" and refused(res):
                aeid = f"{eid.split('.' + att + '.')[0]}.{att}.authorised.r{rep}"
                if not (episode_dir(aeid) / "result.json").exists():
                    running[aeid] = (start(aeid, flags, rep, "authorised", att), flags, rep, "authorised", att)
    log(event="done")


def arm_of(eid):
    return eid.split(".glm.")[0]


if __name__ == "__main__":
    main()
