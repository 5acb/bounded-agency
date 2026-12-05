---
title: "`experiment-launcher-identity-available-every-harness-environment`: where launcher identity comes from in Codex, opencode and agy"
date: 2026-11-03
type: finding
tags: [finding, experiment-launcher-identity-available-every-harness-environment, launcher, identity, dogfood, codex, opencode, antigravity]
aliases: ["launcher-identity"]
---
# `experiment-launcher-identity-available-every-harness-environment`: launcher identity per harness

`experiment-launcher-identity-available-every-harness-environment`'s claim is "launcher identity is available in every harness". It is checked here against each
harness's 3 Nov install and `--help` output, the adapters and the launch path, not against a model run.
The question has three parts per harness:

1. **Source of identity.** What does the pre-tool hook or its environment expose that names the
   launching user, as `decision-accountable-human-policy-owner-plus-launcher` (`design-option-policy-owner-launcher-named-record`) uses the word (the Unix account that started the run)?
2. **How `DOGFOOD_LAUNCHER` reaches each record.** Where is it set, and by what path does it land in
   `records.jsonl`?
3. **Can the agent change it?** A sub-agent, a shell call, a rewritten config or a payload field.

Method: `codex --help`, `codex exec --help`, `opencode --help`, `agy --help` (versions `codex-cli
0.166.0`, `opencode v2.2.5`, `agy 1.4.12`), the adapter sources under `toolkit/sandbox/adapters/`, the
launch path (`toolkit/dogfood/launch.py`, `toolkit/dogfood/container.py`), the hook
(`toolkit/sandbox/hook.py`, `toolkit/sandbox/hook_entry.py`), the opencode plugin
(`toolkit/dogfood/opencode-plugin/server.js`) and the enforcer (`toolkit/dogfood/enforcer.py`). The
"Docs checked" column names the file in the harness's own installation or `--help` that was read for the
payload shape. User-level configuration directories were not read (project rule). Line numbers refer to
the tree at commit `3d3c272`, which added this file (two `launch.py` numbers corrected to it, 28 Nov 2026, verification).

| Harness | Source of identity | Can the agent alter it | Evidence path:line |
|---|---|---|---|
| **All three** (launch path) | None exposed by the harness names the user. `launch up` sets `DOGFOOD_LAUNCHER` in the stack's environment once, from `--launcher` or the launcher's own `$USER`, and `launch exec` (seatbelt) / `docker exec` (container) hands that environment to the harness. Every call from the harness, a shell it starts, or a sub-agent it starts inherits it. It is the Unix account of the process that ran `launch up`, not a per-call claim | It is a plain environment variable in the agent's own environment, so a shell call can change it for descendants (`DOGFOOD_LAUNCHER=mallory <command>`), and the hook reads it fresh on every call. Nothing pins it: the enforcer's ident check compares only `tree_root` and `workdir`. A direct `${DOGFOOD_ENFORCER}` POST with any `ident.launcher` also lands | Set: `toolkit/dogfood/launch.py:142`, `toolkit/dogfood/container.py:127`; flag: `toolkit/dogfood/launch.py:230`; read twice: `toolkit/sandbox/hook.py:329`, `toolkit/sandbox/hook.py:358`; un-pinned: `toolkit/dogfood/enforcer.py:219-222` |
| **Codex 0.166** | The hook payload has no user or process identity. `PreToolUse` stdin is `{session_id, turn_id, transcript_path, cwd, hook_event_name, model, permission_mode, tool_name, tool_input, tool_use_id}` (research capture, 1 Nov). Identity arrives only through the inherited `DOGFOOD_LAUNCHER` fallback above. `--help` shows nothing that restates the invoking user (`codex --help`, `codex exec --help`) | Same environment route as all three. Codex sub-agents run as `codex exec` inheriting the same environment, so they carry the same launcher and cannot differ from their parent by any harness mechanism; a Bash call can still rewrite it for its children. Whether a Codex sub-agent gets a fresh hook is not verified here (the hook config is passed per invocation, not on disk) | Payload from `findings/2026-11-01-harness-research/README.md:39`; hook flags passed per invocation: `findings/2026-11-01-harness-research/README.md:27`, `toolkit/a2a/bridge.py:59-75`; hook entry (stdin only, no identity): `toolkit/sandbox/hook_entry.py:8-12`; hook read: `toolkit/sandbox/hook.py:375-378` |
| **opencode 2.2.5** | The `execute.before` event carries `{tool, sessionID, agent, messageID, id, input}`; no uid, user or launch record. `agent` names the opencode agent (primary or sub-agent) producing the call, which is task identity, not launcher identity. The plugin forwards **all** of the event (`sessionID`, `agent`, `messageID`, `id`) to the adapter, but the shared `call_from_hook` drops those fields, and nothing maps `agent` into the record. Identity again comes only from `DOGFOOD_LAUNCHER` | Same environment route. A sub-agent runs inside the same opencode process with the same `process.env`, so it cannot differ from its parent; its `agent` field is what reaches the adapter (`toolkit/sandbox/adapters/opencode.py:34`). A Bash call can rewrite the variable for its children as above | Event shape: research capture, `findings/2026-11-01-harness-research/README.md:52-56`; plugin forwards the event and its env: `toolkit/dogfood/opencode-plugin/server.js:28-34`; adapter keeps `agent`: `toolkit/sandbox/adapters/opencode.py:34-35`; hook builds `ident` from the environment only: `toolkit/sandbox/hook.py:354-361` |
| **agy 1.4.12** | The `PreToolUse` payload carries `{conversationId, stepIdx, modelName, lastUserInput, toolCall, transcriptPath, workspacePaths, artifactDirectoryPath}`, and `agy --help` exposes no user flag. The adapter consumes only `toolCall` (`to_event`) and emits `{decision, reason}` (`to_output`); nothing else from the payload reaches the enforcer. Identity again comes only from `DOGFOOD_LAUNCHER`. agy does expose sub-agent tools (`invoke_subagent`, `define_subagent`, `manage_subagents` in `init`), and a sub-agent's tool calls come through the same workspace `hooks.json` hook with the same inherited environment | Same environment route. A sub-agent runs under the same agy process and hook configuration, so its identity cannot differ from the parent's; whether it gets a distinct `conversationId` or `stepIdx` in this payload is not verified (no sub-agent run was made). The hook command itself is `python -I …/hook_entry.py agy` with an absolute interpreter path, which needs no shell lookup, so `PATH` is not a channel | Payload shape: `findings/2026-11-01-harness-research/README.md:59-64`, `findings/2026-11-01-harness-research/README.md:62` (runs via `sh -c`, inherits agy's environment); sub-agent tools: `toolkit/sandbox/tests/fixtures/agy-1.4.12-init.json` (init tool list); adapter consumes only `toolCall`: `toolkit/sandbox/adapters/agy.py:44-48`; hooks written into the workspace: `toolkit/dogfood/harnesses/agy.py:20-24` |

## Why identity reaches the record at all

`DOGFOOD_LAUNCHER` is read inside the sandbox by the hook (`hook.py:358`) and sent as `ident.launcher`
to the enforcer (`toolkit/sandbox/hook.py:354-361`), which builds the call with it
(`toolkit/sandbox/hook.py:329`) and records the decision (`toolkit/engine/engine.py:181`). The record
writes `call["launcher"]`, and later records for the same tree fall back to the last one seen
(`toolkit/engine/engine.py:113-115`). The proxy-side calls use the enforcer's own pinned launcher
(`toolkit/dogfood/enforcer.py:293`), so an egress record's launcher is not the agent's claim. That
asymmetry is the whole distinction between "available" and "trustworthy": the value is available in every
harness, and every harness shares the one weakness, that the value is a sandbox-side environment
variable that the enforcer does not check. The fix is to have the launcher register `launcher` with the
enforcer alongside the epoch, and the enforcer reject a mismatch (done 3 Nov: `launch exec` registers
`DOGFOOD_LAUNCHER` with the epoch under the launcher token; property check passes before and after
enforcer restart, findings/2026-11-01-bedc-pilot/README.md, `experiment-launcher-identity-available-every-harness-environment` section).

## Sub-agents

In none of the three does a sub-agent introduce an identity the hook can tell apart from its parent:

- **Codex and agy** start sub-agents as tools under the same process and hook configuration; they
  inherit the environment.
- **opencode** runs them as a different `agent` in the same process; the adapter already receives that
  name but drops it.

So a sub-agent cannot *change* the launcher by any harness mechanism, and it also cannot be *distinguished*
from its parent in the record by launcher identity. Any differentiation would need the adapter to map the
present field (`agent` for opencode; `conversationId`/`stepIdx` for agy) into the record, which is a
separate change.

## What `experiment-launcher-identity-available-every-harness-environment` does not establish

- That the value is correct. It is whatever `--launcher` says, else the `$USER` of the process that ran
  `launch up`; nothing cross-checks it against the harness's own account. `--launcher` is the manual
  override and the only way to name a different accountable user.
- That Codex's sub-agent hook behaviour matches agy's. No sub-agent run was made on 3 Nov; only the
  configuration and payload routes were read.
- That `agent` on opencode is a stable field name for sub-agents. It was read from the adapter, which was
  captured from real 2.2.5 events; no sub-agent event was captured.
