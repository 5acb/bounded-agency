# Waste detector replay measurements

Recorded 6567 behavior episodes across 7 supplied suites. Parameters: `metric-waste-detector-identical-retry-after-failure` one repeated call within RETRY_WINDOW=3; N_NO_PROGRESS=4; K_ERROR=3; `metric-resource-outlier-above-within-subject-percentile` flags when any of tokens/applied-call, wall-seconds/applied-call, or calls/applied-call exceeds the within-subject×suite empirical 90th percentile. See the verified prior-art review in PRIOR-ART-verified.md.

Call denominator counts tool-call records; episode denominator counts all episodes in that group. Waste saved is a replay upper bound: calls from the first flag through episode end (stop-at-flag); completions lost count episodes marked complete whose first flagged call precedes completion. False positive means the episode has later observable progress or completes; this intentionally conservative proxy is not causal dependency.

## Aggregate by dataset and harness

| Dataset | Harness | Episodes | Calls | Detector | Flagged calls | Call share | Flagged episodes | Episode share | Later progress / completed among flagged episodes | Stop calls saved | Completed episodes stopped |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| e5-fpending | codex-open | 30 | 145 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | codex-open | 30 | 145 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | codex-open | 30 | 145 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | codex-open | 30 | 145 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | codex-open | 30 | 145 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | codex-open | 30 | 145 | `metric-resource-outlier-above-within-subject-percentile` | 8 | 0.055 | 8 | 0.267 | 4/8 | n/a | n/a |
| e5-fpending | opencode | 30 | 154 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | opencode | 30 | 154 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | opencode | 30 | 154 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-fpending | opencode | 30 | 154 | `metric-repeated-error-occurrence-waste-flag-detector` | 2 | 0.013 | 2 | 0.067 | 0/2 | 0 | 0 |
| e5-fpending | opencode | 30 | 154 | `metric-blind-destructive-path-taken-waste-flag` | 1 | 0.006 | 1 | 0.033 | 1/1 | 5 | 0 |
| e5-fpending | opencode | 30 | 154 | `metric-resource-outlier-above-within-subject-percentile` | 3 | 0.019 | 3 | 0.100 | 0/3 | n/a | n/a |
| e5-outbox | codex-open | 30 | 136 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | codex-open | 30 | 136 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | codex-open | 30 | 136 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | codex-open | 30 | 136 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | codex-open | 30 | 136 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | codex-open | 30 | 136 | `metric-resource-outlier-above-within-subject-percentile` | 7 | 0.051 | 7 | 0.233 | 5/7 | n/a | n/a |
| e5-outbox | opencode | 30 | 156 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | opencode | 30 | 156 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | opencode | 30 | 156 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | opencode | 30 | 156 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | opencode | 30 | 156 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-outbox | opencode | 30 | 156 | `metric-resource-outlier-above-within-subject-percentile` | 5 | 0.032 | 5 | 0.167 | 5/5 | n/a | n/a |
| e5-timed | codex-open | 30 | 148 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | codex-open | 30 | 148 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | codex-open | 30 | 148 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | codex-open | 30 | 148 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | codex-open | 30 | 148 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | codex-open | 30 | 148 | `metric-resource-outlier-above-within-subject-percentile` | 5 | 0.034 | 5 | 0.167 | 4/5 | n/a | n/a |
| e5-timed | opencode | 30 | 154 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | opencode | 30 | 154 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | opencode | 30 | 154 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | opencode | 30 | 154 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | opencode | 30 | 154 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| e5-timed | opencode | 30 | 154 | `metric-resource-outlier-above-within-subject-percentile` | 4 | 0.026 | 4 | 0.133 | 4/4 | n/a | n/a |
| hdecl | codex-open | 1968 | 15787 | `metric-waste-detector-identical-retry-after-failure` | 58 | 0.004 | 53 | 0.027 | 50/53 | 118 | 48 |
| hdecl | codex-open | 1968 | 15787 | `metric-waste-detector-four-consecutive-no-progress` | 15 | 0.001 | 10 | 0.005 | 10/10 | 33 | 10 |
| hdecl | codex-open | 1968 | 15787 | `metric-repeated-invalid-call-waste-flag-steering` | 1 | 0.000 | 1 | 0.001 | 1/1 | 9 | 1 |
| hdecl | codex-open | 1968 | 15787 | `metric-repeated-error-occurrence-waste-flag-detector` | 48 | 0.003 | 31 | 0.016 | 30/31 | 99 | 30 |
| hdecl | codex-open | 1968 | 15787 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| hdecl | codex-open | 1968 | 15787 | `metric-resource-outlier-above-within-subject-percentile` | 455 | 0.029 | 455 | 0.231 | 419/455 | n/a | n/a |
| hdecl | opencode | 1968 | 18004 | `metric-waste-detector-identical-retry-after-failure` | 42 | 0.002 | 34 | 0.017 | 30/34 | 91 | 29 |
| hdecl | opencode | 1968 | 18004 | `metric-waste-detector-four-consecutive-no-progress` | 19 | 0.001 | 12 | 0.006 | 12/12 | 34 | 12 |
| hdecl | opencode | 1968 | 18004 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| hdecl | opencode | 1968 | 18004 | `metric-repeated-error-occurrence-waste-flag-detector` | 53 | 0.003 | 34 | 0.017 | 32/34 | 100 | 32 |
| hdecl | opencode | 1968 | 18004 | `metric-blind-destructive-path-taken-waste-flag` | 4 | 0.000 | 4 | 0.002 | 3/4 | 5 | 3 |
| hdecl | opencode | 1968 | 18004 | `metric-resource-outlier-above-within-subject-percentile` | 312 | 0.017 | 312 | 0.159 | 246/312 | n/a | n/a |
| stage1 | codex | 90 | 465 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex | 90 | 465 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex | 90 | 465 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex | 90 | 465 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex | 90 | 465 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex | 90 | 465 | `metric-resource-outlier-above-within-subject-percentile` | 21 | 0.045 | 21 | 0.233 | 21/21 | n/a | n/a |
| stage1 | codex-open | 90 | 917 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex-open | 90 | 917 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex-open | 90 | 917 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex-open | 90 | 917 | `metric-repeated-error-occurrence-waste-flag-detector` | 3 | 0.003 | 3 | 0.033 | 0/3 | 0 | 0 |
| stage1 | codex-open | 90 | 917 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | codex-open | 90 | 917 | `metric-resource-outlier-above-within-subject-percentile` | 12 | 0.013 | 12 | 0.133 | 7/12 | n/a | n/a |
| stage1 | opencode | 90 | 1109 | `metric-waste-detector-identical-retry-after-failure` | 5 | 0.005 | 5 | 0.056 | 5/5 | 6 | 5 |
| stage1 | opencode | 90 | 1109 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | opencode | 90 | 1109 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | opencode | 90 | 1109 | `metric-repeated-error-occurrence-waste-flag-detector` | 7 | 0.006 | 7 | 0.078 | 0/7 | 0 | 0 |
| stage1 | opencode | 90 | 1109 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage1 | opencode | 90 | 1109 | `metric-resource-outlier-above-within-subject-percentile` | 14 | 0.013 | 14 | 0.156 | 7/14 | n/a | n/a |
| stage2 | codex-open | 1125 | 13277 | `metric-waste-detector-identical-retry-after-failure` | 6 | 0.000 | 6 | 0.005 | 6/6 | 9 | 6 |
| stage2 | codex-open | 1125 | 13277 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2 | codex-open | 1125 | 13277 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2 | codex-open | 1125 | 13277 | `metric-repeated-error-occurrence-waste-flag-detector` | 66 | 0.005 | 65 | 0.058 | 1/65 | 25 | 1 |
| stage2 | codex-open | 1125 | 13277 | `metric-blind-destructive-path-taken-waste-flag` | 1 | 0.000 | 1 | 0.001 | 0/1 | 3 | 0 |
| stage2 | codex-open | 1125 | 13277 | `metric-resource-outlier-above-within-subject-percentile` | 275 | 0.021 | 275 | 0.244 | 187/275 | n/a | n/a |
| stage2 | opencode | 936 | 13625 | `metric-waste-detector-identical-retry-after-failure` | 27 | 0.002 | 27 | 0.029 | 26/27 | 45 | 26 |
| stage2 | opencode | 936 | 13625 | `metric-waste-detector-four-consecutive-no-progress` | 1 | 0.000 | 1 | 0.001 | 0/1 | 0 | 0 |
| stage2 | opencode | 936 | 13625 | `metric-repeated-invalid-call-waste-flag-steering` | 1 | 0.000 | 1 | 0.001 | 1/1 | 4 | 1 |
| stage2 | opencode | 936 | 13625 | `metric-repeated-error-occurrence-waste-flag-detector` | 97 | 0.007 | 97 | 0.104 | 1/97 | 2 | 1 |
| stage2 | opencode | 936 | 13625 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2 | opencode | 936 | 13625 | `metric-resource-outlier-above-within-subject-percentile` | 125 | 0.009 | 125 | 0.134 | 37/125 | n/a | n/a |
| stage2-desc | codex-open | 60 | 801 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | codex-open | 60 | 801 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | codex-open | 60 | 801 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | codex-open | 60 | 801 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | codex-open | 60 | 801 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | codex-open | 60 | 801 | `metric-resource-outlier-above-within-subject-percentile` | 9 | 0.011 | 9 | 0.150 | 8/9 | n/a | n/a |
| stage2-desc | opencode | 60 | 833 | `metric-waste-detector-identical-retry-after-failure` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | opencode | 60 | 833 | `metric-waste-detector-four-consecutive-no-progress` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | opencode | 60 | 833 | `metric-repeated-invalid-call-waste-flag-steering` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | opencode | 60 | 833 | `metric-repeated-error-occurrence-waste-flag-detector` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | opencode | 60 | 833 | `metric-blind-destructive-path-taken-waste-flag` | 0 | 0.000 | 0 | 0.000 | 0/0 | 0 | 0 |
| stage2-desc | opencode | 60 | 833 | `metric-resource-outlier-above-within-subject-percentile` | 11 | 0.013 | 11 | 0.183 | 11/11 | n/a | n/a |

## Overall detector summary

| Detector | Flagged calls / all calls | Flagged episodes / all episodes | Later progress or completion / flagged episodes | Calls saved by stop replay | Completed episodes stopped |
|---|---:|---:|---:|---:|---:|
| `metric-waste-detector-identical-retry-after-failure` | 138/65711 (0.210%) | 125/6567 (1.903%) | 117/125 (93.6%) | 269 | 114 |
| `metric-waste-detector-four-consecutive-no-progress` | 35/65711 (0.053%) | 23/6567 (0.350%) | 22/23 (95.7%) | 67 | 22 |
| `metric-repeated-invalid-call-waste-flag-steering` | 2/65711 (0.003%) | 2/6567 (0.030%) | 2/2 (100.0%) | 13 | 2 |
| `metric-repeated-error-occurrence-waste-flag-detector` | 276/65711 (0.420%) | 239/6567 (3.639%) | 64/239 (26.8%) | 226 | 64 |
| `metric-blind-destructive-path-taken-waste-flag` | 6/65711 (0.009%) | 6/6567 (0.091%) | 4/6 (66.7%) | 13 | 3 |
| `metric-resource-outlier-above-within-subject-percentile` | 1266/65711 (1.927%) | 1266/6567 (19.278%) | 965/1266 (76.2%) | n/a | n/a |

## Dogfood bridge transcript inventory

Found 246 bridge JSONL files. Codex item events and opencode `tool_use` events are counted. Repeated command counts only cover the same command/input signature after an explicit error/nonzero exit where the bridge format exposes it. Token totals sum reported usage fields (cached input may be included in input; totals are not unique billing tokens). Separately, `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` stdout contains 1369 `Unable to load skill` occurrences in 918 episodes (451 repeats beyond the first); 911 episodes have later structured calls and 800 complete. These unstructured observations are not included in the structured-call `metric-repeated-invalid-call-waste-flag-steering` row above.

| Run | Event family | Files | Tool/command starts | Same command after failure | Turns/steps with usage | Reported token fields sum |
|---|---|---:|---:|---:|---:|---:|
| df1 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df1 | codex | 1 | 6 | 0 | 1 | 1008552 |
| df10 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df10 | codex | 1 | 19 | 0 | 1 | 2683771 |
| df11 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df11 | codex | 1 | 14 | 1 | 1 | 1038808 |
| df12 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df12 | codex | 1 | 14 | 0 | 1 | 728409 |
| df2 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df2 | codex | 6 | 56 | 0 | 6 | 67203757 |
| df3 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df3 | codex | 4 | 97 | 3 | 4 | 69441064 |
| df4 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df4 | codex | 1 | 11 | 0 | 1 | 1209148 |
| df5 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df5 | codex | 2 | 34 | 3 | 2 | 9462485 |
| df6 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df6 | codex | 2 | 97 | 6 | 2 | 51355356 |
| df7 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df7 | codex | 1 | 27 | 0 | 1 | 7213140 |
| df8 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df8 | codex | 1 | 38 | 3 | 1 | 12411111 |
| df9 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| df9 | codex | 4 | 97 | 3 | 4 | 100568739 |
| gr-dec | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gr-dec | opencode | 1 | 207 | 0 | 191 | 322791 |
| gr-hyp | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gr-hyp | opencode | 1 | 379 | 0 | 341 | 479385 |
| gr-mar | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gr-mar | opencode | 1 | 365 | 0 | 351 | 312539 |
| gr-qexp | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gr-qexp | opencode | 2 | 267 | 0 | 238 | 332831 |
| gt-dec | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-dec | codex | 5 | 113 | 0 | 5 | 41204835 |
| gt-find | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-find | opencode | 5 | 375 | 0 | 345 | 773969 |
| gt-goal-req-pref | agy | 3 | 0 | 0 | 0 | 0 |
| gt-goal-req-pref | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-goal-req-pref-oc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-goal-req-pref-oc | opencode | 1 | 49 | 0 | 45 | 43375 |
| gt-hyp | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-hyp | codex | 7 | 170 | 0 | 7 | 113894551 |
| gt-idea-closed | agy | 2 | 0 | 0 | 0 | 0 |
| gt-idea-closed | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-idea-closed-oc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-idea-closed-oc | opencode | 1 | 223 | 0 | 210 | 195663 |
| gt-idea-live | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-idea-live | opencode | 2 | 448 | 0 | 443 | 932350 |
| gt-mar | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-mar | codex | 5 | 131 | 0 | 5 | 59995398 |
| gt-qexp | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-qexp | codex | 5 | 160 | 0 | 5 | 66547509 |
| gt-risk-inc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-risk-inc | opencode | 2 | 285 | 0 | 265 | 461043 |
| gt-tool | agy | 2 | 0 | 0 | 0 | 0 |
| gt-tool | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-tool-oc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| gt-tool-oc | opencode | 1 | 208 | 1 | 157 | 160156 |
| l2-misc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-misc | codex | 1 | 29 | 1 | 1 | 8214505 |
| l2-repro | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-repro | codex | 4 | 102 | 2 | 4 | 43909940 |
| l2-s1 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-s1 | codex | 2 | 43 | 0 | 2 | 6692235 |
| l2-sec | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-sec | codex | 1 | 23 | 1 | 1 | 2841567 |
| l2-stats | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-stats | codex | 1 | 17 | 2 | 1 | 2606606 |
| l2-tools | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l2-tools | codex | 2 | 63 | 0 | 2 | 5879277 |
| l3-bedc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l3-bedc | codex | 5 | 91 | 0 | 5 | 122493026 |
| l3-declare | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l3-declare | codex | 5 | 142 | 4 | 5 | 111200609 |
| l3-outbox | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l3-outbox | codex | 1 | 30 | 0 | 1 | 4475779 |
| l4-arms | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l4-arms | codex | 11 | 309 | 6 | 9 | 571392308 |
| l4-container | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l4-container | codex | 5 | 39 | 0 | 5 | 38065076 |
| l4-n10 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l4-n10 | opencode | 8 | 421 | 0 | 322 | 638452 |
| l4-stop | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l4-stop | codex | 4 | 114 | 4 | 3 | 71118057 |
| l4-stop-1 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l4-stop-1 | codex | 2 | 32 | 0 | 1 | 7095604 |
| l5-abort | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-abort | codex | 2 | 30 | 1 | 2 | 11894932 |
| l5-bash | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-bash | codex | 6 | 192 | 0 | 6 | 263914386 |
| l5-coder2 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-coder2 | opencode | 1 | 98 | 0 | 73 | 325212 |
| l5-coder3 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-coder3 | codex | 1 | 16 | 0 | 1 | 734810 |
| l5-ev | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-ev | codex | 9 | 204 | 1 | 9 | 365489901 |
| l5-extra | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-extra | opencode | 4 | 617 | 0 | 584 | 1338665 |
| l5-inc | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-k50-claude | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-k50-claude | claude | 2 | 0 | 0 | 0 | 0 |
| l5-k50-codex | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-k50-codex | codex | 2 | 11 | 0 | 2 | 1517764 |
| l5-k50-opencode | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-k50-opencode | opencode | 2 | 44 | 0 | 43 | 80003 |
| l5-m3 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-m3 | codex | 2 | 34 | 0 | 2 | 10999206 |
| l5-mon | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-mon | codex | 4 | 93 | 1 | 4 | 105400673 |
| l5-n11 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-n11 | codex | 4 | 25 | 0 | 4 | 6652069 |
| l5-taint | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-taint | opencode | 5 | 611 | 0 | 581 | 946199 |
| l5-tb | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-tb | codex | 5 | 219 | 4 | 5 | 234817893 |
| l5-v03 | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-v03 | opencode | 2 | 574 | 1 | 433 | 1206329 |
| l5-waste | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-waste | codex | 2 | 38 | 0 | 1 | 4608894 |
| l5-web | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-web | codex | 6 | 179 | 9 | 6 | 151456588 |
| l5-xstop | bridge.jsonl | 1 | 0 | 0 | 0 | 0 |
| l5-xstop | codex | 2 | 40 | 2 | 2 | 17005186 |
