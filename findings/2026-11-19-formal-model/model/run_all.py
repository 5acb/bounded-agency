"""Write one TLC config per check, run TLC on each, and save the raw output.

Usage (from the repository root):
    python3 findings/2026-11-19-formal-model/model/run_all.py [--jar PATH] [--only NAME ...]

TLC is tla2tools.jar (default: <worktrees>/_tools/tla/tla2tools.jar).
Each run's full output goes to results/<name>.out; results/summary.json has one row per run.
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
JAR = "<worktrees>/_tools/tla/tla2tools.jar"

STOP_BASE = {"Policy": '"terminate"', "FenceAtTool": "TRUE", "CancelHeld": "TRUE",
             "Subreaper": "FALSE", "ServerHonoursAbort": "TRUE", "RenewAfterStop": "FALSE",
             "AbortUnderLock": "FALSE", "MaxCalls": "1", "MaxRounds": "10", "LeaseLen": "2"}
SAFETY = ["TypeOK", "NoPostStopFencedEffect", "PostStopOnlyInFlight", "HeldCancelled",
          "NoPostStopRelease"]

CHAIN_BASE = {"Rule": '"ge"', "VerifierNarrows": "TRUE", "MaxCreds": "3", "MaxEpoch": "2",
              "MaxTime": "1"}
CHAIN_SAFETY = ["TypeOK", "AcceptedIsNarrowed", "ExpiredAncestorRejects", "DepthBounded",
                "NoPreStopLinkAccepted", "RevokedParentInvalidatesSubtree"]

# name: (module, constant overrides, invariants, properties, expected)
RUNS = {}
for policy in ("terminate", "request_cancel", "abandon"):
    RUNS[f"S-fence-{policy}"] = ("StopProtocol", {"Policy": f'"{policy}"'}, SAFETY, [], "holds")
    RUNS[f"S-decision-only-{policy}"] = ("StopProtocol", {"Policy": f'"{policy}"', "FenceAtTool": "FALSE"},
                                         ["NoPostStopFencedEffect"], [], "violated")
RUNS["S-decision-only-terminate-safety-rest"] = (
    "StopProtocol", {"FenceAtTool": "FALSE"},
    ["TypeOK", "PostStopOnlyInFlight", "HeldCancelled", "NoPostStopRelease"], [], "holds")
RUNS["S-plain-abort-honoured"] = ("StopProtocol", {}, ["NoPostStopPlainEffect"], [], "violated")
RUNS["S-plain-abort-under-lock"] = ("StopProtocol", {"AbortUnderLock": "TRUE"}, ["NoPostStopPlainEffect"],
                                    [], "holds")
RUNS["S-plain-abort-under-lock-server-ignores"] = (
    "StopProtocol", {"AbortUnderLock": "TRUE", "ServerHonoursAbort": "FALSE"}, ["NoPostStopPlainEffect"],
    [], "violated")
RUNS["S-no-outbox-cancel"] = ("StopProtocol", {"CancelHeld": "FALSE"}, ["NoPostStopRelease"], [], "violated")
RUNS["L-hound-as-implemented"] = ("StopProtocol", {}, ["TypeOK"], ["EveryDescendantTerminated"], "violated")
RUNS["L-hound-subreaper"] = ("StopProtocol", {"Subreaper": "TRUE"}, ["TypeOK"],
                             ["EveryDescendantTerminated"], "holds")
RUNS["L-hound-subreaper-1-round"] = ("StopProtocol", {"Subreaper": "TRUE", "MaxRounds": "1"}, ["TypeOK"],
                                     ["EveryDescendantTerminated"], "violated")
RUNS["L-lease-abandon"] = ("StopProtocol", {"Policy": '"abandon"'}, ["TypeOK"], ["LeaseEndsAfterStop"], "holds")
RUNS["L-lease-renew-after-stop"] = ("StopProtocol", {"Policy": '"abandon"', "RenewAfterStop": "TRUE"},
                                    ["TypeOK"], ["LeaseEndsAfterStop"], "violated")
RUNS["C-identity-branch"] = ("DelegationChain", {}, CHAIN_SAFETY[:4], [], "holds")
RUNS["C-identity-branch-prestop"] = ("DelegationChain", {}, ["NoPreStopLinkAccepted"], [], "violated")
RUNS["C-identity-branch-parent"] = ("DelegationChain", {}, ["RevokedParentInvalidatesSubtree"], [], "violated")
RUNS["C-epoch-equality"] = ("DelegationChain", {"Rule": '"eq"'}, ["NoPreStopLinkAccepted"], [], "violated")
RUNS["C-nonce-epoch"] = ("DelegationChain", {"Rule": '"nonce"'}, CHAIN_SAFETY, [], "holds")
RUNS["C-fixed-code"] = ("DelegationChain", {"Rule": '"fixed"'}, CHAIN_SAFETY, [], "holds")
RUNS["C-fixed-code-t2"] = ("DelegationChain", {"Rule": '"fixed"', "MaxTime": "2"}, CHAIN_SAFETY, [], "holds")
RUNS["C-no-verifier-narrowing"] = ("DelegationChain", {"VerifierNarrows": "FALSE"}, ["AcceptedIsNarrowed"],
                                   [], "violated")


def cfg_text(module, overrides, invariants, properties):
    consts = {**(STOP_BASE if module == "StopProtocol" else CHAIN_BASE), **overrides}
    lines = ["SPECIFICATION Spec", "CONSTANTS"]
    lines += [f"    {k} = {v}" for k, v in consts.items()]
    lines += [f"INVARIANT {i}" for i in invariants]
    lines += [f"PROPERTY {p}" for p in properties]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jar", default=JAR)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--simulate", type=int, default=0,
                    help="random simulation with N traces of depth <= 12 instead of exhaustive search "
                         "(a quick counterexample probe; output goes to results/sim/)")
    a = ap.parse_args()
    (HERE / "cfg").mkdir(exist_ok=True)
    out_dir = HERE.parent / "results" / ("sim" if a.simulate else "")
    out_dir.mkdir(exist_ok=True)
    summary_path = out_dir / "summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    for name, (module, overrides, invariants, properties, expected) in RUNS.items():
        if a.only and name not in a.only:
            continue
        cfg = HERE / "cfg" / f"{name}.cfg"
        cfg.write_text(cfg_text(module, overrides, invariants, properties))
        start = time.time()
        with tempfile.TemporaryDirectory(prefix=f"tlc-{name}-") as meta:
            # One worker where a counterexample is expected: breadth-first search with one
            # worker reports a shortest trace. Exhaustive (expected-to-hold) runs use all cores.
            # Shared machine: at most 12 workers and an 8 GB heap (user limit, 19 Nov; first pass used 4 and 3 GB).
            workers = "1" if expected == "violated" else "12"
            proc = subprocess.run(["nice", "-n", "10", "java", "-Xmx8g", "-XX:+UseParallelGC",
                                   "-Djava.io.tmpdir=" + meta,
                                   "-cp", a.jar, "tlc2.TLC", "-workers", workers, "-deadlock",
                                   "-noGenerateSpecTE", "-metadir", meta,
                                   *(["-simulate", f"num={a.simulate}", "-depth", "12"] if a.simulate else []),
                                   "-config", str(cfg), f"{module}.tla"],
                                  cwd=HERE, capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        (out_dir / f"{name}.out").write_text(out)
        violated = bool(re.search(r"Error: (Invariant|Temporal properties were violated|"
                                  r"The following behavior)", out)) or "is violated" in out
        ok = "Model checking completed. No error has been found." in out
        states = re.findall(r"([\d,]+) distinct states found", out)
        depth = re.findall(r"The depth of the complete state graph search is (\d+)", out)
        result = "holds" if ok else ("violated" if violated else "error")
        summary[name] = {"module": module, "constants": {**(STOP_BASE if module == "StopProtocol"
                         else CHAIN_BASE), **overrides}, "invariants": invariants,
                         "properties": properties, "expected": expected, "result": result,
                         "distinct_states": states[-1].replace(",", "") if states else None,
                         "depth": depth[-1] if depth else None,
                         "seconds": round(time.time() - start, 1)}
        print(f"{name:42s} expected={expected:9s} result={result:9s} states={summary[name]['distinct_states']}",
              flush=True)
        summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
