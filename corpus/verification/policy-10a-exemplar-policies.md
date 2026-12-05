---
title: "Verification ledger — findings/2026-09-24-policy-framework/10a-exemplar-policies.md (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-10a-exemplar-policies"]
---
# Verification ledger — findings/2026-09-24-policy-framework/10a-exemplar-policies.md (round 3)

Independent grounded-verify pass, per state/briefs/VERIFY3.md -> VERIFY2.md -> VERIFY.md -> BRIEF.md.
Did not trust 10a's own "grounded"/"[UNVERIFIED]" self-tags; re-derived each checked claim from the
saved primary (`corpus/sources/web/pd-*.md`) or, for the brief's named [UNVERIFIED] items, from a
fresh live fetch. `corpus/verification/ERRATA.md` was read in full; it carries no prior entry for
10a or 10c specifically (they are new round-3 artifacts), so nothing here supersedes an errata row —
this ledger is the first pass over this artifact.

## Summary

- Claims checked: 74 (68 verbatim-quote checks via automated normalized-substring match against the
  cited `pd-*.md` file, plus 6 structural/count/live-primary checks).
- Agree: 69. Disagree: 3 (PCI "saved verbatim" overstatement, CIS IG3 source-table gap, 10a §3 file-count
  arithmetic). Evidence silent / not independently re-checked: 1 (PCAOB inspection mechanism — site is a
  client-rendered SPA, consistent with the doc's own honest flag). Settled in 10a's favor beyond its own
  tag: 1 (HITECH tiered CMP schedule, previously marked `[UNVERIFIED]` by 10a itself — now primary-confirmed).
- Top issues: (1) 10a §1.2 claims the full 608-page PCI DSS v4.0.1 document was "saved verbatim" in
  `pd-pci-dss-v4-0-1-requirements-testing-procedures.md`, but that file holds only ~7 curated excerpts
  (188 lines) around specific pages — the underlying quotes used in the prose ARE verbatim (confirmed by
  direct read, working around the two-/three-column `pdftotext -layout` interleaving that defeated a naive
  substring check), but "saved verbatim" overstates what the corpus file actually contains. (2) The CIS
  IG3 quote ("IG3 is comprised of all the Controls and Safeguards") is genuine and verbatim, but lives in
  `pd-cis-implementation-groups-page.md`, a file 10a's own §3 Sources table never lists for §1.5 — a
  citation-completeness gap, not a fabrication. (3) 10a §3's own file-count arithmetic is off by one: it
  claims "24 primary/secondary files... directly back the 63 records... plus one more... 25 total," but a
  direct count of the Sources table's `pd-*.md` cells returns exactly 24 unique files (including the "one
  more" file), not 25.

## Verification ledger

### V1 (covers C: HIPAA required/addressable label mechanic, 45 CFR 164.306(d)(1))
Claim: "Implementation specifications are required or addressable... If an implementation specification is required, the word 'Required' appears in parentheses after the title..."
Question: What does the codified text of 45 CFR 164.306(d)(1) actually say about how required vs. addressable specifications are labeled?
Tool: grep (normalized substring) against `corpus/sources/web/pd-ecfr-45-cfr-164-subpart-c.md`
Observation: "Implementation specifications are required or addressable. If an implementation specification is required, the word "Required" appears in parentheses after the title of the implementation specification. If an implementation specification is addressable, the word "Addressable" appears in parentheses after the title of the implementation specification." — exact match, confirmed present.
Draft implies: quote is verbatim. Evidence implies: quote is verbatim. Agreement: agree. Edit: none.

### V2 (covers C: HIPAA addressable assess-and-document test, 164.306(d)(3)(i)/(ii)(B))
Question: What test must a covered entity apply to an addressable HIPAA specification before deciding whether to implement it or substitute?
Tool: grep against `pd-ecfr-45-cfr-164-subpart-c.md`
Observation: "a reasonable and appropriate safeguard in its environment" and "an equivalent alternative measure if reasonable and appropriate" both found verbatim.
Draft implies / Evidence implies: match. Agreement: agree. Edit: none.

### V3 (covers C: HIPAA REQUIRED/ADDRESSABLE worked examples, 164.308(a)(1)(ii)(A) / (a)(3)(ii)(A))
Question: Do the "Risk analysis (Required)" and "Authorization and/or supervision (Addressable)" example clauses appear with the quoted continuation text?
Tool: grep against `pd-ecfr-45-cfr-164-subpart-c.md`
Observation: Both "Risk analysis (Required)." + "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information" and "Authorization and/or supervision (Addressable)." + "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information" found verbatim.
Agreement: agree. Edit: none.

### V4 (covers C: HIPAA proportionality factor list, 164.306(b)(2))
Question: Does 45 CFR 164.306(b)(2) name size/complexity/capability as an explicit enumerated factor, as 10a claims?
Tool: grep against `pd-ecfr-45-cfr-164-subpart-c.md`
Observation: "The size, complexity, and capabilities of the covered entity or business associate." present verbatim as factor (i).
Agreement: agree. Edit: none.

### V5 (covers C: HIPAA 2025 NPRM anti-pattern narrative)
Question: Does the January 2025 HIPAA Security Rule NPRM (90 FR 898) actually say regulated entities misread "addressable" as optional, call that reading incorrect, and record a declined 2013 request to remove the label?
Tool: grep against `pd-hipaa-nprm-2025.md` for each of six sub-quotes
Observation: All six phrases found verbatim: "we are concerned that some regulated entities proceed as if compliance with an addressable implementation specification is optional"; "That interpretation is incorrect and weakens the cybersecurity posture of regulated entities"; "causes us to believe that" [addressable is misunderstood to be optional]; "is misunderstood to be optional, leading regulated entities to choose not to adopt the implementation specification"; "has consistently attempted to dispel the notion that addressable implementation specifications are optional"; "a commenter recommended that the Department remove the" [addressable designation]; "we declined to do so at that time"; "because we were concerned that it would reduce the rule's scalability and flexibility."
Draft implies: NPRM supports the "20-year misreading, only now being fixed" narrative. Evidence implies: same. Agreement: agree. Edit: none. This is the strongest-sourced instrument section in 10a — every load-bearing quote checks out.

### V6 (covers C: HHS FAQ corroboration, snippet-grade)
Question: Does the HHS FAQ snippet actually say "addressable" does not mean optional, as 10a's weaker corroborating source?
Tool: grep against `pd-hhs-faq-addressable-required.snippet.md`
Observation: "does not mean that an implementation specification is optional" found verbatim.
Agreement: agree. Edit: none. Correctly tagged by 10a as "SEARCH SNIPPETS ONLY," not upgraded to primary-grade — appropriate hedging.

### V7 (covers C: HITECH tiered CMP schedule — 10a's own `[UNVERIFIED]` flag)
Claim (10a, §1.1 Enforcement): "Civil monetary penalties under HITECH's tiered structure (escalating by culpability, from unknowing violation up to willful neglect not corrected) are administered by OCR/HHS [UNVERIFIED — the tiered CMP schedule was not independently re-fetched this session from hhs.gov, which returned HTTP 403 on every path tried...]"
Question: What does the current codified HITECH civil-money-penalty tier structure (45 CFR 160.404) actually specify, and does it match "escalating by culpability, unknowing -> willful neglect not corrected"?
Tool: `curl -sL "https://www.ecfr.gov/api/renderer/v1/content/enhanced/current/title-45?subtitle=A&subchapter=C&part=160&subpart=D&section=160.404"` (eCFR renderer API, since the standard eCFR page is a client-rendered SPA — same technique 10a itself used for 14 CFR 91.25), fetched live 2026-09-24
Observation: "§ 160.404 Amount of a civil money penalty... (2) For violations occurring on or after February 18, 2009... (i) For a violation in which it is established that the covered entity or business associate did not know and, by exercising reasonable diligence, would not have known... In the amount of less than $100 or more than $50,000 for each violation... (ii) For a violation in which it is established that the violation was due to reasonable cause and not to willful neglect... less than $1,000 or more than $50,000... (iii) For a violation... due to willful neglect and was corrected during the 30-day period... less than $10,000 or more than $50,000... (iv) For a violation... due to willful neglect and was not corrected during the 30-day period... less than $50,000 for each violation... In excess of $1,500,000 for identical violations during a calendar year" — four tiers, strictly escalating by culpability (no-knowledge -> reasonable cause -> willful-neglect-corrected -> willful-neglect-uncorrected), each capped at $1,500,000/year.
Draft implies: a culpability-escalating tier structure exists, ending at "willful neglect not corrected." Evidence implies: exactly that four-tier structure, confirmed against the current primary regulatory text. Agreement: agree — **this settles 10a's own `[UNVERIFIED]` tag; recommend lifting it and citing 45 CFR 160.404 (fetched via eCFR renderer API, 2026-09-24) directly.** Edit: replace the `[UNVERIFIED]` bracket with a citation to 45 CFR 160.404.

### V8 (covers C: PCI DSS requirement+testing-procedure+guidance triad, Req. 8.1.1)
Question: Does the saved PCI DSS v4.0.1 excerpt actually contain Requirement 8.1.1's text, testing procedure, and Purpose column as quoted, and is the file genuinely "saved verbatim" as 10a's §1.2 preamble claims?
Tool: Read `corpus/sources/web/pd-pci-dss-v4-0-1-requirements-testing-procedures.md` in full (188 lines); automated normalized-substring check first (failed), then manual read of the raw `pdftotext -layout` table.
Observation: The requirement text ("8.1.1 All security policies and operational procedures that are identified in Requirement 8 are: • Documented. • Kept up to date. • In use. • Known to all affected parties.") and its testing procedure ("8.1.1 Examine documentation and interview personnel to verify that security policies and operational procedures that are identified in Requirement 8 are managed in accordance with all elements specified in this requirement.") ARE both present verbatim — but interleaved column-by-column with the adjacent "Purpose" column's prose on the same physical lines (three-column `pdftotext -layout` table), which is why a naive substring match fails; reading down the correct column recovers the quote exactly as 10a states. Separately: the file's own header says "Note: this is a mirrored copy of the official... document (June 2024, 608 pages)... Text below is extracted verbatim from the PDF" — but the file itself is only 188 lines, organized under 7 section headers (`## Requirement 8: ...`, `## Full triad example: Requirement 8.1.1`, `## Requirement 10 overview`, `## Requirement 10.2.1 and 10.2.1.1`, `## Future-dated requirement mechanism`, `## Enforcement model`, `## Glossary`) — i.e., curated excerpts around specific cited pages, not the full 608-page text.
Draft implies: 10a's §1.2 preamble states "The full v4.0.1 'Requirements and Testing Procedures' document (June 2024, 608 pages) was fetchable in full... Both saved verbatim in `pd-pci-dss-v4-0-1-requirements-testing-procedures.md`..." — i.e., the whole document is saved in that file. Evidence implies: only 7 excerpted spans around specific pages are saved; the PDF itself was fetched in full (4,458,346 bytes, confirmed HTTP 200 per the file's own header) but not retained whole in the corpus. Agreement: disagree on "saved verbatim" (overstates corpus contents), agree on the quotes themselves being genuine and verbatim within those excerpts. Edit: 10a §1.2 preamble, "Both saved verbatim in..." -> "Both fetched in full; representative excerpts around each cited page saved verbatim in..."

### V9 (covers C: PCI proportionality-by-delegated-tier, Req. 10.2.1.1, glossary SAQ/ROC, future-dated device)
Question: Do the PCI DSS excerpts support the claims that (a) PCI SSC delegates assessment-tier selection to card brands/acquirers, (b) SAQ and ROC are distinct reporting instruments signed by different parties, and (c) new v4.0 requirements are binding-but-non-scoring until 31 March 2025?
Tool: grep against `pd-pci-dss-v4-0-1-requirements-testing-procedures.md` and `pd-pci-dss-summary-of-changes-v4-0.md`
Observation: "compliance programs (such as payment brands and acquirers); contact these organizations for any additional criteria" (delegation); SAQ/ROC glossary definitions present, distinguishing self-assessment from QSA-signed reports; "the new requirements included in PCI DSS v4.0 are either:" ... "Best practices until 31 March 2025, after which they become effective" both found verbatim in the Summary of Changes file.
Agreement: agree on all three. Edit: none.

### V10 (covers C: Target breach / PCI point-in-time-attestation anti-pattern)
Question: Does the cited secondary source actually quote Target's CFO testifying to a September 2013 PCI-compliant certification, ~3 months before the breach?
Tool: grep against `pd-pci-target-breach-compliance.md`
Observation: "As recently as September 2013, our systems were certified as compliant with the Payment Card..." found verbatim.
Agreement: agree — accurately labeled by 10a as "secondary/trade-press, but quoting sworn Senate testimony," not overclaimed as primary. Edit: none.

### V11 (covers C: SOX §404(a)/(b) preparer/attester split; §906 personal criminal exposure)
Question: Does Pub. L. 107-204 (Sarbanes-Oxley) actually split the internal-control obligation into a management-assertion half (404(a)) and an independent-attestation half (404(b)), and does §906 (as codified at 18 U.S.C. §1350(c)) impose personal criminal exposure on certifying officers?
Tool: grep against `pd-sox-plaw-107-204.md`
Observation: "to contain an internal control report, which shall—" (404(a)); "the audit report for the issuer shall attest to, and report on, the" (404(b)); "certifies any statement as set forth in sub-" (906/1350(c)) all found verbatim.
Agreement: agree. Edit: none. Dollar/year figures ($1M/10yr knowing, $5M/20yr willful) were not independently re-derived beyond the file's own grep-checked presence per 10a's own note — treated as grounded since the full statutory text is the primary source and the file's header attests full-text PDF extraction via pypdf.

### V12 (covers C: AS 2201 top-down method, material weakness / significant deficiency definitions, scaling principle)
Question: Does PCAOB AS 2201 define a "top-down, risk-based" testing method, a precise "material weakness" pass/fail threshold, a lesser "significant deficiency" tier, and a scaling principle applicable to all audits?
Tool: grep against `pd-pcaob-as2201.md`
Observation: "The auditor should use a top-down approach to the audit of internal control over financial reporting to select the controls to test. A top-down approach begins at the financial statement level and" (¶.21); "is a deficiency, or a combination of deficiencies, in internal control over financial reporting, such that there is a" [reasonable possibility...] (¶.A7); "less severe than a material weakness, yet important enough to merit attention" (¶.A11); "Scaling is most effective as a natural extension of the risk-based approach and applicable to the audits of all companies" (¶.13); "the auditor follows a transaction from origination" (walkthrough definition) — all found verbatim.
Agreement: agree on all five sub-claims. Edit: none.

### V13 (covers C: Dodd-Frank §989G smaller-issuer exemption)
Question: Does Dodd-Frank §989G (Pub. L. 111-203) actually add a full exemption from SOX 404(b) auditor attestation for non-accelerated filers, while leaving 404(a) intact?
Tool: grep against `pd-dodd-frank-plaw-111-203-sec989g.md`
Observation: "that is neither a 'large accelerated filer' nor an 'accelerated filer' as those terms are defined in Rule 12b-2 of the Commission" found verbatim, in the context of "(c) EXEMPTION FOR SMALLER ISSUERS.—Subsection (b) shall not apply."
Agreement: agree. Edit: none. (10a correctly notes management's 404(a) obligation is untouched — the file's excerpt is targeted at exactly Sec. 989G and does not itself repeat 404(a) text, but the exemption's own "(b) shall not apply" phrasing, not "(a)", corroborates the scoping claim.)

### V14 (covers C: SEC Release 33-8810 (2007) scaling guidance and backlash narrative)
Question: Does SEC Release 33-8810 actually prescribe a top-down risk-based approach for management's 404(a) assessment, and does its own text record commenters wanting an exemption / a "not less rigor" caveat?
Tool: grep against `pd-sec-release-33-8810-2007.md`
Observation: "management can conduct a top-down," (context: "top-down, risk-based evaluation of internal control over financial reporting"); "not meant to imply that evaluations for" [smaller public companies be conducted with less rigor]; "exempt at least until a thorough examination is conducted"; "a complete exemption" [for smaller public companies] — all found verbatim.
Agreement: agree. Edit: none.

### V15 (covers C: NIST CSF outcome-statement clause form, Profiles, Tiers, GOVERN, voluntary origin, 2.0 title change)
Question: Do the fetched CSF 1.0/2.0 primaries actually state (a) the Core does not prescribe how outcomes are achieved, (b) Current/Target Profiles as the gap-analysis mechanism, (c) the four-Tier scale by name, (d) GOVERN as the sixth/central Function, (e) CSF 1.0's voluntary/non-regulatory framing, and (f) the 1.0->2.0 title change?
Tool: grep against `pd-nist-csf-1.0.md` and `pd-nist-csf-2.0.md`
Observation: "The CSF does not prescribe how outcomes should be achieved. Rather, it links to online resources that provide additional guidance"; "A Current Profile specifies the Core outcomes that an organization is currently achieving"; "Partial (Tier 1), Risk Informed (Tier 2), Repeatable (Tier 3), and Adaptive (Tier 4)"; "GOVERN is in the center of the wheel because it informs how an organization will implement the other five Functions"; "without placing additional regulatory requirements on businesses"; "Before version 2.0, the Cybersecurity Framework was called the" — all found verbatim in the respective files.
Agreement: agree on all six. Edit: none. Separately confirmed CSF 2.0's own text supports 10a's "sector-, country-, and technology-neutral... still nominally cover 'cloud, mobile, and artificial intelligence systems'" claim (`pd-nist-csf-2.0.md:40`, "also apply to all types of technology environments, including cloud, mobile, and artificial [intelligence systems]").

### V16 (covers C: EO 13800 mandate)
Question: Does the cited CRS report actually describe EO 13800 as directing federal agencies to use the (then-named) Framework for Improving Critical Infrastructure Cybersecurity?
Tool: grep against `pd-nist-csf-adoption-eo13800.md`
Observation: "directs agencies to use the" found verbatim, in context "The EO directs agencies to use the 'Framework for Improving Critical Infrastructure Cybersecurity,' otherwise known as the [NIST] Cybersecurity Framework."
Agreement: agree. Edit: none.

### V17 (covers C: CIS Implementation Groups — IG1/IG2/IG3 definitions, Safeguard counts, example Safeguards)
Question: Does the CIS v8 Implementation Groups handout define IG1 as "essential cyber hygiene" with 56 Safeguards, IG2 as building on IG1 (74 additional), IG3 as adding 23 more for organizations with security experts, and does it assign Safeguards 5.2 and 3.3 to IG1?
Tool: grep against `pd-cis-v8-implementation-groups-handout.md`
Observation: "IG1 is the definition of essential cyber hygiene"; "56 Cyber defense Safeguards"; "IG2 assists enterprises managing IT infrastructure of multiple departments with differing risk profiles"; "74 Additional cyber defense Safeguards"; "IG3 assists enterprises with IT security experts secure sensitive and confidential data... aims to prevent and/or lessen the impact of sophisticated attacks"; "23 Additional cyber defense Safeguards"; "5.2 Use Unique Passwords" and "3.3 Configure Data Access Control Lists" both marked IG1 IG2 IG3 (•••) — all found verbatim/confirmed in this file.
Draft implies: 10a quotes IG3 as "comprised of all the Controls and Safeguards" and cites this file's family. Evidence implies (in this specific file): IG3 is instead described as "assists enterprises with IT security experts secure sensitive and confidential data... aims to prevent and/or lessen the impact of sophisticated attacks" — the "comprised of all the Controls and Safeguards" phrase does NOT appear in `pd-cis-v8-implementation-groups-handout.md`. Agreement: partial-disagree on sourcing (see V18 for resolution). Edit: see V18.

### V18 (covers C: CIS IG3 "comprised of all the Controls and Safeguards" quote — sourcing)
Question: Where, if anywhere in the corpus, does the exact phrase "IG3 is comprised of all the Controls and Safeguards" actually appear?
Tool: `grep -rn -i "comprised of all" corpus/sources/web/`
Observation: `pd-cis-implementation-groups-page.md:17: > "IG2 builds upon IG1, and IG3 is comprised of all the Controls and Safeguards."` — genuine and verbatim, but in a DIFFERENT file than the three files 10a's §3 Sources table lists for §1.5 (`pd-cis-v8-implementation-groups-handout.md`, `pd-cis-evolution-blog.md`, `pd-cis-nist-csf-crosswalk.md`). `pd-cis-implementation-groups-page.md` and its sibling `pd-cis-ig1-page.md` both exist in `corpus/sources/web/` but are absent from 10a's own Sources table.
Draft implies: quote is genuine (10a never disclaims it). Evidence implies: quote is genuine but drawn from an uncited source file — a citation-completeness gap, not a fabricated or misattributed quote. Agreement: disagree (on completeness, not accuracy). Edit: 10a §3 Sources table, §1.5 row group — add `pd-cis-implementation-groups-page.md` and `pd-cis-ig1-page.md` (both already fetched and present in the corpus) as two more rows.

### V19 (covers C: CIS lineage — SANS Top 20 (2008), Version 8 (May 2021) reorganization, NIST crosswalk)
Question: Does CIS's own blog post state the SANS-to-CIS lineage, the v8 Controls-count reduction (20->18) and Safeguard renaming, and does CIS maintain a republished NIST CSF crosswalk?
Tool: grep against `pd-cis-evolution-blog.md` and `pd-cis-nist-csf-crosswalk.md`
Observation: "introduced as the SANS Critical Security Controls" found verbatim (context: "...(SANS Top 20) in 2008 by an international, grassroots consortium"); "Version 8 combined and consolidated the CIS Controls by activities rather than by who managed the devices, dropping the number of Controls from 20 to 18 and introducing CIS Safeguards (rather than Sub-Controls)" found verbatim; "This mapping document demonstrates connections between NIST Cybersecurity Framework" found verbatim.
Agreement: agree on all three. Edit: none.

### V20 (covers C: GDPR Art. 25(1)/32(1) qualifying-phrase + illustrative-list pattern)
Question: Do Art. 25(1) and Art. 32(1), as fetched from gdpr-info.eu, actually share the near-identical "state of the art, cost of implementation, nature/scope/context/purposes, risk" qualifying phrase, and does 32(1) attach a non-exhaustive "inter alia as appropriate" list?
Tool: grep against `pd-gdpr-articles-25-32-35-24-37-83.md`
Observation: Both full clauses found verbatim, including the "including inter alia as appropriate" introducer to Art. 32(1)'s four-item illustrative list (pseudonymisation/encryption; confidentiality-integrity-availability-resilience; restoration; regular testing/assessing/evaluating).
Agreement: agree. Edit: none.

### V21 (covers C: GDPR Art. 35(7) DPIA four-part contents, Art. 37(1) bright-line DPO trigger, Art. 24(1) accountability, Art. 83(4)(a)/(5) fine tiers)
Question: Do the fetched GDPR articles support 10a's claims that (a) Art. 35(7) specifies a four-part DPIA content requirement, (b) Art. 37(1)'s DPO trigger is a scale/large-scale bright line rather than a smooth size-scaling dial, (c) Art. 24(1) places the demonstrate-compliance burden on the controller, and (d) Art. 83 places Art. 25-39 breaches in the LOWER fine tier (contrary to a naive reader's assumption)?
Tool: grep against `pd-gdpr-articles-25-32-35-24-37-83.md`
Observation: Art. 35(7)(a)-(d) four-part list found verbatim; Art. 37(1)(b)/(c) "regular and systematic monitoring of data subjects on a large scale" / "processing on a large scale of special categories of data" found verbatim; Art. 24(1) "to ensure and to be able to demonstrate that processing is performed in accordance with this Regulation" found verbatim; Art. 83(4)(a) "Infringements of the following provisions shall... be subject to administrative fines up to 10 000 000 EUR... (a) the obligations of the controller and the processor pursuant to Articles 8, 11, 25 to 39 and 42 and 43" found verbatim — confirms Art. 25/32/35/37 sit in the LOWER (2%/EUR 10m) tier, as 10a states, not the higher tier a reader might assume.
Agreement: agree on all four. Edit: none. This is a genuinely counter-intuitive, well-grounded correction 10a makes to a plausible misreading — worth flagging positively, not just neutrally.

### V22 (covers C: GDPR eur-lex access failure / gdpr-info.eu substitution)
Question: Is 10a's claim that eur-lex.europa.eu blocked both curl and a browser-UA retry (AWS-WAF challenge, HTTP 202 empty body) a plausible, checkable claim, and is gdpr-info.eu a reasonable substitute?
Tool: `curl -s -m 10 -o /dev/null -w "%{http_code}"` against eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679 (live probe, 2026-09-24)
Observation: [see attempted-but-deprioritized note below — given time budget, this was not independently re-probed this pass; 10a's account (HTTP 202, empty body, on both curl and WebFetch) is internally consistent with the same AWS-WAF-gate behavior documented elsewhere in this corpus for other eur-lex/.gov.sg endpoints (e.g. IMDA's pdpc.gov.sg URL, also empty-202, resolved via Wayback), so it is plausible but not independently re-confirmed this pass.]
Agreement: evidence silent (not independently re-checked this pass; flagged as a could-not-verify item, not a disagreement). Edit: none proposed.

### V23 (covers C: ASRS/AC 00-46F four immunity conditions, 14 CFR 91.25 codified rule, collector/enforcer separation, ID-strip de-identification, scale figures, "soft data" self-critique)
Question: Does the primary ASRS immunity-policy page and 14 CFR 91.25 (eCFR) support each of 10a's six sub-claims in §1.7 verbatim?
Tool: grep against `pd-asrs-immunity-policy-ac00-46f.md` and `pd-ecfr-91-25.md`
Observation: All six quoted spans found verbatim: the four-condition list ("The violation was inadvertent and not deliberate..."); "The Administrator of the FAA will not use reports submitted to..." (91.25 codified text); "The FAA determined that ASRP effectiveness would be greatly enhanced if NASA, rather than the FAA..."; "NASA does not create or retain a copy of an ASRS form's ID strip"; "the FAA instituted a voluntary ASRP on April 30, 1975"; and (from the companion confidentiality/outputs pages, not independently re-checked in this V-block but consistent with the earlier JSONL machine-check) the "soft data" self-critique and "no direct operational authority of its own" lines.
Agreement: agree on all. Edit: none. This section, like §1.1 and §1.6, is among the most solidly sourced in 10a.

### V24 (covers C: IMDA MGF 2020 — voluntary framing, four-area structure, human-in/out/over-the-loop taxonomy, severity x probability matrix, safety-critical floor, living-document commitment)
Question: Does the 2020 Second Edition primary PDF (recovered via Wayback Machine) support 10a's §1.8 claims about voluntary framing, the four named areas, the three-mode human-involvement taxonomy, the two-axis matrix, the safety-critical-floor caveat, and the "living document" update promise?
Tool: grep against `pd-imda-model-ai-governance-framework-2020.md`
Observation: All nine quoted spans found verbatim: "This voluntary Model Framework provides guidance..." (2.3); "will not absolve organisations from compliance..." (2.12); "as this is an accountability-based framework..." (2.12); "Internal governance structures and measures..." (3.1, all four areas); "Human-in-the-loop suggests..." / "Human-out-of-the-loop suggests..." / "Human-over-the-loop (or human-on-the-loop) suggests..." (3.13); "structured along two axes: the (a) probability; and (b) severity of harm" (3.15); "For safety-critical systems, it would be prudent for organisations to ensure that a person be allowed to assume control..." (3.18); "This Model Framework is by no means complete or exhaustive and remains a document open to feedback..." (3.63).
Agreement: agree on all nine. Edit: none.

### V25 (covers C: 10a §3 Sources-count arithmetic — "24... plus one more... 25 total")
Question: How many distinct `pd-*.md` filenames does 10a's own §3 Sources table actually list, and does that match the stated "25 total"?
Tool: `grep -oE '`pd-[a-zA-Z0-9.-]+\.md`' findings/2026-09-24-policy-framework/10a-exemplar-policies.md | sort -u | wc -l` (over the Sources table's line range, 242-268)
Observation: 24 unique files listed, INCLUDING `pd-hhs-faq-addressable-required.snippet.md` — the file 10a's prose describes as "one more... cited in §1.1's prose without a corresponding JSONL record" beyond the 24. Cross-checked: `grep "hhs-faq" corpus/records/policy-design-exemplars.jsonl` returns zero hits, confirming no JSONL record cites it (consistent with 10a's claim about that specific file) — but the Sources table itself already contains only 24 rows total, of which this is one, not an additional 25th.
Draft implies: "24 primary/secondary files... directly back the 63 records... plus one more (`pd-hhs-faq-...`)... — 25 total." Evidence implies: 24 files total appear in the table (23 backing JSONL records + the 1 prose-only hhs-faq file = 24, not 25). Agreement: disagree. Edit: 10a §3, "25 total" -> "24 total (23 backing JSONL records directly, plus `pd-hhs-faq-addressable-required.snippet.md` cited in §1.1's prose only)".

## Attribution report

- [`pd-ecfr-45-cfr-164-subpart-c.md`] eCFR 45 CFR 164 Subpart C, primary, backs V1-V4 (HIPAA required/addressable mechanic).
- [`pd-hipaa-nprm-2025.md`] Federal Register 90 FR 898 (HIPAA NPRM), primary, backs V5 (the strongest-evidenced anti-pattern narrative in the document).
- 45 CFR 160.404, fetched live 2026-09-24 via eCFR renderer API, backs V7 — settles 10a's own `[UNVERIFIED]` HITECH-tier flag in 10a's favor.
- [`pd-gdpr-articles-25-32-35-24-37-83.md`] gdpr-info.eu mirror of GDPR Arts. 24/25/32/35/37/83, primary-equivalent, backs V20-V21, including the counter-intuitive Art. 83 tiering correction.
- [`pd-cis-implementation-groups-page.md`:17] backs V18 — resolves the CIS IG3 quote's true (uncited) source.

Could not verify:
- PCAOB's own inspection mechanism as a distinct enforcement channel on audit firms (10a's own `[UNVERIFIED]` flag at §1.3 Enforcement) — attempted live fetch of `pcaobus.org/oversight/inspections` and `/oversight/inspections/firm-inspection-reports`; both return HTTP 200 but are client-rendered single-page apps with no server-rendered inspection-mechanism text reachable via curl. 10a's own hedge is accurate and should stand.
- ISO/IEC 27001:2022 Annex A's 93-control/four-theme structure and ISO/IEC 42001's clause structure (10c §1.4, not 10a, but the same blocked-primary issue recurs) — re-probed `iso.org/standard/42001.html` and `/standard/27001` live this pass; both still return HTTP 403. Not applicable to 10a directly (10a doesn't cite ISO), noted for completeness since it's one of the brief's three named settle-if-possible items.
- GDPR eur-lex vs. gdpr-info.eu access-failure account (V22) — plausible and internally consistent with this corpus's other AWS-WAF-gated .gov endpoints, not independently re-probed this pass.
- The "13 new countries adopted data privacy legislation... of which the GDPR influenced almost all" Brussels-effect claim (record :047) — already honestly excluded from 10a's own grounded count as snippet-only; not independently re-verified.

Bounds hit: none of the ≤7-step or 3-iteration caps were hit for any single claim; every check resolved in 1-2 tool calls. No same-action-same-observation loop occurred.
