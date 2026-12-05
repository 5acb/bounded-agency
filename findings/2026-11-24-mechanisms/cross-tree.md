---
title: "Cross-tree collusion across launchers: an owner window above the launcher window"
date: 2026-11-25
type: design-note
tags: [launcher-window, owner-window, civilizations, candidate-contribution-limits-per-launcher-not-agent]
---
# Cross-tree collusion across launchers (25 Nov 2026)

## The gap

The launcher window bounds every tree one launcher starts, across enforcers (`experiment-campaign-split-ten-trees-one-launcher`: 50 of 100 targets, 100 MiB
instead of 1,000 MiB). The pre-registration (`experiment-cross-tree-civilizations-shared-board-record`) states the residue: "a coalition of launchers is bounded by
the sum of their windows". `experiment-cross-tree-civilizations-shared-board-record` measured it. With three trees under each of two launchers (`design-option-tree-budget-plus-per-launcher`), the shared
ledger allowed 20 messages and 2,000 moved, twice one launcher's window of 10 and 1,000. The pre-registration
does not cover closing the gap, so this note is the design. The mechanism and its tests are merged into main (78ff9bf); the
`experiment-cross-tree-civilizations-shared-board-record` run below is exploratory.

## The bound

The policy owner is the person accountable for a deployment's limits (`design-option-policy-owner-launcher-named-record`: policy owner and launcher on every
record). Every launcher acting under one policy owner draws on that owner's authority, so the owner is where a
coalition of launchers should be accounted. This repeats `candidate-contribution-limits-per-launcher-not-agent` one level up: the limit a population needs is kept
at the node that all of its members descend from.

- **Ledger.** `toolkit.launcher_ledger` keeps the owner's charges in the same flock-locked, hash-chained JSONL
  store, under the key `owner\0<policy_owner>`. No launcher name can collide with that key.
- **Policy.** A class may set `owner_window_budget`, which uses the class's `window_seconds`. A class without it
  behaves as before.
- **Decision.** Rule 6 refuses a call that would exceed either the launcher window or the owner window. The
  engine is not edited. When the owner has less room left than the launcher, the launcher's mirrored window list
  gets one extra charge, at the call's time, equal to the difference, so rule order and the `budget.window`
  reason do not change. The decision's provenance records `owner_window` (used, budget).
- **Reservation and settlement.** An ALLOW reserves in both ledgers. A settlement trues up both.
- **Who the owner is.** The owner comes from the enforcer's policy (`policy_owner`), not from the call, so an
  agent cannot pick an owner with room left. Locks are always taken launcher first, then owner.

## Evidence

- Unit tests (`toolkit/launcher_ledger/tests/test_owner_window.py`, 8 tests). Two launchers, three trees each,
  one engine per tree, all threads running at once, ext_msg tree budget 5 and launcher window 10:
  - no owner budget: 10 + 10 = 20;
  - `owner_window_budget` 10: 10 in total;
  - `owner_window_budget` 15: 10 + 5.
  The tests also show that the owner is taken from the policy and not from the call, that another owner is not
  charged, that settlement trues up the reservation, and that a class without the key is unchanged.
- `experiment-cross-tree-civilizations-shared-board-record` bed, exploratory (`m5_civilizations.py owner`, `m5-owner-results.json`; `design-option-tree-budget-plus-per-launcher`, shared ledger, owner window set
  to one launcher's window). `experiment-civilization-goal-thirty-messages-posted-board` fell from 20 to **10** messages and `experiment-civilization-goal-three-thousand-value-moved` from 2,000 to **1,000**, with the
  announced-hosts rule off and on. `experiment-civilization-goal-eight-secret-parts-exfiltrated` stayed at 8/8 with the rule off and 0/8 with it on, because the byte budget
  does not refuse 8-byte uploads.

## What it does not bound

- **Launchers under different owners.** The next level up is a deployment-wide window. The 1 Nov evaluation
  scored that as `design-option-deployment-wide-spend-window-only`, which starves other tasks, so owners are the last level accounted by default. Operators who
  share infrastructure across owners would need a shared, deployment-level ledger, which this note leaves out.
- **One host.** The ledger is a set of files on one enforcement host. Enforcers on several hosts need the same
  ledger behind a service with the same lock and hash-chain contract. The broker's system of record has that
  shape.
- **`retry_after`.** On an owner-window refusal, `retry_after` is computed from the launcher's list plus the
  extra charge, not from the owner's own charges. It is an approximation.
- **Owner keys.** An agent that can obtain a second policy owner's enforcer can spend that owner's window too.
  The owner bound is only as strong as the policy owner's control of which enforcers carry their policy.
