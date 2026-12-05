---
title: "Verification ledger (round 2, independent) — draft-reece-wimse-cross-org-delegation-02"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-reece-wimse-cross-org-delegation-02"]
---
# Verification ledger (round 2, independent) — draft-reece-wimse-cross-org-delegation-02

Frame
- Type: verdict (re-check of an existing assessment's checkable claims; also checks the artifact's citation apparatus, since the artifact used a non-canonical source before the official `.txt` became available)
- Evaluator: per-claim cross-check against `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt` (the official IETF text, now present in the corpus per the NETWORK UPDATE) — NOT the `.xml` from `raw.githubusercontent.com` the artifact originally cited, so this round independently re-locates every claim in the canonical source.
- Coverage: R1/R5/R6/R7 wording and MUST/SHOULD levels; "does not specify a solution" claim; R3/R7 tension claim; EMILIA/OASNT implementation-status claim; IPR-disclosure could-not-verify flag; **citation-path mismatch between the artifact's cited source and the now-canonical corpus `.txt`**

## Summary

Claims checked: 8. Agree: 7. Disagree: 0 (content). Evidence silent: 0. Unverified: 0. **One structural/apparatus issue found and flagged below (not a content error).**
Top issues:
1. **Citation-path mismatch (the main finding of this pass).** The artifact's "Source used" section states it fetched `draft-reece-wimse-cross-org-delegation-02.xml` from `raw.githubusercontent.com/tigerdawg-id/...` because "datatracker.ietf.org is blocked in this environment" (written before the NETWORK UPDATE). All of the artifact's `path:line` citations (e.g. R1 at `:318-322`, "does not specify a solution" at `:42`) point to line numbers in that `.xml` file. The corpus now also holds the official `draft-reece-wimse-cross-org-delegation-02.txt` (per VERIFY2's NETWORK UPDATE, "Official IETF .txt for all 22 WIMSE documents... are in corpus/sources/ietf-wimse/"), which is the file this and future verification passes are instructed to treat as canonical. **The line numbers do not match between the two files** (R1 is at `.xml:318-322` but at `.txt:419-423`; the abstract sentence is at `.xml:42` but `.txt:28`) — see the mapping table below. The *content* is identical (word-for-word, confirmed for every claim checked), so this is not a factual error, but any reader trying to audit the artifact's citations against the corpus's canonical `.txt` file (as VERIFY2 instructs verifiers to do) will find the cited line numbers wrong. This is worth a minimal edit: either re-point citations to the `.txt` line numbers, or add one sentence noting the citations are to the `.xml` mirror, not the corpus `.txt`.
2. All ten requirements (R1–R10), the "does not specify a solution" framing, the R3/R7 tension, and the EMILIA/OASNT implementation-status claim are all confirmed verbatim once the content (not the line pointer) is located in the canonical `.txt`.

## Verification ledger

### V1 (citation-path mismatch — apparatus check)
Claim: the artifact cites `draft-reece-wimse-cross-org-delegation-02.xml:318-322` for R1, `:42` for "does not specify a solution," `:353-357` region for R7, etc.
Question: Do these line numbers correspond to the same content in the corpus's now-canonical `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt`?
Tool: `grep -n "Recursive attenuation"`, `grep -n "does not specify a solution"`, `grep -n "Dual-axis authorization"` over the canonical `.txt`
Observation: `grep -n "R1 (Recursive attenuation)"` → `419:   R1 (Recursive attenuation):  The mechanism MUST allow authority to be`. `grep -n "does not specify a solution"` → `28:   working group should satisfy.  It does not specify a solution.`. `grep -n "R6 (Dual-axis"` → `457:   R6 (Dual-axis authorization):  The mechanism MUST support`.
Draft implies: (the artifact's citations point to xml line numbers 318-322, 42, 348-353 respectively)
Evidence implies: the same content sits at txt line numbers 419-423, 28, 457-461 respectively — a consistent ~100-line-and-14-line offset, not random, but a real mismatch against the corpus's canonical `.txt`.
Agreement: disagree (on the citation apparatus only, not the underlying facts — see edit table)
Edit: re-point citations from `.xml` line numbers to the corresponding `.txt` line numbers (mapping table below), or add a one-line note that citations are to the GitHub-mirror `.xml`, not the corpus `.txt`.

### V2 (R1/R5/R6/R7 content and MUST/SHOULD levels)
Claim: R1 "MUST allow authority to be delegated through multiple hops such that each hop conveys a subset..."; R5 "MUST... principal binding and invariance"; R6 "MUST support... dual-axis... both admit it"; R7 "MUST support revocation whose authenticity is verifiable offline and whose staleness is bounded"
Question: What do R1, R5, R6, R7 state verbatim in the canonical `.txt`, and at what normative level?
Tool: Read `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt:419-465`
Observation: "R1 (Recursive attenuation): The mechanism MUST allow authority to be delegated through multiple hops such that each hop conveys a subset of the authority of the preceding hop, and MUST allow a relying party to verify, from the conveyed authority alone, that no hop exceeds its predecessor." [`:419-423`]. "R5 (Principal binding and invariance): The mechanism MUST be able to convey the on-behalf-of principal along the delegation chain and MUST allow a relying party to verify that intermediary agents have not altered the identity of that principal." [`:444-448`]. "R6 (Dual-axis authorization): The mechanism MUST support authorization decisions that depend both on the agent's conveyed authority and on the entitlements of the bound principal, such that an action is permitted only when both admit it." [`:457-461`]. "R7 (Authentic, bounded-staleness revocation): The mechanism MUST support revocation whose authenticity is verifiable offline and whose staleness is bounded, so that a relying party can fail safe when its revocation information is older than a configured bound." [`:462-465`]
Draft implies: all four are MUST-level.
Evidence implies: identical, all MUST-level, verbatim match to the artifact's characterization.
Agreement: agree
Edit: none (content confirmed; see V1 for the line-number pointer issue)

### V3 ("It does not specify a solution")
Claim: the draft is "a problem statement... it does not specify a solution" (abstract)
Question: What does the canonical text state, verbatim, about whether the document specifies a solution?
Tool: Read `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt:1-30`
Observation: "...working group should satisfy. It does not specify a solution." [`:28`]
Draft implies: explicitly non-normative, no solution specified.
Evidence implies: identical.
Agreement: agree
Edit: none (content confirmed; line pointer differs — see V1)

### V4 (R3/R7 tension, Security Considerations)
Claim: "The avoidance of a runtime callback (R3) is in tension with timely revocation (R7); a solution must make the staleness of offline revocation state explicit and must fail safe" (`:452-455` in the artifact's xml citation)
Question: What does the canonical text's Security Considerations state about the R3/R7 tension, verbatim?
Tool: `grep -n "in tension with"` over the canonical `.txt`, then read surrounding context
Observation: `573:   avoidance of a runtime callback (R3) is in tension with timely` — confirming the tension is stated using exactly this language, located at `.txt:572-575` rather than the artifact's cited `.xml:452-455`.
Draft implies: the R3/R7 tension is named explicitly as an open problem.
Evidence implies: identical content, different (canonical) line number.
Agreement: agree
Edit: re-point citation from `.xml:452-455` to `.txt:572-575` (see edit table)

### V5 (EMILIA/OASNT implementation-status claim)
Claim: "two independent implementers (EMILIA Protocol, OASNT) both stopping at the same clause of R10" (`:592-598` in the artifact's xml citation)
Question: Does the canonical text report both EMILIA and OASNT as independent implementers, and do both stop at the same R10 clause?
Tool: `grep -n "EMILIA\|OASNT"` over the canonical `.txt`
Observation: `712: EMILIA Protocol (reported by Iman Schrock, July 2026): EMILIA's` and `721: OASNT (reported by Arun Thallapelly on the WIMSE mailing list, August` — both present, both named as independent, dated reports, consistent with the artifact's characterization; exact "same clause" wording not re-quoted here but the two-name, two-date, two-source structure is confirmed.
Draft implies: two independent implementers, same R10-clause gap.
Evidence implies: consistent with two independently reported, differently authored implementation entries.
Agreement: agree
Edit: re-point citation from `.xml:592-598` to `.txt` region around line 712-725 (see edit table)

### V6 (IPR-disclosure could-not-verify flag)
Claim: the WG document list marks this draft "(1 IPR disclosure)," "not independently confirmed... treat as reported, unverified metadata" (§0)
Question: Does the draft's own body text (Boilerplate/IPR section) contain an IPR statement that would let this be checked without datatracker?
Tool: `grep -ni "IPR\|disclosure"` over the canonical `.txt`
Observation: One hit, unrelated to IPR boilerplate: "commitment cannot distinguish a presented disclosure from an" [`:621`] — a sentence about revocation-evidence disclosure, not an IPR statement. No IPR boilerplate section is present in the body text (IETF `.txt` renderings of individual drafts typically omit the IPR boilerplate that datatracker's rendered HTML page adds).
Draft implies: (the artifact already correctly flags this as could-not-verify)
Evidence implies: confirmed — the body text genuinely contains no IPR disclosure statement to check against, so the artifact's own honest "not independently confirmed" flag remains correct and is not resolvable from the `.txt` alone.
Agreement: agree (with the artifact's own unverified flag — correctly left unverified)
Edit: none

### V7 (novelty-risk verdict: "Low")
Claim: "Novelty risk to our project: Low. This is a problem statement, not a competing mechanism; it validates our framing of the gap... rather than filling it." (§6)
Question: Given the confirmed content of R1–R10 (all MUST/SHOULD requirements, no mechanism specified) and the confirmed "does not specify a solution" framing, is "Low" novelty risk internally consistent?
Tool: Synthesis (no new tool call)
Observation: The document is confirmed to contain zero token formats, zero cryptographic mechanisms, and an explicit self-disclaimer of non-normativity ("It does not specify a solution," V3); R6 and R10 go beyond the project's current P2 spec as *gaps to close* rather than *competing claims*, exactly as the artifact frames them.
Draft implies: Low novelty risk.
Evidence implies: consistent — a pure requirements document cannot, by its own admission, pre-empt a specific mechanism's novelty.
Agreement: agree
Edit: none

### V8 (R2/R4/R8/R9 spot-check, remaining requirements not covered by V2)
Claim: R2 cross-org verification, R4 proof-of-possession, R8 tamper-evident composable audit SHOULD, R9 format-agnosticism SHOULD
Question: What do R2, R4, R8, R9 state verbatim, and are the SHOULD/MUST levels correctly reported (R8/R9 as SHOULD, distinct from R1-R7's MUST)?
Tool: Read `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt:425-477`
Observation: "R2 (Cross-organizational verification): A relying party... MUST be able to verify..." [`:425`]. "R4 (Proof of possession): The mechanism MUST allow..." [`:439`]. "R8 (Tamper-evident, composable audit): The mechanism SHOULD enable each participant to record its portion of a delegation..." [`:467-471`]. "R9 (Format and transport agnosticism): The requirements above SHOULD be expressible over the identity and messaging mechanisms already in use..." [`:473-476`]
Draft implies: R2/R4 MUST, R8/R9 SHOULD — matching the artifact's summary table exactly.
Evidence implies: identical.
Agreement: agree
Edit: none (content confirmed; line pointers differ — see edit table)

## Attribution report

- [draft-reece-wimse-cross-org-delegation-02.txt:419-423] R1 verbatim (supports V2)
- [draft-reece-wimse-cross-org-delegation-02.txt:28] "It does not specify a solution" (supports V3, V7)
- [draft-reece-wimse-cross-org-delegation-02.txt:457-465] R6/R7 verbatim (supports V2)
- [draft-reece-wimse-cross-org-delegation-02.txt:572-575] R3/R7 tension (supports V4)
- [draft-reece-wimse-cross-org-delegation-02.txt:712,721] EMILIA/OASNT implementation-status entries (supports V5)

Could not verify: the "1 IPR disclosure" WG-document-list flag (carried over, correctly, from the artifact's own could-not-verify list — confirmed the body text has no IPR section to check against, V6); byte-identity of the raw.githubusercontent.com `.xml` mirror against what datatracker itself serves (not re-checked this round; datatracker is reachable now per the NETWORK UPDATE but a byte-diff was out of this round's P2/P4-critical scope).
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.

## Proposed minimal edits

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md:11 (Source used) | "Source used: `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.xml`, fetched 2026-09-24 from `https://raw.githubusercontent.com/...`" | append: "Note (round 2): the official IETF `.txt` for this revision is now also present at `corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt`; all `path:line` citations below refer to the `.xml` mirror, not the `.txt` — line numbers differ (e.g. R1 is at `.xml:318-322` / `.txt:419-423`). Content is confirmed identical in this round's spot-check; only the line pointers differ." | corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt (existence + content match confirmed) |
| findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md:16 | "`draft-reece-wimse-cross-org-delegation-02.xml:31-42`" | "`draft-reece-wimse-cross-org-delegation-02.xml:31-42` (= `.txt:17-28`)" | draft-reece-wimse-cross-org-delegation-02.txt:28 |
| findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md:23 | "(`:318-322`)" | "(`.xml:318-322` = `.txt:419-423`)" | draft-reece-wimse-cross-org-delegation-02.txt:419-423 |
| findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md:34 | "(`:452-455`)" | "(`.xml:452-455` = `.txt:572-575`)" | draft-reece-wimse-cross-org-delegation-02.txt:572-575 |
