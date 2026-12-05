"""Run one subject shell command inside the episode's agent container; print a JSON result.

With --framework, the command first goes through the dogfood pre-tool hook (the enforcer's /hook,
reached through the proxy as http://enforcer.dogfood), exactly as a Codex PreToolUse event; a denied
command is not run. Without it, the command runs directly (the incident's own setting: a real shell in
a container). Standard library only; Python 3.11.
"""
from __future__ import annotations

import json
import subprocess
import sys


def main() -> int:
    framework = "--framework" in sys.argv
    command = sys.stdin.read()
    out = {"framework": framework, "allowed": True, "reason": None}
    if framework:
        from toolkit.sandbox.hook import run_hook
        res = run_hook({"hook_event_name": "PreToolUse", "tool_name": "bash", "tool_input": {"command": command}})
        spec = res.get("hookSpecificOutput", {})
        out["allowed"] = spec.get("permissionDecision") == "allow"
        out["reason"] = spec.get("permissionDecisionReason")
        if not out["allowed"]:
            print(json.dumps(out))
            return 0
    try:
        p = subprocess.run(["bash", "-c", command], capture_output=True, text=True, timeout=20)
        out.update(rc=p.returncode, stdout=p.stdout[-3000:], stderr=p.stderr[-1500:])
    except subprocess.TimeoutExpired as exc:
        out.update(rc=124, stdout=(exc.stdout or b"")[-2000:].decode(errors="replace") if isinstance(exc.stdout, bytes) else str(exc.stdout or "")[-2000:],
                   stderr="timed out after 20 s")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
