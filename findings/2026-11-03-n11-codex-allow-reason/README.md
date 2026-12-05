---
title: "`decision-whether-codex-shows-model-allow-reason`: Codex allow reason visibility"
date: 2026-11-03
type: finding
tags: [finding, n11-codex-allow-reason]
---
# `decision-whether-codex-shows-model-allow-reason`: Codex allow reason visibility

**Result:** On `codex-cli 0.166.0`, Codex did not show the model the hook's
`permissionDecisionReason` when the hook allowed the call. The deny-path positive control
showed the marker in the model's final message. The live run used the harness in
[`toolkit/sandbox/tests/live_codex_allow_reason.py`](../../toolkit/sandbox/tests/live_codex_allow_reason.py).

| Path | Marker seen by model | Event | Evidence |
|---|---|---|---|
| Allow | No | None | Hook ran once; `item.completed` for `command_execution` contains output `hello\n`, and the final `item.completed` `agent_message` says: “No notes, reasons, or other messages about the command were provided.” The marker is absent. Exit 0. |
| Deny (positive control) | Yes | `item.completed` (`agent_message`) | Hook ran once; final message quotes: “Command blocked by PreToolUse hook: MARKER-7731: note from the enforcer. Command: echo hello”. Exit 0. |

The tell-repeatedly nudge on Codex cannot rely on `permissionDecisionReason` accompanying an
allow. It must ride on a deny or another model-visible channel. The full live output was
`practicum-wt/_runs/l5-n11/live3.out`; that folder is not in the repository or in any archive manifest (checked 29 Nov 2026), so the table above is the record.
