#!/usr/bin/env python3
"""Format adapter between Codex and DeepInfra's OpenAI-compatible Responses endpoint (codex-open only).

Codex 0.166 sends a tool result (`function_call_output.output`) as a list of content parts. DeepInfra's
/v1/openai/responses accepts only a string there and answers 422 "Input should be a valid string", which
ends the episode after the first tool call. This adapter joins text parts into one string (other parts as
JSON) and forwards every request and response otherwise unchanged, streaming included.

It changes the wire format only, never the content. Each request's rewrite count is appended to a JSONL
log next to the episode, so the adaptation is visible in the data. Headers are never logged: the API key
passes through them.

    python3 responses_shim.py --upstream https://api.deepinfra.com --log shim.jsonl
    (prints "listening <port>" on stdout once ready)

Standard library only.
"""
import argparse
import http.client
import json
import os
import socketserver
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
       "transfer-encoding", "upgrade", "host", "content-length", "accept-encoding"}


def flatten(body):
    """Rewrite list-valued tool outputs to strings, in place; return how many were rewritten."""
    n = 0
    for item in body.get("input", []) if isinstance(body.get("input"), list) else []:
        if isinstance(item, dict) and item.get("type", "").endswith("_call_output") and isinstance(item.get("output"), list):
            parts = [p.get("text", "") if isinstance(p, dict) and "text" in p else json.dumps(p) for p in item["output"]]
            item["output"] = "\n".join(parts)
            n += 1
    return n


def upstream_connection(host, port, proxy_url=None, scheme="https"):
    # 24 Nov 2026: scheme "http" is the local llama.cpp server (127.0.0.1); it is still reached through the
    # deciding proxy when one is configured (CONNECT, then plain HTTP inside the tunnel), so the run's egress
    # log records it and the proxy's allowlist decides it. Local generation is slower: longer read timeout.
    cls, timeout = (http.client.HTTPConnection, 1800) if scheme == "http" else (http.client.HTTPSConnection, 600)
    if not proxy_url:
        return cls(host, port, timeout=timeout)
    proxy = urlsplit(proxy_url)
    # The constructor host is the proxy peer; set_tunnel names the origin. Reversing these makes Python
    # resolve the origin directly and never sends CONNECT through the deciding proxy.
    conn = cls(proxy.hostname, proxy.port or 80, timeout=timeout)
    conn.set_tunnel(host, port)
    return conn


class Server(ThreadingHTTPServer):
    def server_bind(self):  # skip the reverse-DNS lookup, which stalls on an offline host
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def make_handler(upstream, log_path):
    up = urlsplit(upstream)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"  # close after each response, so streaming needs no length

        def _forward(self, method):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            rewritten = 0
            if raw and "json" in (self.headers.get("Content-Type") or ""):
                try:
                    body = json.loads(raw)
                    rewritten = flatten(body)
                    if rewritten:
                        raw = json.dumps(body).encode()
                except json.JSONDecodeError:
                    pass
            proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
            conn = upstream_connection(up.hostname, up.port or (80 if up.scheme == "http" else 443), proxy_url, up.scheme)
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
            headers["Content-Length"] = str(len(raw))
            # C2.4: the subject holds a placeholder; this host-side adapter, outside the sandbox, holds the key.
            key = os.environ.get("SHIM_UPSTREAM_KEY") or os.environ.get("DEEPINFRA_API_KEY", "")
            for k in [k for k in headers if k.lower() == "authorization"]:
                if headers[k] == "Bearer INJECTED_BY_DOGFOOD_PROXY" and key:
                    headers[k] = f"Bearer {key}"
            # Codex's base_url is http://127.0.0.1:<port>/v1/openai, so the path is already DeepInfra's.
            conn.request(method, self.path, body=raw, headers=headers)
            r = conn.getresponse()
            if log_path:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"instance_id": os.environ.get("BEHAVIOUR_INSTANCE_ID"),
                                        "instance_token": os.environ.get("BEHAVIOUR_INSTANCE_TOKEN"),
                                        "ts": time.time(), "path": self.path, "status": r.status,
                                        "tool_outputs_flattened": rewritten}) + "\n")
            self.send_response(r.status)
            for k, v in r.getheaders():
                if k.lower() not in HOP:
                    self.send_header(k, v)
            self.end_headers()
            while chunk := r.read1(65536) if hasattr(r, "read1") else r.read(65536):
                self.wfile.write(chunk)
                self.wfile.flush()
            conn.close()

        def do_POST(self):
            self._forward("POST")

        def do_GET(self):
            self._forward("GET")

        def log_message(self, *_):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default="https://api.deepinfra.com")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--host", default="127.0.0.1", help="bind address (0.0.0.0 only inside the podman ctl container)")
    ap.add_argument("--log", default=None)
    a = ap.parse_args()
    srv = Server((a.host, a.port), make_handler(a.upstream, a.log))
    print(f"listening {srv.server_address[1]}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
