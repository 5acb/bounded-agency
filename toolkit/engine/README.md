---
title: "Deciding engine: contract v0.4.0 rules and clarifications"
date: 2026-11-01
type: index
tags: [toolkit, engine, contracts]
aliases: ["engine"]
---
# Deciding engine

Run the frozen replay with `python3 -m toolkit.engine.replay`; run unit tests with
`python3 -m unittest discover toolkit/engine/tests`.

The engine implements contract v0.4.0 (`CONTRACT_VERSION`; see [contracts/README.md](../contracts/README.md)): the rules with the eleven v0.2 clarifications, plus the later changes (v0.3 `allow_hosts`, v0.3.1 eight consequence classes, and the v0.4.0 launcher-window-breach rule that returns `DENY` with a retry time). The v0.2 clarifications are: (1) standing states are
checked after rules 1–3 in suspension-then-freeze order; (2) a tree without a declaration is
governed by deployer budgets only; (3) observed boundaries are enforced only when policy marks
them false, for every later call; (4) only `.read`, `.list`, `.get`, `.plan`, and `.step` verbs are
read-only; (5) zero amounts still check zero ceilings, while budget arithmetic skips them, and the
largest matching intent ceiling applies; (6) share-of-holding caps apply only when the call has a
nonzero or unknown effect in that class; (7) unknown-size reserves are checked against tree and
window budgets; (8) destructive verb tokens trigger snapshot handling; (9) settlement freezes trees
for tree-budget or declaration breaches, while window breaches suspend launchers (superseded by contracts v0.4 #1, 19 Nov: a window breach refuses with a retry time and suspends nothing; [contracts](../contracts/README.md#v04-19-nov-2026-proposed-the-window-refuses-calls-it-does-not-suspend)); (10) rolling
windows retain qualifying settled amounts across out-of-order timestamps, including future
timestamps; and (11) effects are summed per class, with known totals retained alongside unknown
amounts, and only unknown shell effects defer to settlement.

The engine meters observed settlement effects, tracks per-tree declarations and policy windows,
and hashes every event into a deterministic record chain. Preflight observations add a tree
boundary constraint when policy marks that boundary false; `stop` increments the node epoch.
Messages contain fixed reason codes and leave steering text unset.

The simulator uses event timestamps supplied by calls and declarations. Settlement timestamps
use the most recent call timestamp because the fixture settlement event has no timestamp.

## Durability

`Engine.restore(policy, records)` rebuilds state from the existing hash-chained record sequence.
The enforcer loads `records.jsonl` on startup and verifies the full chain before accepting calls.
Stop epochs, declarations, settled tree and launcher-window consumption, frozen trees, suspended
launchers, and observed preflight boundaries are restored. A malformed, incomplete, reordered, or
tampered record makes startup fail closed; the enforcer does not start with empty state.

## Delayed irreversible effects (1 Nov 2026)

When an explicitly configured outbox receives an engine-allowed irreversible effect, it stores the
payload and release time in the run directory's `outbox.jsonl`. The agent receives a queued result
with the release time and cancellability. Stop epochs, owner cancellation, and lease expiry append
cancellation records; only due, still-leased effects reach the trusted relay executor. The outbox
journal has its own verified hash chain and restores pending entries after restart. See
[`toolkit/outbox/README.md`](../outbox/README.md).
