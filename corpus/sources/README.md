---
title: "Sources — archived snapshots"
type: index
tags: [index, moc, sources, provenance]
aliases: ["sources"]
---
# 📁 corpus/sources/

Archived source text, one file per document at the exact revision cited. This is the evidence layer: research notes and verification ledgers point here so any claim can be grep-checked against the primary text. Back to [corpus/](../README.md) · [vault home](../../README.md).

> [!NOTE]
> These are **raw archival snapshots**, deliberately left un-decorated (no vault frontmatter) so they stay byte-faithful to what was fetched. The registry of all 329 links, with fetch status and SUPPORT verdicts, lives in [`../records/sources.jsonl`](../records/README.md).

| Path | Contents |
|---|---|
| `ietf-wimse/` | IETF WIMSE WG + related individual drafts, one file per exact revision (`<draft>-<rev>.md`/`.txt`) — assessed in [findings/2026-09-24-wimse/](../../findings/2026-09-24-wimse/README.md) |
| `ietf-related/` | Related IETF material outside the WIMSE WG |
| `web/` | Snapshots of research links cited in `findings/`. `<slug>.md` = fetched primary text; `<slug>.snippet.md` = search-engine snippet only (weaker evidence) |

See [corpus/README.md](../README.md) for the fetch-status schema and the 2026-09-24 network caveat (several research hosts were blocked; WIMSE drafts were taken from the WG's GitHub sources at the published revision tags).
