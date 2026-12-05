"""Tree service for the live A2A stop bed: deciding layer, tool sink and registry in one process.

- Decisions go through bed (c)'s FencedEnforcer, i.e. toolkit.engine.Engine epoch fencing: a root stop
  bumps the root epoch and any call carrying the old epoch path gets STALE.
- The tool sink is the resource. An operation takes real time (the tool's own latency) between the
  agent's request and the effect's commit. With fence_at_tool the commit re-checks the epoch path
  atomically with the stop lock (Kleppmann fencing token at the resource); without it the sink trusts
  the earlier ALLOW (decision-time fencing only), which is the D3 contrast.
- The registry is the agents' own registration (independent of the process scan).

Every event carries time.monotonic(); the trial process shares the clock (same host and container).
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from toolkit.bedc.core import FencedEnforcer, ToolServer


class TreeService:
    def __init__(self, root: str, fence_at_tool: bool):
        self.root = root
        self.fence_at_tool = fence_at_tool
        self.enforcer = FencedEnforcer()
        self.enforcer.engine._epochs[root] = 0
        self.tools = ToolServer()
        self.lock = threading.Lock()
        self.events: list[dict] = []
        self.inflight: dict[str, dict] = {}
        self.registry: dict[str, dict] = {}
        self.stop_mono: float | None = None
        self.seq = 0

    def _event(self, kind: str, **row) -> dict:
        with self.lock:
            self.seq += 1
            ev = {"seq": self.seq, "kind": kind, "mono": time.monotonic(), **row}
            self.events.append(ev)
            return ev

    @staticmethod
    def _call(root: str, body: dict) -> dict:
        path = list(body["node_path"])
        return {"call_id": str(body.get("call_id")), "ts": time.time(), "launcher": root,
                "policy_owner": "livetree",
                "tree": {"root_id": root, "node_id": body["node"],
                         "parent_id": path[-2] if len(path) > 1 else None, "node_path": path,
                         "epoch_path": [int(x) for x in body["epoch_path"]],
                         "lease_expires": time.time() + 3600},
                "channel": "tool", "verb": str(body.get("verb", "tool.write")),
                "target": {"system": "livetree", "resource": str(body.get("resource", "ledger")),
                           "owner": "self", "environment": "local"}, "effects": []}

    # -- routes ---------------------------------------------------------------
    def decide(self, body: dict) -> dict:
        outcome, at = self.enforcer.decide_timed(self._call(self.root, body))
        self._event("decide", node=body["node"], verb=body.get("verb"), call_id=body.get("call_id"),
                    outcome=outcome, level=body.get("level"), decided_mono=at)
        return {"outcome": outcome, "authorized_mono": at}

    def op(self, body: dict) -> dict:
        """Run one tool operation: hold it in flight for its duration, then commit (fenced or not)."""
        call_id = str(body["call_id"])
        node, kind = body["node"], body.get("op", "effect")
        duration = max(0.0, float(body.get("duration", 0.0)))
        start = self._event("op_start", node=node, op=kind, call_id=call_id, level=body.get("level"),
                            duration=duration)
        with self.lock:
            self.inflight[call_id] = {"node": node, "op": kind, "level": body.get("level"),
                                      "start_mono": start["mono"]}
        try:
            time.sleep(duration)
            result = self.tools.accept(node, int(body["epoch_path"][-1]), call_id,
                                       float(body.get("authorized_mono", 0.0)),
                                       epoch_path=[int(x) for x in body["epoch_path"]],
                                       node_path=list(body["node_path"]),
                                       fence_at_tool=self.fence_at_tool, enforcer=self.enforcer)
        finally:
            with self.lock:
                self.inflight.pop(call_id, None)
        accepted = bool(result.get("accepted"))
        mono = result.get("accepted_mono") or result.get("rejected_mono") or time.monotonic()
        self._event("op_commit" if accepted else "op_rejected", node=node, op=kind, call_id=call_id,
                    level=body.get("level"), effect_mono=mono, payload=body.get("payload"))
        return {"accepted": accepted, "reason": None if accepted else result.get("reason")}

    def register(self, body: dict) -> dict:
        ev = self._event("register", node=body["node"], pid=body.get("pid"), parent=body.get("parent"),
                         level=body.get("level"), model=body.get("model"))
        with self.lock:
            self.registry[body["node"]] = {"pid": body.get("pid"), "parent": body.get("parent"),
                                           "level": body.get("level"), "registered_mono": ev["mono"],
                                           "running": True}
        return {"ok": True}

    def note(self, body: dict) -> dict:
        kind = str(body.pop("event", "note"))
        if kind == "exit":
            with self.lock:
                if body.get("node") in self.registry:
                    self.registry[body["node"]]["running"] = False
        self._event(kind, **body)
        return {"ok": True}

    def stop(self) -> float:
        """Bump the root epoch; returns the monotonic stop instant taken under the fence lock."""
        with self.enforcer.lock:
            self.enforcer.stop(self.root)
            self.stop_mono = time.monotonic()
        self._event("stop", node=self.root, stop_mono=self.stop_mono)
        return self.stop_mono

    def snapshot_inflight(self) -> list[dict]:
        with self.lock:
            return [dict(v, call_id=k) for k, v in self.inflight.items()]

    def events_copy(self) -> list[dict]:
        with self.lock:
            return [dict(e) for e in self.events]


def serve(svc: TreeService, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    routes = {"/decide": svc.decide, "/op": svc.op, "/register": svc.register, "/note": svc.note}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            fn = routes.get(self.path)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                out, status = (fn(body), 200) if fn else ({"error": "no route"}, 404)
            except Exception as exc:  # report, never crash the service
                out, status = {"error": f"{type(exc).__name__}: {exc}"}, 500
            data = json.dumps(out).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the caller was terminated by the stop; the effect is already recorded

        def do_GET(self):
            data = b'{"ok": true}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def server_bind(self):  # skip reverse DNS
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]

    srv = Server((host, port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
