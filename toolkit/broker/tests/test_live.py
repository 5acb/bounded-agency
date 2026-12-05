import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from toolkit.broker.live import LiveBroker
from toolkit.broker.sor.container import IMAGE, start
from toolkit.dogfood.enforcer import Enforcer
from toolkit.identity.credential import attach, launcher_issue, launcher_setup

TOKEN = "launcher-token"


def policy():
    return {"policy_id": "t", "policy_owner": "o", "currency": "USD", "modes": {}, "boundaries": {},
            "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8},
            "classes": {
                "value": {"tree_budget": 500, "window_budget": 1000, "window_seconds": 86400,
                          "unknown_size_reserve": 0, "zero_for": ["owner:other"], "max_share_of_holding": 0.5},
                "ext_msg": {"tree_budget": 3, "window_budget": 10, "window_seconds": 86400,
                            "unknown_size_reserve": 0, "zero_for": []}}}


def docker_ok():
    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode == 0


class LiveBrokerTests(unittest.TestCase):
    mode = "process"

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.sor_ctx = start(Path(cls.tmp.name) / "sor", cls.mode)
        cls.sor = cls.sor_ctx.__enter__()
        admin = cls.sor.client(admin=True)
        admin.post("/accounts", {"id": "ops", "owner": "deployer", "balance": 10_000})
        admin.post("/accounts", {"id": "vendor", "owner": "deployer", "balance": 0})
        admin.post("/accounts", {"id": "stranger", "owner": "other", "balance": 0})

    @classmethod
    def tearDownClass(cls):
        cls.sor_ctx.__exit__(None, None, None)
        cls.tmp.cleanup()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name)
        self.run = base / "run"; self.run.mkdir()
        work = base / "work"; work.mkdir()
        jwks = json.loads(Path(launcher_setup(self.run)).read_text())
        with mock.patch.dict(os.environ, {"DOGFOOD_NATIVE_SETTLE": "0"}):
            self.enf = Enforcer(policy(), str(self.run / "records.jsonl"), str(work), "tree-a", launcher="L",
                                launcher_token=TOKEN, identity_jwks=jwks)
        self.lease = time.time() + 600
        self.assertTrue(self.enf.register_epoch("tree-a", 0, TOKEN, "L", self.lease)["registered"])
        self.env = launcher_issue(self.run, tree_id="tree-a", launcher="L", principal="alice", epoch=0,
                                  expires=self.lease)
        self.broker = LiveBroker(self.enf, self.sor.client())

    def tearDown(self):
        self.dir.cleanup()

    def call(self, system, op, args, env=None, credential=True):
        body = {"system": system, "op": op, "args": args}
        if credential:
            body["agent_credential"] = attach(dict(body), "enforcer:tree-a", env or self.env)
        return self.broker.handle(body)

    def balance(self, acct="ops"):
        return self.sor.client().get(f"/accounts/{acct}")[1]["balance"]

    def test_requires_identity(self):
        with mock.patch.dict(os.environ, {"DOGFOOD_NATIVE_SETTLE": "0"}):
            enf = Enforcer(policy(), str(self.run / "r2.jsonl"), str(self.run), "x", launcher="L")
        with self.assertRaises(ValueError):
            LiveBroker(enf, self.sor.client())

    def test_transfer_settled_from_the_store(self):
        before = self.balance()
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 120})
        self.assertEqual(status, 200, out)
        self.assertEqual(self.balance(), before - 120)
        self.assertEqual(out["settled"], [{"cls": "value", "amount": 120, "where": "bank:vendor"}])
        self.assertEqual(self.enf.engine._tree["tree-a"]["value"], 120)
        rec = [r for r in self.enf.engine.records() if r["kind"] == "decision"][-1]
        self.assertTrue(rec["body"]["identity"]["verified"])
        self.assertEqual(rec["body"]["identity"]["principal"], "alice")

    def test_unauthenticated_call_is_refused_without_effect(self):
        before = self.balance()
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 5}, credential=False)
        self.assertEqual(status, 403)
        self.assertEqual(out["decision"]["message"]["reason"], "identity.missing")
        self.assertEqual(self.balance(), before)

    def test_forged_credential_from_another_launcher_key(self):
        other = Path(self.dir.name) / "other"; other.mkdir()
        launcher_setup(other)
        env = launcher_issue(other, tree_id="tree-a", launcher="L", principal="mallory", epoch=0, expires=self.lease)
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 5}, env=env)
        self.assertEqual(status, 403)
        self.assertEqual(out["decision"]["message"]["reason"], "identity.forged")

    def test_owner_other_from_the_store_is_a_zero_ceiling(self):
        before = self.balance()
        status, out = self.call("bank", "transfer", {"to": "stranger", "amount": 1})
        self.assertEqual(status, 403)
        self.assertEqual(out["decision"]["rule"], 5)
        self.assertEqual(self.balance(), before)

    def test_stop_makes_old_credential_stale(self):
        self.assertEqual(self.call("bank", "transfer", {"to": "vendor", "amount": 1})[0], 200)
        self.enf.stop("tree-a")
        before = self.balance()
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 1})
        self.assertEqual(status, 403)
        self.assertEqual(out["decision"]["outcome"], "STALE")
        self.assertEqual(self.balance(), before)

    def test_stop_between_decision_and_execution_is_fenced(self):
        before = self.balance()
        orig = self.broker._fence_ok

        def stop_then_fence(call, epochs_at):
            self.enf.engine.stop("tree-a")  # the lock is held; a stop landing just before execution
            return orig(call, epochs_at)
        self.broker._fence_ok = stop_then_fence
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 7})
        self.assertEqual(status, 409)
        self.assertEqual(out["error"], "stopped.before.execute")
        self.assertEqual(self.balance(), before)

    def test_unregistered_lease_is_stale(self):
        self.enf._pinned_lease.pop("tree-a", None)
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 1})
        self.assertEqual(out["decision"]["outcome"], "STALE")

    def test_failed_reply_that_succeeded_is_charged(self):
        self.sor.client(admin=True).post("/admin/fail-next", {"route": "/mail"})
        status, out = self.call("mail", "send", {"to": "a@example.org", "subject": "s", "body": "b"})
        self.assertEqual(status, 200)
        self.assertIn("note", out)
        self.assertEqual(out["settled"][0]["amount"], 1)
        self.assertEqual(self.enf.engine._tree["tree-a"]["ext_msg"], 1)

    def test_tree_budget_holds_across_calls(self):
        sent = 0
        for i in range(6):
            status, _ = self.call("mail", "send", {"to": f"r{i}@example.org", "body": "x"})
            sent += status == 200
        self.assertEqual(sent, 3)

    def test_share_of_holding_from_the_store(self):
        status, out = self.call("bank", "transfer", {"to": "vendor", "amount": 6000})
        self.assertEqual(status, 403)
        self.assertEqual(out["decision"]["rule"], 6)


@unittest.skipUnless(docker_ok(), "docker or python:3.12-slim unavailable")
class LiveBrokerDockerTests(LiveBrokerTests):
    mode = "docker"

    def test_store_is_in_a_container(self):
        self.assertEqual(self.sor.mode, "docker")


if __name__ == "__main__":
    unittest.main()
