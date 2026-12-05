---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-workload-creds-02"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-workload-creds-02"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-workload-creds-02

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-workload-creds-02.txt`. WIT MUST-content requirement and the jti/revocation-auditing clause both confirmed verbatim. The `.md` GitHub source matches the `.txt` verbatim on every span checked.

## 2. Verification ledger

### V1 (covers: WIT MUST contain required content)

Claim:        "A WIT MUST contain the following content..."  
Question:     Does the draft state a MUST-level required-content list for the Workload Identity Token (WIT)?  
Tool:         grep -n 'A WIT MUST contain' draft-ietf-wimse-workload-creds-02.txt  
Observation:  Line 436: "A WIT MUST contain the following content, except where noted:" followed by a bulleted JOSE-header/claims list.  
Draft implies:    MUST-level content list exists.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V2 (covers: jti claim optional, useful for revoking individual WITs)

Claim:        "The jti claim is frequently useful for auditing issuance of individual WITs or to revoke them"  
Question:     What does the draft say about the optional jti claim and its relation to revoking individual WITs?  
Tool:         Read draft-ietf-wimse-workload-creds-02.txt lines 473-479  
Observation:  "jti: A unique identifier for the token. This claim is OPTIONAL. The jti claim is frequently useful for auditing issuance of individual WITs or to revoke them, but some token generation environments do not support it."  
Draft implies:    jti is OPTIONAL, framed as useful for per-token revocation/auditing but not guaranteed to be present.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V3 (covers: single-identifier-per-credential rule)

Claim:        "Deployments that distinguish several labels for the same runtime...MUST place the identity required for the access decision in that one credential. Additional correlation...MUST NOT be encoded as a second workload identifier..."  
Question:     What does the draft require when a deployment distinguishes several identity labels for the same runtime?  
Tool:         Read draft-ietf-wimse-workload-creds-02.txt lines 415-420  
Observation:  "...(for example a stable service identity and a specific instance) MUST place the identity required for the access decision in that one credential. Additional correlation for logging or operations MUST NOT be encoded as a second workload identifier in the same WIT or WIC."  
Draft implies:    Confirmed rule as quoted.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V4 (covers: header metadata: title/date/pages)

Claim:        Title 'WIMSE Workload Credentials', date 2026-07-02, 27 pages  
Question:     What do the draft's own front matter and the live datatracker say for title, date, and page count?  
Tool:         Read .txt header (lines 1-13); cross-checked live datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24)  
Observation:  .txt header: "WIMSE Workload Credentials", date line "2 July 2026", draft-ietf-wimse-workload-creds-02. Live row: 2026-07-02, 27 pages.  
Draft implies:    Matches.  
Evidence implies: Matches on all fields.  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-workload-creds-02.txt:436] WIT MUST-content rule (supports V1)
- [draft-ietf-wimse-workload-creds-02.txt:476-479] jti optional/revocation-auditing clause (supports V2)
- [draft-ietf-wimse-workload-creds-02.txt:415-419] single-identifier-per-credential rule (supports V3)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) header cross-check (supports V4)

**Could not verify:**
- The assessment's analytical claim 'OAuth can revoke one token, but revocation does not propagate to derived tokens and does not stop a process' is the artifact's own synthesis/opinion, not a draft quote; not independently fact-checked against this draft's text since it is not phrased as a checkable claim about this document's content.

**Bounds hit:** verification iterations 1/2; grounded steps per claim <=2; fallbacks: none
