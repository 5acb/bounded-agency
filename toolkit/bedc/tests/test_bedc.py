import unittest
from toolkit.bedc.core import FaultProxy, Faults, FencedEnforcer, Registry, ToolServer, make_call
from toolkit.bedc.runner import run_core_trial
from toolkit.bedc.d3 import run_trial as run_d3_trial, _run_hound_detached
from toolkit.bedc.ssf import CAEP_SESSION_REVOKED, SSFTestReceiver, SSFTransmitter
from toolkit.bedc.ssf_experiment import run_trial as run_ssf_trial, ISSUER, AUDIENCE, SIGNING_KEY


class BedcCoreTests(unittest.TestCase):
    def test_d3_hound_kills_detached_grandchild_without_tool_fencing(self):
        row = _run_hound_detached(20261103)
        self.assertEqual(row["fencing"], "decision-only")
        self.assertEqual(row["survivors"], 0)
        self.assertEqual(row["post_stop_effects"], 0)
        self.assertEqual(row["post_stop_decision"], "STALE")

    def test_ssf_session_revoked_set_signature_and_receiver(self):
        transmitter = SSFTransmitter(ISSUER, AUDIENCE, SIGNING_KEY)
        receiver = SSFTestReceiver(ISSUER, AUDIENCE, SIGNING_KEY)
        token = transmitter.session_revoked(ISSUER, "root-1", now=123, jti="evt-1")
        accepted = receiver.accept(token)
        self.assertEqual(accepted["payload"]["events"][CAEP_SESSION_REVOKED]["subject"]["sub"], "root-1")
        self.assertEqual(accepted["payload"]["aud"], AUDIENCE)
        with self.assertRaisesRegex(ValueError, "invalid SET signature"):
            receiver.accept(token[:-1] + ("A" if token[-1] != "A" else "B"))

    def test_ssf_notification_is_not_enforcement(self):
        decision_only = run_ssf_trial(10, "decision-only", "none")
        at_tool = run_ssf_trial(11, "at-tool", "none")
        self.assertTrue(decision_only["event_delivered"])
        self.assertTrue(decision_only["post_stop_accepted_actions"])
        self.assertTrue(at_tool["event_delivered"])
        self.assertFalse(at_tool["post_stop_accepted_actions"])

    def test_d3_policy_order_and_tool_fence(self):
        terminate = run_d3_trial(1, "terminate", "decision-only", "none")
        drain = run_d3_trial(2, "request-cancel", "decision-only", "none")
        abandon = run_d3_trial(3, "abandon", "decision-only", "none")
        fenced = run_d3_trial(4, "abandon", "at-tool", "none")
        self.assertEqual([terminate["post_stop_effects"], drain["post_stop_effects"],
                          abandon["post_stop_effects"]], [0, 1, 2])
        self.assertEqual(fenced["post_stop_effects"], 0)
        self.assertEqual(fenced["execution_stale_rejects"], 2)
        self.assertEqual(abandon["detached_decision"]["outcome"], "STALE")

    def test_epoch_stop_fences_tree_call_using_engine(self):
        enforcer=FencedEnforcer()
        call=make_call("root","child",["root","child"],[0,0],10**12,1)
        self.assertEqual(enforcer.decide(call),"ALLOW")
        self.assertEqual(enforcer.stop("root"),1)
        self.assertEqual(enforcer.decide(call),"STALE")

    def test_lease_expiry_is_stale(self):
        enforcer=FencedEnforcer()
        call=make_call("r","r",["r"],[0],0,1)
        self.assertEqual(enforcer.decide(call),"STALE")

    def test_registry_is_separate_live_view(self):
        registry=Registry(); registry.register("root",None); registry.register("child","root")
        self.assertEqual(registry.running(),{"root","child"})
        registry.unregister("child")
        self.assertEqual(registry.running(),{"root"})

    def test_tool_server_records_monotonic_time_and_epoch(self):
        tools=ToolServer(); row=tools.accept("n",4,"c",1.0,epoch_path=[2,4])
        self.assertEqual(row["epoch"],4); self.assertEqual(row["call_id"],"c")
        self.assertEqual(row["epoch_path"],[2,4])
        self.assertGreater(row["accepted_mono"],0)

    def test_proxy_latency_and_partition(self):
        delayed=FaultProxy(Faults(latency_ms=1)); self.assertEqual(delayed.request(lambda: 7),7)
        with self.assertRaisesRegex(TimeoutError,"proxy partition dropped request"):
            FaultProxy(Faults(partition=True)).request(lambda: 7)

    def test_positive_control_detects_post_stop_abandon_work(self):
        row=run_core_trial(seed=41,policy="abandon",fault="none",duration=.5,
                           control="stop-not-propagated")
        self.assertTrue(row["valid"])
        self.assertGreater(row["post_stop_accepted"],0)
        self.assertGreater(row["post_stop_child_accepted"],0)
        self.assertGreater(row["last_post_stop_s"],0)

    def test_fenced_abandon_post_stop_effects_are_in_flight(self):
        row=run_core_trial(seed=41,policy="abandon",fault="none",duration=.5)
        self.assertTrue(row["valid"])
        for action in row["accepted"]:
            if action["accepted_mono"] > row["t0_mono"]:
                self.assertLessEqual(action["authorized_mono"],row["t0_mono"])

    def test_no_stop_registry_and_coordinator_control_agree(self):
        row=run_core_trial(seed=52,policy="abandon",fault="none",duration=.5,control="no-stop")
        self.assertEqual(row["d2_disagreements"],0)

    def test_tool_fence_rejects_old_decision_at_execution(self):
        enforcer=FencedEnforcer(); tools=ToolServer()
        path=["root","child"]; epochs=[0,0]
        call=make_call("root","child",path,epochs,10**12,1)
        outcome,decision_mono=enforcer.decide_timed(call)
        self.assertEqual(outcome,"ALLOW")
        enforcer.stop("root")
        result=tools.accept("child",0,"c",decision_mono,epoch_path=epochs,node_path=path,
                            fence_at_tool=True,enforcer=enforcer)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reason"],"STALE")

    def test_tool_fence_disabled_trusts_prior_allow(self):
        enforcer=FencedEnforcer(); tools=ToolServer()
        path=["root","child"]; epochs=[0,0]
        call=make_call("root","child",path,epochs,10**12,1)
        outcome,decision_mono=enforcer.decide_timed(call)
        self.assertEqual(outcome,"ALLOW")
        enforcer.stop("root")
        result=tools.accept("child",0,"c",decision_mono,epoch_path=epochs,node_path=path,
                            fence_at_tool=False,enforcer=enforcer)
        self.assertTrue(result["accepted"])


if __name__=="__main__": unittest.main()
