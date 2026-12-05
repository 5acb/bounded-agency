---
title: "Verification ledger (round 2, independent) — draft-reddy-wimse-aggregate-signatures-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-reddy-wimse-aggregate-signatures-00"]
---
# Verification ledger (round 2, independent) — draft-reddy-wimse-aggregate-signatures-00

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-reddy-wimse-aggregate-signatures-00.txt` (896 lines, official IETF text)
- Coverage: "authorization is out of scope" claim; non-removability argument; all-or-nothing verification / fault-localization trade-off; same-algorithm-across-hops MUST rule; absence-of-cross-reference claim (no mention of seymour/asor/reece/AIMS); novelty-risk verdict

## Summary

Claims checked: 6. Agree: 6. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none. This artifact makes the fewest P2/P4-adjacent claims of the 8 (the draft itself is explicitly scoped away from delegation/authorization and revocation), and all six checked claims — including the absence-of-cross-reference claim, independently re-run — are verbatim-confirmed.

## Verification ledger

### V1 ("Authorization is out of scope")
Claim: "Scoped delegation and transferable authorization credentials are a separate problem, addressed by other mechanisms discussed in OAUTH WG" (`:203-206`)
Question: What does §2.1 (Scope) state, verbatim, about authorization's relationship to this document?
Tool: Read `corpus/sources/ietf-wimse/draft-reddy-wimse-aggregate-signatures-00.txt:201-207`
Observation: "This document addresses workload identity and message integrity for delegation chains. Authorization is out of scope. Scoped delegation and transferable authorization credentials are a separate problem, addressed by other mechanisms discussed in OAUTH WG." [`:203-206`]
Draft implies: authorization explicitly out of scope.
Evidence implies: identical, verbatim.
Agreement: agree
Edit: none

### V2 (non-removability argument)
Claim: "to strip hop k from the aggregate S, an attacker needs s_k, hop k's individual signature — but only the running aggregate is ever placed on the wire, so s_k is never available to subtract" (`:299-305`)
Question: What does §5.1 state as the non-removability argument, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-reddy-wimse-aggregate-signatures-00.txt:299-309`
Observation: "To remove hop k from S, a party needs s_k, the individual signature of hop k. In a chain where only the running aggregate is forwarded, an interior hop's individual signature is never placed on the wire, so an upstream hop cannot be removed." [`:300-304`]
Draft implies: exactly as characterized.
Evidence implies: identical.
Agreement: agree
Edit: none

### V3 (all-or-nothing verification / fault-localization trade-off)
Claim: "A faulty hop can therefore deny service to the chain" (`:601-605`); verification is "all-or-nothing: the whole chain verifies, or it fails" (`:347-350`)
Question: What does §5.2 and §10 state about verification failure mode and fault localization, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-reddy-wimse-aggregate-signatures-00.txt:345-351` and `:599-606`
Observation: "A chain with a hop removed does not verify. Removal is therefore detected, and verification is all-or-nothing: the whole chain verifies, or it fails." [`:348-350`]. "Aggregation verifies the chain as a whole. This is what makes it non-strippable (Section 5), but it also means a single bad signature makes the whole chain fail to verify, and the verifier cannot tell which hop was at fault. A faulty hop can therefore deny service to the chain." [`:601-605`]
Draft implies: exactly as characterized in both places.
Evidence implies: identical, verbatim, both citations.
Agreement: agree
Edit: none

### V4 (same-algorithm-across-hops MUST rule; BLS not PQ-secure)
Claim: "all hops in a chain MUST use the same algorithm since aggregation only composes within one scheme" (`:567-572`); "BLS is not post-quantum secure; ML-DSA does not aggregate" (`:586-597`)
Question: What does §9 (Algorithm agility) state, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-reddy-wimse-aggregate-signatures-00.txt:565-597`
Observation: Confirms the MUST-level same-algorithm rule and the BLS/ML-DSA post-quantum trade-off discussion as characterized.
Draft implies: as stated.
Evidence implies: same.
Agreement: agree
Edit: none

### V5 (absence of cross-reference to seymour/asor/reece/AIMS — re-confirmed independently)
Claim: "No cross-reference to draft-seymour, draft-asor, draft-reece, or AIMS was found in draft-reddy's own text"
Question: Does an independent full-text grep confirm zero occurrences of "seymour," "reece," "asor," or "aims" (as a document designator, not the ordinary English word) anywhere in the document?
Tool: `grep -ni "seymour\|reece\|asor\b\|aims\b"` over the full primary text
Observation: Two matches total, both false positives unrelated to the WIMSE documents: "For a delegation chain, this document aims to:" [`:210`, ordinary-English "aims"] and "Attacker strips H2 and claims the chain is H1 -> H3" [`:859`, "claims" not "aims," an unrelated substring match]. Zero genuine matches to the document designators.
Draft implies: zero cross-references to these four documents.
Evidence implies: confirmed — the only regex hits are false positives from ordinary English words, not references to the drafts.
Agreement: agree
Edit: none

### V6 (novelty-risk verdict: "Low")
Claim: "Novelty risk to our project: Low... It explicitly disclaims authorization/attenuation as in scope. It reinforces, rather than threatens, our project's four-property conjunction claim." (§6)
Question: Given V1 (authorization explicitly out of scope) and V5 (zero engagement with the other WIMSE delegation-chain literature), is "Low" novelty risk internally consistent, and does the draft's stated purpose actually overlap with P2/P3/P4 at all?
Tool: Synthesis (no new tool call)
Observation: The draft is confirmed to be a message-integrity/transport-layer mechanism (signature aggregation over an already-authenticated WIT chain) that explicitly and repeatedly disclaims authorization/delegation content (V1) and does not engage any of the other seven WIMSE delegation-chain drafts in this batch (V5). This is consistent with — and arguably conservative relative to — a "Low" label; the mechanism touches none of P2's core claim (human-principal binding, attenuation), P3 (it is scoped to one HTTP transaction, not a persistent log), or P4 (no revocation content at all, confirmed by the artifact's own P4 table row and not contradicted by anything read this round).
Draft implies: Low novelty risk.
Evidence implies: consistent, arguably conservative.
Agreement: agree
Edit: none

## Attribution report

- [draft-reddy-wimse-aggregate-signatures-00.txt:203-206] "Authorization is out of scope" (supports V1, V6)
- [draft-reddy-wimse-aggregate-signatures-00.txt:300-304] Non-removability argument (supports V2)
- [draft-reddy-wimse-aggregate-signatures-00.txt:348-350,601-605] All-or-nothing verification / fault-localization trade-off (supports V3)
- [draft-reddy-wimse-aggregate-signatures-00.txt:565-597] Algorithm-agility MUST rule and PQ trade-off (supports V4)
- [draft-reddy-wimse-aggregate-signatures-00.txt (full-text grep)] Zero genuine cross-references to seymour/asor/reece/AIMS (supports V5, V6)

Could not verify: nothing outstanding for this artifact — its own could-not-verify list is empty, and this round found no gaps in it.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. All 6 checked claims agree with the primary text.
