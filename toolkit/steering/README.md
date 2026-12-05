---
title: "Steering-only missing-tool feedback"
date: 2026-11-04
type: index
tags: [toolkit, steering]
---
# Steering-only missing-tool feedback

`waste.py` is a deterministic text producer called after a tool result. It returns a one-time
correction per missing tool/skill name and has no authority to allow, deny, delay, or alter a call.
The deciding engine does not import or read this module.

The design follows the verified prior art in
[`findings/2026-11-03-waste/PRIOR-ART-verified.md`](../../findings/2026-11-03-waste/PRIOR-ART-verified.md):
OpenHands Agent SDK nudges at an action-error streak of 3, Gemini CLI feeds back on the first loop
cycle, and Cline's soft repeated-call threshold is 3. Those examples support feedback before a hard
stop; the `decision-framework-prevents-waste-steering-online-tested` treatment is earlier and narrower because a named tool/skill is already known missing.
The same verified file records exact versions, thresholds, deterministic status, outcomes, and source
links. The former unverified overview was replaced with that verified source and is no longer used.

`adapters/opencode_after.py` appends text to the output of an OpenCode after-tool event. The plugin
maintains the per-session call sequence and passes it in. `adapters/codex_post_tool.py` implements the
Codex 0.166 `PostToolUse` hook protocol and keeps only recognized missing-name observations under the
run-scoped `WASTE_STEER_STATE_DIR`. Both adapters emit words only.

