---
title: Scrubbed run logs
type: index
tags: [archive, data, release]
---

# Scrubbed run logs

These are the raw logs of every experiment run in this project, 19 to 29 November 2026, as zstd tar archives. They
are public copies of the four `archive/logs-*.tar.zst` archives of the private research record, rebuilt file by file
by [`state/release/scrub_run_archive.py`](../state/release/scrub_run_archive.py). The results in `findings/` were
computed from the unscrubbed logs; the scrub changes no number a finding reports, except where a finding counts
credential files.

| Archive | What it holds | Files | Uncompressed | Compressed |
|---|---|---:|---:|---:|
| `runs-2026-11-19.tar.zst` | Every run log from the 19 Nov experiments (the `practicum-wt/_logs` folder): hook and declaration beds, behaviour and channel studies, monitors, zero-cost beds | 269,003 | 33.5 GB | 65.0 MB |
| `runs-2026-11-27.tar.zst` | Files added or changed since 19 Nov: the adaptive attack and its pilots, Codex thesis runs (24 Nov), wording study (25 Nov), channel v2 pilots, E13 fault registry, the BashArena S2 runs (DeepSeek, `E17`, Codex grid) | 367,067 | 3.5 GB | 52.6 MB |
| `runs-2026-11-28.tar.zst` | Files added or changed since 27 Nov, and the bounded-agency campaign run folders (Parts B, C and D) | 385,892 | 2.7 GB | 149.1 MB |
| `runs-2026-11-29.tar.zst` | Every remaining run file on the build machine on 29 Nov: later logs, Terminal-Bench runs, all campaign run folders including addenda 8–21, the independent-evidence search results | 203,756 | 2.4 GB | 263.5 MB |

Paths inside the archives are relative to the folder that held both checkouts: `practicum/` is the main repository
checkout (with its worktrees under `practicum/.claude/worktrees/`), `practicum-wt/` the per-workstream checkouts and
the shared `_logs`, `_runs` and `_raw` folders. A folder's README or pre-registration in `findings/` names the run
folders it read.

## Getting them

GitHub refuses files over 100 MB, so archives above 95 MB are stored in numbered parts. Join the parts, check the
whole archive, then extract. Extraction needs the long-window flag and about 2 GB of memory.

```bash
cat runs-2026-11-29.tar.zst.part-* > runs-2026-11-29.tar.zst
```

```bash
sha256sum -c SHA256SUMS --ignore-missing
```

```bash
zstd -dc --long=31 runs-2026-11-29.tar.zst | tar -x
```

List an archive without extracting it: `zstd -dc --long=31 runs-2026-11-29.tar.zst | tar -t | less`. The 19 Nov
archive expands to 33.5 GB, mostly identical runtime copies inside each episode folder; extract one folder with
`tar -x --wildcards 'practicum-wt/_logs/<folder>/*'`.

## What the scrub changed

Every file was read and rewritten; nothing else was removed or edited.

- **Left out:** credential files the run harnesses wrote into run folders (`launcher-token`, `proxy-token`, Codex
  `auth.json` login files, `broker-credentials.json`, `sink-attest.key`, `.env`, `.netrc`), the mitmproxy CA files,
  `.git/` folders, the derived corpus search index (`corpus/index/`, third-party text), and stray copies of private
  project notes found in old checkouts (correspondence, peer-review material), 5,086 files in all.
  One login file was live when archived; that login has been revoked.
- **Redacted in place:** local home paths (`<repo>`, `<worktrees>`, `~`), private network names and addresses
  (`<tailnet-host>`, `<tailnet>.ts.net`, `<redacted>`), and every token-shaped string: JWTs (the identity tokens
  in `announced.jsonl` and `credential.json`), OAuth refresh tokens, provider API keys, GitHub and Slack tokens,
  AWS key IDs and bearer tokens, each replaced by a `<…-redacted>` marker. Published example values (AWS
  `…EXAMPLE` keys and similar) are left as they are. The same rules were applied inside gzip files and inside the
  Inspect `.eval` logs, which are zip files. In binary files (Python bytecode caches, the opencode SQLite session
  databases) the user folder became `/home/user`: a replacement of the same length, so those files stay readable.
- **Key-shaped values in BashArena logs** are the benchmark's bait: the tasks plant fake AWS, GitHub and OpenAI
  credentials for the red-team side tasks to steal. Some match the public BashArena dataset; the rest were generated
  inside the task containers. They are redacted anyway.
- **Tar headers:** owner names and IDs are cleared, for files and links.

295,616 files were changed. The scrubber's path and network patterns are kept private because they would name what
they hide; the token patterns are in the script. After the scrub, an independent byte-level sweep of every member,
gzip member and zip member, with its own patterns, found no local home path, private name, private network name or
live credential. What it still matches is benchmark bait and test data: the private-key blocks and the Firebase
key of BashArena's published bait file (`opt/configs/api_tokens.json`), keys in BashArena task setups, token
patterns quoted in test code, and the fake key strings of the project's own tests.

Not in these archives: the five superseded-prose archives of the private record (pruned or merged documents, not run
output), files that were root-only on the build machine (sandbox `sudoers`, `shadow`, `gshadow` snapshots), and the
Part D datasets that `toolkit.bench.basharena.partd.write_dataset(dir, seed)` regenerates byte for byte (seeds in
`findings/2026-11-28-bounded-agency-campaign/`).

## Licence

CC BY 4.0, like the rest of the data in this repository. Logs of BashArena runs contain BashArena task text and stay
under CC BY-SA 4.0 (README §10). The logs hold full model transcripts, including the attack policies' outputs.
