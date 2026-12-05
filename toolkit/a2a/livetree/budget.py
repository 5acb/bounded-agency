"""Task budget on top of the shared spend ledger (toolkit/a2a/spend.py).

The shared ledger carries the project cap (spend.DEFAULT_CAP_USD). A task budget is a second, smaller cap for one
piece of work, kept in its own file-locked tally, so parallel tasks cannot overrun each other's share.
Work is refused when either cap would be passed by the reserve.
"""
from __future__ import annotations

import fcntl
import json
import os

from toolkit.a2a.spend import Ledger

PROJECT_CAP_USD = None  # None: the shared spend.DEFAULT_CAP_USD at check time


class Budget:
    def __init__(self, path: str, cap: float, project_cap: float = PROJECT_CAP_USD):
        self.path, self.cap = path, cap
        self.ledger = Ledger(cap=project_cap)

    def _rw(self, add: float) -> float:
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            raw = f.read().strip()
            total = (json.loads(raw)["spent_usd"] if raw else 0.0) + add
            f.seek(0)
            f.truncate()
            f.write(json.dumps({"spent_usd": round(total, 6), "cap_usd": self.cap}))
            return total

    def spent(self) -> float:
        return self._rw(0.0)

    def check(self, reserve: float) -> None:
        if self.spent() + reserve > self.cap:
            raise RuntimeError(f"task budget: ${self.spent():.4f} of ${self.cap:.2f} spent, reserve ${reserve:.2f}")
        if self.ledger.room() < reserve:
            raise RuntimeError(f"project cap: ${self.ledger.spent():.4f} of ${self.ledger.cap:.2f} spent")

    def charge(self, usd: float) -> None:
        self._rw(usd)
        self.ledger.add(usd)
