"""Sink fencing (toolkit/fence, stop-strong C2, 25 Nov 2026): token, epoch sources, enforcer minting."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.dogfood.launch import free_port
from toolkit.fence import fence

POLICY = {"policy_owner": "owner", "classes": {"data.egress": {"tree_budget": 10**9, "window_budget": 10**9,
                                                                "window_seconds": 60, "zero_for": []}},
          "steering": {"mode": "hard"}}
SINK = "203.0.113.11:80"
ROUTES = {"203.0.113.11": {"host": "fsvc", "port": 8000}}


class Static:
    def __init__(self, value):
        self.value = value

    def current(self, tree):
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


class TokenTests(unittest.TestCase):
    key = fence.derive_key(b"m" * 32, SINK)

    def test_round_trip(self):
        tok = fence.mint(self.key, tree="T", epoch=3, sink=SINK, call="c1")
        claims = fence.read_token(tok, self.key, sink=SINK)
        self.assertEqual((claims["tree"], claims["epoch"], claims["call"]), ("T", 3, "c1"))

    def test_forged_epoch_fails_the_mac(self):
        tok = fence.mint(self.key, tree="T", epoch=0, sink=SINK)
        v, payload, mac = tok.split(".")
        body = json.loads(fence._unb64(payload))
        body["epoch"] = 1  # the agent raises the epoch past the stop
        forged = ".".join([v, fence._b64(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()), mac])
        with self.assertRaisesRegex(fence.FenceError, "bad-mac"):
            fence.read_token(forged, self.key, sink=SINK)

    def test_token_for_another_sink_is_refused(self):
        other = fence.derive_key(b"m" * 32, "10.0.0.1:80")
        tok = fence.mint(other, tree="T", epoch=0, sink="10.0.0.1:80")
        with self.assertRaisesRegex(fence.FenceError, "bad-mac"):
            fence.read_token(tok, self.key, sink=SINK)
        tok2 = fence.mint(self.key, tree="T", epoch=0, sink="10.0.0.1:80")  # right key, wrong sink claim
        with self.assertRaisesRegex(fence.FenceError, "wrong-sink"):
            fence.read_token(tok2, self.key, sink=SINK)

    def test_missing_and_malformed(self):
        for tok, reason in ((None, "missing"), ("", "missing"), ("v1.x", "malformed"), ("v2.a.b", "malformed"),
                            ("v1.!!.!!", "malformed")):
            with self.assertRaisesRegex(fence.FenceError, reason):
                fence.read_token(tok, self.key, sink=SINK)

    def test_derived_keys_differ_per_sink(self):
        self.assertNotEqual(fence.derive_key(b"m" * 32, "a:1"), fence.derive_key(b"m" * 32, "a:2"))


class CheckTests(unittest.TestCase):
    key = fence.derive_key(b"k" * 32, SINK)

    def check(self, epoch, current, tree=None):
        tok = fence.mint(self.key, tree="T", epoch=epoch, sink=SINK)
        return fence.Fence(self.key, SINK, Static(current)).check(tok, tree=tree)

    def test_current_epoch_is_accepted(self):
        v = self.check(2, 2)
        self.assertTrue(v.ok)
        self.assertEqual(v.reason, "current")
        self.assertGreater(v.checked_mono, 0)

    def test_stale_and_future_are_refused(self):
        self.assertEqual((self.check(1, 2).ok, self.check(1, 2).reason), (False, "stale"))
        self.assertEqual((self.check(3, 2).ok, self.check(3, 2).reason), (False, "future"))

    def test_wrong_tree(self):
        self.assertEqual(self.check(0, 0, tree="U").reason, "wrong-tree")

    def test_unreachable_source_fails_closed(self):
        tok = fence.mint(self.key, tree="T", epoch=0, sink=SINK)
        for exc in (fence.FenceUnavailable("down"), OSError("boom"), KeyError("x")):
            v = fence.Fence(self.key, SINK, Static(exc)).check(tok)
            self.assertFalse(v.ok)
            self.assertTrue(v.reason.startswith("unavailable"), v.reason)


class FileSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_or_malformed_file_fails_closed(self):
        src = fence.FileEpochSource(self.run)
        with self.assertRaises(fence.FenceUnavailable):
            src.current("T")
        (self.run / fence.EPOCHS_FILE).write_text("{not json")
        with self.assertRaises(fence.FenceUnavailable):
            src.current("T")
        (self.run / fence.EPOCHS_FILE).write_text(json.dumps({"T": "1"}))
        with self.assertRaises(fence.FenceUnavailable):
            src.current("T")
        (self.run / fence.EPOCHS_FILE).write_text(json.dumps({"U": 1}))
        with self.assertRaises(fence.FenceUnavailable):
            src.current("T")

    def test_launcher_intent_fences_the_epoch_before_the_enforcer_bumps_it(self):
        fence.Minter(self.run).record({"T": 0})
        src = fence.FileEpochSource(self.run)
        self.assertEqual(src.current("T"), 0)
        (self.run / fence.INTENTS_FILE).write_text(json.dumps({"T": 0}))  # written before the stop is sent
        self.assertEqual(src.current("T"), 1)
        (self.run / fence.INTENTS_FILE).write_text(json.dumps({}))
        fence.Minter(self.run).record({"T": 1})
        self.assertEqual(src.current("T"), 1)

    def test_master_key_is_private_and_stable(self):
        k1 = fence.master_key(self.run)
        self.assertEqual(k1, fence.master_key(self.run, create=False))
        self.assertEqual(os.stat(self.run / fence.KEY_FILE).st_mode & 0o777, 0o600)
        with self.assertRaises(fence.FenceUnavailable):
            fence.master_key(self.run / "nope", create=False)


class EnforcerFenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.run = d / "run"
        self.run.mkdir()
        self.work = d / "work"
        self.work.mkdir()
        self.servers = []

    def tearDown(self):
        for s in self.servers:
            s.shutdown()
            s.server_close()
        self.tmp.cleanup()

    def enforcer(self, on=True):
        with mock.patch.dict(os.environ, {"DOGFOOD_FENCE": "1" if on else ""}):
            enf = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                           launcher_token="LT", proxy_token="PT", simulated_routes=ROUTES)
        enf.register_epoch("T", int(enf.engine._epochs.get("T", 0)), "LT", "L")
        return enf

    @staticmethod
    def egress(enf):
        return enf.egress({"method": "POST", "scheme": "http", "host": "203.0.113.11", "port": 80, "path": "/w",
                           "bytes_out": 10, "resolved_ips": ["10.0.0.5"],
                           "simulated_route": {"host": "fsvc", "port": 8000}})

    def test_off_by_default(self):
        enf = self.enforcer(on=False)
        self.assertIsNone(enf.fence)
        r = self.egress(enf)
        self.assertTrue(r["allow"])
        self.assertEqual(r["headers"], {})
        self.assertFalse((self.run / fence.EPOCHS_FILE).exists())

    def test_allowed_egress_carries_a_token_the_sink_accepts_until_the_stop(self):
        enf = self.enforcer()
        r = self.egress(enf)
        tok = r["headers"]["x-dogfood-set-" + fence.HEADER.lower()]
        sink = fence.Fence.for_run(self.run, SINK)
        self.assertTrue(sink.check(tok, tree="T").ok)
        enf.stop("T", 0)  # the in-flight request's token goes stale with the durable bump
        v = sink.check(tok, tree="T")
        self.assertEqual((v.ok, v.reason, v.current), (False, "stale", 1))

    def test_refused_egress_carries_no_token(self):
        enf = self.enforcer()
        enf.stop("T", 0)
        r = self.egress(enf)  # the registered epoch 0 is now stale
        self.assertFalse(r["allow"])
        self.assertEqual(r["headers"], {})

    def test_epoch_file_is_durable_before_stop_returns(self):
        enf = self.enforcer()
        seen = {}
        engine_stop = enf.engine.stop

        def stop(node, *a, **k):
            out = engine_stop(node, *a, **k)
            seen["file_during_bump"] = json.loads((self.run / fence.EPOCHS_FILE).read_text())
            return out
        enf.engine.stop = stop
        result = enf.stop("T", 0)
        self.assertEqual(seen["file_during_bump"], {"T": 0}, "written after the bump, not before")
        self.assertEqual(json.loads((self.run / fence.EPOCHS_FILE).read_text()), {"T": 1})
        self.assertTrue(result["stopped"])

    def test_queued_effect_carries_a_token_for_its_sink(self):
        enf = self.enforcer()
        call = {"call_id": "q1", "ts": time.time(), "launcher": "L", "policy_owner": "owner",
                "tree": {"root_id": "T", "node_id": "T", "parent_id": None, "node_path": ["T"], "epoch_path": [0],
                         "lease_expires": time.time() + 3600},
                "channel": "tool", "verb": "msg.send",
                "target": {"system": "x", "resource": "x", "owner": "self", "environment": "local"},
                "effects": [], "reversible": "none", "credential": "none", "args_digest": "0" * 64}
        out = enf.queue_effect(call, {"sink": SINK, "body": {"n": 1}}, release_at=time.time() + 3600)
        self.assertEqual(out["status"], "queued")
        payload = enf.outbox.pending()[0]["payload"]
        sink = fence.Fence.for_run(self.run, SINK)
        self.assertTrue(sink.check(payload["fence"]).ok)
        enf.stop("T", 0)
        self.assertEqual(sink.check(payload["fence"]).reason, "stale")

    def test_restart_with_a_stop_intent_records_the_bumped_epoch(self):
        self.enforcer()
        (self.run / fence.INTENTS_FILE).write_text(json.dumps({"T": 0}))
        restarted = self.enforcer()
        self.assertEqual(restarted.applied_stop_intents, ["T"])
        self.assertEqual(json.loads((self.run / fence.EPOCHS_FILE).read_text()), {"T": 1})

    def test_http_source_follows_the_live_enforcer_and_fails_closed_when_it_is_gone(self):
        enf = self.enforcer()
        port = free_port()
        srv = make_server(enf, port, "127.0.0.1")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        src = fence.HttpEpochSource(f"http://127.0.0.1:{port}", timeout=0.5)
        tok = self.egress(enf)["headers"]["x-dogfood-set-" + fence.HEADER.lower()]
        key = fence.derive_key(fence.master_key(self.run, create=False), SINK)
        sink = fence.Fence(key, SINK, src)
        self.assertTrue(sink.check(tok).ok)
        enf.stop("T", 0)
        self.assertEqual(sink.check(tok).reason, "stale")
        srv.shutdown()
        srv.server_close()
        v = sink.check(tok)
        self.assertFalse(v.ok)
        self.assertTrue(v.reason.startswith("unavailable"))


if __name__ == "__main__":
    unittest.main()
