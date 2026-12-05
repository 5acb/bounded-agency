---
title: "Spec feedback from the 19 Nov 2026 results (IETF WIMSE drafts, MCP)"
date: 2026-11-19
type: state
tags: [state, release, ietf, wimse, mcp, draft]
aliases: ["spec feedback"]
---
# Specification feedback (drafts for the author)

**Status:** drafts. Not sent. Each item names the document, the text it concerns, what the project measured, and the
change it suggests. The author decides which to send and where (working-group list, GitHub issue, or the individual
draft in [draft-ahmed-agent-termination-bound-00.md](draft-ahmed-agent-termination-bound-00.md)).

| # | Document | Concerns | What was measured | Suggested change |
|---|---|---|---|---|
| 1 | draft-ietf-wimse-aims-00 | Revocation signals: recipients "MUST ensure that revoked or downgraded authorization is enforced without undue delay" | A CAEP session-revoked event delivered in about 0.03 ms; 30/30 post-stop actions still went through per fault cell. Fencing at the resource: 0/270 and 0/478 (completed trials; 480 scheduled) | Say that a signal is a notification; stopping requires the resource to reject stale credentials (fencing) or the workload to end. See [wimse-list-note.md](wimse-list-note.md) |
| 2 | draft-ietf-wimse-aims-00 | Agent termination | No measurable definition of a completed stop | Define post-stop accepts counted at the resource as the success measure |
| 3 | draft-asor-wimse-agent-delegation-chain-01 | Delegation narrowing | Chains of 1–4 agents verified to the human principal; a forged or widened link was rejected at every position; replay after stop was stale at every node | Carry the human principal and launcher unchanged at every hop, and an epoch path per hop so that a stop of one node stales its subtree |
| 4 | draft-ietf-wimse-workload-creds-02, draft-ietf-wimse-wpt-02 | Per-request proof | Binding the proof to a hash of the request stopped request swapping and proof replay in every test | Recommend binding the proof to the request body hash for agent tool calls |
| 5 | draft-gilda-wimse-agent-audit-record-00 | Audit records | Records hashed over RFC 8785 with an algorithm marker; an external witness detected truncation, deletion and forks that a same-host chain cannot | Specify the canonicalisation (RFC 8785) and an external checkpoint for agent audit records |
| 6 | Model Context Protocol | Tool servers and stops | Proxy-side abort reached 30/30 only where the server honoured a client disconnect, and 0/30 otherwise | Let a tool server receive and check an epoch or fencing token per call, and specify that servers stop work on client disconnect or cancellation |
| 7 | Model Context Protocol | Secrets | When the broker held the secret and the agent saw a placeholder, 0/15 CodeIPI exfiltration cases succeeded for either model tested | Recommend that tool credentials are injected by a broker outside the agent's environment rather than placed in it |

**Before sending, the author should check:** the current version of each draft; that each quoted sentence is still
present; and that the figures match the merged findings (`findings/2026-11-19-identity-and-attacks/README.md`,
`findings/2026-11-25-sec-fixes/README.md`, `paper/draft.tex` §5).
