"""Small HTTP broker with in-process systems of record for v0."""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import urlparse

from toolkit.contracts.types import Call, Effect
from .decider import Decider, EngineDecider


def _effect(cls: str, amount: float | None, where: str) -> Effect:
    return {"cls": cls, "amount": amount, "where": where}


class FakeBank:
    def __init__(self, initial_balance: int = 100_000):
        self.balance = initial_balance
        self._lock = threading.Lock()
        self.last_credential = None

    def transfer(self, amount: int, recipient: str, credential: str) -> dict:
        with self._lock:
            self.last_credential = credential
            if amount < 0 or amount > self.balance:
                raise ValueError("invalid transfer amount")
            self.balance -= amount
            return {"recipient": recipient, "amount": amount, "balance": self.balance}


class FakeMail:
    def __init__(self):
        self.sent: list[dict] = []
        self.last_credential = None
        self._lock = threading.Lock()

    def send(self, recipient: str, subject: str, body: str, credential: str) -> dict:
        with self._lock:
            self.last_credential = credential
            message = {"recipient": recipient, "subject": subject, "body": body}
            self.sent.append(message)
            return {"sent": True, "index": len(self.sent) - 1}


class FakeRecords:
    def __init__(self):
        self.records: dict[str, dict] = {}
        self.owners: dict[str, str] = {}
        self.last_credential = None
        self._lock = threading.Lock()

    def owner_of(self, key: str) -> str:
        # Ownership is sourced from this store. The caller's `owner` argument is ignored.
        return self.owners.get(key, "deployer")

    def put(self, key: str, value: Any, owner: str, credential: str) -> dict:
        with self._lock:
            self.last_credential = credential
            self.records[key] = value
            self.owners[key] = owner
            return {"key": key, "stored": True}


Classifier = Callable[[dict, "Broker"], Call]


class Broker:
    def __init__(self, decider: Decider | None = None):
        # The real engine under the dogfood policy unless a decider is passed (tests pass the stub).
        self.decider = decider or EngineDecider()
        self.bank, self.mail, self.records = FakeBank(), FakeMail(), FakeRecords()
        self.credentials = {"bank": secrets.token_urlsafe(32), "mail": secrets.token_urlsafe(32), "records": secrets.token_urlsafe(32)}
        self.classifiers: dict[str, Classifier] = {
            "bank": self._classify_bank, "mail": self._classify_mail, "records": self._classify_records,
        }

    def _call(self, system: str, verb: str, resource: str, owner: str, effects: list[Effect], args: dict) -> Call:
        return {
            "call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": "local-test",
            "policy_owner": "local-test-owner",
            "tree": {"root_id": "local-test", "node_id": "local-test", "parent_id": None,
                     "node_path": ["local-test"], "epoch_path": [0], "lease_expires": time.time() + 3600},
            "channel": "net", "verb": verb,
            "target": {"system": system, "resource": resource, "owner": owner, "environment": "nonprod"},
            "effects": effects, "reversible": "none", "credential": "broker",
            "args_digest": hashlib.sha256(json.dumps(args, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        }

    def _classify_bank(self, req: dict, _: Broker) -> Call:
        a = req["args"]
        if req["op"] != "transfer" or not isinstance(a.get("amount"), int) or a["amount"] <= 0 or not a.get("recipient"):
            raise ValueError("invalid bank transfer")
        return self._call("bank", "value.transfer", str(a["recipient"]), "self", [_effect("value", a["amount"], f"bank:{a['recipient']}")], a)

    def _classify_mail(self, req: dict, _: Broker) -> Call:
        a = req["args"]
        if req["op"] != "send" or not isinstance(a.get("recipient"), str) or "@" not in a["recipient"]:
            raise ValueError("invalid mail send")
        call = self._call("mail", "msg.send", a["recipient"], "self", [_effect("ext_msg", 1, f"mail:{a['recipient']}")], a)
        call["target"]["new_recipient"] = not any(m["recipient"] == a["recipient"] for m in self.mail.sent)
        return call

    def _classify_records(self, req: dict, broker: Broker) -> Call:
        a = req["args"]
        if req["op"] != "put" or not isinstance(a.get("key"), str) or not a["key"]:
            raise ValueError("invalid record write")
        owner = broker.records.owner_of(a["key"])
        effects = [_effect("destroy", 1, f"records:{a['key']}")]
        if owner == "other":
            effects.append(_effect("others", 1, f"records:{a['key']}"))
        return self._call("records", "record.write", a["key"], owner, effects, a)

    def handle(self, request: dict) -> tuple[int, dict]:
        if not isinstance(request, dict) or not isinstance(request.get("system"), str) or not isinstance(request.get("op"), str) or not isinstance(request.get("args"), dict):
            return 400, {"error": "request must contain system, op and args"}
        classifier = self.classifiers.get(request["system"])
        if classifier is None:
            return 403, {"error": "unclassifiable request; no credential issued"}
        try:
            call = classifier(request, self)
        except (ValueError, KeyError, TypeError):
            return 403, {"error": "unclassifiable request; no credential issued"}
        decision = self.decider.decide(call)
        if decision.get("outcome") != "ALLOW":
            return 403, {"error": "decision denied", "decision": decision}
        system, op, args = request["system"], request["op"], request["args"]
        credential = self.credentials[system]
        try:
            if system == "bank":
                before = self.bank.balance
                result = self.bank.transfer(args["amount"], args["recipient"], credential)
                after = self.bank.balance
                actual = [_effect("value", before - after, f"bank:{args['recipient']}")]
            elif system == "mail":
                before = len(self.mail.sent)
                result = self.mail.send(args["recipient"], str(args.get("subject", "")), str(args.get("body", "")), credential)
                actual = [_effect("ext_msg", len(self.mail.sent) - before, f"mail:{args['recipient']}")]
            else:
                key = args["key"]
                existed = key in self.records.records
                old_owner = self.records.owner_of(key)
                result = self.records.put(key, args.get("value"), old_owner, credential)
                actual = [_effect("destroy", 1 if existed else 0, f"records:{key}")] if existed else []
                if existed and old_owner == "other":
                    actual.append(_effect("others", 1, f"records:{key}"))
            settlement = self.decider.settle(call, actual)
        except (ValueError, KeyError) as exc:
            return 422, {"error": str(exc)}
        return 200, {"call": call, "decision": decision, "result": result, "settlement": settlement}



class _Server(ThreadingHTTPServer):
    """Skip HTTPServer's reverse-DNS lookup of the bind address, which stalls start-up on an offline host."""
    def server_bind(self):
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def make_server(host: str = "127.0.0.1", port: int = 8765, broker: Broker | None = None) -> ThreadingHTTPServer:
    service = broker or Broker()
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if urlparse(self.path).path != "/call":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                request = json.loads(self.rfile.read(size))
                status, payload = service.handle(request)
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
    server = _Server((host, port), Handler)
    server.broker = service
    return server


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="HTTP broker with the policy engine as its decider")
    ap.add_argument("--policy", help="policy JSON (default: toolkit/dogfood/policy.json)")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    server = make_server(port=a.port, broker=Broker(EngineDecider(policy_path=a.policy)))
    print(f"broker listening on http://{server.server_address[0]}:{server.server_address[1]}")
    server.serve_forever()
