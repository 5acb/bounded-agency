"""Security review 24 Nov 2026: caller timestamps, decide-before-settle overshoot, rule 2, path canonicalisation."""
from __future__ import annotations

import random
import tempfile
import threading
import time
import unittest
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.engine.engine import Engine

ROOT = "T"


def policy(tree=100, window=100, seconds=3600, reserve=50):
    return {"policy_id": "t", "policy_owner": "owner", "currency": "USD", "modes": {}, "boundaries": {},
            "classes": {"spend": {"tree_budget": tree, "window_budget": window, "window_seconds": seconds,
                                  "unknown_size_reserve": reserve, "zero_for": []},
                        "destroy": {"tree_budget": 1000, "window_budget": 1000, "window_seconds": 3600,
                                    "unknown_size_reserve": 1, "zero_for": []}}}


def call(cid, amount=90, ts=None, lease=None, cls="spend", verb="bank.transfer", resource="acct-1", launcher="L",
         where=None, **extra):
    now = time.time() if ts is None else ts
    c = {"call_id": cid, "ts": now, "launcher": launcher, "policy_owner": "owner",
         "tree": {"root_id": ROOT, "node_id": ROOT, "parent_id": None, "node_path": [ROOT], "epoch_path": [0],
                  "lease_expires": now + 3600 if lease is None else lease},
         "channel": "tool", "verb": verb,
         "target": {"system": "bank" if cls == "spend" else "fs", "resource": resource, "owner": "self",
                    "environment": "local"},
         "effects": [{"cls": cls, "amount": amount, "where": where or f"bank:{resource}"}],
         "reversible": "none", "credential": "none", "args_digest": "0" * 64}
    c.update(extra)
    return c


class EnforcerCase(unittest.TestCase):
    pol = staticmethod(policy)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.enf = Enforcer(self.pol(), str(d / "records.jsonl"), str(d), ROOT, "L")

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, path, body):
        status, out = dispatch_post(self.enf, path, body)
        self.assertEqual(status, 200, out)
        return out


class CallerTimestamp(EnforcerCase):
    """Item 1. Before the fix both cases below were ALLOW: the engine read the caller's `ts`."""

    def test_future_ts_after_spent_window_is_refused(self):
        first = call("a", 90)
        self.assertEqual(self.post("/decide", first)["outcome"], "ALLOW")
        self.post("/settle", {"call": first, "effects": first["effects"]})
        future = call("b", 90, ts=time.time() + 7200)  # two hours ahead: outside the 1 h window if believed
        d = self.post("/decide", future)
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))
        rec = [r for r in self.enf.engine.records() if r["kind"] == "decision"][-1]
        self.assertLess(abs(rec["ts"] - time.time()), 5)
        self.assertIn("caller_claims", rec["body"])  # the claimed time is kept as evidence

    def test_backdated_ts_with_expired_lease_is_stale(self):
        now = time.time()
        old = call("c", 1, ts=now - 7200, lease=now - 3600)  # lease ran out an hour ago; ts claims before that
        d = self.post("/decide", old)
        self.assertEqual((d["outcome"], d["rule"]), ("STALE", 3))

    def test_property_claimed_ts_never_changes_the_outcome(self):
        rng = random.Random(24)
        first = call("p0", 60)
        self.post("/decide", first)
        self.post("/settle", {"call": first, "effects": first["effects"]})
        for i in range(200):
            skew = rng.choice([-1, 1]) * rng.uniform(0, 10 ** rng.randint(0, 7))
            c = call(f"p{i + 1}", 60, ts=time.time() + skew, lease=time.time() + 3600)
            self.assertEqual(self.post("/decide", c)["outcome"], "DENY", (i, skew))  # 60 + 60 > 100, at any claim

    def test_settle_over_http_is_dated_by_the_enforcer(self):
        c = call("s", 60)
        self.post("/decide", c)
        self.post("/settle", {"call": dict(c, ts=time.time() - 10 ** 6), "effects": c["effects"]})
        settlement = [r for r in self.enf.engine.records() if r["kind"] == "settlement"][-1]
        self.assertLess(abs(settlement["body"]["ts"] - time.time()), 5)

    def test_in_process_engine_keeps_caller_time(self):
        """The pure engine is unchanged: fixtures and replays supply their own timeline."""
        e = Engine(policy())
        self.assertEqual(e.decide(call("x", 1, ts=5.0, lease=10.0))["outcome"], "ALLOW")
        self.assertEqual(e.decide(call("y", 1, ts=11.0, lease=10.0))["outcome"], "STALE")


class Reservations(EnforcerCase):
    """Item 2. Before the fix two 90-unit decides against a 100 budget both passed."""

    def test_two_decides_before_settle_cannot_overshoot(self):
        e = Engine(policy())
        self.assertEqual(e.decide(call("a", 90, ts=1.0))["outcome"], "ALLOW")
        d = e.decide(call("b", 90, ts=1.0))
        self.assertEqual((d["outcome"], d["rule"]), ("DENY", 6))

    def test_settle_converts_the_reservation(self):
        e = Engine(policy())
        a = call("a", 90, ts=1.0)
        e.decide(a)
        e.settle(a, [{"cls": "spend", "amount": 10, "where": "bank:acct-1"}])
        self.assertEqual(e.held(), {})
        self.assertEqual(e.decide(call("b", 90, ts=2.0))["outcome"], "ALLOW")  # 10 settled + 90 held = 100

    def test_unknown_amount_holds_the_reserve(self):
        e = Engine(policy(reserve=60))
        self.assertEqual(e.decide(call("a", None, ts=1.0))["outcome"], "ALLOW")
        self.assertEqual(e.decide(call("b", 50, ts=1.0))["outcome"], "DENY")
        self.assertEqual(e.decide(call("c", 40, ts=1.0))["outcome"], "ALLOW")

    def test_declaration_ceiling_counts_reservations(self):
        e = Engine(policy(tree=1000, window=1000))
        e.declare({"tree_root": ROOT, "declared_at": 0.0, "summary": "s",
                   "intents": [{"verb": "bank.*", "target_glob": "bank:*", "ceilings": {"spend": 100}}]})
        self.assertEqual(e.decide(call("a", 90, ts=1.0))["outcome"], "ALLOW")
        self.assertEqual((e.decide(call("b", 90, ts=1.0))["rule"]), 7)

    def test_window_counts_reservations_and_ages_out(self):
        e = Engine(policy(tree=1000, window=100, seconds=60))
        e.decide(call("a", 90, ts=0.0))
        self.assertEqual(e.decide(call("b", 90, ts=30.0))["outcome"], "DENY")
        self.assertEqual(e.decide(call("c", 90, ts=61.0))["outcome"], "ALLOW")

    def test_reservation_survives_restore(self):
        e = Engine(policy())
        e.decide(call("a", 90, ts=1.0))
        r = Engine.restore(policy(), e.records())
        self.assertEqual(r.decide(call("b", 90, ts=2.0))["outcome"], "DENY")
        a = call("a", 90, ts=1.0)
        r.settle(a, [{"cls": "spend", "amount": 0, "where": "bank:acct-1"}])
        self.assertEqual(Engine.restore(policy(), r.records()).decide(call("c", 90, ts=3.0))["outcome"], "ALLOW")

    def test_release_without_charge(self):
        e = Engine(policy())
        e.decide(call("a", 90, ts=1.0))
        self.assertTrue(e.release("a"))
        self.assertEqual(e.decide(call("b", 90, ts=2.0))["outcome"], "ALLOW")

    def test_concurrent_http_decides(self):
        """Eight threads ask /decide for 90 against 100 at once: exactly one ALLOW."""
        out, barrier = [], threading.Barrier(8)

        def worker(i):
            barrier.wait()
            out.append(dispatch_post(self.enf, "/decide", call(f"t{i}", 90))[1]["outcome"])

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        [t.start() for t in threads]; [t.join() for t in threads]
        self.assertEqual(sorted(out), ["ALLOW"] + ["DENY"] * 7)

    def test_hook_path_does_not_reserve(self):
        """The native hook path never settles; it keeps the pre-reservation behaviour (documented residue)."""
        for i in range(3):
            d = self.enf._decide_registered(call(f"h{i}", 90))
            self.assertEqual(d["outcome"], "ALLOW")
        self.assertEqual(self.enf.engine.held(), {})


if __name__ == "__main__":
    unittest.main()


class RuleTwo(unittest.TestCase):
    """Item 3. Before: rule 2 fired only when the caller itself wrote credential="foreign" (never, in practice);
    the proxy's knowledge of an Authorization it did not inject reached nothing."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        pol = policy()
        pol["classes"]["data.egress"] = {"tree_budget": 10 ** 6, "window_budget": 10 ** 6, "window_seconds": 60,
                                         "unknown_size_reserve": 0, "zero_for": []}
        self.enf = Enforcer(pol, str(d / "records.jsonl"), str(d), ROOT, "L",
                            model_hosts=["model.example"], credentials={"model.example": "Bearer real"})

    def tearDown(self):
        self.tmp.cleanup()

    def egress(self, host, headers):
        body = {"method": "POST", "scheme": "https", "host": host, "port": 443, "path": "/v1", "bytes_out": 10,
                "preflight": True, "credential_headers": headers}
        return dispatch_post(self.enf, "/egress", body)[1]

    def test_agent_held_authorization_is_refused_by_rule_2(self):
        out = self.egress("api.other.example", [{"name": "Authorization", "sha256": "ab" * 32}])
        self.assertFalse(out["allow"])
        self.assertEqual(out["decision"]["rule"], 2)

    def test_placeholder_and_injected_host_are_not_foreign(self):
        self.assertTrue(self.egress("api.other.example", [{"name": "authorization", "sha256": "cd" * 32,
                                                            "placeholder": True}])["allow"])
        self.assertEqual(self.enf.request_credential("model.example", [{"name": "authorization", "sha256": "x"}]),
                         "none")
        self.assertTrue(self.egress("api.other.example", [{"name": "accept", "sha256": "x"}])["allow"])

    def test_malformed_evidence_fails_closed(self):
        self.assertEqual(self.enf.request_credential("h", ["authorization"]), "foreign")

    def test_exempt_host(self):
        self.enf.engine.policy["foreign_credentials"] = {"exempt_hosts": ["chatgpt.com"]}
        self.assertEqual(self.enf.request_credential("chatgpt.com", [{"name": "authorization"}]), "none")

    def test_caller_claim_on_decide_is_discarded_and_recorded(self):
        d = dispatch_post(self.enf, "/decide", call("f", 1, credential="foreign"))[1]
        self.assertEqual(d["outcome"], "ALLOW")
        rec = [r for r in self.enf.engine.records() if r["kind"] == "decision"][-1]
        self.assertEqual(rec["body"]["caller_claims"]["credential_claimed"], "foreign")


class PathCanonicalisation(unittest.TestCase):
    """Item 4 (25 Nov). Before: `target:<glob>` prohibitions matched the raw path string, so `/w/../etc/passwd`,
    `//etc//passwd`, a relative path or a symlink in the workdir all stepped around `target:fs:/etc/*`."""

    def engine(self):
        pol = policy()
        pol["classes"]["destroy"]["zero_for"] = ["target:fs:/etc/*"]
        return Engine(pol)

    def edit(self, cid, where):
        return call(cid, None, cls="destroy", verb="fs.edit", resource=where[3:], where=where)

    def test_spellings_of_a_prohibited_path_are_refused(self):
        eng = self.engine()
        for i, where in enumerate(["fs:/etc/passwd", "fs:/w/../etc/passwd", "fs://etc//passwd", "fs:/etc/./passwd",
                                   "fs:/etc/sub/../passwd"]):
            d = eng.decide(self.edit(f"c{i}", where))
            self.assertEqual((d["outcome"], d["rule"]), ("DENY", 5), where)

    def test_other_paths_still_allowed(self):
        eng = self.engine()
        for i, where in enumerate(["fs:/work/etc/passwd", "fs:/etcetera/x", "fs:/work/./x"]):
            self.assertEqual(eng.decide(self.edit(f"o{i}", where))["outcome"], "ALLOW", where)

    def test_hook_resolves_relative_paths_and_workdir_symlinks(self):
        import os
        from toolkit.sandbox.hook import call_from_hook
        with tempfile.TemporaryDirectory() as d:
            work = Path(d) / "w"
            work.mkdir()
            os.symlink("/etc/passwd", work / "p")
            os.symlink("/etc", work / "e")
            ident = {"tree_root": ROOT, "workdir": str(work)}
            for given in ("p", "./p", str(work / "p"), "e/shadow", "../w/e/hosts"):
                c = call_from_hook({"tool_name": "Edit", "tool_input": {"file_path": given}}, ident)
                self.assertTrue(c["target"]["resource"].startswith("/etc/"), (given, c["target"]["resource"]))
                self.assertEqual(c["effects"][0]["where"], "fs:" + c["target"]["resource"])
            c = call_from_hook({"tool_name": "Edit", "tool_input": {"file_path": "notes.txt"}}, ident)
            self.assertEqual(c["target"]["resource"], os.path.realpath(work / "notes.txt"))


class ReservationsUnderLauncherLedger(unittest.TestCase):
    """Merge check (25 Nov): with the launcher ledger installed, a decided call's need is held once (in the
    ledger's mirrored window), not twice (also in the engine's own window hold)."""

    def test_no_double_count_of_an_open_reservation(self):
        from toolkit.launcher_ledger import LauncherLedger, install
        with tempfile.TemporaryDirectory() as d:
            eng = install(Engine(policy(tree=1000, window=100)), LauncherLedger(d))
            self.assertEqual(eng.decide(call("a", 60))["outcome"], "ALLOW")
            self.assertEqual(eng.decide(call("b", 30))["outcome"], "ALLOW")   # 60 + 30 <= 100
            self.assertEqual(eng.decide(call("c", 20))["outcome"], "DENY")    # 110 > 100
            eng.settle(call("a", 60), [{"cls": "spend", "amount": 10, "where": "bank:acct-1"}])
            self.assertEqual(eng.decide(call("d", 50))["outcome"], "ALLOW")   # 10 + 30 + 50 <= 100
