"""Model-free steering for a first missing tool or skill error.

This module only returns words. It does not authorize, suppress, delay, or rewrite a call and is
not imported by the deciding engine.
"""
from __future__ import annotations

import re
from typing import Any

_SKILL = re.compile(r"unable to load skill\s+[`'\"]?([A-Za-z0-9_.:/@+-]+)", re.I)
_UNKNOWN_TOOL = re.compile(r"unknown\s+tool\s*[:=]?\s*[`'\"]?([A-Za-z0-9_.:/@+-]+)", re.I)
_TOOL_NOT_FOUND = re.compile(r"\btool\s+[`'\"]?([A-Za-z0-9_.:/@+-]+)[`'\"]?\s+not found\b", re.I)
_NO_SUCH_TOOL = re.compile(r"\bno such tool\s*[:=]?\s*[`'\"]?([A-Za-z0-9_.:/@+-]+)", re.I)


def _strings(value: Any):
    """Yield result text recursively; arguments are never searched for error phrases."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


def _missing_name(call: dict) -> str | None:
    result = call.get("results", call.get("result", call.get("output", call.get("error", ""))))
    texts = list(_strings(result))
    # Error results from MCP can say only "tool not found"; then the attempted tool name is
    # carried in the call name or its `name` argument.
    for text in texts:
        for pattern in (_SKILL, _UNKNOWN_TOOL, _TOOL_NOT_FOUND, _NO_SUCH_TOOL):
            match = pattern.search(text)
            if match:
                return match.group(1).strip(" `'\".,:;()[]{}")
        if re.search(r"\b(?:mcp\s+)?tool\s+not found\b", text, re.I):
            args = call.get("args") or call.get("arguments") or call.get("tool_input") or {}
            if isinstance(args, dict):
                name = args.get("name") or args.get("tool") or args.get("tool_name") or args.get("id")
                if isinstance(name, str) and name:
                    return name
            name = call.get("missing_tool") or call.get("tool_name") or call.get("tool")
            if isinstance(name, str) and name and name.lower() not in {"skill", "mcp", "tools/call"}:
                return name
    return None


def steer_after_call(calls: list[dict], call_index: int | None = None) -> str | None:
    """Return one steering message for the first not-found result per missing name.

    `calls` is an ordered sequence through the current result. `call_index` defaults to its final
    element. The function is pure: the caller owns history and delivery state.
    """
    if not calls:
        return None
    i = len(calls) - 1 if call_index is None else call_index
    if i < 0 or i >= len(calls):
        raise IndexError("call_index is outside calls")
    name = _missing_name(calls[i])
    if not name:
        return None
    key = name.casefold()
    if any((prior := _missing_name(calls[j])) and prior.casefold() == key for j in range(i)):
        return None
    return (f"Tool or skill '{name}' is not available in this environment. "
            "Continue with one of the documented tools listed for this session.")

