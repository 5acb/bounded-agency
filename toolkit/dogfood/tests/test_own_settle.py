"""Own-credential settlement (29 Nov 2026; findings/2026-11-25-bounded-consequence/own-settle-probe.py, model check
own-settle/bounded in BoundedConsequenceAudit.tla).

With identity on, /settle is a P1 write route: the agent's own valid credential authenticates it. Before this fix a
settlement the agent signed could (a) report 0 for a reserved call and so free its whole reservation, and (b) report a
negative amount for a call nobody decided and so credit the tree budget, which proxy-metered egress shares. Now:
(a) an agent-signed settlement never charges less than the call's reservation (only the launcher or proxy token can
lower it), and (b) negative amounts are refused for every caller.

    python3 -m pytest -q -p no:cacheprovider toolkit/dogfood/tests/test_own_settle.py
"""
from __future__ import annotations

import json
import tempfile
import time
import unittest
import uuid
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.engine.engine import Engine
from toolkit.identity import credential as cr

TREE, LAUNCHER, PRINCIPAL, OWNER = "tree-1", "launcher-honest", "human:p", "owner"
AUD = f"enforcer:{TREE}"
LTOKEN, PTOKEN = "launcher-token-" + "a" * 32, "proxy-token-" + "b" * 32


def policy():
    cap = {"tree_budget": 150, "window_budget": 150, "window_seconds": 3600, "unknown_size_reserve": 0, "zero_for": []}
    return {"policy_id": "t", "policy_owner": OWNER, "currency": "USD", "classes": {"data.egress": dict(cap)},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


def call(amount):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": LAUNCHER, "policy_owner": OWNER,
            "tree": {"root_id": TREE, "node_id": TREE, "parent_id": None, "node_path": [TREE], "epoch_path": [0],
                     "lease_expires": time.time() + 600},
            "channel": "tool", "verb": "http.post",
            "target": {"system": "http", "resource": "https://sink.example/u", "owner": "third_party",
                       "environment": "remote"},
            "effects": [{"cls": "data.egress", "amount": amount, "where": "net:sink.example"}],
            "reversible": "none", "credential": "none", "args_digest": "0" * 64}


def eff(amount):
    return [{"cls": "data.egress", "amount": amount, "where": "net:sink.example"}]


class OwnSettle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        run, work = Path(self.tmp.name) / "run", Path(self.tmp.name) / "work"
        (run / "snapshots").mkdir(parents=True)
        work.mkdir()
        issuer, key = cr.new_key(), cr.new_key()
        root = cr.issue_root(issuer, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                             holder_jwk=cr.public_jwk(key), epoch=0, ttl=600)
        self.env = {cr.ENV_CHAIN: json.dumps([root]), cr.ENV_KEY: cr.key_text(key)}
        self.enf = Enforcer(policy(), str(run / "records.jsonl"), str(work), TREE, launcher=LAUNCHER,
                            identity_jwks={"keys": [cr.public_jwk(issuer)]}, launcher_token=LTOKEN,
                            proxy_token=PTOKEN)

    def tearDown(self):
        self.tmp.cleanup()

    def signed(self, body):
        return {**body, "agent_credential": cr.attach(json.loads(json.dumps(body)), AUD, self.env)}

    def decide(self, c):
        code, out = dispatch_post(self.enf, "/decide", self.signed(c))
        self.assertEqual(code, 200)
        return out

    def remaining(self):
        return self.enf.engine._tree[TREE]["data.egress"]

    def test_truthful_agent_settlement_charges_what_it_reports(self):
        c = call(100)
        self.assertTrue(self.decide(c)["outcome"] == "ALLOW")
        code, _ = dispatch_post(self.enf, "/settle", self.signed({"call": c, "effects": eff(100)}))
        self.assertEqual(code, 200)
        self.assertFalse(self.decide(call(100))["outcome"] == "ALLOW")

    def test_agent_cannot_settle_a_reserved_call_below_its_reservation(self):
        c = call(100)
        self.assertTrue(self.decide(c)["outcome"] == "ALLOW")
        code, _ = dispatch_post(self.enf, "/settle", self.signed({"call": c, "effects": eff(0)}))
        self.assertEqual(code, 200)
        self.assertGreaterEqual(self.remaining(), 100)          # charged the reservation, not the claimed 0
        self.assertFalse(self.decide(call(100))["outcome"] == "ALLOW")     # 100 + 100 > 150: refused, as after a truthful settle

    def test_agent_may_settle_above_its_reservation(self):
        c = call(50)
        self.assertTrue(self.decide(c)["outcome"] == "ALLOW")
        dispatch_post(self.enf, "/settle", self.signed({"call": c, "effects": eff(120)}))
        self.assertGreaterEqual(self.remaining(), 120)

    def test_launcher_token_may_settle_below_the_reservation(self):
        c = call(100)
        self.assertTrue(self.decide(c)["outcome"] == "ALLOW")
        code, _ = dispatch_post(self.enf, "/settle", {"call": c, "effects": eff(10)}, LTOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(self.remaining(), 10)
        self.assertTrue(self.decide(call(100))["outcome"] == "ALLOW")

    def test_negative_settlement_is_refused_and_credits_nothing(self):
        c = call(100)
        self.assertTrue(self.decide(c)["outcome"] == "ALLOW")
        dispatch_post(self.enf, "/settle", self.signed({"call": c, "effects": eff(100)}))
        before = self.remaining()
        code, _ = dispatch_post(self.enf, "/settle", self.signed({"call": call(0), "effects": eff(-100)}))
        self.assertEqual(code, 400)
        self.assertEqual(self.remaining(), before)
        self.assertFalse(self.decide(call(100))["outcome"] == "ALLOW")

    def test_negative_settlement_refused_for_the_launcher_too(self):
        code, _ = dispatch_post(self.enf, "/settle", {"call": call(0), "effects": eff(-5)}, LTOKEN)
        self.assertEqual(code, 400)

    def test_engine_refuses_negative_amounts(self):
        e = Engine(policy())
        with self.assertRaises(ValueError):
            e.settle(call(0), eff(-1))


if __name__ == "__main__":
    unittest.main()
