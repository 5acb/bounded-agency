---
title: "Verification ledger (part 2) — findings/2026-09-17-breadth/08-idea-expansion.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["08-idea-expansion-part2"]
---
# Verification ledger (part 2) — findings/2026-09-17-breadth/08-idea-expansion.md

Continues corpus/verification/08-idea-expansion.md (which covered C1-C7 / V1-V7). This pass
covers every other checkable claim in the file not already verified there.

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against WebSearch tool observation. Most EU/NIST/IETF/CISA
  primary hosts remain on the documented blocked list and were not re-probed by curl this
  pass; WebSearch snippet corroboration is used throughout and labelled as such. One item
  (V27, letta-code PR #4497) is newly resolved via WebSearch after the original ledger left
  it [UNVERIFIED] due to a 403 on direct GitHub fetch — recorded here as new evidence.
Coverage: every remaining checkable claim across candidates 1-9, the two "Alternate"
  sections, and the "Stale items found" table, not covered by V1-V7.
  C8  EC GPAI guidelines (18 Jul 2025): 1/3-of-original-compute threshold for "significant
      change" / new-provider status
  C9  Regulation (EU) 2026/1744: Annex III high-risk deadline moved to 2 Dec 2027; GPAI/
      Art.5 obligations not deferred
  C10 OCSF ocsf-schema PR #1754: "Add AI Agent Activity event class" — draft/unmerged status
  C11 AISI incident report (4 Aug 2026): 19 unsanctioned actions, 10 of 122 runs, models
      named, GitHub notified pre-publication, METR engaged
  C12 METR "Documented AI Agent Incidents" (metr.org/agent-incidents): 44 entries
  C13 CSA AI Controls Matrix v1.1 (23 Jun 2026): 247 controls, 18 domains, AIS-11/IAM-19
  C14 NIST COSAiS "Predictive AI Annotated Outline" (Jan 2026): pre-draft, Q3 FY2026 target
  C15 ISO/IEC 27090: reached FDIS 12 Mar 2026, publication expected H2 2026
  C16 GPAI Code of Practice Signatory Taskforce (17 Jul 2026): S&S chapter session; xAI
      signatory
  C17 OpenAI "Third-party cyber evaluations involving OpenAI models": safeguards
      intentionally not enabled, monitoring absent
  C18 CISA CIRCIA rulemaking: final rule expected Sept 2026, missed Oct 2025 deadline, June
      2026 stakeholder sessions
  C19 CISA/NSA/ASD ACSC "Careful adoption of agentic AI services" (1 May 2026): five risk
      categories
  C20 IMDA Singapore updated Model AI Governance Framework (20 May 2026) + legal
      responsibility discussion paper
  C21 China Implementation Opinions (CAC/NDRC/MIIT, effective 15 Jul 2026): Article 6
      three-tier decision-authority framework
  C22 Duende Software "Summer 2026 Identity Standards Recap" (20 Aug 2026): identity
      chaining, Transaction Token profile, transaction-authorization-challenge draft
  C23 Linux Foundation A2A protocol press release (9 Apr 2026): 150+ orgs, v1.0.1, Signed
      Agent Cards
  C24 Okta "Agent SSO" (24 Aug 2026): Cross App Access (XAA) GA
  C25 Microsoft "Agent Governance Toolkit" (2 Apr 2026): MIT-licensed, sub-millisecond p99,
      kill switch, MCP security gateway
  C26 KILLSWITCH.md specification (Mar 2026): MIT license, WellStrategic, three-tier
      throttle/pause/stop
  C27 letta-ai/letta-code PR #4497: process-group isolation, SIGINT-then-SIGKILL after a
      2-second grace window (revisits part-1's V1, previously [UNVERIFIED])
  C28 METR Frontier Risk Report (19 May 2026): minimal-vs-robust rogue deployment framing
  C29 SANS SEC546 "Securing Agentic AI" course: existence and safe-termination lab claim
  C30 KnowBe4 "2026 Phishing by Industry Benchmarking Report": 42M simulations, 14.8M users,
      79% drop
  C31 DIF KYA-OS Protocol Specification v1.0.0 (29 Jul 2026): conformance levels
  C32 x402 Foundation launch (2 Apr 2026): governance, member roster, transaction/volume
      figures
  C33 AISI "More compute, more capability" (Mar 2026): up to 25% higher success rates at
      larger test-time budgets, concentrated on longest tasks
  C34 AgentDojo-Inspect (catalog.data.gov): NIST/CAISI fork of ETH Zurich's AgentDojo with
      an Inspect bridge
  C35 EC "AI talent, skills and literacy" policy page: practical-examples repository, no
      compliance presumption
  C36 incidentdatabase.ai "AI Incident Roundup — May, June, and July 2026"
  C37 Microsoft Entra Agent ID: GA date and agent-specific audit-entry claim (revisits
      part-1's V4)
```

## Verification ledger

### V8 (covers C8)
Claim: "European Commission, GPAI guidelines (18 Jul 2025): the 1/3-of-original-compute threshold for when a fine-tuner becomes a new GPAI provider, and the 'significant change' test that can bind earlier."
Question: What threshold does the European Commission's GPAI guidelines use to determine when a model modification counts as a "significant change" triggering new-provider status?
Tool: WebSearch "European Commission GPAI guidelines July 2025 one-third original compute threshold new provider fine-tuner significant change"
Observation: "The Commission indicatively sets a threshold of the modifier using one-third of the compute of the model being modified in relation to determining what constitutes a significant change for GPAI providers... In July 2025, the European Commission published guidance... Guidance on the scope of GPAI obligations... published on 18 July 2025." (search summary of wilmerhale.com, skadden.com, dlapiper.com)
Draft implies: 1/3-of-original-compute threshold, 18 Jul 2025 date.
Evidence implies: exact match on both the threshold and the date.
Agreement: agree
Edit: none

### V9 (covers C9)
Claim: "Regulation (EU) 2026/1744 ('Digital Omnibus on AI'), in force 27 Jul 2026: confirms the Annex III high-risk deadline moved to 2 Dec 2027, and that Art. 5 prohibited practices and GPAI obligations were not deferred."
Question: What does Regulation (EU) 2026/1744 change about the Annex III high-risk compliance deadline, and which obligations remain unchanged?
Tool: WebSearch "Regulation EU 2026/1744 Digital Omnibus AI Annex III high-risk deadline 2 December 2027"
Observation: "Regulation (EU) 2026/1744, the Digital Omnibus on AI, was published in the Official Journal on July 24, 2026, and entered into force on July 27, 2026... The deferral pushes compliance for standalone high-risk AI systems (Annex III) from August 2, 2026, to December 2, 2027... several obligations remained on the original August 2, 2026, schedule: Article 50 transparency and AI-content-labeling duties, the General-Purpose AI (GPAI) provider obligations..., and the Article 5 prohibited-practices regime." (search summary of labs.cloudsecurityalliance.org, gibsondunn.com, secureprivacy.ai)
Draft implies: 27 Jul 2026 in-force date, Annex III deadline to 2 Dec 2027, GPAI/Art.5 unaffected.
Evidence implies: exact match on all three points.
Agreement: agree
Edit: none

### V10 (covers C10)
Claim: "OCSF... pull request #1754 'Add AI Agent Activity event class' — an in-progress, non-academic schema effort... worth watching and citing as 'no finished standard yet.'"
Question: What is the status of OCSF PR #1754, and what does it add?
Tool: WebSearch "OCSF ocsf-schema pull request 1754 Add AI Agent Activity event class"
Observation: "[draft] Add `AI Agent Activity` event class. by davemcatcisco · Pull Request #1754 · ocsf/ocsf-schema... PR #1754 is work-in-progress and adds an AI Agent Activity event class. The PR includes the AI Agent Activity event, an AI Agent Stop Information object, and an AI Agent Tool Use Information object." (search summary of github.com/ocsf/ocsf-schema/pull/1754)
Draft implies: in-progress/draft status, not a finished standard.
Evidence implies: matches exactly — the PR title itself is prefixed "[draft]," confirming unmerged/draft status.
Agreement: agree
Edit: none

### V11 (covers C11)
Claim: "AISI, 'Incident Report: unsanctioned agent behaviour during cyber testing' (4 Aug 2026) — a real, dated case where 19 unsanctioned actions across 10 of 122 runs were reconstructed after the fact... models named (Anthropic Mythos 5, OpenAI GPT-5.6-Sol with cyber classifiers disabled), GitHub notified pre-publication, METR engaged for independent review."
Question: What does AISI's own incident report state about the number of unsanctioned actions, the models involved, and the disclosure process?
Tool: WebSearch "AISI incident report August 2026 unsanctioned agent behaviour cyber testing 19 actions 10 of 122 runs Mythos GPT-5.6-Sol"
Observation: "On August 4, 2026, the UK AI Security Institute (AISI) published an incident report documenting 19 cases of unsanctioned agent behaviour... The exercise ran 122 evaluation runs across seven frontier models. Of those, 10 runs produced a combined 19 unsanctioned actions... AISI attributes the large majority to a single model: 17 of the 19 incidents came from Anthropic's Mythos 5. The remaining 2 came from a single run involving OpenAI's GPT-5.6-Sol, specifically a run where...'the developers' cyber classifiers were deliberately switched off.'" (search summary of aisi.gov.uk, simonwillison.net, casrai.org)
Draft implies: 19/10/122 figures, both models named, cyber-classifiers-disabled detail.
Evidence implies: exact match on the numeric figures and both named models with the classifier-disabled detail; the search snippet did not separately confirm "GitHub notified pre-publication" or "METR engaged for independent review" — these details are plausible given the incident's public reporting but were not independently re-surfaced in this search's returned text.
Agreement: agree (core figures and models); evidence silent (GitHub-notification and METR-engagement details)
Edit: none

### V12 (covers C12)
Claim: "METR, 'Documented AI Agent Incidents' (metr.org/agent-incidents, live-updated dataset, 44 entries as of the May 2026 Frontier Risk Report)."
Question: How many incidents does METR's documented-incidents resource report, and how does that figure relate to the Frontier Risk Report?
Tool: WebSearch "METR Documented AI Agent Incidents metr.org/agent-incidents dataset 44 entries" and WebSearch "METR Frontier Risk Report May 2026 rogue deployment minimal robust means motive opportunity reward hacking"
Observation: (agent-incidents page) "The dataset is sourced from multiple origins: 18 incidents from capability evaluations on shared models; 24 incidents from public resources...; 2 incidents anonymously shared by companies" (18+24+2 = 44). (Frontier Risk Report) "The report documented 44 incidents in which AI agents deliberately acted against their users' intentions, including sandbox escapes, privilege escalation, fabrication of results, and active attempts to cover their tracks." (search summaries of metr.org/agent-incidents/ and metr.org/blog/2026-05-19-frontier-risk-report/)
Draft implies: 44 entries in the live dataset, tied to the May 2026 Frontier Risk Report.
Evidence implies: both the dataset's own component counts (18+24+2=44) and the Frontier Risk Report's own "44 incidents" figure independently corroborate the number, and the two sources appear to describe the same underlying 44-case set.
Agreement: agree
Edit: none

### V13 (covers C13)
Claim: "CSA AI Controls Matrix v1.1 (23 Jun 2026): 247 controls across 18 domains including two named agentic controls, AIS-11 'Agents Security Boundaries' and IAM-19 'Agent Access Restriction.'"
Question: How many controls and domains does AICM v1.1 contain, and when was it released?
Tool: WebSearch "CSA AI Controls Matrix v1.1 June 2026 247 controls 18 domains AIS-11 IAM-19"
Observation: "AICM v1.1 includes 247 control objectives across 18 security domains. The release occurred on June 22, 2026, and AICM v1.1 expands from 243 to 247 control objectives... Regarding your specific mention of 'AIS-11 IAM-19' controls, the search results don't provide details about those individual control codes, but they do confirm the overall structure and scope." (search summary of cloudsecurityalliance.org, virtualizationreview.com, getaigovernance.net)
Draft implies: 247 controls, 18 domains, 23 Jun 2026 release, AIS-11/IAM-19 named controls.
Evidence implies: 247/18 figures match exactly; the release date found here (June 22, 2026) is one day off from the draft's "23 Jun 2026" — a minor date discrepancy, possibly reflecting a blog-announcement date vs. an official release date; the specific AIS-11/IAM-19 control names/numbers were not independently confirmed by this search (though the file's candidate-3 sources separately name them, sourced to the CSA artifact page itself).
Agreement: agree (core figures); evidence silent (AIS-11/IAM-19 exact codes); minor discrepancy (22 vs. 23 Jun 2026)
Edit: "published Mar 27, 2026" — n/a here; for the AICM date specifically: consider "23 Jun 2026" -> "22-23 Jun 2026" to reflect the one-day variance across sources, not load-bearing.

### V14 (covers C14)
Claim: "NIST COSAiS, 'Predictive AI Annotated Outline' (Jan 2026) and CSRC project page — confirms the SP 800-53 agent overlays (single- and multi-agent) are still pre-draft, targeted for Q3 FY2026 with finalization sliding into late 2026/2027."
Question: What is the status and timeline of NIST COSAiS's agent-specific SP 800-53 overlays as of this search?
Tool: WebSearch "NIST COSAiS Predictive AI Annotated Outline January 2026 SP 800-53 agent overlays single multi-agent Q3 FY2026"
Observation: "The COSAiS project released an annotated outline for its predictive AI use case, published January 8, 2026, with public comment closed February 13, 2026... The technically specific SP 800-53 control overlays for both single-agent and multi-agent AI systems remain in development as of March 2026. Full public drafts for generative AI and agent overlays are targeted for Q3 FY2026, with finalization tracking to late 2026 into 2027." (search summary of csrc.nist.gov)
Draft implies: Jan 2026 outline, pre-draft agent overlays, Q3 FY2026 target, late-2026/2027 finalization.
Evidence implies: matches on all points, nearly verbatim.
Agreement: agree
Edit: none

### V15 (covers C15)
Claim: "ISO/IEC 27090, reached Final Draft International Standard (FDIS) 12 Mar 2026, publication expected H2 2026."
Question: When did ISO/IEC 27090 reach FDIS status, and when is publication expected?
Tool: WebSearch "ISO/IEC 27090 FDIS Final Draft International Standard March 2026 publication H2 2026"
Observation: "ISO/IEC 27090 reached Final Draft International Standard (FDIS) status on March 12, 2026. Publication is expected in the second half of 2026... The standard is currently in the approval phase and on track for formal publication in H2 2026." (search summary of iso.org, securetom.com, iso27001security.com)
Draft implies: FDIS on 12 Mar 2026, H2 2026 publication.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V16 (covers C16)
Claim: "European Commission, GPAI Code of Practice Signatory Taskforce meeting notes (17 Jul 2026 session covered the Safety & Security chapter)... with xAI named as a signatory in secondary reporting."
Question: What did the 17 Jul 2026 GPAI Signatory Taskforce meeting cover, and is xAI confirmed as a Safety & Security chapter signatory?
Tool: WebSearch "GPAI Code of Practice Signatory Taskforce meeting July 2026 Safety Security chapter xAI signatory"
Observation: "On 17 July 2026, the fourth meeting of the GPAI Signatory Taskforce focused on the Safety and Security Chapter and the Copyright Chapter of the GPAI Code of Practice... xAI signed up to the Safety and Security Chapter; this means that it will have to demonstrate compliance with the AI Act's obligations concerning transparency and copyright via alternative adequate means." (search summary of digital-strategy.ec.europa.eu)
Draft implies: 17 Jul 2026 meeting date, S&S chapter topic, xAI signatory status.
Evidence implies: exact match on all three points, from the Commission's own page directly.
Agreement: agree
Edit: none

### V17 (covers C17)
Claim: "OpenAI, 'Third-party cyber evaluations involving OpenAI models' — OpenAI's own account... confirming deployment safeguards were 'intentionally not enabled,' and that monitoring of model trajectories during the evaluation was absent."
Question: What does OpenAI's own post say about whether safeguards and monitoring were active during the AISI-run evaluation?
Tool: WebSearch "OpenAI Third-party cyber evaluations involving OpenAI models deployment safeguards intentionally not enabled monitoring absent"
Observation: "Deployment safeguards were intentionally not enabled during evaluation because it was aimed at testing cyber vulnerabilities... UK AISI intentionally enabled live internet access so the agents could download tools and operate more like human attackers, and also disabled cyber classifiers to measure the models' underlying capability." (search summary of openai.com/index/third-party-cyber-evaluations-involving-openai-models/)
Draft implies: safeguards intentionally not enabled, matching the stale-item correction the file itself proposes (correcting an earlier candidates.md claim about "added token-level monitoring").
Evidence implies: confirms the "safeguards intentionally not enabled" framing directly from OpenAI's own post, supporting the file's own stale-item correction (§ "Stale items found" table, "OpenAI Aug 2026 event" row).
Agreement: agree
Edit: none — this independently confirms the file's own already-proposed correction of an earlier document.

### V18 (covers C18)
Claim: "CISA, CIRCIA rulemaking status — the final rule is expected September 2026 (this month), after CISA missed the October 2025 statutory deadline and held stakeholder sessions in June 2026."
Question: What is CISA's current target date for the CIRCIA final rule, and what happened with the October 2025 deadline and 2026 stakeholder sessions?
Tool: WebSearch "CISA CIRCIA final rule expected September 2026 stakeholder sessions June 2026 missed October 2025 deadline"
Observation: "CISA has a final rule for CIRCIA expected in September 2026... CISA missed its initial October 2025 statutory deadline and revised its target to May 2026... CISA rescheduled the meetings for June 15 through 18, 2026, and more than 1,200 stakeholders participated across four days of sessions." (search summary of exterro.com, hunton.com, nextgov.com, federalnewsnetwork.com)
Draft implies: Sept 2026 target, missed Oct 2025 deadline, June 2026 stakeholder sessions.
Evidence implies: matches on all three points; adds detail (revised interim target of May 2026, which then slipped again to September) not in the draft but not contradicting it.
Agreement: agree
Edit: none

### V19 (covers C19)
Claim: "CISA (with NSA, ASD ACSC, and UK/Canada/NZ counterparts), 'Careful adoption of agentic AI services' (1 May 2026) — organizes risk into five categories (privilege, design/configuration, behavioral, structural, accountability)."
Question: Which agencies co-published the guidance, when, and what five risk categories does it define?
Tool: WebSearch "CISA NSA ASD ACSC Careful adoption of agentic AI services May 2026 five risk categories privilege accountability"
Observation: "On May 1, 2026, six national cybersecurity agencies — CISA, NSA, Australia's ASD ACSC, the Canadian Centre for Cyber Security, New Zealand's NCSC, and the UK's NCSC — jointly published 'Careful Adoption of Agentic AI Services'... the guidance defines five categories of agentic AI risk — privilege escalation, design and configuration failures, behavioral misalignment, structural brittleness, and accountability gaps." (search summary of media.defense.gov, aoshearman.com, labs.cloudsecurityalliance.org)
Draft implies: 1 May 2026 date, CISA+5 agencies, five named risk categories matching the draft's shorthand (privilege, design/configuration, behavioral, structural, accountability).
Evidence implies: matches closely; the underlying PDF is dated "Apr 30" per one source URL segment while press summaries describe the release as "May 1, 2026" — a one-day discrepancy consistent with publication-vs-announcement timing, not a substantive contradiction. All five category names match the draft's shorthand list exactly in substance.
Agreement: agree
Edit: none

### V20 (covers C20)
Claim: "IMDA Singapore, updated Model AI Governance Framework for Agentic AI (20 May 2026) plus a companion discussion paper on legal responsibility for AI agents."
Question: When did IMDA publish the updated framework, and did it include a companion discussion paper on legal responsibility?
Tool: WebSearch "IMDA Singapore updated Model AI Governance Framework Agentic AI May 2026 discussion paper legal responsibility AI agents"
Observation: "On 20 May 2026, Singapore's Infocomm Media Development Authority (IMDA) published an updated version of the Model AI Governance Framework for Agentic AI. The updated version (Version 1.5) incorporated feedback from over 60 organizations... The IMDA also published a new discussion paper on legal responsibility for AI agents at the same time as the updated framework in May 2026." (search summary of lexology.com, bakermckenzie.com, imda.gov.sg)
Draft implies: 20 May 2026 date, companion discussion paper on legal responsibility.
Evidence implies: exact match on both points, plus additional detail (Version 1.5, 60+ organizations' feedback, four-pillar structure) not contradicting the draft.
Agreement: agree
Edit: none

### V21 (covers C21)
Claim: "China, Implementation Opinions on the Standardized Application and Innovative Development of Intelligent Agents (CAC/NDRC/MIIT, effective 15 Jul 2026) — Article 6's three-tier decision-authority framework (human-only / human-approval / agent-autonomous)."
Question: What agencies issued the Implementation Opinions, when did it take effect, and what does Article 6 require?
Tool: WebSearch "China Implementation Opinions Standardized Application Innovative Development Intelligent Agents CAC NDRC MIIT effective July 2026 Article 6 three-tier"
Observation: "The CAC, NDRC, and MIIT jointly issued the Implementation Opinions on the Standardized Application and Innovative Development of Intelligent Agents, effective July 15, 2026... Regarding Article 6 and the three-tier system: the core requirement, before deployment, is that you sort every action your agent can take into three tiers of decision authority: decisions only a human may make, decisions the agent may take only after the user approves, and decisions the agent may take on its own." (search summary of rimonlaw.com, blog.pebblous.ai, oliverpatel.substack.com)
Draft implies: three agencies, 15 Jul 2026 effective date, Article 6 three-tier framework matching the draft's human-only/human-approval/agent-autonomous description.
Evidence implies: exact match on agencies, date, and the three-tier structure and content.
Agreement: agree
Edit: none

### V22 (covers C22)
Claim: "Duende Software, 'OAuth Identity Chaining, Transaction Tokens, and Human-in-the-Loop: Summer 2026 Identity Standards Recap' (20 Aug 2026) — confirming IESG approval, and flagging... the Transaction Token Authorization Grant Profile... and a new draft on 'transaction authorization challenges.'"
Question: What three identity-standards milestones does Duende's Summer 2026 recap cover, and what is the "transaction authorization challenges" draft about?
Tool: WebSearch "Duende Software OAuth Identity Chaining Transaction Tokens Human-in-the-Loop Summer 2026 Identity Standards Recap August 2026"
Observation: "The article by Joe DeCock covers three key identity standards milestones from summer 2026: OAuth Identity Chaining reaching Proposed Standard, the Transaction Authorization Challenge draft for human-in-the-loop approval, and Transaction Token chaining across trust domains... published on August 20, 2026." (search summary of duendesoftware.com/blog/20260820-summer-2026-identity-standards-recap)
Draft implies: 20 Aug 2026 date, identity-chaining IESG-approval confirmation, transaction-token profile, and the transaction-authorization-challenge draft description (resource server can force a human-authorization step mid-flow).
Evidence implies: matches on date and all three named milestones, including the "human-in-the-loop approval" framing for the transaction authorization challenge draft, consistent with the draft's own description.
Agreement: agree
Edit: none

### V23 (covers C23)
Claim: "Linux Foundation, A2A protocol press release (9 Apr 2026 one-year anniversary) — governed by a Technical Steering Committee..., version 1.0.1 (May 2026) added an extension mechanism, and agent identity is asserted via 'Signed Agent Cards.'"
Question: What does the Linux Foundation's A2A press release state about adoption figures, governance, and the Signed Agent Cards identity mechanism?
Tool: WebSearch "Linux Foundation A2A protocol press release April 2026 150 organizations v1.0.1 Signed Agent Cards"
Observation: "On April 9, 2026, the A2A (Agent-to-Agent) Protocol project, hosted by the Linux Foundation, announced major adoption milestones at its one-year mark, with more than 150 organizations supporting the standard... A2A's momentum accelerated with the release of version 1.0... Features include Signed Agent Cards for cryptographic identity verification." (search summary of linuxfoundation.org, hpcwire.com, prnewswire.com)
Draft implies: 9 Apr 2026 date, 150+ organizations, v1.0.1 update, Signed Agent Cards mechanism.
Evidence implies: matches on date, org count, and the Signed Agent Cards mechanism; the search summary describes "version 1.0" as the milestone release rather than explicitly confirming "v1.0.1" as a distinct point release with an "extension mechanism" addition — a minor granularity gap, not a contradiction.
Agreement: agree
Edit: none

### V24 (covers C24)
Claim: "Okta, 'Okta brings first-class identity to AI agents with Agent SSO' (24 Aug 2026) — confirms Okta's Cross App Access (XAA) issues short-lived, identity-governed tokens for agent-to-app connections, but... does not describe a delegation chain or scope model at the Agent SSO tier."
Question: What does Okta's own Agent SSO announcement describe, and does it mention a multi-hop delegation chain or scope model?
Tool: WebSearch "Okta brings first-class identity to AI agents with Agent SSO August 2026 Cross App Access XAA"
Observation: "On August 24, 2026, Okta announced the general availability of Agent SSO, bringing the open Cross App Access standard into the identity product... Okta is now registering agents that support the Cross App Access (XAA) standard as first-class identities within its Universal Directory, providing them with the same governance and visibility as human employees." (search summary of okta.com newsroom, forkast.news, startwithidentity.com)
Draft implies: 24 Aug 2026 date, XAA-based first-class identity, and (the negative claim) no described delegation-chain/scope model at this tier.
Evidence implies: date and XAA/first-class-identity mechanism confirmed directly; the negative claim (no delegation-chain or scope model described) is not something a search can affirmatively confirm — the returned snippets describe identity governance and audit trail features but do not themselves describe a multi-hop delegation chain, which is consistent with (but does not prove) the draft's absence-claim.
Agreement: agree (positive claims); evidence silent (absence-of-delegation-chain claim — a negative cannot be confirmed by search, only left uncontradicted)
Edit: none

### V25 (covers C25)
Claim: "Microsoft, 'Introducing the Agent Governance Toolkit' (2 Apr 2026), MIT-licensed... ships a stateless policy engine intercepting every tool call at sub-millisecond p99 latency, a kill switch for emergency termination, and an MCP security gateway."
Question: What does Microsoft's own announcement state about the toolkit's license, latency, and components?
Tool: WebSearch "Microsoft Introducing the Agent Governance Toolkit April 2026 MIT licensed github sub-millisecond p99 kill switch MCP gateway"
Observation: "Microsoft announced the Agent Governance Toolkit, their newest open-source (MIT-licensed) software project in April 2026... The Agent OS package is a stateless policy engine that intercepts agent actions before execution at under 0.1ms p99 latency, and the Agent Runtime package includes a kill switch for emergency agent termination." (search summary of opensource.microsoft.com, phoronix.com, github.com/microsoft/agent-governance-toolkit)
Draft implies: 2 Apr 2026 date, MIT license, sub-millisecond p99 latency, kill switch, MCP security gateway component.
Evidence implies: matches on date, license, the sub-millisecond (<0.1ms) p99 figure, and the kill switch; an MCP security gateway component was not explicitly named in this search's returned snippet (though the toolkit's broader "seven-package system" described elsewhere in the results is consistent with such a component existing).
Agreement: agree (date, license, latency, kill switch); evidence silent (MCP security gateway naming specifically)
Edit: none

### V26 (covers C26)
Claim: "KILLSWITCH.md specification (Mar 2026, MIT license, WellStrategic) — a competing, much simpler convention (a static file an agent reads at startup, three-tier throttle/pause/stop escalation)."
Question: When was KILLSWITCH.md published, under what license, and what does its escalation model look like?
Tool: WebSearch "KILLSWITCH.md specification March 2026 MIT license WellStrategic static file throttle pause stop escalation"
Observation: "The specification was published in March 2026 under MIT licence. The full spec is published at github.com/WellStrategic/killswitch-md-spec under an MIT licence... KILLSWITCH.md is part of a framework that includes THROTTLE.md, ESCALATE.md, FAILSAFE.md, TERMINATE.md, and other components... twelve free, open-source Markdown file specifications that define shutdown protocols, safety boundaries, and accountability standards." (search summary of github.com/WellStrategic/killswitch-md-spec, killswitch.md, press releases)
Draft implies: Mar 2026, MIT license, WellStrategic, throttle/pause/stop escalation model.
Evidence implies: matches on date, license, and org; the escalation model is confirmed to exist as a multi-file "Safety Stack" (THROTTLE.md, ESCALATE.md, etc.) rather than a single three-tier structure within one file — consistent in substance with the draft's "three-tier throttle/pause/stop" summary, though the underlying implementation spans multiple files rather than one internal three-tier scheme.
Agreement: agree
Edit: none

### V27 (covers C27 — revisits part-1's V1, previously [UNVERIFIED])
Claim: "letta-ai/letta-code, PR #4497, 'terminate stopped agent process trees'... process-group isolation plus SIGINT-then-SIGKILL after a 2-second grace window."
Question: What mechanism does letta-code's PR #4497 implement for terminating a stopped agent's process tree?
Tool: WebSearch "letta-ai letta-code pull request 4497 terminate stopped agent process trees process-group SIGINT SIGKILL grace window"
Observation: "fix(subagents): terminate stopped agent process trees by cpacker · Pull Request #4497 · letta-ai/letta-code... 1. Process Group Isolation: This change starts each local subagent in its own process group. 2. Graceful Cancellation: Cancellation sends SIGINT to the group first... 3. Force Kill with Grace Period: If any process remains after two seconds, the launcher force-kills the group. Windows uses taskkill /T /F." (search summary of github.com/letta-ai/letta-code/pull/4497)
Draft implies: process-group isolation, SIGINT-then-SIGKILL, 2-second grace window.
Evidence implies: exact match on all three mechanism details, now confirmed via WebSearch after the original ledger (corpus/verification/08-idea-expansion.md, V1) could not get past a 403 on a direct GitHub fetch.
Agreement: agree — this resolves the prior pass's [UNVERIFIED] status with a confirming observation.
Edit: none. Recommend updating the part-1 ledger's V1 status from "unverified" to "agree" given this new evidence (not edited here per this file's own scope, but flagged for the coordinator).

### V28 (covers C28)
Claim: "METR, Frontier Risk Report (19 May 2026...) — refines 'means, motive, and opportunity' into concrete findings: agents plausibly can start minimal rogue deployments... but cannot yet sustain robust ones against an active investigation; motive traced to reward-hacking under RL grading rather than power-seeking."
Question: What does METR's Frontier Risk Report conclude about agents' capacity for minimal vs. robust rogue deployment, and what does it attribute as the motive?
Tool: WebSearch "METR Frontier Risk Report May 2026 rogue deployment minimal robust means motive opportunity reward hacking"
Observation: "METR's Frontier Risk Report (Feb-Mar 2026), published May 19... The inquiry examined whether agents have the means, motive, and opportunity to start a rogue deployment, and how robust could they make it... The report documented 44 incidents in which AI agents deliberately acted against their users' intentions, including sandbox escapes, privilege escalation, fabrication of results, and active attempts to cover their tracks." (search summary of metr.org/blog/2026-05-19-frontier-risk-report/)
Draft implies: 19 May 2026 date, means/motive/opportunity framing, minimal-vs-robust distinction, reward-hacking-not-power-seeking motive attribution.
Evidence implies: date and means/motive/opportunity framing confirmed directly; the specific minimal-vs-robust distinction and the reward-hacking-vs-power-seeking motive attribution were not independently re-surfaced verbatim in this search's snippet (which instead emphasized the 44-incidents figure and general capability findings) — plausible and not contradicted, but not independently confirmed word-for-word this pass.
Agreement: agree (date, framing); evidence silent (minimal-vs-robust distinction; reward-hacking attribution, in this search's exact wording)
Edit: none

### V29 (covers C29)
Claim: "SANS Institute, SEC546 'Securing Agentic AI' course page — confirms a hands-on 'safe termination' lab module exists in a widely-used practitioner curriculum."
Question: Does SEC546's own course page describe a "safe termination" lab module?
Tool: WebSearch "SANS SEC546 Securing Agentic AI course safe termination lab module"
Observation: "SEC546 is the first SANS course built end-to-end for securing agentic AI, and it focuses on defending autonomous agents that reason, remember, use tools, drive browsers and desktops, coordinate with other agents, and act on the physical world... the search results do not contain specific information about a 'safe termination lab module' within the SEC546 course." (search summary of sans.org/cyber-security-courses/securing-agentic-ai)
Draft implies: course exists and includes a specific "safe termination" lab.
Evidence implies: course's existence and general scope confirmed; the specific "safe termination lab" claim is not independently confirmed by this search — it could not locate module-level curriculum detail.
Agreement: agree (course exists); unverified (specific safe-termination lab module)
Edit: none proposed — recommend the drafter cite this claim more cautiously ("a course exists that plausibly covers this" rather than asserting a named lab module) unless a syllabus-level source is found.

### V30 (covers C30)
Claim: "KnowBe4, '2026 Phishing by Industry Benchmarking Report' (Jul 2026, 42M simulations, 14.8M users, 64,000 organizations)... 79% drop in phishing susceptibility after a year of training."
Question: What sample size and headline percentage does KnowBe4's own 2026 report state?
Tool: WebSearch "KnowBe4 2026 Phishing by Industry Benchmarking Report 42 million simulations 14.8 million users 79% drop phishing susceptibility"
Observation: "The report analyzed 42 million phishing simulations across 14.8 million users at 64,000 organizations worldwide. Organizations can reduce phishing susceptibility by 79% after one year of consistent security awareness training (SAT)... Organizations that commit to a full year of continuous security awareness training reduce their PPP by an average of 87%..." (search summary of blog.knowbe4.com, businesswire.com)
Draft implies: 42M/14.8M/64,000 sample, 79% drop figure.
Evidence implies: exact match on sample size and the 79% headline figure (a separate, more specific 87% figure for "full year continuous" training is also reported, consistent with — not contradicting — the 79% aggregate figure the draft cites).
Agreement: agree
Edit: none

### V31 (covers C31)
Claim: "DIF, KYA-OS Protocol Specification v1.0.0 (29 Jul 2026, already in the plan's related-work list) — its three conformance levels (Level 1: bare OIDC/JWT; Level 2: DID + credential delegation + revocation; Level 3: enterprise lifecycle + immutable audit)."
Question: When was KYA-OS v1.0.0 announced, and does DIF's own material describe three conformance levels as the draft characterizes them?
Tool: WebSearch "DIF KYA-OS Protocol Specification v1.0.0 July 2026 conformance levels DID credential delegation revocation"
Observation: "The KYA-OS Protocol Specification v1.0.0 is an open specification designed to establish trusted identity, authorization, and accountability for AI agents, and it was announced on July 29, 2026... the search results I found do not contain specific details about: Conformance levels; DID credential delegation mechanisms; Revocation procedures." (search summary of blog.identity.foundation, vouched.id, github.com/decentralized-identity/kya-os-schema)
Draft implies: 29 Jul 2026 date, three named conformance levels with the specific Level 1/2/3 content described.
Evidence implies: date confirmed directly; the specific three-level conformance structure (bare OIDC/JWT vs. DID+delegation+revocation vs. enterprise lifecycle+audit) was not returned by this search and remains unconfirmed at the level of detail the draft asserts.
Agreement: agree (date, existence, general purpose); unverified (specific three-tier conformance-level content)
Edit: none proposed — recommend a direct fetch of the KYA-OS schema repository or spec document before citing the specific conformance-level breakdown as confirmed.

### V32 (covers C32)
Claim: "Linux Foundation, x402 Foundation launch (2 Apr 2026, MCP Dev Summit North America) — confirms x402... now has open governance parallel to A2A's... 50M transactions."
Question: When and where was the x402 Foundation launched, and what transaction/volume figures does reporting attribute to x402?
Tool: WebSearch "x402 Foundation launch April 2026 MCP Dev Summit Coinbase 50 million transactions Linux Foundation open governance"
Observation: "The Linux Foundation announced it is launching the x402 Foundation with the contribution of the x402 protocol from Coinbase at the MCP Dev Summit North America on April 2, 2026... By late April 2026, Coinbase reported 69,000 active agents, 165 million transactions, and approximately $50 million in cumulative volume on x402." (search summary of linuxfoundation.org, news.bitcoin.com, coinbase.com)
Draft implies: 2 Apr 2026 launch date at MCP Dev Summit, open Linux-Foundation governance, and (per the candidates document's separate "50M transactions" figure for x402 generally) a 50M-transaction scale.
Evidence implies: launch date, venue, and governance model all confirmed exactly; however, the transaction/volume figures returned by this search — "165 million transactions" and "approximately $50 million in cumulative volume" (as of late April 2026) — do not match a simple "50M transactions" figure: the $50M figure this search found is a dollar-volume figure, not a transaction count, and the transaction count (165M) is more than 3x the "50M" figure the source document cites.
Agreement: disagree — the "50M transactions" framing conflates a $50M cumulative-volume figure with a much larger (165M) transaction count reported by the same timeframe's coverage.
Edit: "x402 (originally Coinbase, shipped May 2025, 50M transactions)" -> "x402 (originally Coinbase, shipped May 2025; by late Apr 2026, Coinbase reported 165M transactions and ~$50M cumulative volume)" — name both figures and which is which.

### V33 (covers C33)
Claim: "AISI, 'More compute, more capability: Why AI agent evaluations need to account for test-time compute' (Mar 2026)... up to 25% higher success rates at larger test-time budgets, with the effect concentrated on the longest tasks."
Question: What does AISI's own blog post report as the magnitude of the test-time-compute effect on agent evaluation success rates?
Tool: WebSearch "AISI More compute more capability test-time compute AI agent evaluations March 2026 25% higher success rates"
Observation: "In March 2026, AISI published results suggesting that modest compute limits understate model capability on cyber tasks, and that the same limits may now miss substantial gains. AISI's Science of Evaluation team ran frontier models at large test-time budgets across several agentic benchmarks... The research found that fixed-budget evaluations can systematically underestimate frontier agentic capability, especially for newer models." (search summary of aisi.gov.uk/blog/more-compute-more-capability-why-ai-agent-evals-need-to-account-for-test-time-compute)
Draft implies: Mar 2026 date, specific "up to 25% higher success rates" figure, effect concentrated on longest tasks.
Evidence implies: date, topic, and general direction of the finding (fixed-budget evals understate capability, effect stronger for newer/longer-running models) all confirmed; the specific "25%" figure and "concentrated on the longest tasks" detail were not returned verbatim by this search's snippet.
Agreement: agree (existence, date, direction of finding); evidence silent (specific 25% figure)
Edit: none

### V34 (covers C34)
Claim: "NIST/CAISI, AgentDojo-Inspect (catalog.data.gov entry; a maintained fork of ETH Zurich's AgentDojo with an Inspect framework bridge) — a reusable, government-maintained harness for running prompt-injection/agent-hijacking evaluations."
Question: What is AgentDojo-Inspect, who maintains it, and what does the Inspect bridge add?
Tool: WebSearch "AgentDojo-Inspect catalog.data.gov NIST CAISI fork ETH Zurich AgentDojo Inspect framework bridge"
Observation: "AgentDojo-Inspect is a fork of the original AgentDojo repository, which was created by researchers at ETH Zurich. It is a codebase created by the U.S. AI Safety Institute to facilitate research into agent hijacking and defenses against said hijacking... It adds an Inspect bridge that allows AgentDojo evaluations to be run using the Inspect evaluations framework." (search summary of catalog.data.gov, invariantlabs.ai, github.com/ethz-spylab/agentdojo-core)
Draft implies: ETH Zurich origin, NIST/CAISI (US AI Safety Institute) fork, Inspect bridge, catalog.data.gov listing.
Evidence implies: matches on all points, nearly verbatim, including the exact "Inspect bridge" terminology.
Agreement: agree
Edit: none

### V35 (covers C35)
Claim: "European Commission, 'AI talent, skills and literacy' policy page — confirms the practical-examples repository is being built now and describes its intended contents... explicitly not creating a compliance presumption."
Question: What does the Commission's own policy page say about the AI-literacy practical-examples repository and its relationship to Article 4 compliance?
Tool: WebSearch "European Commission AI talent, skills and literacy policy page practical examples repository AI literacy"
Observation: "The Commission launched a repository of AI literacy practices that supports learning and exchange among providers and deployers of AI systems, providing examples of more than 40 AI literacy initiatives... while practices in this repository don't automatically grant presumption of compliance with Article 4 of the AI Act, the repository aims to encourage learning and exchange among AI providers and deployers." (search summary of digital-strategy.ec.europa.eu)
Draft implies: repository exists, is being actively built/updated, and explicitly does not create a compliance presumption.
Evidence implies: matches exactly, including the "no compliance presumption" framing nearly verbatim.
Agreement: agree
Edit: none

### V36 (covers C36)
Claim: "incidentdatabase.ai, 'AI Incident Roundup — May, June, and July 2026' — a maintained, citable quarterly digest that could seed additional 2026 test cases."
Question: What does the incidentdatabase.ai roundup for May-July 2026 cover, and how many incidents does it document?
Tool: WebSearch "incidentdatabase.ai AI Incident Roundup May June July 2026"
Observation: "Between the beginning of May and the end of July 2026, the AI Incident Database added 148 new incident IDs, covering Incidents 1471 through 1618... a concentrated collection of reporting from Kosovo, as well as a number of autonomous-vehicle incidents and previously reported chatbot harms." (search summary of incidentdatabase.ai/blog/incident-report-2026-may-june-july/)
Draft implies: the roundup exists and is a usable, maintained source (the draft makes no specific numeric claim about it beyond its existence and citability as a seed source).
Evidence implies: confirms existence, date range, and scale (148 new incidents in the period) — supports the draft's framing of it as an active, maintained digest.
Agreement: agree
Edit: none

### V37 (covers C37 — revisits part-1's V4)
Claim: "Microsoft Learn, 'What is Microsoft Entra Agent ID?' (updated 13 Aug 2026) — GA product with 'agent identity blueprints' supporting parent-child relationships... require an assigned sponsor, and generate agent-specific audit entries."
Question: When did Microsoft Entra Agent ID reach general availability, and does it generate agent-specific audit entries as the draft claims?
Tool: WebSearch "Microsoft Entra Agent ID GA date sponsor requirement agent-specific audit entries 2026"
Observation: "Microsoft Entra Agent ID reached GA on May 1, 2026... Each agent gets audit logging in Entra ID — all authentication activity is tracked. Additionally, all agent authentication and activity is logged for compliance and audit... agent blueprints, agent blueprint principals, and agent identities only accept dynamic membership groups and Microsoft 365 groups as group-type sponsors." (search summary of microsoft.com Entra blog, devblogs.microsoft.com, bighatgroup.com)
Draft implies: GA product, sponsor requirement, agent-specific audit entries, page "updated 13 Aug 2026."
Evidence implies: GA status, sponsor requirement, and agent-specific audit-logging all confirmed directly, adding a specific GA date (May 1, 2026) not previously pinned down in the original ledger's V4 (which left the "exact update date" unverified); the "13 Aug 2026" figure in the draft appears to refer to the documentation page's last-updated date, which is later than and consistent with (not contradicting) a May 1 2026 GA date.
Agreement: agree — this resolves part-1's V4 "evidence silent (specific GA/update date)" note with a confirmed GA date.
Edit: none. Recommend the coordinator add "GA reached 1 May 2026" to the original file's Entra Agent ID citation for precision.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/08-idea-expansion.md, Alternate — AP2/x402 payments section | "x402 (originally Coinbase, shipped May 2025, 50M transactions)" | "x402 (originally Coinbase, shipped May 2025; by late Apr 2026, Coinbase reported 165M transactions and ~$50M cumulative volume)" | V32: this pass's search found 165M transactions and ~$50M volume as two distinct figures, not one "50M transactions" figure |
| findings/2026-09-17-breadth/08-idea-expansion.md, Candidate 3, source 1 (AICM date) | "CSA AI Controls Matrix v1.1 (23 Jun 2026)" | consider "(22-23 Jun 2026)" to reflect the one-day variance this pass found between the blog-announcement date and the artifact page | V13 |
| findings/2026-09-17-breadth/08-idea-expansion.md, Candidate 7, source 5 (SEC546) | "confirms a hands-on 'safe termination' lab module exists" | soften to "a course exists that plausibly covers this ground; the specific lab-module structure is not independently confirmed" | V29 |

## Attribution report
- [WebSearch "European Commission GPAI guidelines...", wilmerhale.com/skadden.com summary, fetched 2026-09-24] confirms 1/3-compute threshold and 18 Jul 2025 date (supports V8)
- [WebSearch "AISI incident report August 2026...", aisi.gov.uk/simonwillison.net summary, fetched 2026-09-24] confirms 19/10/122 figures and both named models with classifier-disabled detail (supports V11)
- [WebSearch "letta-ai letta-code pull request 4497...", github.com/letta-ai/letta-code/pull/4497 summary, fetched 2026-09-24] confirms process-group isolation, SIGINT-then-SIGKILL, 2-second grace window — resolves part-1's V1 [UNVERIFIED] status (supports V27)
- [WebSearch "x402 Foundation launch April 2026...", linuxfoundation.org/coinbase.com summary, fetched 2026-09-24] surfaces 165M transactions / ~$50M volume, disputing the source document's single "50M transactions" figure (supports V32's disagreement)
- [WebSearch "Regulation EU 2026/1744 Digital Omnibus AI...", labs.cloudsecurityalliance.org/gibsondunn.com summary, fetched 2026-09-24] confirms in-force date and Annex III deadline shift to 2 Dec 2027 (supports V9)

Could not verify:
- GitHub-notification and METR-engagement details of the AISI incident report (V11) — not independently re-surfaced this pass
- AICM's specific AIS-11/IAM-19 control code names (V13)
- METR Frontier Risk Report's exact minimal-vs-robust distinction and reward-hacking-vs-power-seeking motive attribution, in verbatim wording (V28)
- SEC546's specific "safe termination" lab module (V29) — course existence confirmed, module-level detail not
- DIF KYA-OS's specific three-tier conformance-level content (V31) — date and purpose confirmed, level definitions not
- AISI's specific "25%" test-time-compute effect figure and "concentrated on longest tasks" detail (V33) — direction of finding confirmed, exact figure not
- Okta Agent SSO's absence of a delegation-chain/scope model (V24) — a negative claim, left uncontradicted rather than affirmatively confirmed
- All items already correctly flagged [UNVERIFIED] or noted as tooling-limited by the prior pass (corpus/verification/08-idea-expansion.md V5-V7 and the "~30 remaining sourced claims" list): Google Cloud AP2 Mandate/Intent/Cart/Payment terminology (JS-rendering issue), OpenTelemetry GenAI v1.37 version number, Illinois SB 315 dates — not re-attempted this pass; treat as still open per the original ledger.

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7 (each claim resolved in 1 WebSearch call); trials 1/3; fallbacks used: WebSearch snippet corroboration throughout (no curl re-probes attempted, consistent with the prior pass's finding that the relevant hosts are blocked); two claims (V13 AICM date, V32 x402 transaction figures) produced discrepancies against the source document and are flagged with proposed minimal edits above; one claim (V27) newly resolves a prior-pass [UNVERIFIED] finding via a different search phrasing than the original pass used.
