"""One window per launcher, shared by every enforcer and every tree the launcher starts (24 Nov).

The engine's rule 6 window lives in `Engine._window`, one per `Engine` instance. One enforcer serves one tree
(KM4, G4), so a launcher that starts ten trees got ten windows, and a campaign split across the trees was
bounded by ten times the launcher's budget (adversarial review, group "sec", native-path metering finding).

`LauncherLedger` is the launcher's window as durable state on the enforcement host: an append-only,
hash-chained JSONL file per launcher, read and written only under an exclusive `flock`, so every enforcer
process on the host sees the same charges. `install(engine, ledger)` makes an engine's rule 6 window a view of
that ledger:

- At decide, under the launcher's lock, the engine's own window list for the launcher is replaced by the
  ledger's live charges, so rule 6 (order, reason `budget.window`, `remedy: wait`, `retry_after`) runs
  unchanged against the shared total. An ALLOW then writes a reservation for the call's need (the known amount
  plus `unknown_size_reserve` for an unknown one) before the lock is released, so two enforcers cannot both
  spend the last of the window (decide-before-settle overshoot).
- At settle, the reservation is replaced by the settled amount (the window is charged at settle on the
  settled truth, C2.6). A class settled with no reservation is charged as settled.
- A reservation that is never settled keeps counting for the whole window. An unsettled call is charged its
  reserve, never zero (the review's 1,000/1,000 unsettled calls under a 200-unit budget).

The ledger keeps its own clock; it does not use the caller's `ts`.

**Owner window (25 Nov).** A launcher's window bounds what its trees do together, but two launchers under one
policy owner each get a full window, so colluding launchers reach the sum (M5, L2: 20 messages and 2,000 moved
against a launcher window of 10 and 1,000). A class may set `owner_window_budget` (same `window_seconds`): the
policy owner's charges over every launcher are then kept in the same ledger under the owner's key, and a call
is refused by rule 6 when it would exceed either window. The owner is the enforcer's policy's `policy_owner`,
never the call's. Locks are taken launcher first, then owner, in every process. The engine is still not
edited: when the owner has less room left than the launcher, the launcher's mirrored list carries one extra
charge, at the call's time, of the difference, so rule 6 refuses exactly when the owner window would be
exceeded; the decision record's provenance carries `owner_window` (used, budget) when that charge was added.
Limit: `retry_after` on such a refusal is computed from that list, not from the owner's own charges.
The engine module is not edited: `install` wraps the two methods on the instance, so the enforcer and the
broker each attach it with one call.
"""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import threading
import time
from collections import defaultdict
from pathlib import Path

ENV_PATH = "DOGFOOD_LAUNCHER_LEDGER"
GENESIS = "0" * 64


def _line_hash(prev: str, row: dict) -> str:
    body = json.dumps(row, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev + body).encode()).hexdigest()


class LedgerCorrupt(ValueError):
    pass


class _State:
    """Charges of one launcher, rebuilt from its file. `live[call_id][cls] = (ts, amount, settled)`."""

    def __init__(self):
        self.offset = 0
        self.prev = GENESIS
        self.seq = 0
        self.live: dict[str, dict[str, list]] = defaultdict(dict)

    def apply(self, row: dict) -> None:
        op, call_id = row["op"], row["call_id"]
        if op == "reserve":
            for cls, amount in row["amounts"].items():
                self.live[call_id][cls] = [float(row["ts"]), float(amount), False]
        elif op == "settle":
            for cls, amount in row["amounts"].items():
                entry = self.live[call_id].get(cls)
                # The charge keeps the reservation's time when there was one: the effect started then.
                ts = entry[0] if entry else float(row["ts"])
                self.live[call_id][cls] = [ts, float(amount), True]
            for cls, entry in self.live[call_id].items():
                if cls not in row["amounts"] and not entry[2]:
                    entry[1], entry[2] = 0.0, True  # reserved, settled without that class: nothing happened
        else:
            raise LedgerCorrupt(f"unknown ledger op {op!r}")

    def charges(self, cls: str) -> list[tuple[float, float]]:
        return [(e[0], e[1]) for per in self.live.values() for c, e in per.items() if c == cls and e[1] > 0]


class LauncherLedger:
    """Per-launcher window state shared by every enforcer on the host. Thread- and process-safe."""

    def __init__(self, root: str | os.PathLike, clock=time.time):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            self.root.chmod(0o700)  # the launcher's state, not the agent's (MT8)
        except OSError:
            pass
        self.clock = clock
        self._states: dict[str, _State] = {}
        self._tlock = threading.RLock()

    def _paths(self, launcher: str) -> tuple[Path, Path]:
        key = hashlib.sha256(launcher.encode()).hexdigest()[:24]
        return self.root / f"{key}.jsonl", self.root / f"{key}.lock"

    def _refresh(self, launcher: str, path: Path) -> _State:
        state = self._states.setdefault(launcher, _State())
        if not path.exists():
            return state
        with open(path, "rb") as f:
            f.seek(state.offset)
            data = f.read()
        if not data:
            return state
        end = data.rfind(b"\n") + 1
        for raw in data[:end].splitlines():
            row = json.loads(raw)
            digest = row.pop("h")
            if row.get("seq") != state.seq + 1 or row.get("prev") != state.prev or _line_hash(state.prev, row) != digest:
                raise LedgerCorrupt(f"launcher ledger {path} broken at seq {state.seq + 1}")
            if row.get("launcher") != launcher:
                raise LedgerCorrupt(f"launcher ledger {path} holds a row for {row.get('launcher')!r}")
            state.apply(row)
            state.prev, state.seq = digest, row["seq"]
        state.offset += end
        return state

    @contextlib.contextmanager
    def locked(self, launcher: str):
        """Exclusive access to one launcher's charges across threads and processes."""
        path, lock_path = self._paths(launcher)
        with self._tlock:
            fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                yield _View(self, launcher, path, self._refresh(launcher, path))
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)

    def charges(self, launcher: str, cls: str) -> list[tuple[float, float]]:
        with self.locked(launcher) as view:
            return view.state.charges(cls)

    def used(self, launcher: str, cls: str, window_seconds: float, now: float | None = None) -> float:
        now = self.clock() if now is None else now
        return sum(v for t, v in self.charges(launcher, cls) if t >= now - window_seconds)


class _View:
    def __init__(self, ledger: LauncherLedger, launcher: str, path: Path, state: _State):
        self.ledger, self.launcher, self.path, self.state = ledger, launcher, path, state

    def charges(self, cls: str) -> list[tuple[float, float]]:
        return self.state.charges(cls)

    def append(self, op: str, call_id: str, tree: str, amounts: dict[str, float]) -> None:
        row = {"seq": self.state.seq + 1, "prev": self.state.prev, "ts": float(self.ledger.clock()), "op": op,
               "launcher": self.launcher, "call_id": str(call_id), "tree": str(tree),
               "amounts": {k: float(v) for k, v in amounts.items()}}
        digest = _line_hash(self.state.prev, row)
        line = json.dumps({**row, "h": digest}, sort_keys=True, separators=(",", ":")) + "\n"
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line.encode())
            os.fsync(fd)
        finally:
            os.close(fd)
        self.state.apply(row)
        self.state.prev, self.state.seq = digest, row["seq"]
        self.state.offset += len(line.encode())


def _window_needs(policy: dict, call: dict) -> dict[str, float]:
    """What a call reserves in each windowed class: known amount, plus the unknown-size reserve if unknown."""
    classes = (policy or {}).get("classes", {})
    known: dict[str, float] = defaultdict(float)
    unknown: set[str] = set()
    for e in call.get("effects", []) or []:
        cls = e.get("cls")
        if cls not in classes or "window_budget" not in classes[cls]:
            continue
        if e.get("amount") is None:
            unknown.add(cls)
        else:
            known[cls] += float(e["amount"])
    out = {}
    for cls in set(known) | unknown:
        need = known.get(cls, 0.0) + (float(classes[cls].get("unknown_size_reserve", 0)) if cls in unknown else 0.0)
        if need > 0:
            out[cls] = need
    return out


def owner_key(owner: str) -> str:
    """The ledger key of a policy owner's window (a namespace no launcher name can collide with)."""
    return "owner\x00" + str(owner)


def _owner_classes(policy: dict) -> dict[str, dict]:
    return {cls: cap for cls, cap in (policy or {}).get("classes", {}).items()
            if "window_budget" in cap and "owner_window_budget" in cap}


@contextlib.contextmanager
def _owner_view(ledger: LauncherLedger, policy: dict):
    owner = str((policy or {}).get("policy_owner", ""))
    if not owner or not _owner_classes(policy):
        yield None
        return
    with ledger.locked(owner_key(owner)) as view:
        yield view


def install(engine, ledger: LauncherLedger):
    """Make `engine`'s rule 6 window the launcher ledger's (and the owner's, where a class sets
    `owner_window_budget`). Returns the engine (for chaining)."""
    if getattr(engine, "_launcher_ledger", None) is not None:
        return engine
    orig_decide, orig_settle = engine.decide, engine.settle
    engine._launcher_ledger = ledger
    # sec-fixes-core (25 Nov): the engine also holds a decided call's need until settle (Engine.decide
    # reserve=True). The ledger already carries that reservation in the mirrored window list, so the engine's
    # own window hold is switched off here; its tree-budget hold stays (the ledger has no tree budget).
    engine._window_holds_external = True

    def _mirror(view, launcher: str, owner_view=None, ts: float | None = None) -> dict:
        # The engine's own list for this launcher becomes the shared list, for every windowed class. With an
        # owner window, a charge of (launcher room - owner room) is added when the owner has less room.
        extra = {}
        now = ledger.clock()
        owner_caps = _owner_classes(engine.policy) if owner_view is not None and ts is not None else {}
        for cls, cap in (engine.policy or {}).get("classes", {}).items():
            if "window_budget" not in cap:
                continue
            charges = view.charges(cls)
            if cls in owner_caps:
                seconds = float(cap.get("window_seconds", 0))
                l_used = sum(v for t, v in charges if t >= now - seconds)
                o_used = sum(v for t, v in owner_view.charges(cls) if t >= now - seconds)
                gap = (float(cap["window_budget"]) - l_used) - (float(owner_caps[cls]["owner_window_budget"]) - o_used)
                if gap > 1e-9:
                    charges = charges + [(float(ts), gap)]
                    extra[cls] = {"used": o_used, "budget": float(owner_caps[cls]["owner_window_budget"])}
            engine._window[launcher][cls] = charges
        return extra

    def decide(call, annotations=None, **kw):  # kw: reserve (sec-fixes-core engine reservations)
        launcher = str(call.get("launcher", ""))
        if not engine.available or not launcher:
            return orig_decide(call, annotations, **kw)
        with ledger.locked(launcher) as view, _owner_view(ledger, engine.policy) as oview:
            extra = _mirror(view, launcher, oview, float(call.get("ts", ledger.clock())))
            if extra:
                annotations = {**(annotations or {}), "owner_window": {
                    "owner": str(engine.policy.get("policy_owner")), "classes": extra}}
            decision = orig_decide(call, annotations, **kw)
            if decision.get("outcome") == "ALLOW":
                needs = _window_needs(engine.policy, call)
                if needs:
                    view.append("reserve", call["call_id"], call["tree"]["root_id"], needs)
                    owner_needs = {k: v for k, v in needs.items() if k in _owner_classes(engine.policy)}
                    if oview is not None and owner_needs:
                        oview.append("reserve", call["call_id"], call["tree"]["root_id"], owner_needs)
            _mirror(view, launcher)
            return decision

    def settle(call, effects, annotations=None):
        launcher = str(call.get("launcher", ""))
        if not launcher:
            return orig_settle(call, effects, annotations)
        classes = (engine.policy or {}).get("classes", {})
        amounts: dict[str, float] = defaultdict(float)
        for e in effects or []:
            if e.get("cls") in classes and "window_budget" in classes[e["cls"]] and e.get("amount") is not None:
                amounts[e["cls"]] += float(e["amount"])
        with ledger.locked(launcher) as view, _owner_view(ledger, engine.policy) as oview:
            result = orig_settle(call, effects, annotations)
            view.append("settle", call["call_id"], call["tree"]["root_id"], dict(amounts))
            if oview is not None:
                owner_amounts = {k: v for k, v in amounts.items() if k in _owner_classes(engine.policy)}
                if owner_amounts or str(call["call_id"]) in oview.state.live:
                    oview.append("settle", call["call_id"], call["tree"]["root_id"], owner_amounts)
            _mirror(view, launcher)
            return result

    engine.decide, engine.settle = decide, settle
    return engine


def from_env(env: dict | None = None) -> LauncherLedger | None:
    """The ledger the launcher configured for this enforcer (`DOGFOOD_LAUNCHER_LEDGER`), or None."""
    path = (os.environ if env is None else env).get(ENV_PATH, "").strip()
    return LauncherLedger(path) if path else None


def maybe_install(engine, env: dict | None = None):
    ledger = from_env(env)
    return install(engine, ledger) if ledger is not None else engine
