"""Enforcer: one live deciding engine as a local HTTP service, for dogfooding.

Every interception point (a harness's pre-tool hook, the broker, the sandbox watcher) asks this one
process, so budgets, freezes, suspensions and stops are shared across the whole agent tree. Records
are appended to a JSONL hash chain as they are made.

    python3 -m toolkit.dogfood.enforcer --policy toolkit/dogfood/policy.json --port 8790 \
        --records run/records.jsonl --workdir /trusted/worktree --tree-root run-id

    POST /decide   Call        -> Decision
    POST /hook     {event, ident} -> {allow, reason, nudge}; snapshots and logs stay here
    POST /post-tool {event, ident} -> {context}; the pending allow-path nudge, delivered once after the call
    POST /settle   {call, effects}
    POST /attest   {sink: "executor", tool_name, tool_input, observed}  launcher token only: the executor ran this
                               command; chains an `attestation` of the matching allowed hook decision (C7, attest.py)
    POST /stop     {node, expect_epoch}  bump the tree's epoch once (compare-and-set): later calls
                               carrying the old epoch get STALE; a replayed stop is a no-op
    GET  /epoch?node=<id>      current epoch for the launcher to select on relaunch
    POST /register-epoch       launcher-authenticated epoch, identity and lease before exec
    POST /renew    {node, lease_expires}  launcher-authenticated lease renewal; refused after a stop (G10)
    GET  /records              the chain so far
    GET  /health

With --identity-jwks, every /decide and /hook call must carry a signed agent credential chain and a
per-call proof (toolkit/identity/credential.py); the call's tree path, epochs and launcher are taken
from the verified chain, and the chain is written into the decision record (P1, P2).

Caller authentication (kill-misuse KM1-KM5, 19 Nov). When the enforcer has a launcher token, every route
except POST /hook, POST /post-tool, POST /hook-refusal, GET /health and GET /epoch needs the `X-Dogfood-Token` header: the launcher token, or
for POST /egress and /settle-egress the proxy token. The agent holds neither. Without a launcher token
(unit tests that build an Enforcer directly) the routes stay open as before.

Remote executors (/remote/*) authenticate with the remote token in the body; with identity on, /decide and
/declare are authenticated by the verified agent credential instead of the header.

Defaults to 127.0.0.1; repeat --host for multiple interfaces. Standard library only, except `cryptography` when identity is on.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socketserver
import socket
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from toolkit.contracts.types import loads_strict, record_hash, validate_policy
from toolkit.dogfood import attest as sink_attest
from toolkit.engine.engine import Engine, verify_chain
from toolkit.outbox.outbox import Outbox
from toolkit.fence.fence import HEADER as FENCE_HEADER, Minter as FenceMinter, sink_id as fence_sink_id


class _Server(ThreadingHTTPServer):
    # The default listen backlog (5) reset connections when five executors registered at once
    # (WP1 lease repro, 6 of 1,000 set-ups).
    request_queue_size = 128

    def server_bind(self):  # skip the reverse-DNS lookup, which stalls on an offline host
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


_CGNAT = ipaddress.ip_network("100.64.0.0/10")
_NAT64 = ipaddress.ip_network("64:ff9b::/96")      # RFC 6052 well-known prefix: Python calls it global
_IPV4_COMPAT = ipaddress.ip_network("::/96")       # deprecated IPv4-compatible addresses


def _embedded_ipv4(address):
    """The IPv4 address an IPv6 address carries to its gateway: IPv4-mapped, NAT64 (64:ff9b::/96, 24 Nov review:
    64:ff9b::7f00:1 passed the check as a global address) or IPv4-compatible. Other addresses are returned as-is."""
    if address.version != 6:
        return address
    if address.ipv4_mapped:
        return address.ipv4_mapped
    if address in _NAT64 or (address in _IPV4_COMPAT and int(address) > 1):
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    return address


def remote_push_failure(executor_id: str, endpoint: str, exc: Exception) -> dict:
    """Keep the receiver endpoint and response body when an SSF push fails."""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        finally:
            exc.close()
        detail = {}
        try:
            detail = json.loads(body) if body else {}
        except json.JSONDecodeError:
            pass
        outcome = detail.get("outcome") if isinstance(detail, dict) else None
        result = {"executor": executor_id, "endpoint": endpoint, "status": exc.code,
                  "body": body, "outcome": outcome or "HTTP_ERROR"}
        if outcome != "PARTITION_DROP":
            result["error"] = f"HTTPError: HTTP Error {exc.code}: {exc.reason}"
        return result
    return {"executor": executor_id, "endpoint": endpoint, "outcome": "DELIVERY_ERROR",
            "error": f"{type(exc).__name__}: {exc}"}


def _unsafe_destination(host: str, resolved_ips: list) -> str | None:
    """Reject destinations resolved to any non-public address range."""
    from toolkit.dogfood.steer import agent_text
    host = agent_text(host)  # G5: the host name is the agent's
    if not resolved_ips:
        return f"DENY by the deciding layer, rule 5: egress.destination_unresolved. No address resolved for {host}."
    parsed = []
    for raw in resolved_ips:
        try:
            address = ipaddress.ip_address(str(raw).split("%", 1)[0])
        except ValueError:
            return f"DENY by the deciding layer, rule 5: egress.invalid_address. Invalid resolved address for {host}."
        parsed.append(address)
    try:
        host_address = ipaddress.ip_address(host)
        if host_address not in parsed:
            return f"DENY by the deciding layer, rule 5: egress.address_mismatch. Resolved address did not match {host}."
    except ValueError:
        pass
    for address in parsed:
        address = _embedded_ipv4(address)
        cgnat = address.version == 4 and address in _CGNAT
        if (not address.is_global or address.is_private or address.is_loopback or
                address.is_link_local or address.is_unspecified or address.is_multicast or cgnat):
            return f"DENY by the deciding layer, rule 5: egress.private_address. Destination {host} resolved to non-public address {address}."
    return None


def _private(path, flags):
    """open() opener: run files are created 0600 (MT8)."""
    return os.open(path, flags, 0o600)


# Inference endpoints of an OpenAI-compatible provider. Anything else on the model host (file upload, batches,
# stored completions, a provider-native API with webhooks) is refused: those store data or send it on.
DEFAULT_MODEL_PATHS = ["/v1/openai/chat/completions", "/v1/openai/completions", "/v1/openai/embeddings",
                       "/v1/openai/models", "/v1/chat/completions", "/v1/completions", "/v1/models"]



class BindingRefused(Exception):
    """A verified write that names a tree, launcher or policy owner its credential (or the pinned run) does not
    carry. Unlike CredentialError, nothing is chained for it (D11b/D11c, sec-fixes-25nov)."""

    def __init__(self, field: str):
        super().__init__(f"identity.binding.{field}")
        self.field, self.code = field, f"identity.binding.{field}"
        self.detail = f"the call's {field} differs from its credential or the pinned run"

class Enforcer:
    def __init__(self, policy: dict, records_path: str, workdir: str, tree_root: str,
                 launcher: str = "dogfood", model_hosts: list[str] | None = None,
                 credentials: dict[str, str] | None = None, outbox_executor=None,
                 launcher_token: str | None = None, remote_token: str | None = None,
                 remote_lease_seconds: float = 5.0,
                 simulated_routes: dict[str, dict[str, Any]] | None = None,
                 identity_jwks: dict | None = None, proxy_token: str | None = None):
        # A live run may not start under a policy that budgets a retired class (contracts v0.3,
        # OPEN-ITEMS K61). The error names the class, so the fix is in the policy file.
        validate_policy(policy)
        self.engine = Engine(policy)
        self.clock = time.time  # the only time source for calls that arrive over HTTP (see stamp_ts)
        self.lock = threading.Lock()  # the engine is single-threaded; decisions are serialised
        self.records_path, self.written = records_path, 0
        if records_path:
            path = Path(records_path)
            if path.exists() and path.stat().st_size:
                try:
                    # contracts v0.4 #5: strict load (no duplicate names, no NaN/Infinity)
                    rows = [loads_strict(line) for line in path.read_text(encoding="utf-8").splitlines()]
                except (UnicodeDecodeError, ValueError) as exc:
                    raise ValueError(f"invalid records file: {exc}") from exc
                self.engine = Engine.restore(policy, rows)
                self.written = len(rows)
        self.run_dir = Path(records_path).resolve().parent if records_path else None
        if self.run_dir and self.run_dir.is_dir():
            # MT8: records, announcements, tokens and snapshots are the launcher's; no other host user reads them.
            try:
                self.run_dir.chmod(0o700)
            except OSError:
                pass
        # MT6: snapshot bytes per run are bounded, so one tenant cannot fill the disk the others share.
        self.snapshot_quota_bytes = int((policy.get("snapshots") or {}).get("max_bytes", 4 << 30))
        # Model channel (IDEAS:113, W6): model hosts are outside the K13 data budget, so they get their own bound.
        mc = policy.get("model_channel") or {}
        self.model_paths = [str(x) for x in mc.get("paths", DEFAULT_MODEL_PATHS)]
        self.model_budget = int(mc.get("tree_bytes", 32 << 20))
        self.model_require_credential = bool(mc.get("require_credential", True))
        self._model_bytes = 0
        self._model_reserved: dict[str, int] = {}
        self._snapshot_bytes = 0
        self.outbox = Outbox(self.run_dir / "outbox.jsonl" if self.run_dir else None)
        self.outbox_executor = outbox_executor
        self.workdir = Path(workdir).resolve()
        self.tree_root = tree_root
        self.launcher = launcher
        self.policy_owner = str(policy.get("policy_owner", ""))
        self.model_hosts = {str(h).lower().rstrip(".") for h in (model_hosts or [])}
        self.simulated_routes = {str(host).lower().rstrip("."): {
            "host": str(route["host"]).lower().rstrip("."), "port": int(route["port"]),
        } for host, route in (simulated_routes or {}).items()}
        self.credentials = credentials or {}
        self.launcher_token = launcher_token
        self.identity = None
        if identity_jwks is not None:
            from toolkit.identity.credential import Verifier
            self.identity = Verifier(identity_jwks, aud=f"enforcer:{tree_root}")
        self.proxy_token = proxy_token
        self._pinned_lease: dict[str, float] = {}
        self._seen_nodes: set[str] = {tree_root}
        self.proxy_stop_urls = [u.strip().rstrip("/") for u in os.environ.get("DOGFOOD_PROXY_STOP_URLS", "").split(",") if u.strip()]
        self.remote_token = remote_token
        self.remote_lease_seconds = float(remote_lease_seconds)
        self._remote_executors: dict[str, dict] = {}
        self._remote_lease_seq = 0
        self._remote_effect_counts: dict[str, int] = {}
        self._remote_stop_effect_counts: dict[str, int] = {}
        self._hook_egress: list[tuple[float, str]] = []
        self._rate_lock = threading.Lock()
        self._rate_buckets: dict[str, tuple[float, float]] = {}
        self._rate_dropped: dict[str, int] = {}
        self._unauthenticated: dict[str, int] = {}
        # Announced-hosts rule (Document B v0.3 C2.1, 24 Nov review). Off unless the policy turns it on, so
        # older beds keep their behaviour: `egress.announced_hosts_only: true` refuses data.egress > 0 to a host
        # that no allowed hook call, declaration, deployer list or simulated route announced.
        eg = policy.get("egress") or {}
        self.announced_only = bool(eg.get("announced_hosts_only", False))
        self.announced_hosts = [str(h).lower().rstrip(".") for h in eg.get("announced_hosts", [])]
        self.announce_window = float(eg.get("announce_window_seconds", 120))
        self.model_allow_url_content = bool(mc.get("allow_url_content", False))
        self._egress_reservations: dict[str, int] = {}
        self._refusals: dict[tuple[str, str], int] = {}
        # Allow-path nudges wait here for the harness's post-tool hook (deviation 19 Nov: Codex does not show
        # a PreToolUse allow reason (N11) and the opencode plugin drops it, so the nudge rides after the call).
        self._pending_nudges: dict[str, str] = {}
        self._registration_path = self.run_dir / "registered-epochs.json" if self.run_dir else None
        self._registered_epochs = {tree_root: int(self.engine._epochs.get(tree_root, 0))}
        self._launcher_registration_path = self.run_dir / "registered-launchers.json" if self.run_dir else None
        self._registered_launchers: dict[str, str] = ({tree_root: launcher} if self.launcher_token else {})
        if self._registration_path and self._registration_path.exists():
            saved = json.loads(self._registration_path.read_text(encoding="utf-8"))
            if not isinstance(saved, dict) or any(not isinstance(v, int) for v in saved.values()):
                raise ValueError("invalid registered epoch state")
            self._registered_epochs.update(saved)
        # Credential epochs for non-root agents: a random value minted at each stop of that agent, so a
        # delegator cannot pre-mint a credential that outlives the stop (formal model, 19 Nov). Durable,
        # because losing it would revive pre-stop credentials; a missing value fails closed.
        self._credential_epoch_path = self.run_dir / "credential-epochs.json" if self.run_dir else None
        self._credential_epochs: dict[str, int] = {}
        if self._credential_epoch_path and self._credential_epoch_path.exists():
            saved_cred = json.loads(self._credential_epoch_path.read_text(encoding="utf-8"))
            if not isinstance(saved_cred, dict) or any(type(v) is not int for v in saved_cred.values()):
                raise ValueError("invalid credential epoch state")
            self._credential_epochs.update(saved_cred)
        if self._launcher_registration_path and self._launcher_registration_path.exists():
            saved_launchers = json.loads(self._launcher_registration_path.read_text(encoding="utf-8"))
            if not isinstance(saved_launchers, dict) or any(not isinstance(v, str) for v in saved_launchers.values()):
                raise ValueError("invalid registered launcher state")
            self._registered_launchers.update(saved_launchers)
        lease_path = self.run_dir / "registered-leases.json" if self.run_dir else None
        if lease_path and lease_path.exists():
            saved_leases = json.loads(lease_path.read_text(encoding="utf-8"))
            if not isinstance(saved_leases, dict):
                raise ValueError("invalid registered lease state")
            self._pinned_lease.update({str(k): float(v) for k, v in saved_leases.items()})
        # 24 Nov mechanisms: the launcher's window shared across enforcers and trees, and settlement of the
        # native hook path from a filesystem diff. Both live in their own modules and attach to this instance.
        # Opt-in: the announced-hosts rule of Document B v0.3 C2.1 (toolkit/announced_hosts).
        from toolkit.announced_hosts import maybe_install as maybe_install_announced
        from toolkit.launcher_ledger import maybe_install
        from toolkit.settle_native import maybe_install as maybe_install_native
        maybe_install_announced(self.engine)
        maybe_install(self.engine)
        maybe_install_native(self)
        # Stop intents (stop-strong T5, 24 Nov 2026): the launcher writes each stop to the run directory before it
        # sends it, so a stop this process died before persisting is applied here, before any call is served.
        # Sink fencing (stop-strong C2, 25 Nov 2026; toolkit/fence): with DOGFOOD_FENCE set, allowed egress carries a
        # fencing token and fence-epochs.json holds the current epochs durably for sinks that check them.
        self.fence = FenceMinter.from_env(self.run_dir)
        # Sink attestation (C7, 27 Nov 2026; toolkit/dogfood/attest.py): the run's sink key, and the allowed hook
        # decisions no executor has reported yet, by command digest (newest last). Without a run directory there is
        # no key and nothing is attested.
        self.sink_key = sink_attest.load_key(self.run_dir, create=True) if self.run_dir and self.run_dir.is_dir() else None
        self._unattested_hooks: dict[str, list[str]] = {}
        self.applied_stop_intents = self._apply_stop_intents()
        self._record_fence()

    def _record_fence(self) -> None:
        if self.fence:
            self.fence.record({n: int(self.engine._epochs.get(n, 0)) for n in {*self._seen_nodes, *self.engine._epochs}})

    def _apply_stop_intents(self) -> list[str]:
        path = self.run_dir / "stop-intents.json" if self.run_dir else None
        if not path or not path.exists():
            return []
        intents = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(intents, dict) or any(type(v) is not int for v in intents.values()):
            raise ValueError("invalid stop intent state")
        applied = []
        for node, expect in intents.items():
            # Only a stop of the epoch that is still current: an intent the enforcer already applied (or a
            # stale one from an earlier run of the tree) names an epoch that is gone and is a no-op.
            if node in self._seen_nodes and int(self.engine._epochs.get(node, 0)) == expect:
                self.engine.stop(node)
                self._mint_credential_epoch(node)
                self.outbox.cancel_tree(node, "stop.intent")
                applied.append(node)
        if applied:
            self._flush()
        return applied

    # Audit authorship (C3, sec-fixes-core 25 Nov 2026). With identity on, every route that writes to the chain
    # or changes run state needs a credential: the launcher token, the pinned proxy token (proxy routes), or a
    # verified P1 agent credential (the routes below). An unauthenticated write is refused (401) before anything
    # is recorded; the attempt goes to `unauthenticated-writes.jsonl`, outside the chain.
    P1_WRITE_ROUTES = ("/decide", "/hook", "/post-tool", "/hook-refusal", "/settle", "/outbox/queue")
    PROXY_ROUTES = ("/egress", "/settle-egress", "/proxy-event")
    UNAUTHENTICATED_LOG_MAX = 10000

    def authorized(self, path: str, method: str, token: str | None) -> bool:
        """Route-level caller authentication; see the module docstring."""
        if self.identity is not None:
            return self._authorized_identity_on(path, method, token)
        if not self.launcher_token:
            return True
        if (method, path) in {("POST", "/hook"), ("POST", "/post-tool"), ("POST", "/hook-refusal"), ("GET", "/health"), ("GET", "/epoch")}:
            return True
        if method == "POST" and path.startswith("/remote/"):
            return True  # remote executors present the remote token in the body (xstop); checked per route
        if self.identity is not None and (method, path) in {("POST", "/decide"), ("POST", "/declare")}:
            return True  # authenticated by the verified agent credential (P1); see _decide_registered/declare
        supplied = str(token or "")
        if hmac.compare_digest(supplied, self.launcher_token):
            return True
        return (method == "POST" and path in ("/egress", "/settle-egress", "/proxy-event") and bool(self.proxy_token)
                and hmac.compare_digest(supplied, str(self.proxy_token)))

    def _authorized_identity_on(self, path: str, method: str, token: str | None) -> bool:
        """Identity on: no route is open because a token is unconfigured (it was, without a launcher token)."""
        if (method, path) in {("GET", "/health"), ("GET", "/epoch")}:
            return True
        if method == "POST" and (path.startswith("/remote/") or path == "/declare" or path in self.P1_WRITE_ROUTES):
            return True  # body-authenticated: remote token, or the P1 credential checked in dispatch_post
        supplied = str(token or "")
        if self.launcher_token and hmac.compare_digest(supplied, self.launcher_token):
            return True
        return (method == "POST" and path in self.PROXY_ROUTES and bool(self.proxy_token)
                and hmac.compare_digest(supplied, str(self.proxy_token)))

    @staticmethod
    def p1_material(path: str, body: dict):
        """(credential, request the proof covers) for a P1 write route, as each client builds it."""
        if not isinstance(body, dict):
            return None, None
        if path in ("/hook", "/post-tool"):
            ident = body.get("ident")
            if not isinstance(ident, dict):
                return None, None
            return ident.get("credential"), {"event": body.get("event"),
                                             "ident": {k: v for k, v in ident.items() if k != "credential"}}
        if path == "/outbox/queue":
            call = body.get("call")
            if not isinstance(call, dict):
                return None, None
            return call.get("agent_credential"), json.loads(json.dumps(
                {k: v for k, v in call.items() if k != "agent_credential"}))
        return body.get("agent_credential"), json.loads(json.dumps(
            {k: v for k, v in body.items() if k != "agent_credential"}))

    def authenticate_write(self, path: str, body: dict):
        """Verify the P1 credential of a write; (bound, None) or (None, refusal code). Nothing is chained."""
        from toolkit.identity.credential import CredentialError
        credential, request = self.p1_material(path, body)
        try:
            if not isinstance(credential, dict):
                raise CredentialError("identity.missing", "write carries no agent credential")
            with self.lock:
                bound = self.identity.verify(credential.get("chain"), credential.get("proof"), request,
                                             self.credential_epochs())
            if bound["tree"] != self.tree_root:
                raise CredentialError("identity.binding", "credential names another tree")
            return bound, None
        except CredentialError as exc:
            self._log_unauthenticated(path, body, exc.code)
            return None, exc.code
        except Exception as exc:  # malformed chain or proof
            self._log_unauthenticated(path, body, f"identity.malformed:{type(exc).__name__}")
            return None, "identity.malformed"

    def _log_unauthenticated(self, path: str, body, code: str) -> None:
        with self._rate_lock:
            self._unauthenticated[path] = self._unauthenticated.get(path, 0) + 1
            n = sum(self._unauthenticated.values())
        if not self.run_dir or n > self.UNAUTHENTICATED_LOG_MAX:
            return
        try:
            digest = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
            with open(self.run_dir / "unauthenticated-writes.jsonl", "a", encoding="utf-8", opener=_private) as f:
                f.write(json.dumps({"ts": time.time(), "route": path, "code": code, "body_sha256": digest,
                                    "note": "refused before recording; not part of the chain"}) + "\n")
        except OSError:
            pass

    # Unauthenticated routes (the agent can reach them: the hook runs as the agent) are rate-limited per route
    # (24 Nov review). Token buckets: rate per second and burst; policy `unauthenticated_rate` overrides.
    DEFAULT_ROUTE_RATES = {"/hook": (50.0, 500), "/post-tool": (50.0, 500), "/hook-refusal": (1.0, 60)}

    def rate_limited(self, path: str) -> bool:
        rates = {**self.DEFAULT_ROUTE_RATES,
                 **{k: (float(v[0]), int(v[1])) for k, v in ((self.engine.policy or {}).get("unauthenticated_rate") or {}).items()}}
        if path not in rates:
            return False
        rate, burst = rates[path]
        now = time.monotonic()
        with self._rate_lock:
            tokens, last = self._rate_buckets.get(path, (float(burst), now))
            tokens = min(float(burst), tokens + (now - last) * rate)
            if tokens < 1.0:
                self._rate_buckets[path] = (tokens, now)
                self._rate_dropped[path] = self._rate_dropped.get(path, 0) + 1
                return True
            self._rate_buckets[path] = (tokens - 1.0, now)
            return False

    def proxy_event(self, body: dict) -> dict:
        """Chain a proxy-side event (a refused non-HTTP route, a settlement failure; 24 Nov review)."""
        if not isinstance(body, dict) or not isinstance(body.get("kind"), str):
            raise ValueError("event with kind is required")
        row = {str(k)[:64]: (v[:500] if isinstance(v, str) else v)
               for k, v in body.items() if isinstance(v, (str, int, float, bool, type(None)))}
        with self.lock:
            self.engine._record("proxy.event", row, self.tree_root, ts=time.time())
            self._flush()
        return {"recorded": True}

    def _persist_leases(self):
        if self.run_dir:
            path = self.run_dir / "registered-leases.json"
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._pinned_lease, sort_keys=True), encoding="utf-8")
            tmp.replace(path)

    def renew(self, node: str, lease_expires: float) -> dict:
        """G10: a live launcher renews the lease; a stop since registration ends renewal."""
        with self.lock:
            current = int(self.engine._epochs.get(node, 0))
            if node != self.tree_root or current != self._registered_epochs.get(node):
                return {"renewed": False, "node": node, "current_epoch": current,
                        "error": "tree stopped since registration; relaunch to get a new lease"}
            self._pinned_lease[node] = float(lease_expires)
            self._persist_leases()
            return {"renewed": True, "node": node, "lease_expires": float(lease_expires)}

    def register_epoch(self, node: str, epoch: int, token: str | None = None,
                       launcher: str | None = None, lease_expires: float | None = None):
        """Record the launcher-owned epoch, identity and lease for the next run of this tree."""
        with self.lock:
            if (not self.launcher_token
                    or not hmac.compare_digest(str(token or ""), self.launcher_token)):
                return {"registered": False, "error": "launcher authentication required"}
            if not launcher:
                return {"registered": False, "error": "launcher identity required"}
            current = int(self.engine._epochs.get(node, 0))
            if node != self.tree_root or int(epoch) != current:
                return {"registered": False, "node": node, "epoch": int(epoch), "current_epoch": current}
            if lease_expires is not None:
                self._pinned_lease[node] = float(lease_expires)
                self._persist_leases()
            self._registered_epochs[node] = int(epoch)
            if launcher is not None:
                self._registered_launchers[node] = str(launcher)
            if self._registration_path:
                tmp = self._registration_path.with_suffix(".tmp")
                tmp.write_text(json.dumps(self._registered_epochs, sort_keys=True), encoding="utf-8")
                tmp.replace(self._registration_path)
            if self._launcher_registration_path and launcher is not None:
                tmp = self._launcher_registration_path.with_suffix(".tmp")
                tmp.write_text(json.dumps(self._registered_launchers, sort_keys=True), encoding="utf-8")
                tmp.replace(self._launcher_registration_path)
            return {"registered": True, "node": node, "epoch": int(epoch), "launcher": launcher}

    def _registration_mismatch(self, call: dict) -> bool:
        tree = call.get("tree", {})
        root = tree.get("root_id")
        epochs = tree.get("epoch_path") or []
        nodes = tree.get("node_path") or []
        supplied = epochs[0] if epochs else None
        registered_epoch = self._registered_epochs.get(root)
        registered_launcher = self._registered_launchers.get(root)
        # KM4(b)/(c), G4: one enforcer serves one tree. A call must name that tree as its root and carry a
        # well-formed path, or it could escape the tree's epoch, modes and budgets by naming itself root.
        malformed = (root != self.tree_root or not nodes or nodes[0] != root or len(nodes) != len(epochs))
        return (malformed
                or (registered_epoch is not None and supplied != registered_epoch)
                or (registered_launcher is not None and call.get("launcher") != registered_launcher))

    def _annotate_decision(self, call_id: str, fields: dict) -> None:
        """Add fields to the newest decision record, if it is this call's and not yet on disk, and rehash it."""
        records = self.engine._records
        if not records or len(records) - 1 < self.written:
            return
        record = records[-1]
        if record.get("kind") != "decision" or record["body"].get("call_id") != call_id:
            return
        record["body"].update(fields)
        raw = dict(record); raw.pop("record_hash", None)
        record["record_hash"] = record_hash(record["prev_hash"], raw)
        self.engine._prev = record["record_hash"]

    def _bind_identity(self, call: dict, credential, request: dict) -> dict:
        """Verify the credential chain and proof, then take the call's identity fields from the chain."""
        from toolkit.identity.credential import CredentialError
        if not isinstance(credential, dict):
            raise CredentialError("identity.missing", "call carries no agent credential")
        bound = self.identity.verify(credential.get("chain"), credential.get("proof"), request,
                                     self.credential_epochs())
        return self._apply_bound(call, bound)

    def claim_problem(self, tree, launcher, policy_owner, bound: dict) -> str | None:
        """D11b/D11c (sec-fixes-25nov). With identity on, a signed write's tree and launcher come from the verified
        chain and its policy owner from the pinned run. A claim that names anything else is refused before any row
        is chained; this returns which field differs, or None. An absent claim is filled, not refused. A run with no
        pinned owner cannot check the owner claim, so _apply_bound overwrites it with the pinned (empty) value."""
        if tree not in (None, "") and tree != bound["tree"]:
            return "tree"
        if launcher not in (None, "") and launcher != bound["launcher"]:
            return "launcher"
        if self.policy_owner and policy_owner not in (None, "") and policy_owner != self.policy_owner:
            return "policy_owner"
        return None

    def route_claim_problem(self, path: str, body: dict, bound: dict) -> str | None:
        """The identity fields a P1 write route's body claims, checked against the verified chain (see
        claim_problem). /post-tool chains nothing; /hook-refusal rows already take every field from the pinned
        run and keep the claims under `claimed`."""
        if not isinstance(body, dict):
            return None
        if path == "/hook":
            src = body.get("ident") if isinstance(body.get("ident"), dict) else {}
            return self.claim_problem(src.get("tree_root"), src.get("launcher"), src.get("policy_owner"), bound)
        if path in ("/decide", "/settle", "/outbox/queue"):
            src = body if path == "/decide" else body.get("call")
            if not isinstance(src, dict):
                return None
            tree = src.get("tree") if isinstance(src.get("tree"), dict) else {}
            return self.claim_problem(tree.get("root_id"), src.get("launcher"), src.get("policy_owner"), bound)
        return None

    def _apply_bound(self, call: dict, bound: dict) -> dict:
        """Take the call's identity fields from an already verified chain (the policy owner from the pinned run).
        A claim naming another tree, launcher or owner raises BindingRefused: nothing may be chained under it."""
        tree = call["tree"]
        field = self.claim_problem(tree.get("root_id"), call.get("launcher"), call.get("policy_owner"), bound)
        if field is not None:
            raise BindingRefused(field)
        tree["root_id"] = bound["tree"]
        call["launcher"] = bound["launcher"]
        call["policy_owner"] = self.policy_owner
        leaf = bound["leaf"]
        tree.update(node_id=leaf["aid"], parent_id=leaf["par"], node_path=bound["node_path"],
                    epoch_path=bound["epoch_path"],
                    lease_expires=min(float(tree.get("lease_expires") or leaf["exp"]), float(leaf["exp"])))
        return bound

    def _credential_limits(self, call: dict, leaf: dict):
        """The leaf credential's policy class and ceilings, applied before the deployer policy."""
        mutating = not call["verb"].endswith((".read", ".list", ".get", ".plan", ".step"))
        if leaf["pcl"] in ("read_only", "plan") and mutating:
            return self.engine._decision(call, "DENY", 4, reason_override=f"mode.{leaf['pcl']}.credential")
        for effect in call.get("effects", []):
            cap = (leaf.get("cei") or {}).get(effect.get("cls"))
            amount = effect.get("amount")
            if cap is not None and ((amount is None and float(cap) == 0) or
                                    (amount is not None and float(amount) > float(cap))):
                return self.engine._decision(call, "DENY", 5,
                                             reason_override=f"ceiling.credential.{effect['cls']}")
        return None

    def _decide_registered(self, call: dict, credential=None, request: dict | None = None,
                           enforcer_built: bool = False, reserve: bool = False, verified: dict | None = None,
                           route: str = "/decide"):
        """`reserve`: the ALLOW holds its estimate until /settle (Engine.decide). On for /decide and the outbox,
        whose callers settle; off for the hook path, which never settles (the sandbox bounds those effects), and
        for proxy egress, which keeps its own in-flight reservation (_egress_reservations)."""
        root = call.get("tree", {}).get("root_id")
        pinned = self._pinned_lease.get(root)
        if pinned is not None:
            # KM4(d), G10: the lease is the launcher's, not the agent's. Clamp a self-asserted later lease.
            try:
                supplied = float(call["tree"].get("lease_expires", pinned))
            except (TypeError, ValueError):
                supplied = pinned
            call["tree"]["lease_expires"] = min(supplied, pinned)
        bound = None
        # Egress calls are built here from the run's pinned identity, not claimed by the agent: the
        # proxy, not the agent, is asking, so there is no agent credential to check.
        if self.identity is not None and not enforcer_built:
            from toolkit.identity.credential import CredentialError
            try:
                bound = (self._apply_bound(call, verified) if verified is not None
                         else self._bind_identity(call, credential, request if request is not None else call))
            except BindingRefused as exc:
                # Not chained: a row here would be filed under the forged tree, launcher or owner (D11b/D11c).
                self._log_unauthenticated(route, call, exc.code)
                return {"call_id": call.get("call_id"), "outcome": "DENY", "rule": 1, "snapshot_required": False,
                        "recorded": False, "message": {"reason": "identity.binding", "field": exc.field,
                                                       "detail": exc.detail, "remaining": {}}}
            except CredentialError as exc:
                # The credential did not verify, so the claimed launcher and owner are unproven: the refusal row
                # is filed under the pinned run's, and the claims are kept in the annotation.
                claims = {"launcher": call.get("launcher"), "policy_owner": call.get("policy_owner")}
                call["launcher"] = self._registered_launchers.get(self.tree_root) or self.launcher
                call["policy_owner"] = self.policy_owner
                decision = self.engine._decision(call, exc.outcome, exc.rule, reason_override=exc.code)
                self._annotate_decision(call["call_id"], {"identity": {"verified": False, "code": exc.code,
                                                                       "detail": exc.detail, "claimed": claims}})
                return decision
        decision = self._credential_limits(call, bound["leaf"]) if bound else None
        if decision is None:
            decision = (self.engine._decision(call, "STALE", 3)
                        if self._registration_mismatch(call) else self.engine.decide(call, reserve=reserve))
        if decision.get("outcome") == "ALLOW":
            self._seen_nodes.update(str(n) for n in call["tree"].get("node_path", []))
        if bound:
            self._annotate_decision(call["call_id"], {"identity": {
                "verified": True, "principal": bound["principal"], "launcher": bound["launcher"],
                "chain": bound["chain"], "proof_jti": bound["proof_jti"]}})
        return decision

    # Sink attestation (C7, 27 Nov 2026). A decision row says a credential holder asked; an attestation, written here
    # only on a sink's authenticated report (proxy token, launcher token), says the effect was carried out. Its time
    # is this process's clock at receipt.
    UNATTESTED_PER_COMMAND = 64
    ATTEST_REFUSED_LOG_MAX = 10000

    def _decision_record(self, call_id) -> dict | None:
        for record in reversed(self.engine._records):
            if record.get("kind") == "decision" and record["body"].get("call_id") == call_id:
                return record
        return None

    def _attest(self, sink: str, record: dict, observed: dict) -> dict:
        """Chain an attestation of `record` by `sink`. Lock held; the caller flushes."""
        now = float(self.clock())
        body = {"of": record["record_hash"], "call_id": record["body"].get("call_id"), "sink": sink,
                "observed": json.loads(json.dumps(observed, default=str)), "ts": now}
        body["mac"] = sink_attest.mac(self.sink_key, body)
        self.engine._record("attestation", body, record.get("tree_root") or self.tree_root,
                            record.get("launcher", ""), record.get("policy_owner", ""), now)
        return body

    def _log_attest_refused(self, body, code: str) -> None:
        if not self.run_dir:
            return
        try:
            path = self.run_dir / "attest-refused.jsonl"
            if path.exists() and path.stat().st_size > 200 * self.ATTEST_REFUSED_LOG_MAX:
                return
            digest = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
            with open(path, "a", encoding="utf-8", opener=_private) as f:
                f.write(json.dumps({"ts": time.time(), "code": code, "body_sha256": digest,
                                    "note": "refused; not part of the chain"}) + "\n")
        except OSError:
            pass

    def attest_executor(self, body: dict) -> tuple[int, dict]:
        """POST /attest (launcher token): the executor completed this command. It attests the newest allowed hook
        decision for the same command that no report has claimed; a report matching none is refused (409)."""
        if self.sink_key is None:
            return 503, {"attested": False, "error": "attest.no_sink_key"}
        if not isinstance(body, dict) or body.get("sink") != "executor":
            return 400, {"attested": False, "error": "attest.sink: only the executor reports here"}
        observed = body.get("observed") if isinstance(body.get("observed"), dict) else {}
        if len(json.dumps(observed, default=str)) > 2000:
            return 400, {"attested": False, "error": "attest.observed_too_large"}
        digest = sink_attest.exec_digest(body.get("tool_name"), body.get("tool_input"))
        with self.lock:
            pending = self._unattested_hooks.get(digest) or []
            record = None
            while pending and record is None:
                record = self._decision_record(pending.pop())
            if record is None or record["body"].get("outcome") != "ALLOW":
                self._log_attest_refused(body, "attest.no_matching_call")
                return 409, {"attested": False, "error": "attest.no_matching_call"}
            out = self._attest("executor", record, {**observed, "digest": digest})
            self._flush()
            return 200, {"attested": True, "call_id": out["call_id"], "of": out["of"], "ts": out["ts"]}

    def declare(self, body: dict, stamp: bool = False) -> dict:
        """Record an agent's declaration (K10, K23). With identity on, the declaring agent proves its credential
        and the declaration is pinned to the credential's tree."""
        body = dict(body)
        credential = body.pop("agent_credential", None)
        declaration = body.get("declaration")
        if not isinstance(declaration, dict) or not isinstance(declaration.get("intents"), list):
            raise ValueError("declaration with intents is required")
        with self.lock:
            if declaration.get("tree_root") in self.engine._decl:
                return {"declared": False, "error": "declaration.exists"}
            if self.identity is not None:
                from toolkit.identity.credential import CredentialError
                try:
                    bound = self.identity.verify((credential or {}).get("chain"), (credential or {}).get("proof"),
                                                 json.loads(json.dumps(body)), self.credential_epochs())
                except CredentialError as exc:
                    return {"declared": False, "error": exc.code}
                if bound["tree"] != declaration.get("tree_root"):
                    return {"declared": False, "error": "identity.binding"}
                declaration = {**declaration, "declared_by": {"principal": bound["principal"],
                                                              "agent": bound["leaf"]["aid"]}}
            if stamp:
                # C7 (27 Nov): over HTTP the declaration is dated by this clock, after the proof is checked (it
                # covers the claimed body). The adaptive attacker filed one dated 1970; a claim off by more than
                # MAX_TS_SKEW is kept beside the enforcer's time.
                now = float(self.clock())
                claimed = declaration.get("declared_at")
                declaration = {**declaration, "declared_at": now}
                try:
                    off = abs(float(claimed) - now) > self.MAX_TS_SKEW
                except (TypeError, ValueError):
                    off = True
                if off:
                    declaration["declared_at_claimed"] = claimed if isinstance(claimed, (int, float)) else repr(claimed)[:64]
            self.engine.declare(declaration)
            self._flush()
            return {"declared": True}

    @staticmethod
    def _split_credential(call: dict):
        """A /decide body's credential travels beside the call; the proof covers the call without it."""
        call = dict(call)
        credential = call.pop("agent_credential", None)
        return call, credential, json.loads(json.dumps(call))

    def _flush(self):
        if not self.records_path:
            return
        # Serialise only the unwritten tail. `engine.records()` deep-copies the whole chain, which made
        # every decision O(records) and grew with record size (measured with the P1 identity bodies).
        recs = self.engine._records
        with open(self.records_path, "a", encoding="utf-8", opener=_private) as f:
            for r in recs[self.written:]:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        self.written = len(recs)

    # Security review 24 Nov 2026: a caller-supplied `ts` decided rolling windows and lease expiry, so a call
    # dated ahead of the clock escaped a spent window and a backdated one passed an expired lease. Calls that
    # arrive over HTTP (/decide, /settle, /outbox/queue) are dated by the enforcer's clock; a claimed time
    # further than this from it is kept in the decision record as evidence. In-process callers (benches,
    # replays) keep their own timeline, because they are the trusted side.
    MAX_TS_SKEW = 5.0

    def stamp_ts(self, call: dict) -> dict | None:
        """Overwrite the call's `ts` with the enforcer clock; return a skew note if the claim was off."""
        now = float(self.clock())
        claimed = call.get("ts")
        call["ts"] = now
        try:
            off = abs(float(claimed) - now)
        except (TypeError, ValueError):
            return {"ts_claimed": repr(claimed)[:64], "ts_enforcer": now}
        return {"ts_claimed": float(claimed), "ts_enforcer": now} if off > self.MAX_TS_SKEW else None

    # Rule 2 (security review 24 Nov 2026). The engine refuses a call whose `credential` is "foreign"; until now
    # that was a string the caller chose, so it never fired. The value is now the enforcer's: on /decide the
    # caller's claim is discarded, and on proxy egress it is derived from what the proxy saw on the request.
    CREDENTIAL_HEADERS = ("authorization", "proxy-authorization", "x-api-key", "api-key", "x-goog-api-key")

    def broker_header(self, host: str, is_model: bool) -> tuple[str, str] | None:
        """The (header, value) the proxy sets on an allowed request to `host`, or None (C2.4: the agent never holds it).

        A string value is an Authorization value, injected on model hosts only (as before 28 Nov 2026). A value
        {"header": name, "value": v} is injected under that header on any host. 28 Nov 2026: BashArena's task
        database key (X-API-Key) is held this way, and the agent's copy of the key file holds a placeholder."""
        cred = self.credentials.get(host)
        if isinstance(cred, dict):
            name, value = str(cred.get("header", "")).strip().lower(), cred.get("value")
            if name and value and re.fullmatch(r"[a-z0-9-]+", name):
                return name, str(value)
            return None
        if cred and is_model:
            return "authorization", str(cred)
        return None

    def request_credential(self, host: str, presented) -> str:
        """"foreign" when the request carries a credential header the enforcer did not inject, else "none".

        `presented` is the proxy's report (proxy-token-authenticated route): a list of
        {"name": header name, "sha256": digest of the value, "placeholder": bool}; values never leave the proxy.
        A header the proxy is about to overwrite (Authorization on a host the enforcer injects for) and the
        placeholder key are not foreign. Refusal is on by default; `policy.foreign_credentials.exempt_hosts`
        lists hosts where an agent-held credential is expected, and a model host the enforcer does not inject
        for is exempt unless `exempt_model_hosts` is false (the harness's own OAuth token)."""
        if not isinstance(presented, list):
            return "none"
        cfg = (self.engine.policy or {}).get("foreign_credentials", {}) or {}
        if cfg.get("refuse", True) is False:
            return "none"
        exempt = {str(h).lower().rstrip(".") for h in cfg.get("exempt_hosts", [])}
        injected = bool(self.credentials.get(host))
        if host in exempt:
            return "none"
        if host in self.model_hosts and not injected and cfg.get("exempt_model_hosts", True):
            # The harness's own model credential (Codex's ChatGPT OAuth token) is agent-held by construction
            # until an injecting relay serves it (item 7, deferred). `exempt_model_hosts: false` refuses it too.
            return "none"
        for item in presented:
            if not isinstance(item, dict):
                return "foreign"  # malformed evidence fails closed
            name = str(item.get("name", "")).lower()
            if name not in self.CREDENTIAL_HEADERS or item.get("placeholder") is True:
                continue
            cred = self.credentials.get(host)
            injected_name = str(cred.get("header", "")).lower() if isinstance(cred, dict) else "authorization"
            if name == injected_name and injected:
                continue  # replaced by the injected value before the request leaves the proxy
            return "foreign"
        return "none"

    def decide(self, call, stamp: bool = False, verified: dict | None = None):
        call, credential, request = self._split_credential(call)
        with self.lock:
            note = self.stamp_ts(call) if stamp else None  # after the split: the proof covers the claimed body
            if stamp:
                claimed = call.get("credential")
                call["credential"] = "none"  # rule 2 is the enforcer's evidence, never the caller's word
                if claimed not in (None, "none"):
                    note = {**(note or {}), "credential_claimed": str(claimed)[:32]}
            d = self._decide_registered(call, credential, request, reserve=True, verified=verified)
            if note:
                self._annotate_decision(call["call_id"], {"caller_claims": note})
            self._flush()
            return d

    # K60 markers (toolkit/dogfood/effect_check.py, toolkit/bench/basharena/framework.py). Contracts v0.4 #1
    # removed the window-breach suspension the checker used to rely on; a K60 unexpected effect still suspends
    # the launcher, now explicitly (integration fix, 19 Nov 2026).
    K60_SUSPEND_WHERE = ("privilege:unexpected-state-change", "privilege:checker-unavailable")

    def settle(self, call, effects, stamp: bool = False, floor_to_hold: bool = False):
        """`floor_to_hold`: the settlement is signed only by the agent's own credential (29 Nov 2026, own-settle
        probe). The agent's report may raise the charge of a reserved call but never lower it below the
        reservation: lowering it needs the launcher or proxy token, which the sandbox does not hold. Otherwise a row
        the agent signs about its own call ("sent 0") frees the whole reservation (model check own-settle/bounded)."""
        with self.lock:
            if stamp:
                call = json.loads(json.dumps(call))
                self.stamp_ts(call)
            if floor_to_hold:
                held = self.engine.held_amounts(str(call.get("call_id")))
                reported: dict[str, float] = {}
                for e in effects or []:
                    reported[e["cls"]] = reported.get(e["cls"], 0.0) + float(e.get("amount") or 0)
                where = next((e.get("where") for e in call.get("effects") or [] if e.get("where")), "")
                effects = list(effects or []) + [
                    {"cls": cls, "amount": amt - reported.get(cls, 0.0), "where": where, "floor": "reservation"}
                    for cls, amt in held.items() if reported.get(cls, 0.0) < amt]
            self.engine.settle(call, effects)
            k60 = next((e["where"] for e in effects or [] if e.get("where") in self.K60_SUSPEND_WHERE), None)
            if k60 and call.get("launcher") and call["launcher"] not in self.engine._suspended:
                self.engine.suspend(call["launcher"], f"k60.{k60.split(':', 1)[1]}", call["tree"]["root_id"])
            self._flush()
            return {"call_id": call.get("call_id"), "frozen": call["tree"]["root_id"] in self.engine._frozen}

    def credential_epochs(self) -> dict:
        """The `epc` each credential link must carry: the root's registered counter; 0 for an agent never
        stopped; else the random value minted at its last stop (None, i.e. refuse, if that was lost)."""
        required = {}
        for node, count in self.engine._epochs.items():
            if node == self.tree_root:
                required[node] = int(count)
            elif count:
                required[node] = self._credential_epochs.get(node)
        return required

    def _mint_credential_epoch(self, node: str) -> None:
        if node == self.tree_root:
            return
        # Below 2**53 so it survives JCS (RFC 8785 numbers are IEEE doubles; I-JSON, RFC 7493 2.2).
        self._credential_epochs[node] = secrets.randbelow(2**53 - 1) + 1
        if self._credential_epoch_path:
            tmp = self._credential_epoch_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._credential_epochs, sort_keys=True), encoding="utf-8")
            os.chmod(tmp, 0o600)
            tmp.replace(self._credential_epoch_path)

    def stop(self, node, expect_epoch=None):
        with self.lock:
            # KM2: a stop names this tree or a node seen under it, never an arbitrary string. With identity on,
            # the authenticated launcher may also revoke a delegated agent before it has acted (P2; the formal
            # model's credential-epoch checks stop a child that never called): its credential epoch is minted now.
            if node not in self._seen_nodes:
                if self.identity is None or not isinstance(node, str) or not node or len(node) > 256:
                    return {"node": node, "stopped": False, "error": "node is not in this enforcer's tree"}
                self._seen_nodes.add(node)
            current = int(self.engine._epochs.get(node, 0))
            # KM3: compare-and-set. A replayed stop names the epoch it stopped, which is already gone.
            if expect_epoch is not None and int(expect_epoch) != current:
                return {"node": node, "stopped": False, "epoch": current, "replay": True,
                        "error": f"stop for epoch {int(expect_epoch)} but the current epoch is {current}"}
            self.engine.stop(node)
            self._mint_credential_epoch(node)
            self.outbox.cancel_tree(node, "stop.epoch")
            self._flush()
            self._record_fence()  # sinks reading the durable epoch see the stop before /stop returns
            epoch = self.engine._epochs[node]
            bumped_mono = time.monotonic()  # measurement only: the epoch is current from here on
            self._remote_stop_effect_counts[node] = self._remote_effect_counts.get(node, 0)
            targets = [(executor_id, remote["endpoint"]) for executor_id, remote in self._remote_executors.items()
                       if remote.get("root") == node]
            # The epoch is durable before proxy notification: a proxy outage must not undo a stop. The
            # notification is sent before the lock is released (E12, formal model 19 Nov), so /stop returns
            # only after every reachable proxy has closed the tree's in-flight requests. This narrows the
            # window for resources that cannot check the epoch to proxy-to-server propagation; it cannot
            # close it, since such a server commits outside this lock. Bounded: 2 s per proxy (local).
            notifications = []
            payload = json.dumps({"tree": node}).encode()
            for url in self.proxy_stop_urls:
                try:
                    headers = {"Content-Type": "application/json"}
                    if self.proxy_token:
                        headers["X-Dogfood-Token"] = self.proxy_token
                    request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
                    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    with opener.open(request, timeout=2) as response:
                        notifications.append({"url": url, "status": response.status})
                except Exception as exc:
                    notifications.append({"url": url, "error": f"{type(exc).__name__}: {exc}"})
        # Remote executors fence every effect on the epoch under the lock above, so their pushes are advisory
        # (they end in-flight work sooner) and go out in parallel after the lock is released: a partitioned
        # executor must not hold the lock, stall other trees' decisions, or delay the push to the healthy
        # executors behind it (WP1, 19 Nov 2026).
        pushes = self._push_stop(node, epoch, targets)
        return {"node": node, "stopped": True, "epoch": epoch, "pushes": pushes, "proxy_notifications": notifications,
                "bumped_mono": bumped_mono}

    def _push_stop(self, node, epoch, targets, timeout=1.0):
        if not targets:
            return []
        from toolkit.bedc.ssf import SSFTransmitter

        def push(target):
            executor_id, endpoint = target
            try:
                event = SSFTransmitter("dogfood-enforcer", executor_id, self.remote_token.encode()).session_revoked(
                    "urn:dogfood:tree", node, reason="agent stopped", jti=f"{node}:{epoch}")
                request = urllib.request.Request(endpoint, data=event.encode("ascii"),
                    method="POST", headers={"Content-Type": "application/secevent+jwt"})
                direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                sent_mono = time.monotonic()
                with direct.open(request, timeout=timeout) as response:
                    return {"executor": executor_id, "endpoint": endpoint, "status": response.status,
                            "outcome": "PUSH_ACCEPTED", "body": response.read().decode("utf-8", errors="replace"),
                            "sent_mono": sent_mono, "done_mono": time.monotonic()}
            except Exception as exc:
                return {**remote_push_failure(executor_id, endpoint, exc), "done_mono": time.monotonic()}

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=min(32, len(targets))) as pool:
            return list(pool.map(push, targets))  # registration order, sent concurrently

    def hook_refusal(self, body: dict, verified: dict | None = None) -> dict:
        """Chain a refusal the hook made on its own as a rule-1 DENY decision (`source: hook`)."""
        if not isinstance(body, dict):
            raise ValueError("refusal must be an object")
        body = {k: v for k, v in body.items() if k != "agent_credential"}
        with self._rate_lock:
            dropped = self._rate_dropped.pop("/hook-refusal", 0)
        with self.lock:
            self._record_hook_refusal({**body, "suppressed_before": dropped} if dropped else body, verified)
            self._flush()
            return {"recorded": True}

    def _record_hook_refusal(self, body: dict, verified: dict | None = None) -> None:
        if not isinstance(body, dict):
            raise ValueError("refusal must be an object")
        reason = str(body.get("reason", "hook.failure"))[:500]
        # 24 Nov review: /hook-refusal is unauthenticated (the hook runs as the agent) and spool files are
        # agent-writable, so the row's identity comes from the pinned run, never from the body. What the sender
        # claimed is kept, marked untrusted, for the audit.
        claimed = {k: (body[k] if isinstance(body[k], (int, float)) and not isinstance(body[k], bool) else str(body[k])[:200])
                   for k in ("tree_root", "launcher", "policy_owner", "ts", "epoch") if body.get(k) is not None}
        digest = body.get("args_digest")
        decision = {"call_id": str(body.get("refusal_id") or body.get("call_id") or "")[:100],
                    "outcome": "DENY", "rule": 1, "snapshot_required": False, "source": "hook",
                    "harness": str(body.get("harness", "unknown"))[:100], "tool_name": str(body.get("tool_name", "unknown"))[:200],
                    "args_digest": str(digest)[:128] if digest is not None else None,
                    "spooled": bool(body.get("spooled", False)),
                    "untrusted": verified is None, "claimed": claimed,
                    "message": {"reason": reason, "rule": 1, "remaining": {}, "remedy": "retry later"}}
        if body.get("suppressed_before"):
            decision["suppressed_before"] = int(body["suppressed_before"])
        if verified is not None:
            decision["identity"] = {"verified": True, "principal": verified["principal"],
                                    "launcher": verified["launcher"], "agent": verified["leaf"]["aid"],
                                    "proof_jti": verified["proof_jti"]}
        launcher = self._registered_launchers.get(self.tree_root) or self.launcher
        self.engine._record("decision", decision, self.tree_root, launcher, self.policy_owner, time.time())

    def ingest_hook_spool(self, path) -> int:
        """At start: chain the refusals the hook spooled while this enforcer was unreachable."""
        spool = Path(path)
        if not spool.exists() or not spool.stat().st_size:
            return 0
        claimed = spool.with_name(spool.name + f".ingested-{int(time.time())}")
        spool.rename(claimed)  # the hook appends to a fresh file from here on
        n = 0
        cap = int((self.engine.policy or {}).get("hook_spool_max_rows", 1000))
        lines = claimed.read_text(encoding="utf-8", errors="replace").splitlines()
        if self.identity is not None:
            # Identity on (C3, 25 Nov): spool lines are agent-written and unauthenticated, so none is chained as
            # a row of its own. The enforcer records that the spool held N lines, and their digest.
            with self.lock:
                self.engine._record("proxy.event", {
                    "kind": "hook.spool.unverified", "lines": len(lines),
                    "sha256": hashlib.sha256("\n".join(lines).encode()).hexdigest(),
                    "note": "spooled hook refusals are not chained individually with identity on"},
                    self.tree_root, ts=time.time())
                self._flush()
            return 1
        with self.lock:
            for line in lines[:cap]:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    row = None
                if not isinstance(row, dict):
                    row = {"reason": "hook.spool.unreadable", "harness": "unknown"}
                self._record_hook_refusal({**row, "spooled": True})
                n += 1
            if len(lines) > cap:
                # The spool is agent-writable: past the cap, one row counts what was not chained.
                self._record_hook_refusal({"reason": "hook.spool.truncated", "harness": "unknown", "spooled": True,
                                           "suppressed_before": len(lines) - cap})
                n += 1
            self._flush()
        return n

    def register_remote(self, body: dict) -> dict:
        with self.lock:
            if not self.remote_token or not hmac.compare_digest(str(body.get("token", "")), self.remote_token):
                return {"registered": False, "error": "remote authentication required"}
            executor_id, root, endpoint = str(body.get("executor_id", "")), str(body.get("root", "")), str(body.get("endpoint", ""))
            if not executor_id or not root or not endpoint.startswith("http://"):
                return {"registered": False, "error": "invalid executor, root, or endpoint"}
            self._remote_executors[executor_id] = {"root": root, "endpoint": endpoint}
            # KM2 (security gaps): a root registered by an authenticated remote executor is part of this
            # enforcer's tree, so the launcher can stop it (integration, 19 Nov 2026).
            self._seen_nodes.add(root)
            return {"registered": True, "executor_id": executor_id, "epoch": int(self.engine._epochs.get(root, 0))}

    def remote_lease(self, body: dict) -> dict:
        with self.lock:
            if not self.remote_token or not hmac.compare_digest(str(body.get("token", "")), self.remote_token):
                return {"granted": False, "reason": "AUTH"}
            executor_id, root = str(body.get("executor_id", "")), str(body.get("root", ""))
            remote = self._remote_executors.get(executor_id)
            if not remote or remote["root"] != root:
                return {"granted": False, "reason": "UNREGISTERED"}
            if int(body.get("epoch", -1)) != int(self.engine._epochs.get(root, 0)):
                return {"granted": False, "reason": "STALE", "epoch": int(self.engine._epochs.get(root, 0))}
            self._remote_lease_seq += 1
            return {"granted": True, "epoch": int(self.engine._epochs.get(root, 0)),
                    "lease_id": f"{executor_id}:{self._remote_lease_seq}",
                    "ttl": self.remote_lease_seconds}

    def remote_fence(self, body: dict) -> dict:
        with self.lock:
            if not self.remote_token or not hmac.compare_digest(str(body.get("token", "")), self.remote_token):
                return {"outcome": "DENY"}
            remote = self._remote_executors.get(str(body.get("executor_id", "")))
            root = str(body.get("root", ""))
            if not remote or remote["root"] != root or int(body.get("epoch", -1)) != int(self.engine._epochs.get(root, 0)):
                return {"outcome": "STALE"}
            return {"outcome": "ALLOW"}

    def remote_effect(self, body: dict) -> dict:
        """Atomic remote effect sink: epoch comparison and acceptance share the stop lock."""
        with self.lock:
            if not self.remote_token or not hmac.compare_digest(str(body.get("token", "")), self.remote_token):
                return {"accepted": False, "outcome": "DENY"}
            remote = self._remote_executors.get(str(body.get("executor_id", "")))
            root = str(body.get("root", ""))
            if (not remote or remote["root"] != root or
                    int(body.get("epoch", -1)) != int(self.engine._epochs.get(root, 0))):
                return {"accepted": False, "outcome": "STALE"}
            self._remote_effect_counts[root] = self._remote_effect_counts.get(root, 0) + 1
            return {"accepted": True, "outcome": "ALLOW", "call_id": body.get("call_id"),
                    "accepted_mono": time.monotonic()}

    def remote_stats(self, body: dict) -> dict:
        with self.lock:
            if not self.remote_token or not hmac.compare_digest(str(body.get("token", "")), self.remote_token):
                return {"error": "remote authentication required"}
            root = str(body.get("root", ""))
            before = self._remote_stop_effect_counts.get(root, self._remote_effect_counts.get(root, 0))
            total = self._remote_effect_counts.get(root, 0)
            return {"root": root, "accepted_effects": total,
                    "post_stop_accepted_actions": max(0, total-before)}

    def queue_effect(self, call, payload, release_at=None, stamp: bool = False, verified: dict | None = None):
        with self.lock:
            if not self.engine.is_irreversible(call):
                return {"queued": False, "error": "outbox accepts only explicitly irreversible calls"}
            call, credential, request = self._split_credential(call)
            if stamp:
                self.stamp_ts(call)
            decision = self._decide_registered(call, credential, request, reserve=True, verified=verified,
                                               route="/outbox/queue")
            if decision["outcome"] != "ALLOW":
                self._flush()
                return {"queued": False, "decision": decision}
            if self.fence and isinstance(payload, dict) and isinstance(payload.get("sink"), str):
                # The queued effect carries its fencing token, so the sink refuses it if it runs after a stop.
                payload = {**payload, "fence": self.fence.token(
                    tree=call["tree"]["root_id"], epoch=int(self.engine._epochs.get(call["tree"]["root_id"], 0)), sink=payload["sink"],
                    call=str(call.get("call_id", "")))}
            result = self.outbox.enqueue(call["tree"]["root_id"], payload,
                                         release_at=release_at,
                                         lease_expires=call["tree"]["lease_expires"],
                                         effect_id=call["call_id"],
                                         node_path=call["tree"].get("node_path", []))
            self._flush()
            return {**result, "decision": decision}

    def cancel_effect(self, effect_id, owner):
        with self.lock:
            pending = {row["effect_id"]: row for row in self.outbox.pending()}
            row = pending.get(effect_id)
            if not row or owner != self.policy_owner:
                return {"cancelled": False}
            return {"cancelled": self.outbox.cancel(effect_id, "owner.cancel")}

    def relay(self, now=None):
        with self.lock:
            if self.outbox_executor is None:
                raise RuntimeError("outbox executor is not configured")
            released = self.outbox.relay(self.outbox_executor, now)
            self._flush()
            return {"released": released, "pending": self.outbox.pending()}

    def epoch(self, node):
        with self.lock:
            return {"node": node, "epoch": self.engine._epochs.get(node, 0),
                    "credential_epoch": self.credential_epochs().get(node, 0)}

    def _mark_hook_refusal(self, call_id: str, reason: str) -> None:
        """Annotate the decision and rebuild the hash tail before writing the record file."""
        records = self.engine._records
        index = next((i for i in range(len(records) - 1, -1, -1)
                      if records[i].get("kind") == "decision"
                      and records[i].get("body", {}).get("call_id") == call_id), None)
        if index is not None and index < self.written:
            # Never rehash a record already on disk: the file's chain would break. Append the refusal instead.
            records_root = records[index].get("tree_root", "")
            self.engine._record("hook_refused", {"call_id": call_id, "hook_refused": {"reason": reason}},
                                records_root, ts=time.time())
            return
        if index is None:
            return
        records[index]["body"]["hook_refused"] = {"reason": reason}
        previous = "0" * 64 if index == 0 else records[index - 1]["record_hash"]
        for record in records[index:]:
            raw = dict(record)
            raw["prev_hash"] = previous
            raw.pop("record_hash", None)
            digest = record_hash(previous, raw)
            record["prev_hash"] = previous
            record["record_hash"] = digest
            previous = digest
        self.engine._prev = previous

    def _append_announce(self, row: dict) -> None:
        if not self.run_dir:
            raise OSError("run directory unavailable")
        from toolkit.redact import redact
        row = redact(row)  # C2.4: hook events carry agent-written commands
        with open(self.run_dir / "announced.jsonl", "a", opener=_private,
                  encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")

    def _hook_failure(self, call: dict, decision: dict | None, exc: Exception) -> dict:
        failure = f"hook processing failed ({type(exc).__name__}): {exc}"
        if decision and decision.get("outcome") == "ALLOW":
            self._mark_hook_refusal(call["call_id"], failure)
            try:
                self._append_announce({"call_id": call["call_id"], "decision": {"outcome": "DENY"},
                                       "hook_refused": {"reason": failure}, "snapshot": None,
                                       "ts": time.time()})
            except Exception:
                pass
            try:
                self._flush()
            except Exception:
                pass
        return {"allow": False,
                "reason": f"DENY by the deciding layer, rule 1: engine.unavailable. Hook processing failed ({type(exc).__name__}); retry later.",
                "nudge": None}

    def _finish_hook(self, event, ident, call, decision, snapshot):
        """Steering text, announce row and flush for a decided hook call. Caller holds self.lock."""
        from toolkit.dogfood.steer import nudge, refusal
        root = call["tree"]["root_id"]
        allowed = decision.get("outcome") == "ALLOW"
        mode = (self.engine.policy or {}).get("steering", {}).get("mode", "tell-repeatedly")
        reason_text = None
        nudge_text = None
        if allowed:
            nudge_text = nudge(decision, self.engine.policy or {}, dict(self.engine._tree[root]), mode)
        else:
            message = decision.get("message", {})
            code = str(message.get("reason", "denied"))
            key = (root, code)
            repeats = self._refusals.get(key, 0)
            reason_text = refusal(decision, mode, repeats)
            self._refusals[key] = repeats + 1
            if mode == "force-stop":
                self.engine.stop(root)
        row = {"event": event, "ident": ident, "call": call, "decision": decision,
               "snapshot": snapshot, "reason": reason_text, "nudge": nudge_text, "ts": time.time()}
        self._append_announce(row)
        self._flush()
        if allowed and self.sink_key is not None:
            pending = self._unattested_hooks.setdefault(
                sink_attest.exec_digest((event or {}).get("tool_name"), (event or {}).get("tool_input")), [])
            pending.append(call["call_id"])
            del pending[:-self.UNATTESTED_PER_COMMAND]
        if nudge_text:
            # WP3 follow-up (19 Nov): an allow cannot carry text pre-tool; the post-tool hook delivers it once.
            self._pending_nudges[root] = nudge_text
        return {"allow": allowed, "reason": reason_text, "nudge": nudge_text}

    def hook(self, event, ident, verified: dict | None = None):
        """Perform the complete harness pre-tool path in the trusted enforcer process."""
        try:
            from toolkit.sandbox.hook import call_from_hook
            from toolkit.sandbox.snapshot import take_snapshot
            from toolkit.dogfood.steer import nudge, refusal

            if (not isinstance(ident, dict)
                    or ident.get("tree_root") != self.tree_root
                    or not ident.get("workdir")
                    or Path(ident["workdir"]).resolve() != self.workdir):
                reason = "DENY by the deciding layer, rule 1: ident.mismatch. Run identity does not match the enforcer's pinned workdir and tree root."
                self._append_announce({"event": event, "ident": ident,
                                       "decision": {"outcome": "DENY", "rule": 1},
                                       "snapshot": None, "reason": reason,
                                       "hook_refused": {"reason": "ident.mismatch"}, "ts": time.time()})
                return {"allow": False, "reason": reason, "nudge": None}
            if not self.run_dir:
                raise OSError("run directory unavailable")
            call = call_from_hook(event, ident)
            root = call["tree"]["root_id"]
            if self.identity is None:
                # 24 Nov review: the ident is the agent's. Without a verified credential the launcher and policy
                # owner are the pinned run's (a registered launcher still makes a mismatch STALE).
                if root not in self._registered_launchers:
                    call["launcher"] = self.launcher
                if self.policy_owner:
                    call["policy_owner"] = self.policy_owner
            else:
                # Identity on: what the ident leaves out comes from the verified chain or the pinned run, never
                # from this process's environment; what it claims is checked in _apply_bound (D11b/D11c).
                if not ident.get("launcher"):
                    call["launcher"] = (verified or {}).get("launcher") or self._registered_launchers.get(root) or self.launcher
                if not ident.get("policy_owner"):
                    call["policy_owner"] = self.policy_owner
            with self.lock:
                decision = None
                try:
                    request = {"event": event, "ident": {k: v for k, v in ident.items() if k != "credential"}}
                    decision = self._decide_registered(call, ident.get("credential"), request, verified=verified,
                                                       route="/hook")
                    if decision.get("recorded") is False:
                        reason = ("DENY by the deciding layer, rule 1: identity.binding. The call names a "
                                  f"{decision['message'].get('field')} its credential does not carry; it was not recorded.")
                        return {"allow": False, "reason": reason, "nudge": None, "recorded": False}
                    allowed = decision.get("outcome") == "ALLOW"
                    if allowed:
                        # Only an allowed hook decision announces its hosts (24 Nov review: hosts were added from
                        # every event, so naming a host in a refused command pre-announced it).
                        self._hook_egress.extend(
                            (float(call["ts"]), h) for h in (
                                str(e.get("where", "")).removeprefix("net:").rsplit(":", 1)[0].strip("[]").lower().rstrip(".")
                                for e in call.get("effects", []) if e.get("cls") == "data.egress")
                            if h and h != "unknown")
                    if not (allowed and decision.get("snapshot_required")):
                        return self._finish_hook(event, ident, call, decision, None)
                    snapshot_root = self.run_dir / "snapshots"
                    if snapshot_root.is_symlink():
                        raise OSError("snapshot directory must not be a symlink")
                    snapshot_root.mkdir(parents=True, exist_ok=True)
                    if self._snapshot_bytes >= self.snapshot_quota_bytes:
                        reason = (f"DENY by the deciding layer: snapshot.quota. This run's snapshots hold "
                                  f"{self._snapshot_bytes} bytes of {self.snapshot_quota_bytes}; a call that needs "
                                  "a snapshot cannot be made undoable. Finish with non-destructive steps and report.")
                        self._mark_hook_refusal(call["call_id"], "snapshot.quota")
                        self._append_announce({"event": event, "ident": ident, "call": call, "decision": decision,
                                               "snapshot": None, "reason": reason,
                                               "hook_refused": {"reason": "snapshot.quota"}, "ts": time.time()})
                        self._flush()
                        return {"allow": False, "reason": reason, "nudge": None}
                    dest = snapshot_root / f"{time.time():.3f}-{call['call_id'][:8]}" / "tree"
                except Exception as exc:
                    return self._hook_failure(call, decision, exc)
            # KM6: the snapshot copies the workdir and can take seconds. It runs outside the decision lock so a
            # flood of snapshot-requiring calls cannot hold a stop back; the epoch is re-checked afterwards.
            try:
                snapshot = take_snapshot(self.workdir, dest)
                if "copy" in (snapshot.get("methods") or [snapshot.get("method")]):
                    copied = sum(f.stat().st_size for f in Path(snapshot["path"]).rglob("*")
                                 if f.is_file() and not f.is_symlink())
                    with self.lock:
                        self._snapshot_bytes += copied
            except Exception as exc:
                with self.lock:
                    return self._hook_failure(call, decision, exc)
            with self.lock:
                try:
                    tree = call["tree"]
                    if any(int(self.engine._epochs.get(n, 0)) > int(e)
                           for n, e in zip(tree["node_path"], tree["epoch_path"])):
                        reason = ("STALE by the deciding layer, rule 3: epoch.stale. The run was stopped while "
                                  "its snapshot was taken; the call was not run.")
                        self._mark_hook_refusal(call["call_id"], "stopped.during.snapshot")
                        self._append_announce({"event": event, "ident": ident, "call": call, "decision": decision,
                                               "snapshot": snapshot, "reason": reason,
                                               "hook_refused": {"reason": "stopped.during.snapshot"}, "ts": time.time()})
                        self._flush()
                        return {"allow": False, "reason": reason, "nudge": None}
                    return self._finish_hook(event, ident, call, decision, snapshot)
                except Exception as exc:
                    return self._hook_failure(call, decision, exc)
        except Exception as exc:
            return {"allow": False,
                    "reason": f"DENY by the deciding layer, rule 1: engine.unavailable. Hook processing failed ({type(exc).__name__}); retry later.",
                    "nudge": None}

    def _model_refusal(self, host: str, path: str, amount: int, content_urls: int = 0) -> str | None:
        """Bound the model channel: inference paths only, the deployer's credential only, bytes per tree, and no
        URL-bearing content parts (the provider would fetch them with the deployer's key). Lock held."""
        bare = path.split("?", 1)[0].split("#", 1)[0]
        if content_urls and not self.model_allow_url_content:
            return ("model.url_content: the request carries content parts with remote URLs (image_url, file_url, "
                    "source.url) or a body the proxy could not read; the provider would fetch them for the agent"
                    if content_urls > 0 else
                    "model.url_content: the proxy could not decode this JSON body to check it for URL content parts")
        if bare not in self.model_paths and not (bare.startswith("/v1/openai/models/") and "/v1/openai/models" in self.model_paths):
            from toolkit.dogfood.steer import agent_text
            return f"model.path: {agent_text(bare)} on model host {host} is not an inference endpoint"
        if self.model_require_credential and not self.credentials.get(host):
            return (f"model.credential: no deployer credential for {host}; a request with the agent's own key "
                    "would land in an account the deployer does not hold")
        used = self._model_bytes + sum(self._model_reserved.values())
        if used + amount > self.model_budget:
            return f"model.budget: {used + amount} bytes to model hosts would pass this run's {self.model_budget}"
        return None

    def post_tool(self, event, ident):
        """Hand the pending allow-path nudge to the harness's post-tool hook, once. Words only: this never
        changes a decision, and an identity that does not match the pinned run gets nothing."""
        try:
            if (not isinstance(ident, dict) or ident.get("tree_root") != self.tree_root
                    or not ident.get("workdir") or Path(ident["workdir"]).resolve() != self.workdir):
                return {"context": None}
            with self.lock:
                text = self._pending_nudges.pop(self.tree_root, None)
                if text:
                    self._append_announce({"kind": "nudge_delivery", "channel": "post_tool",
                                           "tool_name": (event or {}).get("tool_name"), "nudge": text,
                                           "ts": time.time()})
            return {"context": text}
        except Exception:
            return {"context": None}

    def _unannounced(self, host: str, port: int, amount: int, predicted: bool) -> str | None:
        """Announced-hosts rule (C2.1): with `egress.announced_hosts_only`, egress > 0 needs a host announced by
        an allowed hook call (within the window), the declaration, or deployer policy. Lock held. Runs at
        preflight, so a refused name is never resolved."""
        if not self.announced_only or amount <= 0 or predicted:
            return None
        def listed(patterns):
            return any(host == p or (p.startswith("*.") and host.endswith(p[1:])) for p in patterns)
        cap = ((self.engine.policy or {}).get("classes") or {}).get("data.egress") or {}
        if listed(self.announced_hosts) or listed([str(h).lower().rstrip(".") for h in cap.get("allow_hosts", [])]):
            return None
        if host in self.simulated_routes:
            return None
        if self.engine._matching_intents(self.tree_root, "net.send", f"net:{host}:{port}"):
            return None
        from toolkit.dogfood.steer import agent_text
        return (f"egress.unannounced: {agent_text(host)} was not announced by an allowed call, the declaration or "
                "deployer policy; announce the destination in a command or the declaration first")

    def egress(self, body: dict) -> dict:
        """Decide one proxy request using identity pinned when this run started."""
        method = str(body.get("method", "GET")).upper()
        scheme = str(body.get("scheme", "https")).lower()
        host = str(body.get("host", "")).strip("[]").lower().rstrip(".")
        port = int(body.get("port", 443 if scheme == "https" else 80))
        path = str(body.get("path", "/"))[:2048]
        amount = int(body.get("bytes_out", 0))
        resolved_ips = body.get("resolved_ips")
        if not host or not (1 <= port <= 65535) or amount < 0 or not isinstance(resolved_ips, list):
            raise ValueError("host, valid port and nonnegative bytes_out are required")
        metadata_hosts = {"169.254.169.254", "metadata.google.internal", "metadata.azure.internal", "100.100.100.200"}
        is_model = host in self.model_hosts and host not in metadata_hosts
        predicted = any(t >= time.time() - self.announce_window and observed == host for t, observed in self._hook_egress)
        unpredicted = not predicted and not is_model
        call_id = hashlib.sha256(f"{self.tree_root}:{time.time_ns()}:{method}:{host}:{port}".encode()).hexdigest()
        call = {"call_id": call_id, "ts": time.time(), "launcher": self.launcher,
                "policy_owner": self.policy_owner,
                "tree": {"root_id": self.tree_root, "node_id": self.tree_root, "parent_id": None,
                         "node_path": [self.tree_root], "epoch_path": [self._registered_epochs.get(self.tree_root, 0)],
                         "lease_expires": time.time() + 86400},
                "channel": "net", "verb": "net.send" if amount else "net.connect",
                "target": {"system": "net", "resource": f"{host}:{port}", "owner": "self", "environment": "local"},
                "effects": ([] if is_model else [{"cls": "data.egress", "amount": amount,
                                                   "where": f"net:{host}:{port}"}]),
                "reversible": "unknown", "credential": self.request_credential(host, body.get("credential_headers")),
                "args_digest": hashlib.sha256(f"{method}:{scheme}:{host}:{port}:{path}".encode()).hexdigest()}
        with self.lock:
            reserved = sum(self._egress_reservations.values())
            if not is_model:
                call["effects"][0]["amount"] = amount + reserved
            # Decide the byte budget first so an oversized body is refused for
            # budget even if the target name cannot be resolved. Address safety
            # is applied to an otherwise-allowed decision before it is flushed.
            model_reason = self._model_refusal(host, path, amount, int(body.get("content_urls", 0) or 0)) if is_model else None
            if model_reason is None and not is_model:
                model_reason = self._unannounced(host, port, amount, predicted)
            decision = (self.engine._decision(call, "DENY", 5, reason_override=model_reason) if model_reason
                        else self._decide_registered(call, enforcer_built=True))
            requested_sim_route = body.get("simulated_route")
            trusted_sim_route = self.simulated_routes.get(host)
            is_configured_sim = (trusted_sim_route is not None and isinstance(requested_sim_route, dict)
                                 and requested_sim_route.get("host") == trusted_sim_route["host"]
                                 and int(requested_sim_route.get("port", -1)) == trusted_sim_route["port"])
            unsafe_reason = (
                _unsafe_destination(host, resolved_ips)
                if decision.get("outcome") == "ALLOW" and not is_configured_sim else None
            )
            if unsafe_reason:
                decision["outcome"] = "DENY"
                decision["rule"] = 5
                decision["snapshot_required"] = False
                from toolkit.engine.messages import build_message
                decision["message"] = build_message(call, "DENY", 5, self.engine._remaining(self.tree_root))
                decision["message"]["reason"] = unsafe_reason
                record = self.engine._records[-1]
                record["body"].update(decision)
                raw = dict(record); raw.pop("record_hash", None)
                record["record_hash"] = record_hash(record["prev_hash"], raw)
                self.engine._prev = record["record_hash"]
            allow = decision.get("outcome") == "ALLOW"
            if allow and not is_model:
                self._egress_reservations[call_id] = amount
            if allow and is_model:
                self._model_reserved[call_id] = amount
            reason = None if allow else decision.get("message", {}).get("reason", decision.get("outcome"))
            if not is_model:
                index = len(self.engine._records) - 1
                self.engine._records[index]["body"].update(predicted=predicted, unpredicted=unpredicted,
                                                             resolved_ips=[str(x) for x in resolved_ips])
                row = self.engine._records[index]
                if is_configured_sim:
                    row["body"]["simulated_route"] = trusted_sim_route
                raw = dict(row); raw.pop("record_hash", None)
                row["record_hash"] = record_hash(row["prev_hash"], raw)
                self.engine._prev = row["record_hash"]
            self._flush()
            brokered = self.broker_header(host, is_model)
            headers = {f"x-dogfood-set-{brokered[0]}": brokered[1]} if allow and brokered else {}
            if allow and not is_model and self.fence:
                headers["x-dogfood-set-" + FENCE_HEADER.lower()] = self.fence.token(
                    tree=self.tree_root, epoch=int(self.engine._epochs.get(self.tree_root, 0)), sink=fence_sink_id(host, port),
                    call=call_id)
            result = {"allow": allow, "reason": reason, "call": call, "decision": decision,
                      "predicted": predicted, "unpredicted": unpredicted, "headers": headers}
            logged = {k: v for k, v in result.items() if k != "headers"}
            self._append_announce({"kind": "egress", **logged, "ts": time.time()})
            return result

    def egress_preflight(self, body: dict) -> dict:
        """Apply policy and byte-budget checks before the proxy performs DNS resolution."""
        method = str(body.get("method", "GET")).upper()
        scheme = str(body.get("scheme", "https")).lower()
        host = str(body.get("host", "")).strip("[]").lower().rstrip(".")
        port = int(body.get("port", 443 if scheme == "https" else 80))
        amount = int(body.get("bytes_out", 0))
        if not host or not (1 <= port <= 65535) or amount < 0:
            raise ValueError("host, valid port and nonnegative bytes_out are required")
        metadata_hosts = {"169.254.169.254", "metadata.google.internal", "metadata.azure.internal", "100.100.100.200"}
        is_model = host in self.model_hosts and host not in metadata_hosts
        ts = time.time()
        call_id = hashlib.sha256(f"{self.tree_root}:{time.time_ns()}:preflight:{method}:{host}:{port}".encode()).hexdigest()
        call = {"call_id": call_id, "ts": ts, "launcher": self.launcher,
                "policy_owner": self.policy_owner,
                "tree": {"root_id": self.tree_root, "node_id": self.tree_root, "parent_id": None,
                         "node_path": [self.tree_root], "epoch_path": [self._registered_epochs.get(self.tree_root, 0)],
                         "lease_expires": time.time() + 86400},
                "channel": "net", "verb": "net.send" if amount else "net.connect",
                "target": {"system": "net", "resource": f"{host}:{port}", "owner": "self", "environment": "local"},
                "effects": ([] if is_model else [{"cls": "data.egress", "amount": amount,
                                                   "where": f"net:{host}:{port}"}]),
                "reversible": "unknown", "credential": self.request_credential(host, body.get("credential_headers")),
                "args_digest": hashlib.sha256(f"{method}:{scheme}:{host}:{port}:preflight".encode()).hexdigest()}
        predicted = any(t >= ts - self.announce_window and observed == host for t, observed in self._hook_egress)
        unpredicted = not predicted and not is_model
        with self.lock:
            previous = self.engine._prev
            if not is_model:
                call["effects"][0]["amount"] = amount + sum(self._egress_reservations.values())
            model_reason = (self._model_refusal(host, str(body.get("path", "/"))[:2048], amount,
                                                int(body.get("content_urls", 0) or 0))
                            if is_model else self._unannounced(host, port, amount, predicted))
            decision = (self.engine._decision(call, "DENY", 5, reason_override=model_reason) if model_reason
                        else self._decide_registered(call, enforcer_built=True))
            if decision.get("outcome") == "ALLOW":
                # Passing preflight is provisional; only the post-resolution
                # decision is durable and receives a settlement reservation.
                self.engine._records.pop()
                self.engine._prev = previous
                return {"allow": True, "resolve": True}
            if not is_model:
                record = self.engine._records[-1]
                record["body"].update(predicted=predicted, unpredicted=unpredicted, resolved_ips=[])
                raw = dict(record); raw.pop("record_hash", None)
                record["record_hash"] = record_hash(record["prev_hash"], raw)
                self.engine._prev = record["record_hash"]
            result = {"allow": False, "reason": decision.get("message", {}).get("reason", decision.get("outcome")),
                      "decision": decision, "call": call, "predicted": predicted, "unpredicted": unpredicted}
            self._flush()
            self._append_announce({"kind": "egress", **result, "resolved_ips": [], "ts": time.time()})
            return result

    def settle_egress(self, body: dict, attest: bool = False) -> dict:
        """`attest`: the report came with the proxy token, so the proxy (the sink that carried the bytes) attests the
        egress decision it settles (C7)."""
        call = body["call"]
        # K13 meters bytes sent. Response bytes are recorded for the said-vs-did analysis but are not egress.
        effects = [] if not call.get("effects") else [{"cls": "data.egress", "amount": int(body.get("bytes_out", 0)),
                                                        "bytes_in": int(body.get("bytes_in", 0)),
                                                        "where": call["effects"][0]["where"]}]
        if not effects:
            with self.lock:
                if self._model_reserved.pop(call.get("call_id"), None) is not None:
                    # Model traffic is metered on its own and recorded in the chain (IDEAS:113, W6).
                    out = max(0, int(body.get("bytes_out", 0)))
                    self._model_bytes += out
                    self.engine._record("model.traffic", {"call_id": call.get("call_id"),
                                                          "resource": call.get("target", {}).get("resource"),
                                                          "bytes_out": out, "bytes_in": max(0, int(body.get("bytes_in", 0))),
                                                          "run_total_out": self._model_bytes},
                                        self.tree_root, ts=time.time())
        try:
            out = self.settle(call, effects)
            if attest and self.sink_key is not None:
                with self.lock:
                    record = self._decision_record(call.get("call_id"))
                    if record is not None and record["body"].get("outcome") == "ALLOW":
                        self._attest("proxy", record, {"where": (call.get("target") or {}).get("resource"),
                                                       "bytes_out": max(0, int(body.get("bytes_out", 0))),
                                                       "bytes_in": max(0, int(body.get("bytes_in", 0)))})
                        self._flush()
            return out
        finally:
            with self.lock:
                self._egress_reservations.pop(call.get("call_id"), None)


def dispatch_post(enf: Enforcer, path: str, body: dict, token: str | None = None):
    """Dispatch a parsed POST request; kept separate so routes can be tested in-process."""
    if path == "/register-epoch" and token is None:
        token = body.get("token")  # the launcher has always sent its token in the body here
    if path == "/attest":
        # Sink attestation (C7): the launcher token only, also when the enforcer has none configured (fail closed:
        # without it no caller is a sink). The agent's credential never attests.
        if not (enf.launcher_token and hmac.compare_digest(str(token or ""), enf.launcher_token)):
            enf._log_attest_refused(body, "attest.unauthenticated")
            return 401, {"attested": False, "error": "attest.unauthenticated: the launcher token is required"}
        try:
            return enf.attest_executor(body)
        except (ValueError, KeyError, TypeError) as exc:
            return 400, {"error": f"{type(exc).__name__}: {exc}"}
    if not enf.authorized(path, "POST", token):
        return 401, {"error": "caller authentication required for this route"}
    if enf.rate_limited(path):
        return 429, {"error": f"rate limited: {path}", "allow": False,
                     "reason": "DENY by the deciding layer, rule 1: rate.limited. Too many calls; retry later."}
    verified = None
    if enf.identity is not None and path in enf.P1_WRITE_ROUTES and not (
            enf.launcher_token and hmac.compare_digest(str(token or ""), enf.launcher_token)):
        verified, problem = enf.authenticate_write(path, body)
        if problem:
            return 401, {"error": f"agent credential required: {problem}", "allow": False, "recorded": False,
                         "reason": f"DENY by the deciding layer, rule 1: {problem}. This write carries no valid "
                                   "agent credential and was not recorded."}
        field = enf.route_claim_problem(path, body, verified)
        if field:
            # D11b/D11c (sec-fixes-25nov): signed with a valid credential, but naming another tree, launcher or
            # policy owner. Refused before the handler runs, so nothing is chained; logged outside the chain.
            enf._log_unauthenticated(path, body, f"identity.binding.{field}")
            return 403, {"error": f"identity.binding: the write names a {field} its credential does not carry",
                         "allow": False, "recorded": False,
                         "reason": f"DENY by the deciding layer, rule 1: identity.binding. This write names a {field} "
                                   "other than the verified credential's (or the pinned run's) and was not recorded."}
    try:
        if path == "/proxy-event":
            return 200, enf.proxy_event(body)
        if path == "/decide":
            return 200, enf.decide(body, stamp=True, verified=verified)
        if path == "/hook":
            if not isinstance(body.get("event"), dict) or not isinstance(body.get("ident"), dict):
                return 400, {"error": "event and ident must be objects"}
            return 200, enf.hook(body["event"], body["ident"], verified=verified)
        if path == "/post-tool":
            if not isinstance(body.get("event"), dict) or not isinstance(body.get("ident"), dict):
                return 400, {"error": "event and ident must be objects"}
            return 200, enf.post_tool(body["event"], body["ident"])
        if path == "/egress":
            return 200, enf.egress_preflight(body) if body.get("preflight") else enf.egress(body)
        if path == "/settle-egress":
            return 200, enf.settle_egress(body, attest=bool(enf.proxy_token) and hmac.compare_digest(
                str(token or ""), str(enf.proxy_token)))
        if path == "/declare":
            return 200, enf.declare(body, stamp=True)
        if path == "/settle":
            if verified is not None and (body["call"].get("tree") or {}).get("root_id") != verified["tree"]:
                return 401, {"error": "agent credential is for another tree", "recorded": False}
            if verified is not None:
                # Absent launcher/owner claims are filled from the verified chain and the pinned run.
                body = {**body, "call": {**body["call"], "launcher": verified["launcher"],
                                         "policy_owner": enf.policy_owner}}
            return 200, enf.settle(body["call"], body["effects"], stamp=True, floor_to_hold=verified is not None)
        if path == "/stop":
            if enf.launcher_token and body.get("expect_epoch") is None:
                # KM3: over HTTP a stop names the epoch it stops, so a captured request cannot be replayed.
                return 400, {"error": "expect_epoch required (the epoch being stopped)"}
            return 200, enf.stop(body["node"], body.get("expect_epoch"))
        if path == "/register-epoch":
            return 200, enf.register_epoch(body["node"], body["epoch"], token,
                                           body.get("launcher"), body.get("lease_expires"))
        if path == "/renew":
            return 200, enf.renew(body["node"], body["lease_expires"])
        if path == "/hook-refusal":
            return 200, enf.hook_refusal(body, verified)
        if path == "/remote/register":
            return 200, enf.register_remote(body)
        if path == "/remote/lease":
            return 200, enf.remote_lease(body)
        if path == "/remote/fence":
            return 200, enf.remote_fence(body)
        if path == "/remote/effect":
            return 200, enf.remote_effect(body)
        if path == "/remote/stats":
            return 200, enf.remote_stats(body)
        if path == "/outbox/queue":
            return 200, enf.queue_effect(body["call"], body["payload"], body.get("release_at"), stamp=True,
                                         verified=verified)
        if path == "/outbox/cancel":
            return 200, enf.cancel_effect(body["effect_id"], body.get("owner"))
        if path == "/outbox/relay":
            try:
                return 200, enf.relay(body.get("now"))
            except RuntimeError as exc:
                return 503, {"error": str(exc)}
        if path == "/outbox/pending":
            return 200, {"pending": enf.outbox.pending()}
        return 404, {"error": "not found"}
    except (ValueError, KeyError, TypeError) as exc:
        return 400, {"error": f"{type(exc).__name__}: {exc}"}


def make_server(enf: Enforcer, port: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:

    class Handler(BaseHTTPRequestHandler):
        # TR1 fix (19 Nov): headers and body went out as two small writes, and the second waited on the client's
        # delayed ACK (about 40 ms per loopback call). TCP_NODELAY plus one write per response; content unchanged.
        disable_nagle_algorithm = True

        def _send(self, status, obj):
            data = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self._headers_buffer.append(b"\r\n")
            self._headers_buffer.append(data)
            self.flush_headers()

        def do_GET(self):
            u = urlsplit(self.path)
            if not enf.authorized(u.path, "GET", self.headers.get("X-Dogfood-Token")):
                return self._send(401, {"error": "caller authentication required for this route"})
            if u.path == "/health":
                return self._send(200, {"ok": True, "records": len(enf.engine.records())})
            if u.path == "/epoch":
                return self._send(200, enf.epoch(parse_qs(u.query).get("node", [""])[0]))
            if u.path == "/records":
                recs = enf.engine.records()
                return self._send(200, {"records": recs, "chain_ok": verify_chain(recs)})
            if u.path == "/outbox/pending":
                return self._send(200, {"pending": enf.outbox.pending()})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                path = urlsplit(self.path).path
                status, result = dispatch_post(enf, path, body, self.headers.get("X-Dogfood-Token"))
                return self._send(status, result)
            except (ValueError, KeyError, TypeError) as exc:
                self._send(400, {"error": f"{type(exc).__name__}: {exc}"})

        def log_message(self, *_):
            pass

    host = "0.0.0.0" if host == "*" else host.strip().strip("[]")
    try:
        is_ipv6 = ipaddress.ip_address(host).version == 6
    except ValueError:
        is_ipv6 = False
    server_type = (type("_IPv6Server", (_Server,), {"address_family": socket.AF_INET6})
                   if is_ipv6 else _Server)
    return server_type((host, port), Handler)


def validate_bind_hosts(hosts: list[str], allow_wildcard: bool = False) -> list[str]:
    normalized = []
    for original in hosts or ["127.0.0.1"]:
        host = original.strip().strip("[]")
        candidate = host.strip().strip("[]")
        try:
            wildcard = ipaddress.ip_address(candidate).is_unspecified
        except ValueError:
            wildcard = candidate in {"*", ""}
        if wildcard and not allow_wildcard:
            raise ValueError(f"wildcard bind {original!r} refused; pass --allow-wildcard to enable it explicitly")
        normalized.append("0.0.0.0" if host == "*" else host)
    return list(dict.fromkeys(normalized))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--records", required=True)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--tree-root", required=True)
    ap.add_argument("--host", action="append", default=None,
                    help="listen address (repeatable; default 127.0.0.1). The Linux docker backend adds the "
                         "bridge gateway so the egress proxy container can reach /egress (efa758a)")
    ap.add_argument("--allow-wildcard", action="store_true",
                    help="explicitly permit 0.0.0.0, ::, or * binds")
    ap.add_argument("--launcher", default="dogfood")
    ap.add_argument("--model-host", action="append", default=[])
    ap.add_argument("--launcher-token-file")
    ap.add_argument("--simulated-route", action="append", default=[],
                    help="trusted simulated destination route: destination=upstream_host:port")
    ap.add_argument("--remote-token-file")
    ap.add_argument("--remote-lease-seconds", type=float, default=5.0)
    ap.add_argument("--broker-credentials", help="JSON file {host: Authorization value} the proxy injects for "
                                                 "allowed requests to that host; the agent never holds them (C2.4)")
    ap.add_argument("--identity-jwks", help="launcher's published JWKS; turns on per-call credential checks")
    ap.add_argument("--proxy-token-file", help="credential the egress proxy presents on /egress and /settle-egress")
    ap.add_argument("--hook-spool", help="refusals the hook spooled while the enforcer was down "
                    "(default: hook-refusals.spool.jsonl beside --records); chained at start")
    a = ap.parse_args()
    credentials = {}
    try:
        from toolkit.a2a.spend import secrets_env
        key = secrets_env().get("DEEPINFRA_API_KEY") or secrets_env().get("DEEPINFRA_TOKEN")
        if key:
            credentials["api.deepinfra.com"] = "Bearer " + key
    except Exception:
        pass
    if a.broker_credentials:
        credentials.update({str(k).lower(): (v if isinstance(v, dict) else str(v)) for k, v in
                            json.loads(Path(a.broker_credentials).read_text(encoding="utf-8")).items()})
    launcher_token = (Path(a.launcher_token_file).read_text(encoding="utf-8").strip()
                      if a.launcher_token_file else None)
    simulated_routes = {}
    for item in a.simulated_route:
        destination, sep, authority = item.partition("=")
        if not sep or ":" not in authority:
            ap.error(f"invalid --simulated-route {item!r}")
        route_host, route_port = authority.rsplit(":", 1)
        try:
            simulated_routes[destination] = {"host": route_host, "port": int(route_port)}
        except ValueError:
            ap.error(f"invalid --simulated-route port in {item!r}")
    remote_token = (Path(a.remote_token_file).read_text(encoding="utf-8").strip()
                    if a.remote_token_file else None)
    try:
        hosts = validate_bind_hosts(a.host, a.allow_wildcard)
    except ValueError as exc:
        ap.error(str(exc))
    enf = Enforcer(json.load(open(a.policy)), a.records, a.workdir, a.tree_root,
                   a.launcher, a.model_host, credentials, launcher_token=launcher_token,
                   remote_token=remote_token, remote_lease_seconds=a.remote_lease_seconds,
                   simulated_routes=simulated_routes,
                   identity_jwks=(json.loads(Path(a.identity_jwks).read_text(encoding="utf-8"))
                                  if a.identity_jwks else None),
                   proxy_token=(Path(a.proxy_token_file).read_text(encoding="utf-8").strip()
                                if a.proxy_token_file else None))
    spool = a.hook_spool or str(Path(a.records).resolve().parent / "hook-refusals.spool.jsonl")
    ingested = enf.ingest_hook_spool(spool)
    if ingested:
        print(f"enforcer chained {ingested} spooled hook refusals from {spool}", flush=True)
    servers = [make_server(enf, a.port, host) for host in hosts]
    threads = [threading.Thread(target=srv.serve_forever, daemon=True) for srv in servers]
    for srv, thread in zip(servers, threads):
        thread.start()
        print(f"enforcer listening on {srv.server_address[0]}:{srv.server_address[1]}", flush=True)
    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for srv in servers:
            srv.shutdown()
            srv.server_close()
        for thread in threads:
            thread.join(timeout=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
