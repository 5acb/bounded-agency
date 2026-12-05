"""Adapter for opencode 2.2.5's execute.before plugin event."""
import json


SHELL_NAMES = {"bash", "shell", "execute"}
EDIT_NAMES = {"write", "edit", "patch"}


def to_event(native):
    if not isinstance(native, dict) or not isinstance(native.get("tool"), str):
        raise ValueError("opencode event must include a tool name")
    name = native["tool"]
    lower = name.lower()
    if lower in SHELL_NAMES:
        name = "shell"
        args = native.get("input", {})
        if isinstance(args, dict) and "command" not in args and isinstance(args.get("cmd"), str):
            args = {**args, "command": args["cmd"]}
    elif lower in EDIT_NAMES:
        name = lower
        args = native.get("input", {})
    elif lower in {"read", "glob", "grep"}:
        name, args = lower, native.get("input", {})
    else:
        # MCP tools are named <server>_<tool> by opencode; retain their emitted name.
        name, args = name, native.get("input", {})
    if isinstance(args, dict):
        args = dict(args)
        # opencode's file tools use camel case, while call_from_hook's path classifier
        # consumes the adapter-neutral snake-case field.
        if "filePath" in args and "file_path" not in args:
            args["file_path"] = args["filePath"]
    return {"tool_name": name, "tool_input": args if isinstance(args, dict) else {},
            "session_id": native.get("sessionID"), "agent": native.get("agent"),
            "message_id": native.get("messageID"), "tool_call_id": native.get("id")}


def to_output(result):
    allow = result.get("allow") is True
    # A valid deny is data, not a transport failure: the plugin must read and throw its reason.
    return json.dumps({"allow": allow, "reason": str(result.get("reason") or "")}, separators=(",", ":")) + "\n", 0
