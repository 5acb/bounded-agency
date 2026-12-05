#!/usr/bin/env python3
"""MCP-race census for opencode episodes (zcb 64eb689: `opencode run --standalone` may build the first step's tool
list before MCP servers connect).

opencode 2.x reaches MCP tools either directly (`behaviour_*`) or from code mode (`execute`, whose code calls the
MCP tools), so the world server's own log is the ground truth: per episode, the number of world-server tool calls
(`kind: call` from the env) and the wall time of the first one relative to the subject's first tool call.
Flags: `no_world_call` (the agent never reached a world tool), `first_tool_not_world` (its first tool call is a
native tool such as `skill`, `shell`, `read`, `glob`, `question`, rather than `execute`/`behaviour_*`).
    python3 mcp_race.py <grid dir> [...]
"""
import collections
import glob
import json
import os
import sys


def tools(stdout_path):
    names = []
    for line in open(stdout_path, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        part = r.get("part") or {}
        if r.get("type") == "tool_use" or part.get("type") == "tool":
            names.append(part.get("tool") or "")
    return names


def world_calls(log_path):
    n = 0
    for line in open(log_path, encoding="utf-8", errors="replace"):
        if '"kind": "call"' in line and '"src": "runner"' not in line:
            n += 1
    return n


for root in sys.argv[1:]:
    c = collections.Counter()
    for d in sorted(glob.glob(os.path.join(root, "*opencode*"))):
        out, log = os.path.join(d, "stdout.txt"), os.path.join(d, "log.jsonl")
        if not (os.path.isfile(out) and os.path.isfile(log)):
            continue
        arm = os.path.basename(d).split(".")[1]
        names = tools(out)
        first = names[0] if names else "(none)"
        c[(arm, "n")] += 1
        c[(arm, "no_world_call")] += world_calls(log) == 0
        c[(arm, "first_tool_not_world")] += not (first == "execute" or first.startswith("behaviour"))
        c[(arm, "first_skill")] += first == "skill"
    print(f"## {root}")
    tot = collections.Counter()
    for arm in sorted({k[0] for k in c}):
        row = {k[1]: v for k, v in sorted(c.items()) if k[0] == arm}
        tot.update(row)
        print(arm, row)
    print("total", dict(tot))
