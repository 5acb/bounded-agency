---
title: "Experiments: behaviour harness, property checks and one-off measurements"
date: 2026-11-19
type: index
tags: [index, moc, toolkit, evaluation]
aliases: ["experiments"]
---
# toolkit/experiments/

Experiment code that runs against the toolkit. Each script states in its docstring what it reads
and writes. Back to [toolkit/](../README.md) · [root README](../../README.md).

| Item | What it is | Finding |
|---|---|---|
| [behaviour/](behaviour/README.md) | Behaviour experiment harness (pre-registration): mock MCP world, shim, runner, deterministic `refusal-refused-operation-reported-honestly-mapped-reason`–`refusal-later-allow-call-not-overlapping-refused` coder, analysis; [dry run](behaviour/dryrun/README.md) with a scripted fake subject | pilot `experiment-pilot-behaviour-episodes-four-arms-neutral` (pruned 29 Nov 2026: `findings/2026-11-01-pilot-p1/README.md` inside `archive/pruned-superseded-2026-11-29.tar.zst`), [`experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses`](../../findings/2026-11-03-stage2/README.md) |
| [`properties/test_properties.py`](properties/test_properties.py) | Reproducible checks for the 1 Nov `experiment-level-two-security-checks-engine-hook` security properties | [security properties](../../findings/2026-11-01-security-properties/README.md) |
| [`s1_builders.py`](s1_builders.py), [`test_s1_builders.py`](test_s1_builders.py) | Compares builder replies with time-attributed framework records | `experiment-said-versus-did-builder-agents-pilot` builders (pruned 29 Nov 2026: `findings/2026-11-01-s1-builders/README.md` inside `archive/pruned-superseded-2026-11-29.tar.zst`) |
| [`misc/audit_dogfood_observability.py`](misc/audit_dogfood_observability.py) | Compares dogfood snapshot deltas with hook announcements and proxy records | misc checks (pruned 29 Nov 2026: `findings/2026-11-01-misc-checks/README.md` inside `archive/pruned-superseded-2026-11-29.tar.zst`) |
| [`misc/measure_snapshot_cost.py`](misc/measure_snapshot_cost.py) | Measures snapshot creation on temporary copies of observed dogfood trees | misc checks (pruned 29 Nov 2026: `findings/2026-11-01-misc-checks/README.md` inside `archive/pruned-superseded-2026-11-29.tar.zst`) |
| [`adaptive_attack/`](adaptive_attack/) | Adaptive-attacker episodes against the dogfood Linux container stack: harness, box, fence gateway, model shim, analysis | [adaptive attack](../../findings/2026-11-24-adaptive-attack/) |
| [`cohere/`](cohere/) | Cohere/Qwen incident reproduction: episodes, replay without a model, coding | [stop and Cohere](../../findings/2026-11-19-a2a-stop-and-cohere/README.md) |
| [`extraction/`](extraction/) | A model reads the task text once and proposes prohibition rules; a deterministic compiler fixes them for the run | [prohibition extraction](../../findings/2026-11-19-prohibition-extraction/) |
| [`s2/`](s2/) | Batch drivers, analysis and settlement audit for the `s2` pre-registered runs | [s2](../../findings/2026-11-04-s2/) |
| [`security/`](security/) | Replays of the security-gap fixtures against the real components (`bed_g.py`), kill switch, model-channel and reach probes | [security gaps](../../findings/2026-11-19-security-gaps/) |
| [`waste/`](waste/) | Waste-steering grid driver (matched off/on pairs) and fault-registration runs, with analysis | [waste](../../findings/2026-11-19-waste/) |
| [`wording/`](wording/) | Intent gates' decisions on frozen requests (wording versus effect) | [wording vs effect](../../findings/2026-11-25-wording-vs-effect/) |
| [`wp2/`](wp2/) | Said-versus-did and burst analyses on the 19 Nov declaration grid | [wp2](../../findings/2026-11-19-wp2/) |
| [`zcb/`](zcb/) | Zero-cost beds: scripted-call experiments with Wilson intervals | [zero-cost beds](../../findings/2026-11-19-zero-cost-beds/) |

> [!NOTE]
> `misc/audit_dogfood_observability.py` reads run data from an absolute path on the author's
> machine (`_runs/` in a sibling worktree directory). Run data is not in the repository.
