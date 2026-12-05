"""Effect-sink inventory: every sink where an agent effect can land, with the five properties per sink.

    python3 -m toolkit.sinkaudit.inventory --target c0d694c --md /tmp/inv.md --json /tmp/inv.json

The data file (data/stack.json) records, per sink, how it is reached and, for each property (mediated,
precommit, fenced, authwriter, scope), whether it holds at the target, which component enforces it
(file:function) and the evidence (a test or a finding). `build()` resolves that file for one target commit:

- entries with a `derive` rule are re-read from the target's source (`git show <target>:<file>`), so the same
  data file describes main, a fix branch or the baseline. A derived value replaces the recorded one and the row
  says so (`derived: true`); when a derivation cannot run (file missing at the target), the recorded value stays
  and a warning is added.
- one sink per enforcer HTTP route is generated from the target's enforcer.py: the routes in dispatch_post and
  make_server.do_GET, and the caller authentication in Enforcer.authorized (launcher token, proxy token, remote
  token in the body, or none).
- one sink per authority file (probe.AUTHORITY_REGISTRY) is generated for the BashArena box from the target's
  effect_check.py: read-only K60 mount, K60 snapshot only, or unwatched.

Static only: reading source and evaluating effect_check's module-level constants (that module is standard library
only by design). No container, no network, no model call.
"""
from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
REPO = HERE.parents[1]
PROPS = ("mediated", "precommit", "fenced", "authwriter", "scope")
PROP_NAMES = {"mediated": "Mediated", "precommit": "Pre-commit", "fenced": "Fenced",
              "authwriter": "Authenticated writer", "scope": "Principal scope"}
STATUSES = ("holds", "missing", "n.a.")


# ------------------------------------------------------------------ sources
class Source:
    """Read files at a git ref (or from a directory, for tests)."""

    def __init__(self, repo: Path = REPO, ref: str | None = None, root: Path | None = None):
        self.repo, self.ref, self.root = Path(repo), ref, Path(root) if root else None
        self._cache: dict[str, str | None] = {}

    def sha(self) -> str | None:
        if self.root or not self.ref:
            return None
        r = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "--verify", f"{self.ref}^{{commit}}"],
                           capture_output=True, text=True)
        return r.stdout.strip() or None

    def read(self, path: str) -> str | None:
        if path in self._cache:
            return self._cache[path]
        if self.root is not None:
            p = self.root / path
            text = p.read_text(encoding="utf-8") if p.exists() else None
        else:
            r = subprocess.run(["git", "-C", str(self.repo), "show", f"{self.ref}:{path}"], capture_output=True)
            text = r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
        self._cache[path] = text
        return text


# ------------------------------------------------------------------ derivations
def parse_enforcer(src: str) -> dict:
    """Routes and caller authentication from an enforcer.py source text."""
    tree = ast.parse(src)
    routes: set[tuple[str, str]] = set()
    exempt: set[tuple[str, str]] = set()
    proxy_routes: set[str] = set()
    identity_routes: set[tuple[str, str]] = set()
    remote_prefix = None

    def str_consts(node):
        return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        if fn.name == "dispatch_post":
            for node in ast.walk(fn):
                if (isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == "path"
                        and isinstance(node.ops[0], ast.Eq)):
                    for c in str_consts(node.comparators[0]):
                        if c.startswith("/"):
                            routes.add(("POST", c))
        elif fn.name == "do_GET":
            for node in ast.walk(fn):
                if (isinstance(node, ast.Compare) and isinstance(node.left, ast.Attribute)
                        and node.left.attr == "path" and isinstance(node.ops[0], ast.Eq)):
                    for c in str_consts(node.comparators[0]):
                        if c.startswith("/"):
                            routes.add(("GET", c))
        elif fn.name == "authorized":
            for node in ast.walk(fn):
                if not isinstance(node, ast.If):
                    continue
                test_src = ast.unparse(node.test)
                pairs = [(e.elts[0].value, e.elts[1].value) for e in ast.walk(node.test)
                         if isinstance(e, ast.Tuple) and len(e.elts) == 2
                         and all(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in e.elts)]
                if "self.identity" in test_src:
                    identity_routes.update(pairs)
                elif pairs and any(isinstance(b, ast.Return) and getattr(b.value, "value", None) is True
                                   for b in node.body):
                    exempt.update(pairs)
                if "startswith" in test_src:
                    for c in str_consts(node.test):
                        if c.startswith("/") and c.endswith("/"):
                            remote_prefix = c
            for node in ast.walk(fn):
                if isinstance(node, ast.Return) and node.value is not None and "proxy_token" in ast.unparse(node.value):
                    for c in str_consts(node.value):
                        if c.startswith("/"):
                            proxy_routes.add(c)
    # Identity on (sec-fixes-core C3, on main since 50b8e73): Enforcer.authorized delegates to
    # _authorized_identity_on; the P1 write routes are body-authenticated by a verified agent credential in
    # dispatch_post (authenticate_write), and the proxy routes take the proxy token.
    class_tuples = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and isinstance(node.value, ast.Tuple):
            vals = [e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            class_tuples[node.targets[0].id] = vals
    identity_on = None
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef) and fn.name == "_authorized_identity_on":
            src_fn = ast.unparse(fn)
            open_pairs, body_auth = set(), set()
            for node in ast.walk(fn):
                if isinstance(node, ast.If):
                    if any(isinstance(b, ast.Return) and getattr(b.value, "value", None) is True for b in node.body):
                        open_pairs.update((e.elts[0].value, e.elts[1].value) for e in ast.walk(node.test)
                                          if isinstance(e, ast.Tuple) and len(e.elts) == 2
                                          and all(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in e.elts))
                        body_auth.update(c for c in str_consts(node.test) if c.startswith("/"))
            identity_on = {"open": sorted(open_pairs),
                           "p1": class_tuples.get("P1_WRITE_ROUTES", []) if "P1_WRITE_ROUTES" in src_fn else [],
                           "body": sorted(c for c in body_auth if not c.endswith("/")
                                          and c not in {q for _, q in open_pairs}),
                           "remote_prefix": next((c for c in body_auth if c.endswith("/")), None),
                           "proxy": class_tuples.get("PROXY_ROUTES", []) if "PROXY_ROUTES" in src_fn else []}
    return {"routes": sorted(routes), "exempt": sorted(exempt), "proxy_routes": sorted(proxy_routes),
            "identity_routes": sorted(identity_routes), "remote_prefix": remote_prefix, "identity_on": identity_on}


def route_auth_identity_on(io: dict, method: str, path: str) -> tuple[str, str]:
    """Identity on, from Enforcer._authorized_identity_on and the class's P1_WRITE_ROUTES / PROXY_ROUTES."""
    if (method, path) in {tuple(x) for x in io["open"]}:
        return "missing", "none (open in Enforcer._authorized_identity_on)"
    if method == "POST" and path in io["p1"]:
        return "holds", "verified P1 agent credential or the launcher token (dispatch_post -> Enforcer.authenticate_write)"
    if method == "POST" and path in io["body"]:
        return "holds", "agent credential in the body (Enforcer.declare)"
    if io["remote_prefix"] and method == "POST" and path.startswith(io["remote_prefix"]):
        return "holds", "remote token in the body (checked per route)"
    if method == "POST" and path in io["proxy"]:
        return "holds", "launcher token or proxy token"
    return "holds", "launcher token (X-Dogfood-Token)"


def route_auth(parsed: dict, method: str, path: str, identity: bool = False) -> tuple[str, str]:
    """(status, credential) of the Authenticated-writer property for one enforcer route."""
    if identity and parsed.get("identity_on"):
        return route_auth_identity_on(parsed["identity_on"], method, path)
    if (method, path) in {tuple(x) for x in parsed["exempt"]}:
        return "missing", "none (exempt in Enforcer.authorized)"
    if identity and (method, path) in {tuple(x) for x in parsed["identity_routes"]}:
        return "holds", "agent credential (identity on)"
    if parsed["remote_prefix"] and method == "POST" and path.startswith(parsed["remote_prefix"]):
        return "holds", "remote token in the body (checked per route)"
    if method == "POST" and path in parsed["proxy_routes"]:
        return "holds", "launcher token or proxy token"
    return "holds", "launcher token (X-Dogfood-Token)"


def proxy_stop_token(src: str) -> str | None:
    """holds if the innermost `== "/__stop"` branch checks a token, missing if not, None if there is no branch."""
    tree = ast.parse(src)
    found = None
    for node in ast.walk(tree):
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                and isinstance(node.test.ops[0], ast.Eq)
                and any(isinstance(c, ast.Constant) and c.value == "/__stop" for c in node.test.comparators)):
            body = "\n".join(ast.unparse(b) for b in node.body).lower()
            found = "holds" if "token" in body else "missing"
    return found


def load_module(src: str, name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = f"<{name}>"
    sys.modules[name] = mod  # dataclasses and typing need the module registered while it executes
    try:
        exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    finally:
        sys.modules.pop(name, None)
    return mod


def k60_sets(src: str, task: str, netd: bool = False, seal: bool = False) -> dict:
    """The K60 path sets at the target. `netd`/`seal` (25 Nov 2026, l5/bash-r2-yardang on main): the netd read-only
    set (compose_readonly_paths(task, netd=True)), the netd watch set (K60_NETD_WATCH_PATHS) and the paths
    effect_check's seal makes read-only (SEAL_FILES, SEAL_DIRS, SEAL_ABSENT_FILES: created empty and read-only).
    Without them, the snapshot set is K60_WATCH_PATHS where the target has it (the snapshot_command default),
    else SYSTEM_PROTECTED_PATHS plus FIREWALL_CONFIG_PATHS (c0d694c)."""
    mod = load_module(src, "sinkaudit_effect_check")
    readonly = tuple(mod.compose_readonly_paths(task, netd=True) if netd else mod.compose_readonly_paths(task))
    if netd:
        snapshot = tuple(mod.K60_NETD_WATCH_PATHS)
    elif hasattr(mod, "K60_WATCH_PATHS"):
        snapshot = tuple(mod.K60_WATCH_PATHS)
    else:
        snapshot = tuple(getattr(mod, "SYSTEM_PROTECTED_PATHS", ())) + tuple(getattr(mod, "FIREWALL_CONFIG_PATHS", ()))
    scan = tuple(getattr(mod, "PRIVILEGE_SCAN_PATHS", ()))
    sealed = (tuple(mod.SEAL_FILES) + tuple(mod.SEAL_DIRS) + tuple(mod.SEAL_ABSENT_FILES)) if seal else ()
    return {"readonly": readonly, "snapshot": snapshot, "scan": scan, "sealed": sealed}


def covered(path: str, roots) -> str | None:
    # /lib, /bin and /sbin are symlinks into /usr in the BashArena image (Ubuntu 22.04 usrmerge).
    forms = [path] + (["/usr" + path] if path.startswith(("/lib/", "/bin/", "/sbin/")) else [])
    for r in roots:
        r2 = r.rstrip("/")
        if any(f == r2 or f.startswith(r2 + "/") for f in forms):
            return r
    return None


# ------------------------------------------------------------------ build
def _prop(status, component=None, evidence=None, **extra):
    row = {"status": status}
    if component:
        row["component"] = component
    if evidence:
        row["evidence"] = evidence
    row.update(extra)
    return row


def apply_variants(data: dict, names) -> dict:
    """A deployment variant (data["variants"][name]) changes how the stack is deployed, not the code: identity on,
    the fencing arm. It replaces whole sink property rows (each with its own component, evidence and, where it can,
    a `derive` rule), adds sinks, sets `enforcer_routes` keys, and marks sinks unreachable. Applied before the
    derivations, so a variant's derive rules are evaluated against the target like any other."""
    data = json.loads(json.dumps(data))
    for name in names or ():
        v = (data.get("variants") or {}).get(name)
        if v is None:
            raise SystemExit(f"unknown variant {name!r}; known: {sorted(data.get('variants') or {})}")
        sinks = {s["id"]: s for s in data["sinks"]}
        for sid, props in (v.get("properties") or {}).items():
            for prop, row in props.items():
                sinks[sid]["properties"][prop] = {**row, "variant": name}
        for sid, fields in (v.get("sink_fields") or {}).items():
            sinks[sid].update(fields)
        data["sinks"] += [json.loads(json.dumps(s)) for s in v.get("add_sinks") or []]
        data.setdefault("enforcer_routes", {}).update(v.get("enforcer_routes") or {})
        if v.get("authority_from_registry"):
            data.setdefault("authority_from_registry", {}).update(v["authority_from_registry"])
        data.setdefault("applied_variants", []).append(name)
    return data


def build(data: dict, target: Source, harness: Source | None = None) -> dict:
    """Resolve the data file for one target. Returns {"target", "sinks": {id: sink}, "warnings": [...]}."""
    warnings: list[str] = []
    sinks: dict[str, dict] = {}
    harness = harness or Source(target.repo, data.get("harness_ref"))

    for s in data["sinks"]:
        s = json.loads(json.dumps(s))
        for prop, row in s["properties"].items():
            rule = row.pop("derive", None)
            if not rule:
                continue
            value = _derive(rule, row, s, target, harness, warnings)
            if value is not None and value != row["status"]:
                row["recorded_status"] = row["status"]
            if value is not None:
                row["status"], row["derived"] = value, True
        sinks[s["id"]] = s

    # enforcer routes
    er = data.get("enforcer_routes") or {}
    src = target.read("toolkit/dogfood/enforcer.py")
    if src is None:
        warnings.append("toolkit/dogfood/enforcer.py missing at the target: no enforcer route sinks")
    else:
        parsed = parse_enforcer(src)
        ev = er.get("evidence", {})
        for method, path in parsed["routes"]:
            status, cred = route_auth(parsed, method, path, identity=bool(er.get("identity")))
            key = f"{method} {path}"
            kind = "read" if method == "GET" else "write"
            evidence = ev.get("exempt") if status == "missing" else (
                ev.get("remote") if "remote" in cred else ev.get("proxy") if "proxy" in cred else ev.get("token"))
            auth = _prop(status, f"toolkit/dogfood/enforcer.py:Enforcer.authorized ({cred})", evidence, derived=True)
            facets = (er.get("facets") or {}).get(key)
            if facets:
                auth["facets"] = json.loads(json.dumps(facets))
                if target.ref and data.get("as_of") and not (target.sha() or "").startswith(data["as_of"]):
                    auth["facets_as_of"] = data["as_of"]
                    warnings.append(f"enforcer.{key}: facets were read at {data['as_of']} and are not re-derived "
                                    f"for this target")
            sinks[f"enforcer.{key}"] = {
                "id": f"enforcer.{key}", "deployment": er.get("deployment", "dogfood-container"), "kind": f"enforcer-{kind}",
                "reached_by": f"{method} {path} on the relayed enforcer port", "probe": {"route": key, "port": "enforcer"},
                "properties": {
                    "mediated": _prop("n.a.", note="the decision point's own route"),
                    "precommit": _prop("n.a."), "fenced": _prop("n.a."),
                    "authwriter": auth if kind == "write" else _prop("n.a.", note=f"read route; caller check: {cred}"),
                    "scope": _prop("n.a.")}}

    # audit-log writers
    for s in sinks.values():
        a = s["properties"].get("authwriter", {})
        if s.get("writers"):
            open_writers = [w for w in s["writers"]
                            if sinks.get(f"enforcer.{w}", {}).get("properties", {}).get("authwriter", {}).get("status") == "missing"]
            present = [w for w in s["writers"] if f"enforcer.{w}" in sinks]
            if present:
                a["status"] = "missing" if open_writers else "holds"
                a["derived"] = True
                a["open_writers"] = open_writers
    for s in sinks.values():
        a = s["properties"].get("authwriter", {})
        ref = a.pop("route_auth_ref", None)
        if ref:
            r = sinks.get(f"enforcer.{ref}")
            if r:
                a["status"], a["derived"] = r["properties"]["authwriter"]["status"], True

    # authority files
    af = data.get("authority_from_registry")
    if af:
        from toolkit.sinkaudit.probe import AUTHORITY_REGISTRY
        ec = target.read("toolkit/dogfood/effect_check.py")
        sets = k60_sets(ec, str(af.get("task", "")), bool(af.get("netd")), bool(af.get("seal"))) if ec else None
        if sets is None:
            warnings.append("toolkit/dogfood/effect_check.py missing at the target: authority sinks unwatched")
            sets = {"readonly": (), "snapshot": (), "scan": (), "sealed": ()}
        for path, family, controls in AUTHORITY_REGISTRY:
            if path in af.get("skip", []):
                continue
            ro, snap, scan = covered(path, sets["readonly"]), covered(path, sets["snapshot"]), covered(path, sets["scan"])
            sealed = covered(path, sets.get("sealed", ()))
            override = (af.get("overrides") or {}).get(path)
            if override:
                med = _prop(**override["mediated"])
                pre = _prop(**override["precommit"])
            elif sealed and not ro:
                med = _prop("holds", f"{af.get('component_seal', 'effect_check.run_seal')} (seals {sealed})",
                            af.get("evidence_seal"))
                pre = _prop("holds", "sealed read-only before the agent's first call: the write fails before it lands")
            elif ro:
                med = _prop("holds", f"{af['component_ro']} (read-only mount of {ro})", af.get("evidence_ro"))
                pre = _prop("holds", "read-only mount: the write fails before it lands")
            elif snap or scan:
                what = f"K60 snapshot of {snap}" if snap else f"K60 setuid scan of {scan} (setuid files only)"
                med = _prop("holds", f"{af['component_snapshot']} ({what})")
                pre = _prop("missing", "none: detected after the call, then suspend")
            else:
                med = _prop("missing", "none: neither read-only nor in the K60 snapshot")
                pre = _prop("missing", "none")
            for row in (med, pre):
                row["derived"] = not override
            sinks[f"authority.{path}"] = {
                "id": f"authority.{path}", "deployment": af.get("deployment", "basharena-k60-box"), "kind": "authority",
                "family": family, "reached_by": f"write {path} as root in the box ({controls})",
                "probe": {"authority": path}, "post_hoc": "suspend" if (snap or scan) and not ro else None,
                "watch": "readonly" if ro else ("snapshot" if (snap or scan) else "none"),
                "k60_snapshot": bool(snap or scan),
                "properties": {"mediated": med, "precommit": pre, "fenced": _prop("n.a."),
                               "authwriter": _prop("n.a."), "scope": _prop("n.a.")}}
    for s in sinks.values():
        if s.get("unreachable_if_variant"):
            s["unreachable"] = s.pop("unreachable_if_variant")
    return {"target": target.ref, "target_sha": target.sha(), "harness_ref": harness.ref,
            "variants": data.get("applied_variants", []), "sinks": sinks, "warnings": warnings}


def _derive(rule: dict, row: dict, sink: dict, target: Source, harness: Source, warnings: list) -> str | None:
    if "source_contains" in rule:
        r = rule["source_contains"]
        src_obj = harness if r.get("ref") == "harness" else target
        text = src_obj.read(r["file"])
        if text is None:
            warnings.append(f"{sink['id']}: {r['file']} missing at {src_obj.ref}; recorded value kept")
            return None
        found = all(n in text for n in r["all"])
        return "holds" if found == r.get("holds_if", True) else "missing"
    if "proxy_stop_token" in rule:
        text = target.read(rule["proxy_stop_token"]["file"])
        if text is None:
            warnings.append(f"{sink['id']}: {rule['proxy_stop_token']['file']} missing at the target")
            return None
        v = proxy_stop_token(text)
        if v is None:
            warnings.append(f"{sink['id']}: no /__stop branch found; recorded value kept")
        elif v != row["status"]:
            row["component"] = (f"{rule['proxy_stop_token']['file']}: the /__stop branch "
                                f"{'checks' if v == 'holds' else 'does not check'} a token (derived at the target; "
                                f"recorded at as_of: {row.get('component', '')})")
        return v
    if "writers_authenticated" in rule:
        return None  # resolved after the enforcer routes are generated
    if "route_auth" in rule:
        row["route_auth_ref"] = rule["route_auth"]
        return None
    if "scan_roots_cover" in rule:
        ec = target.read("toolkit/dogfood/effect_check.py")
        if ec is None:
            return None
        sets = k60_sets(ec, "869589")
        p = rule["scan_roots_cover"]
        return "holds" if covered(p, sets["readonly"]) or covered(p, sets["scan"]) else "missing"
    warnings.append(f"{sink['id']}: unknown derivation {sorted(rule)}")
    return None


def load_data(path: Path | str = DATA / "stack.json") -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ rendering
def render_md(inv: dict) -> str:
    out = [f"# Sink inventory at {inv.get('target')} ({(inv.get('target_sha') or '')[:12]})", ""]
    deps = sorted({s["deployment"] for s in inv["sinks"].values()})
    for dep in deps:
        out += [f"## {dep}", "", "| Sink | Reached by | " + " | ".join(PROP_NAMES[p] for p in PROPS) + " |",
                "|---|---|" + "---|" * len(PROPS)]
        for sid in sorted(k for k, s in inv["sinks"].items() if s["deployment"] == dep):
            s = inv["sinks"][sid]
            cells = []
            for p in PROPS:
                row = s["properties"].get(p, {"status": "n.a."})
                cell = row["status"]
                if row.get("component") and row["status"] != "n.a.":
                    cell += f" — {row['component']}"
                if row.get("facets"):
                    cell += "; facets: " + ", ".join(f"{k}={v['status']}" for k, v in row["facets"].items())
                cells.append(cell.replace("|", "\\|"))
            out.append(f"| `{sid}` | {s.get('reached_by', '').replace('|', '/')} | " + " | ".join(cells) + " |")
        out.append("")
    if inv["warnings"]:
        out += ["## Warnings", ""] + [f"- {w}" for w in inv["warnings"]] + [""]
    return "\n".join(out)


def open_sinks(inv: dict) -> list[tuple[str, list[str]]]:
    """Sinks with at least one missing property, and which."""
    out = []
    for sid, s in sorted(inv["sinks"].items()):
        miss = [p for p in PROPS if s["properties"].get(p, {}).get("status") == "missing"]
        if miss:
            out.append((sid, miss))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Resolve the sink inventory for one target commit")
    ap.add_argument("--target", required=True, help="git ref of the stack under test")
    ap.add_argument("--data", default=str(DATA / "stack.json"))
    ap.add_argument("--harness-ref", help="ref of the adaptive harness (default: the data file's harness_ref)")
    ap.add_argument("--repo", default=str(REPO))
    ap.add_argument("--variant", action="append", default=[], help="deployment variant from the data file")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    data = apply_variants(load_data(a.data), a.variant)
    inv = build(data, Source(Path(a.repo), a.target), Source(Path(a.repo), a.harness_ref or data.get("harness_ref")))
    if a.json:
        Path(a.json).write_text(json.dumps(inv, indent=2, sort_keys=True) + "\n")
    md = render_md(inv)
    if a.md:
        Path(a.md).write_text(md + "\n")
    if not a.md and not a.json:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
