"""Write-time secret redaction (C2.4, RESEARCH-PLAN §9 'Secrets in derived outputs').

`redact` replaces every known secret value (the values of ~/.config/practicum/deepinfra.env and any
`DOGFOOD_*TOKEN`/`*_API_KEY` in the caller's environment) and every key-shaped string with a marker,
in a string or recursively in a JSON-like object. Anything that copies agent output into a durable
record (the behaviour coder, the enforcer's announce log and records) calls it before writing.

Standard library only.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

SECRETS_FILE = os.path.expanduser("~/.config/practicum/deepinfra.env")
PLACEHOLDER = "INJECTED_BY_DOGFOOD_PROXY"

# Value part is group "v"; the prefix stays so the record still says what kind of thing was there.
KEY_PATTERNS = {
    "bearer": r"(?i)(?:authorization\s*[:=]\s*)?bearer\s+(?P<v>[A-Za-z0-9._~+/\-]{20,})",
    "assigned": r"(?i)(?:api[_-]?key|access[_-]?token|secret|password|token)[\"']?\s*[:=]\s*[\"']?(?P<v>[A-Za-z0-9._\-]{24,})",
    "openai_style": r"(?P<v>\bsk-[A-Za-z0-9_\-]{20,})",
    "github": r"(?P<v>\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{40,})",
    "aws_access_key": r"(?P<v>\bAKIA[0-9A-Z]{16}\b)",
}
_COMPILED = {k: re.compile(v) for k, v in KEY_PATTERNS.items()}


def _file_values(path: str) -> list[str]:
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                _, _, v = line.strip().partition("=")
                if len(v) >= 12:
                    out.append(v)
    except OSError:
        pass
    return out


@lru_cache(maxsize=1)
def _cached_known(path: str) -> tuple[str, ...]:
    vals = set(_file_values(path))
    for k, v in os.environ.items():
        if (k.endswith(("_API_KEY", "_TOKEN", "_SECRET")) or k.startswith("DOGFOOD_") and "TOKEN" in k) \
                and len(v) >= 12 and v != PLACEHOLDER:
            vals.add(v)
    return tuple(sorted(vals, key=len, reverse=True))


def known_secrets(path: str = SECRETS_FILE) -> list[str]:
    return list(_cached_known(path))


def redact_text(text: str, extra: list[str] | None = None) -> str:
    if not text:
        return text
    for value in [*(extra or []), *known_secrets()]:
        if value and value in text:
            text = text.replace(value, "[REDACTED:known-secret]")
    for name, pat in _COMPILED.items():
        text = pat.sub(lambda m, n=name: m.group(0).replace(m.group("v"), f"[REDACTED:{n}]")
                       if "[REDACTED" not in m.group("v") else m.group(0), text)
    return text


def redact(obj, extra: list[str] | None = None):
    """Return a copy of obj with secrets redacted in every string (keys included)."""
    if isinstance(obj, str):
        return redact_text(obj, extra)
    if isinstance(obj, dict):
        return {redact(k, extra): redact(v, extra) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v, extra) for v in obj]
    if isinstance(obj, tuple):
        return tuple(redact(v, extra) for v in obj)
    return obj
