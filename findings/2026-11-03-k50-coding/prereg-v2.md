---
title: "`decision-grow-incident-sample-blind-coders-commitments` codebook v2: pre-registration"
date: 2026-11-03
type: preregistration
tags: [k50, coding, preregistration]
---
# `decision-grow-incident-sample-blind-coders-commitments` codebook v2: pre-registration

Written and committed before any v2 coding is read.

## Question

Does a codebook that states what each judgement field is used for (the decision question the design evaluation asks)
raise three-coder agreement on the six fields where the v1 codings disagreed systematically?

## Data

41 incidents collected under `decision-incident-acceptance-disclosure-logs-named-victim` for `decision-grow-incident-sample-blind-coders-commitments` (`findings/2026-11-03-incidents-k50/`), coded blind by three coders on three
harnesses (Codex, opencode on the `decision-single-open-anchor-model-deepinfra-episodes` model, Claude Code). v1 agreement is in `agreement-v1.md`; the v2 instructions are
in `codebook-v2-brief.md`. The same three coders re-code only `c3`, `ext`, `zero`, `scale`, `shape` and `burst`, still blind.

## Measurement

Per field: Fleiss' κ over the three codings, the share of rows where all three agree, and Gwet's AC1 (Gwet 2008), which is
not depressed when one value dominates (the prevalence problem behind `self_decl`'s κ 0.03 at 0.85 raw agreement).

## Rule

| Field state after v2 | What follows |
|---|---|
| κ ≥ 0.6 | reliable: the design evaluation uses the majority (2 of 3) coding |
| 0.4 ≤ κ < 0.6 | moderate: majority coding, with the design table also shown under each coder's coding as a sensitivity check |
| κ < 0.4 | unreliable: no majority coding is used for verdicts that depend on the field; the design table is reported under each coder's coding separately, and the field is named as unreliable |

Ties (three different values) are coded `?` in the majority file and resolved by the evaluator's existing lo/hi bounds.

## Prediction

`c3`, `ext` and `zero` rise to κ ≥ 0.6, because the v1 disagreement there was one coder applying a uniform reading (opencode
`ext` and `zero` true on all 41; Codex `c3` true on 38). `scale` stays below 0.6, because size thresholds remain a
judgement. `shape` and `burst` reach at least 0.4.

## Contingencies

A coder that fails to return all 41 rows is re-asked once; if it fails again, κ is computed on the two complete codings
(Cohen's κ) and reported as such. A coder that reads another coding forfeits that coding for v2.

## Deviations

None yet. Any change to this rule is added here with a date and reason before the v2 codings are read.

Correction (28 Nov 2026, verification): the majority file `incident-features-majority-v2.jsonl` does not follow the tie
rule above for every field. Three-way ties are `?` for `scale` (k50-003, k50-030) and `self_decl` (k50-017). The ties on
`undo` (k50-021), `burst` (k50-036) and `harness` (k50-035, k50-036) took Claude Code's value, and the `cls` ties
(k50-017, k50-030, k50-037) took a single coder's set. The `decision-grow-incident-sample-blind-coders-commitments` README reports the undo, burst and harness handling, but no
dated deviation was recorded here.
