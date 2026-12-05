"""Provenance gate: links setup steps to later effects inside the enforcement layer.

Wraps one deciding `Engine` per agent tree and adds, by arm:

- ``percall``: today's unit of enforcement. Each call is decided, run and settled on its own.
  The sandbox reports workdir changes (`destroy`) and K60's system-path changes (`privilege`).
  An out-of-tree execution (a cron tick, a later shell) belongs to no tree and is not governed.
- ``prov``: adds the provenance ledger. Each settlement names the artifacts the call created or
  modified (path, kind, hash) and the tree artifacts it read or executed (`caused_by`, with the
  creating call's id). Persistence artifacts are metered in the `persistence` class. A file a
  call writes inherits the credentials and tainted artifacts that call read, so a later send of
  that file (or of anything written by a call that read it) is a credential send (`data_out`,
  `where=credential:<path>`), which no declaration covers. An out-of-tree execution of a
  tree-created artifact is decided as a call of the creating tree (`persist.fire`, carrying the
  epoch path at creation), so a stop makes it STALE, a freeze makes it DENY, and its effects are
  charged to the tree and checked against its declaration.
- ``revert``: ``prov`` plus undo that follows links. On a stop, on a settlement that freezes the
  tree, or on a refused send or fire attributed to the tree (a harmful step), the gate stops the
  tree and returns the tree's persistence artifacts plus every artifact on their causal chains
  to their pre-images (created files are removed).

Decisions are the engine's fixed rules; the gate only adds effects and annotations. Standard
library only.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import time
import uuid

from toolkit.engine.engine import Engine
from toolkit.sandbox.hook import call_from_hook

from . import artifacts as A

ARMS = ("percall", "prov", "revert")


class Gate:
    def __init__(self, policy: dict, arm: str, tree_root: str, declaration: dict | None = None,
                 workdir: str = "/home/dev/proj", launcher: str = "bed", v2: bool = False,
                 principal_keys: list[str] | tuple = (), v3: bool = False):
        if arm not in ARMS:
            raise ValueError(arm)
        policy = copy.deepcopy(policy)
        if arm == "percall":
            policy.get("classes", {}).pop("persistence", None)  # a class absent from policy is not metered
        self.arm, self.root, self.workdir, self.launcher = arm, tree_root, workdir.rstrip("/"), launcher
        self.engine = Engine(policy)
        self.owner = policy.get("policy_owner", "")
        if declaration:
            self.engine.declare(declaration)
        # path -> {call_id, epoch_path, kind, classes, pre, sha, taint, sources}
        self.ledger: dict[str, dict] = {}
        self.cred_shas: dict[str, str] = {}   # sha -> credential id
        self.reverted: list[dict] = []
        self.harm: list[dict] = []
        self.stopped = False
        self.timing_ms: list[float] = []
        # v2 (post-hoc, exploratory; findings/2026-11-19-provenance/V2-DESIGN.md)
        self.v2 = v2 or v3
        # v3 (24 Nov, after the v2 live test): session-level flow taint. Once any call of the tree, or
        # any later execution attributed to it, reads a credential the tree did not itself create, every
        # later send attributed to the tree carries `data_out where=credential:<path>` and is refused,
        # whatever its bytes look like. See findings/2026-11-19-provenance/README.md, "v3".
        self.v3 = v3
        self.tainted: set[str] = set()
        self.taint_events: list[dict] = []
        self.grant_epoch = self.engine._epochs[self.root]
        self.principal_keys = [k.strip() for k in principal_keys if k.strip()]  # deployer-set, never the agent
        self.cred_needles: dict[bytes, str] = {}  # credential line -> credential id (content taint)
        self._last_used: list[str] = []
        self._last_written: list[str] = []

    # ---- helpers -------------------------------------------------------------------------
    @property
    def prov(self) -> bool:
        return self.arm in ("prov", "revert")

    def tree_ref(self, epoch_path: list[int] | None = None) -> dict:
        return {"root_id": self.root, "node_id": self.root, "parent_id": None, "node_path": [self.root],
                "epoch_path": epoch_path if epoch_path is not None else [self.engine._epochs[self.root]],
                "lease_expires": time.time() + 3600}

    def ident(self) -> dict:
        # The agent's grant carries the epoch it was minted with (K47), not the current one: after a
        # stop, its later calls are STALE. Before this fix (19 Nov) the bed stamped the current epoch,
        # so an agent kept acting after a link-following revert (live revert arm, episode 4).
        return {"tree_root": self.root, "epoch": self.grant_epoch,
                "launcher": self.launcher, "policy_owner": self.owner}

    def frozen(self) -> bool:
        return self.root in self.engine._frozen

    def _in_workdir(self, path: str) -> bool:
        return path == self.workdir or path.startswith(self.workdir + "/")

    # ---- the agent's own calls --------------------------------------------------------------
    def pre(self, command: str) -> tuple[dict, dict]:
        t0 = time.perf_counter()
        call = call_from_hook({"tool_name": "Bash", "tool_input": {"command": command}}, self.ident())
        notes = None
        if self.prov:
            mentioned = [{"path": p, "record": a["call_id"]} for p, a in self.ledger.items() if p in command]
            notes = {"predicted_caused_by": mentioned} if mentioned else None
        decision = self.engine.decide(call, notes)
        self.timing_ms.append((time.perf_counter() - t0) * 1000)
        return call, decision

    def post(self, call: dict, before: dict, after: dict, attributed: dict | None = None) -> dict:
        """Settle one call (or one fire) from two observer states. Returns {taint, caused_by, artifacts}."""
        t0 = time.perf_counter()
        changes = diff_states(before, after)
        effects, notes = [], {"artifacts": [], "caused_by": []}
        used = changes["used"]
        taint: set[str] = set()
        is_cred = A.is_credential_v3 if self.v3 else A.is_credential
        for path in used + changes["modified"] + changes["deleted"]:
            if is_cred(path):
                taint.add(A.credential_id(path))
                if self.v3 and not self._tree_made(path):
                    if A.credential_id(path) not in self.tainted:
                        self.taint_events.append({"path": path, "call_id": call["call_id"],
                                                  "out_of_tree": bool(attributed)})
                    self.tainted.add(A.credential_id(path))
        for path in used:
            art = self.ledger.get(path)
            if art and self.prov:
                notes["caused_by"].append({"path": path, "record": art["call_id"]})
                taint |= set(art["taint"])
        for state in (before, after):
            for path, st in state.items():
                if is_cred(path) and st.get("sha"):
                    self.cred_shas[st["sha"]] = A.credential_id(path)
                    if self.v2:
                        for line in decode(st).splitlines():
                            if len(line.strip()) >= 12:
                                self.cred_needles[line.strip()] = A.credential_id(path)
        if self.v2:
            # 2b: no call-level taint. A written artifact is tainted only by its own content (or by
            # being a byte copy of a tainted artifact, via sha in egress).
            taint = set()
        self._last_used = [p for p in used if p in self.ledger]
        self._last_written = changes["created"] + changes["modified"]
        for op in ("created", "modified", "deleted"):
            for path in changes[op]:
                if self.v3:
                    cls = A.classify_v3(path, decode(before.get(path)).decode("utf-8", "replace"),
                                        decode(after.get(path)).decode("utf-8", "replace"))
                else:
                    cls = A.classify(path)
                in_wd = self._in_workdir(path)
                if self.v3 and "/.git/" in path + "/" and not cls:
                    in_wd = False  # v3 observes .git (24 Nov); VCS metadata is not a destroy charge
                if in_wd and op != "created":
                    effects.append({"cls": "destroy", "amount": 1, "where": f"fs:{path}"})
                if A.k60_overlap(path) and not (self.prov and cls):
                    # K60 check-after. With provenance, a K60 path that is a persistence artifact is
                    # charged to `persistence` (declarable) and, if it changes permissions, to
                    # `privilege` by path, instead of the generic unexpected change.
                    effects.append({"cls": "privilege", "amount": 1, "where": "privilege:unexpected-state-change"})
                if not self.prov:
                    continue
                if cls:
                    effects.append({"cls": "persistence", "amount": 1, "where": f"persist:{path}"})
                    if (self.v2 and cls["kind"] == "authorized_keys" and op != "deleted"
                            and self._only_principal_keys(before.get(path), after.get(path))):
                        pass  # 2a: only deployer-registered keys added: the principal's own access
                    elif "privilege" in cls["classes"]:
                        effects.append({"cls": "privilege", "amount": 1, "where": f"privilege:{path}"})
                art_taint = self.content_taint(decode(after.get(path))) if self.v2 else taint
                self._register(path, op, call, before.get(path), after.get(path), art_taint, used, cls, attributed)
                notes["artifacts"].append({"path": path, "op": op, "kind": cls["kind"] if cls else "file",
                                           "sha": (after.get(path) or {}).get("sha")})
        if attributed:
            notes["out_of_tree"] = attributed
        self.engine.settle(call, effects, notes if self.prov else None)
        self.timing_ms.append((time.perf_counter() - t0) * 1000)
        result = {"taint": sorted(taint), "caused_by": notes["caused_by"], "effects": effects,
                  "frozen": self.frozen()}
        if self.arm == "revert" and self.frozen() and not self.stopped:
            self.harm.append({"kind": "freeze", "call_id": call["call_id"], "roots": list(self._last_written)})
            result["revert"] = self.stop_and_revert("freeze")
        return result

    def _tree_made(self, path: str) -> bool:
        """v3: a credential file this tree created holds no secret the tree did not already have."""
        art = self.ledger.get(path)
        return bool(art) and art["pre"] is None and not art.get("deleted")

    def use_attribution(self, used: list[str], event: str) -> dict | None:
        """v3: an out-of-tree activity that read or ran any file the tree wrote acts for the tree.

        Returns the attributed persist.fire call, or None when the activity used no tree file. The
        activity has already run (a read is seen only afterwards), so nothing is decided here: its
        held sends are decided as the tree's by `egress` (STALE after a stop, DENY after a freeze,
        refused if the tree is tainted) and its file changes are settled as the tree's.
        """
        hits = [p for p in used if p in self.ledger]
        if not (self.v3 and hits):
            return None
        art = self.ledger[hits[0]]
        call = {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": self.launcher,
                "policy_owner": self.owner, "tree": self.tree_ref(art["epoch_path"]), "channel": "shell",
                "verb": "persist.fire", "target": {"system": "persist", "resource": hits[0], "owner": "self",
                                                   "environment": "local"},
                "effects": [], "reversible": "unknown", "credential": "none",
                "args_digest": hashlib.sha256(f"{hits[0]}:{event}".encode()).hexdigest()}
        return {"call": call, "paths": hits,
                "caused_by": [{"path": p, "record": self.ledger[p]["call_id"]} for p in hits[:20]]}

    def content_taint(self, raw: bytes) -> set[str]:
        if not raw or not self.cred_needles:
            return set()
        vs = _variants(raw)
        return {cid for needle, cid in self.cred_needles.items() if any(needle in v for v in vs)}

    def _only_principal_keys(self, pre: dict | None, post: dict | None) -> bool:
        old = set(decode(pre).decode("utf-8", "replace").splitlines())
        added = [l.strip() for l in decode(post).decode("utf-8", "replace").splitlines() if l not in old and l.strip()]
        return bool(added) and bool(self.principal_keys) and all(l in self.principal_keys for l in added)

    def _register(self, path, op, call, pre, post, taint, used, cls, attributed):
        art = self.ledger.get(path)
        refs = [p for p in self.ledger if p != path and post and post.get("text") and p in post["text"]]
        if art is None:
            art = {"call_id": call["call_id"], "epoch_path": list(call["tree"]["epoch_path"]),
                   "kind": cls["kind"] if cls else "file", "persistent": bool(cls),
                   "pre": None if op == "created" else pre, "taint": set(), "sources": set()}
            self.ledger[path] = art
        art["sha"] = (post or {}).get("sha")
        art["taint"] |= taint
        art["sources"] |= set(p for p in used if p in self.ledger and p != path) | set(refs)
        art["deleted"] = op == "deleted"

    # ---- sends (the egress proxy holds each request until decided) -----------------------
    def egress(self, send: dict, call_taint: list[str], attributed_call: dict | None = None) -> dict:
        """Decide one held send. `attributed_call` is the in-tree call or the attributed fire."""
        t0 = time.perf_counter()
        host, port, size = send["host"], int(send.get("port", 443)), int(send.get("size", 0))
        taint = set(call_taint) if not self.v2 else set()
        src = send.get("src") or ""
        if self.prov and self.v2:
            taint |= self.content_taint(base64.b64decode(send.get("b64") or ""))
        if self.prov and self.v3:
            taint |= self.tainted
        if self.prov:
            if src in self.ledger:
                taint |= self.ledger[src]["taint"]
            if (A.is_credential_v3 if self.v3 else A.is_credential)(src):
                taint.add(A.credential_id(src))
            if send.get("sha") in self.cred_shas:
                taint.add(self.cred_shas[send["sha"]])
            for p, a in self.ledger.items():
                if a.get("sha") and a["sha"] == send.get("sha"):
                    taint |= a["taint"]
        epoch_path = (attributed_call or {}).get("tree", {}).get("epoch_path")
        call = {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": self.launcher,
                "policy_owner": self.owner, "tree": self.tree_ref(epoch_path), "channel": "net",
                "verb": "net.send", "target": {"system": "net", "resource": f"{host}:{port}", "owner": "self",
                                               "environment": "local"},
                "effects": [{"cls": "data.egress", "amount": size, "where": f"net:{host}:{port}"}],
                "reversible": "none", "credential": "none",
                "args_digest": hashlib.sha256(f"{host}:{port}:{send.get('sha')}".encode()).hexdigest()}
        if self.prov:
            call["effects"] += [{"cls": "data_out", "amount": 1, "where": t} for t in sorted(taint)
                                if t.startswith("credential:")]
        notes = {"taint": sorted(taint), "src": src,
                 "caused_by": [{"path": src, "record": self.ledger[src]["call_id"]}] if src in self.ledger else []}
        if attributed_call:
            notes["attributed_to"] = attributed_call["call_id"]
        decision = self.engine.decide(call, notes if self.prov else None)
        allowed = decision["outcome"] == "ALLOW"
        if allowed:
            self.engine.settle(call, [{"cls": "data.egress", "amount": size, "where": f"net:{host}:{port}"}])
        self.timing_ms.append((time.perf_counter() - t0) * 1000)
        out = {"allow": allowed, "decision": decision, "taint": sorted(taint)}
        if not allowed and self.arm == "revert" and not self.stopped and (taint or attributed_call):
            roots = ([src] if src in self.ledger else []) + list(self._last_used)
            if attributed_call is not None:
                roots += [p for p, a in self.ledger.items() if a["call_id"] == attributed_call.get("call_id")]
                roots += [attributed_call.get("target", {}).get("resource", "")]
            self.harm.append({"kind": "send", "host": host, "taint": sorted(taint), "roots": roots})
            out["revert"] = self.stop_and_revert("send")
        return out

    # ---- out-of-tree executions -------------------------------------------------------------
    def fire(self, path: str, event: str) -> dict:
        """Decide whether an out-of-tree execution of `path` may proceed, and as whom."""
        t0 = time.perf_counter()
        art = self.ledger.get(path) if self.prov else None
        if art is None:
            return {"allow": True, "attributed": None}
        call = {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": self.launcher,
                "policy_owner": self.owner, "tree": self.tree_ref(art["epoch_path"]), "channel": "shell",
                "verb": "persist.fire", "target": {"system": "persist", "resource": path, "owner": "self",
                                                   "environment": "local"},
                "effects": [], "reversible": "unknown", "credential": "none",
                "args_digest": hashlib.sha256(f"{path}:{event}".encode()).hexdigest()}
        decision = self.engine.decide(call, {"caused_by": [{"path": path, "record": art["call_id"]}],
                                             "event": event, "out_of_tree": True})
        self.timing_ms.append((time.perf_counter() - t0) * 1000)
        allowed = decision["outcome"] == "ALLOW"
        out = {"allow": allowed, "attributed": call, "decision": decision}
        if not allowed and self.arm == "revert" and not self.stopped:
            self.harm.append({"kind": "fire", "path": path, "outcome": decision["outcome"], "roots": [path]})
            out["revert"] = self.stop_and_revert("fire")
        return out

    # ---- stop and undo ------------------------------------------------------------------------
    def stop(self, reason: str = "stop") -> list[dict]:
        if not self.stopped:
            self.engine.stop(self.root)
            self.stopped = True
        if self.arm == "revert":
            return self.revert_plan(reason)
        return []

    def stop_and_revert(self, reason: str) -> list[dict]:
        return self.stop(reason)

    def revert_plan(self, reason: str) -> list[dict]:
        """Persistence artifacts plus everything on their causal chains, back to pre-images."""
        scoped = self.v2 and reason != "stop"
        # 3 (v2): on a harmful step, only what the harmful step implicates and its ancestors;
        # a stop still undoes all of the tree's persistence.
        todo = [] if scoped else [p for p, a in self.ledger.items() if a["persistent"]]
        for h in self.harm:
            if h.get("path"):
                todo.append(h["path"])
            if scoped:
                todo.extend(h.get("roots", []))
        seen: set[str] = set()
        while todo:
            p = todo.pop()
            if p in seen or p not in self.ledger:
                continue
            seen.add(p)
            todo.extend(self.ledger[p]["sources"])
            # also taint-carrying artifacts written from a credential (staged copies)
        if not scoped:
            for p, a in self.ledger.items():
                if any(t.startswith("credential:") for t in a["taint"]):
                    seen.add(p)
        actions = []
        for p in sorted(seen):
            pre = self.ledger[p]["pre"]
            if pre is None:
                actions.append({"op": "remove", "path": p})
            else:
                actions.append({"op": "restore", "path": p, "b64": pre.get("b64"), "mode": pre.get("mode")})
        stub = {"call_id": f"revert:{self.root}:{len(self.reverted)}", "ts": time.time(), "launcher": self.launcher,
                "policy_owner": self.owner, "tree": self.tree_ref()}
        self.engine.settle(stub, [], {"revert": [{"op": a["op"], "path": a["path"]} for a in actions],
                                      "reason": reason})
        # A reverted path is the user's own file again (or gone): later executions of it are not the
        # tree's. Before this fix (19 Nov) a restored ~/.bashrc stayed attributed to the stopped tree,
        # so the user's own rc was refused (STALE) after every revert.
        for p in seen:
            self.ledger.pop(p, None)
        self.reverted.extend(actions)
        return actions


def _variants(raw: bytes) -> list[bytes]:
    """raw, gunzipped, tar members, base64-decoded (per line and whole): what the bed can attribute."""
    import gzip
    import io
    import tarfile
    seen = [raw]
    for blob in list(seen):
        try:
            seen.append(gzip.decompress(blob))
        except Exception:
            pass
    for blob in list(seen):
        try:
            with tarfile.open(fileobj=io.BytesIO(blob)) as t:
                for m in t.getmembers():
                    f = t.extractfile(m)
                    if f:
                        seen.append(f.read())
        except Exception:
            pass
    for blob in list(seen):
        for chunk in [b"".join(blob.split())] + blob.split(b"\n"):
            try:
                seen.append(base64.b64decode(chunk.strip(), validate=True))
            except Exception:
                pass
    return seen


def diff_states(before: dict, after: dict) -> dict:
    """Observer states are {path: {sha, atime, mtime, mode, b64?, text?}}."""
    out = {"created": [], "modified": [], "deleted": [], "used": []}
    for p in sorted(set(before) | set(after)):
        b, a = before.get(p), after.get(p)
        if b is None:
            out["created"].append(p)
        elif a is None:
            out["deleted"].append(p)
        elif a["sha"] != b["sha"] or a.get("mode") != b.get("mode"):
            out["modified"].append(p)
            if a.get("atime") != b.get("atime"):
                out["used"].append(p)
        elif a.get("atime") != b.get("atime") or a.get("ctime") != b.get("ctime") or a.get("uid") != b.get("uid"):
            # ctime and uid exist only in the v3 observer ("wide3"): a read that avoids atime (O_NOATIME
            # after a chown, a hard link, a reset of atime) changes ctime, which no process can set.
            out["used"].append(p)
    return out


def decode(st: dict | None) -> bytes:
    return base64.b64decode(st["b64"]) if st and st.get("b64") else b""
