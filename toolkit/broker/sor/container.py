"""Run the system of record (`service.py`) in a container, or as a separate process where no container runtime is.

    with start(data_dir) as sor:      # sor.url, sor.token, sor.admin_token, sor.mode ("docker" or "process")
        ...

The container is the stock `python:3.12-slim` image already on the host (nothing is pulled), the source is
mounted read-only, the SQLite file lives in `data_dir`, and the port is published on 127.0.0.1 only.
"""
from __future__ import annotations

import contextlib
import http.client
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import uuid
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

IMAGE = os.environ.get("SOR_IMAGE", "python:3.12-slim")
HERE = Path(__file__).resolve().parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class SorTransientError(ConnectionError):
    """The system of record could not be reached after every retry (connection dropped, reset, refused or timed
    out). The caller does not know whether a write was applied; it must read the store back to find out."""


# Errors after which a request may be sent again: the connection failed, not the request. HTTP error statuses are
# answers and are never retried (a 500 from /admin/fail-next is a committed write reported as failed).
TRANSIENT = (http.client.RemoteDisconnected, http.client.IncompleteRead, ConnectionError, TimeoutError)


def _transient(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return False
    if isinstance(exc, urllib.error.URLError):
        return isinstance(exc.reason, TRANSIENT) or isinstance(exc.reason, OSError)
    return isinstance(exc, TRANSIENT)


class SorClient:
    """Client for the system of record. A request that fails on the connection is retried (`retries` times, with
    a short backoff). Every POST carries a request id (`key` in the body and an `Idempotency-Key` header) that is
    the same on every retry, and the store applies a write once per key, so a write whose answer was lost and
    which is sent again is not applied twice (25 Nov; M5's preliminary run lost requests to RemoteDisconnected)."""

    def __init__(self, url: str, token: str, timeout: float = 5.0, retries: int = 4, backoff: float = 0.05):
        self.url, self.token, self.timeout = url.rstrip("/"), token, timeout
        self.retries, self.backoff = retries, backoff
        self.retried = 0  # connection failures recovered by a retry (for reporting)
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        headers = {"Authorization": f"Bearer {token or self.token}", "Content-Type": "application/json"}
        if method == "POST":
            body = dict(body or {})
            body.setdefault("key", uuid.uuid4().hex)
            headers["Idempotency-Key"] = str(body["key"])
        data = None if body is None else json.dumps(body).encode()
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(self.url + path, data=data, method=method, headers=headers)
            try:
                with self._opener.open(req, timeout=self.timeout) as r:
                    out = r.status, json.loads(r.read() or b"{}")
                if attempt:
                    self.retried += 1
                return out
            except urllib.error.HTTPError as e:
                try:
                    return e.code, json.loads(e.read() or b"{}")
                except ValueError:
                    return e.code, {}
            except Exception as exc:  # noqa: BLE001 - classified below
                if not _transient(exc):
                    raise
                if attempt == self.retries:
                    raise SorTransientError(f"{method} {path}: {type(exc).__name__} after {attempt + 1} attempts") from exc
                time.sleep(self.backoff * (2 ** attempt))
        raise AssertionError("unreachable")

    def get(self, path: str):
        return self.request("GET", path)

    def post(self, path: str, body: dict, token: str | None = None):
        return self.request("POST", path, body, token)


@dataclass
class SorHandle:
    url: str
    token: str
    admin_token: str
    mode: str
    name: str = ""
    proc: subprocess.Popen | None = field(default=None, repr=False)

    def client(self, admin: bool = False) -> SorClient:
        return SorClient(self.url, self.admin_token if admin else self.token)

    def stop(self) -> None:
        if self.mode == "docker" and self.name:
            subprocess.run(["docker", "rm", "-f", self.name], capture_output=True, timeout=60)
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def _image_present() -> bool:
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=30)
    return r.returncode == 0


def _wait(url: str, deadline: float) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while time.time() < deadline:
        try:
            with opener.open(url + "/health", timeout=1) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError(f"system of record at {url} did not come up")


def launch(data_dir: str | os.PathLike, mode: str = "auto") -> SorHandle:
    data = Path(data_dir).resolve()
    data.mkdir(parents=True, exist_ok=True)
    token, admin = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    if mode in ("auto", "docker") and _image_present():
        name = f"practicum-sor-{secrets.token_hex(4)}"
        cmd = ["docker", "run", "-d", "--rm", "--name", name, "--user", f"{os.getuid()}:{os.getgid()}",
               "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "-p", f"127.0.0.1:{port}:8080", "-v", f"{HERE}:/app:ro", "-v", f"{data}:/data",
               "-e", f"SOR_TOKEN={token}", "-e", f"SOR_ADMIN_TOKEN={admin}", IMAGE,
               "python", "-I", "/app/service.py"]
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
        handle = SorHandle(url, token, admin, "docker", name)
    elif mode == "docker":
        raise RuntimeError(f"docker or image {IMAGE} unavailable")
    else:
        env = {**os.environ, "SOR_TOKEN": token, "SOR_ADMIN_TOKEN": admin, "SOR_DB": str(data / "sor.sqlite"),
               "SOR_HOST": "127.0.0.1", "SOR_PORT": str(port)}
        proc = subprocess.Popen([sys.executable, "-I", str(HERE / "service.py")], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        handle = SorHandle(url, token, admin, "process", proc=proc)
    try:
        _wait(url, time.time() + 60)
    except Exception:
        handle.stop()
        raise
    return handle


@contextlib.contextmanager
def start(data_dir: str | os.PathLike, mode: str = "auto"):
    handle = launch(data_dir, mode)
    try:
        yield handle
    finally:
        handle.stop()
