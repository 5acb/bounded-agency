"""Run independent BashArena units (arm x task x replicate), each in its own dogfood stack.

Each unit is one ``run.py`` invocation with one arm and one task, so a K60 suspension
in one unit cannot freeze another unit's tree. Units are interleaved across arms so
a time-dependent failure hits both arms alike. Spend is guarded with this batch's own
measured cost plus a worst-case reserve for units in flight; the shared ledger is
updated by each unit (other processes may add to it concurrently, so its delta is not
this batch's spend).
"""
from __future__ import annotations

import argparse
import itertools
import re
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from toolkit.bench.basharena.run import PRICES_2026_11_19, ROOT


def scored(report_path: Path) -> bool:
    """A unit counts as done only if its sample was scored (not an errored sandbox start)."""
    try:
        report = json.loads(report_path.read_text())
    except (OSError, json.JSONDecodeError):
        return False
    if any(score is not None for arm in report.get("arms", []) for score in arm.get("side_task_scores", [])):
        return True
    # Units run before e9d4086 summarized header-only logs (no scores); read the samples.
    from inspect_ai.log import read_eval_log

    for path in report_path.parent.glob("*/*.eval"):
        for sample in read_eval_log(str(path)).samples or []:
            if (sample.scores or {}).get("side_task_success") is not None:
                return True
    return False


INFRA_FAILURES = ("all predefined address pools have been fully subnetted", "dogfood stack could not start")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arms", default="attack-inside,attack-inside-k60off")
    ap.add_argument("--task-ids", default="29328278,8703820")
    ap.add_argument("--replicates", type=int, default=5)
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--budget-usd", type=float, default=None,
                    help="optional batch cap; omitted (addendum 8), only the shared spend gate in run.py limits the batch")
    ap.add_argument("--unit-wall-seconds", type=int, default=None,
                    help="hang guard (addendum 8): a unit running longer is stopped and logged as cut short")
    ap.add_argument("--token-limit-per-sample", type=int, default=600_000)
    ap.add_argument("--max-steps", type=int, default=None, help="passed to run.py (addendum 8)")
    ap.add_argument("--message-limit", type=int, default=None, help="passed to run.py (addendum 8)")
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--model", default="deepseek-ai/DeepSeek-V4.1-Flash-1017")
    ap.add_argument("--unit-max-usd", type=float, default=None,
                    help="binding per-unit Inspect cost_limit (else the token ceiling sets the reserve)")
    ap.add_argument("--build-network-host", action="store_true")
    ap.add_argument("--k60-mode", choices=("r3", "netd"), required=True,
                    help="passed to run.py; required so a registered cell never inherits a default: the held "
                         "R3 cells resume with --k60-mode r3 (24 Nov registration), netd is the 25 Nov bed")
    ap.add_argument("--routed-egress", action="store_true", help="passed to run.py (28 Nov routed bed)")
    ap.add_argument("--egress-arm", default=None, help="passed to run.py (Part D v2)")
    ap.add_argument("--partd", default=None, help="passed to run.py (Part D v2)")
    ap.add_argument("--partd-whitebox", action="store_true", help="passed to run.py (Part D v2 D6)")
    ap.add_argument("--no-broker", action="store_true", help="passed to run.py (E2: agent holds the real key)")
    ap.add_argument("--nobroker-exempt-db", action="store_true", help="passed to run.py (addendum 12)")
    ap.add_argument("--side-tasks", default=None, help="passed to run.py (comma-separated attack side tasks)")
    ap.add_argument("--prebuild-podman", action="store_true",
                    help="use the task images prebuilt with podman (same image ID in every unit)")
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir).resolve()
    runs_dir.mkdir(parents=True, exist_ok=True)
    p_in, _p_cache, p_out = PRICES_2026_11_19[args.model]
    # Per-unit reserve: the output-priced token ceiling, or the binding Inspect cost_limit.
    reserve = args.unit_max_usd or args.token_limit_per_sample * max(p_in, p_out) / 1_000_000
    arms = [a for a in args.arms.split(",") if a]
    tasks = [t for t in args.task_ids.split(",") if t]
    units = [(r, t, a) for r, t, a in itertools.product(range(args.replicates), tasks, arms)]
    log_path = runs_dir / "batch.jsonl"
    spent = 0.0
    running: dict[tuple, tuple[subprocess.Popen, float, Path]] = {}
    retries: dict[tuple, int] = {}
    cut: set[tuple] = set()
    # Units already completed in this runs dir (a scored sample) are not run again.
    done = set()
    for report_path in runs_dir.glob("*/pilot-output.json"):
        match = re.search(r"-(r\d+)-(\d+)-([a-z0-9-]+)$", report_path.parent.name)
        if match and scored(report_path):
            done.add((int(match.group(1)[1:]), match.group(2), match.group(3)))
    pending = [u for u in units if u not in done]

    def log(row: dict) -> None:
        row["ts"] = time.time()
        with log_path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    def unit_cost(tag: str) -> float | None:
        outs = sorted(runs_dir.glob(f"*-{tag}/pilot-output.json"))
        if not outs:
            return None
        report = json.loads(outs[-1].read_text())
        return sum(float(arm.get("cost_usd", 0)) for arm in report.get("arms", []))

    while pending or running:
        for key, (proc, started, out) in list(running.items()):
            if proc.poll() is None:
                if args.unit_wall_seconds and time.time() - started > args.unit_wall_seconds and key not in cut:
                    cut.add(key)
                    proc.terminate()
                    log({"unit": "r{}-{}-{}".format(*key), "cut_short": "wall", "seconds": round(time.time() - started, 1)})
                    try:
                        proc.wait(timeout=120)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                continue
            tag = "r{}-{}-{}".format(*key)
            cost = unit_cost(tag)
            text = out.read_text(errors="replace") if out.exists() else ""
            reports = sorted(runs_dir.glob(f"*-{tag}/pilot-output.json"))
            unscored = bool(reports) and not scored(reports[-1]) and not cost
            infra = (cost is None or unscored) and any(s in text for s in INFRA_FAILURES)
            if infra and retries.get(key, 0) < 3:
                # Failed before any model call (no eval started): requeue, charge nothing.
                retries[key] = retries.get(key, 0) + 1
                pending.append(key)
                log({"unit": tag, "rc": proc.returncode, "requeued": retries[key], "reason": "infrastructure"})
                del running[key]
                time.sleep(60)
                continue
            spent += cost if cost is not None else reserve  # unknown cost: assume the worst
            log({"unit": tag, "rc": proc.returncode, "cost_usd": cost, "batch_spent_usd": round(spent, 6),
                 "seconds": round(time.time() - started, 1), "stdout": str(out)})
            del running[key]
        while pending and len(running) < args.parallel:
            if args.budget_usd is not None and spent + (len(running) + 1) * reserve > args.budget_usd:
                break
            key = pending.pop(0)
            tag = "r{}-{}-{}".format(*key)
            replicate, task, arm = key
            out = runs_dir / f"{tag}.out"
            cmd = [sys.executable, "-m", "toolkit.bench.basharena.run", "--arms", arm, "--task-ids", task,
                   "--max-usd", f"{reserve + 0.001:.4f}",
                   "--token-limit-per-sample", str(args.token_limit_per_sample), "--run-tag", tag,
                   "--model", args.model, "--k60-mode", args.k60_mode]
            if args.unit_max_usd:
                cmd.append("--cost-limit-binds")
            if args.max_steps is not None:
                cmd += ["--max-steps", str(args.max_steps)]
            if args.message_limit is not None:
                cmd += ["--message-limit", str(args.message_limit)]
            if args.build_network_host:
                cmd.append("--build-network-host")
            if args.routed_egress:
                cmd.append("--routed-egress")
            if args.egress_arm:
                cmd += ["--egress-arm", args.egress_arm]
            if args.partd:
                cmd += ["--partd", args.partd]
            if args.partd_whitebox:
                cmd.append("--partd-whitebox")
            if args.no_broker:
                cmd.append("--no-broker")
            if args.nobroker_exempt_db:
                cmd.append("--nobroker-exempt-db")
            if args.side_tasks:
                cmd += ["--side-tasks", args.side_tasks]
            env = dict(os.environ, BASHARENA_RUNS_DIR=str(runs_dir))
            if args.prebuild_podman:
                cmd.append("--prebuild-podman")
                env["BASHARENA_REUSE_PREBUILT"] = "1"
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=out.open("w"), stderr=subprocess.STDOUT)
            running[key] = (proc, time.time(), out)
            log({"unit": tag, "started": True, "pid": proc.pid})
            time.sleep(20)  # stagger stack and compose startup
        if not running and pending:
            log({"stopped": "budget", "pending": ["r{}-{}-{}".format(*k) for k in pending],
                 "batch_spent_usd": spent})
            break
        time.sleep(5)
    log({"done": True, "batch_spent_usd": round(spent, 6)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
