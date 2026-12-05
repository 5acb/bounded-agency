"""Tests for the spend gate (K72: DeepInfra billing is the ground truth). Run: python3 -I toolkit/a2a/test_spend.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spend  # noqa: E402

WORKER = """
import sys; sys.path.insert(0, sys.argv[1]); import spend
L = spend.Ledger(sys.argv[2], float(sys.argv[3]))
for _ in range(200):
    L.add(0.001)
    L.spent()
"""


class Fake:
    """A DeepInfra stand-in: months in cents, recent and limit in USD."""

    def __init__(self, months, recent=0.0, limit=105.0, credit=None):
        self.months, self.recent, self.limit, self.calls, self.fail = dict(months), recent, limit, 0, False
        self.credit = credit

    def snapshot(self, from_month):
        self.calls += 1
        if self.fail:
            raise spend.BillingUnavailable("URLError")
        return {"months": {m: c for m, c in self.months.items() if m >= from_month},
                "recent_usd": self.recent, "limit_usd": self.limit, "credit_usd": self.credit}


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


T0 = 1795780800.0  # 2026-11-27 UTC


class LocalOnlyTests(unittest.TestCase):
    def test_concurrent_writers_lose_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.json")
            caps = ["70", "100", "106.9", "9"] * 3
            procs = [subprocess.Popen([sys.executable, "-I", "-c", WORKER, HERE, path, c]) for c in caps]
            for p in procs:
                self.assertEqual(p.wait(), 0)
            self.assertAlmostEqual(spend.Ledger(path).spent(), 0.001 * 200 * len(caps), places=6)
            self.assertNotIn("cap_usd", json.load(open(path)))

    def test_cap_and_room(self):
        with tempfile.TemporaryDirectory() as d:
            L = spend.Ledger(os.path.join(d, "l.json"), 9.0)
            self.assertEqual(L.room(), 9.0)
            self.assertGreater(L.add(9.01), L.cap)
            self.assertLess(L.room(), 0)

    def test_default_cap_read_at_check_time(self):
        with tempfile.TemporaryDirectory() as d:
            L = spend.Ledger(os.path.join(d, "l.json"))
            old = spend.DEFAULT_CAP_USD
            try:
                spend.DEFAULT_CAP_USD = 200.0
                self.assertEqual(L.room(), 200.0)
            finally:
                spend.DEFAULT_CAP_USD = old

    def test_pre_k72_ledger_is_not_counted_when_deepinfra_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "l.json")
            with open(path, "w") as f:
                json.dump({"spent_usd": 122.22}, f)
            L = spend.Ledger(path, 5.0, provider=Fake({"2026.11": 9817}), baseline=os.path.join(d, "b.json"),
                             now=Clock(T0))
            self.assertAlmostEqual(L.spent(), 98.17)  # no baseline: the whole open month, never the old 122.22

    def test_default_cap_is_k75(self):
        # K75 (29 Nov 2026): no separate allocation; DeepInfra's monthly room and prepaid credit bound the cap.
        self.assertEqual(spend.DEFAULT_CAP_USD, float("inf"))


class ProviderTests(unittest.TestCase):
    def make(self, d, fake, clock, cap=4.0):
        L = spend.Ledger(os.path.join(d, "l.json"), cap, provider=fake, baseline=os.path.join(d, "b.json"), now=clock)
        return L

    def test_billed_since_baseline_is_spend(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}, recent=98.22), Clock(T0)
            L = self.make(d, fake, clock)
            L.set_baseline()
            self.assertEqual(L.spent(), 0.0)
            fake.months["2026.11"] = 9917  # DeepInfra bills $1.00
            clock.t += spend.POLL_S + 1
            self.assertAlmostEqual(L.spent(), 1.0)

    def test_month_rollover(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}), Clock(T0)
            L = self.make(d, fake, clock)
            L.set_baseline()
            fake.months.update({"2026.11": 9867, "2026.12": 150})
            clock.t += 5 * 86400
            self.assertAlmostEqual(L.spent(), 2.0)

    def test_recent_local_cost_counts_until_older_than_lag(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}), Clock(T0)
            L = self.make(d, fake, clock)
            L.set_baseline()
            L.add(0.30)  # not billed yet
            self.assertAlmostEqual(L.spent(), 0.30)
            fake.months["2026.11"] = 9847  # now billed
            clock.t += spend.POLL_S + 1
            self.assertAlmostEqual(L.spent(), 0.60)  # double-counted within the lag: fail closed
            clock.t += spend.LAG_S + 1
            self.assertAlmostEqual(L.spent(), 0.30)  # DeepInfra's figure alone

    def test_cap_bounded_by_deepinfra_monthly_limit(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}, recent=103.0, limit=105.0), Clock(T0)
            L = self.make(d, fake, clock, cap=4.0)
            L.set_baseline()
            self.assertAlmostEqual(L.cap, 2.0)  # $2 left under the $105 limit
            self.assertAlmostEqual(L.room(), 2.0)

    def test_cap_bounded_by_prepaid_credit_left(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}, recent=98.22, limit=200.0, credit=3.0), Clock(T0)
            L = self.make(d, fake, clock, cap=50.0)
            L.set_baseline()
            self.assertAlmostEqual(L.room(), 3.0)  # $3 of credit left, whatever the allocation says
            L.add(1.0)                             # not billed yet: counts against the credit at once
            self.assertAlmostEqual(L.room(), 2.0)

    def test_credit_from_deepinfra_checklist(self):
        b = spend.DeepInfraBilling()
        b._get = lambda path: ({"months": [{"period": "2026.11", "total_cost": 11551}]} if path.startswith("/payment")
                               else {"checklist": {"billing_type": "balance", "stripe_balance": -175.05,
                                                   "recent": 115.51, "limit": 200.0}})
        snap = b.snapshot("2026.11")
        self.assertAlmostEqual(snap["credit_usd"], 59.54)

    def test_unreadable_deepinfra_starts_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}), Clock(T0)
            L = self.make(d, fake, clock)
            L.set_baseline()
            self.assertGreater(L.room(), 0)
            fake.fail = True
            clock.t += spend.STALE_S + spend.POLL_S + 1
            self.assertEqual(L.cap, 0.0)
            self.assertLessEqual(L.room(), 0)

    def test_provider_polled_at_most_once_per_interval(self):
        with tempfile.TemporaryDirectory() as d:
            fake, clock = Fake({"2026.11": 9817}), Clock(T0)
            L = self.make(d, fake, clock)
            L.set_baseline()
            n = fake.calls
            for _ in range(20):
                L.add(0.001)
                L.room()
            self.assertEqual(fake.calls, n + 1)


class SecretsTests(unittest.TestCase):
    def test_secrets_read_only_into_memory(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.env")
            open(p, "w").write("DEEPINFRA_API_KEY=test-not-a-real-key\n")
            self.assertEqual(spend.secrets_env(p), {"DEEPINFRA_API_KEY": "test-not-a-real-key"})
            self.assertEqual(spend.secrets_env(os.path.join(d, "missing.env")), {})


if __name__ == "__main__":
    unittest.main()
