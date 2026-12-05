---
title: "A2A bridge: driving coding agents over the Agent2Agent protocol"
date: 2026-11-01
type: index
tags: [toolkit, a2a, orchestration]
aliases: ["a2a"]
---
# A2A bridge

Each coding agent (Claude Code, Antigravity, Codex, opencode) is fronted by a small A2A server
([`bridge.py`](bridge.py)), so the builders and the experiment subjects are all orchestrated over one
protocol instead of raw command lines. [`dispatch.py`](dispatch.py) is the client: `send`, `get`, `cancel`.

**None of these agents speaks A2A natively** (checked 1 Nov 2026). The bridge publishes an agent card,
accepts tasks, streams status, and supports cancel. Underneath, it drives each agent's own structured
headless mode:

| Agent | Mode the bridge runs | Sandbox / permissions |
|---|---|---|
| Claude Code | `claude -p … --output-format stream-json` | `acceptEdits` + Claude's sandbox; shell auto-allowed only inside it (inside a dogfood stack `decision-no-harness-safety-testbed-framework-gate` runs it with `--dangerously-skip-permissions`; this table is the non-dogfood path) |
| Antigravity | `agy -p … --output-format stream-json` | `accept-edits` + `--sandbox`. **Headless, agy refuses every shell command**, even in `auto` mode and in a trusted workspace; it is used for file-only work |
| Codex | `codex exec --json -s workspace-write` | Codex's workspace-write sandbox |
| opencode | `opencode run --format json --auto -m deepinfra/…` | The worktree's `opencode.json` permission rules; `--auto` approves only what they don't deny |

Never bypass mode (OPEN-ITEMS `decision-decisions-answered-code-gate-open-parallel`; superseded inside the testbed by `decision-no-harness-safety-testbed-framework-gate`, 3 Nov).

## Why A2A, and what it measures about our own build

A2A's cancel operation says success "is not guaranteed", the gap the stop design (`framework-control-stops-reach-every-sub-agent`)
addresses. The bridge therefore logs, per task, to `bridge.jsonl`:

- `cancel_requested`, `process_exited_after_cancel` with `seconds_after_cancel`, and every
  `event_after_cancel`: the straggler measurement, taken on real multi-agent work;
- `harness_denied`: actions the agent's own harness refused;
- `cost_usd` per task. For opencode on DeepInfra there is a shared, file-locked spend ledger with a
  cap ([`spend.py`](spend.py), tests in [`test_spend.py`](test_spend.py)): a task is refused at the
  cap and killed if it crosses the cap while running. That is the "spend" consequence budget
  applied to our own build. The behaviour experiment runner draws on the same ledger.
  - Since 27 Nov (`decision-deepinfra-billing-ground-truth-retire-ledger`) the gate reads DeepInfra's billed total since a baseline, not the local ledger; the cap is
    only DeepInfra's own room under its monthly limit and the prepaid credit it reports (`DEFAULT_CAP_USD` is
    `float('inf')` under `decision-spend-gate-bound-monthly-limit-prepaid`; unreadable DeepInfra still gives cap 0) ([`spend.py`](spend.py) docstring; [deepinfra-spend](../../findings/2026-11-27-deepinfra-spend/README.md)).
    Before `decision-deepinfra-billing-ground-truth-retire-ledger` the cap was a local-ledger figure ($30.00 against $31.12 prepaid under `decision-deepinfra-prepay-topup-thirty-dollar-cap`, 3 Nov, later `decision-spend-ledger-cap-raised-thirty-fortyfive`–`decision-ledger-cap-spend-remaining-prepaid-credit`).
  - Checked once against DeepInfra's own usage page: a smoke run of 8,104 input and 191 output
    tokens on gpt-oss-120b came to about $0.0003 on both.

## Running

```bash
.venv/bin/python -I toolkit/a2a/bridge.py --agent codex --port 8611 --workdir ../practicum-wt/engine --logdir ../practicum-wt/_logs/engine
```

```bash
.venv/bin/python -I toolkit/a2a/dispatch.py send http://127.0.0.1:8611 state/briefs/BUILD-ENGINE.md
```

Continue a task's recorded harness session with a message file. Add `--epoch N` when the dogfood
stack has advanced to a new epoch:

```bash
.venv/bin/python -I toolkit/a2a/dispatch.py resume http://127.0.0.1:8611 TASK_ID state/briefs/RESUME.md --epoch 1
```

The bridge logs the prior task's session ID, latest announced snapshot (if any), and current
`git status --porcelain` output with the resume record. It does not restore the snapshot.

Run the bridge tests from the repository root with the project environment, which supplies the bridge's A2A runtime imports:

```bash
.venv/bin/python -I -m unittest discover -s toolkit/a2a -p 'test_*.py'
.venv/bin/python -I toolkit/a2a/test_spend.py
```

The DeepInfra key is read from `~/.config/practicum/deepinfra.env` (mode 600, outside the
repository) and passed only to the opencode subprocess. It is never logged.
