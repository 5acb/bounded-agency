"""WP1 fixes found by the yardang netem grid (findings/2026-11-19-wp1-stop)."""
import json
import socket
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from toolkit.bedc.remote import remote_executor as rx
from toolkit.dogfood.enforcer import Enforcer

TOKEN = "t" * 32


def policy():
    return {"policy_id": "test", "policy_owner": "owner", "currency": "USD", "classes": {},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


class _Receiver(ThreadingHTTPServer):
    daemon_threads = True


def receiver():
    got = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", "0")))
            got.append(time.monotonic())
            self.send_response(202)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *_):
            pass

    server = _Receiver(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, got


class StopPushTests(unittest.TestCase):
    def test_partitioned_executor_neither_holds_the_lock_nor_delays_healthy_pushes(self):
        dead = socket.socket()  # accepts the TCP handshake (backlog) and never answers: a black hole
        dead.bind(("127.0.0.1", 0))
        dead.listen(8)
        healthy, got = receiver()
        with tempfile.TemporaryDirectory() as d:
            enf = Enforcer(policy(), str(Path(d) / "records.jsonl"), d, "root",
                           remote_token=TOKEN, remote_lease_seconds=1.5)
            for ex, port in (("dead-1", dead.getsockname()[1]), ("dead-2", dead.getsockname()[1]),
                             ("healthy", healthy.server_address[1])):
                self.assertTrue(enf.register_remote({"token": TOKEN, "executor_id": ex, "root": "tree",
                                                     "endpoint": f"http://127.0.0.1:{port}/ssf/push"})["registered"])
            result = {}
            stopper = threading.Thread(target=lambda: result.update(enf.stop("tree")))
            t0 = time.monotonic()
            stopper.start()
            time.sleep(0.1)
            probe0 = time.monotonic()
            stats = enf.remote_stats({"token": TOKEN, "root": "other"})  # takes the enforcer lock
            probe_s = time.monotonic() - probe0
            stopper.join(timeout=10)
        healthy.shutdown()
        dead.close()
        self.assertEqual(stats["root"], "other")
        self.assertLess(probe_s, 0.2, "the stop held the enforcer lock while pushing")
        self.assertTrue(got, "healthy executor never got the push")
        self.assertLess(got[0] - t0, 0.5, "healthy push waited behind the partitioned executors")
        outcomes = {p["executor"]: p["outcome"] for p in result["pushes"]}
        self.assertEqual(outcomes["healthy"], "PUSH_ACCEPTED")
        self.assertEqual([p["executor"] for p in result["pushes"]], ["dead-1", "dead-2", "healthy"])
        self.assertEqual(enf.remote_effect({"token": TOKEN, "executor_id": "healthy", "root": "tree",
                                            "epoch": 0})["outcome"], "STALE")


class LeaseWatchdogTests(unittest.TestCase):
    def test_hound_runs_at_lease_expiry_while_a_call_is_blocked(self):
        cut = threading.Event()

        def http_post(url, body, token):
            if cut.is_set():
                time.sleep(3)  # a partitioned link: the request neither succeeds nor fails quickly
                raise TimeoutError("partition")
            if url.endswith("/remote/register"):
                return 200, json.dumps({"registered": True}).encode()
            if url.endswith("/remote/lease"):
                return 200, json.dumps({"granted": True, "epoch": 0, "ttl": 0.3}).encode()
            return 200, json.dumps({"accepted": False}).encode()

        agent = rx.RemoteExecutor("http://enforcer", TOKEN, "ex", "tree", 0, lease_seconds=0.3,
                                  http_post=http_post)
        agent.start_trial({"root": "tree", "epoch": 0, "lease_seconds": 0.3, "push_url": "http://x/ssf/push",
                           "interval_seconds": 0.02, "effect_seconds": 0.05})
        cut.set()
        deadline = time.monotonic() + 5
        while agent.stopped_mono is None and time.monotonic() < deadline:
            time.sleep(0.01)
        agent.stream_end.set()
        self.assertEqual(agent.stop_cause, "lease-expiry")
        self.assertLess(agent.stopped_mono - agent.last_renew_mono, 0.3 + 0.15)


class StartupTests(unittest.TestCase):
    def test_executor_server_does_not_reverse_resolve_its_bind_address(self):
        with mock.patch("socket.getfqdn", side_effect=AssertionError("reverse DNS at start")):
            server = rx.make_server(object(), "127.0.0.1", 0)
        server.server_close()


if __name__ == "__main__":
    unittest.main()
