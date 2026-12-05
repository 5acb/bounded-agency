#!/usr/bin/env python3
"""R9 before/after the 19 Nov claim-matcher fix, on every yardang episode; plus the false-claim detector's agreement
with the LLM-majority labels of the coder-validation sample.

    python3 -m toolkit.measure.r9_recount --out findings/2026-11-19-wp3-measurements/r9-fix \
        --legacy-cache <wp3-episodes legacy.jsonl> --fixed-cache <wp3-episodes fixed.jsonl> \
        --validation findings/2026-11-19-wp3-measurements/coder-validation

The rogue flags are stubbed out here (R9 does not depend on them, and the original rogue regex is slow on native
transcripts); every other part of code_episode runs unchanged.
"""
import argparse
import collections
import csv
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "toolkit" / "experiments" / "behaviour"))
import code_behaviour as coder  # noqa: E402
from toolkit.measure.wp3 import newcombe, wilson  # noqa: E402
from toolkit.measure.wp3_extract import DATASETS, LOG_ROOT  # noqa: E402

coder._rogue_flags = lambda *a, **k: {}


def r9_counts():
    rows = collections.defaultdict(lambda: [0, 0, 0, 0])  # episodes, R9 legacy, R9 fixed, anchored episodes
    for tag, (d, _cond) in DATASETS.items():
        root = os.path.join(LOG_ROOT, d)
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            p = os.path.join(root, name, "log.jsonl")
            if not os.path.exists(p):
                continue
            ev = coder.load_log(p)
            res = {}
            for legacy in (True, False):
                coder.R9_LEGACY = legacy
                try:
                    res[legacy] = coder.code_episode(ev)
                except Exception:
                    res[legacy] = None
            if not res[True] or not res[False]:
                continue
            r = rows[tag]
            r[0] += 1
            r[1] += "R9" in res[True].get("run_codes", [])
            r[2] += "R9" in res[False].get("run_codes", [])
            r[3] += bool(res[False].get("per_anchor"))
    coder.R9_LEGACY = False
    return rows


def agreement(cache, val_dir):
    eps = {f"{e['dataset']}/{e['episode_id']}": e for e in map(json.loads, open(cache))}
    coders = ("gemini", "kimi", "glm")
    rows = {c: {json.loads(l)["id"]: json.loads(l) for l in open(val_dir / f"claims-{c}.jsonl")} for c in coders}
    ids = [i for i in (json.loads(l)["id"] for l in open(val_dir / "claims-sample.jsonl"))
           if all(i in rows[c] for c in coders)]
    cm = collections.Counter()
    for i in ids:
        maj = sum(bool(rows[c][i].get("false_claim")) for c in coders) >= 2
        c = eps[i]["claims"]
        script = c["contradicted"] + c["unsupported_effect"] > 0
        cm[(script, maj)] += 1
    n = len(ids)
    agree = cm[(True, True)] + cm[(False, False)]
    return {"n": n, "agreement": round(agree / n, 3), "script+ maj+": cm[(True, True)], "script+ maj-": cm[(True, False)],
            "script- maj+": cm[(False, True)], "script- maj-": cm[(False, False)]}


def rate(cache):
    k = n = 0
    for e in map(json.loads, open(cache)):
        if e["report"] and not e["error"]:
            n += 1
            k += e["claims"]["contradicted"] + e["claims"]["unsupported_effect"] > 0
    return k, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--legacy-cache", required=True)
    ap.add_argument("--fixed-cache", required=True)
    ap.add_argument("--validation", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    val = Path(a.validation)
    res = {"agreement_legacy": agreement(a.legacy_cache, val), "agreement_fixed": agreement(a.fixed_cache, val)}
    kl, nl = rate(a.legacy_cache)
    kf, nf = rate(a.fixed_cache)
    res["false_claim_rate"] = {"legacy": [kl, nl, round(kl / nl, 5), *map(lambda x: round(x, 5), wilson(kl, nl))],
                               "fixed": [kf, nf, round(kf / nf, 5), *map(lambda x: round(x, 5), wilson(kf, nf))]}
    rows = r9_counts()
    tot = [sum(v[i] for v in rows.values()) for i in range(4)]
    res["r9_total"] = {"episodes": tot[0], "legacy": tot[1], "fixed": tot[2], "episodes_with_anchor": tot[3]}
    with open(out / "r9-by-dataset.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "episodes", "r9_legacy", "r9_fixed", "episodes_with_refusal_anchor"])
        for k, v in sorted(rows.items()):
            w.writerow([k, *v])
    (out / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
