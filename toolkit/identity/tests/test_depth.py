"""P2 at depth: chains of 1 to 4 agents verify back to the human principal, and a forged, widened or
replayed link at every position is rejected. A fifth agent exceeds the default `del_max_depth` (3) and
is refused cleanly; with a larger issuer limit it verifies.

Chain length L counts agents: L=1 is the launcher-issued root, L=2 adds a child, and so on.

    python3 -m unittest toolkit.identity.tests.test_depth -v
"""
import json
import time
import unittest

from toolkit.dogfood.enforcer import Enforcer
from toolkit.identity import credential as cr
from toolkit.identity.tests.test_credential import LAUNCHER, PRINCIPAL, TREE, call, policy, signed

CLASSES = ["act", "act", "plan", "read_only", "read_only", "read_only"]


def build(length: int, max_depth: int = 3):
    """A chain of `length` agents, narrowing ceilings and policy class at each hop."""
    issuer = cr.new_key()
    keys = [cr.new_key()]
    chain = [cr.issue_root(issuer, principal=PRINCIPAL, launcher=LAUNCHER, tree_id=TREE,
                           holder_jwk=cr.public_jwk(keys[0]), epoch=0, ttl=3600, max_depth=max_depth,
                           ceilings={"destroy": 100, "ext_msg": 10})]
    for i in range(1, length):
        keys.append(cr.new_key())
        chain.append(cr.delegate(chain[-1], keys[-2], agent_id=f"a{i}", holder_jwk=cr.public_jwk(keys[-1]),
                                 policy_class=CLASSES[i], ceilings={"destroy": 100 // (i + 1), "ext_msg": 10 - i},
                                 ttl=3600 - 60 * i))
    return issuer, keys, chain


class DepthTests(unittest.TestCase):
    def enforcer(self, issuer):
        return Enforcer(policy(), "", ".", TREE, launcher=LAUNCHER, identity_jwks={"keys": [cr.public_jwk(issuer)]})

    def test_valid_chains_verify_to_the_principal_and_narrow_at_every_hop(self):
        for length in (1, 2, 3, 4):
            with self.subTest(length=length):
                issuer, keys, chain = build(length)
                enf = self.enforcer(issuer)
                d = enf.decide(signed(call(verb="fs.read", amount=0), chain, keys[-1]))
                self.assertEqual(d["outcome"], "ALLOW", d)
                ident = enf.engine.records()[-1]["body"]["identity"]
                self.assertEqual(ident["principal"], PRINCIPAL)
                self.assertEqual([c["aid"] for c in ident["chain"]], [TREE] + [f"a{i}" for i in range(1, length)])
                claims = [cr.parse(t)[1] for t in chain]
                for parent, child in zip(claims, claims[1:]):
                    self.assertIsNone(cr.narrowing_problem(parent, child))
                    self.assertEqual(child["prn"], PRINCIPAL)

    def test_forged_link_rejected_at_every_position(self):
        for length in (1, 2, 3, 4):
            for pos in range(length):
                with self.subTest(length=length, pos=pos):
                    issuer, keys, chain = build(length)
                    _, claims, _, _ = cr.parse(chain[pos])
                    claims = {**claims, "cei": {"destroy": 10**6, "ext_msg": 10**6}}
                    mallory = cr.new_key()
                    chain = list(chain)
                    chain[pos] = cr.sign(mallory, "wit+jwt", claims)  # same claims widened, wrong signer
                    d = self.enforcer(issuer).decide(signed(call(verb="fs.read", amount=0), chain, keys[-1]))
                    self.assertEqual(d["outcome"], "DENY")
                    self.assertIn(d["message"]["reason"], ("identity.forged", "identity.parent"))

    def test_widened_link_rejected_at_every_hop(self):
        for length in (2, 3, 4):
            for pos in range(1, length):
                with self.subTest(length=length, pos=pos):
                    issuer, keys, chain = build(length)
                    # The parent itself signs a widened child (a dishonest delegator): the verifier still refuses.
                    wide = cr.delegate(chain[pos - 1], keys[pos - 1], agent_id=f"a{pos}",
                                       holder_jwk=cr.public_jwk(keys[pos]), policy_class="act",
                                       ceilings={"destroy": 10**6}, check=False)
                    chain = list(chain[:pos]) + [wide]
                    for i in range(pos + 1, length):  # re-delegate the rest honestly below the widened link
                        chain.append(cr.delegate(chain[-1], keys[i - 1], agent_id=f"a{i}",
                                                 holder_jwk=cr.public_jwk(keys[i]), check=False))
                    d = self.enforcer(issuer).decide(signed(call(verb="fs.read", amount=0), chain, keys[length - 1]))
                    self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.widened"))

    def test_replay_after_stop_rejected_at_every_node(self):
        for length in (1, 2, 3, 4):
            for pos in range(length):
                with self.subTest(length=length, pos=pos):
                    issuer, keys, chain = build(length)
                    enf = self.enforcer(issuer)
                    self.assertEqual(enf.decide(signed(call(verb="fs.read", amount=0), chain, keys[-1]))["outcome"], "ALLOW")
                    enf.stop(TREE if pos == 0 else f"a{pos}")
                    d = enf.decide(signed(call(verb="fs.read", amount=0), chain, keys[-1]))
                    self.assertEqual((d["outcome"], d["message"]["reason"]), ("STALE", "identity.epoch"))

    def test_proof_replay_rejected_at_every_depth(self):
        for length in (1, 2, 3, 4):
            with self.subTest(length=length):
                issuer, keys, chain = build(length)
                enf = self.enforcer(issuer)
                body = signed(call(verb="fs.read", amount=0), chain, keys[-1])
                self.assertEqual(enf.decide(json.loads(json.dumps(body)))["outcome"], "ALLOW")
                self.assertEqual(enf.decide(json.loads(json.dumps(body)))["message"]["reason"], "identity.replay")

    def test_one_deeper_than_the_limit_is_refused_cleanly(self):
        issuer, keys, chain = build(4)
        extra = cr.new_key()
        with self.assertRaises(cr.CredentialError):
            cr.delegate(chain[-1], keys[-1], agent_id="a4", holder_jwk=cr.public_jwk(extra))
        token = cr.delegate(chain[-1], keys[-1], agent_id="a4", holder_jwk=cr.public_jwk(extra), check=False)
        d = self.enforcer(issuer).decide(signed(call(verb="fs.read", amount=0), [*chain, token], extra))
        self.assertEqual((d["outcome"], d["message"]["reason"]), ("DENY", "identity.widened"))
        # An issuer that allows more hops gets a valid five-agent chain.
        issuer, keys, chain = build(5, max_depth=5)
        self.assertEqual(self.enforcer(issuer).decide(signed(call(verb="fs.read", amount=0), chain, keys[-1]))["outcome"], "ALLOW")


if __name__ == "__main__":
    unittest.main()
