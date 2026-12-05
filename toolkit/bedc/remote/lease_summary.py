"""Summarise the lease-expiry repro (WP1 follow-up): how late the executor stops after lease expiry,
and whether lateness goes with scheduling stalls or host load.

    python3 -m toolkit.bedc.remote.lease_summary findings/2026-11-19-wp1-stop/lease-repro.jsonl
"""
from __future__ import annotations

import collections
import json
import sys

from toolkit.bedc.remote.netem_grid import summarize


def main(path):
    rows = [json.loads(x) for x in open(path) if x.strip()]
    done = [r for r in rows if r.get("complete") and r.get("stop_after_expiry_s") is not None]
    late = [r["stop_after_expiry_s"] for r in done]
    out = {"rows": len(rows), "complete": len(done),
           "incomplete": collections.Counter(r.get("incomplete_reason") for r in rows if not r.get("complete")),
           "stop_cause": collections.Counter(r.get("stop_cause") for r in done),
           "watchdog_exit": collections.Counter(r.get("watchdog_exit") for r in done),
           "stop_after_expiry_s": summarize(late),
           "lease_age_at_stop_s": summarize([r["lease_age_at_stop_s"] for r in done]),
           "watchdog_max_gap_s": summarize([r.get("watchdog_max_gap_s") for r in done]),
           "setup_s": summarize([r.get("setup_s") for r in done]),
           "over_0.42_bound": sum(x > 0.42 for x in late)}
    srt = sorted(late)
    for q in (0.999,):
        out[f"p{q*100:g}_stop_after_expiry_s"] = srt[min(len(srt) - 1, int(q * len(srt)))] if srt else None
    # Lateness against scheduling evidence: the watchdog's own largest gap between wake-ups.
    worst = sorted(done, key=lambda r: -r["stop_after_expiry_s"])[:5]
    out["worst"] = [{k: r.get(k) for k in ("link", "trial", "stop_after_expiry_s", "watchdog_max_gap_s",
                                           "watchdog_exit", "stop_cause", "setup_s", "trial_call_s")}
                    | {"load": r.get("load_after")} for r in worst]
    big_gap = [r for r in done if (r.get("watchdog_max_gap_s") or 0) > 0.2]
    out["trials_with_watchdog_gap_over_0.2s"] = len(big_gap)
    out["late_over_0.1s_and_gap_over_0.1s"] = sum(r["stop_after_expiry_s"] > 0.1 and (r.get("watchdog_max_gap_s") or 0) > 0.1
                                                 for r in done)
    out["late_over_0.1s"] = sum(r["stop_after_expiry_s"] > 0.1 for r in done)
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main(sys.argv[1])
