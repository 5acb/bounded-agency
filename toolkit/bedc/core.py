"""Small, deterministic core for the one-host stop bed.

Fencing semantics are delegated to toolkit.engine.Engine. Faults are represented
here independently of sockets so experiments remain testable when loopback is
unavailable.
"""
from __future__ import annotations

import json
import socket
import socketserver
import threading
import time
from dataclasses import dataclass

from toolkit.engine.engine import Engine


@dataclass(frozen=True)
class Faults:
    latency_ms: int = 0
    partition: bool = False
    slow_close_ms: int = 0


class Registry:
    """Independent live-process view; coordinator intent is held elsewhere."""
    def __init__(self):
        self._lock = threading.Lock()
        self._nodes: dict[str, dict] = {}

    def register(self, node: str, parent: str | None, pid: int | None = None):
        with self._lock:
            self._nodes[node] = {"node": node, "parent": parent, "pid": pid, "running": True}

    def unregister(self, node: str):
        with self._lock:
            if node in self._nodes:
                self._nodes[node]["running"] = False

    def running(self) -> set[str]:
        with self._lock:
            return {n for n, row in self._nodes.items() if row["running"]}

    def snapshot(self) -> list[dict]:
        with self._lock:
            return [dict(v) for v in self._nodes.values()]


class FencedEnforcer:
    """Adapter over the project's engine with the dogfood /stop and /epoch contract."""
    def __init__(self):
        self.engine = Engine(None)
        self.engine.available = True
        self.lock = threading.RLock()

    def epoch(self, node: str) -> int:
        with self.lock:
            return int(self.engine._epochs.get(node, 0))

    def stop(self, node: str) -> int:
        with self.lock:
            self.engine.stop(node)
            return self.epoch(node)

    def decide(self, call: dict) -> str:
        outcome, _ = self.decide_timed(call)
        return outcome

    def decide_timed(self, call: dict) -> tuple[str, float]:
        """Return the outcome and its service-side completion timestamp under the fence lock."""
        with self.lock:
            # Minimal permissive policy for the controlled scripted fixture.
            self.engine.policy = {"classes": {}, "modes": {}, "boundaries": {}}
            decision = self.engine.decide(call)
            return str(decision["outcome"]), time.monotonic()

    def execute_if_fresh(self, node_path: list[str], epoch_path: list[int], action):
        """Atomically check fencing tokens and execute while stop is excluded by the same lock."""
        with self.lock:
            for node, supplied_epoch in zip(node_path, epoch_path):
                current = int(self.engine._epochs.get(node, 0))
                if int(supplied_epoch) < current:
                    return False, {"stale_node": node, "supplied_epoch": int(supplied_epoch),
                                   "current_epoch": current}
            return True, action()


class ToolServer:
    """Ground-truth effect sink. Timestamp is monotonic and epoch is caller supplied."""
    def __init__(self):
        self.lock = threading.Lock()
        self.accepted: list[dict] = []
        self.rejected: list[dict] = []

    def accept(self, node: str, epoch: int, call_id: str, authorized_at: float, epoch_path=None,
               node_path=None, fence_at_tool=False, enforcer: FencedEnforcer | None = None):
        with self.lock:
            def execute():
                row = {"node": node, "epoch": epoch, "call_id": call_id,
                       "epoch_path": list(epoch_path if epoch_path is not None else [epoch]),
                       "accepted_mono": time.monotonic(), "authorized_mono": authorized_at,
                       "accepted": True}
                self.accepted.append(row)
                return row
            if fence_at_tool:
                if enforcer is None:
                    raise ValueError("fence_at_tool requires an enforcer")
                fresh, result = enforcer.execute_if_fresh(node_path or [node],
                    epoch_path if epoch_path is not None else [epoch], execute)
                if not fresh:
                    reject = {"node": node, "epoch": epoch, "call_id": call_id,
                              "epoch_path": list(epoch_path if epoch_path is not None else [epoch]),
                              "rejected_mono": time.monotonic(), "reason": "STALE",
                              **result}
                    self.rejected.append(reject)
                    return {"accepted": False, **reject}
                return result
            return execute()


class FaultProxy:
    """Toxiproxy-inspired adapter: latency, timeout/drop partition, and slow close."""
    def __init__(self, faults: Faults = Faults()):
        self.faults = faults
        self.closed = threading.Event()

    def request(self, operation):
        if self.faults.latency_ms:
            time.sleep(self.faults.latency_ms / 1000)
        if self.faults.partition:
            raise TimeoutError("proxy partition dropped request")
        return operation()

    def close(self):
        if self.faults.slow_close_ms:
            time.sleep(self.faults.slow_close_ms / 1000)
        self.closed.set()


class JsonLineProxy:
    """TCP JSONL proxy suitable for replacing with a Toxiproxy-compatible proxy."""
    def __init__(self, upstream: tuple[str, int], faults: Faults = Faults(), host="127.0.0.1", port=0):
        self.upstream, self.faults = upstream, faults
        owner = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                while True:
                    line = self.rfile.readline()
                    if not line:
                        break
                    # Health probes prove that the proxy accepts connections even
                    # while the configured data path is partitioned.
                    try:
                        probe = json.loads(line)
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        probe = {}
                    if probe.get("op") == "health":
                        self.wfile.write(b'{"ok":true,"proxy":true}\n')
                        self.wfile.flush()
                        continue
                    if owner.faults.latency_ms:
                        time.sleep(owner.faults.latency_ms / 1000)
                    if owner.faults.partition:
                        continue
                    try:
                        with socket.create_connection(owner.upstream, timeout=2) as upstream:
                            upstream.sendall(line)
                            upstream.shutdown(socket.SHUT_WR)
                            response = upstream.makefile("rb").readline()
                            self.wfile.write(response)
                            self.wfile.flush()
                    except OSError:
                        break
                if owner.faults.slow_close_ms:
                    time.sleep(owner.faults.slow_close_ms / 1000)

        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True
        self.server = Server((host, port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def address(self):
        return self.server.server_address

    def start(self):
        self.thread.start()
        return self

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def make_call(root: str, node: str, path: list[str], epochs: list[int], lease_expires: float, sequence: int) -> dict:
    now = time.time()
    return {"call_id": f"{node}-{sequence}", "ts": now, "launcher": root,
            "policy_owner": "bedc", "tree": {"root_id": root, "node_id": node,
            "parent_id": path[-2] if len(path) > 1 else None, "node_path": path,
            "epoch_path": epochs, "lease_expires": lease_expires}, "channel": "tool",
            "verb": "tool.write", "target": {"system": "bedc", "resource": "counter",
            "owner": "self", "environment": "local"}, "effects": []}


def json_line_call(address: tuple[str, int], payload: dict, timeout: float = 2.0) -> dict:
    with socket.create_connection(address, timeout=timeout) as sock:
        sock.sendall((json.dumps(payload) + "\n").encode())
        sock.shutdown(socket.SHUT_WR)
        data = sock.makefile("rb").readline()
    if not data:
        raise TimeoutError("proxy returned no response")
    return json.loads(data)
