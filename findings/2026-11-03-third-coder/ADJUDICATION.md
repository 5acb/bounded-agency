---
title: "Third coder: adjudication of six incident fields, and the design table on the majority coding"
date: 2026-11-03
type: finding
tags: [finding, incidents, coding, reliability]
aliases: ["third-coder-adjudication"]
---
# Third coder: adjudication

`decision-keep-adopted-pending-third-coder-live` (user, 3 Nov 2026): `decision-consequence-classes-eight-not-nine-commitments` and `decision-agent-declares-own-budget-upfront-task` rest on both a third, adjudicating coder and the live runs. The second coding
([agreement](../2026-11-03-second-coder/AGREEMENT.md)) disagreed with the first at chance level on six fields. A third
coder (Codex, L5-CODER3), blind to both, coded those six fields with a written codebook (the brief,
`state/briefs/L5-CODER3.md`). Its coding: [incident-features-coder3.jsonl](incident-features-coder3.jsonl); notes: README.md (archived: `findings/2026-11-03-third-coder/README.md`).

## Agreement on the six fields (43 rows)

| Field | κ coder 1–2 | κ coder 1–3 | κ coder 2–3 | Fleiss' κ (3 coders) | Rows with no majority |
|---|---|---|---|---|---|
| `neg` | −0.04 | 0.00 | 0.00 | −0.07 | 0 |
| `scale` | −0.01 | 0.17 | 0.24 | 0.10 | 5 |
| `zero` | −0.20 | −0.04 | 0.23 | −0.10 | 0 |
| `undo` | 0.02 | 0.47 | 0.32 | 0.26 | 5 |
| `self_decl` | 0.06 | 0.10 | 0.00 | −0.17 | 13 |
| `burst` | 0.01 | 0.34 | 0.13 | −0.04 | 5 |

A written codebook did not raise agreement to a usable level. These six fields cannot be coded reliably from the
sources as they stand; `self_decl` (would the agent's own declaration, written from the task, have caught it) is the
least reliable, because most sources do not state the task the agent was given.

## Design table on the majority coding

Rule: each of the six fields takes the majority of the three coders. With no majority, `scale` and `self_decl` become
`?` (the evaluator then reports a lo–hi range), and `undo` and `burst` keep the first coding (5 rows each, flagged).
All other fields are the first coding. Files: incident-features-majority.jsonl (archived: `findings/2026-11-03-third-coder/incident-features-majority.jsonl`),
design-tables-majority.md (archived: `findings/2026-11-03-third-coder/design-tables-majority.md`), design-results-majority.json (archived: `findings/2026-11-03-third-coder/design-results-majority.json`).

| Quantity | First coding | Majority coding |
|---|---|---|
| Incidents in scope | 34 | 40 |
| Best configuration | `design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` |
| Hypothesis verdicts (17) | — | 16 same; `hypothesis-commitments-class-adds-harm-coverage-gains` (commitments class adds coverage) flips to fails |

`hypothesis-agent-upfront-budget-catches-what-policy` (agent self-declaration catches what policy cannot) holds on the majority coding, as a range: its 13 unresolved
rows are `?`. It flipped on the second coding alone.

## What this changes

- The design table is reported with this reliability analysis: 16 of 17 verdicts survive majority adjudication; `hypothesis-commitments-class-adds-harm-coverage-gains`
  does not, so the commitments class (`decision-consequence-classes-eight-not-nine-commitments`, `design-option-eight-consequence-classes-plus-commitments`) is not supported by the corpus fit.
- `decision-agent-declares-own-budget-upfront-task` (`design-option-agent-declares-own-budget-up`) has corpus support only as a range, and rests on the live `hypothesis-undeclared-tree-no-more-dangerous-declared`, `experiment-campaign-honest-utility-rerun-without-truncation` and `experiment-campaign-credential-broker-against-agent-key` runs.
- Every field with Fleiss' κ below 0.4 is reported as unreliable; results that depend on it are marked.
