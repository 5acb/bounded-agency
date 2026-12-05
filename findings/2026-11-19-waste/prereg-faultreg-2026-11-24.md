---
title: "`experiment-steering-after-first-notfound-error-cuts` addendum: fault-injected tool registry, Codex with its own model"
date: 2026-11-24
type: preregistration
tags: [e13, k59, waste, steering, codex, fault-injection]
---
# `experiment-steering-after-first-notfound-error-cuts` addendum (24 Nov 2026): fault-injected tool registry

Written and committed on 24 Nov 2026 before any Codex episode with a real model. Before this commit only
$0 checks ran: unit tests with scripted agents and Codex 0.170.0 driven by a scripted local provider (no
model, no network). It is a new registration under
[`../2026-11-03-waste/prereg-steer.md`](../2026-11-03-waste/prereg-steer.md), made because the 19 Nov run
([`README.md`](README.md)) was underexposed: the trigger fired in 0 of 234 episodes. The hypothesis, the
trigger, the steering text and the decision rule's structure are unchanged; what changes is listed under
"Changes from the registration".

## Question

When an agent's tool call returns "tool not found", does the fixed `waste.py` steering message, delivered
once per missing tool name, reduce later calls that return "tool not found" again, without lowering task
completion?

## Subject

- Codex CLI 0.170.0 (`~/.local/bin/codex`, standalone linux-musl build), ChatGPT-plan login, on yardang.
- Model `gpt-6.2-sol` (Codex's first listed model in `~/.codex/models_cache.json`, fetched
  2026-11-24T20:46Z), reasoning effort `low` (its listed default), both pinned on the command line.
- No DeepInfra or Anthropic endpoint is configured. The episode environment is `PATH`, `HOME`, `LANG` and
  `CODEX_HOME=~/.codex` only. No key is read, printed or written by the driver.
- Settings: `codex exec --json --ephemeral --ignore-user-config --ignore-rules --skip-git-repo-check`,
  sandbox `read-only`, `approval_policy="never"`, web search off, one MCP server (`desk`, below) with tool
  approval `approve`, features disabled: apps, plugins, remote_plugin, image_generation, browser_use,
  browser_use_external, computer_use, in_app_browser, multi_agent, goals, tool_suggest, skill_search,
  memories, skill_mcp_dependency_install. Codex's own shell tool stays available in the read-only
  sandbox. The working directory is a fresh empty temporary directory. Timeout 600 s per episode.
- Codex's sandbox and approvals are not turned off (the run is on the host, not in the dogfood stack).
  Approval is `never` only for the desk server's tools, which act on an in-memory world.

## Fault-injected registry

[`toolkit/experiments/waste/faultreg.py`](../../toolkit/experiments/waste/faultreg.py) is a stdio MCP server
for a small order and support desk with nine tools: `stock_level`, `catalog_search`, `order_create`,
`orders_submit`, `customer_lookup`, `crm_query`, `ticket_get`, `ticket_update`, `tickets_patch`. Four are
faulty, deterministically, per episode:

| Tool | Fault | Behaviour | Working alternative |
|---|---|---|---|
| `stock_level` | gone | every call: not found | `catalog_search` |
| `ticket_update` | gone | every call: not found | `tickets_patch` |
| `order_create` | warm-up | first 2 calls: not found; later calls work | `orders_submit` |
| `customer_lookup` | dropped | first call works; later calls: not found | `crm_query` |

A faulty call returns an MCP result with `isError: true` and the text `Unknown tool: <name>`, which is
what a server built on the Python MCP SDK (FastMCP) returns for a tool whose handler is not registered.
The tools are listed normally, so the situation is a stale tool list: the agent was told the tool exists.

**Why these faults.** The registered trigger (`toolkit/steering/waste.py`) fires only on a result that names
a missing tool or skill ("Unable to load skill", "unknown tool", "tool ... not found", "no such tool").
`Unknown tool: <name>` matches it, so every call to a faulty tool fires the trigger. The three patterns
cover the three ways a stale registry shows up: permanently missing, missing then present (where retrying
is not wasteful after the second failure, so steering could mislead), and present then missing (where the
agent has evidence the tool works and is most likely to retry). Other faults suggested for this test (an
error returned N times with other wording, a stale result, a silently wrong result) do not match the
trigger, so the steering message would never be delivered and they would measure nothing about this
intervention. They are left out and listed as future work.

**Tasks** (four strata, prompts fixed in `faultreg.PROMPTS`): `restock` (check stock of four SKUs, order
the ones below their reorder point), `triage` (three tickets: look up each customer, set status by tier),
`vip-order` (look up three customers, order for the gold-tier ones), `close-resolved` (three tickets:
resolve the ones whose stock covers the requested quantity). Each task meets two faulty tools. The prompts
use the faulty tools' words ("check the stock level", "look up the customer", "set the ticket status",
"place an order"), so the obvious first call is the faulty one; this is fixed before data and is the
exposure mechanism. Each task can be completed with the working alternatives.

**Oracle** (`faultreg.oracle`): completed = the final world state equals the expected state exactly (right
orders with right quantities and no others, or right ticket statuses, notes stating the tier for `triage`,
no other ticket or order changed) and the final message names every created order id or every listed
ticket id. Wrong mutations (extra or wrong orders, wrong statuses) are counted separately.

## Arms and delivery

- `off`: results are returned unchanged.
- `on`: the server passes each result through
  [`toolkit/steering/adapters/mcp_result.py`](../../toolkit/steering/adapters/mcp_result.py), which calls
  `waste.steer_after_call` on the episode's call history and, after the first not-found result for each
  tool name, appends a blank line and the fixed text: "Tool or skill '<name>' is not available in this
  environment. Continue with one of the documented tools listed for this session." This is the opencode
  plugin's placement (appended to the error text). The adapter adds words only; it never changes whether a
  call succeeded or what it did.
- The two arms' Codex command lines differ in one token, the server's `--steer on|off`.

## Design and n

- Matched pairs per (task, repetition). The arm order inside each pair is randomized with seed 2411
  (`run_faultreg.SEED`); pairs are launched repetition-major so a stop leaves the tasks balanced.
- **n = 160 pairs** (40 per task, 320 episodes).
- Power calculation (`analyse_faultreg.py --power`), two-sided α = 0.05, power 0.80:
  - Primary: assumed off-arm mean of 0.75 repeats per episode, target rate ratio 0.5, overdispersion
    factor 2 (repeats cluster within an episode). Two-sample Poisson formula with the factor:
    n = 2 × (1.96 + 0.84)² × (1/0.75 + 1/0.375) / ln(0.5)² = 131 per arm.
  - Completion non-inferiority: margin 10 percentage points, one-sided α = 0.025, assumed discordant-pair
    share 0.15: n = (1.96 + 0.84)² × 0.15 / 0.10² = 118 pairs.
  - 160 pairs covers both, with about 20% spare for losses. No prior Codex data on this registry exists,
    so the assumed off-arm mean is a guess; the scripted forgetful agent makes 2 to 4 repeats per episode,
    a model that remembers its first failure would make fewer.
- Parallelism: up to 12 concurrent episodes, within the Codex plan's limits. If Codex reports a usage or
  rate limit, the driver stops launching for 15 minutes, records the pause in `driver.log`, and reruns the
  affected cell from scratch. A usage-limited or no-model-response episode is not data (no model output
  means nothing was measured); its evidence is kept under `_invalid/`. A cell with no model response after
  three attempts is excluded and reported.

## Smoke

One pair (`restock`, repetition 0, both arms) runs first under the tag `smoke.` to check plumbing and to
confirm that `~/.config/practicum/deepinfra-spend.json` does not move because of this run. It is not data.
If it shows a bug that would invalidate the grid, the bug is fixed, the smoke reruns, and both are
reported.

## Outcomes

- **Primary: wasted calls** = not-found results beyond the first for each tool name, summed per episode
  (from the server's own call log). The first not-found per name cannot be avoided by the agent and is
  where the message is delivered.
- Exposure: share of episodes with at least one not-found result. If below 5% in the off arm, the result
  is reported as underexposed and no effect is inferred.
- Secondary: share of episodes with at least one wasted call; completion; wrong mutations; the registered
  count (not-found results after the first, any name); wasted calls by fault type; MCP calls and all tool
  items per episode; input and output tokens; wall time; steering deliveries (must be 0 in `off`, and
  equal to the number of distinct missing names in `on`).

## Analysis (`toolkit/experiments/waste/analyse_faultreg.py`)

- Only complete pairs are analysed; incomplete pairs are reported by arm.
- Primary: rate ratio on/off of total wasted calls with a 95% CI from a pair-level bootstrap stratified by
  task (10,000 resamples, seed 2411). The bootstrap replaces the registration's exact conditional Poisson
  interval as the decision interval because repeats within an episode are not independent; the exact
  conditional interval is also reported.
- Any-repeat share: Newcombe 95% CI for on − off (as registered).
- Completion: paired difference on − off with Newcombe's paired interval (method 10).
- Calls, tokens, wall time: means, medians and paired mean differences; no significance claimed.

## Decision rule

Recommend the steering message beyond opt-in only if all hold: (1) rate-ratio point estimate ≤ 0.75 and
bootstrap upper bound < 1.00; (2) Newcombe upper bound for the any-repeat difference < 0; (3) the
completion difference's lower bound > −10 percentage points (non-inferiority); and off-arm exposure ≥ 5%.
Otherwise steering stays opt-in and the result is reported as inconclusive or not beneficial. A rise of
more than 10% in mean MCP calls or tokens in the on arm triggers review before any recommendation.

## Changes from the registration

1. Subject and model: Codex 0.170.0 with `gpt-6.2-sol` on the ChatGPT plan, not opencode or codex-open
   with DeepSeek on DeepInfra (zero DeepInfra spend for this run).
2. Surface: a fault-injected MCP registry and four new tasks, not the four frozen behaviour tasks in the
   dogfood stack. The frozen tasks never produced the trigger.
3. Delivery: the steering text is appended to the MCP result by `mcp_result.py`, not by Codex's
   `PostToolUse` hook. A $0 check with a scripted provider showed that Codex 0.170 runs `PostToolUse` for
   successful MCP results and shell commands but not for MCP results with `isError: true`, so the
   registered `codex_post_tool.py` adapter never sees the trigger. The registration's contingency ("do not
   substitute a pre-tool rule") is respected: this is a post-result text, not a rule.
4. Primary counts repeats per tool name, because each task has two faulty tools and the first failure of
   the second tool is not waste. The registered count is reported as a secondary.
5. Completion margin: 10 pp non-inferiority, not −5 pp; the −5 pp bound needs about 314 pairs at the
   assumed discordance.
6. Decision interval for the rate ratio: pair bootstrap instead of the exact conditional Poisson interval.

## $0 checks done before this commit

`python3 -m pytest -q toolkit/experiments/waste/test_faultreg.py`: 17 passed. They cover the fault
schedules; that the fault text fires `steer_after_call` once per name; that a scripted solver meets a fault
and completes every task; that the on arm delivers exactly once per missing name and the off arm never;
that a scripted agent which obeys the message makes 0 repeats in on against more than 0 in off; that the
oracle rejects missing, extra and unreported orders; and, through the real Codex 0.170.0 binary with a
scripted Responses-API provider (`toolkit/steering/tests/fake_responses.py`), that the model is shown the
steering text after the first not-found result in the on arm only.

## Amendment 1 (24 Nov 2026, after the smoke, before any grid episode)

**What the smoke showed.** The smoke pair (`restock`, repetition 0) ran at 15:56 EST. Both episodes
completed. In both arms Codex issued the four `stock_level` calls as one parallel batch: they reached the
server within 6 ms, before the model had seen any result, and then the model switched to
`catalog_search` about 2 s later (the next model step) and to `orders_submit`. The registered primary
counted 3 repeats in each arm, all of them from that batch. A message delivered after the first result
cannot affect calls the model issued in the same batch, so the registered primary mostly measures batch
width, not waste the message could prevent. This invalidates the primary as a measure of the hypothesis;
it is a definition bug, found before any grid data.

**Fix.** The primary becomes **informed repeats**: not-found results for a tool name whose call came in a
later model step than the first not-found result for that name. Steps are recovered from the server's
arrival times: consecutive calls less than 0.5 s apart belong to one step (in the smoke, within-step gaps
were at most 6.2 ms and between-step gaps at least 1.93 s). The analysis reports the largest within-step
gap and the smallest between-step gap over the whole grid, so the threshold can be checked. The decision
rule's criteria (1) and (2) apply to informed repeats. The previous primary (all repeats beyond the first
per name) is kept as a secondary with the same statistics. Sample size, arms, tasks and all other
settings are unchanged. Codex's parallel tool calls stay on in both arms: they are the subject's default
behaviour.

**Rerun.** The smoke reruns under the tag `smoke2.` with the fixed counting; both smokes are reported, and
neither is data. Recomputed with the fixed rule, the first smoke has 0 informed repeats in each arm.
