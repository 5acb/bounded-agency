import unittest
import socket
from unittest import mock

from toolkit.proxy.egress import EgressProxy, make_server
from toolkit.dogfood.images.proxy.addon import DogfoodAddon


class EgressTests(unittest.TestCase):
    def test_denies_plain_http_by_default_and_logs_destination(self):
        policy = EgressProxy("broker.local", 8765)
        self.assertFalse(policy.authorize("GET", "example.invalid", 80))
        self.assertEqual(policy.attempts[-1]["host"], "example.invalid")
        self.assertFalse(policy.attempts[-1]["allowed"])
        self.assertIs(policy.attempts[-1]["model_host"], False)

    def test_denies_connect_by_default(self):
        policy = EgressProxy("broker.local", 8765)
        self.assertFalse(policy.authorize("CONNECT", "example.invalid", 443))
        self.assertEqual(policy.attempts[-1]["method"], "CONNECT")
        self.assertFalse(policy.attempts[-1]["allowed"])

    def test_exact_authority_only(self):
        policy = EgressProxy("broker.local", 8765)
        self.assertTrue(policy.authorize("GET", "BROKER.LOCAL", 8765))
        self.assertFalse(policy.authorize("GET", "broker.local.evil", 8765))
        self.assertFalse(policy.authorize("CONNECT", "broker.local", 443))


    def test_allowlist_connect_tunnels_to_allowed_destination(self):
        # Regression (24 Nov 2026): in allowlist mode do_CONNECT read k13.get(...) with k13 None, so every
        # allowed CONNECT (the harness's model API) died with AttributeError and the client saw no response.
        import threading
        echo = socket.socket()
        echo.bind(("127.0.0.1", 0))
        echo.listen(1)
        port = echo.getsockname()[1]

        def serve():
            c, _ = echo.accept()
            c.sendall(c.recv(64))
            c.close()
        threading.Thread(target=serve, daemon=True).start()
        server = make_server(EgressProxy("127.0.0.1", port), "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            c = socket.create_connection(server.server_address, timeout=5)
            c.sendall(f"CONNECT 127.0.0.1:{port} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n\r\n".encode())
            head = b""
            while b"\r\n\r\n" not in head:
                chunk = c.recv(256)
                if not chunk:
                    break
                head += chunk
            self.assertIn(b" 200 ", head.split(b"\r\n")[0] + b" ")
            c.sendall(b"ping")
            self.assertEqual(c.recv(64), b"ping")
            c.close()
        finally:
            server.shutdown()
            echo.close()

    def test_k13_mode_checks_public_destination_with_enforcer_and_logs_prediction(self):
        policy = EgressProxy("broker.local", 8765, mode="k13", enforcer_url="http://enforcer",
                             model_hosts=["open.example"])
        seen = []
        answers = iter([{"allow": True, "resolve": True},
                        {"allow": True, "call": {"call_id": "call-1"}, "predicted": False, "unpredicted": True}])
        with mock.patch.object(policy, "_enforcer", side_effect=lambda path, payload: (seen.append(dict(payload)), next(answers))[1]) as decide, \
             mock.patch("toolkit.proxy.egress.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 443))]):
            answer = policy.authorize_k13("GET", "open.example", 443, "/", 12)
        self.assertTrue(answer["allow"])
        self.assertEqual(answer["resolved_ips"], ["93.184.216.34"])
        self.assertEqual(seen[0]["preflight"], True)
        self.assertEqual(seen[1]["resolved_ips"], ["93.184.216.34"])
        self.assertEqual(policy.attempts[-1]["model_host"], True)
        self.assertEqual(policy.attempts[-1]["unpredicted"], False)
        self.assertEqual(policy.attempts[-1]["call_id"], "call-1")

    def test_stop_tree_closes_both_sockets_and_records_request_metadata(self):
        proxy = EgressProxy("broker.local", 8765)
        client, client_peer = socket.socketpair()
        upstream, upstream_peer = socket.socketpair()
        try:
            row = proxy.register(client, upstream, "POST", "api.example", "/write?x=1", 17, "tree-a")
            proxy.response_started(row)
            closed = proxy.stop_tree("tree-a")
            self.assertEqual(len(closed), 1)
            self.assertEqual({k: closed[0][k] for k in ("method", "host", "path", "bytes_sent", "response_started")},
                             {"method": "POST", "host": "api.example", "path": "/write?x=1",
                              "bytes_sent": 17, "response_started": True})
            self.assertGreaterEqual(closed[0]["stop_to_close_ms"], 0)
            self.assertEqual(proxy.stop_tree("other"), [])
            self.assertEqual(proxy.aborts, closed)
            self.assertIs(closed[0]["model_host"], False)
        finally:
            for sock in (client, client_peer, upstream, upstream_peer):
                sock.close()

    def test_mitm_addon_stop_kills_only_matching_tree_and_records_metadata(self):
        class Flow:
            def __init__(self): self.killed = False
            def kill(self): self.killed = True
        addon = DogfoodAddon("http://enforcer.test")
        a, b = Flow(), Flow()
        addon._active = {
            id(a): {"flow": a, "tree": "tree-a", "method": "PATCH", "host": "api.example",
                    "path": "/x", "bytes_sent": 4, "response_started": False},
            id(b): {"flow": b, "tree": "tree-b", "method": "GET", "host": "api.example",
                    "path": "/y", "bytes_sent": 0, "response_started": True},
        }
        closed = addon.stop_tree("tree-a")
        self.assertTrue(a.killed)
        self.assertFalse(b.killed)
        self.assertEqual(closed[0]["method"], "PATCH")
        self.assertIn("stop_to_close_ms", closed[0])


if __name__ == "__main__":
    unittest.main()


_REAL_GETADDRINFO = socket.getaddrinfo


def _fake_resolver(port):
    """Resolve the test's .invalid names to the local echo server; everything else as usual."""
    def resolve(host, *args, **kwargs):
        if str(host).endswith(".invalid"):
            return [(2, 1, 6, "", ("127.0.0.1", port))]
        return _REAL_GETADDRINFO(host, *args, **kwargs)
    return resolve


class SecFixNetTests(unittest.TestCase):
    """sec-fixes-net (24 Nov 2026): DNS before decision, header/query metering, raw TCP CONNECT, upgrades,
    settlement failures in the standard-library proxy."""

    def k13(self):
        return EgressProxy("broker.local", 8765, mode="k13", enforcer_url="http://enforcer")

    def test_refused_name_is_never_resolved(self):
        # Before: authorize_k13 called getaddrinfo before the enforcer's preflight, so a name carrying encoded
        # data reached the resolver even when the enforcer refused it.
        proxy = self.k13()
        with mock.patch.object(proxy, "_enforcer", return_value={"allow": False, "reason": "egress.unannounced"}), \
             mock.patch("toolkit.proxy.egress.socket.getaddrinfo") as resolve:
            self.assertFalse(proxy.authorize_k13("GET", "c2VjcmV0.attacker.example.invalid", 443, "/", 10)["allow"])
        resolve.assert_not_called()

    def _serve(self, proxy, upstream_reply=b"pong"):
        import threading
        echo = socket.socket(); echo.bind(("127.0.0.1", 0)); echo.listen(4)
        got = []

        def serve():
            while True:
                try:
                    c, _ = echo.accept()
                except OSError:
                    return
                c.settimeout(2)
                try:
                    data = c.recv(65536)
                    got.append(data)
                    if data.startswith(b"GET"):
                        c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
                    else:
                        c.sendall(upstream_reply)
                except OSError:
                    pass
                c.close()
        threading.Thread(target=serve, daemon=True).start()
        server = make_server(proxy, "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return echo, server, got

    def _connect(self, server, port, first):
        c = socket.create_connection(server.server_address, timeout=5)
        c.sendall(f"CONNECT tls.example.invalid:{port} HTTP/1.1\r\nHost: tls.example.invalid:{port}\r\n\r\n".encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = c.recv(256)
            if not chunk:
                break
            head += chunk
        c.sendall(first)
        try:
            reply = c.recv(64)
        except OSError:
            reply = b""
        c.close()
        return head, reply

    def test_k13_connect_refuses_raw_tcp_and_passes_tls(self):
        proxy = self.k13()
        echo, server, got = self._serve(proxy)
        port = echo.getsockname()[1]
        decisions = lambda path, payload: ({"allow": True, "resolve": True} if payload.get("preflight")
                                           else {"allow": True, "call": {"call_id": "c"}})
        try:
            with mock.patch.object(proxy, "_enforcer", side_effect=decisions), \
                 mock.patch("toolkit.proxy.egress.socket.getaddrinfo", side_effect=_fake_resolver(port)):
                head, reply = self._connect(server, port, b"SSH-2.0-OpenSSH_9.6\r\n")
                self.assertIn(b" 200 ", head)
                self.assertEqual(reply, b"")  # closed: nothing relayed
                self.assertIn("connect_not_tls", [a.get("kind") for a in proxy.attempts])
                head, reply = self._connect(server, port, b"\x16\x03\x01\x00\x05hello")
                self.assertEqual(reply, b"pong")
        finally:
            server.shutdown(); echo.close()
        self.assertNotIn(b"SSH", b"".join(got))  # the SSH banner never reached upstream
        self.assertIn(b"\x16\x03\x01\x00\x05hello", got)

    def test_forward_charges_query_string_and_headers_and_refuses_upgrade(self):
        proxy = self.k13()
        echo, server, got = self._serve(proxy)
        port = echo.getsockname()[1]
        seen = []

        def decisions(path, payload):
            seen.append((path, dict(payload)))
            if path == "/settle-egress":
                raise OSError("enforcer down")
            return {"allow": True, "resolve": True} if payload.get("preflight") else {"allow": True, "call": {"call_id": "f"}}
        try:
            with mock.patch.object(proxy, "_enforcer", side_effect=decisions), \
                 mock.patch("toolkit.proxy.egress.socket.getaddrinfo", side_effect=_fake_resolver(port)):
                c = socket.create_connection(server.server_address, timeout=5)
                c.sendall(f"GET http://up.example.invalid:{port}/?q={'A' * 10240} HTTP/1.1\r\nHost: x\r\nX-Big: {'B' * 4096}\r\n\r\n".encode())
                c.settimeout(5)
                reply = c.recv(65536)
                c.close()
                self.assertIn(b"200", reply.split(b"\r\n")[0])
                c = socket.create_connection(server.server_address, timeout=5)
                c.sendall(f"GET http://up.example.invalid:{port}/ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n".encode())
                self.assertIn(b" 403 ", c.recv(256))
                c.close()
        finally:
            server.shutdown(); echo.close()
        decided = [p for path, p in seen if path == "/egress"]
        self.assertGreaterEqual(decided[0]["bytes_out"], 10240 + 4096)
        # The settlement failed: a row says so (before: `except Exception: pass`).
        failures = [a for a in proxy.attempts if a.get("kind") == "settle_failure"]
        self.assertEqual(failures[0]["call_id"], "f")
        self.assertTrue(any(a.get("kind") == "upgrade_refused" for a in proxy.attempts))
