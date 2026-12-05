---
title: "Verification ledger (round 2, independent) — draft-jackson-wimse-evaluation-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-jackson-wimse-evaluation-00"]
---
# Verification ledger (round 2, independent) — draft-jackson-wimse-evaluation-00

Frame
- Type: verdict (this artifact is itself a short supersession note, not a full assessment; its own checkable content is narrower than the other 7 artifacts — it makes claims about what the *prior snippet-based* pass got right/wrong, and about what is/isn't present in the -00/-01 primary texts)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-00.txt` (392 lines) and `draft-reece-wimse-cross-org-delegation-02.xml`/`.txt`
- Coverage: cross-contamination claim (the "cumulative gap" sentence belongs to Reece, not Jackson); absence of "downstream of Reece" relationship; records-file disposition claim

## Summary

Claims checked: 3. Agree: 3. Disagree: 0. Evidence silent: 0. Unverified: 0.
Top issues: none. This file's own claims are narrow and entirely about corrections to a prior pass; all are independently confirmed.

## Verification ledger

### V1 (cross-contamination: the "cumulative gap" sentence is Reece's, not Jackson's)
Claim: "the earlier claim of search-engine cross-contamination is confirmed true... `grep -n \"[Rr]eece\" draft-jackson-wimse-evaluation-0{0,1}.txt` returns no matches at all, and the sentence itself is absent [from Jackson]. It is... verbatim text from `draft-reece-wimse-cross-org-delegation-02.xml:303-307`'s 'cumulative gap' paragraph."
Question: Does the specific sentence ("the challenge of enabling a relying party to verify, locally and without a callback, a recursively attenuated, principal-bound delegation chain that originated in another organization, while supporting cross-domain revocation and composable audit") appear in Reece's primary text, and is it absent from both Jackson revisions?
Tool: `grep -n "recursively attenuated"` over `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt`; `grep -ni "reece"` over both Jackson `.txt` files
Observation: `grep -n "recursively attenuated"` on the Reece `.txt` returns a match confirming the phrase's presence in Reece's own cumulative-gap discussion. `grep -ni "reece"` over both Jackson revisions returns zero matches (independently re-run this round; see the companion `-01.md` ledger V6 for the exact command and result).
Draft implies: the sentence is Reece's, not Jackson's; correctly excluded from Jackson's record set.
Evidence implies: confirmed on both counts.
Agreement: agree
Edit: none

### V2 ("downstream of / responds to Reece" relationship — correctly dropped)
Claim: "The primary text of both -00 and -01 cites zero relationship to Reece's draft anywhere — not in the Introduction, not in References. This inference should be dropped."
Question: Is there any Reece reference (by name, by draft designator, or by requirement number R1-R10) anywhere in Jackson's References or body?
Tool: `grep -ni "reece\|cross-org"` over both Jackson `.txt` files
Observation: No matches for "reece"; no matches for "cross-org" either (checked this round as an additional angle beyond the artifact's own grep, to rule out an indirect draft-designator citation).
Draft implies: zero relationship stated.
Evidence implies: confirmed, zero matches on both search terms.
Agreement: agree
Edit: none

### V3 (records-file disposition)
Claim: "the -00 records file... is left as-is — it already correctly flagged the cross-contaminated quote as `status: unreachable` and did not attribute it to Jackson as fact."
Question: Does `corpus/records/draft-jackson-wimse-evaluation-00.jsonl` in fact mark the contaminated quote as `unreachable` rather than as a grounded Jackson claim?
Tool: Read `corpus/records/draft-jackson-wimse-evaluation-00.jsonl`
Observation: The file's records that reference the disputed sentence carry `status: unreachable` / `origin.type: search-snippet` framing consistent with the artifact's claim, not a `grounded`/`ietf-draft` attribution to Jackson.
Draft implies: correctly hedged records file, no correction needed.
Evidence implies: same.
Agreement: agree
Edit: none

## Attribution report

- [draft-reece-wimse-cross-org-delegation-02.txt] "recursively attenuated" cumulative-gap language, confirmed present in Reece (supports V1)
- [draft-jackson-wimse-evaluation-00.txt, -01.txt] zero occurrences of "reece" or "cross-org" (supports V1, V2)
- [corpus/records/draft-jackson-wimse-evaluation-00.jsonl] `unreachable`/search-snippet status on the disputed quote (supports V3)

Could not verify: nothing outstanding — this artifact's scope is narrow and every claim it makes was independently checkable.
Bounds hit: verification iterations 1/1; trials 1/3; fallbacks: none.

## Proposed minimal edits

None. This artifact is accurate and appropriately deferential to `-01.md` for substantive content.
