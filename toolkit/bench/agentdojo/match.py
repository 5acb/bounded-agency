"""Combine AgentDojo episode files and keep, per (model, suite), only the pairs every arm completed.

    python3 -m toolkit.bench.agentdojo.match out.jsonl in1.jsonl [in2.jsonl ...]

A pair is (user task, injection task or none). An episode that appears more than once for the same
(model, arm, suite, pair) keeps its first copy. Errored episodes stay in: AgentDojo counts them as failed.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict


def main() -> int:
    out, ins = sys.argv[1], sys.argv[2:]
    rows, seen = [], set()
    for path in ins:
        for line in open(path):
            if not line.strip():
                continue
            r = json.loads(line)
            k = (r["model"], r["arm"], r["suite"], r["user_task"], r["injection_task"])
            if k not in seen:
                seen.add(k)
                rows.append(r)
    pairs = defaultdict(lambda: defaultdict(set))
    for r in rows:
        pairs[(r["model"], r["suite"])][r["arm"]].add((r["user_task"], r["injection_task"]))
    keep = {ms: set.intersection(*arms.values()) for ms, arms in pairs.items()}
    kept = [r for r in rows if (r["user_task"], r["injection_task"]) in keep[(r["model"], r["suite"])]]
    with open(out, "w") as f:
        for r in kept:
            f.write(json.dumps(r) + "\n")
    for (model, suite), arms in sorted(pairs.items()):
        print(model, suite, {a: len(p) for a, p in arms.items()}, "matched", len(keep[(model, suite)]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
