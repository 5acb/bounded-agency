"""Egress proxy decision vs the upstream's reading of the request (parser-differential sweep, 27 Nov 2026).

The proxy decides on the request-target's authority (`GET http://allowed/...`). At d8495d8 it forwarded the client's
Host header unchanged, and duplicate spellings (`Host`, `host`) both went upstream, so a shared front that routes on
Host served a site the decision never named.
"""
from __future__ import annotations

import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from toolkit.proxy.egress import EgressProxy, make_server


class Upstream(BaseHTTPRequestHandler):
    seen: list = []

    def do_GET(self):
        Upstream.seen.append([v for k, v in self.headers.items() if k.lower() == "host"])
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *_):
        pass


class HostHeaderIsTheDecidedAuthority(unittest.TestCase):
    def setUp(self):
        Upstream.seen = []
        self.up = HTTPServer(("127.0.0.1", 0), Upstream)
        threading.Thread(target=self.up.serve_forever, daemon=True).start()
        self.port = self.up.server_address[1]
        self.proxy = make_server(EgressProxy("broker.local", 1, allow=[f"127.0.0.1:{self.port}"]), "127.0.0.1", 0)
        threading.Thread(target=self.proxy.serve_forever, daemon=True).start()

    def tearDown(self):
        self.proxy.shutdown(); self.proxy.server_close()
        self.up.shutdown(); self.up.server_close()

    def send(self, head: str) -> bytes:
        with socket.create_connection(self.proxy.server_address, timeout=10) as s:
            s.sendall(head.encode())
            out = b""
            while chunk := s.recv(65536):
                out += chunk
                if b"\r\n\r\n" in out and out.endswith(b"ok"):
                    break
            return out

    def test_client_host_header_does_not_reach_upstream(self):
        target = f"http://127.0.0.1:{self.port}/"
        for headers in ("Host: evil.example\r\n", "Host: 127.0.0.1\r\nhost: evil.example\r\n",
                        "HOST: evil.example\r\n", ""):
            out = self.send(f"GET {target} HTTP/1.1\r\n{headers}Connection: close\r\n\r\n")
            self.assertIn(b" 200 ", out.split(b"\r\n", 1)[0], headers)
            self.assertEqual(Upstream.seen[-1], [f"127.0.0.1:{self.port}"], headers)

    def test_denied_authority_is_still_denied_whatever_the_host_header(self):
        out = self.send(f"GET http://evil.example:{self.port}/ HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\n"
                        "Connection: close\r\n\r\n")
        self.assertIn(b" 403 ", out.split(b"\r\n", 1)[0])


if __name__ == "__main__":
    unittest.main()
