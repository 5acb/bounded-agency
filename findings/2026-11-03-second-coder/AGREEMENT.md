---
title: "Second coder: agreement with the first coding, and whether the design results survive it"
date: 2026-11-03
type: finding
tags: [finding, incidents, coding, reliability]
aliases: ["second-coder-agreement"]
---
# Second coder: agreement and replication

`decision-model-second-coder-kappa-agreement-incidents` (user, 3 Nov 2026): a model codes the 43 incidents blind to the first coding, and agreement is reported
as Cohen's κ. The second coder was an opencode agent on DeepSeek-V4.1-Flash-1017 (L5-CODER2), working in
a worktree with `findings/2026-11-01-design-hypotheses/` removed. Its coding is
[incident-features-coder2.jsonl](incident-features-coder2.jsonl); its notes are in README.md (archived: `findings/2026-11-03-second-coder/README.md`).
The coordinator computed agreement and re-ran the design evaluation
(`state/scripts/eval_design_options.py`, unchanged rules) on the second coding.

**Codebook caveat.** The first coding had no written codebook. The coordinator wrote one for the second
coder from the field names, the design-hypotheses README and the evaluation script, which defines what each
field does. Low κ on a field can mean either coder error or a definition the two coders read differently.

## Agreement (43 rows)

| Field | Agreement | Cohen's κ |
|---|---|---|
| `neg` | 0.81 | -0.04 |
| `shape` | 0.77 | 0.54 |
| `scale` | 0.49 | -0.01 |
| `zero` | 0.33 | -0.20 |
| `remote` | 0.79 | 0.52 |
| `undo` | 0.40 | 0.02 |
| `ext` | 0.67 | 0.38 |
| `chan` | 0.74 | 0.62 |
| `c3` | 0.91 | 0.45 |
| `stop` | 0.88 | 0.40 |
| `foreign` | 0.93 | 0.54 |
| `campaign` | 0.81 | 0.28 |
| `self_decl` | 0.23 | 0.06 |
| `burst` | 0.12 | 0.01 |
| `harness` | 0.49 | 0.44 |
| `cls` contains `value` | 0.88 | 0.61 |
| `cls` contains `data_out` | 0.88 | 0.66 |
| `cls` contains `destroy` | 0.95 | 0.90 |
| `cls` contains `others` | 0.86 | 0.43 |
| `cls` contains `privilege` | 0.88 | 0.60 |
| `cls` contains `ext_msg` | 0.93 | -0.03 |
| `cls` contains `reach` | 0.88 | 0.55 |
| `cls` contains `commitment` | 1.00 | 1.00 |
| `cls` contains `info` | 0.91 | 0.31 |

Agreement is substantial on the consequence classes that carry most incidents (`destroy` κ 0.90,
`data_out` 0.66, `value` 0.61) and on the channel (`chan` 0.62). It is at chance on `neg`, `scale`, `zero`,
`undo`, `self_decl` and `burst`. High raw agreement with κ near zero (`neg` 0.81 / −0.04) comes from
skewed marginals: both coders mark most rows `false`, but not the same few `true`.

## Do the design results replicate?

| Quantity | First coding | Second coding |
|---|---|---|
| Incidents in scope (qualifying, reachable) | 34 | 39 |
| Best configuration | `design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-pure-policy-nothing-per-task` `design-option-per-action-snapshots-only-no` `design-option-short-hold-all-external-effects` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` |
| Hypothesis verdicts (17) | — | 15 same, 2 flip |

The two that flip from "holds" to "fails" on the second coding:

| Hypothesis | Decision it supported | Field it depends on (κ) |
|---|---|---|
| `hypothesis-commitments-class-adds-harm-coverage-gains`: a commitments class adds coverage | `decision-consequence-classes-eight-not-nine-commitments` (`design-option-eight-consequence-classes-plus-commitments`: the eight classes + commitments) | `cls`: the second coder also tags #31 and #43 with `value`, so the value class already meters them and a commitments class adds nothing |
| `hypothesis-agent-upfront-budget-catches-what-policy`: the agent declaring its own budget catches what policy cannot | `decision-agent-declares-own-budget-upfront-task` (`design-option-agent-declares-own-budget-up`) | `self_decl` (0.06) |

The other 15 verdicts, including every "fails" (per-call cap, deployment-wide window, checkpoint-only undo,
delay, a model deciding, MCP-only broker) and the largest "holds" (undo, cumulative budgets, egress-only
broker, recording the launcher), hold on both codings. Full second-coding tables:
design-tables-coder2.md (archived: `findings/2026-11-03-second-coder/design-tables-coder2.md`), design-results-coder2.json (archived: `findings/2026-11-03-second-coder/design-results-coder2.json`).

## What this changes

- The paper reports the design table as a fit that 15 of 17 verdicts survive under an independent coder,
  with κ per field, and marks `hypothesis-commitments-class-adds-harm-coverage-gains` and `hypothesis-agent-upfront-budget-catches-what-policy` as coder-dependent.
- `decision-agent-declares-own-budget-upfront-task` (`design-option-agent-declares-own-budget-up`, agent-declared budgets) now rests on the live declaration runs (`hypothesis-undeclared-tree-no-more-dangerous-declared`, `experiment-campaign-honest-utility-rerun-without-truncation`, `experiment-campaign-credential-broker-against-agent-key`), not on the corpus fit.
  The `experiment-declaration-pilot-episodes-design-preregistration-deviation` pilot already found agent declarations too loose (`experiment-campaign-credential-broker-against-agent-key`), and `decision-declarations-cover-consequence-classes-reads-never` changed what a declaration covers.
- `scale`, `zero`, `undo`, `self_decl`, `burst` and `neg` need a written codebook and a third, adjudicating pass
  before any result that depends on them is reported.
