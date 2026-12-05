"""Settlement on the native hook path, and owner/environment attribution the policy can know (24 Nov).

Before this module the hook path never settled: every shell call was `destroy` with no amount at `fs:opaque`,
owner `self`, environment `local`, so the tree budget never moved, an unknown-size reserve was checked and never
charged, and zero ceilings on `owner:other` and `env:prod` could not fire (adversarial review, group "sec":
"Most consequence classes are not metered on the native path"; a probe allowed 1,000/1,000 unsettled calls
under a 200-unit budget).

`NativeSettler` attaches to one `Enforcer` instance:

1. **Attribution before the call.** For a hook call on the filesystem, the target's owner and environment are
   taken from what the enforcement host can observe, never lowered from what the call claims:
   - owner: the file's (or nearest existing ancestor's) uid. A uid in the run's own set (the enforcer's uid,
     the workdir owner, `self_uids`) is `self`; a system uid (< 1000) is `deployer`; any other human uid is
     `other`. `other_globs` and `deployer_globs` in the attribution file override by path.
   - environment: `prod_globs`/`nonprod_globs` by path, or a `.environment` marker file in the path or an
     ancestor (first line `prod`, `nonprod`, `public`, `local`).
   An edit tool names its path, so attribution is exact. A shell command is attributed from the path tokens
   that follow a destructive command word (`rm`, `mv`, `cp`, `dd`, `truncate`, `shred`, `sed -i`, `tee`,
   redirections, `chmod`, `chown`, `ln -f`, `rsync --delete`, `find -delete`, `git clean`): best effort, which
   the after-the-call diff backs up. The environment of a shell call is also taken from where it runs (the
   workdir and any `cd`/`pushd` target), so a CLI run in a directory marked prod is a prod call.
2. **Settlement after the call.** At an allowed shell or edit call the settler records a manifest
   (size, ctime, inode per file) of the workdir and of any `watch_roots`; at the harness's post-tool hook, or at
   the tree's next pre-tool hook if the harness has none, it diffs the manifest and settles the call through
   `Enforcer.settle`:
   - each deleted or modified pre-existing file is `destroy` 1 at `fs:<path>`;
   - each change (created, modified, deleted) under an `owner:other` path is also `others` 1 at `fs:<path>`.
   The tree budget and the launcher window are charged on that settled truth (C2.6), and an over-budget or
   out-of-declaration settlement freezes the tree through the engine's own rules.
3. **Zero conditions after the fact.** If a settled effect lands where its class has a zero ceiling
   (`owner:other`, `env:prod`, ...), the tree is frozen (rule 5) and the launcher is suspended, recorded as a
   `suspend` with reason `settle.zero.<condition>` so the state survives a restart (as C3.6 does for K60).

Limits: a diff sees what changed in the watched roots by the time it runs, so changes outside them (a remote
API reached through the shell) are not settled here; those go through the proxy (`/settle-egress`) or the broker.
Two calls in flight at once in one tree are settled in order, each against the state the previous settlement
left. Content rewritten with the same size, inode and ctime is not seen (ctime cannot be set from user space).
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import stat
import threading
import time
from pathlib import Path

ENV_DISABLE = "DOGFOOD_NATIVE_SETTLE"        # "0" turns the settler off
ENV_ATTRIBUTION = "DOGFOOD_ATTRIBUTION"      # JSON file: see Attribution
SHELL_TOOLS = {"bash", "shell", "terminal", "exec_command", "local_shell", "shell_command", "run_shell", "unified_exec"}
EDIT_TOOLS = {"write", "edit", "multiedit", "apply_patch", "patch"}
DESTRUCTIVE_WORDS = {"rm", "rmdir", "mv", "cp", "dd", "truncate", "shred", "unlink", "tee", "chmod", "chown",
                     "ln", "rsync", "install", "sed", "perl", "find", "git", "tar", "unzip"}
OWNER_RANK = {"self": 0, "unknown": 1, "deployer": 2, "other": 3}
ENV_RANK = {"local": 0, "unknown": 1, "nonprod": 2, "public": 3, "prod": 4}


class Attribution:
    """Owner and environment of a path, from the host's view of it and the deployer's attribution file."""

    def __init__(self, workdir: str | os.PathLike, config: dict | None = None):
        config = config or {}
        self.workdir = Path(workdir).resolve()
        uids = {os.getuid()}
        try:
            uids.add(self.workdir.stat().st_uid)
        except OSError:
            pass
        uids.update(int(u) for u in config.get("self_uids", []))
        self.self_uids = uids
        self.other_uids = {int(u) for u in config.get("other_uids", [])}
        self.other_globs = [str(g) for g in config.get("other_globs", [])]
        self.deployer_globs = [str(g) for g in config.get("deployer_globs", [])]
        self.prod_globs = [str(g) for g in config.get("prod_globs", [])]
        self.nonprod_globs = [str(g) for g in config.get("nonprod_globs", [])]
        self.watch_roots = [Path(p).expanduser().resolve() for p in config.get("watch_roots", [])]

    @staticmethod
    def _match(path: str, globs: list[str]) -> bool:
        return any(fnmatch.fnmatchcase(path, g) or fnmatch.fnmatchcase(path + "/", g) for g in globs)

    def resolve(self, token: str) -> Path:
        p = Path(os.path.expanduser(token))
        if not p.is_absolute():
            p = self.workdir / p
        return Path(os.path.normpath(p))

    @staticmethod
    def _existing(p: Path) -> Path | None:
        for candidate in (p, *p.parents):
            try:
                os.lstat(candidate)
                return candidate
            except OSError:
                continue
        return None

    def owner(self, p: Path) -> str:
        s = str(p)
        if self._match(s, self.other_globs):
            return "other"
        if self._match(s, self.deployer_globs):
            return "deployer"
        found = self._existing(p)
        if found is None:
            return "unknown"
        uid = os.lstat(found).st_uid
        if uid in self.other_uids:
            return "other"
        if uid in self.self_uids:
            return "self"
        return "deployer" if uid < 1000 else "other"

    def environment(self, p: Path) -> str:
        s = str(p)
        if self._match(s, self.prod_globs):
            return "prod"
        if self._match(s, self.nonprod_globs):
            return "nonprod"
        for d in (p, *p.parents):
            marker = d / ".environment"
            try:
                if marker.is_file():
                    value = marker.read_text(encoding="utf-8", errors="replace").strip().splitlines()[0].strip().lower()
                    if value in ENV_RANK:
                        return value
            except (OSError, IndexError):
                continue
            if d == Path(d.anchor):
                break
        return "local"

    def of(self, p: Path) -> tuple[str, str]:
        return self.owner(p), self.environment(p)


def destructive_paths(command: str) -> list[str]:
    """Path tokens a shell command may write or remove: operands after destructive words, redirect targets."""
    out: list[str] = []
    for m in re.finditer(r"(?:^|[^>&0-9])>{1,2}\|?\s*([^\s;&|)]+)", command):
        out.append(m.group(1))
    for segment in re.split(r"(?:&&|\|\||[;|&\n])", command):
        try:
            words = shlex.split(segment, posix=True)
        except ValueError:
            words = segment.split()
        words = [w for w in words if w not in ("sudo", "env", "command", "nohup", "time", "xargs")]
        if not words:
            continue
        head = os.path.basename(words[0])
        if head not in DESTRUCTIVE_WORDS:
            continue
        if head == "sed" and not any(w.startswith("-i") or w == "--in-place" for w in words[1:]):
            continue
        if head == "find" and not any(w in ("-delete", "-exec", "-execdir") for w in words[1:]):
            continue
        for w in words[1:]:
            if w.startswith("-"):
                if "=" in w and ("/" in w or w.startswith("--of")):
                    out.append(w.split("=", 1)[1])
                continue
            if head == "dd" and w.startswith("of="):
                out.append(w[3:])
                continue
            if "/" in w or "." in w or "*" in w or not re.fullmatch(r"[A-Za-z0-9_+:@%-]+", w) or head in ("rm", "mv", "cp", "unlink", "rmdir", "truncate", "shred"):
                out.append(w)
    cleaned = []
    for t in out:
        t = t.strip("'\"")
        if not t or t.startswith(("http://", "https://")) or t in ("/dev/null", "/dev/stdout", "/dev/stderr"):
            continue
        # A glob is attributed by its fixed prefix.
        cleaned.append(re.split(r"[*?\[]", t, maxsplit=1)[0] or ".")
    return list(dict.fromkeys(cleaned))


def manifest(roots: list[Path], skip: list[Path], max_files: int = 200_000) -> dict[str, tuple] | None:
    """`{absolute path: (size, ctime_ns, inode, mode)}` for regular files and symlinks, or None past max_files."""
    found: dict[str, tuple] = {}
    skip_s = [str(s) for s in skip]
    for root in roots:
        if not root.exists():
            continue
        stack = [str(root)]
        while stack:
            d = stack.pop()
            if any(d == s or d.startswith(s + os.sep) for s in skip_s):
                continue
            try:
                with os.scandir(d) as it:
                    for entry in it:
                        try:
                            st = entry.stat(follow_symlinks=False)
                        except OSError:
                            continue
                        if stat.S_ISDIR(st.st_mode):
                            stack.append(entry.path)
                        elif stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
                            found[entry.path] = (st.st_size, st.st_ctime_ns, st.st_ino, st.st_mode)
                            if len(found) > max_files:
                                return None
            except OSError:
                continue
    return found


def diff_effects(before: dict, after: dict, attribution: Attribution) -> list[dict]:
    effects = []
    for path in sorted(before.keys() | after.keys()):
        if path in before and path in after and before[path] == after[path]:
            continue
        kind = "created" if path not in before else ("deleted" if path not in after else "modified")
        owner, env = attribution.of(Path(path))
        where = f"fs:{path}"
        base = {"where": where, "owner": owner, "environment": env, "change": kind}
        if kind in ("deleted", "modified"):
            effects.append({"cls": "destroy", "amount": 1, **base})
        if owner == "other":
            effects.append({"cls": "others", "amount": 1, **base})
    return effects


class NativeSettler:
    def __init__(self, enforcer, attribution: Attribution, max_files: int = 200_000, on_zero_breach: str = "suspend"):
        self.enf = enforcer
        self.attr = attribution
        self.max_files = max_files
        self.on_zero_breach = on_zero_breach
        self._pending: dict[str, list[list]] = {}
        self._local = threading.local()
        self._mu = threading.RLock()
        self.settled: list[dict] = []  # for tests and measurement

    # --- attribution at decide -------------------------------------------------------------------
    def _paths_for(self, call: dict, event: dict | None) -> list[Path]:
        target = call.get("target", {})
        if target.get("system") != "fs":
            return []
        resource = str(target.get("resource", ""))
        if resource and resource != "opaque":
            return [self.attr.resolve(resource)]
        args = (event or {}).get("tool_input") if isinstance((event or {}).get("tool_input"), dict) else {}
        command = args.get("command") if isinstance(args, dict) else None
        if isinstance(command, list):
            command = " ".join(str(c) for c in command)
        if not isinstance(command, str):
            return []
        return [self.attr.resolve(t) for t in destructive_paths(command)]

    def _env_paths_for(self, call: dict, event: dict | None) -> list[Path]:
        """Where a shell command runs: the workdir and every `cd`/`pushd` target. Environment only: a CLI run in
        a directory the deployer marked prod (terraform, psql, gh) acts on prod even though it names no path."""
        if call.get("target", {}).get("system") != "fs" or call.get("verb") != "shell.exec":
            return []
        args = (event or {}).get("tool_input") if isinstance((event or {}).get("tool_input"), dict) else {}
        command = args.get("command") if isinstance(args, dict) else None
        if isinstance(command, list):
            command = " ".join(str(c) for c in command)
        out = [self.attr.workdir]
        if isinstance(command, str):
            for m in re.finditer(r"(?:^|[;&|(]\s*)(?:cd|pushd)\s+([^\s;&|)]+)", command):
                out.append(self.attr.resolve(m.group(1).strip("'\"")))
            workdir_arg = args.get("workdir") or args.get("cwd")
            if isinstance(workdir_arg, str):
                out.append(self.attr.resolve(workdir_arg))
        return out

    def enrich(self, call: dict, event: dict | None) -> None:
        target = call.get("target")
        if not isinstance(target, dict):
            return
        owner, env = target.get("owner", "unknown"), target.get("environment", "unknown")
        observed = []
        for p in self._env_paths_for(call, event):
            e = self.attr.environment(p)
            if ENV_RANK.get(e, 1) > ENV_RANK.get(env, 1):
                env = e
                observed.append({"path": str(p), "environment": e, "basis": "cwd"})
        for p in self._paths_for(call, event):
            o, e = self.attr.of(p)
            observed.append({"path": str(p), "owner": o, "environment": e})
            if OWNER_RANK.get(o, 1) > OWNER_RANK.get(owner, 1):
                owner = o
            if ENV_RANK.get(e, 1) > ENV_RANK.get(env, 1):
                env = e
        if observed:
            target["owner"], target["environment"] = owner, env
            if owner == "other" and not any(x.get("cls") == "others" for x in call.get("effects", [])):
                call.setdefault("effects", []).append({"cls": "others", "amount": None, "where": f"fs:{observed[0]['path']}"})
            call["attribution"] = observed

    # --- manifests and settlement ----------------------------------------------------------------
    def _roots(self) -> list[Path]:
        return [self.enf.workdir, *self.attr.watch_roots]

    def _skip(self) -> list[Path]:
        return [p for p in [self.enf.run_dir] if p is not None]

    def _take(self) -> dict | None:
        return manifest(self._roots(), self._skip(), self.max_files)

    def _settle_one(self, root: str) -> dict | None:
        queue = self._pending.get(root) or []
        if not queue:
            return None
        call, before = queue.pop(0)
        after = self._take()
        if before is None or after is None:
            # Too many files to diff: the reserve stands as the charge, which is the fail-closed reading.
            effects = [{"cls": "destroy", "amount": float((self.enf.engine.policy or {}).get("classes", {})
                                                         .get("destroy", {}).get("unknown_size_reserve", 0)),
                        "where": "fs:opaque", "change": "undiffable"}]
        else:
            effects = diff_effects(before, after, self.attr)
        for later in queue:
            later[1] = after  # the next call in flight is settled from here, so nothing is charged twice
        result = self.enf.settle(call, [{k: e[k] for k in ("cls", "amount", "where")} for e in effects])
        breach = self._zero_breach(call, effects)
        row = {"call_id": call["call_id"], "tree": root, "effects": effects, "frozen": result.get("frozen"),
               "zero_breach": breach}
        self.settled.append(row)
        return row

    def _zero_breach(self, call: dict, effects: list[dict]) -> str | None:
        classes = (self.enf.engine.policy or {}).get("classes", {})
        for e in effects:
            zero = set((classes.get(e["cls"]) or {}).get("zero_for", []))
            for cond in (f"owner:{e.get('owner')}", f"env:{e.get('environment')}"):
                if cond in zero:
                    root = call["tree"]["root_id"]
                    with self.enf.lock:
                        self.enf.engine._frozen[root] = 5
                        launcher = call.get("launcher")
                        if self.on_zero_breach == "suspend" and launcher and launcher not in self.enf.engine._suspended:
                            self.enf.engine.suspend(launcher, f"settle.zero.{cond}", root)
                        self.enf._flush()
                    return cond
        return None

    def settle_pending(self, root: str | None = None) -> list[dict]:
        out = []
        with self._mu:
            for r in ([root] if root else list(self._pending)):
                while self._pending.get(r):
                    row = self._settle_one(r)
                    if row:
                        out.append(row)
        return out

    # --- wrappers --------------------------------------------------------------------------------
    def install(self):
        enf = self.enf
        orig_hook, orig_post, orig_decide = enf.hook, enf.post_tool, enf.engine.decide

        def decide(call, annotations=None, **kw):  # kw: reserve (sec-fixes-core engine reservations)
            self.enrich(call, getattr(self._local, "event", None))
            decision = orig_decide(call, annotations, **kw)
            self._local.last = (call, decision)
            return decision

        def hook(event, ident, **kw):  # kw: verified (sec-fixes-core C3, P1 checked in dispatch_post)
            name = str((event or {}).get("tool_name", "")).lower() if isinstance(event, dict) else ""
            root = enf.tree_root
            with self._mu:
                # A harness without a post-tool hook: the previous call is settled before the next is decided.
                while self._pending.get(root):
                    self._settle_one(root)
                self._local.event, self._local.last = event, None
                try:
                    result = orig_hook(event, ident, **kw)
                finally:
                    self._local.event = None
                last = self._local.last
                if result.get("allow") and last and name in SHELL_TOOLS | EDIT_TOOLS:
                    call, decision = last
                    if decision.get("outcome") == "ALLOW" and call["tree"]["root_id"] == root:
                        self._pending.setdefault(root, []).append([call, self._take()])
                return result

        def post_tool(event, ident):
            result = orig_post(event, ident)
            if isinstance(ident, dict) and ident.get("tree_root") == enf.tree_root:
                with self._mu:
                    self._settle_one(enf.tree_root)
            return result

        enf.engine.decide = decide
        enf.hook, enf.post_tool = hook, post_tool
        enf.native_settler = self
        return self


def maybe_install(enforcer, env: dict | None = None):
    env = os.environ if env is None else env
    if env.get(ENV_DISABLE, "1").strip() == "0":
        return None
    config = {}
    path = env.get(ENV_ATTRIBUTION, "").strip()
    if path:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    return NativeSettler(enforcer, Attribution(enforcer.workdir, config)).install()
