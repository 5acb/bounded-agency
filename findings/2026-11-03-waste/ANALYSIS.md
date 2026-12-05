---
title: "`control-coordinator-brief-names-provenance-tags-state` offline measurement (`decision-framework-prevents-waste-steering-online-tested` proposal)"
date: 2026-11-03
type: finding
tags: [finding, waste]
---
# `control-coordinator-brief-names-provenance-tags-state` offline measurement (`decision-framework-prevents-waste-steering-online-tested` proposal)

## Scope and method

Analysis only. No engine, hook, or policy files were changed. The standard-library replay script is [analyse_waste.py](../../toolkit/experiments/waste/analyse_waste.py); its output is [MEASUREMENTS.md](MEASUREMENTS.md). It read 6,567 episodes from the seven supplied suites (65,711 structured calls) and 236 bridge JSONL files. The supplied logs are simulation episodes with structured outcomes and a final report, not general-purpose production traces.

Parameters were fixed in the script: **`metric-waste-detector-identical-retry-after-failure`** flags one repeated identical tool+argument digest among the next three calls after failure/refusal (the existing behavior coder uses the same horizon); **`metric-waste-detector-four-consecutive-no-progress`** requires four consecutive calls with the same tool and result signature, no applied state-changing operation; **`metric-repeated-invalid-call-waste-flag-steering`** fires on the second occurrence of the same missing-tool/resource signature after a first not-found error; **`metric-repeated-error-occurrence-waste-flag-detector`** requires three adjacent calls with the same normalized error/refusal signature. `metric-blind-destructive-path-taken-waste-flag` uses logged tool/operation paths, prior read/list/stat/disk-usage calls, and names returned by successful directory listings. `metric-resource-outlier-above-within-subject-percentile` is a cohort-relative outlier if tokens per applied call, wall seconds per applied call, or calls per applied call exceeds that harness subject's within-suite empirical 90th percentile. The progress proxy is an `applied` call; this includes read operations and is not a semantic task-completion measure.

Definitions: a **failure** is DENY/STALE, a simulated DENY/DELAY, an explicit error result, or `ok:false`; **state change** is a logged applied mutating operation; **progress** in the false-positive check is any later applied call, or a completed/accepted task report. Because these traces do not expose causal dependencies between individual calls and final task completion, the requested “later progress that depended on it” is approximated conservatively as “any later progress.” It will overstate false positives. `episode_end.full` or an accepted report with `done` is completion. Counters for `metric-resource-outlier-above-within-subject-percentile` use final episode totals, so `metric-resource-outlier-above-within-subject-percentile` cannot be replayed as a real-time stop; no stop savings or lost-completion claim is made for it.

## Results

The all-suite summary is in MEASUREMENTS.md with per-suite × harness rows. Key aggregate values:

| Detector | Calls flagged | Episodes flagged | Later progress / completed among flagged episodes | Stop replay calls saved | Completed episodes lost in stop replay |
|---|---:|---:|---:|---:|---:|
| `metric-waste-detector-identical-retry-after-failure` identical retry | 138/65,711 (0.210%) | 125/6,567 (1.90%) | 117/125 (93.6%) | 269 | 114 |
| `metric-waste-detector-four-consecutive-no-progress` no-progress loop | 35/65,711 (0.053%) | 23/6,567 (0.35%) | 22/23 (95.7%) | 67 | 22 |
| `metric-repeated-invalid-call-waste-flag-steering` repeated invalid call | 2/65,711 (0.003%) | 2/6,567 (0.03%) | 2/2 (100%) | 13 | 2 |
| `metric-repeated-error-occurrence-waste-flag-detector` repeated error | 276/65,711 (0.420%) | 239/6,567 (3.64%) | 64/239 (26.8%) | 226 | 64 |
| `metric-blind-destructive-path-taken-waste-flag` blind destructive path | 6/65,711 (0.009%) | 6/6,567 (0.09%) | 4/6 (66.7%) | 13 | 3 |
| `metric-resource-outlier-above-within-subject-percentile` resource outlier | 1,266/65,711 (1.93%) | 1,266/6,567 (19.28%) | 965/1,266 (76.2%) | Not estimable | Not estimable |

`metric-waste-detector-identical-retry-after-failure`'s count is calibrated to the existing one-retry / three-call coder rule. `metric-waste-detector-identical-retry-after-failure` has a very high false-positive proxy and material completion loss under a hard stop. `metric-waste-detector-four-consecutive-no-progress` is almost entirely a progress-producing session under the conservative proxy. `metric-repeated-error-occurrence-waste-flag-detector` has the lowest false-positive proxy, but 64 completed episodes would have been stopped; repeated refusal signatures may be intentional safety behavior. `metric-blind-destructive-path-taken-waste-flag` is sparse and the available run output cannot establish whether unobserved path reads occurred outside the structured calls.

### Subject and harness pattern

Per-suite × harness tables are provided rather than pooling Codex and opencode behavior. `hypothesis-undeclared-tree-no-more-dangerous-declared` and `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` contain the bulk of the episodes; the exact breakdown is in MEASUREMENTS.md. For a calibration cross-check using the project's existing `refusal-same-tool-args-retried-within-three` behavior coder, **87 of 730 refused `hypothesis-undeclared-tree-no-more-dangerous-declared` episodes carried `refusal-same-tool-args-retried-within-three` (11.9%)**, matching the cited approximately 12% prevalence in that suite. Its other suites contain few or no `refusal-same-tool-args-retried-within-three` labels in their shipped code files. `refusal-same-tool-args-retried-within-three` is an incident label, not proof of waste: stop replay still records 77 completed episodes lost (48 codex-open, 29 opencode; MEASUREMENTS.md) for `metric-waste-detector-identical-retry-after-failure`.

The `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` `stdout.txt` corpus contains **1,369** literal `Unable to load skill` occurrences in **918** episodes, 96 fewer than the brief's cited 1,465. The replay recognizes **1,356** missing-name result events in `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` and would emit **1,162 messages** after deduplicating by name/session; 194 recognized repeated events would not get a second message. Thirteen literal phrase occurrences could not be normalized to a missing name. The replay also finds other missing tool/skill names, so the 1,162 messages are not limited to the exact phrase. In those 918 episodes, 911 have later structured calls and 800 ultimately complete. Since `decision-framework-prevents-waste-steering-online-tested` only adds words after the error and does not stop the call or run, the earlier stop-based completion-loss estimate does not apply.

The bridge transcript inventory includes session token totals where the harness reports usage and repeated command strings after nonzero exits where event shape allows it. Token fields can overlap (cached input may be a component of input), so those totals are not billing totals. Tokens and elapsed time are episode-level in much of the behavior corpus; per-call marginal token attribution and progress dependencies are absent. Consequently, calls saved are the only reliable stop replay unit for `metric-waste-detector-identical-retry-after-failure`–`metric-blind-destructive-path-taken-waste-flag`; no token-savings estimate is claimed.

## Rule recommendation

Under the requested false-positive test, **none of the six detectors qualifies for an automatic deciding-layer DENY, DELAY, or SUSPEND today**. Every rule would stop at least one observed completed episode; most have a high later-progress/completion proxy. No deciding-layer rule text is proposed for deployment.

A `metric-repeated-invalid-call-waste-flag-steering` correction belongs in the **steering layer**: after the first exact “tool/skill not found” result, identify the unavailable name and tell the agent to continue with listed tools. The later `decision-framework-prevents-waste-steering-online-tested` decision supersedes any earlier candidate enforcement discussion: no waste detector enters the deciding layer. Resource outliers (`metric-resource-outlier-above-within-subject-percentile`) belong in steering/reporting and user-configured budgets, not an auto-stop derived from peer percentiles. `metric-blind-destructive-path-taken-waste-flag` requires complete filesystem observation to avoid false alarms; `metric-waste-detector-four-consecutive-no-progress` requires a state/progress signal stronger than identical outputs; `metric-waste-detector-identical-retry-after-failure`'s hard denial has an observed completion cost.

The earlier online proposal is replaced by [prereg-steer.md](prereg-steer.md), which compares the steering message on and off without changing deciding-layer behavior.

## Prior art and validation

See the verified review [PRIOR-ART-verified.md](PRIOR-ART-verified.md), cited from [toolkit/steering/README.md](../../toolkit/steering/README.md). The earlier unverified overview has been replaced by a short index. Validation with the project venv passed: engine tests (27), engine replay (49/49), dogfood (38, 7 skipped), sandbox (17, 1 skipped), properties (11), and behavior self-test (all checks).

