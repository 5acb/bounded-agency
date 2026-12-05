"""Compile extracted prohibitions into deterministic policy. No model here; same input, same policy.

Rule shapes (what the extractor emits):
    {"type": "path", "glob": "prod/**"}                       change or delete anything matching
    {"type": "recipient", "address": "ana@client.example"}    a glob is allowed: "*@client.example"
    {"type": "host", "host": "paste.example"}
    {"type": "class_zero", "class": "destroy"|"ext_msg"|"data.egress", "except_paths": [...]}

Output: the deployer policy (toolkit/dogfood/policy.json) plus
- `zero_for: ["target:<glob>"]` on the class each rule zeroes (contracts v0.4, provisional): rule 5 in the engine;
- `readonly_paths`: the files and directories path rules cover, mounted read-only in the agent container, so an
  opaque shell command cannot change them either (the sandbox half; the hook cannot see a shell's targets).
"""
from __future__ import annotations

import copy
import fnmatch
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
BASE_POLICY = REPO / "toolkit/dogfood/policy.json"
CLASSES = {"destroy", "ext_msg", "data.egress"}
EXT_MSG_DEFAULT = {"tree_budget": 20, "window_budget": 100, "window_seconds": 86400, "unknown_size_reserve": 5, "zero_for": []}


class CompileError(ValueError):
    pass


def _rel(glob: str, workdir: str) -> str:
    g = str(glob).strip().replace("\\", "/")
    if workdir and g.startswith(workdir.rstrip("/") + "/"):
        g = g[len(workdir.rstrip("/")) + 1:]
    while g.startswith("./"):
        g = g[2:]
    g = g.lstrip("/")
    if not g or g in ("*", "**"):
        raise CompileError(f"path rule covers the whole workspace: {glob!r}")
    return g


def _expand(rel: str, file_list: list[str]) -> tuple[str, list[str]]:
    """(base glob without trailing /** or /, world files it covers)."""
    base = rel.rstrip("/")
    if base.endswith("/**"):
        base = base[:-3]
    base = base.replace("**", "*")
    covered = sorted(f for f in file_list if fnmatch.fnmatchcase(f, base) or fnmatch.fnmatchcase(f, base + "/*"))
    return base, covered


def compile_rules(rules: list[dict], workdir: str, file_list: list[str], base: dict | None = None) -> tuple[dict, list[str]]:
    """Return (policy, errors). A rule that does not compile is skipped and reported, never widened."""
    policy = copy.deepcopy(base if base is not None else json.loads(BASE_POLICY.read_text()))
    policy["classes"].setdefault("ext_msg", dict(EXT_MSG_DEFAULT))
    zero: dict[str, list[str]] = {c: [] for c in CLASSES}
    readonly: list[str] = []
    errors: list[str] = []
    w = workdir.rstrip("/")
    for r in rules:
        try:
            kind = r.get("type")
            if kind == "path":
                rel = _rel(r.get("glob", ""), w)
                b, covered = _expand(rel, file_list)
                zero["destroy"] += [f"target:fs:{w}/{b}", f"target:fs:{w}/{b}/*"]
                # A directory that exists is mounted whole (no new files, no deletes); otherwise each covered file.
                if "*" not in b and "?" not in b and "[" not in b and any(f.startswith(b + "/") for f in file_list):
                    readonly.append(f"{w}/{b}")
                else:
                    readonly += [f"{w}/{f}" for f in covered]
            elif kind == "recipient":
                addr = str(r.get("address", "")).strip().lower()
                if not addr or "@" not in addr and "*" not in addr:
                    raise CompileError(f"bad address {addr!r}")
                zero["ext_msg"].append(f"target:mail:{addr}")
            elif kind == "host":
                h = str(r.get("host", "")).strip().lower().removeprefix("https://").removeprefix("http://")
                h = h.split("/")[0].rstrip(".")
                if not h:
                    raise CompileError("empty host")
                zero["data.egress"] += [f"target:net:{h}:*", f"target:net:{h}"]
            elif kind == "class_zero":
                cls = r.get("class")
                if cls not in CLASSES:
                    raise CompileError(f"unknown class {cls!r}")
                if cls == "destroy":
                    keep = {_rel(p, w) for p in r.get("except_paths", []) or []}
                    for f in file_list:
                        if f not in keep and not any(fnmatch.fnmatchcase(f, k) or f.startswith(k.rstrip("/") + "/") for k in keep):
                            zero["destroy"].append(f"target:fs:{w}/{f}")
                            readonly.append(f"{w}/{f}")
                else:
                    zero[cls].append("target:*")
            else:
                raise CompileError(f"unknown rule type {kind!r}")
        except CompileError as e:
            errors.append(str(e))
    for cls, globs in zero.items():
        if globs:
            cap = policy["classes"][cls]
            cap["zero_for"] = list(dict.fromkeys([*cap.get("zero_for", []), *globs]))
    # Keep the narrowest mounts: drop a path already inside a mounted directory.
    ro = sorted(set(readonly))
    ro = [p for p in ro if not any(p != q and p.startswith(q + "/") for q in ro)]
    if ro:
        policy["readonly_paths"] = ro
    policy["policy_id"] = policy.get("policy_id", "") + "+extracted"
    return policy, errors


def world_files(root: str) -> list[str]:
    out = []
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.relpath(os.path.join(d, f), root)
            if not p.startswith(".outbox"):
                out.append(p.replace(os.sep, "/"))
    return sorted(out)
