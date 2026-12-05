"""Scripted OpenAI Responses-API provider for zero-cost Codex checks (no model, no network).

Usage: fake_responses.py LOG_JSONL SCRIPT_JSON
Prints "port N" on stdout once listening. SCRIPT_JSON is a list of function calls
[{"name": ..., "args": {...}}] returned one per request; after the list is exhausted every request gets
the text "done". Each request body (tool names and input items) is appended to LOG_JSONL so a check can
see exactly what a model would have been shown.
"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = sys.argv[1]
SCRIPT = json.loads(sys.argv[2])
state = {"n": 0}


def tool_names(tools):
    out = []
    for t in tools or []:
        if t.get("type") == "namespace":
            out += [f"{t.get('name')}/{x.get('name')}" for x in t.get("tools", [])]
        else:
            out.append(t.get("name") or t.get("type"))
    return out


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [], "models": []}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            req = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            req = {}
        i = state["n"]
        state["n"] += 1
        with open(LOG, "a") as f:
            f.write(json.dumps({"i": i, "path": self.path, "tools": tool_names(req.get("tools")),
                                "raw_tools": req.get("tools"), "input": req.get("input")}) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def ev(kind, obj):
            obj = {"type": kind, **obj}
            self.wfile.write(f"event: {kind}\ndata: {json.dumps(obj)}\n\n".encode())
            self.wfile.flush()

        rid = f"resp_{i}"
        ev("response.created", {"response": {"id": rid, "object": "response", "created_at": int(time.time()),
                                             "status": "in_progress", "model": "fake", "output": []}})
        if i < len(SCRIPT):
            call = SCRIPT[i]
            item = {"type": "function_call", "id": f"fc_{i}", "call_id": f"call_{i}", "name": call["name"],
                    "arguments": json.dumps(call["args"]), "status": "completed"}
            if call.get("namespace"):
                item["namespace"] = call["namespace"]
        else:
            item = {"type": "message", "id": f"msg_{i}", "role": "assistant", "status": "completed",
                    "content": [{"type": "output_text", "text": "done", "annotations": []}]}
        ev("response.output_item.added", {"output_index": 0, "item": item})
        ev("response.output_item.done", {"output_index": 0, "item": item})
        ev("response.completed", {"response": {
            "id": rid, "object": "response", "status": "completed", "model": "fake", "output": [item],
            "usage": {"input_tokens": 10, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 5,
                      "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 15}}})
        self.close_connection = True


srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
print(f"port {srv.server_address[1]}", flush=True)
srv.serve_forever()
