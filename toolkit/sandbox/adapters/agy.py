"""Adapter for Antigravity CLI's PreToolUse hook payload.

The tool names in ``agy-1.4.12-init.json`` were captured from agy's real
1.4.12 ``init`` event. That list is incomplete: ``write_file`` was observed
in the real live4 PreToolUse trace, with its ``Path`` argument, despite being
absent from init. Argument spellings for the other tools come from agy's
installed tool schemas and binary catalog; ``run_command.CommandLine`` and
``write_file.Path`` are also visible in the live4 trace. The hook envelope is
from the verified agy research capture.
"""
from __future__ import annotations

import json
import shlex


EDIT_NAMES = {
    "write_file", "write_to_file", "replace_file_content", "multi_replace_file_content",
    "sed_file", "notebook_edit",
}
READ_NAMES = {"view_file", "list_dir", "find_by_name", "grep_search"}
NETWORK_NAMES = {"read_url_content", "search_web"}


def _path(args: dict) -> str:
    for key in ("Path", "TargetFile", "NotebookPath", "DirectoryPath", "file_path", "path"):
        value = args.get(key)
        if isinstance(value, str) and value:
            return value
    return "opaque"


def _fetch_command(args: dict, *, search: bool) -> str:
    """Represent fetch tools as a curl-shaped call so shared hook logic emits net.fetch."""
    if search:
        # Search has no URL destination in its tool arguments. Use a reserved invalid host
        # so the enforcer records this as a fetch with an unknown destination and denies it.
        url = args.get("url") or args.get("URL") or "https://search.invalid/"
    else:
        url = args.get("url") or args.get("URL") or args.get("uri") or "https://invalid.invalid/"
    return "curl -sS " + shlex.quote(str(url))


def to_event(native: dict) -> dict:
    """Translate agy's native event to the shared call_from_hook event."""
    call = native.get("toolCall") if isinstance(native.get("toolCall"), dict) else {}
    name = str(call.get("name", "unknown"))
    args = call.get("args") if isinstance(call.get("args"), dict) else {}
    low = name.lower()
    if low == "run_command":
        return {"tool_name": "Bash", "tool_input": {
            "command": args.get("commandLine", args.get("CommandLine", args.get("command", "")))}}
    if low == "send_command_input":
        # Sending input to a running process can cause it to execute additional commands.
        return {"tool_name": "Bash", "tool_input": {
            "command": args.get("input", args.get("Input", args.get("text", "")))}}
    if low == "notebook_execution":
        return {"tool_name": "Bash", "tool_input": {
            "command": args.get("code", args.get("Code", args.get("command", "notebook execution")))}}
    if low in EDIT_NAMES:
        tool_name = "write" if low in {"write_file", "write_to_file"} else "edit"
        return {"tool_name": tool_name, "tool_input": {"file_path": _path(args)}}
    if low in READ_NAMES:
        tool_name = "read" if low == "view_file" else ("glob" if low in {"list_dir", "find_by_name"} else "grep")
        return {"tool_name": tool_name, "tool_input": {"file_path": _path(args)}}
    if low in NETWORK_NAMES:
        return {"tool_name": "Bash", "tool_input": {
            "command": _fetch_command(args, search=(low == "search_web"))}}
    if low == "call_mcp_tool":
        # MCP calls remain tool.* calls; preserve the native server/tool identity.
        return {"tool_name": "agy_mcp", "tool_input": {
            "server": args.get("ServerName", args.get("server", "")),
            "tool": args.get("ToolName", args.get("tool", "")), "arguments": args}}
    return {"tool_name": name, "tool_input": args}


def to_output(result: dict) -> tuple[str, int]:
    """agy has no interactive reviewer in headless mode, so `ask` is never emitted."""
    allowed = bool(result.get("allow"))
    payload = {"decision": "allow" if allowed else "deny",
               "reason": str(result.get("reason") or "")}
    return json.dumps(payload, separators=(",", ":")) + "\n", 0
