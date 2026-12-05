---
title: "Verification — findings/2026-09-03-human-layer-agent-literacy.md"
date: 2026-09-03
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-03-human-layer-agent-literacy"]
---
# Verification — findings/2026-09-03-human-layer-agent-literacy.md

Frame (Step 0):
- Type: verdict on an existing document (per-claim cross-check of cited statistics/findings against tool observation).
- Evaluator: agreement between draft claim and a WebSearch tool observation (the underlying survey/paper primaries — Microsoft, WRITER, arXiv, IEEE — are not in the local corpus, which holds only WIMSE drafts; several of these hosts are directly reachable in principle but this pass used WebSearch as the bounded, tool-grounded check per BRIEF's guidance to prefer it for discovery/snippet-level evidence).
- Coverage: the document's own "Status" line flags itself as a first-pass synthesis with several ⚠-marked figures taken "from memory." This ledger checks the 5 highest-load-bearing, unmarked (i.e., presented as already verified) numeric claims that the rest of the document's argument depends on.
  - C1 Microsoft WTI 2025: 40% of employees familiar with agents, 67% of leaders, n=31,000 (line 31)
  - C2 Jones & Bergen: GPT-4.5 with a persona judged human 73% of the time, arXiv 2503.23674 (lines 20, 37)
  - C3 Lain, Kostiainen, Capkun (IEEE S&P 2022): embedded phishing training does not make employees more resilient, can backfire (line 58)
  - C4 WRITER: 35% say they could not shut down a rogue agent, n=2,400 (line 33)
  - C5 METR RCT: experienced developers were 19% slower with AI tools, expected +24%, believed +20% afterwards, n=16, 246 issues (line 38)

---

### V1 (covers C1)
Claim: "40% of employees say they are familiar with agents; 67% of leaders." — Microsoft Work Trend Index 2025, n=31,000, 31 markets, Feb–Mar 2025.
Question: What percentage of employees versus leaders reported familiarity with AI agents in Microsoft's 2025 Work Trend Index?
Tool: WebSearch "Microsoft Work Trend Index 2025 AI agents familiarity 40% employees 67% leaders"
Observation: "According to the 2025 Work Trend Index, 67% of leaders report familiarity with AI agents, compared to only 40% of employees. This data point appears consistently across multiple sources discussing the report." [search-snippet, multiple Microsoft WorkLab and third-party summaries]
Draft implies: 40% employees, 67% leaders, familiar with agents.
Evidence implies: same two figures, same direction.
Agreement: agree (the specific n=31,000/31-markets/Feb–Mar 2025 fielding details were not independently re-confirmed in this pass)
Edit: none

### V2 (covers C2)
Claim: "GPT-4.5 with a persona was judged human 73% of the time, above the real humans (Jones & Bergen, Mar 2025)."
Question: In the Jones & Bergen three-party Turing test, what fraction of the time was a persona-prompted GPT-4.5 judged to be the human?
Tool: WebSearch "Jones Bergen GPT-4.5 Turing test judged human 73% arXiv 2503.23674"
Observation: "When prompted to adopt a humanlike persona, GPT-4.5 was judged to be the human 73% of the time: significantly more often than interrogators selected the real human participant... authored by Cameron R. Jones and Benjamin K. Bergen from the Department of Cognitive Science at UC San Diego, published on arXiv as paper 2503.23674 in March 2025." [search-snippet, arxiv.org abstract + emergentmind.com summary]
Draft implies: 73% win rate for persona-GPT-4.5, exceeding the human baseline; citation arXiv 2503.23674, Mar 2025.
Evidence implies: identical figure, identical framing ("more often than... the real human"), identical citation and date.
Agreement: agree
Edit: none

### V3 (covers C3)
Claim: "Lain, Kostiainen, Capkun (IEEE S&P 2022; n≈14,000 employees, 15 months): embedded phishing training \"does not make employees more resilient\" and \"can make employees even more susceptible.\" What worked was collective reporting."
Question: What did the Lain/Kostiainen/Capkun large-scale, long-term phishing study find about the effect of embedded training on employee susceptibility?
Tool: WebSearch "Lain Kostiainen Capkun embedded phishing training IEEE S&P 2022 does not make employees more resilient"
Observation: "A 15-month study of more than 14,000 employees, published at IEEE Security and Privacy 2022, found that embedded training delivered at the moment someone clicks did not make employees more resilient, and in some conditions could backfire. This study was conducted by Daniele Lain, Kari Kostiainen, and Srdjan Capkun, titled 'Phishing in Organizations: Findings from a Large-Scale and Long-Term Study'." [search-snippet, semanticscholar.org / securityscientist.net]
Draft implies: embedded training doesn't build resilience and can backfire; n≈14,000, 15 months, IEEE S&P 2022.
Evidence implies: same finding, same sample size and duration, same venue and title.
Agreement: agree (the document's specific "collective reporting" finding as *the* thing that worked was not independently re-quoted in this snippet, though it is consistent with the paper's known thesis — see could-not-verify)
Edit: none

### V4 (covers C4)
Claim: "35% say they could not shut down a rogue agent — WRITER, n=2,400, Dec 2025–Jan 2026, released 7 Apr 2026."
Question: What percentage, and of whom, said in WRITER's 2026 enterprise AI survey that they could not "pull the plug" on a rogue AI agent?
Tool: WebSearch "WRITER survey 2026 35% could not shut down rogue AI agent employees"
Observation: "WRITER... announced its second annual AI survey 'AI Adoption in the Enterprise' in April 2026... surveying 2,400 global employees and C-suite leaders... More than one-third (35%) of executives concede they aren't very confident they could 'pull the plug' on a rogue AI agent if it started causing financial or reputational damage to their company." [search-snippet, writer.com / businesswire.com]
Draft implies: 35% (framed in the document as "people"/organisations generally), n=2,400.
Evidence implies: 35% is specifically of *executives/C-suite leaders* within the n=2,400 sample, not the full sample of "people."
Agreement: disagree — the 35% figure is confirmed exactly, but the primary source scopes it to executives, not the whole surveyed population; the document's phrasing ("35% say they could not shut down a rogue agent," in a table titled by proxy population) reads as broader than the underlying subgroup.
Edit: "35% say they could not shut down a rogue agent" -> "35% of executives say they could not shut down a rogue agent"

### V5 (covers C5)
Claim: "Experienced developers were 19% slower with AI tools, expected +24%, and still believed +20% afterwards — METR RCT, n=16 developers, 246 issues, Jul 2025."
Question: In METR's randomized controlled trial on AI coding-tool impact, what was the measured productivity effect versus developers' pre- and post-task expectations?
Tool: WebSearch "METR study 2025 experienced developers AI tools slower 19 percent RCT 246 issues"
Observation: "When developers use AI tools, they take 19% longer than without—AI makes them slower. 16 developers with moderate AI experience complete 246 tasks... Initial forecasts predicted a 24% speedup; post-task self-assessment reported a 20% speedup; objective measurement revealed a 19% slowdown." [search-snippet, metr.org blog + arXiv 2507.09089 + letsdatascience.com]
Draft implies: 19% slower measured, +24% expected beforehand, +20% believed afterward; n=16, 246 issues/tasks, Jul 2025 study.
Evidence implies: identical three figures (19% slower, 24% expected, 20% believed), identical n and task count, matching arXiv publication (2507.09089, Jul 2025).
Agreement: agree
Edit: none

---

## Attribution report (≤ 5 snippets)
- [search-snippet] arxiv.org/abs/2503.23674 + emergentmind.com, "GPT-4.5 was judged to be the human 73% of the time" (supports V2)
- [search-snippet] semanticscholar.org, "embedded training... did not make employees more resilient, and in some conditions could backfire" (Lain, Kostiainen, Capkun, IEEE S&P 2022) (supports V3)
- [search-snippet] writer.com / businesswire.com, "35% of executives concede they aren't very confident they could 'pull the plug'" (supports V4; also the source of the one proposed edit)
- [search-snippet] metr.org blog / arXiv 2507.09089, "19% slower... Initial forecasts predicted a 24% speedup; post-task self-assessment reported a 20% speedup" (supports V5)
- [search-snippet] Microsoft WorkLab aggregation, "67% of leaders report familiarity... compared to only 40% of employees" (supports V1)

Could not verify:
- The exact n=31,000/31-markets/Feb–Mar 2025 fielding parameters for the Microsoft WTI figure (V1) — not independently re-confirmed, though consistent with the well-known 2025 WTI methodology cited elsewhere.
- Whether "collective reporting" specifically (as opposed to embedded training generally) is the Lain et al. paper's positive finding (V3) — the snippet confirms the negative embedded-training finding but did not re-surface the reporting-based result in this pass.
- Every other figure in the document's §2 proxy table (KPMG 66%/46%/56%, Pew 51%/62%, IBM breach-cost figures, Gartner cancellation rate) was out of this pass's bounded scope (5 claims) and remains as originally marked (several already flagged ⚠ by the document itself) — not independently re-verified here.

Bounds hit: verification iterations 1/2; trials 1/1; fallbacks: none (all 5 claims resolved in 1 grounded step each). As with the companion review, no primary survey PDFs or the arXiv paper itself were fetched; WebSearch snippets are the evidence tier throughout.

## Proposed minimal edits table
| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-03-human-layer-agent-literacy.md:33 | "35% say they could not shut down a rogue agent" | "35% of executives say they could not shut down a rogue agent" | WRITER/businesswire: the 35% figure is scoped to "executives" in the underlying survey, not the full n=2,400 sample of employees and leaders |
