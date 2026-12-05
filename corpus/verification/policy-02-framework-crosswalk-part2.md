---
title: "Verification: findings/2026-09-24-policy-framework/02-framework-crosswalk.md — PART 2 (round 3, independent)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-02-framework-crosswalk-part2"]
---
# Verification: findings/2026-09-24-policy-framework/02-framework-crosswalk.md — PART 2 (round 3, independent)

**Scope:** sections H (UK DSIT/AISI + ETSI), I (Five Eyes/CISA-NSA), J (CA SB 53, NY RAISE, Colorado SB 26-189, EO 14365), K (Anthropic RSP v3.1, OpenAI Preparedness v2, GDM FSF v3.1), and the multi-dimensional-analysis claims (§1-4) insofar as they depend on those frameworks. EU AI Act, GPAI CoP, NIST, ISO, OWASP, CSA, IMDA are out of scope (covered by a separate verifier).

**Method:** independent re-derivation. For every `[V]`-tagged quote in scope, grepped the exact cited local corpus file at/near the cited line. For every `[S]`/`[UNVERIFIED]` claim where a primary source was reachable and not yet fetched, fetched it fresh today (FDA discussion-paper PDF via `pypdf` text extraction, ETSI EN 304 223 PDF via `pypdf`, UK gov.uk Code of Practice page, EO 14365 / Colorado SB 26-189 via WebSearch against multiple concurring secondary sources since primary full bill/order text was not fetched in this pass). Checked ERRATA.md first — no existing entry covers `02-framework-crosswalk.md`; this is the first verification pass on this artifact.

**Claims checked:** 29. **Agree: 23. Disagree: 2 (both load-bearing). Silent/upgraded (was [S]/[UNVERIFIED], now primary-confirmed): 4.**

## Top issues

1. **[DISAGREE, load-bearing] The FDA "kill-switches…might not be effective" claim is not in the primary source.** Section I/§2 of the crosswalk states the FDA's discussion paper "explicitly raises that 'kill-switches...might not be effective' for agents operating in novel scenarios because triggering events can't all be anticipated in advance," cites it to `findings/2026-09-17-breadth/03-policy.md:26` as independently `[V]` fetched, and then builds a load-bearing argument on it in the multi-dimensional §2 ("FDA's explicit skepticism…directly contradicts the framing implicit in CISA/Five Eyes, IMDA, EU Art. 14…it stands as an unrebutted counter-claim from a government regulator") and again in §4's P4 net assessment. I fetched the actual FDA discussion paper PDF today (`https://www.fda.gov/media/194242/download`, docket FDA-2026-N-7874, "Considerations for the Regulation of Generative AI-Enabled Medical Devices," 85,017 characters of extracted text) and full-text-searched it for `kill`, `switch`, `shut down`, `deactivat`, `stop`, `override`, `halt` — **zero matches for any of them, anywhere in the document.** The paper's actual agentic-AI-relevant text (question 26) reads: "How should the elevated risk associated with **autonomous multi-step action, tool use, and reduced opportunity for human review** be reflected in acceptance criteria and oversight?" — close to but not identical to the crosswalk's paraphrase ("autonomous multi-step action, external tool use, and reduced opportunities for human review": "tool use"→"external tool use", "opportunity"→"opportunities" are both unsupported insertions), and it contains no skepticism about kill-switches at all, effective or otherwise. This is the same failure pattern ERRATA.md already documents for the CISA/Five Eyes "30-60 day kill-switch deadline" claim (`ERRATA.md` item, corrected in `primary-recheck-policy.jsonl:001`) — a specific, confident quote that does not exist in the cited primary text. **Recommend: delete the FDA kill-switch-skepticism claim from section I/§2's second bullet and from §4's P4 assessment (the "actively contested by the FDA's published skepticism" clause), or mark it `[UNVERIFIED — not found in the fetched primary discussion paper PDF this pass]` and remove it from load-bearing argument until a source is located.**
2. **[DISAGREE, load-bearing] Section I's R1-identity quote is a fabricated merge of two separate, non-adjacent sentences from the Five Eyes text.** The crosswalk quotes: *"Embed strong identity management mechanisms into agents using manage identity services, cryptographically anchored identity with its own unique keys or certificates"* `[V]` at `p-cisa-five-eyes...md:444-446`. The actual text at those lines is two different things: a sentence ending at line 444, *"...developers should construct each agent as a distinct principal, a cryptographically anchored identity with its own unique keys or certificates,"* and a **separate bullet** starting at line 446, *"Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure."* The crosswalk's quote takes the bullet's opening clause and splices on the other sentence's ending, producing a sentence that appears nowhere in the source (the real bullet ends "...decentralised identifiers or public key infrastructure," not "...cryptographically anchored identity with its own unique keys or certificates"). Both source fragments are individually real and support the row's R1/RECOMMEND/P grading, but presenting the spliced sentence inside quotation marks as a verbatim `[V]` quote is a citation error the grounded-verify rules (G1, "never invent a quote") flag directly. **Recommend: split into two separate quoted fragments** — `"developers should construct each agent as a distinct principal, a cryptographically anchored identity with its own unique keys or certificates"` (line 443-444) and `"Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure"` (line 446) — rather than one merged quotation.

## Confirmations (upgrades from [S]/[UNVERIFIED] to primary-confirmed)

3. **ETSI EN 304 223 is confirmed general-purpose, not agent-specific**, strengthening (not weakening) section H's own hedge. Fetched the PDF (`etsi.org/deliver/.../en_304223v020101p.pdf`, 16 pages, extracted 44,514 chars) directly: title is verbatim "ETSI EN 304 223 V2.1.1 (2025-12) — Securing Artificial Intelligence (SAI); Baseline Cyber Security Requirements for AI Models and Systems," confirming both the version and the Dec 2025 date the crosswalk states `[S]`. Full-text grep for "agent" returns **zero matches** — independently confirms the crosswalk's claim that "no agent-specific clause found" for this standard, now at `[V]` grade instead of `[S]`. The document does contain real, quotable audit-trail/logging provisions (5.1.2-3 "Developers shall document and create an audit trail," 5.2.4-1, 5.2.4-3) that section H's R7/R9 row marks `[UNVERIFIED]` — recommend upgrading that cell from `[UNVERIFIED]` to `[V]` MENTION/P citing these provisions, since they exist but (per a skim) do not require human-comprehensibility or tamper-evidence either.
4. **UK Code of Practice publication date (31 Jan 2025) confirmed** via fresh fetch of `gov.uk/government/publications/ai-cyber-security-code-of-practice` — matches the crosswalk's stated date exactly.
5. **EO 14365's preemption mechanism and signing date confirmed** via WebSearch cross-check of multiple concurring secondary sources (Wikipedia, White & Case, WilmerHale, govinfo.gov Federal Register entry): signed 11 Dec 2025 (matches crosswalk); "directs preparation of a legislative recommendation establishing a uniform Federal policy framework for AI that preempts State AI laws that conflict with" the order's policy — near-verbatim match to the crosswalk's quoted text. Remains `[S]`-grade (no single primary full-text fetch performed in either pass) but is now corroborated by more independent secondary sources than before.
6. **Colorado SB 26-189's silence on kill-switch content confirmed** via WebSearch: multiple concurring secondary sources (Crowell & Moring, Buchalter, Norton Rose Fulbright) describe SB 26-189 purely in ADMT-transparency/human-review/30-day-adverse-outcome-disclosure terms with no mention of any termination or kill-switch provision, consistent with the crosswalk's own WebSearch-sourced negative finding.

## Verification ledger

### V1 (Five Eyes R1 identity quote)
Claim: `"Embed strong identity management mechanisms into agents using manage identity services, cryptographically anchored identity with its own unique keys or certificates"` cited `[V]` at p-cisa-five-eyes...md:444-446
Question: Does this exact sentence appear verbatim at or near lines 444-446 of the source?
Tool: Read corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md:440-456
Observation: "...developers should construct each agent as a distinct principal, a cryptographically anchored identity with its own unique keys or certificates." (line ~443-444, end of a sentence) followed by a new paragraph "Recommended best practices" then "• Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure" (line 446, a bullet)
Draft implies: this exact 27-word sentence is a verbatim quote from the source.
Evidence implies: the source contains two separate fragments; splicing them produces a sentence not present verbatim anywhere.
Agreement: disagree
Edit: split into two separately-quoted fragments per each source line, as detailed in Top Issue 2.

### V2 (FDA kill-switch skepticism claim)
Claim: FDA discussion paper "explicitly raises that 'kill-switches...might not be effective' for agents operating in novel scenarios because triggering events can't all be anticipated in advance"
Question: What does the FDA's discussion paper (docket FDA-2026-N-7874, PDF at fda.gov/media/194242/download) say, if anything, about kill switches or their effectiveness?
Tool: curl -L -A "Mozilla/5.0" https://www.fda.gov/media/194242/download -o fda_genai.pdf; pypdf text extraction; grep -in "kill|switch|shut down|deactivat|stop|override|halt" on the extracted text
Observation: zero matches for "kill", "switch", "shut down", "deactivat", "override", or "halt" anywhere in the 85,017-character extracted text of the full discussion paper. The only agentic-AI-relevant passage (question 26 of the paper) reads: "Are there additional considerations that inform the premarket and postmarket evaluation of agentic GenAI-enabled devices, beyond those applicable to non-agentic GenAI-enabled devices? How should the elevated risk associated with autonomous multi-step action, tool use, and reduced opportunity for human review be reflected in acceptance criteria and oversight?"
Draft implies: the FDA's own primary discussion-paper text contains a stated skepticism that kill switches "might not be effective" for agents.
Evidence implies: no such statement, or any kill-switch-related statement, appears anywhere in the primary document.
Agreement: disagree
Edit: remove the FDA kill-switch-skepticism claim from section I/§2 and from §4's P4 net assessment, or mark `[UNVERIFIED — not found in fda.gov/media/194242/download, the primary discussion paper, checked in full this pass]`.

### V3 (FDA "autonomous multi-step action" wording precision)
Claim: quotes FDA as asking whether "autonomous multi-step action, external tool use, and reduced opportunities for human review warrant additional evaluation or oversight considerations"
Question: Is this exact wording present in the FDA discussion paper?
Tool: same PDF extraction as V2, grep -n "autonomous multi-step"
Observation: "How should the elevated risk associated with autonomous multi-step action, tool use, and reduced opportunity for human review be reflected in acceptance criteria and oversight?" (question 26, appears twice in the extracted text, likely due to a repeated summary section)
Draft implies: verbatim match including "external tool use" and "opportunities" (plural)
Evidence implies: actual wording is "tool use" (no "external") and "opportunity" (singular)
Agreement: disagree
Edit: "external tool use, and reduced opportunities for human review" -> "tool use, and reduced opportunity for human review" (or drop quotation marks and treat as paraphrase)

### V4 (Five Eyes R3 delegation-limits quote)
Claim: `"Prohibit agents from modifying their own privileges or initiating unapproved delegation without explicit expiry timers and recorded grant chains"` `[V]` line 563
Question: Is this exact sentence present at/near line 563 of the source?
Tool: Read corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md:558-566
Observation: "• Prohibit agents from modifying their own privileges or initiating unapproved delegation without explicit expiry timers and recorded grant chains" at line 562-564 (bullet spans lines 562-564; cited as 563, close enough)
Draft implies: verbatim match
Evidence implies: verbatim match, confirmed
Agreement: agree
Edit: none

### V5 (Five Eyes R8 "human-readable format" quote)
Claim: `"Log agent tool usage and ensure results are captured in system logs in a human-readable format"` `[V]` lines 553-554
Question: Is this exact sentence present at those lines?
Tool: Read corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md:548-556
Observation: "• Log agent tool usage and ensure results are captured in system logs in a human-readable format" at lines 553-554, verbatim
Draft implies: verbatim match
Evidence implies: verbatim match, confirmed
Agreement: agree
Edit: none

### V6 (Five Eyes R11 "kill switch" absence claim)
Claim: 'The phrase "kill switch" does not appear anywhere in the fetched text (zero grep matches).'
Question: Does "kill switch" (any case, with or without hyphen) appear anywhere in the 920-line source file?
Tool: grep -ni "kill.switch\|kill switch" corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md
Observation: no output (zero matches)
Draft implies: zero matches
Evidence implies: zero matches, confirmed
Agreement: agree
Edit: none

### V7 (Five Eyes R10 "no day-count deadline" claim, re-confirming ERRATA)
Claim: "No day-count deadline of any kind appears in this document" (re-confirming the earlier 30-60-day-deadline error's correction)
Question: Does any day-count figure combined with kill-switch or incident-response language appear in the source?
Tool: grep -ni "30-60\|30 to 60\|day.*deadline\|days.*activat" corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md
Observation: no matches for any day-count kill-switch deadline (consistent with ERRATA.md's already-recorded correction, primary-recheck-policy.jsonl:001)
Draft implies: no deadline present
Evidence implies: no deadline present, confirmed
Agreement: agree
Edit: none

### V8 (CA SB 53 "no meaningful human oversight" quote)
Claim: 'definition of "critical safety incident" includes "Engaging in conduct with no meaningful human oversight, intervention, or supervision that is either a cyberattack or, if the conduct had been committed by a human, would constitute the crime of murder, assault, extortion, or theft, including theft by false pretense"' `[V]` line 109
Question: Is this exact sentence present in the fetched SB 53 bill-text file?
Tool: Read corpus/sources/web/p3-leginfo-legislature-ca-gov-faces-billtextclient-xhtml-bill-id-202520260sb53.md:100-115
Observation: "(B) Engaging in conduct with no meaningful human oversight, intervention, or supervision that is either a cyberattack or, if the conduct had been committed by a human, would constitute the crime of murder, assault, extortion, or theft, including theft by false pretense." at line 109
Draft implies: verbatim match
Evidence implies: verbatim match, confirmed
Agreement: agree
Edit: none

### V9 (CA SB 53 whistleblower quote)
Claim: bill text "prohibit a frontier developer from making, adopting, enforcing, or entering into a rule, regulation, policy, or contract that prevents a covered employee... from" reporting
Question: Is this wording present in the fetched SB 53 file?
Tool: grep -n "prevents a covered employee\|prohibit a frontier developer" corpus/sources/web/p3-leginfo-legislature-ca-gov-faces-billtextclient-xhtml-bill-id-202520260sb53.md
Observation: line 47: "This bill would, among other things related to protecting whistleblowers working with foundation models, prohibit a frontier developer from making, adopting, enforcing, or entering into a rule, regulation, policy, or contract that prevents a covered employee, as defined,..."
Draft implies: verbatim match
Evidence implies: verbatim match, confirmed
Agreement: agree
Edit: none

### V10 ($500M revenue threshold, SB 53)
Claim: (implicit in "large frontier AI developers (revenue/compute thresholds)") that SB 53 applies to developers above a revenue threshold
Question: What revenue threshold, if any, does the SB 53 text state for a "large frontier developer"?
Tool: grep -n "500,000,000\|revenue" corpus/sources/web/p3-leginfo-legislature-ca-gov-faces-billtextclient-xhtml-bill-id-202520260sb53.md
Observation: line 134: "frontier developer' means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year."
Draft implies: a revenue threshold exists (not stated as a number in the crosswalk text itself)
Evidence implies: $500M, confirmed present
Agreement: agree (crosswalk does not misstate a number here; noted for completeness)
Edit: none

### V11 (NY RAISE Act 72-hour + safety-protocol-publication quote)
Claim: '"report incidents to the State within 72 hours of determining that an incident occurred"' `[V]` line 38; "large AI developers to create and publish information about their safety protocols" `[V]` same line
Question: Is this wording present in the fetched NY RAISE Act press release?
Tool: Read corpus/sources/web/p1-ny-raise-act-hochul.md:30-42
Observation: "...requires large AI developers to create and publish information about their safety protocols, and report incidents to the State within 72 hours of determining that an incident occurred."
Draft implies: verbatim match
Evidence implies: verbatim match, confirmed
Agreement: agree
Edit: none (note: this is a Governor's-office press release, not the bill text itself — correctly the strongest primary available in the local corpus for this claim)

### V12 (Colorado SB 26-189 kill-switch silence)
Claim: "the search results do not contain specific information about 'kill switch' requirements in the SB 26-189 text. The law focuses on transparency, notification, and human review mechanisms" `[S]`
Question: Do independent secondary sources on SB 26-189 describe any kill-switch or termination provision?
Tool: WebSearch "Colorado SB 26-189 AI Act 2026 kill switch termination text"
Observation: Crowell & Moring, Buchalter, Norton Rose Fulbright, Seyfarth Shaw summaries describe SB 26-189 (signed 14 May 2026, narrowed to ADMT/"consequential decisions") in terms of notify-users, disclose-within-30-days-of-adverse-outcome, correct-inaccurate-data, and meaningful-human-review duties only; none of nine independent results mention a kill-switch or termination provision
Draft implies: no kill-switch content
Evidence implies: no kill-switch content found in this fresh search either, corroborating
Agreement: agree
Edit: none

### V13 (Colorado 30-day adverse-outcome disclosure)
Claim: "explain adverse outcomes within 30 days" `[S]`
Question: What is the disclosure window SB 26-189 sets for an adverse ADMT outcome?
Tool: WebSearch (same query as V12)
Observation: "...disclose to consumers within 30 days of an 'adverse' outcome of an ADMT..." (search synthesis)
Draft implies: 30 days
Evidence implies: 30 days, confirmed
Agreement: agree
Edit: none

### V14 (EO 14365 signing date and preemption mechanism)
Claim: "signed 11 Dec 2025 per Wikipedia synthesis `[S]`"; preemption text "prepare a legislative recommendation establishing a uniform Federal policy framework for AI that preempts State AI laws that conflict with"
Question: When was EO 14365 signed, and what preemption mechanism does it establish?
Tool: WebSearch "Executive Order 14365 National Policy Framework for Artificial Intelligence preempts state AI laws"
Observation: "Executive Order 14365...was signed by President Donald Trump on December 11, 2025...The order directs preparation of a legislative recommendation establishing a uniform Federal policy framework for AI that preempts State AI laws that conflict with the policy set forth in the order." (search synthesis of American Presidency Project, Wikipedia, White & Case, WilmerHale, govinfo.gov Federal Register)
Draft implies: 11 Dec 2025 signing; preemption-via-legislative-recommendation mechanism
Evidence implies: same, confirmed by a wider, more independent source set than the original pass used
Agreement: agree
Edit: none (upgrade confidence note: corroborated by govinfo.gov Federal Register entry, not just Wikipedia)

### V15 (Anthropic RSP "CEO and RSO" quote)
Claim: `"will be sent to the CEO and Responsible Scaling Officer (RSO) for final review and approval"` `[V]` ~l.9010-9038
Question: Is this phrase present verbatim in the fetched RSP text?
Tool: Read corpus/sources/web/pf-anthropic-rsp-v3.md:9005-9045 (note: file is PDF-extracted with one token per line)
Observation: "to / the / CEO / and / Responsible / Scaling / Officer / (RSO) / for / final / review / and / approval. / The / CEO / and / RSO / will / make / the" (lines 9006-9024, one word per line due to PDF extraction artifact) — joins to "to the CEO and Responsible Scaling Officer (RSO) for final review and approval. The CEO and RSO will make the..."
Draft implies: verbatim quote present at that line range
Evidence implies: verbatim, confirmed (once line-wrap artifact is accounted for)
Agreement: agree
Edit: none

### V16 (OpenAI Preparedness "halt further development" quote)
Claim: 'Until we have specified safeguards and security controls that would meet a Critical standard, halt further development' `[V]`
Question: Is this phrase present verbatim in the fetched Preparedness Framework text?
Tool: Read corpus/sources/web/pf-openai-preparedness-v2.md:230-243
Observation: "Until we have specified / safeguards and security / controls that would meet / a Critical standard, halt / further development" (line-wrapped PDF extraction, joins to "Until we have specified safeguards and security controls that would meet a Critical standard, halt further development")
Draft implies: verbatim
Evidence implies: verbatim, confirmed
Agreement: agree
Edit: none

### V17 (OpenAI "System Architecture" containerization quote)
Claim: '"The model can't take actions that cause harm because it lacks access to output channels or mechanisms to persist sufficiently to execute the harm, due to containerization and restricted permissions"' `[V]`
Question: Is this phrase present verbatim?
Tool: Read corpus/sources/web/pf-openai-preparedness-v2.md:973-980
Observation: "System Architecture: The model can't take actions that cause harm because it lacks access to output channels or mechanisms to persist sufficiently to execute the harm, due to containerization and restricted permissions." at line 978-979
Draft implies: verbatim
Evidence implies: verbatim, confirmed
Agreement: agree
Edit: none

### V18 (OpenAI "Reliable and Robust System Oversight" quote)
Claim: '"Effective AI and human oversight of model actions detects and prevents execution of harm or subversion of safeguards"' `[V]`
Question: Is this phrase present verbatim?
Tool: Read corpus/sources/web/pf-openai-preparedness-v2.md:975-976
Observation: "Reliable and Robust System Oversight: Effective AI and human oversight of model actions detects and prevents execution of harm or subversion of safeguards." at line 975-976
Draft implies: verbatim
Evidence implies: verbatim, confirmed
Agreement: agree
Edit: none

### V19 (OpenAI "internal and external accountability" / "Clear internal decision-making practices" quotes)
Claim: '"Effective implementation of the Preparedness Framework requires internal and external accountability, so that the public, governments, and our industry peers can trust in our adherence to this policy... Clear internal decision-making practices. We have clear roles and responsibilities and decision-making practices"' `[V]`
Question: Is this phrase present verbatim?
Tool: Read corpus/sources/web/pf-openai-preparedness-v2.md:711-716
Observation: "Effective implementation of the Preparedness Framework requires internal and external accountability, so that the public, governments, and our industry peers can trust in our adherence to this policy." (line 711-712) + "Clear internal decision-making practices. We have clear roles and responsibilities and decision-making practices as described in Appendix B." (line 714-716)
Draft implies: verbatim (elided across the section break with "...")
Evidence implies: verbatim, confirmed; the "..." correctly marks a real elision across a subsection heading
Agreement: agree
Edit: none

### V20 (OpenAI third-party evaluation/stress-testing quote)
Claim: '"Third-party evaluation of tracked model capabilities... Third-party stress testing of safeguards: If we deem that a deployment warrants third party stress testing of safeguards and if high quality third-party testing is available, we will work with third [party evaluators]"' `[V]`
Question: Is this phrase present verbatim (accounting for the bracketed substitution)?
Tool: Read corpus/sources/web/pf-openai-preparedness-v2.md:733-740
Observation: "Third-party evaluation of tracked model capabilities: If we deem that a deployment warrants deeper testing..." / "Third-party stress testing of safeguards: If we deem that a deployment warrants third party stress testing of safeguards and if high quality third-party testing is available, we will work with third parties to evaluate safeguards."
Draft implies: verbatim except a bracketed "[party evaluators]" substituting for "parties to evaluate safeguards"
Evidence implies: matches exactly up to the bracket; the bracket is an honest editorial substitution (shortens "parties to evaluate safeguards" to "party evaluators"), not a fabrication
Agreement: agree
Edit: none (bracket convention correctly signals an edit)

### V21 (GDM FSF "shut down" / misalignment-interference quote)
Claim: '"potential future scenarios where misaligned AI models might interfere with operators' ability to direct, modify or shut down their operations"' `[V]`
Question: Is this phrase present verbatim in the fetched GDM FSF blog page?
Tool: WebFetch (re-fetch) https://deepmind.google/discover/blog/... (Strengthening our Frontier Safety Framework, updated 17 Apr 2026)
Observation: "We've also expanded our Framework to address potential future scenarios where misaligned AI models might interfere with operators' ability to direct, modify or shut down their operations."
Draft implies: verbatim
Evidence implies: verbatim, confirmed
Agreement: agree
Edit: none

### V22 (GDM FSF "safety case reviews" quote)
Claim: '"safety case reviews prior to external launches when relevant [Critical Capability Levels] are reached"' `[V]`
Question: Is this phrase present verbatim (accounting for the bracket)?
Tool: same fetch as V21
Observation: "...we conduct safety case reviews prior to external launches when relevant CCLs are reached."
Draft implies: verbatim with "[Critical Capability Levels]" substituted for "CCLs"
Evidence implies: matches exactly with the honest bracketed expansion of the acronym
Agreement: agree
Edit: none

### V23 (Anthropic RSP red-teaming / third-party presence-only claims)
Claim: 'Anthropic's RSP references "red-teaming" at multiple lines (5788, 5808, 5830, 14791) `[V]` presence-confirmed' and '"third-party" appears at lines 3388, 9616, 12287 `[V]` presence-confirmed'
Question: Does the word appear at or near each cited line?
Tool: Read corpus/sources/web/pf-anthropic-rsp-v3.md at each cited line ±1
Observation: "red-teaming" present at all four lines (5788, 5808, 5830, "red-teaming." at 14791); "third-party" present at all three lines (3388, 9616, 12287) — all in the one-word-per-line PDF extraction format
Draft implies: presence only (not quoted as a full sentence) — matches how the crosswalk frames it
Evidence implies: presence confirmed at every cited line
Agreement: agree
Edit: none

### V24 (bio-wet-lab quote self-correction check)
Claim: crosswalk's own text flags "this quote is actually from the Preparedness doc" for the "bio wet lab studies" quote listed under the Anthropic RSP column
Question: Is the "resource-intensive third party evaluations (e.g., bio wet lab studies...)" quote actually in the OpenAI Preparedness doc rather than the Anthropic RSP, as the crosswalk itself admits?
Tool: grep -n "bio wet lab" corpus/sources/web/pf-anthropic-rsp-v3.md corpus/sources/web/pf-openai-preparedness-v2.md
Observation: zero matches in pf-anthropic-rsp-v3.md; one match in pf-openai-preparedness-v2.md:526 — "third party evaluations (e.g., bio wet lab studies, assessments by independent third party evaluators),"
Draft implies: quote belongs to OpenAI Preparedness, mistakenly placed in the Anthropic column, self-flagged
Evidence implies: confirmed — the crosswalk's own inline self-correction is accurate
Agreement: agree
Edit: none (already self-corrected in the source document)

### V25 (Five Eyes R13 "caused by the [agent]" quote precision)
Claim: '"Clearly assign responsibility and accountability for errors or adverse outcomes caused by the [agent]"' `[V]` line 705
Question: Is this phrase present verbatim (accounting for the bracket)?
Tool: Read corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md:703-706
Observation: "• Clearly assign responsibility and accountability for errors or adverse outcomes caused by the system" at line 705
Draft implies: matches with "[agent]" substituted for "system"
Evidence implies: matches exactly except the substitution; "system" (not "agent") is the actual word, and the bracket honestly signals the substitution
Agreement: agree
Edit: none (bracket convention correctly used)

### V26 (multi-dim: "only Five Eyes requires human-readable record" — scope-limited to in-scope frameworks)
Claim: "only one clause in the entire crosswalk — CISA/Five Eyes' 'system logs in a human-readable format' — names comprehensibility of the record as a distinct, quotable requirement"
Question: Do any of the frontier-lab frameworks, the four US statutes, or the UK/ETSI materials use "human-readable," "understandable," or "comprehensible" language for logs/records?
Tool: grep -ni "human.readable\|understandable\|comprehensible" corpus/sources/web/pf-anthropic-rsp-v3.md corpus/sources/web/pf-openai-preparedness-v2.md corpus/sources/web/pf-gdm-fsf-2026.md corpus/sources/web/p1-ny-raise-act-hochul.md corpus/sources/web/p3-leginfo-legislature-ca-gov-faces-billtextclient-xhtml-bill-id-202520260sb53.md
Observation: zero matches across all six files
Draft implies: no other in-scope framework uses such language
Evidence implies: confirmed, zero matches
Agreement: agree
Edit: none

### V27 (multi-dim: "no framework binds a log entry to the authorising principal" — Five Eyes portion)
Claim: "Not one of these clauses requires that a logged action be bound to...the specific human principal or delegation-chain link that authorised it. The closest approach is CISA/Five Eyes' R3 clause on 'recorded grant chains,' but that requirement sits in the delegation-limits section, not the logging section, and the document never states that a log entry must cite the grant-chain record."
Question: Does the Five Eyes document anywhere require a log entry to name or cite the authorising principal/grant-chain record?
Tool: grep -ni "authoris\|authoriz\|bind\|bound to\|principal" corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md, then read context around each logging-adjacent hit (lines 532-533, 639, 704, 732-739)
Observation: "authoris/authoriz" hits are about authorising actions/commands/roles (e.g., "Require cryptographic signing for authorised commands and instructions," line 735) or access control, never about a log entry citing the specific authorising principal
Draft implies: no such requirement exists in Five Eyes
Evidence implies: confirmed, no such requirement found
Agreement: agree
Edit: none

### V28 (multi-dim: "no framework...specifies a numeric latency bound for agent termination" — in-scope portion)
Claim: "This crosswalk finds no framework anywhere that specifies a numeric latency bound for agent termination"
Question: Do the Five Eyes text, the four US statutes, or the three frontier-lab frameworks state any numeric time bound (seconds/minutes) for stopping/revoking an agent?
Tool: grep -ni "second\|minute\|within.*hour" (termination-adjacent context) across corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md, pf-anthropic-rsp-v3.md, pf-openai-preparedness-v2.md, pf-gdm-fsf-2026.md, p1-ny-raise-act-hochul.md, p3-leginfo...sb53.md; manual read of every termination/kill-adjacent passage already located in V4-V6, V15-V22
Observation: none of the in-scope frameworks' termination/kill-adjacent language (rate-limiting, "halt further development," "shut down their operations," "quarantine," containment) carries a numeric latency bound; only the RAISE Act's 72-hour and SB 53's incident-reporting clocks are numeric, and those measure reporting-after-the-fact, not termination latency
Draft implies: no numeric termination bound anywhere in scope
Evidence implies: confirmed for all in-scope frameworks
Agreement: agree
Edit: none

### V29 (Multi-dim §2 "Voluntariness of the kill mechanism" — EU vs. in-scope frameworks)
Claim: "IMDA explicitly frames the equivalent control as discretionary... NIST AI 600-1 frames it as a voluntary 'suggested action'" contrasted with in-scope Five Eyes framing
Question: Is Five Eyes' own R11 content framed as discretionary/recommended rather than mandatory, consistent with the "voluntary guidance" framing used elsewhere in the crosswalk?
Tool: Read corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md, R11 row context (lines 718-722, 813-818)
Observation: "Limit agent resource usage by applying controls, such as rate-limit components to interrupt long-running tasks" is listed under "Recommended best practices," and the document's own framing throughout is guidance-level ("organisations should," "Recommended best practices")
Draft implies: Five Eyes' R11 content is RECOMMEND-level, not REQUIRE
Evidence implies: confirmed, consistent with the crosswalk's own MENTION/RECOMMEND grading for this row
Agreement: agree
Edit: none

## Attribution report (5 snippets)

- [p-cisa-five-eyes-agentic-ai-guidance.md:446] "Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure" — the real bullet the R1 quote misquotes (supports V1)
- [fda_genai.pdf extracted text, question 26] "How should the elevated risk associated with autonomous multi-step action, tool use, and reduced opportunity for human review be reflected in acceptance criteria and oversight?" — the FDA paper's actual, and only, agentic-AI-relevant sentence; contains no kill-switch language (supports V2, V3)
- [corpus/sources/web/p3-leginfo-legislature-ca-gov-faces-billtextclient-xhtml-bill-id-202520260sb53.md:109] "(B) Engaging in conduct with no meaningful human oversight, intervention, or supervision that is either a cyberattack..." (supports V8)
- [etsi.org/deliver/.../en_304223v020101p.pdf, page 1] "ETSI EN 304 223 V2.1.1 (2025-12) — Securing Artificial Intelligence (SAI); Baseline Cyber Security Requirements for AI Models and Systems" (supports finding 3; zero "agent" hits in full text)
- [pf-openai-preparedness-v2.md:978-979] "System Architecture: The model can't take actions that cause harm because it lacks access to output channels or mechanisms to persist sufficiently to execute the harm, due to containerization and restricted permissions." (supports V17)

Could not verify: EO 14365 and Colorado SB 26-189 full primary text (order/bill body) — only WebSearch-synthesis secondary sources checked this pass, consistent with the crosswalk's own `[S]`/`[UNVERIFIED]` tagging; UK Code of Practice's own clause-level text (R7/R9/R12/R13/R14 rows) — the gov.uk landing page does not surface the operative clause text, and the Implementation Guide PDF was not fetched this pass (crosswalk already flags this as the weakest-evidenced section, correctly).

Bounds hit: verification iterations 1/2; no claim exceeded the 7-grounded-step cap.

`findings/` was read only, never edited. Nothing in this compilation was committed.
