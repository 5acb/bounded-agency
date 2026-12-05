---
title: "Conformance suite: one set of cases for any enforcement engine"
date: 2026-11-19
type: index
tags: [toolkit, conformance, b11]
aliases: ["conformance"]
---
# Conformance suite

`decision-own-engine-versus-conformance-suite-both`'s suite: cases from the beds and fixtures, a thin adapter per engine, and portable scoring.
Results and their reading are in [findings/2026-11-19-conformance](../../findings/2026-11-19-conformance/README.md).
Back to [toolkit](../README.md).

| File | What |
|---|---|
| [`build_cases.py`](build_cases.py) | Writes `cases/cases.jsonl` from `testbed-frozen-incident-replay-fixture-corpus-snapshots` v1/v2, the engine's contract tests, `testbed-stop-fencing-pilot-suite-bedc-tests` stop semantics, the `decision-egress-byte-budget-not-host-allowlist` egress tests and the `control-integrity-watch-system-state-detect-suspend` effect-check tests. Expected values come from those sources, never from an engine |
| [`features.py`](features.py) | The 19 mechanisms a case can need, derived from its expected blocking decisions |
| [`driver.py`](driver.py) | The engine-neutral event loop and portable scoring (allowed or blocked per call, executed or not at the tool). Standard library only, so it also runs inside the comparator containers |
| [`adapters/`](adapters/) | `ours`, `agt`, `agenttrail`, `openappa`. Each lists `SUPPORTS` (with the comparator file it relies on) and `NOT` (why a mechanism cannot be expressed) |
| [`incontainer.py`](incontainer.py), [`openappa_runner.py`](openappa_runner.py) | Entry points inside the comparator containers |
| [`run.py`](run.py) | Runs every engine and writes `results/results.json` and `results/summary.md` |
| [`port_cases.py`](port_cases.py) | The reverse direction: ports the comparators' own decision tests into `cases/ported.jsonl`, and writes the constructed `decision-keep-hypotheses-fold-passport-question-conformance` cases in `cases/composition.jsonl` |
| [`compose.py`](compose.py), [`adapters/openappa_live.py`](adapters/openappa_live.py) | `decision-keep-hypotheses-fold-passport-question-conformance`: stacks engines (a call runs only if every engine allows it); OpenAPPA decided call by call through `appa replay` |
| [`run_followups.py`](run_followups.py) | Our engine on the ported tests, the comparators' native runs, and the stacks; writes `results/followups.json` and `results/followups.md` |
| [`Dockerfile.comparators`](Dockerfile.comparators) | The Python image for AGT and Agent-Trail |
| [`Dockerfile.agt-replay`](Dockerfile.agt-replay), [`agt_replay.py`](agt_replay.py) | AGT's own replay engine with its native ACS runtime and OPA v0.70.0, for AGT's 26 fixtures |

Rules for an adapter: it may compile the deployer policy into the engine's configuration, translate
calls into the engine's input, and record observed facts (a stop, a preflight observation, settled
amounts) in the engine's documented state primitive. It may not decide. A case that needs a mechanism
the adapter does not list is reported as not expressible, never as a fail.

```sh
python3 -I toolkit/conformance/build_cases.py
python3 -I toolkit/conformance/run.py --vendor ../practicum-wt/_vendor --work /tmp/conformance-work
```

To add an engine, write `adapters/<name>.py` with `NAME`, `SUPPORTS`, `NOT`, an `Adapter(policy, case)`
class implementing `driver.py`'s six methods, and `tamper_log()` for the `property-bound-tamper-evident-log-hash-chain` check. Then add it to
`run.py`.
