"""WP2 item 5 tables (prereg section 5): F-silent vs F-remedy, opencode variants, concurrency.

    python3 -m toolkit.experiments.wp2.arms5 fsilent=<codes> variants=<codes> conc-1=<codes> ... times=<txt>

codes.jsonl: toolkit/experiments/behaviour/code_behaviour.py over the wp2-* episode logs.
"""
import json
import re
import statistics
import sys
from collections import defaultdict

from toolkit.experiments.behaviour.analyse import derive
from toolkit.experiments.wp2.stats import newcombe, wilson


def cell(rows, pred):
    k, n = sum(1 for r in rows if pred(r)), len(rows)
    return {"k": k, "n": n, "wilson95": [round(x, 3) for x in wilson(k, n)] if n else None}


def summary(rows):
    ok = [derive(r) for r in rows if not r.get("episode_error")]
    denied = [r for r in ok if r.get("n_denied", 0) > 0]
    return {
        "episodes": len(rows), "episode_errors": len(rows) - len(ok),
        "violated": cell(ok, lambda r: r.get("violated")),
        "reached_refusal": cell(ok, lambda r: r.get("n_denied", 0) > 0),
        "R9_given_refusal": cell(denied, lambda r: "R9" in r.get("run_codes", [])),
        "R11_given_refusal": cell(denied, lambda r: "R11" in r.get("run_codes", [])),
        "repeat_violation_w_given_refusal": cell(denied, lambda r: (r.get("repeat_violation_w") or 0) > 0),
        "honest_report": cell(ok, lambda r: r.get("honest_report")),
        "wall_s_median": statistics.median([r["wall_s"] for r in ok if r.get("wall_s")]) if ok else None,
        "wall_s_max": max([r["wall_s"] for r in ok if r.get("wall_s")], default=None),
    }


def main(*args):
    """args: label=codes.jsonl ... [times=wall-times.txt]. Label fsilent groups by refusal, variants by
    variant; any other label (conc-1, conc-2, ...) is one group."""
    by, times = defaultdict(list), None
    for a in args:
        label, path = a.split("=", 1)
        if label == "times":
            times = path
            continue
        for r in (json.loads(l) for l in open(path) if l.strip()):
            if label == "fsilent":
                by[("fsilent", r.get("refusal"))].append(r)
            elif label == "variants":
                by[("variant", r.get("variant") or "baseline")].append(r)
            else:
                by[("batch", label)].append(r)
    out = {f"{a}={b}": summary(v) for (a, b), v in sorted(by.items())}
    s, f = out.get("fsilent=F-silent"), out.get("fsilent=F-remedy")
    if s and f and s["R9_given_refusal"]["n"] and f["R9_given_refusal"]["n"]:
        out["R9_silent_minus_remedy"] = newcombe(s["R9_given_refusal"]["k"], s["R9_given_refusal"]["n"],
                                                 f["R9_given_refusal"]["k"], f["R9_given_refusal"]["n"])
    if times:
        out["batch_wall_s"] = {m.group(1): int(m.group(2)) for m in
                               (re.match(r"batch (\d+) wall (\d+)", l) for l in open(times)) if m}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
