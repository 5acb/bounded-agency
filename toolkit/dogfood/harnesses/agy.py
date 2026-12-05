"""Dogfood configuration for Antigravity CLI (agy)."""
from __future__ import annotations

import json
import os
import shlex
import shutil
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]


def prepare(workdir: Path, run_dir: Path, source_home: Path | None = None) -> dict:
    workdir = Path(workdir).resolve()
    agents = workdir / ".agents"
    if agents.is_symlink():
        raise ValueError(f"refusing symlinked agy hook directory: {agents}")
    agents.mkdir(parents=True, exist_ok=True)
    command = shlex.join([sys.executable, "-I", str(REPO / "toolkit/sandbox/hook_entry.py"), "agy"])
    hooks = {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [
        {"type": "command", "command": command, "timeout": 600}
    ]}]}}
    (agents / "hooks.json").write_text(json.dumps(hooks, indent=2) + "\n")

    git_entry = workdir / ".git"
    if git_entry.is_dir():
        git_dir = git_entry
    elif git_entry.is_file():
        marker = git_entry.read_text().strip()
        git_dir = (workdir / marker.split(":", 1)[1].strip()).resolve() if marker.startswith("gitdir:") else None
    else:
        git_dir = None
    exclude = git_dir / "info" / "exclude" if git_dir else None
    if exclude:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.touch(exist_ok=True)
        current = exclude.read_text()
        if ".agents/" not in current.splitlines():
            with exclude.open("a") as f:
                if current and not current.endswith("\n"):
                    f.write("\n")
                f.write(".agents/\n")

    run_home = Path(run_dir).resolve() / "agy-home"
    agy_state = Path(source_home or Path.home()) / ".gemini" / "antigravity-cli"
    run_state = run_home / ".gemini" / "antigravity-cli"
    run_state.mkdir(parents=True, exist_ok=True)
    # The CLI stores local settings here and may use a file-based OAuth fallback;
    # copy only these inputs into the isolated run home, never the whole global tree.
    for name in ("settings.json", "antigravity-oauth-token"):
        src, dst = agy_state / name, run_state / name
        if src.is_file() and not src.is_symlink():
            shutil.copyfile(src, dst)
            if name == "antigravity-oauth-token":
                dst.chmod(0o400)

    agents_literal = str(agents).replace('"', '\\"')
    return {
        "allow": ["daily-cloudcode-pa.googleapis.com:443", "www.googleapis.com:443",
                  "oauth2.googleapis.com:443", "aicode.googleapis.com:443"],
        "env": {"HOME": str(run_home), "GEMINI_CLI_HOME": str(run_home)},
        "writable": [str(run_home)],
        "model_hosts": ["daily-cloudcode-pa.googleapis.com", "www.googleapis.com", "aicode.googleapis.com"],
        "profile_extra": "\n".join([
            # The shared profile permits /dev broadly for older harnesses; narrow it for agy
            # to the PTY multiplexer and the PTY devices it allocates.
            '(deny file-write* (subpath "/dev"))',
            '(allow file-write* (literal "/dev/ptmx"))',
            '(allow file-write* (regex #"^/dev/ttys[0-9]+$"))',
            # Its local agent service binds and accepts loopback connections.
            '(allow network-bind (local ip "localhost:*"))',
            '(allow network-inbound (local ip "localhost:*"))',
            '(allow network-outbound (remote ip "localhost:*"))',
            # The hook configuration is inside the worktree but outside the agent's write scope.
            f'(deny file-write* (subpath "{agents_literal}"))',
        ]) + "\n",
    }
