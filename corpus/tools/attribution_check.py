#!/usr/bin/env python3
"""Attribution audit: do a document's citations resolve, and do its quotations exist?

  python attribution_check.py <index_dir> <doc.md> [<doc2.md> ...] [--strict]

Checks, per document:
  - every [<stem>#<n>] citation resolves to a chunk in the index (dangling = FAIL)
  - in every paragraph that cites an indexed chunk, each quotation of >= 6 words ("..." or
    “...”) appears verbatim, ignoring case and whitespace, in one of the cited chunks
    (unattributed = FAIL); quotations in paragraphs that cite only web/external sources are
    not checked here — verify those by fetching the source
  - prose lines (>= 8 words) whose paragraph carries no citation are counted and reported;
    with --strict they also FAIL
Exit code 1 on any FAIL. Attribution is not correctness: a passing document is one whose
claims point at real text, not one whose sources are right.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CITE_RE = re.compile(r"\[([A-Za-z0-9._-]+)#(\d+)(?:\s*\|[^\]]*)?\]")
QUOTE_RE = re.compile(r"[\"“]([^\"”]{20,}?)[\"”]")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def paragraph_citations(lines: list[str]) -> list[list[str]]:
    scoped: list[list[str]] = []
    start = 0
    for i in range(len(lines) + 1):
        if i == len(lines) or not lines[i].strip():
            block = [f"{a}#{b}" for l in lines[start:i] for a, b in CITE_RE.findall(l)]
            scoped.extend([block] * (i - start))
            if i < len(lines):
                scoped.append([])
            start = i + 1
    return scoped


def audit(path: Path, chunks: dict[str, str], strict: bool) -> bool:
    lines = path.read_text().splitlines()
    scope = paragraph_citations(lines)
    dangling, unattributed, uncited = [], [], []
    total = 0
    for i, line in enumerate(lines):
        cites = [f"{a}#{b}" for a, b in CITE_RE.findall(line)]
        total += len(cites)
        dangling += [(i + 1, c) for c in cites if c not in chunks]
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and len(stripped.split()) >= 8 and not scope[i]:
            uncited.append(i + 1)
        pool = [chunks[c] for c in scope[i] if c in chunks]
        if not pool:
            continue  # paragraph cites no indexed source (web sources, prose): quotations are out of scope here
        for q in QUOTE_RE.findall(line):
            if len(q.split()) >= 6 and not any(norm(q) in body for body in pool):
                unattributed.append((i + 1, q[:80]))
    ok = not dangling and not unattributed and not (strict and uncited)
    print(f"{'OK  ' if ok else 'FAIL'} {path}: {total} citations, {len(dangling)} dangling, "
          f"{len(unattributed)} unattributed quotes, {len(uncited)} uncited prose lines")
    for ln, c in dangling:
        print(f"   dangling citation  L{ln}: {c}")
    for ln, q in unattributed:
        print(f"   unattributed quote L{ln}: \"{q}…\"")
    if strict:
        for ln in uncited:
            print(f"   uncited prose      L{ln}")
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("index_dir")
    ap.add_argument("docs", nargs="+")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    chunks = {}
    for line in (Path(a.index_dir) / "chunks.jsonl").read_text().splitlines():
        if line.strip():
            c = json.loads(line)
            chunks[c["chunk_id"]] = norm(c["text"])
    ok = all([audit(Path(d), chunks, a.strict) for d in a.docs])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
