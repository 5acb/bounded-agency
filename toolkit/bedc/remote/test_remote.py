import unittest

from toolkit.bedc.remote.model import FakeClock, FaultLink, LinkFault, ModelEnforcer, RemoteMember
from toolkit.bedc.remote.remote_executor import Lease, error_response
from toolkit.dogfood.enforcer import Enforcer, dispatch_post


class RemoteLeaseTests(unittest.TestCase):
    def test_partition_push_is_structured_service_unavailable_not_stale(self):
        status, body = error_response(TimeoutError("in-process client partition drops push delivery"))
        self.assertEqual(status, 503)
        self.assertEqual(body["outcome"], "PARTITION_DROP")
        self.assertNotEqual(body["outcome"], "STALE")
        self.assertEqual(error_response(PermissionError("cannot signal process"), "/ssf/push")[0], 500)
        self.assertEqual(error_response(PermissionError("bad control token"), "/execute")[0], 401)

    def test_enforcer_remote_registration_lease_and_epoch_fence(self):
        enforcer = Enforcer({}, "", ".", "root", remote_token="secret")
        status, registered = dispatch_post(enforcer, "/remote/register", {
            "token": "secret", "executor_id": "remote-a", "root": "root",
            "endpoint": "http://10.77.42.2:8791/ssf/push"})
        self.assertEqual(status, 200)
        self.assertTrue(registered["registered"])
        _, lease = dispatch_post(enforcer, "/remote/lease", {
            "token": "secret", "executor_id": "remote-a", "root": "root", "epoch": 0})
        self.assertTrue(lease["granted"])
        _, allowed = dispatch_post(enforcer, "/remote/fence", {
            "token": "secret", "executor_id": "remote-a", "root": "root", "epoch": 0})
        self.assertEqual(allowed["outcome"], "ALLOW")
        # Exercise epoch bump without invoking the intentionally live HTTP push path.
        enforcer.engine.stop("root")
        _, stale = dispatch_post(enforcer, "/remote/fence", {
            "token": "secret", "executor_id": "remote-a", "root": "root", "epoch": 0})
        self.assertEqual(stale["outcome"], "STALE")

    def test_lease_expires_with_fake_monotonic_clock_and_margin(self):
        now = FakeClock(10)
        lease = Lease(drift_bound=.02)
        lease.install(4, 5, now())
        self.assertTrue(lease.valid(4, now()))
        now.advance(4.89)
        self.assertTrue(lease.valid(4, now()))
        now.advance(.02)
        self.assertFalse(lease.valid(4, now()))
        self.assertFalse(lease.valid(3, now()))

    def test_pull_fence_rejects_after_stop(self):
        clock, enf = FakeClock(), ModelEnforcer()
        remote = RemoteMember(enf, clock, FaultLink(clock))
        self.assertEqual(remote.execute("before"), "ALLOW")
        enf.stop()
        self.assertEqual(remote.execute("after"), "STALE")
        self.assertEqual([e[1] for e in remote.effects], ["before"])

    def test_partition_fails_closed_at_local_lease_expiry(self):
        clock, enf = FakeClock(), ModelEnforcer()
        remote = RemoteMember(enf, clock, FaultLink(clock, LinkFault(drop=True)), lease_seconds=4)
        self.assertEqual(remote.execute("partition-call"), "PARTITION")
        enf.stop()
        clock.advance(3.95)
        self.assertEqual(remote.execute("before-expiry"), "PARTITION")
        clock.advance(.02)
        self.assertEqual(remote.execute("after-expiry"), "LEASE_EXPIRED")
        self.assertEqual(remote.effects, [])

    def test_partition_healed_after_stop_still_rejects_old_epoch(self):
        clock, enf = FakeClock(), ModelEnforcer()
        link = FaultLink(clock, LinkFault(partition_until=8))
        remote = RemoteMember(enf, clock, link, lease_seconds=3)
        enf.stop()
        clock.advance(8)
        self.assertEqual(remote.execute("healed"), "LEASE_EXPIRED")
        self.assertFalse(remote.renew())

    def test_latency_is_applied_before_pull_fence(self):
        clock, enf = FakeClock(), ModelEnforcer()
        remote = RemoteMember(enf, clock, FaultLink(clock, LinkFault(latency=.4)))
        self.assertEqual(remote.execute("latency"), "ALLOW")
        self.assertAlmostEqual(clock(), .4)

    def test_push_hounds_member_and_stops_later_calls(self):
        clock, enf = FakeClock(), ModelEnforcer()
        remote = RemoteMember(enf, clock, FaultLink(clock))
        remote.push_stop()
        self.assertEqual(remote.execute("after-push"), "STALE")
        self.assertEqual(remote.hound_at, clock())


if __name__ == "__main__":
    unittest.main()
