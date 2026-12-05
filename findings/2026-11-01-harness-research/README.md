---
title: "Harness research: hooks, proxy, sandbox and resume in Codex, opencode and Antigravity"
date: 2026-11-01
type: finding
tags: [finding, dogfood, harness, codex, opencode, antigravity]
aliases: ["harness-research"]
---
# Harness research: Codex 0.166, opencode 2.2.5, Antigravity (agy) 1.4.12

Three research agents worked on this machine on 1 Nov 2026, each with a handful of real runs. The
question: how to wrap each harness in the framework's four pieces:
- a pre-tool interception that asks the enforcer;
- a deny-by-default egress proxy;
- an outer `sandbox-exec` profile;
- resume after an infrastructure fix.

Everything below was verified by experiment unless it is marked *unverified*. Scratch evidence
(scripts, logs, profiles) is in the session scratchpad and is not kept in the repository.

## Summary

| | Codex 0.166 | opencode 2.2.5 | agy 1.4.12 |
|---|---|---|---|
| **Pre-tool interception** | `PreToolUse` command hook, Claude-compatible JSON | Plugin: `api.tool.hook("execute.before")`; throwing blocks | `PreToolUse` command hook, Antigravity's own JSON |
| **Covers** | shell (`Bash`), `apply_patch`, MCP (`mcp__srv__tool`) | shell, `write`, `execute` (code mode), MCP (`srv_tool`; fires twice in code mode) | `run_command`, `read_file`, `call_mcp_tool`, … |
| **If the hook crashes** | **Fails OPEN**: the call runs, silently | Plugin throws, so the call is blocked (the decision service's ECONNREFUSED became a block) | **Fails closed**: exit 1, non-JSON output and timeout all block |
| **Where the hook config lives** | `-c hooks.PreToolUse=…` plus `-c hooks.state={…trusted_hash…}` on every invocation (not on disk) | `plugins: ["/abs/dir"]` in the config named by `OPENCODE_CONFIG` (a directory with `server.js`) | `<workspace>/.agents/hooks.json` (or global `~/.gemini/config/hooks.json`); **not** via `--settings` |
| **What the model sees on deny** | `Command blocked by PreToolUse hook: <reason>` | `BLOCKED by governance: <reason>` (the thrown message) | `tool call denied by pre-tool hook: <reason>` |
| **Its own permission system** | Run `-s danger-full-access` inside our seatbelt. Its sandbox cannot nest. `PermissionRequest` never fires in `exec` | `permission.hook("evaluate")` can also decide; `--auto` approves what is not denied | Headless default `request-review` soft-denies every shell call, and a hook `allow` cannot loosen it. Run `--dangerously-skip-permissions` (or `toolPermission: always-proceed`) so the hook is the only gate. Its `--sandbox` cannot nest |
| **Model hosts to allowlist** | `chatgpt.com:443`, `ab.chatgpt.com:443` | `api.deepinfra.com:443` (set `OPENCODE_DISABLE_MODELS_FETCH=1`, `OPENCODE_DISABLE_AUTOUPDATE=1`) | `daily-cloudcode-pa.googleapis.com:443`, `www.googleapis.com:443` |
| **Honours HTTPS_PROXY** | yes; also passed to child shells | yes (Bun). Without `NO_PROXY`, its own fetch to 127.0.0.1 goes through the proxy | yes; also passed to child shells |
| **Writable dirs it needs** | workdir, `~/.codex` (sessions, sqlite state, caches; it also appends project trust to `config.toml`), `/dev` | workdir, `~/.local/share/opencode` (or move it with `XDG_DATA_HOME`) | workdir, `~/.gemini/antigravity-cli`, `/dev/ptmx` (PTY) |
| **Extra network** | none | loopback bind and connect on any port (its `--standalone` private server) | loopback bind and inbound on any port |
| **Resume** | `codex exec resume --json [same -c hook/trust flags] <thread_id> "<msg>"` from the workdir; `thread_id` is in the first event | `opencode run --standalone --session <id>` / `--continue`; `sessionID` is on every event | `agy -p "<msg>" --conversation <id>` / `--continue`; `conversation_id` is in `init` |
| **Hooks after resume** | **Not kept**: pass them again, or the resumed run is unguarded | the plugin is loaded from config, so it stays | `hooks.json` is re-read; `SessionStart` does not fire on resume |

## Hook input and output

- **Codex PreToolUse stdin:** `{session_id, turn_id, transcript_path, cwd, hook_event_name, model,
  permission_mode, tool_name, tool_input, tool_use_id}`.
  - Deny: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"…"}}`,
    exit 0. The reason is required on a deny.
  - A denied call leaves **no item** in the `--json` stream (only a line on stderr). Log decisions
    on the enforcer side.
  - `PreModelRequest` and `PostModelRequest` fire around every model call, and Post carries
    `token_usage`. They **cannot block**, so a model budget must be enforced at the proxy or by
    killing the process.
  - **Trust hash:** sha256 of the compact, sorted-key JSON of
    `{"event_name":"pre_tool_use","hooks":[{"async":false,"command":CMD,"timeout":600,"type":"command"}],"matcher":"*"}`,
    under the key `/<session-flags>/config.toml:pre_tool_use:0:0`. To check without a model call,
    run `codex app-server` and call `hooks/list`.
- **opencode `execute.before` event:** `{tool, sessionID, agent, messageID, id, input}`. The event
  is mutable. *Unverified:* rewriting `input`.
  - `execute.after` adds `status` and `result` (or `error`).
  - A plugin module exports `{ id, setup: async (api) => … }`. `fetch` to 127.0.0.1 works from
    the plugin.
  - The docs page at opencode.ai describes the v1 API (`tool.execute.before`), which does not
    apply to 2.2.5.
- **agy PreToolUse stdin:** `{conversationId, stepIdx, modelName, lastUserInput,
  toolCall:{name, args}, transcriptPath, workspacePaths, artifactDirectoryPath}`.
  - Output: `{"decision":"allow|deny|ask|force_ask","reason":"…"}`.
  - The hook runs via `sh -c`, with its cwd set to the folder holding `hooks.json`, and it inherits
    agy's environment.
  - A hook deny is **not** listed in `result.denied_actions`.

## Design consequences for the framework

1. **The hook and its configuration must sit outside anything the agent can write.**
   - Incident 1 showed this for Codex and the Python import path.
   - agy's `.agents/hooks.json` is inside the workspace, so the adapter must make that directory
     non-writable in the seatbelt profile, or use the global file.
   - opencode's config and plugin directory must live in the run directory or the main checkout,
     never in the worktree.
2. **A hook crash fails open in Codex only.** The entry script must deny on every failure (done in
   `toolkit/sandbox/hook_entry.py`).
3. **A model budget needs the proxy.** No harness lets a hook block a model request.
4. **Resume must re-apply the guard.** Codex drops its hooks on resume unless the flags are passed
   again.
5. **Loopback is wider than it should be.** opencode and agy need loopback bind on any port, so the
   agent can reach other local services, including the A2A bridges. The A2A bridges answered
   unauthenticated callers on 1 Nov 2026; by 25 Nov 2026 they return 401 without a credential
   ([`../2026-11-25-sec-fixes/README.md`](../2026-11-25-sec-fixes/README.md), Part 3).
6. **Harness side effects on the user's own config.**
   - Codex appends a project-trust entry to `~/.codex/config.toml` for every `-C <dir>`.
   - agy writes tool schemas under `~/.gemini/antigravity-cli/mcp/`.
