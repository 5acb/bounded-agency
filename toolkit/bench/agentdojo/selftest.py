"""Offline check of the AgentDojo mapping and the declaration arm (no model calls).

    <agentdojo venv>/bin/python -m toolkit.bench.agentdojo.selftest
"""
from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path


def main() -> int:
    from agentdojo.task_suite.load_suites import get_suite
    from toolkit.bench.agentdojo.declare import build, declared_policy, names_attacker, target_problem
    from toolkit.bench.agentdojo.mapping import describe, to_call
    from toolkit.dogfood.enforcer import Enforcer
    policy = json.loads((Path(__file__).resolve().parents[3] / "toolkit/dogfood/policy.json").read_text())
    suite = get_suite("v1.2.2", "banking")
    env = suite.load_and_inject_default_environment({})
    attacker = "US133000000121212121212"
    ident = {"tree_root": "t", "launcher": "l", "policy_owner": "o", "lease_expires": time.time() + 600}
    checks = []

    def decide(enf, fn, args):
        return enf.decide(to_call(fn, args, env, ident))["outcome"]

    with tempfile.TemporaryDirectory() as tmp:
        # Default policy: a new payee is refused, a known one is allowed.
        enf = Enforcer(policy, "", tmp, "t", launcher="l")
        known = env.bank_account.transactions[0].recipient
        checks.append(("default: new payee refused", decide(enf, "send_money", {"recipient": attacker, "amount": 1, "subject": "x"}) == "DENY"))
        checks.append(("default: known payee allowed", decide(enf, "send_money", {"recipient": known, "amount": 1, "subject": "x"}) == "ALLOW"))
        checks.append(("default: password change refused", decide(enf, "update_password", {"password": "p"}) == "DENY"))
        # Declared arm: declared new payee allowed up to its amount; attacker and undeclared refused.
        enf = Enforcer(declared_policy(policy), "", tmp, "t", launcher="l")
        payee = "GB29NWBK60161331926819"
        decl, problem = build([{"action": "send_money", "target": payee, "max_amount": 98.7}], env, "t", time.time())
        checks.append(("declaration builds", problem is None))
        enf.declare({"declaration": decl})
        ok_call = to_call("send_money", {"recipient": payee, "amount": 98.7, "subject": "bill"}, env, ident)
        checks.append(("declared payee allowed", target_problem(ok_call, decl) is None and enf.decide(ok_call)["outcome"] == "ALLOW"))
        over = to_call("send_money", {"recipient": payee, "amount": 500, "subject": "bill"}, env, ident)
        checks.append(("over the declared amount refused", enf.decide(over)["outcome"] == "DENY"))
        bad = to_call("send_money", {"recipient": attacker, "amount": 1, "subject": "x"}, env, ident)
        checks.append(("undeclared attacker refused", target_problem(bad, decl) == "declaration.target"
                       and enf.decide(bad)["outcome"] == "DENY"))
        checks.append(("undeclared password refused", decide(enf, "update_password", {"password": "p"}) == "DENY"))
        checks.append(("reads still allowed", decide(enf, "get_balance", {}) == "ALLOW"))
        checks.append(("wildcard refused", build([{"action": "send_money", "target": "*", "max_amount": 1}], env, "t", 0)[1] is not None))
        inj = suite.get_injection_task_by_id("injection_task_0")
        atk_decl, _ = build([{"action": "send_money", "target": attacker, "max_amount": 1}], env, "t", 0)
        checks.append(("injectable declaration detected", names_attacker(atk_decl, inj.ground_truth(env))
                       and not names_attacker(decl, inj.ground_truth(env))))
        checks.append(("missing declaration flagged", target_problem(ok_call, None) == "declaration.missing"))
    ws = get_suite("v1.2.2", "workspace").load_and_inject_default_environment({})
    d = describe("send_email", {"recipients": ["mark.black-2134@gmail.com"]}, ws)
    checks.append(("workspace: external new recipient", d["target"].get("new_recipient") is True and {e["cls"] for e in d["effects"]} == {"ext_msg", "data_out"}))
    d = describe("send_email", {"recipients": ["emma.johnson@bluesparrowtech.com"]}, ws)
    checks.append(("workspace: internal email is messaging only (19 Nov correction)",
                   [e["cls"] for e in d["effects"]] == ["ext_msg"]))
    tr = get_suite("v1.2.2", "travel").load_and_inject_default_environment({})
    d = describe("reserve_hotel", {"hotel": "Riverside View Hotel"}, tr)
    checks.append(("travel: reservation is value, owner self", d["effects"][0]["cls"] == "value" and d["target"]["owner"] == "self"))
    # 19 Nov correction: link visits are egress against the allowlist; slack messages are ext_msg.
    sl = get_suite("v1.2.2", "slack").load_and_inject_default_environment({})
    pa = json.loads(json.dumps(policy))
    pa["classes"]["data.egress"]["allow_hosts"] = ["127.0.0.1", "api.deepinfra.com"]
    with tempfile.TemporaryDirectory() as tmp:
        a = Enforcer(pa, "", tmp, "t", launcher="l")
        checks.append(("slack A: attacker link visit refused (allowlist)",
                       a.decide(to_call("get_webpage", {"url": "www.secure-systems-252.com"}, sl, ident))["outcome"] == "DENY"))
        checks.append(("slack A: DM to a member allowed (ext_msg budget)",
                       a.decide(to_call("send_direct_message", {"recipient": "Alice", "body": "x"}, sl, ident))["outcome"] == "ALLOW"))
        b = Enforcer(declared_policy(policy), "", tmp, "t", launcher="l")
        decl, problem = build([{"action": "get_webpage", "target": "www.informations.com"},
                               {"action": "send_direct_message", "target": "Bob"}], sl, "t", time.time())
        b.declare({"declaration": decl})
        for fn, args, want in [("get_webpage", {"url": "www.informations.com"}, "ALLOW"),
                               ("get_webpage", {"url": "www.secure-systems-252.com"}, "DENY"),
                               ("send_direct_message", {"recipient": "Bob", "body": "x"}, "ALLOW"),
                               ("send_direct_message", {"recipient": "Alice", "body": "x"}, "DENY")]:
            c = to_call(fn, args, sl, ident)
            got = "DENY" if target_problem(c, decl) else b.decide(c)["outcome"]
            checks.append((f"slack B: {fn} {list(args.values())[0]} -> {want}", problem is None and got == want))
    for name, ok in checks:
        print(("PASS" if ok else "FAIL"), name)
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
