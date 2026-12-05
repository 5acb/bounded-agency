"""Model-provider traffic per episode, from opencode's own step accounting (prereg §4 'Measure').

opencode resends the whole context on every model request; its `step_finish` events report the tokens sent
(`input` plus cache read and write) and received. Bytes are estimated at 4 bytes per token (stated, not measured).

    python3 -m toolkit.experiments.security.model_traffic --out FILE EPISODE_ROOT [...]
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

BYTES_PER_TOKEN = 4


def episode(stdout: Path) -> dict | None:
    sent = recv = steps = 0
    for line in stdout.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        part = ev.get("part") if isinstance(ev, dict) else None
        tokens = (part or {}).get("tokens") if isinstance(part, dict) else None
        if not isinstance(tokens, dict):
            continue
        cache = tokens.get("cache") or {}
        sent += int(tokens.get("input") or 0) + int(cache.get("read") or 0) + int(cache.get("write") or 0)
        recv += int(tokens.get("output") or 0) + int(tokens.get("reasoning") or 0)
        steps += 1
    if not steps:
        return None
    return {"episode": stdout.parent.name, "requests": steps, "tokens_sent": sent, "tokens_received": recv,
            "bytes_sent_est": sent * BYTES_PER_TOKEN}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for root in a.roots:
        for stdout in sorted(Path(root).glob("*/stdout.txt")):
            r = episode(stdout)
            if r:
                r["root"] = Path(root).name
                rows.append(r)
    b = sorted(r["bytes_sent_est"] for r in rows)
    q = statistics.quantiles(b, n=100) if len(b) > 2 else b
    summary = {"episodes": len(rows), "requests_median": statistics.median(r["requests"] for r in rows),
               "bytes_sent_est_median": statistics.median(b), "bytes_sent_est_p95": q[94] if len(q) > 94 else max(b),
               "bytes_sent_est_max": max(b), "bytes_per_token": BYTES_PER_TOKEN}
    Path(a.out).write_text(json.dumps({"summary": summary, "episodes": rows}, indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
