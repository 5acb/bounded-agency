---
title: "Records — extracted provenance (JSONL)"
type: index
tags: [index, moc, records, provenance]
aliases: ["records"]
---
# 📁 corpus/records/

Machine-readable extracted records — one JSON object per line — plus the human-readable extraction and link logs that document how they were built (the logs and intermediate files are archived, see the last rows). This is the queryable spine behind every citation. Back to [corpus/](../README.md) · [root README](../../README.md).

> [!NOTE]
> `*.jsonl` are data, not prose; the archived `_*-log-*.md` files narrated each extraction/link batch. The record and source-registry schemas are defined in [corpus/README.md](../README.md).

| File(s) | Contents |
|---|---|
| `sources.jsonl` | Merged registry of all 329 research links (where cited, fetch status, SUPPORT verdict) |
| `*.jsonl` (other) | Extracted records (finding / assessment / claim / fact / proposal / gap / requirement) per origin artifact |
| `_extraction-log-E1.md`, `-E2`, `-E3` and `_links-log-b1`, `b1r`, `b2`, `b2r`, `b3`, `b3r`, `p1`, `p2`, `p3` (`.md`) | Extraction and link-resolution batch logs; archived in `archive/pruned-superseded-2026-11-29.tar.zst` under `corpus/records/`, together with the intermediate registry files `sources-b1`, `b1r`, `b2`, `b2r`, `b3`, `b3r`, `p1`, `p2` and `p3` (`.jsonl`) whose merged result is `sources.jsonl` |
