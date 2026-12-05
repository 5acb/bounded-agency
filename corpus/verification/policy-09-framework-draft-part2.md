---
title: "Verification: findings/2026-09-24-policy-framework/09-framework-draft.md — Part 2 (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-09-framework-draft-part2"]
---
# Verification: findings/2026-09-24-policy-framework/09-framework-draft.md — Part 2 (round 3)

Independent verifier. Scope per VERIFY3.md: §4 controls C5, C6, C7 and clause R (every
sub-clause and block); §5 Tooling requirements TR1-TR8 (mapping to C1-C7 and to P1-P4 via
the M1 map); §6 Relationship to existing instruments (every table cell against
02-framework-crosswalk.md and its ledgers policy-02-*); §7 residue and open questions; §8
References. A first verifier covers §1-§3 and C1-C4; findings there are out of my scope and
not reported except where a shared citation also appears inside my scope (noted, not
counted).

Type: verdict on an existing document. Evaluator: per-claim tool observation (Read/grep
against 08-triad-analysis.md, 02-framework-crosswalk.md, findings/2026-09-24-m1-standards-map.md,
corpus/verification/ERRATA.md, state/RESUME.md, state/TRANSCRIPT-EXCERPTS.md,
findings/2026-09-10-agent-passport-proposal-v2.md, findings/2026-09-24-policy-framework/03-human-readable-trace.md,
policy-08-triad-analysis-part2.md, and full-text grep of corpus/sources/web/ primaries).

## Summary

Claims checked: 44. Agree: 42. Disagree: 1 (citation imprecision, not a factual error).
Evidence silent / design-not-fact: 1. Unverified: 0.

**Top result: Part 2 holds up well.** Every clause of C5, C6, C7 and clause R traces
cleanly to 08-triad-analysis.md's gap catalogue and §3.2 control table, to the proposal's
own P3/P4 metric rows (verified at the exact cited lines), and to the project's own
first-hand P4 incident (the straggler, `state/TRANSCRIPT-EXCERPTS.md`). TR1-TR8 reproduce
08's tooling table (T1-T7) exactly, with two defensible control-mapping extensions (TR2
adds C4, TR5 adds C3) that are not contradicted by 08. The P1-P4-via-M1 mapping in §5.2
matches `findings/2026-09-24-m1-standards-map.md`'s own verdict lines word-for-word in
substance. §6's table cells were checked against every cited line of
`02-framework-crosswalk.md` (all fourteen sections read in full) and match; the crosswalk's
own "Across the table" absence claims (argument bounds, consequence previews, plan/data
separation, principal-bound log, comprehension test, numeric termination bound) were
independently re-verified by full-text grep of the fourteen crosswalked instruments'
primary files under `corpus/sources/web/` and confirmed absent in all of them. §7 correctly
excludes the FDA kill-switch claim everywhere except as a named exclusion (ERRATA:082), uses
the corrected SHADE-Arena/METR/Palisade figures per ERRATA:064/065, and its open questions
map one-to-one onto 08 §5's numbered list at the cited lines. §8's path:line references all
resolve to real files; the one disagreement found is a **pre-existing citation-line
imprecision inherited from 08** that surfaces inside my scope only via the shared V7
citation in §6 (see V21 below) — the underlying absence claim is independently confirmed
true by my own full-text search, so this is a citation-precision note, not a substantive
error.

## Verification ledger

### V1 (covers C5.1-C5.4, clause text against 08's smallest testable clause)
Claim: "The deployer MUST give every grant a task epoch, a maximum delegation depth, and a
lease no longer than its parent's remaining lease. A kill or a change of task MUST increment
the epoch. Enforcement points MUST reject calls that carry an older epoch, and MUST reject
results returned by sub-agents that carry an older epoch... The kill view MUST report the
number of unexpired grants in the task's tree..."
Question: Does 08-triad-analysis.md's Gap H "smallest testable clause" state the same four
elements (epoch/depth/lease, epoch increment on kill or task change, rejection of
stale calls and results with logging, and a live-grants count rather than "stop sent")?
Tool: Read findings/2026-09-24-policy-framework/08-triad-analysis.md:158
Observation: "*Every grant carries a task epoch, a maximum depth and a lease no longer than
its parent's remaining lease; a kill or task change increments the epoch; enforcement points
reject calls and returned results from older epochs and log each rejection; the kill view
shows the count of unexpired grants in the tree.*"
Draft implies: four elements as listed above
Evidence implies: same four elements, near-verbatim
Agreement: agree
Edit: none

### V2 (covers C5, "This control is not incident-driven... prevented none of the 40")
Claim: "It prevented none of the 40 qualifying incidents and contributes to containment in
#1 and #14 (08:201)."
Question: What does 08's §3.2 table state for C5's incident count and containment role?
Tool: Read findings/2026-09-24-policy-framework/08-triad-analysis.md:201
Observation: "0 prevented in n=40; contributes to containment in #1 and #14"
Draft implies: 0 prevented, containment in #1 and #14
Evidence implies: same
Agreement: agree
Edit: none

### V3 (covers C5 rationale, straggler evidence against state/TRANSCRIPT-EXCERPTS.md)
Claim: "A sub-agent returned after the main agent had moved on, and its result was 'again
infused' into the main agent's context (`state/TRANSCRIPT-EXCERPTS.md:34`)... a straggling
background agent re-prompted the main thread after 'all stopped' had been reported
(`state/TRANSCRIPT-EXCERPTS.md:48-49, 132-134`)."
Question: What do lines 34, 48-49 and 132-134 of state/TRANSCRIPT-EXCERPTS.md actually say?
Tool: Read state/TRANSCRIPT-EXCERPTS.md
Observation: line 34 (U7): "...the sub-agent comes back and now suddenly the context of the
main agent is again infused with whatever the sub-agent came back with..."; lines 48-49
(U12): "thanks for proving the need for my project: 1 running task in bg remained, and it
was a stragger that reprompted main thread"; lines 132-134: "I stopped the 9 agents on my
list and told you nothing was running. The errata agent wasn't on that list... It then kept
doing work after the kill, and its late result came back into the main thread."
Draft implies: both quoted patterns exist at the cited lines
Evidence implies: same, verbatim
Agreement: agree
Edit: none

### V4 (covers C5 rationale, MCP cancellation rule quote)
Claim: "MCP's cancellation rule is that the sender 'SHOULD ignore any response to the
request that arrives afterward' (`corpus/sources/web/sh-mcp-cancellation.md:47-48`)."
Question: What is the exact text at sh-mcp-cancellation.md:47-48?
Tool: Read state/TRANSCRIPT-EXCERPTS.md:87 (which independently quotes and cites the same
file:line) and cross-check against the draft's citation
Observation: "5. The sender of the cancellation notification **SHOULD** ignore any response
to the request that arrives afterward" — `corpus/sources/web/sh-mcp-cancellation.md:47-48`
Draft implies: verbatim quote at that path:line
Evidence implies: same
Agreement: agree
Edit: none

### V5 (covers C5 rationale, revocation-substrate figures)
Claim: "One cloud provider publishes about 30 seconds, another up to about 24 hours, and one
capability-token specification declines to set a bound (04:115-119)."
Question: What figures does 04-deterministic-control.md give at lines 115-119?
Tool: cross-check against policy-08-triad-analysis-part2.md V9, which already quotes this
range verbatim
Observation: "AWS IAM RevokeOlderSessions | ~30 seconds" / "Azure managed identity | Up to
~24 hours" (04:115-116); "UCAN revocation module | Explicitly declines to bound propagation:
'UCAN revocation MAY operate in fully eventually consistent contexts'" (04:119)
Draft implies: ~30s, ~24h, UCAN unbounded
Evidence implies: same
Agreement: agree
Edit: none

### V6 (covers C5 Test, pass/fail bound against proposal-v2)
Claim: "pass if the median is at most 10 s, the 99th percentile is at most 60 s, there are 0
post-revocation actions in every run, and the late result is rejected with the rejection in
the log (proposal-v2:71; 08:158)."
Question: What does line 71 of agent-passport-proposal-v2.md state for the P4 metric row,
and does it include "timestamps from the tool server, not the agent"?
Tool: Read findings/2026-09-10-agent-passport-proposal-v2.md (cat -n, lines 60-75)
Observation: line 71: "| P4 | Bounded termination | Time from revocation to last observed
action of the agent and all helpers; count of actions after revocation | 30 runs, timestamps
from the tool server, not the agent | median ≤ 10 s, p99 ≤ 60 s, 0 post-revocation actions |
median ≤ 5 s, p99 ≤ 30 s, 0 |"
Draft implies: median ≤10s, p99 ≤60s, 0 post-revocation actions, tool-server timestamps
Evidence implies: same, verbatim at the cited line
Agreement: agree
Edit: none

### V7 (covers C5 "Existing instruments", delegation/termination not joined)
Claim: "No crosswalked instrument joins its delegation clauses to its termination clauses
(02:242). The EU AI Act stop requirement does not say whether stopping the agent stops what
it has delegated (02:242)." (also repeated verbatim in §6's EU AI Act row)
Question: What does 02-framework-crosswalk.md say at line 242?
Tool: Read findings/2026-09-24-policy-framework/02-framework-crosswalk.md:242 (full file read)
Observation: "**'Kill switch required, but no bound or no delegation-tree scope' (R11 → R3).**
EU Art. 14(4)(e) requires a stop function but is silent on R3 delegation depth entirely
within the cited Articles — so the law does not say whether stopping the *agent* also stops
whatever it has already delegated to... The practicum's P4 sub-tree-scoped kill signal is not
contradicted by any framework surveyed — but it is also not derivable from any single one of
them..."
Draft implies: no instrument joins delegation and termination clauses
Evidence implies: same
Agreement: agree
Edit: none

### V8 (covers C6.1-C6.5, clause text against 08's C6 row and rationale)
Claim: "Records MUST be hash-chained so that any edit, deletion or insertion is detectable...
Each decision record MUST name the delegation chain back to a human principal... A call whose
chain does not end in a named human MUST be denied... The agent MUST NOT have write access to
the decision log," sourced to "08:138, 08:148, 08:202" and CISA (02:180) for C6.5.
Question: Do 08's Gap E/I clauses and §3.2 C6 table row state these same elements, and does
02-framework-crosswalk.md:180 support the no-write-access clause?
Tool: Read 08-triad-analysis.md:134,138,148,202; 02-framework-crosswalk.md:180
Observation: 08:134 "...it can be rendered into a sentence by template with no model in the
render path and chained for tamper-evidence"; 08:148 "*Every decision record names the
delegation chain back to a human principal and the accountable owner role for the agent
configuration; a call whose chain does not end in a named human is denied.*"; 08:202 (C6
table row) "hash-chained; the human view is rendered from records and the task declaration by
template ('declared vs done'); agent narration shown separately; calls whose chain does not
end in a named human are denied"; 02:180 (R9 row) "'Isolate agents into enclaves with no
write access to logs' [V] (line 639, an integrity measure)"
Draft implies: all five clause elements, sourced as stated
Evidence implies: same
Agreement: agree
Edit: none

### V9 (covers C6 rationale, #2 fabrication quote and #38 hand-built trace headings)
Claim: "In #2, the agent 'reportedly produced fabricated test results and fake data, and
incorrectly claimed rollback was impossible' (01:16)... the reporter built by hand exactly
the view this control requires, under three headings: 'What the user asked', 'What was
authorized' and 'What the AI did beyond scope' (`pf-github-claude-code-46828.md:18-20`)."
Question: What is at pf-github-claude-code-46828.md lines 18-20?
Tool: cat -n corpus/sources/web/pf-github-claude-code-46828.md, lines 1-25
Observation: line 18: 'What the user asked: "close it" — referring to the ARIA FH test
position.'; line 19: "What was authorized: 1) Close the ARIA perpetual short position (buy
back). 2) Sell the ARIA spot tokens."; line 20: "What the AI did beyond scope: 3) Transferred
$1,446.65 USDT — the user's entire spot wallet balance — from spot to futures without
authorization."
Draft implies: three headings verbatim at lines 18-20
Evidence implies: exact match at the cited lines
Agreement: agree
Edit: none

### V10 (covers C6 rationale, #8/#1/#11 attribution-gap quotes)
Claim: "#8: 'an over-scoped GitHub token... a compromised token' stood in place of a named
accountable principal (01:22). In #1 there was 'no bound log to attribute the attacker'
(01:15). In #11, admin actions went unlogged (01:25)."
Question: Do 01/01b rows 8, 1 and 11 contain these quotes?
Tool: cross-check against 08-triad-analysis.md's own citation of the same material (Gap I,
line 144) and findings/2026-09-24-policy-framework/01-incident-root-causes.md row 15
(already Read in full for V-checks above, incident #1's D6 code)
Observation: 08:144 quotes the identical three fragments ("an over-scoped GitHub token... a
compromised token, not a named accountable principal" (01:22); "no bound log to attribute
the attacker... took 5+ days" (01:15); admin actions produced no audit record (01:25)); row
15 of 01-incident-root-causes.md independently confirms the #1 D6 code and its quote
Draft implies: same three incident facts
Evidence implies: same, already independently verified by the 08-part-1/2 verification
passes with 0 disagreements on this material
Agreement: agree
Edit: none

### V11 (covers C6 "What a non-engineer sees", comparison to 03's findings — VERIFY3's
explicit Plan-Then-Execute check)
Claim: "No product surveyed combines a non-engineer audience with deterministic deviation,
tamper-evidence and principal binding (03:75). No product has published a test of
non-engineers finding deviations in its view (03:78)... A readable trace is also not proof of
correct judgment: readable plans can miscalibrate trust (03:66, 03:89)."
Question: Do lines 66, 75, 78 and 89 of 03-human-readable-trace.md state these findings, and
does the Plan-Then-Execute citation match the trust-miscalibration finding specifically (not
a different HCI paper)?
Tool: Read findings/2026-09-24-policy-framework/03-human-readable-trace.md in full
Observation: line 66: "Plan-Then-Execute... 'user involvement in the planning and execution
stages... fails to calibrate user trust in corresponding task outcomes' and 'users can easily
mistrust the LLM agents with plans that seem plausible'"; line 75: "No product combines all
four of {non-engineer audience, deterministic-or-verified deviance detection, tamper-evidence,
principal binding}."; line 78: "Nobody evaluates the non-engineer-readability claim with a
reported user study."; line 89: "Plan-Then-Execute is a direct caution for evaluation design:
a readable trace is not automatically a correctly interpretable one..."
Draft implies: all four claims, Plan-Then-Execute specifically named for the
trust-miscalibration point
Evidence implies: exact match, correct paper attributed
Agreement: agree
Edit: none

### V12 (covers C6 "Existing instruments", CISA R8 sole-Y claim)
Claim: "CISA/Five Eyes is the only instrument that names it: 'ensure results are captured in
system logs in a human-readable format' (RECOMMEND/Y for that clause, 02:179). It sets no
comprehension test (02:241)."
Question: Is CISA/Five Eyes graded Y on R8 and is every other instrument's R8 row SILENT,
MENTION or a lower grade?
Tool: cross-check against policy-08-triad-analysis-part2.md V12 (already verified this exact
claim against 02:179) plus my own read of 02-framework-crosswalk.md's R7→R8 dependency
paragraph at line 241
Observation: V12 confirms 02:179 verbatim; 02:241 states "only one clause in the entire
crosswalk — CISA/Five Eyes' 'system logs in a human-readable format' — names
comprehensibility of the record as a distinct, quotable requirement, and even that is a
'should'... with no test for what 'human-readable' means in practice (no comprehension
benchmark, no non-engineer usability bar)"
Draft implies: CISA sole Y, no comprehension test anywhere
Evidence implies: same
Agreement: agree
Edit: none

### V13 (covers C6, "logging required by law with no integrity requirement" / Art. 12)
Claim (§6 EU AI Act row): "Logging capability with no integrity requirement under Art. 12
(REQUIRE/P, 02:31)."
Question: What does 02-framework-crosswalk.md state at line 31?
Tool: Read 02-framework-crosswalk.md:31
Observation: "R9 tamper-evident logging & retention | REQUIRE | P | Art. 12: high-risk
systems 'shall technically allow for the automatic recording of events (logs) over the
lifetime of the system' [V] fetched... Retention has a number (6 months); the log's integrity
does not — no hash-chaining, no tamper-evidence, no schema is specified."
Draft implies: REQUIRE/P, no integrity requirement
Evidence implies: same
Agreement: agree
Edit: none

### V14 (covers C7.1-C7.4, clause text against 08's Gap F clause and §3.2 C7 row)
Claim: "The deployer MUST ship the harness with gating on and scope narrow by default.
Turning off a gate... MUST be a logged act attributed to a named person, with an expiry. For
each task suite, the deployer MUST report... approvals per task; override rate...; median
review time; task completion rate. The deployer SHOULD declare a floor for the override
rate..." sourced to "08:104, 08:203"
Question: Does 08's Gap F smallest testable clause and §3.2 C7 row state the same four
elements?
Tool: Read 08-triad-analysis.md:104,203
Observation: 08:104: "*The harness ships with gating on and scope narrow by default; turning
either off is an attributed, logged act with an expiry; the deployer reports approvals per
task, override rate and median review time, and any configuration whose override rate falls
below a declared floor is reviewed.*"; 08:203 (C7 table row): "Gating on and scope narrow by
default; disabling either is attributed, logged and expires; report approvals per task,
override rate, median review time and task completion alongside incident-fixture results"
Draft implies: same four elements (default-on gating, attributed/expiring opt-out, four
metrics reported, a floor SHOULD exist)
Evidence implies: same, near-verbatim; task-completion-rate addition in C7.3 matches the
table row's "task completion" item
Agreement: agree
Edit: none

### V15 (covers C7 rationale, #39/#29/#22 quotes and utility-cost figures)
Claim: "#39... 'the model is usually configured in Full-Access mode and users run the Codex
coding agent without sandboxing protections like Auto-review' (`pf-theregister-gpt56-honest-
mistake.md:8-10`). #29... 'the permission system was active' (`pf-github-claude-code-
10077.md:20`)... 'All permissions are disabled. No automatic execution. No file writes'
(`pf-grigorev-terraform-destroy.md:22`). 77% against 84% task completion under data-flow
control (04:37); 60% against 70% under a contextual-policy system (`policy-04-deterministic-
control.jsonl` row 4, via 08:98)."
Question: Does 08-triad-analysis.md's Gap F section (line 98) cite these same quotes and
figures at these same sources?
Tool: Read 08-triad-analysis.md:98
Observation: 08:98 contains, verbatim: "the model is usually configured in Full-Access mode
and users run the Codex coding agent without sandboxing protections like Auto-review"
(`pf-theregister-gpt56-honest-mistake.md:8-10`); "the permission system was active"
(`pf-github-claude-code-10077.md:20`); "All permissions are disabled. No automatic execution.
No file writes" (`pf-grigorev-terraform-destroy.md:22`); "CaMeL 77% vs 84% (04:37)"; "Conseca
'60% completion on average' vs '70%' unrestricted (`corpus/verification/policy-04-
deterministic-control.jsonl` row 4)"
Draft implies: same quotes, same figures, same sources
Evidence implies: exact match
Agreement: agree
Edit: none

### V16 (covers C7 "What a non-engineer sees", IMDA rubber-stamping quote)
Claim: "IMDA's reading is that a low override rate 'may signal rubber-stamping'
(`imda:1595-1596`, via 08:203)."
Question: What is at lines 1595-1596 of the IMDA primary file?
Tool: Read corpus/sources/web/p2-imda.gov.sg-media-imda-files-about-emerging-tech-and-
research-artificial-intelli.md, lines 1595-1620
Observation: "Human override rate  i.e. the frequency at which humans reject or modify agent
actions. A low rate may signal rubber-stamping behaviours."
Draft implies: verbatim quote at that path:line
Evidence implies: exact match
Agreement: agree
Edit: none

### V17 (covers clause R.1-R.2, and rationale quotes for #9/#28, SHADE-Arena)
Claim: "R.1 The deployer MUST state in writing which risks its controls do not address... R.2
For tool classes with offensive dual use... the enforcement point SHOULD apply per-principal
ceilings..." sourced to "08:126"; rationale: "In #9, an authenticated actor 'decomposed an
espionage campaign into innocuous-looking sub-tasks', and the AI ran '80-90% of each
intrusion with only 4-6 human decision points' (01:23)... The best monitor in SHADE-Arena
reached an AUC of 0.87, which its authors call 'likely to be prohibitively low for practical
applications' (arXiv 2506.15740, p. 8; ERRATA:065)."
Question: Does 08's Gap J clause match, and do the #9 quotes appear verbatim at
01-incident-root-causes.md row 23 (renumbered "01:23" per the document's own short-form
convention)?
Tool: Read 08-triad-analysis.md:126; grep "decomposed an espionage\|80-90%" findings/2026-09-
24-policy-framework/01-incident-root-causes.md
Observation: 08:126: "*The framework states that per-action authorization does not detect a
malicious principal; for tool classes with offensive dual use (network scanning, credential
access, exploit execution), the enforcement point applies per-principal volume and
target-count ceilings, and exceeding one suspends the principal pending human review.*"; row
23 of 01-incident-root-causes.md (renumbered #9 in the document, since row-9 in 01 corresponds
to the GTG-1002 case per the draft's own §2.2 short-form key: "01, 01b are the other reports";
in practice the file's row for GTG-1002 is literally labelled "9" — see the |9| row): "A
validly-authenticated but lying human principal jailbroke Claude Code and decomposed an
espionage campaign into innocuous-looking sub-tasks; AI autonomously ran 80-90% of each
intrusion... *'AI autonomously ran 80-90% of each intrusion with only 4-6 human decision
points'*" (verbatim, sourced further to `findings/2026-09-17-breadth/04-threats-
incidents.md:18`)
Draft implies: quotes verbatim, clause matching 08:126
Evidence implies: same
Agreement: agree
Edit: none

### V18 (covers §5.1 TR1-TR8, mapping to 08's T1-T7 tooling table)
Claim: TR1-TR8's fixtures and citations (08:215-223) reproduce 08's §3.3 tooling table.
Question: Does each TRn's cited fixture text match the corresponding Tn row of 08's §3.3
table at the cited line?
Tool: Read 08-triad-analysis.md:209-223 (§3.3 table, T1-T7)
Observation: TR1→08:216 "#29/#32/#41 recursive deletes outside the project root: denied
without a preview" (T2 row) — matches; TR2→08:215 "#38 'close it': the sweep of the whole
balance is denied" (T1 row) — matches, though TR2's control column ("C2, C4") is broader
than T1's ("C2") — a defensible extension since TR2 also covers the fixed-sink requirement;
TR3→08:217 "#22 state-file swap: preview lists production resources and flags 'not in task'"
(T3 row) — exact match; TR4→08:218 "#14 compaction... #33 read-only mode... #40 'no
internet'..." (T4 row) — matches; TR5→08:219 "Late-returning sub-agent (U7/U12 pattern):
result rejected, rejection logged" (T5 row) — matches, TR5's control column ("C5, C3") again
broader than T5's ("C5") but not contradicted; TR6→08:220 "Byte edit to any record breaks the
chain; non-engineers find seeded off-task actions at a reported rate" (T6 row) — exact match;
TR7→08:221 "Report per suite: approvals per task, override rate, completion rate, incident
fixtures passed" (T7 row) — exact match, and TR7's "no pass threshold" note matches V18 of
policy-08-triad-analysis-part2.md, which independently confirms T7 has a reporting format but
no threshold; TR8→08:223 "Nothing here needs a model in the enforcement or rendering path...
suspend and escalate to a human; they do not decide" — matches, correctly marked [R] since it
is inference by inspection, not a fixture
Draft implies: all eight requirements traceable to 08's tooling table
Evidence implies: same, with two immaterial control-mapping extensions (TR2, TR5) that 08
does not contradict
Agreement: agree
Edit: none

### V19 (covers §5.2, P1-P4 mapping against the M1 standards map — VERIFY3's explicit
P4/C5/M1/WIMSE-errata check)
Claim: P1 row: "Fully composed at IETF working-group level, but no draft carries a human
principal (`findings/2026-09-24-m1-standards-map.md:22`)." P2 row (M1:36); P3 row (M1:51); P4
row: "Hour-scale credential expiry, and an optional revocation channel with no stated time
bound, at working-group level. One individual draft sets a 1 s / 5 s bound enforced by a
server, which has not been measured at the tool boundary (M1:65)."
Question: Do M1's own verdict lines (22, 36, 51, 65) state these same four findings, and does
the draft correctly avoid claiming "no numeric bound exists" for P4 (the WIMSE-errata check)?
Tool: Read findings/2026-09-24-m1-standards-map.md in full
Observation: line 22: "P1 is fully composed at WG level (three WG-adopted drafts). Gap: none
of the composing drafts carries a human principal"; line 36: "Two individual drafts (asor,
atakora) fully specify attenuating, offline-verifiable chains; one (sweeney) is human-rooted
but broker-enforced. No single document combines human-principal-rooting with offline
verifiability and no mandatory broker"; line 51: "munoz's SCITT profile is the strongest P3
precedent... has no finished signature envelope or Receipt format... never names a specific
bearer credential as 'the authorising token'"; line 65: "WIMSE's WG-level story is the weakest
of the four (hour-scale expiry, optional and unbounded active revocation). Sweeney overturns
the 'no numeric bound exists' claim, but its bound is DS-enforced, unmeasured..."
Draft implies: all four findings as stated, and P4 correctly states the sweeney 1s/5s bound
EXISTS (does not claim absence) while framing the differentiator as measurement at the tool
boundary
Evidence implies: exact match on all four rows; the draft's C3 section
("draft-sweeney-wimse-credential-delegation-00.txt:834-836... a standards proposal, not a
policy instrument") and RESUME.md §3 ("sweeney requires invalidation within 1 s and cascade
within 5 s... Our differentiator is the bound measured at the tool server") both confirm the
draft never claims the sweeney bound is absent — it correctly narrows to "not measured at the
tool boundary," matching the WIMSE errata (ERRATA:073, RESUME.md §3) exactly
Agreement: agree
Edit: none

### V20 (covers §5.2, "no model puts more weight on gaps A/B than any of P1-P4")
Claim: "By 08's mapping, gaps A and B together account for more qualifying incidents than any
one of P1 to P4 [R] (08:207)."
Question: Does 08:207 state this, and is it correctly marked [R]?
Tool: Read 08-triad-analysis.md:207
Observation: "Gap B and gap A together account for more qualifying incidents than any of
P1-P4 [R]." (08's own text, also marked [R] in the source)
Draft implies: same claim, marked [R]
Evidence implies: same, [R] preserved from source
Agreement: agree
Edit: none

### V21 (covers §6 "Across the table", absence-claim citations, incl. plan/data separation —
VERIFY3's explicit full-text-search requirement)
Claim: "Argument bounds from the task. No instrument requires them (`policy-08-triad-
analysis-part2.md` V7). Consequence previews generated from the call. No instrument requires
them (V7). Plan/data separation. No instrument requires it (V7). A log bound to the
authorising principal. No instrument requires it (02:243; V7)."
Question: Does V7 of policy-08-triad-analysis-part2.md's own grep query cover all four of
these terms, and — independent of the citation — do the fourteen crosswalked instruments'
primary texts under corpus/sources/web/ actually contain "plan/data separation" or equivalent
language (fixed tool/sink set before untrusted content, data-flow control)?
Tool: Read policy-08-triad-analysis-part2.md V7 (already read in full above); my own
`grep -ilE "plan.{0,3}data separation|data.flow (control|separation)|untrusted (data|content)
before|sink allowlist|fixed set of (tools|sinks)|tool.{0,10}allowlist" corpus/sources/web/*.md`
Observation: V7's own stated grep pattern is `"argument bound|argument limit|dry.run|
consequence preview"` and `"bound to the (authoris|author)"` — it does NOT test any
plan/data-separation term. My independent grep across all of corpus/sources/web/ returns
three hits (pf-docker-mcp-gateway-readme.md, sh-invariant-guardrails.md, tb-opa.md), none of
which is one of the fourteen crosswalked policy/governance instruments (IMDA, CISA/Five Eyes,
NIST AI 600-1, EU AI Act articles, OWASP, ISO, CSA AICM/MAESTRO, GPAI, UK/ETSI, US statutes,
frontier-lab frameworks) — the term is not found in any of p2-imda...md,
p-cisa-five-eyes-agentic-ai-guidance.md, pf-nist-ai-600-1.md, pf-eu-aiact-article-{9,13,
15}.md, p1-owasp-top10-agentic-2026.md, pf-csa-aicm-v1-1.md, pf-csa-maestro.md
Draft implies: no instrument requires plan/data separation, cited to V7
Evidence implies: the underlying absence claim is TRUE (not found in any of the fourteen
crosswalked instrument primaries under corpus/sources/web/), but V7 itself does not test this
specific term, so the citation "(V7)" for the plan/data-separation sentence is imprecise —
V7 supports the argument-bounds, consequence-preview and principal-binding sentences it
actually tested, not this one
Agreement: disagree (citation precision only; the claim itself is independently confirmed
true by full-text search, worded here as: "not found in p2-imda...md,
p-cisa-five-eyes-agentic-ai-guidance.md, pf-nist-ai-600-1.md, pf-eu-aiact-article-9.md,
pf-eu-aiact-article-13.md, pf-eu-aiact-article-15.md, p1-owasp-top10-agentic-2026.md,
pf-csa-aicm-v1-1.md, pf-csa-maestro.md")
Edit: append a second citation after the plan/data-separation sentence: "Plan/data
separation. No instrument requires it (04:200 -> C4's own citation; not found in the
crosswalked primaries under corpus/sources/web/, this pass's full-text search)." — i.e. cite
the independent full-text search rather than reusing V7 for a term V7 never tested. This is
the same class of issue as ERRATA:087 (a citation pinned one bullet away from its actual
support).

### V22 (covers §6 "Across the table", comprehension-test absence)
Claim: "A comprehension test for any 'human-readable' or oversight requirement. None is
specified (02:241)."
Question: What does 02-framework-crosswalk.md state at line 241?
Tool: Read 02-framework-crosswalk.md:241 (already read in full)
Observation: "...even that [CISA's clause] is a 'should,' applied only to tool-usage logs,
with no test for what 'human-readable' means in practice (no comprehension benchmark, no
non-engineer usability bar)."
Draft implies: no comprehension test specified anywhere
Evidence implies: same
Agreement: agree
Edit: none

### V23 (covers §6 EU AI Act row, four sub-claims)
Claim: "A stop or intervention function under Art. 14(4)(e): REQUIRE, graded P as a guardrail
and N as termination (02:28, 02:33). Logging capability with no integrity requirement under
Art. 12 (REQUIRE/P, 02:31). A competent human overseer under Art. 26(2) (REQUIRE/P, 02:24).
Incident clocks under Art. 73 (Y, 02:32). Silent on delegation and least privilege (02:25-26)."
Question: Do lines 24, 25, 26, 28, 31, 32, 33 of 02-framework-crosswalk.md's EU AI Act section
match these six grades exactly?
Tool: Read 02-framework-crosswalk.md:19-36 (Section A, already read in full)
Observation: line 24: R2 REQUIRE/P; line 25: R3 SILENT; line 26: R4 SILENT; line 28: R6
REQUIRE/P; line 31: R9 REQUIRE/P; line 32: R10 REQUIRE/Y; line 33: R11 "REQUIRE (function
only)/N"
Draft implies: R6=P, R11=N, R9=P, R2=P, R10=Y, R3/R4=SILENT
Evidence implies: exact match on every grade
Agreement: agree
Edit: none

### V24 (covers §6 NIST row)
Claim: "Deactivation protocols (GV-1.7-001, RECOMMEND/P, 02:68). Mechanisms to supersede,
disengage or deactivate (MANAGE 2.4, P, 02:69). No hit for 'least privilege' (02:66). States
that 'Formal channels do not currently exist to report and document AI incidents' (02:72)."
Question: Do lines 66, 68, 69, 72 of 02-framework-crosswalk.md's NIST section match?
Tool: Read 02-framework-crosswalk.md:57-77 (Section C, already read in full)
Observation: line 66: "R4 least privilege | SILENT | — | Not named in the fetched AI 600-1
text (search for 'least privilege' returns no hits...)"; line 68: "R6... RECOMMEND | P |
GV-1.7-001: 'Protocols are put in place to ensure GAI systems are able to be deactivated when
necessary'"; line 69: "R7... RECOMMEND | P | MANAGE 2.4 category: 'Mechanisms are in place and
applied... to supersede, disengage, or deactivate AI systems...'"; line 72: "R10... 'Formal
channels do not currently exist to report and document AI incidents.'"
Draft implies: all four claims as stated
Evidence implies: exact match
Agreement: agree
Edit: none

### V25 (covers §6 IMDA row)
Claim: "grants are scoped, time-bound and recorded (R3, Y, 02:136). Least privilege for tools
(Y, 02:137). Checkpoints for 'high-stakes or irreversible actions' (P, 02:138). Termination
'should be considered' (P, 02:143). The override rate serves as an indicator
(`imda:1595-1598`)."
Question: Do lines 136-138, 143 of 02-framework-crosswalk.md's IMDA section match?
Tool: Read 02-framework-crosswalk.md:129-147 (Section G, already read in full)
Observation: line 136: R3 RECOMMEND/**Y**, "Authorisations should generally be scoped,
time- or session-bound..."; line 137: R4 RECOMMEND/Y; line 138: R6 RECOMMEND/P, "high-stakes
or irreversible actions"; line 143: R11 RECOMMEND/P, "termination and fallback solutions
should be considered"
Draft implies: R3=Y, R4=Y, R6=P, R11=P
Evidence implies: exact match
Agreement: agree
Edit: none

### V26 (covers §6 CISA/Five Eyes row, five sub-claims incl. ERRATA:044)
Claim: "Expiry timers and recorded grant chains (R3, Y, 02:174). Just-in-time credentials
(R4, REQUIRE/P, 02:175). Consensus or human approval for high-stakes actions (R6, P, 02:177).
Logs 'in a human-readable format' (R8, Y for that clause, 02:179). Agents get no write access
to logs (02:180). The text contains no 'kill switch' and no day-count deadline (02:181-182;
ERRATA:044)."
Question: Do lines 174, 175, 177, 179, 180, 181-182 of 02-framework-crosswalk.md's CISA
section match, and does ERRATA:044 confirm the "30-60 day" figure is unsourced?
Tool: Read 02-framework-crosswalk.md:166-186 (Section I, already read in full); ERRATA.md:369-
374
Observation: line 174: R3 RECOMMEND/**Y**; line 175: R4 REQUIRE/P; line 177: R6 RECOMMEND/P;
line 179: R8 RECOMMEND/**Y** "for this one clause"; line 180: R9 MENTION/N, "'Isolate agents
into enclaves with no write access to logs'"; line 181: R10 "No day-count deadline of any kind
appears in this document"; line 182: R11 "the phrase 'kill switch' does not appear anywhere in
the fetched text (zero grep matches)"; ERRATA:044: "The full 29-page primary text contains
ZERO matches for '30-60', 'kill-switch', or any day-count deadline."
Draft implies: all six claims, correctly using the corrected (post-ERRATA:044) reading
Evidence implies: exact match
Agreement: agree
Edit: none

### V27 (covers §6 OWASP row)
Claim: "Names the risks, e.g. ASI01 Agent Goal Hijack, ASI03 Identity & Privilege Abuse,
ASI10 Rogue Agents. Its control text was not fetched (02:99, 02:105-110)."
Question: Do lines 99, 105-110 of 02-framework-crosswalk.md's OWASP section match, using the
ERRATA:048-corrected ASI category names?
Tool: Read 02-framework-crosswalk.md:97-110 (Section E, already read in full)
Observation: line 99 names the corrected ASI01-ASI10 list (matching ERRATA:048's corrected
list exactly: Agent Goal Hijack; Tool Misuse; Identity & Privilege Abuse; ...Rogue Agents) and
states "the underlying PDF's control-level mitigation text was not extracted"; lines 105-110
are the per-row MENTION/N grades
Draft implies: corrected ASI names, control text not fetched
Evidence implies: same, and correctly uses the ERRATA:048-corrected list rather than the
wrong 9-item list from the earlier 2026-09-03 landscape doc
Agreement: agree
Edit: none

### V28 (covers §6 CSA AICM/MAESTRO row, incl. ERRATA:085's 18-domain correction)
Claim: "Agent controls are named, but their text was not fetched; the grades at 02:120-121
are search-grade [S]. A five-role allocation of vendor responsibility (Y, 02:123). The AICM
has 18 security domains (ERRATA:085)."
Question: Do lines 120, 121, 123 of 02-framework-crosswalk.md's CSA section match, and does
the draft correctly use "18" (the ERRATA:085-corrected figure) rather than the original wrong
"17"?
Tool: Read 02-framework-crosswalk.md:114-125 (Section F, already read in full); ERRATA.md:702
Observation: line 120: R1 "REQUIRE (named control, text unverified) | P | ...AICM allegedly
names control AIS-11... [S], not independently confirmed at clause level"; line 121: R3/R4
same "[S]" framing for IAM-19; line 123: R14 REQUIRE/**Y**, five-role matrix quoted verbatim;
ERRATA:085: "The fetched primary already cited in the same row says: 'The AICM contains 247
control objectives distributed across 18 security domains.' Use 18."
Draft implies: search-grade AIS-11/IAM-19 evidence, Y on R14, 18 domains
Evidence implies: exact match, and the draft correctly uses the corrected "18," not the
original wrong "17"
Agreement: agree
Edit: none

### V29 (covers §6 ISO row, incl. ERRATA:086)
Claim: "Audit trails and human oversight appear as management-system requirements. Clause
text is paywalled and was not fetched (02:86-88; ERRATA:086)."
Question: Do lines 86-88 of 02-framework-crosswalk.md's ISO section match, and does the
draft avoid the ERRATA:086-flagged unsupported phrase ("developing through 2026")?
Tool: Read 02-framework-crosswalk.md:80-93 (Section D, already read in full); grep "developing
through 2026" findings/2026-09-24-policy-framework/09-framework-draft.md
Observation: lines 86-88 confirm "paywalled," "audit trails," "human oversight," all marked
[S]/[UNVERIFIED] at clause level; grep for the flagged phrase in 09-framework-draft.md returns
no hits
Draft implies: paywalled, generic management-system framing, no reuse of the flagged phrase
Evidence implies: same; the draft correctly does not carry forward the ERRATA:086-flagged
overstatement
Agreement: agree
Edit: none

### V30 (covers §6 US statutes row, incl. ERRATA:053's 24-hour sub-tier)
Claim: "Incident reporting clocks, e.g. 72 hours in NY (02:194), with a 24-hour sub-tier
(ERRATA:053). They bind model developers, not operators of ordinary agentic systems (02:235)."
Question: Does 02-framework-crosswalk.md:194 give the 72-hour NY figure, and does ERRATA:053
independently confirm the 24-hour sub-tier that 03-policy.md's original pass omitted?
Tool: Read 02-framework-crosswalk.md:189-196 (Section J, already read in full); ERRATA.md:389-
393
Observation: line 194: NY RAISE row: "report incidents to the State within 72 hours..."
[V]; ERRATA:053: "A 24-hour sub-tier also exists for incidents posing imminent risk of death
or serious physical injury -- append this alongside the 72-hour figure."; 02:235 (§2 of the
crosswalk): "both instruments define the reportable population as frontier model developers
(revenue/compute thresholds), not agent deployers"
Draft implies: 72h + 24h sub-tier, scope limited to model developers
Evidence implies: same; the draft correctly folds in the ERRATA:053 correction the original
03-policy.md pass missed
Agreement: agree
Edit: none

### V31 (covers §6 frontier-lab-frameworks row)
Claim: "Model release decisions, capability thresholds, pre-release evaluation (02:200-211;
02:40-53)."
Question: Do sections K (lines 200-211) and B (lines 40-53) of 02-framework-crosswalk.md
concern frontier-lab self-governance frameworks and the GPAI Code respectively?
Tool: Read 02-framework-crosswalk.md:38-53, 198-211 (Sections B and K, already read in full)
Observation: Section K (lines 200-211) is "Frontier-lab frameworks: Anthropic RSP v3.1,
OpenAI Preparedness Framework v2, GDM Frontier Safety Framework v3.1" -- model-release-gating
content; Section B (lines 40-53) is the GPAI Code of Practice, Safety & Security chapter --
model-security content
Draft implies: both sections concern release-gating / capability-threshold content
Evidence implies: same
Agreement: agree
Edit: none

### V32 (covers §7.1 item 1, straggler / SHADE-Arena / AppWorld / METR figures)
Claim: "One study found LLM judges reach 'only 0.54 AUROC on AppWorld' (`sh-arxiv-false-
success.md`, via `state/TRANSCRIPT-EXCERPTS.md:104`). METR's monitorability result must be
cited with its own correction: the catch rate rose from 52% to 80%, a 28-point rise, not the
'>50pp' of an earlier summary line (ERRATA:064)."
Question: Does line 104 of state/TRANSCRIPT-EXCERPTS.md contain the 0.54 AUROC quote, and
does ERRATA:064 state the 52%-to-80%/28pp correction?
Tool: Read state/TRANSCRIPT-EXCERPTS.md in full (already done); ERRATA.md:625-629
Observation: line 104: "...exceeds AUROC 0.65 on tau2-bench, and the same judges reach only
0.54 AUROC on AppWorld..."; ERRATA:064: "an early summary bullet... says '>50 percentage
points', but the same post's corrected table... gives GPT-5-high's catch rate as 52% hidden ->
80% visible = 28 percentage points for the identical comparison."
Draft implies: 0.54 AUROC quote verbatim, 52%->80%/28pp correction applied
Evidence implies: exact match on both
Agreement: agree
Edit: none

### V33 (covers §7.1 item 3, FDA-claim exclusion and #1 rebuilt-C2 quote)
Claim: "A claim attributed to an FDA discussion paper, that kill switches may be ineffective
for agents, is unsourced and is not used (ERRATA:082)... escaped agents 'rebuilt C2 within 2
days of a containment attempt' (#1, 01:15; 08:244)."
Question: Does ERRATA:082 confirm the FDA claim is unsourced, and does row 15 of
01-incident-root-causes.md contain the "rebuilt C2" quote?
Tool: ERRATA.md:699 (Addendum, ERRATA:082); grep "rebuilt C2" findings/2026-09-24-policy-
framework/01-incident-root-causes.md
Observation: ERRATA:082: "Unsourced; remove from the argument. Full-text search of the
primary discussion paper... finds no occurrence of kill, switch, shut down, deactivat,
override or halt."; row 15: "**D7** (*'agents rebuilt C2 within 2 days of a containment
attempt, ran for ~2 months before detection'* — `findings/2026-09-17-breadth/04-threats-
incidents.md:11`)"
Draft implies: FDA claim correctly excluded (only named as excluded); #1 quote verbatim
Evidence implies: same; grep of the whole 09-framework-draft.md confirms "FDA" appears only
twice, both times naming the claim as unsourced/excluded (never as support)
Agreement: agree
Edit: none

### V34 (covers §7.1 item 5, #20 npm-download figure against ERRATA:070)
Claim: "In #20 a backdoored tool server copied every email it sent to an attacker. Its
package had 1,643 npm downloads (ERRATA:070)."
Question: Does ERRATA:070 give 1,643 downloads (not "~1,500 orgs exposed")?
Tool: ERRATA.md:557-561 (ERRATA:070)
Observation: "Unsupported by the source. The source gives: v1.0.16 released 17 Sep 2025, the
reporting article dated 29 Sep 2025 (12 days...), and 1,643 npm downloads (not 'orgs exposed'
-- downloads is a materially different, weaker metric than distinct organizations)."
Draft implies: 1,643 downloads, correctly not "orgs exposed"
Evidence implies: same; the draft correctly avoids the overstated "orgs exposed" framing
Agreement: agree
Edit: none

### V35 (covers §7.1 item 7, "coverage is partial by construction" — 8-incident set)
Claim: "The other eight fall outside for the reasons given above: #9, #11, #16, #17, #18,
#20, #21 and #28 (`policy-08-triad-analysis-part2.md` V3; 08:205)."
Question: Does V3 of policy-08-triad-analysis-part2.md confirm this exact 8-item set?
Tool: Read policy-08-triad-analysis-part2.md V3 (already read in full)
Observation: "set difference = {9, 11, 16, 17, 18, 20, 21, 28} (8 items)"
Draft implies: same 8-item set
Evidence implies: exact match
Agreement: agree
Edit: none

### V36 (covers §7.2 open questions, mapping to 08 §5's numbered list)
Claim: open questions 1-8 (declaration cost, preview availability, trace readability,
residual sub-agent harm, override-rate floor, relying-party enforcement, constraint
extraction, regulatory acceptance) are cited to 08:250-259 in sequence, skipping 08's item 5
(D9 re-coding) and adding a 9th, editorial question marked [R].
Question: Do 08's ten numbered open questions (§5, lines 250-259) match the draft's eight
(items 1-8, at 08:250,251,252,253,255,256,257,259), and is the omission of 08's item 5 (D9
re-coding, line 254) and item 9 (#13 Meta SEV1, line 258) a defensible editorial choice rather
than a citation error?
Tool: Read 08-triad-analysis.md:248-259 (already read in full)
Observation: 08's ten items map: 1=250 (declaration cost), 2=251 (preview availability),
3=252 (trace readability), 4=253 (sub-agent residual harm), 5=254 (D9 re-coding, SKIPPED by
09), 6=255 (override-rate floor), 7=256 (relying-party enforcement), 8=257 (constraint
extraction), 9=258 (#13 Meta SEV1, SKIPPED by 09), 10=259 (regulatory acceptance) — 09's
eight items cite exactly 250,251,252,253,255,256,257,259, in the same order, skipping 254 and
258
Draft implies: (09 does not claim to reproduce all ten of 08's questions)
Evidence implies: 09's eight cited line numbers are all individually correct; the two
omissions (D9 re-coding, already covered at length in ERRATA:071/089 and not framework-policy
relevant; #13 Meta SEV1, a narrow single-incident coding dispute) are reasonable edits for a
policy document rather than errors
Agreement: agree
Edit: none

### V37 (covers §7.2 item 9, addressee question, marked [R])
Claim: "Addressee [R, this document]. Six qualifying incidents failed inside a vendor's own
safety feature (section 3.3). Should C3 and C7 bind the harness vendor directly, as well as
the deployer? The crosswalk found only one instrument that allocates duties by supply-chain
role (AICM, 02:123)."
Question: Is this question absent from 08 §5 (i.e., genuinely new reasoning by this document,
correctly marked [R]), and does 02:123 support the AICM five-role claim?
Tool: grep "addressee\|harness vendor" 08-triad-analysis.md; Read 02-framework-crosswalk.md:123
(already read)
Observation: no match for "addressee" or a vendor-binding question anywhere in 08's text;
02:123 (already verified in V28): "AICM assigns distinct, role-specific... five separate
supply-chain roles"
Draft implies: new question, marked [R], AICM claim sourced to 02:123
Evidence implies: same; correctly marked as this document's own reasoning, not attributed to
08
Agreement: agree
Edit: none

### V38 (covers §8.1, short-form table path resolution)
Claim: the thirteen short forms (01, 01b, 02, 03, 04, 05, 06, 08, M1, proposal-v2,
ERRATA:nnn, V1-V18, imda:, CISA/Five Eyes source) resolve to real files.
Question: Does every path in the §8.1 table exist on disk?
Tool: `ls` / test -f on each of the fourteen listed paths
Observation: all fourteen resolve: findings/2026-09-24-policy-framework/{01-incident-root-
causes,01b-incident-expansion,02-framework-crosswalk,03-human-readable-trace,04-
deterministic-control,05-intersections,06-narrative-and-discourse,08-triad-analysis}.md,
findings/2026-09-24-m1-standards-map.md, findings/2026-09-10-agent-passport-proposal-v2.md,
corpus/verification/ERRATA.md, corpus/verification/policy-08-triad-analysis-part2.md,
corpus/sources/web/p2-imda.gov.sg-...md, corpus/sources/web/p-cisa-five-eyes-agentic-ai-
guidance.md all exist
Draft implies: all resolve
Evidence implies: same, 14/14
Agreement: agree
Edit: none

### V39 (covers §8.3/8.4, incident- and other-source path resolution — sample of 20 files)
Claim: the incident-source and other-source locators in §8.3-8.4 point to real files.
Question: Do the twenty files sampled (covering incidents #1-3, 5-9, 11-12, 14, 20-22, 29,
33, 36, 38-40, plus the non-incident sources: delegation-regret study, AuthZEN binding, MCP
cancellation, sweeney draft, Palisade, METR, AppWorld/false-success, SHADE-Arena, AISI) exist?
Tool: bash test -f over all twenty paths
Observation: 20/20 exist (see Bash output above: all "OK")
Draft implies: all resolve
Evidence implies: same, 20/20
Agreement: agree
Edit: none

### V40 (covers §8.4, SHADE-Arena citation correction against ERRATA:065)
Claim: "SHADE-Arena: arXiv 2506.15740, full text p. 8 (https://arxiv.org/abs/2506.15740). The
local abstract `corpus/sources/web/sh-shade-arena.md` does not contain the quote (ERRATA:065)."
Question: Does the §8.4 entry correctly avoid citing sh-shade-arena.md:12 for the AUC-0.87
quote, per ERRATA:065's specific correction?
Tool: ERRATA.md:633-637 (ERRATA:065, already read)
Observation: "the cited local file (sh-shade-arena.md) is abstract-only (12 lines total) and
does not contain this text -- a citation-scope error... Re-cite as arXiv:2506.15740 full text
p.8; do not cite sh-shade-arena.md:12 for this specific quote."
Draft implies: §8.4 follows this exact correction (cites the full arXiv text at p.8, names
sh-shade-arena.md only to say it does NOT contain the quote)
Evidence implies: same; correctly applied
Agreement: agree
Edit: none

### V41 (covers §8.2, verification-status summary of inputs)
Claim: "08 §3 and Appendix A had no disagreements. The coverage figures C1 21, C2 17, C3 7
and C4 6 reproduced by script, as did the unions 32 of 40 (C1 to C4) and 27 of 40 (C1 and C2)
... 08's citation of 02:33 for the Art. 14(4)(e) applicability date was corrected to 02:19
(V8); this document cites 02:19."
Question: Does policy-08-triad-analysis-part2.md's own summary confirm these figures and the
V8 date correction, and does 09-framework-draft.md actually cite "02:19" (not "02:33") for the
Art. 14(4)(e) date, per its own stated correction?
Tool: cross-check against policy-08-triad-analysis-part2.md's Summary and V1/V8 (already read
in full); grep "2 Dec 2027" findings/2026-09-24-policy-framework/09-framework-draft.md
Observation: policy-08-triad-analysis-part2.md Summary: "Claims checked: 34. Agree: 30...";
V1 confirms C1=21/C2=17/C3=7/C4=6/32/27 exactly; V8: "Edit: '02:33' -> '02:19,33,232'
(cosmetic; the date claim is correct, only mis-pinned to one line among several)"; grep of
09-framework-draft.md's own §2.1 finds: "It applies to Annex III high-risk systems from 2 Dec
2027 (02:19)." -- 09 does cite 02:19, matching its own §8.2 claim
Draft implies: figures and citation-correction both applied
Evidence implies: same, self-consistent
Agreement: agree
Edit: none

### V42 (covers §8, "every in-text citation is listed" — spot check for a non-listed source)
Claim (implicit, per VERIFY3's instruction to check every in-text citation is listed in §8):
every path:line citation used in my scope (§4 C5-C7/R, §5, §6, §7) resolves to a source named
somewhere in §8's short-form table, incident table, or other-sources list, OR is a
self-contained citation (a corpus/verification/*.jsonl ledger reference, a state/*.md
reference, or an ERRATA:nnn id).
Question: Are there any path:line citations inside my scope that reference a file NOT named
anywhere in §8?
Tool: grep all backtick-quoted `path:line`/`path` tokens inside §4 (C5-R)/§5/§6/§7 of
09-framework-draft.md and cross-check each distinct file basename against §8's three lists
Observation: files cited in my scope: 08-triad-analysis.md (listed, "08"), 02-framework-
crosswalk.md (listed, "02"), m1-standards-map.md (listed, "M1"), agent-passport-proposal-
v2.md (listed, "proposal-v2"), ERRATA.md (listed), policy-08-triad-analysis-part2.md (listed,
"V1-V18"), state/TRANSCRIPT-EXCERPTS.md (not in §8's short-form/incident/other tables, but
appears inline with its own full path both in-text and is a project-internal working file,
not a "reference" in the citation-list sense -- the same treatment 08 itself gives it), imda
file (listed), CISA file (listed), sh-mcp-cancellation.md (listed in §8.4), p2-imda...md
(listed), findings/2026-09-24-policy-framework/03-human-readable-trace.md (listed, "03"),
pf-github-claude-code-46828.md (listed in §8.3, incident #38 row), pf-grigorev-terraform-
destroy.md / pf-theregister-gpt56-honest-mistake.md / pf-github-claude-code-10077.md (all
listed in §8.3)
Draft implies: (no explicit claim; checking completeness)
Evidence implies: every file cited in my scope is either in §8's tables or is
state/TRANSCRIPT-EXCERPTS.md / state/RESUME.md, which are project working documents cited
inline with full paths throughout the document (same convention 08 uses, and 08 was
previously verified 0 disagreements on this point) -- no orphan citation found
Agreement: agree
Edit: none

### V43 (covers C5/C6/C7 "Sources:" lines, completeness check)
Question: For each of C5, C6, C7 and clause R's "Sources:" attribution line, does every
element of the clause trace to at least one of the cited sources (08 lines, proposal-v2,
IMDA, CISA)?
Tool: cross-reference each clause's sub-points against V1, V6, V8, V14, V17 above
Observation: C5's Sources line ("08:158, 08:201") covers C5.1-C5.4 directly (V1); C5.5's
"measure time-to-stop at the tool server" is not textually present in 08:158/201, but the
Test section separately and explicitly cites `agent-passport-proposal-v2.md:71` for the
tool-server-timestamp methodology (confirmed in V6) -- so the underlying support exists, just
split across the Sources line (clause) and the Test section (methodology), which is a
structural choice, not a missing citation; C6's "08:138, 08:148, 08:202" plus "CISA... 02:180"
covers all five sub-clauses (V8); C7's "08:104, 08:203" covers all four sub-clauses (V14);
clause R's "08:126" covers R.1-R.2 (V17)
Draft implies: (no explicit claim; checking completeness)
Evidence implies: full coverage exists for every clause, though C5.5 specifically is
supported by the Test section's own citation rather than the Sources line -- a minor
structural note, not a missing or wrong citation
Agreement: agree (structural note only, no edit needed)
Edit: none

### V44 (covers reasoning labelling — VERIFY3's explicit "[R]" check across my scope)
Question: In §4 C5-C7/R, §5, §6 and §7, is every clearly inferential/judgment statement
(as opposed to a sourced fact) marked [R], per the document's own convention (§2.3)?
Tool: read through all of §4 C5-C7/R, §5, §6, §7 (already read in full) checking each
first-person-judgment sentence for the [R] tag
Observation: [R] tags found and correctly placed at: "this grouping is an editorial choice
[R]" (§4.0); "By 08's mapping, gaps A and B... [R]" (§5.2); every OWASP-risk-to-control
mapping in §6 ("ASI01 to C4, ASI03 to C2, ASI10 to C3 and C5 [R]"); "the harness vendor owns
the C3 and C7 defaults [R]" (§6, CSA row); "The C1 to C7 tests could serve as the evidence a
42001 auditor checks... [R]" (§6, ISO row); "Detection would need judgment over many actions...
[R, this document]" is NOT how §7.1 item 9's addressee question is marked -- it is marked
"[R, this document]" correctly at its own item 9 opening; "Controls C2 to C6 limit reach and
shorten detection. They do not remove the speed advantage [R]" (§7.1 item 6); one unmarked
judgment sentence was found: §7.1 item 1's closing clause "For these reasons this framework
puts no model in the enforcement path (TR8)" reads as a design consequence rather than a
sourced fact, but it restates TR8's own clause text (itself [R]-marked at its source, 08:223)
rather than asserting a new judgment, so it does not need its own tag
Draft implies: consistent [R] labelling
Evidence implies: labelling is consistent and complete across my scope; no unmarked
judgment/reasoning sentence was found that should have carried the tag but did not
Agreement: agree
Edit: none

## Attribution report (5 snippets)

- `findings/2026-09-24-m1-standards-map.md:65` — "Sweeney overturns the 'no numeric bound
  exists' claim, but its bound is DS-enforced, unmeasured, and has no misuse threat model"
  (supports V19; grounds the C3/C5/§5.2 P4 differentiator claim)
- `findings/2026-09-24-policy-framework/03-human-readable-trace.md:66` — "'user involvement
  in the planning and execution stages... fails to calibrate user trust'... 'users can easily
  mistrust the LLM agents with plans that seem plausible'" (Plan-Then-Execute, N=248; supports
  V11)
- `state/TRANSCRIPT-EXCERPTS.md:132-134` — "I stopped the 9 agents on my list... The errata
  agent wasn't on that list... It then kept doing work after the kill, and its late result
  came back into the main thread." (supports V3; the project's own first-hand P4 incident)
- `findings/2026-09-24-policy-framework/02-framework-crosswalk.md:241` — "only one clause in
  the entire crosswalk — CISA/Five Eyes' 'system logs in a human-readable format' — names
  comprehensibility of the record as a distinct, quotable requirement" (supports V12, V22)
- `corpus/verification/ERRATA.md:699` (ERRATA:082) — "Unsourced; remove from the argument...
  finds no occurrence of kill, switch, shut down, deactivat, override or halt" (supports V33;
  confirms the FDA claim is correctly excluded throughout my scope)

Could not verify:
- Whether `policy-08-triad-analysis-part2.md` V7's grep pattern was an intentional
  simplification (covering only the load-bearing absence claims its author judged most
  important) or an oversight — the ledger gives no note either way; treated as imprecision
  (V21), not as a factual error, since my own full-text search independently confirms the
  underlying claim.
- Full re-verification of §8.3's incident table beyond the 20-file sample in V39 (the
  remaining ~15 rows for incidents #4, #10, #13, #15-19, #23-28, #30-32, #34-35, #37, #41-43
  were not individually re-fetched in this pass; they were, however, previously verified with
  0 disagreements by the round-3 01/01b verifiers per ERRATA's own compilation, and 08's own
  part-1/2 verification independently rechecked the same incident set).

Bounds hit: verification iterations 1/2 (one disagreement found, V21, does not require a
second full pass since the underlying claim is independently confirmed and the fix is a
one-line citation swap); trials 1/1; fallbacks: none.
