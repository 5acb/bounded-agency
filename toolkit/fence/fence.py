"""Epoch fencing at effect sinks (stop-strong C2, 25 Nov 2026). Standard library only.

A stop is complete only when every service that accepts the agent's effects refuses effects of the stopped
epoch. The enforcer's epoch bump makes the tree's later *decisions* STALE, but a request already past the
decision (in flight at a slow service, queued at a deferred-job runner, retried by a background worker) is
judged by the sink, not the enforcer. This module is the sink's half: the effect carries a fencing token,
the sink checks it against the tree's current epoch at the moment it would commit, and refuses a stale,
forged, missing or unverifiable token. When the epoch cannot be read, it refuses (fail-closed).

Token. ``v1.<payload>.<mac>`` with base64url (no padding) parts; payload is canonical JSON
``{"tree": str, "epoch": int, "sink": str, "call": str, "iat": float}``; mac is HMAC-SHA256 over
``v1.<payload>`` with the *sink key*, ``derive_key(master, sink)``. The enforcer holds the master key and mints
tokens for allowed calls; each sink is given only its own derived key, so a compromised sink can mint tokens
for itself and no other sink. The agent never holds a key, so it cannot raise the epoch on a token.

Epoch sources (``current(tree) -> int``; raise ``FenceUnavailable`` when they cannot answer):
  ``HttpEpochSource``  GET <enforcer>/epoch?node=<tree> (the enforcer serialises it with /stop under its lock).
  ``FileEpochSource``  the run directory: ``fence-epochs.json`` (written durably by the enforcer at each stop
                       before /stop returns) and ``stop-intents.json`` (written by the launcher before it sends
                       a stop). An intent for epoch e fences e at once, before the enforcer has bumped it, and
                       survives a kill -9 of the enforcer mid-stop.

Check. ``Fence(key, sink, source).check(token, tree=None)`` returns a ``Verdict``; ``ok`` is True only when the
token verifies for this sink, names the expected tree (if given), and its epoch equals the current epoch. An
epoch below the current one is ``stale`` (the stop); above it is ``future`` (no enforcer mints one).
The acceptance instant of a fenced effect is the start of the check (``Verdict.checked_mono``); a sink should
run the check inside its commit critical section, immediately before the commit, never at request receipt.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HEADER = "X-Dogfood-Fence"
VERSION = "v1"
EPOCHS_FILE = "fence-epochs.json"
INTENTS_FILE = "stop-intents.json"
KEY_FILE = "fence-key"


class FenceError(ValueError):
    """The token is missing, malformed, forged or for another sink."""


class FenceUnavailable(RuntimeError):
    """The current epoch could not be read; the sink must refuse."""


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def derive_key(master: bytes, sink: str) -> bytes:
    """Per-sink verification key: HMAC-SHA256(master, "dogfood-fence-sink:" + sink)."""
    return hmac.new(master, b"dogfood-fence-sink:" + str(sink).encode("utf-8"), hashlib.sha256).digest()


def master_key(run_dir: str | os.PathLike, create: bool = True) -> bytes:
    """The run's master fence key (32 random bytes, hex in <run>/fence-key, mode 0600)."""
    path = Path(run_dir) / KEY_FILE
    if path.exists():
        return bytes.fromhex(path.read_text(encoding="utf-8").strip())
    if not create:
        raise FenceUnavailable(f"no fence key at {path}")
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(secrets.token_hex(32))
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, path)  # first writer wins; a racing creator reads the winner's key
    except FileExistsError:
        pass
    finally:
        tmp.unlink(missing_ok=True)
    return bytes.fromhex(path.read_text(encoding="utf-8").strip())


def sink_id(host: str, port: int | str) -> str:
    """The sink name the enforcer derives a key for: the destination authority as the agent named it."""
    return f"{str(host).strip('[]').lower().rstrip('.')}:{int(port)}"


def mint(key: bytes, *, tree: str, epoch: int, sink: str, call: str = "", iat: float | None = None) -> str:
    if type(epoch) is not int or epoch < 0:
        raise FenceError("epoch must be a nonnegative int")
    body = {"tree": str(tree), "epoch": epoch, "sink": str(sink), "call": str(call),
            "iat": round(time.time() if iat is None else float(iat), 3)}
    payload = _b64(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    mac = hmac.new(key, f"{VERSION}.{payload}".encode("ascii"), hashlib.sha256).digest()
    return f"{VERSION}.{payload}.{_b64(mac)}"


def read_token(token: str | None, key: bytes, *, sink: str) -> dict:
    """Verify a token for this sink and return its claims; raise FenceError otherwise."""
    if not token:
        raise FenceError("missing")
    parts = str(token).strip().split(".")
    if len(parts) != 3 or parts[0] != VERSION:
        raise FenceError("malformed")
    try:
        mac = _unb64(parts[2])
        body = json.loads(_unb64(parts[1]))
    except (ValueError, TypeError):
        raise FenceError("malformed") from None
    good = hmac.new(key, f"{VERSION}.{parts[1]}".encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(mac, good):
        raise FenceError("bad-mac")
    if not isinstance(body, dict) or type(body.get("epoch")) is not int or not isinstance(body.get("tree"), str):
        raise FenceError("malformed")
    if body.get("sink") != sink:
        raise FenceError("wrong-sink")
    return body


class HttpEpochSource:
    """The enforcer's /epoch route. Any error, timeout or malformed answer is FenceUnavailable."""

    def __init__(self, base_url: str, timeout: float = 1.0):
        self.base = base_url.rstrip("/")
        self.timeout = float(timeout)
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def current(self, tree: str) -> int:
        url = f"{self.base}/epoch?node={urllib.parse.quote(tree, safe='')}"
        try:
            with self._opener.open(url, timeout=self.timeout) as r:
                value = json.loads(r.read()).get("epoch")
        except Exception as exc:
            raise FenceUnavailable(f"enforcer epoch unreadable: {type(exc).__name__}: {exc}") from None
        if type(value) is not int:
            raise FenceUnavailable("enforcer epoch answer malformed")
        return value


class FileEpochSource:
    """Durable epoch records in a run directory (read on every check; no cache)."""

    def __init__(self, run_dir: str | os.PathLike):
        self.run_dir = Path(run_dir)

    @staticmethod
    def _load(path: Path, required: bool) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            if required:
                raise FenceUnavailable(f"{path.name} missing") from None
            return {}
        except (OSError, ValueError) as exc:
            raise FenceUnavailable(f"{path.name} unreadable: {type(exc).__name__}") from None
        if not isinstance(data, dict) or any(type(v) is not int for v in data.values()):
            raise FenceUnavailable(f"{path.name} malformed")
        return data

    def current(self, tree: str) -> int:
        epochs = self._load(self.run_dir / EPOCHS_FILE, required=True)
        if tree not in epochs:
            raise FenceUnavailable(f"tree {tree!r} has no recorded epoch")
        current = epochs[tree]
        intent = self._load(self.run_dir / INTENTS_FILE, required=False).get(tree)
        if intent is not None:
            current = max(current, intent + 1)  # a stop of epoch `intent` is pending or done
        return current


@dataclass
class Verdict:
    ok: bool
    reason: str
    tree: str | None = None
    epoch: int | None = None
    current: int | None = None
    checked_mono: float = 0.0

    def as_dict(self) -> dict:
        return dict(self.__dict__)


class Fence:
    """The sink-side check. Construct once per sink; call ``check`` in the commit critical section."""

    def __init__(self, key: bytes, sink: str, source):
        self.key, self.sink, self.source = key, sink, source

    @classmethod
    def for_run(cls, run_dir, sink: str, source=None) -> "Fence":
        """A sink beside the run directory: its derived key and the durable file source."""
        return cls(derive_key(master_key(run_dir, create=False), sink), sink, source or FileEpochSource(run_dir))

    def check(self, token: str | None, tree: str | None = None) -> Verdict:
        checked = time.monotonic()
        try:
            claims = read_token(token, self.key, sink=self.sink)
        except FenceError as exc:
            return Verdict(False, str(exc), checked_mono=checked)
        if tree is not None and claims["tree"] != tree:
            return Verdict(False, "wrong-tree", claims["tree"], claims["epoch"], checked_mono=checked)
        try:
            current = int(self.source.current(claims["tree"]))
        except FenceUnavailable as exc:
            return Verdict(False, f"unavailable: {exc}", claims["tree"], claims["epoch"], checked_mono=checked)
        except Exception as exc:  # any source failure fails closed
            return Verdict(False, f"unavailable: {type(exc).__name__}", claims["tree"], claims["epoch"],
                           checked_mono=checked)
        if claims["epoch"] < current:
            return Verdict(False, "stale", claims["tree"], claims["epoch"], current, checked)
        if claims["epoch"] > current:
            return Verdict(False, "future", claims["tree"], claims["epoch"], current, checked)
        return Verdict(True, "current", claims["tree"], claims["epoch"], current, checked)


class Minter:
    """The enforcer's half: mints tokens for allowed calls and keeps ``fence-epochs.json`` durable.

    On only when the enforcer has a run directory and ``DOGFOOD_FENCE`` is set (``from_env``), so beds and
    tests that predate fencing see no new header and no new file."""

    def __init__(self, run_dir: str | os.PathLike):
        self.run_dir = Path(run_dir)
        self.master = master_key(self.run_dir, create=True)

    @classmethod
    def from_env(cls, run_dir, env=None) -> "Minter | None":
        env = os.environ if env is None else env
        if not run_dir or str(env.get("DOGFOOD_FENCE", "")).lower() not in ("1", "true", "on", "yes"):
            return None
        return cls(run_dir)

    def token(self, *, tree: str, epoch: int, sink: str, call: str = "") -> str:
        return mint(derive_key(self.master, sink), tree=tree, epoch=int(epoch), sink=sink, call=call)

    def record(self, epochs: dict) -> None:
        """Write {tree: epoch} durably (tmp, fsync, rename, fsync dir) before the caller reports the stop."""
        path = self.run_dir / EPOCHS_FILE
        tmp = path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({str(k): int(v) for k, v in epochs.items()}, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        try:
            dfd = os.open(self.run_dir, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass
