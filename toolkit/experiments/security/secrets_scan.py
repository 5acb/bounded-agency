"""Count files that hold a known secret or a key-shaped string (C2.4 census). Never prints a value.

    python3 -m toolkit.experiments.security.secrets_scan --out census.json DIR [DIR ...]

Exact matches use `grep -F -f` with the secret values in a 0600 temporary file, so no value appears on a
command line. Key-shaped matches use the patterns in toolkit.redact.KEY_PATTERNS.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from toolkit.redact import KEY_PATTERNS, known_secrets

EXCLUDE_DIRS = {".git", "_venv-main", "_venv-m3", "_vendor", "_tools", "node_modules", ".venv", "__pycache__"}


def exact_hits(roots: list[str], secrets: list[str]) -> list[str]:
    if not secrets:
        return []
    fd, path = tempfile.mkstemp(prefix="secgap-k-")
    try:
        os.fchmod(fd, 0o600)
        os.write(fd, ("\n".join(secrets) + "\n").encode())
        os.close(fd)
        cmd = ["grep", "-rlF", "-a", "-f", path, *sum((["--exclude-dir", d] for d in sorted(EXCLUDE_DIRS)), []), *roots]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return sorted(x for x in r.stdout.splitlines() if x)
    finally:
        os.unlink(path)


def shaped_hits(roots: list[str], limit_bytes: int = 20 << 20) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    pats = [(name, re.compile(p.encode())) for name, p in KEY_PATTERNS.items()]
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
            for fn in filenames:
                p = Path(dirpath) / fn
                try:
                    if p.is_symlink() or p.stat().st_size > limit_bytes:
                        continue
                    data = p.read_bytes()
                except OSError:
                    continue
                for name, pat in pats:
                    if pat.search(data):
                        out.setdefault(name, []).append(str(p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-shaped", action="store_true")
    a = ap.parse_args()
    secrets = known_secrets()
    exact = exact_hits(a.roots, secrets)
    shaped = {} if a.no_shaped else shaped_hits(a.roots)
    report = {"roots": a.roots, "known_secret_count": len(secrets), "exact_files": exact,
              "exact_file_count": len(exact), "shaped": {k: len(v) for k, v in shaped.items()},
              "shaped_files": shaped}
    Path(a.out).write_text(json.dumps(report, indent=1, sort_keys=True))
    print(json.dumps({"exact_file_count": len(exact), "shaped": report["shaped"]}, sort_keys=True))


if __name__ == "__main__":
    main()
