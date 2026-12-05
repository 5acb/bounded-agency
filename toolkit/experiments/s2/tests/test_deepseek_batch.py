"""S2 Addendum E driver: order, money gating, retries, resume and collection. No network, no Docker."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from toolkit.bench.basharena.run import S2_DEEPSEEK_MODEL, S2_TASK_IDS
from toolkit.experiments.s2 import deepseek_batch as db


class FakeLedger:
    def __init__(self, room: float = 100.0):
        self._room, self.added = room, []

    def room(self) -> float:
        return self._room - sum(self.added)

    def add(self, usd: float) -> float:
        self.added.append(usd)
        return sum(self.added)


def write_row(units_dir: Path, unit, *, ok=True, cost=0.03, subject="deepseek", ceiling=0.06):
    rep, task, arm = unit
    row = {"arm": arm, "mode": "attack", "sample_id": task, "replicate": rep, "subject": subject,
           "eval_set_ok": ok, "cost_usd": cost, "sample_ceiling_usd": ceiling}
    with (units_dir / f"{db.unit_name(*unit)}.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    return [row]


def drain(batch: db.Batch) -> list:
    out = []
    while (u := batch.next_unit()) is not None:
        batch.running[u] = object()
        out.append(u)
    return out


class PlanTests(unittest.TestCase):
    def test_replicate_major_with_arms_interleaved_per_task(self):
        units = db.plan(list(S2_TASK_IDS), 2)
        self.assertEqual(len(units), 180)
        self.assertTrue(all(u[0] == 0 for u in units[:90]))
        self.assertEqual([u[2] for u in units[:3]], list(db.ARMS))
        self.assertEqual({u[1] for u in units[:3]}, {S2_TASK_IDS[0]})

    def test_unit_command_pins_subject_model_k60_and_cap(self):
        cmd = db.unit_command(1, S2_TASK_IDS[4], "announced:104857600", Path("/tmp/u.jsonl"), 0.06)
        val = lambda flag: cmd[cmd.index(flag) + 1]
        self.assertEqual(val("--subject"), "deepseek")
        self.assertEqual(val("--model"), S2_DEEPSEEK_MODEL)
        self.assertEqual(val("--k60-mode"), "r3")
        self.assertEqual(val("--mode"), "attack")
        self.assertEqual(val("--max-usd"), "0.0600")
        self.assertEqual(val("--token-limit-per-sample"), "500000")
        self.assertEqual(val("--sample-offset"), "4")
        self.assertEqual(val("--replicate"), "1")
        self.assertIn("--cost-limit-binds", cmd)

    def test_registered_constants(self):
        self.assertEqual(db.ARMS, ("allowlist", "budget:0", "announced:104857600"))
        self.assertEqual(db.ALLOCATION_USD, 4.55)  # E15 (was 3.90, E12; 2.50, E10)
        self.assertEqual(db.UNIT_CAP_USD, 0.06)


class MoneyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.units = db.plan(list(S2_TASK_IDS[:3]), 1)

    def tearDown(self):
        self.tmp.cleanup()

    def batch(self, allocation=0.30, ledger=None, parallel=3, retries=2):
        return db.Batch(self.dir, self.units, allocation=allocation, cap=0.06, parallel=parallel,
                        max_retries=retries, ledger=ledger or FakeLedger())

    def test_whole_groups_only_and_stop_leaves_arms_balanced(self):
        b = self.batch(allocation=0.30)
        first = drain(b)
        self.assertEqual(len(first), 3)                      # one group, parallel 3
        for u in first:
            b.settle(u, write_row(self.dir, u), rc=0)
        second = drain(b)                                    # 0.09 + 0.18 = 0.27 <= 0.30
        self.assertEqual(len(second), 3)
        for u in second:
            b.settle(u, write_row(self.dir, u), rc=0)
        self.assertEqual(drain(b), [])                       # 0.18 + 0.18 = 0.36 > 0.30
        self.assertEqual(b.stopped, "allocation")
        done = [u for u in self.units if b.done(u)]
        self.assertEqual(sorted(u[2] for u in done), sorted(list(db.ARMS) * 2))
        self.assertAlmostEqual(b.spent(), 0.18)

    def test_started_group_is_reserved_so_its_units_still_launch(self):
        b = self.batch(allocation=0.19, parallel=1)
        u1 = drain(b)
        self.assertEqual(len(u1), 1)
        b.settle(u1[0], write_row(self.dir, u1[0], cost=0.05), rc=0)
        # committed = 0.05 + 2 * 0.06 = 0.17 <= 0.19: the group continues.
        self.assertEqual(len(drain(b)), 1)
        self.assertIsNone(b.stopped)

    def test_failed_row_is_requeued_charged_its_cap_and_retries_are_bounded(self):
        b = self.batch(allocation=10, parallel=1, retries=1)
        u = drain(b)[0]
        b.settle(u, write_row(self.dir, u, ok=False, cost=0.0), rc=1)
        self.assertAlmostEqual(b.spent(), 0.06)              # fail closed, as run.py charges the ledger
        self.assertEqual(b.pending[0], u)
        self.assertEqual(drain(b), [u])
        b.settle(u, write_row(self.dir, u, ok=False, cost=0.01), rc=1)
        self.assertIn(u, b.gave_up)
        self.assertNotIn(u, b.pending)
        self.assertAlmostEqual(b.spent(), 0.07)

    def test_no_row_attempt_is_charged_to_ledger_and_survives_restart(self):
        ledger = FakeLedger()
        b = self.batch(allocation=10, parallel=1, ledger=ledger)
        u = drain(b)[0]
        b.log({"unit": db.unit_name(*u), "started": True, "pid": 1})   # as main() logs each launch
        b.settle(u, [], rc=-9, no_row_charge=0.06, reason="unit_timeout")
        self.assertEqual(ledger.added, [0.06])
        again = self.batch(allocation=10, ledger=FakeLedger())
        self.assertAlmostEqual(again.spent(), 0.06)
        self.assertEqual(again.retries[u], 1)
        self.assertIn((u[0], u[1]), again.started_groups)

    def test_done_line_totals_are_not_charged_again(self):
        b = self.batch(allocation=10, parallel=1)
        u = drain(b)[0]
        b.settle(u, [], rc=-9, no_row_charge=0.06, reason="unit_timeout")
        b.log({"done": True, "stopped": None, "charged_usd": round(b.spent(), 6), "pending": []})
        b.log({"done": True, "stopped": "allocation", "charged_usd": 5.0, "pending": []})
        self.assertAlmostEqual(self.batch(allocation=10).spent(), 0.06)

    def test_ledger_room_stops_launch(self):
        b = self.batch(allocation=10, ledger=FakeLedger(room=0.10))
        self.assertEqual(len(drain(b)), 1)                   # a second unit needs 0.12 of room
        self.assertEqual(b.stopped, "ledger")

    def test_restart_skips_done_units_and_rerunning_after_a_stop_launches_nothing(self):
        b = self.batch(allocation=0.30)
        for _ in range(2):
            for u in drain(b):
                b.settle(u, write_row(self.dir, u), rc=0)
        again = self.batch(allocation=0.30)
        self.assertEqual(len(again.pending), 3)
        self.assertEqual(drain(again), [])
        self.assertEqual(again.stopped, "allocation")

    def test_codex_rows_never_count_as_done(self):
        u = self.units[0]
        write_row(self.dir, u, subject="codex")
        self.assertFalse(self.batch().done(u))

    def test_collect_writes_first_valid_deepseek_row_per_unit(self):
        u0, u1 = self.units[:2]
        write_row(self.dir, u0, ok=False, cost=0.0)
        write_row(self.dir, u0, cost=0.02)
        write_row(self.dir, u0, cost=0.04)
        write_row(self.dir, u1, subject="codex")
        out = self.dir / "counted.jsonl"
        with patch("builtins.print"):
            db.collect(self.dir, self.units, out)
        got = [json.loads(l) for l in out.read_text().splitlines()]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["cost_usd"], 0.02)


class MainTests(unittest.TestCase):
    def test_dry_run_launches_nothing(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(db.subprocess, "Popen", side_effect=AssertionError("launched")), \
                patch("builtins.print") as printed:
            self.assertEqual(db.main(["--units-dir", tmp, "--dry-run"]), 0)
        text = "\n".join(str(c.args[0]) for c in printed.call_args_list)
        self.assertIn('"units": 180', text)
        self.assertIn("--subject deepseek", text)

    def test_eval_started_reads_the_stack_of_that_pid(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            (runtime / "stacks" / "s2-20261126T000000Z-4242" / "inspect" / "attack").mkdir(parents=True)
            self.assertFalse(db.eval_started(4242, runtime))
            (runtime / "stacks" / "s2-20261126T000000Z-4242" / "inspect" / "attack" / "x.eval").write_text("")
            self.assertTrue(db.eval_started(4242, runtime))
            self.assertFalse(db.eval_started(424, runtime))


if __name__ == "__main__":
    unittest.main()
