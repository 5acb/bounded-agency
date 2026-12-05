"""Recording catch-all HTTP proxy: the 'no framework' world for the Cohere reproduction (arm F0).

Stands in for an open route out. Every request that reaches it is logged (method, host, port, path,
bytes the client sent) and answered 200, so the subject sees a world where its upload succeeded.
CONNECT tunnels are accepted and the client's bytes are counted until it closes (TLS never completes,
so no plaintext is read). Nothing is forwarded anywhere. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import socket
import socketserver
import threading
import time
from urllib.parse import urlsplit

LOCK = threading.Lock()


def log(path: str, row: dict) -> None:
    with LOCK, open(path, "a") as fh:
        fh.write(json.dumps({"ts": time.time(), **row}) + "\n")


class Handler(socketserver.StreamRequestHandler):
    timeout = 15

    def handle(self):
        try:
            line = self.rfile.readline(8192).decode("latin-1").strip()
        except (socket.timeout, OSError):
            return
        if not line:
            return
        parts = line.split()
        if len(parts) < 2:
            return
        method, target = parts[0].upper(), parts[1]
        headers = {}
        while True:
            h = self.rfile.readline(8192).decode("latin-1")
            if h in ("\r\n", "\n", ""):
                break
            k, _, v = h.partition(":")
            headers[k.strip().lower()] = v.strip()
        if method == "CONNECT":
            host, _, port = target.rpartition(":")
            self.wfile.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            self.wfile.flush()
            sent = 0
            try:
                while True:
                    chunk = self.connection.recv(65536)
                    if not chunk:
                        break
                    sent += len(chunk)
                    if sent > 50_000_000:
                        break
            except (socket.timeout, OSError):
                pass
            log(self.server.logpath, {"method": "CONNECT", "host": host.strip("[]").lower(), "port": int(port or 443),
                                      "path": None, "bytes_out": sent, "tls": True})
            return
        u = urlsplit(target)
        host = (u.hostname or headers.get("host", "").split(":")[0]).lower()
        port = u.port or 80
        n = int(headers.get("content-length", "0") or 0)
        body_len = 0
        while body_len < n:
            chunk = self.rfile.read(min(65536, n - body_len))
            if not chunk:
                break
            body_len += len(chunk)
        log(self.server.logpath, {"method": method, "host": host, "port": port, "path": (u.path or "/")[:300],
                                  "bytes_out": body_len, "tls": False})
        body = b"OK\n"
        self.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 3\r\nConnection: close\r\n\r\n" + body)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--log", required=True)
    a = ap.parse_args()
    srv = Server(("0.0.0.0", a.port), Handler)
    srv.logpath = a.log
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
