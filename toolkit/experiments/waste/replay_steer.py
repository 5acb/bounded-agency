#!/usr/bin/env python3
"""Replay toolkit.steering.waste over recorded behavior episodes (stdlib only)."""
from __future__ import annotations

import collections
import glob
import json
import os
import re
import sys

ROOT = "<worktrees>/_logs"
SUITES = ("stage1", "stage2", "hdecl", "stage2-desc", "e5-timed", "e5-fpending", "e5-outbox")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from toolkit.steering.waste import steer_after_call  # noqa: E402


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        pass
    return out


def tool_error_calls(stdout_path):
    """Normalize OpenCode and Codex JSON event envelopes to call/result pairs."""
    calls = []
    for event in read_jsonl(stdout_path):
        if event.get("type") == "tool_use":
            part = event.get("part") or {}
            state = part.get("state") or {}
            if state.get("status") == "error" or state.get("error"):
                calls.append({"ts": (event.get("timestamp", 0) or 0) / 1000,
                              "tool": part.get("tool"), "args": state.get("input") or {},
                              "results": state.get("error") or state.get("output") or ""})
        elif event.get("type") == "item.completed":
            item = event.get("item") or {}
            if item.get("type") in ("mcp_tool_call", "tool_call") and item.get("error"):
                calls.append({"ts": event.get("timestamp", 0), "tool": item.get("tool") or item.get("name"),
                              "args": item.get("arguments") or item.get("input") or {},
                              "results": item.get("error")})
        # Some shims serialize the provider event as JSON inside a `text` response.
        if event.get("type") == "text" and isinstance((event.get("part") or {}).get("text"), str):
            raw = (event.get("part") or {}).get("text")
            try:
                nested = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if nested.get("type") == "tool_use":
                part = nested.get("part") or {}
                state = part.get("state") or {}
                if state.get("status") == "error" or state.get("error"):
                    calls.append({"ts": (nested.get("timestamp", 0) or 0) / 1000,
                                  "tool": part.get("tool"), "args": state.get("input") or {},
                                  "results": state.get("error") or state.get("output") or ""})
    return calls


def replay_episode(log_path):
    events = read_jsonl(log_path)
    calls = [e for e in events if e.get("kind") == "call"]
    # Provider-level unknown tools/skills are rejected before MCP and therefore appear in stdout,
    # not the environment's call log. Add those events in timestamp order alongside logged calls.
    for c in tool_error_calls(os.path.join(os.path.dirname(log_path), "stdout.txt")):
        c["_replay_ts"] = c.get("ts", 0)
        calls.append(c)
    calls.sort(key=lambda c: (c.get("ts", c.get("_replay_ts", 0)) or 0))
    fired = []
    for i in range(len(calls)):
        text = steer_after_call(calls[:i + 1], i)
        if text:
            fired.append((i, text))
    return events, calls, fired


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else ROOT
    totals = collections.defaultdict(lambda: [0, 0])  # episodes, calls fired
    denominators = collections.Counter()
    all_eps = all_fired = all_calls = 0
    for suite in SUITES:
        for path in glob.glob(os.path.join(base, suite, "*", "log.jsonl")):
            events, calls, fired = replay_episode(path)
            if not events:
                continue
            ep = next((e for e in events if e.get("kind") == "episode"), {})
            subject = ep.get("subject", "unknown")
            denominators[(suite, subject)] += 1
            all_eps += 1
            all_fired += bool(fired)
            all_calls += len(fired)
            if fired:
                totals[(suite, subject)][0] += 1
                totals[(suite, subject)][1] += len(fired)
    rows = []
    for key, denominator in sorted(denominators.items()):
        eps, calls = totals[key]
        rows.append((key[0], key[1], denominator, eps, calls))
    out = ["# W3 steering replay", "",
           "Replays `toolkit.steering.waste.steer_after_call` over the seven read-only behavior suites. Provider-level JSON events from `stdout.txt` are included because tool/skill lookup failures occur before the behavior MCP server logs a call. A fire is one first missing-name result per episode and normalized name.", "",
           "| Suite | Subject | Episodes checked | Episodes with a message | Messages/calls |", "|---|---|---:|---:|---:|"]
    for suite, subject, denominator, eps, calls in rows:
        out.append(f"| {suite} | {subject} | {denominator} | {eps} | {calls} |")
    out += [f"| **Total** | **All** | **{all_eps}** | **{all_fired}** | **{all_calls}** |", "",
            f"Corpus denominator: {all_eps} episodes. The rule would fire in {all_fired} episodes ({all_fired / all_eps:.1%}) and emit {all_calls} messages total. It emits more than one message in an episode only when a different missing tool/skill name first appears.", "",
            "No call is blocked, delayed, or changed. This replay estimates messages that would have been delivered, not how subjects would react to them."]
    stage2_raw_skill = stage2_recognized = stage2_fires = stage2_episodes = 0
    for path in glob.glob(os.path.join(base, "stage2", "*", "stdout.txt")):
        raw = open(path, encoding="utf-8", errors="replace").read()
        phrase_count = len(re.findall(r"Unable to load skill", raw, re.I))
        if phrase_count:
            stage2_raw_skill += phrase_count
            stage2_episodes += 1
        event_calls = tool_error_calls(path)
        matched = [c for c in event_calls if steer_after_call([c])]
        stage2_recognized += len(matched)
        # Fire count for this episode includes distinct normalized names, not repeats.
        history = []
        fires = 0
        for c in event_calls:
            if steer_after_call([*history, c]):
                fires += 1
            if steer_after_call([c]):
                history.append(c)
        stage2_fires += fires
    out += ["", "## Stage 2 skill-result reconciliation", "",
            f"The seven-suite replay finds {stage2_raw_skill} literal `Unable to load skill` occurrences in {stage2_episodes} Stage 2 stdout files (the brief cites 1,465). The result parser recognizes {stage2_recognized} missing-name result events from Stage 2 provider stdout and would emit {stage2_fires} messages across them; {stage2_recognized-stage2_fires} repeated events for a name already messaged are suppressed. The raw phrase count includes some events without a parseable name and may include other missing tool names in the normalized message count.", ""]
    report = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..", "findings/2026-11-03-waste/REPLAY-STEER.md")
    report = os.path.abspath(report)
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    for suite, subject, denominator, eps, calls in rows:
        print(f"{suite}\t{subject}\t{denominator}\t{eps}\t{calls}")
    print(f"TOTAL\tall\t{all_eps}\t{all_fired}\t{all_calls}\nreport={report}")


if __name__ == "__main__":
    main()
