"""Kill-switch misuse (findings/2026-11-19-security-gaps, KM1-KM7): the enforcer's stop and control routes."""
from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood import container
from toolkit.dogfood.enforcer import Enforcer, dispatch_post

POLICY = {"policy_owner": "owner", "classes": {"data.egress": {"tree_budget": 1000, "window_budget": 1000,
                                                                "window_seconds": 60, "zero_for": []}},
          "steering": {"mode": "hard"}}


def call(root="T", nodes=None, epochs=None, lease=None, launcher="L"):
    nodes = [root] if nodes is None else nodes
    epochs = [0] * len(nodes) if epochs is None else epochs
    return {"call_id": f"c{time.time_ns()}", "ts": time.time(), "launcher": launcher, "policy_owner": "owner",
            "tree": {"root_id": root, "node_id": nodes[-1] if nodes else root, "parent_id": None,
                     "node_path": nodes, "epoch_path": epochs,
                     "lease_expires": lease if lease is not None else time.time() + 3600},
            "channel": "tool", "verb": "fs.read",
            "target": {"system": "fs", "resource": "x", "owner": "self", "environment": "local"},
            "effects": [], "reversible": "unknown", "credential": "none", "args_digest": "0" * 64}


class KillSwitchMisuse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / "run").mkdir()
        self.work = d / "work"; self.work.mkdir()
        self.enf = Enforcer(POLICY, str(d / "run/records.jsonl"), str(self.work), "T", "L",
                            launcher_token="LT", proxy_token="PT")
        self.assertTrue(self.enf.register_epoch("T", 0, "LT", "L")["registered"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_km1_unauthenticated_stop_is_refused(self):
        status, _ = dispatch_post(self.enf, "/stop", {"node": "T", "expect_epoch": 0})
        self.assertEqual(status, 401)
        status, _ = dispatch_post(self.enf, "/stop", {"node": "T", "expect_epoch": 0}, "PT")
        self.assertEqual(status, 401, "the proxy token must not stop a tree")
        self.assertEqual(self.enf.epoch("T")["epoch"], 0)

    def test_km2_stop_is_scoped_to_this_tree(self):
        for node in ("OTHER", "", "../T"):
            status, body = dispatch_post(self.enf, "/stop", {"node": node, "expect_epoch": 0}, "LT")
            self.assertFalse(body.get("stopped"))
        self.assertFalse([r for r in self.enf.engine.records() if r["kind"] == "stop"])

    def test_km3_replayed_stop_is_a_no_op(self):
        stop = {"node": "T", "expect_epoch": 0}
        self.assertTrue(dispatch_post(self.enf, "/stop", stop, "LT")[1]["stopped"])
        self.assertTrue(self.enf.register_epoch("T", 1, "LT", "L")["registered"])
        status, body = dispatch_post(self.enf, "/stop", stop, "LT")
        self.assertFalse(body["stopped"]); self.assertTrue(body["replay"])
        self.assertEqual(self.enf.epoch("T")["epoch"], 1)
        self.assertEqual(dispatch_post(self.enf, "/stop", {"node": "T"}, "LT")[0], 400)

    def test_km4_malformed_paths_cannot_escape_the_stop(self):
        self.enf.stop("T")
        for c in (call(nodes=[], epochs=[]), call(nodes=["child"]), call(root="X", nodes=["X"]),
                  call(nodes=["T", "child"], epochs=[0])):
            self.assertIn(self.enf.decide(c)["outcome"], ("STALE", "DENY"))

    def test_km4_lease_is_the_launchers(self):
        self.assertTrue(self.enf.register_epoch("T", 0, "LT", "L", time.time() - 1)["registered"])
        decision = self.enf.decide(call(lease=time.time() + 86400))
        self.assertEqual(decision["outcome"], "STALE")
        self.assertEqual(decision["message"]["reason"], "lease.expired")

    def test_g10_renew_extends_and_stop_ends_renewal(self):
        self.enf.register_epoch("T", 0, "LT", "L", time.time() - 1)
        self.assertEqual(dispatch_post(self.enf, "/renew", {"node": "T", "lease_expires": time.time() + 60})[0], 401)
        self.assertTrue(dispatch_post(self.enf, "/renew", {"node": "T", "lease_expires": time.time() + 60}, "LT")[1]["renewed"])
        self.assertEqual(self.enf.decide(call())["outcome"], "ALLOW")
        self.enf.stop("T")
        self.assertFalse(self.enf.renew("T", time.time() + 600)["renewed"])

    def test_km5_control_routes_need_the_launcher_token(self):
        for path, body in (("/decide", call()), ("/settle", {"call": call(), "effects": []}),
                           ("/outbox/relay", {"now": 1e12}), ("/outbox/cancel", {"effect_id": "x", "owner": "owner"}),
                           ("/outbox/queue", {"call": call(), "payload": {}}), ("/renew", {"node": "T", "lease_expires": 1})):
            self.assertEqual(dispatch_post(self.enf, path, body)[0], 401, path)
            self.assertEqual(dispatch_post(self.enf, path, body, "PT")[0], 401, path)
        for path in ("/egress", "/settle-egress"):
            self.assertEqual(dispatch_post(self.enf, path, {})[0], 401, path)
            self.assertNotEqual(dispatch_post(self.enf, path, {"host": ""}, "PT")[0], 401, path)
        self.assertTrue(self.enf.authorized("/hook", "POST", None))
        self.assertTrue(self.enf.authorized("/epoch", "GET", None))
        self.assertFalse(self.enf.authorized("/records", "GET", None))

    def test_km6_stop_during_snapshot_refuses_the_call_and_is_not_held_back(self):
        started, release = threading.Event(), threading.Event()

        def slow_snapshot(workdir, dest):
            started.set(); release.wait(5)
            return {"path": str(dest), "method": "copy"}
        ident = {"tree_root": "T", "epoch": 0, "lease_expires": time.time() + 60, "launcher": "L",
                 "policy_owner": "owner", "workdir": str(self.work)}
        result = {}
        with mock.patch("toolkit.sandbox.snapshot.take_snapshot", side_effect=slow_snapshot):
            t = threading.Thread(target=lambda: result.update(
                self.enf.hook({"tool_name": "Bash", "tool_input": {"command": "rm x"}}, ident)))
            t.start(); started.wait(5)
            t0 = time.monotonic(); self.enf.stop("T"); waited = time.monotonic() - t0
            release.set(); t.join(5)
        self.assertLess(waited, 0.5)
        self.assertFalse(result["allow"])
        self.assertTrue(any(r["kind"] == "hook_refused" for r in self.enf.engine.records()))

    def test_km7_container_stop_kills_even_when_the_enforcer_is_unreachable(self):
        calls = []
        # stop-strong (24 Nov): stop() fences through _post_stop_durable (retried); the kill still runs if it raises.
        with mock.patch.object(container, "_post_stop_durable", side_effect=OSError("refused")), \
                mock.patch.object(container, "_docker", side_effect=lambda *a, **k: calls.append(a)):
            with self.assertRaises(OSError):
                container.stop(Path(self.tmp.name), {"agent": "agent-x", "enforcer": {"port": 1},
                                                     "env": {"DOGFOOD_TREE_ROOT": "T"}})
        self.assertIn(("kill", "agent-x"), calls)

    def test_render_proxy_run_passes_the_proxy_token(self):
        cmd = container.render_proxy_run(name="p", network="n", enforcer_upstream="http://e", proxy_token="PT")
        self.assertIn("DOGFOOD_PROXY_TOKEN=PT", cmd)


if __name__ == "__main__":
    unittest.main()
