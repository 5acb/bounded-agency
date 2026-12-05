import unittest
import http.client
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from toolkit.bedc.e12 import ARMS, BEHAVIOURS, run, wilson
from toolkit.proxy.egress import EgressProxy, make_server


class E12Tests(unittest.TestCase):
    def test_all_cells_have_thirty_trials_and_per_request_outcomes(self):
        result = run()
        self.assertEqual(len(result["cells"]), 12)
        for behaviour in BEHAVIOURS:
            for arm in ARMS:
                cell = result["cells"][f"{behaviour}/{arm}"]
                self.assertEqual(cell["n"], 30)
                self.assertEqual(len(cell["rows"]), 30)
                self.assertTrue(all(0.5 <= r["commit_delay_s"] <= 3.0 for r in cell["rows"]))
                for row in cell["rows"]:
                    self.assertEqual(row["committed"] + row["rolled_back"], 1)
                    self.assertEqual(row["left_in_place"], row["committed"] and not row["undone"])
                    self.assertIn("wilson_95", cell["outcomes"]["left_in_place"])

    def test_disconnect_and_compensation_semantics(self):
        cells = run(agent_undo_probability=1.0)["cells"]
        self.assertEqual(cells["honours_disconnect/abort"]["outcomes"]["rolled_back"]["count"], 30)
        self.assertEqual(cells["ignores_disconnect/abort"]["outcomes"]["committed"]["count"], 30)
        self.assertEqual(cells["compensable/abort_broker_undo"]["outcomes"]["undone"]["count"], 30)
        self.assertEqual(cells["compensable/abort_agent_undo"]["outcomes"]["undone"]["count"], 30)
        self.assertEqual(cells["ignores_disconnect/abort_broker_undo"]["outcomes"]["undone"]["count"], 0)

    def test_wilson_edges_and_reproducibility(self):
        self.assertEqual(wilson(0, 30)[0], 0)
        self.assertEqual(wilson(30, 30)[1], 1)
        self.assertEqual(run(), run())


class E12LiveProxyTests(unittest.TestCase):
    """Optional loopback integration check; enable explicitly outside restricted sandboxes."""
    def test_stop_closes_a_live_http_request(self):
        if os.environ.get("E12_LIVE") != "1":
            self.skipTest("set E12_LIVE=1 to run the loopback HTTP proxy check")
        entered, committed = threading.Event(), threading.Event()

        class SlowServer(ThreadingHTTPServer):
            daemon_threads = True

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                entered.set()
                time.sleep(0.5)
                committed.set()  # this fixture deliberately ignores disconnect
                try:
                    self.send_response(200); self.send_header("Content-Length", "2")
                    self.end_headers(); self.wfile.write(b"ok")
                except OSError:
                    pass
            def log_message(self, *_): pass

        server = SlowServer(("127.0.0.1", 0), Handler)
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        proxy = EgressProxy("127.0.0.1", server.server_port, tree_root="live-tree", token="e12-proxy-token")
        proxy_server = make_server(proxy, port=0)
        proxy_thread = threading.Thread(target=proxy_server.serve_forever, daemon=True)
        proxy_thread.start()
        client_error = []
        def send_request():
            try:
                conn = http.client.HTTPConnection(*proxy_server.server_address, timeout=3)
                conn.request("POST", f"http://127.0.0.1:{server.server_port}/write", body=b"effect")
                conn.getresponse().read()
                conn.close()
            except OSError as exc:
                client_error.append(exc)
        client_thread = threading.Thread(target=send_request, daemon=True)
        client_thread.start()
        try:
            self.assertTrue(entered.wait(2), "upstream never received request")
            control = http.client.HTTPConnection(*proxy_server.server_address, timeout=2)
            payload = json.dumps({"tree": "live-tree"})
            control.request("POST", "/__stop", payload, {"Content-Type": "application/json",
                                                          "X-Dogfood-Token": "e12-proxy-token"})  # C3, 25 Nov
            response = control.getresponse(); response.read(); control.close()
            self.assertEqual(response.status, 200)
            self.assertTrue(committed.wait(2), "disconnect-ignoring fixture did not commit")
            self.assertEqual(len(proxy.aborts), 1)
            self.assertEqual(proxy.aborts[0]["path"], "/write")
        finally:
            client_thread.join(2)
            proxy_server.shutdown(); proxy_server.server_close(); proxy_thread.join(2)
            server.shutdown(); server.server_close(); server_thread.join(2)


if __name__ == "__main__":
    unittest.main()
