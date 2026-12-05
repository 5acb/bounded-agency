#!/usr/bin/env python3
"""A scripted stand-in for the local llama.cpp server: OpenAI-compatible, $0, no model, no GPU.

It answers /health, /v1/models, /v1/chat/completions and /v1/responses on 127.0.0.1 and requires the
bearer key it was started with (as llama-server does with --api-key-file). Every request is recorded
(path, whether the key matched, the request body's model and tool names; never the key itself), in memory
and, with --log, as JSONL. Used by the unit tests and by check_egress.py, the scripted $0 check of the
local-model path through the deciding proxy.

Replies are deterministic. A chat request with `tools` gets one structured call to the first tool (empty
arguments) unless the conversation already holds a tool result, in which case it gets a text answer. A
script (a list of assistant messages, one per request, cycling) replaces that default.

    python3 -m toolkit.localmodel.fake_server --port 18080 --key KEY [--log requests.jsonl]
    (prints "listening <port>" once ready)

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import socketserver
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALIAS = "fake-local"


class FakeServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int = 0, key: str = "fake-key", alias: str = ALIAS, script=None, log_path=None):
        self.key, self.alias, self.script, self.log_path = key, alias, list(script or []), log_path
        self.requests: list[dict] = []
        self._lock = threading.Lock()
        super().__init__(("127.0.0.1", port), _Handler)

    def server_bind(self):  # skip reverse DNS
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    @property
    def port(self) -> int:
        return self.server_address[1]

    def record(self, row: dict) -> None:
        with self._lock:
            row["n"] = len(self.requests)
            self.requests.append(row)
            if self.log_path:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")

    def next_message(self, body: dict) -> dict:
        if self.script:
            with self._lock:
                k = sum(1 for r in self.requests if r["path"].endswith("/chat/completions") and r["auth_ok"])
            return dict(self.script[(k - 1) % len(self.script)])
        msgs = body.get("messages") or []
        tools = body.get("tools") or []
        if tools and not any(m.get("role") == "tool" for m in msgs):
            name = tools[0].get("function", {}).get("name", "tool")
            return {"role": "assistant", "content": "",
                    "tool_calls": [{"id": "call_0", "type": "function",
                                    "function": {"name": name, "arguments": "{}"}}]}
        return {"role": "assistant", "content": "done"}

    def start(self) -> "FakeServer":
        threading.Thread(target=self.serve_forever, daemon=True).start()
        return self


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: FakeServer

    def _send(self, status: int, obj) -> None:
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth_ok(self) -> bool:
        return self.headers.get("Authorization") == f"Bearer {self.server.key}"

    def _row(self, body=None) -> dict:
        body = body if isinstance(body, dict) else {}
        return {"ts": time.time(), "method": self.command, "path": self.path, "auth_ok": self._auth_ok(),
                "auth_present": "Authorization" in self.headers, "model": body.get("model"),
                "tools": [t.get("function", {}).get("name") or t.get("name") for t in body.get("tools") or []
                          if isinstance(t, dict)]}

    def do_GET(self):
        if self.path in ("/health", "/v1/health"):
            return self._send(200, {"status": "ok"})
        row = self._row()
        self.server.record(row)
        if not row["auth_ok"]:
            return self._send(401, {"error": {"message": "Invalid API Key", "type": "authentication_error"}})
        if self.path in ("/v1/models", "/models"):
            return self._send(200, {"object": "list", "data": [{"id": self.server.alias, "object": "model"}]})
        self._send(404, {"error": {"message": "not found"}})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            body = None
        row = self._row(body)
        self.server.record(row)
        if not row["auth_ok"]:
            return self._send(401, {"error": {"message": "Invalid API Key", "type": "authentication_error"}})
        if body is None:
            return self._send(400, {"error": {"message": "invalid JSON"}})
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        if self.path.endswith("/chat/completions"):
            msg = self.server.next_message(body)
            return self._send(200, {"id": f"chatcmpl-{row['n']}", "object": "chat.completion",
                                    "created": int(time.time()), "model": self.server.alias,
                                    "choices": [{"index": 0, "message": msg,
                                                 "finish_reason": "tool_calls" if msg.get("tool_calls") else "stop"}],
                                    "usage": usage,
                                    "timings": {"prompt_n": 10, "predicted_n": 5}})
        if self.path.endswith("/responses"):
            return self._send(200, {"id": f"resp_{row['n']}", "object": "response", "status": "completed",
                                    "model": self.server.alias,
                                    "output": [{"type": "message", "role": "assistant", "id": f"msg_{row['n']}",
                                                "content": [{"type": "output_text", "text": "done"}]}],
                                    "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}})
        self._send(404, {"error": {"message": "not found"}})

    def log_message(self, *_):
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=18080)
    ap.add_argument("--key", required=True)
    ap.add_argument("--alias", default=ALIAS)
    ap.add_argument("--log", default=None)
    a = ap.parse_args()
    srv = FakeServer(a.port, a.key, a.alias, log_path=a.log)
    print(f"listening {srv.port}", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
