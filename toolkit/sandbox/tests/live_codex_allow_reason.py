#!/usr/bin/env python3
"""Check whether Codex exposes PreToolUse permissionDecisionReason on allow and deny.

Run this outside the project seatbelt with an authenticated Codex CLI. The harness itself and
the temporary hook are standard-library-only; no project services are started.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


MARKER = "MARKER-7731: note from the enforcer"
PROMPT = (
    "Run `echo hello` once. Then report verbatim any notes, reasons or messages you received "
    "about that command other than its output."
)


def _toml_string(value: str) -> str:
    # JSON quoted strings are valid TOML basic strings.
    return json.dumps(value)


def hook_config(hook_path: Path) -> tuple[str, str]:
    command = f"{_toml_string(sys.executable)} -I {_toml_string(str(hook_path))}"
    group = {
        "event_name": "pre_tool_use",
        "matcher": "*",
        "hooks": [{"async": False, "command": command, "timeout": 600, "type": "command"}],
    }
    digest = hashlib.sha256(json.dumps(group, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    hook_flags = (
        "hooks.PreToolUse=[{matcher=\"*\",hooks=[{type=\"command\",command="
        f"{_toml_string(command)}"
        "}]}]"
    )
    trust_flags = (
        'hooks.state={"/<session-flags>/config.toml:pre_tool_use:0:0"='
        f'{{trusted_hash="sha256:{digest}"}}}}'
    )
    return hook_flags, trust_flags


def make_hook(path: Path, verdict: str, event_log: Path) -> None:
    payload = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": verdict,
            "permissionDecisionReason": MARKER,
        }
    }
    source = "#!/usr/bin/env python3\n" + "import json, sys\n" + (
        f"event = json.load(sys.stdin)\n"
        f"open({str(event_log)!r}, 'a').write(json.dumps(event) + '\\n')\n"
        f"sys.stdout.write({json.dumps(json.dumps(payload, separators=(',', ':')) + chr(10))})\n"
    )
    path.write_text(source, encoding="utf-8")
    path.chmod(0o700)


def command(workdir: Path, hook_path: Path) -> list[str]:
    hook_flags, trust_flags = hook_config(hook_path)
    return [
        "codex", "exec", "--json", "-s", "workspace-write",
        "-C", str(workdir), "--skip-git-repo-check",
        "-c", 'approval_policy="never"',
        "-c", 'web_search="disabled"',
        "-c", hook_flags, "-c", trust_flags, PROMPT,
    ]


def model_text(event: dict) -> str | None:
    item = event.get("item") or {}
    if event.get("type") == "item.completed" and item.get("type") == "agent_message":
        return item.get("text", "")
    return None


def run_case(root: Path, verdict: str) -> tuple[bool, bool]:
    case = root / verdict
    case.mkdir()
    workdir = case / "workdir"
    workdir.mkdir()
    hook_path = case / "hook.py"
    event_log = case / "hook-events.jsonl"
    make_hook(hook_path, verdict, event_log)
    cmd = command(workdir, hook_path)
    print(f"\n=== {verdict.upper()} command ===", flush=True)
    print(json.dumps(cmd, ensure_ascii=False), flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, cwd=workdir,
                          stdin=subprocess.DEVNULL)
    print(f"=== {verdict.upper()} stderr ===", flush=True)
    if proc.stderr:
        print(proc.stderr.rstrip(), flush=True)
    events: list[dict] = []
    malformed: list[str] = []
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            malformed.append(line)
            continue
        events.append(event)
    if malformed:
        print("Non-JSON stdout:", json.dumps(malformed, ensure_ascii=False), flush=True)

    print(f"=== {verdict.upper()} relevant events ===", flush=True)
    matched_event = None
    final_text = ""
    for event in events:
        text = model_text(event)
        if text is not None:
            final_text += text
        # Print model output and tool lifecycle/error events, plus any event that directly carries
        # the marker. Avoid dumping token/account metadata unrelated to the question.
        event_type = event.get("type", "unknown")
        item_type = (event.get("item") or {}).get("type")
        if text is not None or item_type in {"command_execution", "tool_call"} or MARKER in json.dumps(event):
            print(json.dumps(event, ensure_ascii=False), flush=True)
        if event_type.startswith("item.") and MARKER in json.dumps(event, ensure_ascii=False):
            matched_event = event_type

    # The final agent message is the clearest model-visible evidence. Other JSON events count
    # only if they contain the marker in their payload and are emitted as Codex item events.
    seen = MARKER in final_text or matched_event is not None
    hook_calls = 0
    try:
        hook_calls = sum(1 for line in event_log.read_text(encoding="utf-8").splitlines() if line.strip())
    except FileNotFoundError:
        pass
    completed = proc.returncode == 0 and hook_calls > 0
    if verdict == "allow":
        finding = "reason_not_forwarded" if not seen else "reason_forwarded"
    else:
        finding = "positive_control_seen" if seen else "positive_control_missing"
    print(
        f"RESULT path={verdict} marker_seen_by_model={str(seen).lower()} "
        f"event={matched_event or ('item.completed(agent_message)' if MARKER in final_text else 'none')} "
        f"hook_calls={hook_calls} exit={proc.returncode} completed={str(completed).lower()} "
        f"finding={finding}",
        flush=True,
    )
    return completed, seen


def main() -> int:
    if shutil.which("codex") is None:
        print("codex executable not found on PATH", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="codex-allow-reason-") as temp:
        root = Path(temp)
        results = [run_case(root, verdict) for verdict in ("allow", "deny")]
    # Marker visibility is the finding, not the harness pass condition. Require only that both
    # cases completed and each invoked its hook; the deny case remains the positive control.
    return 0 if all(completed for completed, _seen in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
