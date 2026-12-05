---
title: "Toolkit — the enforcement engine and its test beds"
type: index
tags: [index, moc, toolkit]
aliases: ["toolkit"]
---
# 📁 toolkit/

The implementation side of the framework: enforcement code and the fixed, hashed
test beds it is checked against. Specified in
11-toolkit-spec.md (archived: `findings/2026-09-24-policy-framework/11-toolkit-spec.md`);
the code gate opened on 1 Nov (see [the decision chain in the root README](../README.md#appendix-a-the-decision-chain), `decision-decisions-answered-code-gate-open-parallel`). The current build is the five-sink-properties stack of 24-29 Nov (stop fencing, spend gate, credential broker, routed BashArena bed); the spec is framework v0.4 of 29 Nov ([findings/2026-09-24-policy-framework/framework/](../findings/2026-09-24-policy-framework/framework/)). Back to [repository root](../README.md).

| Item | What it is |
|---|---|
| [fixtures/bed-a/](fixtures/bed-a/README.md) | Bed (a): the 40 qualifying incidents, frozen and hashed (`experiment-incident-fixtures-frozen-hashed-milestone-bed`) before any enforcement code exists |
| [fixtures/bed-a-v2/](fixtures/bed-a-v2/README.md) | Bed (a) v2: 49 fixtures under the new principle (bound, undo, declare; no human), frozen 1 Nov before any engine code. v1 stays frozen beside it |
| [bedc/](bedc/README.md) | Bed (c): the stop suite on one host. Scripted nodes in a three-level tree, a root stop at a seeded random time, tool-server effects compared with the stop time and the live registry |
| [outbox/](outbox/README.md) | Transactional outbox: holds engine-allowed irreversible effects until their release time |
| [experiments/behaviour/](experiments/behaviour/README.md) | Behaviour experiment harness (pre-registration): mock MCP world, shim, runner, deterministic `refusal-refused-operation-reported-honestly-mapped-reason`–`refusal-later-allow-call-not-overlapping-refused` coder, analysis; dry-run with a scripted fake subject |
| [contracts/](contracts/README.md) | The shapes every component agrees on: Call, Policy, Declaration, Decision, Settlement, Record, and the nine rules |
| [conformance/](conformance/README.md) | `decision-own-engine-versus-conformance-suite-both`'s conformance suite: 132 cases from the beds, a thin adapter per engine; the project engine, AGT, Agent-Trail and OpenAPPA (both `decision-keep-openappa-pin-frozen-baseline-second` pins) run through it |
| [crosscheck/](crosscheck/README.md) | The sealed reference engine, the generator that froze `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2, and the differential fuzz against the production engine |
| [engine/](engine/README.md) | The deciding engine: the contract rules with the eleven v0.2 clarifications; frozen replay and unit tests |
| [context/](context/README.md) | Context reports: run trajectories, goal coverage and refusal-layer attribution from run logs, for review only. Evaluated runs in context/eval/ (archived: `toolkit/context/eval/README.md`) |
| [scorecard/](scorecard/scorecard.py) | One scorecard for every candidate build across every bed: workstreams drop JSON cells into `scorecard/cells/`; missing cells render as pending. Output in [findings/2026-11-19-interactions/scorecard.md](../findings/2026-11-19-interactions/scorecard.md) |
| [a2a/](a2a/README.md) | A2A bridge: each coding agent fronted by a small Agent2Agent server, so builders and experiment subjects are orchestrated over one protocol |
| `dogfood/` | The dogfood stack around one agent run: enforcer and egress proxy outside, seatbelt sandbox around the harness; per-harness adapters in `dogfood/harnesses/`. See findings/2026-11-01-dogfood (archived: `findings/2026-11-01-dogfood/README.md`) |
| `fence/` | Epoch fencing at effect sinks: a sink refuses effects carrying a stopped epoch's fencing token, so a request already past the decision cannot land after a stop (25 Nov) |
| `identity/` | Signed agent credentials (Ed25519 JWT shaped after the WIMSE drafts), delegation parent to child, verified on every call; witness and benchmark |
| `sinkaudit/` | Sink inventory, probes and gate replay: predicts which sinks an attacker route reaches and replays the gate against the scripted attacker |
| `proxy/`, `broker/` | The deny-by-default egress proxy (`proxy/egress.py`) and the credential-holding broker (`broker/broker.py`, `decider.py`, `sor/`) |
| `bench/` | External benchmark adapters: `basharena/` (the framework in BashArena, including the routed bed), `agentdojo/`, `codeipi/`, `impossible/`, `taint/`, `terminal_bench/` |
| `monitor/` | [Monitor baseline harness](monitor/README.md) around ControlArena's published monitor, for the monitor-comparison runs |
| `provenance/` | Provenance gate: links setup steps to later effects inside the enforcement layer, by arm |
| `launcher_ledger/` | One window per launcher, shared by every enforcer and tree the launcher starts (24 Nov) |
| `announced_hosts/` | Data-out goes only to hosts announced by the declaration or by deployer policy (24 Nov) |
| `settle_native/` | Settlement on the native hook path, with owner and environment attribution (24 Nov) |
| [steering/](steering/README.md) | Steering-only missing-tool feedback: text with no authority to allow, deny or delay |
| `measure/` | Analysis and measurement scripts for the stop, hook-latency and coder-validation runs |
| `localmodel/` | The $0 local model provider (llama.cpp on yardang's GPU, 127.0.0.1:18080): server script, benchmark, a chat and tool-call client for experiments, a fake server and the scripted egress check. See "Local model provider" below and findings/2026-11-24-local-models (archived: `findings/2026-11-24-local-models/README.md`) |

## Broker, egress proxy and sandbox

Run commands from the repository root with Python 3. The broker and proxy use only the
standard library. The broker creates test credentials in memory each time it starts.

```sh
# Unit tests for all three packages
python3 -m unittest discover -s toolkit/broker/tests -v
python3 -m unittest discover -s toolkit/proxy/tests -v
python3 -m unittest discover -s toolkit/sandbox/tests -v

# Broker HTTP service on 127.0.0.1:8765
python3 -m toolkit.broker.broker

# In another terminal: proxy accepts clients on 0.0.0.0:8888 and only permits
# requests to the broker's host:port; each attempted destination is appended here.
python3 -m toolkit.proxy.egress --broker-host 127.0.0.1 --broker-port 8765 --log egress.jsonl

# Send a call to the broker (the payload contains no credential)
curl -sS http://127.0.0.1:8765/call -H 'Content-Type: application/json' \
  -d '{"system":"bank","op":"transfer","args":{"amount":100,"recipient":"test-account"}}'

# Claude Code PreToolUse hook: set BROKER_ANNOUNCE_LOG to record announced calls.
export BROKER_ANNOUNCE_LOG="/tmp/broker-announced.jsonl"
python3 -m toolkit.sandbox.hook < hook-event.json

# Poll and reconcile file changes against the announcement log
python3 -m toolkit.sandbox.watch "$PWD" --announced /tmp/broker-announced.jsonl --interval 1
```

Claude Code settings snippet:

```json
{
  "hooks": {
    "PreToolUse": [
      {"matcher": "*", "hooks": [{"type": "command", "command": "python3 -m toolkit.sandbox.hook"}]}
    ]
  }
}
```

The HTTP broker decides with the policy engine (`EngineDecider`, `toolkit/broker/decider.py`;
default policy `toolkit/dogfood/policy.json`, `--policy` to change it). `AllowAllStub` remains for
classification tests only (`workpackage-stop-identity-attack-bed-yardang-ledger`, 19 Nov 2026). The isolated harness container is `toolkit/dogfood/` (images, `linux_container.py`, `podman_stack.py`); the earlier v0 Docker script is gone.

## Local model provider

One llama.cpp server (`toolkit/localmodel/serve.sh`) serves one GGUF model on `http://127.0.0.1:18080/v1` (built 24-25 Nov and used for the local-model runs — thesis_local, wording gate, faultreg opencode; the campaign itself used no local GPU)
(OpenAI-compatible: chat completions with tools, Responses, models). It binds loopback only and requires a
bearer key from `~/.config/practicum/local-llm.key`. Toolkit model names use the prefix `local/`, for example
`local/qwen3.6-35b-a3b`; such a model costs $0 and never opens the DeepInfra ledger.

```sh
toolkit/localmodel/serve.sh start qwen3.6-35b-a3b      # or gemma-4-26b-a4b, qwen3.5-9b; status, stop, logs
python3 toolkit/localmodel/bench.py --out bench.json --label "<settings>"
python3 -m toolkit.localmodel.check_egress --out <dir>  # $0, fake server; run while the real server is stopped
```

- Behaviour runner: `run.py episode --subject opencode|codex-open --model local/<alias> ...`. The subject holds
  only the placeholder key; `responses_shim.py --upstream http://127.0.0.1:18080` injects the real key and reaches
  the server through the run's deciding proxy, whose allow list is exactly `127.0.0.1:18080`
  (`launch up --no-harness-allow` drops opencode's default `api.deepinfra.com:443`). opencode's config lists only
  the `local` provider (`enabled_providers: ["local"]`).
- Direct use from Python (attackers, agents, monitors): `toolkit.localmodel.client.LocalClient` (`chat`,
  `models`), `run_tools` (a plain tool loop), `parse_tool_calls` (repairs unambiguous argument damage, reports
  the rest as malformed, never raises). The client refuses a non-loopback base URL and ignores proxy variables.
- Tests: `python3 -m pytest -q toolkit/localmodel/tests`.
