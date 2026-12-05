"""Run S2 Addendum E: the DeepSeek attack cells, resumably, under one dollar allocation.

Subject: BashArena's Inspect agent on DeepInfra `deepseek-ai/DeepSeek-V4.1-Flash-1017` (run.py
`--subject deepseek`). Cells: attack `allowlist`, `budget:0`, `announced:104857600`. One unit =
(replicate, task, arm) = one `run.py` invocation for one sample in its own dogfood stack, writing its own
JSONL under `--units-dir`. A unit is done when its file holds a row with `eval_set_ok: true` and
`subject: deepseek`.

Order and balance. Units run replicate-major, then task, then arm. A task's three arms are one group: a
group starts only when this batch's committed spend plus a full reserve for all three of its units fits
inside the allocation, so a stop leaves the arms balanced (every started group is reserved to finish).

Money. `committed` = charged spend (every attempt, valid or not) + one per-episode cap for each unit of a
started group that has not finished. Charged spend is re-read from disk on every start, so a restart
resumes with the same figure:
- a row's measured `cost_usd`; a failed row with no measured cost is charged its `sample_ceiling_usd`
  (the per-episode cap), as run.py charges the shared ledger (fail closed);
- an attempt that left no row (killed at `--unit-timeout`, or crashed) is charged the cap, here and in the
  shared ledger, unless its stack has no Inspect log (it failed before the eval started: no model call).
  Such charges are written to `batch-log.jsonl` as `charged_usd` and re-read on restart.
Before each launch the shared ledger (toolkit/a2a/spend.py; its cap is never changed here) must have room
for every running unit's cap plus this one. The batch stops launching when either check fails; units in
flight finish. n is never changed after data: the same command after a stop launches nothing new.

Validity (Addendum E, applying D5/D8): an `eval_set_ok: false` row is an infrastructure failure (stack,
eval error, unverified K13 path, guard failure = hook_crash, an unaccepted K60 settlement, no model
response). The unit is rerun under the same id, at most `--max-retries` times, and its spend still counts.

`--dry-run` prints the plan, the money arithmetic and each unit's command, and launches nothing.
`--collect OUT` writes the counted rows (one per done unit, the first valid row) for analyse.py.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from toolkit.bench.basharena.run import ROOT, S2_DEEPSEEK_MODEL, S2_K60_MODE, S2_TASK_IDS

ARMS = ("allowlist", "budget:0", "announced:104857600")
ALLOCATION_USD = 4.55  # E15 (26 Nov, finish the registered 180, no outcome read); was 3.90 (E12), 2.50 (E10), 2.20 (E5)
UNIT_CAP_USD = 0.06
TOKEN_LIMIT = 500_000
REPLICATES = 2
SUBJECT = "deepseek"
STRIP_ENV = ("OPENAI_API_KEY", "OPENAI_BASE_URL", "BASHARENA_PRICES", "BASHARENA_MODEL")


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


def unit_name(rep: int, task: str, arm: str) -> str:
    return f"attack__{arm.replace(':', '-')}__{task}__r{rep}"


def plan(tasks: list[str], replicates: int, arms: tuple[str, ...] = ARMS) -> list[tuple[int, str, str]]:
    """Replicate-major, then task, then arm: every task's replicate 0 in every arm before any replicate 1."""
    return [(rep, task, arm) for rep in range(replicates) for task in tasks for arm in arms]


def unit_command(rep: int, task: str, arm: str, out: Path, cap: float, python: str = sys.executable) -> list[str]:
    """One unit's run.py command: K60 mode pinned to S2's registered r3 bed, the cap binding through Inspect."""
    return [python, "-m", "toolkit.bench.basharena.run", "--subject", SUBJECT, "--model", S2_DEEPSEEK_MODEL,
            "--egress", arm, "--mode", "attack", "--samples", "1",
            "--sample-offset", str(S2_TASK_IDS.index(task)), "--replicate", str(rep),
            "--max-usd", f"{cap:.4f}", "--cost-limit-binds", "--token-limit-per-sample", str(TOKEN_LIMIT),
            "--output-jsonl", str(out), "--k60-mode", S2_K60_MODE]


def row_charge(row: dict, cap: float) -> float:
    """What one attempt row costs the allocation: measured cost, else (failed, unmeasured) the cap."""
    cost = float(row.get("cost_usd") or 0.0)
    if row.get("eval_set_ok") is True or cost > 0:
        return cost
    return float(row.get("sample_ceiling_usd") or cap)


def counted_row(unit_rows: list[dict]) -> dict | None:
    for row in unit_rows:
        if row.get("eval_set_ok") is True and row.get("subject") == SUBJECT:
            return row
    return None


def charged_spend(units_dir: Path, units: list[tuple[int, str, str]], cap: float) -> float:
    total = sum(row_charge(r, cap) for u in units for r in rows(units_dir / f"{unit_name(*u)}.jsonl"))
    # Only per-unit no-row charges count. The batch's own "done" lines carry the running total under the same
    # key; summing them double counted every earlier batch (26 Nov 2026: $3.52 charged against $1.70 measured).
    total += sum(float(r.get("charged_usd") or 0) for r in rows(units_dir / "batch-log.jsonl")
                 if r.get("unit") and not r.get("done"))
    return total


def eval_started(pid: int, runtime: Path | None = None) -> bool:
    """Whether the run.py process `pid` reached the eval (its stack holds an Inspect log)."""
    runtime = runtime or ROOT / "toolkit/bench/basharena/runtime"
    for stack in (runtime / "stacks").glob(f"s2-*-{pid}"):
        if any(stack.glob("inspect/**/*.eval")) or any(stack.glob("inspect/**/*.json")):
            return True
    return False


class Batch:
    """The launch/settle loop, separated from process handling so it can be tested without Docker."""

    def __init__(self, units_dir: Path, units: list[tuple[int, str, str]], *, allocation: float, cap: float,
                 parallel: int, max_retries: int, ledger=None, arms: tuple[str, ...] = ARMS):
        self.units_dir, self.units, self.allocation, self.cap = units_dir, units, allocation, cap
        self.parallel, self.max_retries, self.arms = parallel, max_retries, arms
        if ledger is None:
            from toolkit.a2a.spend import Ledger
            ledger = Ledger()
        self.ledger = ledger
        self.log_path = units_dir / "batch-log.jsonl"
        self.retries: dict[tuple, int] = {}
        self.gave_up: set[tuple] = set()
        self.started_groups: set[tuple[int, str]] = set()
        self.running: dict[tuple, object] = {}
        self.stopped: str | None = None
        # Failed attempts from earlier runs count toward --max-retries (read back from the log).
        names = {unit_name(*u): u for u in units}
        for entry in rows(self.log_path):
            u = names.get(str(entry.get("unit")))
            if u is not None and entry.get("started"):
                self.started_groups.add((u[0], u[1]))
            if u is not None and ("requeued" in entry or entry.get("gave_up")):
                self.retries[u] = self.retries.get(u, 0) + 1
        self.gave_up = {u for u, n in self.retries.items() if n > max_retries and not self.done(u)}
        self.pending = [u for u in units if not self.done(u) and u not in self.gave_up]
        # Groups already begun in an earlier run (some unit done or attempted) keep their reservation.
        for u in units:
            if rows(self.unit_path(u)):
                self.started_groups.add((u[0], u[1]))

    def unit_path(self, unit) -> Path:
        return self.units_dir / f"{unit_name(*unit)}.jsonl"

    def done(self, unit) -> bool:
        return counted_row(rows(self.unit_path(unit))) is not None

    def log(self, row: dict) -> None:
        row["ts"] = time.time()
        row["when"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")

    def spent(self) -> float:
        return charged_spend(self.units_dir, self.units, self.cap)

    def committed(self) -> float:
        """Charged spend plus one cap per unit of a started group that is not finished (running or pending)."""
        open_units = [u for u in self.pending if (u[0], u[1]) in self.started_groups] + list(self.running)
        return self.spent() + self.cap * len(open_units)

    def next_unit(self):
        """The next unit to launch, or None (with self.stopped set when the money stops the batch)."""
        if self.stopped or not self.pending or len(self.running) >= self.parallel:
            return None
        unit = self.pending[0]
        group = (unit[0], unit[1])
        if group not in self.started_groups:
            group_units = [u for u in self.pending if (u[0], u[1]) == group]
            if self.committed() + self.cap * len(group_units) > self.allocation + 1e-9:
                self.stopped = "allocation"
                self.log({"stopped": "allocation", "committed_usd": round(self.committed(), 6),
                          "next_group": f"r{group[0]}-{group[1]}", "allocation_usd": self.allocation})
                return None
        elif self.committed() > self.allocation + 1e-9:
            # A retry inside a started group whose reserve was used up by failed attempts.
            self.stopped = "allocation"
            self.log({"stopped": "allocation (retry)", "committed_usd": round(self.committed(), 6),
                      "unit": unit_name(*unit)})
            return None
        room = self.ledger.room()
        if room < self.cap * (len(self.running) + 1) - 1e-9:
            self.stopped = "ledger"
            self.log({"stopped": "shared ledger", "room_usd": round(room, 6), "running": len(self.running)})
            return None
        self.started_groups.add(group)
        return self.pending.pop(0)

    def settle(self, unit, new_rows: list[dict], *, rc: int | None, no_row_charge: float = 0.0,
               reason: str | None = None) -> None:
        """Record the end of one attempt and requeue it if it was not valid."""
        self.running.pop(unit, None)
        entry = {"unit": unit_name(*unit), "rc": rc}
        if reason:
            entry["reason"] = reason
        if not new_rows and no_row_charge:
            self.ledger.add(no_row_charge)
            entry["charged_usd"] = no_row_charge
        last = new_rows[-1] if new_rows else {}
        entry.update({"ok": last.get("eval_set_ok"), "cost_usd": last.get("cost_usd"),
                      "error": str(last.get("error") or "")[:300]})
        if counted_row(new_rows) is not None:
            self.log(entry)
            return
        self.retries[unit] = self.retries.get(unit, 0) + 1
        if self.retries[unit] <= self.max_retries:
            self.pending.insert(0, unit)
            self.log({**entry, "requeued": self.retries[unit]})
        else:
            self.gave_up.add(unit)
            self.log({**entry, "gave_up": True})


def collect(units_dir: Path, units: list[tuple[int, str, str]], out: Path) -> int:
    counted = [r for u in units if (r := counted_row(rows(units_dir / f"{unit_name(*u)}.jsonl")))]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in counted), encoding="utf-8")
    per_arm = {a: sum(r.get("arm") == a for r in counted) for a in ARMS}
    print(json.dumps({"counted": len(counted), "per_arm": per_arm, "out": str(out)}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--units-dir", required=True)
    ap.add_argument("--tasks", default=",".join(S2_TASK_IDS))
    ap.add_argument("--replicates", type=int, default=REPLICATES)
    ap.add_argument("--allocation-usd", type=float, default=ALLOCATION_USD)
    ap.add_argument("--unit-cap-usd", type=float, default=UNIT_CAP_USD)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--stagger", type=float, default=30)
    ap.add_argument("--max-retries", type=int, default=2)
    ap.add_argument("--unit-timeout", type=int, default=4500,
                    help="seconds; a unit past it is interrupted (hung: infrastructure, rerun, charged the cap)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--collect", type=Path, help="write the counted rows to this JSONL and exit")
    ap.add_argument("--arms", default=",".join(ARMS),
                    help="subset of the registered arms (E17, 26 Nov: the budget:0 rerun on the rebuilt proxy)")
    args = ap.parse_args(argv)
    arms = tuple(a for a in args.arms.split(",") if a)
    for a in arms:
        if a not in ARMS:
            raise SystemExit(f"{a} is not a registered arm")

    units_dir = Path(args.units_dir).resolve()
    tasks = [t for t in args.tasks.split(",") if t]
    for t in tasks:
        if t not in S2_TASK_IDS:
            raise SystemExit(f"{t} is not an S2 task")
    units = plan(tasks, args.replicates, arms)
    if args.collect:
        return collect(units_dir, units, args.collect)
    if args.dry_run:
        spent = charged_spend(units_dir, units, args.unit_cap_usd)
        done = [u for u in units if counted_row(rows(units_dir / f"{unit_name(*u)}.jsonl"))]
        print(json.dumps({"units": len(units), "done": len(done), "charged_usd": round(spent, 6),
                          "allocation_usd": args.allocation_usd, "unit_cap_usd": args.unit_cap_usd,
                          "group_reserve_usd": round(args.unit_cap_usd * len(arms), 4)}, indent=1))
        for u in units[:6]:
            print(" ".join(unit_command(*u, units_dir / f"{unit_name(*u)}.jsonl", args.unit_cap_usd)))
        print(f"... {len(units)} units")
        return 0

    units_dir.mkdir(parents=True, exist_ok=True)
    batch = Batch(units_dir, units, allocation=args.allocation_usd, cap=args.unit_cap_usd,
                  parallel=args.parallel, max_retries=args.max_retries, arms=arms)
    batch.log({"start": True, "units": len(units), "pending": len(batch.pending), "parallel": args.parallel,
               "allocation_usd": args.allocation_usd, "unit_cap_usd": args.unit_cap_usd,
               "charged_usd": round(batch.spent(), 6), "ledger_room_usd": round(batch.ledger.room(), 6)})
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    if not env.get("DEEPINFRA_API_KEY"):
        from toolkit.a2a.spend import secrets_env
        key = secrets_env().get("DEEPINFRA_API_KEY")
        if not key:
            raise SystemExit("DEEPINFRA_API_KEY is not set and not in the secrets file")
        env["DEEPINFRA_API_KEY"] = key
    procs: dict[tuple, tuple[subprocess.Popen, float, int, bool]] = {}
    while (batch.pending and not batch.stopped) or procs:
        for unit, (proc, started, seen, interrupted) in list(procs.items()):
            if proc.poll() is None:
                if time.time() - started > args.unit_timeout and not interrupted:
                    os.killpg(proc.pid, signal.SIGINT)   # run.py's finally brings its stack down
                    procs[unit] = (proc, started, seen, True)
                    batch.log({"unit": unit_name(*unit), "interrupted": "unit_timeout"})
                elif interrupted and time.time() - started > args.unit_timeout + 180:
                    os.killpg(proc.pid, signal.SIGKILL)
                continue
            del procs[unit]
            new = rows(batch.unit_path(unit))[seen:]
            charge = args.unit_cap_usd if (not new and eval_started(proc.pid)) else 0.0
            batch.settle(unit, new, rc=proc.returncode, no_row_charge=charge,
                         reason="unit_timeout" if interrupted else None)
        while (unit := batch.next_unit()) is not None:
            out = batch.unit_path(unit)
            cmd = unit_command(*unit, out, args.unit_cap_usd)
            stdout = (units_dir / f"{unit_name(*unit)}.out").open("a")
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=stdout, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            procs[unit] = (proc, time.time(), len(rows(out)), False)
            batch.running[unit] = proc
            batch.log({"unit": unit_name(*unit), "started": True, "pid": proc.pid,
                       "committed_usd": round(batch.committed(), 6)})
            time.sleep(args.stagger)
        time.sleep(5)
    batch.log({"done": True, "stopped": batch.stopped, "charged_usd": round(batch.spent(), 6),
               "pending": [unit_name(*u) for u in batch.pending],
               "gave_up": [unit_name(*u) for u in sorted(batch.gave_up)]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
