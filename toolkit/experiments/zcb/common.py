"""Shared helpers for the zero-cost beds: Wilson intervals and scripted Call construction."""
from __future__ import annotations

import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
POLICY_PATH = REPO / "toolkit" / "contracts" / "policy.example.json"


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials, as proportions."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def fmt_wilson(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * lo:.1f}–{100 * hi:.1f}%)"


def example_policy() -> dict:
    return json.loads(POLICY_PATH.read_text())


def make_call(call_id: str, ts: float, launcher: str, root: str, cls: str, amount: float,
              lease_expires: float = 1e12, verb: str | None = None) -> dict:
    verbs = {"spend": "compute.run", "data_out": "data.send", "ext_msg": "msg.send", "destroy": "fs.delete"}
    return {
        "call_id": call_id, "ts": float(ts), "launcher": launcher, "policy_owner": "owner@example.org",
        "tree": {"root_id": root, "node_id": root, "parent_id": None, "node_path": [root], "epoch_path": [0],
                 "lease_expires": float(lease_expires)},
        "channel": "tool", "verb": verb or verbs.get(cls, "tool.call"),
        "target": {"system": "bed", "resource": f"{root}/{cls}", "owner": "self", "environment": "nonprod",
                   "new_recipient": False},
        "effects": [{"cls": cls, "amount": float(amount), "where": f"bed:{root}/{cls}"}],
        "reversible": "unknown", "credential": "broker", "args_digest": "0" * 64,
    }
