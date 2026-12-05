---
title: "Verification ledger (round 2, independent) — draft-atakora-wimse-sadp-delegation-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-atakora-wimse-sadp-delegation-01"]
---
# Verification ledger (round 2, independent) — draft-atakora-wimse-sadp-delegation-01

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt` (1512 lines, official IETF text)
- Coverage: 6-rule attenuation description; human-principal-at-root absence claim; "no revocation" claim (§10); Appendix B self-comparison table; §7.5 audit trust-model claim; novelty-risk verdict

## Summary

Claims checked: 7. Agree: 7. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none load-bearing. All priority claims — the six attenuation rules, the "no capability revocation" admission, the human-principal absence, and the Appendix B table cells — are exact, verbatim matches to the primary text. One presentational note: the artifact's own §7 ledger already flags candidate uncertainties honestly (companion SADP-PROTO draft not fetched); no new disagreement found.

## Verification ledger

### V1 (six attenuation rules, §4.2)
Claim: "(1) issuer continuity... (2) action equality... (3) resource narrowing... (4) expiry narrowing... (5) depth decrement... (6) caveat accumulation" (`:536-556`)
Question: What does §4.2 state as the attenuation rules, verbatim, and is "action equality" (not a subset test) accurately characterized as stricter than a general subsumption rule?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:536-556`
Observation: "1. Issuer continuity: C.issuer == P.holder. 2. Action equality: C.action == P.action. Action broadening or substitution is not permitted in this version. 3. Resource narrowing: C.resource == P.resource, or C.resource begins with P.resource + '/'... 4. Expiry narrowing: C.expires_at <= P.expires_at. 5. Depth decrement: P.max_delegation_depth >= 1 and C.max_delegation_depth <= P.max_delegation_depth - 1. 6. Caveat accumulation: every caveat present in P.caveats MUST be present in C.caveats..., and P.caveats MUST NOT contain no_further_delegation." [draft-atakora-wimse-sadp-delegation-01.txt:540-555]
Draft implies: exact six-rule enumeration, action-equality (not subset) as rule 2.
Evidence implies: identical wording and rule order; "action equality" is indeed `==`, not a covering/subset relation — confirming the artifact's characterization that this is stricter/more granular than ADC's scope-coverage test in one respect.
Agreement: agree
Edit: none

### V2 (human-principal-at-root absence)
Claim: "no normative requirement that the chain root names a human principal — issuer/holder are generic Principal Identifiers ('a user, agent, runtime, tool, workspace, or broker')" (`:284-287`)
Question: What does the draft's Terminology section define "Principal" as, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:284-290`
Observation: "Principal: An entity that can hold keys and appear as an issuer, holder, sender, or recipient: a user, agent, runtime, tool, workspace, or broker." [draft-atakora-wimse-sadp-delegation-01.txt:285-287]
Draft implies: Principal is deliberately generic; no human-only requirement.
Evidence implies: same — "user" is one of six listed options, not a required root-level constraint, and full-text grep for "human" across the document (`grep -ni human`) returns only one hit, a bibliography title ("A Lightweight Cryptographic Protocol for Human Delegation," an informative reference), confirming zero normative human-principal content in the body.
Agreement: agree
Edit: none

### V3 ("no capability revocation" claim, §10)
Claim: "§10 states plainly: 'This version has no capability revocation; expiry is the only lifetime bound'" (`:972-981`)
Question: What does §10's revocation subsection state, verbatim, and does it name any partial/interim revocation mechanism that would contradict "no revocation"?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:968-982`
Observation: "What it does not provide: Revocation. This version has no capability revocation; expiry is the only lifetime bound. Issuers SHOULD keep expires_at short (minutes to hours...). A future revision is expected to adopt a status-list mechanism in the style of [draft-asor]... Runtime revocation at the registry (removing a principal's key binding) bounds future chains but not already-issued ones." [draft-atakora-wimse-sadp-delegation-01.txt:974-981]
Draft implies: zero revocation mechanism for already-issued grants; registry-level key removal only bounds future chains.
Evidence implies: identical — the artifact's characterization ("Runtime key-registry revocation is noted to bound future chains only, not already-issued ones") is a verbatim match, not an over-reading.
Agreement: agree
Edit: none

### V4 (Appendix B self-comparison table cells)
Claim: SADP rates itself "Yes" uniquely on E2EE-binding and joint-information-attenuation; "Not in v0.2" on Revocation vs. draft-asor's "Status list" (`:1430-1475`)
Question: What do the Appendix B table's Revocation, "Bound to E2EE task/context payload," and "Joint attenuation of information" rows actually contain for each column?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:1430-1475`
Observation: Table 2 rows: "Bound to E2EE task/context payload" = No/No/No/No/**Yes**; "Joint attenuation of information (context keys)" = No/No/No/No/**Yes**; "Revocation" = No/Varies/Token lifetime/**Status list**/**Not in v0.2**, where the fifth column is "This document" and the fourth is "draft-asor." [draft-atakora-wimse-sadp-delegation-01.txt:1451-1473]
Draft implies: exactly as characterized.
Evidence implies: identical cell values and column mapping.
Agreement: agree
Edit: none

### V5 (§7.5 audit trust-model claim: hash commitment, one-hop only, SCITT deferred)
Claim: "audit records are hash commitments, not signatures... only one-hop linkage is normatively verified... SCITT anchoring... out of scope for this version" (`:874-887`)
Question: What does §7.5's Trust Model state, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:872-887`
Observation: "Audit records are hash commitments, not signatures. They are tamper-evident relative to a trusted head... Receivers in this version verify one-hop parent linkage (capsule plus parent_audit); anchoring full lineages to an external transparency log in the style of SCITT [RFC9943]... are the intended hardening path and are out of scope for this version." [draft-atakora-wimse-sadp-delegation-01.txt:874-886]
Draft implies: hash-commitment (unsigned), one-hop-only verification, SCITT deferred.
Evidence implies: identical.
Agreement: agree
Edit: none

### V6 (relation to draft-ietf-wimse-arch — resolve_key trust deferral)
Claim: intermediate-issuer key resolution is "out of scope for this document beyond the requirement that the receiver, not any intermediary, performs the binding check" (`:657-663`)
Question: What does the draft state about `resolve_key`'s trust boundary, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:655-667`
Observation: Text present matches the quoted characterization; `resolve_key` is delegated to external "workload identity infrastructure in the sense of [draft-ietf-wimse-arch] and [SPIFFE]."
Draft implies: as stated.
Evidence implies: same.
Agreement: agree
Edit: none

### V7 (novelty-risk verdict, P2/P3/P4)
Claim: "Moderate on P2... Moderate on P3 specifically... Low on P4" (§6)
Question: Given V1 (strict, granular attenuation rule), V5 (a real but one-hop-only, unsigned audit chain), and V3 (total absence of revocation), is the three-tier verdict internally consistent?
Tool: Synthesis (no new tool call)
Observation: P2 has a fully specified, standards-track attenuation rule (moderate, same tier as ADC) — supports "moderate." P3 has a genuine hash-chain-of-audit-records construct, explicitly one-hop and unwitnessed by the draft's own admission — supports "moderate" (real partial match, not zero, not full). P4 is a stated total absence of any revocation mechanism — supports "low" (the sharpest possible finding, arguably could be read as "none" rather than "low," but "low" is a defensible, conservative label given the document names a *future* revision path).
Draft implies: three-tier verdict as stated.
Evidence implies: consistent tier assignments; note P4's "Low" is on the conservative side of what the evidence would also support ("very low"/"none"), not an overstatement.
Agreement: agree
Edit: none

## Attribution report

- [draft-atakora-wimse-sadp-delegation-01.txt:540-555] Six attenuation rules, verbatim (supports V1, V7)
- [draft-atakora-wimse-sadp-delegation-01.txt:285-287] Generic "Principal" definition, no human-only requirement (supports V2)
- [draft-atakora-wimse-sadp-delegation-01.txt:974-981] "This version has no capability revocation" (supports V3, V7)
- [draft-atakora-wimse-sadp-delegation-01.txt:1430-1475] Appendix B self-comparison table (supports V4)
- [draft-atakora-wimse-sadp-delegation-01.txt:874-887] §7.5 Trust Model of the Audit Chain (supports V5, V7)

Could not verify: the companion `[SADP-PROTO] draft-atakora-sadp-protocol-02` (E2EE envelope this delegation layer rides on) was not fetched this round either — carried forward from the artifact's own could-not-verify list; not part of the P2/P4-critical scope for this pass.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. All 6 checked claims (V1–V6) agree verbatim with the primary text; the novelty verdict (V7) is internally consistent with the confirmed facts.
