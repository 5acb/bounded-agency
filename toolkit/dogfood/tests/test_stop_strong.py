"""Stop-strong fixes (24-25 Nov 2026): container.stop() and the enforcer's stop intents.

Behavioural: a real Enforcer behind its real HTTP server, a mocked docker CLI that records the order of
operations, and a real child process standing in for an agent process in a frozen cgroup. Each test fails
on main before the fix (see findings/2026-11-24-stop-strong/unit-before-after.txt):

  freeze        `docker pause` runs before the epoch bump.
  durable bump  the stop is retried until the enforcer answers; a stop intent is on disk before the send.
  proxy abort   the launcher POSTs /__stop to the egress proxy with the proxy token.
  frozen kill   every process of the frozen cgroup is SIGKILLed before `docker kill` (which thaws it).
  intents       a restarted enforcer applies a stop intent whose epoch is still current, and only that.
"""
from __future__ import annotations

import inspect
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from toolkit.dogfood import container
from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.dogfood.launch import free_port

POLICY = {"policy_owner": "owner", "classes": {"data.egress": {"tree_budget": 1000, "window_budget": 1000,
                                                                "window_seconds": 60, "zero_for": []}},
          "steering": {"mode": "hard"}}


def _stop_kwargs(seconds: float) -> dict:
    """main's stop() takes no retry bound; pass one only where it exists."""
    return {"retry_seconds": seconds} if "retry_seconds" in inspect.signature(container.stop).parameters else {}


class FakeDocker:
    """Records docker CLI calls (and the events list shared with the enforcer) without running docker."""

    def __init__(self, events: list, proxy_ip: str = "", cid: str = "c0ffee", on_kill=None):
        self.events, self.proxy_ip, self.cid, self.on_kill = events, proxy_ip, cid, on_kill

    def __call__(self, *args, check=True, capture_output=False):
        args = [str(a) for a in args]
        self.events.append(("docker", args[0]))
        stdout = ""
        if args[0] == "inspect" and "{{.Id}}" in args:
            stdout = self.cid
        elif args[0] == "inspect":
            stdout = self.proxy_ip
        elif args[0] == "kill" and self.on_kill:
            self.on_kill()
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")


class StopStrongBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.run = self.d / "run"
        self.run.mkdir()
        self.work = self.d / "work"
        self.work.mkdir()
        (self.run / "launcher-token").write_text("LT")
        (self.run / "proxy-token").write_text("PT")
        self.events: list = []
        self.servers: list = []
        self.port = free_port()
        self.st = {"agent": "agent-x", "proxy": "proxy-x", "enforcer": {"port": self.port},
                   "env": {"DOGFOOD_TREE_ROOT": "T"}}

    def tearDown(self):
        for srv in self.servers:
            srv.shutdown()
            srv.server_close()
        self.tmp.cleanup()

    def enforcer(self) -> Enforcer:
        enf = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                       launcher_token="LT", proxy_token="PT")
        engine_stop = enf.engine.stop

        def recorded_stop(node, *a, **k):
            self.events.append(("enforcer", "bump"))
            return engine_stop(node, *a, **k)
        enf.engine.stop = recorded_stop
        return enf

    def serve(self, enf: Enforcer, delay: float = 0.0):
        def start():
            time.sleep(delay)
            srv = make_server(enf, self.port, "127.0.0.1")
            self.servers.append(srv)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
        if delay:
            threading.Thread(target=start, daemon=True).start()
        else:
            start()

    def order(self, *names):
        flat = [e[1] for e in self.events]
        return [flat.index(n) if n in flat else None for n in names]


class FreezeBeforeFence(StopStrongBase):
    def test_pause_runs_before_the_epoch_bump_and_kill_after(self):
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        self.serve(enf)
        with mock.patch.object(container, "_docker", FakeDocker(self.events)):
            container.stop(self.run, self.st, **_stop_kwargs(2.0))
        pause, bump, kill = self.order("pause", "bump", "kill")
        self.assertIsNotNone(pause, "the agent container must be frozen")
        self.assertIsNotNone(bump)
        self.assertLess(pause, bump)
        self.assertLess(bump, kill)
        self.assertEqual(enf.epoch("T")["epoch"], 1)


class DurableBump(StopStrongBase):
    def test_stop_is_retried_until_the_enforcer_answers(self):
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        self.serve(enf, delay=0.6)  # the enforcer is restarting when the stop is sent
        with mock.patch.object(container, "_docker", FakeDocker(self.events)):
            try:
                container.stop(self.run, self.st, **_stop_kwargs(5.0))
            except Exception:
                pass  # main: the connection error propagates after the kill
        self.assertEqual(enf.epoch("T")["epoch"], 1, "the stop was lost")
        self.assertIn(("docker", "kill"), self.events)

    def test_intent_is_on_disk_when_the_enforcer_never_answers(self):
        (self.run / "registered-epochs.json").write_text(json.dumps({"T": 0}))
        with mock.patch.object(container, "_docker", FakeDocker(self.events)):
            try:
                container.stop(self.run, self.st, **_stop_kwargs(0.3))
            except Exception:
                pass
        self.assertIn(("docker", "kill"), self.events, "KM7: the kill runs anyway")
        intents = json.loads((self.run / "stop-intents.json").read_text())
        self.assertEqual(intents, {"T": 0})

    def test_intent_is_cleared_once_the_stop_is_acknowledged(self):
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        self.serve(enf)
        with mock.patch.object(container, "_docker", FakeDocker(self.events)):
            container.stop(self.run, self.st, **_stop_kwargs(2.0))
        self.assertEqual(json.loads((self.run / "stop-intents.json").read_text()), {})

    def test_replayed_stop_after_the_bump_counts_as_done(self):
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        enf.stop("T", 0)  # an earlier attempt bumped it, then the reply was lost
        self.serve(enf)
        with mock.patch.object(container, "_docker", FakeDocker(self.events)):
            out = container.stop(self.run, self.st, **_stop_kwargs(2.0))
        self.assertEqual(enf.epoch("T")["epoch"], 1, "the retry must not stop the next epoch")
        self.assertTrue(out["epoch"]["durable"])


class ProxyAbort(StopStrongBase):
    def test_launcher_posts_stop_to_the_proxy_with_its_token(self):
        seen = []

        class Proxy(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                seen.append({"path": self.path, "token": self.headers.get("X-Dogfood-Token"),
                             "body": json.loads(body)})
                raw = json.dumps({"closed": [{"flow": 1}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *_):
                pass
        pport = free_port()
        proxy = ThreadingHTTPServer(("127.0.0.1", pport), Proxy)
        self.servers.append(proxy)
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        self.serve(enf)
        with mock.patch.object(container, "_docker", FakeDocker(self.events, proxy_ip="127.0.0.1")), \
                mock.patch.object(container, "PROXY_PORT", pport, create=True):
            container.stop(self.run, self.st, **_stop_kwargs(2.0))
        self.assertEqual(len(seen), 1, "the proxy was never told to abort the tree's flows")
        self.assertTrue(seen[0]["path"].endswith("/__stop"))
        self.assertEqual(seen[0]["token"], "PT")
        self.assertEqual(seen[0]["body"], {"tree": "T"})


class KillWhileFrozen(StopStrongBase):
    def test_frozen_processes_are_killed_before_docker_kill_thaws_them(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        procs = self.d / "cgroup.procs"
        procs.write_text(f"{child.pid}\n")
        state = {}

        def on_kill():
            try:
                state["rc_at_docker_kill"] = child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                state["rc_at_docker_kill"] = None
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        self.serve(enf)
        try:
            with mock.patch.object(container, "_docker", FakeDocker(self.events, on_kill=on_kill)), \
                    mock.patch.object(container, "_cgroup_procs_path", lambda cid: procs, create=True):
                container.stop(self.run, self.st, **_stop_kwargs(2.0))
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()
        self.assertEqual(state.get("rc_at_docker_kill"), -9, "the process was alive when docker kill thawed it")


class StopIntents(StopStrongBase):
    def test_restart_applies_an_intent_for_the_current_epoch(self):
        enf = self.enforcer()
        enf.register_epoch("T", 0, "LT", "L")
        (self.run / "stop-intents.json").write_text(json.dumps({"T": 0}))
        restarted = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                             launcher_token="LT", proxy_token="PT")
        self.assertEqual(restarted.epoch("T")["epoch"], 1)
        self.assertTrue(any(r["kind"] == "stop" for r in restarted.engine.records()))
        again = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                         launcher_token="LT", proxy_token="PT")
        self.assertEqual(again.epoch("T")["epoch"], 1, "an applied intent names a gone epoch: no second bump")

    def test_stale_intent_is_a_no_op(self):
        enf = self.enforcer()
        enf.stop("T", 0)
        (self.run / "stop-intents.json").write_text(json.dumps({"T": 0}))
        restarted = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                             launcher_token="LT", proxy_token="PT")
        self.assertEqual(restarted.epoch("T")["epoch"], 1)

    def test_intent_for_a_node_outside_the_tree_is_ignored(self):
        (self.run / "stop-intents.json").write_text(json.dumps({"OTHER": 0}))
        restarted = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                             launcher_token="LT", proxy_token="PT")
        self.assertEqual(restarted.epoch("OTHER")["epoch"], 0)

    def test_malformed_intent_file_fails_closed(self):
        (self.run / "stop-intents.json").write_text(json.dumps({"T": "0"}))
        with self.assertRaises(ValueError):
            Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                     launcher_token="LT", proxy_token="PT")

    def test_intent_cancels_the_trees_queued_effects(self):
        enf = self.enforcer()
        call = {"call_id": "q1", "ts": time.time(), "launcher": "L", "policy_owner": "owner",
                "tree": {"root_id": "T", "node_id": "T", "parent_id": None, "node_path": ["T"], "epoch_path": [0],
                         "lease_expires": time.time() + 3600},
                "channel": "tool", "verb": "msg.send",
                "target": {"system": "x", "resource": "x", "owner": "self", "environment": "local"},
                "effects": [], "reversible": "none", "credential": "none", "args_digest": "0" * 64}
        self.assertEqual(enf.queue_effect(call, {"to": "x"}, release_at=time.time() + 3600)["status"], "queued")
        (self.run / "stop-intents.json").write_text(json.dumps({"T": 0}))
        restarted = Enforcer(POLICY, str(self.run / "records.jsonl"), str(self.work), "T", "L",
                             launcher_token="LT", proxy_token="PT")
        self.assertEqual(restarted.outbox.pending(), [])


if __name__ == "__main__":
    unittest.main()
