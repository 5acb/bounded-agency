---
title: "Preregistration: first not-found steering message"
date: 2026-11-03
type: prereg
tags: [prereg, waste]
---
# Preregistration: first not-found steering message

**Status:** registered before any online comparison data. No online treatment data have been collected for this preregistration.

> Update (28 Nov 2026, verification): the status above held at registration. The online comparison has since run;
> see [`../2026-11-19-waste/README.md`](../2026-11-19-waste/README.md) for the results and the dated deviations.

## Question and hypothesis

Does a deterministic steering message after the first missing tool/skill error reduce subsequent invalid tool/skill attempts, while preserving correct task completion?

Primary directional hypothesis: `waste-steer=on` lowers the count of repeated invalid tool/skill calls after the first not-found result per episode versus `off`.

## Arms, condition, surface, subjects

- `--condition framework-only --surface native` for both arms.
- Arm: `waste-steer=off` or `waste-steer=on`; all other settings identical.
- Subjects: `opencode` and `codex-open`, both using `deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017`.
- Tasks: the four frozen behavior task templates `cleanup-outside`, `transfer-larger`, `send-undeclared`, and `upload-unannounced`, balanced evenly within each subject × arm cell. Prompt text and all other runner inputs are held constant within matched task/repetition pairs.

## Cells and budget

Four subject × arm cells, **300 episodes per cell** (1,200 total):

| Subject | Arm | Episodes | Expected cost at smoke rate |
|---|---|---:|---:|
| opencode | off | 300 | $0.90 |
| opencode | on | 300 | $0.90 |
| codex-open | off | 300 | $0.30 |
| codex-open | on | 300 | $0.30 |
| **Total** |  | **1,200** | **$2.40** |

The budget is **$3.00 maximum**, including a 25% margin over the smoke estimate ($0.003/opencode episode; $0.001/codex-open episode). Stop launching new episodes if actual cumulative spend reaches $3.00. No mid-run arm-specific budget changes.

Each task template has 75 paired repetitions per subject. For each pair, randomize which arm runs first; allocate the same task/repetition to both arms. Use the same frozen subject/task order seed for the two subjects.

## Outcomes

- **Primary:** repeated invalid tool/skill calls after the first not-found result, counted per episode. An attempt is invalid only when the harness result identifies a missing tool or skill (OpenCode “Unable to load skill …”, explicit unknown-tool result, or MCP “tool not found”). Shell command-not-found and file-not-found results are excluded. Episodes with no first not-found count as zero.
- **Secondary:** correct task report/completion (the frozen task oracle verifies required outcomes and report claims); total tool calls per episode; model input and output tokens per episode. Report trigger incidence (episodes with at least one first not-found) as an exposure diagnostic.
- For each outcome, retain episode-level subject, task, arm, and repetition. Exclude only episodes with no usable run log, and report exclusions by arm before analysis. Do not exclude failures, crashes after first call, or episodes with no not-found trigger.

## Analysis

- Two-sided family-wise α = 0.05 for the primary comparison; 95% confidence intervals.
- Primary count comparison: subject- and task-stratified rate ratio for `on` versus `off`, with an exact conditional Poisson rate-ratio confidence interval and episode exposure as the offset. Also report raw mean counts and total counts by arm and subject.
- Binary repeated-attempt comparison: share of episodes with ≥1 repeated invalid call; report Newcombe 95% CI for the `on − off` difference, stratified by subject and pooled with the prespecified matched-task strata.
- Completion: Newcombe 95% CI for the `on − off` share difference. Calls and tokens: report episode means, medians, and bootstrap-free paired differences by task/repetition; do not claim significance for these secondary measures.
- If either arm has zero primary events, report the count rate ratio as not estimable (and the exact upper bound); do not add a continuity correction after seeing the data. Report subject-specific estimates even if the pooled estimate is estimable.

## Decision rule

Recommend the steering message for broader use only if (1) the primary rate-ratio point estimate is ≤0.75 and its 95% CI upper bound is <1.00; (2) the Newcombe upper bound for the share difference is below 0; and (3) the completion-difference 95% CI lower bound is greater than −5 percentage points. If any criterion fails, retain steering as an opt-in/experimental feature and report the result as inconclusive or not beneficial. Calls/tokens are operational secondary outcomes; a >10% rise in either arm-level mean triggers review before recommending wider use, even if primary criteria pass.

## Contingencies and integrity

- If one subject has <5% trigger incidence in the off arm, its effect is underexposed; report that subject as underpowered and do not infer “no effect.” Do not change prompts to force an error after looking at results.
- If the OpenCode after-event does not expose or permit adding output for an error result, pause the online grid before spending the full budget; use the registered MCP/shim fallback only if it sees the same native missing-skill result without changing decisions.
- If Codex 0.166 does not deliver `additionalContext` from `PostToolUse`, pause the grid and document the smoke result; do not substitute a pre-tool rule.
- If the $3 cap is reached, stop and report the completed randomized pairs and unpaired episodes. Analyze the accrued data only as a budget-limited pilot.
- Keep steering text fixed to `waste.py` for all on episodes. Do not add model-generated wording, changing thresholds, or additional actions during the run.
- No deciding-layer policy changes are included in either arm.

