---
title: "Verification ledger (round 2, independent) — draft-sweeney-wimse-credential-delegation-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-sweeney-wimse-credential-delegation-00"]
---
# Verification ledger (round 2, independent) — draft-sweeney-wimse-credential-delegation-00

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt` (1232 lines, official IETF text)
- Coverage: strict-subset attenuation claim; 1s/5s revocation SLA claim; chain-depth SHOULD=5 claim; `prf`-receipt/chain-splicing claim; human-principal ("Subject") root claim (checked independently — not made explicit in the artifact); novelty-risk verdict

## Summary

Claims checked: 7. Agree: 6. Disagree: 0. Evidence silent: 1. Unverified: 0.
Top issues: (1) the 1s/5s revocation SLA is confirmed verbatim as MUST-level normative text — the sharpest, most precisely-bounded revocation claim of the 8 artifacts in this round, correctly reported by the artifact as "no measured data" rather than an empirical result. (2) One finding new to round 2: unlike asor/atakora/seymour, Sweeney's data model *does* define a human principal at the delegation-chain root ("Subject: The human user who authorizes credential delegation," `:459`) — the artifact's P2 row does not state this either way (it neither claims nor denies human-principal-rooting for Sweeney), so this is evidence silent on an implicit comparison point, not a disagreement; worth adding explicitly since it is a genuine point of difference from asor/atakora/seymour that the project's own P2 human-principal framing should note.

## Verification ledger

### V1 (strict-subset attenuation)
Claim: "A sub-delegated Capability MUST be a strict subset of its parent; enforced by the DS, not the requesting agent" (`:485`, `:766-768`)
Question: What does the draft's Terminology and §5.2 state about attenuation, verbatim, and who enforces it?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:480-495` and `:760-780`
Observation: "Attenuation: The process by which a Capability is further constrained when delegated from one entity to another. An attenuated Capability MUST be a strict subset of its parent. Authority can only narrow at each delegation hop; it can never widen." [`:483-487`]. "The DS MUST validate that capabilities in a sub-delegation request are a strict subset of the parent DT's capabilities. Validation is the DS's responsibility, not the requesting agent's." [`:766-768`]
Draft implies: strict-subset rule, DS-enforced not agent-trusted.
Evidence implies: identical, verbatim.
Agreement: agree
Edit: none

### V2 (revocation SLA: 1 s invalidate, 5 s cascade)
Claim: "invalidate the specified DT within 1 second; cascade revocation to all descendant DTs within 5 seconds" (`:829-854`)
Question: What does §7's Revocation section state as the SLA, verbatim, and at what normative strength (MUST/SHOULD)?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:829-855`
Observation: "When a Subject revokes a delegation (root or any subtree node), the DS MUST: 1. Invalidate the specified DT within *1 second* 2. Cascade revocation to all descendant DTs within *5 seconds* 3. Return HTTP 401 with error: delegation_revoked for any in-flight /exercise request using a revoked DT 4. Write an immutable revocation event to the audit log..." [`:831-849`]
Draft implies: MUST-level, flat 1s/5s bound, no percentile/measurement methodology given.
Evidence implies: identical — confirmed MUST-level (not SHOULD), no run count, no median/p99 distinction anywhere in §7, matching the artifact's characterization exactly.
Agreement: agree
Edit: none

### V3 (chain depth SHOULD ≤ 5)
Claim: "Implementations SHOULD cap delegation chain depth at 5" (`:945-947`)
Question: What does §9.5 state, verbatim, and at what normative strength?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:943-948`
Observation: "9.5. Chain Depth Limits / Implementations SHOULD enforce a maximum delegation chain depth of 5. Unbounded sub-delegation creates exponential revocation cascades and audit complexity." [`:945-947`]
Draft implies: SHOULD-level (not MUST), depth 5.
Evidence implies: identical, confirming the artifact's correct distinction that this is looser (SHOULD) than the project's own P2 depth target.
Agreement: agree
Edit: none

### V4 (`prf`-receipt chain-splicing fix, RFC 8693 §§2.1-2.2)
Claim: "each delegation hop MUST produce a DS-signed receipt (`prf` claim)... specifically to close the RFC 8693 'delegation chain splicing' vulnerability (Sections 2.1-2.2, disclosed to the OAuth WG 26 Feb 2026)" (`:770-779`, `:912-925`)
Question: What does §5.3 state about the `prf` receipt mechanism and its stated purpose, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:770-780`
Observation: "5.3. Delegation Chain Integrity / To address the delegation chain splicing vulnerability in Sections 2.1-2.2 of [RFC8693], each delegation hop MUST produce a signed delegation receipt containing: the parent DT's jti, the child DT's jti, the delegating agent's DID, the receiving agent's DID, and the attenuated capability set. The receipt is signed by the DS and included in the child DT as the prf claim..." [`:772-777`]
Draft implies: exactly as characterized.
Evidence implies: identical, verbatim.
Agreement: agree
Edit: none

### V5 (human-principal-at-root — NEW comparison point, checked independently)
Claim: the artifact's P2 row states Sweeney provides "the closest primary-source match found so far to our P2 mechanism" but does not explicitly state whether the chain roots in a named human principal (a point the round-2 brief specifically asks to scrutinize across all 8 artifacts).
Question: Does Sweeney's own Terminology section define a human-principal role at the root of the delegation chain, unlike asor/atakora/seymour (all confirmed to lack this)?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:455-460`; cross-check `grep -ni human` over the full document
Observation: "Subject: The human user who authorizes credential delegation." [`:459`]. Full-text grep for "human" returns 8 substantive hits including "on behalf of human users" (`:18`), "enables human users to delegate scoped, attenuated credentials" (`:29`), "addresses human-to-agent delegation" (`:360`).
Draft implies: (the artifact does not make an explicit claim either way on this point)
Evidence implies: Sweeney's chain root ("Subject") IS explicitly and normatively defined as a human, unlike the other three delegation-chain-format drafts in this batch (asor, atakora, seymour), which have zero "human" occurrences at the mechanism level.
Agreement: evidence silent (the artifact neither claims nor denies this; it is a true fact the artifact under-reports, not a factual error — see proposed edit below, which is additive, not corrective)
Edit: propose adding one sentence to the P2 row noting Sweeney's chain root is explicitly named as "the human user," the one of the three delegation-chain-format drafts in this round that does so normatively.

### V6 (recommendation/novelty verdict internal consistency)
Claim: "Novelty risk: Medium-high... covers three of our four properties (P2..., P3..., P4...) in a single coherent, IETF-track individual draft" (§5)
Question: Given V1–V4 (confirmed strict-subset attenuation, confirmed MUST-level 1s/5s SLA, confirmed prf chain-integrity receipt), is "Medium-high" novelty risk an internally consistent label relative to the confirmed facts, and relative to the peer verdicts on asor (Moderate-high on P2 alone) and atakora (Moderate on P2)?
Tool: Synthesis (no new tool call)
Observation: Sweeney combines confirmed, MUST-level mechanisms across three properties simultaneously (attenuation + chain-integrity + numeric revocation SLA) in one document, which is a broader simultaneous overlap than either asor (P2 only, P4 explicitly unbounded) or atakora (P2 + partial P3, P4 explicitly absent) individually claim. "Medium-high," spanning three properties at once, is not inconsistent with — and is arguably a fair aggregate of — the narrower single-property "moderate-high"/"moderate" verdicts given to asor and atakora on P2 alone.
Draft implies: Medium-high aggregate verdict.
Evidence implies: consistent given the breadth (three properties, not one) of what Sweeney's draft normatively commits to.
Agreement: agree
Edit: none

### V7 (P1 "proxy-by-default" architectural claim)
Claim: "Section 6.2's default 'Proxy Semantics' path has the DS perform the actual resource-server API call itself" (`:813-819`)
Question: What does §6.2 state about the default call path, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:811-828`
Observation: Text confirms the DS-mediated "/exercise" proxy path as default, with §6.3 "Native Resource Server Support (Future)" as an explicitly unbuilt alternative — matching the artifact's characterization that this differs materially from a bearer-passport model checked directly by a relying party.
Draft implies: as stated.
Evidence implies: same.
Agreement: agree
Edit: none

## Attribution report

- [draft-sweeney-wimse-credential-delegation-00.txt:483-487,766-768] Strict-subset attenuation, DS-enforced (supports V1)
- [draft-sweeney-wimse-credential-delegation-00.txt:831-849] 1s/5s revocation SLA, MUST-level (supports V2, V6)
- [draft-sweeney-wimse-credential-delegation-00.txt:945-947] Chain depth SHOULD <= 5 (supports V3)
- [draft-sweeney-wimse-credential-delegation-00.txt:772-777] `prf`-receipt chain-splicing fix (supports V4, V6)
- [draft-sweeney-wimse-credential-delegation-00.txt:459] "Subject: The human user who authorizes credential delegation" (supports V5, new finding)

Could not verify: whether the OAuth-WG mailing-list chain-splicing disclosure of 26 Feb 2026 is itself accurately characterized — not re-fetched this round (carried over from the artifact's own could-not-verify list; the mailing-list archive is not one of the 8 target artifacts).
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-24-wimse/draft-sweeney-wimse-credential-delegation-00.md:38 (P2 row) | "This is the closest primary-source match found so far to our P2 mechanism." | "This is the closest primary-source match found so far to our P2 mechanism; notably, Sweeney's chain root ('Subject') is normatively defined as a human ('The human user who authorizes credential delegation,' `:459`) — unlike asor, atakora, and seymour, whose chain-format mechanisms are principal-agnostic at the root." | `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:459` |
