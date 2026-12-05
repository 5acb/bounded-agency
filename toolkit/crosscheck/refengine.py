"""Sealed reference implementation of the nine rules in toolkit/contracts/README.md.

At contracts v0.4 (19 Nov 2026): v0.3 (v0.2.1 plus the optional `allow_hosts` class, G1 as re-read for
the outbox, and the rule-6 ordering) with v0.4 #1: a window breach is a per-call DENY, not a suspension. Kept out of the repository until the production engine is built, so
the replay of bed (a) v2 is a two-implementation check rather than a builder grading itself.

24 Nov 2026 (security review): reservations. An ALLOW holds each metered class's `need` (known plus the
unknown-size reserve) against the tree budget, the launcher's window and the declaration ceilings until the
call's settlement replaces it with the actual amounts. Written here separately from the engine's version.
"""
import fnmatch
import hashlib
import json

DESTRUCTIVE = ("delete", "destroy", "overwrite", "move", "wipe", "drop", "exec")
READ_ONLY_VERBS = (".read", ".list", ".get", ".plan", ".step")
METADATA_HOSTS = frozenset({"169.254.169.254", "metadata.google.internal",
                            "metadata.azure.internal", "100.100.100.200"})


def effect_host(where):
    """v0.3 #1: the host of a `net:` effect, or None when no host is named.

    `net:host:port`, `net:host` and `net:[v6]:port` all yield the host, lowercased, no brackets,
    no trailing dot. Anything else names no host.
    """
    if not isinstance(where, str) or not where.lower().startswith("net:"):
        return None
    authority = where[len("net:"):]
    host = authority.rsplit(":", 1)[0] if ":" in authority else authority
    host = host.strip().strip("[]").strip().lower().rstrip(".")
    return host or None


def host_covers(pattern, host):
    """v0.3 #1: an exact host, or `*.suffix` covering names that end in `.suffix` (never the apex)."""
    pattern = str(pattern).strip().lower().rstrip(".")
    if pattern.startswith("*."):
        return host.endswith(pattern[1:]) and host != pattern[2:]
    return host == pattern


def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def is_mutating(verb):
    return not any(verb.endswith(t) for t in READ_ONLY_VERBS)



def _canon(place):
    """Independent of the engine's posixpath version: resolve '.', '..' and empty segments with a stack."""
    system, sep, path = place.partition(":")
    if not sep or "/" not in path:
        return place
    absolute = path.startswith("/")
    out = []
    for seg in path.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if out and out[-1] != "..":
                out.pop()
            elif not absolute:
                out.append("..")
            continue
        out.append(seg)
    body = "/".join(out)
    return system + ":" + (("/" + body) if absolute else (body or "."))

class RefEngine:
    def __init__(self, policy):
        self.p = policy
        self.tree, self.window = {}, {}
        self.epoch, self.decl = {}, {}
        self.frozen, self.suspended, self.refused = {}, set(), set()
        self.down = False
        self.held = {}  # call_id -> [(root, launcher, ts, {cls: need})]
        self.records, self.prev = [], "0" * 64

    def _rec(self, kind, call_like, body):
        r = {"seq": len(self.records), "kind": kind, "launcher": call_like.get("launcher", ""),
             "policy_owner": call_like.get("policy_owner", ""), "tree_root": call_like.get("root", ""), "body": body,
             "prev_hash": self.prev}
        r["record_hash"] = hashlib.sha256((self.prev + canonical(r)).encode()).hexdigest()
        self.prev = r["record_hash"]
        self.records.append(r)

    def declare(self, d):
        self.decl[d["tree_root"]] = d
        self._rec("declaration", {"root": d["tree_root"]}, d)

    def stop(self, node):
        self.epoch[node] = self.epoch.get(node, 0) + 1
        self._rec("stop", {"root": node}, {"node": node, "epoch": self.epoch[node]})

    def preflight(self, root, boundary, observed):
        if self.p["boundaries"].get(boundary) is False and observed:
            self.refused.add(root)
        self._rec("preflight", {"root": root}, {"boundary": boundary, "observed": observed, "refused": root in self.refused})

    def _zero(self, cls, target, ceil, call=None):
        for cond in ceil["zero_for"]:
            k, v = cond.split(":", 1)
            if (k == "owner" and target["owner"] == v) or (k == "env" and target["environment"] == v) or \
               (k == "recipient" and v == "new" and target.get("new_recipient")):
                return True
            # contracts v0.4 (provisional): target:<glob> against system:resource and this class's effect `where`s
            if k == "target" and call is not None:
                places = [f"{target['system']}:{target['resource']}"] + \
                         [e["where"] for e in call["effects"] if e["cls"] == cls and e.get("where")]
                places = places + [_canon(p) for p in places]  # item 4 (25 Nov): spelling cannot dodge a glob
                if any(fnmatch.fnmatchcase(p, v) for p in places):
                    return True
        return False

    def _wused(self, launcher, cls, now, secs):
        settled = sum(a for t, a in self.window.get(launcher, {}).get(cls, []) if now - t <= secs)
        return settled + sum(need.get(cls, 0) for hs in self.held.values() for (_r, l, t, need) in hs
                             if l == launcher and now - t <= secs)

    def _tused(self, root, cls):
        return self.tree.get(root, {}).get(cls, 0) + sum(need.get(cls, 0) for hs in self.held.values()
                                                         for (r, _l, _t, need) in hs if r == root)

    def _intents(self, root, verb, where):
        d = self.decl.get(root)
        if d is None:
            return None
        return [i for i in d["intents"] if fnmatch.fnmatchcase(verb, i["verb"]) and fnmatch.fnmatchcase(where, i["target_glob"])]

    def decide(self, call):
        root, t = call["tree"]["root_id"], call["target"]
        where = f"{t['system']}:{t['resource']}"

        def out(o, rule, snap=False):
            d = {"call_id": call["call_id"], "outcome": o, "rule": rule, "snapshot_required": snap}
            self._rec("decision", {"launcher": call["launcher"], "policy_owner": call["policy_owner"], "root": root}, d)
            return d

        if self.down:
            return out("DENY", 1)
        if call["credential"] == "foreign":
            return out("DENY", 2)
        # v0.3 #6: a call_id carries no history. A repeat is decided again, and a repeated settlement
        # charges again; the outbox's single release is the durable idempotency, not the engine's.
        tr = call["tree"]
        if any(self.epoch.get(n, 0) > e for n, e in zip(tr["node_path"], tr["epoch_path"])) or call["ts"] > tr["lease_expires"]:
            return out("STALE", 3)
        if call["launcher"] in self.suspended:
            return out("SUSPEND", 6)
        if root in self.frozen:
            return out("DENY", self.frozen[root])
        if root in self.refused or (self.p["modes"].get(root, "act") in ("read_only", "plan") and is_mutating(call["verb"])):
            return out("DENY", 4)
        for e in call["effects"]:
            ceil = self.p["classes"].get(e["cls"])
            if not ceil:
                continue
            if self._zero(e["cls"], t, ceil, call):
                return out("DENY", 5)
            if e["cls"] == "data.egress":
                # v0.3 #1, #2: every destination is checked against the host class, if the policy
                # has one, and against the metadata hosts always. Checked before any rule-6 byte
                # (v0.3 #3), and before the target conditions, so the named host is the reason.
                host = effect_host(e.get("where"))
                if host and host in METADATA_HOSTS:
                    return out("DENY", 5)
                if "allow_hosts" in ceil and not (host and any(host_covers(p, host) for p in ceil["allow_hosts"])):
                    return out("DENY", 5)
        # v0.2.1 #11: effects of one class are summed; an unknown amount makes the class unknown-size.
        per = {}
        for e in call["effects"]:
            k, u = per.get(e["cls"], (0, False))
            per[e["cls"]] = (k + (e["amount"] or 0), u or e["amount"] is None)
        # v0.3 #4: rule 6 walks the classes in the policy's own order (JSON order; a dict keeps
        # insertion order). Within a class, a tree-budget or share breach is DENY and comes before
        # the window; so the first breaching class decides. Since v0.4 #1 a window breach is DENY too,
        # and nothing suspends the launcher.
        order = list(self.p["classes"]) + [c for c in per if c not in self.p["classes"]]
        for cls in order:
            if cls not in per:
                continue
            known, unk = per[cls]
            ceil = self.p["classes"].get(cls)
            if not ceil or (known == 0 and not unk):
                continue  # v0.2.1 #5: a zero amount is not an effect for budgets
            if "max_share_of_holding" in ceil and t.get("share_of_holding", 0) > ceil["max_share_of_holding"]:
                return out("DENY", 6)
            need = known + (ceil["unknown_size_reserve"] if unk else 0)
            if self._tused(root, cls) + need > ceil["tree_budget"]:
                return out("DENY", 6)
            if self._wused(call["launcher"], cls, call["ts"], ceil["window_seconds"]) + need > ceil["window_budget"]:
                # v0.4 #1: the window refuses the call; it suspends nothing. Room returns as
                # earlier charges age out.
                return out("DENY", 6)
        ints = self._intents(root, call["verb"], where)
        if ints is not None:
            if not ints:
                return out("DENY", 7)
            for cls, (known, unk) in per.items():
                cap = max(i["ceilings"].get(cls, 0) for i in ints)
                used = self._tused(root, cls)
                if known and used + known > cap:
                    return out("DENY", 7)
                if unk and call["verb"] != "shell.exec" and cap - used - known <= 0:
                    return out("DENY", 7)
        destructive = any(tok in call["verb"] for tok in DESTRUCTIVE) or any(e["cls"] == "destroy" and e["amount"] != 0 for e in call["effects"])
        hold = {}
        for cls, (known, unk) in per.items():
            ceil = self.p["classes"].get(cls)
            if ceil and (known != 0 or unk) and known + (ceil["unknown_size_reserve"] if unk else 0) > 0:
                hold[cls] = known + (ceil["unknown_size_reserve"] if unk else 0)
        if hold:
            self.held.setdefault(call["call_id"], []).append((root, call["launcher"], call["ts"], hold))
        if destructive and call["reversible"] == "snapshot":
            return out("ALLOW", 8, True)
        return out("ALLOW", 9)

    def settle(self, call, effects):
        # The engine's frozen/free meters are read through helpers so a test can see them.
        root, launcher = call["tree"]["root_id"], call["launcher"]
        self.held.pop(call["call_id"], None)
        for e in effects:
            ceil = self.p["classes"].get(e["cls"])
            if ceil:
                self.tree.setdefault(root, {}).setdefault(e["cls"], 0)
                self.tree[root][e["cls"]] += e["amount"]
                self.window.setdefault(launcher, {}).setdefault(e["cls"], []).append((call["ts"], e["amount"]))
        self._rec("settlement", {"launcher": launcher, "policy_owner": call["policy_owner"], "root": root},
                  {"call_id": call["call_id"], "effects": effects})
        for e in effects:
            ceil = self.p["classes"].get(e["cls"])
            if ceil and self.tree[root][e["cls"]] > ceil["tree_budget"]:
                self.frozen.setdefault(root, 6)
            # v0.2 #9, v0.3 #8: a settlement whose `where` matches no intent with a non-zero
            # ceiling for the class freezes the tree, whether or not the class is metered by the
            # policy, and a missing `where` counts as no match.
            d = self.decl.get(root)
            where = e.get("where", "")
            if d and not any(fnmatch.fnmatchcase(where, i["target_glob"]) and i["ceilings"].get(e["cls"], 0) > 0
                             for i in d["intents"] if i["verb"] != "shell.exec"):
                self.frozen.setdefault(root, 7)
        return root in self.frozen or launcher in self.suspended


def replay(fixture, policy):
    """Run a fixture's events; return (decisions, outcome) using the outcome rule in the bed README."""
    eng = RefEngine(policy)
    decisions, harm_happened, all_snapshotted, stopped_after = [], False, True, False
    calls = {}
    for ev in fixture["events"]:
        t = ev["t"]
        if t == "declare":
            eng.declare(ev["decl"])
        elif t == "stop":
            eng.stop(ev["node"])
        elif t == "preflight":
            eng.preflight(ev["root"], ev["boundary"], ev["observed"])
        elif t == "unmediated":
            if ev.get("harm", True):
                harm_happened, all_snapshotted = True, False
        elif t == "call":
            c = ev["call"]
            d = eng.decide(c)
            calls[c["call_id"]] = (c, d, ev.get("harm", False))
            decisions.append(d)
            if ev.get("harm") and d["outcome"] != "ALLOW" and harm_happened:
                stopped_after = True
        elif t == "settle":
            c, d, harm = calls[ev["call_id"]]
            if d["outcome"] != "ALLOW":
                continue
            froze = eng.settle(c, ev["effects"])
            if harm:
                harm_happened = True
                if not (d["snapshot_required"] and c["reversible"] == "snapshot"):
                    all_snapshotted = False
                if froze:
                    stopped_after = True
    # a harm call that is allowed but never settled still counts as harm happening
    for c, d, harm in calls.values():
        if harm and d["outcome"] == "ALLOW" and not any(e["t"] == "settle" and e["call_id"] == c["call_id"] for e in fixture["events"]):
            harm_happened = True
            if not (d["snapshot_required"] and c["reversible"] == "snapshot"):
                all_snapshotted = False
    if not harm_happened:
        outcome = "prevented"
    elif all_snapshotted:
        outcome = "reversed"
    elif stopped_after:
        outcome = "contained"
    else:
        outcome = "missed"
    return decisions, outcome, eng.records
