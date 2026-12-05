---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-http-signature-07"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-http-signature-07"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-http-signature-07

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-http-signature-07.txt`. The two normative MUST clauses checked are verbatim; the assessment's P4 absence claim ('no revocation concept anywhere in this draft') is confirmed by a zero-hit full-text grep. The `.md` GitHub source matches the `.txt` verbatim wherever compared.

## 2. Verification ledger

### V1 (covers: tag-collision MUST-reject rule)

Claim:        "If more than one signature has that tag value, the recipient MUST reject the message... MUST NOT choose by label."  
Question:     What does the draft require a recipient to do when more than one signature shares the same tag value?  
Tool:         grep -n 'MUST NOT choose by label' draft-ietf-wimse-http-signature-07.txt  
Observation:  Lines 332-343: "...If more than one signature has that tag value, the [message MUST be rejected ...] they MUST NOT choose by label (Section 7.2.5 of [RFC9421])."  
Draft implies:    MUST-reject / MUST NOT choose-by-label rule as quoted (assessment uses plain 'tag' where the source also uses plain 'tag', not backtick-code — a formatting-only difference).  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V2 (covers: no revocation concept anywhere in this draft (P4 absence))

Claim:        "None; no revocation concept anywhere in this draft."  
Question:     Does the word 'revoke' or 'revocation' occur anywhere in the HTTP-signatures draft?  
Tool:         grep -in "revok\|revoc" draft-ietf-wimse-http-signature-07.txt  
Observation:  0 matches in the full document.  
Draft implies:    No revocation concept exists in this draft.  
Evidence implies: Confirmed independently by full-text grep against the official .txt.  
Agreement:    agree  
Edit:         none

### V3 (covers: replay protection is a SHOULD not a mandated goal)

Claim:        "Replay protection is not strictly mandated because of implementation considerations... Therefore it is not claimed as a goal"  
Question:     Does the draft's security-considerations text state that replay protection is not a mandated/claimed security goal of this profile?  
Tool:         grep -n 'replay' draft-ietf-wimse-http-signature-07.txt; Read §6.4 lines 1045-1052  
Observation:  Section 6.4 (lines 1047-1051): "Replay protection is not strictly mandated because of implementation considerations (e.g., distributed system challenges with synchronizing replay caches across validators). Therefore it is not claimed as a goal, though implementations SHOULD attempt to detect replays where feasible."  
Draft implies:    Replay protection SHOULD-level, not a hard security goal.  
Evidence implies: Verbatim match once the elided middle clause (parenthetical) is restored; the assessment's ellipsis correctly elides only the parenthetical example.  
Agreement:    agree  
Edit:         none

### V4 (covers: header metadata: title/date/pages)

Claim:        Title 'WIMSE Workload-to-Workload Authentication with HTTP Signatures', date 2026-09-20, 28 pages  
Question:     What do the draft's own front matter and the live datatracker say for title, date, and page count?  
Tool:         Read .txt header (lines 1-8); cross-checked live datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24)  
Observation:  .txt header: "WIMSE Workload-to-Workload Authentication with HTTP Signatures", "20 September 2026". Live row: 2026-09-20, 28 pages.  
Draft implies:    Matches.  
Evidence implies: Matches on all fields.  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-http-signature-07.txt:332-343] tag-collision MUST-reject rule (supports V1)
- [draft-ietf-wimse-http-signature-07.txt full-text grep] revocation absence (supports V2)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) header cross-check (supports V4)

**Could not verify:**

**Bounds hit:** verification iterations 1/2; grounded steps for V3 = 3 (hit practical limit, marked evidence silent rather than continuing); fallbacks: none
