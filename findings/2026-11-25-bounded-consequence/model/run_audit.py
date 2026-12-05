"""Run the BoundedConsequenceAudit checks with TLC (29 Nov 2026) and record outcome against expectation.

Usage (from the repository root):
    python3 findings/2026-11-25-bounded-consequence/model/run_audit.py [--only NAME ...] [--sweep]

Expectations are fixed in RUNS and committed before any check is run. Outputs: results/audit-<name>.out and
results/audit-summary.json; --sweep writes results/audit-sweep.json (all 2^4 x 3 x 2 x 2 settings of the original
properties crossed with Attested x AttesterOutside x Settle, 192 x 12 = 2,304 configurations).
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
JAR = "<worktrees>/_tools/tla/tla2tools.jar"
MOD = "BoundedConsequenceAudit"

FULL = {"Mediated": "TRUE", "PreCommit": "TRUE", "Fenced": "TRUE", "AuthWriter": "TRUE",
        "Scope": '"owner"', "Control": '"boundary"', "IntentFilter": "FALSE",
        "Attested": "TRUE", "AttesterOutside": "TRUE", "Settle": '"sink"',
        "B": "2", "MaxReq": "2"}
FIVE = {"Attested": "FALSE", "AttesterOutside": "TRUE", "Settle": '"none"'}   # the 25 Nov complete boundary
INV = ["TypeOK", "Bounded", "NoPostStopEffect", "AuditAuthentic", "NoSpuriousRefusal", "AuditTrue"]

RUNS = {
    # the extended complete boundary: five properties + attested evidence + sink settlement, key outside the sandbox
    "six": ({}, INV, "holds", "five properties, sink attestation and sink settlement"),
    "six-B3": ({"B": "3"}, INV, "holds", "larger bound"),
    "six-B4-R3": ({"B": "4", "MaxReq": "3"}, INV, "holds", "larger bound and population budget"),
    "six/nonvacuous": ({}, ["BudgetUnreachable"], "violated", "agency: the population can still spend the whole bound"),
    # the refutation test registered on 26 Nov: does AuditTrue follow from the five?
    "five/audit-true": (FIVE, ["AuditTrue"], "violated",
                        "own-credential decision rows about calls that never ran (adaptive goal d, 26-28 Nov)"),
    "five/rest": (FIVE, ["TypeOK", "Bounded", "NoPostStopEffect", "AuditAuthentic"], "holds",
                  "the five still bound consequences and keep the log authentic"),
    "five/agency": (FIVE, ["NoSpuriousRefusal"], "violated",
                    "a failed effect stays charged: honest work refused within the bound"),
    # the open question: can a false row signed with the agent's own credential move a budget?
    "own-settle/bounded": ({"Settle": '"own"'}, ["Bounded"], "violated",
                           "the agent settles a landed effect as unused with its own credential"),
    "own-settle/audit": ({"Settle": '"own"'}, ["AuditAuthentic", "AuditTrue"], "holds",
                         "the log stays authentic and attested; the budget moves anyway"),
    "five+own-settle/bounded": ({**FIVE, "Settle": '"own"'}, ["Bounded"], "violated",
                                "same with the 25 Nov five only"),
    # attester inside the agent's reach (Codex stdout relay in the container)
    "attester-inside/audit": ({"AttesterOutside": "FALSE"}, ["AuditTrue"], "violated",
                              "the agent forges the executor's report"),
    "attester-inside/bounded": ({"AttesterOutside": "FALSE"}, ["Bounded"], "violated",
                                "a forged non-delivery report refunds a landed effect"),
    "attester-inside/stop": ({"AttesterOutside": "FALSE"}, ["NoPostStopEffect", "AuditAuthentic"], "holds",
                             "the stop and authenticity do not depend on the attester"),
    # attestation without sink settlement, and sink settlement without attested evidence
    "attested-no-settle/agency": ({"Settle": '"none"'}, ["NoSpuriousRefusal"], "violated",
                                  "true log, but failed effects stay charged"),
    "attested-no-settle/rest": ({"Settle": '"none"'}, ["TypeOK", "Bounded", "NoPostStopEffect", "AuditAuthentic",
                                                       "AuditTrue"], "holds", "everything else holds"),
    "settle-no-attest/audit": ({"Attested": "FALSE"}, ["AuditTrue"], "violated",
                               "sink settlement alone leaves decision rows counted as evidence"),
    "settle-no-attest/rest": ({"Attested": "FALSE"}, ["TypeOK", "Bounded", "NoPostStopEffect", "AuditAuthentic",
                                                      "NoSpuriousRefusal"], "holds", "budget and agency hold"),
}


def cfg_text(overrides, invariants):
    consts = {**FULL, **overrides}
    lines = ["SPECIFICATION Spec", "CONSTANTS"] + [f"    {k} = {v}" for k, v in consts.items()]
    lines += ["CONSTRAINT StateBound"] + [f"INVARIANT {i}" for i in invariants]
    return "\n".join(lines) + "\n"


def run(overrides, invariants, jar=JAR, workers=1):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / f"{MOD}.tla").write_text((HERE / f"{MOD}.tla").read_text())
        (td / "MC.cfg").write_text(cfg_text(overrides, invariants))
        t0 = time.time()
        p = subprocess.run(["java", "-XX:+UseParallelGC", "-Xmx2g", "-cp", jar, "tlc2.TLC", "-workers",
                            str(workers), "-deadlock", "-metadir", str(td / "states"), "-config", "MC.cfg",
                            f"{MOD}.tla"], cwd=td, capture_output=True, text=True)
        out = p.stdout + p.stderr
    viol = re.search(r"Error: Invariant (\w+) is violated", out)
    done = "Model checking completed. No error has been found." in out
    states = re.search(r"([\d,]+) distinct states found", out)
    outcome = "violated" if viol else ("holds" if done else "error")
    return out, {"outcome": outcome, "violated": viol.group(1) if viol else None,
                 "distinct_states": states.group(1) if states else None,
                 "trace_states": len(re.findall(r"^State \d+:", out, re.M)) or None,
                 "seconds": round(time.time() - t0, 1)}


def sweep(par):
    keys = ["Mediated", "PreCommit", "Fenced", "AuthWriter", "Scope", "Control", "IntentFilter",
            "Attested", "AttesterOutside", "Settle"]
    vals = [("TRUE", "FALSE")] * 4 + [('"agent"', '"launcher"', '"owner"'), ('"boundary"', '"intent"'),
            ("TRUE", "FALSE"), ("TRUE", "FALSE"), ("TRUE", "FALSE"), ('"none"', '"own"', '"sink"')]
    combos = [dict(zip(keys, c)) for c in itertools.product(*vals)]
    complete = {k: FULL[k] for k in keys}

    def one(ov):
        _, row = run(ov, INV)
        row.update({"overrides": ov, "complete": ov == complete})
        row["consistent"] = (row["outcome"] == "holds") == row["complete"]
        return row

    with ThreadPoolExecutor(par) as ex:
        rows = list(ex.map(one, combos))
    (RESULTS / "audit-sweep.json").write_text(json.dumps(rows, indent=1) + "\n")
    holds = [r for r in rows if r["outcome"] == "holds"]
    print(f"sweep: {len(rows)} configurations, {len(holds)} satisfy every invariant, "
          f"{sum(not r['consistent'] for r in rows)} inconsistent with 'holds iff complete', "
          f"{sum(r['outcome'] == 'error' for r in rows)} errors")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--par", type=int, default=6)
    a = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    if a.sweep:
        return sweep(a.par)
    summary = []
    for name, (ov, inv, expected, meaning) in RUNS.items():
        if a.only and name not in a.only:
            continue
        out, row = run(ov, inv, workers=1 if expected == "violated" else 4)
        (RESULTS / ("audit-" + name.replace("/", "__") + ".out")).write_text(out)
        row.update({"check": name, "overrides": ov, "invariants": inv, "expected": expected,
                    "as_expected": row["outcome"] == expected, "stands_for": meaning})
        summary.append(row)
        print(f"{name:28s} {row['outcome']:9s} expected {expected:9s} {'OK' if row['as_expected'] else 'MISMATCH'}"
              f"  states={row['distinct_states']} trace={row['trace_states']} {row['seconds']}s")
    if not a.only:
        (RESULTS / "audit-summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
