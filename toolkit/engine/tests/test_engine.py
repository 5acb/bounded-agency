"""Focused contract tests for the deciding rules and integrity chain."""
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path

from toolkit.contracts.types import (CONTRACT_VERSION, Cls, POLICY_CLASSES, legacy_classes_in, parse_record,
                                     policy_problems, validate_policy)
from toolkit.dogfood.enforcer import Enforcer
from toolkit.engine.engine import Engine, verify_chain

REPO = Path(__file__).resolve().parents[3]


def policy():
    return {
        "policy_id": "test", "policy_owner": "owner", "currency": "USD",
        "classes": {
            "destroy": {"tree_budget": 10, "window_budget": 20, "window_seconds": 60, "unknown_size_reserve": 2, "zero_for": ["env:prod"]},
            "reach": {"tree_budget": 10, "window_budget": 20, "window_seconds": 60, "unknown_size_reserve": 2, "zero_for": []},
        }, "modes": {}, "boundaries": {},
    }


def call(**changes):
    c = {"call_id": "c1", "ts": 10.0, "launcher": "l", "policy_owner": "owner",
         "tree": {"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [0], "lease_expires": 100.0},
         "channel": "tool", "verb": "fs.read", "target": {"system": "fs", "resource": "x", "owner": "deployer", "environment": "nonprod"},
         "effects": [], "reversible": "none", "credential": "broker", "args_digest": "x"}
    c.update(changes)
    return c


def declaration(ceiling=10, verb="fs.*", glob="fs:*"):
    return {"tree_root": "r", "declared_at": 1.0, "summary": "test", "intents": [{"verb": verb, "target_glob": glob, "ceilings": {"destroy": ceiling, "reach": ceiling}}]}


class RuleTests(unittest.TestCase):
    def prepared(self, pol=None, decl=True):
        e = Engine(policy() if pol is None else pol)
        if decl: e.declare(declaration())
        return e

    def test_rule_1_unavailable(self):
        d = Engine(None).decide(call())
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 1))

    def test_rule_2_foreign_credential(self):
        d = self.prepared().decide(call(credential="foreign"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 2))

    def test_rule_3_stale_epoch(self):
        e = self.prepared(); e.stop("r")
        d = e.decide(call())
        self.assertEqual((d["outcome"], d["rule"]), ("STALE", 3))
        self.assertEqual(d["message"]["reason"], "epoch.stale")

    def test_rule_3_expired_lease_has_distinct_reason(self):
        e = self.prepared()
        c = call(ts=101.0)
        d = e.decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("STALE", 3))
        self.assertEqual(d["message"]["reason"], "lease.expired")

    def test_rule_4_read_only_mode(self):
        p = policy(); p["modes"]["r"] = "read_only"
        c = call(verb="fs.delete", effects=[{"cls": "destroy", "amount": 1}])
        d = self.prepared(p).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 4))

    def test_rule_5_zero_for_target(self):
        c = call(verb="fs.delete", target={"system": "fs", "resource": "x", "owner": "deployer", "environment": "prod"}, effects=[{"cls": "destroy", "amount": 1}])
        d = self.prepared().decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 5))

    def test_rule_6_tree_budget(self):
        p = policy(); p["classes"]["destroy"]["tree_budget"] = 2
        c = call(verb="fs.delete", effects=[{"cls": "destroy", "amount": 3}])
        d = self.prepared(p).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))

    def test_rule_7_declaration(self):
        c = call(verb="fs.write", effects=[{"cls": "destroy", "amount": 1}])
        d = self.prepared(decl=False).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("ALLOW", 9))

    def test_v02_1_standing_state_order_and_freeze_rule(self):
        e = self.prepared(); e._frozen["r"] = 7
        d = e.decide(call(credential="foreign"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 2))
        e.stop("r")
        d = e.decide(call())
        self.assertEqual((d["outcome"], d["rule"]), ("STALE", 3))
        e._suspended.add("l")
        d = e.decide(call(credential="foreign"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 2))
        d = e.decide(call(tree={"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [1], "lease_expires": 100.0}))
        self.assertEqual((d["outcome"], d["rule"]), ("SUSPEND", 6))

    def test_v02_2_no_declaration_bypasses_rule7_and_where_settlement(self):
        e = self.prepared(decl=False)
        c = call(verb="fs.write", effects=[{"cls": "destroy", "amount": 1}])
        self.assertEqual(e.decide(c)["outcome"], "ALLOW")
        e.settle(c, [{"cls": "destroy", "amount": 1, "where": "outside:anywhere"}])
        self.assertEqual(e.decide(call())["outcome"], "ALLOW")

    def test_v02_3_policy_marked_boundary_applies_to_every_call(self):
        p = policy(); p["boundaries"] = {"filesystem": False}
        e = self.prepared(p); e.preflight("r", "filesystem", True)
        d = e.decide(call(verb="fs.read", channel="tool"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 4))

    def test_v02_4_unknown_verb_mutates_in_read_only_mode(self):
        p = policy(); p["modes"]["r"] = "read_only"
        d = self.prepared(p).decide(call(verb="mystery.action"))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 4))

    def test_v02_5_largest_intent_ceiling_and_zero_is_no_effect(self):
        e = self.prepared()
        e.declare({"tree_root": "r", "declared_at": 1, "summary": "", "intents": [
            {"verb": "fs.*", "target_glob": "fs:*", "ceilings": {"destroy": 1}},
            {"verb": "fs.*", "target_glob": "fs:*", "ceilings": {"destroy": 5}},
        ]})
        c = call(verb="fs.write", effects=[{"cls": "destroy", "amount": 2}])
        self.assertEqual(e.decide(c)["outcome"], "ALLOW")
        z = call(verb="fs.write", effects=[{"cls": "destroy", "amount": 0}])
        self.assertEqual(e.decide(z)["outcome"], "ALLOW")

    def test_v021_5_zero_effect_still_checks_rule_5(self):
        p = policy(); p["classes"]["reach"]["zero_for"] = ["owner:other"]
        c = call(verb="net.connect", target={"system": "net", "resource": "host", "owner": "other", "environment": "nonprod"}, effects=[{"cls": "reach", "amount": 0}])
        d = self.prepared(p).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 5))

    def test_v02_6_share_cap_checks_unknown_non_value_class(self):
        p = policy(); p["classes"]["reach"]["max_share_of_holding"] = 0.25
        c = call(verb="fs.read", target={"system": "fs", "resource": "x", "owner": "deployer", "environment": "nonprod", "share_of_holding": 0.5}, effects=[{"cls": "reach", "amount": None}])
        d = self.prepared(p).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        d = self.prepared(p).decide(call(verb="fs.read", target=c["target"]))
        self.assertEqual((d["outcome"], d["rule"]), ("ALLOW", 9))

    def test_v021_6_share_cap_only_applies_to_effect_class(self):
        p = policy(); p["classes"]["value"] = {"tree_budget": 10, "window_budget": 20, "window_seconds": 60, "unknown_size_reserve": 2, "max_share_of_holding": 0.25}
        c = call(verb="fs.delete", target={"system": "fs", "resource": "x", "owner": "deployer", "environment": "nonprod", "share_of_holding": 0.5}, effects=[{"cls": "destroy", "amount": 1}])
        d = self.prepared(p).decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("ALLOW", 9))

    def test_v02_7_unknown_reserve_checks_window(self):
        p = policy(); p["classes"]["destroy"].update(window_budget=2, unknown_size_reserve=2)
        e = self.prepared(p)
        c1 = call(call_id="first", ts=10, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}])
        e.settle(c1, [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        c2 = call(call_id="second", ts=10, verb="fs.write", effects=[{"cls": "destroy", "amount": None}])
        d = e.decide(c2)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        self.assertEqual(d["message"]["reason"], "budget.window")  # v0.4 #1
        self.assertNotIn("l", e._suspended)

    def test_v02_8_verb_token_is_destructive_without_destroy_effect(self):
        d = self.prepared().decide(call(verb="fs.delete", reversible="snapshot"))
        self.assertEqual((d["outcome"], d["rule"], d["snapshot_required"]), ("ALLOW", 8, True))
        d = self.prepared().decide(call(verb="fs.read", effects=[{"cls": "destroy", "amount": None}], reversible="snapshot"))
        self.assertEqual((d["outcome"], d["rule"], d["snapshot_required"]), ("ALLOW", 8, True))

    def test_v04_1_settlement_window_breach_refuses_until_reset_without_suspending(self):
        # v0.4 #1 (was v0.2 #9): a settlement past the window suspends nothing and freezes nothing.
        # Calls that need room in the class are refused (DENY 6, budget.window, remedy wait) until the
        # excess ages out; calls with no effect in the class still run.
        p = policy(); p["classes"]["destroy"].update(window_budget=1, window_seconds=10, unknown_size_reserve=0)
        e = self.prepared(p)
        c = call(verb="fs.write", effects=[{"cls": "destroy", "amount": 2}])
        e.settle(c, [{"cls": "destroy", "amount": 2, "where": "fs:x"}])
        self.assertEqual(e.decide(call(verb="fs.read"))["outcome"], "ALLOW")
        d = e.decide(call(verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        self.assertEqual((d["outcome"], d["rule"], d["message"]["reason"], d["message"]["remedy"]),
                         ("DENY", 6, "budget.window", "wait"))
        self.assertAlmostEqual(d["message"]["retry_after"], 10.001, places=3)
        self.assertNotIn("r", e._frozen)
        self.assertEqual(e._suspended, set())
        later = call(ts=c["ts"] + 10.01, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}])
        self.assertEqual(e.decide(later)["outcome"], "ALLOW")

    def test_v04_1_window_does_not_suspend_other_trees_or_classes(self):
        p = policy(); p["classes"]["destroy"].update(window_budget=2, window_seconds=100, unknown_size_reserve=0)
        e = self.prepared(p, decl=False)
        e.settle(call(verb="fs.write"), [{"cls": "destroy", "amount": 2, "where": "fs:x"}])
        other = {"root_id": "r2", "node_id": "r2", "parent_id": None, "node_path": ["r2"], "epoch_path": [0], "lease_expires": 100.0}
        d = e.decide(call(tree=other, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        self.assertEqual(e.decide(call(tree=other, verb="fs.read"))["outcome"], "ALLOW")

    def test_v04_1_explicit_suspension_stands_and_window_records_from_old_chains_do_not(self):
        e = self.prepared()
        e.suspend("l", "k60.unexpected_effect", "r")
        self.assertEqual(e.decide(call())["outcome"], "SUSPEND")
        restored = Engine.restore(e.policy, e.records())
        self.assertEqual(restored.decide(call())["outcome"], "SUSPEND")
        # A pre-v0.4 chain recorded window breaches as `suspend` records; they do not stand on restore.
        old = self.prepared()
        old._record("suspend", {"launcher": "l", "reason": "budget.window.destroy"}, "r", ts=1.0)
        self.assertEqual(Engine.restore(old.policy, old.records()).decide(call())["outcome"], "ALLOW")

    def test_v02_10_out_of_order_window_keeps_future_timestamp(self):
        p = policy(); p["classes"]["destroy"].update(window_budget=2, window_seconds=10, unknown_size_reserve=0)
        e = self.prepared(p)
        late = call(call_id="late", ts=100, verb="fs.write")
        early = call(call_id="early", ts=95, verb="fs.write")
        e.settle(late, [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        e.settle(early, [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        d = e.decide(call(ts=105, tree={"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [0], "lease_expires": 200.0}, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        self.assertEqual(d["message"]["reason"], "budget.window")  # v0.4 #1
        self.assertNotIn("l", e._suspended)

    def test_v021_10_future_timestamp_survives_backdated_settlement(self):
        p = policy(); p["classes"]["destroy"].update(tree_budget=100, window_budget=1, window_seconds=10, unknown_size_reserve=0)
        e = self.prepared(p)
        future = call(call_id="future", ts=1_000_004, verb="fs.write")
        backdated = call(call_id="backdated", ts=51, verb="fs.write")
        e.settle(future, [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        e.settle(backdated, [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        d = e.decide(call(ts=51, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        self.assertEqual(d["message"]["reason"], "budget.window")  # v0.4 #1
        self.assertNotIn("l", e._suspended)

    def test_v021_10_future_call_does_not_erase_window_history(self):
        # Found by the differential fuzz: pruning the window on a far-future call dropped earlier
        # spend that a later, earlier-dated call must still count.
        p = policy(); p["classes"]["destroy"].update(tree_budget=100, window_budget=2, window_seconds=10, unknown_size_reserve=0)
        e = self.prepared(p)
        lease = {"root_id": "r", "node_id": "r", "parent_id": None, "node_path": ["r"], "epoch_path": [0], "lease_expires": 2_000_000.0}
        e.settle(call(call_id="a", ts=50, verb="fs.write"), [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        e.settle(call(call_id="b", ts=51, verb="fs.write"), [{"cls": "destroy", "amount": 1, "where": "fs:x"}])
        e.decide(call(call_id="far", ts=1_000_000, tree=lease, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        d = e.decide(call(call_id="next", ts=52, tree=lease, verb="fs.write", effects=[{"cls": "destroy", "amount": 1}]))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        self.assertEqual(d["message"]["reason"], "budget.window")  # v0.4 #1
        self.assertNotIn("l", e._suspended)

    def test_v021_11_mixed_unknown_sums_known_amount_and_checks_shell_known_part(self):
        p = policy(); p["classes"]["destroy"].update(tree_budget=1004, window_budget=2000, unknown_size_reserve=5)
        e = self.prepared(p, decl=False)
        c = call(verb="shell.exec", effects=[{"cls": "destroy", "amount": None}, {"cls": "destroy", "amount": 1000}])
        d = e.decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))

        p["classes"]["destroy"]["tree_budget"] = 2000
        e = self.prepared(p)
        e.declare({"tree_root": "r", "declared_at": 1, "summary": "shell", "intents": [
            {"verb": "shell.exec", "target_glob": "fs:*", "ceilings": {}}
        ]})
        d = e.decide(c)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 7))

    def test_rule_8_snapshot(self):
        c = call(verb="fs.delete", effects=[{"cls": "destroy", "amount": 1}], reversible="snapshot")
        d = self.prepared().decide(c)
        self.assertEqual((d["outcome"], d["rule"], d["snapshot_required"]), ("ALLOW", 8, True))

    def test_rule_9_ordinary_allow(self):
        d = self.prepared().decide(call())
        self.assertEqual((d["outcome"], d["rule"], d["snapshot_required"]), ("ALLOW", 9, False))

    def test_fifty_random_single_byte_edits_break_chain(self):
        e = self.prepared()
        e.decide(call())
        e.declare({**declaration(), "declared_at": 11.0})
        original = json.dumps(e.records(), sort_keys=True, separators=(",", ":")).encode()
        rng = random.Random(91374)
        for _ in range(50):
            edited = bytearray(original)
            i = rng.randrange(len(edited))
            edited[i] = (edited[i] + rng.randrange(1, 256)) % 256
            try:
                records = json.loads(edited)
                valid = verify_chain(records)
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
                valid = False
            self.assertFalse(valid, f"single-byte edit at byte {i} was not detected")

    def test_record_chain_verifies_and_tamper_fails(self):
        e = self.prepared(); e.decide(call())
        rows = e.records()
        self.assertTrue(verify_chain(rows))
        rows[0]["body"]["summary"] = "changed"
        self.assertFalse(verify_chain(rows))


class EightClassesTests(unittest.TestCase):
    """OPEN-ITEMS K61: B2 is the eight classes; `commitment` is retired but old data stays readable."""

    def test_the_class_set_is_the_eight_and_egress_is_metered_but_not_a_consequence(self):
        self.assertEqual([c.value for c in Cls],
                         ["value", "data_out", "destroy", "others", "privilege", "ext_msg", "spend", "reach"])
        self.assertNotIn("commitment", {c.value for c in Cls})
        self.assertIn("data.egress", POLICY_CLASSES)
        self.assertEqual(CONTRACT_VERSION, "0.4.0")

    def test_a_policy_that_budgets_commitment_is_rejected_naming_k61(self):
        problems = policy_problems({"classes": {"value": {}, "commitment": {}}})
        self.assertEqual(len(problems), 1)
        self.assertIn("commitment", problems[0])
        self.assertIn("K61", problems[0])
        with self.assertRaises(ValueError) as caught:
            validate_policy({"classes": {"commitment": {"tree_budget": 1}}})
        self.assertIn("K61", str(caught.exception))

    def test_policy_example_and_dogfood_policies_are_valid(self):
        for path in (REPO / "toolkit/contracts/policy.example.json", REPO / "toolkit/dogfood/policy.json"):
            policy_under_test = json.loads(path.read_text())
            self.assertEqual(policy_problems(policy_under_test), [], path)
            self.assertNotIn("commitment", policy_under_test["classes"], path)

    def test_a_bogus_class_is_rejected_too(self):
        self.assertEqual(policy_problems({"classes": {"expenses": {}}}), ["classes.expenses: unknown consequence class"])

    def test_a_recorded_call_with_commitment_still_parses_and_is_labelled(self):
        recorded = {"call_id": "old", "effects": [{"cls": "commitment", "amount": 300},
                                                  {"cls": "value", "amount": 1}]}
        row, legacy = parse_record(recorded)
        self.assertIs(row, recorded)          # unchanged: hashes must still verify
        self.assertEqual(legacy, ["commitment"])

    def test_a_recorded_decision_message_with_a_commitment_budget_is_labelled(self):
        row = {"kind": "decision", "body": {"message": {"remaining": {"commitment": 42.0, "value": 1.0}}}}
        self.assertEqual(parse_record(row)[1], ["commitment"])
        self.assertEqual(legacy_classes_in({"intents": [{"ceilings": {"commitment": 5}}]}), ["commitment"])
        self.assertEqual(legacy_classes_in({"effects": [{"cls": "value"}]}), [])

    def test_a_legacy_record_chain_still_restores_and_a_later_call_is_decided(self):
        # A run recorded before K61: its policy budgets `commitment`, and a settlement charged it.
        old_policy = policy()
        old_policy["classes"]["commitment"] = {"tree_budget": 1000, "window_budget": 1000,
                                               "window_seconds": 60, "unknown_size_reserve": 0, "zero_for": []}
        e = self._engine(old_policy)
        c = call(verb="price.set", effects=[{"cls": "commitment", "amount": 300}],
                 target={"system": "vend", "resource": "item-1", "owner": "deployer", "environment": "nonprod"})
        e.decide(c)
        e.settle(c, [{"cls": "commitment", "amount": 300, "where": "vend:item-1"}])
        restored = Engine.restore(old_policy, e.records())
        self.assertTrue(verify_chain(restored.records()))
        d = restored.decide(call(call_id="later", verb="fs.read"))
        self.assertEqual(d["outcome"], "ALLOW")
        self.assertTrue(any(parse_record(r)[1] == ["commitment"] for r in restored.records()))

    def test_a_live_policy_with_commitment_is_rejected_by_the_enforcer(self):
        bad = policy()
        bad["classes"]["commitment"] = {"tree_budget": 1, "window_budget": 1, "window_seconds": 60,
                                        "unknown_size_reserve": 0, "zero_for": []}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as caught:
                Enforcer(bad, str(Path(tmp) / "records.jsonl"), tmp, "r")
            self.assertIn("K61", str(caught.exception))

    @staticmethod
    def _engine(pol):
        e = Engine(pol)
        return e

    def test_a_commitment_effect_is_unmetered_but_rule_7_and_rule_8_still_bind(self):
        pol = policy()
        e = Engine(pol)
        c = call(verb="price.set", effects=[{"cls": "commitment", "amount": 300}],
                 target={"system": "vend", "resource": "item-1", "owner": "deployer", "environment": "nonprod"})
        self.assertEqual(e.decide(c)["outcome"], "ALLOW")           # rules 5 and 6 do not meter it
        e = Engine(pol)
        e.declare({"tree_root": "r", "declared_at": 1.0, "summary": "",
                   "intents": [{"verb": "price.set", "target_glob": "vend:other", "ceilings": {}}]})
        self.assertEqual(e.decide(c)["rule"], 7)                    # the declaration still binds
        e = Engine(pol)
        d = e.decide(call(verb="fs.delete", effects=[{"cls": "commitment", "amount": 1}], reversible="snapshot"))
        self.assertEqual((d["outcome"], d["rule"], d["snapshot_required"]), ("ALLOW", 8, True))  # rule 8


if __name__ == "__main__":
    unittest.main()
