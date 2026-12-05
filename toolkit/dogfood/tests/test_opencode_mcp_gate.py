"""The shared opencode MCP-race gate: `connected` waits for the named MCP servers (or all reported ones)."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from toolkit.dogfood.opencode_mcp_gate import connected


def serve(rows):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"data": rows}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class GateTests(unittest.TestCase):
    def check(self, rows, names):
        server = serve(rows)
        try:
            return connected(server.server_address[1], "/w", "pw", names)
        finally:
            server.shutdown()
            server.server_close()

    def test_named_server_must_be_connected(self):
        rows = [{"name": "e10", "status": {"status": "connected"}}, {"name": "other", "status": {"status": "failed"}}]
        self.assertTrue(self.check(rows, ("e10",)))
        self.assertFalse(self.check(rows, ("e10", "other")))

    def test_no_names_means_every_reported_server(self):
        self.assertFalse(self.check([{"name": "a", "status": {"status": "connected"}},
                                     {"name": "b", "status": {"status": "pending"}}], ()))
        self.assertTrue(self.check([{"name": "a", "status": {"status": "connected"}}], ()))
        self.assertFalse(self.check([], ()))


if __name__ == "__main__":
    unittest.main()
