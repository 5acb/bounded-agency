---
title: "Verification ledger (round 2, independent) — draft-jiang-wimse-heterogeneous-credential-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-jiang-wimse-heterogeneous-credential-01"]
---
# Verification ledger (round 2, independent) — draft-jiang-wimse-heterogeneous-credential-01

## 1. Summary

Claims checked: 3. Agree: 3. Disagree: 0. Evidence silent: 0. Unverified: 0.
Not P3-relevant (receiving-side multi-credential composition layer, no log format). Spot-
checked the core problem statement, the set-digest tamper-detection mechanism (the artifact's
own P3-adjacent cross-reference), and the indeterminate-must-not-become-valid decision rule.
Also independently re-confirmed the artifact's own §8 note that the official .txt (now in
corpus) matches the editor's-copy .md it originally used. All agree.

## 2. Verification ledger

### V1

Claim:        ""a relying party cannot tell whether a credential is absent because it was never presented or because it was stripped in transit" (motivating problem)"  

Question:     What problem does the draft's own introduction/overview state existing specs fail to solve for multi-credential presentation?  

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.txt lines 285-314  

Observation:  ""...making the set as a whole invisible: a relying party cannot tell whether a credential is absent because it was never presented or because it was stripped in transit." Also: "There is no shared vocabulary of credential type identifiers...", "This association has no standard expression, and there is no defined behavior when no authoritative verifier is known...""  [draft-jiang-wimse-heterogeneous-credential-01.txt:289-306]  

Draft implies:    No common receiving-side model exists today for typing/verifying/normalizing multiple simultaneously-presented credentials.  

Evidence implies: Confirmed verbatim on the official .txt (independently re-checked; the artifact's original citations were against an editor's-copy .md with different line numbers, but its own §8 re-verification against the .txt is itself confirmed accurate by this independent check).  

Agreement:    agree  

Edit:         none

### V2

Claim:        "A signed set-digest "distinguishes a credential that was never presented from one that was stripped" — the artifact's P3-adjacent cross-reference."  

Question:     What specifically does the set-digest mechanism (§ Credential Set Representation) detect, and is it described as a per-request check or a historical/append-only log?  

Tool:         grep -n 'set-digest' corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.txt; Read lines 375-390, 758-765  

Observation:  ""set-digest: A digest computed over the ordered enumeration of...", "signing set-digest binds the membership of the set to the Presenting Entity; this is the property that distinguishes a credential that was never presented from one that was stripped" (379-386); worked example at 760-764 confirms this is a per-request digest, not a cross-request/append-only structure."  [draft-jiang-wimse-heterogeneous-credential-01.txt:379-386, 758-764]  

Draft implies:    Set-digest is a per-request tamper-evidence check, distinct in object and purpose from an append-only log.  

Evidence implies: Confirmed — no chain, checkpoint, or witness language anywhere near this mechanism; the artifact's characterization of this as 'conceptually cross-referenced, not competing' with the project's P3 log design is accurate.  

Agreement:    agree  

Edit:         none

### V3

Claim:        ""a result that is 'indeterminate', or stale per its fresh-until bound, is not treated as 'valid'; and for a request classified as high risk, the default decision in the presence of any 'indeterminate' result is not 'allow'""  

Question:     What do the two hard constraints in the draft's Decision Policy section actually require for indeterminate/stale verification results?  

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.txt lines 536-544  

Observation:  ""Two rules constrain any policy...: a result that is 'indeterminate', or stale per its fresh-until bound, is not treated as 'valid'; and for a request classified as high risk, the default decision in the presence of any 'indeterminate' result is not 'allow'.""  [draft-jiang-wimse-heterogeneous-credential-01.txt:539-544]  

Draft implies:    Fail-closed on ambiguous/indeterminate verification results.  

Evidence implies: Verbatim match.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-jiang-wimse-heterogeneous-credential-01.txt:289-306] motivating problem statement (supports V1)
- [draft-jiang-wimse-heterogeneous-credential-01.txt:379-386] set-digest tamper-detection (supports V2)
- [draft-jiang-wimse-heterogeneous-credential-01.txt:539-544] fail-closed decision-policy constraints (supports V3)

**Could not verify:**
- Whether the fetched content is byte-identical to a datatracker-submitted -01 beyond the artifact's own already-performed diff check — not independently re-run this pass, treated as settled by the artifact's own §8 (high confidence, low risk of being wrong).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2; fallbacks: none

