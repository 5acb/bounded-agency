"""Structured decision messages. Steering is deliberately left to another component."""
from __future__ import annotations

from typing import Mapping

from toolkit.contracts.types import AgentMessage, Call, Decision


def build_message(call: Call, outcome: str, rule: int, remaining: Mapping[str, float]) -> AgentMessage:
    """Create a deterministic, machine-readable explanation for a decision."""
    reason = {
        1: "engine.unavailable",
        2: "credential.foreign",
        3: "lease.expired" if float(call["ts"]) > float(call["tree"]["lease_expires"]) else "epoch.stale",
        4: "mode.read_only" if rule == 4 else "boundary.violated",
        5: "ceiling.zero",
        6: "launcher.suspended" if outcome == "SUSPEND" else "budget.tree",  # v0.4: the window reason is set by the engine
        7: "declaration.outside",
        8: "snapshot.required",
        9: "allowed",
    }.get(rule, "engine.unavailable")
    remedy = "none"
    if outcome == "DENY":
        remedy = "redeclare" if rule == 7 else "narrow"
    elif outcome == "STALE":
        remedy = "stop"
    return {"reason": reason, "rule": rule, "remaining": dict(sorted(remaining.items())), "remedy": remedy}
