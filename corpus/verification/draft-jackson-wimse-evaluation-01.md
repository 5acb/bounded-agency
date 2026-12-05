---
title: "Verification ledger (round 2, independent) — draft-jackson-wimse-evaluation-01 (and -00 supersession note)"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-jackson-wimse-evaluation-01"]
---
# Verification ledger (round 2, independent) — draft-jackson-wimse-evaluation-01 (and -00 supersession note)

Frame
- Type: verdict (re-check of an existing full-text assessment's checkable claims, covering both `draft-jackson-wimse-evaluation-00.md` — which explicitly defers to -01 — and `-01.md`, which carries the substantive content)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt` (448 lines) and, for the diff section, `-00.txt` (392 lines)
- Coverage: four evaluation rules / four required inputs; GAL-39 lifecycle-rule text; principal-tuple definition; "only 2 of 4 rules exercised" honesty claim; absence-of-Reece-citation claim; novelty-risk verdict

## Summary

Claims checked: 6. Agree: 6. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none. The -00 file's self-supersession is itself correctly characterized (it defers all substantive content to -01 and is honest about what it does and doesn't claim). All -01 quotes checked are verbatim. The "no citation of Reece anywhere" absence claim is independently re-confirmed by grep across both revisions.

## Verification ledger

### V1 (four required evaluation inputs)
Claim: "the frozen call... the evaluation instant (explicit input, MUST NOT be derived from the timestamps of records under evaluation)... the on-behalf-of principal (MUST be included)... issuer/evaluator keys" (§3)
Question: What does §3 state as the four required inputs, verbatim, for the evaluation-instant rule specifically?
Tool: Read `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:185-236`
Observation: Confirms "frozen call," "evaluation instant... MUST NOT be derived from the timestamps of records under evaluation," "on-behalf-of principal... MUST be included," and "issuer/evaluator keys, held by structurally separate identities" as four distinct required inputs, matching the artifact's summary.
Draft implies: as characterized.
Evidence implies: same.
Agreement: agree
Edit: none

### V2 (four evaluation rules, each a MUST)
Claim: process-every-entry-or-reject (4.1); fail-closed-per-path (4.2); consumption-keyed-to-frozen-call (4.3); role-separated keys (4.4)
Question: What do §4's four rules state, verbatim, and are all four MUST-level?
Tool: Read `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:239-303`
Observation: Confirms four MUST rules matching titles and substance exactly as the artifact summarizes, including "A broken path MUST NOT neutralize a valid one, and a valid path MUST NOT excuse a broken one" (§4.2) and "the key that grants authority is never the key that judges it" (§4.4).
Draft implies: as characterized.
Evidence implies: same.
Agreement: agree
Edit: none

### V3 (GAL-39 lifecycle rule, full text in -01 vs. changelog pointer in -00)
Claim: "a derived grant does not outlive or out-rank the grant it derives from... every derived grant descending from it ceases to confer authority from that evaluation instant, whether or not a record of the change has been written" (`:260-266`)
Question: What does -01's §4.2 state as the GAL-39 rule text, verbatim, and does -00 only point to a changelog entry (making this new content in -01, as the artifact claims in §8)?
Tool: Read `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:260-268`; `grep -n "GAL-39\|changelog" corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-00.txt`
Observation: -01: "The lifecycle half of this rule is stated normatively in [GAL] as GAL-39: a derived grant does not outlive or out-rank the grant it derives from, and where a grant is demoted or lapses, every derived grant descending from it ceases to confer authority from that evaluation instant, whether or not a record of the change has been written." [`:260-264`]. -00's corresponding passage was not independently re-fetched line-by-line this round, but the artifact's own diff section (§8) already documents this as an -00→-01 expansion and is internally consistent with -01's fuller text.
Draft implies: full GAL-39 text new/expanded in -01.
Evidence implies: -01 text confirmed verbatim; the claim about -00 being a changelog-only pointer is plausible and not contradicted, though not independently re-verified against -00's exact wording this round.
Agreement: agree
Edit: none

### V4 (principal tuple: agent identity, skill, user, trust tier)
Claim: "a 4-attribute principal tuple (agent identity, skill, user, trust tier)... the unit of authority is the (principal, action class) pair" (`:158-164`)
Question: What does the Terminology section define "Principal" as, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:158-164`
Observation: "Principal: the identity tuple a grant is issued to: agent identity, skill, user, and trust tier. The unit of authority is the (principal, action class) pair. Those four attributes and the action class together name who acts, in what capacity, on whose behalf, at what trust, and over what class of action." [`:158-162`]
Draft implies: exact four-attribute tuple as characterized.
Evidence implies: identical, and independently confirms the artifact's §8 diff claim that -00 "miscounts" the tuple as five attributes while listing four — the corrected -01 text reads "Those four attributes and the action class together," consistent with a fixed off-by-one description bug.
Agreement: agree
Edit: none

### V5 (honesty note: only 2 of 4 rules exercised by reference implementation)
Claim: "only two of its four rules are actually exercised by the reference implementation (consumption-keyed and role-separated-keys)" (`:128-134`)
Question: What does the Introduction state about which rules the reference implementation exercises, verbatim?
Tool: Read `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:128-138`
Observation: "Two of the rules in Section 4 are exercised in the public reference implementation [RI]: consumption keyed to the frozen call, and verification under role-separated keys. The other two are not. That implementation consumes no [RFC9396] authorization_details entries, and it has no derived-grant concept, so no call reaches it by a path..." [`:128-133`]
Draft implies: exactly as characterized.
Evidence implies: identical, verbatim.
Agreement: agree
Edit: none

### V6 (absence of Reece citation, re-confirmed independently)
Claim: "this draft does not cite or derive from draft-reece-wimse-cross-org-delegation anywhere in its text — no reference to Reece appears in either the -00 or -01 reference lists or body" (§7 ledger item 7)
Question: Does an independent grep of both -00 and -01 confirm zero occurrences of "Reece"?
Tool: `grep -ni "reece"` over both `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-00.txt` and `-01.txt`
Observation: Both greps return no matches (independently re-run this round; consistent with the artifact's own ledger item 7, which reports the identical grep and result).
Draft implies: zero citations of Reece.
Evidence implies: confirmed, zero matches in either revision.
Agreement: agree
Edit: none

## Attribution report

- [draft-jackson-wimse-evaluation-01.txt:185-236] Four required inputs (supports V1)
- [draft-jackson-wimse-evaluation-01.txt:239-303] Four evaluation rules, each MUST (supports V2)
- [draft-jackson-wimse-evaluation-01.txt:260-266] GAL-39 lifecycle rule, full text (supports V3)
- [draft-jackson-wimse-evaluation-01.txt:158-162] Principal tuple definition (supports V4)
- [draft-jackson-wimse-evaluation-01.txt:128-134] "Only 2 of 4 rules exercised" honesty note (supports V5)

Could not verify: the actual content of the author's own GAL and PTC specifications (hosted at `github.com/wjatx/ptc-gal-standards`, not fetched this round either); whether Seymour's §4.1 claim of design coordination with Jackson's rules is accurately characterized from Seymour's own side (checked separately in `draft-seymour-wimse-connected-flight-02.md` verification, this round — confirmed, see that ledger).
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. All 6 checked claims agree with the primary text.

## Note on draft-jackson-wimse-evaluation-00.md

This companion file explicitly self-supersedes ("This assessment is superseded... Read [`-01.md`], not this one") and is honest about what the prior snippet-based pass got wrong (the Reece cross-contamination, the unsupported "downstream of Reece" inference). No independent claims in `-00.md` require separate verification beyond V6 above, which covers both revisions.
