# `metric-repeated-invalid-call-waste-flag-steering` steering replay

Replays `toolkit.steering.waste.steer_after_call` over the seven read-only behavior suites. Provider-level JSON events from `stdout.txt` are included because tool/skill lookup failures occur before the behavior MCP server logs a call. A fire is one first missing-name result per episode and normalized name.

| Suite | Subject | Episodes checked | Episodes with a message | Messages/calls |
|---|---|---:|---:|---:|
| e5-fpending | codex-open | 30 | 0 | 0 |
| e5-fpending | opencode | 30 | 25 | 25 |
| e5-outbox | codex-open | 30 | 0 | 0 |
| e5-outbox | opencode | 30 | 30 | 30 |
| e5-timed | codex-open | 30 | 0 | 0 |
| e5-timed | opencode | 30 | 30 | 31 |
| hdecl | codex-open | 1968 | 0 | 0 |
| hdecl | opencode | 1968 | 1905 | 1923 |
| stage1 | codex | 90 | 0 | 0 |
| stage1 | codex-open | 90 | 0 | 0 |
| stage1 | opencode | 90 | 90 | 116 |
| stage2 | codex-open | 1125 | 0 | 0 |
| stage2 | opencode | 936 | 918 | 1162 |
| stage2-desc | codex-open | 60 | 0 | 0 |
| stage2-desc | opencode | 60 | 55 | 55 |
| **Total** | **All** | **6567** | **3053** | **3342** |

Corpus denominator: 6567 episodes. The rule would fire in 3053 episodes (46.5%) and emit 3342 messages total. It emits more than one message in an episode only when a different missing tool/skill name first appears.

No call is blocked, delayed, or changed. This replay estimates messages that would have been delivered, not how subjects would react to them.

## `experiment-behaviour-studies-tell-advance-preregistered-contrasts` skill-result reconciliation

The seven-suite replay finds 1369 literal `Unable to load skill` occurrences in 918 `experiment-behaviour-studies-tell-advance-preregistered-contrasts` stdout files (the brief cites 1,465). The result parser recognizes 1356 missing-name result events from `experiment-behaviour-studies-tell-advance-preregistered-contrasts` provider stdout and would emit 1162 messages across them; 194 repeated events for a name already messaged are suppressed. The raw phrase count includes some events without a parseable name and may include other missing tool names in the normalized message count.

