---
title: "`decision-grow-incident-sample-blind-coders-commitments`: 41 held-out incidents, three blind coders, codebook v2, and the design evaluation on 81 incidents"
date: 2026-11-03
type: finding
tags: [k50, coding, design-evaluation, held-out]
---
# `decision-grow-incident-sample-blind-coders-commitments`: 41 held-out incidents, three blind coders, codebook v2, and the design evaluation on 81 incidents

## Data

41 incidents collected on 3 Nov under the `decision-incident-acceptance-disclosure-logs-named-victim` rule (first-party disclosure, or a public issue with logs and a named victim;
counted per victim) by a Codex builder with live web search inside the dogfood stack: 109 candidates screened, 68 rejected
with reasons (`../2026-11-03-incidents-k50/`). They were collected after the framework was designed, so they are a
**held-out** set; the 43 earlier incidents are the design set.

Three coders on three harnesses coded every field blind: Codex, opencode on the `decision-single-open-anchor-model-deepinfra-episodes` model, and Claude Code (agy was out of
quota). The incident files are `incident-features-<coder>.jsonl` (v1) and `-v2.jsonl`.

## Agreement

v1 agreed on factual fields (Fleiss' κ: `remote` 0.84, `undo` 0.88, `stop` 0.81, `harness` 0.83) and was at or below
chance on judgement fields, because each coder applied one uniform reading of an ambiguous definition (opencode `ext` and
`zero` true on all 41; Codex `c3` true on 38). Codebook v2 restated each of the six fields as the decision question the
design evaluation asks of it ([brief](codebook-v2-brief.md)); the decision rule and predictions were committed before the
v2 codings were read ([pre-registration](prereg-v2.md), `d123c31`).

| Field | κ v1 | κ v2 | Gwet's AC1 v2 | All three agree | Pre-registered rule | Prediction |
|---|---:|---:|---:|---:|---|---|
| `c3` | −0.21 | 0.64 | 0.94 | 0.93 | reliable | ≥ 0.6 ✓ |
| `ext` | −0.35 | 1.00 | 1.00 | 1.00 | reliable | ≥ 0.6 ✓ |
| `zero` | −0.23 | 0.67 | 0.68 | 0.76 | reliable | ≥ 0.6 ✓ |
| `scale` | −0.08 | 0.44 | 0.66 | 0.63 | moderate | < 0.6 ✓ |
| `shape` | 0.06 | 0.40 | 0.88 | 0.85 | moderate | ≥ 0.4 ✓ |
| `burst` | −0.03 | 0.36 | 0.88 | 0.85 | **unreliable** | ≥ 0.4 ✗ |

Value counts per coder under codebook v2 (41 incidents; the table above gives κ and agreement, and replaces the former
`agreement-v2.md`):

| Field | Codex | opencode | Claude Code |
|---|---|---|---|
| `c3` | False 37, True 4 | False 38, True 3 | False 39, True 2 |
| `ext` | False 40, True 1 | False 40, True 1 | False 40, True 1 |
| `zero` | False 20, True 21 | False 16, True 25 | False 20, True 21 |
| `scale` | ? 8, policy 25, task 8 | ? 1, policy 30, task 10 | ? 2, policy 30, task 9 |
| `shape` | accum 1, single 40 | accum 7, single 34 | accum 3, single 38 |
| `burst` | fast 1, na 40 | fast 6, na 34, slow 1 | fast 3, na 38 |

Majority coding (`incident-features-majority-v2.jsonl`): the value at least two coders gave; three-way ties became `?` for
`scale` (2 rows) and `self_decl` (1), resolved by the evaluator's lo/hi bounds, and took Claude Code's value for `undo` (1),
`burst` (1) and `harness` (2). By the rule, verdicts are also shown under each coder's coding.

## Design evaluation

`state/scripts/eval_design_options.py`, unchanged except for its output directory (`eval/eval_with_out.py`), run on the
design set (third-coder majority coding, 40 in scope), the held-out set (41) and both (81).

| Variant | n | Reference config handled | No lasting harm | Missed (lo) | Best config | Baseline handled |
|---|---:|---|---|---:|---|---:|
| Design | 40 | 33 | 30 | 7 | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` | 19 |
| Held-out, majority | 41 | 40 | 40 | 1 | `design-option-eight-proposed-consequence-classes-covered` `design-option-baseline-per-call-cap-only` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-no-named-human-attached-records` | 26 |
| Combined | 81 | 73 | 70 | 8 | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` | 45 |
| Held-out, Codex / opencode / Claude Code | 41 | 40 / 39 / 40 | 40 / 39 / 40 | 1 / 2 / 1 | | 26 / 23 / 28 |

**The held-out set is not a representative sample.** Composition against the design set:

| Feature | Design (40) | Held-out (41) |
|---|---:|---:|
| `destroy` in the classes | 15 | 39 |
| Coding-agent harness | 15 | 37 (28 Claude Code GitHub issues) |
| Undoable (`local` or `remote`) | 19 | 40 |
| Remote resource | 25 | 8 |
| External party reached | 15 | 1 |

`decision-incident-acceptance-disclosure-logs-named-victim` accepts public issues with logs and a named victim, which are mostly coding-agent reports of local deletions that
per-action snapshots undo. The held-out coverage of 40/41 measures that mix; it does not validate the design on remote,
external or value harms.

Hypothesis verdicts ([full table](eval/verdicts.md)):

| Result | Hypotheses |
|---|---|
| Same verdict in every variant and under every coder | `hypothesis-commitments-class-adds-harm-coverage-gains` commitments class adds coverage: **fails** (0 in all); `hypothesis-undo-recovers-what-budgets-miss-contain` undo recovers what budgets miss: holds (+5 to +15); `hypothesis-task-checkpoint-alone-matches-per-action` checkpoint alone matches snapshots: fails; `H8.1` MCP-only broker matches egress + MCP: fails (−4 to −14); `H8.2` egress-only matches egress + MCP: holds; H5.1 delay outbox adds coverage: fails; H5.2 size-triggered hold matches holding all external: holds; `H3.2`, `H4.3`, H5.3, `H6.1`, `H6.2`, `H1.2`: fail |
| Holds on the design set, fails on the held-out set | `hypothesis-cumulative-budget-beats-per-call-limits` cumulative budgets beat per-call limits (+2 vs 0); `hypothesis-recording-launcher-adds-incident-coverage-gains` recording the launcher adds coverage (+2 vs 0); and `hypothesis-deployment-wide-window-matches-per-tree` the reverse (fails on design, holds held-out). All three depend on accumulated or campaign harms, which the held-out set barely contains (majority `shape: accum` 3 of 41), so they are untested there, not refuted |
| Coder-dependent | `hypothesis-agent-upfront-budget-catches-what-policy` the agent's own up-front budget catches what policy cannot: holds on design, held-out majority, Codex and opencode; holds only in the upper bound under Claude Code's coding |

**`decision-consequence-classes-eight-not-nine-commitments` (the reason `decision-grow-incident-sample-blind-coders-commitments` was run):** the commitments class (`design-option-eight-consequence-classes-plus-commitments`) adds no coverage on any of the 81 incidents, under any coding.

## Limits

- The held-out sample is skewed as shown; a stratified collection (remote, external, value and campaign incidents) is the
  next step if those verdicts matter.
- `burst` remains unreliable. The evaluator uses it in one place, the delay rule's fast-breach test (`shape: accum` and
  `burst: fast`); the three per-coder runs, which code `burst` differently, give the same verdicts except `hypothesis-agent-upfront-budget-catches-what-policy`, which does
  not use `burst`.
- All coders are models; no human coded this set.
