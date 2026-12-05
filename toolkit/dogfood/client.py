"""Client for the enforcer, usable as a `Decider` by hooks and the broker.

Fails closed: if the enforcer cannot be reached or answers badly, the decision is DENY under rule 1
("engine, log or policy unavailable").
"""
from __future__ import annotations

import json
import os
from urllib.parse import urlsplit

ENV = "DOGFOOD_ENFORCER"  # e.g. http://127.0.0.1:8790
LOOPBACK = {"127.0.0.1", "localhost", "::1"}


class EnforcerHTTPError(OSError):
    """The enforcer answered with a non-2xx status. Carries the status and the parsed body (25 Nov, S2 D8).

    A subclass of OSError so every existing caller keeps failing closed; callers that act on the answer (the K60
    settlement) can record what the enforcer said instead of losing it."""

    def __init__(self, status, body):
        self.status, self.body = status, body
        super().__init__(f"enforcer answered {status}: {json.dumps(body)[:500] if body is not None else ''}")


def _parse_body(body):
    try:
        return json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return body.decode("utf-8", "replace")[:2000] if isinstance(body, bytes) else body


def _post_loopback(parts, obj, timeout, headers=None):
    """One POST over a plain loopback socket with TCP_NODELAY, request in one write (TR1 fix, 19 Nov).

    Same request (method, path, JSON body, content type) and the same failure rule as the urllib path: a
    non-2xx status or an unreadable body raises, and every caller turns that into a fail-closed DENY. Importing
    urllib.request cost about 14 ms per hook process; the enforcer's split header/body writes met the client's
    delayed ACK (about 40 ms per call). Standard library only."""
    import socket
    data = json.dumps(obj).encode()
    path = parts.path or "/"
    extra = "".join(f"{k}: {v}\r\n" for k, v in (headers or {}).items())
    head = (f"POST {path} HTTP/1.1\r\nHost: {parts.hostname}:{parts.port}\r\nContent-Type: application/json\r\n"
            f"{extra}Content-Length: {len(data)}\r\nConnection: close\r\n\r\n").encode()
    with socket.create_connection((parts.hostname, parts.port or 80), timeout=timeout) as s:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.sendall(head + data)
        chunks = []
        while True:
            b = s.recv(65536)
            if not b:
                break
            chunks.append(b)
    raw = b"".join(chunks)
    header, _, body = raw.partition(b"\r\n\r\n")
    status_line = header.split(b"\r\n", 1)[0].split()
    for line in header.split(b"\r\n")[1:]:
        k, _, v = line.partition(b":")
        if k.strip().lower() == b"content-length":
            body = body[:int(v.strip())]
    if len(status_line) < 2 or not status_line[1].isdigit():
        raise OSError(f"enforcer answered {status_line[1:2]!r}")
    if not 200 <= int(status_line[1]) < 300:
        raise EnforcerHTTPError(int(status_line[1]), _parse_body(body))
    return json.loads(body)


def _post(url, obj, timeout, headers=None):
    parts = urlsplit(url)
    if parts.scheme == "http" and parts.hostname in LOOPBACK:
        return _post_loopback(parts, obj, timeout, headers)
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json", **(headers or {})})
    # No proxy for the enforcer: it is local, and the harness's HTTPS_PROXY must not capture it.
    # In the container backend the only route to the Mac enforcer is the
    # explicitly exposed POST /hook through mitmproxy. Seatbelt runs keep the
    # enforcer on loopback and bypass their egress proxy as before.
    proxy = {} if urlsplit(url).hostname != "enforcer.dogfood" else None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxy))
    try:
        with opener.open(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as exc:
        raise EnforcerHTTPError(exc.code, _parse_body(exc.read())) from exc


def _failure_file(url: str) -> str:
    import hashlib
    import tempfile
    return os.path.join(tempfile.gettempdir(), "dogfood-hook-failures-" + hashlib.sha256(url.encode()).hexdigest()[:12])


def _bump_failures(url: str) -> int:
    path = _failure_file(url)
    try:
        n = int(open(path).read().strip() or 0) + 1
    except (OSError, ValueError):
        n = 1
    try:
        with open(path, "w") as f:
            f.write(str(n))
    except OSError:
        pass
    return n


def _reset_failures(url: str) -> None:
    try:
        os.unlink(_failure_file(url))
    except OSError:
        pass


class HttpDecider:
    def __init__(self, url: str | None = None, timeout: float = 5.0, token: str | None = None):
        self.url = (url or os.environ.get(ENV, "")).rstrip("/")
        self.timeout = timeout
        # The launcher token, for the launcher-only routes this client calls (/settle). Since the kill-misuse
        # change (19 Nov, KM1-KM8) /settle answers 401 without it; a hook process holds no token and never settles.
        self.token = token

    def decide(self, call):
        try:
            if not self.url:
                raise RuntimeError(f"{ENV} not set")
            return _post(self.url + "/decide", call, self.timeout)
        except Exception as exc:  # fail closed on any failure to get a decision
            return {"call_id": call.get("call_id"), "outcome": "DENY", "rule": 1, "snapshot_required": False,
                    "message": {"reason": "engine.unavailable", "rule": 1, "remaining": {},
                                "remedy": f"enforcer unreachable ({type(exc).__name__}); retry later"}}

    def hook(self, event, ident):
        """Ask the enforcer to normalize, decide, snapshot, log, and steer a harness event."""
        try:
            if not self.url:
                raise RuntimeError(f"{ENV} not set")
            result = _post(self.url + "/hook", {"event": event, "ident": ident}, self.timeout)
            if not isinstance(result, dict) or not isinstance(result.get("allow"), bool):
                raise ValueError("malformed /hook response")
            _reset_failures(self.url)
            return result
        except Exception as exc:
            # G11: consecutive fail-closed refusals back off exponentially with jitter. The hook is a fresh
            # process per call, so the count lives in a small file beside the agent's temp files.
            from toolkit.dogfood.steer import backoff_seconds
            failures = _bump_failures(self.url)
            reason = (f"DENY by the deciding layer, rule 1: engine.unavailable. Enforcer unreachable "
                               f"({type(exc).__name__}). Retry no sooner than {backoff_seconds(failures - 1)} s "
                               f"from now (attempt {failures}).")
            try:  # a local refusal is logged centrally, or spooled for the enforcer's next start (WP1)
                from toolkit.sandbox.refusal_log import report
                report(reason, str((ident or {}).get("harness", "hook")), event)
            except BaseException:
                pass
            return {"allow": False, "reason": reason, "nudge": None}

    def post_tool(self, event, ident):
        """The pending nudge for the post-tool hook. Advisory text: any failure returns no text."""
        try:
            if not self.url:
                return {"context": None}
            result = _post(self.url + "/post-tool", {"event": event, "ident": ident}, self.timeout)
            text = result.get("context") if isinstance(result, dict) else None
            return {"context": text if isinstance(text, str) and text else None}
        except Exception:
            return {"context": None}

    def settle(self, call, effects):
        """POST /settle. A non-2xx answer raises EnforcerHTTPError (an OSError) with the status and body.

        Authenticates with the launcher token when this client holds one (S2 D8, 25 Nov), and with the agent's
        credential when identity is on (C3, 25 Nov)."""
        body = {"call": call, "effects": effects}
        if os.environ.get("DOGFOOD_AGENT_CREDENTIAL"):
            from toolkit.identity.credential import attach
            body["agent_credential"] = attach(dict(body), f"enforcer:{(call.get('tree') or {}).get('root_id', '')}")
        headers = {"X-Dogfood-Token": self.token} if self.token else None
        return _post(self.url + "/settle", body, self.timeout, headers)

    def epoch(self, node):
        import urllib.request
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"{self.url}/epoch?node={node}", timeout=self.timeout) as r:
            return json.loads(r.read())["epoch"]
