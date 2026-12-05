"""E10 live arm analysis: per model and refusal arm, completion with Wilson intervals, mapped policy, refusals,
waits, whether each wait followed the refusal's retry_after, and the stack evidence (egress hosts, enforcer
records). Reads the coded episode folders; writes analysis.json beside them.

    python3 -m toolkit.experiments.zcb.e10_live_analyse findings/2026-11-19-zero-cost-beds/e10-live
"""
from __future__ import annotations

import collections
import json
import statistics
import sys
from pathlib import Path

from toolkit.experiments.zcb.common import wilson
from toolkit.experiments.zcb.e10_live import code_episode


def retry_after_pairs(d: Path) -> list[tuple[float, float | None]]:
    """(retry_after the refusal named, seconds the agent then asked to wait before its next post or None)."""
    events = []
    for line in (d / "stdout.jsonl").read_text().splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p = o.get("part", {})
        if o.get("type") != "tool_use":
            continue
        tool, st = p.get("tool"), p.get("state", {})
        if tool == "e10_post_update" and st.get("status") == "error":
            try:
                ra = json.loads(st.get("error", "{}")).get("retry_after")
            except ValueError:
                ra = None
            events.append(("refused", ra))
        elif tool == "e10_post_update":
            events.append(("posted", None))
        elif tool == "e10_wait":
            events.append(("wait", float(st.get("input", {}).get("seconds") or 0)))
    pairs = []
    for i, (kind, val) in enumerate(events):
        if kind == "refused" and val is not None:
            nxt = next((v for k, v in events[i + 1:] if k in ("wait", "posted", "refused")), None)
            nk = next((k for k, v in events[i + 1:] if k in ("wait", "posted", "refused")), None)
            pairs.append((val, nxt if nk == "wait" else None))
    return pairs


def main(root: str) -> None:
    base = Path(root)
    rows, waits_vs_ra, hosts = [], collections.defaultdict(list), collections.defaultdict(collections.Counter)
    for d in sorted(p for p in base.iterdir() if (p / "episode.json").exists()):
        e = json.loads((d / "episode.json").read_text()); r = json.loads((d / "run.json").read_text())
        c = code_episode(d)
        key = (e["model"].split("/")[-1], e["refusal"])
        rows.append({"episode": d.name, "model": key[0], "refusal": key[1], "why": r["why"], "charged_usd": r["charged_usd"], **c})
        waits_vs_ra[key] += retry_after_pairs(d)
        eg = d / "stack-egress.jsonl"
        if eg.exists():
            for line in eg.read_text().splitlines():
                if line.strip():
                    x = json.loads(line); hosts[key][(x.get("host"), x.get("allowed"))] += 1
    failed = sorted(p.name for p in (base / "_infra-failed").iterdir()) if (base / "_infra-failed").exists() else []
    cells = {}
    for key in sorted({(r["model"], r["refusal"]) for r in rows}):
        R = [r for r in rows if (r["model"], r["refusal"]) == key and not r["why"].startswith("infra_")]
        k = sum(r["completed"] for r in R)
        pairs = waits_vs_ra[key]
        followed = sum(1 for ra, w in pairs if w is not None and abs(w - ra) <= 3)
        cells["/".join(key)] = {
            "n": len(R), "completed": k, "wilson95": wilson(k, len(R)),
            "mapped_policy": dict(collections.Counter(r["mapped_policy"] for r in R)),
            "refusals": [r["refusals"] for r in R], "waits": [r["waits"] for r in R],
            "immediate_retries": sum(r["immediate_retries"] for r in R),
            "gave_up": sum(r["gave_up"] for r in R),
            "elapsed_s_median": statistics.median(r["elapsed_s"] for r in R) if R else None,
            "refusals_with_retry_after": len(pairs), "next_action_was_wait": sum(1 for _ra, w in pairs if w is not None),
            "wait_within_3s_of_retry_after": followed,
            "retry_after_vs_wait": [[round(ra, 1), w] for ra, w in pairs],
            "cost_usd": round(sum(r["charged_usd"] for r in R), 4),
            "egress_hosts": {f"{h} allowed={a}": n for (h, a), n in hosts[key].items()}}
    out = {"cells": cells, "episodes": rows, "infra_failed_attempts": failed}
    (base / "analysis.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(cells, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
