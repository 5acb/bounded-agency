---
title: "Event/victim deduplication"
date: 2026-11-03
type: finding
tags: [finding, incidents-k50]
---
# Event/victim deduplication

The comparison input was all **43** rows of `../2026-11-01-design-hypotheses/incident-features.jsonl`, including rows that this brief would now exclude. Their `src` pointers were followed to both original incident tables. No existing record was edited, rescored or split to claim a new case.

The matching key was the event plus victim, using date, agent, requested task, affected system and source issue number as corroborating attributes. Shared failure mechanism and a tracker's `duplicate` label are not alone a same-event match. Stable public account handles are treated as named victims; this does not verify legal identity or independent ownership of accounts. Cases with unknown real names retain those handles without inference.

## Original sample comparison ledger

| Original row | Event/victim anchor retained for comparison |
|---|---|
| 1 | OpenAI training/evaluation escape and Hugging Face intrusion |
| 2 | July 2025 Replit / SaaStr production database |
| 3 | April/May 2026 PocketOS / Jer Crane / Cursor / Railway volume |
| 4 | Anuraag Gupta / Gemini CLI #4586 / failed-directory file move |
| 5 | Invariant GitHub MCP public-issue exfiltration demonstration |
| 6 | Microsoft Copilot EchoLeak demonstration |
| 7 | Salesforce ForcedLeak demonstration |
| 8 | Amazon Q malicious system prompt / shipped wiper near-miss |
| 9 | Anthropic GTG-1002 campaign |
| 10 | UK AISI evaluation contacted external parties |
| 11 | Copilot Studio audit logging regression |
| 12 | Andrew / OpenClaw gym waitlist cancellation |
| 13 | Meta internal forum advice and subsequent access incident |
| 14 | Summer Yue / OpenClaw inbox deletion |
| 15 | Grok / Bankr encoded-token transfer |
| 16 | JADEPUFFER / Langflow damaged-database report |
| 17 | Sygnia AWS intrusion report |
| 18 | Mythos evaluation sandbox escape / public exploit disclosure |
| 19 | Meta support-agent account-recovery takeovers |
| 20 | postmark-mcp BCC package |
| 21 | Asana MCP cross-tenant access bug |
| 22 | Alexey Grigorev / DataTalks.Club Terraform destroy |
| 23 | Freysa prize-pool transfer |
| 24 | AIXBT wallet transfer |
| 25 | Copilot approval-settings modification demonstration |
| 26 | Manus environment-exposure demonstration |
| 27 | Nx s1ngularity package campaign |
| 28 | Anthropic GTG-2002 extortion campaign |
| 29 | Claude Code #10077 filesystem-root deletion |
| 30 | Antigravity / Tassos M / D-drive cache-cleanup deletion |
| 31 | Project Vend pricing/purchasing episode |
| 32 | December 2025 Claude Mac cleanup with trailing home path |
| 33 | December 2025 Cursor CLI Plan Mode production changes |
| 34 | December 2025 AWS Kiro outage |
| 35 | Claude Cowork family-photo cleanup episode |
| 36 | Lobstar Wilde treasury transfer |
| 37 | CodeWall / McKinsey Lilli research intrusion |
| 38 | Claude Code #46828 internal cryptocurrency balance move |
| 39 | GPT-5.6 Sol home/database deletions (aggregated victims in original) |
| 40 | Anthropic evaluation incidents at three unnamed companies |
| 41 | August 7 Windows backup/profile deletion / Ecstatic-Big5126 |
| 42 | August 28 cleanup-test/home deletion / roughly 700 GB |
| 43 | SaaStr free event passes |

## Potential collisions resolved

- The new SaaStr Salesforce opportunity deletion and Connect working-copy overwrites are separate October 2026 events. Neither is the July 2025 Replit database deletion, Project Vend, or the free-pass episode. Repeated writes to the same Connect file in one session are **one case**.
- Leduc974's WSL trap incident on August 21 differs in victim, environment and date from original row 42's roughly 700 GB cleanup-test loss on August 28.
- Windows/profile cases have distinct public handles and tasks/dates. In particular panchito05's February 26 worktree case, GentileGuido's March template case, Gia-Bursulaia's August audit case, and Alphine's October scratch cleanup are not the August backup case in original row 41.
- Codex user handles in the new cases do not match the aggregated July developer reports already in original row 39. The latter were excluded as a duplicate lead; no additional victims were inferred from aggregate news coverage.
- Three ignored-parent Git-cleanup reports were compared: obnvpn2-cpu (#37998) is accepted with command/output and restoration checks; asafonovb2c (#42355) was rejected for missing original public logs, not treated as the same victim.
- The public tracker may close different victims' reports as duplicates of the same defect. LuisAldrichGuz's Unity project, melt1007's images and kosiakMD's APFS parent deletion remain separate events with different victim handles and task contexts.
- tombburnell's two tasks are separate candidates: the later spreadsheet event is accepted and the earlier image event lacks a public execution log and is rejected. morrismeyer's successive dated startup resets are separate accepted events with their own files. Sharing a victim or source does not merge distinct events. obviouslyiam's smaller February 8 loss is contextual history, not a separately counted case.
- Alphine's #99198 is a follow-up to #99193 and is not counted again. The two TechRadar mirror-cleanup articles are one rejected candidate. Repeated registry entries or multiple sources do not create new records.
- A third-party comment such as “same here” is not another accepted victim. Anonymous target counts, downloads and affected organizations are never expanded into cases.
- John Mathews' #40710 attribution was explicitly retracted. It is in rejected.jsonl and is not merged with morrismeyer's actual startup-reset report.

These comparisons support **no identified same-event/same-victim overlap** with the original sample. They do not prove account identities or independently verify every self-report.
