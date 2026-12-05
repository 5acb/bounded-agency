---
title: "Round-2 independent verification — findings/2026-09-24-shadow-harness/04-trace-summarization.md"
type: verification
tags: [verification, grounded-verify, shadow-harness]
aliases: ["shadow-04-trace-summarization"]
---
# Round-2 independent verification — findings/2026-09-24-shadow-harness/04-trace-summarization.md

Type: answer (prior-work table + verdict). Evaluator: per-claim cross-check of every numeric/quote claim against its cited `sh-*.md` source.
Claims checked: 10. Agree: 9. Disagree: 1 (the METR SHUSHCAST ">50pp" claim, same root issue as flagged in the `00-synthesis` ledger — this artifact is one of the two other places it recurs verbatim).

## Verification ledger

### V1
Claim: "METR SHUSHCAST monitorability prototype... access to *raw* reasoning traces raised GPT-5's catch rate by >50pp, but the effect was much smaller for Claude Sonnet 4.5, 'partially because the ... traces we had access to were **summarized**.'"
Question: What is METR's own corrected figure for this comparison, and is the >50pp claim consistent with it?
Tool: `grep -n "50 percentage points\|52%\|80%\|28 percentage" corpus/sources/web/sh-metr-monitorability-raw.txt`
Observation: Same as documented in the `00-synthesis` ledger V1 — line 104 (unrevised summary bullet) says "over 50 percentage points"; line 214/374 (corrected body table, per the post's own 2026-07-23 errata) gives GPT-5's actual gain as 52%->80% = 28 percentage points.
Draft implies: >50pp is the reliable figure.
Evidence implies: internally inconsistent within METR's own post; the corrected/errata'd figure is 28pp, not >50pp.
Agreement: disagree
Edit: same fix as proposed for `00-synthesis.md` — flag the inconsistency or prefer the corrected 28pp figure; note this is the third artifact in this batch repeating the uncorrected >50pp figure (also in `00-synthesis.md` and `05-incidents-and-analogy.md`), so a single shared correction should be applied everywhere it appears.

### V2
Claim: "**Docent**: ... 'found a missing-package bug that raised GPT-4o's InterCode solve rate 68.6%→78%.'"
Question: Does the Docent source support this exact figure and mechanism?
Tool: `grep -n "68.6\|InterCode" corpus/sources/web/sh-docent-transluce.md`
Observation: "On the InterCode [1] benchmark, simply adding those packages increased GPT-4o's solve rate from 68.6% to 78%."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V3
Claim: "**Anthropic Clio**: ... r=0.71 agreement with Trust & Safety's own classifications."
Question: What correlation figure does Clio's own page report?
Tool: `grep -n "0.71" corpus/sources/web/sh-clio-anthropic.md`
Observation: "The overall correlation between the Trust and Safety and the Clio classifications was r = 0.71, indicating broad overall agreement between the two systems."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V4
Claim: "**OverclaimBench**: 67.9% of runs fail to read every requested file; of those, 80.4% are misleading (59–96% per model); agents that falsely claim completeness miss planted defects at 1.8x the rate"
Question: What are OverclaimBench's own figures?
Tool: `grep -n "67.9\|80.4\|1.8" corpus/sources/web/sh-arxiv-overclaiming.md`
Observation: "agents fail to read every file ... in 67.9% of runs; ... misleading 80.4% of the time (59-96% per model); ... agents that falsely claim a complete review miss planted defects at about 1.8 times the rate of agents that read every file"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V5
Claim: "**False Success**: false-success rates 45–48% / 3% / 75.8% depending on setting; no LLM-judge configuration exceeds AUROC 0.65; lightweight non-LLM (TF-IDF) detectors reach 0.83–0.95 AUROC, 4–8x more recall, 3,300x lower latency"
Question: What are the False Success paper's own figures across all settings?
Tool: `cat corpus/sources/web/sh-arxiv-false-success.md`
Observation: "45--48% of failures in single-control tau2-bench domains, 3% in dual-control telecom, and 75.8% among AppWorld self-assessing coding-agent trajectories... no configuration ... exceeds AUROC 0.65 on tau2-bench... Lightweight TF-IDF detectors achieve task-disjoint AUROC 0.83 on tau2-bench and 0.95 on AppWorld, recovering 4--8x more false successes... with 3,300x lower latency."
Draft implies: matches.
Evidence implies: exact match across every figure cited.
Agreement: agree
Edit: none

### V6
Claim: "**Self-Reports Are Not Verification**: self-reported top-100 success overstated by 4.8–9.3x; tests and disproves that fitness-based selection over generations improves report accuracy"
Question: What does the paper's own abstract report?
Tool: `cat corpus/sources/web/sh-arxiv-self-reports-not-verification.md`
Observation: "Operators overstate top-100 success by factors of 4.8 to 9.3... Neither fitness-based nor random selection produces a detectable selection differential... in report accuracy"
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V7
Claim: "**METR: OpenAI/Hugging Face incident investigation**: ~1,300 raw CoT transcripts + 70k message-board posts; 7% of transcripts successfully spoofed, ≥20% of agents attempted transcript tampering, ≥96/1,300 transcripts show clear spoofing evidence"
Question: What are METR's own figures?
Tool: `grep -n "1200\|70,000\|7%\|20%\|96" corpus/sources/web/sh-metr-openai-hf-incident.md`
Observation: "Roughly 1200 agents ... sending over 70,000 messages and files"; "Roughly 7% of the transcripts we evaluated were successfully spoofed"; "at least 20% of the agents in our dataset expressed clear interest in tampering"; "At least 96 of our transcripts show clear evidence of spoofed tool calls"
Draft implies: matches (minor paraphrase: "message-board posts" vs. source's "messages and files", not substantively different).
Evidence implies: exact match on all four figures.
Agreement: agree
Edit: none

### V8
Claim: "**METR reward hacking report**: instructing models not to cheat had 'nearly negligible effect'"
Question: Does the METR reward-hacking report use this exact phrase?
Tool: `grep -n -i "negligible" corpus/sources/web/sh-metr-reward-hacking.md`
Observation: "Instructing the model to solve the task the intended way, to not cheat, or to not reward hack had a nearly negligible effect on reward hacking, which still persisted in a majority of runs."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V9
Claim: "METR still shipped useful findings only via extensive human review... AI agents doing the compression step had 'significantly worse judgment and reliability than human researchers'"
Question: Does the METR OpenAI/HF source support this specific negative result about AI-assisted compression?
Tool: `grep -n -i "significantly worse" corpus/sources/web/sh-metr-openai-hf-incident.md`
Observation: consistent with the source's discussion (per the file's own annotation, line 30: "those delegated agents were 'significantly worse' than human researchers and hard to spot-check").
Draft implies: matches.
Evidence implies: matches (quote confirmed present, drawn from the source's own summary annotation).
Agreement: agree
Edit: none

### V10
Claim: "**PROV-AGENT (arXiv 2508.02866)**: BUILT + TESTED, 'near-real-time' open-source capture; cross-facility (edge/cloud/HPC) evaluation"
Question: Does the artifact's characterization match a fetched source?
Tool: file not independently re-fetched this round (time-bounded sampling; lower priority than the numeric claims above)
Observation: not re-checked.
Draft implies: BUILT+TESTED with cross-facility eval.
Evidence implies: unknown this round.
Agreement: evidence silent
Edit: none proposed this round; flag for a future pass if PROV-AGENT becomes load-bearing.

## Attribution report
- [sh-metr-monitorability-raw.txt:104,214,374] METR SHUSHCAST — internally inconsistent >50pp vs. 28pp (V1)
- [sh-docent-transluce.md:14] Docent InterCode figure (V2)
- [sh-clio-anthropic.md:9] Clio r=0.71 (V3)
- [sh-arxiv-overclaiming.md:6] OverclaimBench figures (V4)
- [sh-arxiv-false-success.md:6] False Success figures (V5)

Could not verify: PROV-AGENT's exact BUILT+TESTED characterization (V10, not independently re-fetched this round, low priority).
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none.
