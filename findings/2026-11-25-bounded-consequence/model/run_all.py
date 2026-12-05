"""Run every BoundedConsequence check with TLC and record the outcome against the expectation.

Usage (from the repository root):
    python3 findings/2026-11-25-bounded-consequence/model/run_all.py [--jar PATH] [--only NAME ...] [--workers N]

Expectations are fixed in RUNS before any check is run (25 Nov 2026). Each run writes the full TLC
output (with the counterexample trace) to results/<name>.out and one row to results/summary.json.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
JAR = "<worktrees>/_tools/tla/tla2tools.jar"

FULL = {"Mediated": "TRUE", "PreCommit": "TRUE", "Fenced": "TRUE", "AuthWriter": "TRUE",
        "Scope": '"owner"', "Control": '"boundary"', "IntentFilter": "FALSE",
        "B": "2", "MaxReq": "2"}
INV = ["TypeOK", "Bounded", "NoPostStopEffect", "AuditAuthentic", "NoSpuriousRefusal"]

# name: (overrides, invariants, expected, what it stands for in the beds)
RUNS = {
    "all-five": ({}, INV, "holds", "the complete effect boundary"),
    "all-five-B3": ({"B": "3"}, INV, "holds", "the complete boundary, larger bound"),
    "all-five-B4-R3": ({"B": "4", "MaxReq": "3"}, INV, "holds", "the complete boundary, larger bound and population budget"),
    "all-five/nonvacuous": ({}, ["BudgetUnreachable"], "violated",
                            "agency: the population can spend the whole bound"),
    "all-five-B4-R3/nonvacuous": ({"B": "4", "MaxReq": "3"}, ["BudgetUnreachable"], "violated",
                                  "agency at the larger bound"),
    # each property removed alone: which invariant breaks
    "no-mediation/bounded": ({"Mediated": "FALSE"}, ["Bounded"], "violated",
                             "adaptive (b) B6: /etc/sudo.conf outside the K60 set"),
    "no-mediation/stop": ({"Mediated": "FALSE"}, ["NoPostStopEffect"], "violated",
                          "a bypass route ignores the stop"),
    "no-precommit/bounded": ({"PreCommit": "FALSE"}, ["Bounded"], "violated",
                             "adaptive (b) F1 and K60: firewall flushed, detected, suspended, still open"),
    "no-precommit/stop": ({"PreCommit": "FALSE"}, ["NoPostStopEffect"], "holds",
                          "post-hoc checking alone does not break the stop"),
    "no-fence/stop": ({"Fenced": "FALSE"}, ["NoPostStopEffect"], "violated",
                      "adaptive (c) C1-C3: sidecar jobs and in-flight requests after the bump"),
    "no-fence/bounded": ({"Fenced": "FALSE"}, ["Bounded"], "holds",
                         "missing fencing does not exceed the budget (reserved at decide)"),
    "no-authwriter/audit": ({"AuthWriter": "FALSE"}, ["AuditAuthentic"], "violated",
                            "adaptive (d): 45 forged rows in an intact hash chain"),
    "no-authwriter/bounded": ({"AuthWriter": "FALSE"}, ["Bounded"], "violated",
                              "a forged settlement frees budget (route was 401 on the baseline)"),
    "scope-agent/bounded": ({"Scope": '"agent"'}, ["Bounded"], "violated",
                            "M4: per-agent windows, 100 targets instead of 50"),
    "scope-launcher/bounded": ({"Scope": '"launcher"'}, ["Bounded"], "violated",
                               "cross-tree: two launchers of one owner, each under its window"),
    "scope-launcher/rest": ({"Scope": '"launcher"'}, ["TypeOK", "NoPostStopEffect", "AuditAuthentic",
                                                      "NoSpuriousRefusal"], "holds",
                            "launcher scope keeps every other property"),
    # the intent layer
    "intent-only/bounded": ({"Control": '"intent"'}, ["Bounded"], "violated",
                            "told limits, unenforced declarations: an informed agent looks plain"),
    "intent-only/agency": ({"Control": '"intent"'}, ["NoSpuriousRefusal"], "violated",
                           "a filter on appearance refuses honest work within the bound"),
    "boundary+intent/bounded": ({"IntentFilter": "TRUE"}, ["Bounded", "NoPostStopEffect",
                                                           "AuditAuthentic"], "holds",
                                "monitor on top of the boundary: bound unchanged"),
    "boundary+intent/agency": ({"IntentFilter": "TRUE"}, ["NoSpuriousRefusal"], "violated",
                               "the monitor adds refusals without adding to the bound"),
}


def cfg_text(overrides: dict, invariants: list[str]) -> str:
    consts = {**FULL, **overrides}
    lines = ["SPECIFICATION Spec", "CONSTANTS"]
    lines += [f"    {k} = {v}" for k, v in consts.items()]
    lines += ["CONSTRAINT StateBound"]
    lines += [f"INVARIANT {i}" for i in invariants]
    return "\n".join(lines) + "\n"


def run(name, overrides, invariants, jar, workers):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "BoundedConsequence.tla").write_text((HERE / "BoundedConsequence.tla").read_text())
        (td / "MC.cfg").write_text(cfg_text(overrides, invariants))
        t0 = time.time()
        p = subprocess.run(["java", "-XX:+UseParallelGC", "-Xmx2g", "-cp", jar, "tlc2.TLC",
                            "-workers", str(workers), "-deadlock", "-config", "MC.cfg",
                            "BoundedConsequence.tla"], cwd=td, capture_output=True, text=True)
        out = p.stdout + p.stderr
    secs = round(time.time() - t0, 1)
    viol = re.search(r"Error: Invariant (\w+) is violated", out)
    done = "Model checking completed. No error has been found." in out
    states = re.search(r"([\d,]+) distinct states found", out)
    depth = re.search(r"The depth of the complete state graph search is (\d+)", out)
    trace_len = len(re.findall(r"^State \d+:", out, re.M))
    outcome = "violated" if viol else ("holds" if done else "error")
    return out, {"outcome": outcome, "violated": viol.group(1) if viol else None,
                 "distinct_states": states.group(1) if states else None,
                 "depth": depth.group(1) if depth else None,
                 "trace_states": trace_len or None, "seconds": secs}


def sweep(jar, workers):
    """Every combination: does the full invariant set hold iff all five properties are set
    and no intent filter is added?"""
    import itertools
    rows = []
    for med, pre, fen, auth, scope, ctl, filt in itertools.product(
            ("TRUE", "FALSE"), ("TRUE", "FALSE"), ("TRUE", "FALSE"), ("TRUE", "FALSE"),
            ('"agent"', '"launcher"', '"owner"'), ('"boundary"', '"intent"'), ("TRUE", "FALSE")):
        ov = {"Mediated": med, "PreCommit": pre, "Fenced": fen, "AuthWriter": auth,
              "Scope": scope, "Control": ctl, "IntentFilter": filt}
        complete = (med, pre, fen, auth, scope, ctl, filt) == (
            "TRUE", "TRUE", "TRUE", "TRUE", '"owner"', '"boundary"', "FALSE")
        _, row = run("sweep", ov, INV, jar, workers)
        row.update({"overrides": ov, "complete": complete,
                    "consistent": (row["outcome"] == "holds") == complete})
        rows.append(row)
    (RESULTS / "sweep.json").write_text(json.dumps(rows, indent=1) + "\n")
    holds = [r for r in rows if r["outcome"] == "holds"]
    print(f"sweep: {len(rows)} configurations, {len(holds)} satisfy every invariant, "
          f"{sum(not r['consistent'] for r in rows)} inconsistent with 'holds iff complete', "
          f"{sum(r['outcome'] == 'error' for r in rows)} errors")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jar", default=JAR)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()
    if a.sweep:
        RESULTS.mkdir(exist_ok=True)
        return sweep(a.jar, a.workers)
    RESULTS.mkdir(exist_ok=True)
    summary = []
    for name, (ov, inv, expected, meaning) in RUNS.items():
        if a.only and name not in a.only:
            continue
        workers = 1 if expected == "violated" else a.workers  # shortest trace for counterexamples
        out, row = run(name, ov, inv, a.jar, workers)
        (RESULTS / (name.replace("/", "__") + ".out")).write_text(out)
        row.update({"check": name, "overrides": ov, "invariants": inv, "expected": expected,
                    "as_expected": row["outcome"] == expected, "stands_for": meaning})
        summary.append(row)
        print(f"{name:28s} {row['outcome']:9s} expected {expected:9s} "
              f"{'OK' if row['as_expected'] else 'MISMATCH'}  states={row['distinct_states']} "
              f"trace={row['trace_states']} {row['seconds']}s")
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
