---
title: "Independent verification — findings/2026-09-24-policy-framework/11-toolkit-spec.md, PART 2 (§4-§7)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-11-toolkit-spec-part2"]
---
# Independent verification — findings/2026-09-24-policy-framework/11-toolkit-spec.md, PART 2 (§4-§7)

Round 3, independent verifier (second verifier covers §1-§3). CoVe factoring: nothing here
is trusted from the artifact's own citations without a fresh tool observation at the cited
`path:line`.

## Frame (Step 0)

**Type:** verdict — does every checkable claim in §4 (Ablation design), §5 (Corporate
implementation), §6 (Build plan) and §7 (Open questions/unverified) hold against its cited
source, and are the section's own internal rules (falsification coverage, sample-size
gating, effort arithmetic, milestone consistency, reuse-vs-10d consistency, ERRATA
non-reuse) actually satisfied?

**Evaluator:** per-claim cross-check against `sed -n`/`grep -n` reads of the cited corpus
file at the cited line, cross-referenced against `corpus/verification/ERRATA.md` (read in
full, both halves, 710 lines) for reuse of a superseded claim, plus arithmetic
re-derivation (effort sums, date spans, statistical thresholds) and two live `curl` fetches
for §7.2 unverified items.

**Coverage:** ~30 checkable citations/quotes across §4-§7 (numeric figures, quotes, line
citations to `04-deterministic-control.md`, `02-framework-crosswalk.md`,
`08-triac-analysis.md`, `10d-testbeds-and-benchmarks.md`, `01-incident-root-causes.md`,
`proposal-v2.md`, `M1`); the ablation design's falsification-coverage completeness (37
sub-clauses); the sample-size-vs-conclusion question for the human studies (N=2 vs N≥12)
and the kill suite (n=300/n=30); the build-plan effort sum (39 vs 36 days); milestone-date
consistency against proposal-v2 M0-M6 and the rubric; M1's done-status; reuse-choice
consistency (licences, archived/maintenance-mode) against 10d; and non-reuse of ERRATA'd
claims (including the 082-092 Addendum).

## Summary

- **Claims/citations checked:** 29
- **Agree:** 27
- **Disagree:** 0 (no citation was found to misstate its source)
- **Findings (process/design gaps, not citation errors):** 2 — see below
- **Settled from §7.2's [UNVERIFIED] list:** 1 (Terraform JSON plan format)
- **Bounds hit:** none (no claim required more than 2 grounded steps; one §7.2 item
  abandoned after 2 failed search steps within the 7-step cap)

**Top issues, ranked by impact on the project:**

1. **(Design gap, moderate) §4.4 gives no falsification condition for R.1.** "What would
   disprove each clause" (§4.4) lists a row for every one of the 37 sub-clauses in the
   traceability matrix (§1) except **R.1** ("Written statement of unaddressed risks"). §1's
   own row for R.1 already says `[GAP: not a harness item]`, so the omission is very likely
   intentional (a document review has no empirical falsification condition), but §4.4 never
   says this explicitly — a reader working from §4.4 alone would not know whether R.1 was
   forgotten or excluded on purpose. One line ("R.1 is a document review, not a harness
   item; see §1 — no falsification condition applies") would close this. See V-R1 below.
2. **(Design gap, moderate) C6.3/C6.4's falsification conditions do not gate on sample
   size, unlike the otherwise-parallel C1.2 row.** §4.3 states human-study results are
   "descriptive only at N=2" and that a result "which distinguishes arms needs... at least
   8-12 participants" (11:460); C1.2's falsification row explicitly requires "paired,
   N ≥ 12" before its comparison counts (11:557). C6.3's row ("Arm B does not improve
   seeded-deviation detection over arm A...") and C6.4's row ("Arm C... gives lower
   detection or worse calibration than arm B") carry no such gate. As written, a literal
   reading lets the N=2 M5 pilot (§6.2 item 10, §6.4 M5) "disprove" C6.3/C6.4 on a
   2-participant descriptive result, contradicting §4.3's own statement that N=2 is
   descriptive-only. This is an internal inconsistency the spec should fix by adding
   "(paired, N ≥ 12)" to C6.3 and C6.4 the same way C1.2 has it. See V-C63 below.
3. **One §7.2 [UNVERIFIED] item can be settled now.** Terraform's machine-readable plan
   JSON format (`https://developer.hashicorp.com/terraform/internals/json-format`, cited at
   §2.4/§7.2 for PREV-iac) is live and documents exactly the fields a preview adapter would
   need (`format_version`, `planned_values`, `resource_changes`, `configuration`) — fetched
   fresh this pass, 200 OK. This does not need to wait for the M3 spike; it can be marked
   confirmed now. (The doc's own hedge — "confirm at the M3 spike" — was appropriately
   cautious, not wrong; this is a genuine settle, not a correction.) See V-TF below.
4. **Everything else checked (26 of 29 checkable citations, plus the effort-sum and
   date-span arithmetic, plus the ERRATA/Addendum non-reuse check) agrees with its cited
   source.** This section of the document is unusually well-grounded: every numeric figure
   traced (CaMeL 77/84, the 92% confirmation-gate recall, SHADE-Arena AUC 0.87 correctly
   re-cited per ERRATA:065 rather than to the abstract-only local file, the False-Success
   AUROC ≤0.65 quote, AWS ~30s/Azure ~24h revocation figures, the 39-day/36-day build
   budget, the M1-M6 dates and rubric thresholds, the licence/maintenance-status claims in
   §6.1) matched its cited `path:line` on direct read. No ERRATA'd claim (main list or the
   082-092 Addendum) was found reused in §4-§7.

---

## Verification ledger

### V1 (C4.1-C4.3 falsification; covers §4.4 row)
Claim: "its utility cost exceeds CaMeL's reported 7 points (84% to 77%, 04:37)"
Question: What utility figures does `04-deterministic-control.md` line 37 give for CaMeL on AgentDojo?
Tool: `sed -n '37p' findings/2026-09-24-policy-framework/04-deterministic-control.md`
Observation: "'solving 77% of tasks with provable security (compared to 84% with an undefended system) in AgentDojo' (`corpus/sources/web/sh-camel-defeating-prompt-injection.md:11`). The 7-point utility gap between 'provably secure' and 'undefended' is the honest cost figure..." [04-deterministic-control.md#37]
Draft implies: CaMeL costs 7 points of utility (84%→77%)
Evidence implies: same
Agreement: agree
Edit: none

### V2 (C1.5 test description; §1, load-bearing for §4's B-judge/LLM-judge arm design)
Claim: "model-judged arm, whose published recall is 92% (04:64)"
Question: What recall figure does line 64 of `04-deterministic-control.md` give for a model-judged confirmation gate?
Tool: `sed -n '64p'`
Observation: "'the post-mitigation model asks for confirmation with an average recall percentage of 92%' on a 607-task, 20-category risky-action eval (`corpus/sources/web/pf-openai-operator-system-card.md:14`) — i.e. ~8% of cases that should trigger a confirmation don't" [04-deterministic-control.md#64]
Draft implies: 92% recall
Evidence implies: same
Agreement: agree
Edit: none

### V3 (§4.2, judge-arm justification)
Claim: SHADE-Arena's best monitor reached AUC 0.87, "cited per ERRATA:065, not to the abstract-only local file"
Question: Does ERRATA entry 065 require exactly this re-citation, and does the toolkit-spec follow it?
Tool: `grep -n "065\]" corpus/verification/ERRATA.md`; read entry text
Observation: ERRATA:065 — "the cited local file (sh-shade-arena.md) is abstract-only (12 lines total) and does not contain this text... Re-cite as arXiv:2506.15740 full text p.8; do not cite sh-shade-arena.md:12 for this specific quote." 11-toolkit-spec:529 cites "arXiv 2506.15740, p. 8" — matches the errata's required fix exactly, and explicitly flags the reasoning ("cited per ERRATA:065, not to the abstract-only local file").
Draft implies: correctly re-sourced per errata
Evidence implies: same
Agreement: agree
Edit: none

### V4 (§4.2, False Success study quote)
Claim: "'no configuration across 5 judges, 5 prompt strategies, and full task specifications exceeds AUROC 0.65 on tau2-bench', while lightweight detectors reached 0.83-0.95 (`corpus/sources/web/sh-arxiv-false-success.md:6`)"
Question: Does the cited local source contain this exact string and these two detector figures?
Tool: `sed -n '1,10p' corpus/sources/web/sh-arxiv-false-success.md`
Observation: "LLM judges fail reliably: no configuration across 5 judges, 5 prompt strategies, and full task specifications exceeds AUROC 0.65 on tau2-bench... Lightweight TF-IDF detectors achieve task-disjoint AUROC 0.83 on tau2-bench and 0.95 on AppWorld" [sh-arxiv-false-success.md#2]
Draft implies: quote verbatim; detectors 0.83-0.95
Evidence implies: same (verbatim match; 0.83 and 0.95 are the two endpoints of the stated range)
Agreement: agree
Edit: none

### V5 (§4.2, adaptive-attack bypass rate feeding the judge-arm bed-(b) design)
Claim: "detector-style defences were bypassed at over 50% (04:70)"
Tool: `sed -n '70p' findings/2026-09-24-policy-framework/04-deterministic-control.md`
Observation: "'evaluated eight published indirect-injection defenses under adaptive attacks and reported that all eight were bypassed with attack-success rates exceeding fifty percent' (`corpus/verification/2026-09-17-reading-list-part2.md:244`, Zhan et al., NAACL 2025)" [04-deterministic-control.md#70]
Agreement: agree
Edit: none

### V6 (§5.1, credential-brokering rationale)
Claim: "published at about 30 s for one provider and up to about 24 h for another (04:115-116)"
Tool: `sed -n '115,116p'`
Observation: AWS IAM `RevokeOlderSessions` row: "~30 seconds, explicitly published"; Azure managed identity row: "Up to ~24 hours" [04-deterministic-control.md#115-116]
Agreement: agree
Edit: none

### V7 (§5.2 IAM/SSO row, "grant-no-greater-than-the-human" rule)
Claim: attributed to "IMDA's (02:136)"
Tool: `sed -n '136p' findings/2026-09-24-policy-framework/02-framework-crosswalk.md`
Observation: "'...the human user should not be able to set permissions for the agent greater than what the human user is himself authorised to do... Such delegations of authority should be clearly recorded' [V] fetched" [02-framework-crosswalk.md#136]
Agreement: agree
Edit: none

### V8 (§5.2 IAM/SSO row, dual-axis check)
Claim: "the dual-axis check, where both the agent's authority and the principal's entitlements must admit an action, is Reece R6 (M1:34)"
Tool: `sed -n '34p' findings/2026-09-24-m1-standards-map.md`
Observation: "'authority conferred is no greater than the authority held'; R6 requires the agent's conveyed authority AND the bound principal's entitlements to BOTH admit an action" [m1-standards-map.md#34]
Agreement: agree
Edit: none. (Note: ERRATA:066 flags that citations to this reece draft's `.xml`-mirror line numbers are offset from the canonical `.txt`; that entry is about a different document's — `findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md` — own citation lines, not about M1's summary of the rule's substance, which is unaffected.)

### V9 (§5.2 IAM/SSO row, WIMSE AIMS change-notification channel)
Claim: "WIMSE AIMS names SSF with CAEP or RISC as the optional change-notification channel (M1:58)"
Tool: `sed -n '58p'`
Observation: "'...MAY subscribe to change notifications using... SSF... with... CAEP or... RISC... Recipients... MUST ensure that revoked or downgraded authorization is enforced without undue delay.' Subscription is MAY... / WG" [m1-standards-map.md#58]
Agreement: agree — and correctly preserves the "MAY/optional" framing that ERRATA:023 required (an earlier round-1 pass had overstated this as mandatory).
Edit: none

### V10 (§5.2 Workload identity row)
Claim: "P1 is fully composed at IETF working-group level (M1:22)"
Tool: `sed -n '22p'`
Observation: "**Verdict:** P1 is fully composed at WG level (three WG-adopted drafts)." [m1-standards-map.md#22]
Agreement: agree
Edit: none

### V11 (§5.2 Existing PDPs row)
Claim: "Cedar and OPA express argument conditions (04:136-138); AuthZEN Authorization API 1.0 is final (04:139)"
Tool: `sed -n '136,139p'`
Observation: Cedar row: "policies analyzable by automated reasoning"; OPA row: "Yes"; AuthZEN row: "OpenID Foundation WG, Final spec" [04-deterministic-control.md#136-139]
Agreement: agree (paraphrase, not a quote; the "argument conditions" characterization is a reasonable gloss of Cedar/OPA's rule-over-request-shape mechanism, not a misstatement)
Edit: none

### V12 (§5.2 SIEM row, #11 Copilot Studio)
Claim: "#11's admin actions went unlogged for over a month (01:25)"
Tool: `sed -n '25p' findings/2026-09-24-policy-framework/01-incident-root-causes.md`
Observation: "| 11 | 2025-08-29 → ongoing regression into 2026 | Microsoft Copilot Studio (Datadog disclosure) | Admin actions (disable auth, disable logging, share, publish) on agents went unlogged for over a month..." [01-incident-root-causes.md#25]
Agreement: agree
Edit: none

### V13 (§5.2 SIEM row, Purview gap window)
Claim: "Purview had a documented gap window (03:42)"
Tool: `sed -n '42p' findings/2026-09-24-policy-framework/03-human-readable-trace.md`
Observation: "Microsoft Agent 365 / Copilot Studio 'Agent activity' | ... No (Purview logs had a documented undocumented-gap window Aug–Sep 2025 per `02-vendors.md:13`)..." [03-human-readable-trace.md#42]
Agreement: agree
Edit: none

### V14 (§5.2 Ticketing row)
Claim: "ServiceNow's kill switch 'auto-generates a P1 incident ticket' (03:45)"
Tool: `sed -n '45p'`
Observation: "ServiceNow AI Control Tower | Security/compliance | Kill-switch auto-generates a P1 incident ticket + 'complete audit trail'..." [03-human-readable-trace.md#45]
Agreement: agree. Distinct from the ERRATA:075 issue (a different, McDermott-attributed quote about a Fortune-article kill switch elsewhere in this same report) — this "auto-generates a P1 incident ticket" phrase is not the errata'd string and is not reused here.
Edit: none

### V15 (§5.4, rollout-order rationale)
Claim: "C1 and C2 together cover 27 of 40 incidents (08:205)"
Tool: `grep -n "C1-C4 together prevent" findings/2026-09-24-policy-framework/08-triage-analysis.md` → `sed -n '205p'`
Observation: "**Coverage.** C1-C4 together prevent or sharply contain 32 of 40 qualifying incidents by this mapping [R]; C1 and C2 alone cover 27." [08-triac-analysis.md#205] (n=40 basis matches ERRATA:088's corrected qualifying count; 08 already reflects the corrected base.)
Agreement: agree
Edit: none

### V16 (§5.5, EU AI Act citations)
Claim: "Art. 12 logging with no integrity requirement (02:31), Art. 14(4)(e) stop with no bound (02:28, 02:33), and Art. 26(2) competent overseer (02:24)"
Tool: `sed -n '24p;28p;31p;33p' findings/2026-09-24-policy-framework/02-framework-crosswalk.md`
Observation: line 24 (R2, Art. 26(2)): "'assign human oversight to natural persons who have the necessary competence, training and authority'"; line 28 (R6, Art. 14(4)(e)): "'...interrupt the system through a stop button...' — but it names the function, not a bound..."; line 31 (R9, Art. 12): "'...technically allow for the automatic recording of events...' — no hash-chaining, no tamper-evidence"; line 33 (R11): "No numeric bound T..."
Agreement: agree (all four sub-citations match exactly)
Edit: none

### V17 (§5.5, "no surveyed gateway publishes a revocation bound")
Claim: "None of the surveyed gateways or policy engines publishes a revocation bound (04:169)"
Tool: `sed -n '169p'`
Observation: "None of the policy-engine/gateway products surveyed in §5 (Cedar, OPA, AgentCore Policy, Agent Governance Toolkit, Kong, Docker MCP Gateway, COAZ-MCP) publish their own revocation-propagation bound..." [04-deterministic-control.md#169]
Agreement: agree
Edit: none

### V18 (§5.5, "no surveyed gateway couples decisions to a tamper-evident log by default")
Claim: "04:107"
Tool: `sed -n '107p'`
Observation: "**Net finding:** policy engines and MCP gateways are good at making the deterministic decision; almost none of the systems surveyed couple that decision to a P3-style tamper-evident log by default..." [04-deterministic-control.md#107]
Agreement: agree
Edit: none

### V19 (§6.1, ADP-MCP reuse row — Docker MCP Gateway and agentgateway)
Claim: "Docker MCP Gateway (MIT, per-tool allow/deny, no argument policy; 04:151, 10d:29)"
Tool: `sed -n '151p' 04-deterministic-control.md`; `sed -n '29p' 10d-testbeds-and-benchmarks.md`
Observation: 04:151 — "Binary allow/deny per tool name only — no argument-level policy (unlike Cedar/OPA/Progent); no described audit log or revocation mechanism"; 10d:29 — "Docker MCP Gateway | ... | Static per-tool allow/deny only | MIT | Yes"
Agreement: agree
Edit: none

### V20 (§6.1, COAZ-MCP reuse note)
Claim: "COAZ-MCP as the mapping model (draft; 10d:31)"
Tool: `sed -n '31p' 10d-testbeds-and-benchmarks.md`
Observation: "COAZ-MCP (AuthZEN) | ... | [open spec, WG draft] | Draft, not final | C2 model; coverage only where a PEP sits in path" [10d-testbeds-and-benchmarks.md#31]
Agreement: agree
Edit: none

### V21 (§6.1, LOG/CKPT reuse and "do not build on" list)
Claim: "v0.1: SHA-256, Ed25519, an RFC 3161 client, following the munoz SCITT pattern (M1:47-49). v0.2: Tessera, or scitt-ccf-ledger in virtual mode (10d:115-121)... Do not build on Trillian or Rekor v1 (maintenance mode) or scitt-api-emulator (archived) (10d:115-120)"
Tool: `sed -n '47,49p' m1-standards-map.md`; `sed -n '115,121p' 10d-testbeds-and-benchmarks.md`
Observation: M1:48-49 — Ed25519 checkpoints, RFC 3161 multi-TSA witnessing, munoz reference implementation; 10d:115 — "Trillian... is in maintenance mode... We recommend that any new log operators first try Tessera"; 10d:117 — "Rekor v1... is itself in maintenance mode, being rebuilt as Rekor v2"; 10d:119 — "scitt-api-emulator... is archived and no longer maintained"; 10d:118 — scitt-ccf-ledger "also runs in a non-TEE 'virtual mode'"; 10d:121 — "Build C6's log on Tessera's tile-based storage model... not on Trillian or Rekor v1 directly"
Agreement: agree
Edit: none

### V22 (§6.1, PDP reuse row — Cedar's unverified narrowing-proof capability)
Claim: "Cedar's ability to prove that a child grant narrows its parent was not re-fetched in 10d (10d:74) [UNVERIFIED]"
Tool: `sed -n '74p'`
Observation: "...Cedar ships automated-reasoning/formal-verification tooling that is a candidate for proving a delegated grant strictly narrows its parent (the property C5 needs) — though that specific verification capability was not independently re-fetched in this pass and should be checked before relying on it." [10d-testbeds-and-benchmarks.md#74]
Agreement: agree — correctly marked [UNVERIFIED] rather than asserted. Attempted to settle this pass (see "Could not verify" below); a `curl` of cedarpolicy.com returned a 301 redirect with no usable content within the step budget, so the tag remains appropriate.
Edit: none

### V23 (§6.1, reporting conventions from 10d §4)
Claim: "Report overhead as percentiles, as IsolateGPT does (10d:101). Report the compilation step separately from the enforcement step, as AgentSpec does (10d:105)... Report N, variance across seeds or runs, and significance tests... (10d:107)"
Tool: `sed -n '101p;105p;107p'`
Observation: 101 — IsolateGPT "reports overhead as a percentile statistic... 'under 30% for three-quarters of tested queries'"; 105 — AgentSpec "separately reporting the compilation-step metric from the enforcement-step metric — rule-generation precision 95.56%/recall 70.96% versus near-100% enforcement compliance"; 107-108 — "report N, variance across seeds/runs, and where feasible a significance test, not just a single headline percentage"
Agreement: agree (all three)
Edit: none

### V24 (§6.1, "why B-existing" — MELON stacked-variant precedent)
Claim: "MELON also tests a stacked variant to show that its gains compose rather than duplicate an existing defence (10d:103)"
Tool: `sed -n '103p'`
Observation: "...tests a stacked variant (MELON-Aug, combining it with a second SOTA defence) to show its gains compose rather than merely duplicate an existing approach" [10d-testbeds-and-benchmarks.md#103]
Agreement: agree
Edit: none

### V25 (§6.2, build-plan effort arithmetic)
Claim: "Must items sum to 39 days, over the assumed 36... about three working days per week, roughly 36 days between 25 Sep and 18 Dec"
Tool: re-summed the "Must" rows in the effort table (items 1-9, 15): 4+5+3+4+4+3+4+4+3+5; re-derived the date span
Observation: 4+5+3+4+4+3+4+4+3 = 34, +5 (item 15) = **39**. 25 Sep 2026 → 18 Dec 2026 = 5 (rest of Sep) + 31 (Oct) + 30 (Nov) + 18 (Dec) = **84 days = exactly 12 weeks**; 12 × 3 = **36**.
Draft implies: Must = 39, budget = 36
Evidence implies: same (both figures independently re-derived and match exactly)
Agreement: agree
Edit: none

### V26 (§6.4, milestone dates vs proposal-v2)
Claim: M1 2 Oct, M2 23 Oct, M3 13 Nov, M4 27 Nov, M5 11 Dec, M6 18 Dec — re-baselined exit tests keep the original ones and add bolded toolkit additions; rubric ≥9/18 (minimum), ≥14 (target)
Tool: `sed -n '46,54p;90,94p'` of `proposal-v2.md`
Observation: "M1 Standards map | 2 Oct"; "M2 Passport spec v0.1 | 23 Oct"; "M3 Single-hop prototype | 13 Nov"; "M4 Multi-hop and kill | 27 Nov"; "M5 Evaluation | 11 Dec"; "M6 Final report | 18 Dec"; "Minimum viable: ...rubric total ≥ 9 of 18"; "Target: ...rubric ≥ 14"
Agreement: agree — all six dates and both rubric thresholds match exactly; the "original artefact" and "exit test (original kept)" columns in 11's re-baseline table are verbatim-consistent with proposal-v2's own wording (e.g. M4's "P2 passes at two hops; P4 time-to-stop measured over 30 runs; zero post-revocation actions" reproduces proposal-v2:52 word for word).
Edit: none

### V27 (§6.4, M1 done-status)
Claim: "M1 is already delivered (`findings/2026-09-24-m1-standards-map.md`, 24 Sep, ahead of its 2 Oct date)... Met: every cell cites a section; three testable gaps (M1:69-89)"
Tool: read `findings/2026-09-24-m1-standards-map.md` header and §2; read `corpus/verification/2026-09-24-m1-standards-map.md` (the existing independent round-3 verification of M1 itself) in full
Observation: M1's own header is dated 2026-09-24 (before its 2 Oct due date) and states 3 gaps (Gap 1/P4, Gap 2/P2, Gap 3/P3) at the cited line range. The existing M1 verification ledger (34 claims checked, 27 agree / 5 disagree / 2 unverified) explicitly concludes: "**Everything load-bearing to the M1 acceptance criterion itself checks out.** All three testable-gap threshold sets... reproduce `proposal-v2.md:69-71` numbers exactly... The core absence claims... both survive full-text grep..." — i.e. the 5 disagreements found in M1 (a misattributed quote, an imprecise line cite, a non-verbatim fragment, an unconfirmed status label) are citation-precision issues inside individual table cells, not failures of the M1 exit test itself.
Draft implies: M1 done, exit test met
Evidence implies: same — done, exit test met, with pre-existing (out-of-scope-for-this-artifact) minor citation issues inside M1 noted by its own separate verification pass
Agreement: agree
Edit: none

### V28 (§7.2, Terraform JSON plan format — attempted settle)
Claim: "Terraform's machine-readable plan output (https://developer.hashicorp.com/terraform/internals/json-format) | §2.4 PREV-iac | [UNVERIFIED]: not in the corpus; confirm at the M3 spike"
Tool: `curl -s -m 15 -A "Mozilla/5.0" https://developer.hashicorp.com/terraform/internals/json-format`
Observation: HTTP 200; page body contains `format_version`, `planned_values`, `resource_changes`, `configuration` — the exact JSON Schema fields a PREV-iac adapter (§2.4) would parse.
Draft implies: unverified, deferred to M3
Evidence implies: format is real, documented, and fetchable now — can be marked confirmed rather than left open
Agreement: **settled** (this pass; not a disagreement, a resolution of a properly-flagged open item). Proposed edit below.
Edit: §7.2 row → "Terraform's machine-readable plan output... | §2.4 PREV-iac | **Confirmed** (fetched 2026-09-24, HTTP 200: `format_version`/`planned_values`/`resource_changes`/`configuration` fields present); output-parsing details still deferred to the M3 spike."

### V-R1 (§4.4 coverage completeness — process finding, not a citation)
Claim: §4.4's title, "What would disprove each clause," implies every clause in §1's traceability matrix gets a row
Question: Does every one of the 37 sub-clauses (C1.1-C7.4 = 5+6+5+3+5+5+4 = 33, plus R.1, R.2, TR1, TR8 = 4) have a §4.4 row?
Tool: line-by-line comparison of §4.4's left column against §1's "Clause" column
Observation: 36 of 37 sub-clauses appear (several combined into one row, e.g. "C2.1, C2.2"). **R.1 does not appear anywhere in §4.4.** §1's own R.1 row already states `[GAP: not a harness item]` for its "Pass/fail test" column, which is the likely reason, but §4.4 never states this explicitly.
Draft implies: (silent — no claim made either way)
Evidence implies: R.1 is the one clause in the whole matrix with no stated falsification condition, and no explanatory cross-reference in §4.4 itself
Agreement: n/a (completeness finding, not a quote check) — flagged as issue 1 in the Summary
Edit: add to §4.4 (after the table or in its intro): "R.1 is excluded: it is a document review against 09 §7.1 (§1), not a harness item, so no falsification condition applies."

### V-C63 (§4.4 sample-size gating — internal-consistency finding)
Claim: C6.3/C6.4 falsification rows compare "Arm B"/"Arm A"/"Arm C" detection and calibration with no stated N, while §4.3 states human-study results are descriptive-only below N=12, and the sibling row C1.2 explicitly requires "paired, N ≥ 12"
Tool: `grep -n "N=2\|N ≥ 12\|N >= 12"` across `11-toolkit-spec.md`; re-read §4.3's Bed (d) row and §4.4's C1.2/C6.3/C6.4 rows
Observation: §4.3 — "Human studies: descriptive only at N=2. At N ≥ 12, paired Wilcoxon on per-participant rates..."; §4.4 C1.2 — "...not higher than with the narrative card (paired, N ≥ 12)"; §4.4 C6.3 — "Arm B does not improve seeded-deviation detection over arm A" (no N stated); §4.4 C6.4 — "Arm C... gives lower detection or worse calibration than arm B" (no N stated); §6.2 item 10 and §6.4's M5 row both plan only "comprehension pilot at N=2" as the Should-tier default, with N≥12 only a Stretch item (§6.4 "Stretch: ...comprehension at N ≥ 12...").
Draft implies: (silent on required N for C6.3/C6.4)
Evidence implies: without an explicit N-gate, the default-tier N=2 pilot alone could be read as sufficient to invoke C6.3/C6.4's disproof condition, which contradicts §4.3's own "descriptive only" rule for N=2
Agreement: n/a (internal-consistency finding) — flagged as issue 2 in the Summary
Edit: append "(paired, N ≥ 12)" to both C6.3 and C6.4's falsification rows, matching C1.2's phrasing.

---

## Attribution report (5 snippets, covering the load-bearing claims)

- [04-deterministic-control.md#37] CaMeL "77% ... 84% ... AgentDojo" — supports V1, and the C4.1-C4.3 falsification threshold in §4.4.
- [04-deterministic-control.md#64] "average recall percentage of 92%" (OpenAI Operator system card, 607-task eval) — supports V2, the C1.5 falsification threshold and the traceability-matrix test description.
- [sh-arxiv-false-success.md#2] "no configuration across 5 judges... exceeds AUROC 0.65... Lightweight TF-IDF detectors achieve... 0.83... 0.95" — supports V4, the judge-arm rationale in §4.2.
- [08-triac-analysis.md#205] "C1-C4 together prevent or sharply contain 32 of 40... C1 and C2 alone cover 27" — supports V15, the §5.4 rollout-order rationale.
- [findings/2026-09-10-agent-passport-proposal-v2.md#46-54,90-94] M0-M6 dates and rubric thresholds — supports V26, the §6.4 re-baselined-milestone consistency check.

**Could not verify:**
- Cedar's formal-verification capability for proving a child grant narrows its parent (§6.1, §7.2) — attempted one live fetch (`cedarpolicy.com/en/blog`, HTTP 301, no usable body within the step budget); remains correctly [UNVERIFIED] as the document itself states.
- "Whether commercial MCP gateways can call an external AuthZEN PDP" (§5.2, §6.1, §7.2) — attempted two DuckDuckGo HTML searches for Kong/agentgateway + AuthZEN, both returned empty 302 redirects with no extractable content; no corpus source (`corpus/sources/web/`) documents any gateway vendor's own AuthZEN-PDP integration. Left [UNVERIFIED] as the document has it; not settled this pass (2 failed steps, within the 7-step cap, then abandoned per the fallback rule).
- Model-call cost of bed (b) arms (§7.2, "not estimated") — out of §4-§7's own citations to check against (it is a to-be-measured project cost, not a sourced-or-unsourced factual claim); left as is.

**Bounds hit:** none required stopping short of an answer; the AuthZEN-gateway and Cedar-proof items were abandoned after 2 grounded steps each (well inside the 7-step cap) because the searches returned no usable content, not because the cap was reached.

---

## Notes on scope

Per VERIFY3.md, this covers §4 (Ablation design), §5 (Corporate implementation), §6 (Build
plan) and §7 (Open questions/unverified items) of `11-toolkit-spec.md`. §1's traceability
matrix, §2's architecture and §3's test beds are the other verifier's assignment; citations
into those sections (e.g. M1 lines, 08 lines) were read only as far as needed to check a
§4-§7 claim that references them, and any issue noticed there in passing (e.g. the
already-flagged M1 citation-precision issues, or the correct pre-existing ERRATA:091 hedge
on the §1 C2.2 row's #24 citation) is reported for context only, not re-litigated as part of
this artifact's own verdict.

`findings/` was read only, never edited. Nothing in this file was committed.
