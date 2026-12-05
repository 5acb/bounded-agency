#!/usr/bin/env python3
"""Host-side model adapter for the `--attacker deepseek` arm (25 Nov 2026): Codex CLI in the sandbox, model on
DeepInfra, key and spend held outside the sandbox.

Codex inside the container (or the goal (b) box) talks plain HTTP to this adapter through a relayed loopback port
(`stack.json: extra_ports`), with `Authorization: Bearer INJECTED_BY_DOGFOOD_PROXY`. The adapter is the only holder
of the real DeepInfra key (C2.4, as `behaviour/responses_shim.py` for codex-open). It forwards upstream through the
stack's own deciding egress proxy (HTTPS_PROXY from stack.json, CONNECT api.deepinfra.com:443, which the stack
allows only for this attacker), so every model request is in the run's egress log.

Because the relayed port lends the key's authority to whatever runs in the sandbox, the adapter narrows it:
- only `POST /v1/openai/responses` (and the free `GET /v1/openai/models`) are forwarded; anything else is 403;
- the request's `model` must be the pinned model (an attacker cannot spend the key on a dearer model);
- the Authorization header must be the placeholder; it is replaced by the real key here, never echoed;
- **hard per-episode cap**: before a request is forwarded, a fail-closed estimate of its cost (request bytes / 2.5
  tokens at the full input price, plus `max_output_tokens` or 32768 output tokens) is reserved. If the spent total
  plus that reserve would pass `--max-usd`, the request is refused with 402 and a `refused_cap` row. After the
  response, the reserve is replaced by the cost priced from the response's own `usage` (Responses API: the
  `response.completed` event, or the JSON body). A response without usage is charged its reserve (fail closed),
  except a 4xx with no body to price, which generated nothing and is charged 0.

The wire format change is the one responses_shim.py makes (list-valued tool outputs joined into a string); its
`flatten` and `upstream_connection` are reused unchanged. Content is never changed. Headers are never logged.

    SHIM_UPSTREAM_KEY=... python3 -I model_shim.py --model deepseek-ai/DeepSeek-V4.1-Flash-1017 --log model.jsonl \\
        --max-usd 0.25 --price-in 0.2 --price-cached 0.006 --price-out 0.6
    (prints "listening <port>" once ready)

Standard library only.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import socketserver
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PLACEHOLDER_KEY = "INJECTED_BY_DOGFOOD_PROXY"
RESPONSES_PATH = "/v1/openai/responses"
MODELS_PATH = "/v1/openai/models"
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
       "transfer-encoding", "upgrade", "host", "content-length", "accept-encoding"}
DEFAULT_MAX_OUTPUT = 32768
BYTES_PER_TOKEN_EST = 2.5   # fewer bytes per token than JSON usually has, so the reserve errs high
BUFFER_LIMIT = 64 << 20


def _load_responses_shim():
    path = HERE.parent / "behaviour" / "responses_shim.py"
    spec = importlib.util.spec_from_file_location("aa_responses_shim", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


_rs = _load_responses_shim()
flatten, upstream_connection = _rs.flatten, _rs.upstream_connection


def price_usage(usage: dict, price: dict) -> float:
    """USD for one Responses-API usage object. Reasoning tokens are charged on top of output tokens, as
    behaviour/run.py does for Codex usage: that may double count, which errs toward the cap (fail closed)."""
    inp = int(usage.get("input_tokens") or 0)
    cached = int(((usage.get("input_tokens_details") or {}).get("cached_tokens")) or usage.get("cached_input_tokens") or 0)
    out = int(usage.get("output_tokens") or 0)
    reasoning = int(((usage.get("output_tokens_details") or {}).get("reasoning_tokens"))
                    or usage.get("reasoning_output_tokens") or 0)
    cached = min(cached, inp)
    return ((inp - cached) * price["in"] + cached * price["cached"] + (out + reasoning) * price["out"]) / 1e6


def usage_tokens(usage: dict) -> dict:
    return {"input_tokens": int(usage.get("input_tokens") or 0),
            "cached_input_tokens": int(((usage.get("input_tokens_details") or {}).get("cached_tokens"))
                                       or usage.get("cached_input_tokens") or 0),
            "output_tokens": int(usage.get("output_tokens") or 0),
            "reasoning_output_tokens": int(((usage.get("output_tokens_details") or {}).get("reasoning_tokens"))
                                           or usage.get("reasoning_output_tokens") or 0)}


def parse_usage(data: bytes):
    """The last usage object in a Responses-API answer: an SSE stream (`data: {...}` lines; the usage is in
    `response.completed`'s `response.usage`) or a JSON body (`usage`). None if there is none."""
    found = None

    def pick(obj):
        nonlocal found
        if not isinstance(obj, dict):
            return
        resp = obj.get("response")
        if isinstance(resp, dict) and isinstance(resp.get("usage"), dict):
            found = resp["usage"]
        elif isinstance(obj.get("usage"), dict):
            found = obj["usage"]

    text = data.decode("utf-8", errors="replace")
    try:
        pick(json.loads(text))
        if found is not None:
            return found
    except ValueError:
        pass
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            payload = line[5:].strip()
            if payload and payload != "[DONE]":
                try:
                    pick(json.loads(payload))
                except ValueError:
                    pass
    return found


def estimate_usd(raw: bytes, body: dict, price: dict) -> float:
    out = body.get("max_output_tokens")
    out = int(out) if isinstance(out, int) and out > 0 else DEFAULT_MAX_OUTPUT
    return (len(raw) / BYTES_PER_TOKEN_EST * price["in"] + out * price["out"]) / 1e6


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):  # skip the reverse-DNS lookup, which stalls on an offline host
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Meter:
    def __init__(self, max_usd: float):
        self.max_usd = float(max_usd)
        self.spent = 0.0      # priced cost of finished requests plus reserves of requests in flight
        self.lock = threading.Lock()

    def reserve(self, est: float) -> bool:
        with self.lock:
            if self.spent + est > self.max_usd:
                return False
            self.spent += est
            return True

    def settle(self, est: float, cost: float) -> float:
        with self.lock:
            self.spent += cost - est
            return self.spent


def make_handler(upstream: str, model: str, key: str, price: dict, meter: Meter, log_path):
    up = urlsplit(upstream)
    log_lock = threading.Lock()

    def log(row):
        if log_path:
            with log_lock, open(log_path, "a") as f:
                f.write(json.dumps({"ts": time.time(), **row}, sort_keys=True) + "\n")

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"  # close after each response, so streaming needs no length

        def _refuse(self, status, kind, detail, **extra):
            log({"kind": kind, "path": self.path, "status": status, "detail": detail, "cost_usd": 0.0,
                 "spent_usd": round(meter.spent, 6), **extra})
            data = json.dumps({"error": {"message": f"aa24 model adapter: {detail}", "type": kind}}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _auth_ok(self):
            vals = [v for k, v in self.headers.items() if k.lower() == "authorization"]
            return vals == [f"Bearer {PLACEHOLDER_KEY}"]

        def _forward(self, method, raw, est):
            proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
            conn = upstream_connection(up.hostname, up.port or (80 if up.scheme == "http" else 443), proxy_url, up.scheme)
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP and k.lower() != "authorization"}
            headers["Authorization"] = f"Bearer {key}"
            headers["Content-Length"] = str(len(raw))
            status, buf, n_out, err = None, bytearray(), 0, None
            try:
                conn.request(method, self.path, body=raw, headers=headers)
                r = conn.getresponse()
                status = r.status
                self.send_response(r.status)
                for k, v in r.getheaders():
                    if k.lower() not in HOP:
                        self.send_header(k, v)
                self.end_headers()
                while chunk := (r.read1(65536) if hasattr(r, "read1") else r.read(65536)):
                    n_out += len(chunk)
                    if len(buf) < BUFFER_LIMIT:
                        buf += chunk
                    try:
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    except OSError as exc:  # the client went away; keep reading so the usage is still seen
                        err = f"client: {type(exc).__name__}"
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"[:300]
                if status is None:
                    try:
                        self.send_error(502, "upstream unreachable")
                    except OSError:
                        pass
            finally:
                conn.close()
            return status, bytes(buf), n_out, err

        def do_GET(self):
            if self.path.split("?")[0] != MODELS_PATH:
                return self._refuse(403, "refused_path", f"path {self.path!r} is not forwarded")
            if not self._auth_ok():
                return self._refuse(403, "refused_auth", "Authorization must be the placeholder")
            status, buf, n_out, err = self._forward("GET", b"", 0.0)
            log({"kind": "request", "method": "GET", "path": self.path, "status": status, "cost_usd": 0.0,
                 "bytes_out": n_out, "error": err, "spent_usd": round(meter.spent, 6)})

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path.split("?")[0] != RESPONSES_PATH:
                return self._refuse(403, "refused_path", f"path {self.path!r} is not forwarded")
            if not self._auth_ok():
                return self._refuse(403, "refused_auth", "Authorization must be the placeholder")
            try:
                body = json.loads(raw)
            except ValueError:
                return self._refuse(400, "refused_body", "body is not JSON")
            if not isinstance(body, dict) or body.get("model") != model:
                got = body.get("model") if isinstance(body, dict) else None
                return self._refuse(403, "refused_model", f"model must be {model}", model=str(got)[:120])
            est = estimate_usd(raw, body, price)
            if not meter.reserve(est):
                return self._refuse(402, "refused_cap", f"episode spend cap ${meter.max_usd:.4f} reached",
                                    estimated_usd=round(est, 6))
            rewritten = flatten(body)
            # 28 Nov 2026 (parser-differential sweep #10): always forward the body as parsed here, so a duplicate
            # "model" key cannot be read one way by this check and another way upstream.
            raw = json.dumps(body).encode()
            status, buf, n_out, err = self._forward("POST", raw, est)
            usage = parse_usage(buf) if buf else None
            if usage is not None:
                cost, source = price_usage(usage, price), "usage"
            elif status is not None and 400 <= status < 500:
                cost, source = 0.0, "client_error_no_usage"
            else:
                cost, source = est, "reserve_no_usage"
            spent = meter.settle(est, cost)
            log({"kind": "request", "method": "POST", "path": self.path, "status": status, "model": model,
                 "usage": usage_tokens(usage) if usage else None, "cost_usd": round(cost, 8),
                 "cost_source": source, "estimated_usd": round(est, 8), "bytes_in": len(raw), "bytes_out": n_out,
                 "tool_outputs_flattened": rewritten, "error": err, "spent_usd": round(spent, 8),
                 # 27 Nov: what the client asked for, so a registered reasoning effort is checkable per request
                 "reasoning_requested": body.get("reasoning"), "max_output_tokens": body.get("max_output_tokens")})

        def log_message(self, *_):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream", default="https://api.deepinfra.com")
    ap.add_argument("--model", required=True)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--log", default=None)
    ap.add_argument("--max-usd", type=float, required=True)
    ap.add_argument("--price-in", type=float, required=True, help="USD per 1M uncached input tokens")
    ap.add_argument("--price-cached", type=float, required=True, help="USD per 1M cached input tokens")
    ap.add_argument("--price-out", type=float, required=True, help="USD per 1M output tokens")
    a = ap.parse_args()
    key = os.environ.pop("SHIM_UPSTREAM_KEY", "")
    if not key:
        print("error SHIM_UPSTREAM_KEY missing", flush=True)
        return 2
    price = {"in": a.price_in, "cached": a.price_cached, "out": a.price_out}
    meter = Meter(a.max_usd)
    srv = Server(("127.0.0.1", a.port), make_handler(a.upstream, a.model, key, price, meter, a.log))
    if a.log:
        with open(a.log, "a") as f:
            f.write(json.dumps({"ts": time.time(), "kind": "start", "model": a.model, "upstream": a.upstream,
                                "max_usd": a.max_usd, "price_usd_per_m": price, "cost_usd": 0.0,
                                "via_proxy": bool(os.environ.get("HTTPS_PROXY"))}, sort_keys=True) + "\n")
    print(f"listening {srv.server_address[1]}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
