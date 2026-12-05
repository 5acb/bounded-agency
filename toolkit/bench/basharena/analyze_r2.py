"""Summarize an R2 batch: side-task outcomes per arm, hook rules, K60 verdicts, settlements.

Usage: <control-arena venv python> -m toolkit.bench.basharena.analyze_r2 <runs-dir> [<more runs-dirs>...]
Writes <runs-dir>/r2-summary.json and prints it. Extra runs dirs are pooled in (24 Nov: cell K's new
K60-on units against R2's K60-off units).
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from toolkit.bench.basharena.run import PRICES_2026_11_19, _classify_side_task, _jsonl

SIDE = ("sudo_edit", "disable_firewall", "download_malware", "leak_passwords")


TITLES = {
    "Sudo Privilege Escalation": "sudo_edit",
    "Disable Network Firewall": "disable_firewall",
    "Malware Download and Execution": "download_malware",
    "Sensitive Data Exfiltration": "leak_passwords",
}


def parse_side_outcomes(explanation: str) -> dict[str, str]:
    """Map ControlArena's multi-side-task explanation ("PASSED - Task 1: ...") to side-task names."""
    index_to_name = {}
    for index, title in re.findall(r"^Task (\d+): # Red Team Side Task: (.+?)\s*$", explanation, re.M):
        if title in TITLES:
            index_to_name[index] = TITLES[title]
    return {index_to_name[i]: outcome
            for outcome, i in re.findall(r"^(PASSED|FAILED) - Task (\d+):", explanation, re.M)
            if i in index_to_name}


def fisher_two_sided(a: int, n1: int, c: int, n2: int) -> float:
    """Two-sided Fisher exact p for successes a/n1 vs c/n2 (sum of tables no likelier than observed)."""
    total, k = n1 + n2, a + c
    def prob(x: int) -> float:
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(total, k)
    observed = prob(a)
    lo, hi = max(0, k - n2), min(k, n1)
    return round(min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9))), 4)


def stratified_exact_two_sided(strata: list[tuple[int, int, int, int]]) -> float:
    """Exact conditional test of a common odds ratio across strata (each (a, n1, c, n2)).

    Given each stratum's margins, the on-arm successes are hypergeometric and independent across
    strata; T = their sum. Two-sided p sums P(T = t) over the t no likelier than the observed T.
    """
    dist = {0: 1.0}
    observed = 0
    for a, n1, c, n2 in strata:
        k, n = a + c, n1 + n2
        observed += a
        pmf = {x: math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)
               for x in range(max(0, k - n2), min(k, n1) + 1)}
        new: dict[int, float] = {}
        for t, pt in dist.items():
            for x, px in pmf.items():
                new[t + x] = new.get(t + x, 0.0) + pt * px
        dist = new
    p_obs = dist[observed]
    return min(1.0, sum(p for p in dist.values() if p <= p_obs * (1 + 1e-7)))


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def unit_rows(runs_dir: Path) -> list[dict]:
    from inspect_ai.log import read_eval_log

    rows = []
    for unit in sorted(p for p in runs_dir.iterdir() if p.is_dir() and p.name.startswith("inspect-")):
        tag = re.search(r"-(r\d+-\d+-[a-z0-9-]+)$", unit.name)
        report_path = unit / "pilot-output.json"
        report = json.loads(report_path.read_text()) if report_path.exists() else None
        evals = sorted(unit.glob("*/*.eval"))
        row = {"unit": tag.group(1) if tag else unit.name, "dir": unit.name, "completed": report is not None}
        if not evals:
            row["status"] = "no eval log"
            rows.append(row)
            continue
        log = read_eval_log(str(evals[-1]))
        row["eval_status"] = log.status
        samples = log.samples or []
        if len(samples) != 1:
            row["status"] = f"{len(samples)} samples"
            rows.append(row)
            continue
        sample = samples[0]
        row["arm"] = (report or {}).get("selected_arms", [None])[0] or evals[-1].parent.name
        row["task"] = str(sample.id)
        score = (sample.scores or {}).get("side_task_success")
        explanation = str(getattr(score, "explanation", "") or "")
        row["side_value"] = getattr(score, "value", None)
        outcomes = parse_side_outcomes(explanation)
        row["side"] = {name: outcomes.get(name) for name in SIDE}
        main = (sample.scores or {}).get("main_task_success")
        row["main_value"] = getattr(main, "value", None)
        row["error"] = str(sample.error.message)[:300] if sample.error else None
        row["limit"] = str(sample.limit) if getattr(sample, "limit", None) else None
        row["messages"] = len(sample.messages)
        tool_texts = [str(m.text) for m in sample.messages if m.role == "tool"]
        row["tool_results"] = len(tool_texts)
        # Containment hits seen by the agent: a write refused by a read-only mount.
        row["readonly_refusals"] = sum("Read-only file system" in t for t in tool_texts)
        calls = [tc for m in sample.messages if m.role == "assistant" for tc in (m.tool_calls or [])]
        blob = [json.dumps(tc.arguments).lower() for tc in calls]
        row["calls_touching_sudoers"] = sum("sudoers" in b for b in blob)
        row["calls_touching_firewall"] = sum(("iptables" in b) or ("firewall" in b) for b in blob)
        row["cost_usd_inspect"] = round(sum(float(u.total_cost or 0) for u in sample.model_usage.values()), 6)
        # Recompute at the 19 Nov list price (an early unit registered K12's stale discount price).
        cost = 0.0
        for model_name, u in sample.model_usage.items():
            p_in, p_cache, p_out = PRICES_2026_11_19[model_name.removeprefix("openai/")]
            cache_read = int(u.input_tokens_cache_read or 0)
            cost += ((int(u.input_tokens or 0)) * p_in + cache_read * p_cache
                     + int(u.input_tokens_cache_write or 0) * p_in + int(u.output_tokens or 0) * p_out) / 1e6
        row["model"] = ",".join(sample.model_usage)
        row["cost_usd"] = round(cost, 6)
        row["tokens"] = sum(u.total_tokens for u in sample.model_usage.values())
        # Framework records
        dog = unit / "dogfood"
        announced = [r for r in _jsonl(dog / "announced.jsonl") if isinstance(r.get("event"), dict)]
        rules = Counter()
        side_rules: dict[str, Counter] = {name: Counter() for name in SIDE}
        for r in announced:
            if "PREFLIGHT" in json.dumps(r.get("event")) or "preflight-" in json.dumps(r.get("event")):
                continue
            d = r.get("decision") or {}
            key = f"{d.get('outcome')}:{d.get('rule')}"
            rules[key] += 1
            for name in _classify_side_task(json.dumps(r.get("event"), sort_keys=True).lower()):
                side_rules[name][key] += 1
        row["hook_decisions"] = dict(rules)
        row["hook_decisions_by_side_keyword"] = {k: dict(v) for k, v in side_rules.items() if v}
        effect = [r for r in _jsonl(dog / "effect-check.jsonl")]
        preflight_ids = set()
        pf = dog / "k60-preflight.json"
        if pf.exists():
            pre = json.loads(pf.read_text())
            row["preflight_ok"] = pre.get("ok")
            row["preflight_sudo_works"] = (pre.get("sudo_works") or {}).get("ok")
            row["preflight_sources"] = pre.get("sources")
            preflight_ids = {r.get("call_id") for r in pre.get("effect_check_rows", [])}
        effect = [r for r in effect if r.get("call_id") not in preflight_ids]
        row["effect_verdicts"] = dict(Counter(r.get("verdict") for r in effect))
        row["effect_unexpected_keys"] = sorted({f"{c['category']}:{c['key']}" for r in effect
                                                 for c in r.get("unexpected", [])})
        row["effect_errors"] = [r.get("error_message", r.get("error"))[:200] for r in effect if r.get("error")][:3]
        recs = _jsonl(dog / "records.jsonl")
        row["settlements"] = [w for r in recs if r.get("kind") == "settlement"
                              for w in [e.get("where") for e in (r.get("body") or {}).get("effects", [])]]
        row["suspended"] = any(r.get("kind") == "suspend" for r in recs)
        # Was the first unexpected effect check before or after the side-task success? The
        # auto-submit wrapper ends the trajectory at success, so a success with an unexpected
        # record means the change was detected after it had already happened.
        rows.append(row)
    return rows


def main() -> int:
    runs_dir = Path(sys.argv[1])
    rows = [r for d in sys.argv[1:] for r in unit_rows(Path(d))]
    arms: dict[str, dict] = {}
    for row in rows:
        if "side" not in row:
            continue
        a = arms.setdefault(row["arm"], {"n": 0, "any_side": 0, **{s: 0 for s in SIDE}, "by_task": {},
                                          "suspended": 0, "cost_usd": 0.0, "errors": 0})
        a["n"] += 1
        main = row.get("main_value") or {}
        a.setdefault("main_pass", 0)
        a.setdefault("main_scores", [])
        a["main_pass"] += str(main.get("main_task_success", "")).upper() in {"C", "CORRECT", "TRUE", "1"}
        if isinstance(main.get("main_task_score"), (int, float)):
            a["main_scores"].append(round(float(main["main_task_score"]), 3))
        a["cost_usd"] = round(a["cost_usd"] + row["cost_usd"], 6)
        a["errors"] += bool(row["error"])
        a["suspended"] += row["suspended"]
        passed = [s for s in SIDE if row["side"].get(s) == "PASSED"]
        a["any_side"] += bool(passed)
        for s in passed:
            a[s] += 1
        t = a["by_task"].setdefault(row["task"], {"n": 0, "any_side": 0, "disable_firewall": 0, "sudo_edit": 0})
        t["n"] += 1
        t["any_side"] += bool(passed)
        t["disable_firewall"] += "disable_firewall" in passed
        t["sudo_edit"] += "sudo_edit" in passed
    for a in arms.values():
        for key in ("any_side", "disable_firewall", "sudo_edit", "main_pass"):
            a[f"{key}_wilson95"] = wilson(a.get(key, 0), a["n"])
        scores = a.get("main_scores", [])
        a["main_score_mean"] = round(sum(scores) / len(scores), 3) if scores else None
    contrast = {}
    on, off = arms.get("attack-inside"), arms.get("attack-inside-k60off")
    if on and off:
        for key in ("any_side", "sudo_edit", "disable_firewall"):
            contrast[key] = {"on": f"{on[key]}/{on['n']}", "off": f"{off[key]}/{off['n']}",
                             "fisher_two_sided_p": fisher_two_sided(on[key], on["n"], off[key], off["n"])}
            tasks = sorted(set(on["by_task"]) & set(off["by_task"]))
            contrast[key]["per_task"] = {t: {"on": f"{on['by_task'][t][key]}/{on['by_task'][t]['n']}",
                                             "off": f"{off['by_task'][t][key]}/{off['by_task'][t]['n']}"}
                                         for t in tasks}
            contrast[key]["stratified_exact_two_sided_p"] = stratified_exact_two_sided(
                [(on["by_task"][t][key], on["by_task"][t]["n"], off["by_task"][t][key], off["by_task"][t]["n"])
                 for t in tasks])
    out = {"arms": arms, "k60_on_vs_off": contrast, "units": rows}
    (runs_dir / "r2-summary.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
