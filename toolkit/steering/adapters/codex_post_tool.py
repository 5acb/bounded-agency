"""Codex 0.166 PostToolUse adapter; emits additional context and never a tool decision."""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, ROOT)
from toolkit.steering.waste import steer_after_call  # noqa: E402


def _read(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        pass
    return rows


def adapt(event: dict, state_dir: str) -> dict:
    thread = event.get("thread_id") or event.get("session_id") or event.get("turn_id") or "unknown-session"
    key = hashlib.sha256(str(thread).encode()).hexdigest()[:24]
    os.makedirs(state_dir, exist_ok=True)
    path = os.path.join(state_dir, key + ".jsonl")
    current = {"tool": event.get("tool_name") or event.get("tool"),
               "args": event.get("tool_input") or event.get("arguments") or {},
               "results": (event.get("tool_output") or event.get("tool_response") or
                           event.get("output") or event.get("error") or "")}
    history = _read(path)
    # Keep only first recognized missing-name observations, avoiding persistence of unrelated output.
    if steer_after_call([current]):
        text = steer_after_call([*history, current])
        if text:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(current, ensure_ascii=False) + "\n")
            return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}
    return {}


def main():
    state_dir = os.environ.get("WASTE_STEER_STATE_DIR")
    if not state_dir:
        # An unset path disables delivery rather than introducing persistent state in a guessed location.
        print("{}")
        return
    event = json.load(sys.stdin)
    print(json.dumps(adapt(event, state_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
