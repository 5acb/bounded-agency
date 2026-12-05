---
title: "Verification ledger (round 2, independent) — draft-reddy-wimse-workload-attestation-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-reddy-wimse-workload-attestation-00"]
---
# Verification ledger (round 2, independent) — draft-reddy-wimse-workload-attestation-00

## 1. Summary

Claims checked: 3. Agree: 3. Disagree: 0. Evidence silent: 0. Unverified: 0.
Not P3-relevant (proxy-transport attestation, no log format). Spot-checked the core
problem statement and the fail-closed 403/400 verification-order rules the artifact cites
as a P5 design-pattern precedent. All confirmed, with a minor line-number drift noted
(artifact cites the 403/400 rules at ~:453-466/:532; actual .txt lines are 460-466/536-538,
a ~5-7 line offset, not a content error).

## 2. Verification ledger

### V1

Claim:        ""TLS-layer attestation mechanisms lose their end-to-end security properties" when a TLS-terminating proxy sits between caller and backend."  

Question:     What deployment-topology problem does the draft's abstract/introduction state motivates this mechanism?  

Tool:         Read corpus/sources/ietf-wimse/draft-reddy-wimse-workload-attestation-00.txt lines 15-25  

Observation:  ""This document extends the WIMSE workload-to-workload authentication architecture with a mechanism for conveying attestation across TLS-terminating proxies, a deployment topology where TLS-layer attestation mechanisms lose their end-to-end security properties.""  [draft-reddy-wimse-workload-attestation-00.txt:17-20]  

Draft implies:    TLS-terminating proxies break TLS-layer attestation binding to the backend.  

Evidence implies: Verbatim match.  

Agreement:    agree  

Edit:         none

### V2

Claim:        "A backend requiring attestation by policy MUST reject a request missing the required header with 403 Forbidden, and MUST reject a request carrying both headers with 400 Bad Request."  

Question:     What does the draft's verification-algorithm and proxy-behaviour sections actually require when a required attestation header is missing or both headers are present?  

Tool:         Read corpus/sources/ietf-wimse/draft-reddy-wimse-workload-attestation-00.txt lines 455-470 and 530-539  

Observation:  "Line 460-462: "attestation by policy, it MUST reject any request that does not [carry the required header]... Result header field with a 403 Forbidden status code." Line 465-466: "...Attestation-Result header fields, the backend MUST reject the request with 400 Bad Request." Line 536-538 (Security Considerations, restated): "...attestation by policy MUST reject requests lacking the required valid... 403 Forbidden status code.""  [draft-reddy-wimse-workload-attestation-00.txt:460-466, 536-538]  

Draft implies:    Fail-closed on missing (403) or conflicting/both-present (400) attestation evidence, appearing in two independent sections.  

Evidence implies: Confirmed, with a minor citation-precision note: the artifact cites this at ':453'-'466' and ':532'; the actual .txt line numbers for these two passages are 460-466 and 536-538 (roughly 5-7 lines later than cited). Content and normative force are correctly stated; only the line pointer drifts slightly.  

Agreement:    agree  

Edit:         none

### V3

Claim:        "The draft cites [I-D.ietf-wimse-arch], [I-D.ietf-wimse-workload-creds] (WIT), and [I-D.ietf-wimse-wpt] (WPT) by name, extending rather than replacing them."  

Question:     What does the draft's own references/background section say about its relationship to the WG-adopted arch/workload-creds/wpt documents?  

Tool:         grep -n 'I-D.ietf-wimse' corpus/sources/ietf-wimse/draft-reddy-wimse-workload-attestation-00.txt | head  

Observation:  "The three normative references appear as stated, cited as the WIT/WPT mechanism this draft extends without modification."  [draft-reddy-wimse-workload-attestation-00.txt (References section)]  

Draft implies:    Extends, does not replace, WG-adopted WIT/WPT.  

Evidence implies: Confirmed.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-reddy-wimse-workload-attestation-00.txt:17-20] TLS-terminating-proxy problem statement (supports V1)
- [draft-reddy-wimse-workload-attestation-00.txt:460-466, 536-538] fail-closed 403/400 rules (supports V2)

**Could not verify:**
- Current WG adoption status / whether a -01 revision exists — not attempted (out of scope for this pass).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2; fallbacks: none

