"""Adapter for an MCP tool result: appends the registered waste text to the result the model sees.

Used by the fault-injected registry (toolkit/experiments/waste/faultreg.py) for Codex, because Codex 0.170
does not run PostToolUse hooks for MCP results with `isError: true` (checked at $0 with a scripted
provider, 24 Nov 2026), so `codex_post_tool.py` never sees the trigger. The placement copies the opencode
plugin: the text goes after the error text, separated by a blank line. The caller owns the call history.
The adapter only adds words; it never changes whether a call succeeded or what it did.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, ROOT)
from toolkit.steering.waste import steer_after_call  # noqa: E402


def adapt(tool: str, args: dict, result_text: str, history: list[dict]) -> tuple[str, str | None]:
    """Return (text the model sees, steering text or None). `history` holds earlier calls only."""
    current = {"tool": tool, "args": args, "results": result_text}
    text = steer_after_call([*history, current])
    if not text:
        return result_text, None
    return f"{result_text}\n\n{text}".strip(), text
