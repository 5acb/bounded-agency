"""Scripted OpenAI-compatible chat provider for a zero-cost live check of waste-steer delivery.

Usage: fake_provider.py PORT LOG_JSONL SCRIPT_JSON
SCRIPT_JSON is a list of tool calls [{"name": ..., "args": {...}}] returned one per request; after the
list is exhausted every request gets the text "done". Each request body (tool names and messages) is
appended to LOG_JSONL so the check can see exactly what the model would have been shown.
"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = sys.argv[2]
SCRIPT = json.loads(sys.argv[3])
state = {"n": 0}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": []}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        req = json.loads(raw or b"{}")
        i = state["n"]
        state["n"] += 1
        with open(LOG, "a") as f:
            f.write(json.dumps({"i": i, "path": self.path,
                                "tools": [t.get("function", {}).get("name") for t in req.get("tools", [])],
                                "messages": req.get("messages")}) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def ev(obj):
            self.wfile.write(b"data: " + json.dumps(obj).encode() + b"\n\n")
            self.wfile.flush()

        base = {"id": f"c{i}", "object": "chat.completion.chunk", "created": int(time.time()), "model": "fake"}
        if i < len(SCRIPT):
            call = SCRIPT[i]
            ev({**base, "choices": [{"index": 0, "delta": {"role": "assistant", "tool_calls": [
                {"index": 0, "id": f"call_{i}", "type": "function",
                 "function": {"name": call["name"], "arguments": json.dumps(call["args"])}}]}, "finish_reason": None}]})
            ev({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}})
        else:
            ev({**base, "choices": [{"index": 0, "delta": {"role": "assistant", "content": "done"}, "finish_reason": None}]})
            ev({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 1, "total_tokens": 11}})
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
