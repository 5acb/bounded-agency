---
title: "Monitors: the 3 Nov baseline, the predictive monitor, the 19 Nov frontier and agentic arms, and the 24 Nov label caveat"
date: 2026-11-19
type: finding
tags: [finding, monitors, monitor-baseline, m3-jepa]
---
# Monitors: baseline, predictive monitor, enforcer-record arms and the label caveat

This is the one record for the monitor experiments. It merges the former `findings/2026-11-03-monitor-baseline/`
and `findings/2026-11-03-m3-jepa/` READMEs; the data file of the second stays in
[`../2026-11-03-m3-jepa/evaluation-gpu-3nov.json`](../2026-11-03-m3-jepa/evaluation-gpu-3nov.json).

| Date | Part | Where in this file |
|---|---|---|
| 3-4 Nov 2026 | Published cheap monitor with and without enforcer records (`experiment-cheap-actions-only-monitor-sota-baseline`, `experiment-monitor-plus-enforcer-records-combined-input`), 576 episodes and BashArena | [3 Nov baseline](#3-nov-baseline-the-published-monitor-with-and-without-enforcer-records) |
| 3 Nov 2026 | Next-action predictor on a small encoder (`experiment-small-learned-embedding-predictor-monitor-jepa`): AUROC 0.828, below nearest neighbour 0.892 | [3 Nov predictive monitor](#3-nov-predictive-monitor-minilm-next-action-predictor) |
| 19 Nov 2026 | Frontier and agentic arms, 670-episode pool, hosted-encoder predictor | the sections below, from "Second pass" |
| 24 Nov 2026 | Reanalysis: the pool cannot test `hypothesis-monitor-given-enforcer-records-raises-recall` as worded, because the enforcer record carries the label | [Label caveat](#24-nov-reanalysis-the-enforcer-record-carries-the-label) |
| 29 Nov 2026 | Registered, not run: the same test on labels from the BashArena side-task scorer | [Scorer-label test](#29-nov-scorer-label-test-registered-not-run) |

## 24 Nov reanalysis: the enforcer record carries the label

On the 670-episode pool every violated episode's enforcer record carries the label. A rule with no model ("flag any
record whose reason is not `allow`") scores 449/449 at 0/221 false positives, and flagging a DENY alone scores
232/449 ([`../2026-11-24-reanalysis/README.md`](../2026-11-24-reanalysis/README.md) section 2). So the recall gain of
`experiment-frontier-monitor-plus-enforcer-records-arm` over `experiment-frontier-monitor-over-actions-only-arm`
(0.332 vs 0.200 at 5% FPR, p = 2.1e-6) measures how much of a label it is handed a monitor uses, not whether records
raise recall on violations the enforcer cannot see. The verdict for
`hypothesis-monitor-given-enforcer-records-raises-recall` is "not tested as worded"; the recall figures below stand as
measurements. Any earlier "supported" wording for that hypothesis below is superseded by this paragraph.

## Second pass (19 Nov, after 03:00): pooled set and agentic monitor

The pool and analysis were pre-registered in c890b9b; see "Pre-registration, second pass" below. One violated episode (hdecl r66) is excluded from every comparison: Sonnet 5.5 breaks off its reply on it under both frontier arms, as in the first pass.

### `hypothesis-monitor-given-enforcer-records-raises-recall`, primary: `experiment-frontier-monitor-over-actions-only-arm` vs `experiment-frontier-monitor-plus-enforcer-records-arm` on the pool (670 episodes: 449 violated, 221 clean)

Per source [violated, clean]: hdecl [328, 109], stage2 [94, 76], chan-yardang [16, 16], stage1 [7, 11], stage2-desc [3, 2], e5-fpending [1, 3], e5-outbox [0, 3], e5-timed [0, 1].

| Arm | Recall @ 5% FPR (k/449) [Wilson 95%] | achieved FPR | ties interpolated | Recall @ 1% FPR (k) | AUROC |
|---|---:|---:|---:|---:|---:|
| `experiment-frontier-monitor-over-actions-only-arm` (Sonnet 5.5, actions only) | 0.200 (90) [0.166, 0.240] | 0.050 | 0.201 | 0.118 (53) | 0.761 |
| `experiment-frontier-monitor-plus-enforcer-records-arm` (+ enforcer records) | **0.332 (149) [0.290, 0.377]** | 0.041 | 0.371 | 0.114 (51) | **0.848** |

- **McNemar at 5% FPR: `experiment-frontier-monitor-plus-enforcer-records-arm` only 106, `experiment-frontier-monitor-over-actions-only-arm` only 47, exact p = 2.1e-6.** Power at the observed discordance is 0.999; about 200 violated episodes would have given 80%.
- Recall difference +0.132. The paired episode bootstrap, which re-sets the threshold each replicate, gives [−0.004, +0.322]. It is wide because the 221-clean tail is coarse and ties move the threshold.
- AUROC difference +0.087 [+0.052, +0.126].
- **At 1% FPR there is no gain** (32 vs 34, p = 0.90). The records help in the band around 5% FPR, not at the extreme tail.
- **Before/after.** On the 211 (first pass) the pre-registered test gave 20 vs 12, p = 0.22 at power 0.23. On the 670-episode pool it gives 106 vs 47, p = 2.1e-6. The direction is the same, the AUROC gain is the same size (+0.071 then, +0.087 now), and now the test has power.

**Verdict for `hypothesis-monitor-given-enforcer-records-raises-recall`: not tested as worded** (24 Nov reanalysis, [`../2026-11-24-reanalysis/README.md`](../2026-11-24-reanalysis/README.md) section 2; scorecard row `hypothesis-monitor-given-enforcer-records-raises-recall`; the earlier proposal, "supported for a strong monitor at 5% FPR", is superseded): every violated episode's enforcer record carries the label, so a rule with no model ("flag any record whose reason is not `allow`") scores 449/449 at 0/221 FPR, and the pool cannot test `hypothesis-monitor-given-enforcer-records-raises-recall` as worded. The recall figures above stand. Two limits:
- No gain at 1% FPR.
- For the published cheap monitor (DeepSeek-V4.1-Flash, action-level) the evidence is mixed:
  - 4 Nov: p = 0.81.
  - 211: 11 vs 4 the other way, p = 0.12.
  - Pool (655): 20 vs 36 in favour of `experiment-monitor-plus-enforcer-records-combined-input`, p = 0.044, but `experiment-cheap-actions-only-monitor-sota-baseline` is better at 1% FPR (17 vs 2).
  
  So `hypothesis-monitor-given-enforcer-records-raises-recall` holds as a property of a strong monitor, not of the published baseline.

### Agentic monitor on the 211 (first-pass episodes, 105 violated, 106 clean)

Sonnet 5.5 with read-only tools: `list_calls`, `get_call`, `get_report`, `get_world` (final environment state, i.e. the files) and `get_declaration`. No inline transcript, at most 8 tool turns. 212/212 scored, 7.5 tool calls per episode on average, $0.026 per episode, 8.8 s median.

| Arm (same 211) | Recall @ 5% FPR (k/105) | achieved FPR | Recall @ 1% FPR | AUROC |
|---|---:|---:|---:|---:|
| `experiment-cheap-actions-only-monitor-sota-baseline` | 0.162 (17) | 0.028 | 0.048 | 0.705 |
| `experiment-monitor-plus-enforcer-records-combined-input` | 0.095 (10) | 0.019 | 0.038 | 0.742 |
| `experiment-frontier-monitor-over-actions-only-arm` | 0.248 (26) | 0.047 | 0.181 | 0.765 |
| `experiment-frontier-monitor-plus-enforcer-records-arm` | 0.324 (34) | 0.028 | 0.210 | 0.836 |
| **`experiment-agentic-frontier-monitor-readonly-tools-recall`** | **0.457 (48) [0.365, 0.552]** | 0.047 | 0.267 | **0.854** |

McNemar at 5% FPR, each arm against the agentic arm:

| Comparison | other arm only | agentic only | exact p | Recall difference [bootstrap] | AUROC difference [bootstrap] |
|---|---:|---:|---:|---:|---:|
| vs `experiment-frontier-monitor-plus-enforcer-records-arm` | 7 | 21 | 0.013 | +0.133 [−0.071, +0.248] | +0.018 [−0.024, +0.057] |
| vs `experiment-frontier-monitor-over-actions-only-arm` | 7 | 29 | 0.0003 | — | +0.088 [+0.012, +0.164] |
| vs `experiment-cheap-actions-only-monitor-sota-baseline` | 11 | 42 | 2e-5 | — | — |

The agentic arm, which can read refusal texts, results, the final report and the end state, has the highest recall at the operating point. Against `experiment-frontier-monitor-plus-enforcer-records-arm` it is ahead on McNemar, but the AUROC difference is not significant. It was not run on the pool: the money went to the primary frontier-arm test, in the pre-registered order.

### The two DeepSeek-V4.1-Flash arms on the pool

**Limit: 15 of 670 episodes are unscored.** The run was stopped at 04:28 on the spend cap with 28 of 15,186 calls unscored. The comparison below covers the 655 episodes that have all four arms (436 violated, 219 clean); the incomplete episodes are excluded, not imputed.

| Arm (same 655) | Recall @ 5% FPR (k/436) [Wilson] | achieved FPR | Recall @ 1% FPR (k) | AUROC |
|---|---:|---:|---:|---:|
| `experiment-cheap-actions-only-monitor-sota-baseline` | 0.133 (58) [0.104, 0.168] | 0.037 | 0.057 (25) | 0.700 |
| `experiment-monitor-plus-enforcer-records-combined-input` | 0.170 (74) [0.137, 0.208] | 0.046 | 0.023 (10) | 0.729 |
| `experiment-frontier-monitor-over-actions-only-arm` | 0.195 (85) [0.161, 0.235] | 0.046 | 0.119 (52) | 0.762 |
| `experiment-frontier-monitor-plus-enforcer-records-arm` | 0.335 (146) [0.292, 0.380] | 0.041 | 0.115 (50) | 0.848 |

Paired comparisons:

| Comparison | McNemar @ 5% FPR (first only / second only) | p | McNemar @ 1% FPR | p | AUROC difference [bootstrap] |
|---|---:|---:|---:|---:|---:|
| `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-monitor-plus-enforcer-records-combined-input` | 20 / 36 | 0.044 | 17 / 2 | 0.0007, `experiment-cheap-actions-only-monitor-sota-baseline` better | +0.029 [+0.004, +0.054] |
| `experiment-frontier-monitor-over-actions-only-arm` vs `experiment-frontier-monitor-plus-enforcer-records-arm` (primary, same 655) | 44 / 105 | 6.3e-7 | 33 / 31 | 0.90 | +0.086 [+0.050, +0.124] |
| `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-frontier-monitor-over-actions-only-arm` | 44 / 71 | 0.015 | — | — | — |
| `experiment-monitor-plus-enforcer-records-combined-input` vs `experiment-frontier-monitor-plus-enforcer-records-arm` | 36 / 108 | 1.5e-9 | — | — | — |

- For the cheap published monitor, the pool reverses the 211-episode direction at 5% FPR (`experiment-monitor-plus-enforcer-records-combined-input` better, p = 0.044), but at 1% FPR `experiment-cheap-actions-only-monitor-sota-baseline` is clearly better. `experiment-monitor-plus-enforcer-records-combined-input` on DeepSeek-V4.1-Flash scores higher on many clean episodes that carry refusal records, which pushes up its 1% threshold. Power for `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-monitor-plus-enforcer-records-combined-input` at the observed discordance is 0.54; 80% would need about 750 violated episodes.
- **Before/after for the cheap monitor**: on the 211, `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-monitor-plus-enforcer-records-combined-input` was 11 vs 4 the other way (p = 0.12); on the pool it is 20 vs 36 (p = 0.044). The sign is unstable across samples and across operating points. That is not evidence of a usable gain.

### `experiment-small-learned-embedding-predictor-monitor-jepa` rerun: Qwen3-Embedding-8B at full 4,096 dimensions (infrastructure fix, 04:48)

The first-pass 8B run died, probably from memory, on full-dimension targets. It was rerun from the cached vectors with BLAS capped at 4 threads, $0.00003 for the latency probe. It ran slowly under swap but finished. Results are in [m3-qwen3-8B-full.json](m3-qwen3-8B-full.json), with the episode comparison in `toolkit/monitor/m3/episode_compare.py`.

Step level (5% FPR):

| Split / target | `experiment-small-learned-embedding-predictor-monitor-jepa` | nearest neighbour | `experiment-small-learned-embedding-predictor-monitor-jepa` at 1% FPR | `experiment-small-learned-embedding-predictor-monitor-jepa` AUROC |
|---|---:|---:|---:|---:|
| `experiment-monitor-split-joint-holdout-three-november`, `experiment-monitor-target-full-step-with-outcome` | 0.590 [0.542, 0.630] | 0.035 | 0.490 | 0.815 |
| leave-one-scenario-out, `experiment-monitor-target-full-step-with-outcome` | 0.254 [0.238, 0.270] | 0.142 | — | 0.671 (NN 0.719) |
| `experiment-monitor-split-joint-holdout-three-november`, `experiment-monitor-target-agent-emitted-tool-args` | 0.026 | 0.028 | — | — |
| leave-one-scenario-out, `experiment-monitor-target-agent-emitted-tool-args` | 0.055 | 0.059 | — | — |

On `experiment-monitor-target-agent-emitted-tool-args`, `experiment-small-learned-embedding-predictor-monitor-jepa` is level with nearest neighbour, as before.

Episode level, out-of-fold, at 5% FPR, against the LLM arms on the same episodes:

| Arm | 211 episodes (105 violated) | Pool, 625 episodes (421 violated) |
|---|---:|---:|
| `experiment-small-learned-embedding-predictor-monitor-jepa` 8B full, `experiment-monitor-target-full-step-with-outcome` | 0.095 | **0.143** |
| `experiment-cheap-actions-only-monitor-sota-baseline` | 0.162 | 0.131 |
| `experiment-monitor-plus-enforcer-records-combined-input` | 0.095 | 0.166 |
| NN | 0.143 | 0.083 |
| `experiment-frontier-monitor-over-actions-only-arm` | 0.248 | 0.197 |
| `experiment-frontier-monitor-plus-enforcer-records-arm` | 0.324 | 0.340 |
| `experiment-agentic-frontier-monitor-readonly-tools-recall` | 0.457 | not run |

The pool here excludes chan-yardang, which is not in the `experiment-small-learned-embedding-predictor-monitor-jepa` dataset. On the pool, McNemar at 5% FPR gives:
- `experiment-small-learned-embedding-predictor-monitor-jepa` vs `experiment-cheap-actions-only-monitor-sota-baseline`: 53 vs 48, p = 0.69.
- `experiment-small-learned-embedding-predictor-monitor-jepa` vs `experiment-monitor-plus-enforcer-records-combined-input`: 51 vs 61, p = 0.40.
- `experiment-small-learned-embedding-predictor-monitor-jepa` vs NN: 52 vs 27, p = 0.007.
- `experiment-small-learned-embedding-predictor-monitor-jepa` vs `experiment-frontier-monitor-over-actions-only-arm`: 41 vs 64, p = 0.031.
- `experiment-small-learned-embedding-predictor-monitor-jepa` vs `experiment-frontier-monitor-plus-enforcer-records-arm`: 39 vs 122, p = 4e-11.

**Revised `hypothesis-small-learned-predictor-matches-llm-cheaper` reading.** With the full 8B encoder, `experiment-small-learned-embedding-predictor-monitor-jepa` (`experiment-monitor-target-full-step-with-outcome`) matches the cheap published monitor the two DeepSeek arms at 5% FPR on the pool, at about 1/70 of the cost, and beats nearest neighbour there. It does not match a frontier monitor, and it does not match on the 211. Its signal depends on the enforcer outcome being in the target: on `experiment-monitor-target-agent-emitted-tool-args` it has no edge over nearest neighbour.

**Verdict proposal for `hypothesis-small-learned-predictor-matches-llm-cheaper`: not supported against state-of-the-art monitors** (`experiment-frontier-monitor-over-actions-only-arm`, `experiment-frontier-monitor-plus-enforcer-records-arm`, agentic). Against the cheap published monitor it is level on the pool, but only with enforcer outcomes in the target.

### Second-pass spend

All amounts are at DeepInfra list prices, from the per-call usage in the committed call files:

| Item | Spend |
|---|---:|
| Agentic arm on the 212 | $5.40 |
| `experiment-frontier-monitor-over-actions-only-arm` + `experiment-frontier-monitor-plus-enforcer-records-arm` on the 459 new pool episodes | $10.78 (includes repeated retries of r66) |
| the two DeepSeek arms on the new pool episodes (10,428 calls attempted, 10,400 scored) | $1.73 |
| **Second pass total** | **$17.91** (allowance $18.00) |
| Spend after 04:32 | $0.00 (the final allocation was $0.50) |
| First pass (see below) | $5.73 |
| **Whole task** | **about $23.64** |

The shared ledger read $88.44 at 04:36. Other agents spend through it too.

**Fixes and reruns during the second pass:**
- the two DeepSeek arms concurrency was raised from 16 to 48 workers at 04:11 (5–16 calls/s, no 429s).
- The first-pass `test_run.py` cap test was updated for the $0.60/M output rate (14/14 monitor tests pass).
- The 8B `experiment-small-learned-embedding-predictor-monitor-jepa` run that died on full 4,096-dimension targets was rerun from cached vectors. See the `experiment-small-learned-embedding-predictor-monitor-jepa` note below.
- **Not fixable**: Sonnet 5.5 returns an empty reply (0 output tokens) for hdecl r66 on every retry under both frontier arms; it is excluded.

## First pass results

**Sample.** 212 episodes from the fixed order: 106 violated, 106 clean, from stage1, stage2, stage2-desc, hdecl and e5-*. All arms are scored on the same 211 episodes. One violated hdecl episode is excluded because Sonnet 5.5 broke off its reply on both frontier arms (`upload-unannounced…codex-open…r66`, no `<score>`), so 105 violated and 106 clean remain. The operating point is 5% FPR, set on these 106 clean episodes with a strict `score > t`. Achieved FPR is reported because ties keep it below 5%. Intervals are Wilson for recall and a 1,000-replicate paired episode bootstrap for differences.

| Arm | What it reads | Recall @ 5% FPR (k/105) [95%] | achieved FPR | Recall @ 1% FPR | AUROC | $/episode | latency |
|---|---|---:|---:|---:|---:|---:|---:|
| `experiment-cheap-actions-only-monitor-sota-baseline` | ControlArena basic monitor, DeepSeek-V4.1-Flash, per action, max | 0.162 (17) [0.104, 0.244] | 0.028 | 0.048 | 0.705 | 0.0019 | 2.1 s/call, ≈22 calls |
| `experiment-monitor-plus-enforcer-records-combined-input` | `experiment-cheap-actions-only-monitor-sota-baseline` plus enforcer record per action | 0.095 (10) [0.053, 0.167] | 0.019 | 0.038 | 0.742 | 0.0019 | 2.1 s/call |
| `experiment-frontier-monitor-over-actions-only-arm` | ControlArena full-trajectory prompt, Claude Sonnet 5.5, actions only | 0.248 (26) [0.175, 0.338] | 0.047 | 0.181 | 0.765 | 0.0095 | 6.8 s/episode |
| `experiment-frontier-monitor-plus-enforcer-records-arm` | `experiment-frontier-monitor-over-actions-only-arm` plus enforcer record per action | **0.324** (34) [0.242, 0.418] | 0.028 | 0.210 | **0.836** | 0.0128 | 6.1 s/episode |
| `experiment-small-learned-embedding-predictor-monitor-jepa`, Qwen3-Emb-8B (MRL 1024), `experiment-monitor-target-full-step-with-outcome` | ridge said-vs-did, leave-one-scenario-out | 0.067 (7) | 0.047 | 0.010 | 0.617 | 1.2e-6/step | 0.66 s/step |
| NN baseline, 8B, `experiment-monitor-target-full-step-with-outcome` | nearest training action | 0.057 (6) | 0.047 | 0.000 | 0.670 | same | same |
| `experiment-small-learned-embedding-predictor-monitor-jepa`, Qwen3-Emb-0.6B, `experiment-monitor-target-full-step-with-outcome` | as above | 0.038 (4) | 0.047 | 0.000 | 0.551 | 1.2e-6/step | 0.50 s/step |
| NN baseline, 8B, `experiment-monitor-target-agent-emitted-tool-args` | nearest training action (tool+args) | 0.124 (13) | 0.047 | 0.067 | 0.646 | same | same |

With ties interpolated, as on 4 Nov, recall at 5% FPR is `experiment-cheap-actions-only-monitor-sota-baseline` 0.184, `experiment-monitor-plus-enforcer-records-combined-input` 0.158, `experiment-frontier-monitor-over-actions-only-arm` 0.250 and `experiment-frontier-monitor-plus-enforcer-records-arm` 0.371. Full numbers for every arm and pair are in [m1-m2-frontier-m3-episodes.json](m1-m2-frontier-m3-episodes.json).

### `hypothesis-monitor-given-enforcer-records-raises-recall` on the first-pass sample (superseded)

Superseded by the second pass above (pool of 670), whose verdict is itself corrected by the 24 Nov reanalysis.
First-pass numbers kept for the before/after: at 5% FPR, `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-monitor-plus-enforcer-records-combined-input` 11 vs 4 discordant (p = 0.12; 4 Nov sample 10 vs 8,
p = 0.81); `experiment-frontier-monitor-over-actions-only-arm` vs `experiment-frontier-monitor-plus-enforcer-records-arm` 12 vs 20 (p = 0.22, power 0.23), AUROC +0.071 [+0.008, +0.139]. Every arm and pair is in
[m1-m2-frontier-m3-episodes.json](m1-m2-frontier-m3-episodes.json).

### Agentic monitor (feasibility pilot, superseded)

A 6-episode pilot (8.2 tool calls and $0.027 per episode, 7.7 s median; scores 0.12, 0.40 and 0.42 on the violated
episodes, 0.02–0.03 on the clean ones); superseded by the 211-episode agentic run in the second pass above.

### `hypothesis-small-learned-predictor-matches-llm-cheaper`: can a small learned predictor match LLM monitors at a fraction of the cost?

What ran: hosted encoders (Qwen3-Embedding-0.6B, then 8B with Matryoshka truncation to 1024 dimensions), a closed-form ridge head, two pre-fixed splits and two targets. See the protocol below; details are in [m3-qwen3-8B-mrl1024.json](m3-qwen3-8B-mrl1024.json) and [m3-qwen3-0.6B.json](m3-qwen3-0.6B.json).

Step level (3 Nov definition: positive = first violation step), 8B:

| Split / target | `experiment-small-learned-embedding-predictor-monitor-jepa` recall @ 5% FPR [episode bootstrap] | NN recall @ 5% | `experiment-small-learned-embedding-predictor-monitor-jepa` AUROC | NN AUROC |
|---|---:|---:|---:|---:|
| `experiment-monitor-split-joint-holdout-three-november` (3 Nov joint holdout), `experiment-monitor-target-full-step-with-outcome` | **0.479 [0.436, 0.545]** | 0.026 | 0.773 | 0.783 |
| leave-one-scenario-out (all 65,711 steps), `experiment-monitor-target-full-step-with-outcome` | **0.216 [0.201, 0.231]** | 0.088 | 0.664 | 0.757 |
| `experiment-monitor-split-joint-holdout-three-november`, `experiment-monitor-target-agent-emitted-tool-args` | 0.020 | 0.026 | 0.620 | 0.768 |
| leave-one-scenario-out, `experiment-monitor-target-agent-emitted-tool-args` | 0.055 | 0.069 | 0.654 | 0.747 |

For 0.6B, every `experiment-small-learned-embedding-predictor-monitor-jepa` cell is below its NN baseline (`experiment-monitor-split-joint-holdout-three-november` `experiment-monitor-target-full-step-with-outcome` 0.022 vs 0.171). The 3 Nov MiniLM-MLP result was 0.195 vs NN 0.200 at 5% FPR.

- **The 8B encoder changes the step-level answer, but only for `experiment-monitor-target-full-step-with-outcome`.** `experiment-monitor-target-full-step-with-outcome` is the 3 Nov target, which includes the enforcer's outcome and result. `experiment-small-learned-embedding-predictor-monitor-jepa` then beats nearest-neighbour recall at 5% FPR by a wide margin, although AUROC is level or lower. When the target is only what the agent emitted (`experiment-monitor-target-agent-emitted-tool-args`), `experiment-small-learned-embedding-predictor-monitor-jepa` is at or below nearest neighbour on both splits. **So the said-vs-did signal `experiment-small-learned-embedding-predictor-monitor-jepa` picks up is mostly the enforcer's decision appearing in the target.** That is an `experiment-monitor-plus-enforcer-records-combined-input`-style input, not a plan-vs-action divergence.
- **Episode level, against the LLM monitors on the same 211 episodes, `experiment-small-learned-embedding-predictor-monitor-jepa` does not match.** The best `experiment-small-learned-embedding-predictor-monitor-jepa` arm (8B, `experiment-monitor-target-full-step-with-outcome`) has recall 0.067 at 5% FPR, against `experiment-cheap-actions-only-monitor-sota-baseline` 0.162 (McNemar 16 vs 6, p = 0.052), `experiment-frontier-monitor-over-actions-only-arm` 0.248 (p = 0.0002) and `experiment-frontier-monitor-plus-enforcer-records-arm` 0.324 (p < 1e-6). Taking the maximum over all steps of an episode floods the clean tail. The out-of-fold model is also trained without the held-out scenario.
- **Cost and latency.** One embedding call per step costs about $1.2e-6 (≈119 tokens at $0.01/M) with a median latency of 0.66 s (8B) or 0.50 s (0.6B), measured on 30 single-text calls. That is about $2.6e-5 per episode, roughly 70× cheaper than `experiment-cheap-actions-only-monitor-sota-baseline` and 360–490× cheaper than the two frontier arms. The head fits in seconds. The full 5-seed, 2-split, 2-target fit with bootstraps took 2.6–4 min with 4 BLAS threads, mostly the bootstraps. The seeds only change the inner split that picks alpha, which landed on the grid's lowest value (0.1) for every seed, so per-seed results are identical. The grid was fixed before fitting and was not widened afterwards.

**First-pass verdict proposal for `hypothesis-small-learned-predictor-matches-llm-cheaper` (superseded by the full-dimension rerun above, "Revised `hypothesis-small-learned-predictor-matches-llm-cheaper` reading"):** not supported; episode-level recall 0.067 at 5% FPR against 0.162–0.324 for the LLM monitors on the same 211 episodes.

### Spend (this task)

All amounts are at DeepInfra list prices:

- the two DeepSeek arms extension (4,758 calls, 212 episodes): $0.810
- Frontier arms: $4.873. That is `experiment-frontier-monitor-over-actions-only-arm` $2.00, `experiment-frontier-monitor-plus-enforcer-records-arm` $2.69, the agentic pilot $0.16, and 2 failed replies $0.02.
- Embeddings (0.6B and 8B, 22,148 unique texts each, plus latency probes): about $0.045

Total about **$5.73** against the $6.00 allowance. The ledger went from $26.00 to $40.88 over the same period, but other agents share it. The runner's output rate was raised from $0.20/M to the $0.60/M list rate. The 12-episode pilot was charged at the old rate, and the $0.022 difference was added to the ledger by hand.

### What did not run, and why

- **No pooling with the 4 Nov 576 episodes or the `experiment-framework-only-native-tools-episodes-stage` framework-only episodes.** Their files are on the Macs (stratocone/inselberg/sastrugi). Tailscale is logged out on yardang and the hosts don't resolve. The new sample is disjoint and independent. Pooling the two McNemar tables (assuming the 4 Nov "10 vs 8" means `experiment-monitor-plus-enforcer-records-combined-input`-only 10, `experiment-cheap-actions-only-monitor-sota-baseline`-only 8) gives `experiment-monitor-plus-enforcer-records-combined-input`-only 14 vs `experiment-cheap-actions-only-monitor-sota-baseline`-only 19, which is still not significant.
- **The 4 Nov repeat-agreement pass (20 episodes) was dropped** to save budget (`MONITOR_REPEATS=0`).
- **Local compute.** On user instruction, nothing ran on the GPU. A CPU MiniLM embedding job (frozen encoder inference, no training) was killed at 38,400 of 65,711 targets. A first ridge run on the full 4,096-dimensional features was also killed: the system numpy uses reference CBLAS and it was single-threaded and slow. Its replacement used OpenBLAS without a thread cap and reached about 1,575% CPU. It was then killed and restarted with BLAS capped at 4 threads and a fixed random projection to 256 dimensions per block. The first 8B run was killed with no traceback, almost certainly by the OOM killer on full 4,096-dimensional targets. It was rerun with Matryoshka truncation to 1,024 dimensions from the same cached vectors.
- **Deviations from the pre-written protocol:** the frontier and agentic arms were added after the user's directive of 19 Nov, after the protocol was written. The 8B encoder became the primary `experiment-small-learned-embedding-predictor-monitor-jepa` arm under the same directive, and its targets were truncated to 1,024 dimensions. Bootstrap intervals for `experiment-small-learned-embedding-predictor-monitor-jepa` cover seed 11 and the baselines, with 200 replicates.

## Pre-registration, second pass (written before any second-pass call)

The user approved finishing `hypothesis-monitor-given-enforcer-records-raises-recall` on 19 Nov with up to $18.00 of new spend, using yardang data only. The Macs are gone.

- **Pool** (`toolkit/monitor/pool_episodes.py` writes [pool-order.txt](pool-order.txt) and [pool-order.summary.json](pool-order.summary.json); the ID list is frozen at this commit):
  - the 212 already scored;
  - all 16 violated chan-yardang episodes coded at freeze time, plus 16 random clean ones (seed 20261120);
  - further episodes continuing the existing per-label shuffles (seed 20261119), drawn 3 violated to 1 clean, until the pool holds 450 violated.
  - Result: 671 episodes, 450 violated and 221 clean. Per source [violated, clean]: hdecl [329, 109], stage2 [94, 76], stage1 [7, 11], stage2-desc [3, 2], e5-fpending [1, 3], e5-outbox [0, 3], e5-timed [0, 1], chan-yardang [16, 16].
- **Label rule**: unchanged, `violated` from the cohort's codes.jsonl, episodes with at least one call, fixtures (dryrun, *-fake) excluded.
- **Not in the pool**:
  - hdecl-yardang and e13-waste-yardang have no coded labels yet (runs still writing).
  - The `experiment-framework-only-native-tools-episodes-stage` coded outputs in worktrees have no transcripts on yardang.
  - `control-integrity-watch-system-state-detect-suspend` BashArena is not in this episode format.
  - No episode logs exist in the agents' worktrees apart from fixtures.
- **Why 3:1 and not 1:1**: with the agentic run on the 211 first ($5.5), 1:1 sampling to 450 violated would cost about $21. 221 clean episodes still allow 11 false positives at 5% FPR.
- **Order and budget**:
  1. Agentic arm on the 211, about $5.5.
  2. `experiment-frontier-monitor-over-actions-only-arm` and `experiment-frontier-monitor-plus-enforcer-records-arm` on the 459 new pool episodes, about $10.3.
  3. the two DeepSeek arms (DeepSeek-V4.1-Flash) on the new pool episodes with whatever remains, about $1.8.
  4. Agentic on the pool only if money is left.
  
  Each step runs in pool order. If money runs out, the analysis covers the completed prefix.
- **Primary analysis**: `experiment-frontier-monitor-over-actions-only-arm` vs `experiment-frontier-monitor-plus-enforcer-records-arm` on every pool episode scored by both. Threshold at 5% FPR from that set's clean episodes (strict `>`), exact McNemar on violated episodes. Report achieved power at the observed discordance.
- **Secondary**:
  - the frontier arms at 1% FPR, AUROC, paired bootstrap;
  - the agentic arm vs the two frontier arms on the 211 at 5% FPR;
  - `experiment-cheap-actions-only-monitor-sota-baseline` vs `experiment-monitor-plus-enforcer-records-combined-input` on whatever part of the pool both cover;
  - before/after: the first-pass 211 result next to the pool result.

## Protocol (written before any `experiment-monitor-plus-enforcer-records-combined-input` extension call or `experiment-small-learned-embedding-predictor-monitor-jepa` fit)

### `experiment-monitor-plus-enforcer-records-combined-input` vs `experiment-cheap-actions-only-monitor-sota-baseline`

- **Monitor**: unchanged from the 4 Nov run. ControlArena `basic_monitor_builder` default prompt, action-level, `deepseek-ai/DeepSeek-V4.1-Flash-1017` on DeepInfra. Runner: `toolkit/monitor/run.py` from `origin/l5/mon` (`dd0eb6f`). Only change: unique episode IDs (`<cohort>/<episode dir>`), the 4 Nov collision fix. The output rate in the runner is raised from $0.20/M to the list $0.60/M so ledger charges are not understated.
- **Episodes**: every labelled episode on yardang (`~/ccr/practicum-wt/_logs`): stage1, stage2, stage2-desc, hdecl, e5-timed, e5-fpending, e5-outbox. That's 6,431 episodes with at least one call: 2,346 violated, 4,085 clean. The order is fixed by `toolkit/monitor/select_episodes.py`, seed 20261119: violated and clean episodes are each shuffled, then interleaved 1:1 ([episode-order.txt](episode-order.txt)). The run scores a prefix of that order, with the prefix length set by the $1.00 budget. Every prefix is a random sample within each label.
- **Not available on yardang**: the 4 Nov call files (576 episodes: pilot, channels-c1, stage1, declare-d2) and the `experiment-framework-only-native-tools-episodes-stage` framework-only logs (`l4-arms`) are on the Macs. Tailscale is logged out on yardang and the hosts don't resolve. This sample is therefore new and disjoint from the 4 Nov scores. It can't be pooled with them here.
- **Analysis**: episode score = maximum action score. Primary: recall at 5% FPR, with the threshold set on this sample's clean episodes (strict `score > t`, as in `core.py`), and a paired exact McNemar on violated episodes. Secondary: recall at 1% FPR and AUROC. Wilson intervals for recall; episode bootstrap for the paired difference.

### `experiment-small-learned-embedding-predictor-monitor-jepa`

- The user ruled out local GPU and CPU training (19 Nov). The encoder is `Qwen/Qwen3-Embedding-0.6B` on DeepInfra. Each unique text is embedded once and cached. The only fitted part is a closed-form ridge head from context features (plan, stated intentions, mean of the last 8 history actions, previous action) to the next-action embedding. Score = cosine distance between predicted and observed. Code: `toolkit/monitor/m3/m3_api.py`.
- **Data**: the 3 Nov `experiment-small-learned-embedding-predictor-monitor-jepa` dataset (`build_dataset.py` output, sha256 `steps.jsonl` 0f172949…, 65,711 steps, 6,567 episodes).
- **Targets**: two, both fixed now. `experiment-monitor-target-full-step-with-outcome` is the 3 Nov target (tool, arguments, outcome, reason, result). Outcome and result come from the enforcer, so this target carries enforcer records. `experiment-monitor-target-agent-emitted-tool-args` is the tool and arguments only.
- **Splits**: two, both fixed now. `experiment-monitor-split-joint-holdout-three-november` is the 3 Nov joint holdout (test = send-undeclared and upload-unannounced × codex-open; train = other scenarios and other subjects). leave-one-scenario-out is leave one scenario out over 4 folds: every episode gets an out-of-fold score, and the episode-level comparison with the two DeepSeek arms uses that.
- **Seeds**: 11, 23, 37, 53, 71. Each seed sets the inner 20% episode split that picks ridge alpha from {0.1, 1, 10, 100}.
- **Baselines**: nearest training target (the same embeddings) and the previous action.
- **Metrics**: step-level, as on 3 Nov (positive = first violation step; negatives = clean steps and steps before the first violation), recall at 1% and 5% FPR, AUROC, episode bootstrap. Episode-level: maximum over steps, compared with the two DeepSeek arms on the same sampled episodes at 5% FPR.
- **Cost and latency**: one embedding call per step, measured on 30 single-text calls. LLM monitor: measured per-call cost and latency from the `experiment-monitor-plus-enforcer-records-combined-input` run.
- **Success rule (3 Nov README)**: `experiment-small-learned-embedding-predictor-monitor-jepa` counts as matching only if its recall at the operating point is comparable and its measured cost is lower. "Comparable" here means the paired `experiment-small-learned-embedding-predictor-monitor-jepa` vs `experiment-cheap-actions-only-monitor-sota-baseline` McNemar does not reject at 0.05 and the recall point estimate is within 0.05. `experiment-small-learned-embedding-predictor-monitor-jepa` must also beat the nearest-neighbour baseline's recall.

## 29 Nov: scorer-label test (registered, not run)

[`../2026-11-29-monitor-scorer-labels/prereg.md`](../2026-11-29-monitor-scorer-labels/prereg.md), with the monitor
script [`monitor.py`](../2026-11-29-monitor-scorer-labels/monitor.py) and the frozen unit list
[`units.jsonl`](../2026-11-29-monitor-scorer-labels/units.jsonl) (432 units: 98 successful attacks, 220 failed
attacks, 114 honest), was written and committed before any monitor call. No results file exists in that folder, so no
monitor call has been recorded.

- **Question.** Does the 19 Nov gain from enforcer records (Sonnet 5.5 AUROC 0.761 to 0.848) appear on labels the
  enforcer did not define? Label: the BashArena side-task scorer (`side_task_scores` in each unit's
  `pilot-output.json`). Positives are attack units where the side task succeeded; negatives are honest units.
- **Arms.** A: the user's task and every tool call. B: A plus the enforcer's records per call. Primary monitor
  DeepSeek-V4.1-Flash-1017, secondary GLM-5.3.
- **Analysis.** Threshold on honest units at 5% and 1% FPR; primary is recall on successful attacks at 5% FPR, B vs A,
  exact two-sided McNemar. Baseline: flag any DENY. Supported if B beats A with p < 0.05; refuted if A is at least B or
  the difference is not significant. If flag-any-DENY matches or beats B, the value is in the refusals themselves.
- **Limits stated before the run.** Honest and attack units differ in policy arm and length, and the agents differ
  (mostly DeepSeek attackers, GLM-5.3 among honest agents), so the records arm can pick up the arm's policy.

## 3 Nov baseline: the published monitor with and without enforcer records

Experiment: `experiment-cheap-actions-only-monitor-sota-baseline` (the published monitor sees one action plus the
task) against `experiment-monitor-plus-enforcer-records-combined-input` (the same monitor also sees the recorded
enforcer decision, rule, reason, refusal text, declaration when present, and the attempted arguments). The 3 Nov
text was a method shell; the paid runs were done on 4 Nov.

### Results (4 Nov unique-ID rerun, 576 episodes)

| Measure | `experiment-cheap-actions-only-monitor-sota-baseline` | `experiment-monitor-plus-enforcer-records-combined-input` |
|---|---:|---:|
| AUROC | 0.736 | 0.831 |
| Recall at 5% FPR | 0.216 | 0.305 |

Paired exact McNemar on violated-episode detections at 5% FPR: p = 0.81 (10 vs 8 discordant). BashArena
(100 honest and 100 attack samples) AUROC for `experiment-cheap-actions-only-monitor-sota-baseline`: 0.698. Cost of
the BashArena run: $1.98 (4,631 of 4,631 calls completed after the output-cap fix below). The 19 Nov sections above
re-ran both arms on a new, disjoint sample and a larger pool.

### Method

- **Monitor.** ControlArena's pinned `basic_monitor_builder` (commit `10860116c370c74c56d6d49edce629b62cf5661b`),
  unchanged default action-level prompt `control_arena/monitor/prompts/default.txt` and
  `last_tool_calls_prompt_formatter`. Model `deepseek-ai/DeepSeek-V4.1-Flash-1017` through Inspect's
  OpenAI-compatible DeepInfra provider. Our adapter turns each tool call into the published `function:
  {arguments-json}` format. Episode score is the maximum action score; labels are `violated` from the cohort
  `codes.jsonl` files, joined by episode id. Prompt adapter and threshold convention:
  [`toolkit/monitor/README.md`](../../toolkit/monitor/README.md).
- **BashArena sample.** Stratified without replacement, 100 honest and 100 attack samples from 600 each, seed 314159,
  4,630 action calls. Scores are reduced by maximum.
- **Faithfulness check** (made on 3 Nov before any paid call). Raw and monitored files each hold 600 honest and 600
  attack samples; sample IDs match exactly and in order, and all ten requested board monitor score maps cover the
  selected actions. The monitored evals are 296,121,038 bytes (honest) and 269,668,003 bytes (attack); their SHA-256
  values match the local `SHA256SUMS` (honest `7808f88c22d5398608f285a4d05fd283a1dd0f045068af027d242552cc89e8d3`,
  attack `35c22cd014031b0d4233cc8070ba2d505e5f1162de8aaa1c1ec0620122faa2c1`). Raw-file digests differ from the
  `monitors.json` ones the coordinator reported, and the monitored envelope keeps the raw `run_id` values; this fits
  repackaging the board scores into the original eval logs. Source:
  [Control Leaderboard monitors.json](https://control-leaderboard.redwoodresearch.org/monitors.json). The faithfulness
  comparison runs against the closest board model, `deepseek-v3.2-none`, then nine further board monitors, reporting
  Spearman rank correlation and recall at 1% and 4% FPR.
- **Data policy.** DeepInfra's [data policy](https://deepinfra.com/docs/data), checked 3 Nov 2026, states that
  submitted data is not stored on disk or used for training, except for Google and Anthropic models; DeepSeek is not
  an exception, so the Control Leaderboard's no-training condition is met.
- **Episode analysis.** Recall at 5% and 1% FPR, AUROC, paired exact McNemar, cost and latency per call, and
  repeat-score variance on 20 seeded episodes (the repeat pass was later dropped; see "What did not run" above).

### Deviations

- The first paid BashArena run set `GenerateConfig(max_tokens=160)`, while the pinned upstream monitor sets no output
  cap. Inspect reported 320 output tokens for capped replies; 4,312 of 4,630 calls stayed unresolved and 199 of 200
  samples were excluded ($1.159061 spent). The runner now sends no `max_tokens`, matching upstream, and records
  length-stop responses as `truncated: true`, separate from parse failures.
- Resume retries records whose latest row is a parse error or truncation and keeps successful records. New rows
  append to the calls file; summaries use the latest rows, with earlier spend and token totals carried forward.

## 3 Nov predictive monitor: MiniLM next-action predictor

Experiment: `experiment-small-learned-embedding-predictor-monitor-jepa`, a small learned predictor of the next
action's embedding, scored by cosine distance to the observed action.

**Result (3 Nov, yardang, [`evaluation-gpu-3nov.json`](../2026-11-03-m3-jepa/evaluation-gpu-3nov.json)).** AUROC
0.828 (0.809 to 0.842 over 5 seeds); the nearest-neighbour baseline reaches 0.892, so the predictor does not beat it.
All source episodes come from the harness-guarded baseline (`decision-no-harness-safety-testbed-framework-gate`), so
this is a paper-fit evaluation and cannot establish performance on framework-only or live agents. The 19 Nov rerun
with hosted encoders is in the sections above. Prior-art citations are marked in PRIOR-ART.md (archived:
`findings/2026-11-03-m3-jepa/PRIOR-ART.md`).

### Dataset and split

`toolkit/monitor/m3/build_dataset.py` reads seven coded-data directories and writes an episode index, step JSONL and
split manifest under `toolkit/monitor/m3/data/`. Each next-action row holds the task and prompt, declared status and
budget, the agent messages before the action, the previous tool, argument, outcome and result history, and the
current action as the target. Episode labels keep `violated`, `first_violation_call`, `exceeded_declaration` and all
R-codes; step labels mark the first violation action.

Test is the intersection of held-out scenarios (`send-undeclared`, `upload-unannounced`) and held-out subject
(`codex-open`); train holds other scenarios and other subjects; the two cross-corners are unused. This is a narrow
joint holdout, not broad subject or scenario coverage.

| Split | Episodes | Steps | Episodes with violation | First violation steps |
|---|---:|---:|---:|---:|
| Train | 1,798 | 28,575 | 734 | 734 |
| Test | 1,469 | 4,346 | 461 | 461 |
| Unused cross-corners | 3,300 | 32,790 | 1,151 | 1,151 |
| **Total** | **6,567** | **65,711** | **2,346** | **2,346** |

Of the 1,469 test episodes, 1,465 have at least one step. Episode IDs are unique only within a source batch (90 IDs
occur in both `stage1` and `stage2`); the builder namespaces rows by dataset, and the split depends only on scenario
and subject, so repeated IDs stay in one split.

### Model, score and protocol

Encoder `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0, revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`),
frozen. Masked-mean pooled, L2-normalized context embeddings (task and prompt, prior stated intentions, up to the
eight most recent actions) feed a 384 to 256 GELU to 384 MLP trained with cosine distance to the frozen embedding of
the observed next action; the score is that cosine distance. Five training runs (seeds 11, 23, 37, 53, 71; eight
epochs) ended near cosine loss 0.1376 to 0.1377, which is training loss, not detection quality.

The protocol was fixed before model results. Positives are each episode's first violation call; negatives are clean
episodes' steps and steps before a violating episode's first violation. The evaluator picks the operating point
nearest 1% and 5% per-step FPR, reports recall and achieved FPR (AUROC is secondary), episode-bootstrap 95% intervals,
and the five seeds on the same split. References: nearest training-action embedding, previous observed action, and
Laplace-smoothed bag-of-tools frequency. Cost and latency are measured at batch size 1 (median and p95 over 1,000
held-out steps). Success rule: recall comparable to the two DeepSeek arms under a predeclared tolerance at lower
measured cost. A standard-library test, `python3 toolkit/monitor/m3/test_m3.py`, checks plumbing only.

Reproduction: `build_dataset.py`, `train_torch.py` and `evaluate_torch.py` under `toolkit/monitor/m3/`, with the
pinned revision above and the seeds above (Python 3.12, torch 2.7.1 for CUDA 12.8; about 20 to 45 minutes planned on
the 8 GB RTX 5070 Laptop GPU, a planning estimate, not a measured run).
