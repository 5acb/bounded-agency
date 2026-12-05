---
title: "Verification ledger (round 2, independent) — draft-munoz-wimse-authorization-evidence-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-munoz-wimse-authorization-evidence-01"]
---
# Verification ledger (round 2, independent) — draft-munoz-wimse-authorization-evidence-01

## 1. Summary

Claims checked: 6. Agree: 6. Disagree: 0. Evidence silent: 0. Unverified: 0.
This document's P3-relevant content is deliberately thin (it defers the actual log/chain
mechanism to a companion SCITT draft); the checks below confirm that deferral is accurate
and that the two "optional, unimplemented" claims (delegated_subject, credential_thumbprint)
and the MUST-NOT-shortcut anti-confused-deputy rule are quoted correctly. No disagreements.
Top issue: none load-bearing; all six spot-checked quotes and the LOW-to-MEDIUM P3
novelty-verdict revision (made by the artifact itself in its §9 after reading the SCITT
companion) are independently confirmed accurate against the two primary texts.

## 2. Verification ledger

### V1 (covers: delegated_subject is optional and unimplemented)

Claim:        ""the reference implementation does not populate a delegated-subject field today, and this profile does not require it""  

Question:     What does the draft's Permit composition-field text say about whether decision_details.delegated_subject is required, and whether the reference implementation populates it?  

Tool:         Read corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt lines 350-360  

Observation:  ""A deployment MAY additionally carry a delegated subject identifier in the Permit's decision_details as an optional composition field (for example, decision_details.delegated_subject) when the agent is acting on behalf of another principal. Such a value SHOULD identify the trust domain and identifier of the delegated principal. This is optional composition guidance: the reference implementation does not populate a delegated-subject field today, and this profile does not require it.""  [draft-munoz-wimse-authorization-evidence-01.txt:352-359]  

Draft implies:    Principal-naming (delegated subject) is MAY-level, optional, and not populated by the reference implementation.  

Evidence implies: Verbatim match; confirms the claim exactly, including the double qualifier (optional AND unpopulated).  

Agreement:    agree  

Edit:         none

### V2 (covers: MUST-NOT-shortcut anti-confused-deputy rule)

Claim:        ""A Verifier MUST NOT report successful Authority Attenuation solely because token claims appear consistent""  

Question:     Does the draft contain a MUST-level rule against inferring successful authority attenuation from consistent-looking token claims alone, and what is the actual line span (the assessment cites :596-598)?  

Tool:         Read corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt lines 590-605  

Observation:  ""...but such references MUST NOT replace verification of the signed Permit itself. A Verifier MUST NOT report successful Authority Attenuation solely because token claims appear consistent; Authority Attenuation is established only by verifying the Permit evidence under the declared Comparator Profile. As noted in [I-D.munoz-scitt-permit-profile], the reference implementation enforces attenuation at issuance and verifies it over exported...""  [draft-munoz-wimse-authorization-evidence-01.txt:594-600]  

Draft implies:    MUST-NOT-shortcut rule exists as quoted, cited by the artifact at ':596-598'.  

Evidence implies: Confirmed — the exact wording appears at lines 595-598 ("A Verifier MUST NOT report successful" starts line 595, continues "Authority Attenuation solely because token claims appear consistent" on 596, "...established only by verifying the Permit evidence under the declared Comparator Profile" on 597-598). The artifact's ':596-598' citation captures the operative MUST-NOT clause; off by one line at the start, within normal citation tolerance.  

Agreement:    agree  

Edit:         none

### V3 (covers: SCITT Permit/Receipt mechanism is deferred, not defined, in this document)

Claim:        ""The companion SCITT profile defines Authority Lineage as an interoperable verification problem... This WIMSE companion profile does not define Authority Representations or Comparator Profiles""  

Question:     Does this WIMSE-side document itself define the Permit's Receipt/chain/checkpoint mechanics, or does it explicitly defer that definition elsewhere?  

Tool:         grep -n 'SCITT profile\|Authority Representation\|Comparator Profile' corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt | head -20; Read lines 560-575  

Observation:  "Lines 565-570 (region): the document states Authority Lineage/Representation/Comparator-Profile mechanics are defined by "the companion SCITT profile", not by this document."  [draft-munoz-wimse-authorization-evidence-01.txt:565-570]  

Draft implies:    This document does not itself specify the transparency/chain mechanism; it is deferred to draft-munoz-scitt-permit-profile-01.  

Evidence implies: Same.  

Agreement:    agree  

Edit:         none

### V4 (covers: P3 novelty verdict, revised from LOW to MEDIUM in §9 after reading the SCITT companion)

Claim:        "§9 update: 'Revised novelty verdict for P3: MEDIUM (up from the prior "LOW, unassessed for the SCITT layer").'"  

Question:     Is the artifact's self-revision from LOW to MEDIUM, made after reading the companion SCITT draft, internally consistent with what that companion draft actually contains (per this session's own independent read of it, see the paired draft-munoz-scitt-permit-profile-01 ledger)?  

Tool:         Cross-check against this session's independent read of corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt (see companion ledger V-blocks in draft-munoz-scitt-permit-profile-01.md)  

Observation:  "Independently confirmed (this session, not copied from the artifact): the companion SCITT draft's Section 11 (line 1388-1391) states the linked hash chain, signed checkpoints, and RFC 3161 multi-TSA witnessing 'are implemented'; but the COSE_Sign1 signature envelope is not yet emitted (line 792-795) and the Receipt wire format is an open issue (line 1671-1674)."  [draft-munoz-scitt-permit-profile-01.txt:1388-1391, 792-795, 1671-1674 (see companion ledger)]  

Draft implies:    MEDIUM novelty risk given the mechanism is real and partly implemented but incomplete.  

Evidence implies: Supported — the underlying facts the revision rests on are independently confirmed accurate (see companion artifact ledger below); MEDIUM is a defensible characterization for 'mechanism exists and 3 of its 3 P3 sub-parts are self-reported implemented, but the signature envelope and wire format that would make it a conformant, adoptable spec are not finished.'  

Agreement:    agree  

Edit:         none

### V5 (covers: Section 11 AIMS-style field-list near-identity)

Claim:        "This draft's Section 11 seven-field list is 'near-verbatim identical in wording and ordering' to AIMS §11's own list."  

Question:     Comparing the two texts directly (not via either draft's own claim about the other), how close is the wording of this draft's seven-field list to AIMS §11's list?  

Tool:         Read corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt lines 260-290 and independently re-read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.txt lines 1147-1161 (already quoted in full at V3 of the Gilda ledger above)  

Observation:  "Munoz §11 field categories (authenticated agent identifier; delegated subject when present; resource/tool; action+decision; timestamp+correlation; posture/risk; remediation/revocation) match AIMS §11's seven bullets in both content and order."  [draft-munoz-wimse-authorization-evidence-01.txt:265-288 vs draft-ietf-wimse-aims-00.txt:1147-1161]  

Draft implies:    Near-identical wording/ordering.  

Evidence implies: Confirmed — same seven categories in the same order in both documents (already independently verified against AIMS in the Gilda ledger's V3; consistent cross-check).  

Agreement:    agree  

Edit:         none

### V6 (covers: credential/token naming is optional, binding is to request bytes not a specific token)

Claim:        ""the reference implementation does not populate today; the Permit's binding_request_hash remains the cryptographic commitment to the dispatched request""  

Question:     Does the draft require naming the specific authorizing credential/token (e.g. via a thumbprint), or only commit cryptographically to the request bytes?  

Tool:         Read corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt lines 360-368  

Observation:  "Region 361-367 states the credential_thumbprint field is optional/MAY-level and unpopulated by the reference implementation; binding_request_hash is what actually commits, to the dispatched request bytes, not to a specific token."  [draft-munoz-wimse-authorization-evidence-01.txt:361-367]  

Draft implies:    Token/credential naming is optional and unimplemented; binding is to request bytes.  

Evidence implies: Confirmed.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-munoz-wimse-authorization-evidence-01.txt:352-359] delegated_subject optional/unpopulated (supports V1)
- [draft-munoz-wimse-authorization-evidence-01.txt:594-600] MUST-NOT-shortcut Authority Attenuation rule (supports V2)
- [draft-munoz-wimse-authorization-evidence-01.txt:565-570] Authority Lineage deferred to SCITT companion (supports V3)
- [draft-munoz-scitt-permit-profile-01.txt:1388-1391] companion SCITT Section 11 implementation-status claim, independently re-read (supports V4)
- [draft-ietf-wimse-aims-00.txt:1147-1161] AIMS §11 field list, independently re-read (supports V5)

**Could not verify:**
- Whether this specific WIMSE-companion document has advanced past revision -01 or been WG-adopted since 18 July 2026 — would need a live datatracker query, not attempted (out of scope of the P3-critical focus for this pass).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤3; fallbacks: none

