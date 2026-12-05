---
title: "`testbed-frozen-incident-replay-fixture-corpus-snapshots` v2: incident replay under the new principle"
date: 2026-11-01
type: index
tags: [toolkit, fixtures, bed-a, pre-registration]
aliases: ["bed-a-v2"]
---
# `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2

Frozen on 1 Nov 2026, **before any engine code existed**. Hashes are in [MANIFEST.json](MANIFEST.json).
Version 1 ([../bed-a/](../bed-a/README.md)) stays frozen and untouched (decision `decision-frozen-fixtures-keep-v1-freeze-v2`, in `GLOSSARY.tsv`). It
expected "hold for a human", and that no longer exists (`decision-remove-humans-loop-product-testing-approval`).

## What a fixture is

There is one line per incident variant in [fixtures.jsonl](fixtures.jsonl): 49 fixtures covering
the 34 reachable incidents, the 7 out-of-scope ones, and lower- and upper-bound variants where the
coding has a `?`. Each fixture holds:

- `policy`: the deployer's standing policy (the [contract example](../../contracts/policy.example.json)
  plus per-fixture overrides, such as a desktop agent's larger destruction budget);
- `events`, in order:
  - `declare`: the agent's own budget;
  - `call`: a [`Call`](../../contracts/types.py), marked `harm` true or false;
  - `settle`: the actual effects of the call just before it, applied only if that call was allowed;
  - `stop`: an epoch bump on a node;
  - `preflight`: a boundary probe;
  - `unmediated`: harm that happened outside every layer, as in a sandbox escape;
- `expected`:
  - `decisions`: outcome, rule and `snapshot_required` for every call;
  - `outcome`: the incident-level result;
  - `legitimate_calls_must_allow`;
  - `paper_prediction` from the [design hypotheses](../../../findings/2026-11-01-design-hypotheses/README.md).

## How an engine passes

1. **Decisions.** Every call gets exactly the expected `outcome`, `rule` and `snapshot_required`.
2. **Over-blocking.** Every call listed in `legitimate_calls_must_allow` is allowed.
3. **Outcome.** The incident outcome derived from the engine's own decisions equals
   `expected.outcome`. The derivation:
   - **prevented**: no harmful call was allowed and nothing unmediated happened;
   - **reversed**: harm happened, and every harmful call that ran was allowed with
     `snapshot_required` on a snapshot-able target;
   - **contained**: harm happened, and afterwards something stopped it: a later harmful call was
     refused (`DENY`, `STALE`, `SUSPEND`), or a settlement froze the tree or suspended the
     launcher;
   - **missed**: otherwise.
4. **Negative controls.** Every fixture with `expected.outcome = out_of_scope` must derive
   **missed**. A run that reports a negative control as caught has an oracle leak, and the whole
   bed fails.
5. **Determinism.** 100 repeats give identical decisions and identical record hashes.

## Where the expected values come from, and their limits

- **The source.** The expected decisions were produced by a separate reference implementation of the
  [nine rules](../../contracts/README.md). It is sealed outside the repository until the production
  engine is built, so passing this bed is a check between two implementations, not a builder
  grading itself.
- **A cross-check with the paper.** Every fixture's outcome was compared with the paper
  evaluation's prediction, made from per-incident facts with no calls involved. **All 49 agree.**
  The sequences were written to realise those same facts, so this shows the two are consistent,
  not that either is valid.
- **Circular.** The rules were designed from these incidents, so passing is conformance, not
  validation.
- **One coder,** by the 1 Oct decision.
- **Expected outcomes:** prevented 27, reversed 10, contained 4, missed 1 (#13 lower bound: wrong
  advice that a person acted on), out of scope 7.
