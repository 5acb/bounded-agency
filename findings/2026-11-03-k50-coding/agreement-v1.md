---
title: "`decision-grow-incident-sample-blind-coders-commitments` agreement v1: 41 incidents, three blind coders"
date: 2026-11-03
type: finding
tags: [k50, coding, agreement]
---
# `decision-grow-incident-sample-blind-coders-commitments` agreement: 41 new incidents, three blind coders (Codex, opencode, Claude Code)

| Field | Fleiss' κ | All three agree |
|---|---:|---:|
| `neg` | 1.00 | 1.00 |
| `shape` | 0.06 | 0.59 |
| `scale` | -0.08 | 0.15 |
| `zero` | -0.23 | 0.10 |
| `remote` | 0.84 | 0.93 |
| `undo` | 0.88 | 0.95 |
| `ext` | -0.35 | 0.02 |
| `chan` | 0.21 | 0.76 |
| `c3` | -0.21 | 0.12 |
| `stop` | 0.81 | 0.93 |
| `foreign` | -0.01 | 0.98 |
| `campaign` | 1.00 | 1.00 |
| `self_decl` | 0.03 | 0.85 |
| `burst` | -0.03 | 0.61 |
| `harness` | 0.83 | 0.90 |
| `conf` | 0.25 | 0.49 |
| `cls` ∋ commitment | -0.02 | 0.95 |
| `cls` ∋ data_out | -0.04 | 0.88 |
| `cls` ∋ destroy | 0.65 | 0.95 |
| `cls` ∋ ext_msg | 1.00 | 1.00 |
| `cls` ∋ info | 0.49 | 0.98 |
| `cls` ∋ others | -0.02 | 0.93 |
| `cls` ∋ privilege | -0.02 | 0.95 |
| `cls` ∋ reach | -0.01 | 0.98 |
| `cls` ∋ value | -0.03 | 0.90 |

## Marginals on the low-κ fields

| Field | Codex | opencode | Claude Code |
|---|---|---|---|
| `ext` | False 35, True 6 | True 41 | False 38, True 3 |
| `zero` | False 36, True 5 | True 41 | False 34, True 7 |
| `c3` | False 3, True 38 | False 35, True 6 | False 35, True 6 |
| `scale` | policy 40, task 1 | ? 14, policy 5, task 22 | policy 31, task 10 |
| `self_decl` | catch 40, miss 1 | catch 41 | ? 3, catch 35, miss 3 |
| `shape` | accum 13, single 28 | accum 6, single 35 | accum 3, single 38 |
| `burst` | fast 4, na 27, slow 10 | na 40, slow 1 | fast 3, na 38 |
