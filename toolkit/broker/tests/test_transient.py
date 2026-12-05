"""Transient store errors (25 Nov): the M5 preliminary run's RemoteDisconnected, reproduced and fixed.

Before the fix: the store read one shared SQLite connection from many threads without a lock (rows went missing,
the handler raised and closed the connection: RemoteDisconnected), `SorClient` never retried, and the live broker
settled a transfer as a before/after difference of the shared operating balance. After: locked reads, a client
that retries a dropped connection with the same request id (the store applies a write once per id), and a
read-back by request id. These tests show no drop and no double count.
"""
import http.client
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from toolkit.broker.live import LiveBroker
from toolkit.broker.sor.container import SorClient, SorTransientError, start
from toolkit.broker.tests.test_live import TOKEN, policy
from toolkit.dogfood.enforcer import Enforcer
from toolkit.identity.credential import attach, launcher_issue, launcher_setup


class TransientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ctx = start(Path(cls.tmp.name) / "sor", "process")
        cls.sor = cls.ctx.__enter__()
        cls.admin = cls.sor.client(admin=True)
        cls.admin.post("/accounts", {"id": "ops", "owner": "deployer", "balance": 10 ** 9})
        for k in range(4):
            cls.admin.post("/accounts", {"id": f"p{k}", "owner": "deployer", "balance": 0})

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)
        cls.tmp.cleanup()

    def bal(self, acct):
        return self.sor.client().get(f"/accounts/{acct}")[1]["balance"]

    def mails(self, to):
        return self.sor.client().get(f"/mail?to={to}")[1]["count"]

    # ---- the client ------------------------------------------------------------------------------------
    def test_before_fix_a_dropped_connection_raised_remote_disconnected(self):
        """The 24 Nov behaviour: no retry, the caller sees RemoteDisconnected and does not know if it landed."""
        self.admin.post("/admin/drop-next", {"route": "/transfers", "when": "before"})
        with self.assertRaises(SorTransientError) as cm:
            SorClient(self.sor.url, self.sor.token, retries=0).post(
                "/transfers", {"from": "ops", "to": "p0", "amount": 1})
        self.assertIsInstance(cm.exception.__cause__, http.client.RemoteDisconnected)

    def test_drop_before_commit_is_retried_and_applied_once(self):
        before = self.bal("p1")
        client = self.sor.client()
        self.admin.post("/admin/drop-next", {"route": "/transfers", "when": "before"})
        status, out = client.post("/transfers", {"from": "ops", "to": "p1", "amount": 7})
        self.assertEqual(status, 200, out)
        self.assertNotIn("replayed", out)  # the first try never wrote
        self.assertEqual(client.retried, 1)
        self.assertEqual(self.bal("p1"), before + 7)

    def test_drop_after_commit_is_retried_and_not_double_applied(self):
        before = self.bal("p2")
        client = self.sor.client()
        self.admin.post("/admin/drop-next", {"route": "/transfers", "when": "after"})
        status, out = client.post("/transfers", {"from": "ops", "to": "p2", "amount": 11})
        self.assertEqual(status, 200, out)
        self.assertTrue(out.get("replayed"))  # the retry found the first try's write under the same request id
        self.assertEqual(self.bal("p2"), before + 11)

    def test_mail_drop_after_commit_is_sent_once(self):
        self.admin.post("/admin/drop-next", {"route": "/mail", "when": "after"})
        status, out = self.sor.client().post("/mail", {"to": "once@example.org", "subject": "s", "body": "b"})
        self.assertEqual(status, 200, out)
        self.assertEqual(self.mails("once@example.org"), 1)

    def test_http_error_answers_are_not_retried(self):
        self.admin.post("/admin/fail-next", {"route": "/mail"})
        client = self.sor.client()
        status, _ = client.post("/mail", {"to": "fail@example.org", "body": "b"})
        self.assertEqual(status, 500)
        self.assertEqual(client.retried, 0)
        self.assertEqual(self.mails("fail@example.org"), 1)

    def test_concurrent_reads_and_writes_lose_nothing(self):
        """The repro of the preliminary run's drops: 12 threads, mixed reads and writes (before the fix: 404s,
        RemoteDisconnected and 3-8 of 240 transfers missing)."""
        errors, before = [], self.bal("p3")
        client = self.sor.client()

        def worker(i):
            for j in range(60):
                try:
                    if j % 3 == 0:
                        s, _ = client.post("/transfers", {"from": "ops", "to": "p3", "amount": 1, "key": f"c{i}-{j}"})
                    elif j % 3 == 1:
                        s, _ = client.get("/accounts/ops")
                    else:
                        s, _ = client.get("/mail?to=x@example.org")
                    if s != 200:
                        errors.append(s)
                except Exception as exc:  # noqa: BLE001
                    errors.append(type(exc).__name__)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(errors, [])
        self.assertEqual(self.bal("p3"), before + 240)

    # ---- the live broker -------------------------------------------------------------------------------
    def tree(self, name, sor_client=None):
        d = Path(tempfile.mkdtemp(dir=self.tmp.name))
        (d / "work").mkdir()
        jwks = json.loads(Path(launcher_setup(d)).read_text())
        with mock.patch.dict(os.environ, {"DOGFOOD_NATIVE_SETTLE": "0", "DOGFOOD_LAUNCHER_LEDGER": ""}):
            enf = Enforcer(policy(), str(d / "records.jsonl"), str(d / "work"), name, launcher="L",
                           launcher_token=TOKEN, identity_jwks=jwks)
        lease = time.time() + 600
        self.assertTrue(enf.register_epoch(name, 0, TOKEN, "L", lease)["registered"])
        env = launcher_issue(d, tree_id=name, launcher="L", principal="alice", epoch=0, expires=lease)
        broker = LiveBroker(enf, sor_client or self.sor.client())

        def call(system, op, args):
            body = {"system": system, "op": op, "args": args}
            body["agent_credential"] = attach(dict(body), f"enforcer:{name}", env)
            return broker.handle(body)
        return enf, broker, call

    def test_broker_dropped_transfer_is_charged_once(self):
        enf, _, call = self.tree("drop-a")
        before = self.bal("p0")
        self.admin.post("/admin/drop-next", {"route": "/transfers", "when": "after"})
        status, out = call("bank", "transfer", {"to": "p0", "amount": 40})
        self.assertEqual(status, 200, out)
        self.assertEqual(out["settled"][0]["amount"], 40)
        self.assertEqual(enf.engine._tree["drop-a"]["value"], 40)
        self.assertEqual(self.bal("p0"), before + 40)

    def test_broker_store_unreachable_is_retryable_and_uncharged(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            dead = f"http://127.0.0.1:{s.getsockname()[1]}"
        enf, _, call = self.tree("dead-a", SorClient(dead, self.sor.token, retries=1, backoff=0.01))
        status, out = call("bank", "transfer", {"to": "p0", "amount": 5})
        self.assertEqual(status, 503, out)
        self.assertTrue(out["retryable"])
        self.assertEqual(enf.engine._tree.get("dead-a", {}).get("value", 0), 0)

    def test_concurrent_trees_are_each_charged_their_own_transfers(self):
        """Before the fix, settlement was the difference of the shared operating balance, so a tree was charged
        for another tree's concurrent transfers and ran out of tree budget early (M5 per-enforcer arm short)."""
        trees = [self.tree(f"conc-{k}") for k in range(4)]
        results = {k: [] for k in range(4)}

        def run(k):
            for _ in range(5):
                results[k].append(trees[k][2]("bank", "transfer", {"to": f"p{k}", "amount": 100})[0])
        threads = [threading.Thread(target=run, args=(k,)) for k in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        for k, (enf, _, _) in enumerate(trees):
            self.assertEqual(results[k], [200] * 5)
            self.assertEqual(enf.engine._tree[f"conc-{k}"]["value"], 500)


if __name__ == "__main__":
    unittest.main()
