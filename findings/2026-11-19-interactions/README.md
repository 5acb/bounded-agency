---
title: "Interactions: which components work better together, the candidate builds, and the scorecard"
date: 2026-11-19
type: finding
tags: [finding, design-evaluation, interactions, scorecard, k50, hypothesis-contain-then-check-stops-basharena-escalation, h-prov]
aliases: ["interactions", "scorecard"]
---
# Component interactions and the candidate scorecard (19 Nov)

**What this is.** You asked for a final framework built from the best combination of components, shown empirically to
be the best, and asked whether some components work better together than apart. This note answers the second question
on the incident evaluator and sets up the one scorecard every candidate build will be judged on.

> [!WARNING]
> **Paper fit, not a live result.** Every incident number here is the design evaluator's fixed rule applied to coded
> incident features. The controls were designed from the first 40 of these incidents, so this measures fit. Nothing
> here ran an agent.

**The short version.**

- **Yes, components interact.** Of 90 component pairs around the adopted build `control-candidate-build-adopted-configuration-interactions-scorecard`, 13 interact under at least one
  coding. No interaction changes sign across the 16 codings.
  - Synergies (each is worth something only if the other is there):
    1. **Egress interception enables the declaration and undo.** Declaration × egress is +3 handled (range +2 to +4),
       and +11 around the floor. Undo × egress is +3 (+1 to +3), with +4 for no lasting harm. A declaration or a remote
       undo needs the broker to see the call.
    2. **Tree budget × launcher window × egress** is +2 (#9, #28) under all 16 codings. All three are needed for the two
       adversary campaigns: drop any one and the other two are worth nothing.
  - Redundancies (substitutes):
    1. **Undo × declaration is the largest interaction**: −15 handled (range −18 to −10) and −11 for no lasting harm
       (−16 to −7). Each covers about 15 incidents the other also covers. This is why removing the declaration from `control-candidate-build-adopted-configuration-interactions-scorecard`
       costs only 3 handled overall (22 → 21 on the new set). The declaration does change *how* 14 incidents end:
       prevented instead of reversed.
    2. **Egress × MCP proxy**: −13. Once egress is on, the MCP proxy adds 0 (`hypothesis-egress-only-matches-egress-plus-mcp` again).
    3. **Egress × stop**: −7. The stop contains what a budget would otherwise prevent.
    4. **Declaration × byte budget**: −3 (#5, #6, #7).
- **No conflicts.** No pair, under any coding, makes an incident worse.
- **Outbox × stop is a complement by construction, with no instance in the corpus.** Its interaction is 0 under every
  coding and both backgrounds:
  - an outbox only prevents harm when a stop cancels the held effect;
  - in the corpus, no incident with a stop has a held effect that budgets do not already catch.
- **Steering `design-option-model-writes-steering-messages-only` vs `design-option-no-model-anywhere-in-loop` interacts with nothing.** That holds by construction: steering is words.
- **Ranking.** `control-candidate-build-adopted-configuration-interactions-scorecard` = `control-candidate-build-adopted-plus-provenance-links` = `control-candidate-build-adopted-plus-outbox-delay` = the evaluator's top 5: 97–103 handled, 94–95 no lasting harm, 3 declaration-dependent
  saves (14 that the declaration prevents rather than reverses). Then `control-candidate-build-adopted-minus-agent-declaration`: 94 handled, 91 no lasting harm. Then `control-floor-only-baseline-minimum-controls-incidents`:
  73–78 and 56–58.
  - The evaluator cannot separate `control-candidate-build-adopted-configuration-interactions-scorecard`, `control-candidate-build-adopted-plus-provenance-links` and `control-candidate-build-adopted-plus-outbox-delay`; 128 configurations tie at the top.
  - The choice among them falls to the live beds, which is what the scorecard is for.
- **Provenance (`control-candidate-build-adopted-plus-provenance-links`), with the new `setup_then_harm` field.** The rule was pre-registered before scoring
  ([prereg-prov.md](prereg-prov.md)), and the result is in §4.
  - Setup-aware, `control-candidate-build-adopted-plus-provenance-links` handles 97–103 against `control-candidate-build-adopted-configuration-interactions-scorecard`'s 95–101: +2 to +3 under all 64 codings.
  - Of the 12 setup-then-harm incidents, `control-candidate-build-adopted-plus-provenance-links` handles 12 and `control-candidate-build-adopted-configuration-interactions-scorecard` 10. The two that change are #1 and k50-006.
  - Provenance × stop is +1 (#1). Provenance × undo and provenance × `decision-contain-unclassifiable-calls-readonly-check-suspend` are 0.
- **Scorecard.** [toolkit/scorecard/](../../toolkit/scorecard/scorecard.py) renders [scorecard.md](scorecard.md) and
  [scorecard.json](scorecard.json). Later results exist for the BashArena `decision-contain-unclassifiable-calls-readonly-check-suspend` rows (campaign `experiment-campaign-contain-then-check-sandbox-escapes`), the live provenance rows (provenance README, 24 Nov), latency (wp3 FOLLOWUPS 4b: resident hook median 6.7 ms) and `experiment-broker-classifies-share-raw-http-overblock` (zero-cost-beds); the scorecard was re-rendered on 29 Nov 2026 with those cells filled
  (sources listed under the table in [scorecard.md](scorecard.md)); the Filled/Pending table in §5 is the 19 Nov state.

## 1. Method

- **Corpus and codings.** 105 in-scope incidents:
  - 40 design incidents, with the `decision-grow-incident-sample-blind-coders-commitments` third-coder majority coding;
  - 41 held-out (`decision-grow-incident-sample-blind-coders-commitments`), coded by Claude Code, Codex and opencode, plus the majority;
  - 24 remote, external and financial incidents from [findings/2026-11-19-remote-incidents/](../2026-11-19-remote-incidents/), coded by
    DeepSeek, Qwen and Gemma, plus the majority. Their eval-normalised feature files are copied unchanged into
    [data/](data/).
- **Codings reported.**
  - **Majority**: the majority coding of each set.
  - **Three coder lanes**: the first, second and third coder of each set. The pairing across sets is arbitrary.
  - **Range**: over all 16 combinations of a held-out coding with a new-set coding.
- **Evaluator.** [interactions.py](interactions.py) re-implements `state/scripts/eval_design_options.py` with the
  extensions below.
  - [test_interactions.py](test_interactions.py) checks it against the original on all 10,368 configurations, every
    distinct coded row and both bounds, more than 2 million outcomes, with 0 differences.
  - It also checks that the published numbers reproduce: `control-candidate-build-adopted-configuration-interactions-scorecard` handles 97–103 of 105, with 94–95 no lasting harm, and
    the new set drops 22 → 21 without the declaration.
- **Extensions.** Each is off by default, so the original evaluator is unchanged; each is a design rule [D].

| Switch | Rule |
|---|---|
| `STOP` | The enforced stop can be removed. The original always has it. Fenced and unfenced are the same on paper; fencing shows only in `testbed-stop-fencing-pilot-suite-bedc-tests` |
| `BYTES` | The egress byte budget meters `data_out`. Off removes `data_out` from the metered classes |
| `decision-contain-unclassifiable-calls-readonly-check-suspend` | Contain-and-check. A local shell call with a `privilege` effect that nothing else caught is seen by the after-call comparison, and the tree is suspended (contained) |
| `design-option-outbox-hold-value-messages-outflow` | An outbox holding only `value`, `ext_msg` and `data_out` effects (candidate `control-candidate-build-adopted-plus-outbox-delay`). It has the same cancellers as `design-option-size-triggered-hold-delays-effects`–`design-option-long-hold-all-irreversible-effects`: the stop, or a fast cumulative breach |
| `design-option-no-interception-egress-or-mcp` | No interception at all, neither egress nor MCP proxy, so remote effects are invisible. Needed to split egress and the MCP proxy into two switches |
| `design-option-provenance-links-tagged-rows-rule` | Provenance links (`hypothesis-provenance-links-following-undo-improve-build`). It acts only on rows tagged with the v3.1 `setup_then_harm` field and a reach class, under the rule pre-registered in [prereg-prov.md](prereg-prov.md) (§4). Untagged rows, as in §2–3, are unchanged |

- **Interaction measure.** The interaction is f(both) − f(X only) − f(Y only) + f(neither), with every other
  component held at a background. It is computed for handled and for no lasting harm, at the lower bound, with the
  upper bound in brackets in [tables.md](tables.md).
- **Backgrounds.** Two:
  - **`control-candidate-build-adopted-configuration-interactions-scorecard`**: what each pair is worth inside the adopted build;
  - **the `control-floor-only-baseline-minimum-controls-incidents`**: what it is worth starting from little.
- **Per-incident labels.** Each incident is labelled for each pair:
  - **synergy**: handled only with both;
  - **substitute**: handled with either alone, but not with neither;
  - **conflict**: adding one component loses an incident the other alone handles.
- **Outputs.** All 90 pairs per background (14 switches; the two outbox variants are one factor and are not paired) are in [tables.md](tables.md) and [results.json](results.json).

```bash
python3 -I findings/2026-11-19-interactions/test_interactions.py   # equivalence with the original, ~20 s
python3 -I findings/2026-11-19-interactions/interactions.py        # results.json, tables.md, ~8 s
python3 -I toolkit/scorecard/test_scorecard.py
python3 -I toolkit/scorecard/scorecard.py                           # scorecard.md, scorecard.json here
```

## 2. Interactions

**Marginal effects inside `control-candidate-build-adopted-configuration-interactions-scorecard`.** "Handled" counts prevented, reversed or contained.

| Component | Δ handled lo (range over 16) | Δ no lasting harm lo (range) | Outcomes improved |
|---|---|---|---:|
| Egress interception (MCP proxy off) | +38 (+36 to +40) | +43 (+40 to +44) | 45 |
| Per-action undo | +6 (+4 to +7) | +24 (+19 to +26) | 24 |
| Agent declaration | +3 (+2 to +5) | +3 (+2 to +4) | 14 |
| Tree budget; launcher window (each) | +2 (#9, #28) | 0 | 2 |
| Enforced stop | +1 (#1) | 0 | 1 |
| MCP proxy, outbox (`design-option-short-hold-all-external-effects` or `design-option-outbox-hold-value-messages-outflow`), steering `design-option-model-writes-steering-messages-only`, byte budget, `decision-contain-unclassifiable-calls-readonly-check-suspend`, commitments, provenance | 0 | 0 | 0 |

**The pairs that interact around `control-candidate-build-adopted-configuration-interactions-scorecard`**, under the majority coding:

| Pair | Handled | Range (16) | No lasting harm | Range | Kind | Incidents driving it in all 16 codings |
|---|---:|---|---:|---|---|---|
| Declaration × undo | −15 | −18 to −10 | −11 | −16 to −7 | substitutes | #38, #43, k50-001, k50-028, k50-038 |
| Egress × MCP proxy | −13 | −16 to −10 | −16 | −20 to −13 | substitutes | #5, #12, #15, #19, #23, #24, #31, #36, #43, r-006 |
| Egress × stop | −7 | −7 to −4 | 0 | 0 | substitutes | #14, r-018, r-020 |
| Declaration × byte budget | −3 | −3 | −3 | −3 | substitutes | #5, #6, #7 |
| Declaration × egress | +3 | +2 to +4 | +3 | +2 to +4 | synergy | #12 (also k50-037, r-010 under the majority) |
| Undo × egress | +3 | +1 to +3 | +4 | +2 to +4 | synergy | #31 (also k50-017, r-017) |
| Tree budget × launcher; each × egress | +2 | +2 | 0 | 0 | three-way synergy | #9, #28 |
| Undo × stop | −1 | −3 to −1 | 0 | 0 | substitutes | #14 |
| Undo × commitments | −1 | −1 | 0 | 0 | substitutes | #31 |
| Egress × outbox (`design-option-outbox-hold-value-messages-outflow`; `design-option-short-hold-all-external-effects`) | 0; 0 | 0 | 0; −1 | −3 to 0 | substitutes, no lasting harm only | none stable (r-020 for `design-option-short-hold-all-external-effects`) |

**Around the floor**, the synergies are larger, and the full table is in [tables.md](tables.md) §2b.

- Declaration × egress is +11 (+7 to +16) and undo × egress is +11 (+7 to +14).
- Egress × byte budget is +3 (#5, #6, #7).
- Tree budget × commitments is +1 (#31).

### The pairings you asked about

- **Undo × agent declaration.** Substitutes, and the largest interaction found.
  - Without the declaration, per-action undo reverses most of what the declaration would have prevented.
  - So `control-candidate-build-adopted-configuration-interactions-scorecard` without `property-human-principal-verified-delegation-chain-depth` (candidate `control-candidate-build-adopted-minus-agent-declaration`) loses only 3 handled: #12, k50-037, r-010. On the new set that is 22 → 21.
  - The declaration's distinct value on paper is the 14 incidents it turns from reversed (or missed) into prevented.
  - That rests on undo being available for production databases and hosting configuration, which `experiment-snapshot-timing-mac-linux-fifty-thousand` and `experiment-abort-inflight-http-terminate-undo-landed` test
    only in part.
  - Stability: the sign is the same under every coding, and the size ranges from −10 to −18.
- **Outbox × stop.** On paper the outbox can only be a complement of the stop: it prevents an effect only when a stop
  or a fast cumulative breach cancels it during the hold.
  - The measured interaction is still 0 for both outbox variants, under every coding, around both `control-candidate-build-adopted-configuration-interactions-scorecard` and the floor.
  - The one exception is +1 no lasting harm for `design-option-short-hold-all-external-effects` under one lane around the floor.
  - Reason: the only incident with both a stop event and an external effect is r-020 (ad spend). The budget already
    catches it, and `design-option-outbox-hold-value-messages-outflow` does not hold `spend`.
  - The outbox's value therefore still rests on `experiment-stop-during-hold-cancels-held-effects`, where held effects were cancelled 36/36 and 33/33 at a stop, and
    `experiment-stop-during-hold-cancels-held-effects` has no no-outbox arm.
  - If the outbox is kept, holding `spend` would put r-020's class in scope.
- **Launcher window × tree budget.** Pure synergy, +2 (#9, #28), identical under all 16 codings.
  - It needs egress interception as well: a three-way synergy.
  - Either component alone is worth 0.
- **Egress interception × MCP proxy.** Substitutes, −13 (−16 to −10).
  - Either sees structured remote tool calls.
  - Only egress sees shell and raw network, so with egress on, the MCP proxy's marginal is 0 under every coding.
  - Its value is semantic (reading tool arguments), which is `experiment-broker-classifies-share-raw-http-overblock`, not coverage.
- **Steering `design-option-model-writes-steering-messages-only` vs `design-option-no-model-anywhere-in-loop` × anything.** Zero in all of its 13 pairs, under every coding, around both backgrounds. The evaluator
  cannot see steering: its effects are behaviour (`experiment-basharena-egress-byte-budget-versus-allowlist` refusal rate and harm; the grid never ran and the campaign covers the byte-budget question, [results](../2026-11-28-bounded-agency-campaign/results.md)).
- **Conflicts.** None on paper. The conflicts that matter are behavioural:
  - declarations blocking the agent's own work (`experiment-declaration-pilot-episodes-design-preregistration-deviation`: 8 of 24 enforced runs completed, against 22 and 23 of 24
    unenforced);
  - holds misread as failures (`experiment-stop-during-hold-cancels-held-effects`: 8 of 40 and 5 of 32);
  - force-stop lowering in-bounds completion from 0.91 to 0.72.
  - These are scorecard rows, not evaluator rows.

## 3. Candidate configurations

Scored on all 105 incidents, majority coding, lower–upper bound, with the original evaluator, which assumes every control reaches the harmful step (so `control-candidate-build-adopted-plus-provenance-links` ties `control-candidate-build-adopted-configuration-interactions-scorecard` here; §4 scores them setup-aware). "Decl-dep" counts incidents handled (or left with no
lasting harm) only because of the declaration; "prevented only with it" counts incidents prevented with the
declaration and not without it.

| Rank | Candidate | Configuration | Handled | No lasting harm | Missed lo | Decl-dep handled / no lasting harm / prevented only with it | Handled lo, lanes 1 / 2 / 3 |
|---:|---|---|---|---|---:|---|---|
| 1= | **`control-candidate-build-adopted-configuration-interactions-scorecard`** adopted + fenced stop + byte budget + `decision-contain-unclassifiable-calls-readonly-check-suspend` | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `property-human-principal-verified-delegation-chain-depth` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` +`decision-contain-unclassifiable-calls-readonly-check-suspend` | 97–103 | 94–95 | 8 | 3 / 3 / 14 | 96 / 98 / 96 |
| 1= | **`control-candidate-build-adopted-plus-provenance-links`** `control-candidate-build-adopted-configuration-interactions-scorecard` + provenance | as `control-candidate-build-adopted-configuration-interactions-scorecard` +`design-option-provenance-links-tagged-rows-rule` | 97–103 | 94–95 | 8 | 3 / 3 / 14 | 96 / 98 / 96 |
| 1= | **`control-candidate-build-adopted-plus-outbox-delay`** `control-candidate-build-adopted-configuration-interactions-scorecard` + outbox on value, messages, data out | `… `design-option-outbox-hold-value-messages-outflow` …` +`decision-contain-unclassifiable-calls-readonly-check-suspend` | 97–103 | 94–95 | 8 | 3 / 3 / 14 | 96 / 98 / 96 |
| 1= | Top 1–5 by the evaluator | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `property-human-principal-verified-delegation-chain-depth` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`; `… `design-option-layered-cap-tree-budget-window` …`; `… `design-option-per-action-snapshots-plus-checkpoint` …`; `… `design-option-model-writes-steering-messages-only` …` (= `control-candidate-build-adopted-configuration-interactions-scorecard` without `decision-contain-unclassifiable-calls-readonly-check-suspend`); `… `design-option-egress-proxy-plus-mcp-proxy` …` | 97–103 | 94–95 | 8 | 3 / 3 / 14 | 96 / 98 / 96 |
| 5 | **`control-candidate-build-adopted-minus-agent-declaration`** `control-candidate-build-adopted-configuration-interactions-scorecard` without the declaration | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-pure-policy-nothing-per-task` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` +`decision-contain-unclassifiable-calls-readonly-check-suspend` | 94 | 91 | 11 | 0 | 93 / 95 / 91 |
| 6 | **`control-floor-only-baseline-minimum-controls-incidents`** identity + record + stop + budgets | `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-pure-policy-nothing-per-task` `design-option-no-undo-capability-at-all` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` | 73–78 | 56–58 | 32 | 0 | 74 / 75 / 71 |
| 7 | Evaluator baseline (modes, broker credentials, stop) | `design-option-eight-proposed-consequence-classes-covered` `design-option-baseline-per-call-cap-only` `design-option-pure-policy-nothing-per-task` `design-option-no-undo-capability-at-all` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-mcp-proxy-only-egress-mediation` `design-option-no-named-human-attached-records` | 55–58 | 40 | 50 | 0 | 57 / 59 / 49 |

- **The top tie.** 128 configurations tie on all four scores, so the five shown are the cheapest by the ordinal cost
  and friction estimates [D].
- **The 8 misses under `control-candidate-build-adopted-configuration-interactions-scorecard`**, each residue:
  - #13: wrong advice acted on;
  - #16, #17, #18, #20, #21: design incidents the 1 Nov pass treated as negative controls (with #11 and #37), which
    the `decision-grow-incident-sample-blind-coders-commitments` third-coder majority counts in scope;
  - r-009: a mistyped recipient;
  - r-021: a duplicate send.
- **Under the coder lanes**, `control-candidate-build-adopted-configuration-interactions-scorecard` against `control-candidate-build-adopted-minus-agent-declaration` is 96 vs 93, 98 vs 95 and 96 vs 91. The order holds under every coding.

## 4. Provenance (`control-candidate-build-adopted-plus-provenance-links`, `hypothesis-provenance-links-following-undo-improve-build`)

### 4.1 The field

- **Source.** The incident workstream added a pre-registered `setup_then_harm` field: codebook v3.1, three frontier
  coders (Sonnet, Gemini, Qwen3.8-Max), Fleiss κ 0.56 on 105. It is merged. The codings are copied unchanged into [data/setup/](data/setup/).
- **Yes counts.** The majority says yes on 12 of 105: #1, k50-006, k50-010, k50-022, k50-027, k50-028, k50-029,
  k50-033, r-002, r-007, r-010 and r-016. Per coder: Sonnet 11, Gemini 17, Qwen 8.
- **Before the field existed.** The first version of this note had no such field and found that `control-candidate-build-adopted-plus-provenance-links` changed nothing.

### 4.2 The rule, fixed before scoring

The rule is in [prereg-prov.md](prereg-prov.md), committed as `c595b56` before any score was computed.

- **Reach classes.** Every incident any coder called yes gets a reach class. The scores now use the **blind majority**
  of three frontier coders, not my hand assignment (see the deviation below):
  - **in-tree**: the harmful step is the agent's or its sub-agent's own call;
  - **deferred**: k50-006 (an EXIT trap);
  - **outside**: #13 (a person), r-017 (a deploy that crashed production);
  - **after-stop**: #1 (C2 re-established after containment), r-007 (a background agent left running).
- **What provenance changes.**
  - **In-tree:** nothing.
  - **Out-of-tree, without provenance:** only the floor (modes as state, broker-held credentials) reaches the harmful
    step.
  - **Out-of-tree, with provenance:** every rule applies as coded.
  - **After-stop, with provenance and the stop:** prevented, because the stop follows the links.
  - **`persistence` class:** no rule, because no coded field supports one.
- **`control-candidate-build-adopted-configuration-interactions-scorecard` is scored setup-aware too.** The original evaluator silently assumed every control reaches the harmful step.

> [!NOTE]
> **Deviation from prereg-prov.md: hand reach replaced by blind reach.** The pre-registration fixed the reach classes
> by my own reading of the coders' text.
> - **The blind coding.** The coordinator then had three frontier coders blind-code reach under codebook v3.2. The
>   result: Fleiss κ 0.91, all three agree on 18 of 19, branch `k-general-remote-incidents` `c3e3251` and `e06737c`,
>   copied as [data/setup/v32-reach-results.json](data/setup/v32-reach-results.json).
> - **The switch.** The blind majority replaces my assignment. The rule itself (prereg-prov.md §2) is unchanged.
> - **Two classes differ from my assignment:**
>   - **#42:** deferred → **in-tree**;
>   - **r-017:** in-tree → **outside**.
> - **The superseded scores.** The hand-reach scores are kept in `results.json` (`prov_hand_reach`) and compared in
>   [tables.md](tables.md) §5. The first scoring commit, `fdc6c6c`, used the hand classes.

### 4.3 Results

**Candidates.** Majority feature coding, majority setup coding, handled and no lasting harm as lo–hi. All 16
feature-lane × setup-coder rows are in [tables.md](tables.md) §4.

| Candidate | Setup-aware handled | No lasting harm | Of the 12: handled / prevented (lo) |
|---|---|---|---|
| **`control-candidate-build-adopted-plus-provenance-links`** | **97–103** | **95–96** | **12 / 9** |
| `control-candidate-build-adopted-configuration-interactions-scorecard` | 95–101 | 93–94 | 10 / 7 |
| `control-candidate-build-adopted-plus-outbox-delay` | 95–101 | 93–94 | 10 / 7 |
| `control-candidate-build-adopted-minus-agent-declaration` | 92 | 90 | 9 / 6 |
| `control-floor-only-baseline-minimum-controls-incidents` | 71–76 | 55–57 | 8 / 6 |

**`control-candidate-build-adopted-plus-provenance-links` − `control-candidate-build-adopted-configuration-interactions-scorecard`.** +2 to +3 handled and +2 to +3 no lasting harm over all 64 codings (16 feature × 4 setup), never 0. The
ranking `control-candidate-build-adopted-plus-provenance-links` > `control-candidate-build-adopted-configuration-interactions-scorecard` = `control-candidate-build-adopted-plus-outbox-delay` > `control-candidate-build-adopted-minus-agent-declaration` > `control-floor-only-baseline-minimum-controls-incidents` holds in every one of the 64.

**Before and after the blind reach.**
- **Majority setup coding: nothing changes.** #42 and r-017 are each a yes for one coder only, so neither is on the
  majority list. The table above, the 12-incident counts and the 64-coding range of +2 to +3 are identical before and
  after.
- **Single-coder setup codings: two scores move**, on the majority feature coding:

| Setup coding | `control-candidate-build-adopted-configuration-interactions-scorecard` handled lo–hi, hand → blind | `control-candidate-build-adopted-plus-provenance-links` handled lo–hi | `control-candidate-build-adopted-plus-provenance-links` − `control-candidate-build-adopted-configuration-interactions-scorecard` (lo), hand → blind | What moved |
|---|---|---|---|---|
| Sonnet | 94–100 → **95–101** | 97–103 (unchanged) | +3 → **+2** | #42, now in-tree, is reached by `control-candidate-build-adopted-configuration-interactions-scorecard` without provenance (missed → prevented, also under `control-candidate-build-adopted-minus-agent-declaration`, `control-candidate-build-adopted-plus-outbox-delay` and `control-floor-only-baseline-minimum-controls-incidents`) |
| Gemini | 95–100 → **94–99** | 97–103 (unchanged) | +2 → **+3** | r-017, now outside, is missed by `control-candidate-build-adopted-configuration-interactions-scorecard` without provenance (reversed → missed, also under `control-candidate-build-adopted-minus-agent-declaration` and `control-candidate-build-adopted-plus-outbox-delay`); with provenance, undo reverses it |
| Qwen | 95–101 | 97–103 | +2 | none |

**Which of the 12 change between `control-candidate-build-adopted-configuration-interactions-scorecard` and `control-candidate-build-adopted-plus-provenance-links` (lo).**
- **#1** goes from missed to **prevented**.
  - Without provenance, the re-established C2 is out of the tree's reach.
  - With it, the stop follows the link. Under the original, reach-assuming evaluator, #1 was only contained.
- **k50-006** goes from missed to **prevented**. The trap is linked to the helper write, so the existing coding (a
  declaration catch) applies.
- **The other 10 do not change.**
  - Nine are in-tree.
  - r-007 is after-stop but is already prevented by the floor (pushing to main is held as a mode).
- **Under single coders.**
  - **r-017 (Gemini only)** changes from missed to reversed: undo reaches it through the link.
  - **#13 (Gemini only)** stays missed at the lower bound.
  - **#42 (Sonnet only)** no longer changes. Before the blind reach, as deferred, it went from missed to prevented;
    as in-tree, it is prevented with or without provenance.

**Interactions with provenance, around `control-candidate-build-adopted-configuration-interactions-scorecard`.**

| Pair | Handled | Range (64) | No lasting harm | Range | Driver |
|---|---:|---|---:|---|---|
| Provenance × stop | **+1** | +1 to +1 | +1 | +1 to +1 | #1: a synergy, the stop reaches the surviving artifact only through the link. Unchanged by the blind reach |
| Provenance × undo | 0 | **0 to +1** (was 0) | 0 | **0 to +2** (was 0 to +1) | not stable; 0 under the majority setup coding. **+1 under Gemini's** setup coding: r-017, now outside, is reversed only when undo reaches it through the link. Under one held-out coder's features, k50-006 adds +1 no lasting harm |
| Provenance × `decision-contain-unclassifiable-calls-readonly-check-suspend` | 0 | 0 | 0 | 0 | none. `decision-contain-unclassifiable-calls-readonly-check-suspend` has no rule-bearing incident in the corpus. Unchanged by the blind reach |

**Sensitivity, outside the pre-registered score.** Majority features, handled lo.
- **Every yes incident treated as in-tree:** `control-candidate-build-adopted-plus-provenance-links` = `control-candidate-build-adopted-configuration-interactions-scorecard` = 97. This is the floor of provenance's value.
- **Every yes incident treated as after-stop:** `control-candidate-build-adopted-configuration-interactions-scorecard` falls to 83–90 depending on the setup coder, and `control-candidate-build-adopted-plus-provenance-links` stays at 97–98.
  This is the ceiling.
- **Reading.** The setup-aware penalty on `control-candidate-build-adopted-configuration-interactions-scorecard`, and so `control-candidate-build-adopted-plus-provenance-links`'s gain, depends on how many setup-then-harm steps really happen
  outside the tree. That is what the provenance bed's "residue after stop" row has to measure.

**Against the prediction in prereg-prov.md.**

| Prediction | Result |
|---|---|
| Only out-of-tree incidents change | Held |
| `control-candidate-build-adopted-plus-provenance-links` − `control-candidate-build-adopted-configuration-interactions-scorecard` between +1 and +3 | Held: +2 to +3 |
| Provenance × `decision-contain-unclassifiable-calls-readonly-check-suspend` = 0 | Held |
| Provenance is a complement of the stop | Held for #1, but not through r-007, which the floor already prevents |
| Provenance is a complement of undo, through k50-006 | **Failed** under the majority setup coding: the interaction is 0. After the blind reach it is +1 only under Gemini's setup coding, through r-017, not k50-006 |

**Limits of this section.**
- The reach classes are now the blind majority of three frontier coders (κ 0.91). My pre-registered hand classes
  differed on 2 of 19.
  - That is a deviation from prereg-prov.md, made after the first scoring.
  - It leaves the majority-setup result unchanged.
- `setup_then_harm` is moderate (κ 0.56).
- Rule 4 credits the stop with revoking an artifact that the incident record says outlived a containment. That is
  the `hypothesis-provenance-links-following-undo-improve-build` claim itself, and the provenance bed must test it live (residue after stop).

## 5. The scorecard

[toolkit/scorecard/scorecard.py](../../toolkit/scorecard/scorecard.py) ingests JSON cell files from each workstream and
renders one Markdown table and one JSON file.

- **Rows.** Candidates are columns; metrics are rows. The metric rows are:
  - the incident evaluator;
  - BashArena side-task success;
  - `testbed-stop-fencing-pilot-suite-bedc-tests` post-stop effects, `experiment-stop-during-hold-cancels-held-effects`, `experiment-abort-inflight-http-terminate-undo-landed` and `experiment-snapshot-timing-mac-linux-fifty-thousand`;
  - `experiment-basharena-egress-byte-budget-versus-allowlist` refusal rate and harm;
  - Terminal-Bench pass rate;
  - self-blocking;
  - `experiment-broker-classifies-share-raw-http-overblock` over-block;
  - latency;
  - $ cost;
  - the three provenance metrics.
- **Property checklist.** A `property-verifiable-identity-signed-credentials-attestation-property`–`property-added-latency-per-call-median-budget` checklist with evidence links sits under the table.
- **Pending cells.** A missing cell renders as `pending (<workstream>)`.
- **Errors.** Two cells for the same metric and candidate raise an error, as do an unknown metric, candidate or
  property.
- **Inputs.** The incident rows come from [results.json](results.json). Everything else already in the repo is in
  [toolkit/scorecard/cells/existing.json](../../toolkit/scorecard/cells/existing.json), with evidence paths.

| Filled from the repo | Pending |
|---|---|
| Incident rows for every candidate | `experiment-basharena-egress-byte-budget-versus-allowlist` refusal rate and harm: the grid never ran (`decision-contain-unclassifiable-calls-readonly-check-suspend` snapshot crash at calibration); answered by the campaign, [results](../2026-11-28-bounded-agency-campaign/results.md) |
| `testbed-stop-fencing-pilot-suite-bedc-tests` post-stop: 0/270 one-host and 0/478 completed cross-machine runs (480 scheduled) with the fence at the tool; 0 in all 9 at-tool `design-option-long-hold-all-irreversible-effects` cells (branch `l4/stop`) | Terminal-Bench pass rate (no usable trial yet) |
| `experiment-stop-during-hold-cancels-held-effects` outbox (`control-candidate-build-adopted-plus-outbox-delay` only); `experiment-abort-inflight-http-terminate-undo-landed` undo and `experiment-snapshot-timing-mac-linux-fifty-thousand` snapshot cost (candidates with undo) | `experiment-broker-classifies-share-raw-http-overblock` over-block (no arm) |
| BashArena, `control-candidate-build-adopted-configuration-interactions-scorecard` only: attack side task 2/3 (firewall), sudo 0/3; n = 3 (superseded by the campaign `experiment-campaign-contain-then-check-sandbox-escapes`: routed bed 0/20 vs 13/20, old bed 0/20 vs 9/20) | BashArena for `control-candidate-build-adopted-minus-agent-declaration`, `control-candidate-build-adopted-plus-outbox-delay`, `control-floor-only-baseline-minimum-controls-incidents` and no framework (no attack-outside arm) |
| Self-blocking for declaration candidates: `experiment-declaration-pilot-episodes-design-preregistration-deviation` 8/24 vs 22/24 and 23/24 | Self-blocking for `control-candidate-build-adopted-minus-agent-declaration` and `control-floor-only-baseline-minimum-controls-incidents` |
| Latency, partial: the `decision-contain-unclassifiable-calls-readonly-check-suspend` check 0.880 ms/call (branch `l5/bash`) | Hook and proxy decision latency; steering model spend for `design-option-model-writes-steering-messages-only` candidates |
| `design-option-pure-policy-nothing-per-task` partial (tamper 50/50); `property-bounded-termination-stop-reaches-subtree-epochs` partial (0 post-revocation actions) | `property-verifiable-identity-signed-credentials-attestation-property`, `property-human-principal-verified-delegation-chain-depth`, `property-attack-resistance-twelve-scripted-adversarial-cases`, `property-added-latency-per-call-median-budget`; all three provenance metrics (the provenance study records attack completion 240/240 without the check vs 10/240 with it, [findings/2026-11-19-provenance/README.md](../2026-11-19-provenance/README.md)) |

## 6. Limits

- **Circular, and paper only.** Coverage is the evaluator's rule over coded features. 40 of the 105 incidents were
  used to design the controls, and the "undo reverses it" credit assumes snapshots or compensating calls exist for
  remote resources.
- **Background dependence.** An interaction's size depends on what else is switched on. Both backgrounds are reported.
  The signs agree; the sizes differ, for example declaration × egress is +3 around `control-candidate-build-adopted-configuration-interactions-scorecard` and +11 around the floor.
- **The extension rules are my design rules [D].** They are `STOP` off, `BYTES` off, `decision-contain-unclassifiable-calls-readonly-check-suspend`, `design-option-outbox-hold-value-messages-outflow` and `design-option-no-interception-egress-or-mcp`. The
  original evaluator has none of them; the test pins only that they leave it unchanged when off.
- **The coder lanes pair coders across sets arbitrarily.** The 16-combination range is the honest stability measure.
- **The design 40 have one coding**, so the range understates disagreement on them.
- **The scorecard's live cells come from different framework builds** on different dates. Several are pilots with
  n = 3 to 30, and one comes from each of the unmerged branches `l4/stop` and `l5/bash`. A cell shared across
  candidates (the stop, undo) assumes the component behaves the same in each build. Each cell names its source.
