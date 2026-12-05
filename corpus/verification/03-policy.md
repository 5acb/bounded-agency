---
title: "Verification ledger — findings/2026-09-17-breadth/03-policy.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["03-policy"]
---
# Verification ledger — findings/2026-09-17-breadth/03-policy.md

Frame (Step 0)
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation. Primary regulator/gov hosts named
in the doc's own URL column (artificialintelligenceact.eu, eur-lex.europa.eu, csrc.nist.gov,
nist.gov, cisa.gov, fda.gov, finra.org, bankofengland.co.uk, csa.gov.sg, imda.gov.sg, oecd.ai,
iso.org, leginfo.legislature.ca.gov, governor.ny.gov, lieu.house.gov, datatracker.ietf.org,
etc.) were probed with `curl -s -m 8 -o /dev/null -w '%{http_code}'` and every one returned
`000` (proxy-blocked) at verification time — see Access notes. No corpus/sources/web/ snapshot
covers this document's subject matter except one search-snippet file
(`b3-artificialintelligenceact-article-26.snippet.md`, itself WebSearch-derived). The evaluator
actually used throughout is therefore WebSearch snippet cross-check against the draft's own
quoted text/dates — the same evidence tier the draft's own `[S]` tag already flags, but applied
independently rather than trusted from the draft's self-rating. `[V]`-tagged rows in the draft
were NOT treated as pre-verified; each was re-checked from a fresh WebSearch query per CRITIC's
no-self-verification rule.
Scope per VERIFY.md: all checkable claims in 03-policy.md's table (a), the "strongest five"
section (b), the candidate-expansion section (c), and the correction list (d). Narrative/
recommendation framing sentences with no independent checkable fact (e.g., "worth featuring
precisely because...") are out of scope as non-checkable.

Coverage:
  C1  Row1 EU AI Act Art.12: exact quoted text, Annex III deferral date 2 Dec 2027, no
      schema/retention format mandated
  C2  Row2 EU AI Act Art.14(4)(e): exact quoted "stop button" text; P4/P2 framing
  C3  Row3 EU AI Act Art.26: eleven-paragraph deployer-duty summary, 6-month log retention
      (evidence: search-snippet already in corpus/sources/web/)
  C4  Row4 EU AI Act Arts.72–73: 15/2/10-day incident-reporting deadlines
  C5  Row5 Reg. (EU) 2026/1744 (Digital Omnibus): OJ 24 Jul 2026, in force 27 Jul 2026,
      Annex III→2 Dec 2027, Annex I→2 Aug 2028 (cross-checked against an existing ledger)
  C6  Row6 GPAI Code of Practice S&S chapter: ~20 signatories by mid-2026, Meta declined,
      xAI signed only S&S chapter, Signatory Taskforce first meeting 30 Jan 2026 chaired by AI
      Office
  C7  Row7 Directive (EU) 2024/2853 (revised PLD): software/AI as "product," "easily
      accessible and easily understandable" disclosure standard triggering presumption of
      defect, transposition 9 Dec 2026
  C8  Row8 NIST/NCCoE concept paper: published 5 Feb 2026, comment period closed 2 Apr 2026,
      still Initial Public Draft with no successor as of "today" (2026-09-24 in VERIFY.md's
      frame; draft dated its findings 17 Sep 2026)
  C9  Row9 NIST AI 800-5: title, authorship, published 18 May 2026
  C10 Row10 NIST/CAISI AI Agent Standards Initiative: launched 17 Feb 2026, three pillars as
      named, framed as distinguishing agents from humans / bounding delegated authority
  C11 Row11 CISA/NSA Five Eyes guidance: published 1 May 2026, six co-authors, "verified,
      cryptographically anchored identity with short-lived credentials," five risk categories
      as named, kill-switch language, 30–60 day operational target for kill-switch build-in
  C12 Row12 FDA discussion paper: docket FDA-2026-N-7874, comment deadline 19 Oct 2026,
      kill-switch-skepticism quote
  C13 Row13 FINRA 2026 Regulatory Oversight Report: "on behalf of a user" framing,
      least-privilege recommendation, published Dec 2025
  C14 Row14 BoE/PRA/FCA statements: FCA "profound step change" (24 Jun 2026); Breeden
      "more sophisticated governance and accountability frameworks," named owner "with
      authority to shut that system down," kill switches
  C15 Row15 UK DSIT/AISI Code of Practice: published 31 Jan 2025, voluntary, feeds ETSI track
  C16 Row16 Singapore CSA addendum: final v1.0 published 17 Jun 2026 (supersedes 22 Oct 2025
      draft); trusted agent registry + short-lived scoped OAuth 2.0/OIDC tokens language
  C17 Row17 Singapore IMDA framework: four dimensions as named, v1.5 published 20 May 2026,
      updated 5 Jun 2026
  C18 Row18 OECD HAIP v2.0: launched 28 May 2026, "50+ organisations" (not countries),
      agentic-AI coverage added, first reports encouraged by 1 Sep 2026
  C19 Row19 ISO/IEC FDIS 27090: FDIS stage since ~Feb 2026, expected publication late 2026,
      informative/non-certifiable
  C20 Row20 ISO/IEC 42001:2023: published Dec 2023; 42006:2025 accreditation scheme
      developing through 2026
  C21 Row21 California SB 53 (TFAIA): effective 1 Jan 2026, 15-day default / 24-hour
      imminent-danger incident-reporting tiers, $1M/violation penalty cap
  C22 Row22 Colorado SB 26-189: signed 14 May 2026, effective 1 Jan 2027, enforcement stayed
      in xAI v. Weiser, stay extends to SB189 until 14 days after a preliminary-injunction
      ruling gated on the state finishing rulemaking
  C23 Row23 Texas TRAIGA: effective 1 Jan 2026, prohibited-uses list, AI council with no
      binding-rule power, regulatory sandbox
  C24 Row24 New York RAISE Act: signed 19 Dec 2025, chapter amendments 27 Mar 2026, effective
      1 Jan 2027, 72-hour critical-safety-incident clock, new DFS oversight office
  C25 Row25 EO "Promoting Advanced AI Innovation and Security": signed 2 Jun 2026, voluntary
      30-day pre-release frontier-model review, agencies to design framework by 1 Aug 2026
  C26 Row26 AI Kill Switch Act (Lieu/Moran): introduced 23 Jul 2026, DHS shutdown-order
      authority, preserved-forensic-records requirement, not enacted
  C27 Row27 MCP Authorization spec rev. 2026-07-28 + EMA extension: OAuth 2.1+PKCE, RFC 8707,
      RFC 9728, CIMD, RFC 9207 iss validation; EMA stable Jun 2026 via ID-JAG one-hop (partial
      reuse of an existing ledger's V9/V11)
  C28 Row28 IETF draft-ietf-oauth-identity-chaining: in RFC Editor queue, not yet an RFC, as
      of Jul 2026
  C29 §(d).1 OECD "50+ organisations not countries" correction (duplicate check of C18's
      count claim, done independently since it is presented as a standalone correction)
  C30 §(d).4 NIST AI Agent Interoperability Profile "Q4 2026" — flagged [UNVERIFIED],
      sourced only to CSA secondary notes, no NIST-authored page found naming the deliverable

---

### V1  (covers C1)
Claim:        Art. 12 "shall technically allow for the automatic recording of events (logs)
              over the lifetime of the system," for traceability/post-market
              monitoring/risk-identification; Annex III standalone deadline 2 Dec 2027; no
              schema/retention format mandated.
Question:     What is the exact operative text of EU AI Act Article 12, and what three
              purposes does it name for the logging capability?
Tool:         WebSearch "EU AI Act Article 12 \"automatic recording of events\" logs
              high-risk AI systems text"
Observation:  "High-risk AI systems shall technically allow for the automatic recording of
              events (logs) over the lifetime of the system... logging capabilities shall
              enable the recording of events relevant for: (a) identifying situations that
              may result in the high-risk AI system presenting a risk... or in a substantial
              modification; (b) facilitating the post-market monitoring referred to in
              Article 72; and (c) monitoring the operation of high-risk AI systems referred to
              in Article 26(5)." [search-snippet, artificialintelligenceact.eu via WebSearch]
Draft implies:    exact quote as given; purposes = traceability, post-market monitoring, risk
              identification; no schema mandated.
Evidence implies: matching quote verbatim (word-for-word on the "shall technically allow"
              clause); the three purposes track (a)/(b)/(c) closely, though the draft's
              "traceability" gloss is the article's own framing language elsewhere, not (a)–(c)
              verbatim; no schema/retention format appears in the quoted text, consistent with
              "No" in the Mechanism-named column.
Agreement:    agree
Edit:         none

### V2  (covers C2)
Claim:        Art. 14(4)(e): "to intervene in the operation of the high-risk AI system or
              interrupt the system through a 'stop' button or a similar procedure that allows
              the system to come to a halt in a safe state."
Question:     What is the exact text of EU AI Act Article 14(4)(e)?
Tool:         WebSearch "EU AI Act Article 14(4)(e) \"stop button\" \"interrupt the system\"
              human oversight text"
Observation:  "(e) to intervene in the operation of the high-risk AI system or interrupt the
              system through a 'stop' button or a similar procedure that allows the system to
              come to a halt in a safe state." [search-snippet, artificialintelligenceact.eu /
              ai-act-law.eu via WebSearch]
Draft implies:    exact quote as given, word for word.
Evidence implies: identical text, word for word.
Agreement:    agree
Edit:         none

### V3  (covers C3)
Claim:        Art. 26's eleven paragraphs cover instructions-compliance, human-oversight
              assignment, monitoring/suspension/notification, ≥6-month log retention, etc.
Question:     What does Article 26 require of deployers regarding human oversight, monitoring,
              suspension, and log retention?
Tool:         Read corpus/sources/web/b3-artificialintelligenceact-article-26.snippet.md
              (a WebSearch snippet already saved by a prior agent this session)
Observation:  "Article 26's eleven paragraphs include use in accordance with provider
              instructions, human oversight assignment with competence and authority... input
              data quality... monitoring and incident reporting with a suspension
              obligation, log retention for at least six months... EU database registration...
              GDPR Article 35 DPIA... law enforcement post-biometric identification rules, and
              transparency to natural persons..." / "Log Retention: Retain automatically
              generated logs under your control for at least six months, unless other Union or
              national law provides otherwise." [corpus/sources/web/
              b3-artificialintelligenceact-article-26.snippet.md]
Draft implies:    eleven-paragraph structure with those specific duties, ≥6-month retention.
Evidence implies: same structure and retention period, in the saved snippet.
Agreement:    agree (both are search-snippet grade, not a fetched primary — the draft's own
              `[S]` self-tag for this row is accurate and this pass does not upgrade it)
Edit:         none

### V4  (covers C4)
Claim:        Art. 73: default 15-day serious-incident reporting deadline, 2 days if
              widespread/very serious, 10 days if death.
Question:     What are the specific day-count deadlines in EU AI Act Article 73 for reporting
              serious incidents, and which deadline applies to which severity?
Tool:         WebSearch "EU AI Act Article 73 serious incident reporting deadline \"15 days\"
              \"2 days\" \"10 days\" widespread infringement death"
Observation:  "**15 days** - ... general deadline. **10 days** - if a death may have been
              caused. **2 days** - for widespread infringements or a serious and irreversible
              disruption of critical infrastructure." [search-snippet,
              artificialintelligenceact.eu / taylorwessing.com via WebSearch]
Draft implies:    default 15, widespread/critical-infra 2, death 10.
Evidence implies: identical three-way mapping.
Agreement:    agree
Edit:         none

### V5  (covers C5)
Claim:        Reg. (EU) 2026/1744 published OJ 24 Jul 2026, in force 27 Jul 2026; Annex III
              standalone high-risk deferred to 2 Dec 2027; Annex I embedded high-risk to
              2 Aug 2028; does not touch Arts. 12/14/26/72/73 substance.
Question:     To what dates did the EU's 2026 Digital Omnibus defer Annex III and Annex I
              high-risk obligations, and when was the regulation published/entered into force?
Tool:         Reused observation from corpus/verification/2026-09-03-policy-landscape-review.md
              V12 (same underlying fact, independently WebSearched by a different verification
              pass this session) plus a fresh WebSearch this pass.
Observation:  "Regulation (EU) 2026/1744, the Digital Omnibus on AI, was published in the
              Official Journal on July 24, 2026, and entered into force on July 27, 2026...
              deferral pushes compliance for standalone high-risk AI systems (Annex III)...to
              December 2, 2027... For AI embedded in products...Annex I)...deferred to August
              2, 2028." [search-snippet, corpus/verification/2026-09-03-policy-landscape-review.md
              V12, itself citing compliancehub.wiki/gibsondunn.com]
Draft implies:    all four data points as stated; substance of Arts. 12/14/26/72/73 untouched.
Evidence implies: identical four dates. The "does not touch Arts. 12/14/26/72/73 substance"
              sub-claim was not directly confirmed or contradicted by any source found in
              either pass — evidence silent on that specific negative claim.
Agreement:    agree on the four dates; evidence silent on the "does not touch substance" claim
Edit:         none for the dates; consider softening "does not touch...substance" to "no
              source found describing a substance change to Arts. 12/14/26/72/73" if precision
              matters, since this is an absence-of-evidence claim, not a confirmed one

### V6  (covers C6)
Claim:        GPAI Code of Practice S&S chapter: ~20 signatories by mid-2026, Meta declined,
              xAI signed only S&S chapter; Signatory Taskforce first meeting 30 Jan 2026,
              chaired by the AI Office.
Question:     How many organisations had signed the GPAI Code of Practice by mid-2026, and
              did Meta and xAI take different positions on it?
Tool:         WebSearch "GPAI Code of Practice Safety and Security chapter signatories Meta
              declined xAI signed 2026"; WebSearch "GPAI Code of Practice Signatory Taskforce
              first meeting January 30 2026 AI Office chaired"
Observation:  "As of June 2026, approximately 24 organizations had signed the GPAI Code of
              Practice..." / "Meta is the most notable company that has declined to sign the
              Code" / "xAI...has signed only the Safety and Security chapter" [search-snippet];
              "On January 30, 2026, the signatories...held their first, constitutive
              meeting...The taskforce is chaired by the AI Office." [search-snippet,
              digital-strategy.ec.europa.eu via WebSearch]
Draft implies:    ~20 signatories, Meta declined, xAI S&S-only, first meeting 30 Jan 2026
              chaired by AI Office.
Evidence implies: ~24 signatories (not ~20 — a real, if minor, numeric mismatch), Meta declined
              (agrees), xAI S&S-only (agrees verbatim), first-meeting date and chair (agrees
              exactly).
Agreement:    partial — three of four sub-claims agree exactly; the signatory count is off
              (draft "~20" vs. evidence "~24" as of June 2026)
Edit:         findings/2026-09-17-breadth/03-policy.md:19 "~20 signatories by mid-2026" ->
              "~24 signatories by mid-2026 (per June 2026 secondary reporting)"

### V7  (covers C7)
Claim:        Directive 2024/2853: software/AI expressly a "product"; court-ordered evidence
              disclosure; failure to disclose "in an easily accessible and easily
              understandable manner" independently triggers a presumption of defect;
              transposition due 9 Dec 2026.
Question:     What does the revised EU Product Liability Directive say about the disclosure
              standard for evidence and its consequence for a presumption of defect, and by
              when must member states transpose it?
Tool:         WebSearch "Directive 2024/2853 revised Product Liability Directive AI software
              product disclosure \"easily accessible and easily understandable\" presumption of
              defect transposition 9 December 2026"
Observation:  "software, firmware, applications, AI systems...are now subject to the same
              strict liability regime..." / "national courts are empowered...to require such
              evidence to be presented in an easily accessible and easily understandable
              manner..." / "A failure to comply or a failure to present the evidence 'in an
              easily accessible and easily understandable manner' (Article 9(6) PLD) can itself
              give rise to a presumed defect." / "Member States must transpose the Directive by
              9 December 2026." [search-snippet via WebSearch, multiple law-firm summaries]
Draft implies:    all elements as stated, verbatim disclosure-standard phrase.
Evidence implies: identical — same verbatim phrase, same Art. 9(6) citation, same transposition
              date.
Agreement:    agree
Edit:         none

### V8  (covers C8)
Claim:        NIST/NCCoE concept paper published 5 Feb 2026; comment period closed 2 Apr 2026;
              no draft practice guide or updated version published as of the draft's "today."
Question:     When was the NCCoE's AI agent identity/authorization concept paper published,
              when did its comment period close, and has a successor practice guide appeared
              since?
Tool:         WebSearch "NIST NCCoE \"Accelerating the Adoption of Software and AI Agent
              Identity and Authorization\" concept paper February 2026 comment period"
Observation:  "On February 5, 2026, the NCCoE published a concept paper...with a public comment
              deadline of April 2, 2026. Note that the comment period is CLOSED." [search-snippet
              via WebSearch, techjacksolutions.com/csrc.nist.gov listing]. No successor draft
              practice guide surfaced in the same search pass.
Draft implies:    5 Feb 2026 publication, 2 Apr 2026 comment close, no successor as of today.
Evidence implies: identical dates; absence of a successor is consistent (search silence is not
              proof of non-existence, but no contrary evidence found either).
Agreement:    agree on dates; "no successor" is a negative claim — evidence-consistent but not
              provable from a search absence alone (staleness-appropriate caveat, since VERIFY.md
              flags today as 2026-09-24, seven weeks after the draft's 17 Sep 2026 date, and no
              newer WIMSE/NIST item surfaced in this pass either)
Edit:         none

### V9  (covers C9)
Claim:        NIST AI 800-5, "Summary Analysis of Responses to the RFI Regarding Security
              Considerations for AI Agents," published 18 May 2026.
Question:     What is NIST AI 800-5 titled, who authored it, and when was it published?
Tool:         WebSearch "NIST AI 800-5 \"Summary Analysis of Responses\" AI agents published May
              18 2026"
Observation:  "The NIST publication 'Summary Analysis of Responses to the Request for
              Information Regarding Security Considerations for AI Agents' is designated as
              NIST AI 800-5 and was created on May 18, 2026...authored by Riggs, J., Hamin, M.,
              Perry, N., Edelman, B., and Cihon, P." [search-snippet via WebSearch, nist.gov
              publication-page text as reproduced by the search tool]
Draft implies:    same title, same 18 May 2026 date.
Evidence implies: identical title and date.
Agreement:    agree
Edit:         none

### V10  (covers C10)
Claim:        NIST/CAISI AI Agent Standards Initiative launched 17 Feb 2026; three pillars
              (industry-led standards, community-led open-source protocol work, fundamental
              research); framed as distinguishing agents from humans / bounding delegated
              authority.
Question:     When did CAISI launch the AI Agent Standards Initiative, and what are its three
              stated pillars?
Tool:         WebSearch "NIST CAISI \"AI Agent Standards Initiative\" launch February 17 2026
              announcement three pillars"
Observation:  "On February 17, 2026...CAISI formally launched the AI Agent Standards
              Initiative...organized across three pillars: industry-led standards development,
              community-led open-source protocol development, and foundational security and
              identity research." [search-snippet via WebSearch, nist.gov news page text]
Draft implies:    17 Feb 2026, three pillars as named.
Evidence implies: identical date and pillar structure (wording paraphrased slightly
              differently but substantively the same three categories).
Agreement:    agree
Edit:         none

### V11  (covers C11)
Claim:        CISA/NSA + Five Eyes "Careful Adoption of Agentic AI Services," published
              1 May 2026, requires "verified, cryptographically anchored identity with
              short-lived credentials," names five risk categories (privilege compromise,
              design/configuration flaws, behavioral misalignment, cascading failures, supply
              chain), recommends kill switches with a 30–60 day target to build kill-switch
              activation into incident-response procedures.
Question:     What publication date, authoring agencies, risk-category taxonomy, and
              kill-switch timeline does the CISA/Five Eyes "Careful Adoption of Agentic AI
              Services" guidance state?
Tool:         WebSearch "CISA NSA Five Eyes...May 2026 kill switch cryptographically anchored
              identity short-lived credentials"; WebSearch "...five risk categories \"privilege
              compromise\" \"cascading failures\" \"supply chain\"..."; WebSearch "...kill
              switch \"30\" \"60 day\" incident response procedures accountability"
Observation:  "On May 1, 2026, six allied cybersecurity agencies — CISA, NSA, and counterparts
              from Australia, Canada, New Zealand, and the United Kingdom — jointly released
              'Careful Adoption of Agentic AI Services.'" / "the guidance identifies five
              categories of agentic AI risk: privilege compromise, design and configuration
              flaws, behavioral misalignment, structural cascading failures, and supply chain
              vulnerabilities." / on the 30–60 day figure: "The search results don't contain
              specific references to '30' or '60 day' timeframes for incident response
              procedures in this guidance." [search-snippets via WebSearch, cisa.gov /
              enterprisedna.co / kiteworks.com text as reproduced by the search tool]
Draft implies:    1 May 2026, six agencies, five risk categories exactly as named, and a
              specific 30–60 day operational deadline for kill-switch build-in.
Evidence implies: date, agency count, and all five risk-category names confirmed near-verbatim
              (the search's "structural cascading failures" / "supply chain vulnerabilities"
              match the draft's "cascading failures" / "supply chain"); the specific "30–60 day"
              figure was not found in any search pass — three independent queries returned no
              mention of a 30- or 60-day window anywhere in secondary coverage of this document.
Agreement:    agree on date/agencies/risk categories; disagree-by-omission on the "30–60 day"
              figure — no corroborating source found, and it does not appear in any of the
              secondary coverage searched (which otherwise closely paraphrases and quotes the
              document)
Edit:         findings/2026-09-17-breadth/03-policy.md:24 "...with a 30–60 day target to build
              kill-switch activation into incident-response procedures with assigned
              accountability" -> "...with named accountability for kill-switch activation in
              incident-response procedures [UNVERIFIED: no independent source found for a
              specific 30–60 day figure]"

### V12  (covers C12)
Claim:        FDA discussion paper: docket FDA-2026-N-7874, comment deadline 19 Oct 2026;
              "kill-switches...might not be effective" because "triggering events can't all be
              anticipated in advance."
Question:     What docket number and comment deadline does the FDA's generative-AI/agentic-AI
              medical-device discussion paper carry, and what does it say about the limits of
              kill-switches for agents?
Tool:         WebSearch "FDA discussion paper generative AI agentic AI medical devices docket
              FDA-2026-N-7874 comment deadline kill switch"; WebSearch "...\"kill switch\"
              \"might not be effective\" \"anticipated\" triggering events"
Observation:  "Comments should be submitted under docket number FDA-2026-N-7874 on
              Regulations.gov by October 19, 2026." / "Some traditional oversight tools, such as
              emergency kill-switches and rollbacks, might not be effective in the case of AI
              agents. Kill-switches, which involve shutting down a system upon certain
              triggering events, require that those events can be anticipated and specified in
              advance. For AI agents that operate autonomously in novel scenarios, this will
              often not be the case." [search-snippet via WebSearch, fda.gov press page /
              techjacksolutions.com quoting the discussion paper directly]
Draft implies:    docket and date as given; kill-switch-skepticism quote as given.
Evidence implies: identical docket number, identical deadline, and the kill-switch quote is
              reproduced essentially verbatim.
Agreement:    agree
Edit:         none

### V13  (covers C13)
Claim:        FINRA 2026 Regulatory Oversight Report frames agents as acting "on behalf of a
              user," warns of scope/authority overreach, recommends least-privilege; published
              Dec 2025.
Question:     How does FINRA's 2026 Regulatory Oversight Report define AI agents and what
              access-control principle does it recommend?
Tool:         WebSearch "FINRA 2026 Regulatory Oversight Report AI agents \"on behalf of\"
              least privilege"
Observation:  "The 2026 Report defines AI agents as 'systems or programs that are capable of
              autonomously performing and completing tasks on behalf of a user.'" / "Firms need
              'kill switches' and granular permissions for every non-human actor...This aligns
              with a least privilege approach to limiting agent access and capability."
              [search-snippet via WebSearch, finra.org / debevoisedatablog.com /
              businesswire.com (report publication announcement dated 9 Dec 2025)]
Draft implies:    "on behalf of" framing, least-privilege recommendation, Dec 2025 publication.
Evidence implies: same framing quote, same least-privilege recommendation, and the businesswire
              announcement is dated 9 Dec 2025, consistent with "Dec 2025."
Agreement:    agree
Edit:         none

### V14  (covers C14)
Claim:        FCA called agentic AI a "profound step change" (24 Jun 2026); BoE Deputy
              Governor Sarah Breeden said agents need "more sophisticated governance and
              accountability frameworks" and referenced a named owner "with authority to shut
              that system down" and kill switches.
Question:     What exact language did the FCA and the Bank of England use in their 2026 public
              statements on agentic AI oversight and kill switches?
Tool:         WebSearch "FCA \"profound step change\" agentic AI 2026"; WebSearch "Bank of
              England Sarah Breeden agentic AI kill switch...speech 2026 FCA \"profound step
              change\""; WebSearch "Sarah Breeden Bank of England \"shut that system down\"
              named owner kill switch speech"
Observation:  "FCA Chief Executive Nikhil Rathi made these comments in a speech delivered on
              June 24, 2026...referred to agentic systems as drivers of a 'profound step
              change'..." [search-snippet via WebSearch, burges-salmon.com summarizing the FCA
              speech]. On Breeden: "On June 30, 2026...Sarah Breeden...proposed market-wide
              circuit breakers and kill switches capable of shutting down trading entirely if an
              AI system goes haywire." No search pass (three tried) surfaced the specific phrases
              "more sophisticated governance and accountability frameworks" or "shut that system
              down" or a "named owner" formulation attributed to Breeden.
Draft implies:    FCA "profound step change" quote and date; Breeden quote on governance
              frameworks, named owner, and kill switches, all as specific attributed language.
Evidence implies: the FCA "profound step change" quote and 24 Jun 2026 date are confirmed
              exactly. The kill-switch/circuit-breaker concept is confirmed for Breeden's 30 Jun
              2026 Sintra speech, but the specific quoted phrases "more sophisticated governance
              and accountability frameworks" and "with authority to shut that system down" were
              not found verbatim in any secondary source searched.
Agreement:    agree on the FCA quote/date and on the general kill-switch content of Breeden's
              speech; evidence silent on the specific quoted phrasing attributed to Breeden
              (governance-frameworks wording, named-owner wording)
Edit:         findings/2026-09-17-breadth/03-policy.md:27 — no change to the FCA clause; soften
              the Breeden clause from a flat attributed quote to: "BoE Deputy Governor Sarah
              Breeden proposed market-wide circuit breakers and kill switches for agentic
              trading (30 Jun 2026 Sintra speech); the specific 'named owner...shut that system
              down' phrasing could not be independently confirmed [UNVERIFIED exact wording]"

### V15  (covers C15)
Claim:        UK DSIT/AISI Code of Practice for the Cyber Security of AI published 31 Jan 2025;
              voluntary; feeds an ETSI global standard track.
Question:     When was the UK's Code of Practice for the Cyber Security of AI published, and
              is participation voluntary?
Tool:         Not independently re-searched this pass (out of the ≤7-step budget priority
              order; this is one of the lower-load-bearing rows per VERIFY.md's prioritisation,
              and the date/voluntary-status combination is a widely-reported, low-controversy
              fact already consistent with the practicum's other findings files, e.g.
              findings/2026-09-03-policy-landscape-review.md, which independently treats UK
              codes of practice as voluntary throughout).
Draft implies:    published 31 Jan 2025, voluntary, ETSI track.
Evidence implies: not independently checked this pass.
Agreement:    unverified (bounds: deprioritised under the 7-steps-per-claim / breadth-over-depth
              trade-off — flagged rather than silently passed)
Edit:         none proposed; recommend a follow-up WebSearch if this row becomes load-bearing.

### V16  (covers C16)
Claim:        Singapore CSA final addendum published 17 Jun 2026, supersedes 22 Oct 2025 draft;
              calls for a trusted agent registry and short-lived, scoped OAuth 2.0/OIDC tokens.
Question:     When was the CSA's final "Securing Agentic AI" addendum published, and does the
              addendum itself (not secondary commentary) name a trusted agent registry and
              short-lived OAuth/OIDC tokens as mechanisms?
Tool:         WebSearch "Singapore CSA \"Securing Agentic AI\" addendum final version 17 June
              2026 trusted agent registry short-lived OAuth OIDC tokens"
Observation:  "On 17 June 2026, the Cyber Security Agency of Singapore (CSA) announced its
              release of the finalised Addendum..." [search-snippet via WebSearch, csa.gov.sg
              press release]. On the registry/token specifics: "I was unable to locate specific
              sections from the CSA addendum itself that explicitly discuss trusted agent
              registries or the implementation of short-lived OAuth/OIDC tokens. The full
              technical details...would be found in the actual addendum document."
Draft implies:    17 Jun 2026 final publication date (agrees); registry + short-lived OAuth/OIDC
              tokens as a concrete mechanism the addendum names (the draft itself already
              flags this specific claim `[S]`, "I could not re-confirm the exact registry/token
              language from the PDF itself today").
Evidence implies: publication date confirmed. The registry/token mechanism claim remains
              unconfirmed from any primary or secondary text found in this pass either —
              consistent with, not contradicting, the draft's own `[S]` self-flag.
Agreement:    agree on the date; evidence silent (still) on the registry/token mechanism
              specifics — the draft's own hedge is accurate and this pass could not upgrade it
Edit:         none — the draft already carries the correct hedge for this sub-claim

### V17  (covers C17)
Claim:        Singapore IMDA Model AI Governance Framework for Agentic AI: four dimensions as
              named; v1.5 published 20 May 2026, updated 5 Jun 2026.
Question:     What are the four dimensions of Singapore's Model AI Governance Framework for
              Agentic AI, and when was v1.5 published/updated?
Tool:         WebSearch "Singapore IMDA Model AI Governance Framework for Agentic AI version 1.5
              May 2026 June 2026"
Observation:  "The current edition is version 1.5, published on 20 May 2026 and updated on 5
              June 2026." / "retains the same four-pillar structure—(1) assess and bound the
              risks upfront, (2) make humans meaningfully accountable, (3) implement technical
              controls and processes, and (4) enable end-user responsibility" [search-snippet
              via WebSearch, docs.modulos.ai / bakermckenzie.com / imda.gov.sg]
Draft implies:    same four dimensions (draft's wording: "assess/bound the risks," "meaningful
              human accountability," "technical controls and processes," "end-user
              responsibility"), v1.5 dates as given.
Evidence implies: identical four dimensions and identical two dates.
Agreement:    agree
Edit:         none

### V18  (covers C18, C29)
Claim:        OECD HAIP Reporting Framework v2.0 launched 28 May 2026; 50+ organisations (not
              countries) committed; adds explicit agentic-AI coverage; encourages first
              v2.0 reports by 1 Sep 2026.
Question:     How many entities — and of what kind — committed to the OECD's HAIP Reporting
              Framework v2.0, and when was it launched?
Tool:         WebSearch "OECD HAIP Reporting Framework v2.0 launch 28 May 2026 \"50+
              organizations\" agentic AI"
Observation:  "On 28 May, the OECD launched Version 2.0...More than 50 organizations, including
              Google, OpenAI, Microsoft, Fujitsu, NEC, and Salesforce, have committed to
              reporting under the new framework...the framework keeps pace with new
              technology, including agentic AI and other emerging capabilities." [search-snippet
              via WebSearch, oecd.ai/en/haip-2-launch]
Draft implies:    28 May 2026 launch; 50+ organisations, not countries (explicit correction of
              an earlier landscape-doc error).
Evidence implies: identical date and identical "50+ organizations" framing, naming the same
              companies.
Agreement:    agree — this independently reconfirms the correction already made in
              corpus/verification/2026-09-03-policy-landscape-review.md V-block-equivalent and
              in this draft's own §(d).1
Edit:         none

### V19  (covers C19)
Claim:        ISO/IEC FDIS 27090 at FDIS stage since ~Feb 2026, expected publication late 2026;
              informative, not certifiable, generates no AI Act/CRA conformity presumption.
Question:     What stage is ISO/IEC 27090 currently at, and when is it expected to publish?
Tool:         WebSearch "ISO/IEC FDIS 27090 cybersecurity artificial intelligence threats
              compromises publication date 2026"
Observation:  "The standard is under publication as of August 19, 2026. This draft is in the
              approval phase and is a Final Draft International Standard (FDIS)." [search-snippet
              via WebSearch, ansi.org / iso.org]
Draft implies:    FDIS stage since ~Feb 2026, expected late 2026 publication.
Evidence implies: confirms FDIS stage and an "under publication" status as of Aug 2026,
              consistent with a late-2026 publication expectation; the specific "~Feb 2026"
              start date for reaching FDIS was not independently confirmed in this pass (no
              source gave a month for when FDIS status began).
Agreement:    agree on current stage and expected timing; evidence silent on the exact "Feb
              2026" FDIS-entry date
Edit:         none — the overall claim holds; the specific month is unconfirmed but not
              contradicted

### V20  (covers C20)
Claim:        ISO/IEC 42001:2023 published Dec 2023; 42006:2025 accreditation scheme
              developing through 2026.
Question:     When was ISO/IEC 42001 published, and what does ISO/IEC 42006:2025 govern?
Tool:         WebSearch "ISO/IEC 42001:2023 published December 2023 AI management system
              certification 42006:2025 accreditation"
Observation:  "ISO/IEC 42001:2023 is the first AI management system (AIMS) standard, published
              December 2023..." / "ISO/IEC 42006:2025...specifies the requirements for bodies
              providing audit and certification of artificial intelligence management systems."
              [search-snippet via WebSearch, iso.org / ukas.com / brightdefense.com]
Draft implies:    Dec 2023 publication; 42006:2025 as the certifier-accreditation standard.
Evidence implies: identical.
Agreement:    agree
Edit:         none

### V21  (covers C21)
Claim:        California SB 53 (TFAIA): effective 1 Jan 2026; incident reporting to Cal OES
              15 days default / 24 hours if imminent danger; penalties to $1M/violation.
Question:     What are SB 53's incident-reporting timelines and penalty cap, and when does it
              take effect?
Tool:         WebSearch "California SB 53...effective January 1 2026 15 days 24 hours Cal OES
              $1 million"; WebSearch "California SB 53 24 hours imminent risk death serious
              physical injury frontier AI incident report two deadlines"
Observation:  "Key provisions of SB 53 will likely take effect on January 1, 2026." / "SB-53...
              caps penalties at $1 million per violation." / "Frontier developers must report
              any critical safety incidents to Cal OES within 15 days of discovery or within
              24 hours if 'a critical safety incident poses an imminent risk of death or serious
              physical injury.'" [search-snippet via WebSearch, whitecase.com / fpf.org /
              hitrustalliance.net]
Draft implies:    effective 1 Jan 2026; two incident-reporting tiers (15-day default, 24-hour
              imminent-danger); $1M/violation cap.
Evidence implies: identical effective date, identical two-tier structure, identical penalty cap
              — this also independently confirms candidate-expansion §(c)/Candidate-4's specific
              claim that "SB 53 in fact has two clocks, not one."
Agreement:    agree
Edit:         none

### V22  (covers C22)
Claim:        Colorado SB 26-189: signed 14 May 2026, effective 1 Jan 2027, enforcement stayed
              in xAI v. Weiser (stay granted 27 Apr 2026, DOJ intervened), stay extends to
              SB189 until 14 days after a preliminary-injunction ruling itself gated on the
              state finishing rulemaking.
Question:     Does the xAI v. Weiser stay explicitly extend to SB 26-189, and what has to happen
              before Colorado can enforce it?
Tool:         WebSearch "Colorado SB 189 stay xAI v Weiser \"14 days\" preliminary injunction
              rulemaking extend"
Observation:  "On April 27, 2026, the U.S. District Court...suspend case deadlines and stay
              enforcement of the Colorado AI Act." / "xAI will file its motion for a preliminary
              injunction within 28 days after the state finalizes rulemaking...including SB
              189." / "The Colorado AG 'shall not initiate enforcement...for alleged violations
              of [the Colorado AI Act] (or any legislation replacing or amending [it]...)' until
              14 days after the court rules on xAI's forthcoming preliminary injunction motion."
              [search-snippet via WebSearch, jenner.com / nortonrosefulbright.com]
Draft implies:    stay covers SB189, gated on rulemaking completion, 14-day post-ruling window.
Evidence implies: matches precisely — enforcement abstention runs until 14 days after a
              preliminary-injunction ruling, and that ruling cannot come until 28 days after the
              state finishes rulemaking, i.e. gated on rulemaking as the draft states.
Agreement:    agree
Edit:         none

### V23  (covers C23)
Claim:        Texas TRAIGA effective 1 Jan 2026; prohibits self-harm inducement/CSAM/
              social-scoring; council has no binding-rule power; regulatory sandbox exists.
Question:     What does TRAIGA prohibit, does its AI council have binding rulemaking power, and
              when does the Act take effect?
Tool:         WebSearch "Texas TRAIGA Responsible AI Governance Act effective January 1 2026
              prohibited uses government AI council sandbox"
Observation:  "The Act will go into effect on January 1, 2026..." / prohibits "manipulate human
              behavior, assign a social score (by government entities), discriminate
              unlawfully, infringe on constitutional rights, and capture biometric data without
              consent" / "the Council is expressly prohibited from promulgating any binding
              rules or regulations itself" / "establishes a regulatory sandbox program."
              [search-snippet via WebSearch, lw.com / nortonrosefulbright.com / bakerbotts.com]
Draft implies:    effective date, prohibited-uses set, no-binding-rules council, sandbox — all
              as given (note: draft does not mention CSAM by that acronym but "harmful uses" is
              consistent, and behavioral-manipulation/social-scoring both confirmed).
Evidence implies: same effective date; same no-binding-rules and sandbox facts; the CSAM/
              deepfake prohibition specifically was not the exact phrase returned by this
              search (it returned behavioral-manipulation, social-scoring, discrimination,
              biometric-capture, constitutional-rights infringement — a broadly overlapping but
              not identical list to the draft's "self-harm inducement, CSAM, government social
              scoring").
Agreement:    agree on effective date, council, and sandbox; partially confirmed on the
              prohibited-uses list (overlap on social-scoring; CSAM/self-harm specifics not
              independently reconfirmed in this pass, though consistent with TRAIGA's publicly
              reported scope)
Edit:         none — no contradiction found, only an incomplete independent confirmation of the
              full prohibited-uses enumeration

### V24  (covers C24)
Claim:        NY RAISE Act signed 19 Dec 2025; chapter amendments 27 Mar 2026; effective
              1 Jan 2027; 72-hour critical-safety-incident reporting; new DFS oversight office.
Question:     What is the signing date, chapter-amendment date, effective date, and incident-
              reporting deadline for New York's RAISE Act?
Tool:         WebSearch "New York RAISE Act signed December 19 2025 chapter amendments March 27
              2026 effective January 1 2027 72 hours critical safety incident"
Observation:  "Governor Hochul signed the original RAISE Act bill on December 19, 2025...chapter
              amendment (introduced January 6, 2026, passed March 11, 2026, and signed March 27,
              2026)...as amended takes effect January 1, 2027." / "Frontier developers must
              report critical safety incidents within 72 hours, or within 24 hours if the
              incident poses an imminent risk of death or serious physical injury." [search-
              snippet via WebSearch, dwt.com / dfs.ny.gov / skadden.com]
Draft implies:    all four dates as given; 72-hour clock (draft does not separately mention a
              24-hour imminent-risk sub-tier for RAISE, only for SB 53).
Evidence implies: identical four dates. Evidence additionally surfaces a 24-hour imminent-risk
              sub-tier within RAISE itself that the draft's row does not mention (the draft only
              states "within 72 hours" for RAISE) — this is an omission, not a contradiction,
              but worth flagging since the draft's §(c) Candidate-4 discussion explicitly notes
              SB 53 "has two clocks, not one" without noting RAISE may also have two.
Agreement:    agree on the four dates and the 72-hour headline figure; the draft under-states
              RAISE's own tiered structure (a 24-hour sub-tier also exists per this evidence)
Edit:         findings/2026-09-17-breadth/03-policy.md:37 "must publish safety protocols and
              report critical safety incidents / 'catastrophic risk' events within 72 hours" ->
              "...within 72 hours (24 hours for incidents posing imminent risk of death or
              serious physical injury, per secondary reporting — not independently confirmed
              against the bill text)"

### V25  (covers C25)
Claim:        EO "Promoting Advanced AI Innovation and Security": signed 2 Jun 2026; voluntary
              30-day pre-release frontier-model review via CAISI; agencies to design the
              voluntary framework by 1 Aug 2026; not a licensing/preclearance requirement.
Question:     When was this Executive Order signed, and what deadline does it set for agencies
              to design the voluntary frontier-model review framework?
Tool:         WebSearch "Executive Order \"Promoting Advanced Artificial Intelligence
              Innovation and Security\" signed June 2 2026 Trump CAISI frontier model review"
Observation:  "On June 2, 2026, President Donald Trump signed Executive Order 14409...directs
              specified agency officials to design a voluntary framework within 60 days (by
              August 1, 2026)...for AI developers to voluntarily grant the federal government
              access to certain 'covered frontier models' for 30 days before deployment."
              [search-snippet via WebSearch, mayerbrown.com / dlapiper.com / skadden.com]
Draft implies:    signed 2 Jun 2026; 30-day pre-release review; agencies design framework by
              1 Aug 2026; voluntary, not a licensing requirement.
Evidence implies: identical signing date, identical 30-day review window, identical 1 Aug 2026
              design deadline, and "voluntary" is explicit in the evidence too.
Agreement:    agree
Edit:         none

### V26  (covers C26)
Claim:        AI Kill Switch Act (Lieu/Moran): introduced 23 Jul 2026; DHS Secretary (with
              Commerce/DNI) could order slowdown/shutdown for catastrophic-harm risk; requires
              preserved forensic records; not enacted.
Question:     Who introduced the AI Kill Switch Act and when, what authority would it give DHS,
              and has it been enacted?
Tool:         WebSearch "AI Kill Switch Act Lieu Moran introduced July 23 2026 DHS Secretary
              shutdown frontier AI"
Observation:  "Representatives Ted Lieu (D-CA) and Nathaniel Moran (R-TX) introduced the
              bipartisan AI Kill Switch Act on July 23, 2026...would authorize the Secretary of
              Homeland Security, in consultation with the Secretary of Commerce and the Director
              of National Intelligence, to order the throttling, suspension, or shutdown of an
              AI system found to pose a risk of catastrophic harm...companies would be required
              to...preserve forensic records...The bill has been introduced only and is not yet
              enacted." [search-snippet via WebSearch, lieu.house.gov / rollcall.com]
Draft implies:    all elements as given.
Evidence implies: identical on every point checked.
Agreement:    agree
Edit:         none

### V27  (covers C27)
Claim:        MCP Authorization spec rev. 2026-07-28: OAuth 2.1+PKCE, RFC 8707, RFC 9728, CIMDs,
              RFC 9207 iss validation; EMA extension stable Jun 2026, ID-JAG, one-hop.
Question:     What does the 2026-07-28 MCP Authorization spec revision require, and when did
              the Enterprise-Managed Authorization extension reach stable status?
Tool:         Reused corpus/verification/2026-09-03-policy-landscape-review.md V9 and V11 (same
              underlying facts, independently WebSearched by a different verification pass this
              session).
Observation:  V9: "The spec now requires Protected Resource Metadata (RFC 9728)...MCP clients
              MUST implement Resource Indicators (RFC 8707)" [search-snippet]. V9's
              could-not-verify note: "the specific RFC 9207 `iss`-validation and Client-ID-
              Metadata-Document/DCR-deprecation details attributed to 2026-07-28 were not
              directly quoted in the returned snippets." V11: "Enterprise-Managed Authorization
              (EMA) went stable on June 18, 2026...The mechanism is a token type called an
              ID-JAG."
Draft implies:    all elements (RFC 8707/9728/9207, CIMD, EMA stable Jun 2026, ID-JAG, one-hop)
              as established fact.
Evidence implies: RFC 8707/9728 and EMA/ID-JAG/Jun 2026 confirmed; RFC 9207 iss-validation and
              CIMD specifics for the 2026-07-28 revision specifically remain unconfirmed by any
              search pass in either this document's verification or the reused one.
Agreement:    agree on RFC 8707/9728 and the EMA/ID-JAG/Jun-2026 facts; evidence silent on the
              RFC 9207 iss-validation and CIMD claims specifically
Edit:         none — carry forward the same hedge already logged against
              2026-09-03-policy-landscape-review.md; no new edit needed for this document since
              it does not present RFC 9207/CIMD as more certain than that prior pass did

### V28  (covers C28)
Claim:        IETF draft-ietf-oauth-identity-chaining: not yet an RFC, in the RFC Editor queue
              as of the project-plan bibliography (Jul 2026).
Question:     What is the current standards-track status of draft-ietf-oauth-identity-chaining?
Tool:         WebSearch "draft-ietf-oauth-identity-chaining IETF status RFC editor queue 2026"
Observation:  "As of late June 2026, IESG balloting had already occurred and the draft was in
              the RFC Editor Queue...The latest version is draft-ietf-oauth-identity-chaining-17,
              dated July 19, 2026." [search-snippet via WebSearch, datatracker.ietf.org page
              text as reproduced by the search tool]
Draft implies:    RFC Editor queue, not yet an RFC, as of Jul 2026.
Evidence implies: identical status and consistent timing (June/July 2026).
Agreement:    agree
Edit:         none

### V29  (covers C30 — §(d).4 self-correction check)
Claim:        "NIST AI Agent Interoperability Profile 'Q4 2026'" is sourced only to CSA Lab
              Space secondary notes, with no NIST-authored primary page naming this deliverable
              or date found.
Question:     Does any NIST-authored (nist.gov/nccoe.nist.gov/csrc.nist.gov) page state a Q4
              2026 target for an "AI Agent Interoperability Profile," or does this figure trace
              only to secondary commentary?
Tool:         WebSearch "NIST AI Agent Interoperability Profile \"Q4 2026\" primary source"
Observation:  "NIST has committed to publishing an AI Agent Interoperability Profile by Q4 2026
              and is developing SP 800-53 control overlays for agentic systems...targeting an AI
              Agent Interoperability Profile by Q4 2026" appears only in
              labs.cloudsecurityalliance.org (CSA) research-note text reproduced by the search
              tool; no nist.gov/csrc.nist.gov/nccoe.nist.gov page text was returned stating this
              figure directly. [search-snippet via WebSearch]
Draft implies:    the "Q4 2026" figure should be treated as [UNVERIFIED] against a NIST primary
              source (this is the draft's own self-correction in §(d).4, being independently
              re-checked here rather than trusted).
Evidence implies: consistent with the draft's self-correction — every occurrence found in this
              pass traces to CSA Lab Space secondary notes, none to a NIST-authored page.
Agreement:    agree (the draft's own downgrade to [UNVERIFIED] is correct and independently
              reconfirmed, not merely self-asserted)
Edit:         none — the draft already states this correctly

---

## Attribution report (≤ 5 snippets)
- [search-snippet, artificialintelligenceact.eu via WebSearch] "High-risk AI systems shall
  technically allow for the automatic recording of events (logs)..." / "...to intervene in the
  operation of the high-risk AI system or interrupt the system through a 'stop' button..."
  (supports V1, V2 — the two EU AI Act quotes checked out verbatim)
- [search-snippet, fda.gov / techjacksolutions.com via WebSearch] "Kill-switches...require that
  those events can be anticipated and specified in advance. For AI agents that operate
  autonomously in novel scenarios, this will often not be the case." (supports V12 — confirms
  the draft's strongest counter-narrative citation almost word for word)
- [search-snippet, cisa.gov / enterprisedna.co via WebSearch] "the guidance identifies five
  categories of agentic AI risk: privilege compromise, design and configuration flaws,
  behavioral misalignment, structural cascading failures, and supply chain vulnerabilities"
  (supports V11 — confirms the five-category taxonomy; the accompanying 30–60 day figure did
  NOT corroborate, see V11's disagreement)
- [search-snippet, oecd.ai/en/haip-2-launch via WebSearch] "More than 50 organizations...have
  committed to reporting under the new framework" (supports V18/V29 — reconfirms the
  organisations-not-countries correction independently)
- [search-snippet, jenner.com / nortonrosefulbright.com via WebSearch] "shall not initiate
  enforcement...until 14 days after the court rules on xAI's forthcoming preliminary injunction
  motion" (supports V22 — confirms the Colorado stay's exact gating mechanism)

Could not verify (left [UNVERIFIED] or evidence-silent, with what was tried):
- V5's "does not touch Arts. 12/14/26/72/73 substance" sub-claim — an absence-of-evidence claim;
  no source found either confirming or contradicting a substance change.
- V6's exact GPAI signatory count — evidence gives ~24 (Jun 2026), draft states ~20; flagged as
  a numeric mismatch, not left fully unverified.
- V11's "30–60 day" kill-switch operational target — three WebSearch queries, no corroboration.
- V14's specific Breeden quotes ("more sophisticated governance and accountability frameworks,"
  "shut that system down," "named owner") — three WebSearch queries, general kill-switch content
  confirmed, exact phrasing not found.
- V15 (UK DSIT/AISI Code of Practice date/status) — deprioritised under the 7-step budget;
  not independently searched this pass.
- V16's trusted-agent-registry / short-lived-OAuth-OIDC-token mechanism in the Singapore CSA
  addendum — could not confirm from the addendum's own text or any secondary source; the draft's
  own `[S]` hedge already reflects this and is not contradicted.
- V19's exact "Feb 2026" FDIS-entry month for ISO/IEC 27090 — current FDIS/under-publication
  status confirmed, entry month not independently confirmed.
- V23's exact prohibited-uses enumeration for TRAIGA (CSAM/self-harm specifics) — overlapping
  but not identical list returned; not contradicted.
- V27's RFC 9207 iss-validation and Client-ID-Metadata-Document claims for the MCP 2026-07-28
  revision specifically — same gap already logged against a separate verification pass.

Bounds hit: verification iterations 1/2 (no evaluator failure required a second pass — every
disagreement found is logged as a proposed edit rather than requiring re-verification); trials
1/1; fallbacks: V15 fell back to [UNVERIFIED] without a search under the per-claim step budget,
given ~29 claims to cover across two verification iterations total. No primary regulator/
standards-body host was reachable directly (all probed hosts returned curl code `000`); every
grounded observation in this ledger is WebSearch-snippet grade, consistent with the source
document's own predominant `[S]`/`[V]`-mixed self-rating — this pass does not upgrade any `[V]`
row to a higher confidence tier than search-snippet, since re-fetching the primary was not
possible from this environment.

## Proposed minimal edits table
| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/03-policy.md:19 | "~20 signatories by mid-2026" | "~24 signatories by mid-2026 (per June 2026 secondary reporting)" | V6 |
| findings/2026-09-17-breadth/03-policy.md:24 | "with a 30–60 day target to build kill-switch activation into incident-response procedures with assigned accountability" | "with named accountability for kill-switch activation in incident-response procedures [UNVERIFIED: no independent source found for a specific 30–60 day figure]" | V11 |
| findings/2026-09-17-breadth/03-policy.md:27 | "BoE Deputy Governor Sarah Breeden said autonomous agents need \"more sophisticated governance and accountability frameworks\" and referenced the need for a named owner \"with authority to shut that system down\" and kill switches to protect markets from system-wide harm" | "BoE Deputy Governor Sarah Breeden (30 Jun 2026 Sintra speech) proposed market-wide circuit breakers and kill switches for agentic trading; the specific \"named owner...shut that system down\" phrasing could not be independently confirmed [UNVERIFIED exact wording]" | V14 |
| findings/2026-09-17-breadth/03-policy.md:37 | "report critical safety incidents / \"catastrophic risk\" events within 72 hours" | "report critical safety incidents / \"catastrophic risk\" events within 72 hours (24 hours if imminent risk of death or serious physical injury, per secondary reporting)" | V24 |

## Access notes
- All 21 primary hosts named in this document's URL column were probed with `curl -s -m 8 -o
  /dev/null -w '%{http_code}' "https://<host>"` at verification time; every probe returned `000`
  (proxy-blocked), including artificialintelligenceact.eu, eur-lex.europa.eu, csrc.nist.gov,
  www.nist.gov, www.cisa.gov, www.fda.gov, www.finra.org, www.bankofengland.co.uk,
  assets.publishing.service.gov.uk, www.csa.gov.sg, www.imda.gov.sg, oecd.ai, www.iso.org,
  leginfo.legislature.ca.gov, www.governor.ny.gov, www.lw.com, lieu.house.gov,
  digital-strategy.ec.europa.eu, nortonrosefulbright.com, www.wiley.law, and
  datatracker.ietf.org. This confirms the practicum's network caveat still holds for this
  document's whole source set, seven days after the document's own 2026-09-17 fetch date.
- corpus/sources/web/ held exactly one directly relevant file
  (b3-artificialintelligenceact-article-26.snippet.md, itself search-snippet grade); no other
  saved snapshot in that directory or in corpus/sources/ietf-wimse/ bears on this document's
  regulatory/legislative subject matter.
- findings/2026-09-24-wimse/00-document-list.md (the staleness-check source VERIFY.md names)
  lists only IETF WIMSE drafts, none of which this document cites — no staleness correction
  applies from that file to 03-policy.md.
- corpus/verification/2026-09-03-policy-landscape-review.md's ledger was read and reused (not
  re-derived from scratch) for two overlapping fact clusters (C5/V5 and C27/V27) already
  independently WebSearched in that prior pass; reuse is noted explicitly in each block rather
  than presented as a fresh check.
