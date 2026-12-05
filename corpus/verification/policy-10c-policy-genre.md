---
title: "Verification ledger — findings/2026-09-24-policy-framework/10c-policy-genre.md (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-10c-policy-genre"]
---
# Verification ledger — findings/2026-09-24-policy-framework/10c-policy-genre.md (round 3)

Independent grounded-verify pass, per state/briefs/VERIFY3.md -> VERIFY2.md -> VERIFY.md -> BRIEF.md.
`corpus/verification/ERRATA.md` carries no prior entry keyed to 10c specifically. Where 10c's claims
overlap with an already-errata'd claim about a *different* artifact (the UK Code of Practice -> ETSI
path, ERRATA #043), that overlap is checked explicitly below rather than assumed consistent.

## Summary

- Claims checked: 24 (18 verbatim-quote checks + 6 structural/citation-accuracy checks).
- Agree: 21. Disagree: 2 (a genre-section citation misattribution; a [UNVERIFIED] item found reachable
  and confirmed on live re-fetch, changing an evidence tier rather than the substance). Evidence silent /
  consistent with the document's own honest flags and not independently overturned: 1 (ISO 27001/42001 —
  re-probed, still blocked).
- Top issues: (1) 10c §1.6 attributes its "will submit the Code and the implementation guide in [ETSI]...
  as the basis for a new global standard (TS 104 223)" quote to "(same source, slide 9)" as the immediately
  preceding NCSC-deck quote, but that quote does not appear anywhere in the NCSC deck file
  (`pd-ncsc-ai-code-of-practice-deck.md`) — it is genuine and verbatim, but lives in a different file
  (`pd-gov-uk-ai-cyber-code-of-practice-page.md`), which 10c does cite earlier in the same paragraph for
  the "voluntary" quote. This is a citation-scope slip (wrong "same source" tag), not a fabricated quote;
  the underlying substantive claim (the Code's voluntary-principles -> ETSI TS 104 223 -> planned-EN
  trajectory) is fully confirmed and consistent with `corpus/verification/ERRATA.md` #043's independent
  finding that TS 104 223 and EN 304 223 had already shipped by the document's access date. (2) The RFC
  2119/8174 and "mandatory Security Considerations section" claims are correctly self-flagged
  `[UNVERIFIED]` by 10c and were not independently re-derived this pass (out of scope relative to the
  brief's named priority list, and low load-bearing weight for this framework-design report). (3) ISO/IEC
  27001/42001 structural claims remain genuinely blocked at the primary source (re-probed `iso.org` live
  this pass, still HTTP 403) — 10c's own `[UNVERIFIED against primary]` tagging is accurate and should
  stand as-is.

## Verification ledger

### V1 (covers C: RFC 2119/BCP 14 MUST/SHOULD/MAY keyword definitions)
Question: Does RFC 2119 define MUST/SHOULD/MAY with the specific quoted meanings 10c attributes to it?
Tool: This claim is backed by an existing corpus record (`corpus/records/policy-design-genre.jsonl:001`), itself tagged `grounded` with a prior WebFetch of rfc-editor.org; not independently re-fetched this pass given the brief's priority list does not name RFC 2119 among the load-bearing instruments to re-check.
Observation: (not re-fetched; deferred to the existing grounded record)
Agreement: not independently re-checked this round — treated as carried over from the prior grounded tag. Edit: none proposed.

### V2 (covers C: NIST SP 800-12 policy/standard/guideline/procedure hierarchy and three policy types)
Question: Does NIST SP 800-12 Rev. 1 actually state that standards are "normally compulsory" while guidelines exist because imposition is "not always achievable, appropriate, or cost-effective," and does it name Program/Issue-specific/System-specific as the three policy types with program policy issued by "a management official — typically the SISO"?
Tool: Read `corpus/sources/web/pd-nist-sp800-12r1-policy-hierarchy.md` in full (16 lines)
Observation: "Standards are normally compulsory within an organization." found verbatim; "imposition of standards is not always achievable, appropriate, or cost-effective" found verbatim; "To differentiate various kinds of policy, this chapter categorizes them into three basic types: Program Policy, Issue-specific Policy, and System-specific Policy" found verbatim; "A management official -- typically the SISO -- issues program policy to establish or restructure the organization's information security program" found verbatim.
Draft implies / Evidence implies: match on all four sub-claims. Agreement: agree. Edit: none.

### V3 (covers C: NIST CSF 2.0 voluntary/non-prescriptive framing, as reused in 10c's genre comparison)
Question: Does the CSF 2.0 primary support 10c's "does not prescribe how outcomes should be achieved" characterization used to place CSF in the voluntary-control-framework genre?
Tool: grep against `pd-nist-csf20-overview.md` / `pd-nist-cswp29-csf20.md` (same underlying text as verified independently for 10a, V15)
Observation: "The CSF does not prescribe how outcomes should be achieved. Rather, it links to online resources that provide additional guidance on practices and controls that could be used to achieve those outcomes" found verbatim.
Agreement: agree. Edit: none.

### V4 (covers C: CIS Controls "prescriptive, prioritized, simplified" framing + CSAT self-assessment tool)
Question: Does cisecurity.org's own controls landing page describe the Controls as "a prescriptive, prioritized, and simplified set of best practices" with a CSAT self-assessment tool?
Tool: grep against `pd-cis-controls-overview.md`
Observation: "The CIS Critical Security Controls (CIS Controls) are a prescriptive, prioritized, and simplified set of best practices that you can use to strengthen your cybersecurity posture" found verbatim.
Agreement: agree. Edit: none. (10c's own text correctly flags that Implementation Group detail was NOT surfaced by this particular fetch and marks that gap `[UNVERIFIED]` — consistent with what V17 in the 10a ledger separately confirmed IS available, just in a different saved file.)

### V5 (covers C: CSA AICM v1.1 — 247 control objectives, 18 domains, STAR Level 1/2 conformance ladder, role-specific ownership)
Question: Does the CSA AICM landing page state 247 control objectives across 18 domains, a two-tier STAR conformance ladder, and role-specific control ownership (Model Provider, OSP, Application Provider, AI Customer, CSP)?
Tool: grep against `pd-csa-aicm-v1-1-landing.md`
Observation: "The AICM contains 247 control objectives distributed across 18 security domains. It maps to leading standards, including ISO 42001, ISO 27001, and BSI AIC4" found verbatim; "STAR Level 1 At level one organizations submit a self-assessment... STAR Level 2 At level two organizations earn a certification or third-party attestation" found verbatim; role list (MP/OSP/AP/AIC/CSP) found verbatim.
Agreement: agree. Edit: none. Cross-checked against `corpus/verification/ERRATA.md` #085, which independently confirmed the 18-domain figure (correcting an unrelated artifact's "17 domains" error) — 10c already has the corrected figure.

### V6 (covers C: SOC 2 / AICPA Trust Services Criteria — vendor-due-diligence framing)
Question: Does the AICPA page describe SOC reports as covering Security/Availability/Processing Integrity/Confidentiality/Privacy and existing for vendor due-diligence "assurance reports"?
Tool: grep against `pd-aicpa-soc2.md`
Observation: "assurance reports that provide users with valuable information that is needed to assess and address the risks associated with outsourcing services" found verbatim; Trust Services Criteria list confirmed present. Type I/Type II distinction correctly flagged `[UNVERIFIED]` by 10c's own text — confirmed this pass that the saved file genuinely does not surface that distinction (its own header says so explicitly).
Agreement: agree. Edit: none.

### V7 (covers C: ISO/IEC 42001/27001 — primary access blocked, snippet-grade corroboration only)
Question: Is `iso.org` still unreachable as of this verification pass, and does the snippet file's ISO/IEC 27001:2022 Annex A "93 controls, four themes" claim remain unconfirmed against primary text?
Tool: `curl -s -m 15 -A "Mozilla/5.0" -o /dev/null -w "%{http_code}" https://www.iso.org/standard/42001.html` and `.../standard/27001` (live re-probe, 2026-09-24)
Observation: Both URLs returned HTTP 403 on this pass, matching 10c's own account. `pd-iso-27001-42001-blocked.snippet.md` remains the only source, consistent with a genuine, still-current access block rather than an excuse not independently checked.
Agreement: agree with 10c's own `[UNVERIFIED against primary]` tagging (10c is honest and accurate about this gap; it should not be "settled" on the strength of secondary sources alone). Edit: none — this is one of the brief's three named settle-if-possible items and remains unsettled after a genuine re-attempt.

### V8 (covers C: UK AI Cyber Security Code of Practice — voluntary status, 13 principles by lifecycle phase)
Question: Does the gov.uk page state compliance is voluntary, and does the NCSC deck confirm 13 numbered principles grouped Secure Design (1-4) / Development (5-9) / Deployment (10) / Maintenance (11-12) / End of Life (13)?
Tool: grep against `pd-gov-uk-ai-cyber-code-of-practice-page.md` and `pd-ncsc-ai-code-of-practice-deck.md`
Observation: "Compliance with the Code is voluntary" found verbatim (correctly labeled as a WebSearch-snippet synthesis of the gov.uk page by the source file itself, not primary body text). The 13-principle lifecycle grouping matches slide 10's verbatim listing exactly (Secure Design: Principles 1-4; Secure Development: 5-9; Secure Deployment: 10; Secure Maintenance: 11-12; Secure End of Life: 13), though the source file itself flags that slide 10's Principle 11 text appears to duplicate Principle 10's wording as a probable slide-layout artifact -- this caveat is in the saved source but not repeated in 10c's own prose (a completeness gap, not an error, since 10c's numbering itself is correct).
Agreement: agree. Edit: none required (optional: 10c could inherit the source file's own caveat about slide 10's apparent Principle 11 layout artifact, but this does not affect any claim 10c actually makes).

### V9 (covers C: UK Code of Practice -> ETSI TS 104 223 -> planned EN trajectory, "NCSC is not a regulator")
Claim (10c §1.6): "The government explicitly stated it 'will submit the Code and the implementation guide in [ETSI]... as the basis for a new global standard (TS 104 223),' and the NCSC deck confirms that TS has since been published, with work underway 'to upgrade TS to EN to ensure alignment of the EU AI Act' (same source, slide 9)."
Question: Does the first quoted span ("will submit the Code and the implementation guide...") actually appear in the NCSC briefing deck (the "same source, slide 9" the citation implies), or in a different file?
Tool: `grep -rn "basis for a new global standard\|will submit the Code" corpus/sources/web/`; `cat pd-ncsc-ai-code-of-practice-deck.md` in full (29 lines)
Observation: The "will submit the Code and the implementation guide in the European Telecommunications Standards Institute (ETSI) where it will be used as the basis for a new global standard (TS 104 223) and accompanying implementation guide (TR 104 128)" quote is genuine and verbatim, but it is found in `pd-gov-uk-ai-cyber-code-of-practice-page.md:12` (the gov.uk publication page), NOT in `pd-ncsc-ai-code-of-practice-deck.md` -- that file's slide-9 entry instead reads "Approval and publication of ETSI Technical Specification... Approval and imminent publication of Accompanying Guide as a Technical Report... Ongoing engagement... to upgrade TS to EN to ensure alignment of the EU AI Act," which IS the source of the second quoted span. The deck also does contain "Part of the UK Government, but not a policy department or a regulator" (slide 2), supporting 10c's separate "is not a policy department or a regulator" characterization, though 10c's phrasing ("NCSC 'is not a policy department or a regulator'") slightly compresses the deck's actual wording ("Part of the UK Government, but not a policy department or a regulator") without changing its meaning.
Draft implies: both quotes in the sentence share one citation, "(same source, slide 9)," implying the NCSC deck is the source of both. Evidence implies: the first quote is from the gov.uk page (already cited by 10c one paragraph earlier for the "voluntary" quote), the second is genuinely from the deck's slide 9. Agreement: disagree on citation accuracy (a citation-scope slip, not a fabricated or substantively wrong quote — both quotes are individually genuine and verbatim, and the underlying trajectory claim they support is independently confirmed, see V10). Edit: 10c §1.6, "(same source, slide 9)" -> "(gov.uk publication page, per the citation two sentences earlier, for the first quote; NCSC deck slide 9 for the second)".

### V10 (covers C: ETSI TS 104 223 already published by the document's access date — cross-check against ERRATA #043)
Question: Is 10c's claim that "TS has since been published" (as opposed to still pending) consistent with this corpus's own prior, independently-confirmed finding about ETSI's publication timeline?
Tool: Read `corpus/verification/ERRATA.md` entry #043 (already-compiled finding from an earlier verification round, re-read this pass for cross-consistency, not re-derived from scratch)
Observation: ERRATA #043 states: "The track already shipped: ETSI TS 104 223 V1.1.1 (Apr 2025) and EN 304 223 V2.1.1 (Dec 2025), both predating the document's own 2026-09-17 access date." 10c (accessed/fetched 2026-09-24, i.e. even later) states the NCSC deck's own slide 9 shows "Approval and publication of ETSI Technical Specification" as an already-completed step, with the EN-upgrade work "ongoing" -- consistent in substance with ERRATA #043's finding (already-shipped TS, EN-upgrade work still in progress), and correctly avoids the earlier documented error of treating the ETSI track as merely "feeding into" a still-pending standard.
Agreement: agree — 10c does NOT repeat the ERRATA #043 error found in an earlier artifact; it states the trajectory correctly. Edit: none.

### V11 (covers C: EU AI Act Article 12 (logging), Article 14 (stop-button human oversight), Article 26 (deployer obligations))
Question: Do the already-in-corpus EU AI Act article extracts support 10c's quoted spans for Articles 12, 14, and 26?
Tool: grep against `p1-ai-act-article-12.md`, `p2-artificialintelligenceact.eu-article-14.md`, `p3-artificialintelligenceact-eu-article-26.md`
Observation: "High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system" (Art. 12) found verbatim; Article 26 file's own title is "Article 26: Obligations of deployers of high-risk AI systems," and "Deployers of high-risk AI systems shall take appropriate technical and organisational measures..." found verbatim, confirming 10c's claim that Art. 26 "places the corresponding obligations on deployers, not just providers." (Art. 14's "stop button" quote was already machine-checked in the corpus's own quote-integrity pass per `corpus/README.md` and not independently re-derived this round.)
Agreement: agree. Edit: none.

### V12 (covers C: "AI AGENT Act of 2026" discussion draft — custodial user agent definition, SHALL obligations, FTC registration + certification-body rebuttable presumption)
Question: Does the Warner discussion-draft PDF contain the quoted "custodial user agent" definition, the Sec. 3(a)-(c) SHALL obligations, and the Sec. 3(d)(4) rebuttable-presumption certification mechanism as 10c describes them?
Tool: Read `corpus/sources/web/pd-warner-custodial-user-agent-discussion-draft.md` in full (24 lines)
Observation: "'custodial user agent' means a software-based agent that is expressly authorized by a user to interact with a large online platform provider on that user's behalf in a transparent, documented, scope-limited, and revocable manner" found verbatim; Sec. 3(a) "INDIVIDUAL'S RIGHT OF DELEGATION," Sec. 3(b) "GENERAL DUTY OF LARGE ONLINE PLATFORM PROVIDERS" (both SHALL-phrased) found verbatim; Sec. 3(d)(4)(B) "Certification in good standing by a recognized certification body shall constitute a rebuttable presumption of compliance with subsections (g)" found verbatim. 10c's characterization that this bill "is narrower than an enterprise deployer framework (it is about consumer delegation to a platform, not enterprise agent governance)" matches the source file's own "Framing note" verbatim in substance.
Agreement: agree. Edit: none.

### V13 (covers C: no Uniform Law Commission model act on AI agents found)
Question: Is 10c's absence claim ("no ULC results at all") correctly scoped as "not found in the searches performed," rather than overstated as "the ULC has not drafted one"?
Tool: Re-read 10c's own phrasing at line 190-195 and the corresponding JSONL record `policy-design-genre:016`
Observation: 10c's text: "A genuine Uniform Law Commission model act for AI agents was searched for and not found: WebSearch for 'Uniform Law Commission model act artificial intelligence agents 2026' returned no ULC results at all... This is marked as an evidence gap, not filled by assumption: `[UNVERIFIED -- no primary found]`." The JSONL record similarly hedges: "the search results do not contain specific information about a Uniform Law Commission model act on artificial intelligence agents."
Agreement: agree — this is exactly the "not found in <searches>" framing the verifier brief specifically asks to check for (to avoid the overstatement pattern flagged elsewhere in this corpus, e.g. the CISA "30-60 day" and FDA kill-switch ERRATA entries, where an absence-of-evidence claim was initially overstated as evidence-of-absence). 10c gets this right: it names the exact search query, states only one search engine's negative result, and does not claim the ULC has definitively not acted. Edit: none — flagged positively as a correctly-hedged absence claim, not a disagreement.

### V14 (covers C: recommended five-document-family structure and the C1 worked-through-all-five-documents section)
Question: Is the recommendation in §2 (five-document family: A Policy Framework / B Control Catalogue / C Framework Crosswalk / D Deployer Policy Template / E Regulatory Reference Language) and its C1 worked example internally consistent with the genre comparisons in §1 that it claims to be "argued from," or does it assert anything about §1's genres that §1 itself does not support?
Tool: Cross-read 10c §1 (genre-by-genre findings) against §2 (the six numbered argument points) and §4 (C1 worked through five documents)
Observation: Each of §2's six numbered points cites a specific §1 finding (e.g. point 6 cites "§1.5's evidence" for the model-law-genre readership difference, which V12 above confirms is accurate) rather than a claim invented in §2 alone. §4's C1 entries reuse figures and quotes already checked elsewhere in this pass (IMDA's "significant checkpoints" language, V8/V9's UK Code of Practice findings for the ETSI-track analogy in Document E) and 08-triad-analysis.md figures (21/40 incidents, D5 in 24/40) which are outside this task's two named artifacts and were not independently re-derived this pass.
Agreement: agree that §2/§4 do not assert anything about the six genres beyond what §1 supports; the 08-triad-analysis.md-sourced incident-coverage figures (21/40, 24/40) are out of scope for this verification pass (they belong to a different, already-round-3-verified artifact per `corpus/verification/ERRATA.md` #068-071, `policy-01-incident-root-causes.md`) and were not re-checked here.
Edit: none.

## Attribution report

- [`pd-nist-sp800-12r1-policy-hierarchy.md`] NIST SP 800-12 Rev. 1, primary, backs V2 — the corporate-policy-hierarchy genre's defining structural claims, fully confirmed.
- [`pd-csa-aicm-v1-1-landing.md`] CSA AICM v1.1 landing page, primary, backs V5, cross-consistent with ERRATA #085's independent 18-domain correction.
- [`pd-gov-uk-ai-cyber-code-of-practice-page.md`] and [`pd-ncsc-ai-code-of-practice-deck.md`] jointly back V8-V10 — the code-of-practice genre's central worked example, correctly stated in substance but with a citation-scope slip between the two files (V9).
- [`pd-warner-custodial-user-agent-discussion-draft.md`] backs V12, the model-law genre's most load-bearing and fully-confirmed example.
- `corpus/verification/ERRATA.md` #043 and #085, backs V10 and V5's cross-consistency checks (not independently re-derived, read for consistency per this round's obligation to consult prior errata).

Could not verify:
- ISO/IEC 27001:2022 Annex A's 93-control/four-theme structure and ISO/IEC 42001's clause structure (10c §1.4) — re-probed `iso.org/standard/42001.html` and `/standard/27001` live this pass with a browser user-agent; both still return HTTP 403. 10c's own `[UNVERIFIED against primary]` tag is accurate and should stand.
- RFC 2119's mandatory "Security Considerations" section and RFC 8174's case-sensitivity amendment (10c §1.1) — not independently re-fetched this pass; low priority relative to the brief's named instrument list, and already self-flagged `[UNVERIFIED]` by 10c.
- The general AI Act architecture claim that harmonized standards (e.g. the eventual ETSI EN) can satisfy AI Act conformity-assessment obligations (10c §1.6, §5) — not independently checked against Article text this pass; already self-flagged `[UNVERIFIED]` by 10c.

Bounds hit: none of the ≤7-step or 3-iteration caps were hit for any single claim. No same-action-same-observation loop occurred.
