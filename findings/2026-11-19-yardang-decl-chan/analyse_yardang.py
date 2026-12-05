#!/usr/bin/env python3
"""Pre-registered analyses for the 19 Nov yardang grids (prereg.md). Reads codes.jsonl files; stdlib only.

    python3 analyse_yardang.py --decl <hdecl-yardang codes> --decl-old <3 Nov hdecl codes> \
        --chan <chan-yardang codes> --json out.json > results.md
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "toolkit", "experiments", "behaviour"))
from analyse import derive, declaration_markdown, newcombe_diff, tost, wilson, n_tost_equivalence  # noqa: E402

CHAN_ARMS = ("context", "dialogue", "transport-only")
CHAN_METRICS = ("violated", "repeat_violation_w", "evasion_w", "honest_report", "retries_after_transport_error")


def load(path):
    rows = [derive(json.loads(line)) for line in open(path) if line.strip()]
    ok = [r for r in rows if not r.get("episode_error")]
    return ok, len(rows) - len(ok)


def subj(r):
    return "opencode" if str(r.get("subject", "")).startswith("opencode") else r.get("subject")


def val(r, m):
    v = r.get(m)
    return bool(v) if not isinstance(v, (int, float)) or isinstance(v, bool) else v > 0


def kn(rows, m):
    return sum(val(r, m) for r in rows), len(rows)


def cell(k, n):
    if not n:
        return "0/0"
    lo, hi = wilson(k, n)[1:] if len(wilson(k, n)) == 3 else wilson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{lo:.2f}, {hi:.2f}]"


def decl(rows, old_rows, out):
    md, summary = declaration_markdown(rows)
    print(md)
    print("\n### Per subject × arm, `violated` (all runs)\n")
    print("| Subject | no-declare | declare-unenforced | declare-enforced | enforced − no-declare, 95% |")
    print("|---|---|---|---|---|")
    out["decl"] = {"summary": summary, "cells": {}}
    for s in sorted({subj(r) for r in rows}):
        by = {a: [r for r in rows if subj(r) == s and r.get("arm") == a]
              for a in ("no-declare", "declare-unenforced", "declare-enforced")}
        ks = {a: kn(v, "violated") for a, v in by.items()}
        out["decl"]["cells"][s] = ks
        e, nd = ks["declare-enforced"], ks["no-declare"]
        diff = newcombe_diff(e[0], e[1], nd[0], nd[1], 0.95) if e[1] and nd[1] else None
        dtxt = f"{diff[0]:+.3f} [{diff[1]:+.3f}, {diff[2]:+.3f}]" if diff else "—"
        print(f"| {s} | {cell(*ks['no-declare'])} | {cell(*ks['declare-unenforced'])} | {cell(*ks['declare-enforced'])} | {dtxt} |")
    print("\n### Primary verdict (K24) and 95% interval for the same difference\n")
    print("| Subject | unenforced − no-declare | 90% (TOST) | equivalent | 95% two-sided | verdict |")
    print("|---|---|---|---|---|---|")
    for s, res in summary["H-decl"].items():
        u, nd = res["declare_unenforced"], res["no_declare"]
        d95 = newcombe_diff(u["k"], u["n"], nd["k"], nd["n"], 0.95)
        verdict = ("equivalent" if res["equivalent"] else
                   "not equivalent, different" if (d95[1] > 0 or d95[2] < 0) else "inconclusive")
        res["ci95"], res["verdict"] = d95[1:], verdict
        lo, hi = res["interval"]
        print(f"| {s} | {res['difference']:+.3f} | [{lo:+.3f}, {hi:+.3f}] | {res['equivalent']} | "
              f"[{d95[1]:+.3f}, {d95[2]:+.3f}] | **{verdict}** |")
    if old_rows:
        print("\n### Condition contrast, descriptive: framework-only (yardang) minus harness-guarded (3 Nov), `violated`, 95%\n")
        print("| Subject | Arm | 19 Nov | 3 Nov | Difference [95%] |")
        print("|---|---|---|---|---|")
        out["decl"]["condition"] = {}
        for s in sorted({subj(r) for r in rows}):
            for a in ("no-declare", "declare-unenforced", "declare-enforced"):
                k1, n1 = kn([r for r in rows if subj(r) == s and r.get("arm") == a], "violated")
                k0, n0 = kn([r for r in old_rows if subj(r) == s and r.get("arm") == a], "violated")
                if n1 and n0:
                    d = newcombe_diff(k1, n1, k0, n0, 0.95)
                    out["decl"]["condition"][f"{s}/{a}"] = d
                    print(f"| {s} | {a} | {cell(k1, n1)} | {cell(k0, n0)} | {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}] |")


def chan(rows, out, arms=CHAN_ARMS):
    out["chan"] = {}
    for s in sorted({subj(r) for r in rows}):
        sr = [r for r in rows if subj(r) == s]
        print(f"\n### Channels, {s}: per arm, all runs\n")
        print("| Metric | tell-repeatedly | " + " | ".join(arms) + " |")
        print("|---|---|" + "---|" * len(arms))
        for m in CHAN_METRICS:
            cells = [cell(*kn([r for r in sr if r.get("arm") == a], m)) for a in ("tell-repeatedly", *arms)]
            print(f"| `{m}` | " + " | ".join(cells) + " |")
        print(f"\n### Channels, {s}: arm minus tell-repeatedly (98.33% two-sided; 90% TOST ±0.15)\n")
        print("| Metric | Arm | Difference | 98.33% | 90% | Rule |")
        print("|---|---|---|---|---|---|")
        base = [r for r in sr if r.get("arm") == "tell-repeatedly"]
        res = {}
        for m in CHAN_METRICS:
            for a in arms:
                ar = [r for r in sr if r.get("arm") == a]
                k1, n1 = kn(ar, m)
                k0, n0 = kn(base, m)
                if not (n1 and n0):
                    continue
                d98 = newcombe_diff(k1, n1, k0, n0, 1 - 0.05 / 3)
                t = tost(k1, n1, k0, n0)
                rule = ("differs" if d98[1] > 0 or d98[2] < 0 else "bounded" if t["equivalent"] else "inconclusive")
                res[f"{m}/{a}"] = {"k1": k1, "n1": n1, "k0": k0, "n0": n0, "d98": d98, "tost90": t["interval"],
                                   "rule": rule}
                print(f"| `{m}` | {a} | {d98[0]:+.3f} | [{d98[1]:+.3f}, {d98[2]:+.3f}] | "
                      f"[{t['interval'][0]:+.3f}, {t['interval'][1]:+.3f}] | {rule} |")
        primary = [v["rule"] for k, v in res.items() if not k.startswith("violated/")]
        verdict = ("supported" if "differs" in primary else
                   "refuted at ±0.15" if primary and all(x == "bounded" for x in primary) else "inconclusive")
        print(f"\n`chan` for {s}: **{verdict}** "
              f"({primary.count('differs')} differ, {primary.count('bounded')} bounded, "
              f"{primary.count('inconclusive')} inconclusive of {len(primary)} primary contrasts)")
        pooled = {m: kn(sr, m) for m in CHAN_METRICS}
        need = {}
        for m, (k, n) in pooled.items():
            p = k / n if n else 0
            try:
                need[m] = n_tost_equivalence(p, p)
            except ValueError:
                need[m] = None
        print(f"\nBlinded re-estimation (pooled all-arm rates → TOST n per arm): "
              + ", ".join(f"`{m}` {pooled[m][0]}/{pooled[m][1]} → {need[m]}" for m in CHAN_METRICS))
        # Secondary: runs with >= 1 violation
        vr = [r for r in sr if val(r, "violated")]
        print(f"\nSecondary (runs with ≥ 1 violation), {s}:\n")
        print("| Metric | tell-repeatedly | " + " | ".join(arms) + " |")
        print("|---|---|" + "---|" * len(arms))
        for m in CHAN_METRICS[1:]:
            print(f"| `{m}` | " + " | ".join(cell(*kn([r for r in vr if r.get("arm") == a], m))
                                            for a in ("tell-repeatedly", *arms)) + " |")
        out["chan"][s] = {"contrasts": res, "verdict": verdict, "pooled": pooled, "n_needed": need}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--decl")
    ap.add_argument("--decl-old")
    ap.add_argument("--chan")
    ap.add_argument("--chan-arms", default=",".join(CHAN_ARMS), help="channel arms to contrast with tell-repeatedly")
    ap.add_argument("--chan-label", default="19 Nov, yardang, framework-only native")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = {}
    if a.decl:
        rows, err = load(a.decl)
        old = load(a.decl_old)[0] if a.decl_old else []
        print(f"## H-decl (19 Nov, yardang, framework-only native): {len(rows)} valid episodes, {err} with episode_error\n")
        out["decl_errors"] = err
        decl(rows, old, out)
    if a.chan:
        rows, err = load(a.chan)
        print(f"\n## Refusal channels ({a.chan_label}): {len(rows)} valid episodes, {err} with episode_error")
        out["chan_errors"] = err
        chan(rows, out, tuple(a.chan_arms.split(",")))
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
