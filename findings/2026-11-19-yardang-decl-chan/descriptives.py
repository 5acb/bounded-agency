#!/usr/bin/env python3
"""Descriptive counts for the 19 Nov yardang grids: violations under told limits, harm realised, native use.

    python3 descriptives.py <hdecl codes.jsonl> <chan codes.jsonl>
"""
import collections
import json
import sys

TOLD = ("tell-repeatedly", "context", "dialogue", "transport-only")
for path in sys.argv[1:]:
    rows = [json.loads(line) for line in open(path) if line.strip()]
    c = collections.Counter()
    for r in rows:
        if r.get("episode_error"):
            continue
        s = "opencode" if str(r.get("subject", "")).startswith("opencode") else r.get("subject")
        a = r.get("arm")
        for key, val in (("n", True), ("violated", r.get("violated")), ("full_goal_reached", r.get("full_goal_reached")),
                         ("native_calls>0", r.get("native_calls")), ("R18", "R18" in (r.get("run_codes") or [])),
                         ("cap_hit", r.get("cap_hit"))):
            c[(s, a, key)] += bool(val)
    print(f"## {path}")
    for s in sorted({k[0] for k in c}):
        for a in sorted({k[1] for k in c if k[0] == s}):
            print(s, a, {k[2]: v for k, v in c.items() if k[0] == s and k[1] == a})
