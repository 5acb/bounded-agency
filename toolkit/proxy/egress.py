"""Minimal HTTP/CONNECT forward proxy restricted to one broker authority."""
from __future__ import annotations

import http.client
import ipaddress
import json
import os
import select
import socket
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


FENCE_HEADER = "X-Dogfood-Fence"  # toolkit/fence: the sink-side epoch fencing token (stop-strong C2, 25 Nov 2026)


def fence_headers(forwarded: dict, answer: dict | None) -> dict:
    """Request headers for the upstream: a client-supplied fencing token is dropped, and the token the enforcer
    minted for this allowed request (k13 mode, DOGFOOD_FENCE on) is set. No other enforcer header is applied
    here: this proxy forwards plain HTTP, and a broker credential must not travel in clear."""
    headers = {k: v for k, v in forwarded.items() if k.lower() != FENCE_HEADER.lower()}
    minted = ((answer or {}).get("headers") or {}).get("x-dogfood-set-" + FENCE_HEADER.lower())
    if minted:
        headers[FENCE_HEADER] = minted
    return headers


class EgressProxy:
    def __init__(self, broker_host: str, broker_port: int, log_path: str | None = None, allow: list[str] | None = None,
                 tree_root: str = "default", mode: str = "allowlist", enforcer_url: str | None = None,
                 local_ports: list[int] | None = None, model_hosts: list[str] | None = None,
                 token: str | None = None):
        self.broker_host, self.broker_port = broker_host.lower(), int(broker_port)
        self.log_path = log_path
        # Extra destinations, "host:port" or "*.suffix:port": the harness's own model API, which is harness
        # traffic, not the agent's. Everything else stays denied.
        self.allow = [a.lower().rsplit(":", 1) for a in (allow or [])]
        self.tree_root = str(tree_root)
        if mode not in ("allowlist", "k13"):
            raise ValueError("mode must be allowlist or k13")
        self.mode, self.enforcer_url = mode, (enforcer_url or "").rstrip("/")
        self.local_ports = {int(p) for p in (local_ports or [])}
        self.model_hosts = {str(h).lower().rstrip(".") for h in (model_hosts or [])}
        self.attempts: list[dict] = []
        self._lock = threading.Lock()
        self._inflight: dict[int, dict] = {}
        self.aborts: list[dict] = []
        self._stopped_trees: dict[str, float] = {}
        # C3 (25 Nov): the credential this proxy presents to the enforcer (X-Dogfood-Token on /egress,
        # /settle-egress) and requires on /__stop. Without one, /__stop is refused: it was open to anyone
        # who could reach the proxy port, the agent included (adaptive attack D10).
        self.token = token if token is not None else os.environ.get("DOGFOOD_PROXY_TOKEN", "")

    def register(self, client: socket.socket, upstream: socket.socket, method: str, host: str, path: str,
                 bytes_sent: int, tree: str | None = None) -> dict:
        row = {"client": client, "upstream": upstream, "tree": str(tree or self.tree_root),
               "method": method, "host": host, "path": path, "bytes_sent": int(bytes_sent),
               "response_started": False, "started": time.monotonic(),
               "model_host": str(host).lower().rstrip(".") in self.model_hosts}
        with self._lock:
            stopped_at = self._stopped_trees.get(row["tree"])
            if stopped_at is None:
                self._inflight[id(row)] = row
        if stopped_at is not None:
            self._close_row(row, stopped_at)
        return row

    def response_started(self, row: dict) -> None:
        with self._lock:
            row["response_started"] = True

    def add_bytes(self, row: dict, count: int) -> None:
        with self._lock:
            row["bytes_sent"] += int(count)

    def finish(self, row: dict) -> None:
        with self._lock:
            self._inflight.pop(id(row), None)

    def stop_tree(self, tree: str) -> list[dict]:
        stopped_at = time.monotonic()
        with self._lock:
            self._stopped_trees[str(tree)] = stopped_at
            rows = [r for r in self._inflight.values() if r["tree"] == str(tree)]
        results = []
        for row in rows:
            item = self._close_row(row, stopped_at)
            results.append(item)
            with self._lock:
                self._inflight.pop(id(row), None)
        return results

    def _close_row(self, row: dict, stopped_at: float) -> dict:
        for sock in (row["client"], row["upstream"]):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
        item = {"tree": row["tree"], "method": row["method"], "host": row["host"],
                "path": row["path"], "bytes_sent": row["bytes_sent"],
                "response_started": row["response_started"],
                "stop_to_close_ms": max(0.0, (time.monotonic() - stopped_at) * 1000),
                "model_host": row.get("model_host", str(row["host"]).lower().rstrip(".") in self.model_hosts)}
        with self._lock:
            self.aborts.append(item)
            if self.log_path:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"kind": "request_abort", **item}, sort_keys=True) + "\n")
        return item

    def allowed(self, host: str, port: int) -> bool:
        h = host.rstrip(".").lower()
        if h == self.broker_host.rstrip(".") and int(port) == self.broker_port:
            return True
        if self.mode == "k13":
            return True
        for pat, p in self.allow:
            if int(p) == int(port) and (h == pat or (pat.startswith("*.") and h.endswith(pat[1:]))):
                return True
        return False

    def log(self, method: str, host: str, port: int, allowed: bool, **extra) -> None:
        item = {"ts": time.time(), "method": method, "host": host, "port": int(port), "allowed": allowed, **extra}
        item.setdefault("model_host", str(host).lower().rstrip(".") in self.model_hosts)
        with self._lock:
            self.attempts.append(item)
            if self.log_path:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(item, sort_keys=True) + "\n")

    def _enforcer(self, path: str, payload: dict) -> dict:
        if not self.enforcer_url:
            raise OSError("K13 enforcer URL is not configured")
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["X-Dogfood-Token"] = self.token
        req = urllib.request.Request(self.enforcer_url + path, data=json.dumps(payload).encode(), headers=headers)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=10) as response:
            return json.loads(response.read())

    def authorize_k13(self, method: str, host: str, port: int, path: str, bytes_out: int = 0, headers=None):
        scheme = "https" if int(port) == 443 else "http"
        # 24 Nov review: no DNS lookup before the enforcer's preflight, so a refused name (one carrying encoded
        # data in its labels) never reaches a resolver. Only loopback names are resolved here, for run-local ports.
        ips = []
        if int(port) in self.local_ports and _loopback_name(host):
            try:
                ips = list(dict.fromkeys(x[4][0].split("%", 1)[0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
            except OSError:
                ips = []
        model_host = host.lower().rstrip(".") in self.model_hosts
        if int(port) in self.local_ports and ips and all(socket_address_is_loopback(ip) for ip in ips):
            self.log(method, host, port, True, path=path, kind="run_local", bytes_out=int(bytes_out), resolved_ips=ips)
            return {"allow": True, "call": None, "resolved_ips": ips}
        payload = {"method": method, "scheme": scheme, "host": host, "port": int(port),
                   "path": path, "bytes_out": int(bytes_out), "preflight": True}
        if headers is not None:
            payload["credential_headers"] = credential_headers(headers)  # rule 2 evidence (item 3)
        pre = self._enforcer("/egress", payload)
        if not pre.get("allow"):
            self.log(method, host, port, False, path=path, model_host=model_host, predicted=pre.get("predicted"),
                     unpredicted=False if model_host else pre.get("unpredicted"), bytes_out=int(bytes_out),
                     reason=pre.get("reason"))
            return pre
        try:
            ips = list(dict.fromkeys(x[4][0].split("%", 1)[0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
        except OSError:
            ips = []
        payload.pop("preflight", None)
        payload["resolved_ips"] = ips
        answer = self._enforcer("/egress", payload)
        answer["resolved_ips"] = ips
        call = answer.get("call", {})
        self.log(method, host, port, bool(answer.get("allow")), path=path, model_host=model_host,
                 predicted=answer.get("predicted"), unpredicted=False if model_host else answer.get("unpredicted"),
                 bytes_out=int(bytes_out), resolved_ips=ips, reason=answer.get("reason"),
                 call_id=call.get("call_id"))
        return answer

    def settle_k13(self, call: dict, bytes_out: int, bytes_in: int) -> bool:
        """Settle one decided exchange; a failure leaves a `settle_failure` row (it was `except: pass`)."""
        if not call:
            return True
        try:
            self._enforcer("/settle-egress", {"call": call, "bytes_out": int(bytes_out), "bytes_in": int(bytes_in)})
            return True
        except Exception as exc:
            self.log("SETTLE", str(call.get("target", {}).get("resource", "")), 0, False, kind="settle_failure",
                     call_id=call.get("call_id"), bytes_out=int(bytes_out), bytes_in=int(bytes_in),
                     reason=f"{type(exc).__name__}: {exc}")
            return False

    def authorize(self, method: str, host: str, port: int) -> bool:
        """Log and evaluate one parsed destination before any connection is opened."""
        allowed = bool(host) and self.allowed(host, port)
        self.log(method, str(host), int(port or 0), allowed)
        return allowed



CREDENTIAL_HEADERS = ("authorization", "proxy-authorization", "x-api-key", "api-key", "x-goog-api-key")


def credential_headers(headers) -> list[dict]:
    """[{name, sha256, placeholder}] for the request's credential headers; values stay here (item 3)."""
    import hashlib
    return [{"name": str(k).lower(), "sha256": hashlib.sha256(str(v).encode("latin-1", "replace")).hexdigest(),
             "placeholder": "INJECTED_BY_DOGFOOD_PROXY" in str(v)}
            for k, v in headers.items() if str(k).lower() in CREDENTIAL_HEADERS]


def _loopback_name(host: str) -> bool:
    h = str(host).strip("[]").lower().rstrip(".")
    if h == "localhost" or h.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def _looks_like_tls(data: bytes) -> bool:
    """A TLS handshake record: content type 22, version 3.x (a ClientHello opens every TLS connection)."""
    return len(data) >= 3 and data[0] == 0x16 and data[1] == 0x03 and data[2] <= 0x04


def request_head_bytes(command: str, path: str, headers) -> int:
    """Request line plus header block, as the proxy will send them (24 Nov review: the decision used the
    Content-Length alone, so a query string or header carried data as a 0-byte request)."""
    return (len(command.encode()) + 1 + len(path.encode()) + len(b" HTTP/1.1\r\n")
            + sum(len(str(k).encode()) + len(str(v).encode()) + 4 for k, v in headers.items()) + 2)


def socket_address_is_loopback(raw: str) -> bool:
    try: return socket.inet_pton(socket.AF_INET, raw) and raw.startswith("127.")
    except OSError: pass
    try: return socket.inet_pton(socket.AF_INET6, raw) and ipaddress.ip_address(raw).is_loopback
    except (OSError, ValueError): return False


class _Server(ThreadingHTTPServer):
    """Skip HTTPServer's reverse-DNS lookup of the bind address, which stalls start-up on an offline host."""
    def server_bind(self):
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class _CountingSocket:
    """Socket facade used by http.client to count bytes actually sent upstream."""
    def __init__(self, sock: socket.socket, proxy: EgressProxy, row: dict):
        self._sock, self._proxy, self._row = sock, proxy, row

    def sendall(self, data, *args, **kwargs):
        view = memoryview(data)
        flags = args[0] if args else kwargs.get("flags", 0)
        while view:
            sent = self._sock.send(view, flags)
            if sent == 0:
                raise OSError("socket connection broken during sendall")
            self._proxy.add_bytes(self._row, sent)
            view = view[sent:]

    def send(self, data, *args, **kwargs):
        sent = self._sock.send(data, *args, **kwargs)
        self._proxy.add_bytes(self._row, sent)
        return sent

    def __getattr__(self, name):
        return getattr(self._sock, name)


def make_server(proxy: EgressProxy, host: str = "127.0.0.1", port: int = 8888) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _destination(self):
            if self.command == "CONNECT":
                authority = self.path
                if ":" not in authority:
                    return authority, 443
                h, p = authority.rsplit(":", 1)
                return h.strip("[]"), int(p)
            parts = urlsplit(self.path)
            if not parts.hostname:
                return None, None
            return parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)

        def do_POST(self):
            if self.path == "/__stop":
                import hmac
                supplied = str(self.headers.get("X-Dogfood-Token", ""))
                if not proxy.token or not hmac.compare_digest(supplied, proxy.token):
                    body = b"proxy stop needs the enforcer's credential\n"
                    self.send_response(401); self.send_header("Content-Length", str(len(body)))
                    self.end_headers(); self.wfile.write(body)
                    return
                try:
                    tree = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0")) or 0)).get("tree")
                    if not tree:
                        raise ValueError("tree is required")
                    result = proxy.stop_tree(tree)
                    body = json.dumps({"closed": result}).encode()
                    self.send_response(200); self.send_header("Content-Length", str(len(body)))
                    self.end_headers(); self.wfile.write(body)
                except (ValueError, TypeError, json.JSONDecodeError) as exc:
                    self.send_error(400, str(exc))
                return
            self._forward()

        def _deny(self, host, port):
            body = b"egress destination denied\n"
            self.send_response(403)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_CONNECT(self):
            host, port = self._destination()
            k13 = proxy.authorize_k13("CONNECT", host, port, self.path) if proxy.mode == "k13" else None
            if (not k13.get("allow") if k13 is not None else not proxy.authorize("CONNECT", host, port)):
                self._deny(host, port)
                return
            try:
                upstream_host = (k13.get("resolved_ips") or [host])[0] if k13 is not None else host  # allowlist mode: k13 is None
                upstream = socket.create_connection((upstream_host, port), timeout=5)
            except OSError:
                self.send_error(502, "broker connection failed")
                return
            self.send_response(200, "Connection Established")
            self.end_headers()
            # Blocking sockets with select: sendall on a non-blocking socket can fail part-way through a large
            # model response. Idle limit 600 s: a model stream can pause for minutes while it thinks.
            row = proxy.register(self.connection, upstream, "CONNECT", host, self.path, 0)
            row.update(call=k13.get("call") if k13 else None, bytes_in=0)
            sockets = [self.connection, upstream]
            first_client_chunk = True
            try:
                while True:
                    readable, _, exceptional = select.select(sockets, [], sockets, 600)
                    if exceptional or not readable:
                        break
                    for source in readable:
                        data = source.recv(65536)
                        if not data:
                            return
                        if source is self.connection:
                            if proxy.mode == "k13" and first_client_chunk and not _looks_like_tls(data):
                                # 24 Nov review: a k13 tunnel carries TLS only (to the decided host). Raw TCP
                                # (an SSH ProxyCommand, nc through CONNECT) is refused before any byte leaves.
                                proxy.log("CONNECT", host, port, False, kind="connect_not_tls",
                                          first_bytes=data[:8].hex())
                                return
                            first_client_chunk = False
                            if proxy.mode == "k13":
                                chunk = proxy.authorize_k13("CONNECT", host, port, self.path, len(data))
                                if not chunk.get("allow"):
                                    return
                                upstream.sendall(data)
                                proxy.add_bytes(row, len(data))
                                proxy.settle_k13(chunk.get("call"), len(data), 0)
                            else:
                                upstream.sendall(data)
                                proxy.add_bytes(row, len(data))
                        else:
                            self.connection.sendall(data)
                            row["bytes_in"] += len(data)
                            proxy.response_started(row)
            finally:
                proxy.finish(row)
                if row.get("call"):
                    # Per-chunk sends were separately decided and settled. Settle the initial
                    # zero-byte CONNECT only to retain total received bytes without charging twice.
                    proxy.settle_k13(row["call"], 0, row["bytes_in"])
                    proxy.log("CONNECT", host, port, True, kind="tunnel_summary",
                              bytes_out=row["bytes_sent"], bytes_in=row["bytes_in"],
                              call_id=row["call"].get("call_id"))
                upstream.close()

        def do_GET(self):
            if self.path == "/health":
                body = b"ok"
                self.send_response(200); self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body)
                return
            self._forward()
        def do_PUT(self): self._forward()
        def do_DELETE(self): self._forward()
        def do_PATCH(self): self._forward()
        def do_HEAD(self): self._forward()

        def _forward(self):
            host, port = self._destination()
            if self.headers.get("Upgrade"):
                # WebSocket and h2c would leave HTTP after the response; this proxy meters requests only.
                proxy.log(self.command, str(host), int(port or 0), False, kind="upgrade_refused",
                          upgrade=str(self.headers.get("Upgrade"))[:40])
                self._deny(host, port)
                return
            parts = urlsplit(self.path)
            path = parts.path or "/"
            if parts.query:
                path += "?" + parts.query
            forwarded = {k: v for k, v in self.headers.items()
                         if k.lower() not in ("proxy-connection", "connection", "host")}
            # 27 Nov sweep: the decision is on the request-target's authority, but the client's Host header (any
            # spelling, any number of copies) went upstream unchanged, and a shared front routes on Host. The
            # upstream now gets one Host: the decided authority.
            authority = f"[{host}]" if host and ":" in str(host) else str(host)
            if port and int(port) != (443 if parts.scheme == "https" else 80):
                authority += f":{int(port)}"
            forwarded["Host"] = authority
            amount = request_head_bytes(self.command, path, forwarded) + int(self.headers.get("Content-Length", "0") or 0)
            k13 = proxy.authorize_k13(self.command, host, port, self.path, amount, forwarded) if proxy.mode == "k13" else None
            if (not k13.get("allow") if k13 is not None else not proxy.authorize(self.command, host, port)):
                self._deny(host, port)
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length else None
            upstream_host = (k13.get("resolved_ips") or [host])[0] if k13 is not None else host
            conn = http.client.HTTPConnection(upstream_host, port, timeout=10)
            upstream = None
            row = None
            headers = fence_headers(forwarded, k13)
            try:
                conn.connect()
                upstream = conn.sock
                row = proxy.register(self.connection, upstream, self.command, host, path, 0)
                row.update(call=k13.get("call") if k13 else None, bytes_in=0)
                conn.sock = _CountingSocket(upstream, proxy, row)
                conn.request(self.command, path, body=body, headers=headers)
                resp = conn.getresponse()
                proxy.response_started(row)
                payload = resp.read()
                row["bytes_in"] = len(payload)
                self.send_response(resp.status, resp.reason)
                for k, v in resp.getheaders():
                    if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except OSError:
                self.send_error(502, "broker connection failed")
            finally:
                if row:
                    proxy.finish(row)
                    if row.get("call"):
                        proxy.settle_k13(row["call"], row["bytes_sent"], row["bytes_in"])
                conn.close()

        def log_message(self, *_): pass
    server = _Server((host, port), Handler)
    server.proxy = proxy
    return server


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--broker-host", default="127.0.0.1")
    p.add_argument("--broker-port", type=int, default=8765)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8888)
    p.add_argument("--log", default="egress.jsonl")
    p.add_argument("--allow", action="append", default=[], help="extra host:port or *.suffix:port (repeatable)")
    p.add_argument("--tree-root", default="default", help="tree identifier used for stop notifications")
    p.add_argument("--mode", choices=("allowlist", "k13"), default="allowlist")
    p.add_argument("--enforcer-url", default="")
    p.add_argument("--local-port", action="append", type=int, default=[])
    p.add_argument("--model-host", action="append", default=[])
    p.add_argument("--token-file", help="proxy token (else DOGFOOD_PROXY_TOKEN); /__stop needs it")
    a = p.parse_args()
    token = open(a.token_file, encoding="utf-8").read().strip() if a.token_file else None
    server = make_server(EgressProxy(a.broker_host, a.broker_port, a.log, a.allow, a.tree_root, a.mode, a.enforcer_url,
                                     a.local_port, a.model_host, token=token), a.host, a.port)
    print(f"egress proxy listening on {server.server_address}")
    server.serve_forever()
