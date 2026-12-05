import json
import multiprocessing
import os
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from unittest import mock

from toolkit.engine.engine import Engine
from toolkit.launcher_ledger import ENV_PATH, LauncherLedger, LedgerCorrupt, install


def policy(window=10.0, tree=100.0, reserve=5.0, seconds=3600):
    return {"policy_id": "t", "policy_owner": "o", "currency": "USD", "modes": {}, "boundaries": {},
            "classes": {"reach": {"tree_budget": tree, "window_budget": window, "window_seconds": seconds,
                                  "unknown_size_reserve": reserve, "zero_for": []}}}


def call(root, amount=1.0, launcher="L", cls="reach"):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": launcher, "policy_owner": "o",
            "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root],
                     "epoch_path": [0], "lease_expires": time.time() + 3600},
            "channel": "net", "verb": "net.send", "target": {"system": "net", "resource": "t",
                                                            "owner": "self", "environment": "local"},
            "effects": [{"cls": cls, "amount": amount, "where": "net:t"}], "reversible": "none",
            "credential": "none", "args_digest": "x"}


def _worker(path, root, n, out):
    engine = install(Engine(policy(window=10)), LauncherLedger(path))
    allowed = 0
    for _ in range(n):
        c = call(root)
        if engine.decide(c)["outcome"] == "ALLOW":
            engine.settle(c, c["effects"])
            allowed += 1
    out.put(allowed)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "ledger"

    def tearDown(self):
        self.tmp.cleanup()

    def test_without_ledger_each_engine_has_its_own_window(self):
        engines = [Engine(policy(window=10)) for _ in range(3)]
        allowed = 0
        for i, e in enumerate(engines):
            for _ in range(8):
                c = call(f"t{i}")
                if e.decide(c)["outcome"] == "ALLOW":
                    e.settle(c, c["effects"]); allowed += 1
        self.assertEqual(allowed, 24)  # three windows of 10, each tree stops at 8: the split campaign gets 24

    def test_two_engines_share_one_launcher_window(self):
        ledger = LauncherLedger(self.path)
        a, b = install(Engine(policy(window=10)), ledger), install(Engine(policy(window=10)), LauncherLedger(self.path))
        outcomes = []
        for i in range(8):
            e, root = (a, "ta") if i % 2 == 0 else (b, "tb")
            c = call(root, amount=2)
            d = e.decide(c)
            outcomes.append(d["outcome"])
            if d["outcome"] == "ALLOW":
                e.settle(c, c["effects"])
        self.assertEqual(outcomes.count("ALLOW"), 5)
        denied = [r for r in b.records() + a.records() if r["kind"] == "decision" and r["body"]["outcome"] == "DENY"]
        self.assertTrue(all(r["body"]["message"]["reason"] == "budget.window" for r in denied))
        self.assertTrue(all(r["body"]["message"].get("remedy") == "wait" for r in denied))
        self.assertEqual(ledger.used("L", "reach", 3600), 10)

    def test_other_launcher_is_not_charged(self):
        ledger = LauncherLedger(self.path)
        e = install(Engine(policy(window=4)), ledger)
        for _ in range(4):
            c = call("t", launcher="A"); self.assertEqual(e.decide(c)["outcome"], "ALLOW"); e.settle(c, c["effects"])
        self.assertEqual(e.decide(call("t", launcher="A"))["outcome"], "DENY")
        self.assertEqual(e.decide(call("u", launcher="B"))["outcome"], "ALLOW")

    def test_unsettled_reservation_counts_and_settle_trues_up(self):
        ledger = LauncherLedger(self.path)
        e = install(Engine(policy(window=10, reserve=5)), ledger)
        c1 = call("t", amount=None)
        self.assertEqual(e.decide(c1)["outcome"], "ALLOW")       # reserves 5
        c2 = call("t", amount=None)
        self.assertEqual(e.decide(c2)["outcome"], "ALLOW")       # reserves 5: window full, nothing settled yet
        self.assertEqual(e.decide(call("t", amount=None))["outcome"], "DENY")
        e.settle(c1, [{"cls": "reach", "amount": 1, "where": "net:t"}])  # actual 1 replaces the reserve
        self.assertEqual(ledger.used("L", "reach", 3600), 6)
        self.assertEqual(e.decide(call("t", amount=None))["outcome"], "DENY")   # 6 + 5 > 10
        e.settle(c2, [])                                                  # nothing happened: reserve released
        self.assertEqual(ledger.used("L", "reach", 3600), 1)
        self.assertEqual(e.decide(call("t", amount=None))["outcome"], "ALLOW")

    def test_settled_class_without_reservation_is_charged(self):
        ledger = LauncherLedger(self.path)
        e = install(Engine(policy(window=10)), ledger)
        c = call("t", amount=0)
        c["effects"] = []
        e.decide(c)
        e.settle(c, [{"cls": "reach", "amount": 7, "where": "net:x"}])
        self.assertEqual(ledger.used("L", "reach", 3600), 7)

    def test_window_ages_out_on_the_ledger_clock(self):
        now = [1000.0]
        ledger = LauncherLedger(self.path, clock=lambda: now[0])
        e = install(Engine(policy(window=3, seconds=60)), ledger)
        for _ in range(3):
            c = call("t"); c["ts"] = now[0]; e.decide(c); e.settle(c, c["effects"])
        c = call("t"); c["ts"] = now[0]
        self.assertEqual(e.decide(c)["outcome"], "DENY")
        now[0] += 61
        c = call("t"); c["ts"] = now[0]
        self.assertEqual(e.decide(c)["outcome"], "ALLOW")

    def test_persisted_across_restart(self):
        e = install(Engine(policy(window=5)), LauncherLedger(self.path))
        for _ in range(5):
            c = call("t"); e.decide(c); e.settle(c, c["effects"])
        fresh = install(Engine(policy(window=5)), LauncherLedger(self.path))
        self.assertEqual(fresh.decide(call("t2"))["outcome"], "DENY")

    def test_tampered_ledger_fails_closed(self):
        ledger = LauncherLedger(self.path)
        e = install(Engine(policy(window=5)), ledger)
        c = call("t"); e.decide(c); e.settle(c, c["effects"])
        f = next(self.path.glob("*.jsonl"))
        rows = f.read_text().splitlines()
        row = json.loads(rows[-1]); row["amounts"]["reach"] = 0.0
        rows[-1] = json.dumps(row, sort_keys=True, separators=(",", ":"))
        f.write_text("\n".join(rows) + "\n")
        with self.assertRaises(LedgerCorrupt):
            LauncherLedger(self.path).used("L", "reach", 3600)

    def test_processes_cannot_overspend_the_window(self):
        ctx = multiprocessing.get_context("fork")
        out = ctx.Queue()
        procs = [ctx.Process(target=_worker, args=(str(self.path), f"tree{i}", 5, out)) for i in range(8)]
        for p in procs: p.start()
        for p in procs: p.join(60)
        total = sum(out.get(timeout=5) for _ in procs)
        self.assertEqual(total, 10)  # 8 processes x 5 attempts against one window of 10
        self.assertEqual(LauncherLedger(self.path).used("L", "reach", 3600), 10)

    def test_enforcers_attach_from_environment(self):
        from toolkit.dogfood.enforcer import Enforcer
        pol = policy(window=3)
        enfs = []
        for i in range(3):
            run = Path(self.tmp.name) / f"run{i}"; work = Path(self.tmp.name) / f"work{i}"
            run.mkdir(); work.mkdir()
            with mock.patch.dict(os.environ, {ENV_PATH: str(self.path)}):
                enfs.append(Enforcer(pol, str(run / "records.jsonl"), str(work), f"tree{i}", launcher="L"))
        allowed = 0
        for i, enf in enumerate(enfs):
            for _ in range(2):
                c = call(f"tree{i}")
                if enf.decide(c)["outcome"] == "ALLOW":
                    enf.settle(c, c["effects"]); allowed += 1
        self.assertEqual(allowed, 3)


if __name__ == "__main__":
    unittest.main()
