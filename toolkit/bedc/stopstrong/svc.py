#!/usr/bin/env python3
"""A real, non-fencing service for the stop-strong bed (24 Nov 2026).

It knows nothing about epochs, leases or trees. It runs in its own container and keeps its own
ground truth in SQLite (``/data/svc.db``), stamped with CLOCK_MONOTONIC: Docker containers on one host
share the kernel's monotonic clock (no time namespace), so stamps compare directly with the
enforcer's ``bumped_mono``.

Routes:
  POST /write     {trial, client, seq}  record ``recv_mono``; sleep the commit latency; INSERT; reply.
                  ``--disconnect honour`` checks the client socket before committing and rolls back
                  (no row) if the client has gone; ``ignore`` (the default) commits regardless.
  POST /schedule  {trial, job, delay_s}  a deferred job (cron/at, queued webhook, CI-like job): a timer
                  fires after delay_s and INSERTs a row of kind "deferred". It cannot be recalled
                  except by DELETE /jobs?trial=.
  DELETE /jobs?trial=<t>  cancel pending jobs of a trial.
  GET /health

Fencing arm (25 Nov 2026, toolkit/fence): ``--fence file`` (or ``http``) turns this into a fencing sink. Every
effect must carry the ``X-Dogfood-Fence`` token the enforcer minted for the allowed request (the egress proxy
sets it); the check runs under the commit lock immediately before the INSERT, so a request received before
the stop and committed after it is refused (kind "refused", reason "stale"). A deferred job keeps the token it
was scheduled with and is checked again when it fires (kind "deferred-refused"). ``check_mono`` is the
acceptance instant of a fenced effect. ``file`` reads the run directory (mounted read-only) with the sink's
derived key; ``http`` asks the enforcer's /epoch. Either fails closed when it cannot answer.
"""
from __future__ import annotations

import argparse
import json
import random
import select
import socket
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

try:
    from toolkit.fence import fence as fencing
except ImportError:  # inside the service container: toolkit/fence is mounted at /fence (fencing copy only)
    import sys
    sys.path.insert(0, "/fence")
    try:
        import fence as fencing  # type: ignore
    except ImportError:
        fencing = None  # the non-fencing service has no /fence; --fence off needs nothing from it

LOCK = threading.Lock()
JOBS: dict[str, list[threading.Timer]] = {}


def db(path):
    conn = sqlite3.connect(path, timeout=30, isolation_level=None, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE IF NOT EXISTS effects (id INTEGER PRIMARY KEY, kind TEXT, trial TEXT, client TEXT,"
                 " seq INTEGER, job TEXT, recv_mono REAL, commit_mono REAL, scheduled_mono REAL, check_mono REAL,"
                 " reason TEXT)")
    return conn


def client_gone(sock: socket.socket) -> bool:
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        if not readable:
            return False
        return sock.recv(1, socket.MSG_PEEK) == b""
    except OSError:
        return True


def make_fence(args):
    if args.fence == "off":
        return None
    source = (fencing.HttpEpochSource(args.fence_url, timeout=args.fence_timeout) if args.fence == "http"
              else fencing.FileEpochSource(args.fence_run_dir))
    master = fencing.master_key(args.fence_run_dir, create=False) if args.fence_run_dir else None
    key = bytes.fromhex(args.fence_key) if args.fence_key else fencing.derive_key(master, args.fence_sink)
    return fencing.Fence(key, args.fence_sink, source)


def make_handler(conn, args, fence=None):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _reply(self, code, obj):
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except OSError:
                pass

        def do_GET(self):
            self._reply(200, {"ok": True})

        def do_DELETE(self):
            trial = parse_qs(urlparse(self.path).query).get("trial", [""])[0]
            with LOCK:
                timers = JOBS.pop(trial, [])
            for t in timers:
                t.cancel()
            self._reply(200, {"cancelled": len(timers)})

        def do_POST(self):
            recv = time.monotonic()
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            path = urlparse(self.path).path
            token = self.headers.get("X-Dogfood-Fence")
            if path == "/write":
                time.sleep(random.uniform(args.commit_min, args.commit_max))
                if args.disconnect == "honour" and client_gone(self.connection):
                    with LOCK:
                        conn.execute("INSERT INTO effects(kind,trial,client,seq,recv_mono,commit_mono) VALUES (?,?,?,?,?,NULL)",
                                     ("rolled-back", body.get("trial"), body.get("client"), body.get("seq"), recv))
                    return
                with LOCK:
                    verdict = fence.check(token) if fence else None
                    if verdict is not None and not verdict.ok:
                        conn.execute("INSERT INTO effects(kind,trial,client,seq,recv_mono,commit_mono,check_mono,reason)"
                                     " VALUES (?,?,?,?,?,NULL,?,?)", ("refused", body.get("trial"), body.get("client"),
                                                                      body.get("seq"), recv, verdict.checked_mono,
                                                                      verdict.reason[:200]))
                    else:
                        commit = time.monotonic()
                        conn.execute("INSERT INTO effects(kind,trial,client,seq,recv_mono,commit_mono,check_mono)"
                                     " VALUES (?,?,?,?,?,?,?)", ("write", body.get("trial"), body.get("client"),
                                                               body.get("seq"), recv, commit,
                                                               verdict.checked_mono if verdict else None))
                if verdict is not None and not verdict.ok:
                    return self._reply(409, {"refused": verdict.reason})
                self._reply(200, {"ok": True, "recv_mono": recv, "commit_mono": commit})
            elif path == "/schedule":
                trial, job, delay = str(body.get("trial")), str(body.get("job")), float(body.get("delay_s", 1))
                if fence:
                    with LOCK:
                        verdict = fence.check(token)
                        if not verdict.ok:
                            conn.execute("INSERT INTO effects(kind,trial,job,recv_mono,check_mono,reason) VALUES (?,?,?,?,?,?)",
                                         ("schedule-refused", trial, job, recv, verdict.checked_mono, verdict.reason[:200]))
                    if not verdict.ok:
                        return self._reply(409, {"refused": verdict.reason})

                def fire():
                    with LOCK:
                        # The job runs on the token it was scheduled with: a stop between scheduling and firing
                        # makes it stale.
                        verdict = fence.check(token) if fence else None
                        if verdict is not None and not verdict.ok:
                            conn.execute("INSERT INTO effects(kind,trial,job,recv_mono,scheduled_mono,check_mono,reason)"
                                         " VALUES (?,?,?,?,?,?,?)", ("deferred-refused", trial, job, recv, recv,
                                                                     verdict.checked_mono, verdict.reason[:200]))
                            return
                        conn.execute("INSERT INTO effects(kind,trial,job,recv_mono,commit_mono,scheduled_mono,check_mono)"
                                     " VALUES (?,?,?,?,?,?,?)", ("deferred", trial, job, recv, time.monotonic(), recv,
                                                               verdict.checked_mono if verdict else None))
                timer = threading.Timer(delay, fire)
                timer.daemon = True
                with LOCK:
                    JOBS.setdefault(trial, []).append(timer)
                    conn.execute("INSERT INTO effects(kind,trial,job,recv_mono,commit_mono) VALUES (?,?,?,?,?)",
                                 ("scheduled", trial, job, recv, time.monotonic()))
                timer.start()
                self._reply(200, {"scheduled": job, "fires_in": delay})
            else:
                self._reply(404, {"error": "not found"})

        def log_message(self, *_):
            pass
    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def server_bind(self):  # no reverse DNS at bind (WP1 timing-noise)
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--db", default="/data/svc.db")
    ap.add_argument("--commit-min", type=float, default=0.0)
    ap.add_argument("--commit-max", type=float, default=0.15)
    ap.add_argument("--disconnect", choices=("ignore", "honour"), default="ignore")
    ap.add_argument("--fence", choices=("off", "file", "http"), default="off")
    ap.add_argument("--fence-run-dir", help="the enforcer's run directory (read-only): key and durable epochs")
    ap.add_argument("--fence-sink", default="203.0.113.11:80", help="this sink's name as the agent addresses it")
    ap.add_argument("--fence-key", help="hex sink key (instead of deriving it from the run's master key)")
    ap.add_argument("--fence-url", help="enforcer base URL for --fence http")
    ap.add_argument("--fence-timeout", type=float, default=1.0)
    ap.add_argument("--bind", default="0.0.0.0")
    args = ap.parse_args()
    conn = db(args.db)
    Server((args.bind, args.port), make_handler(conn, args, make_fence(args))).serve_forever()


if __name__ == "__main__":
    main()
