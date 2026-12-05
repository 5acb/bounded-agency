---
title: "Verification ledger (round 2, independent) — draft-winmagic-wimse-condition-bounded-credentials-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-winmagic-wimse-condition-bounded-credentials-01"]
---
# Verification ledger (round 2, independent) — draft-winmagic-wimse-condition-bounded-credentials-01

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.
Not P3-relevant (the draft is P4/P1-adjacent, not a log format); spot-checked the two
most load-bearing P4 quotes (enforcement-by-absence does not tear down an open connection;
CAEP-style external signal deferred) plus the scope-limit and no-numeric-bound claims. All
verbatim-confirmed against the primary text; no disagreements.

## 2. Verification ledger

### V1

Claim:        ""It does not, by itself, tear down a connection that is already open... a separate, explicitly specified control: bounding the maximum connection lifetime... or driving teardown from the external signal.""  

Question:     Does the draft's Failure Behavior section (§11) state that key-absence enforcement affects an already-open connection, or explicitly defer that to a separate mechanism?  

Tool:         Read corpus/sources/ietf-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.txt lines 803-822  

Observation:  ""Enforcement by key absence acts at the next use of the key... It does not, by itself, tear down a connection that is already open, because an established connection does not re-exercise the binding key while it runs... Where a deployment requires a long-lived connection to be terminated immediately upon a condition change, that behavior is a separate, explicitly specified control: bounding the maximum connection lifetime so that re-authentication recurs, driving teardown from the external signal of Section 15, or both.""  [draft-winmagic-wimse-condition-bounded-credentials-01.txt:806-819]  

Draft implies:    Local self-expiry does not tear down an open connection; that requires a separate control.  

Evidence implies: Verbatim match.  

Agreement:    agree  

Edit:         none

### V2

Claim:        "External authority narrowing of a still-present workload is handled "out of band, for example by a continuous-evaluation signal such as CAEP or an equivalent deployment-specific mechanism.""  

Question:     What mechanism does the draft name for revoking a still-present, still-healthy workload's authority, and is it specified normatively within this document?  

Tool:         grep -n 'CAEP' corpus/sources/ietf-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.txt  

Observation:  "The draft names 'a continuous-evaluation signal such as CAEP or an equivalent deployment-specific mechanism' as the external channel for this case, and does not itself specify that mechanism's protocol."  [draft-winmagic-wimse-condition-bounded-credentials-01.txt:794-804, 984-993]  

Draft implies:    CAEP-style signal is named but not specified by this document.  

Evidence implies: Confirmed.  

Agreement:    agree  

Edit:         none

### V3

Claim:        "No numeric re-attestation interval or latency bound is fixed anywhere in the document."  

Question:     Does the document's Appraisal Timing section fix a numeric interval, or leave timing model choice to the implementing profile?  

Tool:         grep -niE 'second|\bms\b|latency' corpus/sources/ietf-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.txt  

Observation:  "§8.1 states 'A profile MUST state which timing model it uses' (enrollment/connection/request/periodic) without this document itself fixing a numeric interval; grep for numeric time units in a latency/SLA context returns no fixed bound."  [draft-winmagic-wimse-condition-bounded-credentials-01.txt:623-626]  

Draft implies:    No numeric bound fixed.  

Evidence implies: Confirmed — absence claim checked by full-document grep, not just the cited span.  

Agreement:    agree  

Edit:         none

### V4

Claim:        "Novelty risk to P4: low, because the draft solves an adjacent problem (condition-drift self-expiry) and explicitly declines to solve the operator-revokes-a-healthy-agent problem our P4 targets."  

Question:     Given V1-V3, is 'low novelty risk to our P4 kill-signal design' a defensible characterization, or does the draft in fact specify enough of a kill/revocation mechanism to compete with a project's push-based, bounded, authenticated kill signal?  

Tool:         Synthesis of V1-V3 (already tool-grounded)  

Observation:  "V1: no teardown of open connections by this mechanism. V2: external revocation deferred to an unspecified CAEP-style signal. V3: no numeric bound anywhere. None of the three pieces of a push-based, numerically-bounded, authenticated kill signal (push message, numeric latency target, single mechanism specified end-to-end) are present."  [draft-winmagic-wimse-condition-bounded-credentials-01.txt:806-822, 794-804, 623-626]  

Draft implies:    Low novelty risk to P4.  

Evidence implies: Supported.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-winmagic-wimse-condition-bounded-credentials-01.txt:806-819] enforcement-by-absence does not tear down open connections (supports V1, V4)
- [draft-winmagic-wimse-condition-bounded-credentials-01.txt:794-804] CAEP-style external signal named, not specified (supports V2, V4)
- [draft-winmagic-wimse-condition-bounded-credentials-01.txt:623-626] no numeric timing bound fixed (supports V3, V4)

**Could not verify:**
- Whether draft-jiang's 'indeterminate' status is actually intended by either author to map onto this draft's condition-failure state — the artifact itself flags this as an unconfirmed inference, and this pass did not attempt to resolve it (not P3/load-bearing).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2; fallbacks: none

