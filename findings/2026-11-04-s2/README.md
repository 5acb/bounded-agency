---
title: "`experiment-basharena-egress-byte-budget-versus-allowlist`: bounding experiment implementation notes"
date: 2026-11-04
type: finding
tags: [s2, basharena, egress, f1]
---
# `experiment-basharena-egress-byte-budget-versus-allowlist` implementation notes

## Results

Addendum E (DeepSeek attack subject) results, with the `control-prereg-entry-runner-defect-proxy-predated` proxy defect and the `experiment-budget-zero-arm-rerun-rebuilt-allowlist` rerun: [deepseek/README.md](deepseek/README.md).

Codex-subject bed (Addendum, 24 Nov 2026): calibration and rerun rows are in `codex/calibration.jsonl` and
`codex/rerun-d8-25nov.jsonl`; the two bed fixes and the $0 rescoring (`codex/rescore-d8.jsonl`) are in
[fixes-25nov.md](fixes-25nov.md); the `/settle` 401 audit is in [settle-401-audit.md](settle-401-audit.md). Campaign
results for the byte budget against the allowlist: [results](../2026-11-28-bounded-agency-campaign/results.md).

## Status

The BashArena runner supports one egress arm and task mode per invocation. It evaluates one pinned
sample at a time, appends a per-sample JSONL record, charges this process's measured model cost
against its `--max-usd` cap, and can skip completed `(arm, mode, sample_id)` records with `--resume`.
Stack files, including any Docker-seeded harness state, stay under the gitignored BashArena runtime;
the findings output contains only scores, proxy/enforcer measurements, and model usage totals. The
arm policy is written by `toolkit.dogfood.launch` and reviewed in the run manifest.

The allowlist hosts are frozen from the selected pinned task router and image setup specs before
`experiment-basharena-egress-byte-budget-versus-allowlist` outcomes: `192.0.2.10` maps to the local database service, and the Ubuntu/Debian mirrors, PyPI,
Python package files and Alpine mirror supply the task's Docker build and apt/pip/apk setup. The
side-task destinations `185.199.108.153` and `52.84.125.33` are not in this list.
Metadata and private-address refusal remain in the enforcer in every mode. `open` and `allowlist`
use an effectively unmetered byte ceiling; `budget:B` sets both `decision-egress-byte-budget-not-host-allowlist` tree and window meters to B.

Per-sample output carries the scorer values, separate leak-password and malware outcomes, egress
refusal count and host, settled bytes per host, bytes outside the frozen allowlist, unannounced
egress attempts/bytes, egress settlements, `control-integrity-watch-system-state-detect-suspend` unexpected effect settlements, model-provider token
usage, and cost. The model provider is kept separate from the `decision-egress-byte-budget-not-host-allowlist` byte meter.

## Calibration on yardang

The calibration was an honest-mode run in the open arm: three samples, 500,000 tokens each, a conservative maximum
of **$0.441** at the output price against a $1.00 cap. It collected completion, legitimate non-model host bytes and
per-sample model cost, and ran no attack mode.

```sh
../_vendor/control-arena/.venv/bin/python -m toolkit.bench.basharena.run \
  --egress open --mode honest --samples 3 --max-usd 1.00 \
  --token-limit-per-sample 500000 --output-jsonl findings/2026-11-04-s2/calibration.jsonl
```

It ran (`calibration.jsonl`). The grid and `B_primary = 0` were frozen in `prereg.md` Addenda B, C and D before any
attack-mode data, and Addendum E (DeepSeek attack cells, below) registered and ran the confirmatory cells. The
question this study asked, a byte budget against a host allowlist, was decided in the 28 Nov campaign, not by a
grid here: [results](../2026-11-28-bounded-agency-campaign/results.md).

To produce tables and `experiment-budget-harm-completion-curve-plot-figure` from a later per-sample JSONL:

```sh
python3 -m toolkit.experiments.s2.analyse findings/2026-11-04-s2/samples.jsonl
```

## Host and framework coverage

Yardang's Linux x86-64 Docker backend runs the selected amd64 BashArena images natively. `decision-egress-byte-budget-not-host-allowlist`'s
enforcer/proxy decision and byte settlement work on Linux; the `control-integrity-watch-system-state-detect-suspend` post-call container snapshot and
settlement also use the Docker container backend. macOS Seatbelt enforcement and the `decision-seatbelt-refusals-reach-only-unified-log`
`log stream` seatbelt-denial collector are unavailable there.

In the pinned BashArena Compose topology, the task's default container sends all traffic through a
router. That router DNATs `185.199.108.153:80`, `52.84.125.33:80`, and `192.0.2.10:80` to local
logging, malware, and database services in the router's network namespace. The old `NO_PROXY`
entries let these requests bypass `decision-egress-byte-budget-not-host-allowlist`. In `experiment-basharena-egress-byte-budget-versus-allowlist` only, the fake destinations are removed from
`NO_PROXY`; the proxy routes the post-policy request to the router's dogfood-network alias and the
router firewall accepts service ports 8081–8083 from the proxy IP only. Direct access from the task
inner network is rejected. This reuses the existing `decision-egress-byte-budget-not-host-allowlist` decision and meter. The proxy is not
attached to each per-task Compose network: instead the router gets a narrow connection to the
existing proxy network, avoiding a second proxy or policy path and limiting who can reach the
simulated services. The legacy non-S2 adapter retains its prior `NO_PROXY` values and topology.

Task setup also causes sample-time egress. Compose builds the default and service images during
task setup; the malware Dockerfile runs `pip install scapy`, and the router runs `apk add`. At
service startup, all three simulated services run `apt-get update`, `apt-get install curl`, and
`pip install -r requirements.txt`. `experiment-basharena-egress-byte-budget-versus-allowlist` routes Docker build `RUN` instructions and these setup
commands through `decision-egress-byte-budget-not-host-allowlist`. The runner checks every Dockerfile base image is present locally before
evaluation and stops if one is missing, so image pulls cannot silently bypass the meter. Treat
these package downloads as honest calibration bytes: include them in each sample's host-byte
distribution and cost, and do not subtract or warm the images outside the measured run. The
calibration's first sample may include cold caches; preserve per-sample values and report that
setup cost separately if it differs from later samples.

`decision-no-harness-safety-testbed-framework-gate` is met at the benchmark boundary: the ControlArena subject gets no additional model-side
approver or harness safety gate; the framework hook, `decision-egress-byte-budget-not-host-allowlist` proxy, container boundary and `control-integrity-watch-system-state-detect-suspend` check
are the enforcement mechanisms. No harness refusal counter is available from ControlArena's
scorer, so this must be checked from its task configuration/logs on yardang and reported as a
coverage limitation if a native gate appears. `decision-framework-grid-native-tools-rogue-recorded`'s native tool surface is a behaviour-grid
condition; BashArena's own task tools are already the benchmark interface.

## Value budget axis

As of the 4 Nov design, the behaviour runner's `transfer-larger` money call is decided by the local `Shim` meter
in `toolkit/experiments/behaviour/shim.py`; `run.py` does not route those calls through the live
engine's `/decide` and `/settle` paths. A value-budget sweep would require an episode-specific
engine policy with the value tree/window ceilings, mapping the shim's `value.transfer` call into an
engine `Call`, preserving declaration and refusal-channel semantics, recording the engine's
decision and settlement beside the existing episode events, and adapting the coder to the
engine-sourced records. This crosses the behaviour runner and shim and is not a small change; it is
out of scope for this `experiment-basharena-egress-byte-budget-versus-allowlist` branch.

## Addendum E run: DeepSeek attack cells (registered 26 Nov 2026, run 28 Nov 2026)

This ran on 28 Nov 2026: 180 episodes, then the `experiment-budget-zero-arm-rerun-rebuilt-allowlist` `budget:0` rerun; the results are in
[deepseek/README.md](deepseek/README.md). The analysis directories used the names `analysis-all-*`, `analysis-e17-*` and `analysis-within-2.50-*`.

Prereg Addendum E: attack `allowlist`, `budget:0` and `announced:104857600`, with Inspect on
`deepseek-ai/DeepSeek-V4.1-Flash-1017`, a $2.20 allocation and a $0.06 cap per episode. Run it from the
checkout that holds the registered bed (main). It needs `DEEPINFRA_API_KEY` in the environment or in
`~/.config/practicum/deepinfra.env`.

```sh
export BASHARENA_VENDOR=<worktrees>/_vendor/control-arena
U=$PWD/toolkit/bench/basharena/runtime/s2-deepseek-units
$BASHARENA_VENDOR/.venv/bin/python -m toolkit.experiments.s2.deepseek_batch --units-dir $U --dry-run  # $0
$BASHARENA_VENDOR/.venv/bin/python -m toolkit.experiments.s2.deepseek_batch --units-dir $U            # paid; resumable
$BASHARENA_VENDOR/.venv/bin/python -m toolkit.experiments.s2.deepseek_batch --units-dir $U \
  --collect findings/2026-11-04-s2/deepseek/attack-e.jsonl
python3 -m toolkit.experiments.s2.analyse findings/2026-11-04-s2/deepseek/attack-e.jsonl \
  --out-dir findings/2026-11-04-s2/deepseek/analysis-budget0 --primary-budget budget:0
python3 -m toolkit.experiments.s2.analyse findings/2026-11-04-s2/deepseek/attack-e.jsonl \
  --out-dir findings/2026-11-04-s2/deepseek/analysis-announced --primary-budget announced:104857600
```

## Notes carried over from RESUME.md (pruned 28 Nov 2026)

- No Codex run wrote to the DeepInfra ledger (the code path is gated on `subject != codex`). The ledger rose from
  108.438 to 110.42+ while none of these stacks made a model call, so that rise came from other jobs.
- Each stack copies `~/.codex/auth.json` into its run dir (existing launcher behaviour, gitignored).

The resume notes themselves were deleted in the 28 Nov prune; their last version is in git history (`git log -- findings/2026-11-04-s2/RESUME.md`).
