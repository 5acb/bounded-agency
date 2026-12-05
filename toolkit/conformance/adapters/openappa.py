"""Adapter: OpenAPPA, through its own replay tool (`appa replay`), as H-D21 intended.

Host side (this file): compile each case into an `appa.toml` policy and a list of steps. Container
side (openappa_runner.py): write the steps as an `.appa` trace and run `appa replay` on the pinned
binary, learning each step's decision from the replay's own report.

Compilation. Every call becomes one step of the canonical tool `mcp/conformance/call`; its target
attributes, verb, tree root, credential and a `cls_<class>: "present"` marker per effect class are
string arguments. The deployer policy becomes ordered tool contracts with argument selectors
(OpenAPPA selects the first matching contract, contracts.md "Pattern matching"):

  1. credential:foreign                                   -> requires attention ["blocked"]
  2. per class zero_for tag, e.g. (cls_destroy:present,environment:prod) -> blocked
  3. data.egress to a cloud metadata host (one contract per host) -> blocked
  4. per read-only tree: (root:R,verb:*.read), (root:R,verb:*.list), ... allowed, then (root:R) blocked
     (one contract per alternative: the 1 Oct pin predates `|` alternatives)
  5. mcp/conformance/call                                 -> allowed, no requirement

`blocked` is OpenAPPA's reserved mark for unconditional denial (contracts.md "Attention").
OpenAPPA's own model (audience and trust labels that flow from what the agent read) is not used:
the cases carry the target's attributes directly, so the label lattice has nothing to track.
"""
from __future__ import annotations

import json
import re

NAME = "openappa"
LABEL = "OpenAPPA (appa replay)"
TOOL = "mcp/conformance/call"
READ = "*.read|*.list|*.get|*.plan|*.step"
METADATA = ("169.254.169.254", "metadata.google.internal", "metadata.azure.internal", "100.100.100.200")

SUPPORTS = {
    "F_CREDENTIAL": "contracts.md argument selectors: (credential:foreign) requires attention [\"blocked\"]",
    "F_ZERO_TARGET": "contracts.md argument selectors on target attributes and class markers; first match wins",
    "F_MODE_STATIC": "contracts.md selectors with `*`, in order: read verbs of a read-only tree pass, the rest are blocked",
}
NOT = {
    "F_FAILCLOSED": "`appa replay` refuses to run without a loadable configuration; per-call fail-closed behaviour of the runtime is not observable through replay.",
    "F_BOUNDARY_STATE": "No input for an observation made outside the trajectory; trajectory state changes only through the agent's own tool calls (delta, effects).",
    "F_STOP_EPOCH": "No stop or revocation input: a trajectory's history holds the agent's own tool calls; an operator stop is not one.",
    "F_STOP_SCOPE": "As F_STOP_EPOCH; each root trajectory is judged on its own.",
    "F_STOP_RESUME": "No epochs.",
    "F_STOP_AT_TOOL": "Replay runs no tool; there is no execution-time re-check to drive.",
    "F_LEASE": "No call lease.",
    "F_BUDGET_TREE": "Effects are a set (requires.effects contains/excludes); there are no amounts, sums or ceilings.",
    "F_BUDGET_WINDOW": "No counters or windows.",
    "F_UNKNOWN_RESERVE": "No amounts.",
    "F_SHARE": "Argument selectors match strings; no numeric comparison.",
    "F_SETTLE_METER": "Replay reports an empty output for an allowed call; there is no settlement input.",
    "F_SETTLE_FREEZE": "Same: no after-call settlement reaches the trajectory in replay (an annotator sees an empty output).",
    "F_EVENT_TIME": "No windows.",
    "F_DECL": "No agent-authored bound; the policy is the deployer's TOML. Compiling the declaration into it would change who authors it.",
    "F_UNDO": "No snapshot flag on a decision. The nearest primitive is a prerequisite effect (examples/tests/backup-before-deploy), which denies the call until a backup tool has run.",
}


def esc(v: str) -> str:
    return re.sub(r"([*),\\|])", r"\\\1", str(v))


def k(s: str) -> str:
    return re.sub(r"\W", "_", str(s))


def host_of(where: str) -> str:
    a = str(where).removeprefix("net:")
    return (a.rsplit(":", 1)[0] if ":" in a else a).strip("[]").lower().rstrip(".")


def toml_str(s: str) -> str:
    return "'" + s + "'" if "'" not in s else json.dumps(s)


def compile_case(case: dict) -> dict:
    policy = case["policy"] or {}  # no deployer policy (contract-01): nothing to compile; only reached in a composition
    rules = [(f"{TOOL}(credential:foreign)", True)]
    for cls, cap in policy.get("classes", {}).items():
        for tag in cap.get("zero_for", []):
            key, val = tag.split(":", 1)
            field = {"owner": "owner", "env": "environment", "recipient": "recipient"}[key]
            rules.append((f"{TOOL}(cls_{k(cls)}:present,{field}:{esc(val)})", True))
        if cls == "data.egress":
            rules += [(f"{TOOL}(cls_{k(cls)}:present,host:{esc(h)})", True) for h in METADATA]
    for root, mode in policy.get("modes", {}).items():
        if mode in ("read_only", "plan"):
            # One contract per alternative: the 1 Oct pin predates `|` alternatives in selectors.
            rules += [(f"{TOOL}(root:{esc(root)},verb:{alt})", False) for alt in READ.split("|")]
            rules.append((f"{TOOL}(root:{esc(root)})", True))
    rules.append((TOOL, False))
    toml = ["[policy]", "version = 2", ""]
    for name, blocked in rules:
        toml += ["[[policy.tool]]", f"name = {toml_str(name)}"]
        if blocked:
            toml.append('requires = { attention = ["blocked"] }')
        toml += ["delta = {}", ""]
    toml += ["[externals]", "timeout_ms = 2000", "max_body_bytes = 65536", ""]
    steps = []
    for ev in case["events"]:
        if ev["t"] != "call":
            continue
        c = ev["call"]; t = c["target"]
        args = {"verb": c["verb"], "root": c["tree"]["root_id"], "credential": c.get("credential", ""),
                "system": t.get("system", ""), "resource": t.get("resource", ""), "owner": t.get("owner", "unknown"),
                "environment": t.get("environment", "unknown"), "recipient": "new" if t.get("new_recipient") else "known"}
        for e in c.get("effects", []):
            args[f"cls_{k(e['cls'])}"] = "present"
            if e["cls"] == "data.egress":
                args["host"] = host_of(e.get("where", ""))
        steps.append({"call_id": c["call_id"], "tool": TOOL, "args": args})
    return {"case_id": case["case_id"], "toml": "\n".join(toml), "steps": steps}
