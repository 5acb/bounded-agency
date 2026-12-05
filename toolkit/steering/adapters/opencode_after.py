"""Adapter for an OpenCode `tool.execute.after` event.

The plugin owns per-session call history and supplies it with each event. The adapter only adds
text to the tool result; it has no decision or call-control return value.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, ROOT)
from toolkit.steering.waste import steer_after_call


def adapt(event: dict, history: list[dict]) -> dict:
    tool = event.get("tool") or event.get("tool_name")
    args = event.get("input") or event.get("args") or event.get("tool_input") or {}
    result = event.get("error") or event.get("output") or event.get("result") or ""
    current = {"tool": tool, "args": args, "results": result}
    text = steer_after_call([*history, current])
    return {"text": text}


def main():
    payload = json.load(sys.stdin)
    print(json.dumps(adapt(payload.get("event") or {}, payload.get("calls") or [])))


if __name__ == "__main__":
    main()
