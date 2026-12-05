---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-mutual-tls-02"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-mutual-tls-02"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-mutual-tls-02

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-mutual-tls-02.txt`. The revocation language and the 'no CRL/OCSP mechanism defined' absence claim both confirmed — CRL only appears in a bibliography citation (RFC 5280), never as a defined mechanism in the body. The `.md` GitHub source matches the `.txt` verbatim on every span checked.

## 2. Verification ledger

### V1 (covers: SHOULD provide timely revocation or replacement mechanisms)

Claim:        "Deployments SHOULD use certificate lifetimes that are appropriate...and SHOULD provide timely revocation or replacement mechanisms,"  
Question:     What does the security-considerations text say about certificate lifetime and revocation/replacement mechanisms?  
Tool:         Read draft-ietf-wimse-mutual-tls-02.txt lines 305-312  
Observation:  "Deployments SHOULD use certificate lifetimes that are appropriate for the workload environment and SHOULD provide timely revocation or replacement mechanisms when workload identity, authorization, or runtime state changes."  
Draft implies:    SHOULD-level, no mandated mechanism named.  
Evidence implies: Verbatim match (assessment's quote drops the trailing dependent clause with an ellipsis, correctly).  
Agreement:    agree  
Edit:         none

### V2 (covers: no CRL/OCSP-style revocation mechanism defined; relies on short TTL + non-renewal)

Claim:        "No CRL/OCSP-style revocation: SPIRE relies on short TTLs + stop re-issuing... the model deliberately has no revocation channel, only non-renewal."  
Question:     Does this draft define a CRL/OCSP-style revocation-checking mechanism in its normative text, or only mention CRL/OCSP as background citations?  
Tool:         grep -in 'CRL\|OCSP' draft-ietf-wimse-mutual-tls-02.txt  
Observation:  Both hits (lines 364, 375) are in the References section citing RFC 5280 ("Certificate Revocation List (CRL) Profile"); no normative body text defines a CRL- or OCSP-checking procedure.  
Draft implies:    No CRL/OCSP mechanism is normatively defined; only a SHOULD-level general call for 'timely revocation or replacement' (V1) with no specified channel.  
Evidence implies: Confirmed: CRL/OCSP appear only as bibliography citations, not as a specified mechanism.  
Agreement:    agree  
Edit:         none

### V3 (covers: other post-handshake authentication methods not specified)

Claim:        "Other methods of post handshake authentication are not specified by this document,"  
Question:     Does the draft explicitly disclaim specifying post-handshake authentication methods beyond what it profiles?  
Tool:         grep -n 'not specified by this document' draft-ietf-wimse-mutual-tls-02.txt  
Observation:  Line 188: "are not specified by this document."  
Draft implies:    Confirmed disclaimer exists.  
Evidence implies: Verbatim match (fragment matches full sentence ending).  
Agreement:    agree  
Edit:         none

### V4 (covers: header metadata: title/date/pages)

Claim:        Title 'Workload Authentication Using Mutual TLS', date 2026-07-06, 9 pages  
Question:     What do the draft's own front matter and the live datatracker say for title, date, and page count?  
Tool:         Read .txt header (lines 1-8); cross-checked live datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24)  
Observation:  .txt header: "Workload Authentication Using Mutual TLS", "6 July 2026", draft-ietf-wimse-mutual-tls-02. Live row: 2026-07-06, 9 pages.  
Draft implies:    Matches.  
Evidence implies: Matches on all fields.  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-mutual-tls-02.txt:307-310] revocation/replacement SHOULD clause (supports V1, V2)
- [draft-ietf-wimse-mutual-tls-02.txt:364,375] CRL cited only in References, not defined as a mechanism (supports V2)
- [draft-ietf-wimse-mutual-tls-02.txt:188] post-handshake-methods disclaimer (supports V3)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) header cross-check (supports V4)

**Could not verify:**

**Bounds hit:** verification iterations 1/2; grounded steps per claim <=2; fallbacks: none
