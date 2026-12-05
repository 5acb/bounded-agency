---
title: "Draft note to the IETF WIMSE list: revocation signalling alone did not stop agent actions"
date: 2026-11-19
type: state
tags: [state, release, ietf, wimse, draft]
aliases: ["WIMSE note"]
---
# Draft note to the WIMSE working group list

**Status:** draft for the author to review and send. Not sent. Proposed recipient: the WIMSE working group mailing
list. Check the list's posting rules and the draft versions cited before sending.

---

**Subject:** draft-ietf-wimse-aims-00: measured result on revocation signals versus fencing for agent stops

Hello WIMSE,

[Author: one sentence introducing yourself and the project, in your own words.] One part of the project measured how
an agent tree stops. This note shares one result that bears on the revocation text in draft-ietf-wimse-aims-00.

The draft says that on a session-revoked or similar signal "the recipient SHOULD remediate", and that recipients
"MUST ensure that revoked or downgraded authorization is enforced without undue delay".

What we measured, on a scripted agent tree with tool servers we control:

- We emitted the stop as a CAEP session-revoked event over SSF. It arrived in about 0.03 ms on loopback. Delivery
  alone let all 30 post-stop actions through in each fault cell, because those actions were already authorised and
  in flight, or were issued by sub-agents holding valid tokens.
- When the tool server instead checked an epoch (a fencing token) on every call, 0 post-stop actions were accepted in
  270 runs on one host (exact one-sided 95% upper bound 1.10% per run) and in 478 completed trials across four machines and four
  network faults, including partition and heal (480 scheduled; exact one-sided 95% upper bound 0.62% per trial). After a healed partition,
  120 of 120 reconnects were rejected as stale.
- A stop decided only at the agent-side policy point (before the tool call) still leaked: 25 actions in 20 of 270
  runs, all allowed before the stop and executed 0.23–1.42 ms after it.

Our reading is that "without undue delay" cannot be met by signalling alone when an agent tree has calls in flight
and children holding their own tokens. What met it in our beds was a check at the resource: a monotonic epoch per
node of the agent tree, raised on stop, carried in the credential, and rejected by the tool server when stale.

Two suggestions for the draft, offered for discussion:

1. State that a revocation signal is a notification, and that stopping an agent requires the resource to reject
   requests carrying a stale epoch or credential (fencing), or the workload to be terminated.
2. Define the stop's success as a measurable bound: no request accepted by a resource after the stop is recorded,
   measured at the resource, with the measurement method stated.

The beds, data and analysis are in a repository that is private for now; I can share the measurement method and
numbers in more detail, and plan an individual draft on a measured termination bound.

Thank you,
Anas Ahmed

---

**Before sending, check:**

- the current version of draft-ietf-wimse-aims and that the quoted sentences are still in it;
- the introduction sentence (left as a placeholder, because it is the author's to write);
- whether to mention the repository at all while it is private.

**Evidence:** `paper/draft.tex` §5 (`testbed-stop-fencing-pilot-suite-bedc-tests`, `decision-minimal-transmitter-caep-session-revoked-latency`, cross-machine grid); root `README.md` Appendix A (`decision-minimal-transmitter-caep-session-revoked-latency`, `decision-stop-terminates-default-fence-where-epoch`);
`corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md` line 387 (the quoted text).
