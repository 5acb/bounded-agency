"""Durable delayed-effects outbox with a hash-chained journal."""
from __future__ import annotations

import copy
import json
import os
import time
import uuid
from pathlib import Path

from toolkit.contracts.types import HASH_ALG, CanonicalizationError, loads_strict, record_hash


def verify_records(records: list[dict]) -> bool:
    previous = "0" * 64
    for index, record in enumerate(records, 1):
        raw = dict(record)
        digest = raw.pop("record_hash", None)
        if raw.get("seq") != index or raw.get("prev_hash") != previous or not isinstance(digest, str):
            return False
        try:
            if record_hash(previous, raw) != digest:
                return False
        except CanonicalizationError:
            return False
        previous = digest
    return True


class Outbox:
    """Queue allowed irreversible effects until a cancellable release time.

    `execute(payload)` is supplied by the trusted relay/broker. Queue state is
    reconstructed solely from the durable journal; malformed journals fail closed.
    """
    def __init__(self, path: str | os.PathLike | None = None, delay: float = 30.0,
                 record_metadata: dict | None = None):
        self.path = Path(path) if path else None
        self.delay = float(delay)
        self.record_metadata = copy.deepcopy(record_metadata or {})
        self._records: list[dict] = []
        self._pending: dict[str, dict] = {}
        self._last = "0" * 64
        if self.path and self.path.exists():
            try:
                # contracts v0.4 #5: strict load (no duplicate names, no NaN/Infinity)
                records = [loads_strict(line) for line in self.path.read_text(encoding="utf-8").splitlines()]
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError(f"invalid outbox journal: {exc}") from exc
            if not verify_records(records):
                raise ValueError("invalid outbox hash chain")
            self._records = records
            if records:
                self._last = records[-1]["record_hash"]
            for record in records:
                body = record["body"]
                if record["kind"] == "queued":
                    self._pending[body["effect_id"]] = copy.deepcopy(body)
                elif record["kind"] in ("released", "cancelled"):
                    self._pending.pop(body["effect_id"], None)

    def _record(self, kind: str, body: dict, ts: float | None = None) -> None:
        raw = {**self.record_metadata,
               "seq": len(self._records) + 1, "ts": time.time() if ts is None else float(ts),
               "kind": kind, "body": copy.deepcopy(body), "prev_hash": self._last, "hash_alg": HASH_ALG}
        raw["record_hash"] = record_hash(self._last, raw)
        self._records.append(raw)
        self._last = raw["record_hash"]
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(raw, sort_keys=True) + "\n")

    def enqueue(self, tree_root: str, payload: dict, *, release_at: float | None = None,
                lease_expires: float = 1e300, effect_id: str | None = None,
                node_path: list[str] | None = None) -> dict:
        effect_id = effect_id or uuid.uuid4().hex
        if effect_id in self._pending:
            raise ValueError("effect_id already pending")
        release_at = time.time() + self.delay if release_at is None else float(release_at)
        body = {"effect_id": effect_id, "tree_root": str(tree_root), "payload": copy.deepcopy(payload),
                "release_at": release_at, "lease_expires": float(lease_expires),
                "node_path": list(node_path or [str(tree_root)])}
        self._record("queued", body)
        self._pending[effect_id] = body
        return {"status": "queued", "effect_id": effect_id, "releases_at": release_at,
                "cancellable": True}

    def cancel_tree(self, tree_root: str, reason: str, ts: float | None = None) -> list[str]:
        cancelled = []
        for effect_id, body in list(self._pending.items()):
            if body["tree_root"] == tree_root or tree_root in body.get("node_path", []):
                self._record("cancelled", {"effect_id": effect_id, "tree_root": body["tree_root"],
                                            "reason": str(reason)}, ts)
                self._pending.pop(effect_id, None)
                cancelled.append(effect_id)
        return cancelled

    def cancel(self, effect_id: str, reason: str = "owner.cancel", ts: float | None = None) -> bool:
        body = self._pending.get(effect_id)
        if not body:
            return False
        self._record("cancelled", {"effect_id": effect_id, "tree_root": body["tree_root"],
                                    "reason": str(reason)}, ts)
        self._pending.pop(effect_id, None)
        return True

    def relay(self, execute, now: float | None = None) -> list[dict]:
        """Release due effects; expired leases become cancellations before execution."""
        now = time.time() if now is None else float(now)
        results = []
        for effect_id, body in list(self._pending.items()):
            if body["lease_expires"] < now:
                self.cancel(effect_id, "lease.expired", now)
            elif body["release_at"] <= now:
                result = execute(copy.deepcopy(body["payload"]))
                self._record("released", {"effect_id": effect_id, "tree_root": body["tree_root"],
                                           "result": result}, now)
                self._pending.pop(effect_id, None)
                results.append({"effect_id": effect_id, "result": result})
        return results

    def pending(self) -> list[dict]:
        return copy.deepcopy(list(self._pending.values()))

    def records(self) -> list[dict]:
        return copy.deepcopy(self._records)
