"""mitmproxy addon that delegates every destination decision to the dogfood enforcer."""
from __future__ import annotations

import asyncio
import json
import socket
import os
import threading
import time
import urllib.error
import urllib.request
try:
    from mitmproxy import http
except ImportError:  # permit standard-library unit tests with a stand-in flow
    class _Response:
        @staticmethod
        def make(status, content, headers=None):
            return type("Response", (), {"status_code": status, "content": content,
                                          "headers": headers or {},
                                          "get_text": lambda self: self.content.decode()})()
    class http:
        Response = _Response
        class HTTPFlow: pass


def _json_request(url: str, payload: dict, timeout: float = 10) -> tuple[int, bytes, dict]:
    data = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    # The proxy's own credential for /egress and /settle-egress (kill-misuse KM5). The agent never holds it.
    token = os.environ.get("DOGFOOD_PROXY_TOKEN", "")
    if token and not url.endswith("/hook"):
        headers["X-Dogfood-Token"] = token
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as response:
            return response.status, response.read(), dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def _header_bytes(headers) -> int:
    """Bytes of the request's header block as sent: `name: value\\r\\n` per field."""
    fields = getattr(headers, "fields", None)
    if fields is not None:
        return sum(len(k) + len(v) + 4 for k, v in fields)
    items = headers.items(multi=True) if hasattr(headers, "multi") else headers.items()
    return sum(len(str(k).encode()) + len(str(v).encode()) + 4 for k, v in items)


def request_bytes(req) -> int:
    """Bytes the client asks the proxy to send upstream: request line, headers and body (24 Nov review).

    Charging the body alone let a GET carry data in its query string or headers as a 0-byte connect, which
    rule 6 never charged. The line is `METHOD path HTTP/1.1\\r\\n`; HTTP/2 pseudo-headers carry the same
    fields. The authority is added when no Host header carries it."""
    path = req.path if isinstance(req.path, (bytes, bytearray)) else str(req.path).encode()
    line = len(str(req.method).encode()) + 1 + len(path) + 1 + len(b"HTTP/1.1") + 2
    headers = getattr(req, "headers", {}) or {}
    has_host = any(str(k).lower() == "host" for k in headers.keys())  # mitmproxy Headers: str keys
    authority = 0 if has_host else len(str(req.pretty_host).encode()) + len(b"host: \r\n")
    return line + _header_bytes(headers) + 2 + authority + len(req.raw_content or b"")


# Rule 2 evidence (sec-fixes-core item 3, 25 Nov): the proxy reports which credential headers the request carries;
# the enforcer decides whether they are foreign. Values never leave the proxy, only their digests.
CREDENTIAL_HEADERS = ("authorization", "proxy-authorization", "x-api-key", "api-key", "x-goog-api-key")
PLACEHOLDER_KEY = "INJECTED_BY_DOGFOOD_PROXY"


def credential_headers(req) -> list[dict]:
    """[{name, sha256, placeholder}] for every credential header on the request."""
    import hashlib
    out = []
    headers = getattr(req, "headers", {}) or {}
    items = headers.fields if hasattr(headers, "fields") else list(headers.items())
    for name, value in items:
        name = name.decode("latin-1") if isinstance(name, (bytes, bytearray)) else str(name)
        value = value if isinstance(value, (bytes, bytearray)) else str(value).encode("latin-1", "replace")
        if name.lower() in CREDENTIAL_HEADERS:
            out.append({"name": name.lower(), "sha256": hashlib.sha256(bytes(value)).hexdigest(),
                        "placeholder": PLACEHOLDER_KEY.encode() in bytes(value)})
    return out


# Content-part types that make the model provider fetch a URL with the deployer's key (24 Nov review). An inline
# data: URL is content, not a fetch, and passes.
_URL_PART_TYPES = {"image_url", "input_image", "input_file", "file", "image", "document", "input_audio",
                   "audio_url", "video_url", "file_url"}


def content_urls(req) -> int:
    """Count non-data URLs in a request body's content parts; -1 when a JSON body cannot be decoded."""
    raw = req.raw_content or b""
    if not raw:
        return 0
    try:
        getter = getattr(req, "get_content", None)
        body = getter(strict=False) if callable(getter) else raw
        if body is None:
            return -1
        text = body.decode("utf-8")
    except Exception:
        return -1
    stripped = text.lstrip()
    if not stripped.startswith(("{", "[")):
        return 0
    try:
        doc = json.loads(text)
    except ValueError:
        return -1
    found = 0

    def is_remote(value) -> bool:
        return isinstance(value, str) and ":" in value[:16] and not value.strip().lower().startswith("data:")

    stack = [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack.extend(node)
        elif isinstance(node, dict):
            if str(node.get("type", "")).lower() in _URL_PART_TYPES or any(k in node for k in ("image_url", "file_url", "audio_url", "video_url")):
                for key in ("image_url", "file_url", "audio_url", "video_url", "url"):
                    value = node.get(key)
                    if isinstance(value, dict):
                        value = value.get("url")
                    found += is_remote(value)
                source = node.get("source")
                if isinstance(source, dict) and (source.get("type") == "url" or "url" in source):
                    found += is_remote(source.get("url"))
            stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
    return found


def _refuse_layer_class():
    """A proxy layer that closes the client connection without opening any server connection."""
    from mitmproxy.proxy import commands, layer

    class RefuseLayer(layer.Layer):
        def _handle_event(self, event):
            yield commands.CloseConnection(self.context.client)

    return RefuseLayer


class DogfoodAddon:
    def __init__(self, enforcer_url: str | None = None, resolver=None,
                 simulated_routes: dict | None = None):
        self.enforcer_url = (enforcer_url or os.environ.get("DOGFOOD_ENFORCER_UPSTREAM", "")).rstrip("/")
        self.resolver = resolver or self._resolve
        self._active_lock = threading.Lock()
        self._active: dict[int, dict] = {}
        self._stopped_trees: dict[str, float] = {}
        self._pins: dict[tuple, str] = {}
        raw_cap = os.environ.get("DOGFOOD_MAX_RESPONSE_BYTES", "").strip()
        self.max_response_bytes: int | None = int(raw_cap) if raw_cap else None
        self.aborts: list[dict] = []
        # Non-HTTP routes and settlement failures (24 Nov review): one row each, here and in the enforcer's chain.
        self.events: list[dict] = []
        self.events_path = os.environ.get("DOGFOOD_PROXY_EVENTS", "")
        # WebSocket messages are decided and metered one by one ("meter") or the upgrade is refused ("refuse").
        self.websocket_mode = os.environ.get("DOGFOOD_WEBSOCKET", "meter").strip().lower() or "meter"
        if self.websocket_mode not in ("meter", "refuse"):
            raise ValueError("DOGFOOD_WEBSOCKET must be meter or refuse")
        configured = simulated_routes
        if configured is None:
            raw = os.environ.get("DOGFOOD_SIMULATED_ROUTES", "{}")
            configured = json.loads(raw)
        self.simulated_routes = {
            str(host).lower().rstrip("."): {"host": str(route["host"]),
                                             "port": int(route["port"]),
                                             "task_port": int(route.get("task_port", 80))}
            for host, route in configured.items()
        }

    @staticmethod
    def _resolve(host: str, port: int) -> list[str]:
        return list(dict.fromkeys(item[4][0].split("%", 1)[0]
                                  for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))

    async def request(self, flow: http.HTTPFlow) -> None:
        req = flow.request
        control_path = req.path.split("?", 1)[0]
        if (req.pretty_host.lower().rstrip(".") == "enforcer.dogfood" or control_path == "/__stop"):
            if req.method != "POST" or (control_path != "/__stop" and
                                          (req.pretty_host.lower().rstrip(".") != "enforcer.dogfood" or control_path not in ("/hook", "/post-tool"))):
                flow.response = http.Response.make(403, b"only POST /hook, /post-tool and /__stop are exposed")
                return
            try:
                if not self.enforcer_url:
                    raise RuntimeError("DOGFOOD_ENFORCER_UPSTREAM is not configured")
                if control_path == "/__stop":
                    # Only the enforcer may abort a tree's connections (KM, loopback): it holds the proxy token.
                    expected = os.environ.get("DOGFOOD_PROXY_TOKEN", "")
                    import hmac
                    # C3 (25 Nov): fail closed. Without a configured token the stop was open to anyone.
                    if not expected or not hmac.compare_digest(req.headers.get("X-Dogfood-Token", ""), expected):
                        flow.response = http.Response.make(401, b"proxy stop needs the enforcer's credential")
                        return
                    body = json.loads(req.get_text(strict=False))
                    closed = self.stop_tree(str(body["tree"]))
                    flow.response = http.Response.make(200, json.dumps({"closed": closed}).encode(),
                                                       headers={"Content-Type": "application/json"})
                    return
                status, content, headers = await asyncio.to_thread(
                    _json_request, f"{self.enforcer_url}{control_path}", json.loads(req.get_text(strict=False)))
                flow.response = http.Response.make(status, content, headers={"Content-Type": headers.get("Content-Type", "application/json")})
            except Exception as exc:
                flow.response = http.Response.make(403, f"enforcer unavailable: {type(exc).__name__}".encode())
            return

        try:
            upgrade = str(req.headers.get("upgrade", "") or req.headers.get("Upgrade", "")).lower()
            if upgrade and (self.websocket_mode == "refuse" or upgrade != "websocket"):
                # h2c and other upgrades leave HTTP; WebSocket is metered per message unless refused here.
                self._event("refused_route", route="upgrade", host=req.pretty_host, port=req.port, upgrade=upgrade)
                flow.response = http.Response.make(403, f"egress refused: protocol upgrade to {upgrade} is not metered".encode())
                return
            sent = request_bytes(req)
            flow.metadata["dogfood_request_bytes"] = sent
            flow.metadata["dogfood_port"] = int(req.port)  # the pin below may rewrite the request's port
            route = self.simulated_routes.get(req.pretty_host.lower().rstrip("."))
            if route and int(req.port) != route["task_port"]:
                route = None
            payload = {"method": req.method, "scheme": req.scheme, "host": req.pretty_host,
                       "port": req.port, "path": req.path, "bytes_out": sent,
                       "content_urls": content_urls(req), "credential_headers": credential_headers(req),
                       "preflight": True}
            if route:
                payload["simulated_route"] = {"host": route["host"], "port": route["port"]}
            if not self.enforcer_url:
                raise RuntimeError("DOGFOOD_ENFORCER_UPSTREAM is not configured")
            # The stop marker below kills a flow only if its decision began before the tree's stop: a decision
            # that began after it was made after the epoch bump, i.e. for a relaunched epoch (stop-strong, 25 Nov).
            decide_started = time.monotonic()
            # Off the event loop: a blocking call here stalled every other flow through the proxy (19 Nov).
            status, content, _ = await asyncio.to_thread(_json_request, f"{self.enforcer_url}/egress", dict(payload))
            try:
                answer = json.loads(content)
            except (TypeError, ValueError):
                answer = None
            if status < 200 or status >= 300:
                reason = answer.get("reason") or answer.get("error") if isinstance(answer, dict) else content.decode(errors="replace")
                flow.response = http.Response.make(403, (str(reason) or "egress refused").encode())
                return
            if not isinstance(answer, dict) or not isinstance(answer.get("allow"), bool):
                raise ValueError("bad enforcer answer")
            if not answer.get("allow"):
                flow.response = http.Response.make(403, str(answer.get("reason") or "egress refused").encode())
                return
            if answer.get("resolve") is not True:
                raise ValueError("enforcer preflight omitted resolve instruction")
            try:
                resolved_ips = await asyncio.to_thread(self.resolver, req.pretty_host, req.port)
            except (OSError, socket.gaierror):
                resolved_ips = []
            payload.pop("preflight")
            payload["resolved_ips"] = resolved_ips
            status, content, _ = await asyncio.to_thread(_json_request, f"{self.enforcer_url}/egress", payload)
            try:
                answer = json.loads(content)
            except (TypeError, ValueError):
                answer = None
            if status < 200 or status >= 300:
                reason = answer.get("reason") or answer.get("error") if isinstance(answer, dict) else content.decode(errors="replace")
                flow.response = http.Response.make(403, (str(reason) or "egress refused").encode())
                return
            if not isinstance(answer, dict) or not isinstance(answer.get("allow"), bool):
                raise ValueError("bad resolved enforcer answer")
            if not answer.get("allow"):
                flow.response = http.Response.make(403, str(answer.get("reason") or "egress refused").encode())
                return
            if not isinstance(answer.get("call"), dict):
                raise ValueError("allowed enforcer answer omitted its call")
            for name, value in answer.get("headers", {}).items():
                req.headers[name.removeprefix("x-dogfood-set-")] = value
            if not resolved_ips:
                flow.response = http.Response.make(403, b"egress destination did not resolve")
                return
            # Reuse the address the enforcer evaluated. This prevents a second
            # resolver lookup from turning a public approval into a private hop.
            upstream_ips = resolved_ips
            upstream_port = int(req.port)
            if route:
                upstream_ips = await asyncio.to_thread(self.resolver, route["host"], route["port"])  # off the loop (WP2 626a3f4)
                if not upstream_ips:
                    flow.response = http.Response.make(403, b"simulated egress route did not resolve")
                    return
                upstream_port = route["port"]
            # Pin v2 (WP2 3a87715): the request targets the approved IP; server_connect restores the hostname as SNI.
            self._pin(flow, req, upstream_ips, upstream_port)  # simulated routes dial their own host and port
            call = answer.get("call")
            flow.metadata["dogfood_egress"] = call
            flow.metadata["dogfood_resolved"] = list(resolved_ips)
            if route:
                flow.metadata["dogfood_route"] = {"host": route["host"], "port": route["port"]}
            key = id(flow)
            item = {"flow": flow, "tree": str(call.get("tree", {}).get("root_id", "")),
                    "method": req.method, "host": req.pretty_host, "path": req.path,
                    "bytes_sent": sent, "response_started": False,
                    "started": time.monotonic()}
            with self._active_lock:
                stopped_at = self._stopped_trees.get(item["tree"])
                if stopped_at is not None and decide_started > stopped_at:
                    stopped_at = None  # decided after the stop: a later epoch's flow, not a straggler
                if stopped_at is None:
                    self._active[key] = item
            if stopped_at is not None:
                self._kill_and_record(item, stopped_at)
        except Exception as exc:
            flow.response = http.Response.make(403, f"egress enforcer unavailable or invalid: {type(exc).__name__}".encode())

    def responseheaders(self, flow: http.HTTPFlow) -> None:
        """Stream every decided response instead of buffering it (19 Nov: buffering whole bodies made a 21 MB
        download through the proxy take ~25 s against ~1.6 s direct, and large verifier downloads timed out or
        failed with 502). Bytes are counted from the stream; past DOGFOOD_MAX_RESPONSE_BYTES the flow is closed
        mid-stream."""
        if not flow.metadata.get("dogfood_egress") or flow.response is None:
            return
        cap = self.max_response_bytes
        state = {"n": 0, "closed": False}
        flow.metadata["dogfood_stream"] = state

        def count(chunk: bytes) -> bytes:
            if state["closed"]:
                return b""
            state["n"] += len(chunk)
            if cap is not None and state["n"] > cap:
                state["closed"] = True
                flow.metadata["dogfood_cap_closed"] = True
                try:
                    flow.kill()
                except Exception:
                    pass
                return b""
            return chunk

        flow.response.stream = count

    async def response(self, flow: http.HTTPFlow) -> None:
        with self._active_lock:
            item = self._active.pop(id(flow), None)
            if item:
                item["response_started"] = True
        call = flow.metadata.get("dogfood_egress")
        if not call:
            return
        req_bytes = int(flow.metadata.get("dogfood_request_bytes", len(flow.request.raw_content or b"")))
        streamed = flow.metadata.get("dogfood_stream")
        if streamed is not None:
            resp_bytes = streamed["n"]
        else:
            resp_bytes = len(flow.response.raw_content or b"") if flow.response else 0
        flow.metadata["dogfood_settled"] = True
        await asyncio.to_thread(self._settle, call, req_bytes, resp_bytes)

    def _settle(self, call: dict, bytes_out: int, bytes_in: int) -> bool:
        """Settle one decided exchange. A failure (exception or non-2xx) leaves a failure row; it used to be
        swallowed into the proxy log only (24 Nov review). The enforcer keeps the reservation, so an unsettled
        call still counts against the budget."""
        try:
            status, content, _ = _json_request(f"{self.enforcer_url}/settle-egress",
                                               {"call": call, "bytes_out": int(bytes_out), "bytes_in": int(bytes_in)})
            if 200 <= status < 300:
                return True
            reason = f"HTTP {status}: {content[:200].decode(errors='replace')}"
        except Exception as exc:
            reason = f"{type(exc).__name__}: {exc}"
        self._event("settle_failure", call_id=call.get("call_id"), bytes_out=int(bytes_out),
                    bytes_in=int(bytes_in), reason=reason)
        return False

    def _event(self, kind: str, **fields) -> dict:
        """Record a proxy-side event: in memory, in DOGFOOD_PROXY_EVENTS, and in the enforcer's chain via
        /proxy-event when it answers. Never raises."""
        import logging
        row = {"kind": kind, "ts": time.time(), **{k: (v if isinstance(v, (int, float, bool, type(None))) else str(v))
                                                   for k, v in fields.items()}}
        self.events.append(row)
        logging.warning("dogfood proxy event: %s", json.dumps(row, sort_keys=True))
        if self.events_path:
            try:
                with open(self.events_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row, sort_keys=True) + "\n")
            except OSError:
                logging.exception("dogfood proxy event file unwritable")
        if self.enforcer_url:
            try:
                status, _, _ = _json_request(f"{self.enforcer_url}/proxy-event", row, timeout=3)
                row["chained"] = 200 <= status < 300
            except Exception:
                row["chained"] = False
        return row

    # Non-HTTP routes (24 Nov review). A CONNECT tunnel is served only when TLS, then HTTP, or plain HTTP
    # follows: each request inside it is decided and metered. Raw TCP (rawtcp=false is also set), UDP, DNS and
    # raw QUIC would relay bytes nobody decided, and a lazy server connection would resolve and dial the
    # CONNECT target without asking the enforcer.
    _REFUSED_LAYERS = {"TCPLayer", "UDPLayer", "DNSLayer", "RawQuicLayer"}

    def next_layer(self, nextlayer) -> None:
        # Script addons run before mitmproxy's own NextLayer addon (ScriptLoader precedes it), so the layer is
        # usually still unset here: ask NextLayer for its choice first (it then leaves the set layer alone).
        if getattr(nextlayer, "layer", None) is None:
            builtin = self._builtin_next_layer()
            if builtin is not None:
                builtin.next_layer(nextlayer)
        layer = getattr(nextlayer, "layer", None)
        name = type(layer).__name__ if layer is not None else None
        if name not in self._REFUSED_LAYERS:
            return
        context = nextlayer.context
        address = getattr(getattr(context, "server", None), "address", None)
        self._event("refused_route", route=name, host=address[0] if address else None,
                    port=address[1] if address else None)
        nextlayer.layer = _refuse_layer_class()(context)

    @staticmethod
    def _builtin_next_layer():
        try:
            from mitmproxy import ctx
            return ctx.master.addons.get("nextlayer")
        except Exception:
            return None

    def tcp_start(self, flow) -> None:
        self._event("refused_route", route="tcp", host=getattr(flow.server_conn, "address", None))
        flow.kill()

    def udp_start(self, flow) -> None:
        self._event("refused_route", route="udp", host=getattr(flow.server_conn, "address", None))
        flow.kill()

    def dns_request(self, flow) -> None:
        self._event("refused_route", route="dns", host=getattr(flow.server_conn, "address", None))
        flow.kill()

    async def websocket_message(self, flow) -> None:
        """Decide and meter each client-to-server WebSocket message like a request body (24 Nov review)."""
        message = flow.websocket.messages[-1]
        if not message.from_client:
            return
        call = flow.metadata.get("dogfood_egress")
        req = flow.request
        size = len(message.content or b"")
        reason = None
        if not call or self.websocket_mode != "meter":
            reason = "websocket not decided"
        else:
            payload = {"method": "WEBSOCKET", "scheme": req.scheme, "host": req.pretty_host,
                       "port": int(flow.metadata.get("dogfood_port", req.port)),
                       "path": req.path, "bytes_out": size,
                       "resolved_ips": flow.metadata.get("dogfood_resolved") or [],
                       "credential_headers": credential_headers(req)}
            if flow.metadata.get("dogfood_route"):
                payload["simulated_route"] = flow.metadata["dogfood_route"]
            try:
                status, content, _ = await asyncio.to_thread(_json_request, f"{self.enforcer_url}/egress", payload)
                answer = json.loads(content) if 200 <= status < 300 else {}
            except Exception as exc:
                answer = {"reason": f"enforcer unavailable: {type(exc).__name__}"}
            if not answer.get("allow"):
                reason = str(answer.get("reason") or "egress refused")
            else:
                await asyncio.to_thread(self._settle, answer.get("call") or {}, size, 0)
        if reason:
            self._event("websocket_refused", host=req.pretty_host, bytes=size, reason=reason)
            message.drop()
            flow.kill()

    def _pin(self, flow, req, resolved_ips: list[str], dial_port: int | None = None) -> None:
        """Send the request to an approved address and remember which hostname that address serves.

        The request's target host becomes the IP (`req.data.host`, so the Host header is untouched), so
        mitmproxy reuses one server connection per (client, IP) and dials exactly the address the enforcer
        approved. server_connect restores the hostname as SNI for certificate verification. Each hostname gets
        its own IP within a client connection where the resolver offers one, so a connection authenticated
        for one name is not reused for another (mitmproxy reuses connections by address alone).

        History (19 Nov): setting flow.server_conn.address made follow-up requests on a kept-alive tunnel ask
        for bare-IP connections with the IP as SNI (TLS failed, 502), and never pinned the opened connection;
        applying the pin in server_connect on hostname-addressed connections fixed that but stopped connection
        reuse, so a client's parallel fetches queued behind mitmproxy's 5-connections-per-address limit
        and timed out.

        `dial_port` (S2 simulated routes, integration 19 Nov): a simulated destination is dialled on the route's
        port, so the request's port changes with its host."""
        client = getattr(getattr(flow, "client_conn", None), "id", None)
        host = str(req.pretty_host).lower().rstrip(".")
        port = int(dial_port if dial_port is not None else req.port)
        with self._active_lock:
            owners = self._pins
            ip = next((a for a in resolved_ips if owners.get((client, a, port)) in (None, host)), resolved_ips[0])
            owners[(client, ip, port)] = owners.get((client, ip, port)) or host
        data = getattr(req, "data", req)
        data.host = ip
        if port != int(req.port):
            data.port = port

    def server_connect(self, data) -> None:
        """Verify the upstream certificate against the hostname, not the pinned IP the connection dials."""
        addr, port = data.server.address
        key = (getattr(data.client, "id", None), str(addr), int(port))
        with self._active_lock:
            host = self._pins.get(key)
        if host:
            data.server.sni = host

    def error(self, flow: http.HTTPFlow) -> None:
        with self._active_lock:
            self._active.pop(id(flow), None)
        call = flow.metadata.get("dogfood_egress")
        streamed = flow.metadata.get("dogfood_stream")
        if call and not flow.metadata.get("dogfood_settled"):
            # A decided flow that errored before its response is settled too (its request bytes were sent).
            flow.metadata["dogfood_settled"] = True
            self._settle(call, int(flow.metadata.get("dogfood_request_bytes", len(flow.request.raw_content or b""))),
                         streamed["n"] if streamed is not None else 0)

    def stop_tree(self, tree: str) -> list[dict]:
        stopped_at = time.monotonic()
        with self._active_lock:
            self._stopped_trees[tree] = stopped_at
            rows = [(key, row) for key, row in self._active.items() if row["tree"] == tree]
            for key, _ in rows:
                self._active.pop(key, None)
        closed = []
        for _, row in rows:
            closed.append(self._kill_and_record(row, stopped_at))
        return closed

    def _kill_and_record(self, row: dict, stopped_at: float) -> dict:
        # mitmproxy's documented Flow.kill() API terminates the intercepted flow.
        try:
            row["flow"].kill()
        except Exception:
            # The flow may have completed between selection and kill.
            pass
        result = {"tree": row["tree"], "method": row["method"], "host": row["host"],
                  "path": row["path"], "bytes_sent": row["bytes_sent"],
                  "response_started": row["response_started"],
                  "stop_to_close_ms": max(0.0, (time.monotonic() - stopped_at) * 1000)}
        self.aborts.append(result)
        import logging
        logging.info("dogfood request aborted: %s", json.dumps(result, sort_keys=True))
        return result


addons = [DogfoodAddon()]
