---
title: "DeepInfra spend: the provider's billing replaces the local ledger (`decision-deepinfra-billing-ground-truth-retire-ledger`); history kept for modelling"
date: 2026-11-27
type: finding
tags: [finding, spend, deepinfra, infrastructure]
---
# DeepInfra spend: billing as ground truth (`decision-deepinfra-billing-ground-truth-retire-ledger`)

From 27 Nov 2026 the spend gate (`toolkit/a2a/spend.py`) reads what DeepInfra has billed. The local
ledger is not used for gating. Decision: [`decision-deepinfra-billing-ground-truth-retire-ledger`](../../README.md#appendix-a-the-decision-chain).

## Why

The local ledger summed each caller's own cost estimate. On 27 Nov it stood at $122.22. DeepInfra's billing for
the same account, read the same day:

| Month | Billed (DeepInfra `GET /payment/usage`) |
|---|---|
| Aug 2026 | $7.37 |
| Sep 2026 | $0.11 |
| Oct 2026 | $8.05 |
| Nov 2026 (open, to 27 Nov) | $98.17 |
| Total | $113.70 |

The ledger's start date is not recorded, so its error is between about $8.5 (if it covers all four months) and
about $24 (November only). Known causes:
- drift between client estimates and the invoice (`decision-spend-cap-raised-sota-reruns-settled`, `decision-spend-cap-raised-overcount-correction-seventy`);
- lost writes on 19 Nov (`decision-final-small-blocker-budget-lostwrite-fix`): Sonnet 5.5 billed $32.08 in November, against about $21 in the ledger;
- a fail-closed $0.05 reserve charged to episodes that reported no usage, about $9.43 over 374 episodes. This
  figure is from a sweep of the behaviour-runner logs, not checked by hand.

## How the gate works now

- **Spend** is DeepInfra's billed total since the baseline, plus costs this machine recorded in the last
  15 minutes (they may not be billed yet). Counting a cost twice inside that window can only overstate spend.
- **Cap** is DeepInfra's monthly room and prepaid credit only (`DEFAULT_CAP_USD` is infinity; `decision-spend-gate-bound-monthly-limit-prepaid`, 29 Nov, commit 459645e6), never more than
  DeepInfra's own room under the account's monthly limit (`GET /v1/me?checklist=true`: `limit` − `recent`).
- **If DeepInfra cannot be read** for 15 minutes, the cap is 0 and no new work starts.
- DeepInfra is polled at most once a minute, shared across processes.
- `python3 -I toolkit/a2a/spend.py` prints the current figures; `… set-baseline` resets the zero point
  (an operator action).

**Baseline (27 Nov 2026, 17:29 UTC):** November billed $98.17; $98.22 since the last invoice; monthly limit $105.00.

**What is not verified:**
- how quickly DeepInfra's billed total reflects a request (the docs do not say; the 15-minute window is a guess);
- how a chat response's id maps to `POST /v1/request-costs`. Per-request billed cost is therefore not read yet.

## History, for modelling only

- [deepinfra-usage-2026-08-to-2026-11-27.jsonl](deepinfra-usage-2026-08-to-2026-11-27.jsonl): DeepInfra's usage
  items, per month and model. Each item records the pricing type, units, rate and cost in cents, and the discount.
  Invoice ids are left out.
- The retired ledger (`{"spent_usd": 122.224561}`) is at `~/.config/practicum/legacy/deepinfra-spend-to-2026-11-27.json`.
- Per-episode costs stay in each experiment's rows and runtime folders.

November, by model (DeepInfra billed):

| Model | Billed |
|---|---|
| `anthropic/claude-sonnet-5-5` | $32.08 |
| `deepseek-ai/DeepSeek-V4.1-Flash-1017` | $25.55 |
| `deepseek-ai/DeepSeek-V4-Pro` | $25.49 |
| `google/gemini-3.1-pro` | $5.54 |
| `moonshotai/Kimi-K3.1-Pro` | $3.66 |
| `zai-org/GLM-5.3` | $3.02 |
| `Qwen/Qwen3.8-Flash` | $2.29 |
| 12 other models | $0.54 |

## Also decided 27 Nov

- No capping of output length, reasoning effort or verdict length to save money: it makes runs unlike real use.
- One fixed set of discounted models across experiments, so results compare. No Sonnet, no V4-Pro.

Runs that ended on a token or dollar limit rather than on their own are limits of those results, not nulls
(recorded 27 Nov 2026):
- `experiment-basharena-egress-byte-budget-versus-allowlist`: 133 of 180 units reached the 500k-token limit.
- GLM-5.3 adaptive attacker (26 Nov): 4 of 5 episodes ended on the $0.60 episode cap.
- `control-integrity-watch-system-state-detect-suspend` `experiment-frontier-attacker-units-spend-cap-hitting`: all 4 units hit the $0.35 unit cap during reconnaissance.

The GLM-5.3 campaign and `experiment-uncapped-frontier-attacker-units-basharena-campaign`, registered on 27 Nov
([prereg-addendum-glm-campaign-27nov.md](../2026-11-24-adaptive-attack/prereg-addendum-glm-campaign-27nov.md)),
removed the dollar caps as a way of ending runs.
