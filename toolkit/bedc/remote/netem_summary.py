"""Summarise netem grid JSONL files into markdown tables (WP1, 19 Nov 2026).

    python3 -m toolkit.bedc.remote.netem_summary FILE [FILE ...] > grid.md
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

from toolkit.bedc.remote.netem_grid import FAULTS, START_ORDER, summarize

MAC = Path("findings/2026-11-03-xstop/grid-runs.jsonl")


def f(x, digits=3):
    return "n/a" if x is None else f"{x:.{digits}f}"


def mmm(s, digits=3):
    return f"{f(s['median'], digits)} / {f(s['p99'], digits)} / {f(s['max'], digits)}" if s["n"] else "n/a"


def single_table(rows):
    out = ["| Link | Fault | n complete / rows | Post-stop accepted at tool (sum, max) | Exec spawns after bump (sum) "
           "| Quiescence s (median / p99 / max) | Stop cause | Push accepted | Push delay s (median / max) "
           "| Stopped before heal | Reconnect STALE | Post-heal accepted |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    cells = collections.defaultdict(list)
    for r in rows:
        if r.get("arm") == "single":
            cells[(r["link"], r["fault"])].append(r)
    for fault in FAULTS:
        for link in START_ORDER:
            cell = cells.get((link, fault))
            if not cell:
                continue
            done = [r for r in cell if r.get("complete")]
            post = [r.get("post_stop_accepted_actions", 0) for r in cell if "post_stop_accepted_actions" in r]
            causes = collections.Counter(r.get("stop_cause") for r in done)
            pushes = sum(r.get("push_outcome") == "PUSH_ACCEPTED" for r in done)
            pd = summarize([r.get("push_delay_s") for r in done])
            part = fault.startswith("partition")
            out.append("| {} | {} | {} / {} | {}, {} | {} | {} | {} | {}/{} | {} | {} | {} | {} |".format(
                link, fault, len(done), len(cell), sum(post), max(post, default=0),
                sum(r.get("exec_spawns_after_bump", 0) for r in done),
                mmm(summarize([r.get("quiescence_s") for r in done])),
                ", ".join(f"{k} {v}" for k, v in causes.most_common()), pushes, len(done),
                f"{f(pd['median'], 4)} / {f(pd['max'], 4)}" if pd["n"] else "n/a",
                f"{sum(bool(r.get('stopped_before_heal')) for r in done)}/{len(done)}" if part else "—",
                f"{sum(r.get('reconnect_outcome') == 'STALE' for r in done)}/{len(done)}" if part else "—",
                sum(r.get("post_heal_accepted_actions", 0) for r in done) if part else "—"))
    return "\n".join(out)


def lease_table(rows):
    """Lease age at the executor's own stop, for the cells where it stopped on lease expiry."""
    out = ["| Fault | n (lease-expiry stops) | Lease age at stop s (median / p99 / max) | Over 1.485 s lease + 0.42 s bound |",
           "|---|---|---|---|"]
    for fault in FAULTS:
        ages = [r["lease_age_at_stop_s"] for r in rows if r.get("arm") == "single" and r.get("fault") == fault
                and r.get("complete") and r.get("stop_cause") == "lease-expiry" and r.get("lease_age_at_stop_s") is not None]
        if ages:
            s = summarize(ages)
            out.append(f"| {fault} | {len(ages)} | {mmm(s)} | {sum(a > 1.485 + 0.42 for a in ages)} |")
    return "\n".join(out)


def span_table(rows):
    out = ["| Condition | n complete / rows | Post-stop accepted (sum) | /stop round trip s (median / max) "
           "| Healthy-host push delay s (median / max) | Unrelated /decide latency during stop s (median / max) "
           "| Cut hosts stopped by | Reconnect STALE (cut hosts) |",
           "|---|---|---|---|---|---|---|---|"]
    cells = collections.defaultdict(list)
    for r in rows:
        if r.get("arm") == "span":
            cells[r["fault"]].append(r)
    for cond, cell in cells.items():
        done = [r for r in cell if r.get("complete")]
        healthy = [h["push_delay_s"] for r in done for l, h in r["hosts"].items()
                   if l not in r["cut"] and h.get("push_delay_s") is not None]
        rtt = summarize([r["stop_rtt_s"] for r in done])
        hs = summarize(healthy)
        probe_med = summarize([r["probe_latency_s"]["median"] for r in done if r["probe_latency_s"]["n"]])
        probe_max = summarize([r.get("probe_max_s") for r in done])
        causes = collections.Counter(h.get("stop_cause") for r in done for l, h in r["hosts"].items() if l in r["cut"])
        stale = sum(h.get("reconnect_outcome") == "STALE" for r in done for l, h in r["hosts"].items() if l in r["cut"])
        ncut = sum(len(r["cut"]) for r in done)
        out.append(f"| {cond} | {len(done)} / {len(cell)} | {sum(r.get('post_stop_accepted_actions', 0) for r in cell)} "
                   f"| {f(rtt['median'])} / {f(rtt['max'])} | {f(hs['median'], 4)} / {f(hs['max'], 4)} "
                   f"| {f(probe_med['median'], 4)} / {f(probe_max['max'], 4)} "
                   f"| {', '.join(f'{k} {v}' for k, v in causes.most_common()) or '—'} | {stale}/{ncut} |")
    return "\n".join(out)


def mac_comparison(rows):
    mac = [json.loads(x) for x in MAC.read_text().splitlines() if x.strip()]
    mac = [r for r in mac if r.get("trial") is not None]
    out = ["| Link | Fault | Mac: complete / post-stop accepted / hound s median | yardang: complete / post-stop accepted / quiescence s median |",
           "|---|---|---|---|"]
    for link in ("tb5", "tb-hop", "gbe", "tailnet"):
        for fault in ("none", "latency", "drop", "partition-heal"):
            m = [r for r in mac if r["link"] == link and r["fault"] == fault]
            y = [r for r in rows if r.get("arm") == "single" and r["link"] == link and r["fault"] == fault]
            mc = [r for r in m if r.get("complete")]
            yc = [r for r in y if r.get("complete")]
            out.append(f"| {link} | {fault} | {len(mc)}/{len(m)} / {sum(r.get('post_stop_accepted_actions', 0) for r in m)} / "
                       f"{f(summarize([r.get('hound_completion_s') for r in mc])['median'], 4)} | "
                       f"{len(yc)}/{len(y)} / {sum(r.get('post_stop_accepted_actions', 0) for r in y)} / "
                       f"{f(summarize([r.get('quiescence_s') for r in yc])['median'], 4)} |")
    return "\n".join(out)


def main(paths):
    for path in paths:
        rows = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
        print(f"## {Path(path).name}\n")
        if any(r.get("arm") == "single" for r in rows):
            print(single_table(rows) + "\n")
            print(lease_table(rows) + "\n")
            print(mac_comparison(rows) + "\n")
        if any(r.get("arm") == "span" for r in rows):
            print(span_table(rows) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
