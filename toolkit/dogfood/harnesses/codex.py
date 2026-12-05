"""Run-scoped Codex home, authentication seed, and model-host classification."""
from __future__ import annotations
import shutil
from pathlib import Path


def prepare(workdir: Path, run_dir: Path) -> dict:
    del workdir
    run_dir = Path(run_dir).resolve()
    codex_home = run_dir / "env" / "codex-home"
    codex_home.mkdir(parents=True, exist_ok=True)
    source = Path.home() / ".codex" / "auth.json"
    target = codex_home / "auth.json"
    if source.is_file() and not source.is_symlink():
        shutil.copyfile(source, target)
        target.chmod(0o400)
    elif not target.is_file():
        raise FileNotFoundError(f"Codex auth file not found: {source}")
    target_literal = str(target).replace('"', '\\"')
    return {
        "env": {"CODEX_HOME": str(codex_home)},
        "writable": [str(codex_home)],
        "profile_extra": f'(deny file-write* (literal "{target_literal}"))\n',
        "model_hosts": ["chatgpt.com", "ab.chatgpt.com", "api.openai.com"],
    }
