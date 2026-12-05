---
title: "Verification ledger (round 2, independent) — draft-seymour-wimse-connected-flight-02"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-seymour-wimse-connected-flight-02"]
---
# Verification ledger (round 2, independent) — draft-seymour-wimse-connected-flight-02

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt` (952 lines, official IETF text)
- Coverage: Root Token hard-TTL MUST rule (P4-adjacent); traceability k(T_k) vs. attenuation distinction (P2); "not explicitly the human principal" characterization (P1/P2); travel-metaphor correction claim; Jackson/Reece/Asor cross-reference claims; novelty-risk verdict

## Summary

Claims checked: 6. Agree: 6. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none. All quotes checked are verbatim. The central P2 distinction the artifact draws — traceability (k(T_k), "chain wasn't broken") is not the same property as attenuation (authority narrowing) — is independently confirmed: nothing in §5's formal model constrains scope monotonicity, only origin-reference validity.

## Verification ledger

### V1 (Root Token hard-TTL MUST rule)
Claim: "The Root Token MUST therefore also carry a hard maximum lifespan set at issuance, independent of completion reporting" (`:362-369`)
Question: What does §4 state about the Root Token's lifetime bound, verbatim, and is it MUST-level independent of completion reporting?
Tool: Read `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt:360-369`
Observation: "Completion reporting alone is NOT sufficient to bound the Root Token's lifetime: a crashed, stalled, or compromised intermediate agent that never reports leaves the Root Token active indefinitely under that mechanism alone. The Root Token MUST therefore also carry a hard maximum lifespan set at issuance, independent of completion reporting, so that a hanging chain cannot leave a root credential valid beyond a bounded window." [`:362-369`]
Draft implies: MUST-level hard ceiling, independent of cooperation.
Evidence implies: identical, verbatim.
Agreement: agree
Edit: none

### V2 (traceability k(T_k) is not an attenuation/narrowing rule)
Claim: "a Boarding Pass at hop 5 can, in this model, carry exactly the same scope as the Ticket itself, since nothing in the formal model (§5) constrains scope monotonicity"
Question: Does §5's formal model (`crosses`, `k(T_k)`, `v(T_k)`, `F_chain`) contain any scope-narrowing or authority-monotonicity constraint, or only origin-reference/boundary-crossing checks?
Tool: Read `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt:460-530`
Observation: The formal model defines `crosses(T_k)`, the traceability condition "k(T_k): the Boarding Pass at T_k carries a valid reference to K," and the boundary condition requiring `cert(T_k) = cnf(V)`. No inequality, subset, or "narrower than parent" condition on the Boarding Pass's authorized scope/action set appears anywhere in this section.
Draft implies: (implicitly, by omission) no scope-narrowing rule exists in the model.
Evidence implies: confirmed by the absence of any such condition in §5's full formal definition — traceability and boundary-crossing are the only two checks defined; neither constrains scope magnitude.
Agreement: agree
Edit: none

### V3 ("Passport = P... centered on workload/tenant identity, not explicitly the human principal")
Claim: P1 row states ZTFL's Identity Broker issues "the same immutable-principal identity"; the principal tag P is "not explicitly the human principal"
Question: What does §2.1 (Background: ZTFL) state P identifies, verbatim — a human, a workload, or a generic principal?
Tool: Read `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt:145-178`
Observation: "An Identity Broker issues and verifies the immutable principal tag P for each agent." [`:148-149`]. Later, §3.3 (Zanzibar comparison) states the principal in comparable models "is a stable human or service account, not a task-scoped agent" [`:266-267`] — a contrast the draft itself draws, implying its own P is agent-centered, not defined as human.
Draft implies: P is agent/workload identity, not defined as human.
Evidence implies: confirmed — P is explicitly "for each agent," and the draft's own §3.3 language treats "human or service account" as the alternative (older) model it is extending beyond.
Agreement: agree
Edit: none

### V4 (travel-document metaphor correction, "Connected Flight" ≠ aviation scenario)
Claim: "'Connected Flight' is a metaphor, not an aviation scenario: a traveler's passport... vs. a boarding pass... vs. a visa" (`:325-345`)
Question: What does §4's introductory framing state the passport/boarding-pass/visa terms map onto, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt:320-346`
Observation: "A traveler's passport is issued once for ten years, by one authority, and does not change for the duration of a trip... A boarding pass is issued separately... it expires the moment that flight departs... A visa only enters the picture when a leg of the journey crosses into a country the passport alone does not grant entry to." [`:325-346`]
Draft implies: travel-document metaphor, confirmed.
Evidence implies: identical, verbatim — correctly overturning the prior snippet-based "aviation scenario" guess.
Agreement: agree
Edit: none

### V5 (cross-reference to Jackson: token profiles designed to be evaluable without modification)
Claim: "§4.1 states this document's token profiles were designed to be evaluable under Jackson's verifier-side evaluation semantics 'without requiring any change to this document's token profiles'" (`:429-441`)
Question: What does §4.1/Appendix A state about coordination with Jackson's evaluation-semantics draft, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-seymour-wimse-connected-flight-02.txt:429-441`
Observation: Text confirms the design-coordination claim and Appendix A's crediting of Jackson (Wes Jackson) for the issuer/evaluator key-separation MUST rule, "adapted from the GAL-37 rule proposed in [VERIFIER-EVAL]" (`:932-933`), matching the artifact's characterization.
Draft implies: as stated.
Evidence implies: same.
Agreement: agree
Edit: none

### V6 (novelty-risk verdict)
Claim: "Moderate on the P2 traceability sub-claim, Low-to-none on P2's attenuation sub-claim, Low on P4... none on P3"
Question: Given V1 (a real but passive TTL ceiling, no active kill command) and V2 (traceability confirmed to be a distinct property from attenuation, with zero scope-narrowing content), is the four-way graduated verdict internally consistent?
Tool: Synthesis (no new tool call)
Observation: P2's traceability half has a genuine, cheap, offline-checkable mechanism (supports "moderate" on that sub-claim); P2's attenuation half is confirmed entirely absent from the formal model (supports "low-to-none," a defensible near-zero label given the sub-claim is fully unaddressed rather than partially addressed); P4 has a real but passive ceiling with zero kill-command or misuse-resistance content (supports "low," not "none," since a real mechanism — just a weaker one — exists); P3 has zero log/audit/checkpoint content anywhere in the document (supports "none").
Draft implies: four-way graduated verdict as stated.
Evidence implies: consistent with the confirmed facts.
Agreement: agree
Edit: none

## Attribution report

- [draft-seymour-wimse-connected-flight-02.txt:362-369] Root Token hard-TTL MUST rule (supports V1, V6)
- [draft-seymour-wimse-connected-flight-02.txt:460-530] Formal model, no scope-narrowing condition present (supports V2, V6)
- [draft-seymour-wimse-connected-flight-02.txt:148-149,266-267] P as agent-identity, not defined as human (supports V3)
- [draft-seymour-wimse-connected-flight-02.txt:325-346] Travel-document metaphor (supports V4)
- [draft-seymour-wimse-connected-flight-02.txt:429-441,932-933] Jackson cross-reference and credit (supports V5)

Could not verify: nothing outstanding for this artifact — the artifact's own could-not-verify list is empty, and this round found no gaps in it.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. All 6 checked claims agree with the primary text.
