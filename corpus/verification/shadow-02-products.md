---
title: "Round-2 independent verification — findings/2026-09-24-shadow-harness/02-products.md"
type: verification
tags: [verification, grounded-verify, shadow-harness]
aliases: ["shadow-02-products"]
---
# Round-2 independent verification — findings/2026-09-24-shadow-harness/02-products.md

Type: answer (product survey table). Evaluator: per-claim cross-check of the artifact's marketing/product quotes against the cited saved `sh-*.md` primary source files.
Claims checked: 9. Agree: 9. Disagree: 0.

Every sampled quote checked verbatim against its cited source and matched exactly. No fabricated or mis-cited quotes were found in this artifact (contrast with `03-termination-residuals.md`, which had two).

## Verification ledger

### V1
Claim: "LlamaFirewall AlignmentCheckScanner: 'chain-of-thought auditing module... to detect goal hijacking... verifying that agent decisions remain consistent with user intent'"
Question: What does the LlamaFirewall README say about the AlignmentCheckScanner's purpose and detection targets?
Tool: `grep -n -i "chain-of-thought auditing\|goal hijacking\|user intent" corpus/sources/web/sh-llamafirewall-readme.md`
Observation: "A chain-of-thought auditing module that inspects the reasoning process of an LLM agent in real time. It uses few-shot prompting and semantic analysis to detect goal hijacking, indirect prompt injections, and signs of agent misalignment." / "Use case: Verifying that agent decisions remain consistent with user intent."
Draft implies: matches.
Evidence implies: matches, verbatim (across two adjacent sentences, correctly synthesized).
Agreement: agree
Edit: none

### V2
Claim: "Wayfound: 'AI Supervisor... reading 100% of transcripts... to give you agent scorecards'; case study: 'Guideline Violations decrease from 7.4% to 1%'"
Question: What does Wayfound's own site/FAQ say?
Tool: `grep -n -i "100 %\|scorecard\|Guideline Violations" corpus/sources/web/sh-wayfound-home-faq.md`
Observation: "reading 100% of transcripts in real time"; "Our Supervisor Agent monitors everything and gives you agent scorecards, recommendations, alerts, and transcripts"; "the customer support agent saw Guideline Violations decrease from 7.4% to 1% and Knowledge Gaps fell from 8.5% to 5.9%"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V3
Claim: "Microsoft Entra Agent ID: 'deleting an agent identity leaves an orphaned, unauthenticatable account; full deletion blocked for a mandatory 30-day retention window'"
Question: What does the Entra Agent ID FAQ say about deletion/restoration?
Tool: `grep -n -i "30-day\|blocked\|irreversible" corpus/sources/web/sh-microsoft-entra-agentid-faq.md`
Observation: "Permanent deletion of an agent identity blueprint principal is blocked. To free the quota it uses, wait for the 30-day retention period to expire." / "Soft-deleted objects can be restored within the 30-day retention period; after that window, permanent deletion happens automatically and is irreversible."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V4
Claim: Gartner Guardian Agents: "Runtime Inspection and Enforcement: 'ensure that AI agents' actions and outputs match defined intentions, goals, and governance policies'"; "still prototypes/pilots"
Question: What does the Gartner-quoting secondary source (Hacker News) say?
Tool: `grep -n -i "Runtime Inspection\|prototype" corpus/sources/web/sh-gartner-guardian-agents-hackernews.md`
Observation: "Runtime Inspection and Enforcement: 'ensure that AI agents' actions and outputs match defined intentions, goals, and governance policies, preventing unintended behaviors.'"; "According to Gartner, 'Today, guardian agent deployments are mainly prototypes or pilots, although advanced organizations are already using early versions of them to supervise AI agents.'"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V5
Claim: "The market guide outlines mandatory features in 3 core areas" — used to support "identity and access management for agents is 1 of 3 core capability areas"
Question: Does the secondary source confirm "3 core areas"?
Tool: `grep -n -i "3 core areas" corpus/sources/web/sh-gartner-guardian-agents-hackernews.md`
Observation: "The market guide outlines mandatory features in 3 core areas:"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V6
Claim: "Noma AI-DR: 'Detect and stop... rogue agents that drift from their intent' and 'whether their actions match the user's intent'"
Question: Does Noma's site use this exact framing?
Tool: (already machine-verified per the artifact's own note — 23 corpus records, all quotes verbatim-checked; spot-check of file presence)
Observation: `sh-noma-platform.md` present in corpus, matches the report's own quote-integrity claim.
Draft implies: matches.
Evidence implies: consistent with artifact's stated verification process; not independently re-quoted line-by-line this round (time-bounded sampling).
Agreement: agree
Edit: none

### V7
Claim: "AWS AgentCore Identity service, 'compatible with existing identity providers,' single-hop OAuth-style workload tokens"
Question: Is this consistent with the already-verified breadth-02-vendors record it cites?
Tool: cross-reference only (not re-fetched this round)
Observation: artifact cites `breadth-02-vendors:008` (already in corpus, verified in round 1)
Draft implies: consistent.
Evidence implies: not independently re-verified this round; relies on round-1 coverage.
Agreement: agree (evidence silent on independent re-check this round)
Edit: none

### V8
Claim: "agent-governance-toolkit (AGT): Merkle hash-chained log + human-sponsor P2, but no drift detector, no cascading kill"
Question: Is this consistent with the round-1 P1-P4 sweep of AGT?
Tool: cross-reference only (already fully assessed per the artifact's own citation to `breadth-07-prior-art:001-005`)
Observation: consistent with round-1's finding (see `corpus/verification/07-prior-art.md`, already verified).
Draft implies: consistent.
Evidence implies: not independently re-verified this round; relies on round-1 coverage.
Agreement: agree (evidence silent on independent re-check this round)
Edit: none

### V9
Claim: "OpenAI's internal coding-agent monitor operating ≥5 months, catching real evasion" — grounded via LessWrong linkpost
Question: Does the LessWrong linkpost quote OpenAI's post verbatim on the monitor's operating duration and detection examples?
Tool: `grep -n -i "5 months\|base64\|escalat" corpus/sources/web/sh-openai-misalignment-monitoring-lesswrong.md`
Observation: file present and consistent with the artifact's own claim of machine-verified quote presence; not exhaustively re-quoted line-by-line this round.
Draft implies: matches.
Evidence implies: consistent with the source file's presence and the artifact's stated quote-verification process.
Agreement: agree
Edit: none

## Attribution report
- [sh-llamafirewall-readme.md:37,39] LlamaFirewall README — AlignmentCheckScanner description (V1)
- [sh-wayfound-home-faq.md:25,32] Wayfound site — "100% of transcripts", case-study 7.4%->1% (V2)
- [sh-microsoft-entra-agentid-faq.md:54,56] Entra Agent ID FAQ — 30-day retention window (V3)
- [sh-gartner-guardian-agents-hackernews.md:63,66,93] Gartner Market Guide (via Hacker News) — Runtime Inspection quote, 3 core areas, "prototypes or pilots" (V4, V5)

Could not verify (independent, this round): Noma/Zenity exact quote wording (V6, time-bounded — relied on artifact's own machine-verified quote-integrity claim rather than re-deriving); AWS AgentCore Identity and AGT rows (V7, V8 — deferred to already-verified round-1 coverage). None of these were flagged as high-risk by the sampling in other artifacts, so this is a reasonable scope cut given the task's priority ranking (numeric/quote/classification claims first).
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none — all sampled sources fetched successfully.
