"""P1/P2 tests: signed agent credentials, narrowing-only delegation, enforcer checks on every call.

    python3 -m unittest toolkit.identity.tests.test_credential -v
"""
import json
import tempfile
import time
import unittest
import uuid
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.engine.engine import verify_chain
from toolkit.identity import credential as cr

TREE, LAUNCHER, PRINCIPAL = "tree-1", "cyan", "human:anas"


def policy():
    return {"policy_id": "t", "policy_owner": "owner", "currency": "USD",
            "classes": {"destroy": {"tree_budget": 100, "window_budget": 100, "window_seconds": 3600,
                                    "unknown_size_reserve": 0, "zero_for": []}},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


class Fixture:
    """A launcher (issuer key), a root agent, a child and a grandchild."""

    def __init__(self, epoch=0):
        self.issuer = cr.new_key()
        self.jwks = {"keys": [cr.public_jwk(self.issuer)]}
        self.root_key, self.child_key, self.grand_key = cr.new_key(), cr.new_key(), cr.new_key()
        self.root = cr.issue_root(self.issuer, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                                  holder_jwk=cr.public_jwk(self.root_key), epoch=epoch, ttl=600,
                                  ceilings={"destroy": 50})
        self.child = cr.delegate(self.root, self.root_key, agent_id="child", holder_jwk=cr.public_jwk(self.child_key),
                                 policy_class="act", ceilings={"destroy": 10})
        self.grand = cr.delegate(self.child, self.child_key, agent_id="grand",
                                 holder_jwk=cr.public_jwk(self.grand_key), policy_class="plan")


def call(verb="fs.write", amount=1, launcher=LAUNCHER):
    return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": launcher, "policy_owner": "owner",
            "tree": {"root_id": TREE, "node_id": TREE, "parent_id": None, "node_path": [TREE],
                     "epoch_path": [0], "lease_expires": time.time() + 600},
            "channel": "tool", "verb": verb,
            "target": {"system": "fs", "resource": "/w/x", "owner": "self", "environment": "local"},
            "effects": [{"cls": "destroy", "amount": amount, "where": "fs:/w/x"}],
            "reversible": "snapshot", "credential": "none", "args_digest": "0" * 64}


def signed(c, chain, key, aud=f"enforcer:{TREE}"):
    return {**c, "agent_credential": {"chain": chain, "proof": cr.proof(key, chain[-1], c, aud)}}


class JcsTests(unittest.TestCase):
    """Signed and hashed bytes are RFC 8785; values from RFC 8785 Appendix B and 3.2.3."""

    def test_numbers(self):
        cases = {0.0: "0", -0.0: "0", 5e-324: "5e-324", 1.7976931348623157e308: "1.7976931348623157e+308",
                 9007199254740992.0: "9007199254740992", 295147905179352830000.0: "295147905179352830000",
                 1e21: "1e+21", 1e-7: "1e-7", 0.000001: "0.000001", 333333333.3333333: "333333333.3333333",
                 10.0: "10", -1.5: "-1.5"}
        for value, text in cases.items():
            self.assertEqual(cr._jcs(value), text)
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                cr._jcs(bad)

    def test_key_order_is_utf16(self):
        self.assertEqual(cr._jcs({"דּ": 2, "\U0001F600": 1, "b": [None, True], "a": "€\n"}),
                         '{"a":"€\\n","b":[null,true],"\U0001F600":1,"דּ":2}')


class CredentialTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.tmp = tempfile.TemporaryDirectory()
        run = Path(self.tmp.name)
        self.records = run / "records.jsonl"
        self.enf = Enforcer(policy(), str(self.records), str(run), TREE, launcher=LAUNCHER,
                            identity_jwks=self.f.jwks)

    def tearDown(self):
        self.tmp.cleanup()

    def decide(self, body):
        return self.enf.decide(body)

    def last_identity(self):
        return self.enf.engine.records()[-1]["body"]["identity"]

    def test_valid_root_call_is_allowed_and_recorded_with_principal(self):
        d = self.decide(signed(call(), [self.f.root], self.f.root_key))
        self.assertEqual(d["outcome"], "ALLOW")
        ident = self.last_identity()
        self.assertTrue(ident["verified"])
        self.assertEqual(ident["principal"], PRINCIPAL)
        self.assertTrue(verify_chain(self.enf.engine.records()))

    def test_record_shows_full_delegation_chain_to_the_principal(self):
        chain = [self.f.root, self.f.child, self.f.grand]
        d = self.decide(signed(call(verb="fs.read", amount=0), chain, self.f.grand_key))
        self.assertEqual(d["outcome"], "ALLOW")
        rec = json.loads(self.records.read_text().splitlines()[-1])
        ident = rec["body"]["identity"]
        self.assertEqual([c["aid"] for c in ident["chain"]], [TREE, "child", "grand"])
        self.assertEqual([c["par"] for c in ident["chain"]], [None, TREE, "child"])
        self.assertEqual(ident["principal"], PRINCIPAL)
        self.assertEqual(ident["chain"][0]["iss"], f"wimse://{cr.TRUST_DOMAIN}/launcher/{LAUNCHER}")

    def test_missing_credential_is_denied(self):
        d = self.decide(call())
        self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.missing"))

    def test_forged_root_is_denied(self):
        mallory = cr.new_key()
        forged = cr.issue_root(mallory, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                               holder_jwk=cr.public_jwk(self.f.root_key), epoch=0)
        d = self.decide(signed(call(), [forged], self.f.root_key))
        self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.forged"))

    def test_tampered_claims_are_denied(self):
        h, c, s = self.f.root.split(".")
        claims = json.loads(cr._unb64(c)); claims["pcl"] = "act"; claims["cei"] = {"destroy": 10**9}
        tampered = ".".join([h, cr._b64(cr._json(claims)), s])
        d = self.decide(signed(call(), [tampered], self.f.root_key))
        self.assertEqual(d["message"]["reason"], "identity.forged")

    def test_stolen_credential_without_holder_key_is_denied(self):
        d = self.decide(signed(call(), [self.f.root], cr.new_key()))
        self.assertEqual(d["message"]["reason"], "identity.forged")

    def test_expired_credential_is_stale(self):
        old = cr.issue_root(self.f.issuer, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                            holder_jwk=cr.public_jwk(self.f.root_key), epoch=0, ttl=10, now=time.time() - 100)
        d = self.decide(signed(call(), [old], self.f.root_key))
        self.assertEqual((d["outcome"], d["rule"], d["message"]["reason"]), ("STALE", 3, "identity.expired"))

    def test_widened_delegation_is_denied(self):
        with self.assertRaises(cr.CredentialError):
            cr.delegate(self.f.grand, self.f.grand_key, agent_id="g2", holder_jwk=cr.public_jwk(cr.new_key()),
                        policy_class="act")
        cases = {
            "policy class": dict(policy_class="act"),
            "ceiling raised": dict(ceilings={"destroy": 1000}),
            "expiry later": dict(ttl=10**6),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                k = cr.new_key()
                wide = cr.delegate(self.f.grand if name == "policy class" else self.f.child,
                                   self.f.grand_key if name == "policy class" else self.f.child_key,
                                   agent_id="wide", holder_jwk=cr.public_jwk(k), check=False, **kw)
                chain = ([self.f.root, self.f.child, self.f.grand] if name == "policy class"
                         else [self.f.root, self.f.child]) + [wide]
                d = self.decide(signed(call(verb="fs.read", amount=0), chain, k))
                self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.widened"))

    def test_dropped_ceiling_is_widening(self):
        k = cr.new_key()
        _, p, si, _ = cr.parse(self.f.child)
        claims = {**p, "aid": "x", "sub": cr.agent_uri(TREE, "x"), "iss": p["sub"], "par": "child", "cei": {},
                  "del_depth": 2, "par_hash": cr._sha(si), "cnf": {"jwk": cr.public_jwk(k)}}
        token = cr.sign(self.f.child_key, "wit+jwt", claims)
        d = self.decide(signed(call(verb="fs.read", amount=0), [self.f.root, self.f.child, token], k))
        self.assertEqual(d["message"]["reason"], "identity.widened")

    def test_replay_after_stop_is_stale(self):
        body = call()
        self.assertEqual(self.decide(signed(body, [self.f.root], self.f.root_key))["outcome"], "ALLOW")
        self.enf.stop(TREE)
        d = self.decide(signed(call(), [self.f.root], self.f.root_key))
        self.assertEqual((d["outcome"], d["message"]["reason"]), ("STALE", "identity.epoch"))
        # Stamping the new epoch on the call does not help: the epoch is read from the signed credential.
        restamped = call(); restamped["tree"]["epoch_path"] = [1]
        d = self.decide(signed(restamped, [self.f.root], self.f.root_key))
        self.assertEqual(d["message"]["reason"], "identity.epoch")

    def test_stop_of_a_child_stales_only_its_subtree(self):
        # KM2 (security gaps): a stop names a node already seen under this tree, so the child acts first.
        self.assertEqual(self.decide(signed(call(verb="fs.read", amount=0), [self.f.root, self.f.child, self.f.grand],
                                            self.f.grand_key))["outcome"], "ALLOW")
        self.assertTrue(self.enf.stop("child")["stopped"])
        d = self.decide(signed(call(verb="fs.read", amount=0), [self.f.root, self.f.child, self.f.grand],
                               self.f.grand_key))
        self.assertEqual(d["message"]["reason"], "identity.epoch")
        self.assertEqual(self.decide(signed(call(), [self.f.root], self.f.root_key))["outcome"], "ALLOW")

    def _premint(self, epoch, agent_id="child"):
        """The root agent pre-mints a child credential with a delegator-chosen `epc` (the 19 Nov attack)."""
        k = cr.new_key()
        return cr.delegate(self.f.root, self.f.root_key, agent_id=agent_id, holder_jwk=cr.public_jwk(k),
                           epoch=epoch, policy_class="act"), k

    def read_as(self, chain, key):
        return self.decide(signed(call(verb="fs.read", amount=0), chain, key))

    def test_preminted_higher_epoch_does_not_survive_stop_of_the_child(self):
        # Formal model C-identity-branch-prestop: with `epc >= current`, epc=1..N pre-minted before a stop
        # stayed valid after it. Every guess must now be refused, before the stop and after it.
        preminted = [self._premint(e) for e in (1, 2, 1000, 2**53 - 1)]
        for token, k in preminted:
            self.assertEqual(self.read_as([self.f.root, token], k)["message"]["reason"], "identity.epoch")
        self.assertEqual(self.read_as([self.f.root, self.f.child], self.f.child_key)["outcome"], "ALLOW")
        self.enf.stop("child")
        for token, k in preminted + [(self.f.child, self.f.child_key)]:
            d = self.read_as([self.f.root, token], k)
            self.assertEqual((d["outcome"], d["message"]["reason"]), ("STALE", "identity.epoch"))

    def test_preminted_parent_does_not_keep_its_subtree_alive_after_revocation(self):
        # Formal model C-identity-branch-parent: a revoked parent's child stayed valid through an inflated link.
        parent, parent_key = self._premint(2**40)
        grand_key = cr.new_key()
        grand = cr.delegate(parent, parent_key, agent_id="grand", holder_jwk=cr.public_jwk(grand_key),
                            policy_class="plan")
        self.enf.stop("child")
        for chain, k in (([self.f.root, parent, grand], grand_key),
                         ([self.f.root, self.f.child, self.f.grand], self.f.grand_key)):
            d = self.read_as(chain, k)
            self.assertEqual((d["outcome"], d["message"]["reason"]), ("STALE", "identity.epoch"))

    def test_deliberate_redelegation_after_stop_uses_the_minted_epoch(self):
        self.enf.stop("child")
        minted = self.enf.epoch("child")["credential_epoch"]
        self.assertIsInstance(minted, int)
        self.assertGreater(minted, 0)
        fresh, k = self._premint(minted)
        self.assertEqual(self.read_as([self.f.root, fresh], k)["outcome"], "ALLOW")
        # A second stop mints a new value; the restart credential is then stale too.
        self.enf.stop("child")
        self.assertNotEqual(self.enf.epoch("child")["credential_epoch"], minted)
        self.assertEqual(self.read_as([self.f.root, fresh], k)["message"]["reason"], "identity.epoch")

    def test_minted_epoch_survives_restart_and_fails_closed_if_lost(self):
        self.enf.stop("child")
        minted = self.enf.epoch("child")["credential_epoch"]
        run = Path(self.tmp.name)
        again = Enforcer(policy(), str(self.records), str(run), TREE, launcher=LAUNCHER, identity_jwks=self.f.jwks)
        self.assertEqual(again.epoch("child")["credential_epoch"], minted)
        d = again.decide(signed(call(verb="fs.read", amount=0), [self.f.root, self.f.child], self.f.child_key))
        self.assertEqual(d["message"]["reason"], "identity.epoch")
        (run / "credential-epochs.json").unlink()
        lost = Enforcer(policy(), str(self.records), str(run), TREE, launcher=LAUNCHER, identity_jwks=self.f.jwks)
        self.assertIsNone(lost.epoch("child")["credential_epoch"])
        token, k = self._premint(minted)
        for chain, key in (([self.f.root, self.f.child], self.f.child_key), ([self.f.root, token], k)):
            d = lost.decide(signed(call(verb="fs.read", amount=0), chain, key))
            self.assertEqual(d["message"]["reason"], "identity.epoch")

    def test_wrong_parent_is_denied(self):
        other_key = cr.new_key()
        other = cr.delegate(self.f.root, self.f.root_key, agent_id="other", holder_jwk=cr.public_jwk(other_key))
        # grand was delegated by child; presenting it under a sibling is a splice.
        d = self.decide(signed(call(verb="fs.read", amount=0), [self.f.root, other, self.f.grand], self.f.grand_key))
        self.assertIn(d["message"]["reason"], ("identity.forged", "identity.parent"))
        # A child signed by the right key but naming another parent is refused for its linkage.
        k = cr.new_key()
        _, p, si, _ = cr.parse(self.f.child)
        claims = {**p, "aid": "y", "sub": cr.agent_uri(TREE, "y"), "iss": p["sub"], "par": "someone-else",
                  "del_depth": 2, "par_hash": cr._sha(si), "cnf": {"jwk": cr.public_jwk(k)}}
        token = cr.sign(self.f.child_key, "wit+jwt", claims)
        d = self.decide(signed(call(verb="fs.read", amount=0), [self.f.root, self.f.child, token], k))
        self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.parent"))

    def test_proof_replay_and_request_swap_are_denied(self):
        body = signed(call(), [self.f.root], self.f.root_key)
        self.assertEqual(self.decide(json.loads(json.dumps(body)))["outcome"], "ALLOW")
        self.assertEqual(self.decide(json.loads(json.dumps(body)))["message"]["reason"], "identity.replay")
        swapped = {**call(amount=99), "agent_credential": body["agent_credential"]}
        self.assertEqual(self.decide(swapped)["message"]["reason"], "identity.proof")

    def test_launcher_claim_must_match_credential(self):
        d = self.decide(signed(call(launcher="mallory"), [self.f.root], self.f.root_key))
        self.assertEqual(d["message"]["reason"], "identity.binding")

    def test_credential_policy_class_and_ceiling_apply(self):
        chain = [self.f.root, self.f.child, self.f.grand]
        d = self.decide(signed(call(), chain, self.f.grand_key))
        self.assertEqual((d["outcome"], d["rule"], d["message"]["reason"]), ("DENY", 4, "mode.plan.credential"))
        d = self.decide(signed(call(amount=20), [self.f.root, self.f.child], self.f.child_key))
        self.assertEqual(d["message"]["reason"], "ceiling.credential.destroy")

    def test_depth_limit(self):
        chain, key = [self.f.root, self.f.child, self.f.grand], self.f.grand_key
        k = cr.new_key()
        great = cr.delegate(self.f.grand, key, agent_id="great", holder_jwk=cr.public_jwk(k))  # depth 3 = max
        d = self.decide(signed(call(verb="fs.read", amount=0), [*chain, great], k))
        self.assertEqual(d["outcome"], "ALLOW")
        with self.assertRaises(cr.CredentialError):
            cr.delegate(great, k, agent_id="too-deep", holder_jwk=cr.public_jwk(cr.new_key()))

    def test_hook_path_verifies_credential(self):
        run = Path(self.tmp.name)
        (run / "snapshots").mkdir(exist_ok=True)
        ident = {"tree_root": TREE, "epoch": 0, "lease_expires": time.time() + 600, "launcher": LAUNCHER,
                 "policy_owner": "owner", "workdir": str(run)}
        event = {"tool_name": "Read", "tool_input": {"file_path": str(run / "a")}}
        env = {cr.ENV_CHAIN: json.dumps([self.f.root]), cr.ENV_KEY: cr.key_text(self.f.root_key)}
        good = {**ident, "credential": cr.attach({"event": event, "ident": ident}, f"enforcer:{TREE}", env)}
        status, out = dispatch_post(self.enf, "/hook", {"event": event, "ident": good})
        self.assertTrue(out["allow"], out)
        status, out = dispatch_post(self.enf, "/hook", {"event": event, "ident": ident})
        self.assertFalse(out["allow"])

    def test_proxy_egress_is_decided_without_an_agent_credential(self):
        """The proxy's /egress calls are built by the enforcer from pinned identity (found live, 19 Nov)."""
        self.enf.model_hosts = {"api.deepinfra.com"}
        # The model-channel bound (security gaps, 7b051b1) allows inference paths with a deployer credential only.
        self.enf.credentials = {"api.deepinfra.com": "Bearer test-placeholder"}
        inference = "/v1/openai/chat/completions"
        pre = self.enf.egress_preflight({"host": "api.deepinfra.com", "port": 443, "bytes_out": 10,
                                         "path": inference})
        self.assertTrue(pre["allow"], pre)
        out = self.enf.egress({"host": "api.deepinfra.com", "port": 443, "bytes_out": 10, "path": inference,
                               "resolved_ips": ["93.184.215.14"]})
        self.assertTrue(out["allow"], out)

    def test_disabled_identity_keeps_old_behaviour(self):
        enf = Enforcer(policy(), "", self.tmp.name, TREE, launcher=LAUNCHER)
        self.assertEqual(enf.decide(call())["outcome"], "ALLOW")

    def test_offline_verification_from_published_jwks_only(self):
        """P1: a relying party with only the JWKS and generic JOSE steps verifies the root (no project code)."""
        import base64
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        jwk = self.f.jwks["keys"][0]
        h, c, s = self.f.root.split(".")
        pad = lambda t: base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))
        Ed25519PublicKey.from_public_bytes(pad(jwk["x"])).verify(pad(s), f"{h}.{c}".encode())
        self.assertEqual(json.loads(pad(h))["kid"], jwk["kid"])


if __name__ == "__main__":
    unittest.main()
