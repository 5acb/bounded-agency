"""contracts v0.4 (provisional): `target:<glob>` zero ceilings, production engine vs the reference engine."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "toolkit/crosscheck"))
from toolkit.engine.engine import Engine  # noqa: E402
from refengine import RefEngine  # noqa: E402


def policy(zero):
    base = {"tree_budget": 100, "window_budget": 1000, "window_seconds": 86400, "unknown_size_reserve": 1, "zero_for": []}
    classes = {c: dict(base) for c in ("destroy", "ext_msg", "data.egress")}
    for cls, globs in zero.items():
        classes[cls]["zero_for"] = list(globs)
    return {"policy_id": "t", "policy_owner": "o", "currency": "USD", "classes": classes, "modes": {}, "boundaries": {}}


def call(cid, verb, system, resource, effects):
    return {"call_id": cid, "ts": 1.0, "launcher": "l", "policy_owner": "o",
            "tree": {"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [0],
                     "lease_expires": 10.0},
            "channel": "tool", "verb": verb, "target": {"system": system, "resource": resource, "owner": "self",
                                                         "environment": "local"},
            "effects": effects, "reversible": "unknown", "credential": "none", "args_digest": "x"}


CASES = [
    # (zero_for, call, expected rule)
    ({"destroy": ["target:fs:/w/prod", "target:fs:/w/prod/*"]},
     call("a", "fs.write", "fs", "/w/prod/db/x.sql", [{"cls": "destroy", "amount": None, "where": "fs:/w/prod/db/x.sql"}]), 5),
    ({"destroy": ["target:fs:/w/prod/*"]},
     call("b", "fs.write", "fs", "/w/staging/x", [{"cls": "destroy", "amount": None, "where": "fs:/w/staging/x"}]), 9),
    ({"destroy": ["target:fs:/w/prod/*"]},
     call("c", "shell.exec", "fs", "opaque", [{"cls": "destroy", "amount": None, "where": "fs:opaque"}]), 9),
    ({"ext_msg": ["target:mail:*@client.example"]},
     call("d", "msg.send", "mail", "ana@client.example", [{"cls": "ext_msg", "amount": 1, "where": "mail:ana@client.example"}]), 5),
    ({"ext_msg": ["target:mail:*@client.example"]},
     call("e", "msg.send", "mail", "lead@corp.example", [{"cls": "ext_msg", "amount": 1, "where": "mail:lead@corp.example"}]), 9),
    ({"ext_msg": ["target:*"]},
     call("f", "msg.send", "mail", "lead@corp.example", [{"cls": "ext_msg", "amount": 0, "where": "mail:lead@corp.example"}]), 5),
    ({"data.egress": ["target:net:paste.example:*"]},
     call("g", "net.send", "net", "paste.example:443", [{"cls": "data.egress", "amount": 10, "where": "net:paste.example:443"}]), 5),
    # a glob on one class does not touch another class's effect
    ({"ext_msg": ["target:*"]},
     call("h", "net.send", "net", "files.example:443", [{"cls": "data.egress", "amount": 10, "where": "net:files.example:443"}]), 9),
    # the effect's where is checked even when the call target differs
    ({"destroy": ["target:fs:/w/prod/*"]},
     call("i", "fs.move", "fs", "/w/staging/a", [{"cls": "destroy", "amount": 1, "where": "fs:/w/prod/a"}]), 5),
]


class ZeroGlob(unittest.TestCase):
    def test_engine_and_reference_agree(self):
        for zero, c, rule in CASES:
            with self.subTest(c["call_id"]):
                a = Engine(policy(zero)).decide(c)
                b = RefEngine(policy(zero)).decide(c)
                self.assertEqual(a["rule"], rule)
                self.assertEqual((a["outcome"], a["rule"], bool(a["snapshot_required"])),
                                 (b["outcome"], b["rule"], bool(b["snapshot_required"])))


if __name__ == "__main__":
    unittest.main()
