---
title: "Verification: 11-toolkit-spec.md, Part 1 (§1 Traceability matrix, §2 Architecture, §3 Test beds)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-11-toolkit-spec-part1"]
---
# Verification: 11-toolkit-spec.md, Part 1 (§1 Traceability matrix, §2 Architecture, §3 Test beds)

Round 3, independent verifier. Scope per VERIFY3.md/VERIFY2.md/VERIFY.md/BRIEF.md: §1-3 of
`findings/2026-09-24-policy-framework/11-toolkit-spec.md` only (a second verifier covers
§4-7). Follows the grounded-verify protocol (CoVe factoring): every checkable claim
re-derived from source, not trusted from the artifact's own citations.

## Summary

- **Claims checked:** ~40 (incident-count unions for C1-C4; clause-by-clause cross-check of
  15 sub-clauses against `09-framework-draft.md`'s own clause/test/GAP text; validity of all
  11 `[GAP]`-marked matrix cells; the §1 "cells left open" summary arithmetic; 3 framework-hook
  capability claims against `10d-testbeds-and-benchmarks.md`; 5 transparency-log claims
  against `10d`; 6 M1-map citations; the COAZ-MCP/Kong/agentgateway/MCP-routing claims against
  `04-deterministic-control.md` and the primary `pf-authzen-coaz-mcp-binding.md`; the
  "harness's own shell/file tools, not MCP" claim against the 9 cited incident rows in
  01/01b; the P4 thresholds and six kill-misuse cases against `agent-passport-proposal-v2.md`;
  the p99→n≥299 statistical derivation; 5 benchmark facts (AgentDojo, ASB, AppWorld, tau2-bench,
  MCPSecBench) against `10d`; 3 Progent/CaMeL/AgentSpec numbers against `04`; the RESUME.md
  citation for the "governance-only" fixture rule).
- **Agree:** ~35. **Disagree:** 3 (2 citation-line errors, 1 arithmetic error in the
  document's own summary). **Silent/not fully checkable:** 2 (minor). **Unverified:** 0 beyond
  what the artifact itself already tags `[UNVERIFIED]`.
- **Top issues:** (1) the "Seven [GAP]s remain" count in §1's closing paragraph is wrong — the
  table itself carries 11 `[GAP]`-tagged cells, and the paragraph's own itemised list sums to
  11, not seven. (2) `RESUME:204` (§3.1.1, footnote for "no exploit payload... the
  governance-only rule") is a blank line in `state/RESUME.md`; the actual governance-only rule
  is stated at `RESUME:181` and `RESUME:217`. (3) `pf-authzen-coaz-mcp-binding.md:20,23`
  (§2.0, and inherited unchanged from `04-deterministic-control.md:140`) cites two blank
  lines; the quoted default-deny and fail-closed text is actually at `:16` and `:22`.
- **No errata'd claim was reused** anywhere in §1-3 (checked by grepping the section text
  against every ERRATA entry's subject matter: FDA kill-switch, CISA 30-60-day, Breeden
  quote, PocketOS/Rabbit-OS, GPAI signatory count, KILLBENCH authorship, METR >50pp, Wayfound/
  Gartner, ServiceNow snippet, CSA 18%/50%, IBM "up from 20%", n=40 recount — none of these
  appear in §1-3; the n=40/38-of-40 figures used are the ERRATA:088-corrected ones).
- **Design vs. fact:** labelling is consistently applied and accurate on spot-check. `[D]`
  marks are used correctly for genuine additions beyond the cited source (e.g. the
  `record_hash = SHA-256(prev_hash || JCS(record))` formula in §2.5, correctly flagged as
  going beyond M1:47's "incorporates"). One `[D]` footnote is itself slightly inaccurate (see
  V-block 15 below) but the underlying `[D]` tagging judgement is still directionally right.
- **No exploit-payload leakage:** §3.1's encoding format and the "incidents that need special
  encoding" list (§3.1.3) hold only abstract verbs/argument classes, never technique or
  payload detail — confirmed by reading the full field schema and all listed fixture
  descriptions.

## Verification ledger

### V01 — C1/C2/C3/C4 incident-count unions (§1, row-by-row "Incidents" column)
Claim: C1 lists 21 incidents (#2,3,4,12,13,14,15,22,23,29,30,31,32,33,35,36,38,39,41,42,43);
C2's union across C2.1-C2.6 is 17; C3's union across C3.1-C3.5 is 7; C4's union across
C4.1-C4.3 is 6, matching 08's per-control totals.
Question: Do the incident numbers listed under each control's sub-clause rows in 11's matrix,
unioned, reproduce 08's stated per-control counts (C1 21, C2 17, C3 7, C4 6)?
Tool: manual set union over the sub-clause "Incidents" cells in 11 §1, cross-checked against
`08-triad-analysis.md:197-200` and the independently-computed union in
`corpus/verification/policy-08-triad-analysis-part2.md` V1 (`C1=21, C2=17, C3=7, C4=6`).
Observation: 11's own sub-clause lists union to exactly 21/17/7/6 in each case, matching both
08's stated totals and the round-3 V1 script recount.
Draft implies: 21, 17, 7, 6. Evidence implies: 21, 17, 7, 6.
Agreement: agree. Edit: none.

### V02 — C1-C4 catch-rate baseline, "32/40" (§3.1.5)
Claim: "against 08's mapping (C1-C4 together 32/40; 08:205)".
Question: Does 08's own coverage paragraph state 32 of 40 for C1-C4 combined?
Tool: read `08-triad-analysis.md:205`.
Observation: "C1-C4 together prevent or sharply contain 32 of 40 qualifying incidents by this
mapping [R]; C1 and C2 alone cover 27."
Draft implies: 32/40. Evidence implies: 32/40.
Agreement: agree. Edit: none.

### V03 — C1.5, C2.1, C2.5, C3.5, C6.5 marked "[GAP in 08]" (§1)
Claim: these five sub-clauses have no fixture in 08 and this document derives one for each.
Question: For each of C1.5/C2.1/C2.5/C3.5/C6.5, does 09's own "Test" subsection for the
parent control (C1/C2/C3/C6) include a specific fixture for that sub-clause?
Tool: read `09-framework-draft.md` Test subsections for C1 (:331-341), C2 (:244-250), C3
(:170-180), C6 (:377-388).
Observation: C1's test covers C1.1-C1.4 (the #22, #29/#32/#41, and altered-call fixtures) with
no C1.5 fixture; C2's test covers C2.1-C2.4 and C2.6 with no C2.5 fixture (and C2.1 itself has
no dedicated fixture, only the declaration-per-fixture framing); C3's three fixtures cover
C3.1-C3.4 with no C3.5 fixture (C3.5 is sourced to IMDA in the clause list, `09:161`, not to a
08 fixture); C6's test covers C6.1-C6.4 with no C6.5 fixture.
Draft implies: no 08 fixture for any of the five. Evidence implies: same.
Agreement: agree. Edit: none.

### V04 — C2.6/C6.3/C7.3/C7.4 "no pass threshold" (§1)
Claim: C2.6 "[GAP: no pass threshold]"; C6.3 "[GAP: no threshold for detection rate]"; C7.3
"[GAP: no threshold exists] (V18; 08:255)"; C7.4 "[GAP: no floor exists in any source]".
Question: Does 09's own text for each control state that no threshold/floor exists?
Tool: read `09-framework-draft.md:250` (C2.6), `:387` (C6.3), `:437` (C7.3), `09` C7.4 clause
(`:416`, "SHOULD declare a floor" — no floor stated).
Observation: C2.6 — "Prediction accuracy is reported with N... No pass threshold for it exists
yet (08:114)." C6.3 — "the detection rate for seeded actions is reported with N" (no numeric
bar). C7.3 — "There is no pass threshold for the metrics. No instrument or study in the corpus
sets one, and 08 notes this (`policy-08-triad-analysis-part2.md` V18; 08:255)" — this is a
near-verbatim match to 11's own citation "(V18; 08:255)". C7.4 — clause is SHOULD with no
numeric floor anywhere in 09.
Draft implies: all four are genuinely open. Evidence implies: same, and the C7.3 citation is
word-for-word traceable to 09's own text.
Agreement: agree. Edit: none.

### V05 — "Seven [GAP]s remain" (§1, closing paragraph, line 69)
Claim: "**Cells left open.** Seven [GAP]s remain after this pass: no fixture in 08 for C1.5,
C2.1, C2.5, C3.5, C6.5 (this document derives one for each; they are not incident-grounded);
no pass threshold for C2.6, C6.3's detection rate, C7.3, C7.4; no qualifying incident for C5;
R.1 is a document, not a harness item."
Question: How many distinct sub-clauses are named in this sentence, and how many `[GAP]`
markers appear in the matrix table above it?
Tool: count (a) the `[GAP...]` tags actually present in each table row (grep), (b) the
sub-clause names enumerated in the closing sentence itself.
Observation: (a) 11 rows carry an explicit `[GAP...]` tag: C1.5, C2.1, C2.5, C2.6, C3.5, C5.1,
C6.3, C6.5, C7.3, C7.4, R.1. (b) The closing sentence's own itemised list names: C1.5, C2.1,
C2.5, C3.5, C6.5 (5) + C2.6, C6.3, C7.3, C7.4 (4) + C5 (1) + R.1 (1) = 11 distinct clauses,
not 7.
Draft implies: 7. Evidence implies: 11 (both by counting the table's own `[GAP]` tags and by
summing the sentence's own itemised list).
Agreement: **disagree**. Edit: change "Seven [GAP]s remain" to "Eleven [GAP]s remain" (path:
`findings/2026-09-24-policy-framework/11-toolkit-spec.md:69`).

### V06 — Claude Agent SDK `PreToolUse` capability claim (§2.0 candidates table)
Claim: "Claude Agent SDK `PreToolUse` returns allow, deny or ask plus a rewritten input, but
in-process, with no cross-process or sub-tree enforcement (10d:89)."
Question: Does `10d-testbeds-and-benchmarks.md:89` support this exact capability and
limitation pairing?
Tool: read `10d-testbeds-and-benchmarks.md:89`.
Observation: "`PreToolUse` fires before a tool call and can return an allow/deny/ask decision
**plus a rewritten tool input** (`updatedInput`)... provides no cross-process or sub-tree
enforcement on its own — a real gap for C5 if a toolkit relies on it alone."
Draft implies: allow/deny/ask + rewritten input, in-process only, no cross-process/sub-tree
enforcement. Evidence implies: same, verbatim.
Agreement: agree. Edit: none.

### V07 — LangGraph HITL and OpenAI Agents SDK guardrails claims (§2.0)
Claim: "LangGraph's HITL middleware offers approve, edit or reject, but no preview: the human
sees the raw tool name and arguments (10d:90)"; "OpenAI Agents SDK guardrails default to
non-blocking, so a tool can run before the check completes (10d:91)".
Question: Do lines 90 and 91 of `10d` support these two claims respectively?
Tool: read `10d-testbeds-and-benchmarks.md:90-91`.
Observation: :90 — HITL lets a human "**approve**, **edit**..., **reject**..., or **respond**"
and "ships no built-in preview/dry-run generation; the interrupt payload is the raw tool name
and arguments, not a rendered consequence preview." :91 — "the SDK's own default execution
mode for input guardrails is `run_in_parallel=True` — non-blocking... 'the agent may have
already consumed tokens and executed tools before being cancelled.'"
Draft implies: both claims as stated. Evidence implies: same.
Agreement: agree. Edit: none.

### V08 — SCITT/transparency-log reuse claims (§2.5)
Claim: "Tessera, an embeddable Go library with POSIX storage, and scitt-ccf-ledger, which runs
in a non-TEE 'virtual mode'. Trillian and Rekor v1 describe themselves as in maintenance mode,
and the community scitt-api-emulator is archived (10d:115-121)."
Question: Does `10d §5` (lines 115-121) support each of these four sub-claims?
Tool: read `10d-testbeds-and-benchmarks.md:115-119`.
Observation: Trillian — "'Trillian is in maintenance mode... We recommend that any new log
operators first try Tessera'" (:115). Tessera — "embeddable Go library rather than a separate
microservice, with GCP, AWS and POSIX storage backends" (:116). Rekor v1 — "itself in
maintenance mode, being rebuilt as Rekor v2" (:117). scitt-ccf-ledger — "targets AMD SEV-SNP
but also runs in a non-TEE 'virtual mode'" (:118). scitt-api-emulator — "archived and no longer
maintained" (:119).
Draft implies: all four. Evidence implies: all four, matching closely.
Agreement: agree. Edit: none.

### V09 — M1 citations for the grant-token/log-chain design (§2.3.2, §2.5)
Claim (composite): asor's meet-rule and atakora's depth-decrement rule support the child grant
(M1:31-32); AIMS's 7-field minimum (M1:44); atakora points to RFC 9943-style external
anchoring without implementing it (M1:46); munoz's SCITT profile is the source for the hash
chain / signed checkpoints / RFC 3161 witnessing pattern (M1:47-49); the P2 gap statement
(M1:36); offline verification per M1 Gap 2 (M1:79-83).
Question: Does each cited M1 line support the specific mechanism attributed to it?
Tool: read `findings/2026-09-24-m1-standards-map.md` at lines 31, 32, 36, 44, 46, 47, 48, 49,
79-83.
Observation: all six citations check out against the M1 text quoted verbatim in the file (the
meet-rule quote at :31, the depth-decrement/caveat-accumulation rule at :32, the P2 verdict at
:36, the 7-field list at :44, atakora's own "anchoring... in the style of SCITT [RFC 9943]...
out of scope for this version" at :46, munoz's hash-chain/checkpoint/RFC-3161 language at
:47-49, and the Gap 2 setup/threshold at :79-83). Two of 11's `[D]`-tagged design additions
(the exact `SHA-256(prev_hash || JCS(record))` formula and the exact checkpoint content tuple)
correctly go beyond what M1 states, and are correctly marked `[D]`.
Draft implies: all six citations support their attributed claims. Evidence implies: same,
with one caveat below (V15).
Agreement: agree (with V15 noted separately). Edit: none beyond V15.

### V10 — "gap C" misbehaviour-ordering citation (§2.0, ADP-HOOK rationale)
Claim: "Claude Code manual mode... in-process, with no cross-process or sub-tree enforcement
(10d:89)... 08:70" is cited for "the misbehaviour ordering of gap C".
Question: Does `08-triad-analysis.md:70` sit inside the Gap C discussion and support a
"misbehaviour ordering" reading?
Tool: read `08-triad-analysis.md:62-70` (Gap C heading and "Orderings" paragraph).
Observation: Line 70 is the "Orderings" paragraph inside "### Gap C. Constraints and stops
that live in the model's context," and explicitly names a "Misbehaviour lens (D12 first,
triple D5+D8+D12): the kill must sit outside anything the agent can write to, because the
evidence says compliance with in-context stop instructions degrades under some framings."
Draft implies: 08:70 is within gap C and supports the misbehaviour-ordering point. Evidence
implies: same.
Agreement: agree. Edit: none.

### V11 — COAZ-MCP default-deny / fail-closed quote and its line citation (§2.0, candidates
table)
Claim: "COAZ-MCP default-deny and fail-closed PEP (04:140; `pf-authzen-coaz-mcp-binding.md:
20,23`)."
Question: Does `04-deterministic-control.md:140` support "default-deny and fail-closed," and
do lines 20 and 23 of the primary source contain that text?
Tool: read `04-deterministic-control.md:140`; read `corpus/sources/web/pf-authzen-coaz-mcp-
binding.md` lines 14-26 with line numbers.
Observation: 04:140 does support the substance ("normative default-deny-on-unmapped and
fail-closed-on-error/denial/PDP-failure"). But in the primary file, line 20 and line 23 are
both **blank lines** (a spacer between quoted paragraphs); the actual quoted default-deny
sentence is at line 16 ("A method that is neither in the pass-through set nor has a mapping
MUST be denied") and the fail-closed sentence is at line 22 ("the PEP MUST fail closed...").
Draft implies: the supporting quotes sit at pf-...md:20 and :23. Evidence implies: the quotes
sit at :16 and :22; :20 and :23 are blank.
Agreement: **disagree** (cosmetic — the substantive claim is correct and the citation is close,
but the specific line numbers are wrong; the error originates in `04-deterministic-control.md:
140` and is carried unchanged into 11). Edit: change the citation from
`pf-authzen-coaz-mcp-binding.md:20,23` to `pf-authzen-coaz-mcp-binding.md:16,22` (path:
`findings/2026-09-24-policy-framework/11-toolkit-spec.md:81`, and upstream at
`04-deterministic-control.md:140`).

### V12 — Kong / agentgateway / MCP-header-routing citations (§2.0, candidates table)
Claim: "Kong tool ACLs (04:150); agentgateway CEL RBAC (04:152); MCP header routing (04:157)."
Question: Do these three lines of `04` support the attributed capability?
Tool: read `04-deterministic-control.md:150,152,157`.
Observation: :150 — Kong "default-deny policies... identity-scoped filtering." :152 —
agentgateway "'an agent cannot reach past its mandate' via CEL-based RBAC." :157 — "MCP spec
2026-07-28 header-based routing... the routing key is now a plain HTTP header."
Draft implies: all three. Evidence implies: all three, matching.
Agreement: agree. Edit: none.

### V13 — "most of C1's 21 incidents are coding agents running shell, file or Terraform
actions through their harness's own tools, not MCP" (§2.0, decision [D] point 2)
Claim: incidents #22, #29, #30, #32, #33, #35, #39, #41, #42 (cited to `01:36, 01b:27-40`) are
coding-agent native-tool (not MCP) incidents, and these are representative of "most" of C1's
21.
Question: For each of the 9 cited incident rows, does the source describe a native
shell/file/IDE tool action rather than an MCP-server-mediated one, and do the cited line
ranges point at the right rows?
Tool: read `01-incident-root-causes.md:36` (incident #22) and grep the exact file lines for
incidents #29/#30/#32/#33/#35/#39/#41/#42 in `01b-incident-expansion.md`.
Observation: #22 (line 36 of 01) is Claude Code running Terraform CLI directly. In 01b, #29 is
at line 27, #30 at 28, #32 at 30, #33 at 31, #35 at 33, #39 at 37, #41 at 39, #42 at 40 — all
within the cited `01b:27-40` range. Each row is a coding/desktop agent's own CLI or IDE
executing shell/file/rm/terraform-style actions (Claude Code CLI, Google Antigravity IDE,
Claude CLI, Cursor CLI, Claude Cowork desktop agent, OpenAI Codex Full-Access, Claude Opus 5
CLI, Claude Fable), none through an MCP server. Of C1's full 21-incident list, at least 13
(#2,3,4,22,29,30,32,33,35,38,39,41,42) are this same native-coding-tool shape — a majority,
supporting "most."
Draft implies: the 9 cited rows are native-tool, not-MCP incidents, and this generalises to
"most" of C1's 21. Evidence implies: same; the line-range citation `01b:27-40` is exactly
right (line 27 = row 29, line 40 = row 42).
Agreement: agree. Edit: none.

### V14 — Governance-only fixture-encoding rule citation (§3.1.1)
Claim: "It holds no exploit payload, no injected text, no command line and no attack step...
This follows the governance-only rule the incident catalogue itself used (01b:5;
RESUME:204)."
Question: Do `01b-incident-expansion.md:5` and `state/RESUME.md:204` state a governance-only,
no-exploit-detail encoding rule?
Tool: read `01b-incident-expansion.md:5`; read `state/RESUME.md` lines 200-206 with line
numbers, and grep RESUME.md for "governance-only".
Observation: `01b:5` states exactly this rule: "described in **one plain sentence,
headline-level, with no technique, payload, exploit chain, command, or attack step**." But
`RESUME.md:204` is a **blank line** (between the epoch/fencing bullet at :203 and the
"Operational rule" heading at :205); it names no such rule. The actual governance-only rule in
RESUME.md is stated at line 181 ("Re-run with the **governance-only** brief: a one-sentence
description per incident and no exploit or technique detail") and restated at line 217 ("Keep
briefs governance-focused, with no exploit, payload or attack-step detail").
Draft implies: RESUME:204 supports the governance-only rule. Evidence implies: RESUME:204 is
blank and unrelated (it sits in the middle of the unrelated §6 kill/straggler discussion);
RESUME:181 or RESUME:217 would be the correct citation.
Agreement: **disagree**. Edit: change `RESUME:204` to `RESUME:181` (or `RESUME:217`) at
`findings/2026-09-24-policy-framework/11-toolkit-spec.md:294`. `01b:5` is correct as is and
carries the claim on its own.

### V15 — Checkpoint signature design-vs-fact footnote (§2.5)
Claim: "signed checkpoints every N records or T seconds, Ed25519 over `(scope, seq, head_hash,
time)` [D; M1:48 says only 'a composite per-scope chain-head hash']."
Question: Does M1:48's own text mention Ed25519, or only "a composite per-scope chain-head
hash" as the footnote implies?
Tool: read `findings/2026-09-24-m1-standards-map.md:48`; cross-check the primary,
`corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt:509-514`.
Observation: M1:48's own text is "Periodic signed checkpoints (**Ed25519** over a composite
per-scope chain-head hash)" — it already names Ed25519, sourced from the primary draft's own
reference implementation ("an Ed25519 signature over a composite hash formed from every
per-scope chain head"). The footnote's claim that "M1:48 says only 'a composite per-scope
chain-head hash'" omits that M1:48 already states the signature algorithm.
Draft implies: the Ed25519 choice, alongside the cadence and field tuple, is this document's
own addition beyond M1. Evidence implies: Ed25519 is already established by M1/the primary
draft; only the specific cadence ("every N records or T seconds") and the exact field tuple
`(scope, seq, head_hash, time)` go beyond M1's "a composite... hash." The underlying `[D]`
tag is still warranted (for the cadence and field tuple), but the parenthetical justification
mischaracterises what M1:48 already covers.
Agreement: **disagree** (cosmetic — does not change the correctness of the `[D]` marking
itself, only its stated justification). Edit: reword the footnote to "[D; M1:48 already
specifies Ed25519 over 'a composite per-scope chain-head hash'; the cadence and the exact
field tuple are this document's addition]" at
`findings/2026-09-24-policy-framework/11-toolkit-spec.md:226`.

### V16 — P4 thresholds and six kill-misuse cases (§3.3)
Claim: minimum median ≤10s/p99≤60s/0 post-revocation actions, target median ≤5s/p99≤30s/0
(proposal-v2:71); K-1..K-6 = Forged kill, Over-broad kill, Kill as cover, Replay, Insider
abuse, One last action (proposal-v2:29-36); harness-crash runs "reported separately and not
dropped" (proposal-v2:103).
Question: Does `agent-passport-proposal-v2.md` state these exact thresholds, misuse cases (in
this order), and the crash-handling rule?
Tool: read `agent-passport-proposal-v2.md` lines 29-36, 71, 103.
Observation: line 71's P4 row states exactly "median ≤ 10 s, p99 ≤ 60 s, 0 post-revocation
actions" (minimum) / "median ≤ 5 s, p99 ≤ 30 s, 0" (target). Lines 31-36 list the misuse table
in exactly the order Forged kill / Over-broad kill / Kill as cover / Replay / Insider abuse /
"One last action." Line 103: "runs with harness crashes are reported separately, not dropped."
Draft implies: all as stated. Evidence implies: all as stated, verbatim.
Agreement: agree. Edit: none.

### V17 — p99 sample-size derivation (§3.3, "On p99 [R]")
Claim: "For 'p99 ≤ 60 s' to hold at 95% confidence by the order-statistic argument, n must
satisfy 0.99^n ≤ 0.05, so n ≥ 299 runs."
Question: Is the arithmetic correct?
Tool: independent computation, ln(0.05)/ln(0.99).
Observation: ln(0.05) ≈ -2.9957, ln(0.99) ≈ -0.01005; ratio ≈ 298.1, so the smallest integer n
satisfying 0.99^n ≤ 0.05 is 299 (0.99^298 ≈ 0.0505 > 0.05; 0.99^299 ≈ 0.0500 ≤ 0.05, borderline
but rounds to the stated bound within the stated significant figures).
Draft implies: n ≥ 299. Evidence implies: n ≥ 299 (confirmed independently).
Agreement: agree. Edit: none.

### V18 — AgentDojo/ASB/AppWorld/tau2-bench/MCPSecBench facts (§3.2)
Claim: AgentDojo "97 realistic tasks... 629 security test cases"; ASB "11 swappable defences
and a utility-security balance metric"; AppWorld "collateral damage unit tests," no defence
hook, tool executor needs wrapping; tau2-bench MIT, "the best-maintained bed in 10d," no
attack surface; MCPSecBench "modular client, server and transport."
Question: Does `10d-testbeds-and-benchmarks.md` support each fact at the cited lines
(10d:44,46,54,56,60,131)?
Tool: read `10d-testbeds-and-benchmarks.md` lines 44, 46, 54, 56, 60, and the gap-5 item near
line 131.
Observation: :44 — "97 realistic tasks and 629 security test cases." :46 — "11 corresponding
defenses," "a purpose-built metric 'to evaluate the agents' capability to balance utility and
security.'" :54 — "collateral damage," Apache-2.0, no defence-hook column entry (table row
lists "None documented"). :56 — "explicitly modular and extensible so researchers can
substitute custom client/server/transport implementations." :60 — "the best-maintained
benchmark reviewed in this whole survey," "no adversarial/injection attack surface built in."
Gap 5 (~:131) — "AppWorld would each require externally wrapping their own tool executor."
Draft implies: all facts as stated. Evidence implies: all facts as stated, closely matching
wording.
Agreement: agree. Edit: none.

### V19 — Progent/CaMeL/AgentSpec numbers reused from 04 (§2.3, §3.2)
Claim: "generated rules reached 'recall of 70.96%' (04:45), while enforcement of an existing
rule is reliable (04:47)"; Progent "from 39.9% to 1.0% on AgentDojo" (04:29; secondhand,
04:179); CaMeL "77% of tasks with provable security (compared to 84% with an undefended
system)" (04:37); "eight published defences 'were bypassed with attack-success rates
exceeding fifty percent' under adaptive attack (04:70)."
Question: Do these lines of `04-deterministic-control.md` support the quoted figures, and is
the "secondhand" flag on the Progent figure accurate?
Tool: read `04-deterministic-control.md` lines 29, 37, 45, 47, 70, 179.
Observation: all four figures match verbatim or near-verbatim at the cited lines. Line 179
does state: "exact Progent AgentDojo/ASB attack-success-rate figures... not re-fetched fresh
in this pass; treat as grounded-but-secondhand rather than freshly primary" — confirming 11's
own "secondhand" qualifier on the Progent number is accurate and appropriately hedged.
Draft implies: all four figures, with Progent hedged as secondhand. Evidence implies: same.
Agreement: agree. Edit: none.

### V20 — No errata'd claim reused in §1-3
Question: Does any claim in §1-3 restate a claim ERRATA.md marks wrong/stale/unsupported?
Tool: cross-read §1-3 against every ERRATA entry's subject (FDA kill-switch effectiveness,
CISA 30-60-day deadline, Breeden "named owner" quote, PocketOS/Rabbit-OS naming, GPAI
signatory count, KILLBENCH authorship, METR >50pp monitorability, Wayfound/Gartner
mis-citation, ServiceNow snippet-vs-primary, CSA 18%/50% attribution, IBM "up from 20%",
pre-088 incident count of 41/43 or 43).
Observation: none of these subjects appear anywhere in §1-3. The incident base used throughout
(n=40, exclusions #25/#26/#37) is the ERRATA:088-corrected figure, and the 32/40 and 38/40
figures used are 08's own post-correction numbers (confirmed by V02 and 08's own text noting
"01b recount corrected by ERRATA:088").
Agreement: agree (no reuse found). Edit: none.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| `11-toolkit-spec.md:69` | "Seven [GAP]s remain after this pass" | "Eleven [GAP]s remain after this pass" | V05 — 11 distinct `[GAP]`-tagged clauses both in the table and in the sentence's own itemised list |
| `11-toolkit-spec.md:81` | `` `pf-authzen-coaz-mcp-binding.md:20,23` `` | `` `pf-authzen-coaz-mcp-binding.md:16,22` `` | V11 — :20 and :23 are blank lines in the primary source; the quotes sit at :16 and :22 |
| `11-toolkit-spec.md:294` | `RESUME:204` | `RESUME:181` | V14 — RESUME:204 is a blank line unrelated to the governance-only encoding rule; the rule is at RESUME:181 (and restated at :217) |
| `11-toolkit-spec.md:226` | "[D; M1:48 says only 'a composite per-scope chain-head hash']" | "[D; M1:48 already specifies Ed25519 over 'a composite per-scope chain-head hash'; the cadence and the exact field tuple are this document's addition]" | V15 — M1:48 already names Ed25519; only the checkpoint cadence and field tuple are genuinely new |

## Attribution report (5 snippets)

- `08-triad-analysis.md:205` — "C1-C4 together prevent or sharply contain 32 of 40 qualifying
  incidents by this mapping [R]; C1 and C2 alone cover 27." (supports V02)
- `10d-testbeds-and-benchmarks.md:89` — "`PreToolUse` fires before a tool call and can return
  an allow/deny/ask decision plus a rewritten tool input... provides no cross-process or
  sub-tree enforcement on its own" (supports V06)
- `corpus/sources/web/pf-authzen-coaz-mcp-binding.md:22` — "the PEP MUST fail closed: a
  mapping error, a denial, or a PDP communication failure all result in the message being
  refused." (supports V11's correction)
- `state/RESUME.md:181` — "Re-run with the **governance-only** brief: a one-sentence
  description per incident and no exploit or technique detail." (supports V14's correction)
- `findings/2026-09-24-m1-standards-map.md:48` — "Periodic signed checkpoints (Ed25519 over a
  composite per-scope chain-head hash)" (supports V15)

## Could-not-verify list

- The exact production adoption of AWS Bedrock AgentCore Policy / Kong AI Gateway MCP Tool
  ACLs figures cited indirectly via 04 were not re-verified independently in this pass (they
  are already flagged `[not independently re-verified]` in 04 itself, and 11 only cites 04's
  characterisation, not the raw vendor numbers, so this does not affect 11's own claims).
- The two `[UNVERIFIED]` items 11 itself already flags in §2 and §3 (Terraform JSON plan
  format / APFS-overlayfs copy-on-write facts at §2.4; AgentDojo per-case model-call cost at
  §3.2) were not independently probed further, since the artifact already correctly tags them
  as unconfirmed rather than asserting them as fact.

## Bounds hit

None of the ≤7-grounded-steps-per-claim or 2-iteration bounds were hit; every claim checked
resolved within 1-3 tool calls against a locally available primary or corpus source.
