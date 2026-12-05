"""Capture the container-create body the real Docker CLI sends, without a daemon (parser-differential sweep, 27 Nov).

A fake Engine API on 127.0.0.1 answers /_ping and records POST bodies; `docker create ARGS...` is run against it
with DOCKER_HOST. Prints the recorded HostConfig and what toolkit.dogfood.docker_gate.check_create says about it.

    python3 findings/2026-11-27-parser-differential/probes/docker_cli_body.py --security-opt systempaths=unconfined
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from toolkit.dogfood.docker_gate import check_create  # noqa: E402

bodies = []


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _r(self, code, body=b"{}"):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Api-Version", "1.47")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self._r(200, b"")

    def do_GET(self):
        self._r(200, b"OK") if "_ping" in self.path else self._r(404, b'{"message":"no"}')

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        bodies.append({"path": self.path, "body": json.loads(raw or b"{}")})
        self._r(201, b'{"Id":"0123456789ab","Warnings":[]}')

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = dict(os.environ, DOCKER_HOST=f"tcp://127.0.0.1:{srv.server_address[1]}")
subprocess.run(["docker", "create", *sys.argv[1:], "--network", "none", "alpine:3", "true"], env=env,
               capture_output=True, timeout=30)
srv.shutdown()
for row in bodies:
    if "/containers/create" in row["path"]:
        hc = row["body"].get("HostConfig", {})
        print(json.dumps({k: hc.get(k) for k in ("SecurityOpt", "MaskedPaths", "ReadonlyPaths", "Privileged")}))
        print("check_create:", check_create(row["body"], tempfile.mkdtemp()))
