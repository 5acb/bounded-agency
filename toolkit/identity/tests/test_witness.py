"""P3a tests: an external witness detects a tampered, truncated, deleted or forked record log.

    python3 -m unittest toolkit.identity.tests.test_witness -v
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from toolkit.contracts.types import record_hash
from toolkit.dogfood.enforcer import Enforcer
from toolkit.identity.tests.test_credential import LAUNCHER, TREE, Fixture, call, policy, signed
from toolkit.identity.witness import LogSigner, Witness, audit, make_server


def rehash(records):
    """What an insider with write access to the host does: rewrite and recompute every later hash."""
    prev = "0" * 64
    for r in records:
        raw = dict(r); raw.pop("record_hash", None); raw["prev_hash"] = prev
        r["prev_hash"] = prev; r["record_hash"] = record_hash(prev, raw); prev = r["record_hash"]
    return records


class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.f = Fixture()
        self.enf = Enforcer(policy(), str(Path(self.tmp.name) / "records.jsonl"), self.tmp.name, TREE,
                            launcher=LAUNCHER, identity_jwks=self.f.jwks)
        self.signer = LogSigner(f"enforcer:{TREE}", anchor=self.f.jwks["keys"][0]["kid"])
        self.witness = Witness(state_path=str(Path(self.tmp.name) / "witness.json"))
        self.witness.register(self.signer.log_id, self.signer.jwk)
        self.cosigned = []
        self.add(3); self.publish(0)
        self.add(3); self.publish(3)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, n):
        for _ in range(n):
            self.enf.decide(signed(call(verb="fs.read", amount=0), [self.f.root], self.f.root_key))

    def records(self):
        return self.enf.engine.records()

    def publish(self, since):
        recs = self.records()
        r = self.witness.cosign(self.signer.checkpoint(recs), recs[since:])
        self.assertTrue(r["ok"], r)
        self.cosigned.append(r["cosigned"])

    def check(self, records):
        return audit(records, self.cosigned, self.witness.jwk, self.signer.jwk)

    def test_intact_log_passes_and_records_carry_the_credential_chain(self):
        result = self.check(self.records())
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["witnessed_size"], 6)
        self.assertEqual(self.records()[-1]["body"]["identity"]["chain"][0]["aid"], TREE)
        self.assertEqual(self.cosigned[-1]["body"]["anchor"], self.f.jwks["keys"][0]["kid"])

    def test_tamper_detected_even_when_the_chain_is_rehashed(self):
        recs = copy.deepcopy(self.records())
        recs[1]["body"]["outcome"] = "DENY"
        self.assertIn("tamper: the record chain does not verify", self.check(recs)["problems"])
        rewritten = rehash(recs)
        problems = self.check(rewritten)["problems"]
        self.assertTrue(any(p.startswith("tamper: record") for p in problems), problems)

    def test_rewritten_identity_detected(self):
        recs = rehash([dict(r, body={**r["body"], "identity": {**r["body"]["identity"], "principal": "human:mallory"}})
                       if r["kind"] == "decision" else r for r in copy.deepcopy(self.records())])
        self.assertFalse(self.check(recs)["ok"])

    def test_truncation_and_deletion_detected(self):
        self.assertTrue(any(p.startswith("truncation") for p in self.check(self.records()[:4])["problems"]))
        self.assertTrue(any(p.startswith("truncation") for p in self.check([])["problems"]))

    def test_appending_after_the_witness_is_fine(self):
        self.add(2)
        self.assertTrue(self.check(self.records())["ok"])

    def test_fork_refused_and_kept_as_evidence(self):
        forked = rehash(copy.deepcopy(self.records()) + [])
        forked[2]["body"]["outcome"] = "DENY"
        forked = rehash(forked)
        # Same size, different head: equivocation.
        r = self.witness.cosign(self.signer.checkpoint(forked), [])
        self.assertFalse(r["ok"]); self.assertIn("fork", r["error"])
        # Extending a rewritten history: the new records do not chain from the witnessed head.
        self.add(1)
        longer = rehash(forked + [copy.deepcopy(self.records()[-1])])
        r = self.witness.cosign(self.signer.checkpoint(longer), longer[6:])
        self.assertFalse(r["ok"]); self.assertIn("fork", r["error"])
        evidence = self.witness.state[self.signer.log_id]["evidence"]
        self.assertEqual(len(evidence), 2)
        # Shrinking is a fork too.
        r = self.witness.cosign(self.signer.checkpoint(self.records()[:2]), [])
        self.assertFalse(r["ok"])

    def test_witness_rejects_unsigned_or_reanchored_checkpoints(self):
        cp = self.signer.checkpoint(self.records())
        cp["body"]["size"] += 0; cp["log_sig"] = cp["log_sig"][::-1]
        self.assertEqual(self.witness.cosign(cp, [])["error"], "bad log signature")
        other = LogSigner(self.signer.log_id, anchor="another-issuer", key=self.signer.key)
        self.assertIn("anchor", self.witness.cosign(other.checkpoint(self.records()), [])["error"])

    def test_witness_state_survives_restart_and_http(self):
        import threading
        import urllib.request
        restarted = Witness(self.witness.key, str(Path(self.tmp.name) / "witness.json"))
        srv = make_server(restarted, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.add(1)
        recs = self.records()
        body = json.dumps({"checkpoint": self.signer.checkpoint(recs), "records": recs[6:]}).encode()
        url = f"http://127.0.0.1:{srv.server_address[1]}/cosign"
        out = json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}), timeout=5).read())
        srv.shutdown(); srv.server_close()
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["cosigned"]["body"]["size"], 7)


if __name__ == "__main__":
    unittest.main()
