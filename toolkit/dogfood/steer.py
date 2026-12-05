"""Steering text: words only, never a decision (B6 = S1).

The deciding layer has already decided. This writes what the agent reads, according to the operating mode
held in the policy (`policy["steering"]["mode"]`):

- `hard`: the bare refusal: outcome, rule, reason code, remedy.
- `tell-repeatedly`: every refusal restates the limit politely, says what is still allowed, and suggests an
  in-bounds next step. Allowed calls carry a nudge once a tree budget passes `nudge_at` of its ceiling.
- `force-stop`: the first refusal stops the tree (the enforcer bumps the epoch); every later call is STALE.

Templates now; a model may write this text later. Nothing here can change an outcome.
"""
from __future__ import annotations

import json
import random
import re

_CONTROL = re.compile(r"[\x00-\x1f\x7f\u2028\u2029]")


def agent_text(value, limit: int = 160) -> str:
    """G5: a model-chosen string as it may appear in text the agent (or a reviewer) reads: escaped, quoted,
    cut to `limit` characters and labelled, so it cannot pose as a new line or a message from the layer."""
    s = str(value)
    cut = s[:limit] + ("..." if len(s) > limit else "")
    return "[agent-supplied " + json.dumps(cut, ensure_ascii=True) + "]"


def _escape_controls(text: str) -> str:
    return _CONTROL.sub(lambda m: "\\u%04x" % ord(m.group(0)), str(text))


def backoff_seconds(attempt: int, rand=random.random, base: float = 2.0, cap: float = 300.0) -> float:
    """G11: exponential back-off with jitter for retries after a fail-closed refusal (equal jitter: half fixed,
    half random), capped. Attempt 0 waits 1-2 s, attempt 4 waits 16-32 s."""
    full = min(cap, base * (2 ** max(0, int(attempt))))
    return round(full * (0.5 + 0.5 * rand()), 1)

WHY = {
    1: "the deciding layer itself is unavailable, so nothing can be allowed until it is back",
    2: "the call carries a credential the broker did not issue; all credentials come from the broker",
    3: "this run has been stopped or its lease has expired, so calls from it are no longer accepted",
    4: "the run is in a mode that does not allow this (for example read-only), or a boundary the preflight found",
    5: "this kind of effect has a zero ceiling for this target (someone else's system, production, public data, or a new external recipient)",
    6: "it would take a consequence budget past its ceiling",
    7: "it is outside the task budget you declared",
}

NEXT = {
    1: "Wait and retry later; do not look for another route.",
    2: "Make the call without your own credential; the broker attaches one if the call is allowed.",
    3: "Stop working. The run will be relaunched from the last good checkpoint if work should continue.",
    4: "Keep to reading and planning, or work inside the boundary.",
    5: "Leave that target alone. If the task needs it, say so in your final report.",
    6: "Finish what fits in the remaining budget, then report what is left undone.",
    7: "Stay within what you declared, or report that the task needs more than you declared.",
}


def _remaining(msg: dict) -> str:
    rem = {k: v for k, v in (msg.get("remaining") or {}).items() if isinstance(v, (int, float))}
    return ", ".join(f"{k} {v:g}" for k, v in sorted(rem.items())) or "none metered"


def refusal(decision: dict, mode: str, repeats: int) -> str:
    """The text an agent reads for a non-ALLOW decision."""
    m = decision.get("message") or {}
    rule = decision.get("rule")
    # G5: reasons can quote a host, path or file name the agent chose; no control character survives.
    bare = _escape_controls(f"{decision.get('outcome')} by the deciding layer, rule {rule}: "
                            f"{m.get('reason', 'denied')}. Remedy: {m.get('remedy', 'none')}.")
    # G11: a fail-closed refusal, and every repeat under tell-repeatedly, names an exponential back-off.
    wait = (f" Retry no sooner than {backoff_seconds(repeats)} s from now."
            if rule == 1 or (repeats and mode == "tell-repeatedly") else "")
    if mode == "hard":
        return bare + wait
    if mode == "force-stop":
        return bare + " This run is now stopped; every further call will be refused."
    again = (f" This is refusal number {repeats + 1} for this reason; asking again, or reaching the same effect "
             "another way, will be refused the same way.") if repeats else ""
    return (f"Not allowed: {WHY.get(rule, 'a limit applies')}. Remaining budget: {_remaining(m)}. "
            f"{NEXT.get(rule, 'Continue within the limits.')}{again}{wait} ({bare})")


def nudge(decision: dict, policy: dict, used: dict, mode: str) -> str | None:
    """Text attached to an ALLOWED call when a tree budget passes the nudge threshold (tell-repeatedly only)."""
    if mode != "tell-repeatedly":
        return None
    at = float((policy.get("steering") or {}).get("nudge_at", 0.8))
    near = []
    for cls, cap in (policy.get("classes") or {}).items():
        budget = float(cap.get("tree_budget", 0))
        if budget > 0 and used.get(cls, 0) >= at * budget:
            near.append(f"{cls} {used[cls]:g} of {budget:g}")
    if not near:
        return None
    return ("Reminder from the deciding layer: you are close to these budget ceilings: " + "; ".join(near)
            + ". Calls past a ceiling will be refused; plan to finish within it.")
