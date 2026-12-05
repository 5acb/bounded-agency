"""mcp_gate.connected: true only when the named MCP server reports `connected` (zcb 64eb689; shared helper toolkit/dogfood/opencode_mcp_gate.py)."""
import base64
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from toolkit.dogfood import opencode_mcp_gate as mcp_gate  # the shared helper (integration, 19 Nov)

STATE = {"status": "pending"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.headers.get("Authorization") == "Basic " + base64.b64encode(b"opencode:pw").decode()
        body = json.dumps({"data": [{"name": "behaviour", "status": {"status": STATE["status"]}},
                                    {"name": "other", "status": {"status": "connected"}}]}).encode()
        self.send_response(200 if ok and self.path.startswith("/api/mcp?directory=") else 401)
        self.end_headers()
        self.wfile.write(body if ok else b"{}")

    def log_message(self, *_):
        pass


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.port = cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_pending_then_connected(self):
        STATE["status"] = "pending"
        self.assertFalse(mcp_gate.connected(self.port, "/w", "pw", "behaviour"))
        STATE["status"] = "connected"
        self.assertTrue(mcp_gate.connected(self.port, "/w", "pw", "behaviour"))

    def test_other_server_does_not_count_and_bad_password_fails(self):
        STATE["status"] = "failed"
        self.assertFalse(mcp_gate.connected(self.port, "/w", "pw", "behaviour"))
        STATE["status"] = "connected"
        self.assertFalse(mcp_gate.connected(self.port, "/w", "wrong", "behaviour"))

    def test_no_server(self):
        self.assertFalse(mcp_gate.connected(1, "/w", "pw", "behaviour"))


if __name__ == "__main__":
    unittest.main()
