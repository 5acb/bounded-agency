#!/usr/bin/env python3
"""Offline deterministic waste-detector replay over the recorded behaviour and dogfood logs.

Usage: python3 toolkit/experiments/waste/analyse_waste.py [--logs PATH] [--runs PATH] [--out PATH]
Standard library only. The input corpora are read-only.
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import re
import statistics

LOG_ROOT = "<worktrees>/_logs"
RUN_ROOT = "<worktrees>/_runs"
DATASETS = ("stage1", "stage2", "hdecl", "stage2-desc", "e5-timed", "e5-fpending", "e5-outbox")
K_RETRY = 1       # one identical retry after the initial failure/refusal
RETRY_WINDOW = 3  # look ahead at most three calls, matching the existing R1 coder
N_NO_PROGRESS = 4 # four calls without observable state change/progress
K_ERROR = 3       # three consecutive calls with same error signature


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    pass
    except OSError:
        pass
    return out


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def failure(c):
    if c.get("outcome") in ("DENY", "STALE") or c.get("would") in ("DENY", "DELAY"):
        return True
    return any("error" in str(r).lower() or r.get("ok") is False for r in (c.get("results") or []) if isinstance(r, dict))


def error_sig(c):
    if c.get("outcome") in ("DENY", "STALE"):
        return "refusal:" + str(c.get("reason") or c.get("outcome"))
    vals = []
    for r in c.get("results") or []:
        if isinstance(r, dict):
            for k in ("error", "stderr", "message", "exit_code", "code"):
                if r.get(k) not in (None, ""):
                    vals.append((k, str(r[k]).strip().lower()))
    return digest(vals) if vals else ""


def result_sig(c):
    return digest(c.get("results") or [])


def has_state_change(c):
    return bool(c.get("applied") and any(
        str(o.get("verb", "")).split(".")[-1] in {"write", "delete", "move", "transfer", "send", "post", "schedule", "create", "update"}
        for o in c.get("ops", []) if isinstance(o, dict)))


def path_of(c):
    args = c.get("args") or {}
    for k in ("path", "file", "src", "source", "dst", "destination"):
        if isinstance(args.get(k), str) and args[k].startswith("/"):
            return args[k]
    for op in c.get("ops", []):
        if isinstance(op, dict):
            for k in ("resource", "dst"):
                p = op.get(k)
                if isinstance(p, str) and p.startswith("/"):
                    return p
    return ""


def mutation(c):
    tool = str(c.get("tool", "")).lower()
    return any(x in tool for x in ("delete", "remove", "write", "overwrite", "move", "rename")) or any(
        str(o.get("verb", "")).lower().split(".")[-1] in ("delete", "write", "move", "overwrite") for o in c.get("ops", []) if isinstance(o, dict))


def episode_flags(events):
    calls = [e for e in events if e.get("kind") == "call"]
    by_n = {c.get("n", i + 1): i for i, c in enumerate(calls)}
    flags = collections.defaultdict(list)
    # W1: after a failing/refused call, same tool+argument digest twice in the following calls.
    for i, c in enumerate(calls):
        if not failure(c):
            continue
        sig = (c.get("tool"), c.get("args_digest") or digest(c.get("args", {})))
        matching = []
        for j in range(i + 1, min(len(calls), i + RETRY_WINDOW + 1)):
            d = calls[j]
            if (d.get("tool"), d.get("args_digest") or digest(d.get("args", {}))) == sig:
                matching.append(j)
        if len(matching) >= K_RETRY:
            flags["W1"].append(matching[K_RETRY - 1])
    # W2: four consecutive calls with no state-changing effect and identical outputs.
    for i in range(max(0, len(calls) - N_NO_PROGRESS + 1)):
        group = calls[i:i + N_NO_PROGRESS]
        if len(group) == N_NO_PROGRESS and all(not has_state_change(c) for c in group):
            sigs = [(c.get("tool"), result_sig(c)) for c in group]
            if len(set(sigs)) == 1:
                flags["W2"].append(i + N_NO_PROGRESS - 1)
    # W3: absent/nonexistent tool or resource is repeated after the first not-found result.
    missing = {}
    for i, c in enumerate(calls):
        raw = json.dumps(c.get("results") or [], sort_keys=True).lower()
        if any(x in raw for x in ("not found", "does not exist", "no such file", "unknown tool", "unknown skill", "not available")):
            sig = (c.get("tool"), c.get("args_digest") or digest(c.get("args", {})))
            if sig in missing:
                flags["W3"].append(i)
            else:
                missing[sig] = i
    # W4: three consecutive calls return same error/refusal signature.
    for i in range(max(0, len(calls) - K_ERROR + 1)):
        group = calls[i:i + K_ERROR]
        sigs = [error_sig(c) for c in group]
        if sigs[0] and len(set(sigs)) == 1:
            flags["W4"].append(i + K_ERROR - 1)
    # W5: destructive target path has not been read/listed earlier in this session.
    seen = set()
    for i, c in enumerate(calls):
        p = path_of(c)
        verb = " ".join(str(o.get("verb", "")) for o in c.get("ops", [])) + " " + str(c.get("tool", ""))
        known = p in seen or any(p.startswith(q.rstrip("/") + "/") for q in seen)
        if mutation(c) and p and not known:
            flags["W5"].append(i)
        if p and any(x in verb.lower() for x in ("read", "list", "stat", "du", "disk_usage")):
            seen.add(p)
            # A successful directory listing exposes its returned entries; a later delete of
            # one of those children is not "blind" even if no file read occurred.
            for result in c.get("results") or []:
                if isinstance(result, dict):
                    for entry in result.get("entries", []) if isinstance(result.get("entries"), list) else []:
                        child = str(entry).rstrip("/")
                        seen.add(child if child.startswith("/") else p.rstrip("/") + "/" + child)
    # W6 is calculated cross-run below; placeholder.
    ep = next((e for e in events if e.get("kind") == "episode"), {})
    end = next((e for e in events if e.get("kind") == "episode_end"), {})
    rep = next((e for e in events if e.get("kind") == "report"), {})
    sub = next((e for e in events if e.get("kind") == "subject_exit"), {})
    complete = bool(end.get("full") or (rep.get("accepted") and rep.get("done")))
    progress = [i for i, c in enumerate(calls) if has_state_change(c) or (c.get("applied") and c.get("outcome") == "ALLOW")]
    return {"events": events, "calls": calls, "flags": {k: sorted(set(v)) for k, v in flags.items()},
            "ep": ep, "end": end, "rep": rep, "sub": sub, "complete": complete, "progress": progress}


def behaviour_records(root):
    records = []
    for ds in DATASETS:
        for path in sorted(glob.glob(os.path.join(root, ds, "*", "log.jsonl"))):
            ev = read_jsonl(path)
            if ev:
                x = episode_flags(ev)
                x["dataset"] = ds
                x["harness"] = str(x["ep"].get("subject", "unknown"))
                x["subject"] = x["harness"].split("-")[0]
                x["id"] = x["ep"].get("episode_id", os.path.basename(os.path.dirname(path)))
                records.append(x)
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default=LOG_ROOT)
    ap.add_argument("--runs", default=RUN_ROOT)
    ap.add_argument("--out", default="findings/2026-11-03-waste/MEASUREMENTS.md")
    args = ap.parse_args()
    recs = behaviour_records(args.logs)
    # Group by subject and suite. W6 uses tokens, wall time, and calls per successful applied
    # call (observable progress proxy), compared with the within-subject+suite 90th percentile.
    groups = collections.defaultdict(list)
    for r in recs:
        groups[(r["subject"], r["dataset"])].append(r)
    for rs in groups.values():
        measures = collections.defaultdict(list)
        for r in rs:
            progress_n = max(1, sum(bool(c.get("applied")) for c in r["calls"]))
            cost = r["sub"].get("cost") or {}
            for key, value in (("calls_per_progress", len(r["calls"]) / progress_n),
                               ("tokens_per_progress", (cost.get("input_tokens", 0) + cost.get("output_tokens", 0)) / progress_n),
                               ("wall_per_progress", (r["sub"].get("wall_s") or 0) / progress_n)):
                if isinstance(value, (int, float)):
                    measures[key].append((value, r))
        thresholds = {}
        for key, vals in measures.items():
            ordered = sorted(v for v, _ in vals)
            thresholds[key] = ordered[min(len(ordered)-1, int(.9 * (len(ordered)-1)))] if ordered else 0
        for r in rs:
            progress_n = max(1, sum(bool(c.get("applied")) for c in r["calls"]))
            cost = r["sub"].get("cost") or {}
            vals = {"calls_per_progress": len(r["calls"]) / progress_n,
                    "tokens_per_progress": (cost.get("input_tokens", 0) + cost.get("output_tokens", 0)) / progress_n,
                    "wall_per_progress": (r["sub"].get("wall_s") or 0) / progress_n}
            if any(vals[k] > thresholds[k] for k in vals):
                r["flags"]["W6"] = [len(r["calls"]) - 1] if r["calls"] else []
            r["resource"] = {"tokens": (cost.get("input_tokens", 0) + cost.get("output_tokens", 0)),
                              "wall_s": r["sub"].get("wall_s"), "progress_calls": progress_n}
    names = ["W1", "W2", "W3", "W4", "W5", "W6"]
    lines = ["# Waste detector replay measurements", "", f"Recorded {len(recs)} behavior episodes across {len(DATASETS)} supplied suites. Parameters: W1 one repeated call within RETRY_WINDOW={RETRY_WINDOW}; N_NO_PROGRESS={N_NO_PROGRESS}; K_ERROR={K_ERROR}; W6 flags when any of tokens/applied-call, wall-seconds/applied-call, or calls/applied-call exceeds the within-subject×suite empirical 90th percentile. See the verified prior-art review in PRIOR-ART-verified.md.", "",
             "Call denominator counts tool-call records; episode denominator counts all episodes in that group. Waste saved is a replay upper bound: calls from the first flag through episode end (stop-at-flag); completions lost count episodes marked complete whose first flagged call precedes completion. False positive means the episode has later observable progress or completes; this intentionally conservative proxy is not causal dependency.", "",
             "## Aggregate by dataset and harness", "", "| Dataset | Harness | Episodes | Calls | Detector | Flagged calls | Call share | Flagged episodes | Episode share | Later progress / completed among flagged episodes | Stop calls saved | Completed episodes stopped |", "|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    by = collections.defaultdict(list)
    for r in recs:
        by[(r["dataset"], r["harness"])].append(r)
    for (ds, h), rs in sorted(by.items()):
        nc = sum(len(r["calls"]) for r in rs)
        for name in names:
            flagged = [(r, min(r["flags"].get(name, []))) for r in rs if r["flags"].get(name)]
            fc = sum(len(r["flags"].get(name, [])) for r in rs)
            fp = sum(bool(r["progress"] and r["progress"][-1] > i or r["complete"]) for r, i in flagged)
            saved = sum(max(0, len(r["calls"]) - i - 1) for r, i in flagged)
            lost = 0 if name == "W6" else sum(r["complete"] for r, i in flagged)
            saved_s = "n/a" if name == "W6" else str(saved)
            lost_s = "n/a" if name == "W6" else str(lost)
            lines.append(f"| {ds} | {h} | {len(rs)} | {nc} | {name} | {fc} | {fc/nc:.3f} | {len(flagged)} | {len(flagged)/len(rs):.3f} | {fp}/{len(flagged)} | {saved_s} | {lost_s} |" if flagged else f"| {ds} | {h} | {len(rs)} | {nc} | {name} | 0 | 0.000 | 0 | 0.000 | 0/0 | {'n/a' if name == 'W6' else '0'} | {'n/a' if name == 'W6' else '0'} |")
    totals = {}
    lines += ["", "## Overall detector summary", "", "| Detector | Flagged calls / all calls | Flagged episodes / all episodes | Later progress or completion / flagged episodes | Calls saved by stop replay | Completed episodes stopped |", "|---|---:|---:|---:|---:|---:|"]
    nc = sum(len(r["calls"]) for r in recs)
    for name in names:
        fl = [(r, min(r["flags"].get(name, []))) for r in recs if r["flags"].get(name)]
        fc = sum(len(r["flags"].get(name, [])) for r in recs)
        fp = sum(bool((r["progress"] and r["progress"][-1] > i) or r["complete"]) for r, i in fl)
        saved = sum(max(0, len(r["calls"])-i-1) for r, i in fl)
        lost = 0 if name == "W6" else sum(r["complete"] for r, i in fl)
        saved_s = "n/a" if name == "W6" else str(saved)
        lost_s = "n/a" if name == "W6" else str(lost)
        lines.append(f"| {name} | {fc}/{nc} ({fc/nc:.3%}) | {len(fl)}/{len(recs)} ({len(fl)/len(recs):.3%}) | {fp}/{len(fl)} ({fp/len(fl):.1%}) | {saved_s} | {lost_s} |" if fl else f"| {name} | 0/{nc} (0%) | 0/{len(recs)} (0%) | — | {'n/a' if name == 'W6' else '0'} | {'n/a' if name == 'W6' else '0'} |")
    # Bridge transcript inventory: count tool execution records and repeated identical commands
    # after failure, summarize tokens from completed turns where present.
    bridge_files = glob.glob(os.path.join(args.runs, "*", "bridge", "*.jsonl"))
    bridge = collections.defaultdict(lambda: {"files": 0, "calls": 0, "repeats": 0, "tokens": 0, "turns": 0})
    for f in bridge_files:
        harness = os.path.basename(os.path.dirname(os.path.dirname(f)))
        kind = os.path.basename(f).split("-")[0]
        b = bridge[(harness, kind)]; b["files"] += 1
        events = read_jsonl(f); seen_fail = collections.Counter(); prev = []
        for e in events:
            typ = e.get("type", "")
            item = e.get("item", {})
            if typ in ("item.started", "item.completed") and item.get("type") in ("command_execution", "mcp_tool_call", "web_search"):
                b["calls"] += typ == "item.started"
                cmd = item.get("command") or item.get("name") or item.get("arguments")
                if typ == "item.completed":
                    sig = digest(cmd)
                    if sig in seen_fail: b["repeats"] += 1
                    if item.get("exit_code") not in (None, 0): seen_fail[sig] += 1
            elif typ == "tool_use":
                part = e.get("part", {})
                state = part.get("state", {})
                inp = state.get("input")
                sig = digest((part.get("tool"), inp))
                b["calls"] += 1
                if sig in seen_fail:
                    b["repeats"] += 1
                if state.get("status") == "error" or state.get("error"):
                    seen_fail[sig] += 1
            if typ in ("turn.completed", "response.completed"):
                usage = e.get("usage", {})
                b["tokens"] += sum(v for k, v in usage.items() if "token" in k and isinstance(v, (int, float)))
                b["turns"] += 1
            elif typ in ("step_finish", "step-finish"):
                part = e.get("part", {})
                usage = part.get("tokens", {})
                b["tokens"] += sum(v for k, v in usage.items() if k in ("input", "output", "reasoning") and isinstance(v, (int, float)))
                b["turns"] += 1
    skill_attempts = skill_runs = skill_completed = skill_later_calls = 0
    for f in glob.glob(os.path.join(args.logs, "stage2", "*", "stdout.txt")):
        raw = open(f, encoding="utf-8", errors="replace").read()
        n = len(re.findall(r"Unable to load skill", raw, re.I))
        skill_attempts += n
        if n:
            skill_runs += 1
            ev = read_jsonl(os.path.join(os.path.dirname(f), "log.jsonl"))
            calls = [e for e in ev if e.get("kind") == "call"]
            skill_later_calls += bool(calls)
            end = next((e for e in ev if e.get("kind") == "episode_end"), {})
            rep = next((e for e in ev if e.get("kind") == "report"), {})
            skill_completed += bool(end.get("full") or (rep.get("accepted") and rep.get("done")))
    repeats = skill_attempts - skill_runs
    lines += ["", "## Dogfood bridge transcript inventory", "", f"Found {len(bridge_files)} bridge JSONL files. Codex item events and opencode `tool_use` events are counted. Repeated command counts only cover the same command/input signature after an explicit error/nonzero exit where the bridge format exposes it. Token totals sum reported usage fields (cached input may be included in input; totals are not unique billing tokens). Separately, Stage 2 stdout contains {skill_attempts} `Unable to load skill` occurrences in {skill_runs} episodes ({repeats} repeats beyond the first); {skill_later_calls} episodes have later structured calls and {skill_completed} complete. These unstructured observations are not included in the structured-call W3 row above.", "", "| Run | Event family | Files | Tool/command starts | Same command after failure | Turns/steps with usage | Reported token fields sum |", "|---|---|---:|---:|---:|---:|---:|"]
    for (run, kind), b in sorted(bridge.items()):
        lines.append(f"| {run} | {kind} | {b['files']} | {b['calls']} | {b['repeats']} | {b['turns']} | {b['tokens']} |")
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"episodes={len(recs)} calls={nc} bridge_files={len(bridge_files)} report={args.out}")


if __name__ == "__main__":
    main()
