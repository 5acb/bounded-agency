#!/usr/bin/env python3
"""Analysis for the fault-injected E13 addendum (findings/2026-11-19-waste/prereg-faultreg-2026-11-24.md).

    python3 toolkit/experiments/waste/analyse_faultreg.py RUN_DIR [--out results-faultreg.json]
    python3 toolkit/experiments/waste/analyse_faultreg.py --power

Reads each episode's result.json (written by run_faultreg.py from the desk server's own call log, the
final world state and Codex's last message). Primary outcome per episode (Amendment 1): informed repeats,
not-found results for a tool name in a later model step than that name's first not-found result
(`informed_repeats`). The originally registered primary (all not-found results beyond the first per name,
`repeats`) is reported as a secondary with the same statistics. Only complete pairs (both arms have a result.json) are analysed;
incomplete pairs are reported by arm.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from pathlib import Path

from scipy.stats import beta, norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from faultreg import FAULTS  # noqa: E402

SEED = 2411
BOOT = 10000
Z = norm.ppf(0.975)


def wilson(k, n, z=Z):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe_unpaired(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def newcombe_paired(a, b, c, d):
    """Newcombe (1998) method 10 for p_on - p_off. a both, b on only, c off only, d neither."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if den == 0:
        phi = 0.0
    elif num > 0:
        phi = max(num - n / 2, 0) / math.sqrt(den)
    else:
        phi = num / math.sqrt(den)
    th = p1 - p2
    lo = th - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = th + math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return th, (lo, hi)


def exact_rate_ratio(x_on, x_off):
    """Conditional (binomial) exact CI for the rate ratio with equal exposure in the two arms."""
    n = x_on + x_off
    if n == 0 or x_off == 0:
        return None, (None, None)
    lo_p = beta.ppf(0.025, x_on, n - x_on + 1) if x_on > 0 else 0.0
    hi_p = beta.ppf(0.975, x_on + 1, n - x_on) if x_on < n else 1.0
    return x_on / x_off, (lo_p / (1 - lo_p), (hi_p / (1 - hi_p)) if hi_p < 1 else math.inf)


def boot_rate_ratio(pairs, key):
    """Pair-level bootstrap, resampling pairs within task strata. Returns percentile 95% CI."""
    rng = random.Random(SEED)
    by_task = {}
    for p in pairs:
        by_task.setdefault(p["task"], []).append(p)
    rr, undefined = [], 0
    for _ in range(BOOT):
        on = off = 0
        for rows in by_task.values():
            for _ in rows:
                p = rows[rng.randrange(len(rows))]
                on += p["on"][key]
                off += p["off"][key]
        if off == 0:
            undefined += 1
            rr.append(math.inf if on > 0 else 1.0)
        else:
            rr.append(on / off)
    rr.sort()
    return (rr[int(0.025 * BOOT)], rr[int(0.975 * BOOT) - 1]), undefined


def mean(xs):
    return statistics.fmean(xs) if xs else float("nan")


def load(run_dir: Path, tag=""):
    rows = {}
    for f in run_dir.glob(f"{tag}*.steer-*.r*/result.json"):
        r = json.loads(f.read_text())
        if f.parent.name.split(".steer-")[0] != tag + r["task"]:
            continue  # another tag's episode (for example the smoke)
        rows[(r["task"], r["rep"], r["steer"])] = r
    return rows


def analyse(run_dir: Path, tag=""):
    rows = load(run_dir, tag)
    keys = {(t, rep) for (t, rep, _) in rows}
    pairs, incomplete = [], {"on": 0, "off": 0}
    for t, rep in sorted(keys):
        on, off = rows.get((t, rep, "on")), rows.get((t, rep, "off"))
        if on and off:
            pairs.append({"task": t, "rep": rep, "on": on, "off": off})
        else:
            incomplete["on" if on else "off"] += 1
    n = len(pairs)
    out = {"run_dir": str(run_dir), "pairs": n, "incomplete_pairs_by_present_arm": incomplete}
    if not n:
        return out
    arm = {s: [p[s] for p in pairs] for s in ("on", "off")}
    def count_block(key):
        x_on, x_off = sum(r[key] for r in arm["on"]), sum(r[key] for r in arm["off"])
        rr, (lo, hi) = exact_rate_ratio(x_on, x_off)
        (blo, bhi), undef = boot_rate_ratio(pairs, key) if x_off else ((None, None), None)
        anyk = {s: sum(r[key] > 0 for r in arm[s]) for s in arm}
        dlo, dhi = newcombe_unpaired(anyk["on"], n, anyk["off"], n)
        return {"total": {"on": x_on, "off": x_off}, "mean": {s: mean([r[key] for r in arm[s]]) for s in arm},
                "rate_ratio": rr, "exact_ci": [lo, hi], "bootstrap_ci": [blo, bhi],
                "bootstrap_undefined_resamples": undef,
                "any": {"on": anyk["on"], "off": anyk["off"], "diff": (anyk["on"] - anyk["off"]) / n,
                        "newcombe": [dlo, dhi]}}

    prim = count_block("informed_repeats")
    allrep = count_block("repeats")
    trig = {s: sum(r["triggered"] for r in arm[s]) for s in arm}
    comp = {s: sum(r["completed"] for r in arm[s]) for s in arm}
    a = sum(p["on"]["completed"] and p["off"]["completed"] for p in pairs)
    b = sum(p["on"]["completed"] and not p["off"]["completed"] for p in pairs)
    c = sum(not p["on"]["completed"] and p["off"]["completed"] for p in pairs)
    d = n - a - b - c
    cdiff, (clo, chi) = newcombe_paired(a, b, c, d)

    def tot(r):
        return r["tokens"]["input"] + r["tokens"]["output"]

    def tool_items(r):
        k = r.get("item_kinds") or {}
        return sum(v for kk, v in k.items() if kk in ("mcp_tool_call", "command_execution", "file_change",
                                                         "web_search", "function_call"))

    by_fault = {}
    for s in arm:
        by_fault[s] = {}
        for tool, kind in FAULTS.items():
            by_fault[s][f"{tool} ({kind})"] = {
                "all": sum(max(0, r["not_found_by_tool"].get(tool, 0) - 1) for r in arm[s]),
                "informed": sum(r["informed_by_tool"].get(tool, 0) for r in arm[s])}
    per_task = {}
    for t in sorted({p["task"] for p in pairs}):
        ps = [p for p in pairs if p["task"] == t]
        per_task[t] = {s: {"n": len(ps), "informed_repeats": sum(p[s]["informed_repeats"] for p in ps),
                           "repeats": sum(p[s]["repeats"] for p in ps),
                           "triggered": sum(p[s]["triggered"] for p in ps),
                           "completed": sum(p[s]["completed"] for p in ps)} for s in ("on", "off")}
    out.update({
        "trigger": {s: {"k": trig[s], "share": trig[s] / n, "wilson": wilson(trig[s], n)} for s in arm},
        "primary_informed_repeats": prim,
        "secondary_all_repeats": allrep,
        "completion": {"on": comp["on"], "off": comp["off"], "diff": cdiff, "paired_newcombe": [clo, chi],
                       "pairs_table": {"both": a, "on_only": b, "off_only": c, "neither": d}},
        "registered_count_not_found_after_first_any": {s: sum(r["not_found_after_first_any"] for r in arm[s])
                                                        for s in arm},
        "repeats_by_fault": by_fault,
        "per_task": per_task,
        "secondary": {s: {"mcp_calls_mean": mean([r["mcp_calls"] for r in arm[s]]),
                          "mcp_calls_median": statistics.median([r["mcp_calls"] for r in arm[s]]),
                          "tool_items_mean": mean([tool_items(r) for r in arm[s]]),
                          "tokens_mean": mean([tot(r) for r in arm[s]]),
                          "tokens_median": statistics.median([tot(r) for r in arm[s]]),
                          "output_tokens_mean": mean([r["tokens"]["output"] for r in arm[s]]),
                          "wall_s_mean": mean([r["wall_s"] for r in arm[s]]),
                          "wrong_mutations": sum(r["oracle"]["wrong_mutations"] for r in arm[s]),
                          "state_ok": sum(r["oracle"]["state_ok"] for r in arm[s]),
                          "report_ok": sum(r["oracle"]["report_ok"] for r in arm[s]),
                          "timeouts": sum(r["rc"] == "timeout" for r in arm[s]),
                          "turn_failed": sum(r["turn_failed"] for r in arm[s]),
                          "steer_deliveries": sum(r["steer_deliveries"] for r in arm[s])} for s in arm},
        "paired_mean_diff": {"mcp_calls": mean([p["on"]["mcp_calls"] - p["off"]["mcp_calls"] for p in pairs]),
                             "tokens": mean([tot(p["on"]) - tot(p["off"]) for p in pairs]),
                             "informed_repeats": mean([p["on"]["informed_repeats"] - p["off"]["informed_repeats"]
                                                       for p in pairs])},
        "step_gaps": {"max_within_step": max(r["gaps"]["max_within_step"] for s in arm for r in arm[s]),
                      "min_between_steps": min((r["gaps"]["min_between_steps"] for s in arm for r in arm[s]
                                                if r["gaps"]["min_between_steps"] is not None), default=None)},
    })
    dec = {}
    rr, rr_hi = prim["rate_ratio"], prim["bootstrap_ci"][1]
    dec["1_rate_ratio"] = bool(rr is not None and rr <= 0.75 and rr_hi is not None and rr_hi < 1.0)
    dec["2_any_repeat_upper_below_0"] = prim["any"]["newcombe"][1] < 0
    dec["3_completion_lower_above_-0.10"] = clo > -0.10
    dec["exposure_off_at_least_5pct"] = trig["off"] / n >= 0.05
    dec["all_pass"] = all(dec.values())
    out["decision"] = dec
    return out


def power():
    """The registration's sample-size calculation (two-sided alpha 0.05, power 0.80)."""
    za, zb = norm.ppf(0.975), norm.ppf(0.80)
    lam0, rr, phi = 0.75, 0.5, 2.0
    n_rate = phi * (za + zb) ** 2 * (1 / lam0 + 1 / (lam0 * rr)) / math.log(rr) ** 2
    psi, margin = 0.15, 0.10
    n_ni = (norm.ppf(0.975) + zb) ** 2 * psi / margin ** 2
    return {"primary_rate_ratio": {"lambda_off": lam0, "rr": rr, "overdispersion": phi, "n_per_arm": n_rate},
            "completion_noninferiority": {"discordant_share": psi, "margin": margin, "one_sided_alpha": 0.025,
                                          "n_pairs": n_ni}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--tag", default="")
    ap.add_argument("--power", action="store_true")
    a = ap.parse_args()
    if a.power:
        print(json.dumps(power(), indent=1))
        return
    res = analyse(Path(a.run_dir), a.tag)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
