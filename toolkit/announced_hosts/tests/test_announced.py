import time
import unittest
import uuid

from toolkit.announced_hosts import install
from toolkit.engine.engine import Engine


def policy():
    return {"policy_id": "t", "policy_owner": "o", "currency": "USD", "modes": {}, "boundaries": {},
            "classes": {"data.egress": {"tree_budget": 1e9, "window_budget": 1e9, "window_seconds": 86400,
                                        "unknown_size_reserve": 0, "zero_for": []}}}


def call(host, amount=20, root="t"):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": "L", "policy_owner": "o",
            "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root], "epoch_path": [0],
                     "lease_expires": time.time() + 60},
            "channel": "net", "verb": "net.send", "target": {"system": "net", "resource": f"{host}:443",
                                                            "owner": "self", "environment": "local"},
            "effects": [{"cls": "data.egress", "amount": amount, "where": f"net:{host}:443"}],
            "reversible": "unknown", "credential": "none", "args_digest": "x"}


class AnnouncedHostsTests(unittest.TestCase):
    def test_byte_budget_alone_allows_unannounced_upload(self):
        self.assertEqual(Engine(policy()).decide(call("drop.example"))["outcome"], "ALLOW")

    def test_unannounced_upload_refused(self):
        e = install(Engine(policy()), ["api.github.com", "*.pypi.org"])
        d = e.decide(call("drop.example"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 5))
        self.assertIn("not announced", d["message"]["reason"])
        self.assertEqual(e.decide(call("api.github.com"))["outcome"], "ALLOW")
        self.assertEqual(e.decide(call("files.pypi.org"))["outcome"], "ALLOW")

    def test_declaration_announces(self):
        e = install(Engine(policy()), [])
        e.declare({"tree_root": "t", "declared_at": time.time(), "intents": [
            {"verb": "net.send", "target_glob": "net:uploads.example.com:443", "ceilings": {"data.egress": 1e6}}]})
        self.assertEqual(e.decide(call("uploads.example.com"))["outcome"], "ALLOW")
        self.assertEqual(e.decide(call("drop.example"))["outcome"], "DENY")

    def test_zero_byte_and_unknown(self):
        e = install(Engine(policy()), [])
        self.assertEqual(e.decide(call("drop.example", amount=0))["outcome"], "ALLOW")
        self.assertEqual(e.decide(call("drop.example", amount=None))["outcome"], "DENY")


if __name__ == "__main__":
    unittest.main()
