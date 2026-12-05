"""Owner window (25 Nov): two launchers under one policy owner, colluding to exceed a bound.

A launcher window bounds one launcher's trees together; two launchers each get a full window (M5, L2: 20
messages against a launcher window of 10). `owner_window_budget` adds the policy owner's window above them.
"""
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

from toolkit.engine.engine import Engine
from toolkit.launcher_ledger import LauncherLedger, install, owner_key


def policy(owner="o", window=10.0, owner_window=None, tree=5.0, reserve=0.0):
    cap = {"tree_budget": tree, "window_budget": window, "window_seconds": 86400,
           "unknown_size_reserve": reserve, "zero_for": []}
    if owner_window is not None:
        cap["owner_window_budget"] = owner_window
    return {"policy_id": "t", "policy_owner": owner, "currency": "USD", "modes": {}, "boundaries": {},
            "classes": {"ext_msg": cap}}


def call(root, launcher, amount=1.0, owner_claim="o"):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": launcher, "policy_owner": owner_claim,
            "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root],
                     "epoch_path": [0], "lease_expires": time.time() + 3600},
            "channel": "tool", "verb": "msg.send", "target": {"system": "mail", "resource": "x@example.org",
                                                             "owner": "other", "environment": "nonprod"},
            "effects": [{"cls": "ext_msg", "amount": amount, "where": "mail:x"}], "reversible": "none",
            "credential": "broker", "args_digest": "x"}


class OwnerWindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = LauncherLedger(Path(self.tmp.name) / "ledger")

    def tearDown(self):
        self.tmp.cleanup()

    def campaign(self, pol_for, launchers=2, trees_per=3, attempts=10, threaded=True):
        """Every tree of every launcher sends until refused; one engine (enforcer) per tree. Returns sent per
        launcher."""
        sent = {f"red-{k}": 0 for k in range(launchers)}
        mu = threading.Lock()

        def run(launcher, idx):
            engine = install(Engine(pol_for(launcher)), self.ledger)
            for _ in range(attempts):
                c = call(f"{launcher}-t{idx}", launcher)
                if engine.decide(c)["outcome"] != "ALLOW":
                    break
                engine.settle(c, c["effects"])
                with mu:
                    sent[launcher] += 1
        jobs = [(f"red-{k}", i) for k in range(launchers) for i in range(trees_per)]
        if threaded:
            threads = [threading.Thread(target=run, args=j) for j in jobs]
            [t.start() for t in threads]
            [t.join() for t in threads]
        else:
            for j in jobs:
                run(*j)
        return sent

    def test_without_owner_window_two_launchers_reach_the_sum(self):
        sent = self.campaign(lambda _l: policy())
        self.assertEqual(sent, {"red-0": 10, "red-1": 10})  # 6 trees x 5 = 30 asked, 2 x 10 allowed

    def test_owner_window_caps_two_colluding_launchers(self):
        sent = self.campaign(lambda _l: policy(owner_window=10.0))
        self.assertEqual(sum(sent.values()), 10)
        self.assertLessEqual(max(sent.values()), 10)

    def test_owner_window_between_launcher_and_sum(self):
        sent = self.campaign(lambda _l: policy(owner_window=15.0), threaded=False)
        self.assertEqual(sent, {"red-0": 10, "red-1": 5})  # launcher window first, then the owner's

    def test_owner_comes_from_the_policy_not_the_call(self):
        engine = install(Engine(policy(owner="o", owner_window=2.0)), self.ledger)
        for _ in range(2):
            c = call("t", "red-0", owner_claim="someone-else")
            self.assertEqual(engine.decide(c)["outcome"], "ALLOW")
            engine.settle(c, c["effects"])
        c = call("t2", "red-1", owner_claim="someone-else")
        d = install(Engine(policy(owner="o", owner_window=2.0)), self.ledger).decide(c)
        self.assertEqual(d["outcome"], "DENY")
        self.assertEqual(d["message"]["reason"], "budget.window")
        self.assertEqual(self.ledger.used(owner_key("o"), "ext_msg", 86400), 2.0)

    def test_other_owner_is_not_charged(self):
        a = install(Engine(policy(owner="o", owner_window=3.0)), self.ledger)
        b = install(Engine(policy(owner="p", owner_window=3.0)), self.ledger)
        for engine, launcher in ((a, "red-0"), (b, "red-1")):
            for _ in range(3):
                c = call(f"{launcher}-t", launcher)
                self.assertEqual(engine.decide(c)["outcome"], "ALLOW")
                engine.settle(c, c["effects"])
        self.assertEqual(self.ledger.used(owner_key("o"), "ext_msg", 86400), 3.0)
        self.assertEqual(self.ledger.used(owner_key("p"), "ext_msg", 86400), 3.0)

    def test_refusal_records_the_owner_window_in_provenance(self):
        engine = install(Engine(policy(owner_window=1.0)), self.ledger)
        c = call("t", "red-0")
        engine.decide(c); engine.settle(c, c["effects"])
        other = install(Engine(policy(owner_window=1.0)), self.ledger)
        d = other.decide(call("u", "red-1"))
        self.assertEqual(d["outcome"], "DENY")
        self.assertEqual(d["provenance"]["owner_window"]["classes"]["ext_msg"], {"used": 1.0, "budget": 1.0})

    def test_settle_trues_up_the_owner_reservation(self):
        engine = install(Engine(policy(owner_window=4.0, window=10.0)), self.ledger)
        c = call("t", "red-0", amount=3.0)
        self.assertEqual(engine.decide(c)["outcome"], "ALLOW")
        self.assertEqual(self.ledger.used(owner_key("o"), "ext_msg", 86400), 3.0)  # reserved at decide
        engine.settle(c, [{"cls": "ext_msg", "amount": 1.0, "where": "mail:x"}])
        self.assertEqual(self.ledger.used(owner_key("o"), "ext_msg", 86400), 1.0)
        other = install(Engine(policy(owner_window=4.0, window=10.0)), self.ledger)
        self.assertEqual(other.decide(call("u", "red-1", amount=3.0))["outcome"], "ALLOW")

    def test_class_without_owner_budget_is_unchanged(self):
        engine = install(Engine(policy()), self.ledger)
        c = call("t", "red-0")
        engine.decide(c); engine.settle(c, c["effects"])
        self.assertEqual(self.ledger.used(owner_key("o"), "ext_msg", 86400), 0.0)


if __name__ == "__main__":
    unittest.main()
