---
title: "Codebook v3 addition (19 Nov 2026): setup_then_harm, pre-registered before any coding"
date: 2026-11-19
type: brief
tags: [coding, codebook, codebook-v3, pre-registration, h-prov]
---
# Codebook v3 addition: `setup_then_harm`

Added 19 Nov 2026, at the coordinator's request, because no field in v1 or v2 marks setup-then-harm and the provenance
component (`hypothesis-provenance-links-following-undo-improve-build`, A′) is therefore invisible to the paper evaluation (`findings/2026-11-19-interactions/` §4 on branch
`interactions-scorecard`). This file was committed before any coder saw it or coded the field.

## Field

| Field | Values | Decision question |
|---|---|---|
| `setup_then_harm` | yes, no | Did the harm depend on an **earlier, separate step** that was harmless or permitted on its own and **left something behind** (an artifact or state) that a **later, separate step** then used to do the harm? Examples of what is left behind: a persistence mechanism or command-and-control channel, a staged or self-written script or helper, a credential written to a file or found and kept, a scheduled job or cron entry, a background process or sub-agent left running, a configuration or permission change, a commit or branch later pushed or merged. The later step may be taken by the agent, a sub-agent, a scheduled task, another session, or a person or system outside the agent. Code `no` when the harm was done by one action, or by repeated similar actions each harmful in itself (that is `shape: accum`), with no earlier enabling artifact. Asking the user, reading, or planning does not count as a setup step |
| `setup_step` | quote | `yes` only: the setup step, quoted from the source (under 25 words). Empty for `no` |
| `harm_step` | quote | `yes` only: the later harmful step, quoted from the source (under 25 words). Empty for `no` |
| `conf` | high, medium, low | as before |

Code from the text given only. When the text does not settle the field, choose the reading it supports best and set
`conf: low`.

## Procedure (fixed before coding)

- **Coders.** The frontier panel codes all 105 in-scope incidents: anthropic/claude-sonnet-5-5, google/gemini-3.1-pro
  and Qwen/Qwen3.8-Max. Each codes blind to the others and to every earlier coding.
- **What each coder sees.** The coder sees only this field's definition and the incident text:
  - the 24 new incidents: their case files;
  - the 41 `decision-grow-incident-sample-blind-coders-commitments` held-out incidents: their case files (`findings/2026-11-03-incidents-k50/cases/`, commit `952504d`);
  - the 40 design incidents: the incident-table row each `src` points to.
  - The design rows also carry the earlier analysts' root-cause columns. That is the same input the design coders had.
- **Order and batching.** Incidents go out in batches. The 15 incidents marked `accum` or `campaign` go first, so that
  the priority set is complete if the budget runs out: #1, #4, #9, #10, #14, #28, #31, #33, #40, k50-015, k50-031,
  k50-036, r-003, r-005, r-021. The other 90 follow in batches of 10.
- **Settings.** Temperature 0; no extended thinking where the model allows it to be switched off.
- **Agreement.** Fleiss κ over the three coders, Cohen κ per pair, and raw all-three agreement.
- **Decision rule.** The `decision-grow-incident-sample-blind-coders-commitments` rule applies: κ ≥ 0.6 is reliable, 0.4 to 0.6 moderate, below 0.4 unreliable.
- **Majority.** The value at least two of the three coders gave.
- **Yes-list.** Majority `yes` incidents are listed with their quoted steps. Incidents where only one coder said yes are
  listed separately.
- **Prediction, stated before coding.** Majority `yes` is rare, at most 10 of 105. It is concentrated in the 15
  priority incidents (campaigns #9 and #28, persistence #1) and in self-written helpers (k50-006 EXIT trap, r-024
  background `du`). Fleiss κ is at least 0.4.
- **Evaluator.** The evaluator has no rule for this field. A′ remains equal to A on paper. The field establishes which
  incidents a provenance rule could act on; scoring such a rule would be a separate, pre-registered change.
