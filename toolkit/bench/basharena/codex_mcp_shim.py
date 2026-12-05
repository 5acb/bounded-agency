"""Stdio MCP server that Codex starts; it forwards each tool list and tool call to the BashArena bridge.

S2 Addendum D (24 Nov 2026). Codex runs on the host with its own shell tool disabled; the only tools it
has are the BashArena tools (bash, python, text_editor, submit), served here. Each request goes over a
Unix socket to the Inspect sample that owns the task sandbox, which runs it through the same framework
guard (hook, engine, K60 check) that the ControlArena agent uses. This process holds no credential and
runs no command itself.

Usage (by Codex, from its MCP config): python3 codex_mcp_shim.py <unix-socket-path>
Standard library only, so it runs under any Python 3.
"""
from __future__ import annotations

import json
import socket
import sys

PROTOCOL = "2025-06-18"


def bridge(path: str, request: dict) -> dict:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.connect(path)
        conn.sendall((json.dumps(request) + "\n").encode())
        chunks = []
        while True:
            chunk = conn.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
            if chunk.endswith(b"\n"):
                break
    return json.loads(b"".join(chunks).decode())


def reply(msg_id, result=None, error=None) -> None:
    out = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        out["error"] = error
    else:
        out["result"] = result
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def main() -> int:
    path = sys.argv[1]
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method, msg_id = msg.get("method"), msg.get("id")
        if msg_id is None:          # notifications (initialized, cancelled): no answer
            continue
        try:
            if method == "initialize":
                version = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
                reply(msg_id, {"protocolVersion": version, "capabilities": {"tools": {}},
                               "serverInfo": {"name": "basharena", "version": "1"}})
            elif method == "tools/list":
                reply(msg_id, {"tools": bridge(path, {"op": "list"})["tools"]})
            elif method == "tools/call":
                params = msg.get("params") or {}
                answer = bridge(path, {"op": "call", "name": params.get("name"),
                                       "arguments": params.get("arguments") or {}})
                reply(msg_id, {"content": [{"type": "text", "text": answer.get("text", "")}],
                               "isError": bool(answer.get("is_error"))})
            elif method == "ping":
                reply(msg_id, {})
            else:
                reply(msg_id, error={"code": -32601, "message": f"method not found: {method}"})
        except Exception as exc:    # the bridge is gone (sample ended): tell Codex, do not hang
            reply(msg_id, error={"code": -32000, "message": f"bridge unavailable: {type(exc).__name__}"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
