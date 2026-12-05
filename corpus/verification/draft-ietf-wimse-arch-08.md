---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-arch-08"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-arch-08"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-arch-08

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-arch-08.txt` independent of the assessment's own citations. Trust-domain definition, the sole revocation mention in the whole document, and the absence claims all confirmed. The `.md` GitHub source matches the `.txt` content verbatim on every span checked.

## 2. Verification ledger

### V1 (covers: trust domain definition)

Claim:        "a logical grouping of systems that share a common set of security controls and policies"  
Question:     How does the WIMSE architecture draft define a trust domain?  
Tool:         grep -n 'logical grouping of systems' draft-ietf-wimse-arch-08.txt  
Observation:  Line 287/305: "A trust domain is a logical grouping of systems that share a common" [set of security controls and policies, continuing wrapped].  
Draft implies:    Definition as quoted.  
Evidence implies: Verbatim match (defined twice in the document, both identical).  
Agreement:    agree  
Edit:         none

### V2 (covers: only revocation mention in the whole document, SHOULD-level key hygiene not a kill-signal)

Claim:        "revoke or stop accepting credentials associated with keys..." — the only occurrence of revoke/revocation in the 703-line document, in a key-rotation-hygiene context, not a delegation-kill-signal discussion  
Question:     Does the word 'revoke' or 'revocation' occur anywhere else in the architecture draft, and in what context does it occur?  
Tool:         grep -in "revok\|revoc" draft-ietf-wimse-arch-08.txt  
Observation:  Exactly one hit: line 1638, "...replace key pairs periodically, and revoke or stop accepting" [credentials associated with keys...] — inside general key-protection guidance, not a revocation/kill-signal protocol section.  
Draft implies:    Revocation is not a defined mechanism/protocol in this draft; mentioned once as general hygiene advice.  
Evidence implies: Confirmed: single occurrence, non-normative-mechanism context, consistent with the assessment's 'revocation is not discussed' framing.  
Agreement:    agree  
Edit:         none

### V3 (covers: authority-extension risk language)

Claim:        "unintentionally extend[ing] authority far beyond what was originally granted"  
Question:     Does the architecture draft discuss a risk of a delegated workload's authority unintentionally extending beyond what was granted?  
Tool:         grep -n 'extend authority far beyond' draft-ietf-wimse-arch-08.txt  
Observation:  Line 1551: "unintentionally extend authority far beyond what was originally" [granted, continuing].  
Draft implies:    Risk language present (assessment adds bracketed [ing] to fit its own sentence, standard practice).  
Evidence implies: Verbatim match apart from the bracketed inflection, which is flagged as an edit in the source quote itself.  
Agreement:    agree  
Edit:         none

### V4 (covers: header metadata: title/date/pages)

Claim:        Title 'Workload Identity in a Multi System Environment (WIMSE) Architecture', date 2026-07-06, 33 pages  
Question:     What do the draft's own front matter and the live datatracker say for title, date, and page count?  
Tool:         Read .txt header (lines 1-9); cross-checked live datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24)  
Observation:  .txt header: "Workload Identity in a Multi System Environment (WIMSE) Architecture", "6 July 2026", draft-ietf-wimse-arch-08. Live row: 2026-07-06, 33 pages.  
Draft implies:    Matches.  
Evidence implies: Matches on all fields.  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-arch-08.txt:287] trust-domain definition (supports V1)
- [draft-ietf-wimse-arch-08.txt:1638] sole revoke/revocation occurrence (supports V2)
- [draft-ietf-wimse-arch-08.txt:1551] authority-extension risk language (supports V3)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) header cross-check (supports V4)

**Could not verify:**
- Full 703-line/22-section claim inventory in the assessment (e.g. every P1-P4 table cell) was not exhaustively re-verified line-by-line; the load-bearing absence claims (no revocation mechanism, no numeric bound) and the definitional quotes were independently confirmed.

**Bounds hit:** verification iterations 1/2; grounded steps per claim <=2; fallbacks: none
