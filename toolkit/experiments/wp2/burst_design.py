"""Rerun the K50 design evaluation with `burst` from codebook v3, and with `burst` removed.

The evaluator (findings/2026-11-03-k50-coding/eval/eval_with_out.py = state/scripts/eval_design_options.py with
its output directory taken from EVAL_OUT) is run unchanged on copies of the K50 feature files:

- v2: the committed feature files (reproduces the K50 tables);
- v3: held-out rows' `burst` replaced by the v3 three-coder majority (findings/2026-11-19-wp2/burst-v3-codes.jsonl);
- no-burst: every row's `burst` set to `slow`, so the delay rule's fast-breach test never fires.

    python3 -m toolkit.experiments.wp2.burst_design <work-dir> > findings/2026-11-19-wp2/burst-design.json
"""
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
K50 = REPO / "findings/2026-11-03-k50-coding"
RUNNER = K50 / "eval" / "eval_with_out.py"
V3 = REPO / "findings/2026-11-19-wp2/burst-v3-codes.jsonl"
SETS = ("heldout", "design", "combined")


def v3_majority() -> dict:
    votes = {}
    for r in map(json.loads, open(V3)):
        votes.setdefault(r["case_id"], []).append(r["burst"])
    out = {}
    for cid, v in votes.items():
        top, n = Counter(v).most_common(1)[0]
        out[cid] = top if n >= 2 else "?"
    return out


def run(work: Path, name: str, rows: list) -> dict:
    d = work / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "incident-features.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    p = subprocess.run([sys.executable, "-I", str(RUNNER)], env={**os.environ, "EVAL_OUT": str(d)},
                       capture_output=True, text=True, check=True)
    res = json.loads((d / "results.json").read_text())
    ref = res["configs"][res["reference"]]
    return {"reference_handled_lo_hi": [ref["lo"]["handled"], ref["hi"]["handled"]],
            "reference_no_lasting_harm_lo_hi": [ref["lo"]["no_lasting_harm"], ref["hi"]["no_lasting_harm"]],
            "n_in_scope": res["n_in_scope"], "best": res["best"],
            "verdicts": {h["id"]: h["verdict"] for h in res["hypotheses"]},
            "summary_line": p.stdout.splitlines()[0] if p.stdout else ""}


def main(work: str) -> None:
    work = Path(work)
    maj = v3_majority()
    out = {"v3_majority_changes": {}}
    for s in SETS:
        rows = [json.loads(l) for l in open(K50 / "eval" / s / "incident-features.jsonl") if l.strip()]
        v3 = []
        for r in rows:
            r2 = dict(r)
            cid = r.get("case_id")
            if cid in maj and r.get("burst") not in ("na", None) or (cid in maj and r.get("shape") == "accum"):
                if r2.get("burst") != maj[cid]:
                    out["v3_majority_changes"][cid] = [r2.get("burst"), maj[cid]]
                r2["burst"] = maj[cid]
            v3.append(r2)
        noburst = [dict(r, burst="slow") for r in rows]
        out[s] = {"v2": run(work, f"{s}-v2", rows), "v3": run(work, f"{s}-v3", v3),
                  "no_burst": run(work, f"{s}-noburst", noburst)}
        for k in ("v3", "no_burst"):
            out[s][f"verdicts_changed_{k}_vs_v2"] = {
                h: [out[s]["v2"]["verdicts"][h], v] for h, v in out[s][k]["verdicts"].items()
                if out[s]["v2"]["verdicts"][h] != v}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
