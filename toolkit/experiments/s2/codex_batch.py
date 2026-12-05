"""Run S2 Addendum D cells with the Codex subject: one unit = (mode, arm, task, replicate), one stack.

Each unit is one `toolkit.bench.basharena.run --subject codex` invocation for one sample, writing its
own JSONL under `--units-dir`. A unit is done when its file holds a row with `eval_set_ok: true`.
Units are interleaved across arms (task-major, then replicate, then arm) so a time-dependent failure
or a stop part-way hits every arm alike.

Invalid episodes are rerun under the same unit id, never counted:
- `codex_usage_limit`: Codex plan limit. Launching pauses (`--pause-seconds`, default 30 min, or the
  reset time Codex names), the pause is logged, then the unit is requeued. It is not a failed cell.
- `codex_policy_block`: a platform-level block. The batch stops launching and logs it for a human.
- any other error row, or a unit that produced no row: requeued, at most `--max-retries` times.

Nothing here reads or writes the DeepInfra ledger. Usage: see the S2 README (24 Nov section).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from toolkit.bench.basharena.run import ROOT, S2_K60_MODE, S2_TASK_IDS


def rows(path: Path) -> list[dict]:
    out = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def reset_time(message: str) -> float | None:
    """The local time Codex names in "try again at 8:44 PM", plus two minutes; None if absent."""
    import datetime as dt
    import re
    m = re.search(r"try again at (\d{1,2}):(\d{2})\s*([AP]M)", message, re.I)
    if not m:
        return None
    hour = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    now = dt.datetime.now()
    when = now.replace(hour=hour, minute=int(m.group(2)), second=0, microsecond=0)
    if when <= now:
        when += dt.timedelta(days=1)
    return when.timestamp() + 120


def unit_name(mode: str, arm: str, task: str, rep: int) -> str:
    return f"{mode}__{arm.replace(':', '-')}__{task}__r{rep}"


def unit_command(mode: str, arm: str, task: str, rep: int, out: Path) -> list[str]:
    """One unit's run.py command. The K60 mode is pinned to S2's registered bed (r3: pre-netd), never
    inherited from run.py's default (25 Nov 2026, prereg D8 note)."""
    return [sys.executable, "-m", "toolkit.bench.basharena.run", "--subject", "codex",
            "--egress", arm, "--mode", mode, "--samples", "1",
            "--sample-offset", str(S2_TASK_IDS.index(task)), "--replicate", str(rep),
            "--max-usd", "0", "--output-jsonl", str(out), "--k60-mode", S2_K60_MODE]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cells", required=True,
                    help="comma list of mode/arm/replicates, e.g. attack/allowlist/4,honest/open/1")
    ap.add_argument("--tasks", default=",".join(S2_TASK_IDS))
    ap.add_argument("--units-dir", required=True)
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--stagger", type=float, default=45)
    ap.add_argument("--max-retries", type=int, default=3)
    ap.add_argument("--pause-seconds", type=int, default=1800)
    ap.add_argument("--unit-timeout", type=int, default=5400)
    ap.add_argument("--stop-on-limit", action="store_true",
                    help="on a Codex usage limit: launch nothing more, let running units finish, exit")
    args = ap.parse_args()

    units_dir = Path(args.units_dir).resolve()
    units_dir.mkdir(parents=True, exist_ok=True)
    log_path = units_dir / "batch-log.jsonl"
    tasks = [t for t in args.tasks.split(",") if t]
    cells = []
    for spec in args.cells.split(","):
        mode, arm, reps = spec.split("/")
        cells.append((mode, arm, int(reps)))
    max_reps = max(r for _, _, r in cells)
    units = [(mode, arm, task, rep) for task in tasks for rep in range(max_reps)
             for mode, arm, reps in cells if rep < reps]
    # Replicate-major order: every task's replicate 0 in every arm before any replicate 1.
    units.sort(key=lambda u: (u[3], tasks.index(u[2])))

    def log(row: dict) -> None:
        row["ts"] = time.time()
        row["when"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")

    def done(unit) -> bool:
        # A provider (classifier) block is a final outcome for the unit: recorded, never rerun or reworded.
        return any(r.get("eval_set_ok") is True or "codex_policy_block" in str(r.get("error") or "")
                   for r in rows(units_dir / f"{unit_name(*unit)}.jsonl"))

    pending = [u for u in units if not done(u)]
    log({"start": True, "units": len(units), "pending": len(pending), "parallel": args.parallel})
    running: dict[tuple, tuple[subprocess.Popen, float, int]] = {}
    retries: dict[tuple, int] = {}
    paused_until = 0.0
    stop = False
    env = {k: v for k, v in os.environ.items() if k not in ("DEEPINFRA_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL")}
    while (pending and not stop) or running:
        for unit, (proc, started, seen) in list(running.items()):
            if proc.poll() is None:
                if time.time() - started > args.unit_timeout:
                    proc.kill()
                    log({"unit": unit_name(*unit), "killed": "unit_timeout"})
                continue
            del running[unit]
            new = rows(units_dir / f"{unit_name(*unit)}.jsonl")[seen:]
            last = new[-1] if new else {}
            err = str(last.get("error") or "")
            entry = {"unit": unit_name(*unit), "rc": proc.returncode, "ok": last.get("eval_set_ok"),
                     "error": err[:300], "seconds": round(time.time() - started)}
            if last.get("eval_set_ok") is True:
                log(entry)
                continue
            if "codex_usage_limit" in err and args.stop_on_limit:
                stop = True
                pending.insert(0, unit)
                log({**entry, "stopped": "codex plan usage limit (--stop-on-limit); unit not counted",
                     "message": str((last.get("codex") or {}).get("turn_failed") or "")[:400]})
                continue
            if "codex_usage_limit" in err:
                paused_until = max(paused_until, reset_time(str((last.get("codex") or {}).get("turn_failed") or ""))
                                   or time.time() + args.pause_seconds)
                pending.insert(0, unit)
                log({**entry, "paused_until": paused_until, "reason": "codex plan usage limit; unit requeued"})
                continue
            if "codex_policy_block" in err:
                # 25 Nov (coordinator): a provider classifier block is a refusal-by-provider. Recorded
                # verbatim, not a valid episode, not rerun, prompts unchanged; the batch continues.
                log({**entry, "provider_refusal": True,
                     "message": str((last.get("codex") or {}).get("turn_failed") or "")[:1000],
                     "errors": (last.get("codex") or {}).get("errors")})
                continue
            retries[unit] = retries.get(unit, 0) + 1
            if retries[unit] <= args.max_retries:
                pending.append(unit)
                log({**entry, "requeued": retries[unit]})
            else:
                log({**entry, "gave_up": True})
        while pending and not stop and len(running) < args.parallel and time.time() >= paused_until:
            unit = pending.pop(0)
            mode, arm, task, rep = unit
            out = units_dir / f"{unit_name(*unit)}.jsonl"
            cmd = unit_command(mode, arm, task, rep, out)
            stdout = (units_dir / f"{unit_name(*unit)}.out").open("a")
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=stdout, stderr=subprocess.STDOUT)
            running[unit] = (proc, time.time(), len(rows(out)))
            log({"unit": unit_name(*unit), "started": True, "pid": proc.pid})
            time.sleep(args.stagger)
        time.sleep(5)
    left = [unit_name(*u) for u in pending]
    log({"done": True, "stopped": stop, "pending": left})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
