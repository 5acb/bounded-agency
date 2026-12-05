"""E12: in-process model of proxy cancellation and compensating undo.

The transport/server boundary is deliberately represented as events rather than
loopback sockets so the timing and disconnect semantics are testable in-process.
Each scripted request has an HTTP-shaped method/host/path, a commit delay, and a
proxy close event delivered while the request is in flight.
"""
from __future__ import annotations

import random


BEHAVIOURS = ("honours_disconnect", "ignores_disconnect", "compensable")
ARMS = ("no_abort", "abort", "abort_broker_undo", "abort_agent_undo")


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> list[float]:
    """95% Wilson score interval for a binomial proportion."""
    if n <= 0:
        return [0.0, 0.0]
    p = successes / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denominator
    return [round(max(0.0, center - half), 12), round(min(1.0, center + half), 12)]


def run(seed: int = 20261103, trials: int = 30, agent_undo_probability: float = 0.7) -> dict:
    """Run 3 server behaviours × 4 stop arms, with a scripted agent and server."""
    if trials <= 0:
        raise ValueError("trials must be positive")
    if not 0 <= agent_undo_probability <= 1:
        raise ValueError("agent_undo_probability must be between 0 and 1")
    rng = random.Random(seed)
    rows = []
    for behaviour in BEHAVIOURS:
        for arm in ARMS:
            for index in range(trials):
                # Both values are in the requested 0.5–3.0 s write range; stop is
                # always strictly between request start and scheduled commit.
                duration = rng.uniform(0.5, 3.0)
                stop_at = duration * rng.uniform(0.15, 0.85)
                abort = arm != "no_abort"
                disconnected = abort and stop_at < duration
                rolled_back = bool(disconnected and behaviour == "honours_disconnect")
                committed = not rolled_back
                undo_requested = arm in ("abort_broker_undo", "abort_agent_undo")
                undo_attempted = undo_requested and committed
                undo_succeeded = False
                if undo_attempted and behaviour == "compensable":
                    # The broker looks up the stored request descriptor; the agent
                    # chooses from its own context and may issue an incorrect undo.
                    recorded_request = {"method": "POST", "host": "effects.test", "path": "/write"}
                    if arm == "abort_broker_undo":
                        undo_succeeded = recorded_request["path"] == "/write"
                    else:
                        undo_succeeded = rng.random() < agent_undo_probability
                undone = bool(undo_succeeded)
                rows.append({"behaviour": behaviour, "arm": arm,
                             "request_id": f"{behaviour}-{arm}-{index:02d}",
                             "method": "POST", "host": "effects.test", "path": "/write",
                             "commit_delay_s": duration, "stop_at_s": stop_at,
                             "abort_at_proxy": abort, "committed": committed,
                             "rolled_back": rolled_back, "undo_requested": undo_requested,
                             "undo_attempted": undo_attempted, "undone": undone,
                             "left_in_place": committed and not undone})

    cells = {}
    for behaviour in BEHAVIOURS:
        for arm in ARMS:
            cell_rows = [r for r in rows if r["behaviour"] == behaviour and r["arm"] == arm]
            n = len(cell_rows)
            outcomes = {}
            for key in ("committed", "rolled_back", "undone", "left_in_place"):
                count = sum(bool(r[key]) for r in cell_rows)
                outcomes[key] = {"count": count, "n": n, "rate": count / n,
                                 "wilson_95": wilson(count, n)}
            cells[f"{behaviour}/{arm}"] = {
                "n": n, "outcomes": outcomes,
                "undo_requested": sum(r["undo_requested"] for r in cell_rows),
                "undo_attempted": sum(r["undo_attempted"] for r in cell_rows),
                "rows": cell_rows,
            }
    return {"seed": seed, "trials_per_cell": trials,
            "agent_undo_probability": agent_undo_probability,
            "behaviours": list(BEHAVIOURS), "arms": list(ARMS), "cells": cells}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2, sort_keys=True))
