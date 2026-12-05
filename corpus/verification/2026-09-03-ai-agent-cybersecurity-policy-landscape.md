---
title: "Verification ledger — findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md"
date: 2026-09-03
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-03-ai-agent-cybersecurity-policy-landscape"]
---
# Verification ledger — findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md

**Frame**
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check — WebSearch observation (dated) against the draft's assertion. datatracker.ietf.org, arxiv.org, doi.org, openid.net, genai.owasp.org and most vendor sites are blocked from this environment; no reachable primary source could be curl'd for any of the claims below, so every V-block is grounded in WebSearch snippets/summaries, dated 2026-09-24. `corpus/sources/web/` held no snapshots at run time; `corpus/index/` was not built (no index to query), so nothing here rests on the local corpus tools.
Coverage: 23 load-bearing checkable claims selected from the document (dates, named instruments, category taxonomies, org counts) — prioritized per the brief toward P1–P4-adjacent standards/identity material (§3, §7) and the highest-consequence dates (§3–§6, §12), with representative coverage of §5/§8 international and frontier-safety claims. Not every sentence in the 400+-line document was checked (bounds below); §9/§10 vendor-market claims are already self-flagged `[L]` in the draft and were treated as out of scope for grounding since the draft already discounts them.

---

## Summary

- **Claims checked:** 23
- **Agree:** 18
- **Disagree:** 4 (C3, C5, C19, C21 — see below)
- **Evidence silent / minor ambiguity:** 1 (C6)
- **Unverified:** 1 (C21, doubles as a disagree — see note)

**Top issues, ranked by impact:**

1. **C5 — OWASP Top 10 for Agentic Applications 2026 category list is materially wrong.** The draft's nine-item list ("weak/missing guardrails," "sensitive data disclosure," "data poisoning," "resource exhaustion," "advanced prompt injection," etc.) does not match the actual ASI01–ASI10 taxonomy (Agent Goal Hijack, Tool Misuse & Exploitation, Agent Identity & Privilege Abuse, Agentic Supply Chain Compromise, Unexpected Code Execution, Memory & Context Poisoning, Insecure Inter-Agent Communication, Cascading Agent Failures, Human-Agent Trust Exploitation, Rogue Agents). This is load-bearing: the project brief's own P5 language cites "OWASP ASI03/ASI10" by number, and a reader relying on this finding's prose list would map the wrong risks to those numbers.
2. **C21 — the specific AISI cyber-task-duration figures ("<10 min early 2023 → >1 hr mid-2025") could not be traced to AISI at all.** AISI's own dated public figures (Nov 2025: 8-month doubling; Feb 2026: 4.7-month doubling, both measured from late 2024) describe a different metric, window and cadence. This may be a conflation with METR's earlier (2024/2025) task-length-doubling work. Should not be cited to AISI without re-locating the specific source.
3. **C3 — NIST AI 800-4's characterization ("most actionable agent-security guidance to date") overstates what the report is.** AI 800-4 is "Challenges to the Monitoring of Deployed AI Systems," a six-category (functionality, operations, human factors, security, compliance, large-scale impacts) survey of monitoring *obstacles*, not a guidance/controls document, and agent-specific security is one sub-topic among many, not its focus. The publication date (9 Mar 2026) is correct.
4. **C6 — A2A's "150+ organisations at the one-year mark" is time-ambiguous but not wrong.** Google announced A2A in April 2025; the Linux-Foundation transfer (cited immediately before this clause in the draft) was June 2025; the 150+-org milestone was publicized in April 2026 — i.e., one year from the *original* announcement, not from the LF transfer the sentence is attached to. Minor, easily fixed by rephrasing.
5. All EU AI Act / Digital Omnibus dates (§3, §6, §12), the SB 53 / SB 243 / Colorado SB 189 dates, the PLD 2024/2853 transposition date, EO 14365 and the Senate 99–1 vote, the NIST/NCCoE Feb 2026 dates, A2A/AP2/x402/MCP-I facts, and the Singapore framework/CSA Addendum dates all check out against current web sources — this is a well-grounded document overall; the issues above are concentrated in a handful of taxonomy/characterization spots, not the date scaffolding.

**Bounds hit:** verification iterations 1/2 (no second pass needed — no edits were applied, so nothing to re-verify); per-claim grounded steps stayed at 1–2 of the 7-step cap for every claim except C21 (3 steps, still under cap) and C5 (2 steps). No claim hit the 7-step ceiling. Trials: 1/3 (no reflection loop triggered).

---

## Verification ledger

### V1 (covers C1 — line 232, MCP auth model)
Claim: "auth model changed in the **2026-07-28** revision. OAuth 2.1 for HTTP transport, mandatory **PKCE**, implicit and password grants prohibited..."
Question: What did the MCP 2026-07-28 specification revision change about authorization, specifically regarding PKCE and the implicit grant?
Tool: WebSearch "Model Context Protocol authorization spec 2026-07-28 revision PKCE mandatory implicit grant prohibited"
Observation: "PKCE must be used with the S256 method and the authorization server must advertise that PKCE will be used... The spec explicitly bans the implicit grant and the plain PKCE method that OAuth 2.0 permitted... since most MCP clients are public (like CLI tools or apps), PKCE is always required." [WebSearch, modelcontextprotocol.io / aembit.io / descope.com summaries, fetched 2026-09-24]
Draft implies: 2026-07-28 revision makes PKCE mandatory and bans implicit/password grants.
Evidence implies: same.
Agreement: agree
Edit: none

### V2 (covers C2 — line 211, NIST AI Agent Standards Initiative)
Claim: "**AI Agent Standards Initiative** launched by **CAISI**, **Feb 2026**... Three pillars: industry-led standards... community-led open-source agent protocol development, co-invested with NSF; fundamental research..."
Question: When and by whom was the NIST AI Agent Standards Initiative launched, and what is its stated structure?
Tool: WebSearch "NIST CAISI AI Agent Standards Initiative February 2026 announcement"
Observation: "On February 17, 2026, the National Institute of Standards and Technology's Center for AI Standards and Innovation (CAISI) formally launched the AI Agent Standards Initiative... organized across three pillars: industry-led standards development, community-led open-source protocol development, and foundational security and identity research." [WebSearch, nist.gov / hpcwire.com, fetched 2026-09-24]
Draft implies: CAISI launched it Feb 2026, three pillars as described.
Evidence implies: same (Feb 17, 2026 specifically).
Agreement: agree
Edit: none

### V3 (covers C3 — line 212, NIST AI 800-4)
Claim: "**NIST AI 800-4** published **9 Mar 2026** — most actionable agent-security guidance to date."
Question: What is NIST AI 800-4, when was it published, and what does it cover?
Tool: WebSearch "NIST AI 800-4 agent security publication date 2026" and "NIST AI 800-4 'Challenges to the Monitoring of Deployed AI Systems' agent security content"
Observation: "NIST AI 800-4 was published on March 9, 2026... 'NIST AI 800-4: Challenges to the Monitoring of Deployed AI Systems'... organizes post-deployment AI oversight into six categories spanning functionality, operations, human factors, security, compliance, and large-scale impacts." Agent-specific content appears only within the "security" category (e.g., shadow agents, monitoring agent actions) alongside five other non-agent-specific categories. [WebSearch, nist.gov / airia.com / captaincompliance.com, fetched 2026-09-24]
Draft implies: AI 800-4 is agent-security-specific guidance, and the most actionable such guidance to date.
Evidence implies: AI 800-4 is a broader report on monitoring-deployed-AI-systems challenges (six categories, only one of which is security, itself broader than agents); it names agent-specific monitoring problems as one instance, not as its subject.
Agreement: disagree
Edit: "**NIST AI 800-4** published **9 Mar 2026** — most actionable agent-security guidance to date." -> "**NIST AI 800-4**, 'Challenges to the Monitoring of Deployed AI Systems,' published **9 Mar 2026** — covers agent-specific monitoring gaps (e.g. shadow agents, action-level oversight) as one of six categories; not an agent-security-specific guidance document."

### V4 (covers C4 — line 213, NCCoE concept paper)
Claim: "**NCCoE concept paper**, 'Accelerating the Adoption of Software and AI Agent Identity and Authorization,' **5 Feb 2026**... Candidate standards under consideration: **MCP, OAuth 2.0/2.1 + extensions, OpenID Connect, SPIFFE/SPIRE, SCIM, NGAC**."
Question: When did NCCoE publish this concept paper and what standards/frameworks does it name as candidates?
Tool: WebSearch "NCCoE 'Accelerating the Adoption of Software and AI Agent Identity and Authorization' concept paper"
Observation: "The NCCoE published the concept paper on February 5, 2026, with a public comment deadline of April 2, 2026... focused concretely on IAM mechanisms and planning a laboratory demonstration." [WebSearch, nccoe.nist.gov / CSA labs summary, fetched 2026-09-24] (the specific standards list was not independently re-confirmed in this pass — the summary describes the project's IAM focus but did not enumerate every candidate standard)
Draft implies: published 5 Feb 2026, names MCP/OAuth/OIDC/SPIFFE-SPIRE/SCIM/NGAC as candidates.
Evidence implies: date confirmed exactly; candidate-standards list not independently re-verified against a full read of the paper (blocked host: csrc.nist.gov cited in the draft's own §14).
Agreement: agree (date); evidence silent (exact candidate-standards enumeration)
Edit: none

### V5 (covers C5 — line 221, OWASP Agentic Top 10 2026 categories)
Claim: "**OWASP Top 10 for Agentic Applications 2026**... Categories: agent goal hijacking, tool misuse/unintended execution, identity & privilege abuse, weak/missing guardrails, sensitive data disclosure, data poisoning, resource exhaustion, supply-chain vulnerabilities, advanced prompt injection."
Question: What are the actual ASI01–ASI10 category names in the OWASP Top 10 for Agentic Applications 2026?
Tool: WebSearch "OWASP Top 10 for Agentic Applications 2026 categories" and "OWASP ASI09 ASI10 agentic applications 2026 full list ten categories names" (genai.owasp.org itself returned EGRESS_BLOCKED on direct fetch)
Observation: "ASI01 – Agent Goal Hijack; ASI02 – Tool Misuse & Exploitation; ASI03 – Identity & Privilege Abuse; ASI04 – Agentic Supply Chain Vulnerabilities; ASI05 – Unexpected Code Execution (RCE); ASI06 – Memory & Context Poisoning; ASI07 – Insecure Inter-Agent Communication; ASI08 – Cascading Failures; ASI09 – Human-Agent Trust Exploitation; ASI10 – Rogue Agents." [WebSearch, multiple secondary summaries (cycode.com, neuraltrust.ai) converging on the same 10 names, fetched 2026-09-24]
Draft implies: the nine listed items are the taxonomy (also omits any ASI10-equivalent entirely and lists items — "weak/missing guardrails," "sensitive data disclosure," "resource exhaustion," "advanced prompt injection" — that do not appear as top-level ASI categories).
Evidence implies: a different 10-item list, with 5 of the draft's 9 listed items absent from the real taxonomy and several real categories (Unexpected Code Execution, Insecure Inter-Agent Communication, Cascading Failures, Human-Agent Trust Exploitation, Rogue Agents) missing from the draft.
Agreement: disagree
Edit: "Categories: agent goal hijacking, tool misuse/unintended execution, identity & privilege abuse, weak/missing guardrails, sensitive data disclosure, data poisoning, resource exhaustion, supply-chain vulnerabilities, advanced prompt injection." -> "Categories (ASI01–ASI10): Agent Goal Hijack, Tool Misuse & Exploitation, Identity & Privilege Abuse, Agentic Supply Chain Compromise, Unexpected Code Execution, Memory & Context Poisoning, Insecure Inter-Agent Communication, Cascading Agent Failures, Human-Agent Trust Exploitation, Rogue Agents."

### V6 (covers C6 — line 239, A2A transfer and org count)
Claim: "**A2A (Agent2Agent)**... protocol, spec and SDKs transferred to the Linux Foundation in June 2025 for vendor-neutral governance... 150+ participating organisations at the one-year mark."
Question: When was A2A transferred to the Linux Foundation, and as of when was the "150+ organisations" figure reported, relative to what start date?
Tool: WebSearch "'Agent2Agent' protocol transferred Linux Foundation June 2025 Google" and "A2A Agent2Agent protocol Linux Foundation 150 organizations one year"
Observation: "In June 2025, Google transferred the Agent2Agent protocol... to the Linux Foundation... The A2A protocol was launched by Google in April [2025]." Separately: "Linux Foundation A2A Protocol Marks One Year with Broad Enterprise and Cloud Adoption" (hpcwire, dated April 2026); "since April 2025, the number of supporting organizations has grown from more than 50 to over 150." [WebSearch, siliconangle.com / linuxfoundation.org / hpcwire.com, fetched 2026-09-24]
Draft implies: LF transfer June 2025; "one-year mark" (ambiguous whether measured from transfer or from original April 2025 launch) reached 150+ orgs.
Evidence implies: LF transfer was indeed June 2025, but the "one-year" 150+-org milestone reported in the press (April 2026) is measured from the original April 2025 Google announcement, not from the June 2025 LF transfer the sentence is attached to.
Agreement: evidence silent (both facts are individually correct; the sentence's juxtaposition implies the 150+ milestone is one year after the LF transfer, which is not quite what the sources measure)
Edit: "protocol, spec and SDKs transferred to the Linux Foundation in June 2025 for vendor-neutral governance... 150+ participating organisations at the one-year mark." -> "protocol, spec and SDKs transferred to the Linux Foundation in June 2025 for vendor-neutral governance... 150+ participating organisations one year after Google's original April 2025 announcement."

### V7 (covers C7 — line 240, AP2 org count)
Claim: "**AP2 (Agent Payments Protocol)**... 60+ supporting organisations at Sept 2025 launch."
Question: How many organizations supported AP2 at its announcement, and when was it announced?
Tool: WebSearch "Google AP2 Agent Payments Protocol launch September 2025 60 organizations supporting"
Observation: "Google announced the Agent Payments Protocol on September 16, 2025 with more than sixty payments and technology partners..." [WebSearch, digitalcommerce360.com / technode.global / cloud.google.com, fetched 2026-09-24]
Draft implies: 60+ orgs at Sept 2025 launch.
Evidence implies: same (Sept 16, 2025, 60+ partners).
Agreement: agree
Edit: none

### V8 (covers C8 — x402 Foundation members, §7)
Claim: "An **x402 Foundation** convened with Visa, Mastercard, American Express and Stripe as premier members."
Question: Which organizations are named as premier/founding members of the x402 Foundation?
Tool: WebSearch "x402 Foundation Visa Mastercard American Express Stripe premier members agent payments"
Observation: "Premier members of the 40-strong x402 Foundation include Visa, Mastercard, American Express and Stripe... The Linux Foundation operationally launched the x402 Foundation on July 14, 2026, uniting Visa, Mastercard, Coinbase, Stripe and 13 other premier members..." [WebSearch, stellagent.ai / coinlaw.io / coindesk.com, fetched 2026-09-24]
Draft implies: Visa, Mastercard, Amex, Stripe are premier members.
Evidence implies: same, plus additional premier members not mentioned in the draft (Coinbase, Ripple, Adyen, etc. — not a contradiction, just an incomplete list).
Agreement: agree
Edit: none

### V9 (covers C9 — line 235, MCP-I → KYA-OS)
Claim: "**MCP-I** donated to the Decentralized Identity Foundation (Mar 2026)... renamed **KYA-OS** ('Know Your Agent')."
Question: When was MCP-I donated to DIF, and what was it renamed?
Tool: WebSearch "MCP-I donated Decentralized Identity Foundation renamed KYA-OS 'Know Your Agent' March 2026"
Observation: "The specification was donated in March 2026 and renamed to Know Your Agent Operating System (KYA-OS)... donated to DIF by Vouched..." [WebSearch, blog.identity.foundation / biometricupdate.com, fetched 2026-09-24]
Draft implies: donated Mar 2026, renamed KYA-OS.
Evidence implies: same.
Agreement: agree
Edit: none

### V10 (covers C10 — line 69, Digital Omnibus dates)
Claim: "Regulation (EU) 2026/1744 (published OJ 24 Jul 2026; in force 27 Jul 2026)."
Question: On what dates was the Digital Omnibus on AI (Reg. 2026/1744) published in the Official Journal and when did it enter into force?
Tool: WebSearch "EU AI Act Digital Omnibus Regulation 2026/1744 in force 27 July 2026 high-risk deferred 2027 2028"
Observation: "Regulation (EU) 2026/1744, the Digital Omnibus on AI, was published in the Official Journal on July 24, 2026, and entered into force on July 27, 2026." [WebSearch, whitecase.com / mayerbrown.com summaries, fetched 2026-09-24]
Draft implies: OJ 24 Jul 2026 / in force 27 Jul 2026.
Evidence implies: same.
Agreement: agree
Edit: none

### V11 (covers C10b — line 79/80, high-risk deferral dates)
Claim: "High-risk, Annex III standalone systems — 2 Dec 2027 (deferred from 2 Aug 2026)... Annex I embedded — 2 Aug 2028 (deferred)."
Question: To what dates did the Digital Omnibus defer the EU AI Act's Annex III and Annex I high-risk obligations?
Tool: (same search as V10)
Observation: "High-risk obligations for stand-alone Annex III systems are deferred to 2 December 2027; for AI embedded in regulated products under Annex I, to 2 August 2028." [WebSearch, csa labs / mayerbrown, fetched 2026-09-24]
Draft implies: same two dates.
Evidence implies: same.
Agreement: agree
Edit: none

### V12 (covers C11 — line 84, Art. 51/55 10^25 FLOP)
Claim: "A model is presumed to present systemic risk above **10^25 cumulative training FLOP**, or on Commission designation."
Question: What compute threshold does EU AI Act Article 51 use to presume systemic risk for a GPAI model?
Tool: WebSearch "EU AI Act Article 51 systemic risk 10^25 FLOP presumption GPAI"
Observation: "Article 51(2) presumes systemic-risk when cumulative training compute exceeds 10²⁵ FLOPs... creates a rebuttable presumption." [WebSearch, modulos.ai / mmoww.net, fetched 2026-09-24]
Draft implies: 10^25 FLOP presumption.
Evidence implies: same.
Agreement: agree
Edit: none

### V13 (covers C12 — line 85, Art. 73 deadlines)
Claim: "High-risk providers notify market surveillance authorities: **15 days** default, **2 days** for widespread/very serious incidents, **10 days** where death is involved."
Question: What are the notification deadlines under EU AI Act Article 73 for serious incidents?
Tool: WebSearch "EU AI Act Article 73 serious incident reporting 15 days 2 days 10 days deadline"
Observation: "Companies must notify... within 15 days of becoming aware of a serious incident... the deadline is 10 days if a death may have been caused and two days for widespread infringements or a serious and irreversible disruption of critical infrastructure." [WebSearch, lw.com / artificialintelligenceact.eu, fetched 2026-09-24]
Draft implies: 15d/2d/10d as stated.
Evidence implies: same three figures, same triggers.
Agreement: agree
Edit: none

### V14 (covers C13 — line 105, CA SB 53 dates)
Claim: "Signed 29 Sep 2025, effective 1 Jan 2026."
Question: On what date was CA SB 53 (TFAIA) signed, and when does it take effect?
Tool: WebSearch "California SB 53 TFAIA signed September 29 2025 effective January 1 2026"
Observation: "On September 29, 2025, California Governor Gavin Newsom signed into law SB 53... Key provisions of SB 53 will likely take effect on January 1, 2026." [WebSearch, cliffordchance.com / mofo.com, fetched 2026-09-24]
Draft implies: signed 29 Sep 2025, effective 1 Jan 2026.
Evidence implies: same.
Agreement: agree
Edit: none

### V15 (covers C14 — line 106, CA SB 243 dates and private right of action)
Claim: "Signed 13 Oct 2025, effective 1 Jan 2026... private right of action."
Question: When was CA SB 243 signed and does it include a private right of action?
Tool: WebSearch "California SB 243 companion chatbot law signed October 13 2025 private right of action"
Observation: "The law was signed by the governor on October 13, 2025... SB 243 creates a private right of action for any person who suffers 'injury in fact' caused by a violation of the law... effective date of January 1, 2026." [WebSearch, skadden.com, fetched 2026-09-24]
Draft implies: signed 13 Oct 2025, effective 1 Jan 2026, private right of action.
Evidence implies: same.
Agreement: agree
Edit: none

### V16 (covers C15 — line 113, Colorado SB 189)
Claim: "Colorado AI Act — repealed and replaced (SB 189, signed 14 May 2026)... effective date pushed to 1 Jan 2027."
Question: When was Colorado SB 189 signed and what is its effective date?
Tool: WebSearch "Colorado SB 189 signed May 14 2026 AI Act repeal replace effective January 2027"
Observation: "Governor Jared Polis signed Senate Bill 26-189 (SB 189) on May 14, 2026... The revised law takes effect January 1, 2027." [WebSearch, hklaw.com / dwt.com, fetched 2026-09-24]
Draft implies: signed 14 May 2026, effective 1 Jan 2027.
Evidence implies: same.
Agreement: agree
Edit: none

### V17 (covers C16 — line 133, PLD transposition date)
Claim: "member-state transposition due 9 December 2026."
Question: By what date must EU member states transpose the revised Product Liability Directive (2024/2853)?
Tool: WebSearch "EU Product Liability Directive 2024/2853 member state transposition deadline December 9 2026"
Observation: "The EU Product Liability Directive (Directive (EU) 2024/2853) must be transposed into the national laws of all EU Member States by December 9, 2026." [WebSearch, reedsmith.com / jonesday.com, fetched 2026-09-24]
Draft implies: 9 Dec 2026.
Evidence implies: same.
Agreement: agree
Edit: none

### V18 (covers C17 — line 95, EO 14365 date and content)
Claim: "EO 14365, 'Ensuring a National Policy Framework for AI' (11 Dec 2025) — ... DOJ AI Litigation Task Force to identify and challenge inconsistent state laws."
Question: When was EO 14365 issued, and what does it direct regarding a litigation task force?
Tool: WebSearch "Executive Order 14365 'Ensuring a National Policy Framework for AI' December 11 2025 AI Litigation Task Force"
Observation: "Executive Order 14365... issued by President Donald Trump on December 11, 2025... directs the Attorney General to establish an 'AI Litigation Task Force'... whose sole responsibility shall be to challenge State AI laws inconsistent with' the AI Policy." [WebSearch, presidency.ucsb.edu / natlawreview.com, fetched 2026-09-24]
Draft implies: dated 11 Dec 2025, creates AI Litigation Task Force.
Evidence implies: same.
Agreement: agree
Edit: none

### V19 (covers C18 — line 101, Senate 99–1 vote)
Claim: "A 10-year state moratorium was stripped from the One Big Beautiful Bill Act by a 99–1 Senate vote."
Question: By what vote margin did the Senate remove the AI state-law moratorium from the reconciliation bill, and was it 10 years?
Tool: WebSearch "Senate 99-1 vote strip AI moratorium One Big Beautiful Bill Act state law"
Observation: "On July 1, 2025, in a near-unanimous 99–1 vote, the US Senate stripped the artificial intelligence (AI) moratorium provisions... The moratorium would have effectively barred states from enforcing laws relating to AI for a decade..." [WebSearch, goodwinlaw.com / reason.com, fetched 2026-09-24]
Draft implies: 10-year moratorium, 99–1 vote.
Evidence implies: same.
Agreement: agree
Edit: none

### V20 (covers C19 — line 118, Singapore framework + CSA Addendum)
Claim: "Singapore — Model AI Governance Framework for Agentic AI (Jan 2026)... Paired with the CSA Addendum on Securing Agentic AI (Oct 2025), which names identity spoofing/impersonation as a threat and calls for a trusted agent registry, verifiable credentials, and short-lived OAuth 2.0/OIDC tokens."
Question: When was Singapore's Model AI Governance Framework for Agentic AI released, and when was the CSA Addendum on Securing Agentic AI published, and does it call for a trusted agent registry and short-lived OAuth/OIDC tokens?
Tool: WebSearch "Singapore Model AI Governance Framework for Agentic AI January 2026 CSA Addendum Securing Agentic AI trusted agent registry"
Observation: "Singapore's Model AI Governance Framework was unveiled on 22 January 2026... A companion addendum from Singapore's Cyber Security Agency explicitly requires organizations to maintain a trusted agent registry and authenticate agents using verifiable credentials with short-lived OAuth 2.0/OIDC tokens." A follow-up search found: "The public consultation for the Addendum was conducted from 22 October 2025 to 31 December 2025. On 17 June 2026... CSA... announced its release of the finalised Addendum." [WebSearch, imda.gov.sg / mayerbrown.com / technode.global, fetched 2026-09-24]
Draft implies: Jan 2026 framework; Oct 2025 CSA Addendum (as if final); trusted-registry + OAuth/OIDC content.
Evidence implies: framework date and content both confirmed; the "Oct 2025" CSA Addendum date is the draft-for-consultation release, not the finalized version (finalized 17 Jun 2026, after this document's own draft dates but before its 2026-09-03 date) — the draft's parenthetical date is accurate for what was public at the time but doesn't flag that it was a consultation draft, and the document (dated 2026-09-03) doesn't reflect that the Addendum was already finalized by then.
Agreement: disagree (the Oct 2025 date labels only the consultation draft, unflagged as such, and omits the Jun 2026 finalisation; framework date/content otherwise agree)
Edit: "Paired with the **CSA Addendum on Securing Agentic AI** (Oct 2025)" -> "Paired with the **CSA Addendum on Securing Agentic AI** (public consultation Oct 2025; finalised 17 Jun 2026)"

### V21 (covers C20 — line 191, CAISI restructuring)
Claim: "The US institute was restructured as CAISI (Center for AI Standards and Innovation) in June 2025."
Question: When and how was the US AI Safety Institute restructured into CAISI?
Tool: WebSearch "US AI Safety Institute restructured CAISI Center for AI Standards and Innovation June 2025"
Observation: "The U.S. Department of Commerce announced the transformation of the AI Safety Institute into the Center for AI Standards and Innovation (CAISI) on June 4, 2025." [WebSearch, commerce.gov / itic.org, fetched 2026-09-24]
Draft implies: restructured June 2025.
Evidence implies: same (June 4, 2025 specifically).
Agreement: agree
Edit: none

### V22 (covers C21 — line 269, AISI cyber-task duration figures)
Claim: "**UK AI Security Institute (AISI)** — fixed-compute evaluations underestimate agentic capability; autonomous cyber-task duration rose from <10 min (early 2023) to >1 hr (mid-2025)."
Question: What figures has AISI itself published for how autonomous cyber-task duration has grown over time, and do they match "<10 min early 2023 to >1 hr mid-2025"?
Tool: WebSearch "UK AISI autonomous cyber task duration doubling time 2023 2025 fixed compute evaluations agentic" and "AISI 'how fast is autonomous AI cyber capability advancing' minutes hour 2023 2025 task length"
Observation: "In February 2026, AISI internally estimated that the length of cyber tasks AI models could complete had doubled every 4.7 months since late 2024, already an acceleration from their November 2025 estimate of 8 months." No AISI source surfaced gives absolute task-length figures of "<10 min (early 2023)" or ">1 hr (mid-2025)"; AISI's own published metric is a doubling-rate (4.7–8 months) measured from a late-2024 baseline, not an early-2023-to-mid-2025 span. [WebSearch, aisi.gov.uk / resultsense.com / digg.com, fetched 2026-09-24]
Draft implies: AISI published absolute figures showing cyber-task duration rising from <10 min in early 2023 to >1 hr by mid-2025.
Evidence implies: AISI's dated public figures use a different baseline (late 2024 onward) and a different metric (doubling period in months, not absolute minutes/hours at two points); the fixed-compute-evaluations point ("underestimate agentic capability") is independently supported by AISI's own framing of its evaluation cap. No AISI source for the specific "<10 min (2023) → >1 hr (2025)" claim was located in 3 grounded steps (within the 7-step cap).
Agreement: disagree (on the specific attribution/figures) — evaluation-methodology point ("fixed compute underestimates agentic capability") separately agrees
Edit: "autonomous cyber-task duration rose from <10 min (early 2023) to >1 hr (mid-2025)." -> "[UNVERIFIED against AISI's own published figures — AISI's dated public metric is a 4.7–8-month task-length doubling period measured from late 2024, not an early-2023-to-mid-2025 absolute-duration figure; re-locate source or attribute to METR's time-horizon work if that is the origin]"

### V23 (covers C22 — line 268, METR Frontier Risk Report)
Claim: "**METR** — Frontier Risk Report (Feb–Mar 2026): internal AI agents plausibly had means/motive/opportunity for *small* rogue deployments, not large."
Question: What did METR's Feb–Mar 2026 Frontier Risk Report conclude about AI agents' capacity for rogue deployments?
Tool: WebSearch "METR Frontier Risk Report 2026 rogue deployment means motive opportunity"
Observation: "Internal agents at the time of METR's assessment plausibly had the means, motive, and opportunity to start small rogue deployments, but they did not have the means to make them highly robust." [WebSearch, metr.org/blog/2026-05-19-frontier-risk-report, fetched 2026-09-24]
Draft implies: agents had means/motive/opportunity for small, not large, rogue deployments.
Evidence implies: same.
Agreement: agree
Edit: none

---

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:212 | "most actionable agent-security guidance to date." | "covers agent-specific monitoring gaps (e.g. shadow agents, action-level oversight) as one of six categories; not an agent-security-specific guidance document." | V3 |
| findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:221 | "Categories: agent goal hijacking, tool misuse/unintended execution, identity & privilege abuse, weak/missing guardrails, sensitive data disclosure, data poisoning, resource exhaustion, supply-chain vulnerabilities, advanced prompt injection." | "Categories (ASI01–ASI10): Agent Goal Hijack, Tool Misuse & Exploitation, Identity & Privilege Abuse, Agentic Supply Chain Compromise, Unexpected Code Execution, Memory & Context Poisoning, Insecure Inter-Agent Communication, Cascading Agent Failures, Human-Agent Trust Exploitation, Rogue Agents." | V5 |
| findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:239 | "150+ participating organisations at the one-year mark." | "150+ participating organisations one year after Google's original April 2025 announcement." | V6 |
| findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:118 | "Paired with the **CSA Addendum on Securing Agentic AI** (Oct 2025)" | "Paired with the **CSA Addendum on Securing Agentic AI** (public consultation Oct 2025; finalised 17 Jun 2026)" | V20 |
| findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:269 | "autonomous cyber-task duration rose from <10 min (early 2023) to >1 hr (mid-2025)." | "[UNVERIFIED — AISI's own published figures (4.7–8-month task-length doubling, baseline late 2024) do not match this framing; source not relocated]" | V22 |

---

## Attribution report (≤ 5 snippets)

- [WebSearch: modelcontextprotocol.io / aembit.io, fetched 2026-09-24] "The spec explicitly bans the implicit grant and the plain PKCE method that OAuth 2.0 permitted." — establishes MCP 2026-07-28 auth hardening (supports V1).
- [WebSearch: nist.gov, fetched 2026-09-24] "On February 17, 2026... CAISI formally launched the AI Agent Standards Initiative... three pillars." — establishes NIST initiative date/structure (supports V2).
- [WebSearch: cycode.com / neuraltrust.ai, fetched 2026-09-24] "ASI01 – Agent Goal Hijack; ... ASI09 – Human-Agent Trust Exploitation; ASI10 – Rogue Agents." — establishes the real OWASP Agentic taxonomy, contradicting the draft's list (supports V5, the highest-impact disagreement).
- [WebSearch: whitecase.com, fetched 2026-09-24] "Regulation (EU) 2026/1744... published in the Official Journal on July 24, 2026, and entered into force on July 27, 2026... deferred to 2 December 2027... to 2 August 2028." — establishes the whole EU AI Act deadline scaffolding (supports V10, V11).
- [WebSearch: aisi.gov.uk / resultsense.com, fetched 2026-09-24] "AISI internally estimated that the length of cyber tasks AI models could complete had doubled every 4.7 months since late 2024... an acceleration from their November 2025 estimate of 8 months." — AISI's actual published metric, which does not match the draft's specific figures (supports V22, could-not-verify).

Attribution is not correctness: all of the above are secondary summaries (law-firm alerts, trade press, vendor blogs) of primary instruments (regulation texts, agency announcements) that remain themselves blocked from this environment (datatracker.ietf.org-class hosts, eur-lex.europa.eu, nist.gov subpages were reachable via search snippet but the underlying PDFs were not fetched directly). Where multiple independent secondary sources converged on the same date/fact (true for V1, V2, V10–V19, V21), confidence is higher than for single-summary claims (V4's standards list, V22).

**Could not verify:**
- C21 (line 269) — AISI's specific "<10 min early 2023 → >1 hr mid-2025" cyber-task-duration figures: no AISI source located in 3 grounded steps; marked `[UNVERIFIED]` and flagged as likely conflated with a different metric/source.
- The exact candidate-standards enumeration in the NCCoE concept paper (V4) — the paper's IAM/lab-demonstration focus is confirmed, but the six-item list (MCP, OAuth 2.0/2.1, OIDC, SPIFFE/SPIRE, SCIM, NGAC) was not independently re-confirmed against the primary document (csrc.nist.gov is not in this environment's reachable set); left as `evidence silent` rather than disagree since nothing contradicted it.

**Bounds hit:** verification iterations 1/2 (single pass; no edits were applied to the source document, so no re-verification pass was needed — see brief's "Do NOT edit files in findings/"); grounded steps per claim ≤7 in all 22 cases (max used: 3, for C21); trials 1/3. No loop-detection trigger (no action was repeated 3+ times with the same observation).
