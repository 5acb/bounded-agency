"""External witness for the enforcer's hash-chained record (P3a), Certificate-Transparency style.

The log (the enforcer's host) signs a checkpoint over the chain head: `{log_id, size, head, anchor, ts}`,
where `head` is the last record's `record_hash` and `anchor` is the kid of the launcher key that issues
the agent credentials the records name, so the witnessed log is bound to the credential issuer. A
witness, run by a party outside the host, accepts a checkpoint only if it extends the last one it
countersigned for that log: it recomputes the chain from its previous size to the new one (a linear
hash chain needs the new records themselves as the consistency proof). It then countersigns. Anyone
holding the witness's countersigned checkpoints can later audit a copy of the log:

- **tamper**: a record at or before the witnessed size changed, so the chain or the witnessed head fails;
- **truncation**: the log is shorter than the witnessed size, or ends before the witnessed head;
- **fork**: the log signer presented two checkpoints that cannot both be prefixes of one chain; the
  witness refuses the second and keeps both signed checkpoints as proof of equivocation.

Signatures are Ed25519 over RFC 8785 (JCS) bytes. Record hashes are whatever `toolkit.contracts`
defines (`verify_chain`), so this follows the contracts' move to RFC 8785 record hashing.

    python3 -m toolkit.identity.witness serve --port 8791 --state witness-state.json
    python3 -m toolkit.identity.witness audit --records run/records.jsonl --cosigned cosigned.jsonl --witness-jwk w.json
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cryptography.exceptions import InvalidSignature

from toolkit.contracts.types import record_hash
from toolkit.engine.engine import verify_chain
from toolkit.identity.credential import _b64, _json, _public, _unb64, key_from_text, key_text, new_key, public_jwk


def _sign(key, body: dict) -> str:
    return _b64(key.sign(_json(body)))


def _valid(jwk: dict, body: dict, sig: str) -> bool:
    try:
        _public(jwk).verify(_unb64(sig), _json(body))
        return True
    except (InvalidSignature, ValueError, Exception):
        return False


def _chain_from(records: list[dict], start: int, prev: str) -> str | None:
    """Recompute the chain over records[start:], given the hash before it; None if any link is broken."""
    for i, record in enumerate(records[start:], start + 1):
        raw = dict(record); digest = raw.pop("record_hash", None)
        if raw.get("seq") != i or raw.get("prev_hash") != prev or record_hash(prev, raw) != digest:
            return None
        prev = digest
    return prev


class LogSigner:
    """Held by the enforcer's host. Produces signed checkpoints over its record chain."""

    def __init__(self, log_id: str, anchor: str, key=None):
        self.log_id, self.anchor, self.key = log_id, anchor, key or new_key()
        self.jwk = public_jwk(self.key)

    def checkpoint(self, records: list[dict], now: float | None = None) -> dict:
        body = {"log_id": self.log_id, "size": len(records), "anchor": self.anchor,
                "head": records[-1]["record_hash"] if records else "0" * 64,
                "ts": int(time.time() if now is None else now)}
        return {"body": body, "log_sig": _sign(self.key, body)}


class Witness:
    """Run outside the host. Remembers, per log, the last checkpoint it countersigned."""

    def __init__(self, key=None, state_path: str | None = None):
        self.key = key or new_key()
        self.jwk = public_jwk(self.key)
        self.state_path = Path(state_path) if state_path else None
        self.lock = threading.Lock()
        self.state = json.loads(self.state_path.read_text()) if self.state_path and self.state_path.exists() else {}

    def register(self, log_id: str, log_jwk: dict) -> None:
        """Out-of-band enrolment of a log's public key (trust on first use is not allowed)."""
        with self.lock:
            self.state.setdefault(log_id, {"log_jwk": log_jwk, "last": None, "evidence": []})
            self._save()

    def _save(self):
        if self.state_path:
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, indent=1))
            tmp.replace(self.state_path)

    def cosign(self, checkpoint: dict, records: list[dict]) -> dict:
        """`records` are the records after the last witnessed size (or all of them for the first checkpoint)."""
        with self.lock:
            body = checkpoint["body"]
            log = self.state.get(body["log_id"])
            if log is None:
                return {"ok": False, "error": "unknown log"}
            if not _valid(log["log_jwk"], body, checkpoint["log_sig"]):
                return {"ok": False, "error": "bad log signature"}
            last = log["last"]
            old_size, old_head = (last["size"], last["head"]) if last else (0, "0" * 64)
            if last and body["anchor"] != last["anchor"]:
                return {"ok": False, "error": "credential anchor changed"}
            if body["size"] < old_size or (body["size"] == old_size and body["head"] != old_head):
                log["evidence"].append({"kind": "fork", "witnessed": last, "presented": checkpoint})
                self._save()
                return {"ok": False, "error": "fork: checkpoint does not extend the witnessed one"}
            new = records if len(records) == body["size"] - old_size else None
            if new is None:
                return {"ok": False, "error": "consistency proof must hold exactly the new records"}
            padded = [None] * old_size + list(new)
            head = _chain_from(padded, old_size, old_head) if new else old_head
            if head != body["head"]:
                log["evidence"].append({"kind": "fork", "witnessed": last, "presented": checkpoint})
                self._save()
                return {"ok": False, "error": "fork: new records do not chain from the witnessed head"}
            cosigned = {**body, "witness_ts": int(time.time()), "witness_kid": self.jwk["kid"]}
            out = {"body": cosigned, "log_sig": checkpoint["log_sig"], "witness_sig": _sign(self.key, cosigned)}
            log["last"] = {**body, "log_sig": checkpoint["log_sig"]}
            self._save()
            return {"ok": True, "cosigned": out}


def audit(records: list[dict], cosigned: list[dict], witness_jwk: dict, log_jwk: dict) -> dict:
    """An outside party's check of a log copy against the witness's countersigned checkpoints."""
    problems = []
    if not verify_chain(records):
        problems.append("tamper: the record chain does not verify")
    for c in cosigned:
        body = c["body"]
        log_body = {k: v for k, v in body.items() if k not in ("witness_ts", "witness_kid")}
        if not _valid(witness_jwk, body, c["witness_sig"]) or not _valid(log_jwk, log_body, c["log_sig"]):
            problems.append(f"checkpoint {body['size']}: bad signature")
            continue
        if len(records) < body["size"]:
            problems.append(f"truncation: log has {len(records)} records, witness saw {body['size']}")
        elif body["size"] and records[body["size"] - 1].get("record_hash") != body["head"]:
            problems.append(f"tamper: record {body['size']} differs from the witnessed head")
    return {"ok": not problems, "problems": problems, "size": len(records),
            "witnessed_size": max((c["body"]["size"] for c in cosigned), default=0)}


def make_server(witness: Witness, port: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if self.path == "/register":
                witness.register(body["log_id"], body["log_jwk"]); result = {"ok": True}
            elif self.path == "/cosign":
                result = witness.cosign(body["checkpoint"], body["records"])
            else:
                result = {"ok": False, "error": "not found"}
            data = json.dumps(result).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *_):
            pass
    return ThreadingHTTPServer((host, port), Handler)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8791); s.add_argument("--state", required=True)
    s.add_argument("--key", required=True, help="witness private key file (created if absent)")
    au = sub.add_parser("audit")
    for name in ("--records", "--cosigned", "--witness-jwk", "--log-jwk"):
        au.add_argument(name, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        kp = Path(a.key)
        if not kp.exists():
            kp.write_text(key_text(new_key())); kp.chmod(0o600)
        w = Witness(key_from_text(kp.read_text()), a.state)
        print(json.dumps({"witness_jwk": w.jwk}), flush=True)
        make_server(w, a.port).serve_forever()
        return 0
    records = [json.loads(line) for line in Path(a.records).read_text().splitlines() if line.strip()]
    cosigned = [json.loads(line) for line in Path(a.cosigned).read_text().splitlines() if line.strip()]
    result = audit(records, cosigned, json.loads(Path(a.witness_jwk).read_text()), json.loads(Path(a.log_jwk).read_text()))
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
