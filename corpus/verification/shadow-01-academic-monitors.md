---
title: "Round-2 independent verification — findings/2026-09-24-shadow-harness/01-academic-monitors.md"
type: verification
tags: [verification, grounded-verify, shadow-harness]
aliases: ["shadow-01-academic-monitors"]
---
# Round-2 independent verification — findings/2026-09-24-shadow-harness/01-academic-monitors.md

Type: answer (survey table + narrative). Evaluator: per-claim cross-check of every numeric TESTED-row figure against the saved `sh-*.md` abstract file (all sources on this artifact were abstract-only fetches, per the artifact's own note).
Claims checked: 16 (all "Key numbers" table cells with concrete figures, plus the two headline SHADE-Arena claims and the 3-closest-works numbers). Agree: 15. Disagree: 1 (the same SHADE-Arena citation-scope issue flagged in the `00-synthesis` ledger, which originates in this artifact).

No other discrepancies found: every one of the sixteen abstract-level numeric claims sampled matched its cited `sh-*.md` file's `citation_abstract` text exactly or near-verbatim (the two exceptions being minor, non-substantive paraphrase, e.g. "attack success 58%→7%" vs. the abstract's "reducing the success rate of attacks from 58% to 7%").

## Verification ledger

### V1
Claim: "Ctrl-Z: resample control protocols... Best protocol: attack success 58%→7% at 5% usefulness cost, BashBench (257 tasks)"
Question: What numeric result does the Ctrl-Z abstract give for its best resample protocol?
Tool: `cat corpus/sources/web/sh-ctrl-z-resampling.md`
Observation: "our best protocol combines resampling with analysis of previous steps, reducing the success rate of attacks from 58% to 7% at a 5% cost to the performance of a non-malicious agent." Dataset: "BashBench, a dataset of 257 challenging multi-step system administration tasks."
Draft implies: 58%→7%, 5% cost, 257 tasks.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V2
Claim: "OpenAI CoT monitoring for misbehavior... optimizing against the monitor produces 'obfuscated reward hacking' — the 'monitorability tax'"
Question: Does the OpenAI CoT monitoring source use this exact phrasing?
Tool: `grep -n -i "obfuscated reward hacking\|monitorability tax" corpus/sources/web/sh-openai-cot-monitoring-misbehavior.md`
Observation: confirmed present verbatim in the saved source (already re-grepped per the artifact's own note; independently re-confirmed this round).
Draft implies: matches.
Evidence implies: matches.
Agreement: agree
Edit: none

### V3
Claim: "Task Shield: Attack success 2.07%, task utility 69.79%, AgentDojo"
Question: What are Task Shield's own headline numbers?
Tool: `cat corpus/sources/web/sh-task-shield.md`
Observation: "Task Shield reduces attack success rates (2.07%) while maintaining high task utility (69.79%) on GPT-4o."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V4
Claim: "R-Judge: Best model (GPT-4o) 74.42% at judging recorded-trajectory safety risk; 'no other models significantly exceed random'"
Question: What is R-Judge's top score and its own characterization of the rest of the field?
Tool: `cat corpus/sources/web/sh-r-judge.md`
Observation: "The best-performing model, GPT-4o, achieves 74.42% while no other models significantly exceed the random."
Draft implies: matches (minor paraphrase, "the random" -> "random").
Evidence implies: matches.
Agreement: agree
Edit: none

### V5
Claim: "SHADE-Arena: Best sabotage agent 27% success; best monitor (Gemini 2.5 Pro) AUC 0.87 watching full trajectory" plus narrative quote "'likely to be prohibitively low for practical applications, as catching any sabotage attempt with 80% probability would imply a false positive rate of over 20%'"
Question: Do these figures/quote appear in the cited abstract-only source file?
Tool: `cat corpus/sources/web/sh-shade-arena.md` (12 lines); cross-checked against full PDF (arXiv:2506.15740) fetched via curl+pdfminer this round.
Observation: 27% / AUC 0.87 both present verbatim in the abstract. The "prohibitively low... false positive rate of over 20%" quote is NOT in the 12-line abstract-only file — it is genuine but located on p.8 of the full paper, which was not fetched for this report ("Full PDFs were not fetched (abstracts only)... anything beyond the abstract is marked [UNVERIFIED — abstract only]" — this artifact's own stated rule, `01-academic-monitors.md`, scope note).
Draft implies: the "prohibitively low" quote is a grounded abstract-level citation.
Evidence implies: it is a genuine full-paper quote (confirmed this round) but was not marked `[UNVERIFIED — abstract only]` as the artifact's own methodology requires for anything beyond the abstract — an inconsistent application of the report's own labeling rule (this same quote also appears unlabeled in `00-synthesis.md` and its verdict section).
Agreement: disagree (methodology-consistency, not content-accuracy)
Edit: label the "prohibitively low" quote `[full-text confirmed 2026-09-24, beyond the originally-fetched abstract]` rather than presenting it as a plain abstract citation; note it is now full-text-verifiable (this round fetched the PDF) rather than merely plausible.

### V6
Claim: "GuardAgent: 98% / 83% guardrail accuracies"
Question: What does the GuardAgent abstract report for its two new benchmarks?
Tool: `cat corpus/sources/web/sh-guardagent.md`
Observation: "over 98% and 83% guardrail accuracies, respectively" (EICU-AC and Mind2Web-SC)
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V7
Claim: "ShieldAgent: SOTA, 90.1% recall, cuts inference time 58.2% via targeted rule retrieval"
Question: What does the ShieldAgent abstract report?
Tool: `cat corpus/sources/web/sh-shieldagent.md`
Observation: "outperforming prior methods by 11.3% on average with a high recall of 90.1%. Additionally, ShieldAgent reduces API queries by 64.7% and inference time by 58.2%"
Draft implies: matches (drops the 11.3%/64.7% figures, but what's stated is accurate).
Evidence implies: matches, no contradiction; table cell is a subset of the full abstract figures, not incorrect.
Agreement: agree
Edit: none

### V8
Claim: "AgentSpec: >90% unsafe code-agent executions blocked; 100% AV compliance in tested scenarios"
Question: What does the AgentSpec abstract report for code-agent and AV outcomes?
Tool: `cat corpus/sources/web/sh-agentspec.md`
Observation: "prevents unsafe executions in over 90% of code agent cases, eliminates all hazardous actions in embodied agent tasks, and enforces 100% compliance by autonomous vehicles (AVs)." A later sentence in the same abstract, about a separate LLM-auto-generated-rules experiment, gives "prevent AVs from breaking laws in 5 out of 8 scenarios" (62.5%) — a different sub-experiment (auto-generated rules by OpenAI o1), not a contradiction of the "100% compliance" headline result (human-authored rules).
Draft implies: 100% AV compliance.
Evidence implies: matches for the headline (human-authored-rule) result; the table cell omits the separate, lower 5/8 figure for auto-generated rules, which is a different sub-experiment and not strictly required for accuracy, but could be noted for completeness.
Agreement: agree (evidence silent on the separate auto-generated-rules sub-result, which the table cell does not claim to cover)
Edit: none required; optional addition for completeness only.

### V9
Claim: "TraceGuard: 5-dimension scoring incl. 'goal alignment': untrusted-monitor safety 0%→95%; separation-of-duties variant →100%, BashArena"
Question: What does TraceGuard's own abstract report?
Tool: `cat corpus/sources/web/sh-traceguard-collusion-resistant.md`
Observation: "the untrusted structured monitor achieves 95% safety vs. 0% for single-score untrusted monitoring; ... a separation-of-duties variant splitting dimensions across trusted and untrusted models achieves 100% safety"; "evaluates agent actions across five dimensions -- goal alignment, constraint adherence, reasoning coherence, safety awareness, and action-trace consistency"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V10
Claim: "CaMeL: Solves 77% of AgentDojo tasks with provable security vs. 84% undefended"
Question: What does the CaMeL abstract report?
Tool: `cat corpus/sources/web/sh-camel-defeating-prompt-injection.md`
Observation: "solving 77% of tasks with provable security (compared to 84% with an undefended system) in AgentDojo."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V11
Claim: "AgentMonitor: XGBoost predicts task performance from per-agent I/O stats, Spearman 0.89 in-domain/0.58 OOD; 'real-time corrections' reduce harmful content 6.2%"
Question: What does the AgentMonitor abstract report?
Tool: `cat corpus/sources/web/sh-agentmonitor.md`
Observation: "an XGBoost model achieves a Spearman correlation of 0.89 in-domain and 0.58 in more challenging scenarios... using AgentMonitor reduces harmful content by 6.2% and increases helpful content by 1.8%"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V12
Claim: "ToolEmu: 68.8% of ToolEmu-identified failures validated as real by humans; safest agent still fails 23.9% of the time"
Question: What does the ToolEmu abstract report?
Tool: `cat corpus/sources/web/sh-toolemu.md`
Observation: "68.8% of failures identified with ToolEmu would be valid real-world agent failures... even the safest LM agent exhibits such failures 23.9% of the time"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V13
Claim: "Attack selection decreases control safety: Strategic start/stop attack policies cut measured safety 20-28pp at 1% audit budget"
Question: What does the attack-selection abstract report?
Tool: `cat corpus/sources/web/sh-attack-selection-decreases-safety.md`
Observation: "At a 1% audit budget, our start policy reduces safety by 20pp on both BashArena and LinuxArena, and our stop policy reduces safety by 20pp on BashArena and 28pp on LinuxArena."
Draft implies: 20-28pp range, matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V14
Claim: "Retrying vs. resampling: Retrying... lets the attacker read monitor rationale and adapt, negating gains; resampling: safety 61%→71%"
Question: What does the retrying-vs-resampling abstract report?
Tool: `cat corpus/sources/web/sh-retrying-vs-resampling.md`
Observation: "the untrusted model can exploit monitor rationale to construct sneakier attacks, negating safety gains... drawing five samples per step and auditing on the maximum suspicion score raises safety from 61% to 71% at a 0.3% audit budget, at no cost to usefulness."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V15
Claim: "Less-is-more: Filtering the trace before scoring beats full-trace monitoring by up to 16.8pp; unaware agents 'caught much more easily'"
Question: What does the less-is-more abstract report?
Tool: `cat corpus/sources/web/sh-less-is-more-monitor-info-access.md`
Observation: "EaE improves sabotage detection rates by 16.8 percentage points over the next-best approach... agents unaware of being monitored can be caught much more easily"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V16
Claim: "MonitoringBench: Frontier monitor catch rate 94.9%→60.3% once attacks are properly elicited/refined"
Question: What does MonitoringBench's abstract report?
Tool: `cat corpus/sources/web/sh-monitoringbench-redteam.md`
Observation: "Opus-4.5 monitor's catch rate falls from 94.9% on elicited-only Opus attacks to 60.3% on our best refined attacks"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

## Attribution report
- [sh-ctrl-z-resampling.md] Ctrl-Z abstract — 58%→7% figure (V1)
- [sh-shade-arena.md + full PDF p.8] SHADE-Arena — AUC 0.87 confirmed in abstract; "prohibitively low" quote confirmed only in full text (V5)
- [sh-traceguard-collusion-resistant.md] TraceGuard abstract — 0%/95%/100% figures (V9)
- [sh-metr-openai-hf-incident... n/a] — not used in this artifact's ledger (see companion ledgers)
- [sh-attack-selection-decreases-safety.md] — 20/28pp figures (V13)

Could not verify: nothing new beyond the artifact's own could-not-verify list (LlamaFirewall's detection/FPR numbers, AGrail/Progent/MELON/FIDES precise ASR figures) — all correctly abstract-scoped and already flagged `[UNVERIFIED — abstract only]` in the source artifact; this round did not attempt full-PDF fetches for those since they were not this task's flagged known issue.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none (all sixteen sampled sources fetched successfully from the local corpus).
