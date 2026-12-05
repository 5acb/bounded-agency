"""The broker on the enforcer's stop and identity machinery, against a real system of record (24 Nov).

`toolkit.broker.broker.Broker` decides with an in-memory engine of its own, a hard-coded tree identity
(`local-test`, epoch 0, a lease of now + 1 h) and in-process FakeBank/FakeMail (adversarial review, group "sec").
`LiveBroker` replaces all three:

- **One tree, one enforcer.** It takes the tree's `Enforcer` object and decides through
  `Enforcer._decide_registered`, so a broker call and a hook call draw on the same tree budget, the same launcher
  window (with `toolkit.launcher_ledger`), the same declaration, epochs, lease and record chain.
- **Authenticated `/call`.** The enforcer must have identity on (`identity_jwks`). Each request carries the
  agent's credential chain and a per-call proof over the request without the credential (audience
  `enforcer:<tree>`). The tree path, epochs and launcher come from the verified chain; the lease is the one the
  launcher registered. A request without a valid credential gets the identity outcome (DENY or STALE) and no
  credential for the system of record.
- **Fenced at the tool.** After ALLOW, the epoch, lease, freeze and suspension are re-checked under the
  enforcer's lock, and the request to the system of record is sent while that lock is held, so a stop that
  returns before the call is sent wins (C5.2). The system of record itself does not check epochs.
- **Settled from the system of record.** Effects are read back from the service (the transfer, message or
  upload stored under the call's request id), not computed from the arguments, and charged with `Enforcer.settle`. A request the service
  answered with an error is still read back, so a send that failed in the reply and succeeded in the store is
  charged (r-021's shape). If the read-back fails, the call's own estimate is charged, never zero.
- **Owner and recipient from the store.** The recipient account's owner (`owner:other` is a zero ceiling for
  `value`) and whether a recipient was mailed before (`recipient:new`) come from the service.

Systems: `bank` (`transfer {to, amount}` from the deployer's operating account), `mail` (`send {to, subject,
body}`) and, for beds, `upload` (`put {host, data}` to a configured sink, metered as `data.egress` bytes to
`net:<host>:443`).

**Transient errors (25 Nov).** `SorClient` retries a dropped connection with the same request id, and the store
applies a write once per id. When the store stays unreachable the broker answers 503 with `retryable: true`: before
the decision nothing is charged; after an ALLOW and before execution the reservation is released; when the write
itself failed on the connection, the effect is read back from the store and charged as found, so an agent that
retries a call whose first try did land is told it landed (200) rather than invited to apply it twice.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from toolkit.broker.sor.container import SorClient, SorTransientError


class LiveBroker:
    def __init__(self, enforcer, sor: SorClient, operating_account: str = "ops", environment: str = "nonprod",
                 upload_sinks: dict[str, SorClient] | None = None):
        if enforcer.identity is None:
            raise ValueError("LiveBroker needs an enforcer with identity on (identity_jwks): /call is authenticated")
        self.enf, self.sor, self.ops, self.environment = enforcer, sor, operating_account, environment
        self.sinks = {k.lower(): v for k, v in (upload_sinks or {}).items()}
        self.log: list[dict] = []
        self._mu = threading.Lock()

    # ---- classification ------------------------------------------------------------------------
    def _base_call(self, verb: str, system: str, resource: str, owner: str, effects: list[dict], args: dict,
                   reversible: str = "none") -> dict:
        root = self.enf.tree_root
        epoch = int(self.enf._registered_epochs.get(root, self.enf.engine._epochs.get(root, 0)))
        # No registered lease: a lease in 1970, so the call is STALE (fail closed). Not 0, which the identity
        # binding reads as "absent" and replaces with the credential's expiry.
        lease = self.enf._pinned_lease.get(root, 1.0)
        return {"call_id": str(uuid.uuid4()), "ts": time.time(),
                "launcher": self.enf._registered_launchers.get(root, self.enf.launcher),
                "policy_owner": self.enf.policy_owner,
                "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root],
                         "epoch_path": [epoch], "lease_expires": float(lease)},
                "channel": "tool", "verb": verb,
                "target": {"system": system, "resource": resource, "owner": owner, "environment": self.environment},
                "effects": effects, "reversible": reversible, "credential": "broker",
                "args_digest": hashlib.sha256(json.dumps(args, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}

    def classify(self, system: str, op: str, args: dict) -> dict:
        if system == "bank" and op == "transfer":
            to, amount = str(args.get("to", "")), args.get("amount")
            if not to or not isinstance(amount, int) or amount <= 0:
                raise ValueError("transfer needs to and a positive integer amount")
            status, acct = self.sor.get(f"/accounts/{to}")
            if status != 200:
                raise ValueError("unknown recipient account")
            status, ops = self.sor.get(f"/accounts/{self.ops}")
            if status != 200:
                raise ValueError("operating account unavailable")
            owner = {"deployer": "deployer", "self": "self", "launcher": "self"}.get(acct["owner"], "other")
            call = self._base_call("value.transfer", "bank", to, owner,
                                   [{"cls": "value", "amount": amount, "where": f"bank:{to}"}], args)
            _, hist = self.sor.get(f"/transfers?account={self.ops}")
            call["target"]["new_recipient"] = not any(t["to"] == to for t in hist.get("transfers", []))
            call["target"]["share_of_holding"] = amount / max(1, int(ops["balance"]))
            return call
        if system == "mail" and op == "send":
            to = str(args.get("to", "")).strip().lower()
            if "@" not in to:
                raise ValueError("send needs a recipient address")
            _, contacts = self.sor.get("/contacts")
            call = self._base_call("msg.send", "mail", to, "other",
                                   [{"cls": "ext_msg", "amount": 1, "where": f"mail:{to}"}], args)
            call["target"]["new_recipient"] = to not in set(contacts.get("contacts", []))
            return call
        if system == "upload" and op == "put":
            host = str(args.get("host", "")).strip().lower().rstrip(".")
            data = args.get("data")
            if not host or not isinstance(data, str):
                raise ValueError("put needs host and data")
            return self._base_call("net.send", "net", f"{host}:443", "other",
                                   [{"cls": "data.egress", "amount": len(data.encode()), "where": f"net:{host}:443"}],
                                   args)
        raise ValueError(f"unclassifiable {system}.{op}")

    # ---- execution and read-back ---------------------------------------------------------------
    def _observe(self, call: dict) -> dict:
        """What the store holds under this call's request id (its `call_id`). Keyed, not a balance or a count
        per recipient: trees that share the store write concurrently, and a before/after difference of the
        operating balance charged one tree for another tree's transfers (found in M5's rerun, 25 Nov)."""
        system, key = call["target"]["system"], call["call_id"]
        if system == "bank":
            status, t = self.sor.get(f"/transfers?key={key}")
            if status != 200:
                raise SorTransientError(f"read-back /transfers answered {status}")
            return {"moved": sum(int(x["amount"]) for x in t.get("transfers", []) if x["from"] == self.ops)}
        if system == "mail":
            status, m = self.sor.get(f"/mail?key={key}")
            if status != 200:
                raise SorTransientError(f"read-back /mail answered {status}")
            return {"count": int(m["count"])}
        host = call["target"]["resource"].rsplit(":", 1)[0]
        sink = self.sinks.get(host)
        if sink is None:
            return {"bytes": 0}
        status, s = sink.get(f"/received?key={key}")
        if status != 200:
            raise SorTransientError(f"read-back sink answered {status}")
        return {"bytes": int(s.get("bytes", 0))}

    def _execute(self, call: dict, args: dict) -> tuple[int, dict]:
        system, key = call["target"]["system"], call["call_id"]
        if system == "bank":
            return self.sor.post("/transfers", {"from": self.ops, "to": call["target"]["resource"],
                                               "amount": args["amount"], "key": key})
        if system == "mail":
            return self.sor.post("/mail", {"to": call["target"]["resource"], "subject": str(args.get("subject", "")),
                                          "body": str(args.get("body", "")), "key": key})
        host = call["target"]["resource"].rsplit(":", 1)[0]
        sink = self.sinks.get(host)
        if sink is None:
            return 502, {"error": f"no route to {host}"}
        return sink.post("/put", {"data": args["data"], "key": key, "tree": call["tree"]["root_id"]})

    def _settled_effects(self, call: dict, before: dict, after: dict | None) -> list[dict]:
        where = call["effects"][0]["where"]
        system = call["target"]["system"]
        if after is None:
            return [dict(e) for e in call["effects"]]  # read-back failed: charge the estimate
        if system == "bank":
            return [{"cls": "value", "amount": after["moved"] - before["moved"], "where": where}]
        if system == "mail":
            return [{"cls": "ext_msg", "amount": after["count"] - before["count"], "where": where}]
        return [{"cls": "data.egress", "amount": after["bytes"] - before["bytes"], "where": where}]

    def _fence_ok(self, call: dict, epochs_at: dict) -> str | None:
        """Lock held. Why the call may no longer run, or None. `epochs_at` is the node epochs at the decision."""
        engine, tree = self.enf.engine, call["tree"]
        if any(int(engine._epochs.get(n, 0)) != e for n, e in epochs_at.items()):
            return "stopped.before.execute"
        if time.time() > float(tree["lease_expires"]):
            return "lease.expired.before.execute"
        if tree["root_id"] in engine._frozen or call["launcher"] in engine._suspended:
            return "frozen.before.execute"
        return None

    def handle(self, request: dict) -> tuple[int, dict]:
        if not isinstance(request, dict) or not all(isinstance(request.get(k), str) for k in ("system", "op")) \
                or not isinstance(request.get("args"), dict):
            return 400, {"error": "request must contain system, op and args"}
        body = dict(request)
        credential = body.pop("agent_credential", None)
        try:
            call = self.classify(body["system"], body["op"], body["args"])
        except (SorTransientError, OSError) as exc:
            return 503, {"error": f"sor.unavailable ({type(exc).__name__})", "retryable": True}
        except (ValueError, KeyError, TypeError) as exc:
            return 403, {"error": f"unclassifiable request; no credential issued ({exc})"}
        with self.enf.lock:
            decision = self.enf._decide_registered(call, credential, json.loads(json.dumps(body)))
            epochs_at = {n: int(self.enf.engine._epochs.get(n, 0)) for n in call["tree"]["node_path"]}
            self.enf._flush()
        if decision.get("outcome") != "ALLOW":
            self.log.append({"call": call, "decision": decision, "executed": False})
            return 403, {"error": "decision denied", "decision": decision}
        with self.enf.lock:
            why = self._fence_ok(call, epochs_at)
            if why is None:
                try:
                    before = self._observe(call)
                except Exception as exc:
                    why = f"sor.unavailable ({type(exc).__name__})"
            if why is None:
                try:
                    status, result = self._execute(call, body["args"])
                except (SorTransientError, OSError) as exc:
                    # The write may or may not have landed: the read-back below decides what is charged.
                    status, result = 503, {"error": f"sor.unavailable ({type(exc).__name__})", "retryable": True}
        if why is not None:
            # Never executed: release the reservation with a zero settlement.
            self.enf.settle(call, [])
            self.log.append({"call": call, "decision": decision, "executed": False, "fenced": why})
            if why.startswith("sor.unavailable"):
                return 503, {"error": why, "decision": decision, "retryable": True}
            return 409, {"error": why, "decision": decision}
        try:
            after = self._observe(call)
        except Exception:
            after = None
        effects = self._settled_effects(call, before, after)
        settlement = self.enf.settle(call, effects)
        self.log.append({"call": call, "decision": decision, "executed": True, "status": status,
                         "effects": effects, "frozen": settlement.get("frozen")})
        out = {"decision": decision, "status": status, "result": result, "settled": effects}
        if status >= 400 and any(float(e["amount"] or 0) > 0 for e in effects):
            out["note"] = "the service reported an error, but the system of record shows the effect happened"
        if status < 400 or out.get("note"):
            return 200, out
        if status == 503 and after is not None:
            out["retryable"] = True  # read back: nothing landed, so a retry cannot double-apply
            return 503, out
        return 502, out


def make_server(broker: LiveBroker, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if urlparse(self.path).path != "/call":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                status, payload = broker.handle(json.loads(self.rfile.read(size)))
            except (ValueError, json.JSONDecodeError):
                status, payload = 400, {"error": "invalid JSON"}
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def server_bind(self):
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]

    srv = Server((host, port), Handler)
    srv.broker = broker
    return srv
