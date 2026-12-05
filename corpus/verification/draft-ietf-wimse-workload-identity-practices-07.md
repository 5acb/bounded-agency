---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-workload-identity-practices-07"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-workload-identity-practices-07"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-workload-identity-practices-07

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-workload-identity-practices-07.txt`. Credential-invalidation and status-query-out-of-scope clauses both confirmed verbatim; the 'no chain/sub-tree concept' claim is confirmed distinct from an unrelated 'blast radius' occurrence elsewhere in the same draft (single-audience-token context, not delegation-chain scoping) — the assessment does not claim 'blast radius' is absent, only 'chain/sub-tree', so no conflict. IESG state text (AD Evaluation::AD Followup, AD Charles Eckel, shepherd Justin Richer) independently confirmed against the live datatracker. The `.md` GitHub source matches the `.txt` verbatim on every span checked.

## 2. Verification ledger

### V1 (covers: credential invalidation tied to instance lifecycle)

Claim:        "Platform issuers MUST invalidate credentials when an instance of the workload stops, pauses, or ceases to exist, unless the credential lifetime is short enough..."  
Question:     What does the draft require of platform issuers when a workload instance stops, pauses, or ceases to exist?  
Tool:         grep -n 'MUST invalidate credentials' draft-ietf-wimse-workload-identity-practices-07.txt  
Observation:  Line 1314: "Platform issuers MUST invalidate credentials when an instance of the" [workload stops, pauses, or ceases to exist, unless...].  
Draft implies:    MUST-level, instance-lifecycle-triggered invalidation, not authority-driven kill-signal revocation.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V2 (covers: status-query mechanism explicitly out of scope)

Claim:        "...is not in scope of this document" — status-query mechanism for non-immediate invalidation left unspecified  
Question:     Does the draft explicitly place a status-query mechanism for non-immediate credential invalidation out of scope?  
Tool:         grep -n 'is not in scope of this document' draft-ietf-wimse-workload-identity-practices-07.txt  
Observation:  Lines 1324-1327: "...creating a window for unauthorized use. Without a status query [mechanism, relying parties have no way to detect...] is queried varies and is not in scope of this document."  
Draft implies:    Confirmed explicit out-of-scope statement.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V3 (covers: no chain/sub-tree concept (distinguished from unrelated 'blast radius' mention))

Claim:        "no latency bound, no chain/sub-tree concept at all"  
Question:     Does this draft use 'sub-tree', 'blast radius', or 'fan-out' anywhere, and if so, in what sense — a delegation-chain scoping sense, or something else?  
Tool:         grep -in 'sub-tree\|blast radius\|fan-out' draft-ietf-wimse-workload-identity-practices-07.txt  
Observation:  One hit, line 1374: "...single-audience token limits the blast radius if the token is" [compromised, continuing] — about audience-scoping limiting the impact of one leaked token, not a delegation-chain or sub-tree revocation-scoping concept. No occurrence of 'chain depth' or 'sub-tree'.  
Draft implies:    No chain/sub-tree delegation-scoping concept exists (the assessment does not claim \'blast radius\' itself is absent).  
Evidence implies: Confirmed: the one 'blast radius' occurrence is about token-audience scoping, not a chain/sub-tree kill-signal mechanism — consistent with, not contradicting, the assessment's claim.  
Agreement:    agree  
Edit:         none

### V4 (covers: IESG state and header metadata)

Claim:        draft-ietf-wimse-workload-identity-practices-07 | Workload Identity Practices | 2026-09-22 | AD Evaluation::AD Followup; Informational; AD Charles Eckel, shepherd Justin Richer  
Question:     What does the live IETF datatracker's 'With the IESG' listing say for this draft's date, state, responsible AD, and shepherd?  
Tool:         Fetch https://datatracker.ietf.org/wg/wimse/documents/ (2026-09-24), parse the workload-identity-practices row  
Observation:  Live row (HTML, tags stripped): "32 pages | draft-ietf-wimse-workload-identity-practices-07 | Workload Identity Practices | 2026-09-22 | New | AD Evaluation::AD Followup | 36 | Submitted to IESG for Publication : Informational | Action Holder: Charles Eckel | ... Charles Eckel ... Justin Richer ..."  
Draft implies:    Date 2026-09-22, state AD Evaluation::AD Followup, Informational, AD Charles Eckel, shepherd Justin Richer, 32 pages.  
Evidence implies: Matches on date and state text; live page count is 32 (not 30/33 confusable with sibling drafts) — matches 00-document-list.md's 32-page figure for this specific draft.  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-workload-identity-practices-07.txt:1314] credential-invalidation MUST (supports V1)
- [draft-ietf-wimse-workload-identity-practices-07.txt:1324-1327] status-query out-of-scope clause (supports V2)
- [draft-ietf-wimse-workload-identity-practices-07.txt:1374] 'blast radius' occurrence, distinct context (supports V3)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) IESG-state row (supports V4)

**Could not verify:**

**Bounds hit:** verification iterations 1/2; grounded steps per claim <=2; fallbacks: none
