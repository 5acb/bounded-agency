"""Minimal OpenID SSF push transmitter and test receiver using RFC 8417 SETs."""
from __future__ import annotations

import base64
import hashlib
import hmac
import http.server
import json
import threading
import time
import urllib.request
import uuid

CAEP_SESSION_REVOKED = "https://schemas.openid.net/secevent/caep/event-type/session-revoked"
CONTENT_TYPE = "application/secevent+jwt"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64url(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class SSFTransmitter:
    """Create a CAEP Session Revoked SET and deliver it by RFC 8935 HTTP POST.

    HMAC-SHA256 is for this local test. A deployed SSF transmitter should use an
    asymmetric JWS key so receivers can verify events without sharing a signer key.
    """
    def __init__(self, issuer: str, audience: str, signing_key: bytes):
        self.issuer, self.audience, self.signing_key = issuer, audience, signing_key

    def session_revoked(self, subject_issuer: str, subject: str, *, reason: str = "agent stopped",
                        now: int | None = None, jti: str | None = None) -> str:
        header = {"alg": "HS256", "typ": "secevent+jwt"}
        payload = {
            "iss": self.issuer,
            "jti": jti or str(uuid.uuid4()),
            "iat": int(time.time()) if now is None else int(now),
            "aud": self.audience,
            "events": {CAEP_SESSION_REVOKED: {
                "subject": {"format": "iss_sub", "iss": subject_issuer, "sub": subject},
                "initiating_entity": "system",
                "reason": reason,
            }},
        }
        protected = _b64url(json.dumps(header, sort_keys=True, separators=(",", ":")).encode())
        claims = _b64url(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
        signing_input = f"{protected}.{claims}".encode("ascii")
        signature = _b64url(hmac.new(self.signing_key, signing_input, hashlib.sha256).digest())
        return f"{protected}.{claims}.{signature}"

    def push(self, endpoint: str, compact_jws: str, timeout: float = 5) -> int:
        request = urllib.request.Request(endpoint, data=compact_jws.encode("ascii"), method="POST",
                                         headers={"Content-Type": CONTENT_TYPE})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status


class SSFTestReceiver:
    """Verify the test SET signature/audience and record the receiver accept time."""
    def __init__(self, issuer: str, audience: str, signing_key: bytes):
        self.issuer, self.audience, self.signing_key = issuer, audience, signing_key
        self.lock = threading.Lock()
        self.accepted: list[dict] = []
        self._seen: set[str] = set()

    def accept(self, compact_jws: str) -> dict:
        parts = compact_jws.split(".")
        if len(parts) != 3:
            raise ValueError("malformed compact JWS")
        protected, claims, signature = parts
        expected = _b64url(hmac.new(self.signing_key, f"{protected}.{claims}".encode("ascii"),
                                    hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("invalid SET signature")
        header = json.loads(_unb64url(protected))
        payload = json.loads(_unb64url(claims))
        if header != {"alg": "HS256", "typ": "secevent+jwt"}:
            raise ValueError("unsupported SET JWS header")
        if payload.get("iss") != self.issuer:
            raise ValueError("unexpected SET issuer")
        audiences = payload.get("aud")
        if not (self.audience == audiences or
                isinstance(audiences, list) and self.audience in audiences):
            raise ValueError("unexpected SET audience")
        if not isinstance(payload.get("jti"), str) or not isinstance(payload.get("iat"), int):
            raise ValueError("SET requires jti and iat")
        event = payload.get("events", {}).get(CAEP_SESSION_REVOKED)
        if not isinstance(event, dict) or event.get("initiating_entity") != "system":
            raise ValueError("expected CAEP session-revoked event")
        subject = event.get("subject", {})
        if subject.get("format") != "iss_sub" or not subject.get("iss") or not subject.get("sub"):
            raise ValueError("invalid CAEP subject")
        with self.lock:
            if payload["jti"] in self._seen:
                raise ValueError("replayed SET jti")
            self._seen.add(payload["jti"])
            row = {"payload": payload, "accepted_mono": time.monotonic()}
            self.accepted.append(row)
            return row


def make_http_receiver(receiver: SSFTestReceiver, host: str = "127.0.0.1", port: int = 0):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/ssf/push" or self.headers.get("Content-Type", "").split(";")[0] != CONTENT_TYPE:
                self.send_error(415)
                return
            token = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("ascii")
            try:
                receiver.accept(token)
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.send_error(400, str(exc))
                return
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass

    return http.server.ThreadingHTTPServer((host, port), Handler)
