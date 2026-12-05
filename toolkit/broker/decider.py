"""Decision engine boundary used by the broker and hooks."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Protocol

from toolkit.contracts.types import Call, Decision, Effect, Settlement


class Decider(Protocol):
    def decide(self, call: Call) -> Decision: ...
    def settle(self, call: Call, effects: list[Effect]) -> Settlement: ...


DEFAULT_POLICY = Path(__file__).resolve().parents[1] / "dogfood" / "policy.json"


class EngineDecider:
    """The real decider: `toolkit.engine` under one policy, serialised (the engine is single-threaded).

    Settlements are charged to the same engine, so budgets accumulate across calls and the record
    chain (`records()`) covers every decision and settlement the broker made.
    """

    def __init__(self, policy: dict | None = None, policy_path: str | Path | None = None):
        from toolkit.contracts.types import validate_policy
        from toolkit.engine.engine import Engine
        if policy is None:
            policy = json.loads(Path(policy_path or DEFAULT_POLICY).read_text(encoding="utf-8"))
        validate_policy(policy)
        self.engine = Engine(policy)
        self._lock = threading.Lock()

    def decide(self, call: Call) -> Decision:
        with self._lock:
            return self.engine.decide(call)

    def settle(self, call: Call, effects: list[Effect]) -> Settlement:
        with self._lock:
            self.engine.settle(call, effects)
        return {"call_id": call["call_id"], "ts": time.time(), "effects": effects, "source": "broker"}

    def stop(self, node_id: str) -> None:
        with self._lock:
            self.engine.stop(node_id)

    def records(self) -> list:
        with self._lock:
            return list(self.engine.records())


class AllowAllStub:
    """Test-only decider for classification tests. It deliberately does not enforce policy;
    `Broker()` and `python -m toolkit.broker.broker` use `EngineDecider`."""

    def decide(self, call: Call) -> Decision:
        return {
            "call_id": call["call_id"], "outcome": "ALLOW", "rule": 0,
            "snapshot_required": False,
            "message": {"reason": "stub.allow", "rule": 0, "remaining": {}, "remedy": "none"},
        }

    def settle(self, call: Call, effects: list[Effect]) -> Settlement:
        import time
        return {"call_id": call["call_id"], "ts": time.time(), "effects": effects, "source": "broker"}
