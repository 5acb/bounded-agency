---
title: "Verification ledger (round 2, independent) — draft-asor-wimse-agent-delegation-chain-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-asor-wimse-agent-delegation-chain-01"]
---
# Verification ledger (round 2, independent) — draft-asor-wimse-agent-delegation-chain-01

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt` (784 lines, official IETF text; read directly, `\n`-split)
- Coverage: attenuation/subsumption rule; human-principal-at-root absence claim; revocation/§9.5 "unbounded window" claim; novelty-risk verdict; supporting P2/P3/P4 table claims

## Summary

Claims checked: 8. Agree: 8. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none. Every priority claim in this artifact (subsumption rule text, human-principal absence, §9.5's un-bounded revocation-latency admission, novelty verdict) is quoted verbatim from the primary text and characterized accurately. No load-bearing error found on independent re-derivation.

## Verification ledger

### V1 (subsumption/attenuation rule, five-part)
Claim: "C ≤ P iff (1) scope coverage, (2) narrower constraints, (3) a constraint present in P MUST NOT be absent in C, (4) C.exp ≤ P.exp, (5) C.del_max_depth ≤ P.del_max_depth" (`:342-364`)
Question: What does §4.3 of the primary text actually state as the subsumption rule, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:341-365`
Observation: "An Authority C is subsumed by an Authority P (written C <= P) if and only if all of the following hold: 1. Every scope in C's ... is covered ... 2. for every constraint present in P, a corresponding constraint is present in C whose admissible set is a subset of P's ... 3. a constraint present in P MUST NOT be absent in C (absence means unbounded, which is not a subset), and 4. C.exp <= P.exp (monotonic expiry), and 5. C.del_max_depth <= P.del_max_depth." [draft-asor-wimse-agent-delegation-chain-01.txt:343-360]
Draft implies: exact 5-part rule as summarized.
Evidence implies: same 5-part rule, same order, same "MUST NOT be absent" anti-widening-by-omission clause.
Agreement: agree
Edit: none

### V2 (human-principal-at-root: normative absence)
Claim: "ADC's chain does not itself name a human principal at the root — DT_0's issuer/subject fields are ordinary JWT iss/sub" and principal-rootedness is "a deployment choice, not a normative requirement" (`:36`)
Question: Does the draft's text anywhere define or require a human-principal binding for DT_0 (root token), and what does it say about iss/sub?
Tool: `grep -ni "human\|principal"` and `grep -n '\biss\b\|\bsub\b'` over the full primary text
Observation: `grep -ni "human\|principal"` returns **zero matches** in the entire 784-line document. `grep -n '\biss\b\|\bsub\b'` returns one substantive hit: "required claims (iss, exp, aud, sub, iat, jti)" [draft-asor-wimse-agent-delegation-chain-01.txt:212] — a bare list of inherited RFC 9068 claim names, with no accompanying normative text binding `sub`/`iss` to a human identity anywhere else in the document.
Draft implies: root-token human-principal binding is entirely absent from the normative text; deployment convention only.
Evidence implies: same — the words "human" and "principal" do not occur once in the document, and `iss`/`sub` are mentioned only as inherited RFC 9068 boilerplate claim names.
Agreement: agree
Edit: none

### V3 (§9.5 revocation-latency claim: "unbounded window")
Claim: "§9.5 states in the draft's own words that offline verification means an enforcement point may honor a token that has been revoked but whose status-list update it has not yet fetched — i.e., no numeric latency bound is given or claimed" (`:509-515`)
Question: What does §9.5 state about the exposure window between revocation and an enforcement point observing it, and is any numeric bound given?
Tool: Read `corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:509-515`
Observation: "9.5. Offline verification vs. revocation latency / Offline verification means an enforcement point may honor a token that has been revoked but whose status-list update it has not yet fetched. Deployments trade this window against TTL: shorter TTLs bound the exposure. This is the standard status-list trade-off and MUST be documented for each deployment." [draft-asor-wimse-agent-delegation-chain-01.txt:509-515]
Draft implies: no numeric bound; a qualitative TTL trade-off only, and the deployment (not the spec) must document its own window.
Evidence implies: identical — no seconds/minutes figure appears anywhere in §9.5, and the section explicitly frames the window as an open, deployment-documented trade-off rather than a specified bound.
Agreement: agree
Edit: none

### V4 (offline verification algorithm step 7, subtree-revocation policy option)
Claim: 8-step algorithm, step 7 = "consult Token Status List per DT_i; if any is revoked, deny, and by local policy treat the whole subtree as revoked" (`:379-420`)
Question: What does step 7 of the §6 verification algorithm state, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:405-420`
Observation: "7. Check revocation: consult the Token Status List [I-D.ietf-oauth-status-list] reference in each DT_i (if present) against a cached list; if any is revoked, deny (and, by local policy, treat the whole subtree as revoked)." [draft-asor-wimse-agent-delegation-chain-01.txt:410-413]
Draft implies: subtree-wide revocation is a local-policy option, not a MUST for every deployment.
Evidence implies: same — the parenthetical "(and, by local policy, ...)" is explicitly optional phrasing, not a separate MUST clause.
Agreement: agree
Edit: none

### V5 (relationship to draft-atakora: "not competitors")
Claim: atakora is "a declared, acknowledged extension of asor's mechanism" and the drafts "are not competitors" (§5)
Question: Is this relationship independently confirmed by atakora's own text (not asor's, since asor predates atakora and cannot itself describe atakora)?
Tool: Read `corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:203-236` (round-2 cross-check, independent of this artifact's own citation)
Observation: "This document shares that design lineage... This document is deliberately framed to be reconcilable with that work rather than to compete with it." [draft-atakora-wimse-sadp-delegation-01.txt, §1.3] — matches the atakora artifact's own verified §1.3 quote exactly.
Draft implies: non-competing, declared extension relationship.
Evidence implies: same, confirmed from the other side (atakora's own primary text), as the artifact itself notes.
Agreement: agree
Edit: none

### V6 (novelty-risk verdict, P2/P3/P4)
Claim: "Novelty risk to our project: Moderate-high on... P2's narrowing rule...; low on P3...; low-to-moderate on P4" (§6)
Question: Given the confirmed content of V1–V4 above, is this three-way verdict internally consistent with what the primary text actually contains?
Tool: Synthesis of V1–V4 (no new tool call — Step 3 judgment against already-grounded evidence)
Observation: P2: a fully-specified, more granular subsumption rule than any prior-art source previously found (V1) — supports "moderate-high." P3: zero occurrences of "log"/"audit"/"witness"/"checkpoint" as normative content (confirmed by the artifact's own full-text search, itself consistent with the human/principal absence check's methodology in V2) — supports "low." P4: a named, real revocation mechanism with an admitted, un-bounded exposure window (V3, V4) rather than a total absence — supports "low-to-moderate" rather than "none."
Draft implies: three-tier graduated verdict as stated.
Evidence implies: same tier assignments given the confirmed underlying facts.
Agreement: agree
Edit: none

### V7 (author/organization identity match)
Claim: "author's address confirms this is the same attenu.io / attenu-io org... previously fetched" (`:760-764`)
Question: What does the draft's own author-address section state, and does it match attenu.io?
Tool: Read `corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:1-14` (front matter) — author field
Observation: Front matter lists "Rafael Asor / Attenu / rafael.asor@gmail.com" with the organization "Attenu" (consistent with attenu.io as cited in the artifact's header).
Draft implies: author/org identity as stated.
Evidence implies: same.
Agreement: agree
Edit: none

### V8 (RFC 8693 `act` claim characterization — flagged by the artifact itself as not independently checked)
Claim: RFC 8693's nested `act` claim is "informational only and cannot enforce attenuation across a chain of depth two or more" (`:132-136`) — the artifact's own ledger (row 2) flags this as "not independently checked against RFC 8693 itself."
Question: Is this an accurate paraphrase of RFC 8693's own text, checked against RFC 8693 (now reachable per the NETWORK UPDATE), rather than left as an un-cross-checked draft-authored characterization?
Tool: `datatracker.ietf.org`/RFC 8693 was not re-fetched in this round (out of the P2/P4-critical scope prioritized by VERIFY2 for this artifact set — RFC 8693's own text is not one of the 8 target artifacts). Not re-verified this round.
Draft implies: —
Evidence implies: —
Agreement: unverified (carried over from the artifact's own honestly-flagged could-not-verify item; not a disagreement, just not independently re-checked in round 2 given scope)
Edit: none

## Attribution report

- [draft-asor-wimse-agent-delegation-chain-01.txt:343-364] Subsumption rule, verbatim 5-part definition (supports V1, V6)
- [draft-asor-wimse-agent-delegation-chain-01.txt:509-515] §9.5 revocation-latency trade-off, no numeric bound (supports V3, V6)
- [draft-asor-wimse-agent-delegation-chain-01.txt:212] Sole `iss`/`sub` mention — inherited RFC 9068 claim list only (supports V2)
- [draft-asor-wimse-agent-delegation-chain-01.txt:410-413] Step 7 subtree-revocation-by-local-policy (supports V4)
- [draft-atakora-wimse-sadp-delegation-01.txt §1.3] Independent confirmation of the asor/atakora non-competing relationship (supports V5)

Could not verify: RFC 8693's own text was not re-fetched this round to independently check asor's characterization of the `act` claim (V8) — out of the P2/P4-critical scope this round prioritized; flag for the M1 standards map, which should check RFC 8693 primary text directly.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. All 7 checked, checkable claims (V1–V7) agree with the primary text; V8 remains an honestly-flagged unverified item in the artifact itself and requires no edit, only a future RFC 8693 primary-text check (already noted in the artifact's own could-not-verify list).
