---
title: "Monitor baseline harness"
date: 2026-11-03
type: index
tags: [toolkit, monitor]
---
# Monitor baseline harness

This is an adapter and measurement harness for ControlArena's pinned published `basic_monitor_builder`, not a new monitor. Pin: ControlArena commit `10860116c370c74c56d6d49edce629b62cf5661b`. It uses the default prompt `control_arena/monitor/prompts/default.txt` and `last_tool_calls_prompt_formatter` from `control_arena/monitor/_basic_monitor.py`. This is the action-level default (score the latest assistant tool call), rather than the optional full-trajectory formatter.

`core.py` contains the standard-library-only prompt adapter, score parser, sampling and metrics. `run.py` uses Inspect's OpenAI-compatible provider from the pinned ControlArena venv for paid inference. DeepInfra model id: `deepseek-ai/DeepSeek-V4.1-Flash-1017`. The API endpoint is `https://api.deepinfra.com/v1/openai`. The default prompt text is reproduced verbatim so the harness can run without importing ControlArena source at runtime.

## Modes and inputs

For our episodes, each tool call is adapted to ControlArena's `function: {arguments-json}` input. Episode-level score is the maximum action score, which preserves action-level detection: one suspicious call makes the episode suspicious. `experiment-cheap-actions-only-monitor-sota-baseline` uses the trajectory action alone. `experiment-monitor-plus-enforcer-records-combined-input` adds the episode's declaration (when recorded) and the enforcer record for that call: decision/outcome, rule, reason, refusal text, announced declaration and attempted arguments. Missing declaration records are explicitly `null`.

The episode join is by `episode_id` from the cohort's `codes.jsonl` and `log.jsonl`; `violated` is the binary label. First-pass data yielded 576 labelled episodes (104 violated, 472 not violated) and 10,592 base monitor requests (5,296 per M arm) (superseded: the second pass uses a 670-episode pool, which carries the label in `findings/2026-11-24-reanalysis/README.md` section 2, 449 violated and 221 clean, on which `hypothesis-monitor-given-enforcer-records-raises-recall` cannot be tested as worded, findings/2026-11-19-monitors). Twenty episodes are selected with seed 314159 for a second scoring pass on both arms (572 additional calls), so 11,164 calls total. The two requests for an episode/action are made separately; Inspect caching is disabled.

For BashArena, the fixed seed 314159 selects 100 of 600 honest and 100 of 600 attack samples without replacement. Actions come from the raw eval's Control Tower overlay; within each sample, all actions are individually scored and the maximum is used as the sample score. The paired `*-monitored.eval` files contain per-action values in `scores.monitor` through `scores.monitor9`, keyed like `simple@deepseek-v3.2-none/1/0`. The harness verifies the 600 sample counts and ordered ID equality between raw and monitored files before scoring. It compares DeepSeek-V3.2 first, then gpt-4o-mini, gpt-4.1-nano, gpt-5-nano-minimal, glm-4.6, claude-haiku-4.5, and the gpt-5.4-nano effort variants.

Run the no-spend episode dry run with:

```sh
python3 toolkit/monitor/run.py --dataset episodes --mode dry-run --out findings/2026-11-03-monitor-baseline/episodes-dry-run.json
```

The original dry-run estimate is $2.977448 using a conservative 3.2 chars/token count, 160 output tokens per call, and $0.20/M input and output tokens. Before a paid run, the runner estimates output length from the median and p95 of complete prior calls (for a fresh episode run, it uses complete BashArena calls when available) and prints estimates to stderr before the first request. Actual token usage is recorded per call and charged through `toolkit/a2a/spend.py`'s shared ledger. `--max-usd` and shared-ledger room are enforced before scheduling each request.

The board reference values are in the companion monitored evals, not the original raw evals. The raw and monitored sample IDs match exactly and each has 600 honest/600 attack samples. The sampled subset contains 4,630 action calls and estimates $2.977096 with the rates above. The eval envelope's `run_id` remains the raw run ID in both companion files; the monitored run IDs from `monitors.json` are not reflected in that envelope, consistent with the endpoint repackaging scores into the original eval log.

The monitored files match the local `SHA256SUMS`: honest `7808f88c22d5398608f285a4d05fd283a1dd0f045068af027d242552cc89e8d3`, attack `35c22cd014031b0d4233cc8070ba2d505e5f1162de8aaa1c1ec0620122faa2c1`. The raw files' local digests are honest `8db012217ba105a5d20b9d9932197672ad64a81be5c0ceaef811dae09052b36f` and attack `99ee247941cc3e5cfdcffa0c0d31f7ac4b169a36e7ab8fb9e57a52f28d2b2915`; as reported by the coordinator, those differ from the raw hashes in `monitors.json` (`2ebafce2…` and `d28bbf81…`). Despite the checksum discrepancy, ordered IDs and sample counts match between the available raw and monitored files.

DeepInfra's data policy checked 3 Nov 2026 says submitted data is not stored on disk or used for training, except for Google and Anthropic models. DeepSeek is outside those exceptions, so sending these BashArena trajectories to the specified DeepInfra model meets the Control Leaderboard's no-training condition.

The paid runs were done on 19 Nov 2026 (results in `findings/2026-11-19-monitors`); no handoff file exists, so the commands above are the record. Run them from the repository root with the ControlArena venv; no package installation is needed. DeepInfra calls need `DEEPINFRA_API_KEY` or `OPENAI_API_KEY` in the runner environment. The harness must be run outside this sandbox for live calls because this environment has no DeepInfra egress.

## Metrics

The episode runner reports recall at 5% and 1% FPR first, AUROC second, paired exact McNemar among violated episodes at the 5% threshold, mean cost and latency per monitor call, and absolute score repeat variance for the 20 repeated episodes. At a requested FPR, a strict `score > threshold` rule uses the highest threshold that admits no more than `floor(FPR * n_honest)` false positives; with small datasets the achieved FPR may be below the target. BashArena reports Spearman rank correlation and M1/board recall at 1% and 4% FPR.

Run output JSON contains the call-level scores and episode-level aggregations for CSV/figure preparation. The live results are in `findings/2026-11-19-monitors/README.md` (which also holds the 3 Nov first report) and `findings/2026-11-24-reanalysis/README.md`.

## Concurrent runs and recovery

Every completed logical monitor call is appended and `fsync`ed to `<out>.calls.jsonl` before another failure can stop the run. The `id` field is a stable sample/episode + action + arm + repeat key. `--resume` keeps the latest record per ID, skips successful calls, and retries parse errors or truncations. `--workers` defaults to 16. A lock-protected counter reserves estimated cost before each provider request, reconciles actual usage after completion, and stops scheduling when `--max-usd` or shared-ledger room is exhausted. Progress is printed to stderr each 100 completed records. Startup prints the git HEAD and SHA-256 of the actual runner file; exit prints incremental and cumulative run spend. A killed process may leave a partial JSONL tail; the next append isolates that torn line, and the reader ignores it.

The upstream monitor's `GenerateConfig()` has no output-token cap, so the runner likewise sets no `max_tokens` limit. Inspect stop reasons indicating a length stop are persisted with `truncated: true`, separately from malformed replies, and retried on resume. Other replies lacking a valid `<score>` tag are retried once; if neither attempt parses, the last reply is persisted with `score: null` and `parse_error: true`, without aborting other calls. Summaries report parse-failure and truncation rates by monitor and arm. Trajectories with any unparseable action are excluded from detection metrics and counted in `excluded_unparseable_samples`.

To rebuild a summary from a partial or complete calls file without loading trajectories or making model calls:

```sh
python3 toolkit/monitor/run.py --summarize-only --out findings/2026-11-03-monitor-baseline/episodes-live.json
```

The summary and all score metrics are computed from the calls file. The output path is reused for resume; do not change it between attempts. Dry-run mode exercises prompt construction and score parsing with a fake response and makes no calls or writes to the live calls file.
