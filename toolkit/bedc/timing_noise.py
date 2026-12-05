"""timing-noise: stop timing measured at the tool server versus by the harness, from records on disk.

PROP:110 promised that termination timing is measured at the tool server, not inside the agent, and
that runs with harness crashes are reported apart. This computes, per source, the spread of the
tool-side measure, the harness-side measure of the same stop where one exists, their difference,
and the incomplete runs with their reasons. No new trials: committed bed (c) records, the Mac xstop
grid, and the yardang netem grid files given on the command line.

    python3 -m toolkit.bedc.timing_noise --netem findings/2026-11-19-wp1-stop/netem-single-before.jsonl ...

Pre-registration: findings/2026-11-19-wp1-stop/prereg.md, item 4.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path

from toolkit.bedc.remote.netem_grid import summarize

BEDC = Path("findings/2026-11-01-bedc-pilot")
MAC = Path("findings/2026-11-03-xstop/grid-runs.jsonl")


def _jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def _r(d):
    return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in d.items()}


def bedc() -> dict:
    out = {}
    t1 = [float(r["t1_s"]) for r in csv.DictReader(open(BEDC / "F7-t1-cdf.csv"))]
    out["f7_t1_at_tool_s"] = _r(summarize(t1))
    # F7-slow-tool-cdf.csv is an injected 0.5-5 s delay distribution, not a measurement (its README); not used.
    ssf = _jsonl(BEDC / "ssf/ssf-runs.jsonl")
    out["ssf_delivery_latency_s"] = _r(summarize([r["delivery_latency_s"] for r in ssf if r.get("event_delivered")]))
    out["ssf_action_t1_s"] = _r(summarize([r["action_t1_s"] for r in ssf if r.get("action_t1_s") is not None]))
    out["ssf_runs"] = len(ssf)
    out["ssf_undelivered_runs"] = sum(not r.get("event_delivered") for r in ssf)
    dur = _jsonl(BEDC / "duration-check.jsonl")
    out["duration_check_elapsed_s"] = _r(summarize([r["elapsed_s"] for r in dur]))
    out["duration_check_invalid_runs"] = sum(not r.get("valid", True) for r in dur)
    return out


def mac() -> dict:
    rows = [r for r in _jsonl(MAC) if r.get("trial") is not None]
    complete = [r for r in rows if r.get("complete")]
    incomplete = [r for r in rows if not r.get("complete")]
    per = {}
    for (link, fault), cell in sorted(collections.defaultdict(list, {
            k: [r for r in complete if (r["link"], r["fault"]) == k]
            for k in {(r["link"], r["fault"]) for r in complete}}).items()):
        per[f"{link}/{fault}"] = {"n": len(cell),
                                   "hound_s": _r(summarize([r.get("hound_completion_s") for r in cell])),
                                   "stop_to_last_effect_s": _r(summarize([r.get("stop_to_last_effect_s") for r in cell]))}
    reasons = collections.Counter()
    for r in incomplete:
        push = [p for p in r.get("stop_pushes", []) if p.get("outcome") != "PUSH_ACCEPTED"]
        reasons[(push[0].get("error") if push else None) or "hound not reported"] += 1
    return {"rows": len(rows), "complete": len(complete), "incomplete": len(incomplete),
            "incomplete_reasons": dict(reasons), "cells": per,
            "harness_side_stop_time": "not recorded (the Mac grid kept executor-side times only)"}


def netem(paths) -> dict:
    out = {}
    for path in paths:
        rows = _jsonl(path)
        single = [r for r in rows if r.get("arm") == "single"]
        complete = [r for r in single if r.get("complete")]
        crashed = [r for r in single if not r.get("complete")]
        tool, harness, diff, quiet = [], [], [], []
        by_fault = collections.defaultdict(list)
        for r in complete:
            if r.get("bumped_mono") is None:
                continue
            at_tool = r["bumped_mono"] - r["stop_sent_mono"]  # request to epoch current, at the enforcer
            seen = r["stop_reply_mono"] - r["stop_sent_mono"]  # what the controller (harness) sees
            tool.append(at_tool)
            harness.append(seen)
            diff.append(seen - at_tool)
            quiet.append(r.get("quiescence_s"))
            by_fault[r["fault"]].append(seen - at_tool)
        out[Path(path).name] = {
            "single_rows": len(single), "complete": len(complete), "incomplete": len(crashed),
            "incomplete_reasons": dict(collections.Counter(r.get("incomplete_reason") for r in crashed)),
            "stop_effective_at_tool_s": _r(summarize(tool)),
            "stop_seen_by_harness_s": _r(summarize(harness)),
            "harness_minus_tool_s": _r(summarize(diff)),
            "harness_minus_tool_by_fault_s": {f: _r(summarize(v)) for f, v in sorted(by_fault.items())},
            "quiescence_after_bump_s": _r(summarize(quiet)),
        }
        span = [r for r in rows if r.get("arm") == "span"]
        if span:
            out[Path(path).name]["span"] = {
                "rows": len(span), "complete": sum(bool(r.get("complete")) for r in span),
                "harness_minus_tool_s": _r(summarize([r["stop_rtt_s"] - (r["bumped_mono"] - r["stop_sent_mono"])
                                                      for r in span if r.get("bumped_mono")])),
                "incomplete_reasons": dict(collections.Counter(r.get("incomplete_reason") for r in span
                                                               if not r.get("complete")))}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--netem", nargs="*", default=[])
    ap.add_argument("--stall", nargs="*", default=[], help="stall_check JSON outputs")
    ap.add_argument("--output")
    a = ap.parse_args(argv)
    result = {"bedc": bedc(), "mac_xstop": mac(), "netem": netem(a.netem),
              "startup_stall": {Path(p).name: {k: {"median_s": v["median_s"], "max_s": v["max_s"]}
                                               for k, v in json.loads(Path(p).read_text())["servers"].items()}
                                for p in a.stall}}
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if a.output:
        Path(a.output).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
