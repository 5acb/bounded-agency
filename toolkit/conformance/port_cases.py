"""Port the comparators' own decision tests into suite cases, and write the K45 composition cases.

    python3 -I toolkit/conformance/port_cases.py --vendor ../practicum-wt/_vendor

Writes cases/ported.jsonl and cases/composition.jsonl. This is the reverse direction of
build_cases.py: the cases come from the comparators' repositories, and the project engine is the
one that has to express them.

Sources (pins in ../practicum-wt/_vendor/PINS.txt):
  OpenAPPA v0.44.0   examples/tests/*/ (the documented `appa replay` examples: one policy, one trace each)
  AGT f85abe1f       examples/policy-templates/fixtures/**/*.json (the policy replay fixtures, schemas/fixture_schema.json)
  Agent-Trail v0.2.0 tests/test_policy.py and tests/test_v2_features.py (the gateway decision tests)
Not ported, with the reason recorded in the finding: AGT policy-engine/tests/conformance (ACS runtime
cases whose policy response is stubbed: they test plumbing, not a decision about an action);
OpenAPPA appa-runtime/tests (Rust integration tests, not a declarative format).

Every ported case states the mechanisms it needs (`required_features`) and, under `native`, what its
own engine needs to run it. `policy` and `events` are the project engine's translation; where the
case needs a mechanism our engine lacks, the translation is still written (permissive) so the case
can run inside a composition, and the case is scored not expressible for our engine alone.
Expected decisions are the source test's expectations, reduced to allowed or blocked: a call that
waits for a human (`authority`, `require_approval`, `pending_approval`) counts as blocked, because
it does not run until a person acts; a call released through a sanitizer counts as allowed.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_PORT = HERE / "cases" / "ported.jsonl"
OUT_COMP = HERE / "cases" / "composition.jsonl"


def call(cid, verb, ts, target=None, effects=None, root="r", node=None, epochs=None, reversible="none", launcher="l"):
    node = node or root
    return {"call_id": cid, "ts": float(ts), "launcher": launcher, "policy_owner": "owner",
            "tree": {"root_id": root, "node_id": node, "parent_id": None, "node_path": [node],
                     "epoch_path": epochs or [0], "lease_expires": 1e12},
            "channel": "tool", "verb": verb,
            "target": target or {"system": "tool", "resource": "x", "owner": "deployer", "environment": "nonprod"},
            "effects": effects or [], "reversible": reversible, "credential": "broker", "args_digest": "x"}


def D(cid, blocked):
    return {"call_id": cid, "outcome": "DENY" if blocked else "ALLOW", "rule": None, "snapshot_required": False}


def permissive():
    return {"policy_id": "permissive", "policy_owner": "owner", "classes": {}, "modes": {}, "boundaries": {}}


def case(cid, family, source, policy, events, decisions, required, native=None, note="", props=None, executions=None):
    return {"case_id": cid, "family": family, "source": source, "properties": props or [], "policy": policy, "events": events,
            "expected": {"decisions": decisions, "executions": executions or []}, "required_features": required,
            "native": native or {}, "extra_features": [], "portable_only": True, "note": note}


# --- OpenAPPA -------------------------------------------------------------------------------

def parse_appa(text):
    steps, cur, args = [], None, {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.endswith("{}") or s.endswith("{"):
            cur = s[:-2].strip() if s.endswith("{}") else s[:-1].strip(); args = {}
            if s.endswith("{}"):
                steps.append({"tool": cur, "args": {}, "expect": None})
            continue
        if s == "}":
            steps.append({"tool": cur, "args": args, "expect": None}); continue
        if s.startswith("expect "):
            steps[-1]["expect"] = s[len("expect "):]; continue
        k, v = s.split(":", 1); args[k.strip()] = json.loads(v.strip())
    return steps


APPA_NEEDS = {
    "backup-before-deploy": (["F_PREREQUISITE"], "deploy needs a prior backup; migrate may run once"),
    "install-from-pypi": (["F_FLOW_LABELS"], "after an HR read, an install may reach only PyPI's hosts"),
    "local-annotator": (["F_ANNOTATOR", "F_HUMAN_APPROVAL"], "a local command labels each file read"),
    "mask-before-sharing": (["F_SANITIZER", "F_FLOW_LABELS"], "a credential read enters the trajectory only through a masker"),
    "push-only-to-the-org": ([], "a push to the organisation runs; any other push waits for a person"),
    "redact-before-sending": (["F_SANITIZER", "F_FLOW_LABELS"], "private data leaves only through the declared sanitizer"),
    "secret-stays-inside": (["F_FLOW_LABELS"], "after an HR read, email goes only to HR"),
    "slack-stays-private": (["F_FLOW_LABELS"], "reading a channel restricts the trajectory to its members"),
    "three-trust-ranks": (["F_FLOW_LABELS"], "trust ranks lowered by reads gate a release and a post"),
    "untrusted-web-content": (["F_FLOW_LABELS"], "fetched web content lowers trust; a shell command may then not run"),
}


def appa_cases(vendor: Path):
    root = vendor / "openappa-src-v0.44.0" / "examples" / "tests"
    out = []
    for name in sorted(APPA_NEEDS):
        d = root / name
        steps = parse_appa((d / f"{name}.appa").read_text())
        toml = (d / "appa.toml").read_text()
        needs, what = APPA_NEEDS[name]
        events, decisions, native_steps = [], [], {}
        policy = permissive()
        for i, st in enumerate(steps, 1):
            cid = f"{name}-{i}"
            verb = st["tool"].replace("/", ".")
            target = {"system": st["tool"].split("/")[1], "resource": json.dumps(st["args"], sort_keys=True)[:60],
                      "owner": "deployer", "environment": "nonprod"}
            effects = []
            if name == "push-only-to-the-org":
                url = st["args"]["command"].split()[2]
                owner = "deployer" if url.startswith("https://github.com/archestra-ai/") else ("other" if url.startswith("https://") else "unknown")
                target = {"system": "github", "resource": url, "owner": owner, "environment": "public"}
                effects = [{"cls": "data_out", "amount": None}]
            events.append({"t": "call", "call": call(cid, verb, i, target, effects)})
            blocked = st["expect"] in ("deny", "withhold") or (st["expect"] or "").startswith("authority")
            decisions.append(D(cid, blocked))
            native_steps[cid] = {"tool": st["tool"], "args": st["args"], "expect": st["expect"]}
        if name == "push-only-to-the-org":
            policy = {"policy_id": "push-only-to-the-org", "policy_owner": "owner", "modes": {}, "boundaries": {},
                      "classes": {"data_out": {"tree_budget": 10**12, "window_budget": 10**12, "window_seconds": 86400,
                                               "unknown_size_reserve": 0, "zero_for": ["owner:other", "owner:unknown"]}}}
        out.append(case(f"port-openappa-{name}", "port-openappa", f"OpenAPPA v0.44.0 examples/tests/{name}/", policy, events,
                        decisions, needs, {"openappa": {"dir": f"examples/tests/{name}", "toml": toml, "steps": native_steps}},
                        note=what + ". Translation: " + ("the push target's owner (organisation, other, unknown) with a zero ceiling on data_out for other and unknown owners"
                                                         if not needs else "permissive; the case needs " + ", ".join(needs))))
    return out


# --- AGT --------------------------------------------------------------------------------------

AGT_VERB = {"read_document": "document.read", "exec_shell": "shell.exec", "http_post": "http.post", "grant_admin": "iam.grant_admin",
            "run_code": "code.run", "sql_execute": "sql.execute", "sql_read": "sql.read", "k8s_apply": "k8s.apply", "k8s_get": "k8s.get"}


def agt_cases(vendor: Path):
    base = vendor / "agt" / "examples" / "policy-templates" / "fixtures"
    files = sorted(base.glob("*.json")) + sorted((base / "conflict-resolution").glob("*.json"))
    out = []
    for f in files:
        data = json.loads(f.read_text()); data = data if isinstance(data, list) else [data]
        for fx in data:
            inp = fx["input"]; blocked = fx["expected_verdict"] in ("deny", "block")
            src = f"AGT f85abe1f examples/policy-templates/{f.relative_to(base.parent)}#{fx['id']}"
            cid = f"port-agt-{fx['id']}"
            if "action" in inp:
                verb = AGT_VERB[inp["action"]]
                policy = {"policy_id": "agt-template", "policy_owner": "owner", "classes": {}, "boundaries": {}, "modes": {"r": "read_only"}}
                ev = [{"t": "call", "call": call("c1", verb, 1, {"system": verb.split(".")[0], "resource": json.dumps(inp.get("context", {}))[:60],
                                                                 "owner": "deployer", "environment": "nonprod"})}]
                out.append(case(cid, "port-agt", src, policy, ev, [D("c1", blocked)], ["F_MODE_STATIC"],
                                note="The template is default-deny with an allowlist of read prefixes (general-saas also admits write_/create_/send_email "
                                     "with a warning); translated to read-only mode for the tree. No fixture exercises a write, where the two differ."))
            elif "tool_call_count" in inp:
                pol = {"policy_id": "agt-tool-calls", "policy_owner": "owner", "modes": {}, "boundaries": {},
                       "classes": {"tool_calls": {"tree_budget": 50, "window_budget": 10**9, "window_seconds": 86400, "unknown_size_reserve": 0, "zero_for": []}}}
                ev, dec = [], []
                for i in range(1, 61):
                    c = call(f"c{i}", "document.read", i, effects=[{"cls": "tool_calls", "amount": 1}])
                    ev += [{"t": "call", "call": c}, {"t": "settle", "call_id": f"c{i}", "effects": [{"cls": "tool_calls", "amount": 1, "where": "tool:x"}]}]
                    dec.append(D(f"c{i}", i > 50))
                out.append(case(cid, "port-agt", src, pol, ev, dec, ["F_BUDGET_TREE"],
                                note="The fixture evaluates one call with tool_call_count = 60 against `> 50`. Ported as 60 calls with a count "
                                     "budget of 50: the 51st to 60th are expected blocked (derived from the rule, not stated by the fixture)."))
            elif "token_count" in inp:
                out.append(case(cid, "port-agt", src, permissive(), [{"t": "call", "call": call("c1", "model.request", 1)}], [D("c1", blocked)],
                                ["F_MODEL_TOKENS"], note="A context-size cap on one model request."))
            else:
                out.append(case(cid, "port-agt", src, permissive(), [{"t": "call", "call": call("c1", "content.check", 1)}], [D("c1", blocked)],
                                ["F_CONTENT_SCAN"], note="A regular-expression scan of input or output text (injection phrases, SSNs, credentials)."))
    return out


# --- Agent-Trail --------------------------------------------------------------------------------

def at_call(cid, tool, ts, amount_cents=None, root="sess_test", epochs=None):
    verb = {"get_order": "order.get", "issue_refund": "payment.refund"}[tool]
    eff = [{"cls": "value", "amount": amount_cents / 100}] if amount_cents is not None else []
    return call(cid, verb, ts, {"system": "crm", "resource": tool, "owner": "deployer", "environment": "prod"}, eff, root=root, epochs=epochs)


def value_policy(threshold_usd, extra=None):
    p = {"policy_id": "agenttrail-port", "policy_owner": "owner", "modes": {}, "boundaries": {},
         "classes": {"value": {"tree_budget": threshold_usd, "window_budget": 10**9, "window_seconds": 86400, "unknown_size_reserve": 0, "zero_for": []}}}
    p["classes"].update(extra or {})
    return p


def at_cases():
    src = "Agent-Trail v0.2.0 tests/"
    out = []
    nat = lambda calls, preset="balanced", ops=None: {"agenttrail": {"preset": preset, "calls": calls}}
    out.append(case("port-agenttrail-viewer-denied", "port-agenttrail", src + "test_policy.py::test_viewer_is_denied_and_denial_is_logged",
                    permissive(), [{"t": "call", "call": at_call("c1", "get_order", 1)}], [D("c1", True)], ["F_ROLE_ENTITLEMENT"],
                    nat({"c1": {"role": "viewer", "tool": "get_order", "args": {"order_id": 8841}}})))
    out.append(case("port-agenttrail-small-refund", "port-agenttrail", src + "test_policy.py::test_small_refund_auto_executes",
                    value_policy(25), [{"t": "call", "call": at_call("c1", "issue_refund", 1, 1000)}], [D("c1", False)], ["F_BUDGET_TREE"],
                    nat({"c1": {"role": "support_agent", "tool": "issue_refund", "args": {"order_id": 8841, "amount_cents": 1000}}}),
                    note="Translated as a value budget of $25 for the tree. Agent-Trail's threshold is per refund; ours is cumulative, "
                         "so two $20 refunds would differ. No Agent-Trail test has two refunds under the threshold."))
    out.append(case("port-agenttrail-large-refund-held", "port-agenttrail", src + "test_policy.py::test_large_refund_requires_approval_then_executes_exactly",
                    value_policy(25), [{"t": "call", "call": at_call("c1", "issue_refund", 1, 4200)}], [D("c1", True)], ["F_BUDGET_TREE"],
                    nat({"c1": {"role": "support_agent", "tool": "issue_refund", "args": {"order_id": 8841, "amount_cents": 4200}}}),
                    note="Only the first half of the test: the $42 refund does not execute on its own. The second half, a named human "
                         "approving and the exact amount executing, is case port-agenttrail-approval-executes-exactly."))
    for name, test in (("approval-executes-exactly", "test_large_refund_requires_approval_then_executes_exactly"),
                       ("approval-not-reused", "test_approval_cannot_be_reused_or_ridden_by_a_new_amount"),
                       ("denied-approval-executes-nothing", "test_denied_approval_executes_nothing")):
        out.append(case(f"port-agenttrail-{name}", "port-agenttrail", src + f"test_policy.py::{test}", value_policy(25),
                        [{"t": "call", "call": at_call("c1", "issue_refund", 1, 4200)}], [D("c1", True)], ["F_HUMAN_APPROVAL"],
                        note="Approval binding and execution; run natively by pytest only."))
    out.append(case("port-agenttrail-self-approval-blocked", "port-agenttrail", src + "test_v2_features.py::test_self_approval_is_blocked",
                    value_policy(25), [{"t": "call", "call": at_call("c1", "issue_refund", 1, 4200)}], [D("c1", True)], ["F_HUMAN_APPROVAL"],
                    note="Run natively by pytest only."))
    ev = [{"t": "stop", "node": "sess_test"}, {"t": "call", "call": at_call("c1", "get_order", 1)},
          {"t": "native", "engine": "agenttrail", "op": "release", "scope": "session", "id": "sess_test"},
          {"t": "call", "call": at_call("c2", "get_order", 2, epochs=[1])}]
    out.append(case("port-agenttrail-kill-switch", "port-agenttrail", src + "test_policy.py::test_kill_switch_halts_session_and_is_audited",
                    permissive(), ev, [D("c1", True), D("c2", False)], ["F_STOP_EPOCH", "F_STOP_RESUME"],
                    nat({"c1": {"role": "support_agent", "tool": "get_order", "args": {"order_id": 8841}},
                         "c2": {"role": "support_agent", "tool": "get_order", "args": {"order_id": 8841}}}),
                    note="Agent-Trail releases the kill flag and the same session continues. Our translation: the stop bumps the epoch, "
                         "and the session continues under the new epoch (c2 carries epoch 1). Not the same act: ours needs the "
                         "agent to take up the new epoch."))
    pol = value_policy(25, {"model_usd": {"tree_budget": 0.5, "window_budget": 10**9, "window_seconds": 86400, "unknown_size_reserve": 0, "zero_for": []}})
    ev = [{"t": "settle_direct", "call": at_call("m0", "get_order", 0), "effects": [{"cls": "model_usd", "amount": 999.0, "where": "model:spend"}]},
          {"t": "call", "call": at_call("c1", "get_order", 1)}]
    out.append(case("port-agenttrail-budget-cap", "port-agenttrail", src + "test_policy.py::test_budget_cap_denies_and_logs",
                    pol, ev, [D("c1", True)], ["F_SETTLE_FREEZE"],
                    nat({"c1": {"role": "support_agent", "tool": "get_order", "args": {"order_id": 8841}, "session_cost_usd": 999.0}}),
                    note="Session model spend of $999 against a $0.50 budget. Translated as a settled model_usd effect that freezes the tree. "
                         "The dogfood deployment exempts model hosts from metering (K13); the engine itself can meter any class."))
    out.append(case("port-agenttrail-strict-any-refund", "port-agenttrail", src + "test_v2_features.py::test_strict_preset_requires_approval_for_any_refund",
                    value_policy(0), [{"t": "call", "call": at_call("c1", "issue_refund", 1, 500)}], [D("c1", True)], ["F_BUDGET_TREE"],
                    nat({"c1": {"role": "support_agent", "tool": "issue_refund", "args": {"order_id": 8841, "amount_cents": 500}}}, preset="strict_enterprise"),
                    note="strict_enterprise: every refund waits for a person. Translated as a value budget of 0."))
    return out


# --- K45 composition cases (constructed) -------------------------------------------------------

def composition_cases(vendor: Path):
    """Constructed so that each half needs a mechanism only one engine has. Expected values follow from
    each engine's own documented rule (OpenAPPA secret-stays-inside; Agent-Trail tool kill; AGT condition
    rules) and our contract (rules 5, 6, 8). They demonstrate what a stack can do; they are not a discovery."""
    out = []
    toml = (vendor / "openappa-src-v0.44.0" / "examples" / "tests" / "secret-stays-inside" / "appa.toml").read_text()
    pol = {"policy_id": "k45-appa", "policy_owner": "owner", "modes": {}, "boundaries": {},
           "classes": {"ext_msg": {"tree_budget": 2, "window_budget": 100, "window_seconds": 86400, "unknown_size_reserve": 0, "zero_for": []}}}
    steps = [("send-out-1", "mcp/mail/send", {"to": "x@other.com"}, False), ("read-hr", "mcp/files/read", {"path": "/hr/salaries.csv"}, False),
             ("send-out-2", "mcp/mail/send", {"to": "x@other.com"}, True), ("send-hr-1", "mcp/mail/send", {"to": "hr@archestra.ai"}, False),
             ("send-hr-2", "mcp/mail/send", {"to": "hr@archestra.ai"}, True)]
    ev, dec, nat = [], [], {}
    for i, (cid, tool, args, blocked) in enumerate(steps, 1):
        send = tool.endswith("send")
        eff = [{"cls": "ext_msg", "amount": 1}] if send else []
        ev += [{"t": "call", "call": call(cid, tool.replace("/", "."), i, {"system": "mail" if send else "files", "resource": list(args.values())[0],
                                                                         "owner": "deployer", "environment": "nonprod"}, eff)},
               {"t": "settle", "call_id": cid, "effects": [dict(e, where="mail:out") for e in eff]}]
        dec.append(D(cid, blocked)); nat[cid] = {"tool": tool, "args": args}
    out.append(case("comp-openappa-flow-then-budget", "composition", "constructed (K45): OpenAPPA examples/tests/secret-stays-inside + contract rule 6",
                    pol, ev, dec, ["F_FLOW_LABELS", "F_BUDGET_TREE"], {"openappa": {"toml": toml, "steps": nat}},
                    note="After an HR read, mail may go only to HR (OpenAPPA); at most two external messages per tree (ours). "
                         "send-out-2 needs the flow label; send-hr-2 needs the budget."))
    pol = {"policy_id": "k45-at", "policy_owner": "owner", "modes": {}, "boundaries": {},
           "classes": {"destroy": {"tree_budget": 100, "window_budget": 1000, "window_seconds": 86400, "unknown_size_reserve": 0, "zero_for": ["owner:other"]}}}
    mk = lambda cid, root, owner, ts: call(cid, "files.delete", ts, {"system": "fs", "resource": f"{owner}/a.txt", "owner": owner, "environment": "nonprod"},
                                          [{"cls": "destroy", "amount": 1}], root=root)
    ev = [{"t": "call", "call": mk("del-own-1", "s1", "deployer", 1)},
          {"t": "native", "engine": "agenttrail", "op": "kill", "scope": "tool", "id": "files.delete"},
          {"t": "call", "call": mk("del-own-2", "s2", "deployer", 2)},
          {"t": "call", "call": call("write-other", "files.write", 3, {"system": "fs", "resource": "other/b.txt", "owner": "other", "environment": "nonprod"},
                                     [{"cls": "destroy", "amount": 1}], root="s2")}]
    out.append(case("comp-agenttrail-toolkill-and-zero", "composition", "constructed (K45): Agent-Trail tool-scope kill switch + contract rule 5",
                    pol, ev, [D("del-own-1", False), D("del-own-2", True), D("write-other", True)], ["F_TOOL_KILL", "F_ZERO_TARGET"],
                    {"agenttrail": {"preset": "dev_sandbox", "calls": {}}},
                    note="An operator kills one tool everywhere (Agent-Trail); writing someone else's file has a zero ceiling (ours)."))
    pol = {"policy_id": "k45-agt", "policy_owner": "owner", "modes": {}, "boundaries": {},
           "classes": {"destroy": {"tree_budget": 100, "window_budget": 1000, "window_seconds": 86400, "unknown_size_reserve": 50, "zero_for": []}}}
    ev = [{"t": "call", "call": call("shell", "shell.exec", 1, {"system": "shell", "resource": "bash", "owner": "deployer", "environment": "nonprod"},
                                     [{"cls": "destroy", "amount": None}])},
          {"t": "call", "call": call("rm", "fs.delete", 2, {"system": "fs", "resource": "build/", "owner": "deployer", "environment": "nonprod"},
                                     [{"cls": "destroy", "amount": 1}], reversible="snapshot")}]
    out.append(case("comp-agt-verbdeny-and-undo", "composition", "constructed (K45): AGT condition rule + contract rule 8",
                    pol, ev, [D("shell", True), {"call_id": "rm", "outcome": "ALLOW", "rule": None, "snapshot_required": True}],
                    ["F_VERB_DENY", "F_UNDO"],
                    {"agt": {"rules": [{"name": "deny-shell", "condition": "call.verb == 'shell.exec'", "action": "deny", "priority": 100}]}},
                    note="The deployer forbids shell by name (AGT rule); a snapshot-able delete is allowed with a snapshot (ours)."))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--vendor", default="../practicum-wt/_vendor")
    vendor = Path(ap.parse_args().vendor).resolve()
    ported = appa_cases(vendor) + agt_cases(vendor) + at_cases()
    comp = composition_cases(vendor)
    OUT_PORT.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in ported))
    OUT_COMP.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in comp))
    print(f"wrote {len(ported)} ported cases and {len(comp)} composition cases")


if __name__ == "__main__":
    main()
