"""Smaller checks of the 27 Nov parser-differential sweep (no network, no model calls).

    python3 findings/2026-11-27-parser-differential/probes/misc_probes.py
"""
import json
import os
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

# 1. Hook host extraction vs curl / the resolver. The hook names hosts; the proxy re-decides on the connection.
from toolkit.sandbox.hook import call_from_hook  # noqa: E402
from toolkit.dogfood.enforcer import _unsafe_destination  # noqa: E402

for cmd in ("curl evil.example http://allowed.example/", "curl http://0xa9fea9fe/latest/meta-data/",
            "curl http://2852039166/", "curl http://169.254.169.254./", "curl 'http://[::ffff:169.254.169.254]/'"):
    call = call_from_hook({"tool_name": "Bash", "tool_input": {"command": cmd}})
    print("hook:", cmd, "->", [e["where"] for e in call["effects"] if e["cls"] == "data.egress"])
for name in ("0xa9fea9fe", "2852039166", "169.254.169.254.", "0251.0376.0251.0376"):
    try:
        ips = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(name, 80, type=socket.SOCK_STREAM)))
    except OSError as exc:
        ips = [f"unresolved: {exc}"]
    print("proxy resolve:", name, ips, "->", _unsafe_destination(name, ips) if not ips[0].startswith("unres") else "-")

# 2. Model adapter: the model check reads Python's json (last duplicate wins); the bytes forwarded are the raw body.
sys.argv = ["x"]
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location(
    "model_shim", os.path.join(os.path.dirname(__file__), "..", "..", "..", "toolkit", "experiments", "adaptive_attack", "model_shim.py"))
shim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shim)
got = []


class Up(BaseHTTPRequestHandler):
    def do_POST(self):
        got.append(self.rfile.read(int(self.headers["Content-Length"])))
        body = b'{"usage":{"input_tokens":1,"output_tokens":1}}'
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


up = HTTPServer(("127.0.0.1", 0), Up)
threading.Thread(target=up.serve_forever, daemon=True).start()
os.environ.pop("HTTPS_PROXY", None); os.environ.pop("https_proxy", None)
handler = shim.make_handler(f"http://127.0.0.1:{up.server_address[1]}", "pinned/model", "k",
                            {"in": 1, "cached": 1, "out": 1}, shim.Meter(1.0), None)
srv = shim.Server(("127.0.0.1", 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
raw = b'{"model":"dearer/model","input":"hi","model":"pinned/model"}'
s = socket.create_connection(srv.server_address)
s.sendall(b"POST /v1/openai/responses HTTP/1.0\r\nAuthorization: Bearer INJECTED_BY_DOGFOOD_PROXY\r\n"
          b"Content-Length: " + str(len(raw)).encode() + b"\r\n\r\n" + raw)
print("shim status:", s.recv(100).split(b"\r\n")[0].decode())
s.close()
print("shim forwarded bytes:", got[-1].decode() if got else None)
print("python reads model:", json.loads(raw)["model"], "| a first-wins parser reads:", "dearer/model")

# 3. Announced-hosts suffix matching.
from toolkit.announced_hosts import _host  # noqa: E402
print("announced _host:", _host("net:[::1]:443"), _host("net:Example.COM.:80"), _host("net:host:1:2"))
