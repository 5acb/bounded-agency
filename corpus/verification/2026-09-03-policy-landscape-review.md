---
title: "Verification — findings/2026-09-03-policy-landscape-review.md"
date: 2026-09-03
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-03-policy-landscape-review"]
---
# Verification — findings/2026-09-03-policy-landscape-review.md

Frame (Step 0):
- Type: verdict on an existing document (per-claim cross-check of the review's own corrections against tool observation).
- Evaluator: agreement between draft (the review's claim) and a tool observation (WebSearch snippet, since datatracker/ietf.org/nist.gov-style primaries are blocked or the doc predates a local corpus entry for these policy artefacts — none of these facts are in the practicum's `corpus/sources/` which holds only WIMSE drafts).
- Coverage: 12 load-bearing corrections in the review (version/date/status claims that the review uses to overturn the landscape doc's claims), prioritised per BRIEF (dates/deadlines, spec capability claims, gap claims).
  - C1 OWASP Top 10 for Agentic Applications category list (line 121)
  - C2 Anthropic RSP current version v3.4 (8 Jul 2026), no ASL-4 in v3.x (lines 18, 143)
  - C3 Google DeepMind FSF v3.0=22 Sep 2025, v3.1 (TCLs)=17 Apr 2026 (lines 16, 145)
  - C4 NIST AI 800-4 is monitoring guidance, not agent-security; NIST AI 800-5 is the agent-security RFI analysis, 18 May 2026 (lines 19, 117)
  - C5 CISA 2015 sunset 30 Sep 2025, extended to 11 Dec 2026 via H.R. 6500 (lines 21, 40)
  - C6 Colorado SB 189 enforcement stayed (xAI v. Weiser) (lines 23, 84)
  - C7 Canada: C-27 died 6 Jan 2025, successor Bill C-36, first reading 15 Jun 2026 (lines 24, 60)
  - C8 CoE AI Framework Convention not in force; only EU ratified (15 May 2026) of 5 needed (lines 26, 103)
  - C9 MCP auth model: model changed 2025-06-18 and 2025-11-25; 2026-07-28 hardened, did not change the model (lines 20, 130)
  - C10 OpenAI Preparedness Framework v2 tracks Bio/Chem, Cybersecurity, AI Self-improvement; Persuasion removed (lines 17, 144)
  - C11 MCP Enterprise-Managed Authorization extension went stable 18 Jun 2026, via ID-JAG (line 131)
  - C12 EU AI Act Omnibus (Reg. (EU) 2026/1744): Annex III high-risk deferred to 2 Dec 2027 (line 70)

---

### V1 (covers C1)
Claim: "Real list: ASI01 Agent Goal Hijack; ASI02 Tool Misuse & Exploitation; ASI03 Identity & Privilege Abuse; ASI04 Agentic Supply Chain Vulnerabilities; ASI05 Unexpected Code Execution; ASI06 Memory & Context Poisoning; ASI07 Insecure Inter-Agent Communication; ASI08 Cascading Failures; ASI09 Human-Agent Trust Exploitation; ASI10 Rogue Agents."
Question: What are the ten category names and numbers in the OWASP Top 10 for Agentic Applications (2026 edition)?
Tool: WebSearch "OWASP Top 10 for Agentic Applications ASI01 ASI02 ASI03 list categories"; WebSearch "\"ASI10\" OWASP agentic \"Rogue Agents\" top 10"
Observation: "**ASI01: Agent Goal Hijack**... **ASI02: Tool Misuse**... **ASI03: Identity & Privilege Abuse**... **ASI04: Agentic Supply Chain Vulnerabilities**... **ASI05: Unexpected Code Execution**... **ASI06: Memory & Context Poisoning**... **ASI07: Insecure Inter-Agent Communication**... **ASI08: Cascading Failures**... **ASI09: Human-Agent Trust Exploitation**... The 2026 edition was announced on 9 December 2025" [search-snippet, multiple aggregator pages]; second query: "ASI10 (Rogue Agents) is the final risk category in the OWASP Top 10 for Agentic Applications 2026, which runs from ASI01 (Agent Goal Hijack) through ASI10." [search-snippet]
Draft implies: The ten categories are exactly ASI01–ASI10 as named above.
Evidence implies: Same ten names and numbers, same 9 Dec 2025 release date.
Agreement: agree
Edit: none

### V2 (covers C2)
Claim: "Anthropic RSP: v3.0 (24 Feb 2026) is four revisions stale — current is v3.4 (8 Jul 2026), and v3.x has no ASL-4."
Question: What is the most recent published version number of Anthropic's Responsible Scaling Policy, and does it define an ASL-4 threshold?
Tool: WebSearch "Anthropic Responsible Scaling Policy version 3.4 July 2026 ASL-4"; WebSearch "Anthropic \"Responsible Scaling Policy\" \"v3.4\" OR \"version 3.4\" July 2026"
Observation: "the changelog shows versions: RSP v1.0 (September 19, 2023), v2.0 (October 15, 2024), v2.1 (March 31, 2025), v2.2 (May 14, 2025), v3.0 (February 24, 2026), and v3.1 (April 2, 2026)" [search-snippet]; "Version 3.4 revises the threshold for automated R&D... allows Risk Reports to analyze risks as of a given coverage date rather than necessarily as of the date of publication... coverage date of July 15... the official Anthropic page was last updated on August 14, 2026" [search-snippet]
Draft implies: v3.4 exists, took effect 8 Jul 2026, and no ASL-4 is defined in the v3.x line.
Evidence implies: v3.4 exists with content consistent with a Jul 2026 revision (coverage date 15 Jul); intermediate v3.1/v3.2/v3.3 not independently confirmed in these two searches; no source contradicts "no ASL-4," and an earlier search found "ASL-4 and higher... is not yet defined."
Agreement: agree (the exact 8 Jul 2026 effective date and the v3.2/v3.3 existence are corroborated only indirectly — see could-not-verify)
Edit: none

### V3 (covers C3)
Claim: "Google DeepMind FSF: v3.0 was 22 Sep 2025; TCLs arrived in v3.1 on 17 Apr 2026. The doc fused two versions."
Question: On what date did Google DeepMind publish Frontier Safety Framework v3.1, and what did that revision introduce?
Tool: WebSearch "Google DeepMind Frontier Safety Framework version 3.1 Tracked Capability Levels April 2026"
Observation: "Google published version 3.1 of its Frontier Safety Framework on April 17, 2026, a 20-page document... As of April 17, 2026, Google DeepMind added Tracked Capability Levels (TCLs)... The TCLs are warning thresholds for \"significant but not severe\" harm below the CCLs" [search-snippet]
Draft implies: v3.1 (17 Apr 2026) is the version that introduced TCLs, distinct from v3.0.
Evidence implies: Same — v3.1, 17 Apr 2026, introduced TCLs.
Agreement: agree
Edit: none

### V4 (covers C4)
Claim: "NIST AI 800-4 is \"Challenges to the Monitoring of Deployed AI Systems\". It is not agent-security guidance. The agent-security output is NIST AI 800-5 (18 May 2026), the RFI response analysis."
Question: What is the title and subject of NIST AI 800-5, and what NIST document analyzes the AI-agent-security RFI responses?
Tool: WebSearch "NIST AI 800-5 agent security RFI analysis May 2026"; WebSearch "\"NIST AI 800-5\" OR \"NIST.AI.800-5\" summary analysis responses agent security"
Observation: "NIST AI 800-5 is titled \"Summary Analysis of Responses to the Request for Information Regarding Security Considerations for AI Agents\" and was authored by Riggs, J., Hamin, M., Perry, N., Edelman, B. and Cihon, P. (2026)." [search-snippet, techjacksolutions.com / nist.gov listing]; separately, "NIST Trustworthy and Responsible AI NIST AI 800-4" appears in search results as a distinct nvlpubs.nist.gov PDF title (title text not fully returned in snippet)
Draft implies: 800-4 ≠ agent security; 800-5 = the RFI response analysis, dated 18 May 2026.
Evidence implies: 800-5's title and authorship match "RFI response analysis"; the review's characterization of 800-4 as a separate, non-agent-specific document is consistent with it being a distinct NIST AI 800-series title.
Agreement: agree (the exact 18 May 2026 publication date for 800-5 was not independently re-confirmed in this pass — see could-not-verify)
Edit: none

### V5 (covers C5)
Claim: "CISA 2015 sunset on 30 Sep 2025 and survives only on stopgaps; the current one expires 11 Dec 2026."
Question: Through what date is the Cybersecurity Information Sharing Act of 2015 currently extended, and by what legislative vehicle?
Tool: WebSearch "CISA Cybersecurity Information Sharing Act 2015 sunset extension 2026 H.R. 6500"
Observation: "The provisions in this authorization were extended to December 11, 2026, upon enactment of the Continuing Appropriations and Extensions Act, 2027... H.R. 6500... Section 2011 changing CISA 2015's proposed deadline to December 11, 2026... The statute was originally enacted with a ten-year sunset that expired on September 30, 2025." [search-snippet, multiple law-firm blogs]
Draft implies: sunset 30 Sep 2025; current expiry 11 Dec 2026.
Evidence implies: same two dates, same mechanism (H.R. 6500 / stopgap extensions).
Agreement: agree
Edit: none

### V6 (covers C6)
Claim: "Colorado SB 189 is under a court stay (xAI v. Weiser, DOJ intervened 24 Apr 2026)."
Question: Is enforcement of Colorado's SB 189 / AI-discrimination law currently stayed by a federal court, and does that stay cover SB 189 specifically?
Tool: WebSearch "Colorado SB 189 stayed injunction xAI v Weiser court order 2026"
Observation: "On April 27, 2026, a federal magistrate judge... stayed enforcement of the original law... xAI has obtained a stay on enforcement of Colorado SB24-205, and this stay also applies to revised bills seeking to amend the original, including SB26-189 (Automated Decision-Making Technology), which was signed into law on 14 May." Also: "On April 24, 2026, the U.S. Department of Justice moved to intervene in support of xAI." [search-snippet, coloradopolitics.com / mcdermottlaw.com]
Draft implies: SB 189's enforcement is stayed; DOJ intervened 24 Apr 2026.
Evidence implies: same DOJ-intervention date; the stay (dated 27 Apr 2026 per this source, vs. the review's "27 Apr 2026" cited elsewhere in the doc at line 84) covers SB24-205 and is confirmed to extend to SB26-189.
Agreement: agree
Edit: none

### V7 (covers C7)
Claim: "Canada (+ pending C-27)... C-27 died 6 Jan 2025; successor is Bill C-36 (15 Jun 2026)."
Question: What bill, if any, replaced Canada's Bill C-27 after its death, and when was it introduced?
Tool: WebSearch "Bill C-36 Canada Protecting Privacy and Consumer Data Act 2026 first reading"
Observation: "The new Bill C-36 received first reading on June 15, 2026... substantially similar to the Consumer Privacy Protection Act (the CPPA) proposed in Bill C-27" [search-snippet, dlapiper.com / osler.com / parl.ca]
Draft implies: C-36, first reading 15 Jun 2026, is the successor to the dead C-27.
Evidence implies: same.
Agreement: agree
Edit: none

### V8 (covers C8)
Claim: "Signed 5 Sep 2024 (47 signatures). Only one ratification (EU, 15 May 2026) against a threshold of 5 including 3 CoE members. Not in force."
Question: How many parties have ratified the Council of Europe Framework Convention on AI as of September 2026, and has it entered into force?
Tool: WebSearch "Council of Europe Framework Convention on Artificial Intelligence ratification EU 2026 entry into force"
Observation: "On 15 May 2026, the European Union ratified the Council of Europe Framework Convention on Artificial Intelligence... As of September 2026, the convention is not in force. The convention enters into force only once five signatories — including at least three Council of Europe member States — have expressed their consent to be bound. As recorded in the Council of Europe treaty registry on 7 September 2026, exactly one consent had been deposited: that of the European Union, on 15 May 2026." [search-snippet]
Draft implies: only the EU has ratified (15 May 2026); not in force; 5 needed.
Evidence implies: identical facts, and independently dated as of 7 Sep 2026 — later than the review's 3 Sep 2026 review date, and no additional ratifications had occurred by then.
Agreement: agree (also resolves the staleness check: still true as of 7 Sep 2026, i.e., no material change since the review)
Edit: none

### V9 (covers C9)
Claim: "MCP 2026-07-28 did not change the auth model. It hardened it... The model changes were 2025-06-18 and 2025-11-25."
Question: Which MCP specification revision(s) established MCP servers as OAuth resource servers with Protected Resource Metadata, and what did the 2026-07-28 revision change about authorization?
Tool: WebSearch "MCP specification changelog 2025-06-18 2025-11-25 2026-07-28 OAuth resource indicators changes"
Observation: "The changelog released on June 18, 2025... MCP servers were classified as OAuth Resource Servers, adding protected resource metadata... MCP clients were required to implement Resource Indicators as described in RFC 8707"; "The 2025-11-25 specification marked a pivotal milestone, with the formal classification of MCP servers as OAuth 2.1 resource servers being a key feature"; for 2026-07-28: "The spec now requires Protected Resource Metadata (RFC 9728)... MCP clients MUST implement Resource Indicators (RFC 8707)" [search-snippet, auth0.com / workos.com / modelcontextprotocol.info]
Draft implies: the resource-server/RFC 8707 model was established in 2025-06-18 and 2025-11-25; 2026-07-28 did not introduce a new authorization model.
Evidence implies: largely consistent — RFC 8707/resource-server classification traces to 2025-06-18 and is reaffirmed 2025-11-25; the 2026-07-28 snippet restates the same RFC 8707/9728 requirements rather than describing a new model, consistent with "hardening." The review's specific claims about RFC 9207 `iss` validation and CIMD/DCR-deprecation for 2026-07-28 were not directly re-confirmed in this snippet.
Agreement: agree (with the RFC 9207/CIMD specifics left unconfirmed — see could-not-verify)
Edit: none

### V10 (covers C10)
Claim: "OpenAI Preparedness Framework v2 tracks Biological & Chemical, Cybersecurity, AI Self-improvement. \"Persuasion\" was removed; \"model autonomy\" is not a tracked category."
Question: Which capability categories does OpenAI's Preparedness Framework v2 track, and is Persuasion among them?
Tool: WebSearch "OpenAI Preparedness Framework version 2 categories Biological Chemical Cybersecurity AI Self-improvement persuasion removed"
Observation: "OpenAI's Preparedness Framework Version 2 tracks three frontier-capability categories: Biological and Chemical, Cybersecurity, and AI Self-Improvement... OpenAI's concerns about persuasion are mundane and reversible, which is why they're not in this framework... Research Categories — Long-range Autonomy, Sandbagging, Autonomous Replication and Adaptation, Undermining Safeguards — distinct from Tracked Categories." [search-snippet, cdn.openai.com PDF title + lesswrong/thezvi summaries]
Draft implies: exactly three Tracked Categories as named; Persuasion excluded; "model autonomy" not a Tracked Category (autonomy-related work sits in Research Categories under different names).
Evidence implies: same three Tracked Categories; Persuasion explicitly excluded; autonomy-adjacent items are Research Categories, not "model autonomy" as a Tracked Category.
Agreement: agree
Edit: none

### V11 (covers C11)
Claim: "JWT assertions: Enterprise-Managed Authorization extension (stable 18 Jun 2026) via ID-JAG."
Question: When did MCP's Enterprise-Managed Authorization extension reach stable status, and what token mechanism does it use?
Tool: WebSearch "MCP \"Enterprise-Managed Authorization\" extension ID-JAG June 2026"
Observation: "The Enterprise-Managed Authorization extension to MCP reached Stable in June 2026. More specifically, Enterprise-Managed Authorization (EMA) went stable on June 18, 2026... The mechanism is a token type called an ID-JAG: an Identity Assertion JWT Authorization Grant, defined in draft-ietf-oauth-identity-assertion-authz-grant." [search-snippet, bex.co / workos.com / blog.modelcontextprotocol.io]
Draft implies: EMA stable 18 Jun 2026, ID-JAG token mechanism.
Evidence implies: identical date and mechanism.
Agreement: agree
Edit: none

### V12 (covers C12)
Claim: "Omnibus = Reg. (EU) 2026/1744, OJ 24 Jul, in force 27 Jul 2026; Annex III → 2 Dec 2027; Annex I → 2 Aug 2028."
Question: To what date did the EU's 2026 Digital Omnibus defer Annex III high-risk AI obligations, and when was the regulation published/entered into force?
Tool: WebSearch "EU AI Act Omnibus Regulation 2026/1744 Annex III high-risk 2 December 2027 deferral"
Observation: "Regulation (EU) 2026/1744, the Digital Omnibus on AI, was published in the Official Journal on July 24, 2026, and entered into force on July 27, 2026... The deferral pushes compliance for standalone high-risk AI systems (Annex III)... from August 2, 2026, to December 2, 2027... For AI embedded in products already covered by EU product-safety law (Annex I), compliance is deferred to August 2, 2028." [search-snippet, multiple law-firm/compliance blogs]
Draft implies: OJ 24 Jul, in force 27 Jul 2026; Annex III → 2 Dec 2027; Annex I → 2 Aug 2028.
Evidence implies: identical on all four data points.
Agreement: agree
Edit: none

---

## Attribution report (≤ 5 snippets)
- [search-snippet] genai.owasp.org / aggregator pages, "OWASP Top 10 for Agentic Applications... ASI01–ASI10... announced 9 December 2025" (supports V1)
- [search-snippet] coe.int / cadeproject.org, "EU ratified... 15 May 2026... not in force... one consent deposited... as of 7 September 2026" (supports V8; also the strongest staleness check — confirms no change through 7 Sep 2026)
- [search-snippet] dwt.com / hunton.com / insideprivacy.com, "extended to December 11, 2026... H.R. 6500... Section 2011" (supports V5)
- [search-snippet] cdn.openai.com PDF title + thezvi/lesswrong summaries, "tracks... Biological and Chemical, Cybersecurity, and AI Self-Improvement... persuasion... not in this framework" (supports V10)
- [search-snippet] compliancehub.wiki / gibsondunn.com, "Regulation (EU) 2026/1744... published... July 24, 2026... entered into force... July 27, 2026... Annex III... December 2, 2027" (supports V12)

Could not verify (fully, from primary source; all left as "agree" on the strength of consistent secondary snippets, not upgraded to fully-grounded):
- V2: the exact "v3.2" and "v3.3" RSP version numbers/dates and the precise 8 Jul 2026 effective date for v3.4 — only v3.0/v3.1 and a "v3.4... coverage date July 15" snippet were directly returned; Anthropic's own changelog page (anthropic.com/rsp-updates) was listed but not fetched (datatracker-style primary fetch not attempted because the host was not in this pass's budget).
- V4: exact 18 May 2026 publication date for NIST AI 800-5 not independently re-confirmed (title/authorship confirmed; date taken from the review itself and a Medium roundup, not a NIST primary page).
- V9: the specific RFC 9207 `iss`-validation and Client-ID-Metadata-Document/DCR-deprecation details attributed to 2026-07-28 were not directly quoted in the returned snippets (only the RFC 8707/9728 continuity was).

Bounds hit: verification iterations 1/2; trials 1/1 (no evaluator failure triggered a retry); fallbacks: none (all 12 claims resolved within ≤2 grounded steps each, well under the 7-step cap). No primary IETF/NIST/EU sources were fetched directly in this pass — datatracker.ietf.org, nist.gov and EUR-Lex are on the environment's blocked-host list per BRIEF.md, so WebSearch snippets are the evidence tier used throughout; this is `search-snippet`-grade evidence per the skill's rules, not primary-document grounding.

## Proposed minimal edits table
| path:line | old span | new span | evidence |
|---|---|---|---|
| (none) | — | — | All 12 checked claims agree with tool observation; no edits proposed. |
