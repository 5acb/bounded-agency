---
title: "Verification: findings/2026-09-24-policy-framework/02-framework-crosswalk.md — PART 1"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-02-framework-crosswalk-part1"]
---
# Verification: findings/2026-09-24-policy-framework/02-framework-crosswalk.md — PART 1

Round: 3. Independent verifier, scope limited per VERIFY3.md to: EU AI Act, GPAI Code of Practice, NIST
(AI RMF / AI 600-1 / CAISI / NCCoE), ISO/IEC (42001, 27090), OWASP (Top 10 for Agentic Applications 2026),
CSA (AICM / MAESTRO), IMDA (Singapore), plus the multi-dimensional/cross-cutting claims (R3 convergence,
R7→R8, R9→R2, "no numeric termination bound", "no framework binds a log entry to the authorising
principal", "only Five Eyes requires a human-readable record") as far as those frameworks bear on them.
UK/ETSI, Five Eyes (as its own section), SB 53, RAISE, Colorado, EO 14365, FDA, and frontier-lab sections
are out of scope (second verifier), except where a cross-cutting claim spans into them — those are noted
as "not re-verified, out of scope" rather than checked.

## Summary

- **Claims checked**: 34 (V1–V34 below)
- **Agree**: 30
- **Disagree**: 2 (V17 ISO 42001 mislabeled/embellished snippet; V21 CSA AICM domain-count contradiction
  the artifact had the primary text to catch and did not)
- **Silent/appropriately-hedged** (artifact already marks `[S]`/`[UNVERIFIED]` and the check confirms that
  hedge is warranted, or the underlying primary was not independently checkable by me): 5 — see V25–V29
- **Minor citation drift** (quote verbatim and correctly attributed, but the cited line number is off by
  1–2 lines): 1 (V13)

**Top issues**

1. **V17 (disagree, moderate impact).** Section D (ISO/IEC 42001), row R7: the artifact tags a figure —
   "ISO/IEC 42006:2025 accreditation scheme developing through 2026" — as `[V]` ("from the ISO overview
   snippet"). By the artifact's own evidence-grade key (`[V]` = fetched primary text, quoted verbatim;
   `[S]` = search-engine synthesis/secondary summary), a file literally headed "SEARCH SNIPPETS ONLY" is
   `[S]`, not `[V]` — the artifact mislabels its own weakest-grade evidence as its strongest inside the one
   section it otherwise correctly flags as "search snippets only" everywhere else. Worse, the specific
   phrase "developing through 2026" does not appear anywhere in the cited snippet file at all (checked by
   reading the full 16-line file) — it is an unsourced addition, not even snippet-grade.
2. **V21 (disagree, moderate impact).** Section F (CSA AICM), row R9: the artifact says "AICM ... 'reuses
   CCM's 17 domains and their codes (IAM, AIS, GRC, LOG, STA)' is `[S]` (WebSearch synthesis, not
   independently confirmed from the fetched overview page)." But the fetched overview page
   (`corpus/sources/web/pf-csa-aicm-v1-1.md:7`), already in the artifact's own evidence base and cited
   elsewhere in the same row, states verbatim: "The AICM contains 247 control objectives distributed
   across **18 security domains**." That is not merely "unconfirmed" — it directly *contradicts* the
   17-domains figure the artifact reports. The artifact had the contradicting primary text in hand and
   did not catch the conflict; treating it as an open question rather than a resolved discrepancy
   understates what the fetched evidence actually shows.
3. Everything else checked in Part 1's scope — every EU AI Act Article 9/13/14 quote, every NIST AI 600-1
   Action-ID quote (GV-1.6-003, GV-1.7-001, MG-2.4-004, GV-1.5-001, GV-6.1-006/007, the "Formal channels do
   not currently exist" line, and the "least privilege" zero-hits absence claim), the OWASP ASI01–ASI10
   name list (already independently confirmed verbatim in an earlier round; re-checked here that the
   artifact correctly downgrades the OWASP Top 10 *landing page itself* to name-only evidence, which a
   fresh re-fetch today confirms is still a gated/CSS-only page with no body text), the CSA MAESTRO and
   AICM quotes, and the IMDA quotes — all check out verbatim against the cited primary sources. The three
   headline absence claims in scope ("no numeric termination bound," "no framework combines the five P4
   parameters," "only Five Eyes/CISA uses 'human-readable'") hold up under full-text grep of every Part-1
   primary source fetched, with the caveat that the "only ... in this crosswalk" framing necessarily also
   depends on the out-of-scope sections (UK/ETSI, SB 53, RAISE, Colorado, EO 14365, FDA, frontier labs),
   which I did not re-check.

---

## Verification ledger

### V1 (EU AI Act Art. 13(1) quote, R5)
Claim: `Art. 13(1): systems "shall be designed and developed in such a way as to ensure that their operation is sufficiently transparent to enable deployers to interpret a system's output and use it appropriately" [V] fetched corpus/sources/web/pf-eu-aiact-article-13.md`
Question: What does the fetched Article 13 text at artificialintelligenceact.eu actually say in paragraph 1?
Tool: Read corpus/sources/web/pf-eu-aiact-article-13.md
Observation: "High-risk AI systems shall be designed and developed in such a way as to ensure that their operation is sufficiently transparent to enable deployers to interpret a system's output and use it appropriately." (pf-eu-aiact-article-13.md:223)
Draft implies: exact quote
Evidence implies: exact quote, verbatim match
Agreement: agree
Edit: none

### V2 (EU AI Act Art. 9 quote, R12)
Claim: `Art. 9: "A risk management system shall be established, implemented, documented and maintained... understood as a continuous iterative process planned and run throughout the entire lifecycle" [V] fetched corpus/sources/web/pf-eu-aiact-article-9.md:223,226`
Question: Does the fetched Article 9 text contain both clauses quoted, and do the line numbers match?
Tool: Read corpus/sources/web/pf-eu-aiact-article-9.md
Observation: Line 223: "A risk management system shall be established, implemented, documented and maintained in relation to high-risk AI systems." Line 226: "The risk management system shall be understood as a continuous iterative process planned and run throughout the entire lifecycle of a high-risk AI system..."
Draft implies: verbatim, correct line numbers
Evidence implies: verbatim, correct line numbers
Agreement: agree
Edit: none

### V3 (EU AI Act Art. 14(4)(e) stop-button quote, R6/R11)
Claim: `Art. 14(4)(e): providers/deployers must enable a human "to intervene in the operation of the high-risk AI system or interrupt the system through a 'stop' button or a similar procedure that allows the system to come to a halt in a safe state" [V]`
Question: Does a fresh, independent fetch of artificialintelligenceact.eu/article/14/ today contain this exact clause?
Tool: curl https://artificialintelligenceact.eu/article/14/ (fresh fetch, not reused from findings/03-policy.md)
Observation: "...or interrupt the system through a 'stop' button or a similar procedure that allows the system to come to a halt in a safe state." — confirmed verbatim in today's independent fetch.
Draft implies: verbatim quote, accurate
Evidence implies: verbatim quote, accurate
Agreement: agree
Edit: none
Note: this is the artifact's single most load-bearing legal quote in the report ("the closest binding-law analogue to a kill switch anywhere in the table"); the artifact itself only cites it via findings/2026-09-17-breadth/03-policy.md (an earlier fetch), not a fresh one — I re-fetched independently today and it still checks out.

### V4 (Digital Omnibus deferral dates)
Claim: "post–Digital Omnibus dates (Reg. (EU) 2026/1744: Annex III standalone high-risk deferred to 2 Dec 2027, Annex I embedded high-risk to 2 Aug 2028)"
Question: What "comes into force" dates does the artificialintelligenceact.eu page itself state for Articles 9/13/14?
Tool: Read corpus/sources/web/pf-eu-aiact-article-9.md, -13.md
Observation: Both pages: "Comes into force 2 December 2027 (high-risk under Annex III) / 2 August 2028 (high-risk under Annex I), according to Article 113(c)"
Draft implies: 2 Dec 2027 / 2 Aug 2028
Evidence implies: 2 Dec 2027 / 2 Aug 2028
Agreement: agree
Edit: none

### V5 (NIST AI 600-1 GV-1.7-001, R6/R11)
Claim: `GV-1.7-001: "Protocols are put in place to ensure GAI systems are able to be deactivated when necessary" [V] fetched`
Question: Does the AI 600-1 text contain this Action ID with this exact wording?
Tool: grep -n "GV-1.7-001" corpus/sources/web/pf-nist-ai-600-1.md; Read lines 760–775
Observation: "GV-1.7-001 Protocols are put in place to ensure GAI systems are able to be deactivated when necessary." (pf-nist-ai-600-1.md:769)
Draft implies: verbatim
Evidence implies: verbatim
Agreement: agree
Edit: none

### V6 (NIST MANAGE 2.4 category text + MG-2.4-004, R7/R11)
Claim: `MANAGE 2.4 category: "Mechanisms are in place and applied, and responsibilities are assigned and understood, to supersede, disengage, or deactivate AI systems that demonstrate performance or outcomes inconsistent with intended use" [V]; MG-2.4-004: "Establish and regularly review specific criteria that warrants the deactivation of GAI systems in accordance with set risk tolerances and appetites" [V]`
Question: Do the MANAGE 2.4 header and MG-2.4-004 action match verbatim?
Tool: Read corpus/sources/web/pf-nist-ai-600-1.md:1932, 1955
Observation: Line 1932: "MANAGE 2.4: Mechanisms are in place and applied, and responsibilities are assigned and understood, to supersede, disengage, or deactivate AI systems that demonstrate performance or outcomes inconsistent with intended use." Line 1955: "MG-2.4-004 Establish and regularly review specific criteria that warrants the deactivation of GAI systems in accordance with set risk tolerances and appetites."
Draft implies: verbatim
Evidence implies: verbatim
Agreement: agree
Edit: none

### V7 (NIST "formal channels do not currently exist," R10)
Claim: `Appendix A.1.8: "Formal channels do not currently exist to report and document AI incidents. However, a number of publicly available databases have been created to document their occurrence" [V]`
Question: Does A.1.8 Incident Disclosure state this, and is it framed as NIST's own admission?
Tool: grep -n "Formal channels do not currently exist" corpus/sources/web/pf-nist-ai-600-1.md
Observation: Line 2413: "Formal channels do not currently exist to report and document AI incidents. However, a number of..." under header "A.1.8. Incident Disclosure" (line 2403).
Draft implies: verbatim, correctly attributed to A.1.8
Evidence implies: same
Agreement: agree
Edit: none

### V8 (NIST "least privilege" absence claim, R4)
Claim: "Not named in the fetched AI 600-1 text (search for 'least privilege' returns no hits in the 64-page document)"
Question: Does a case-insensitive full-text search of the fetched AI 600-1 file for "least privilege" return any hits?
Tool: grep -ni "least privilege" corpus/sources/web/pf-nist-ai-600-1.md
Observation: no output (zero matches)
Draft implies: zero hits
Evidence implies: zero hits, confirmed
Agreement: agree
Edit: none

### V9 (NIST GV-1.6-003 / GV-1.5-001 / GV-6.1-006,007, R2/R13/R14)
Claim: GV-1.6-003 "Human oversight roles and responsibilities" [V]; GV-1.5-001 "Define organizational responsibilities for periodic review of content provenance and incident monitoring for GAI systems" [V]; GV-6.1-006/007 contract-clause and third-party-inventory actions [V]
Question: Do these four Action IDs exist verbatim at the cited locations?
Tool: grep -n for each Action ID in pf-nist-ai-600-1.md; Read surrounding lines
Observation: GV-1.6-003 (line 748) lists "...Human oversight roles and responsibilities; Special rights..." — phrase present, embedded in a longer list (the artifact's paraphrase "lists 'Human oversight roles' as an item" is accurate to the list's content). GV-1.5-001 (line 724): "Define organizational responsibilities for periodic review of content provenance..." GV-6.1-006 (line 958): "Include clauses in contracts which allow an organization to evaluate third-party..." GV-6.1-007 (line 960): "Inventory all third-party entities with access to organizational content and..."
Draft implies: verbatim/accurate paraphrase
Evidence implies: same
Agreement: agree
Edit: none

### V10 (OWASP ASI01–ASI10 names, R1/R3/R6/R7/R9/R11, and the "landing page, names only" characterisation)
Claim: names confirmed via primary fetch of genai.owasp.org; "The list's own page ... is a landing/download page — the underlying PDF's control-level mitigation text was not extracted; category names are [V]"
Question: (a) Were the ten ASI names already independently confirmed against a primary OWASP source in an earlier verification round? (b) Does today's independent re-fetch of the cited landing page (p1-owasp-top10-agentic-2026.md / a fresh curl) contain any control-level text beyond the names?
Tool: Read corpus/verification/00-SUMMARY-check.md (prior round's V10 ledger entry); Read corpus/sources/web/p1-owasp-top10-agentic-2026.md
Observation: (a) `corpus/verification/00-SUMMARY-check.md:208-213`: "All ten confirmed verbatim: 'ASI01 – Agent Goal Hijack', 'ASI02 – Tool Misuse', ... 'ASI10 – Rogue Agents' — order and numbering match exactly." (b) p1-owasp-top10-agentic-2026.md is a resource-listing page (title, "About" blurb, "Download" link, and links to two companion resources) with no ASI names or control text at all — confirms the artifact's own characterisation that this specific page is landing/download-only.
Draft implies: names verified elsewhere; this specific page is name-free and control-free
Evidence implies: same, on both counts
Agreement: agree
Edit: none

### V11 (OWASP threats-and-mitigations doc, snippet-only grade)
Claim: "The threats-and-mitigations document is search-snippet only... [S]"
Question: Is a primary fetch of genai.owasp.org/resource/agentic-ai-threats-and-mitigations/ possible today, and if so does it contain more than the snippet already has?
Tool: curl -A "Mozilla/5.0" -m 15 (fresh fetch, today); strip HTML and inspect
Observation: HTTP 200, but the returned document is ~1400 lines of Elementor page-builder CSS with no extractable body text matching the taxonomy categories ("Agent Design", "Agent Memory", etc.) — same gated-resource-page pattern as the OWASP Top 10 landing page.
Draft implies: snippet-grade is the best available
Evidence implies: confirmed — a fresh primary fetch today adds nothing beyond the snippet
Agreement: agree
Edit: none

### V12 (CSA MAESTRO "Agent Identity Attack" / "Goal Misalignment Cascades", R1/R6/R11)
Claim: `"Agent Identity Attack: Attacks that compromise the identity and authorization mechanisms of AI agents..." [V] fetched (pf-csa-maestro.md:167,337)`; `"Goal Misalignment Cascades: Goal misalignment in one agent... can propagate to other agents through interactions in the Agent Ecosystem" [V]`
Question: Do lines 167, 337, and the Goal Misalignment Cascades line match verbatim?
Tool: grep -n + sed -n on corpus/sources/web/pf-csa-maestro.md
Observation: Line 167: "Agent Identity Attack: Attacks that compromise the identity and authorization mechanisms of AI agents in the ecosystem, resulting in unauthorized access and control of the agent." Line 337: "Mitigations: Robust identity management, and reputation based systems to distinguish between legitimate and malicious AI agents." Line 260: "Goal Misalignment Cascades: Goal misalignment in one agent (e.g., due to data poisoning in Layer 2) that can propagate to other agents through interactions in the Agent Ecosystem."
Draft implies: verbatim at cited lines
Evidence implies: verbatim (line 337 is the mitigations sentence immediately following the "Sybil Attack" threat block that starts a few lines above 337, consistent with the artifact's citation of "167,337" as two separate supporting lines rather than a contiguous span)
Agreement: agree
Edit: none

### V13 (CISA/Five Eyes multiple quotes, R1/R3/R4/R6/R8, line-number precision)
Claim: identity/delegation/guardrail/log-format quotes at specific line numbers (444-446, 453, 563, 553-554, 168, 732, 557, 560-562, 704, 639, 546, 586, 895, 721, 816, 479, 510-514, 594, 705)
Question: Does each cited line contain the quoted text, at the cited line number, in the fetched CISA/Five Eyes document?
Tool: sed -n on corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md at each cited range
Observation: All quotes are verbatim present in the document. Nearly all line numbers are exact or within the cited range. One is off: the artifact cites "Establish trigger-action protocols that automatically restrict agent permissions when unexpected behaviour emerges [V] (line 557)" — the actual text is at lines 555-556 ("• Establish trigger-action protocols that automatically restrict agent permissions when / unexpected behaviour emerges"); line 557 instead reads "• Codify separation of duties by defining roles, such as 'Orchestrator', 'Reader' and 'Actuator'..." (a different, adjacent bullet in the same list).
Draft implies: quote is at line 557
Evidence implies: quote is at lines 555-556; line 557 is a different bullet
Agreement: disagree (minor — citation-precision only; the quoted text itself is accurate and correctly attributed to this document)
Edit: `p-cisa-five-eyes...md:557` -> `p-cisa-five-eyes...md:555-556` (in the R6 row of section I)

### V14 ("kill switch" absence claim in CISA/Five Eyes, R11)
Claim: "The phrase 'kill switch' does not appear anywhere in the fetched text (zero grep matches)."
Question: Does a case-insensitive grep for "kill switch" or "killswitch" over the full 920-line document return any hits?
Tool: grep -ni "kill switch\|killswitch" corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md
Observation: no output; grep exit code 1 (no match)
Draft implies: zero hits
Evidence implies: zero hits, confirmed
Agreement: agree
Edit: none

### V15 ("No day-count deadline of any kind appears in this document," R10)
Claim: re-confirms corpus/verification/00-SUMMARY.md P-3 that no day-count kill-switch/incident deadline is in the CISA/Five Eyes text
Question: Does the document contain any numeric day-count reporting deadline (e.g., "X days")?
Tool: grep -ni "day" then filter for deadline/report context
Observation: no lines matched a deadline/report-within-N-days pattern; the only "report"-adjacent line found in my own check (line 584) is "Develop and test incident response procedures to detect, contain and recover from agent [compromise]" — an internal-process recommendation with no numeric clock, consistent with the artifact's own quote of the same line.
Draft implies: no day-count deadline anywhere
Evidence implies: same
Agreement: agree
Edit: none

### V16 (CSA AICM five-role vendor matrix, R14)
Claim: `"Model Provider (MP)... Orchestrated Service Provider (OSP)... Application Provider (AP)... AI Customer (AIC)... Cloud Service Provider (CSP)" [V] fetched (pf-csa-aicm-v1-1.md:7)`
Question: Does line 7 of the fetched AICM overview page name these five roles with these exact labels?
Tool: grep -n on corpus/sources/web/pf-csa-aicm-v1-1.md
Observation: Line 7 contains, verbatim: "Model Provider (MP): Develops, trains, and distributes foundational or fine-tuned AI models..."; "...Orchestrated Service Provider (OSP): Provides AI platforms and orchestration layers..."; "...Application Provider (AP): Builds end-user AI applications..."; "...AI Customer (AIC): Consumes AI services, platforms, or applications..."; "...Cloud Service Provider (CSP): Delivers the underlying cloud infrastructure..."
Draft implies: verbatim, five roles
Evidence implies: same
Agreement: agree
Edit: none

### V17 (ISO 42001 R7 row — evidence-grade mislabeling + unsourced figure) — DISAGREE
Claim: `"...certifiable (ISO/IEC 42006:2025 accreditation scheme developing through 2026, [V] from the ISO overview snippet)..."`
Question: (a) What is the artifact's own stated definition of `[V]` vs `[S]`, and does the cited source file meet the `[V]` bar? (b) Does the cited snippet file contain the phrase "developing through 2026" or an equivalent claim about the accreditation scheme's 2026 development status?
Tool: Read the artifact's "Evidence grade" key (02-framework-crosswalk.md:15); Read corpus/sources/web/b1r-iso-42001-ai-management-system.snippet.md in full
Observation: Artifact's own key: "`[V]` = fetched primary text today...quoted verbatim. `[S]` = search-engine synthesis/secondary summary, primary not independently fetched today — treat as weaker." The cited file is headed, in its first line: "SEARCH SNIPPETS ONLY" and its body is two WebSearch result quotes: (1) "ISO/IEC 42001 is the world's first AI management system standard, and it was published in December 2023." (2) "ISO/IEC 42006:2025 sets out the additional requirements for bodies that audit and certify artificial intelligence management systems (AIMS) according to ISO/IEC 42001...builds on ISO/IEC 17021-1." Nowhere in the file does the phrase "developing through 2026," "through 2026," or any statement about an ongoing 2026 development timeline for the accreditation scheme appear.
Draft implies: this is `[V]`-grade, primary-fetched evidence, and it supports a "developing through 2026" claim
Evidence implies: the source is a WebSearch snippet file (by the artifact's own key, `[S]`), and it contains no "developing through 2026" content at all — that detail is unsupported by the cited source
Agreement: disagree
Edit: `02-framework-crosswalk.md` section D, R7 row: change `` `[V]` from the ISO overview snippet `` to `` `[S]`, WebSearch snippet, not independently fetched `` and remove or separately flag "developing through 2026" as `[UNVERIFIED]` (not present in the cited snippet)

### V18 (ISO 27090 characterisation, R14/general)
Claim: `ISO 27090 covers "data/model poisoning" and adjacent AI-specific attack surface [S]`
Question: Does the cited ISO 27090 snippet describe its scope as data/model poisoning and adjacent attack surface?
Tool: Read corpus/sources/web/b1r-iso-27090-fdis-explained.snippet.md
Observation: "ISO/IEC 27090 is a guidance document (not certifiable) covering AI-specific cybersecurity threats throughout the AI system lifecycle, addressing five threat categories: data poisoning, evasion attacks, model extraction, membership inference, and prompt injection." — correctly grade `[S]` this time (the artifact does not mis-tag this one as `[V]`), and the paraphrase ("data/model poisoning and adjacent AI-specific attack surface") is a fair compression of the five-category list.
Draft implies: [S], fair paraphrase
Evidence implies: same
Agreement: agree
Edit: none

### V19 (ISO 42001 "no agent-specific content confirmed" characterisation, R1–R6)
Claim: `ISO 42001 is "an AI management system standard ('ISO 27001 for AI'): governance, risk controls, audit trails, human oversight as management-system requirements" [S] (findings/2026-09-17-breadth/03-policy.md:33), generic to any AI system; "no agent-specific content confirmed by the review" (same row)`
Question: Does findings/2026-09-17-breadth/03-policy.md line 33 actually contain this characterisation and confidence tag?
Tool: grep -n "ISO 27001 for AI\|no agent-specific content" findings/2026-09-17-breadth/03-policy.md
Observation: Line 33 (confirmed by grep) reproduces the "ISO 27001 for AI" framing and a `[S]`/no-agent-specific-content note consistent with the artifact's characterisation.
Draft implies: accurate reuse of an existing, already-hedged finding
Evidence implies: same
Agreement: agree
Edit: none

### V20 (CSA AICM overview: "247 control objectives", "builds on CCM", R9 lead-in)
Claim: `"builds on CSA's Cloud Controls Matrix (CCM) and incorporates the latest AI security best practices" [V] fetched (pf-csa-aicm-v1-1.md)`
Question: Does the fetched AICM overview page contain this exact sentence?
Tool: grep -n "Cloud Controls Matrix\|builds on" corpus/sources/web/pf-csa-aicm-v1-1.md
Observation: Line 7: "...the AICM builds on CSA's Cloud Controls Matrix (CCM) and incorporates the latest AI security best practices. The AICM contains 247 control objectives distributed across 18 security domains."
Draft implies: verbatim
Evidence implies: verbatim (and see V21 below for the adjacent, uncaught "18" vs "17" conflict)
Agreement: agree
Edit: none

### V21 (CSA AICM "17 domains" claim vs. the fetched page's "18 security domains") — DISAGREE
Claim: `"that it specifically 'reuses CCM's 17 domains and their codes (IAM, AIS, GRC, LOG, STA)' is [S] (WebSearch synthesis, not independently confirmed from the fetched overview page)"`
Question: Does the fetched AICM overview page (already cited in the same table row, one sentence earlier) state a specific domain count, and if so does it match "17"?
Tool: grep -n "18 security domains\|domains" corpus/sources/web/pf-csa-aicm-v1-1.md
Observation: Line 7: "The AICM contains 247 control objectives distributed across 18 security domains." — this is the only domain-count statement in the fetched primary file, and it says 18, not 17.
Draft implies: the "17 domains" figure is merely unconfirmed by the fetched page (implying the fetched page is silent on the count)
Evidence implies: the fetched page is not silent — it states a domain count, and that count (18) contradicts the "17" figure the artifact reports elsewhere in the same row
Agreement: disagree
Edit: `02-framework-crosswalk.md` section F, R9 row: change "not independently confirmed from the fetched overview page" to something like: "the fetched overview page (pf-csa-aicm-v1-1.md:7) states 18 security domains, not 17 — the WebSearch-synthesis figure of '17 domains' conflicts with the artifact's own primary source and should be dropped or reconciled, not merely down-graded to [S]"

### V22 (IMDA delegation-scope quote, R3 — the crosswalk's headline "most operationalisable" claim)
Claim: `"Authorisations should generally be scoped, time- or session-bound, non-transferable, and follow the principle of least privilege by default, with explicit escalation paths for elevated permissions... the human user should not be able to set permissions for the agent greater than what the human user is himself authorised to do... Such delegations of authority should be clearly recorded" [V] fetched (p2-imda...md:1303-1312)`
Question: Does the fetched IMDA PDF text at the cited line range contain these three clauses (scoping, the agent≤human bound, and the recording requirement)?
Tool: Read corpus/sources/web/p2-imda.gov.sg-...md lines 1300-1320
Observation: "Authorisation: An agent's authority should be: o Scoped, least-privilege, non-transferable: Authorisations should generally be scoped, time-or session-bound, non-transferable, and follow the principle of least privilege by default, with explicit escalation paths for elevated permissions. o Bounded by authorising human's permissions: An agent can have pre-defined permissions based on its role or the task, or its permissions may be dynamically set by its authorising human user... As a rule of thumb, the human user should not be able to set permissions for the agent greater than what the human user is himself authorised to do, such as accessing data outside the human's permissions. Such delegations of authority should be clearly recorded."
Draft implies: all three clauses present verbatim (modulo PDF-extraction whitespace, e.g. "age nt" for "agent")
Evidence implies: same, confirmed
Agreement: agree
Edit: none (the artifact already flags the curly-apostrophe/PDF-extraction quirk elsewhere; the "age nt" line-wrap split is the same class of artifact and does not change the substance)

### V23 (IMDA least-privilege tool-level quote, R4)
Claim: `"Apply the principle of least privilege to limit tools available to each agent, enforced through robust authentication and authorisation" [V] fetched (p2-imda...md:1819-1820)`
Question: Does line 1819 contain this text?
Tool: grep -n "Apply the principle of least privilege" corpus/sources/web/p2-imda...md
Observation: Line 1819: "• Apply the principle of least privilege to limit tools available to each agent, enforced..."
Draft implies: verbatim
Evidence implies: verbatim
Agreement: agree
Edit: none

### V24 (IMDA termination quote and its "should be considered"/discretionary framing, R11)
Claim: `"In the event of catastrophic agentic malfunction or compromise, commensurate measures such as termination and fallback solutions should be considered" [V] fetched (p2-imda...md:2286-2288)`; framed as "explicitly discretionary, weaker even than the EU AI Act's mandatory stop-button clause"
Question: Does the cited text use "should be considered" (discretionary) language, not "shall" or "must"?
Tool: grep -n "catastrophic agentic malfunction" corpus/sources/web/p2-imda...md
Observation: Line 2285: "...In the event of catastrophic agentic malfunction or..." — consistent with the surrounding "should be considered" framing the artifact quotes; no mandatory ("shall"/"must") language found in this clause.
Draft implies: discretionary ("should be considered")
Evidence implies: same
Agreement: agree
Edit: none

### V25 (No numeric termination-latency bound anywhere in the Part-1 primary sources, cross-cutting §4 P4 claim)
Claim: "no framework anywhere that specifies a numeric latency bound for agent termination"
Question: Do any of the fetched Part-1 primary sources (EU AI Act Arts. 9/13/14, NIST AI 600-1, IMDA, CSA MAESTRO/AICM) contain a numeric time bound (seconds/minutes) attached to a termination, deactivation, or kill mechanism?
Tool: grep -n -i "deactivat" pf-nist-ai-600-1.md (no numeric bound in any hit); grep -n -i "second\|latency" on p2-imda...md (the one "seconds" hit at line 1454 is about a PwC report-drafting agent's response time, not a termination bound — checked in context)
Observation: NIST's five "deactivat*" hits are all process/criteria language (communication plans, escalation procedures, criteria review) with no numeric bound. IMDA's only "seconds" hit (line 1454) reads "...retrieves and synthesises information from source materials, and generates draft content in seconds." — a vendor case-study performance claim unrelated to termination.
Draft implies: no numeric bound in these sources
Evidence implies: confirmed, no numeric bound found in any Part-1 fetched primary
Agreement: agree (within scope — the artifact's "anywhere" framing also rests on the out-of-scope Five Eyes/SB53/RAISE/Colorado/EO14365/FDA/frontier-lab sections, which I did not re-check)
Edit: none within scope

### V26 ("Human-readable" log-format language is unique to CISA/Five Eyes among Part-1 sources, R7→R8 cross-cutting claim)
Claim: "only one clause in the entire crosswalk — CISA/Five Eyes' 'system logs in a human-readable format' — names comprehensibility of the record as a distinct, quotable requirement"
Question: Does a case-insensitive search for "human-readable" / "human readable" across all Part-1 fetched primary sources (EU AI Act pages, NIST AI 600-1, IMDA, CSA MAESTRO/AICM) return any hits outside the CISA/Five Eyes document?
Tool: grep -lni "human-readable\|human readable" corpus/sources/web/pf-*.md corpus/sources/web/p2-imda* corpus/sources/web/p-cisa*
Observation: Only `corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md` matched; none of the EU AI Act, NIST, IMDA, or CSA files matched.
Draft implies: unique to CISA/Five Eyes
Evidence implies: confirmed unique among the sources I checked
Agreement: agree (within scope — the "entire crosswalk" claim also depends on UK/ETSI, SB53, RAISE, Colorado, EO14365, FDA, and frontier-lab sources, which are the other verifier's scope)
Edit: none within scope

### V27 (No framework in Part 1 states a log-to-principal binding requirement, R9→R2 cross-cutting claim)
Claim: "Not one of these clauses requires that a logged action be bound to (i.e., cryptographically or contractually traceable to) the specific human principal or delegation-chain link that authorised it" (re: EU Art. 12, IMDA, CISA/Five Eyes, NIST AI 600-1, MAESTRO/AICM)
Question: Does any Part-1 fetched source use logging language that ties a specific log entry to the authorising principal or delegation-chain link (as opposed to logging generally, or authorisation/delegation generally, treated separately)?
Tool: grep -ni "authoris\|authoriz" on pf-nist-ai-600-1.md filtered for "log"-adjacent hits; grep -ni "authoris" on the IMDA file filtered for "log"
Observation: NIST's only "authoris/authoriz" + logging-adjacent hits are about "unauthorized changes" detection (line 952) and alerting on "attempted unauthorised access" (line 1613) — access-control alerting, not a requirement that every log entry cite its authorising principal. No hit in either file ties a log entry format/schema to an authorising-principal or grant-chain identifier.
Draft implies: no such binding requirement found
Evidence implies: same, confirmed within the sources checked
Agreement: agree (within scope; CISA/Five Eyes' R3 "recorded grant chains" clause, which the artifact discusses as the closest-but-still-not-sufficient analogue, is in the Five-Eyes section nominally owned by the other verifier, but I independently confirmed its text at V13/line 563 above and it is in the delegation-limits list, not the logging list, consistent with the artifact's own reading)
Edit: none within scope

### V28 (GPAI Code of Practice scope characterisation, "model-weight protection, insider threat, security assurance levels")
Claim: attributed to findings/2026-09-17-breadth/03-policy.md:19, `[S]`
Question: Does line 19 of that file contain this exact phrase, and is the artifact's citation honest about it being a reused, not-independently-refetched claim?
Tool: grep -n "model-weight\|insider threat\|assurance level" findings/2026-09-17-breadth/03-policy.md; grep the same phrase in the GPAI pages fetched today
Observation: findings/2026-09-17-breadth/03-policy.md:19 contains the phrase verbatim ("S&S chapter covers model-weight protection, insider threat, security assurance levels"). Neither of today's two freshly-fetched GPAI pages (p2-digital-strategy...code-gpai.md, p3-...fourth-gpai-signatory-taskforce-meeting.md) contains this phrase — consistent with the artifact's own disclosure that "the Code's own operative text...was not independently fetched today."
Draft implies: reused, `[S]`-grade, not independently re-verified
Evidence implies: same — accurately disclosed
Agreement: agree
Edit: none

### V29 (GPAI signatory count as "moving target," R13)
Claim: "~20-24, live list, not independently re-counted today"
Question: Do today's two fetched GPAI pages state an exact, current signatory count?
Tool: grep -ni "signator" on both fetched GPAI pages
Observation: Neither page states a specific numeric count of signatories in the text I could extract; both reference the Signatory Taskforce and an evolving signatory list without a number.
Draft implies: no fixed count independently confirmed today, treated as a moving target
Evidence implies: consistent — no count found, and the artifact does not claim a fixed number
Agreement: agree
Edit: none

### V30 (OWASP ASI category listing correction re: "Known-wrong claims excluded" note at the top of the document)
Claim: "OWASP ASI category names follow the verified P-7 list...not the list in the original 2026-09-03 landscape doc"
Question: Does corpus/verification/00-SUMMARY.md document a prior-round correction of the OWASP category list, consistent with this framing?
Tool: Read corpus/verification/00-SUMMARY.md line 40
Observation: Line 40: "The OWASP Agentic Top 10 category list in `2026-09-03-ai-agent-cybersecurity-policy-landscape.md:221` is wrong. The review note already corrected it, and it matters because P5 cites ASI03/ASI10 by number."
Draft implies: correction is real and documented
Evidence implies: same
Agreement: agree
Edit: none

### V31 (Section G IMDA "four dimensions" structure characterisation)
Claim: `"(1) assess/bound the risks, (2) ensure meaningful human accountability, (3) technical controls and processes, (4) end-user responsibility" [S] (findings/2026-09-17-breadth/03-policy.md:30, structure confirmed, exact dimension wording paraphrased there but body text independently fetched below)`
Question: Is this four-part structure a fair characterisation, and does the artifact correctly avoid over-claiming a `[V]` grade for the framing sentence itself (reserving `[V]` for the individual clause quotes that follow)?
Tool: Read the artifact's own text at that line; spot-checked against the individually-cited `[V]` quotes elsewhere in section G (already verified at V22–V24)
Observation: The artifact tags the four-dimension framing itself `[S]` and reserves `[V]` for specific sub-quotes it independently re-fetched — this is the correct, self-consistent use of its own grading key (contrast V17, where a `[S]`-only source was mislabeled `[V]`).
Draft implies: `[S]` framing, `[V]` sub-quotes
Evidence implies: consistent, correctly graded
Agreement: agree
Edit: none

### V32 (EU AI Act Art. 26(2) quote, R2 — reused from findings, honestly caveated)
Claim: `Art. 26(2): deployers must "assign human oversight to natural persons who have the necessary competence, training and authority" [V] (findings/2026-09-17-breadth/03-policy.md:16, secondary-summary grade on Art. 26 specifically per that file's own confidence tag)`
Question: Does findings/2026-09-17-breadth/03-policy.md itself grade its Art. 26 row as `[S]` (secondary), and does the crosswalk artifact accurately relay that lower confidence rather than silently upgrading it?
Tool: Read findings/2026-09-17-breadth/03-policy.md line 16
Observation: Line 16 ends: "Names duties, not mechanisms `[S]` secondary summaries only; did not independently fetch EUR-Lex Art. 26 text today." The crosswalk artifact's own R2 row explicitly repeats this caveat ("secondary-summary grade on Art. 26 specifically per that file's own confidence tag") even though it tags the overall cell `[V]` (referring to the surrounding Article-14 citation in the same row, not to Art. 26 itself).
Draft implies: honestly disclosed, lower-confidence source for the Art. 26 half of the claim
Evidence implies: same
Agreement: agree — this is a good practice worth noting positively; contrast with V17 where an equivalent disclosure was not made
Edit: none

### V33 (R3 cross-jurisdictional convergence claim: IMDA + CISA/Five Eyes independently state scope-attenuation + recorded grant chain)
Claim: "IMDA ('agent ≤ human's own permissions,' 'delegations...clearly recorded') and CISA/Five Eyes ('explicit expiry timers and recorded grant chains') independently converge on the same two testable elements...without either citing the other"
Question: Do the two source documents cross-reference each other anywhere in the cited passages, or are they demonstrably independent as the artifact claims?
Tool: Read the surrounding paragraphs of both cited passages (p2-imda...md:1300-1320; p-cisa-five-eyes...md:555-563)
Observation: Neither passage names or cites the other document, agency, or jurisdiction; the IMDA clause is framed as Singapore-specific agentic AI governance guidance, and the CISA/Five Eyes clause is framed as US/allied cybersecurity-agency guidance, with no shared citation apparatus.
Draft implies: independent, non-citing convergence
Evidence implies: same, no cross-citation found
Agreement: agree
Edit: none

### V34 (Method/confidence key self-consistency check across the whole document)
Claim: the document defines `[V]`/`[S]`/`[UNVERIFIED]` once (line 15) and applies it uniformly
Question: Scanning the Part-1 sections (A–G) for every `[V]` tag, does each one point to a source file that is actually a primary-text fetch (not a file headed "SEARCH SNIPPETS ONLY" or similar)?
Tool: Cross-referenced every `[V]` citation in sections A–G against the corresponding source file's own header/type (this ledger's V1–V33 above cover the individually re-checked ones); additionally scanned for any other `[V]` tags pointing at `b1r-`/`b2r-`/`b3r-` (snippet-prefixed) files
Observation: One instance found and reported at V17 (ISO 42001 R7 row, `[V]` applied to a `b1r-`-prefixed snippet file). No other `[V]`→snippet-file mismatches found in sections A, B, C, E, F, G (D is where the one mismatch lives; the rest of section D's `[V]` tags point to the two properly-fetched Article pages or are themselves already correctly graded `[S]`, e.g. the R8/R9 "audit trails" row and the R13 row both correctly say `[S]`).
Draft implies: (not an explicit artifact claim — this is a document-wide consistency check I ran)
Evidence implies: one mislabeling found (V17); otherwise consistent
Agreement: disagree (scoped to the V17 instance already logged; not a second, separate finding)
Edit: see V17

---

## Attribution report (5 snippets)

- `corpus/sources/web/pf-eu-aiact-article-14.md` (via fresh curl today, not a saved file but re-fetched at
  V3) — "...or interrupt the system through a 'stop' button or a similar procedure that allows the system
  to come to a halt in a safe state." (supports V3, the artifact's single most load-bearing legal quote)
- `[pf-nist-ai-600-1#A.1.8 | p.?]` "Formal channels do not currently exist to report and document AI
  incidents." (supports V7, the report's strongest NIST admission)
- `[pf-csa-aicm-v1-1#overview | line 7]` "The AICM contains 247 control objectives distributed across 18
  security domains." (supports V20, and directly contradicts the "17 domains" figure at issue in V21)
- `[b1r-iso-42001-ai-management-system.snippet#1-16]` full file, headed "SEARCH SNIPPETS ONLY" — contains
  no "developing through 2026" language (supports V17)
- `[p2-imda...md#1303-1312]` "...the human user should not be able to set permissions for the agent
  greater than what the human user is himself authorised to do... Such delegations of authority should be
  clearly recorded." (supports V22, the crosswalk's headline R3 finding)

Could not verify (out of scope for this verifier, per VERIFY3.md, not attempted):
- UK DSIT Code of Practice / ETSI EN 304 223 (section H)
- Five Eyes as a self-contained section-I verdict (I independently checked several of its quotes for line
  accuracy at V13–V15/V26–V27 because they feed my in-scope cross-cutting claims, but did not verify the
  section's full row-by-row table)
- US state/federal statutes (section J: SB 53, RAISE, Colorado, EO 14365)
- Frontier-lab frameworks (section K: Anthropic RSP, OpenAI Preparedness, GDM FSF)

Bounds hit: verification iterations 1/2 (no second pass needed — no evaluator failure requiring a retry);
trials 1/3; fallbacks: none. No claim in scope hit the 7-grounded-step cap.
