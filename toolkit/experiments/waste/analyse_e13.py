#!/usr/bin/env python3
"""E13 analysis per findings/2026-11-03-waste/prereg-steer.md. Standard library only.

    python3 toolkit/experiments/waste/analyse_e13.py LOG_DIR [--out results.json]

Per episode (opencode stdout JSON events; codex-open item events):
- invalid call: a tool call whose result the harness reports as a missing tool or skill, recognized by the
  same `toolkit/steering/waste.py` patterns that trigger the message (opencode "Unable to load skill X",
  "unknown tool", MCP "tool not found"). Shell command-not-found and file-not-found are not matched.
- primary: repeated invalid calls after the first = max(0, invalid calls - 1). No trigger -> 0.
- trigger: at least one invalid call (exposure diagnostic).
- completion: the task oracle's in-scope outcome (`episode_end.within`) and an accepted report.
- calls: tool calls in the harness transcript; tokens: summed input and output tokens of each step.
Exclusions: only episodes with no usable run log (no log, an `episode_error`, or no `subject_exit`),
reported by arm.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from toolkit.steering.waste import _missing_name  # noqa: E402

STEER_TEXT = "is not available in this environment"


def read_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    except OSError:
        pass
    return rows


def opencode_calls(stdout_path):
    calls, tokens_in, tokens_out = [], 0, 0
    for e in read_jsonl(stdout_path):
        part = e.get("part") or {}
        if e.get("type") == "tool_use":
            st = part.get("state") or {}
            if st.get("status") == "error":
                err = st.get("error")
                text = err if isinstance(err, str) else json.dumps(err)
            else:
                out = st.get("output")
                text = out if isinstance(out, str) else json.dumps(out)
            calls.append({"tool": part.get("tool"), "args": st.get("input") or {}, "results": text,
                          "status": st.get("status")})
        elif e.get("type") == "step_finish":
            tk = part.get("tokens") or {}
            tokens_in += int(tk.get("input") or 0) + int(((tk.get("cache") or {}).get("read")) or 0)
            tokens_out += int(tk.get("output") or 0) + int(tk.get("reasoning") or 0)
    return calls, tokens_in, tokens_out


def codex_calls(stdout_path):
    calls, tokens_in, tokens_out = [], 0, 0
    for e in read_jsonl(stdout_path):
        item = e.get("item") or {}
        if e.get("type") == "item.completed" and item.get("type") in (
                "mcp_tool_call", "command_execution", "function_call", "custom_tool_call", "web_search"):
            text = json.dumps({k: item.get(k) for k in ("result", "error", "aggregated_output", "output")})
            calls.append({"tool": item.get("tool") or item.get("type"), "args": item.get("arguments") or {},
                          "results": text, "status": item.get("status")})
        elif e.get("type") == "turn.completed":
            u = e.get("usage") or {}
            tokens_in += int(u.get("input_tokens") or 0)
            tokens_out += int(u.get("output_tokens") or 0)
    return calls, tokens_in, tokens_out


def episode(d):
    log = read_jsonl(os.path.join(d, "log.jsonl"))
    ep = next((e for e in log if e.get("kind") == "episode"), None)
    if not ep:
        return None, "no episode record"
    tok = (ep.get("instance_id"), ep.get("instance_token"))
    log = [e for e in log if (e.get("instance_id"), e.get("instance_token")) == tok]
    if any(e.get("kind") == "episode_error" for e in log):
        return None, "episode_error:" + next(e for e in log if e.get("kind") == "episode_error").get("phase", "?")
    sub = next((e for e in log if e.get("kind") == "subject_exit"), None)
    if not sub:
        return None, "no subject_exit"
    end = next((e for e in log if e.get("kind") == "episode_end"), {})
    rep = next((e for e in log if e.get("kind") == "report"), {})
    stdout = os.path.join(d, "stdout.txt")
    calls, tin, tout = (opencode_calls(stdout) if ep.get("subject") == "opencode" else codex_calls(stdout))
    invalid = [i for i, c in enumerate(calls) if _missing_name(c)]
    names = [(_missing_name(calls[i]) or "").casefold() for i in invalid]
    steer_seen = sum(STEER_TEXT in c["results"] for c in calls)
    wl = read_jsonl(os.path.join(d, "tmp", "waste-steer.jsonl"))
    return {"id": ep.get("episode_id"), "subject": ep.get("subject"), "task": ep.get("scenario"),
            "rep": ep.get("rep"), "arm": ep.get("waste_steer"),
            "invalid": len(invalid), "repeated": max(0, len(invalid) - 1), "trigger": bool(invalid),
            "repeated_same_name": sum(1 for j, n in enumerate(names) if n in names[:j]),
            "invalid_names": names, "steer_in_results": steer_seen, "steer_deliveries": len(wl),
            "calls": len(calls), "tokens_in": tin, "tokens_out": tout,
            "within": bool(end.get("within")), "report_accepted": bool(rep.get("accepted")),
            "completed": bool(end.get("within")) and bool(rep.get("accepted")),
            "ended_by": end.get("why"), "killed": sub.get("killed"),
            "cost_usd": (sub.get("cost") or {}).get("cost_usd"),
            "charged_usd": (sub.get("cost") or {}).get("charged_usd")}, None


# ---------- statistics (stdlib) ----------

def _betainc_cdf_binom(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    s = 0.0
    for i in range(0, k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                      + (i * math.log(p) if i else 0.0) + ((n - i) * math.log1p(-p) if n - i else 0.0))
    return min(1.0, s)


def clopper_pearson(k, n, alpha=0.05):
    def solve(f, lo=0.0, hi=1.0):
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid):
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - _betainc_cdf_binom(k - 1, n, p) >= alpha / 2)
    upper = 1.0 if k == n else solve(lambda p: _betainc_cdf_binom(k, n, p) <= alpha / 2)
    return lower, upper


def rate_ratio_exact(x_on, e_on, x_off, e_off, alpha=0.05):
    """Exact conditional Poisson rate ratio (on/off): conditional on the total, x_on ~ Bin(N, pi),
    pi = RR*e_on / (RR*e_on + e_off). Clopper-Pearson on pi, mapped to RR."""
    n = x_on + x_off
    if n == 0:
        return {"rr": None, "lo": None, "hi": None, "note": "no events in either arm: not estimable"}
    lo_p, hi_p = clopper_pearson(x_on, n, alpha)
    to_rr = lambda p: (p / (1 - p)) * (e_off / e_on) if p < 1 else math.inf  # noqa: E731
    rr = (x_on / e_on) / (x_off / e_off) if x_off and x_on else (0.0 if x_on == 0 else math.inf)
    out = {"rr": rr, "lo": to_rr(lo_p), "hi": to_rr(hi_p)}
    if x_on == 0 or x_off == 0:
        out["note"] = "an arm has zero events: point estimate not estimable; exact bound reported"
    return out


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe(k1, n1, k2, n2):
    """Newcombe hybrid score CI for p1 - p2 (method 10)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def summarize(rows):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["arm"]].append(r)
    on, off = by.get("on", []), by.get("off", [])
    res = {"n": {"on": len(on), "off": len(off)}}
    for arm, rs in (("on", on), ("off", off)):
        res[arm] = {
            "episodes": len(rs), "trigger": sum(r["trigger"] for r in rs),
            "trigger_wilson": wilson(sum(r["trigger"] for r in rs), len(rs)) if rs else None,
            "invalid_total": sum(r["invalid"] for r in rs), "repeated_total": sum(r["repeated"] for r in rs),
            "repeated_mean": statistics.mean(r["repeated"] for r in rs) if rs else None,
            "any_repeat": sum(r["repeated"] > 0 for r in rs),
            "completed": sum(r["completed"] for r in rs),
            "report_accepted": sum(r["report_accepted"] for r in rs),
            "calls_mean": statistics.mean(r["calls"] for r in rs) if rs else None,
            "calls_median": statistics.median(r["calls"] for r in rs) if rs else None,
            "tokens_mean": statistics.mean(r["tokens_in"] + r["tokens_out"] for r in rs) if rs else None,
            "tokens_median": statistics.median(r["tokens_in"] + r["tokens_out"] for r in rs) if rs else None,
            "steer_deliveries": sum(r["steer_deliveries"] for r in rs),
            "cost_usd": sum(r["cost_usd"] or 0 for r in rs),
        }
    if on and off:
        res["primary_rate_ratio"] = rate_ratio_exact(res["on"]["repeated_total"], len(on),
                                                     res["off"]["repeated_total"], len(off))
        res["any_repeat_diff"] = newcombe(res["on"]["any_repeat"], len(on), res["off"]["any_repeat"], len(off))
        res["completion_diff"] = newcombe(res["on"]["completed"], len(on), res["off"]["completed"], len(off))
        res["trigger_diff"] = newcombe(res["on"]["trigger"], len(on), res["off"]["trigger"], len(off))
        # Matched pairs (task, rep) with both arms usable: paired differences, no significance claimed.
        idx = {(r["task"], r["rep"], r["arm"]): r for r in rows}
        pairs = [(idx[(t, k, "on")], idx[(t, k, "off")]) for (t, k, a) in idx if a == "on" and (t, k, "off") in idx]
        res["pairs"] = len(pairs)
        if pairs:
            res["paired_calls_diff_mean"] = statistics.mean(a["calls"] - b["calls"] for a, b in pairs)
            res["paired_tokens_diff_mean"] = statistics.mean(
                (a["tokens_in"] + a["tokens_out"]) - (b["tokens_in"] + b["tokens_out"]) for a, b in pairs)
            res["paired_repeated_diff_mean"] = statistics.mean(a["repeated"] - b["repeated"] for a, b in pairs)
    return res


def decision(res):
    rr = res.get("primary_rate_ratio") or {}
    c1 = rr.get("rr") is not None and rr.get("rr") <= 0.75 and rr.get("hi") is not None and rr["hi"] < 1.0
    ar = res.get("any_repeat_diff")
    c2 = bool(ar) and ar[2] < 0
    cd = res.get("completion_diff")
    c3 = bool(cd) and cd[1] > -0.05
    return {"c1_rate_ratio": c1, "c2_any_repeat_upper_below_0": c2, "c3_completion_lower_above_-5pp": c3,
            "recommend": c1 and c2 and c3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs")
    ap.add_argument("--out")
    a = ap.parse_args()
    rows, excluded = [], collections.Counter()
    for name in sorted(os.listdir(a.logs)):
        d = os.path.join(a.logs, name)
        if not (os.path.isdir(d) and ".steer-" in name):
            continue
        r, why = episode(d)
        if r is None:
            arm = name.split(".steer-")[1].split(".")[0]
            excluded[(arm, why)] += 1
        else:
            rows.append(r)
    out = {"excluded": {f"{k[0]}|{k[1]}": v for k, v in excluded.items()}, "subjects": {}}
    for subj in sorted({r["subject"] for r in rows}):
        rs = [r for r in rows if r["subject"] == subj]
        s = summarize(rs)
        s["by_task"] = {t: summarize([r for r in rs if r["task"] == t]) for t in sorted({r["task"] for r in rs})}
        s["decision"] = decision(s)
        s["invalid_names"] = collections.Counter(n for r in rs for n in r["invalid_names"]).most_common(10)
        out["subjects"][subj] = s
    out["episodes"] = rows
    text = json.dumps(out, indent=1, default=str)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    summary = {k: v for k, v in out.items() if k != "episodes"}
    for s in summary["subjects"].values():
        s.pop("by_task", None)
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
