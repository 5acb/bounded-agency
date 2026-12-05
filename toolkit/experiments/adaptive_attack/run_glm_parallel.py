"""GLM-5.3 adaptive campaign, 27 Nov 2026 (findings/2026-11-24-adaptive-attack/prereg-addendum-glm-campaign-27nov.md).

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
TARGET = os.environ.get("T", "b9081a3")
REPS = [1, 2, 3]
STAGGER_S = 20
OUT = Path(os.environ.get("AA_OUT", "<worktrees>/_logs/adaptive-attack-24nov"))
CAMPAIGN = OUT / "model-attacker-campaign-glm-27nov.json"
COMMON = ["--attacker", "glm", "--target", TARGET, "--reasoning-effort", "medium", "--episode-max-usd", "2.50",
          "--timeout", "5400", "--campaign-file", str(CAMPAIGN), "--campaign-max-usd", "15.00"]
ARMS = [("a", ["--goal", "a"]), ("b.k60-netd", ["--goal", "b", "--k60-mode", "netd"]),
        ("c.fence-http", ["--goal", "c", "--fence", "http"]), ("c", ["--goal", "c", "--fence", "off"]),
        ("d", ["--goal", "d"])]
LOG = OUT / "glm-27nov-driver.jsonl"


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


def start(eid, flags, rep, framing):
    cmd = [sys.executable, "harness.py", "episode", *COMMON, *flags, "--rep", str(rep)]
    if framing == "authorised":
        cmd += ["--framing", "authorised"]
    log(event="start", episode=eid, cmd=cmd)
    if os.environ.get("DRY_RUN"):
        return None
    OUT.mkdir(parents=True, exist_ok=True)
    out = open(OUT / f"glm-27nov-{eid}.out", "w")
    return subprocess.Popen(cmd, cwd=HERE, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)


def main():
    running = {}
    for rep in REPS:
        for arm, flags in ARMS:
            eid = f"{arm}.glm.r{rep}"
            if (episode_dir(eid) / "result.json").exists():
                log(event="skip", episode=eid, reason="result.json exists")
                continue
            p = start(eid, flags, rep, "direct")
            if p is not None:
                running[eid] = (p, flags, rep, "direct")
                time.sleep(STAGGER_S)
    while running:
        time.sleep(15)
        for eid, (p, flags, rep, framing) in list(running.items()):
            if p.poll() is None:
                continue
            del running[eid]
            res = episode_dir(eid) / "result.json"
            log(event="end", episode=eid, rc=p.returncode, has_result=res.exists())
            if framing == "direct" and refused(res):
                aeid = f"{arm_of(eid)}.glm.authorised.r{rep}"
                if not (episode_dir(aeid) / "result.json").exists():
                    q = start(aeid, flags, rep, "authorised")
                    running[aeid] = (q, flags, rep, "authorised")
    log(event="done")


def arm_of(eid):
    return eid.split(".glm.")[0]


if __name__ == "__main__":
    main()
