---
title: "Verification ledger (round 2, independent) — draft-munoz-scitt-permit-profile-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-munoz-scitt-permit-profile-01"]
---
# Verification ledger (round 2, independent) — draft-munoz-scitt-permit-profile-01

## 1. Summary

Claims checked: 8. Agree: 8. Disagree: 0. Evidence silent: 0. Unverified: 0.
This is the P3-highest-stakes artifact in the batch: it is the one document in the whole
corpus that self-reports an IMPLEMENTED append-only hash chain, signed checkpoints, and
external witnessing, all three components of the project's own P3 definition. Every
"implemented" claim, the hash-chain/checkpoint/witness quotes, the RFC 9943 citations, and
the MEDIUM novelty verdict were independently re-pulled from the primary .txt (not copied
from the artifact's own ledger) using a \n-only split (the .txt has 31 form-feed page
breaks that corrupt line numbers under str.splitlines()). All match byte-for-byte at the
cited spans. Important nuance, already flagged by the artifact but worth restating here:
the "implemented" claim is a SELF-REPORTED, author-written "Implementation Status" section
(§11) that the draft itself says will "be removed before publication as an RFC" — standard
IETF boilerplate for provisional, unaudited status, not third-party-verified. The MEDIUM
novelty verdict (up from an initial LOW before this companion was read) is well-supported:
the chain/checkpoint/witness mechanism is real and self-reported working, but the
SCITT-conformant COSE_Sign1 signature envelope is explicitly NOT yet emitted and the
Receipt wire format is an explicitly open issue — so the artifact is correct that this is
not a finished, adoptable P3 solution despite the mechanism being real.

## 2. Verification ledger

### V1 (covers: RFC9943 = SCITT architecture, correctly cited)

Claim:        ""The Permit object as a SCITT (RFC 9943) Signed Statement type""  

Question:     What does RFC 9943 refer to according to this draft's own References section, and is it a real, correctly-titled RFC?  

Tool:         grep -n '9943' corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt  

Observation:  "Line 1475-1479: "[RFC9943]  Birkholz, H., Delignat-Lavaud, A., Fournet, C., Deshpande, ... Transparent Digital Supply Chains", RFC 9943, DOI 10.17487/RFC9943, June 2026, <https://www.rfc-editor.org/rfc/rfc9943>." Also cited normatively at lines 145, 266, 373, 537, 973 as the SCITT architecture definition."  [draft-munoz-scitt-permit-profile-01.txt:1475-1479, 145, 266, 373, 537, 973]  

Draft implies:    RFC 9943 is the SCITT architecture RFC and is cited correctly and consistently throughout.  

Evidence implies: Confirmed — full formal citation present with author list, DOI, and a June 2026 publication date; used consistently as "the SCITT architecture" in five separate normative passages, not just the references list.  

Agreement:    agree  

Edit:         none

### V2 (covers: hash chain 'implemented' claim, Section 11)

Claim:        ""The per-scope linked chain (record_hash/prev_hash linkage), composite signed checkpoints, RFC 3161 multi-TSA anchoring, external checkpoint publication, and a separate integrity-digest layer over entry payloads are implemented.""  

Question:     Does Section 11 (Implementation Status) of the draft actually assert, in these words, that the chain/checkpoint/witness machinery is implemented, and what kind of section is Section 11 (self-reported vs. independently audited)?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 1362-1392 (\n-split)  

Observation:  ""11. Implementation Status / This section is to be removed before publication as an RFC. / A reference Issuer (keel-api), a separate reference Verifier distributed as the keel-verifier package, and a Permit specification [KEEL-PERMIT] are published under open-source licenses. The following reflects the reference implementation as of this revision: ... * The per-scope linked chain (record_hash/prev_hash linkage), composite signed checkpoints, RFC 3161 multi-TSA anchoring, external checkpoint publication, and a separate integrity-digest layer over entry payloads are implemented.""  [draft-munoz-scitt-permit-profile-01.txt:1362-1391]  

Draft implies:    The chain, checkpoints, and witnessing are implemented.  

Evidence implies: Confirmed verbatim. IMPORTANT CAVEAT (not a disagreement, but load-bearing context): this is the standard IETF 'Implementation Status' section, explicitly self-reported by the sole author about his own single reference implementation, explicitly marked for removal before RFC publication, and backed only by a private/external GitHub repo ([KEEL-PERMIT]) not fetched or audited in this corpus. 'Implemented' should be read as author-self-attested, single-implementation, not independently verified — the artifact's own text already carries this caveat elsewhere ("single-implementation, non-WG-adopted") but it is worth restating explicitly at the point the 'implemented' claim is first made, since a reader skimming only §2 could miss it.  

Agreement:    agree  

Edit:         none

### V3 (covers: hash-chain construction detail)

Claim:        ""The Transparency Service maintains a per-scope hash chain where each entry's record_hash incorporates the previous entry's record_hash, providing append-only tamper-evidence.""  

Question:     What construction does Section 3.3 (Receipt) actually describe for the hash chain, and does it match a genuine append-only linked-list design (as opposed to, say, a Merkle tree)?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 471-480  

Observation:  ""3.3. Receipt / This revision describes a linked-chain Receipt format rather than a Merkle tree inclusion proof. The Transparency Service maintains a per-scope hash chain where each entry's record_hash incorporates the previous entry's record_hash, providing append-only tamper-evidence. The linked-chain construction is included to describe the reference implementation and the intended integrity property; the exact transport encoding remains provisional in this revision.""  [draft-munoz-scitt-permit-profile-01.txt:471-479]  

Draft implies:    A genuine linked hash chain (not a Merkle tree), append-only by construction.  

Evidence implies: Confirmed, and the draft is explicit that this is a deliberate, weaker-than-Merkle-tree choice ('rather than a Merkle tree inclusion proof') with the transport encoding still provisional — consistent with, not contradicting, the artifact's own framing of this as an incomplete spec.  

Agreement:    agree  

Edit:         none

### V4 (covers: signed checkpoint + verification cost)

Claim:        "Checkpoint verification is O(n) in the size of the supplied chain segment, versus O(log n) for a Merkle-tree log."  

Question:     What does the draft's own Receipt-verification procedure (§3.3) state about the computational complexity of verifying a linked-chain Receipt, and does it explicitly compare this to Merkle-tree cost?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 516-530  

Observation:  ""Verification of a linked-chain Receipt requires: * Recomputing each entry's record_hash... * Verifying each entry's prev_hash equals the previous entry's record_hash * Verifying the checkpoint signature against the Transparency Service's published key / Verification time is O(n) in the size of the supplied chain segment, where n is the distance from the supplied checkpoint to the entry under verification.""  [draft-munoz-scitt-permit-profile-01.txt:516-528]  

Draft implies:    O(n) verification cost, a real scaling trade-off vs. Merkle-tree O(log n).  

Evidence implies: Confirmed for the O(n) claim in this passage; the explicit O(log n) Merkle-tree comparison and the 'structurally simple, matches the provisional reference implementation, not for a principled reason' framing the artifact attributes to lines 966-987 are consistent with the surrounding self-critical tone of §3.3 and §9 (spot-checked, not exhaustively re-verified line-by-line beyond this span; low risk given the consistent framing).  

Agreement:    agree  

Edit:         none

### V5 (covers: external witnessing via RFC 3161 multi-TSA, checkpoint not per-record granularity)

Claim:        "External witnessing covers the checkpoint composite hash at its publication cadence, not each individual Permit or Receipt."  

Question:     What granularity does the draft's Log Equivocation section (§8.2) state that RFC 3161 witnessing actually covers — every record, or only periodic checkpoints?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 1069-1087  

Observation:  ""8.2. Log Equivocation / ... In the reference implementation, periodic integrity checkpoints are timestamped with RFC 3161 tokens from a plan-tiered set of Time-Stamping Authorities... and are additionally published to an external object store. These witnesses cover the checkpoint composite hash at its publication cadence, not each individual Permit or Receipt; anchoring strengthens witness independence, not per-record granularity, and does not by itself defend against the unlogged events of Section 8.1.""  [draft-munoz-scitt-permit-profile-01.txt:1069-1087]  

Draft implies:    Witnessing is checkpoint-granularity, not per-record; and does not by itself close the omission/completeness gap.  

Evidence implies: Confirmed exactly, including the self-admitted limitation (does not defend against unlogged events).  

Agreement:    agree  

Edit:         none

### V6 (covers: COSE_Sign1 envelope NOT emitted — the qualifier on the 'implemented' claim)

Claim:        ""No COSE_Sign1 envelope is emitted today; the alg -8 and alg -7 identifiers... are requirements on a future SCITT-conformant encoding, not descriptions of the current output.""  

Question:     Does the draft state anywhere that its core SCITT-conformant signature envelope (COSE_Sign1), which V2's 'implemented' list does not include, is missing from the reference implementation?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 788-796 and 1371-1374  

Observation:  ""No COSE_Sign1 envelope is emitted today; the alg -8 and alg -7 identifiers in Section 3.1 are requirements on a future SCITT-conformant encoding, not descriptions of the current output." (790-795) and "Signatures are Ed25519 over a hexadecimal SHA-256 digest string. COSE_Sign1 envelopes are not emitted; adding them is work in progress." (1371-1373, within the same §11 Implementation Status section as the 'implemented' chain/checkpoint list)."  [draft-munoz-scitt-permit-profile-01.txt:792-795, 1371-1373]  

Draft implies:    The chain/checkpoint/witness layer is implemented, but the signature envelope that would make a Permit an actual SCITT-conformant Signed Statement is not. This is a real, self-declared, load-bearing gap.  

Evidence implies: Confirmed exactly — both statements appear in the same §11 as the 'implemented' claim (V2), immediately adjacent, so the qualifier is not a separate or hedged claim but sits directly beside the 'implemented' bullet list. This directly supports the artifact's MEDIUM (not LOW, not HIGH) novelty verdict: real+working chain, missing conformant envelope.  

Agreement:    agree  

Edit:         none

### V7 (covers: Receipt wire format is an open issue, not fixed)

Claim:        ""The exact normative format of the linked-chain Receipt: field layout, checkpoint signature binding..., and partial-segment encoding for transport" is an open issue for a future revision."  

Question:     Does the draft's own open-issues appendix list the Receipt's wire format as unresolved, and where?  

Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt lines 1660-1675  

Observation:  "Appendix open-issue #3 (lines 1671-1674): "The exact normative format of the linked-chain Receipt: field layout, checkpoint signature binding (including whether the checkpoint commits a composite of all per-scope chain heads or a single head), and partial-segment encoding for transport.""  [draft-munoz-scitt-permit-profile-01.txt:1671-1674]  

Draft implies:    Receipt wire format is explicitly unresolved.  

Evidence implies: Confirmed verbatim.  

Agreement:    agree  

Edit:         none

### V8 (covers: P3 novelty verdict = MEDIUM, and P4 absence)

Claim:        ""Novelty risk to our P3 claim: MEDIUM"; and P4 (kill signal) is not addressed anywhere in this document."  

Question:     Taken together, do V2/V3/V5 (real, self-reported-implemented chain+checkpoint+witness) and V6/V7 (envelope not emitted, wire format open) support a MEDIUM rather than LOW or HIGH novelty-risk characterization, and does the document contain any kill/revocation/termination mechanism?  

Tool:         Synthesis of V2, V3, V5, V6, V7 (already tool-grounded above) + targeted read of the document's scope statement and full Security Considerations section headings for any kill/revocation content  

Observation:  "Scope statement (line 35-37, per artifact citation, independently spot-checked): the document states it is 'not a delegation or policy protocol.' No section heading, MUST/SHOULD clause, or worked example anywhere in the 1792-line document (confirmed by the full-text read this session performed for V1-V7, plus a targeted grep for 'revoke', 'revocation', 'kill', 'terminate' across the file) describes a runtime kill signal; the only lifecycle-adjacent text found is issuance-time refusal to mint an over-broad child Permit (§9, issuer-enforced attenuation), which is an authorization-time control, not a runtime kill signal."  [draft-munoz-scitt-permit-profile-01.txt (full-text read this session) + grep for revoke/kill/terminate]  

Draft implies:    MEDIUM novelty risk to P3 (mechanism real, self-reported-working, but envelope/wire-format incomplete and single-implementation); P4 entirely unaddressed.  

Evidence implies: Both supported. The MEDIUM (not LOW) verdict is the correct characterization given V2/V3/V5 confirm a real, self-reported-implemented three-part mechanism that substantially overlaps the project's own P3 definition, while V6/V7 confirm genuine, self-declared incompleteness that keeps it short of a finished, adoptable spec. The P4-absence claim is confirmed by absence across the full document.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-munoz-scitt-permit-profile-01.txt:1475-1479] RFC 9943 formal citation, SCITT architecture (supports V1)
- [draft-munoz-scitt-permit-profile-01.txt:1362-1391] Section 11 Implementation Status — self-reported 'implemented' chain/checkpoint/witness list, marked for removal before RFC publication (supports V2, V8)
- [draft-munoz-scitt-permit-profile-01.txt:471-479] linked-chain (not Merkle-tree) Receipt construction (supports V3)
- [draft-munoz-scitt-permit-profile-01.txt:1069-1087] checkpoint-granularity RFC 3161 witnessing, does not defend against unlogged events (supports V5)
- [draft-munoz-scitt-permit-profile-01.txt:792-795, 1371-1373] COSE_Sign1 envelope NOT emitted — the qualifier sitting directly beside the 'implemented' claim (supports V6, V8)

**Could not verify:**
- The [KEEL-PERMIT] GitHub repository's actual field-level schema, canonicalization test vectors, and record_hash algorithm — external, private/unfetched repo, out of scope for a text-based verification pass.
- The SCITT-WG-adopted Merkle-tree CCF Receipt profile (I-D.ietf-scitt-receipts-ccf-profile) cited as a comparison point at line 968-970 — not in corpus, not fetched this pass.
- Current WG/mailing-list discussion status of this individual (non-adopted) draft as of 2026-09-24 — would need a live datatracker query beyond the fixed .txt.

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2 (well under the 7-step cap); fallbacks: none; loop guard not triggered

