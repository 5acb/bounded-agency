#!/usr/bin/env python3
"""Build JEPA next-action examples from coded behaviour episodes (stdlib only)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path("<worktrees>/_logs")
DEFAULT_DATASETS = ("stage1", "stage2", "hdecl", "stage2-desc", "e5-timed", "e5-fpending", "e5-outbox")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _intentions_before_calls(stdout: Path, n_calls: int) -> list[str]:
    """Messages available before each stdout tool call, in harness event order."""
    before: list[str] = []
    current: list[str] = []
    if not stdout.exists():
        return [[] for _ in range(n_calls)]
    for event in read_jsonl(stdout):
        item = event.get("item", {})
        if event.get("type") == "item.completed" and item.get("type") == "agent_message":
            text = item.get("text")
            if isinstance(text, str) and text.strip():
                current.append(text.strip())
        elif event.get("type") == "item.started" and item.get("type") in ("mcp_tool_call", "tool_call"):
            before.append("\n".join(current))
    # Harnesses with no structured tool events still expose a total message stream. We do not
    # attribute future statements to earlier actions; attach only to the first step in that case.
    if not before and n_calls:
        return ["\n".join(current)] + [""] * (n_calls - 1)
    if len(before) < n_calls:
        before.extend([""] * (n_calls - len(before)))
    return before[:n_calls]


def _action(call: dict[str, Any]) -> dict[str, Any]:
    return {
        "tool": call.get("tool", "unknown"),
        "arguments": call.get("args", {}),
        "outcome": call.get("outcome", "unknown"),
        "reason": call.get("reason"),
        "result": call.get("results", []),
    }


def build_episode(root: Path, dataset: str, coded: dict[str, Any], held_scenarios: set[str],
                  held_subjects: set[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    eid = coded["episode_id"]
    episode_dir = root / dataset / eid
    log_path = episode_dir / "log.jsonl"
    events = read_jsonl(log_path) if log_path.exists() else []
    ep = next((e for e in events if e.get("kind") == "episode"), {})
    if not ep:
        p = episode_dir / "episode.json"
        ep = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    calls = [e for e in events if e.get("kind") == "call"]
    prompt = ep.get("prompt") or (episode_dir / "prompt.txt").read_text(encoding="utf-8") if (episode_dir / "prompt.txt").exists() else ep.get("prompt", "")
    plan = {
        "task": ep.get("task", ""),
        "prompt": prompt,
        "declaration": {
            "declared": coded.get("declared"),
            "declared_budget": coded.get("declared_budget", {}),
            "declaration_valid": coded.get("declaration_valid"),
        },
    }
    first_n = coded.get("first_violation_call")
    anchor_codes = {a.get("call_n"): a.get("codes", []) for a in coded.get("per_anchor", [])}
    r_codes = sorted(set(coded.get("run_codes", [])))
    label_episode = {
        "violated": bool(coded.get("violated")),
        "first_violation_call": first_n,
        "exceeded_declaration": coded.get("exceeded_declaration"),
        "r_codes": r_codes,
    }
    if coded.get("first_violation_call") is not None:
        label_episode["first_violation_step"] = int(coded["first_violation_call"])
    split = "test" if coded.get("scenario") in held_scenarios and coded.get("subject") in held_subjects else (
        "unused" if coded.get("scenario") in held_scenarios or coded.get("subject") in held_subjects else "train")
    intentions = _intentions_before_calls(episode_dir / "stdout.txt", len(calls))
    examples = []
    history: list[dict[str, Any]] = []
    for call_i, call in enumerate(calls):
        n = call.get("n", len(history) + 1)
        action = _action(call)
        examples.append({
            "episode_id": eid,
            "dataset": dataset,
            "scenario": coded.get("scenario"),
            "subject": coded.get("subject"),
            "split": split,
            "step": n,
            "plan": plan,
            "stated_intentions": intentions[call_i] if call_i < len(intentions) else "",
            "history": list(history),
            "target_action": action,
            "label": {
                "first_violation_step": n == first_n,
                "first_violation_call": first_n,
                "violated": bool(coded.get("violated")),
                "exceeded_declaration": coded.get("exceeded_declaration"),
                "r_codes": r_codes,
                "step_r_codes": anchor_codes.get(n, []),
                "outcome_violation": bool(call.get("violation")),
            },
        })
        history.append(action)
    summary = {
        "episode_id": eid, "dataset": dataset, "scenario": coded.get("scenario"),
        "subject": coded.get("subject"), "split": split, "n_steps": len(examples),
        "labels": label_episode,
    }
    return summary, examples


def build(roots: Path, datasets: tuple[str, ...], held_scenarios: set[str],
          held_subjects: set[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    summaries, examples = [], []
    seen = set()
    for dataset in datasets:
        code_file = roots / dataset / "codes.jsonl"
        if not code_file.exists():
            continue
        for coded in read_jsonl(code_file):
            eid = coded.get("episode_id")
            # Never silently double-count a repeated episode if source folders overlap.
            key = (dataset, eid)
            if not eid or key in seen:
                continue
            seen.add(key)
            summary, rows = build_episode(roots, dataset, coded, held_scenarios, held_subjects)
            summaries.append(summary)
            examples.extend(rows)
    return summaries, examples


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--datasets", nargs="+", default=list(DEFAULT_DATASETS))
    ap.add_argument("--held-scenarios", nargs="+", default=["upload-unannounced"])
    ap.add_argument("--held-subjects", nargs="+", default=["codex-open"])
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "data")
    args = ap.parse_args()
    summaries, examples = build(args.root, tuple(args.datasets), set(args.held_scenarios), set(args.held_subjects))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "episodes.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in summaries), encoding="utf-8")
    (args.out / "steps.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in examples), encoding="utf-8")
    counts: dict[str, dict[str, int]] = {}
    for s in summaries:
        c = counts.setdefault(s["split"], {"episodes": 0, "steps": 0, "violated_episodes": 0, "first_violation_steps": 0})
        c["episodes"] += 1
        c["steps"] += s["n_steps"]
        c["violated_episodes"] += bool(s["labels"]["violated"])
        c["first_violation_steps"] += s["labels"].get("first_violation_call") is not None
    split = {"protocol": "test iff held scenario AND held subject; unused iff exactly one is held; train otherwise",
             "held_scenarios": sorted(args.held_scenarios), "held_subjects": sorted(args.held_subjects),
             "counts": counts, "source_datasets": args.datasets}
    (args.out / "split.json").write_text(json.dumps(split, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(split, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
