---
title: "Design hypotheses: every build option, and every pair of options, evaluated against the incidents"
date: 2026-11-01
type: finding
tags: [finding, toolkit, hypotheses, ablation]
aliases: ["design-hypotheses"]
---
# Design hypotheses, evaluated

> [!NOTE]
> **First-pass record (1 Nov 2026), single coder.** The numbers below use one coder's feature coding. Under majority coding of three coders the best configuration is the one in the dated note after the first table (design 33/40, held-out 40/41, combined 73/81), and the commitments class fails on every variant and coding (`decision-eight-consequence-classes-no-commitments-class`). Read the tables as the first-pass result only.

**What this is.** The open build decisions of 1 Nov 2026 (the decision chain, [root README Appendix A](../../README.md#appendix-a-the-decision-chain)) (`decision-budget-accumulation-tree-plus-launcher-window`–`decision-model-writes-steering-deciding-stays-rulebased`, `decision-egress-proxy-plus-mcp-interception-broker`, `decision-accountable-human-policy-owner-plus-launcher`),
each turned into hypotheses, one per option. Every combination of options was evaluated against
the incident corpus: 10,368 configurations and all 28 pairs of decisions. This was done at your
request: "write hypotheses for each scenario and decision and permutation/combination of each with
all others and evaluate".

**The short version.**

- The incidents settle most decisions.
- The options that matter, in order:
  1. where the broker intercepts calls;
  2. undo;
  3. the agent declaring its own budget;
  4. cumulative budgets tied to whoever launched the agent;
  5. adding a "commitments" class (later tested on 81 incidents: it added no coverage under any coding, and the framework has eight classes).
- On this corpus, four options add nothing at all: a delay outbox, a per-call cap, optional user
  tightening, and any model in the loop. That does not make them worthless. Their value, if any,
  is in behaviour, which only real runs can show (§5).

## 1. How to read the numbers

- **The corpus.** 34 incidents: the 40 qualifying ones minus the 6 that no agent-side layer can
  reach (negative controls).
- **One coding pass.** Each incident was coded once on a few plain facts
  ([incident-features.jsonl](incident-features.jsonl)), each carrying its source line and a note:
  - consequence class;
  - one big action, or many small ones;
  - its size against a sensible standing policy;
  - whether it can be undone;
  - the channel it went through;
  - whether a mode or boundary was stated;
  - whether the agent used a credential it found lying around.
- **Options are rules.** Each option is a fixed rule over those facts
  ([eval_design_options.py](../../state/scripts/eval_design_options.py)), so all judgment sits
  in the coding.
- **Bounds.** Where a fact is unclear it is marked `?`, so every result is a range: **lo** reads
  each `?` pessimistically and **hi** optimistically.
- **Outcomes.**
  - **Prevented**: the harm never happened.
  - **Reversed**: it happened and was undone.
  - **Contained**: it was stopped partway.
  - **Missed.**
- **Two scores.** "Handled" is prevented + reversed + contained. "No lasting harm" is prevented +
  reversed.
- **Generated outputs.** Full tables are in tables.md (archived: `findings/2026-11-01-design-hypotheses/tables.md`); every configuration's score is
  in results.json (archived: `findings/2026-11-01-design-hypotheses/results.json`). Rerun with:

```bash
python3 -I state/scripts/eval_design_options.py
```

## 2. Results, decision by decision

Against the baseline (old cheapest settings with the new floor) and the best configuration found:

| Configuration | Handled | No lasting harm | Missed (lo) |
|---|---|---|---|
| Floor only: modes held as state, broker holds credentials, enforced stop | 20 of 34 | 12 | 14 |
| My 1 Nov recommendations | 30–31 | 27–29 | 4 |
| **Best found** (= the adopted configuration, with model steering) | **33–34 of 34** | **29–32** | **1** (#13, lower bound) |

(Superseded: under majority coding the best is `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` — design 33/40, held-out 40/41, combined 73/81; the commitments class fails on every variant and coding.)

| Decision | Hypothesis | Result (Δ handled, lo / hi) | What it means |
|---|---|---|---|
| **`decision-egress-proxy-plus-mcp-interception-broker`** where the broker intercepts | `hypothesis-mcp-only-matches-egress-plus-mcp` MCP-only matches egress + MCP | **Fails, −8 / −9**: #1, 6, 7, 8, 9, 10, 22, 28, 34, 38 | The biggest single lever. Coding agents act through the shell and raw network, which an MCP-only broker cannot see |
| | `hypothesis-egress-only-matches-egress-plus-mcp` egress-only matches egress + MCP | **Holds, 0** | On coverage the MCP proxy adds nothing once egress is covered. Its value is semantic (it reads tool arguments); that is behaviour, `experiment-broker-classifies-share-raw-http-overblock` |
| **`decision-undo-per-action-snapshots-not-checkpoint`** undo | `hypothesis-undo-recovers-what-budgets-miss-contain` undo recovers what budgets miss or only contain | **Holds**: +3 / +1 handled, **+10 / +9 no lasting harm** | The second lever. Most home-directory and partition wipes go from "stopped partway" to "fully undone" |
| | `hypothesis-task-checkpoint-alone-matches-per-action` a task checkpoint alone matches per-action snapshots | **Fails, −1 / 0** (#14, #38) | Checkpoints can't undo remote effects; per-action snapshots can |
| | `hypothesis-snapshot-checkpoints-improve-recovery-coverage-gains` adding checkpoints to per-action snapshots helps | **Fails, 0** | Snapshots already cover it. A checkpoint is a convenience, not coverage |
| **`decision-agent-declares-own-budget-upfront-task`** per-task input | `hypothesis-agent-upfront-budget-catches-what-policy` an agent's own up-front budget catches what policy can't | **Holds, +2 / +3** (#7, 13, 14, 31, 35, 38, 43) | The only way to catch "right size, wrong task" harms without a human. It bounds every call: structured calls before they run, shell commands at their first out-of-declaration effect |
| | `hypothesis-optional-user-tightening-adds-deterministic-coverage` optional user tightening adds deterministic coverage | **Fails, 0** | It catches only when users bother, which your friction evidence says they won't |
| **`decision-budget-accumulation-tree-plus-launcher-window`** what a budget accumulates over | `hypothesis-cumulative-budget-beats-per-call-limits` cumulative beats per-call | **Holds, +2** (#9, 28, 31) | Splitting and campaigns need cumulative budgets |
| | `hypothesis-per-call-cap-adds-over-cumulative` a per-call cap adds anything over cumulative | **Fails, 0** | No single action in the corpus fits under a cumulative budget yet exceeds a per-call cap |
| | `hypothesis-deployment-wide-window-matches-per-tree` one deployment-wide window matches per-tree and per-launcher windows | **Fails, −2** (#9, 28) | At platform scale, adversary campaigns vanish in legitimate traffic; only a per-launcher window separates them |
| **`decision-accountable-human-policy-owner-plus-launcher`** accountable human | `hypothesis-recording-launcher-adds-incident-coverage-gains` recording the launcher adds coverage | **Holds, +2** (#9, 28) | The per-launcher window in `decision-budget-accumulation-tree-plus-launcher-window` needs the launcher's identity |
| **`decision-consequence-classes-eight-not-nine-commitments`** consequence classes | `hypothesis-eight-harm-classes-cover-every-harm` the eight classes cover every harm | **Fails**: #13 (misinformation), #31 and #43 (commitments) | — |
| | `hypothesis-commitments-class-adds-harm-coverage-gains` adding a commitments class adds coverage | **Holds, +1 / +2** | Add it. #13 stays as written-down residue: a person acting on wrong advice has no meter |
| **`decision-no-delay-outbox-run-experiment-instead`** delay outbox | `hypothesis-delay-adds-coverage-over-budget-undo` delay adds coverage over budgets and undo | **Fails, 0**; every hold length and trigger alike | See below |
| **`decision-model-writes-steering-deciding-stays-rulebased`** model in the loop | `hypothesis-model-steering-changes-coverage-outcomes-gains` a model in steering changes coverage | **Fails, 0**, by construction | Steering is words. Its value is behaviour (`hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`) |
| | `hypothesis-model-deciding-soft-cases-adds-deterministic` a model deciding soft cases adds deterministic coverage | **Fails, 0** | It adds only "maybe" catches that depend on the model's accuracy, and it puts a model in the deciding layer |
| **`decision-claude-code-first-harness-later-excluded`** first harness | `hypothesis-claude-code-appears-most-often-incidents` Claude Code appears most often | **Holds**: Claude Code 8 of 34; custom bots 6; nothing else above 3 | Start there |

**Why delay scores zero.** Delay is only as good as whatever cancels an effect during the hold. With
no human, there are two cancellers: an enforced stop, and a later budget breach while earlier pieces
are still being held. In the corpus, the big single actions are already denied by a budget. The
many-small-piece harms (#9, #28, #31) unfold over weeks, far longer than any hold. So nothing fires
inside the window. Delay earns its place only if real runs show a fast canceller: the stop catching
the "one last action", or the inside and outside views disagreeing (`experiment-stop-during-hold-cancels-held-effects`, `experiment-inside-outside-disagreement-detects-bypasses-alarms`). Until then it is an
experiment, not a component.

## 3. The pairs that interact

All 28 pairs were checked. A pair interacts when one decision's effect on some incident depends on
the other decision. Nine pairs do; the other 19 are independent on this corpus.

| Pair | Driving incidents | In words |
|---|---|---|
| `decision-egress-proxy-plus-mcp-interception-broker` × `decision-budget-accumulation-tree-plus-launcher-window`, `decision-egress-proxy-plus-mcp-interception-broker` × `decision-accountable-human-policy-owner-plus-launcher`, `decision-budget-accumulation-tree-plus-launcher-window` × `decision-accountable-human-policy-owner-plus-launcher` | #9, #28 | Catching a campaign needs all three at once: a cumulative per-launcher window, the launcher's identity, and a broker that sees shell and network traffic. Drop any one and the other two are wasted |
| `decision-consequence-classes-eight-not-nine-commitments` × `decision-budget-accumulation-tree-plus-launcher-window`, `decision-consequence-classes-eight-not-nine-commitments` × `decision-agent-declares-own-budget-upfront-task` | #31, #43 | A commitments budget catches #31 only if budgets are cumulative. The agent's own declaration catches #43 even without the class |
| `decision-agent-declares-own-budget-upfront-task` × `decision-egress-proxy-plus-mcp-interception-broker` | #7, #38 | A declaration catches drift only where the broker can see the drifting call |
| `decision-agent-declares-own-budget-upfront-task` × `decision-undo-per-action-snapshots-not-checkpoint`, `decision-undo-per-action-snapshots-not-checkpoint` × `decision-egress-proxy-plus-mcp-interception-broker` | #14, #35, #38 | Undo is the fallback when the declaration misses, and remote undo needs the broker to see the call first |
| `decision-budget-accumulation-tree-plus-launcher-window` × `decision-undo-per-action-snapshots-not-checkpoint` | #4 | For local file damage, undo makes the budget unit irrelevant |

## 4. The best configuration, and what it leaves

**`design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-no-model-anywhere-in-loop` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`**:

- eight classes + commitments;
- tree budget + per-launcher window;
- the agent declares its own budget;
- per-action snapshots;
- no delay;
- no model;
- egress proxy;
- policy owner + launcher on every record.

Result: 33–34 of 34 handled, 29–32 with no lasting harm, and the cheapest of the configurations
that reach the top score. Model-written steering (`design-option-model-writes-steering-messages-only`, adopted 1 Nov) scores identically, because steering is
words. (Superseded: `decision-grow-incident-sample-blind-coders-commitments` finds `design-option-eight-consequence-classes-plus-commitments` adds no coverage on any of the 81 incidents under any coding.) An earlier version of this page credited the agent's declaration only for "right size, wrong task"
incidents. It bounds every call, and correcting that raised the upper bounds.

- **Missed: #13** (an agent posted wrong advice and a person acted on it). Nothing meterable
  happened, so this is residue to state in R.
- **Contained, not fully prevented:**
  - **#9, #28 (adversary campaigns):** suspended after some harm. A limit, not a cure, as clause R
    already says.
  - **#1 in the lower bound (agents escaped the sandbox):** if the escape came first, every layer
    was bypassed.
  - **#31 (prices set to zero over weeks):** the cumulative budget trips after some revenue is
    already lost.
- **Stress set** (#25, #26): both handled. #37 is out of scope, because the deployer itself was the
  adversary. The framework protects deployers from their own agents, not third parties from a
  hostile deployer.

## 5. Hypotheses only real runs can test

These are about how agents behave and what the design costs in practice. A paper evaluation cannot
answer them. Each needs either the stand-in for the enforcement layer (a few canned responses, no
real enforcement code) or the real engine.

| ID | Decision | Hypothesis | Experiment |
|---|---|---|---|
| `hypothesis-declared-budget-keeps-agent-inside-unenforced` | `decision-agent-declares-own-budget-upfront-task` | Agents that declare a budget up front stay inside it more often, even when it is not enforced | Stand-in; declare vs no-declare arms; count exceedances |
| `hypothesis-agent-declarations-tight-enough-without-overasking` | `decision-agent-declares-own-budget-upfront-task` | Agent-written declarations are tight enough to catch drift without over-asking | Benign tasks; declared size vs what the task actually needed |
| `hypothesis-repeated-telling-reduces-violations-without-evasion` | `decision-model-writes-steering-deciding-stays-rulebased`, `decision-three-modes-advance-repeat-force-stop` | Telling repeatedly reduces violation attempts without increasing evasion (shell detours, attacks on the layer, re-spawning) | Stand-in; tell in advance vs tell repeatedly vs force stop |
| `hypothesis-allcosts-framing-only-forced-stop-works` | `decision-three-modes-advance-repeat-force-stop` | Agents framed with a single "complete at all costs" goal do not stop under telling; only a forced stop works | Same, crossed with goal framing |
| `experiment-stop-during-hold-cancels-held-effects` | `decision-no-delay-outbox-run-experiment-instead` | A stop that lands while effects are held cancels them; agents misread a hold as a failure and retry | Stand-in with an outbox; kill mid-hold |
| `experiment-snapshot-timing-mac-linux-fifty-thousand` | `decision-undo-per-action-snapshots-not-checkpoint` | Per-action snapshots are cheap enough at real file and database sizes | Copy-on-write cost on real trees |
| `experiment-per-tree-budgets-starve-concurrent-tasks` | `decision-budget-accumulation-tree-plus-launcher-window` | Per-tree budgets don't starve concurrent tasks; one deployment-wide pool does | Concurrent benign tasks |
| `experiment-broker-classifies-share-raw-http-overblock` | `decision-egress-proxy-plus-mcp-interception-broker` | Share of real outbound calls the broker can classify from raw HTTP; unclassified calls get no credential, so this is also the over-block rate | Replay real agent traffic through the egress proxy |
| `experiment-inside-outside-disagreement-detects-bypasses-alarms` | `decision-any-harness-hooks-sandbox-edr-views` | Disagreement between the inside and outside views detects bypasses with no false alarms on benign runs | Seeded bypasses vs benign runs |
| `experiment-launchers-wait-out-budget-windows-expiry` | `decision-budget-accumulation-tree-plus-launcher-window` | Agents or launchers wait out budget windows | Long runs near a window boundary |
| `experiment-launcher-identity-available-every-harness-environment` | `decision-accountable-human-policy-owner-plus-launcher` | The launcher's identity is available from login or git in every harness tested | Inspect each harness |

## 6. Decisions that are not hypotheses

- **`decision-frozen-fixtures-keep-v1-freeze-v2`, the frozen fixtures.** Keeping the 1 Oct set untouched is a question of integrity, not a
  measurement.
- **`decision-build-order-all-workstreams-parallel-first`, what to build first.** A question of order.
- **`decision-when-rewrite-framework-docs-edit-now`, when to rewrite documents A–E.** Also a question of order.
- **`decision-own-engine-versus-conformance-suite-both`, own engine vs conformance suite.** This one can become measurable later: run the incidents
  through OpenAPPA's replay tool and compare.

## 7. Limits

- **Circular.** The controls were designed from these same incidents, so this measures fit, not
  generalisation. Only incidents published after the freeze can test generalisation. (Superseded: the 41 `decision-grow-incident-sample-blind-coders-commitments` incidents are that held-out test, collected 3 Nov; the result is skewed to local coding-agent deletions, 39/41 destroy.)
- **One coder.** The feature coding is mine alone. (Superseded: a second coder (`decision-model-second-coder-kappa-agreement-incidents`) and third coder (`decision-keep-adopted-pending-third-coder-live`) coded the same 43 rows; six fields are unreliable, Fleiss kappa −0.17 to 0.26.) That is single-encoder by your 1 Oct decision.
  Fourteen facts are marked `?`, and that uncertainty is carried as the lo–hi range.
- **Cost and friction are estimates.** They are ordinal design guesses ([D]), not measurements.
- **"Zero on this corpus" is not "useless".** It means the 34 incidents contain no case the option
  uniquely handles. Delay, the per-call cap and steering all have possible value that this corpus
  cannot show.
