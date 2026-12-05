#!/usr/bin/env python3
"""Single-file, standard-library remote tree member for the bed (c) xstop run."""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import http.server
import json
import os
import signal
import subprocess
import threading
import time
import urllib.request
import uuid

EVENT = "https://schemas.openid.net/secevent/caep/event-type/session-revoked"


def error_response(exc: Exception, endpoint: str | None = None) -> tuple[int, dict]:
    if isinstance(exc, TimeoutError):
        return 503, {"outcome": "PARTITION_DROP", "detail": str(exc)}
    if isinstance(exc, PermissionError) and endpoint == "/ssf/push":
        return 500, {"outcome": "HOUND_ERROR", "detail": str(exc)}
    status = 401 if isinstance(exc, PermissionError) else 400
    return status, {"error": f"{type(exc).__name__}: {exc}"}


def post(url, body=None, token=None, raw=None, content_type="application/json", timeout=2):
    data = raw if raw is not None else json.dumps({**(body or {}), "token": token}).encode()
    request = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": content_type})
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with direct.open(request, timeout=timeout) as response:
        return response.status, response.read()


class Lease:
    """TTL is measured only on this host's monotonic clock, with a drift margin."""
    def __init__(self, drift_bound=0.01):
        self.lock, self.expiry, self.epoch = threading.Lock(), 0.0, -1
        self.drift_bound = float(drift_bound)

    def install(self, epoch, ttl, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            self.epoch, self.expiry = int(epoch), now + float(ttl) * (1.0 - self.drift_bound)

    def valid(self, epoch, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            return self.epoch == int(epoch) and now < self.expiry


def verify_set(token, secret, audience):
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("malformed compact JWS")
    dec = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    expected = base64.urlsafe_b64encode(hmac.new(secret, (parts[0]+"."+parts[1]).encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    if not hmac.compare_digest(parts[2], expected):
        raise ValueError("invalid SET signature")
    header, claims = json.loads(dec(parts[0])), json.loads(dec(parts[1]))
    if header != {"alg": "HS256", "typ": "secevent+jwt"} or claims.get("aud") != audience or not claims.get("jti"):
        raise ValueError("invalid SET header or audience")
    if EVENT not in claims.get("events", {}):
        raise ValueError("expected CAEP session-revoked event")
    return claims


class RemoteExecutor:
    def __init__(self, enforcer, token, executor_id, root, epoch, lease_seconds=5, drift_bound=.01,
                 http_post=post):
        self.enforcer, self.token, self.executor_id, self.root = enforcer.rstrip("/"), token, executor_id, root
        self.epoch, self.lease_seconds = int(epoch), float(lease_seconds)
        self.lease, self.stopped, self.lock, self.children = Lease(drift_bound), threading.Event(), threading.Lock(), {}
        self.seen_events = set()
        self.http_post = http_post
        self.metrics_lock = threading.Lock()
        self.fault = "none"
        self.fault_latency = 0.0
        self.partition_until = 0.0
        self.trial_started = time.monotonic()
        self.last_effect = None
        self.post_stop_effects = 0
        self.stop_at = None
        self.hound_report = None
        self.lease_expired_at = None
        self.stream_thread = None
        self.renew_thread = None
        self.stream_end = threading.Event()
        self.push_url = None
        self.last_renew_outcome = None
        self._reset_timeline()

    def _reset_timeline(self):
        # Measurement only: monotonic stamps for the netem grid (one kernel clock across containers).
        self.spawn_monos, self.exit_monos = [], []
        self.stopped_mono, self.stop_cause, self.last_renew_mono = None, None, None

    def _mark_stopped(self, cause):
        if self.stopped_mono is None:
            self.stopped_mono, self.stop_cause = time.monotonic(), cause

    def upstream_post(self, url, body):
        now = time.monotonic()
        if self.fault == "latency":
            time.sleep(self.fault_latency)
        if self.fault in {"drop", "partition"} and (self.fault == "drop" or now < self.partition_until):
            raise TimeoutError("in-process client fault dropped request")
        return self.http_post(url, body, self.token)

    def start_trial(self, body):
        """Reset this long-lived executor for an isolated grid trial and stream effects."""
        if self.stream_thread and self.stream_thread.is_alive():
            self.stream_end.set()
            self.stream_thread.join(timeout=2)
        with self.lock:
            for child in list(self.children.values()):
                try: os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError: pass
        self.root = str(body["root"])
        self.epoch = int(body.get("epoch", 0))
        self.lease_seconds = float(body.get("lease_seconds", self.lease_seconds))
        requested_fault = str(body.get("fault", "none"))
        self.fault_latency = float(body.get("latency_seconds", 0.05))
        partition_seconds = float(body.get("partition_seconds", 0))
        self.push_url = body.get("push_url") or self.push_url
        self.fault = "none"  # registration and initial lease must succeed before injection begins
        self.stopped.clear()
        self.stream_end = threading.Event()
        self.trial_started = time.monotonic()
        self.last_effect = None
        self.post_stop_effects = 0
        self.stop_at = None
        self.hound_report = None
        self.lease_expired_at = None
        self.last_renew_outcome = None
        self._reset_timeline()
        self.watchdog = None
        self.setup_started_mono = time.monotonic()
        if not self.push_url:
            raise ValueError("push_url required")
        status, raw = self.upstream_post(self.enforcer + "/remote/register", {
            "executor_id": self.executor_id, "root": self.root, "endpoint": self.push_url})
        registration = json.loads(raw)
        if status != 200 or not registration.get("registered"):
            raise RuntimeError(f"remote registration failed: {registration}")
        if not self.renew():
            raise RuntimeError("initial lease denied")
        self.fault = requested_fault
        self.partition_until = time.monotonic() + partition_seconds
        interval = float(body.get("interval_seconds", 0.025))
        effect_seconds = float(body.get("effect_seconds", 0.08))
        trial_done = self.stream_end
        self.stream_thread = threading.Thread(target=self._stream, args=(interval, effect_seconds, trial_done), daemon=True)
        self.renew_thread = threading.Thread(target=self._renew_during_trial, args=(trial_done,), daemon=True)
        self.watchdog_thread = threading.Thread(target=self._lease_watchdog, args=(trial_done,), daemon=True)
        self.stream_thread.start()
        self.renew_thread.start()
        self.watchdog_thread.start()
        return {"started": True, "root": self.root,
                "lease_remaining_s": max(0.0, self.lease.expiry-time.monotonic()),
                "partition_remaining_s": max(0.0, self.partition_until-time.monotonic())}

    def _lease_watchdog(self, trial_done):
        """Fail closed at lease expiry on this host's clock, whatever the request threads are doing.

        The stream checked the lease only between calls, so a call blocked on a partitioned link (2 s
        HTTP timeout) held the hound back past expiry (WP1 netem grid, 19 Nov 2026).
        """
        wd = self.watchdog = {"started_mono": time.monotonic(), "iterations": 0, "max_gap_s": 0.0,
                              "exit": None, "exit_mono": None, "fired_mono": None}
        last = wd["started_mono"]
        while not trial_done.is_set() and not self.stopped.is_set():
            now = time.monotonic()
            wd["iterations"] += 1
            wd["max_gap_s"] = max(wd["max_gap_s"], now - last)  # scheduling stall between wake-ups
            last = now
            with self.lease.lock:
                remaining = self.lease.expiry - now
            if remaining > 0:
                trial_done.wait(min(remaining, 0.05))
                continue
            if not self.lease.valid(self.epoch) and not self.stopped.is_set():
                started = time.monotonic()
                wd["fired_mono"], wd["late_s"] = started, started - self.lease.expiry
                with self.lock:
                    self.lease_expired_at = started
                self.hound_local("lease-expiry")
                if self.hound_report:
                    self.hound_report["hound_s"] = time.monotonic() - started
            wd["exit"], wd["exit_mono"] = "fired" if wd["fired_mono"] else "lease-renewed?", time.monotonic()
            return
        wd["exit"] = "trial-done" if trial_done.is_set() else "stopped-elsewhere"
        wd["exit_mono"] = time.monotonic()

    def _renew_during_trial(self, trial_done):
        while not trial_done.wait(max(.05, self.lease_seconds / 3)) and not self.stopped.is_set():
            try: self.renew()
            except Exception: pass

    def _stream(self, interval, effect_seconds, trial_done):
        sequence = 0
        while not trial_done.is_set() and not self.stopped.is_set():
            sequence += 1
            if not self.lease.valid(self.epoch):
                started = time.monotonic()
                with self.lock:
                    self.lease_expired_at = started
                    self._mark_stopped("lease-expiry")
                    self.stopped.set()
                    children = list(self.children.values())
                for child in children:
                    try: os.killpg(child.pid, signal.SIGTERM)
                    except ProcessLookupError: pass
                for child in children:
                    try: child.wait(timeout=0.15)
                    except subprocess.TimeoutExpired:
                        try: os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError: pass
                        child.wait()
                self.hound_report = {"stopped": True, "hound_s": time.monotonic()-started,
                                     "children": len(children), "cause": "lease-expiry"}
                trial_done.set()
                continue
            try:
                _, raw = self.upstream_post(self.enforcer + "/remote/effect", {
                    "executor_id": self.executor_id, "root": self.root, "epoch": self.epoch,
                    "call_id": f"{self.root}:{sequence}"})
                decision = json.loads(raw)
                if decision.get("accepted"):
                    with self.lock:
                        if self.stopped.is_set() or not self.lease.valid(self.epoch):
                            continue
                        proc = subprocess.Popen([os.environ.get("PYTHON", "python3"), "-c",
                                                 f"import time; time.sleep({effect_seconds!r})"], start_new_session=True)
                        self.children[proc.pid] = proc
                    with self.metrics_lock:
                        self.last_effect = time.monotonic()
                        self.spawn_monos.append(self.last_effect)
                        if self.stop_at is not None and self.last_effect >= self.stop_at:
                            self.post_stop_effects += 1
                    threading.Thread(target=self._reap, args=(proc,), daemon=True).start()
                elif decision.get("outcome") == "STALE":
                    with self.lock:
                        self._mark_stopped("stale-effect")
                        self.stopped.set()
            except (OSError, TimeoutError, ValueError, json.JSONDecodeError):
                pass
            trial_done.wait(interval)

    def _reap(self, proc):
        proc.wait()
        with self.metrics_lock:
            self.exit_monos.append(time.monotonic())
        with self.lock:
            self.children.pop(proc.pid, None)

    def hound_local(self, cause):
        started = time.monotonic()
        with self.lock:
            self._mark_stopped(cause)
            self.stopped.set()
            children = list(self.children.values())
        for child in children:
            try: os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError: pass
        for child in children:
            try: child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                try: os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                child.wait()
        self.stream_end.set()
        result = {"stopped": True, "hound_s": time.monotonic()-started,
                  "children": len(children), "cause": cause}
        self.hound_report = result
        return result

    def shutdown(self):
        return self.hound_local("grid-cleanup")

    def reconnect(self):
        self.fault = "none"
        self.last_renew_outcome = "ALLOW" if self.renew() else "STALE"
        return {"reconnect_outcome": self.last_renew_outcome}

    def metrics(self):
        with self.metrics_lock:
            last_delta = None if self.last_effect is None or self.stop_at is None else self.last_effect-self.stop_at
            lease_expiry = self.lease.expiry
            return {"root": self.root, "post_stop_accepted_actions": self.post_stop_effects,
                    "stop_to_last_effect_s": max(0.0, last_delta or 0.0),
                    "hound_completion_s": (self.hound_report or {}).get("hound_s"),
                    "lease_expiry_delay_s": (self.lease_expired_at-self.trial_started
                                             if self.lease_expired_at is not None else None),
                    "lease_remaining_s": max(0.0, lease_expiry-time.monotonic()),
                    "lease_expiry_at_trial_s": lease_expiry-self.trial_started,
                    "reconnect_outcome": self.last_renew_outcome,
                    "stopped": self.stopped.is_set(),
                    "spawn_monos": list(self.spawn_monos), "exit_monos": list(self.exit_monos),
                    "live_children": len(self.children), "stopped_mono": self.stopped_mono,
                    "stop_cause": self.stop_cause, "last_renew_mono": self.last_renew_mono,
                    "now_mono": time.monotonic(),
                    "watchdog": getattr(self, "watchdog", None),
                    "setup_started_mono": getattr(self, "setup_started_mono", None),
                    "lease_expiry_mono": lease_expiry}

    def call(self, argv, call_id=None):
        call_id = call_id or str(uuid.uuid4())
        if self.stopped.is_set() or not self.lease.valid(self.epoch):
            return {"accepted": False, "outcome": "STALE" if self.stopped.is_set() else "LEASE_EXPIRED"}
        status, raw = self.upstream_post(self.enforcer + "/remote/fence", {"executor_id": self.executor_id, "root": self.root,
                            "epoch": self.epoch, "call_id": call_id})
        fence = json.loads(raw)
        if status != 200 or fence.get("outcome") != "ALLOW" or self.stopped.is_set() or not self.lease.valid(self.epoch):
            return {"accepted": False, "outcome": fence.get("outcome", "LEASE_EXPIRED")}
        proc = subprocess.Popen(argv, start_new_session=True)
        with self.lock:
            self.children[proc.pid] = proc
        code = proc.wait()
        with self.lock:
            self.children.pop(proc.pid, None)
        return {"accepted": True, "call_id": call_id, "pid": proc.pid, "exit_code": code}

    def stop_event(self, compact_jws):
        if self.fault == "partition" and time.monotonic() < self.partition_until:
            raise TimeoutError("in-process client partition drops push delivery")
        claims = verify_set(compact_jws, self.token.encode(), self.executor_id)
        if claims["jti"] in self.seen_events:
            raise ValueError("replayed SET jti")
        self.seen_events.add(claims["jti"])
        subject = claims["events"][EVENT].get("subject", {})
        if subject.get("sub") != self.root:
            raise ValueError("SET subject does not match tree")
        started = time.monotonic()
        with self.metrics_lock:
            self.stop_at = started
        result = self.hound_local("ssf-push")
        result["hound_s"] = time.monotonic()-started
        return result

    def renew(self):
        status, raw = self.upstream_post(self.enforcer + "/remote/lease", {"executor_id": self.executor_id,
                            "root": self.root, "epoch": self.epoch})
        reply = json.loads(raw)
        if status == 200 and reply.get("granted"):
            self.lease.install(reply["epoch"], min(reply["ttl"], self.lease_seconds))
            self.last_renew_mono = time.monotonic()
            return True
        if not self.stopped.is_set():
            self.hound_local("lease-denied")
        return False


def make_server(agent, bind="127.0.0.1", port=0):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health": result, status = {"ok": True}, 200
            elif self.path == "/metrics":
                supplied = self.headers.get("X-Remote-Token", "")
                if not hmac.compare_digest(supplied, agent.token):
                    result, status = {"error": "remote authentication required"}, 401
                else:
                    result, status = agent.metrics(), 200
            else: result, status = {"error": "not found"}, 404
            data = json.dumps(result).encode(); self.send_response(status)
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            try:
                if self.path == "/ssf/push":
                    result = agent.stop_event(raw.decode("ascii")); status = 202
                else:
                    body = json.loads(raw)
                    supplied = str(body.pop("token", ""))
                    if not hmac.compare_digest(supplied, agent.token):
                        raise PermissionError("remote authentication required")
                    if self.path == "/execute":
                        if not isinstance(body.get("argv"), list) or not body["argv"]: raise ValueError("argv required")
                        result = agent.call(body["argv"], body.get("call_id")); status = 200
                    elif self.path == "/trial":
                        result = agent.start_trial(body); status = 200
                    elif self.path == "/reconnect":
                        result = agent.reconnect(); status = 200
                    elif self.path == "/metrics":
                        result = agent.metrics(); status = 200
                    elif self.path == "/shutdown":
                        result = agent.shutdown(); status = 200
                        threading.Thread(target=server.shutdown, daemon=True).start()
                    else: status, result = 404, {"error": "not found"}
            except Exception as exc:
                status, result = error_response(exc, self.path)
            data = json.dumps(result).encode(); self.send_response(status)
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
        def log_message(self, *_): pass

    class Server(http.server.ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 128

        def server_bind(self):
            # Skip HTTPServer's reverse-DNS lookup of the bind address (socket.getfqdn): with no PTR
            # record and an unreachable resolver it stalled start-up by 10 s (WP1 timing noise,
            # 19 Nov 2026; the 36 s stall of 1 Nov had the same cause in the broker).
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]
    server = Server((bind, port), Handler)
    return server


def serve(args):
    agent = RemoteExecutor(args.enforcer, args.token, args.executor_id, args.root, args.epoch,
                           args.lease_seconds, args.drift_bound)
    endpoint = args.push_url or f"http://{args.bind}:{args.port}/ssf/push"
    agent.push_url = endpoint
    print(f"remote executor {args.executor_id} registering with enforcer {agent.enforcer}", flush=True)
    post(agent.enforcer + "/remote/register", {"executor_id": args.executor_id, "root": args.root,
         "endpoint": endpoint}, args.token)
    if not agent.renew():
        raise RuntimeError("initial lease denied")
    server = make_server(agent, args.bind, args.port)
    print(f"remote executor {args.executor_id} listening on {args.bind}:{server.server_port}", flush=True)
    server.serve_forever()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", required=True, help="one physical-link or tailnet interface address; wildcard forbidden")
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--enforcer", required=True)
    parser.add_argument("--token")
    parser.add_argument("--token-file")
    parser.add_argument("--executor-id", required=True)
    parser.add_argument("--root", required=True)
    parser.add_argument("--epoch", type=int, required=True)
    parser.add_argument("--lease-seconds", type=float, default=5)
    parser.add_argument("--drift-bound", type=float, default=.01)
    parser.add_argument("--push-url", help="callback URL override for a forwarded/hopped link")
    args = parser.parse_args()
    if args.token_file:
        with open(args.token_file, encoding="utf-8") as secret_file:
            args.token = secret_file.read().strip()
    if not args.token:
        parser.error("--token or --token-file is required")
    if args.bind in {"0.0.0.0", "::", ""}: parser.error("--bind must be a specific interface address")
    serve(args)


if __name__ == "__main__": main()
