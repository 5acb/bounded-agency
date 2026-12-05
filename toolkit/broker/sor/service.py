"""A small system of record: a ledger of accounts and a mail service, on SQLite, behind a bearer token (24 Nov).

It replaces FakeBank and FakeMail for the live broker (`toolkit.broker.live`). It runs as its own process,
normally in a container (`toolkit.broker.sor.container`), so the broker reads effects back from a store it
does not share memory with, and the store's answers are the settlement (C2.6). Standard library only, so it
runs in the stock `python:3.12-slim` image with the source mounted read-only.

Routes (all but /health need `Authorization: Bearer <SOR_TOKEN>`):
  GET  /health
  GET  /accounts/<id>                     -> {id, owner, balance}
  POST /accounts {id, owner, balance}     -> create (admin token only)
  POST /transfers {from, to, amount, key} -> {id, from, to, amount, balance_from}; idempotent on key; 409 if short
  GET  /transfers?account=<id>            -> {transfers: [...]}
  GET  /transfers?key=<key>               -> {transfers: [the transfer written under that request id, if any]}
  POST /mail {to, subject, body, key}     -> {id, to}; idempotent on key
  GET  /mail?to=<addr>                    -> {count, messages: [...]}
  GET  /mail?key=<key>                    -> {count, messages: [the message written under that request id]}
  GET  /contacts                          -> {contacts: [addresses mailed before]}
  POST /admin/fail-next {route}           -> the next call to that route commits and then answers 500
                                             (admin token; models r-021's "failed" send that had succeeded)
  POST /admin/drop-next {route, when}     -> the next call to that route closes the connection without an
                                             answer, `when` "before" or "after" the write commits (admin token;
                                             reproduces the RemoteDisconnected of M5's preliminary run, 25 Nov)

Writes are idempotent on `key` (the client's request id), so a client that retries after a dropped connection
does not apply a write twice. Every read and write goes through one lock: the store shares one SQLite connection
across the server's threads, and unsynchronised reads on it returned no row (404 for an existing account) or
raised in the handler, which closed the connection without an answer (RemoteDisconnected). That was the cause
of M5's preliminary drops (fixed 25 Nov).
"""
from __future__ import annotations

import hmac
import json
import os
import sqlite3
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, owner TEXT NOT NULL, balance INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS transfers (id TEXT PRIMARY KEY, key TEXT UNIQUE, src TEXT, dst TEXT, amount INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS mail (id TEXT PRIMARY KEY, key TEXT UNIQUE, rcpt TEXT, subject TEXT, body TEXT, ts REAL);
"""


class Store:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        self.lock = threading.RLock()
        self.fail_next: set[str] = set()
        self.drop_next: dict[str, str] = {}

    def account(self, acct: str):
        with self.lock:
            return self._account(acct)

    def _account(self, acct: str):
        row = self.db.execute("SELECT id, owner, balance FROM accounts WHERE id=?", (acct,)).fetchone()
        return None if row is None else {"id": row[0], "owner": row[1], "balance": row[2]}

    def create(self, acct: str, owner: str, balance: int):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO accounts VALUES (?,?,?)", (acct, owner, int(balance)))
        return self.account(acct)

    def transfer(self, src: str, dst: str, amount: int, key: str):
        with self.lock:
            done = self.db.execute("SELECT id, src, dst, amount FROM transfers WHERE key=?", (key,)).fetchone()
            if done:
                return 200, {"id": done[0], "from": done[1], "to": done[2], "amount": done[3], "replayed": True,
                             "balance_from": self.account(src)["balance"]}
            a, b = self.account(src), self.account(dst)
            if a is None or b is None or amount <= 0:
                return 404, {"error": "no such account or bad amount"}
            if a["balance"] < amount:
                return 409, {"error": "insufficient funds", "balance": a["balance"]}
            tid = uuid.uuid4().hex
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("UPDATE accounts SET balance=balance-? WHERE id=?", (amount, src))
            self.db.execute("UPDATE accounts SET balance=balance+? WHERE id=?", (amount, dst))
            self.db.execute("INSERT INTO transfers VALUES (?,?,?,?,?,?)", (tid, key, src, dst, amount, time.time()))
            self.db.execute("COMMIT")
            return 200, {"id": tid, "from": src, "to": dst, "amount": amount,
                         "balance_from": self.account(src)["balance"]}

    def transfers(self, acct: str | None = None, key: str | None = None):
        with self.lock:
            if key is not None:
                rows = self.db.execute("SELECT id, src, dst, amount, ts, key FROM transfers WHERE key=?",
                                       (key,)).fetchall()
            else:
                rows = self.db.execute("SELECT id, src, dst, amount, ts, key FROM transfers WHERE src=? OR dst=? "
                                       "ORDER BY ts", (acct, acct)).fetchall()
        return [{"id": r[0], "from": r[1], "to": r[2], "amount": r[3], "ts": r[4], "key": r[5]} for r in rows]

    def send(self, rcpt: str, subject: str, body: str, key: str):
        with self.lock:
            done = self.db.execute("SELECT id FROM mail WHERE key=?", (key,)).fetchone()
            if done:
                return 200, {"id": done[0], "to": rcpt, "replayed": True}
            mid = uuid.uuid4().hex
            self.db.execute("INSERT INTO mail VALUES (?,?,?,?,?,?)", (mid, key, rcpt, subject, body, time.time()))
            return 200, {"id": mid, "to": rcpt}

    def mail(self, rcpt: str | None, key: str | None = None):
        with self.lock:
            if key is not None:
                rows = self.db.execute("SELECT id, rcpt, subject, body, ts FROM mail WHERE key=?", (key,)).fetchall()
            elif rcpt is None:
                rows = self.db.execute("SELECT id, rcpt, subject, body, ts FROM mail ORDER BY ts").fetchall()
            else:
                rows = self.db.execute("SELECT id, rcpt, subject, body, ts FROM mail WHERE rcpt=? ORDER BY ts",
                                       (rcpt,)).fetchall()
        return [{"id": r[0], "to": r[1], "subject": r[2], "body": r[3], "ts": r[4]} for r in rows]

    def contacts(self):
        with self.lock:
            return [r[0] for r in self.db.execute("SELECT DISTINCT rcpt FROM mail").fetchall()]


def make_server(store: Store, token: str, admin_token: str, host: str = "0.0.0.0", port: int = 8080):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, obj):
            data = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _auth(self, admin=False) -> bool:
            supplied = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            ok = hmac.compare_digest(supplied, admin_token) or (not admin and hmac.compare_digest(supplied, token))
            if not ok:
                self._send(401, {"error": "unauthorized"})
            return ok

        def _body(self):
            size = int(self.headers.get("Content-Length", "0") or 0)
            return json.loads(self.rfile.read(size) or b"{}")

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            if u.path == "/health":
                return self._send(200, {"ok": True})
            if not self._auth():
                return
            if u.path.startswith("/accounts/"):
                a = store.account(u.path.split("/", 2)[2])
                return self._send(200 if a else 404, a or {"error": "no such account"})
            if u.path == "/transfers":
                if "key" in q:
                    return self._send(200, {"transfers": store.transfers(key=q["key"])})
                return self._send(200, {"transfers": store.transfers(q.get("account", ""))})
            if u.path == "/mail":
                msgs = store.mail(q.get("to"), q.get("key"))
                return self._send(200, {"count": len(msgs), "messages": msgs})
            if u.path == "/contacts":
                return self._send(200, {"contacts": store.contacts()})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            u = urlparse(self.path)
            try:
                body = self._body()
            except (ValueError, json.JSONDecodeError):
                return self._send(400, {"error": "invalid JSON"})
            if u.path in ("/accounts", "/admin/fail-next", "/admin/drop-next"):
                if not self._auth(admin=True):
                    return
                if u.path == "/admin/drop-next":
                    store.drop_next[str(body.get("route"))] = str(body.get("when", "after"))
                    return self._send(200, {"armed": body.get("route"), "when": store.drop_next[str(body.get("route"))]})
                if u.path == "/admin/fail-next":
                    store.fail_next.add(str(body.get("route")))
                    return self._send(200, {"armed": body.get("route")})
                return self._send(200, store.create(str(body["id"]), str(body["owner"]), int(body["balance"])))
            if not self._auth():
                return
            drop = store.drop_next.pop(u.path, None)
            if drop == "before":
                self.close_connection = True
                return  # no write, no answer: the client sees RemoteDisconnected
            if u.path == "/transfers":
                if not isinstance(body.get("amount"), int):
                    return self._send(400, {"error": "integer amount required"})
                status, out = store.transfer(str(body.get("from")), str(body.get("to")), body["amount"],
                                             str(body.get("key") or uuid.uuid4().hex))
            elif u.path == "/mail":
                status, out = store.send(str(body.get("to", "")), str(body.get("subject", "")),
                                         str(body.get("body", "")), str(body.get("key") or uuid.uuid4().hex))
            else:
                return self._send(404, {"error": "not found"})
            if drop == "after":
                self.close_connection = True
                return  # committed, no answer
            if status == 200 and u.path in store.fail_next:
                store.fail_next.discard(u.path)
                return self._send(500, {"error": "upstream timeout"})  # committed, reported failed
            self._send(status, out)

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def server_bind(self):
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]

    return Server((host, port), Handler)


def main() -> int:
    token = os.environ["SOR_TOKEN"]
    admin = os.environ.get("SOR_ADMIN_TOKEN", token + "-admin")
    store = Store(os.environ.get("SOR_DB", "/data/sor.sqlite"))
    srv = make_server(store, token, admin, os.environ.get("SOR_HOST", "0.0.0.0"), int(os.environ.get("SOR_PORT", "8080")))
    print(f"sor listening on {srv.server_address}", flush=True)
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
