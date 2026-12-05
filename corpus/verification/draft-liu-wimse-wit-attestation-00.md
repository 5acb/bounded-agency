---
title: "Verification ledger (round 2, independent) — draft-liu-wimse-wit-attestation-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-liu-wimse-wit-attestation-00"]
---
# Verification ledger (round 2, independent) — draft-liu-wimse-wit-attestation-00

## 1. Summary

Claims checked: 3. Agree: 3. Disagree: 0. Evidence silent: 0. Unverified: 0.
Not P3-relevant (in-token attestation evidence, no log format). Spot-checked the
near-lapse expiry date (a genuinely time-sensitive, easily-stale claim) and the two
explicitly-unfinished TEE measurement formats. All confirmed exactly.

## 2. Verification ledger

### V1

Claim:        "This draft expires 26 September 2026 — 2 days from the 2026-09-24 assessment date."  

Question:     What expiry date does the draft's own header/Status-of-Memo boilerplate state, and how does that compare to today's date (2026-09-24, per system context)?  

Tool:         Read corpus/sources/ietf-wimse/draft-liu-wimse-wit-attestation-00.txt line 8 (header) and Status of This Memo section  

Observation:  ""Expires: 26 September 2026                                 Alibaba Group" (line 8)."  [draft-liu-wimse-wit-attestation-00.txt:8]  

Draft implies:    Draft expires 26 September 2026.  

Evidence implies: Confirmed exactly; today is 2026-09-24 per this session's own system context, so the artifact's '2 days from fetch date' framing is arithmetically correct and appropriately flagged as a staleness risk per the VERIFY brief's instruction to flag claims overtaken by newer revisions.  

Agreement:    agree  

Edit:         none

### V2

Claim:        "AMD SEV-SNP and Intel SGX measurement formats are explicitly marked TBD/future work; only Intel TDX is fully specified."  

Question:     Does the draft's measurement-register-format section (§3.5) actually leave the AMD SEV-SNP and Intel SGX formats undefined, or are all four registered TEE types fully specified?  

Tool:         grep -n 'snp-pcr format\|sgx-mr format' corpus/sources/ietf-wimse/draft-liu-wimse-wit-attestation-00.txt  

Observation:  "Line 328: "...versions of this specification will define the snp-pcr format"; line 344: "...versions of this specification will define the sgx-mr format" — both phrased as future work, not current specification."  [draft-liu-wimse-wit-attestation-00.txt:328, 344]  

Draft implies:    SEV-SNP and SGX formats unfinished (TBD).  

Evidence implies: Confirmed verbatim at both cited lines.  

Agreement:    agree  

Edit:         none

### V3

Claim:        ""this specification does not define how the relying party verifies that the DPoP key was generated within the attested TEE. This verification is delegated to the WIT issuer" — issuer trust is load-bearing and not independently checkable."  

Question:     Does the draft's DPoP-integration section (§4) or threat model (§6.1) state whether a relying party can independently verify the binding between the DPoP key and the TEE attestation, or must it trust the issuer for this?  

Tool:         Read corpus/sources/ietf-wimse/draft-liu-wimse-wit-attestation-00.txt around line 450-460  

Observation:  "Line 454 region: "...this specification does not define how the relying party verifies that the DPoP key was generated within the attested TEE. This verification is delegated to the WIT issuer.""  [draft-liu-wimse-wit-attestation-00.txt:453-456]  

Draft implies:    Relying party cannot independently verify the DPoP-key/TEE binding; must trust the issuer.  

Evidence implies: Confirmed verbatim.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-liu-wimse-wit-attestation-00.txt:8] near-lapse expiry date (supports V1)
- [draft-liu-wimse-wit-attestation-00.txt:328, 344] unfinished SEV-SNP/SGX formats (supports V2)
- [draft-liu-wimse-wit-attestation-00.txt:453-456] issuer-trust gap in DPoP/TEE binding (supports V3)

**Could not verify:**
- Whether a -01 revision exists that completes the unfinished formats or updates the s2s-protocol reference — would require a live datatracker query, not attempted this pass.

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2; fallbacks: none

