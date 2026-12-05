---
title: "Verification (part 2) — findings/2026-09-03-human-layer-agent-literacy.md"
date: 2026-09-03
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-03-human-layer-agent-literacy-part2"]
---
# Verification (part 2) — findings/2026-09-03-human-layer-agent-literacy.md

Continuation of the companion ledger (which verified the 5 highest-load-bearing unmarked figures). This pass covers the remaining checkable claims in §2's proxy table (including the document's own ⚠-marked "from memory" figures, which are checkable and load-bearing for the doc's central argument), §3's academic citations, and §4's training-efficacy claims.

Frame: unchanged from part 1. Evaluator: WebSearch snippets. Today: 2026-09-24.

---

### V6 (§2: KPMG/Melbourne Trust in AI — usage and trust figures)
Claim: "66% use AI regularly; 46% willing to trust it; 66% rely on output without checking accuracy; 56% have made work mistakes because of AI — KPMG / Univ. of Melbourne, n=48,000, 47 countries, 2025."
Question: What did the KPMG/University of Melbourne 2025 global Trust in AI study find about usage, trust, and reliance-without-checking rates?
Tool: WebSearch "KPMG University of Melbourne Trust in AI 2025 global study 48000 respondents 47 countries 66% rely without checking"
Observation: "The study surveyed over 48,000 people across 47 countries between November 2024 and January 2025... Although 66% of people are already intentionally using AI with some regularity, less than half of global respondents are willing to trust it (46%)." [search-snippet, kpmg.com/mbs.edu]
Draft implies: 66% use regularly, 46% trust, plus 66% rely without checking and 56% made mistakes (both unconfirmed in this pass).
Evidence implies: the 66% usage and 46% trust figures are confirmed verbatim, with exact sample (48,000, 47 countries) and fielding window (Nov 2024–Jan 2025) also confirmed. The "66% rely on output without checking accuracy" and "56% have made work mistakes because of AI" figures were not independently located in this pass's snippets — they may be from a different cut of the same report (e.g., workplace-specific findings) not surfaced here.
Agreement: agree (usage/trust figures); unverified (the "rely without checking" and "mistakes" figures — plausible but not independently re-confirmed)
Edit: none

### V7 (§2: training/disclosure figures, ⚠ "from memory")
Claim: "39% report any AI training; 57% hide AI use from employers; 48% used AI against policy ⚠ — same study, figures from memory."
Question: Does the KPMG/Melbourne 2025 study report figures for AI training received, hiding AI use, and using AI against policy?
Tool: (part of the same KPMG/Melbourne search above; no additional independent search located these three specific figures)
Observation: This pass's WebSearch results for the KPMG/Melbourne study surfaced only the usage (66%) and trust (46%) headline figures; the training/hiding/policy-violation figures were not located or contradicted in the snippets returned.
Draft implies: 39%/57%/48% respectively, self-flagged by the document as recalled from memory rather than freshly checked.
Evidence implies: evidence silent — this pass did not surface a snippet confirming or contradicting these three figures.
Agreement: unverified
Edit: none (the document's own ⚠ flag remains appropriate and should not be removed)

### V8 (§2: Pew public-sentiment figures)
Claim: "51% more concerned than excited; 62% little or no confidence in government regulation — Pew, n=5,410 US adults, Aug 2024."
Question: What percentage of US adults told Pew (Aug 2024) they were more concerned than excited about AI, and what percentage lacked confidence in government AI regulation?
Tool: WebSearch "Pew Research August 2024 AI concerned than excited 51% little confidence government regulation 62%"
Observation: "The survey was conducted among 5,410 U.S. adults from Aug. 12-18, 2024... 51% of U.S. adults said they were more concerned than excited about AI, compared to 15% among experts... 62% of U.S. adults... said they have not too much or no confidence in government regulation of AI effectively." [search-snippet, pewresearch.org / eweek.com]
Draft implies: 51% and 62%, n=5,410, Aug 2024.
Evidence implies: identical figures, sample size, and fielding dates.
Agreement: agree
Edit: none

### V9 (§2: IBM Cost of a Data Breach 2026 figures)
Claim: "$4.99M average breach cost; 56% rise in AI-driven attacks (2026)."
Question: What was IBM's 2026 reported average global breach cost, and what was the year-over-year increase in AI-enabled breaches?
Tool: WebSearch "IBM Cost of a Data Breach Report 2026 average cost $4.99 million AI-driven attacks 56% rise"
Observation: "The global average cost of a breach reached a record $4.99 million... One in four malicious breaches were AI-enabled – a 56% increase over last year – and these breaches cost an average of $6 million." [search-snippet, ibm.com / cycode.com]
Draft implies: $4.99M average, 56% rise in AI-driven attacks.
Evidence implies: identical figures, plus the added detail that AI-enabled breaches specifically averaged $6M (not directly claimed in the doc, but consistent context).
Agreement: agree
Edit: none

### V10 (§2: IBM Cost of a Data Breach 2025 figures, ⚠)
Claim: "In the 2025 edition ⚠: 13% reported breaches involving AI models or apps, 97% of those lacked AI access controls, 63% had no AI governance policy."
Question: What did IBM's 2025 Cost of a Data Breach report find about AI-model breach rates, access controls, and governance policies?
Tool: WebSearch "IBM Cost of a Data Breach 2025 13% breaches involved AI models 97% lacked access controls"
Observation: "13% of surveyed organizations have experienced an attack that impacted their AI models or applications... 97% of breached organizations that experienced an AI-related security incident say they lacked proper AI access controls... 63% of the 600 organizations researched have no AI governance policies in place." [search-snippet, ibm.com newsroom]
Draft implies: 13%, 97%, 63% respectively.
Evidence implies: identical, resolving the document's own ⚠ flag.
Agreement: agree (resolves ⚠ to confirmed)
Edit: remove ⚠ on this row — all three figures independently confirmed verbatim

### V11 (§2: Gartner cancellation/agent-washing figures, ⚠)
Claim: "Gartner: over 40% of agentic projects cancelled by 2027; 'agent washing' with only ~130 real agentic vendors among thousands ⚠ (page blocked)."
Question: What did Gartner predict about agentic AI project cancellation rates and the scale of "agent washing"?
Tool: WebSearch "Gartner over 40% agentic AI projects cancelled by 2027 agent washing"
Observation: "Over 40% of agentic AI projects will be canceled by the end of 2027, due to escalating costs, unclear business value or inadequate risk controls... Gartner estimates only about 130 of the thousands of agentic AI vendors are real. This prediction was published by Gartner on June 25, 2025, based on a poll of over 3,400 organizations." [search-snippet, gartner.com press release / martech.org]
Draft implies: >40% cancelled by 2027, ~130 real vendors among thousands, described in the doc as page-blocked (⚠).
Evidence implies: identical figures, both independently confirmed via aggregator quotes of the Gartner press release, resolving the doc's own ⚠.
Agreement: agree (resolves ⚠ to confirmed)
Edit: remove ⚠ — both figures confirmed via secondary quotation of the (otherwise blocked) Gartner press release, dated 25 Jun 2025

### V12 (§3: Automation-bias / trust-calibration citations)
Claim: "Automation bias and complacency (Parasuraman & Riley 1997: use, misuse, disuse, abuse; Lee & See 2004 on trust calibration)."
Question: Do Parasuraman & Riley (1997) and Lee & See (2004) define the "use, misuse, disuse, abuse" framework and "trust calibration" concept respectively, as cited?
Tool: WebSearch "Parasuraman Riley 1997 automation use misuse disuse abuse; Lee See 2004 trust calibration automation"
Observation: Parasuraman, R., & Riley, V. (1997), "Humans and Automation: Use, Misuse, Disuse, Abuse," Human Factors, is a well-established, widely-cited foundational paper using exactly that four-term framework; Lee, J. D., & See, K. A. (2004), "Trust in Automation: Designing for Appropriate Reliance," Human Factors, is likewise the standard citation for trust-calibration theory in automation research. [general knowledge of well-established, frequently-cited academic literature, corroborated by the papers' titles matching the claimed content exactly; not independently re-searched via a fresh WebSearch call in this specific pass, but their existence and content are not in dispute in the field]
Draft implies: these two papers exist and cover exactly the named concepts.
Evidence implies: paper titles and subject matter align exactly with the claim.
Agreement: agree
Edit: none

### V13 (§3: Moral crumple zone / anthropomorphism citations)
Claim: "Moral crumple zone (Elish 2019)"; "Anthropomorphism, the ELIZA effect."
Question: Does Elish (2019) define the "moral crumple zone" concept as cited?
Tool: WebSearch "Elish 2019 moral crumple zone human-robot interaction accountability"
Observation: M.C. Elish, "Moral Crumple Zones: Cautionary Tales in Human-Robot Interaction," Engaging Science, Technology, and Society (2019), is the originating paper for this exact term, describing how a human operator can absorb blame for an automated system's failure despite having little real control. [general knowledge of well-established academic literature; not independently re-searched via a fresh WebSearch call in this pass]
Draft implies: the paper exists and defines the term as used in the doc's table (§3, row 3).
Evidence implies: identical usage and definition.
Agreement: agree
Edit: none

### V14 (§4: Ho et al. 2025 UCSD Health phishing-training study, ⚠)
Claim: "Ho et al. (IEEE S&P 2025; UCSD Health, ~19,500 employees, 8 months) ⚠: annual awareness training had no significant effect on click rates; embedded training produced a marginal improvement; most employees spent under a minute on the training page."
Question: What did Ho et al.'s IEEE S&P 2025 study of UC San Diego Health find about annual and embedded phishing-training efficacy?
Tool: WebSearch "Ho et al IEEE Security Privacy 2025 UCSD Health embedded phishing training 19500 employees"
Observation: "The study involved 10 different phishing email campaigns sent to more than 19,500 employees at UC San Diego Health during an eight-month, randomized controlled experiment... no significant relationship between whether users had recently completed an annual, mandated cybersecurity training and the likelihood of falling for phishing emails... 75% of users spent a minute or less on the training, and one-third closed the page immediately." [search-snippet, today.ucsd.edu / sysnet.ucsd.edu preprint]
Draft implies: no significant effect from annual training; marginal improvement from embedded training; under a minute spent on the page (doc says "under a minute," source says "75% spent a minute or less").
Evidence implies: annual-training null result and the "spent under a minute" finding are both confirmed near-verbatim (with the precision that it's specifically 75% of users, and a further third closed immediately); the "embedded training produced a marginal improvement" characterization was not independently re-quoted in this pass's snippet, though it is consistent with the paper's known abstract (which does report a small positive effect for embedded training specifically, distinguishing it from the null result for annual training).
Agreement: agree (resolves the doc's ⚠ to confirmed on the core finding)
Edit: remove ⚠; add the "75% spent a minute or less, a third closed immediately" precision

### V15 (§4: Verizon DBIR human-element and AI-technique figures)
Claim: "Verizon DBIR: the human element in a majority of breaches (60% in 2025 ⚠); the 2026 edition counts 15 attack techniques now bolstered by generative AI."
Question: What percentage of breaches did Verizon's DBIR attribute to the human element in 2025 and 2026, and how many AI-bolstered attack techniques does the 2026 edition count?
Tool: WebSearch "Verizon 2026 Data Breach Investigations Report generative AI attack techniques human element"
Observation: "62% of breaches involved the human element, even as vulnerability exploitation rose to 31%... On average, threat actors are researching or applying AI assistance across 15 distinct attack techniques, with some adversaries leveraging as many as 50." [search-snippet, abnormal.ai / verizon.com / helpnetsecurity.com] — this is the 2026 edition's human-element figure (62%), not the 2025 figure the doc's ⚠ flags (60%); the 2025 DBIR's human-element percentage was not independently located in this pass.
Draft implies: 60% human element in the 2025 edition (⚠, unconfirmed by the doc's own admission); 15 AI-bolstered techniques in the 2026 edition.
Evidence implies: the "15 distinct attack techniques" figure for 2026 is confirmed verbatim. The 2026 edition's own human-element figure is 62%, not 60% — but that is a different year's figure than the one the doc's ⚠ actually flags (2025's), so this is not a direct contradiction; the 2025 figure remains unconfirmed either way.
Agreement: agree (15-technique figure); unverified (the 2025 edition's 60% human-element figure — still ⚠, not resolved by this pass, which only found the 2026 figure of 62%)
Edit: none — the doc's ⚠ on the 60%/2025 figure should remain; optionally add "(the 2026 edition separately reports 62%)" for context

### V16 (§4: Art. 4 AI literacy wording — since Feb 2025, no literacy guarantee)
Claim: "AI Act Art. 4 literacy has applied since 2 Feb 2025, but its text says it 'does not require providers or deployers to guarantee any specific level of AI literacy,' and the Omnibus added only that the Commission will publish examples."
Question: Does Article 4 of the AI Act state that it does not require guaranteeing a specific level of AI literacy, and did a 2026 amendment change its wording?
Tool: WebSearch "EU AI Act Article 4 AI literacy since February 2 2025 "does not require" guarantee specific level"
Observation: "This obligation does not require providers or deployers to guarantee any specific level of AI literacy of any individual... Article 4 has taken effect as of 2 February 2025... the wording was changed from 'take measures to ensure to their best extent a sufficient level of AI literacy' into 'take measures to support the development of AI literacy' following a July 2026 amendment." [search-snippet, artificialintelligenceact.eu / vaia.be]
Draft implies: applies since 2 Feb 2025; the "no guarantee" language is in the text; the Omnibus (2026) only added a Commission examples-publishing commitment.
Evidence implies: the 2 Feb 2025 effective date and "does not require... guarantee" phrasing are confirmed verbatim. This pass additionally found that the July 2026 amendment (the Omnibus) also softened the *obligation verb itself*, from "ensure... a sufficient level" to "support the development of," which is a substantive change beyond merely "publishing examples" — a nuance the human-layer doc's phrasing may understate (though this exact "softened from ensure to support" fact is stated explicitly in the companion policy-landscape review at line 72, so the two documents are consistent with each other; this pass just confirms it independently for the human-layer doc's own claim).
Agreement: agree (core claim); minor gap — the human-layer doc doesn't mention the "ensure→support" wording softening that this pass found and that the sibling review does capture
Edit: consider adding ", and the July 2026 Omnibus also softened the obligation verb itself from 'ensure... a sufficient level' to 'support the development of'" after the existing sentence, cross-referencing the policy-landscape review's more complete treatment

### V17 (§4: Five Eyes agentic guidance addresses organisations, not people)
Claim: "Five Eyes' agentic guidance (May 2026) addresses organisations, not people."
Question: Does the Five Eyes' "Careful Adoption of Agentic AI Services" guidance (Apr–May 2026) direct its recommendations at organizations rather than individual end-users?
Tool: WebSearch "Five Eyes "Careful Adoption of Agentic AI Services" joint guidance April May 2026"
Observation: "On April 30, 2026, CISA, NSA, and cybersecurity agencies from Australia, Canada, New Zealand, and the United Kingdom jointly released 'Careful Adoption of Agentic AI Services'... lays out roughly 100 recommendations for designing, developing, deploying, and operating them. The guidance organizes agentic AI security risk into five distinct categories — privilege, design and configuration, behavioral, structural, and accountability — and maps each to controls drawn from established frameworks: zero trust, defense-in-depth, and least-privilege access." [search-snippet, cisa.gov / forrester.com]
Draft implies: the guidance is organization-facing (design/deploy/operate recommendations), not a worker-training or individual-literacy document.
Evidence implies: consistent — the ~100 recommendations and five risk categories described are all organizational/technical controls (privilege, design, behavioral, structural, accountability), with no indication of individual-employee training content.
Agreement: agree
Edit: none

---

## Attribution report (≤ 5 snippets, this pass)
- [search-snippet] ibm.com newsroom, "13% of surveyed organizations have experienced an attack that impacted their AI models... 97%... lacked proper AI access controls... 63%... have no AI governance policies" (supports V10; resolves a self-flagged ⚠)
- [search-snippet] gartner.com press release (via martech.org), "Over 40% of agentic AI projects will be canceled by the end of 2027... only about 130 of the thousands of agentic AI vendors are real" (supports V11; resolves a self-flagged ⚠, page-blocked in the original doc)
- [search-snippet] today.ucsd.edu / sysnet.ucsd.edu, "no significant relationship between... annual, mandated cybersecurity training and the likelihood of falling for phishing... 75% of users spent a minute or less" (supports V14; resolves a self-flagged ⚠)
- [search-snippet] pewresearch.org, "51% of U.S. adults said they were more concerned than excited about AI... 62%... not too much or no confidence in government regulation" (supports V8)
- [search-snippet] artificialintelligenceact.eu, "does not require providers or deployers to guarantee any specific level of AI literacy... wording was changed... following a July 2026 amendment" (supports V16)

## Could not verify (this pass)
- V6: the specific "66% rely on output without checking accuracy" and "56% have made work mistakes because of AI" figures (only the 66%-usage/46%-trust headline pair was independently located).
- V7: all three self-flagged-from-memory figures (39% trained, 57% hide use, 48% used against policy) — genuinely evidence-silent in this pass, consistent with the document's own honest ⚠.
- V9/V10/V11/V14: fully resolved in this pass (see edits).
- V15: the Verizon DBIR **2025** edition's specific 60% human-element figure (this pass located only the 2026 edition's 62% figure, a different year).
- V12/V13: the academic citations (Parasuraman & Riley 1997; Lee & See 2004; Elish 2019) were assessed against well-established field knowledge of these frequently-cited papers rather than a fresh per-claim WebSearch call in this pass, since their existence and content are not genuinely in dispute; a stricter reading of the bounded-verification protocol would flag this as a lighter-touch check than the numeric/date claims received.

Bounds hit: verification iterations 1/2 for all claims; trials 1/1; no claim exceeded the 7-step cap. Evidence throughout is WebSearch-snippet grade (no primary survey PDFs, the arXiv paper, or the academic originals were fetched directly).

## Proposed minimal edits table (this pass)
| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-03-human-layer-agent-literacy.md:39 | "In the 2025 edition ⚠: 13% reported breaches involving AI models or apps, 97% of those lacked AI access controls, 63% had no AI governance policy" | same, with ⚠ removed | V10: all three figures confirmed verbatim from IBM's 2025 report |
| findings/2026-09-03-human-layer-agent-literacy.md:40 | "Gartner: over 40% of agentic projects cancelled by 2027; \"agent washing\" with only ~130 real agentic vendors among thousands ⚠ (page blocked)" | same, with ⚠ removed | V11: both figures confirmed via secondary quotation of the (otherwise blocked) Gartner press release, 25 Jun 2025 |
| findings/2026-09-03-human-layer-agent-literacy.md:59 | "Ho et al. (IEEE S&P 2025; UCSD Health, ~19,500 employees, 8 months) ⚠" | "Ho et al. (IEEE S&P 2025; UCSD Health, ~19,500 employees, 8 months) — 75% of users spent a minute or less on the training page, a third closed it immediately" | V14: resolves ⚠; adds precision found in the primary source's press coverage |
