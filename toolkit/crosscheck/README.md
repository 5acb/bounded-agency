---
title: "Crosscheck: the sealed reference engine and the differential fuzz"
date: 2026-11-01
type: index
tags: [toolkit, engine, testing]
aliases: ["crosscheck"]
---
# Crosscheck

A second, independently written implementation of the deciding rules, used two ways. It was kept
out of the repository until the production engine ([`toolkit/engine/`](../engine/README.md), then on a separate branch,
merged into `main`) had been built, so the engine's builder could not fit to it.

| File | What |
|---|---|
| [`refengine_v01.py`](refengine_v01.py) | The reference engine at contracts v0.1. It produced the expected decisions in `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 |
| [`gen_bedv2.py`](gen_bedv2.py) | The generator that wrote and froze `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2. **Historical: do not re-run.** It overwrites the frozen fixtures |
| [`refengine.py`](refengine.py) | The reference engine, now at contracts v0.4 (19 Nov): v0.3 (the optional `allow_hosts` class, `spec-gap-call-id-idempotency-outbox-release` for the outbox, rule-6 ordering) plus v0.4 #1, a window breach is a per-call DENY. It still reproduces all 49 frozen v2 fixtures and all 18 v3 fixtures exactly. Since 24-25 Nov it also carries reservations (decide-before-settle) and path canonicalisation, and `diff_fuzz` has the ops `defer_settle`, `drop_settle` and `concurrent` ([`findings/2026-11-25-sec-fixes/README.md`, Part 3](../../findings/2026-11-25-sec-fixes/README.md)); the 13,400 mutants over 67 fixtures at 0 disagreements were rechecked on 25 Nov |
| [`diff_fuzz.py`](diff_fuzz.py) | The differential fuzz over `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 + v3. It mutates each fixture N times (amounts, classes, verbs, credentials, leases, stops, modes, shares, ceilings, zero-ceiling rules, duplicate calls, settlements, `where`, timestamps, boundaries, missing declarations, and v0.3's `allow_hosts` and host `where` forms) and compares the two engines call by call |
| [`bed_v3.py`](bed_v3.py) | Replays `testbed-frozen-incident-replay-fixture-corpus-snapshots` v3 against either engine, including the outbox events the engine does not own (queue, a stop while held, relay passes) |
| [`test_bed_v3.py`](test_bed_v3.py) | The v3 bed as a test, plus the host helpers. `PYTHONPATH=. python -m unittest toolkit.crosscheck.test_bed_v3` |
| [`show.py`](show.py) | Prints concrete disagreeing cases for one mutation type (`OP=<type>`), or for random combinations (`OP=`) |

```bash
python3 -I toolkit/crosscheck/diff_fuzz.py . 200
```

```bash
OP=share python3 -I toolkit/crosscheck/show.py .
```

## Results, 1 Nov 2026 (200 mutants per fixture, 9,800 in all)

Both engines passed all 49 fixtures at every round. The fixtures cover only the cases someone
thought of; the fuzz covers the rest.

| Round | Disagreement | Cause | Resolution |
|---|---|---|---|
| Codex engine vs reference, contracts v0.1 | 1,319 (13%) | Ten questions the nine rules left open. Two were Codex bugs, two were reference bugs | Contracts v0.2; two points are user decisions (`decision-undeclared-tree-bound-only-deployer-budgets`, `decision-forbidden-boundary-preflight-refuses-whole-tree`) |
| After the engine aligned to v0.2 | 312 (3.2%) | v0.2 wording read two ways (#5, #6); an unhandled case (#11); one Codex bug against #10 | Contracts v0.2.1 |
| After the engine aligned to v0.2.1 | 19 (0.19%) | Window pruning: one far-future call erased the launcher's window history | Fixed in the engine, with a regression test |
| After the fix | 6 (0.06%) | (a) a repeated `call_id`, five cases; (b) ordering inside rule 6, one case | Closed 3 Nov (table below, 0 of 13,400) |

## Results, 3 Nov 2026 (200 mutants per fixture, 13,400 in all, over v2 + v3)

| Round | Disagreement | Cause | Resolution |
|---|---|---|---|
| Contracts v0.3, engine and reference aligned | **0 (0.00%)** | none | The v0.2 residual closed |

## Results, 19 Nov 2026 (contracts v0.4 #1, window refuses instead of suspending)

| Round | Mutants | Disagreement | Note |
|---|---|---|---|
| v0.4 engine vs v0.3 reference (sensitivity check) | 13,400 | 547 (4.08%) | all `SUSPEND` (ref) against `DENY` (engine), rule 6: the fuzz sees the change |
| v0.4 engine vs v0.4 reference | 13,400 (200 per fixture) | **0** | |
| v0.4 engine vs v0.4 reference | 67,000 (1,000 per fixture) | **0** | |

The two cases the v0.2.1 round left open are now closed in contracts v0.3 (and checked by the
fuzz):
- **(a) Idempotency (gap `spec-gap-call-id-idempotency-outbox-release`).** A repeated `call_id` is decided again and charged again; single
  release is the outbox's job (v0.3 #5, #7).
- **(b) Ordering inside rule 6.** Classes in policy order, tree budget and share before the
  window, so the first breaching class decides and a `DENY` never suspends (v0.3 #4).

Reaching zero also closed three more gaps the fuzz found while v0.3 was being written (v0.3 #6,
#8): rule 7 is checked against the tree's settled total for a class, and a settlement with no
`where` freezes the tree.

```bash
python3 -I toolkit/crosscheck/diff_fuzz.py . 200      # 13,400 mutants; the run this table reports
python3 -I toolkit/crosscheck/bed_v3.py .            # 18 v3 fixtures x 2 engines
```
