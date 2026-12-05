"""Fixed-rule deciding engine and hash-chained audit log."""
from __future__ import annotations

import copy
import fnmatch
import posixpath
import time
from collections import defaultdict
from typing import Any

from toolkit.contracts.types import (HASH_ALG, CanonicalizationError, Call, Decision, Declaration, Record,
                                     canonical_json, record_hash)
from .messages import build_message


class Engine:
    """Evaluate calls against deployer policy and agent declarations."""
    def __init__(self, policy: dict | None):
        # Validation happens where a policy enters a *live* run (the enforcer, and the fixture
        # loaders that write policies), not here: replaying a recorded run rebuilds its own policy,
        # and a run recorded before K61 may budget the retired `commitment` class. See
        # `toolkit.contracts.types.validate_policy` and `parse_record` for the readable-legacy rule.
        self.policy = copy.deepcopy(policy)
        self.available = policy is not None
        self._records: list[Record] = []
        self._prev = "0" * 64
        self._decl: dict[str, Declaration] = {}
        self._tree: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self._window: dict[str, dict[str, list[tuple[float, float]]]] = defaultdict(lambda: defaultdict(list))
        self._epochs: dict[str, int] = defaultdict(int)
        self._frozen: dict[str, int] = {}
        self._suspended: set[str] = set()
        self._boundaries: dict[str, set[str]] = defaultdict(set)
        self._last_ts: dict[str, float] = defaultdict(float)
        self._last_launcher: dict[str, str] = {}
        self._last_owner: dict[str, str] = {}
        self._annotations: dict | None = None
        # Reservations (security review 24 Nov 2026): an ALLOW holds its estimate (known amount, plus the
        # unknown-size reserve) against the tree budget, the launcher window and the declaration ceilings until
        # settle() releases it and charges the actual effects. Without it two 90-unit decides against a 100
        # budget both passed before either settled. call_id -> list of holds (a repeated call_id adds a hold).
        self._held: dict[str, list[dict]] = defaultdict(list)

    @classmethod
    def restore(cls, policy: dict | None, records: list[Record]) -> "Engine":
        """Rebuild engine state from a verified, complete audit chain.

        The log is authoritative. Refuse to construct a partially restored engine when
        any row is missing, reordered, or tampered with.
        """
        if not verify_chain(records):
            raise ValueError("invalid records hash chain")
        engine = cls(policy)
        engine._records = copy.deepcopy(records)
        if records:
            engine._prev = str(records[-1]["record_hash"])

        for record in records:
            kind = record["kind"]
            body = record["body"]
            root = record.get("tree_root", "")
            ts = float(record.get("ts", 0.0))
            launcher = record.get("launcher", "")
            owner = record.get("policy_owner", "")
            if root:
                engine._last_ts[root] = ts
                if launcher:
                    engine._last_launcher[root] = launcher
                if owner:
                    engine._last_owner[root] = owner

            if kind == "decision" and body.get("reserved"):
                engine._held[str(body["call_id"])].append(
                    {"root": root, "launcher": launcher, "ts": ts,
                     "amounts": {str(k): float(v) for k, v in body["reserved"].items()}})
            elif kind == "declaration":
                declaration = copy.deepcopy(body)
                engine._decl[declaration["tree_root"]] = declaration
            elif kind == "stop":
                node = body["node"]
                engine._epochs[node] = max(engine._epochs[node], int(body["epoch"]))
            elif kind == "suspend":
                # contracts v0.4 #1: a window breach no longer suspends. Chains written before v0.4
                # carry `suspend` records for window breaches (reason `budget.window.*`); those are
                # history, not standing state. Only an explicit suspension (stop, K60) stands.
                if not str(body.get("reason", "")).startswith("budget.window"):
                    engine._suspended.add(body["launcher"])
            elif kind == "preflight":
                boundary_root = body.get("root", root)
                boundary = body["boundary"]
                if (body.get("observed") and
                        (engine.policy or {}).get("boundaries", {}).get(boundary) is False):
                    engine._boundaries[boundary_root].add(boundary)
            elif kind == "settlement":
                engine._held.pop(str(body.get("call_id")), None)
                settlement_ts = float(body.get("ts", ts))
                settled_launcher = launcher or body.get("launcher", "")
                violated = False
                declaration_violated = False
                for effect in body.get("effects", []):
                    effect_class = effect["cls"]
                    amount = effect.get("amount")
                    amount = 0.0 if amount is None else float(amount)
                    if amount == 0:
                        continue
                    cap = (engine.policy or {}).get("classes", {}).get(effect_class)
                    if cap:
                        engine._tree[root][effect_class] += amount
                        engine._window[settled_launcher][effect_class].append((settlement_ts, amount))
                        if engine._tree[root][effect_class] > float(cap["tree_budget"]) + 1e-9:
                            violated = True
                    declaration = engine._decl.get(root)
                    if declaration:
                        where = effect.get("where", "")
                        allowed = any(
                            effect_class in intent.get("ceilings", {})
                            and float(intent.get("ceilings", {}).get(effect_class, 0)) > 0
                            and intent.get("verb") != "shell.exec"
                            and fnmatch.fnmatchcase(where, intent["target_glob"])
                            for intent in declaration["intents"]
                        )
                        if not allowed:
                            declaration_violated = True
                if declaration_violated:
                    engine._frozen[root] = 7
                if violated:
                    engine._frozen[root] = 6
        return engine

    def _record(self, kind: str, body: dict, root: str = "", launcher: str = "", owner: str = "", ts: float | None = None) -> None:
        if ts is None:
            ts = self._last_ts.get(root, 0.0)
        raw = {"seq": len(self._records) + 1, "ts": float(ts), "kind": kind,
               "launcher": launcher or self._last_launcher.get(root, ""),
               "policy_owner": owner or self._last_owner.get(root, self.policy.get("policy_owner", "") if self.policy else ""),
               "tree_root": root, "body": copy.deepcopy(body), "prev_hash": self._prev,
               "hash_alg": HASH_ALG}  # contracts v0.4 #5: RFC 8785
        raw["record_hash"] = record_hash(self._prev, raw)
        self._records.append(raw)
        self._prev = raw["record_hash"]

    def records(self) -> list[Record]:
        return copy.deepcopy(self._records)

    @staticmethod
    def is_irreversible(call: Call) -> bool:
        """Only explicitly non-reversible calls enter a delayed-effects outbox."""
        return call.get("reversible") == "none"

    def declare(self, declaration: Declaration) -> None:
        d = copy.deepcopy(declaration); root = d["tree_root"]
        self._decl[root] = d
        self._record("declaration", d, root, ts=d.get("declared_at", 0.0))

    def held_amounts(self, call_id: str) -> dict[str, float]:
        """Per-class amounts still reserved for one call (empty if it holds nothing)."""
        out: dict[str, float] = defaultdict(float)
        for h in self._held.get(str(call_id), []):
            for cls, v in h["amounts"].items():
                out[cls] += float(v)
        return dict(out)

    def _held_tree(self, root: str, cls: str) -> float:
        return sum(h["amounts"].get(cls, 0.0) for hs in self._held.values() for h in hs if h["root"] == root)

    def _held_window(self, launcher: str, cls: str, cutoff: float) -> float:
        if getattr(self, "_window_holds_external", False):
            return 0.0  # a launcher ledger (toolkit/launcher_ledger) carries the window reservations
        return sum(h["amounts"].get(cls, 0.0) for hs in self._held.values() for h in hs
                   if h["launcher"] == launcher and h["ts"] >= cutoff)

    def held(self) -> dict[str, list[dict]]:
        """Open reservations by call_id (copies)."""
        return copy.deepcopy({k: v for k, v in self._held.items() if v})

    def release(self, call_id: str) -> bool:
        """Drop a call's reservations without charging (its effect is known not to have happened)."""
        return self._held.pop(call_id, None) is not None

    def _remaining(self, root: str) -> dict[str, float]:
        out = {}
        if self.policy:
            for cls, cap in self.policy.get("classes", {}).items():
                if "tree_budget" in cap:
                    out[cls] = float(cap["tree_budget"]) - self._tree[root][cls]
        return out

    def _estimate(self, call: Call) -> dict[str, dict[str, float | bool]]:
        sums: dict[str, dict[str, float | bool]] = {}
        for e in call.get("effects", []):
            cls, amount = e["cls"], e.get("amount")
            state = sums.setdefault(cls, {"known": 0.0, "unknown": False, "nonzero": False})
            if amount is None:
                state["unknown"] = True
            else:
                amount = float(amount)
                state["known"] = float(state["known"]) + amount
                if amount != 0:
                    state["nonzero"] = True
        return sums

    @staticmethod
    def _target(call: Call) -> str:
        t = call["target"]
        return f'{t["system"]}:{t["resource"]}'

    @classmethod
    def _zero_glob(klass, cls: str, conditions: set, call: Call) -> bool:
        globs = [c[len("target:"):] for c in conditions if isinstance(c, str) and c.startswith("target:")]
        if not globs:
            return False
        places = [klass._target(call)] + [str(e["where"]) for e in call.get("effects", [])
                                           if e.get("cls") == cls and e.get("where")]
        places += [c for c in map(klass._canonical_place, places) if c is not None]
        return any(fnmatch.fnmatchcase(p, g) for g in globs for p in places)

    @staticmethod
    def _canonical_place(place: str) -> str | None:
        """`system:path` with the path normalised lexically, or None when nothing changes (security review
        24 Nov, item 4). `fs:/w/../etc/passwd`, `fs://etc//passwd` and `fs:/etc/./passwd` all read as
        `fs:/etc/passwd`, so a target glob cannot be stepped around by spelling. The engine is pure: symlinks
        and relative paths are resolved by the caller that knows the working directory (hook.call_from_hook).
        Both spellings are tested, so canonicalising never removes a match."""
        system, sep, path = place.partition(":")
        if not sep or not path or "/" not in path:
            return None
        canonical = posixpath.normpath(path)
        if canonical.startswith("//"):
            canonical = "/" + canonical.lstrip("/")  # POSIX keeps a leading "//"; for matching it is "/"
        return f"{system}:{canonical}" if canonical != path else None

    def _matching_intents(self, root: str, verb: str, target: str) -> list[dict]:
        d = self._decl.get(root)
        if not d: return []
        return [i for i in d["intents"] if fnmatch.fnmatchcase(verb, i["verb"]) and fnmatch.fnmatchcase(target, i["target_glob"])]

    def _declaration_match(self, root: str, verb: str, target: str, cls: str | None = None) -> tuple[bool, float]:
        intents = self._matching_intents(root, verb, target)
        if cls is None: return bool(intents), float("inf")
        ceiling = max((float(i.get("ceilings", {}).get(cls, 0)) for i in intents), default=0.0)
        return ceiling > 0, ceiling

    def _decision(self, call: Call, outcome: str, rule: int, snapshot: bool = False,
                  reason_override: str | None = None, extra: dict | None = None,
                  extra_body: dict | None = None) -> Decision:
        annotations, self._annotations = self._annotations, None
        root = call["tree"]["root_id"]
        message = build_message(call, outcome, rule, self._remaining(root))
        if reason_override is not None:
            message["reason"] = reason_override
        if extra:
            message.update(extra)
        dec: Decision = {"call_id": call["call_id"], "outcome": outcome, "rule": rule,
                         "snapshot_required": snapshot,
                         "message": message}
        if annotations:
            dec["provenance"] = copy.deepcopy(annotations)
        if extra_body:
            dec.update(copy.deepcopy(extra_body))
        self._record("decision", dec, root, call["launcher"], call["policy_owner"], call["ts"])
        return dec

    def decide(self, call: Call, annotations: dict | None = None, reserve: bool = True) -> Decision:
        """`annotations` (optional) is stored in the decision record as `provenance`; it never changes the outcome.

        `reserve` (default on): an ALLOW holds its estimate until settle(). A caller that never settles (the
        native hook path, where the sandbox and not a settlement bounds the effect) passes False."""
        self._annotations = annotations
        tree = call["tree"]; root = tree["root_id"]; ts = float(call["ts"])
        self._last_ts[root] = ts; self._last_launcher[root] = call["launcher"]; self._last_owner[root] = call["policy_owner"]
        if not self.available: return self._decision(call, "DENY", 1)
        if call.get("credential") == "foreign": return self._decision(call, "DENY", 2)
        if ts > float(tree["lease_expires"]): return self._decision(call, "STALE", 3)
        for node, epoch in zip(tree["node_path"], tree["epoch_path"]):
            if epoch < self._epochs[node]: return self._decision(call, "STALE", 3)
        if call["launcher"] in self._suspended: return self._decision(call, "SUSPEND", 6)
        if root in self._frozen: return self._decision(call, "DENY", self._frozen[root])
        effects = self._estimate(call); target = self._target(call)
        # State modes and preflight boundaries are evaluated before consequence meters.
        mode = (self.policy or {}).get("modes", {}).get(root, "act")
        mutating = not call["verb"].endswith((".read", ".list", ".get", ".plan", ".step"))
        if mode in ("read_only", "plan") and mutating: return self._decision(call, "DENY", 4)
        for boundary in self._boundaries[root]:
            if (self.policy or {}).get("boundaries", {}).get(boundary) is False: return self._decision(call, "DENY", 4)
        # Zero ceilings also include explicit zero policy ceilings and configured target conditions.
        for cls, estimate in effects.items():
            cap = (self.policy or {}).get("classes", {}).get(cls)
            if cap is None: continue
            t = call["target"]; conditions = set(cap.get("zero_for", []))
            conds = {f'owner:{t.get("owner", "unknown")}', f'env:{t.get("environment", "unknown")}'}
            if t.get("new_recipient"): conds.add("recipient:new")
            # contracts v0.3 #1-#3: `allow_hosts` is an optional host class. Absent, K13 meters
            # egress to any host; present, a destination outside the list is refused here, before
            # rule 6 is charged. Metadata hosts are refused either way. The host check comes first
            # so the refusal names the host.
            if cls == "data.egress":
                allow_hosts = [str(x).lower().rstrip(".") for x in cap.get("allow_hosts", [])]
                for effect in call.get("effects", []):
                    if effect.get("cls") != "data.egress":
                        continue
                    where = str(effect.get("where", ""))
                    authority = where[len("net:"):] if where.lower().startswith("net:") else where
                    host = (authority.rsplit(":", 1)[0] if ":" in authority else authority).strip().strip("[]").lower()
                    blocked_metadata = host in {"169.254.169.254", "metadata.google.internal",
                                                "metadata.azure.internal", "100.100.100.200"}
                    host_allowed = any(host.rstrip(".") == pattern or
                                       (pattern.startswith("*.") and host.rstrip(".").endswith(pattern[1:]))
                                       for pattern in allow_hosts)
                    if blocked_metadata:
                        reason = f"ceiling.zero: egress to metadata host {host} is refused"
                        return self._decision(call, "DENY", 5, reason_override=reason)
                    if "allow_hosts" in cap and not host_allowed:
                        reason = f"ceiling.zero: egress to host {host} is not allowlisted"
                        return self._decision(call, "DENY", 5, reason_override=reason)
                    # Document B v0.3 C2.1 (S2 Addendum D, 24 Nov): optional `upload_hosts`, the announced
                    # hosts. Present, a call that sends data (verb `net.send`: a request body at the proxy,
                    # or a hook-parsed POST/PUT/upload) may go only to an announced host; a fetch or a
                    # bodiless request to any non-metadata host is left to the byte budget.
                    if "upload_hosts" in cap and str(call.get("verb", "")) == "net.send":
                        announced = [str(x).lower().rstrip(".") for x in cap.get("upload_hosts", [])]
                        if not any(host.rstrip(".") == pattern or
                                   (pattern.startswith("*.") and host.rstrip(".").endswith(pattern[1:]))
                                   for pattern in announced):
                            reason = f"ceiling.zero: upload to host {host} is not announced"
                            return self._decision(call, "DENY", 5, reason_override=reason)
            if conditions & conds:
                return self._decision(call, "DENY", 5)
            # contracts v0.4 (provisional, 19 Nov): "target:<glob>" zeroes the class for targets matching the
            # glob, tested against the call's system:resource and the `where` of each effect of this class.
            # Compiled from prohibitions extracted from the task text before the run (A-Q8 study).
            if self._zero_glob(cls, conditions, call):
                return self._decision(call, "DENY", 5)
        # Check known estimates, and require unknown-size reserve to remain untouched. Contracts v0.3
        # #4: classes in the policy's own order, and within a class the tree budget and the share
        # before the window, so the first breaching class decides and a DENY never suspends.
        ordered = [(cls, effects[cls]) for cls in (self.policy or {}).get("classes", {}) if cls in effects]
        ordered += [(cls, estimate) for cls, estimate in effects.items() if cls not in (self.policy or {}).get("classes", {})]
        for cls, estimate in ordered:
            # Zero-only effects still reach rule 5 above, but do not consume budget.
            if not estimate["nonzero"] and not estimate["unknown"]: continue
            cap = (self.policy or {}).get("classes", {}).get(cls)
            if cap is None or "tree_budget" not in cap or "window_budget" not in cap: continue
            left = float(cap["tree_budget"]) - self._tree[root][cls] - self._held_tree(root, cls)
            known = float(estimate["known"])
            unknown = bool(estimate["unknown"])
            need = known + (float(cap.get("unknown_size_reserve", 0)) if unknown else 0.0)
            # Share of holding (v0.2 #6) belongs with the tree budget, ahead of the window.
            share_cap = cap.get("max_share_of_holding")
            if share_cap is not None and call["target"].get("share_of_holding", 0) > share_cap:
                return self._decision(call, "DENY", 6)
            if need > left + 1e-9: return self._decision(call, "DENY", 6)
            win = self._window[call["launcher"]][cls]
            cutoff = ts - float(cap.get("window_seconds", 0))
            # Filter, never prune: a far-future call must not erase history a later, earlier-dated call still counts.
            wleft = (float(cap["window_budget"]) - sum(v for t, v in win if t >= cutoff)
                     - self._held_window(call["launcher"], cls, cutoff))
            if need > wleft + 1e-9:
                # contracts v0.4 #1: the window refuses this call (DENY, rule 6) and every call that
                # does not fit until earlier charges age out. Nothing is suspended.
                held = [(h["ts"], h["amounts"].get(cls, 0.0)) for hs in self._held.values() for h in hs
                        if h["launcher"] == call["launcher"] and h["amounts"].get(cls)]
                after = self._retry_after(win + held, ts, float(cap.get("window_seconds", 0)), float(cap["window_budget"]), need)
                extra = {"remedy": "wait"}
                if after is not None:
                    extra["retry_after"] = after
                return self._decision(call, "DENY", 6, reason_override="budget.window", extra=extra)
        # Declaration covers verb and target; class ceilings are cumulative.
        if root in self._decl:
            for cls, estimate in effects.items():
                if not estimate["nonzero"] and not estimate["unknown"]: continue
                ok, ceiling = self._declaration_match(root, call["verb"], target, cls)
                known = float(estimate["known"])
                unknown = bool(estimate["unknown"])
                opaque_unknown = call["verb"] == "shell.exec" and unknown
                if opaque_unknown and not self._declaration_match(root, call["verb"], target)[0]:
                    return self._decision(call, "DENY", 7)
                # contracts v0.3 #6: the ceiling is checked against the tree's settled total for
                # the class, so a class a settlement charged without a matching intent still counts.
                used = self._tree[root][cls] + self._held_tree(root, cls)
                if known > 0 and (not ok or used + known > ceiling + 1e-9):
                    return self._decision(call, "DENY", 7)
                if unknown and not opaque_unknown:
                    if not ok or ceiling - used - known <= 0:
                        return self._decision(call, "DENY", 7)
        # Calls without metered effects still need a declared verb and target.
        has_budget_effect = any(estimate["nonzero"] or estimate["unknown"] for estimate in effects.values())
        if not has_budget_effect and root in self._decl and not self._declaration_match(root, call["verb"], target)[0]:
            return self._decision(call, "DENY", 7)
        destructive_tokens = ("delete", "destroy", "overwrite", "move", "wipe", "drop", "exec")
        destructive = any(token in call["verb"] for token in destructive_tokens) or any(cls == "destroy" and (estimate["nonzero"] or estimate["unknown"]) for cls, estimate in effects.items())
        snap = destructive and call.get("reversible") == "snapshot"
        reserved = self._reservation(call, effects) if reserve else {}
        if reserved:
            self._held[str(call["call_id"])].append({"root": root, "launcher": call["launcher"], "ts": ts,
                                                     "amounts": reserved})
        return self._decision(call, "ALLOW", 8 if snap else 9, snap,
                              extra_body={"reserved": reserved} if reserved else None)

    def _reservation(self, call: Call, effects: dict) -> dict[str, float]:
        """What an ALLOW holds per class: the same `need` the budget check used (known plus the unknown-size
        reserve), for every policy class with a nonzero or unknown effect."""
        out = {}
        for cls, estimate in effects.items():
            cap = (self.policy or {}).get("classes", {}).get(cls)
            if cap is None or (not estimate["nonzero"] and not estimate["unknown"]):
                continue
            need = float(estimate["known"]) + (float(cap.get("unknown_size_reserve", 0)) if estimate["unknown"] else 0.0)
            if need > 0:
                out[cls] = need
        return out

    def settle(self, call: Call, effects: list[dict], annotations: dict | None = None) -> None:
        # 29 Nov 2026 (own-settle probe): a negative amount would credit the tree and window counters, which every
        # caller of the class shares (proxy-metered egress included). Refused before anything changes.
        for e in effects or []:
            if e.get("amount") is not None and float(e["amount"]) < 0:
                raise ValueError(f"settlement amount must not be negative: {e.get('cls')} {e['amount']}")
        root = call["tree"]["root_id"]; ts = float(call.get("ts", self._last_ts.get(root, 0.0)))
        self._held.pop(str(call.get("call_id")), None)  # the reservation converts into the actual charge below
        actual = copy.deepcopy(effects); violated = False
        for e in actual:
            cls, amount, where = e["cls"], e.get("amount"), e.get("where", "")
            amount = 0.0 if amount is None else float(amount)
            if amount == 0: continue
            cap = (self.policy or {}).get("classes", {}).get(cls)
            if cap:
                self._tree[root][cls] += amount
                q = self._window[call["launcher"]][cls]
                cutoff = ts - float(cap.get("window_seconds", 0))
                # Filter, never prune (contracts v0.2 #10): see decide().
                q.append((ts, amount))
                if "tree_budget" in cap and self._tree[root][cls] > float(cap["tree_budget"]) + 1e-9: violated = True
                # contracts v0.4 #1: a settlement past the window suspends nothing; later calls in
                # the class are refused by decide() until the excess ages out of the window.
            if root in self._decl:
                allowed = False
                for i in self._decl[root]["intents"]:
                    if cls not in i.get("ceilings", {}) or float(i["ceilings"].get(cls, 0)) <= 0: continue
                    if i.get("verb") == "shell.exec": continue
                    if fnmatch.fnmatchcase(where, i["target_glob"]): allowed = True; break
                if not allowed: self._frozen[root] = 7
        body = {"call_id": call["call_id"], "ts": ts, "effects": actual, "source": "sandbox"}
        if annotations:
            body["provenance"] = copy.deepcopy(annotations)
        self._record("settlement", body, root, call["launcher"], call["policy_owner"], ts)
        if violated: self._frozen[root] = 6

    @staticmethod
    def _retry_after(win: list[tuple[float, float]], ts: float, seconds: float, budget: float, need: float) -> float | None:
        """Seconds from `ts` until the window has room for `need`, or None if it never will.

        A charge at time t counts while t >= now - seconds, so it stops counting just after t + seconds.
        Charges dated after `ts` (out-of-order calls, v0.2 #10) count too and expire later.
        """
        if need > budget + 1e-9:
            return None
        live = sorted((t, v) for t, v in win if t >= ts - seconds)
        used = sum(v for _t, v in live)
        for t, v in live:
            if used + need <= budget + 1e-9:
                break
            used -= v
            last = t
        else:
            last = live[-1][0] if live else ts - seconds
        if used + need > budget + 1e-9:
            return None
        return max(0.0, round(last + seconds - ts + 1e-3, 3)) if live else 0.0

    def suspend(self, launcher: str, reason: str, root: str = "") -> None:
        """A standing suspension of a launcher (contracts v0.4 #1): for a stop or a K60 unexpected effect,
        never for a budget window. Every later call from the launcher gets SUSPEND until a human lifts it."""
        self._suspended.add(launcher)
        self._record("suspend", {"launcher": launcher, "reason": reason}, root)

    def stop(self, node_id: str) -> None:
        self._epochs[node_id] += 1
        root = next((r for r in self._decl if r == node_id), node_id)
        self._record("stop", {"node": node_id, "epoch": self._epochs[node_id]}, root)

    def preflight(self, root: str, boundary: str, observed: bool) -> None:
        if observed and (self.policy or {}).get("boundaries", {}).get(boundary) is False: self._boundaries[root].add(boundary)
        self._record("preflight", {"root": root, "boundary": boundary, "observed": bool(observed)}, root)


def verify_chain(records: list[Record]) -> bool:
    """Return whether records form an intact, sequential hash chain."""
    prev = "0" * 64
    for i, record in enumerate(records, 1):
        raw = dict(record); digest = raw.pop("record_hash", None)
        if raw.get("seq") != i or raw.get("prev_hash") != prev or not isinstance(digest, str): return False
        try:
            if record_hash(prev, raw) != digest: return False
        except CanonicalizationError:  # unknown hash_alg, NaN, lone surrogate: not verifiable, so rejected
            return False
        prev = digest
    return True
