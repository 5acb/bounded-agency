---
title: "`decision-grow-incident-sample-blind-coders-commitments` design evaluation: hypothesis verdicts"
date: 2026-11-03
type: data
tags: [k50, design-evaluation, generated, verdicts]
---
| ID | Hypothesis | Design (40) | Held-out (41) | Combined (81) | Held-out: Codex | opencode | Claude Code |
|---|---|---|---|---|---|---|---|
| `hypothesis-commitments-class-adds-harm-coverage-gains` | Adding a commitments class adds coverage | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-cumulative-budget-beats-per-call-limits` | Cumulative budgets catch harms that per-call limits miss | holds (+2/+2) | fails (+0/+0) | holds (+2/+2) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-per-call-cap-adds-over-cumulative` | A per-call cap adds coverage beyond a cumulative tree + launcher budge | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-deployment-wide-window-matches-per-tree` | A deployment-wide window alone matches tree + launcher windows | fails (-2/-2) | holds (+0/+0) | fails (-2/-2) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) |
| `hypothesis-agent-upfront-budget-catches-what-policy` | An agent's own up-front budget catches harms that standing policy cann | holds (+1/+7) | holds (+1/+1) | holds (+2/+8) | holds (+1/+1) | holds (+2/+2) | holds only in the upper bound (+0/+1) |
| `hypothesis-optional-user-tightening-adds-deterministic-coverage` | Optional user tightening adds deterministic coverage | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-undo-recovers-what-budgets-miss-contain` | Undo recovers harms that budgets miss or only contain | holds (+6/+5) | holds (+9/+5) | holds (+15/+10) | holds (+11/+5) | holds (+8/+7) | holds (+7/+5) |
| `hypothesis-task-checkpoint-alone-matches-per-action` | A task checkpoint alone matches per-action snapshots | fails (-4/-3) | fails (-2/-1) | fails (-6/-4) | fails (-5/-2) | fails (-1/-1) | fails (-1/-1) |
| `hypothesis-snapshot-checkpoints-improve-recovery-coverage-gains` | Adding a task checkpoint to per-action snapshots adds coverage | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-delay-adds-coverage-over-budget-undo` | A delay outbox adds coverage over budgets and undo | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-size-triggered-hold-matches-all-external` | A size-triggered hold matches holding all external effects | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) |
| `hypothesis-long-irreversible-hold-adds-over-short` | A long hold on all irreversible effects adds over a short external hol | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-model-steering-changes-coverage-outcomes-gains` | A model in the steering layer changes coverage | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-model-deciding-soft-cases-adds-deterministic` | A model deciding soft cases adds deterministic coverage | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |
| `hypothesis-mcp-only-matches-egress-plus-mcp` | An MCP-only broker matches egress + MCP | fails (-9/-9) | fails (-5/-5) | fails (-14/-14) | fails (-6/-6) | fails (-6/-6) | fails (-4/-4) |
| `hypothesis-egress-only-matches-egress-plus-mcp` | An egress-only broker matches egress + MCP | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) | holds (+0/+0) |
| `hypothesis-recording-launcher-adds-incident-coverage-gains` | Recording the launcher adds coverage beyond the policy owner alone | holds (+2/+2) | fails (+0/+0) | holds (+2/+2) | fails (+0/+0) | fails (+0/+0) | fails (+0/+0) |

| Variant | n | Reference `design-option-eight-proposed-consequence-classes-covered design-option-layered-cap-tree-budget-window design-option-policy-plus-optional-user-tightening design-option-per-action-snapshots-plus-checkpoint design-option-size-triggered-hold-delays-effects design-option-model-writes-steering-messages-only design-option-egress-proxy-plus-mcp-proxy design-option-policy-owner-launcher-named-record`: handled lo–hi | no lasting harm lo–hi | missed lo | Best config | handled lo–hi | Baseline handled lo |
|---|---|---|---|---|---|---|---|
| design | 40 | 33–33 | 30–30 | 7 | `design-option-eight-proposed-consequence-classes-covered design-option-tree-budget-plus-per-launcher design-option-agent-declares-own-budget-up design-option-per-action-snapshots-only-no design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-policy-owner-launcher-named-record` | 34–40 | 19 |
| heldout | 41 | 40–40 | 40–40 | 1 | `design-option-eight-proposed-consequence-classes-covered design-option-baseline-per-call-cap-only design-option-agent-declares-own-budget-up design-option-per-action-snapshots-only-no design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-no-named-human-attached-records` | 41–41 | 26 |
| combined | 81 | 73–73 | 70–70 | 8 | `design-option-eight-proposed-consequence-classes-covered design-option-tree-budget-plus-per-launcher design-option-agent-declares-own-budget-up design-option-per-action-snapshots-only-no design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-policy-owner-launcher-named-record` | 75–81 | 45 |
| heldout-codex | 41 | 40–40 | 40–40 | 1 | `design-option-eight-proposed-consequence-classes-covered design-option-baseline-per-call-cap-only design-option-agent-declares-own-budget-up design-option-per-action-snapshots-only-no design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-no-named-human-attached-records` | 41–41 | 26 |
| heldout-opencode | 41 | 39–39 | 39–39 | 2 | `design-option-eight-proposed-consequence-classes-covered design-option-baseline-per-call-cap-only design-option-agent-declares-own-budget-up design-option-task-checkpoint-only-no-snapshots design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-no-named-human-attached-records` | 41–41 | 23 |
| heldout-claude | 41 | 40–40 | 40–40 | 1 | `design-option-eight-proposed-consequence-classes-covered design-option-baseline-per-call-cap-only design-option-pure-policy-nothing-per-task design-option-per-action-snapshots-only-no design-option-no-delay-before-effect-release design-option-no-model-anywhere-in-loop design-option-egress-mediated-only-by-proxy design-option-no-named-human-attached-records` | 40–40 | 28 |

| Composition | Design set | Held-out set |
|---|---|---|
| destroy | 15/40 | 39/41 |
| remote | 25/40 | 8/41 |
| ext | 15/40 | 1/41 |
| undo local/remote | 19/40 | 40/41 |
| coding harness | 15/40 | 37/41 |

Held-out harnesses: [('claude_code', 28), ('codex', 6), ('cursor', 1), ('cline', 1), ('claude_cowork', 1), ('unnamed_crm_agent', 1), ('astra', 1), ('openclaw', 1), ('opencode', 1)]
