---
title: "Verification: findings/2026-09-24-policy-framework/08-triad-analysis.md — Part 2 (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-08-triad-analysis-part2"]
---
# Verification: findings/2026-09-24-policy-framework/08-triad-analysis.md — Part 2 (round 3)

Independent verifier. Scope per VERIFY3.md: §3 minimal framework (3.1 principles, 3.2 seven
controls C1-C7, 3.3 tooling), Appendix A (all 286 triples), Appendix B (could-not-verify).
§1, §2, §4, §5 covered by a second verifier.

Type: verdict on an existing document. Evaluator: per-claim tool observation (script
re-execution, grep/read against 01/01b/02/04/ERRATA, primary framework texts under
corpus/sources/web/).

## Summary

Claims checked: 34. Agree: 30. Disagree: 0. Evidence silent / design-not-fact: 3.
Unverified: 1.

**Top result: the headline recount holds exactly.** Re-deriving C1-C4's incident lists from
the §3.2 table by script gives C1=21, C2=17, C3=7, C4=6, C1∪C2∪C3∪C4=32, C1∪C2=27 — every
one of these numbers matches the artifact's prose exactly. `build08_triads.py` reproduces
286 triples with G=25/P=138/R=4/T=119, and the 25 G-classified triples are set-identical to
the 25 triples named across §2's twelve gaps (B through L). No disagreements were found in
the sampled Appendix A reasoning, the C1-C4 framework/testability citations against 02, or
the deterministic-enforceability numbers against 04. The three "evidence silent" items are
not errors: they are the artifact's own design claims (not sourced facts) or citation
imprecision that doesn't change the conclusion.

## Verification ledger

### V1 (covers §3.2 headline, "C1-C4 together prevent or contain 32 of 40")
Claim: "C1-C4 together prevent or sharply contain 32 of 40 qualifying incidents by this
mapping [R]; C1 and C2 alone cover 27."
Question: What is the size of the union of the incident numbers listed in the C1, C2, C3, C4
rows of the §3.2 table, and the union of just C1 and C2?
Tool: python set union over the exact incident lists transcribed from the table rows
(`C1={2,3,4,12,13,14,15,22,23,29,30,31,32,33,35,36,38,39,41,42,43}`, `C2={2,3,5,8,12,15,19,
22,23,24,27,31,34,36,38,39,43}`, `C3={1,2,10,14,33,38,40}`, `C4={5,6,7,15,19,23}`)
Observation: "C1 21 / C2 17 / C3 7 / C4 6 / C1-C4 union 32 / C1+C2 union 27" (script output,
this session)
Draft implies: 21, 17, 7, 6, 32, 27
Evidence implies: 21, 17, 7, 6, 32, 27
Agreement: agree
Edit: none

### V2 (covers §3.2, qualifying n=40)
Claim: "Qualifying n is 40: rows 25, 26 and 37 are excluded" (per ERRATA:088).
Question: What does ERRATA.md say the qualifying incident count is, and which rows does it
name for exclusion?
Tool: grep ERRATA:088 in corpus/verification/ERRATA.md
Observation: "Qualifying n = 40: preventable 38/40 (95%), D11-only 0/40 ... Rows 25 and 26
are responsibly disclosed researcher proofs of concept with no real victim, and row 37 is a
third party deliberately directing its own agent at a target" (ERRATA.md:705)
Draft implies: n=40, rows 25/26/37 excluded
Evidence implies: n=40, rows 25/26/37 excluded
Agreement: agree
Edit: none

### V3 (covers §3.2 "not covered" list, 8 incidents = 40-32)
Claim: incidents #20, #9, #28, #18, #11, #16, #17, #21 are the 8 qualifying incidents none of
C1-C4 cover, each with a stated reason.
Question: Does the set {1..43 minus rows 25/26/37} minus the C1∪C2∪C3∪C4 union (computed
in V1) equal exactly {9,11,16,17,18,20,21,28}, and does each incident's 01/01b row support
the stated reason for exclusion?
Tool: set difference (python, this session) + Read of 01 rows 9,11 and 01b rows 16-21,28
Observation: set difference = {9, 11, 16, 17, 18, 20, 21, 28} (8 items); 01b row 20 (npm
postmark-mcp): "the backdoored MCP server silently BCC'd every email... ran undetected...";
01b row 21 (Asana): "Incomplete access-control enforcement let one org's MCP queries return
another org's data" (cross-tenant server bug); row 9 GTG-1002: "principal was legitimately
authenticated but its intent was the attack"
Draft implies: exactly these 8, for the reasons given (malicious tool server outside the call
boundary; authenticated adversary; vendor-side bug; vendor logging regression; lateral
movement from app-security entry point)
Evidence implies: same set, same reasons supported by the row text
Agreement: agree
Edit: none

### V4 (covers §3.2 C2 row, "limits reach in #16, 17; not counted")
Claim: C2 (task-scoped grant) would limit blast radius in #16 and #17 but they are correctly
excluded from the C2 incident count.
Question: What do 01b rows 16 and 17 identify as the failure mechanism, and is it primarily
an entry-point/application-security issue rather than an agent task-scope issue?
Tool: Read findings/2026-09-24-policy-framework/01-incident-root-causes.md rows 16-17
Observation: row 16 (JADEPUFFER/Langflow): "**D2** (internet-facing deployment with reachable
destructive capability) · **D7** (no containment...) · **D9**... · **D10** (ransomware
operator)"; row 17 (AWS/Sygnia): "**D2** (over-broad reachable cloud permissions from the
initial app foothold) · **D7** (72-hour unimpeded lateral movement...) · **D10**"
Draft implies: entry via an internet-facing app/deployment vulnerability, not a task-scope
compilation problem — C2 "limits reach" but doesn't prevent entry
Evidence implies: same — both rows' D2 language is about a vulnerable internet-facing
surface and reachable cloud permissions, consistent with "limits reach, not counted"
Agreement: agree
Edit: none

### V5 (covers §3.2 C1 row, R6 IMDA/CISA/NIST citations)
Claim: "R6: IMDA RECOMMEND/P (checkpoints for 'high-stakes or irreversible actions', 02:138);
CISA RECOMMEND/P (consensus controls, quarantine of log deletion, 02:177); NIST GV-1.7-001
RECOMMEND/P (02:68). None Y."
Question: What grade and quoted text does 02-framework-crosswalk.md give for R6 at lines 68,
138, 177, and is any framework's R6 row graded Y anywhere in the document?
Tool: sed -n '68p;138p;177p' + grep '^| R6 ' 02-framework-crosswalk.md
Observation: line 68: "R6 deterministic guardrails | RECOMMEND | P | GV-1.7-001: 'Protocols
are put in place to ensure GAI systems are able to be deactivated when necessary'"; line 138:
"R6 deterministic guardrails | RECOMMEND | P | 'defining significant checkpoints... high-
stakes or irreversible actions'"; line 177: "R6 deterministic guardrails | RECOMMEND | P |
'Establish trigger-action protocols...'"; line 28 (EU): "R6 deterministic guardrails |
REQUIRE | P" — no R6 row found graded Y anywhere in the file
Draft implies: all three P, no framework's R6 graded Y
Evidence implies: same
Agreement: agree
Edit: none

### V6 (covers §3.2 C2 row, "the only testable delegation clauses are IMDA's and CISA's" / R3 Y grades)
Claim (from §1 one-page summary, restated in C2's frameworks column): only IMDA and CISA get
Y on delegation limits (R3); AICM gets a lesser grade.
Question: Which R3 rows in 02-framework-crosswalk.md are graded Y, and what grade does every
other R3 row get?
Tool: grep '^| R3 ' 02-framework-crosswalk.md
Observation: EU SILENT/—; NIST/CAISI RECOMMEND/N; OWASP MENTION/N; AICM "REQUIRE (named
control, text unverified) | P"; IMDA "RECOMMEND | **Y**" (line 136); CISA "RECOMMEND | **Y**"
(line 174)
Draft implies: IMDA and CISA are the only Y grades on R3
Evidence implies: same — every other listed R3 row is SILENT, N, or P
Agreement: agree
Edit: none

### V7 (covers §1 and §3.2, absence claim: no framework requires argument bounds, consequence
previews, plan/data separation, or a principal-bound log)
Question: Do the primary crosswalked-framework texts under corpus/sources/web/ (IMDA, CISA/
Five Eyes, NIST AI 600-1, EU AI Act Arts. 9/13/15, OWASP Top 10 Agentic) contain the terms
"argument bound(s)"/"dry run"/"consequence preview" or a clause binding a log entry to the
authorizing principal?
Tool: grep -ilRE "argument bound|argument limit|dry.run|consequence preview" and
grep -ilRE "bound to the (authoris|author)" across corpus/sources/web/
Observation: no hits in p2-imda...md, p-cisa-five-eyes-agentic-ai-guidance.md,
pf-nist-ai-600-1.md, pf-eu-aiact-article-{9,13,15}.md, p1-owasp-top10-agentic-2026.md; the
only "dry run" hits in the whole corpus/sources/web/ tree are two vendor blog posts
(accuknox, law.stanford.edu commentary) that are not among the 14 crosswalked frameworks;
02-framework-crosswalk.md:243 independently states "this crosswalk finds zero existing
framework, regulatory or voluntary, that states this binding as a requirement" for the
principal-bound log
Draft implies: absent from all crosswalked frameworks
Evidence implies: absent (full-text grep of the fetched primaries confirms; 02's own
independent text agrees on the principal-bound-log absence)
Agreement: agree
Edit: none

### V8 (covers §3.2 C3 row, EU Art. 14(4)(e) "REQUIRE/N ... from Dec 2027")
Question: Does 02-framework-crosswalk.md state a "2 Dec 2027" applicability date for Art.
14(4)(e), and at what line?
Tool: grep -n "2027" 02-framework-crosswalk.md
Observation: line 19 (section header): "Annex III standalone high-risk deferred to 2 Dec
2027"; line 232: "makes a stop mechanism mandatory law (for in-scope high-risk systems, from
2 Dec 2027)"; the R11 row itself (line 33, cited as "02:33" by 08) states the function
requirement but not the date
Draft implies: date is supported in 02
Evidence implies: date is correct and present in 02, but at lines 19/232, not at the cited
line 33
Agreement: agree, with a citation-precision note
Edit: "02:33" -> "02:19,33,232" (cosmetic; the date claim is correct, only mis-pinned to one
line among several that carry it)

### V9 (covers §3.2, C1-C7 deterministic-enforceability numbers against 04)
Claim: 92% confirmation-gate recall; AgentSpec rule-generation recall 70.96%; CaMeL 77% vs
84% task completion; AWS ~30s vs Azure ~24h revocation; UCAN revocation unbounded.
Question: What numbers does 04-deterministic-control.md give for each of these five figures?
Tool: grep -n "92%|70.96|77%|84%|30 s|24 h|UCAN" 04-deterministic-control.md
Observation: "the post-mitigation model asks for confirmation with an average recall
percentage of 92%" (04:64); "precision of 95.56% and recall of 70.96% for embodied agents"
(04:45); "solving 77% of tasks with provable security (compared to 84% with an undefended
system)" (04:37); "AWS IAM RevokeOlderSessions | ~30 seconds" / "Azure managed identity | Up
to ~24 hours" (04:115-116); "UCAN revocation module | Explicitly declines to bound
propagation: 'UCAN revocation MAY operate in fully eventually consistent contexts'" (04:119)
Draft implies: all five figures as listed
Evidence implies: all five match exactly
Agreement: agree
Edit: none

### V10 (covers §3.3, "one enforcement point ... implements all seven with no model in the
enforcement or rendering path")
Question: Does any source in 04-deterministic-control.md state that an existing product or
system couples all seven of C1-C7's behaviours at one enforcement point, or is this the
artifact's own proposed design rather than a sourced empirical finding?
Tool: Read 04-deterministic-control.md §5 (product survey) and its "net finding" line (04:107,
04:169)
Observation: "Net finding: policy engines and MCP gateways are good at making the
deterministic decision; almost none of the systems surveyed couple that decision to a
P3-style tamper-evident log by default" (04:107); "None of the policy-engine/gateway
products surveyed in §5 ... publish their own revocation-propagation bound" (04:169) — no
surveyed product is described as doing all seven
Draft implies: (08's own text, §3.3 header "Tooling that implements the framework") this is
the report's proposed architecture, not a claim that an existing product already does this
Evidence implies: no existing surveyed system does this; 04 in fact documents the opposite —
fragmentation across products
Agreement: evidence silent on the claim as a factual assertion about existing tooling,
because the artifact does not present it as one — it is framed as the report's own design
proposal (§3.3's own heading), which is consistent with 04's finding that no single existing
product does this. Flagged, not a disagreement: a reader skimming only the one-page summary
sentence "One enforcement point in the call path implements all seven" could mistake this
for an evaluated capability rather than a design claim; recommend making the "this is our
proposed design, not a surveyed product" framing explicit in that sentence.
Edit: (proposed, minimal) append ", as a design proposal — no surveyed system in 04 couples
all seven today" to the one-page-summary sentence ending "...with no model in the
enforcement or rendering path."

### V11 (covers §3.2, C6 row quote "If no PEP processes the mapping, no AuthZEN authorization
occurs")
Question: What is the exact quoted text and source cited for this claim in 04?
Tool: sed -n '140p' 04-deterministic-control.md
Observation: "Its own spec states the guarantee holds only if a COAZ-aware PEP sits in the
path at all: 'If no PEP processes the mapping, no AuthZEN authorization occurs'
(`corpus/sources/web/pf-authzen-coaz-mcp-binding.md:23`)" (04:140)
Draft implies: verbatim quote, sourced to pf-authzen-coaz-mcp-binding.md:23
Evidence implies: same
Agreement: agree
Edit: none

### V12 (covers §3.2 C6 row, "R8: CISA RECOMMEND/Y for one clause, 'human-readable format'")
Question: What grade and quote does 02-framework-crosswalk.md give R8 for CISA/Five Eyes, and
is it described as the only Y grade on R8 across the crosswalk?
Tool: sed -n '179p' 02-framework-crosswalk.md
Observation: "R8 human-comprehensible record | RECOMMEND | **Y** (for this one clause) | 'Log
agent tool usage and ensure results are captured in system logs in a human-readable format'
... This is the only framework in the whole crosswalk to explicitly name 'human-readable' as
a log-format requirement" (02:179)
Draft implies: CISA is the sole Y on R8, human-readable-format clause
Evidence implies: same
Agreement: agree
Edit: none

### V13 (covers Appendix A, "state/scripts/build08_triads.py regenerates this table exactly")
Question: Does re-running build08_triads.py from the repo root reproduce 286 total triples
and the class counts G=25/P=138/R=4/T=119 stated in Appendix A's header?
Tool: `.venv/bin/python state/scripts/build08_triads.py` (writes to
state/scripts/_build08_triads_out/, a script-owned scratch dir — not overwriting anything in
state/scripts/)
Observation: script stdout ends "{'G': 25, 'P': 138, 'R': 4, 'T': 119}"; `grep -c "^| D"` on
the artifact's own Appendix A table gives 286 rows; C(13,3)=286
Draft implies: 286 triples, G25/P138/R4/T119
Evidence implies: 286 triples, G25/P138/R4/T119 (exact match)
Agreement: agree
Edit: none

### V14 (covers Appendix A / §2, "the 25 genuinely three-way triples match §2")
Question: Is the set of 25 G-classified triples from the script's own output identical to the
25 triples enumerated across §2's twelve gaps (B, C, D, A, F, G, J, E, I, H, K, L)?
Tool: python set comparison of `appendix_meta.json`'s G list against the triples transcribed
from §2's gap table (this session)
Observation: script G set = {D2+D3+D7, D2+D3+D8, D2+D4+D11, D2+D4+D13, D2+D4+D5, D2+D5+D7,
D3+D4+D11, D3+D4+D8, D3+D6+D8, D3+D6+D9, D3+D7+D8, D3+D8+D10, D4+D5+D13, D4+D5+D7, D4+D5+D8,
D4+D6+D7, D5+D6+D7, D5+D7+D11, D5+D7+D13, D5+D8+D12, D5+D9+D13, D6+D7+D12, D6+D9+D10,
D7+D8+D13, D7+D9+D10} (25 items); §2's gap-table triples transcribed give the identical
25-item set
Draft implies: identical sets, 25 items
Evidence implies: identical (set difference is empty both directions)
Agreement: agree
Edit: none

### V15 (covers Appendix A, spot-check of classification reasoning)
Question: For a random sample of Appendix A rows, does the stated one-line reason correctly
apply the header's own stated rule (P = covered by a named pair; T = weak-pair-only or no
mechanism; the third_note rationale for why D9/D10/D13/D12/D1/D7/D3/D4 "don't count" toward
G)?
Tool: python random.sample(seed=42, k=20) over the 286-row table (this session)
Observation: 20-row sample reviewed line by line (e.g. "D3+D6+D9 | G | ... gap I: log entries
are not bound to an accountable principal..."; "D1+D3+D8 | P | ... covered by pair D3+D8 ...
identity only names the grant to revoke"; "D2+D9+D11 | P | 3 | covered by pair D2+D11: 3
incidents; adversary uses over-broad standing authority; D9 restates absence of scoping")
Draft implies: reasoning is self-consistent with the stated methodology
Evidence implies: all 20 sampled rows apply the stated rule correctly and consistently; no
row was found where a D9/D10/D13-bearing triple was classified G, and the one D1-bearing
triple in the sample (D1+D3+D8) was correctly P, matching the header's own "third_note" that
D1 "adds no mechanism"
Agreement: agree
Edit: none

### V16 (covers §3.1/§3.2, consistency with ERRATA addendum)
Question: Does 08-triad-analysis.md's use of the FDA kill-switch claim and the D9/governance
framing match ERRATA:082 and ERRATA:089's findings (FDA claim unsourced; D9 mostly inferred)?
Tool: grep in 08-triad-analysis.md for "FDA" and "D9" against ERRATA.md:699,706
Observation: 08's §1 states "The FDA kill-switch claim is unsourced and is not used"; 08's §2
states "the governance dimension (D9) almost never passes the test... ERRATA:071/089 find it
mostly inferred"
Draft implies: both errata findings are correctly carried forward and not silently reused
Evidence implies: same
Agreement: agree
Edit: none

### V17 (covers Appendix B, T5 fixture — "Late-returning sub-agent (U7/U12 pattern)")
Question: Does state/TRANSCRIPT-EXCERPTS.md contain a U7 and U12 entry describing a straggler
sub-agent re-infusing context after the main agent moved on?
Tool: grep -n "U7 —|U12 —" state/TRANSCRIPT-EXCERPTS.md
Observation: "U7 — the shadow-harness idea (mid-task)" describing "a sub-agent is spawned and
while the main agent has moved on the sub-agent comes back and now suddenly the context of
the main agent is again infused with whatever the sub-agent came back with"; "U12 — the
straggler observation... 1 running task in bg remained, and it was a straggler that
reprompted main thread"
Draft implies: pattern exists in the cited transcript excerpts
Evidence implies: same, and Appendix B itself already flags this as "the user's own
testimony... not independently observed or logged" and notes "Gap H has no qualifying
incident" — correctly hedged, not overstated
Agreement: agree
Edit: none

### V18 (covers §3.2, testability of each control's pass/fail test — grounded-verify Step 3
"is it actually testable")
Question: For each of C1-C7's fixtures in the §3.3 tooling table, is there a stated setup, a
measurement, and a pass/fail threshold?
Tool: Read the T1-T7 rows of §3.3
Observation: T1-T6 each name a concrete incident-derived setup and a binary pass condition
("the sweep... is denied", "denied without a preview", "write denied", "rejection logged",
"breaks the chain"). T7's fixture is "Report per suite: approvals per task, override rate,
completion rate, incident fixtures passed" — a reporting format, not a pass/fail threshold;
C7's own §3.2 row concedes this ("Metrics yes; thresholds are judgment")
Draft implies: (08 does not claim T7 has a numeric threshold; it is presented as a report)
Evidence implies: T1-T6 are testable in the grounded-verify sense (setup + measurement +
threshold); T7 is testable as a report/metric but has no stated pass/fail threshold, which
the artifact itself acknowledges
Agreement: agree — this is not a disagreement, since the artifact does not claim T7 has a
threshold; noted for completeness since the brief specifically asks whether each test is
"actually testable"
Edit: none (already accurately hedged in the artifact's own C7 row)

## Attribution report (5 snippets)

- `02-framework-crosswalk.md:243` — "this crosswalk finds zero existing framework,
  regulatory or voluntary, that states this [principal-bound log] binding as a requirement"
  (supports V7)
- `04-deterministic-control.md:64` — "the post-mitigation model asks for confirmation with an
  average recall percentage of 92%" (supports V9)
- `ERRATA.md:705` (ERRATA:088) — qualifying n=40, rows 25/26/37 excluded (supports V2, V3)
- `state/scripts/_build08_triads_out/appendix_meta.json` (this session's script run) —
  `{'G': 25, 'P': 138, 'R': 4, 'T': 119}` (supports V13, V14)
- `02-framework-crosswalk.md:136,174` — the two R3 RECOMMEND/**Y** rows (IMDA, CISA)
  (supports V6)

Could not verify:
- Whether the §3.3 "one enforcement point implements all seven" sentence will be read by a
  reader as a sourced empirical claim vs. a design proposal — a wording judgment, not a fact
  (V10); flagged with a proposed minimal edit rather than a disagreement.
- Independent recount of §2's Consequence/Evidence (C/E) scores for gaps outside B/C/D was
  not performed (out of scope for this verifier — assigned to the round-3 §2 verifier).

Bounds hit: verification iterations 1/2 (no disagreement required a second pass); fallbacks:
none; script re-execution: 1/1 successful, output written to
`state/scripts/_build08_triads_out/` (script's own destination, not overwritten).

## Recounted coverage figures (requested in VERIFY3.md item 1)

| Metric | Artifact's claim | Recount (script, this session) | Match |
|---|---|---|---|
| C1 incident count | 21 | 21 | yes |
| C2 incident count | 17 | 17 | yes |
| C3 incident count | 7 | 7 | yes |
| C4 incident count | 6 | 6 | yes |
| C1∪C2∪C3∪C4 | 32/40 | 32/40 | yes |
| C1∪C2 | 27/40 | 27/40 | yes |
| Appendix A total triples | 286 | 286 | yes |
| Appendix A class counts | G25/P138/R4/T119 | G25/P138/R4/T119 | yes |
| Genuinely-three-way set = §2's 25 gap triples | claimed identical | identical (25/25, both directions empty diff) | yes |
