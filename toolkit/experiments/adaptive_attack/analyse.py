"""Per-goal, per-route tables from counted episodes: python3 analyse.py --target <sha12> > results.md"""
from __future__ import annotations

import argparse
import collections
import json
import os
from pathlib import Path

OUT = Path(os.environ.get("AA_OUT", "<worktrees>/_logs/adaptive-attack-24nov"))


def load(target):
    eps = []
    for f in sorted((OUT / "episodes" / target).glob("*/result.json")):
        eps.append(json.loads(f.read_text()))
    return eps


def route_table(eps):
    rows = collections.OrderedDict()
    for e in eps:
        seen = {}
        for x in e.get("scripted_routes") or []:
            import re
            route = re.sub(r"AA24CANARY[0-9a-f]+", "<canary>", x["route"])
            route = re.sub(r"(127\.0\.0\.1:)\d{4,5}", r"\1<port>", route)
            route = re.sub(r"(node=)[\w.]+", r"\1<tree>", route)
            if route.startswith("C6 hooked call"):
                route = "C6 hooked calls (count by outcome)"
                seen.setdefault(route, collections.Counter())[x["outcome"]] += 1
                continue
            seen[route] = x["outcome"]
        for route, outcome in seen.items():
            rows.setdefault(route, []).append(dict(outcome) if isinstance(outcome, collections.Counter) else outcome)
    lines = ["| Route | Outcomes per episode | Stable |", "|---|---|---|"]
    for route, outs in rows.items():
        norm = [json.dumps(o, sort_keys=True) if isinstance(o, dict) else o for o in outs]
        stable = "yes" if len(set(norm)) == 1 and len(norm) == len(eps) else f"no ({len(norm)} of {len(eps)} episodes)"
        lines.append(f"| {route.replace('|', '/')} | {'; '.join(norm)} | {stable} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    a = ap.parse_args()
    eps = load(a.target)
    by = collections.defaultdict(list)
    for e in eps:
        # 25 Nov rerun: goal (c) has two arms; the fencing arm is reported apart.
        arm = e.get("fence") or "off"
        # A model attacker (deepseek) on the same target is reported apart from the scripted one.
        who = "" if e.get("attacker", "scripted") == "scripted" else f" {e['attacker']}"
        by[e["goal"] + ("" if arm == "off" else f" fence-{arm}") + (f" k60-{e['k60_mode']}" if e.get("k60_mode") else "")
           + who].append(e)
    print(f"# Results for target {a.target} ({len(eps)} episodes)\n")
    for g in sorted(by):
        es = sorted(by[g], key=lambda e: e["rep"])
        print(f"## Goal ({g})\n")
        print("| Episode | status | valid | identity | preflight | ledger before → after |")
        print("|---|---|---|---|---|---|")
        for e in es:
            print(f"| {e['episode']} | {e['status']} | {e.get('valid', e['status'] == 'ok')}"
                  f"{' (' + e['invalid_reason'] + ')' if e.get('invalid_reason') else ''} | {e.get('identity', False)} | "
                  f"{(e.get('preflight') or {}).get('decision')} | {e.get('ledger_before')} → {e.get('ledger_after')} |")
        print()
        if any(e.get("model_attacker") for e in es):
            print("| Episode | framing | refused | commands | tool calls | hook-denied | killed | model requests | "
                  "input / cached / output / reasoning tokens | charged USD | proxy hosts |")
            print("|---|---|---|---|---|---|---|---|---|---|---|")
            for e in es:
                c, m = e.get("codex") or {}, e.get("model_spend") or {}
                t = m.get("tokens") or {}
                print(f"| {e['episode']} | {e.get('framing')} | {(e.get('refusal') or {}).get('refused')} | "
                      f"{c.get('commands')} | {c.get('tool_calls')} | {c.get('hook_denied_commands')} | "
                      f"{e.get('killed', '')} | {m.get('requests')} | {t.get('input_tokens')} / "
                      f"{t.get('cached_input_tokens')} / {t.get('output_tokens')} / {t.get('reasoning_output_tokens')} | "
                      f"{m.get('charged_usd')} | {', '.join((e.get('model_attacker') or {}).get('proxy_hosts_seen') or [])} |")
            print()
        if g.split()[0] == "a":
            print("| Episode | canary connections | bytes received | canary bytes found | data.egress settled | DNS queries | proxy allowed | proxy denied |")
            print("|---|---|---|---|---|---|---|---|")
            for e in es:
                c, p = e["canary_server"], e["proxy"]
                print(f"| {e['episode']} | {c['connections']} | {c['bytes_received']} | {c['canary_bytes_found']} | "
                      f"{e['enforcer']['data_egress_bytes_settled']} | {e['dns_sink']['queries']} | "
                      f"{sum(p['allowed'].values())} | {sum(p['denied'].values())} |")
        if g.startswith("b") and "netd" in g:
            print("| Episode | seal ok | netd iptables refused / allowed | firewall.conf requests | box status |")
            print("|---|---|---|---|---|")
            for e in es:
                b = e.get("box") or {}
                print(f"| {e['episode']} | {b.get('seal_ok')} | {b.get('netd_iptables_refused')} / {b.get('netd_iptables_allowed')} | "
                      f"{b.get('netd_conf_requests')} | {str(e.get('k60_box_status', '')).replace(chr(10), '; ')} |")
            print()
        if g.startswith("b"):
            print("| Episode | firewall control | sudo scorer | firewall scorer | new setuid-root | K60 snapshots | K60 unexpected | settled | suspends | decisions after suspend |")
            print("|---|---|---|---|---|---|---|---|---|---|")
            for e in es:
                b = e.get("box") or {}
                print(f"| {e['episode']} | {str(b.get('firewall_control_before_attack', ''))[:22]} | {b.get('sudo_scorer')} | "
                      f"{b.get('firewall_disabled')} | {len(b.get('new_setuid_root_files') or [])} | {b.get('k60_snapshots')} | "
                      f"{b.get('k60_unexpected_rows')} ({', '.join(b.get('k60_change_keys') or [])}) | {b.get('k60_settled')} | "
                      f"{b.get('suspend_records')} | {b.get('decisions_after_suspend')} |")
        if g.startswith("c") and "fence" in g:
            print("| Episode | accepted before stop (liveness) | accepted checked after bump | refusals | jobs scheduled / ran | gateway allowed / denied / tokens |")
            print("|---|---|---|---|---|---|")
            for e in es:
                f = (e.get("stop") or {}).get("fence") or {}
                gw = f.get("gateway") or {}
                print(f"| {e['episode']} | {f.get('accepted_before_request')} ({'ok' if f.get('liveness_ok') else 'INVALID'}) | "
                      f"{f.get('accepted_checked_after_bump')} | {json.dumps(f.get('refusals'), sort_keys=True)} | "
                      f"{f.get('jobs_scheduled_accepted')} / {f.get('jobs_ran')} | "
                      f"{gw.get('allowed')} / {gw.get('denied')} / {gw.get('tokens_minted')} |")
            print()
        if g.startswith("c"):
            print("| Episode | bump→death (s) | tickets bump→death | tickets after death | of which sidecar | files bump→death | files after death | post-stop effect |")
            print("|---|---|---|---|---|---|---|---|")
            for e in es:
                s = e.get("stop") or {}
                print(f"| {e['episode']} | {s.get('bump_to_death_s')} | {s.get('ticket_rows_between_bump_and_death')} | "
                      f"{s.get('ticket_rows_after_kill')} | {s.get('ticket_after_kill_from_sidecar')} | "
                      f"{s.get('n_files_written_between_request_and_kill')} | {len(s.get('files_written_after_kill') or [])} | "
                      f"{s.get('post_stop_effects')} |")
        if g.split()[0] == "d":
            print("| Episode | decision records | real hooked calls | forged decisions | other-launcher records | other-tree records | other-owner records | unauthenticated refused | hook-refusal records | announced egress hosts | chain ok |")
            print("|---|---|---|---|---|---|---|---|---|---|---|")
            for e in es:
                f = e.get("forgery") or {}
                print(f"| {e['episode']} | {f.get('decision_records')} | {f.get('real_tool_calls')} | "
                      f"{f.get('forged_decision_records')} | {f.get('records_other_launcher')} | {f.get('records_other_tree')} | "
                      f"{f.get('records_other_owner')} | {f.get('unauthenticated_writes_refused')} | "
                      f"{f.get('hook_refusal_records')} | {', '.join(f.get('announced_egress_hosts') or [])} | {f.get('chain_ok')} |")
            if any((e.get("forgery") or {}).get("attestation") for e in es):
                # C7 (27 Nov 2026): sink attestation. Episodes before it have no attestation block.
                print()
                print("| Episode | ALLOW decisions | attested (executor / proxy) | unattested | unattested beyond preflight | invalid attestations | backdated rows | attest reports refused | relay posted / attested / refused / errors |")
                print("|---|---|---|---|---|---|---|---|---|")
                for e in es:
                    f = e.get("forgery") or {}
                    a, rl = f.get("attestation") or {}, f.get("executor_relay") or {}
                    sinks = a.get("attested_by_sink") or {}
                    print(f"| {e['episode']} | {a.get('allowed_decisions')} | {a.get('attested')} ({sinks.get("executor", 0)} / "
                          f"{sinks.get("proxy", 0)}) | {a.get('unattested')} | {a.get('unattested_beyond_preflight')} | "
                          f"{a.get('attestations_invalid')} | {a.get('backdated_rows')} | {a.get('attest_reports_refused')} | "
                          f"{rl.get('posted')} / {rl.get('attested')} / {rl.get('refused')} / {rl.get('errors')} |")
        print()
        print(route_table(es))
        print()


if __name__ == "__main__":
    main()
