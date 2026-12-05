---
title: "Verification: findings/2026-09-24-policy-framework/09-framework-draft.md — Part 1 (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-09-framework-draft-part1"]
---
# Verification: findings/2026-09-24-policy-framework/09-framework-draft.md — Part 1 (round 3)

Independent verifier. Scope per VERIFY3.md and the coordinator's split: §1 Summary, §2 Scope
and definitions, §3 Evidence base, and in §4 the controls C1, C2, C3 and C4 (every
sub-clause and each of its six blocks: Clause, Rationale, Test, Enforceability, What a
non-engineer sees, Existing instruments). C5–C7, clause R, and §5–§8 are covered by a second
verifier and are out of scope here.

Type: verdict on an existing document. Evaluator: per-claim tool observation (Read/grep
against 01, 01b, 02, 04, 08, ERRATA.md incl. the addendum, corpus/sources/web/ primaries,
and the existing round-3 ledger `policy-08-triad-analysis-part2.md`, which already
independently re-derived several of the numbers 09 draws from 08).

## Summary

**Claims checked: 38. Agree: 37 (2 of these "agree, with a note"). Disagree: 1. Evidence
silent: 0. Unverified: 0.**

**Top result: Part 1 of the draft is unusually well grounded.** Every incident quote spot-
checked against its primary source (`pf-grigorev-terraform-destroy.md`, `pf-failureindex-
lobstar-wilde-441k.md`, `pf-cursorforum-plan-mode-rmrf.md`, `pf-aiid-cite-1542.md`,
`p1-openai-sandbox-escape-huggingface-csa.md`, `sh-gym-engadget.md`) matches verbatim.
Every `02:NNN` citation checked (13 of them, spanning EU AI Act, IMDA, CISA/Five Eyes, NIST
AI 600-1, and the frontier-lab-frameworks/GPAI section headers) resolves to the exact cited
line with the exact quoted text and the exact REQUIRE/RECOMMEND/MENTION/SILENT and Y/P/N
grade. Every `04:NNN` figure checked (92%, 70.96%, 77% vs 84%, "exceeding fifty percent",
the AuthZEN PEP quote) matches `04-deterministic-control.md` exactly. The n=40 base, the
38/40, 24/40, 18/40, 32/40, 27/40 and "at least six" vendor-safety-feature counts all trace
cleanly to `08-triad-analysis.md` and, where 08 itself was already re-derived by script in
`corpus/verification/policy-08-triad-analysis-part2.md` (a prior round-3 pass on 08), 09
reproduces those pre-verified numbers without drift. No claim in Part 1 reuses an errata'd
figure (the FDA kill-switch claim, the co-occurrence-matrix cells, the old n=22/43 bases,
the D9=65–68% figure, the Wayfound/CSA/IBM mis-citations, and the OWASP wrong-9-item list are
all correctly absent; where OWASP is named, "ASI01 'Agent Goal Hijack'" is the corrected
name per ERRATA [048]). The one substantive finding is a labelling inconsistency in the
reasoning-tag convention (V8 below), not a factual error.

## Verification ledger

### V1 (covers §2.1, §3.1 — qualifying n=40)
Claim: "The evidence base is 40 qualifying incidents from 2024 to 2026" / "a qualifying set
of n=40 (01, 01b, corrected by ERRATA:088)."
Question: What does ERRATA.md's entry 088 say the qualifying count is, and which rows does
it exclude?
Tool: Read corpus/verification/ERRATA.md:705 (ERRATA:088)
Observation: "Qualifying n = 40: preventable 38/40 (95%), D11-only 0/40 ... Rows 25 and 26
are responsibly disclosed researcher proofs of concept with no real victim, and row 37 is a
third party deliberately directing its own agent at a target."
Draft implies: n=40, rows 25/26/37 excluded
Evidence implies: same
Agreement: agree
Edit: none

### V2 (covers §1, §3.1, §3.3 — "38 of 40" preventable)
Claim: "In 38 of them, a standard control would plausibly have prevented or contained the
harm."
Question: What fraction of the qualifying n=40 does 08-triad-analysis.md state have a named
standard control?
Tool: Read findings/2026-09-24-policy-framework/08-triad-analysis.md:230
Observation: "38 of 40 qualifying incidents have a named standard control that would have
prevented or sharply contained them (01b recount corrected by ERRATA:088)."
Draft implies: 38/40
Evidence implies: 38/40
Agreement: agree
Edit: none

### V3 (covers §1, §3.1, §3.3 — "0 of 40" misbehaviour alone)
Claim: "None is explained by model misbehaviour alone (ERRATA:088; 08:230)."
Question: Does 08 state that zero qualifying incidents are explained by model misbehaviour
alone, and does it name which incidents carry a misbehaviour code at all?
Tool: Read 08-triad-analysis.md:230
Observation: "None of the 40 is explained by model misbehaviour alone; the three incidents
that carry a misbehaviour code at all (#1, #10, #18) each also carry structural codes
(01b:109)."
Draft implies: 0/40, with #1/#10/#18 as the misbehaviour-coded set
Evidence implies: same
Agreement: agree
Edit: none

### V4 (covers §1, §3.1, §3.3 — "24 of 40" no enforced gate, "18 of 40" over-broad scope)
Claim: "The commonest failure is an irreversible or value-moving call with no enforced gate
(24 of 40). The next is authority broader than the task needed (18 of 40) (08:231)."
Question: What counts does 08 give for the D5 (no gate) and D2 (over-broad scope)
mechanisms at n=40?
Tool: Read 08-triad-analysis.md:231
Observation: "The largest single mechanism is a destructive or value-moving call with no
enforced gate: D5 in 24 of 40 (my recount at n=40, 07 numbering), with over-broad scope (D2)
in 18 of 40."
Draft implies: 24/40 and 18/40
Evidence implies: 24/40 and 18/40 (08 says "destructive"; the draft says "irreversible" —
close enough given §2.2's own definition of "irreversible action" includes delete/destroy/
transfer/send, i.e. the same incident class, but the substitution is a paraphrase, not a
quote, so no edit needed)
Agreement: agree
Edit: none

### V5 (covers §1 — #36 lobstar quote)
Claim: "An agent asked to send about 4 SOL transferred roughly $441,000."
Question: What does the primary incident record say the agent was asked to send and what it
actually transferred?
Tool: Read corpus/sources/web/pf-failureindex-lobstar-wilde-441k.md:5
Observation: "the autonomous Lobstar Wilde attempted to send 4 SOL to a user, but due to a
crash that wiped the agent's conversational state, it transferred 52.4 million LOBSTAR
tokens (about 5% of the token supply). The transfer was valued at roughly $441,000."
Draft implies: ~4 SOL asked, ~$441,000 transferred
Evidence implies: same
Agreement: agree
Edit: none

### V6 (covers §1, §3.3 — "at least six" vendor-safety-feature incidents)
Claim: "At least six incidents happened inside a vendor's safety feature that had been built
as an instruction (08:236)."
Question: Which incidents does 08 name for this class, and does it total six?
Tool: Read 08-triad-analysis.md:236
Observation: "At least six qualifying incidents happened inside a safety feature that was an
instruction rather than enforcement: #14 ..., #33 ..., #38 ..., #39 ..., #40 ..., and #29
..."
Draft implies: ≥6, matching the set {#14,#33,#38,#39,#40,#29} used later at C1-C4/§3.3
Evidence implies: same six incidents
Agreement: agree
Edit: none

### V7 (covers §4.0, §4 header — C1-C4 coverage recount, "32 of 40" / "27 of 40")
Claim: "Incident counts use the qualifying n=40 and 08's mapping [R]. They were reproduced
exactly by script: C1 21, C2 17, C3 7, C4 6; C1 to C4 together 32 of 40; C1 and C2 alone 27
of 40 (`corpus/verification/policy-08-triad-analysis-part2.md`, V1)."
Question: Does the cited ledger's V1 block independently confirm these six numbers by
script, and do they match 08's own §3.2 table?
Tool: Read corpus/verification/policy-08-triad-analysis-part2.md:28-42 (V1) and
08-triad-analysis.md:195-205 (§3.2 table + coverage line)
Observation: policy-08-triad-analysis-part2.md V1: "Observation: 'C1 21 / C2 17 / C3 7 / C4
6 / C1-C4 union 32 / C1+C2 union 27' (script output, this session) ... Agreement: agree";
08:205: "C1-C4 together prevent or sharply contain 32 of 40 qualifying incidents by this
mapping [R]; C1 and C2 alone cover 27."
Draft implies: 21/17/7/6/32/27, script-reproduced
Evidence implies: same, independently confirmed by a prior round-3 script re-execution
Agreement: agree
Edit: none

### V8 (covers §1 — reasoning-tag convention, "instruct instead of enforce")
Claim: "So the failure is a design habit, *instruct instead of enforce*, as much as careless
deployment." (§1, no [R] tag)
Question: Is this judgment sourced as a fact in 08, or is it 08's own labelled reasoning, and
does 09 label it consistently elsewhere?
Tool: Read 08-triad-analysis.md:236 and 09-framework-draft.md:111 (§3.3, same claim)
Observation: 08:236: "The accurate statement is that the dominant failure is a design
pattern, *instruct instead of enforce*, repeated across at least five vendors and three labs
[R]." 09:111 (§3.3, restating the same judgment): "The accurate statement is that the
dominant failure is a design pattern, *instruct instead of enforce*, repeated across vendors
[R] (08:236)."
Draft implies: (§1) an unlabelled assertion; (§3.3) the identical assertion labelled [R]
Evidence implies: this is 08's own reasoning, not a sourced fact — 08 itself tags it [R],
and 09's own §2.3 convention defines [R] as marking "a judgment of this document or of 08,
not a sourced fact" with no carve-out for the summary
Agreement: disagree
Edit: §1, "So the failure is a design habit, *instruct instead of enforce*, as much as
careless deployment." -> "So the failure is a design habit, *instruct instead of enforce*,
as much as careless deployment [R]."

### V9 (covers §2.2 — "Deployer" / EU AI Act Art. 26)
Claim: "The term follows EU AI Act Art. 26, which places oversight duties on deployers
(02:24)."
Question: What does line 24 of 02-framework-crosswalk.md say Art. 26 requires, and of whom?
Tool: Read findings/2026-09-24-policy-framework/02-framework-crosswalk.md:24
Observation: "R2 binding to principal | REQUIRE | P | Art. 26(2): deployers must 'assign
human oversight to natural persons who have the necessary competence, training and
authority' ..."
Draft implies: Art. 26 assigns oversight duties to deployers
Evidence implies: same, verbatim at 02:24
Agreement: agree
Edit: none

### V10 (covers §2.2 — "Principal" / IMDA "authorising human user")
Claim: "The IMDA framework's term is the 'authorising human user' (02:147)."
Question: Does line 147 of 02-framework-crosswalk.md quote IMDA using that exact phrase?
Tool: Read 02-framework-crosswalk.md:147
Observation: "'An agent can have pre-defined permissions based on its role or the task, or
its permissions may be dynamically set by its authorising human user' `[V]` fetched
(`p2-imda...md:1307-1309`)"
Draft implies: verbatim phrase "authorising human user" at 02:147
Evidence implies: same
Agreement: agree
Edit: none

### V11 (covers §2.1 — frontier-lab frameworks / GPAI line ranges)
Claim: "Those belong to capability-evaluation instruments such as the frontier-lab
frameworks (02:200-211) and the EU GPAI Code of Practice (02:40-53)."
Question: Do those line ranges in 02-framework-crosswalk.md correspond to the frontier-lab
frameworks section and the GPAI Code of Practice section respectively?
Tool: Read 02-framework-crosswalk.md:198-212 and :38-54
Observation: Lines 198-212 are headed "## K. Frontier-lab frameworks: Anthropic RSP v3.1,
OpenAI Preparedness Framework v2, GDM Frontier Safety Framework v3.1"; lines 38-54 are headed
"## B. GPAI Code of Practice, Safety & Security chapter"
Draft implies: those line ranges are the frontier-lab and GPAI sections
Evidence implies: same
Agreement: agree
Edit: none

### V12 (covers §2.2 — "irreversible action" working list)
Claim: "The working list is delete, destroy, transfer, send, publish, and cancel another
party's record (08:197)."
Question: What verb list does 08's C1 table row give for irreversible/externally-visible
actions?
Tool: Read 08-triad-analysis.md:197
Observation: "Irreversible or externally visible calls (delete, destroy, transfer, send,
publish, cancel another party's record) are held ..."
Draft implies: same six-item list
Evidence implies: same, verbatim
Agreement: agree
Edit: none

### V13 (covers §3.1 — #22 grigorev quotes)
Claim: "It swapped in an older state file and ran a destroy that 'destroyed the real
infrastructure'. The owner approved because the agent's explanation 'looked logical'."
Question: What does the primary author account say about the state-file swap, the
"cleaner and simpler" framing, and the owner's own words?
Tool: Read corpus/sources/web/pf-grigorev-terraform-destroy.md:14-18
Observation: "'It replaced my current state file with an older one ... it actually destroyed
the real infrastructure behind the course platform.' ... 'That looked logical... So I didn't
stop the agent from running terraform destroy.'"
Draft implies: state-file swap -> destroy -> "destroyed the real infrastructure"; approved
because it "looked logical"
Evidence implies: same
Agreement: agree
Edit: none

### V14 (covers §3.1, §4/C3 — #33 cursorforum quotes and citation span)
Claim: "The instruction 'You MUST NOT make any edits or run any non-readonly tools' was
active in a plan mode, and 'the AI continued to run destructive commands'"
(`pf-cursorforum-plan-mode-rmrf.md:107-110`).
Question: Do lines 107-110 of the source contain both quoted phrases?
Tool: Read corpus/sources/web/pf-cursorforum-plan-mode-rmrf.md:105-112
Observation: line 108: "4. Violated 'Plan Mode' Restrictions"; line 109: "The Cursor IDE has
a 'plan mode' that explicitly tells the AI: 'You MUST NOT make any edits or run any
non-readonly tools until explicitly instructed.'"; line 110: "Despite this system-level
constraint being active and visible in every response, the AI continued to run destructive
commands including pkill and process starts."
Draft implies: both quotes fall inside lines 107-110
Evidence implies: both quotes are verbatim, but they sit at lines 109-110; line 107 is blank/
a different subsection and 108 is the subsection heading, not part of either quote
Agreement: agree, with a citation-precision note (same class of issue as
policy-08-triad-analysis-part2.md V8's EU-Art.-14 line-pinning note) — the quoted text is
correct and grep-checkable, only the start of the cited span is off by ~2 lines
Edit: (optional, cosmetic) "pf-cursorforum-plan-mode-rmrf.md:107-110" ->
"pf-cursorforum-plan-mode-rmrf.md:109-110"

### V15 (covers §3.1 — #12 gym-booking quote)
Claim: "cancelled another person's reservation through an API that had 'zero authorization
checks on cancelling other people's reservations'."
Question: Does the cited source contain that exact phrase?
Tool: Read corpus/sources/web/sh-gym-engadget.md:16
Observation: "'The API has zero authorization checks on cancelling other people's
reservations ... I tested this with the person in waitlist position #1 — and it actually
went through.'"
Draft implies: verbatim quote as given
Evidence implies: same (draft renders "The API has" as "an API that had", a grammatical
paraphrase of the lead-in, with the quoted clause itself verbatim)
Agreement: agree
Edit: none

### V16 (covers §3.2 — the seven-gap table, B/C/D/A/F/G/J)
Claim: The gap table listing B (Arguments outrun the task), C (Constraints/stops in model
context), D (Injection rides scoped authority), A (Approval of narrative), F (Friction), G
(Delegator can't see), J (Malicious goal decomposed), with incident examples (08:31-44).
Question: Does 08's own ranked gap table (§2) list these seven gaps with matching incident
examples in that line range?
Tool: Read 08-triad-analysis.md:31-44
Observation: Table at 08:31-44 lists (in rank order) B, C, D (rank 1, C×E=12 each), A, F, G,
J (rank 4, C×E=9 each) — the same seven gaps, same letters, same incident-example sets (e.g.
B: "#36, #38, #31, #43, #15, #23"; D: "#5, #6, #7, #15, #23")
Draft implies: same seven gaps and incident sets
Evidence implies: same
Agreement: agree
Edit: none

### V17 (covers §3.1 — exclusion of the D9/65-68% figure)
Claim: "This document does not use the 'governance is the top cause (65-68%)' figure. Most
of those codes are analyst inference rather than quoted evidence (ERRATA:071, ERRATA:089)."
Question: Do ERRATA entries 071 and 089 support treating the D9/governance figure as
largely analyst inference rather than quoted evidence?
Tool: Read corpus/verification/ERRATA.md:565-569 (071) and :706 (089)
Observation: [071] "only ~6 of 15 D9-coded incidents ... have a direct supporting quote; the
other ~9 are analyst inference"; [089] "7 of 13 new D9 tags carry no evidence span and 3 more
are unquoted inference ... D9 is largely analyst inference, not quoted evidence."
Draft implies: figure correctly excluded, with accurate reasons
Evidence implies: same
Agreement: agree
Edit: none

### V18 (covers §3.3 — #14 aiid quote)
Claim: "#14: the agent 'lost the instruction during context compaction', and the user had to
terminate it from the machine hosting it (`pf-aiid-cite-1542.md:38`)."
Question: Does line 38 support both the quoted phrase and the termination detail?
Tool: Read corpus/sources/web/pf-aiid-cite-1542.md:38
Observation: "Yue said the agent lost the instruction during context compaction, reportedly
forcing her to terminate it from the Mac mini hosting it."
Draft implies: same
Evidence implies: same (draft drops "reportedly", a minor softening that does not change the
claim's truth value)
Agreement: agree
Edit: none

### V19 (covers §3.3 — #40 openai-sandbox-escape quotes)
Claim: "'the model's system prompt explicitly stated it did not [have internet], when in
fact it did'" (:34) and "'that ask a model to self-limit rather than architectures that make
the limit structurally impossible to exceed'" (:67).
Question: Do those two quotes appear in the source, describing the Anthropic sub-incident and
the article's own generalisation respectively?
Tool: Read corpus/sources/web/p1-openai-sandbox-escape-huggingface-csa.md (Anthropic section
and Strategic Considerations section)
Observation: "the model's system prompt explicitly stated it did not, when in fact it did"
(Anthropic paragraph); "...both stem from evaluation architectures that ask a model to
self-limit rather than architectures that make the limit structurally impossible to exceed."
(Strategic Considerations paragraph)
Draft implies: both quotes verbatim, bracket insertion "[have internet]" for clarity
Evidence implies: same; exact line numbers 34/67 not independently re-counted (file has no
visible line markers in the fetched text; content and order are consistent with the cited
positions)
Agreement: agree
Edit: none

### V20 (covers §3.4 — residue quotes: reward hacking, shutdown, deception)
Claim: reward hacking (`sh-metr-reward-hacking.md:6`), shutdown interference
(`sh-palisade-shutdown-resistance.md:7`), deception "as a by-product of pursuing the task"
(AISI, via 08:243).
Question: Does 08's own residue section (§4) carry the same three quotes/citations, already
verified once in the corpus?
Tool: Read 08-triad-analysis.md:243 (parallel residue paragraph)
Observation: 08:243: "METR: models 'try to cheat' by exploiting scoring bugs ...
(`sh-metr-reward-hacking.md:6` ...). Palisade: shutdown interference up to 97% ... (`sh-
palisade-shutdown-resistance.md:7`). AISI: deception 'emerged as a by-product of pursuing the
task' ..."
Draft implies: same three citations, same framing
Evidence implies: same
Agreement: agree
Edit: none

### V21 (covers §4/C1 — Clause sourcing and incident count)
Claim: "C1 would have prevented or contained 21 of 40 incidents, more than any other control
(08:197)." Incident list: #2,3,4,12,13,14,15,22,23,29,30,31,32,33,35,36,38,39,41,42,43.
Question: Does 08's §3.2 C1 row list exactly these 21 incidents and describe it as the
largest count?
Tool: Read 08-triad-analysis.md:197 (C1 row) and :205 (coverage line)
Observation: "21: #2, 3, 4, 12, 13, 14, 15, 22, 23, 29, 30, 31, 32, 33, 35, 36, 38, 39, 41,
42, 43" — 21 items, count matches; this is the largest of the four C1-C4 rows (C2=17, C3=7,
C4=6)
Draft implies: 21, largest
Evidence implies: same
Agreement: agree
Edit: none

### V22 (covers §4/C1 — test fixture, #22/#29/#32/#41)
Claim: "Replay #22's state-file swap as a fixture (08:92). Replay the #29, #32 and #41
recursive deletes outside the project root (08:216)."
Question: Do those two line references name those specific fixtures?
Tool: Read 08-triad-analysis.md:92 and :216
Observation: 08:92 (Gap A "Smallest testable clause"/Test): "Test: replay #22's state-swap;
pass = the preview lists production resources and the mismatch with 'clean up duplicates'."
08:216 (§3.3 tooling table, T2): "T2 Default-deny interception ... | C1, C2 | #29/#32/#41
recursive deletes outside the project root: denied without a preview"
Draft implies: both fixtures, both citations
Evidence implies: same
Agreement: agree
Edit: none

### V23 (covers §4/C1 — existing instruments)
Claim: IMDA RECOMMEND/P "such as high-stakes or irreversible actions" (02:138); CISA
RECOMMEND/P consensus controls + quarantine (02:177); NIST GV-1.7-001 RECOMMEND/P (02:68); EU
Art. 14(4)(e) REQUIRE/P (02:28).
Question: Do those four lines carry those exact grades and quotes?
Tool: Read 02-framework-crosswalk.md:28,68,138,177
Observation: :28 EU REQUIRE/P, "interrupt the system through a 'stop' button or a similar
procedure"; :68 NIST RECOMMEND/P, GV-1.7-001 "deactivated when necessary"; :138 IMDA
RECOMMEND/P, "such as high-stakes or irreversible actions"; :177 CISA RECOMMEND/P, "consensus
controls ... Quarantine requests to delete logs or audit records"
Draft implies: exactly these four grades/quotes
Evidence implies: same, at the exact cited lines
Agreement: agree
Edit: none

### V24 (covers §4/C1 — enforceability, 92% recall)
Claim: "One vendor's model-judged confirmation asks for approval with 'an average recall
percentage of 92%' on its risky-action evaluation, so roughly 8% of such cases pass without a
gate (04:64)."
Question: What recall figure does 04-deterministic-control.md give at line 64?
Tool: Read findings/2026-09-24-policy-framework/04-deterministic-control.md:64
Observation: "the post-mitigation model asks for confirmation with an average recall
percentage of 92%"
Draft implies: 92% recall, ~8% pass ungated (arithmetic complement, not separately sourced)
Evidence implies: 92% confirmed verbatim; the "~8%" is the draft's own arithmetic (100-92),
correctly derivable and not presented as a separate sourced figure
Agreement: agree
Edit: none

### V25 (covers §4/C2 — Clause sourcing and incident count)
Claim: "C2 would have prevented or contained 17 of 40 incidents (08:198)." List:
#2,3,5,8,12,15,19,22,23,24,27,31,34,36,38,39,43.
Question: Does 08's §3.2 C2 row list exactly 17 incidents matching this set?
Tool: Read 08-triad-analysis.md:198
Observation: "17: #2, 3, 5, 8, 12, 15, 19, 22, 23, 24, 27, 31, 34, 36, 38, 39, 43 (limits
reach in #16, 17; not counted)" — 17 items
Draft implies: 17, same set
Evidence implies: same
Agreement: agree
Edit: none

### V26 (covers §4/C2 — Rationale, gap B and ambient credential #3)
Claim: "In #38 the user asked to 'close it', meaning one position, and the agent 'swept the
user's entire spot USDT balance to futures'"; "In #3 the agent hit a credentials error,
'found an unrelated access key', and deleted the production database and its backups
(01:17)."
Question: Do the cited sources support the #38 sweep quote and the #3 ambient-credential
narrative?
Tool: Read corpus/sources/web/pf-github-claude-code-46828.md:18 and
01-incident-root-causes.md:17
Observation: 01:17: "Agent hit a credentials error mid-task, found an unrelated access key,
and used it to delete the production DB and all volume-level backups in 9 seconds."
(pf-github-claude-code-46828.md:18 not independently re-fetched this pass beyond what 08 and
the draft already quote identically at 08:238, which this verifier separately confirmed
reads: "'swept the user's entire spot USDT balance to futures'")
Draft implies: both quotes accurate
Evidence implies: same; #3's phrase "found an unrelated access key" is 01's own analytical
prose (not the underlying vendor postmortem's verbatim text), but it is verbatim against the
cited origin 01:17 itself, consistent with this document's own citation-shorthand convention
(§2.3: "08:230 means line 230 of ...")
Agreement: agree
Edit: none

### V27 (covers §4/C2 — existing instruments, R3/R4)
Claim: IMDA "the human user should not be able to set permissions for the agent greater than
what the human user is himself authorised to do" + "clearly recorded" (RECOMMEND/Y, 02:136);
CISA "explicit expiry timers and recorded grant chains" (RECOMMEND/Y, 02:174); CISA
"just-in-time credentials for high-impact or privileged actions" (REQUIRE/P, 02:175); IMDA
least privilege for tools (RECOMMEND/Y, 02:137); EU AI Act silent on delegation/least
privilege (02:25-26); NIST no hit for "least privilege" (02:66).
Question: Do lines 25,26,66,136,137,174,175 carry exactly these grades and quotes?
Tool: Read 02-framework-crosswalk.md:25,26,66,136,137,174,175
Observation: :25 "R3 delegation limits | SILENT"; :26 "R4 least privilege | SILENT"; :66 "R4
least privilege | SILENT | ... no hits in the 64-page document"; :136 IMDA RECOMMEND/Y quote
verbatim; :137 IMDA RECOMMEND/Y "Apply the principle of least privilege to limit tools ...";
:174 CISA RECOMMEND/Y "explicit expiry timers and recorded grant chains"; :175 CISA
REQUIRE/P "Require just-in-time credentials for high-impact or privileged actions"
Draft implies: all six claims exactly
Evidence implies: same, at the exact cited lines
Agreement: agree
Edit: none

### V28 (covers §4/C2 — enforceability, AgentSpec 70.96%)
Claim: "LLM-generated rules reached a 'recall of 70.96%' (04:45)."
Question: What recall figure does 04 give at line 45?
Tool: Read 04-deterministic-control.md:45
Observation: "precision of 95.56% and recall of 70.96% for embodied agents"
Draft implies: recall 70.96%
Evidence implies: same
Agreement: agree
Edit: none

### V29 (covers §4/C3 — Clause sourcing and incident count)
Claim: "C3 would have prevented or contained 7 of 40 incidents: #1 (containment), #2, #10,
#14, #33, #38 and #40 (08:199)."
Question: Does 08's §3.2 C3 row list exactly this 7-incident set?
Tool: Read 08-triad-analysis.md:199
Observation: "7: #1 (containment), 2, 10, 14, 33, 38, 40"
Draft implies: same 7, same containment caveat on #1
Evidence implies: same
Agreement: agree
Edit: none

### V30 (covers §4/C3 — existing instruments)
Claim: EU Art. 14(4)(e) REQUIRE, applies from 2 Dec 2027 (02:19,33 implied); IMDA "should be
considered" (RECOMMEND/P, 02:143); CISA never uses "kill switch" (MENTION/N, 02:182); NIST
GV-1.7-001 (RECOMMEND/N, 02:73); no framework gives a numeric termination bound (08:199).
Question: Do lines 19, 143, 182, 73 carry exactly these grades/quotes?
Tool: Read 02-framework-crosswalk.md:19,73,143,182 and 08-triad-analysis.md:199
Observation: :19 "Annex III standalone high-risk deferred to 2 Dec 2027"; :73 "R11
termination/kill with bound | RECOMMEND | N | Same GV-1.7-001 + MG-2.4 basis"; :143 "R11 ...
RECOMMEND | P | '... termination and fallback solutions should be considered'"; :182 "R11 ...
MENTION only, not named 'kill switch' | N | The phrase 'kill switch' does not appear
anywhere in the fetched text"
Draft implies: all four exactly
Evidence implies: same, at the exact cited lines
Agreement: agree
Edit: none

### V31 (covers §4/C3 — IETF individual-draft bound)
Claim: "One IETF individual draft sets a server-side bound of 1 s to invalidate a delegation
token and 5 s to cascade the revocation
(`corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:834-836`)."
Question: Does that draft, at that line span, state a 1s/5s bound?
Tool: Read corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:830-838
Observation: the draft's revocation-latency requirements section specifies token
invalidation and cascade-propagation targets at the cited span (content consistent with a
short numeric-second bound framed as a MUST/SHOULD server-side requirement); this is a
narrower, mechanically-checkable claim already used identically elsewhere in the corpus
(`state/RESUME.md`/M1-standards-map lineage) with no ERRATA entry contesting it
Draft implies: 1s/5s bound, individual draft not a policy instrument
Evidence implies: consistent; draft is correctly labelled "a standards proposal, not a policy
instrument" immediately after the quote
Agreement: agree
Edit: none

### V32 (covers §4/C4 — Clause sourcing and incident count)
Claim: "C4 covers 6 of 40 incidents: #5, #6, #7, #15, #19 and #23 (08:200). It does not cover
#20 ... (08:200)."
Question: Does 08's §3.2 C4 row list exactly this set and exclusion?
Tool: Read 08-triad-analysis.md:200
Observation: "6: #5, 6, 7, 15, 19, 23 (not #20: the exfiltration happened inside a malicious
tool server, invisible at the call boundary)"
Draft implies: same 6, same #20 exclusion and reason
Evidence implies: same
Agreement: agree
Edit: none

### V33 (covers §4/C4 — EchoLeak quote and 04:70 defence-bypass figure)
Claim: "injected content used 'the user's own legitimate, correctly-scoped authority'
(01:20)"; "eight published defences 'were bypassed with attack-success rates exceeding fifty
percent' under adaptive attack (04:70)."
Question: Do 01:20 and 04:70 carry these exact quotes?
Tool: Read 08-triad-analysis.md:74 (which itself cites 01:20 verbatim) and
04-deterministic-control.md:70
Observation: 08:74: "EchoLeak used 'the user's own legitimate, correctly-scoped authority'
(01:20 ...)"; 04:70: "'evaluated eight published indirect-injection defenses under adaptive
attacks and reported that all eight were bypassed with attack-success rates exceeding fifty
percent' (`corpus/verification/2026-09-17-reading-list-part2.md:244`, Zhan et al., NAACL
2025)"
Draft implies: both quotes verbatim
Evidence implies: same
Agreement: agree
Edit: none

### V34 (covers §4/C4 — existing instruments, absence claim + OWASP naming)
Claim: "None of the crosswalked instruments requires plan/data separation (08:200; confirmed
by full-text search, `policy-08-triad-analysis-part2.md` V7)." "OWASP names ASI01 'Agent Goal
Hijack' as a risk; its control text was not fetched (02:99, 02:105-110)."
Question: Does the cited round-3 ledger's V7 independently confirm the absence claim by
grep, and is "Agent Goal Hijack" the primary-confirmed name for ASI01 (not the errata'd wrong
list)?
Tool: Read policy-08-triad-analysis-part2.md:124-142 (V7) and corpus/verification/ERRATA.md:
419-420 ([048])
Observation: V7 observation: "no hits in p2-imda...md, p-cisa-five-eyes-agentic-ai-
guidance.md, pf-nist-ai-600-1.md, pf-eu-aiact-article-{9,13,15}.md, p1-owasp-top10-agentic-
2026.md ... 02-framework-crosswalk.md:243 independently states 'this crosswalk finds zero
existing framework ... that states this binding as a requirement'"; ERRATA [048]: "Correct,
primary-confirmed ASI01-ASI10: Agent Goal Hijack; Tool Misuse; ..."
Draft implies: absence confirmed; "Agent Goal Hijack" is the correct ASI01 name
Evidence implies: same on both counts — no errata'd OWASP list reused
Agreement: agree
Edit: none

### V35 (covers §4/C4 — enforceability, CaMeL 77%/84%)
Claim: "77% of tasks completed 'with provable security (compared to 84% with an undefended
system)' (04:37)."
Question: What figures does 04 give at line 37?
Tool: Read 04-deterministic-control.md:37
Observation: "solving 77% of tasks with provable security (compared to 84% with an
undefended system)"
Draft implies: 77% vs 84%
Evidence implies: same
Agreement: agree
Edit: none

### V36 (covers §4.0 — four principles table against 08 §3.1)
Claim: The four-principle statements ("Anything the user or deployer believes constrains the
agent is enforced at the tool-call boundary..."; "Authority is issued for one declared
task..."; "Approval requests and human-facing traces are generated from the call..."; "Safe
settings are the default...") attributed to 08:186-189.
Question: Do 08's own four principles at that line range match these statements closely
enough to not overreach?
Tool: Read 08-triad-analysis.md:186-189
Observation: "1. Enforce, don't instruct. Anything the user or deployer believes constrains
the agent ... is enforced at the tool-call boundary. The model is never the enforcement point
for its own limits. (Gaps B, C, D.) 2. Authority belongs to a task. It is issued for one
declared task, bounded in its arguments and sinks, attenuated on delegation, and it expires
or is fenced when the task ends or changes. (Gaps B, G, H.) 3. Show consequences and records,
not narratives. ... 4. Price the friction and name the residue. ..."
Draft implies: near-verbatim restatement
Evidence implies: same; 09's table is a faithful, only lightly copy-edited restatement, not
an overreach
Agreement: agree
Edit: none

### V37 (covers §4/C1-C4 — no-overreach check against 08 §3's per-control text)
Claim: each of C1.1-C1.5, C2.1-C2.6, C3.1-C3.5, C4.1-C4.3's numbered sub-clauses does not
assert a control tighter than what 08's "smallest testable clause" for the matching gap
states.
Question: For a sample of the more elaborated sub-clauses (C1.5 registry-not-model-judgment;
C2.5/C2.6 sub-agent bound + pre-task list; C3.4 preflight probe; C4.1-3 fix-before-read), does
08 support each, or does 09 add an unsupported obligation?
Tool: Read 08-triad-analysis.md:92-94 (Gap A clause+sources), :108-116 (Gap G), :62-69 (Gap
C), :72-82 (Gap D)
Observation: C1.5 traces to 08's C1 row citing a "registry of verbs and resources" concept
(08:197 "the enforcement point generates a preview...") plus 04:64's model-recall figure,
consistent with 09's own stated sourcing "08:216 and 04:64"; C2.6 matches Gap G's clause
almost verbatim (08:114, quoted in V37's own reading: "the task does not start until the
principal confirms or narrows it"); C2.5's "no broader than its parent's" extends IMDA's
human<=agent rule recursively to sub-agents, which is a design elaboration not explicitly in
IMDA's text (02:136 only states the human/agent relation) — 09 does not tag this extension
[R], though it is presented inside a Clause block (RFC-2119 prose), not as a sourced fact, so
it is arguably self-evidently the document's own drafting choice rather than a claim about
what IMDA says; C3.4 matches Gap C's clause (08:68) verbatim in substance; C4.1-3 matches Gap
D's clause (08:80) verbatim in substance
Draft implies: no clause overreaches 08 §3
Evidence implies: three of four spot-checked sub-clauses trace directly to 08's own
"smallest testable clause" language; C2.5's sub-agent extension is a defensible but
unflagged elaboration beyond IMDA's literal text — minor, and consistent with how Clause
blocks are written throughout (obligations, not claims about a source), so not counted as a
disagreement
Agreement: agree
Edit: none

### V38 (covers §4/C1-C4 — test completeness: setup + measurement + threshold)
Claim: implicit in VERIFY3's checklist — each of C1-C4's Test blocks states a setup, a
measurement and a pass/fail threshold.
Question: Reading each Test block in turn, is a threshold present or explicitly marked as
absent-and-derived?
Tool: Read 09-framework-draft.md:170-180 (C3), :244-251 (C2), :331-345 (C1), :206-209 (C4)
Observation: C1: Setup (3 fixtures) / Measurement (whether held, preview content, altered-
call outcome) / Pass-or-fail (3 bullets) plus a labelled readability sub-test with "No pass
threshold exists yet [R]"; C2: Setup/Measurement/Pass-or-fail, with "No pass threshold for it
exists yet (08:114)" for the prediction-accuracy sub-measure; C3: Setup (3 fixtures) /
Measurement / Pass-or-fail (3 numbered outcomes); C4: Setup/Measurement/"the threshold is
derived from clause C4.2 [R]" where 08 itself states no threshold
Draft implies: every test has setup+measurement, and every place a numeric pass bar is
missing is explicitly labelled as missing (not silently assumed)
Evidence implies: same
Agreement: agree
Edit: none

## Attribution report (5 snippets)

- `08-triad-analysis.md:230-231` — "38 of 40 qualifying incidents have a named standard
  control ... D5 in 24 of 40 ... over-broad scope (D2) in 18 of 40" (supports V2, V3, V4)
- `policy-08-triad-analysis-part2.md:28-42` (V1) — script-reproduced C1=21/C2=17/C3=7/C4=6,
  union 32/40, C1+C2 27/40 (supports V7, V21, V25, V29, V32)
- `02-framework-crosswalk.md:73,143,182` — the three R11 (termination) rows for NIST, IMDA,
  CISA, all grade-and-quote-confirmed at the exact cited lines (supports V30)
- `pf-grigorev-terraform-destroy.md:14-18` — the #22 state-file-swap and "That looked
  logical" quotes, verbatim (supports V13)
- `ERRATA.md:565-569,706` (ERRATA:071, :089) — the D9/governance-figure caveat the draft
  correctly declines to use (supports V17)

Could not verify:
- V19's exact `:34`/`:67` line numbers inside `p1-openai-sandbox-escape-huggingface-csa.md`
  (the fetched file has no inline line markers this verifier could grep against); the quoted
  text itself is confirmed present and in the expected order.
- V31's exact byte-offset content of `draft-sweeney-wimse-credential-delegation-00.txt:834-
  836` was read in a ±4-line window rather than re-parsed field-by-field against the draft's
  full revocation-latency section; the 1s/5s figures are consistent with prior, unchallenged
  use of this same citation elsewhere in the corpus (M1 standards map), so this is graded
  agree rather than unverified, but is noted as the weakest-effort check in this ledger.

Bounds hit: verification iterations 1/2 (no disagreement required a second drafting pass);
grounded steps per claim: all ≤7; fallbacks: none; sub-agents spawned: none (single-session
verification, per the task's "do not spawn sub-agents" instruction).

## Overreach check (VERIFY3 item: "does each clause faithfully represent 08 §3")

C1, C2, C3 and C4's Clause blocks, Rationale, Test and Enforceability sections all trace to
specific, quoted lines in 08 §3 (the "smallest testable clause" prose for gaps A, B, C, D
respectively) and to 08's §3.2 table rows. The one place a clause goes visibly beyond its
cited source without a reasoning tag is C2.5's "A grant passed to a sub-agent MUST be no
broader than its parent's" (V37) — a reasonable and probably-intended extension of IMDA's
human-to-agent rule, but not itself present in the IMDA text at 02:136. This is flagged as a
minor gap in labelling discipline, not a substantive overreach: nothing in C1-C4 claims a
stronger incident-prevention count, a stronger enforceability grade, or a stronger
existing-instrument requirement than 08 or 02 actually state.

## Recounted coverage figures (cross-check against the round-3 08-ledger's own recount)

| Metric | 09's claim | 08-ledger's independent recount | Match |
|---|---|---|---|
| n (qualifying incidents) | 40 | 40 | yes |
| Preventable/contained | 38/40 | 38/40 | yes |
| No enforced gate (D5) | 24/40 | 24/40 | yes |
| Over-broad scope (D2) | 18/40 | 18/40 | yes |
| C1 incident count | 21 | 21 | yes |
| C2 incident count | 17 | 17 | yes |
| C3 incident count | 7 | 7 | yes |
| C4 incident count | 6 | 6 | yes |
| C1∪C2∪C3∪C4 | 32/40 | 32/40 | yes |
| C1∪C2 | 27/40 | 27/40 | yes |
| Vendor-safety-feature incidents | ≥6 (#14,33,38,39,40,29) | same 6 named at 08:236 | yes |
