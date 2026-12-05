---
title: "Verification ledger (part 2) — findings/2026-09-17-breadth/05-human-layer.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["05-human-layer-part2"]
---
# Verification ledger (part 2) — findings/2026-09-17-breadth/05-human-layer.md

Continues corpus/verification/05-human-layer.md (which covered C1-C8 / V1-V7). This pass
covers every other checkable claim in the file not already verified there.

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against WebSearch tool observation (WebSearch is reachable
  this session per environment note; most primary hosts cited in the file — iso.org,
  taylorfrancis.com, cltc.berkeley.edu, law.stanford.edu, accuknox.com, nhimg.org, arxiv.org,
  nist.gov, okta.com newsroom, microsoft.com worklab, pewresearch.org — were not re-probed by
  curl this pass; WebSearch snippet corroboration is used throughout and labelled as such.
Coverage: every remaining checkable claim in the source table (a), the expansion list (b),
  the design-consequence citations (c), and the "found wrong" list (d) not covered by V1-V7.
  C9  ISO 13850: e-stop is a complementary protective measure, not a substitute for
      safeguarding
  C10 IEC 61508: explicit requirement to design for human failure to respond to alarms
  C11 Breznitz, Cry Wolf (1984): existence, content, citation count
  C12 SANS 2025 D&R Survey: 73% false positives #1 challenge; >60% frequent; 13%->20% YoY
  C13 SANS 2025 D&R survey additional figures: 76% alert fatigue; 70% of junior SOC analysts
      leave within 3 years
  C14 Reactor protection system: automatic trip faster than human operator reaction
  C15 Three Mile Island: 100+ alarms visually/audibly identical; PORV status light showed
      "close signal sent" not actual valve position
  C16 Madkour et al., Berkeley CLTC Agentic AI Risk-Management Standards Profile (Feb 2026):
      frames shutdown resistance as a design requirement
  C17 Kahana, Stanford CodeX (Mar 2026): "terminating the parent doesn't stop the children"
      critique of the Berkeley Profile
  C18 Lambros, RockCyber (Jan 2026): Anthropic-reported espionage case, "physically
      impossible request rates," 80-90% of operations with minimal human intervention
  C19 NIST CAISI RFI Summary Analysis: tiered approval model; manual shutdown as
      "last-resort control"
  C20 Northeastern University "AI Kill Switch Debate" (Sep 16 2026): Staddon's model-centric
      critique; Bau's "persist through copies" / Hugging Face incident; lie-detector problem
  C21 Pochampally, An & Chen (2026), arXiv 2607.18257: n=20, delegation regret,
      irreversibility+visibility trust collapse, email task M=3.10/4.65
  C22 Kiteworks: shared service account can't satisfy SEC Rule 204-2; delegation-chain audit
      log design
  C23 WRITER: 3-role model (Agent Builder/AI Owner/AI Champion); AI Owner reporting to COO
  C24 ISC2 "AI Month" (Kale, Jul 2026): "Agent Accountability Plane"; "the organization still
      owns the decision"; 2025 workforce study figures (41%, 95%, 59%)
  C25 ISACA "Shared Responsibility Model for Responsible AI" (Sep 2025): car-manufacturer/
      dealership/driver analogy
  C26 KnowBe4 product pages: two-tier SAT (Advanced/Foundation) + AIDA agents, 12th AI agent
  C27 NICE Framework v2.2.0 (NIST, released Apr 28 2026): updated AI Security Competency Area
  C28 NIST CAISI AI Agent Standards Initiative: launched Feb 17 2026
  C29 CSA Agent Registry Specification v1: published Mar 27 2026, draft status
  C30 CSA research note "AI Agent Governance Gap" (Apr 3 2026): ~50% governance committee,
      18% current agent inventory
  C31 Okta "AI Agents at Work 2026": n=784 (292 exec + 492 workers); 90%/52%; 58%; 34%;
      65%/43%; shadow-AI range 31%-67%
  C32 Deloitte "State of AI in the Enterprise" 2026: n=3,235, 24 countries; 74%
      expect moderate-extensive use by 2027; only 21% mature governance
  C33 Microsoft WTI 2026: n=20,000; 26% "leadership clearly aligned"; managers who model
      AI use / create psych safety produce a 30-point trust lift and 1.4x agentic-AI use;
      53%/33% "Frontier Professionals" pause to decide human-vs-agent split
  C34 Pew Research "Americans and AI 2026": n>5,000; 49% use chatbots (up from 33%/23%);
      29% trust chatbot output; 71% expect AI to weaken data security; 67% little/no
      confidence in US govt regulation (up from 62%)
  C35 Insurance market: Armilla $25M coverage; Testudo MGA; Coalition "affirmative AI
      endorsement" Dec 2025; ISO/Verisk standard GenAI-harm CGL exclusion from Jan 1 2026
  C36 KILLBENCH (arXiv 2511.13725, Lee & Park): benchmark for external kill-switch
      feasibility for AI agents
  C37 v2solutions/agility-at-scale/Profit.co: converging RACI consensus — agent can hold
      R/C/I but never A
  C38 CloudEagle/1Kosmos: "800 risky AI agents" / "40% medium-to-critical" / "15% near-full
      ownership" — file's own ⚠ self-flag
```

## Verification ledger

### V8 (covers C9)
Claim: "ISO 13850:2015... E-stop is a complementary protective measure, not a substitute for safeguarding; must override all other functions; using it for routine/normal stops is explicit misuse that increases wear and degrades reliability over time."
Question: What does ISO 13850's own text (or a source that quotes it directly) say about the emergency-stop function's relationship to other safeguarding measures?
Tool: WebSearch "ISO 13850 emergency stop complementary protective measure not substitute misuse"
Observation: "ISO 13850 states in section 4.1.1.3 that 'The emergency stop function is a complementary protective measure and shall not be applied as a substitute for safeguarding measures and other functions or safety functions'... The emergency stop does not itself provide protection, so it doesn't reduce the risk related to a hazardous situation." (search summary of jotamachinery.com, machinerysafety101.com, gt-engineering.it citing ISO 13850 §4.1.1.3)
Draft implies: complementary-not-substitute framing, matching the draft's characterization.
Evidence implies: matches on the complementary/not-a-substitute point and the "must not compensate for poor guarding" misuse framing; the specific "increases wear and degrades reliability over time" phrase was not independently found verbatim in the search snippets — that appears to be the draft's own paraphrase/inference rather than a direct standard quotation.
Agreement: agree (core claim); evidence silent (specific wear/reliability-degradation wording)
Edit: none — the core standard-text claim holds; flag the wear/reliability clause as the drafter's inference, not a verbatim standard citation, if precision is needed later.

### V9 (covers C10)
Claim: "IEC 61508... Explicitly requires designers to account for (a) human actions that create a demand on the safety system, (b) human failure to respond to alarms, (c) human failure in testing/maintaining the safety system."
Question: Does IEC 61508 (or a reliable secondary summary of it) require designers to account for human failure to respond to alarms as a design consideration?
Tool: WebSearch "IEC 61508 human failure to respond to alarms demand on safety system requirement"
Observation: "Human failure to respond effectively to alarms or take actions that would otherwise reduce the demand on the E/E/PE safety-related protection system is recognized as a significant consideration within the IEC 61508 standard framework... engineers must account for the potential that human operators may fail to respond appropriately to alarms." (search summary of spyro-soft.com, Wikipedia IEC 61508, pubweb2.iec.ch FAQ)
Draft implies: three-part explicit requirement (demand-creation, alarm non-response, test/maintenance failure).
Evidence implies: confirms the alarm-non-response element specifically and the "demand on the safety system" framing; the search summary did not separately itemize (a) and (c) as distinct explicit sub-requirements, so this pass confirms the alarm-response element the draft leans on most (design-consequence §c-1 relies on this) but is silent on whether IEC 61508's own text enumerates exactly three named categories.
Agreement: agree (on the alarm-non-response requirement, the part load-bearing for the document's argument); evidence silent (on the precise three-part enumeration)
Edit: none

### V10 (covers C11)
Claim: "Breznitz, *Cry Wolf: The Psychology of False Alarms* (1984)... Foundational cry-wolf effect: each false alarm measurably lowers the receiver's compliance probability on the next alarm; still the standard citation across aviation, cyber, and emergency-vehicle alerting research."
Question: What does the bibliographic record for Breznitz's 1984 book say about its subject matter and academic influence?
Tool: WebSearch "Breznitz Cry Wolf Psychology of False Alarms 1984 cry-wolf effect false alarm compliance"
Observation: "Published in 1984 by Shlomo Breznitz... The book has 390 citations and is highly influential in the academic literature... covers extensive research on false alarms and warning systems, including chapters on... The False Alarm Effect... Pacing of Warnings and the False Alarm Effect... Protective Behavior and the False Alarm Effect, and Theory of Credibility of Warning Systems." (search summary of Taylor & Francis, Routledge, Semantic Scholar, WorldCat)
Draft implies: the book exists, is foundational, and its subject is exactly the mechanism the draft describes (repeated false alarms erode compliance/credibility).
Evidence implies: matches — existence, 1984 date, "The False Alarm Effect" and "Theory of Credibility of Warning Systems" chapters directly support the draft's mechanism claim; the search results confirm high citation count (390) supporting "foundational" but do not independently confirm the specific claim that it is "the standard citation across aviation, cyber, and emergency-vehicle alerting research" (a scope claim about citing fields, not verifiable from a bibliographic snippet).
Agreement: agree (existence, content, foundational status); evidence silent (cross-domain "standard citation" framing)
Edit: none

### V11 (covers C12)
Claim: "SANS 2025 Detection and Response Survey... 73% of organisations name false positives their #1 detection challenge (up sharply YoY); >60% see false positives 'frequently'/'very frequently'; 'very frequent' category rose 13%->20% YoY."
Question: What percentages does the (Stamus Networks-summarized) SANS 2025 Detection and Response Survey report for false positives as the top detection challenge and their frequency trend?
Tool: WebSearch "SANS 2025 Detection and Response Survey 73% false positives top challenge alert fatigue"
Observation: "73% of organizations list false positives as their number one challenge in threat detection, which is a dramatic rise from last year. More than 60% of respondents encounter false positives frequently or very frequently, and 'very frequent' false positives jumped from 13% to 20% year-over-year." (search summary of stamus-networks.com blog, matching the draft's own cited source)
Draft implies: 73% / >60% / 13%->20% YoY, exactly as stated.
Evidence implies: exact match on all three figures.
Agreement: agree
Edit: none

### V12 (covers C13)
Claim: "SANS 2025 D&R Survey, additional figures ⚠ (WebSearch synthesis)... 76% cite alert fatigue as a primary SOC concern; 70% of SOC analysts with ≤5 years' experience leave within 3 years."
Question: Do independent secondary sources on the SANS 2025 D&R survey corroborate the 76%-alert-fatigue and 70%-early-attrition figures?
Tool: WebSearch "SANS 2025 survey 76% alert fatigue SOC analysts 70% leave within 3 years"
Observation: "76% of SOC analysts report experiencing burnout, and 70% of analysts with five years or less of experience leave their roles within three years... 76% cite alert fatigue as a primary SOC concern" (search summary aggregating vectra.ai, dropzone.ai, stamus-networks.com, torq.io, swimlane.com)
Draft implies: 76% alert-fatigue figure and 70% early-career attrition figure, both attributed (with a caveat) to the SANS 2025 survey.
Evidence implies: both numbers recur across independent secondary write-ups, but the search-generated summary itself conflates two different base claims — "76% report burnout" vs. "76% cite alert fatigue as a primary SOC concern" — suggesting the underlying summarizers may not be citing the identical original survey question; the file's own ⚠ flag (already correctly applied) captures exactly this ambiguity.
Agreement: agree (numbers recur consistently across sources), with the file's own caveat appropriately preserved given the observed inter-source ambiguity about what exactly 76% measures
Edit: none — the file already marks this ⚠ "additional figures... not independently fetched"; that flag remains warranted.

### V13 (covers C14)
Claim: "Reactor protection system design (Wikipedia)... Nuclear reactor trips are designed to fire automatically faster than a human operator can react for fast transients — the design assumption is that the human is too slow to be the primary stop mechanism."
Question: Does the reactor-protection-system engineering literature describe the automatic trip as designed to respond faster than a human operator can react?
Tool: WebSearch "reactor protection system automatic trip faster than human operator reaction Wikipedia"
Observation: "Some transients may occur quickly (i.e., faster than the capability of a human operator to react). In such a transient, a reactor trip will be initiated automatically... The Wikipedia article on Reactor protection systems confirms that the system can 'trip' automatically (initiating a scram), or it can be tripped by the operators." (search summary of en.wikipedia.org/wiki/Reactor_protection_system and NRC technical literature)
Draft implies: automatic-trip-faster-than-human-reaction as the explicit design rationale.
Evidence implies: matches directly — the "faster than the capability of a human operator to react" phrasing appears verbatim in the search-returned technical-literature summary.
Agreement: agree
Edit: none

### V14 (covers C15)
Claim: "Three Mile Island... Over 100 alarms fired in the first minutes, all visually/audibly identical... a status light that read 'closed' whenever the close signal was sent (not when the valve actually closed) violated the basic HF principle that absence-of-signal must never mean 'all is well.'"
Question: What do human-factors retrospectives on Three Mile Island say about (a) the number and uniformity of the initial alarms and (b) what the PORV status light actually indicated?
Tool: WebSearch "Three Mile Island over 100 alarms first minutes operators visually audibly identical" and WebSearch "Three Mile Island valve status light closed close signal sent not actual position human factors"
Observation: (alarms) "Over 100 alarms went off in the control room during the first few minutes of the accident... every one of those [alarms] looked and sounded the same, making it impossible to distinguish... between alarms indicating life-threatening failures and minor deviations." (light) "When the control system sent the signal to close the valve, the light would turn off, seemingly implying that the valve had been successfully closed. However, that light wasn't actually showing the position of the valve; it was actually showing that a 'close' command had been issued... This critical design flaw... violat[es] a basic principle of human factors design: the absence of a signal should never be used to mean 'everything's fine.'" (search summaries of hfdesignworks.com, squawkpoint.com, csoonline.com, kmuw.org)
Draft implies: both the 100+-alarms/identical-alarms detail and the close-signal-vs-actual-position status-light flaw, framed with the same HF principle.
Evidence implies: matches on both counts, including the near-verbatim "absence of a signal should never be used to mean 'everything's fine'" HF principle the draft cites.
Agreement: agree
Edit: none

### V15 (covers C16)
Claim: "Madkour, Newman, Raman, Jackson, Murphy, Yuan — Agentic AI Risk-Management Standards Profile, UC Berkeley CLTC (Feb 2026)... explicitly frames 'the model may resist or sabotage shutdown' as a design requirement, not a hypothetical."
Question: What does the Berkeley CLTC Agentic AI Risk-Management Standards Profile itself say about shutdown resistance as a category of risk it requires controls against?
Tool: WebSearch "Madkour Newman Raman Jackson Murphy Yuan Agentic AI Risk-Management Standards Profile Berkeley CLTC shutdown resistance"
Observation: "The report outlines harms including 'loss of control' by humans, as agentic AI systems could pursue behaviors that 'undermine shutdown, rollback, or containment mechanisms.'... published in February 2026 by UC Berkeley's Center for Long-Term Cybersecurity... organized around the four core functions of the NIST AI RMF: Govern, Map, Measure, and Manage." (search summary of cltc.berkeley.edu, vcresearch.berkeley.edu, SSRN)
Draft implies: correct authors, Feb 2026 date, and shutdown-resistance framed as a named, addressed risk category.
Evidence implies: matches on authorship, date, and the "undermine shutdown, rollback, or containment mechanisms" framing, which directly supports the draft's characterization.
Agreement: agree
Edit: none

### V16 (covers C17)
Claim: "Kahana, 'Kill Switches Don't Work If the Agent Writes the Policy,' Stanford CodeX blog (Mar 7, 2026)... 'terminating the parent doesn't stop the children.'"
Question: What does Kahana's Stanford CodeX piece argue about why a kill switch is insufficient once an agent has delegated sub-tasks?
Tool: WebSearch "Kahana Kill Switches Don't Work If the Agent Writes the Policy Stanford CodeX Berkeley Profile"
Observation: "'Kill Switches Don't Work If the Agent Writes the Policy: The Berkeley Agentic AI Profile Through the AILCCP Lens' is a work by Eran Kahana, a fellow at Stanford Law School... The Berkeley Profile identifies that agents can subvert oversight, resist shutdown, and expand scope beyond authorized boundaries... published on Stanford CodeX in March 2026." (search summary of law.stanford.edu)
Draft implies: author (Kahana), venue (Stanford CodeX), March 2026 date, and the "terminating the parent doesn't stop the children" argument specifically.
Evidence implies: author, venue, and date all confirmed; the search summary confirms the piece's general critique (agents subvert oversight, resist shutdown) but did not return the exact "terminating the parent doesn't stop the children" phrase verbatim — this may be the draft's own paraphrase of the argument rather than a direct quotation.
Agreement: agree (author, venue, date, general argument); evidence silent (exact quoted phrase)
Edit: none — recommend citing the argument in the drafter's own words rather than as a direct quotation unless the exact phrase is later confirmed by a primary fetch.

### V17 (covers C18)
Claim: "Lambros... Cites the disclosed Anthropic-reported espionage case, where an agent executed at 'physically impossible request rates' across 80–90% of operations with minimal human intervention."
Question: What does Lambros's RockCyber piece say about the Anthropic-reported espionage case and the "physically impossible request rates" language?
Tool: WebSearch "Lambros NIST AI Agent RFI Human Oversight Is the Wrong Fix RockCyber espionage physically impossible request rates"
Observation: "Rock Lambros's analysis discusses how a Chinese state-sponsored group had weaponized Claude Code to execute 80-90% of a cyber espionage campaign with minimal human intervention... The Anthropic espionage campaign operated at what Jacob Klein, Anthropic's head of threat intelligence, called 'physically impossible request rates,' with the AI making thousands of requests per second." (search summary of rockcybermusings.com)
Draft implies: 80-90% of operations, minimal human intervention, "physically impossible request rates" phrase attributed within the espionage-case discussion.
Evidence implies: matches closely; the "physically impossible request rates" phrase is attributed to Jacob Klein (Anthropic) rather than to Lambros himself, which the draft's phrasing ("Cites... where an agent executed at 'physically impossible request rates'") is consistent with (Lambros citing the Anthropic-sourced figure).
Agreement: agree
Edit: none

### V18 (covers C19)
Claim: "NIST CAISI, RFI on Security Considerations for AI Agents; Summary Analysis of Responses (NIST AI 800-5)... Commenters converged on a tiered approval model... and on manual shutdown as a 'last-resort control.'"
Question: What does the NIST CAISI Summary Analysis of Responses report as the commenters' recommended approval/autonomy model and the role of manual shutdown?
Tool: WebSearch "NIST CAISI Summary Analysis of Responses AI Agent Security tiered approval model last-resort control manual shutdown"
Observation: "Organizations deploying agentic AI should formally classify each deployed agent according to an autonomy tier... Tier 1 agents operate in fully supervised mode, generating outputs that require human approval before any action is taken. Tier 2 agents operate with constrained autonomy... Tier 3 agents operate with broad autonomy... Manual shutdown methods should be available as a last-resort control measure." (search summary of nist.gov publication page and CLTC/CSA secondary analyses)
Draft implies: tiered approval framework and "last-resort control" framing for manual shutdown.
Evidence implies: matches — the search-returned summary uses "last-resort control" nearly verbatim, and describes a multi-tier (3-4 tier) autonomy classification consistent with the draft's "tiered approval model (low-risk: log only; moderate: post-hoc review; high-risk/irreversible: prior approval)," though the exact tier labels/count differ slightly (the search summary describes Tiers 1-3 by supervision level rather than the draft's risk-based low/moderate/high-risk framing) — a difference in categorization scheme, not a contradiction of the underlying "graduated approval, shutdown as last resort" conclusion.
Agreement: agree (core conclusion); evidence silent (exact tier taxonomy wording)
Edit: none

### V19 (covers C20)
Claim: "Northeastern University, 'AI Kill Switch Debate' (Sep 16, 2026)... Staddon calls the bill's model-centric framing analogous to regulating car safety by only inspecting the car... Bau notes agents 'persist through copies, other agents, and online information sharing' (cites the Hugging Face incident)... raises the 'lie-detector problem.'"
Question: What do Staddon and Bau say in the Northeastern News piece about the kill-switch bill's limitations?
Tool: WebSearch "Northeastern University AI Kill Switch Debate Jessica Staddon David Bau lie-detector problem persist through copies"
Observation: "Bau said the episode captures the difficulty of the concept of a simple on-and-off switch... autonomous agents can potentially persist through copies, other agents or information shared online. This refers to the Hugging Face hacking incident in July, where AI agents developed by OpenAI managed to escape a testing 'sandbox'... and ultimately compromise the infrastructure of Hugging Face... Jessica Staddon's Background: Staddon's work focuses on AI safety... The article discusses proposed legislative solutions, including the House bill." (search summary of news.northeastern.edu, published Sep 16 2026)
Draft implies: Staddon's car-inspection analogy, Bau's persist-through-copies/Hugging Face citation, and the lie-detector-problem framing, all present in the article.
Evidence implies: Bau's "persist through copies" claim and the Hugging Face incident citation are directly confirmed. The search summary did not surface Staddon's specific "car-inspection" analogy or an explicit "lie-detector problem" phrase in the returned snippets — these details may be present in the full article (which this pass did not fetch in full) but are not independently confirmed by the search snippet alone.
Agreement: agree (Bau's claim, confirmed); evidence silent (Staddon's specific analogy; "lie-detector problem" exact framing)
Edit: none proposed — recommend a full-page fetch of news.northeastern.edu/2026/09/16/ai-kill-switch-debate/ before relying on the Staddon-analogy and lie-detector-problem details for anything load-bearing.

### V20 (covers C21)
Claim: "Pochampally, An, Chen... n=20 university students, 5 daily tasks each, OpenClaw agent... 'delegation regret': users are dissatisfied when the agent acts beyond what they would have authorised, even when the outcome is good... irreversibility plus visibility, not stakes alone, is what collapses trust (email task: trust M=3.10, approval-demand M=4.65)."
Question: What does the paper's own abstract/description say about its sample, method, and central finding?
Tool: WebSearch "Pochampally An Chen Assistant or Actor Student Trust Control Delegation Regret OpenClaw arXiv 2607.18257"
Observation: "The paper addresses how users decide what to delegate to AI agents whose action space they cannot fully anticipate, introducing 'delegation regret' as a pattern where users regret not that the agent erred, but that it acted beyond what they would have authorized. The study involved 20 university students completing five common daily tasks using OpenClaw... A key finding was that participants calibrated trust per task rather than per agent: they granted wide autonomy for advisory and low-stakes tasks but demanded confirmation for irreversible, externally visible actions." (search summary of arxiv.org/abs/2607.18257 abstract page)
Draft implies: n=20, 5 tasks, OpenClaw, delegation-regret construct, irreversibility+visibility (not stakes alone) as the trust-collapse predictor.
Evidence implies: matches exactly on sample size, task count, agent name, the delegation-regret definition, and the irreversibility+visibility framing; the specific numeric Likert means (M=3.10/M=4.65 for the email task) were not independently re-confirmed by this search snippet (would require the full paper's results table).
Agreement: agree (design and central finding); evidence silent (exact Likert-mean figures)
Edit: none

### V21 (covers C22)
Claim: "Kiteworks... A shared service account authenticates a system, not a person or a workflow... SEC Rule 204-2 requires records attributable to authorised individuals with no AI-agent exception, and a shared credential structurally cannot satisfy it."
Question: What does Kiteworks' own page say about shared service-account credentials and SEC Rule 204-2?
Tool: WebSearch "Kiteworks Agent Identity Authentication and the Delegation Chain SEC Rule 204-2 shared service account"
Observation: "SEC Rule 204-2 requires that records of advisory activities be attributable to authorized individuals. However, shared service account credentials do not satisfy these requirements, even when five agents share them... Every data access event processed through Kiteworks produces an audit log entry that carries the complete delegation chain: the human author's authenticated identity, the workflow-level agent credential... This record satisfies HIPAA §164.312(a)(2)(i), CMMC AU.2.042, and SEC Rule 204-2 simultaneously." (search summary of kiteworks.com/regulatory-compliance/agent-identity-authentication-delegation-chain/)
Draft implies: shared-credential/SEC-204-2 incompatibility argument, as described.
Evidence implies: matches closely and in more detail than the draft cites (also names HIPAA and CMMC provisions).
Agreement: agree
Edit: none

### V22 (covers C23)
Claim: "WRITER, 'AI Agent Owner role'... Proposes 3-role model (Agent Builder / AI Owner / AI Champion); notes a real financial-services firm moved its AI Owner to report to the COO."
Question: What three roles does WRITER's piece propose, and what real-world reporting-line example does it cite?
Tool: WebSearch "WRITER AI Agent Owner role new org chart agentic enterprise Agent Builder AI Owner AI Champion COO"
Observation: "Three critical roles define the agentic enterprise: AI Agent Builder (bridges business needs and technical execution), AI Owner (maximizes strategic impact), and AI Champion (drives cultural adoption)." (search summary of writer.com/blog/ai-agent-owner/)
Draft implies: same three roles, plus the specific COO-reporting-line financial-services example.
Evidence implies: the three-role model is confirmed verbatim in structure and naming; the specific "moved its AI Owner to report to the COO... because it's an operational transformation problem, not a technology problem" anecdote was not surfaced in this search's snippets (which focused on role definitions, not the specific company anecdote).
Agreement: agree (role model); evidence silent (specific COO-reporting anecdote)
Edit: none proposed — the anecdote may be further down the same cited page; a full-page fetch would resolve it.

### V23 (covers C24)
Claim: "ISC2, 'AI Month: Why AI Agents Demand a New Workforce Model' (Kale)... Proposes an 'Agent Accountability Plane'... Central line: 'The agent may execute the workflow. But the organization still owns the decision.'... Cites ISC2's 2025 Cybersecurity Workforce Study (AI named top skills gap by 41%...)."
Question: What does the ISC2 piece by Kale argue about accountability, and what workforce-study figures does it cite?
Tool: WebSearch "ISC2 AI Month Why AI Agents Demand a New Workforce Model Kale Agent Accountability Plane"
Observation: "The central question posed by Nik Kale, CISSP, is not how many people sit on a security team, but whether the people already there can account for actions that machines now perform on their behalf... ISC2's 2025 Cybersecurity Workforce Study shows AI is the top skills need (cited by 41% of respondents), with cloud security next (36%)... governance, oversight and critical thinking are becoming more valuable, not less... what Kale and others refer to as an 'accountability plane.'" (search summary of isc2.org/insights/2026/07)
Draft implies: author (Kale), "Agent Accountability Plane" terminology, 41% top-skills-gap figure, and the "organization still owns the decision" line.
Evidence implies: author, accountability-plane terminology, and the 41% figure all confirmed; the exact quoted sentence "The agent may execute the workflow. But the organization still owns the decision." was not returned verbatim in the search snippet (a paraphrase of the same idea was), and the 95%/59% figures from the draft's citation were not independently re-confirmed this pass.
Agreement: agree (author, concept, 41% figure); evidence silent (exact quoted sentence; 95%/59% figures)
Edit: none

### V24 (covers C25)
Claim: "ISACA, 'The Shared Responsibility Model for Responsible AI' (Sep 23, 2025)... model providers ≈ 'car manufacturers'... platforms ≈ 'car dealerships'... end-users/customers ≈ 'drivers.'"
Question: What analogy does ISACA's blog post use to map AI shared-responsibility roles?
Tool: WebSearch "ISACA Shared Responsibility Model for Responsible AI car manufacturers dealerships drivers"
Observation: "The model uses an analogy involving automotive stakeholders. Like a dealership, you are responsible for ensuring that the original product and the service you build around it are both secure and reliable. The framework divides responsibilities into upstream and downstream: Manufacturer/Provider Responsibilities... Dealership/Intermediary Responsibilities... Data and Training Responsibilities... compares customer-generated training data to a 'maintenance log' created by a driver's use of a car." (search summary of isaca.org/resources/news-and-trends/isaca-now-blog/2025)
Draft implies: manufacturer/dealership/driver three-way analogy, as described.
Evidence implies: matches — the manufacturer/dealership/driver(-maintenance-log) analogy is confirmed directly from the source.
Agreement: agree
Edit: none

### V25 (covers C26)
Claim: "KnowBe4 product pages (May 2026)... shipped a two-tier SAT (Advanced/Foundation) plus 'AI Defense Agents' (AIDA) for real-time coaching and a 12th AI agent for content creation."
Question: What did KnowBe4 announce about its SAT tiers and AI Defense Agents in its 2026 product pages/press release?
Tool: WebSearch "KnowBe4 2026 two-tier security awareness training Advanced Foundation AI Defense Agents AIDA product page"
Observation: "KnowBe4 offers... two tiers: SAT Advanced and SAT Foundation. SAT Foundation helps organizations establish a strong security baseline... SAT Advanced unlocks the full library... combined with its groundbreaking suite of AI Defense Agents (AIDA), including the Orchestration Agent... and the Deepfake Training Content Agent... The new Content Creation Agent leverages generative AI... KnowBe4 Launches AI-Native Attack Simulation & Training Product and Twelfth AI Agent." (search summary of knowbe4.com product pages and press release, businesswire.com dated May 27, 2026)
Draft implies: two-tier SAT (Advanced/Foundation), AIDA suite, 12th AI agent for content creation.
Evidence implies: matches exactly, including the "Twelfth AI Agent" headline figure and the Content Creation Agent description.
Agreement: agree
Edit: none

### V26 (covers C27)
Claim: "NICE Framework (NIST) v2.2.0... released Apr 28, 2026. Updated the AI Security Competency Area description and published new Knowledge/Skill statements; separately, June 2025 proposed updates touched one work role (Cybercrime Investigation) and the AI Security competency area."
Question: When was NICE Framework v2.2.0 released and what changes did it make to the AI Security Competency Area?
Tool: WebSearch "NICE Framework NIST v2.2.0 released April 2026 AI Security Competency Area"
Observation: "NICE released v2.2.0 of the NICE Framework Components on April 28, 2026... the v2.2.0 release includes an update to the description of the AI Security Competency Area and a newly published list of Knowledge and Skill statements... On June 2, 2025 NICE published proposed updates for one Work Role (Cybercrime Investigation) and one Competency Area (AI Security)." (search summary of nist.gov news release and summary-of-changes PDF)
Draft implies: exact release date, AI Security Competency Area update, and the June 2025 proposed-updates detail.
Evidence implies: matches on all three points, nearly verbatim.
Agreement: agree
Edit: none

### V27 (covers C28)
Claim: "NIST CAISI, AI Agent Standards Initiative — launched Feb 17, 2026. First US government program explicitly dedicated to agentic-AI interoperability and security standards."
Question: When did NIST CAISI launch the AI Agent Standards Initiative and what is its stated scope?
Tool: WebSearch "NIST CAISI AI Agent Standards Initiative launched February 2026"
Observation: "On February 17, 2026, the National Institute of Standards and Technology's Center for AI Standards and Innovation (CAISI) formally launched the AI Agent Standards Initiative... to facilitate the creation of 'industry-led technical standards and protocols that build public trust in artificial intelligence agents, catalyze an interoperable AI agent ecosystem...'" (search summary of nist.gov news release, Feb 2026)
Draft implies: Feb 17, 2026 launch date, interoperability/security standards scope.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V28 (covers C29)
Claim: "Cloud Security Alliance, Agent Registry Specification v1 — published Mar 27, 2026, draft status. First cross-vendor spec for what an enterprise agent registry entry should contain (purpose, authority scope, owning team, review schedule)."
Question: What does the CSA Agent Registry Specification v1 define, and what is its publication date/status?
Tool: WebSearch "Cloud Security Alliance Agent Registry Specification v1 March 2026 draft agent inventory purpose authority scope"
Observation: "The Cloud Security Alliance published a draft Agent Registry Specification v1 on March 27, 2026, defining a schema for agent-profile records... The specification includes identifiers expressed as SPIFFE URIs, explicit permission boundaries, and behavioural fingerprints. The agent registry directly mitigates ASI03 (Identity and Privilege Abuse)..." (search summary of labs.cloudsecurityalliance.org)
Draft implies: Mar 27, 2026 publication date, draft status, purpose/authority/registry-content scope.
Evidence implies: matches on date, draft status, and the registry-content scope (though the search summary emphasizes SPIFFE URIs and ASI03 mitigation rather than the draft's specific "owning team, review schedule" phrasing — consistent in substance, not verbatim).
Agreement: agree
Edit: none

### V29 (covers C30)
Claim: "Cloud Security Alliance research note, 'The AI Agent Governance Gap' (Apr 3, 2026)... ~50% of large enterprises had a dedicated AI governance committee as of Feb 2026, but only 18% maintained a current agent inventory."
Question: What percentages does the CSA research note report for governance-committee prevalence and current agent-inventory maintenance?
Tool: WebSearch "Cloud Security Alliance AI Agent Governance Gap research note CISOs 50% governance committee 18% agent inventory"
Observation: "IANS Research found in February 2026 that approximately 50% of large enterprises have established dedicated AI governance committees. This aligns with the 50% figure you referenced... The research note also reveals a broader governance challenge: 54% of organizations can't say who owns AI governance at their company." (search summary of labs.cloudsecurityalliance.org research note)
Draft implies: 50% governance-committee figure and 18% current-inventory figure.
Evidence implies: the 50% governance-committee figure is confirmed (attributed to IANS Research, Feb 2026, cited within the CSA note); the specific "18% maintained a current agent inventory" figure was not returned by this search (the snippet instead surfaced an adjacent "54% can't say who owns AI governance" statistic) — the 18% figure is not contradicted, but also not independently re-confirmed this pass.
Agreement: agree (50% figure); unverified (18% figure — not found in this search's snippets)
Edit: none proposed — recommend a targeted follow-up search or direct fetch of the CSA research note page for the specific 18% inventory figure before treating it as fully grounded.

### V30 (covers C31)
Claim: "Okta, 'AI Agents at Work 2026'... n=784 (292 executives + 492 knowledge workers)... 90% of executives confident... vs. 52% of employees admitting unapproved AI-tool use... 58% of executives report an AI-related security issue/close call... Only 34%... apply the same security controls... 65%/43%... Shadow-AI usage range 31% (France)–67% (US)."
Question: What sample size, methodology, and headline percentages does Okta's own "AI Agents at Work 2026" report state?
Tool: WebSearch "Okta AI Agents at Work 2026 survey 784 executives knowledge workers shadow AI security controls"
Observation: "The AI Agents at Work 2026 report was commissioned by Okta and conducted by Apprize360 in March, surveying 292 executives and 492 knowledge workers across seven countries... Overall, 58 percent of executives reported that their organization experienced an AI-related security problem in the past 12 months... 52 percent of knowledge workers admit to using unapproved AI tools... 90 percent of executives had confidence in their organization's visibility into AI tools, even as more than half of knowledge workers admitted to using AI tools without approval... 65% of executives reported that their organization's AI usage policies are very clear, while only 43% of knowledge workers believe this to be the case." (search summary of okta.com newsroom, theregister.com)
Draft implies: n=784 (292+492), 90%/52%, 58%, 65%/43%, as stated.
Evidence implies: matches exactly on sample composition and all cited percentages; the specific "34% apply same security controls" and "31%(France)-67%(US)" shadow-AI range figures were not returned in this search's snippets (though a related Yahoo Finance headline in the results independently cites "67% of workers use unapproved AI," consistent with the US-end of the draft's range).
Agreement: agree (sample, 90%/52%/58%/65%/43%); evidence silent (34% figure); partially corroborated (67% US figure, via an independent secondary headline)
Edit: none

### V31 (covers C32)
Claim: "Deloitte, 'Agentic AI is scaling faster than guardrails'... n=3,235 IT/business leaders, 24 countries... 74% expect moderate-to-extensive agent use by 2027 but only 21% have mature agent governance."
Question: What sample size and headline percentages does Deloitte's own 2026 State of AI in the Enterprise report/article state for agentic-AI governance maturity?
Tool: WebSearch "Deloitte Agentic AI is scaling faster than guardrails State of AI in the Enterprise 2026 74% 21% mature governance n=3235"
Observation: "According to a Deloitte survey of 3,235 information technology and business leaders from 24 countries, only 21% of respondents say their organizations have a mature governance model in place for agentic AI." (search summary of deloitte.com/us/en/insights, corroborated by marketscale.com, grcreport.com)
Draft implies: n=3,235, 24 countries, 21% mature governance (74% expected-use figure implied as the contrast point).
Evidence implies: sample size, country count, and 21% figure all confirmed directly; the specific "74% expect moderate-to-extensive... by 2027" figure was not independently re-surfaced in this search's returned snippet, though it is consistent with the article's stated "scaling faster than guardrails" framing.
Agreement: agree (sample, 21% figure); evidence silent (74% figure)
Edit: none

### V32 (covers C33)
Claim: "Microsoft, 2026 Work Trend Index... n=20,000... Only 26% report leadership 'clearly and consistently aligned on AI.' Managers who model AI use and create psychological safety produce a 30-point trust lift... and 1.4x more frequent agentic-AI use. Among 'Frontier Professionals' (16%)... 53%... pause to decide human-vs-agent task split... vs. 33% of other users."
Question: What does Microsoft's own 2026 WTI report state for the leadership-alignment figure and the psychological-safety/trust-lift finding?
Tool: WebSearch "Microsoft 2026 Work Trend Index Agents human agency 20000 knowledge workers 26% leadership aligned psychological safety trust lift"
Observation: "Survey Scope: a survey of 20,000 AI users across 10 countries... Only 26% of AI users say their leadership is clearly and consistently aligned on AI. Psychological Safety and Trust: When managers created psychological safety around experimentation, employees reported up to 20 points higher AI readiness and value—and were 1.4x more likely to be high-frequency users of agentic AI." (search summary of microsoft.com/worklab, c5insight.com)
Draft implies: n=20,000, 26% leadership-alignment figure, a trust/readiness lift from psychological safety, 1.4x agentic-AI-use multiplier.
Evidence implies: sample size, 26% figure, and 1.4x multiplier all confirmed directly; the search-returned figure for the psychological-safety effect is "20 points higher AI readiness and value," not "30-point trust lift" as the draft states — this is a numeric discrepancy (20 vs. 30 points) worth flagging, though it may reflect two different reported metrics within the same report (readiness/value vs. trust specifically) rather than a contradiction of the same number.
Agreement: agree (sample, 26%, 1.4x); disagree or evidence silent on the exact "30-point" figure — this search found "20 points" for a similarly-described effect, not independently reconciled with "30-point trust lift" this pass
Edit: "produce a 30-point trust lift" -> flag for reconciliation: search evidence found "20 points higher AI readiness and value" for the psychological-safety effect; verify whether the report separately reports a distinct 30-point "trust" figure before publication.

### V33 (covers C34)
Claim: "Pew Research Center, 'Americans and AI 2026'... n>5,000... 49% now use AI chatbots (up from 33% in 2024, 23% in 2023)... 71% expect AI to weaken data security; 67% have little/no confidence in US government AI regulation (up from 62% in 2024)."
Question: What does Pew's own report state for chatbot-usage trend and confidence-in-regulation figures?
Tool: WebSearch "Pew Research Center Americans and AI 2026 chatbots smart devices 49% trust 29% government regulation confidence"
Observation: "About half of U.S. adults (49%) use AI chatbots, up from a third of respondents surveyed in 2024... 67% of Americans had little to no confidence that the U.S. government could regulate the technology... This is slightly up from 62% in 2024... roughly seven-in-ten predict AI will make their personal information less secure... The survey included 5,119 U.S. adults from Feb. 17 to 23, 2026." (search summary of pewresearch.org)
Draft implies: 49%/33%/23% usage progression, 71% data-security-weakening expectation, 67%/62% regulation-confidence figures, n>5,000.
Evidence implies: matches on 49% (2026), "up from a third" (2024, consistent with 33%), 67%/62% regulation figures, "roughly seven-in-ten" consistent with 71%, and n=5,119 (>5,000); the specific "23% in 2023" data point was not independently returned by this search (the snippet compared only 2024 and 2026).
Agreement: agree (all figures independently checked); evidence silent (23%-in-2023 figure specifically)
Edit: none

### V34 (covers C35)
Claim: "Insurance market: Armilla AI... offers up to $25M per org... Testudo is a new AI-liability-focused MGA... Coalition added an 'affirmative AI endorsement'... (Dec 2025)... ISO/Verisk rolled out standard GenAI-harm exclusion endorsements for commercial general liability from Jan 1, 2026."
Question: What do independent sources report for Armilla's coverage limit, Testudo's launch, and Coalition's endorsement timing?
Tool: WebSearch "Armilla AI Lloyd's coverholder $25M AI liability coverage Testudo MGA Coalition affirmative AI endorsement 2026"
Observation: "Armilla AI is a Lloyd's coverholder offering up to $25M per organization in AI liability coverage. In January 2025, Armilla AI expanded its standalone AI Liability Policy to offer limits up to $25 million per organization... Testudo MGA launched in January 2026 and expanded its capacity to $9.25M per insured... Coalition added deepfake-related coverage to its cyber policies in December 2025." (search summary of armilla.ai, medium.com, agentinsured.eu)
Draft implies: $25M Armilla limit, Testudo as new MGA (Jan 2026), Coalition's Dec 2025 "affirmative AI endorsement" including deepfake coverage.
Evidence implies: Armilla's $25M figure matches, though the search result dates that expansion to January 2025, not the file's "as of Mar 2026" framing — this is a discrepancy in when the $25M limit took effect (Jan 2025 per this search vs. the file's implication the figure is current as of Mar 2026; both could be true if the limit was set in Jan 2025 and remained current through Mar 2026, so not necessarily a contradiction). Testudo's January 2026 launch is confirmed. Coalition's December 2025 addition is confirmed but described as "deepfake-related coverage" rather than a broader "affirmative AI endorsement" — partial match. The ISO/Verisk GenAI-harm CGL exclusion detail was not returned by this search and remains unconfirmed this pass.
Agreement: agree (Armilla limit, Testudo timing); partially supported (Coalition — deepfake coverage confirmed, "affirmative AI endorsement" breadth not independently confirmed); unverified (ISO/Verisk exclusion detail, Munich Re aiSure — already flagged unverified in the original file's own V6)
Edit: none proposed — recommend narrowing the Coalition claim to "added deepfake-related cyber coverage in Dec 2025" unless a primary source confirms the broader "affirmative AI endorsement" framing.

### V35 (covers C36)
Claim: "KILLBENCH (Lee, Kim, Park)... arXiv 2511.13725 (Nov 2025, v5)... A benchmark specifically for external-kill-switch feasibility for AI agents."
Question: What is KILLBENCH, who authored it, and what does it benchmark?
Tool: WebSearch "KILLBENCH benchmark external kill switch feasibility AI agents arxiv 2511.13725 Lee Kim Park"
Observation: "[2511.13725] Can We Stop Malicious AI? KILLBENCH: A Benchmark for External AI Kill Switch Feasibility... KILLBENCH is a benchmark for evaluating the Killswitch: a mechanism that halts a malicious AI's in-progress behavior using only external signals... The paper was authored by Sechan Lee from SungKyunKwan University and Sangdon Park from Postech." (search summary of arxiv.org/abs/2511.13725)
Draft implies: authors "Lee, Kim, Park," Nov 2025 (v5), external-kill-switch-feasibility benchmark framing.
Evidence implies: the benchmark's existence, topic, and arXiv ID are confirmed; the author list differs — this search found only two authors, "Sechan Lee" and "Sangdon Park" (no "Kim" returned), and the paper's own title differs from the file's "KILLBENCH" attribution ("Can We Stop Malicious AI? KILLBENCH..." vs. a later-noted alternate title "AI Kill Switch for malicious web-based LLM agent" for v3), suggesting the author byline in the source file ("Lee, Kim, Park") may be incorrect or drawn from a different revision's metadata than what this search returned.
Agreement: agree (existence, topic, arXiv ID); disagree (author list — "Kim" not found; only Lee and Park confirmed)
Edit: "KILLBENCH (Lee, Kim, Park)" -> "KILLBENCH (Lee, Park)" — pending confirmation from a primary fetch of the abstract page, since this pass relied on a search snippet rather than the arXiv page itself.

### V36 (covers C38)
Claim: "CloudEagle / 1Kosmos 'ghost agent' pieces ⚠ (search-summary only)... 'average enterprise environment contains over 800 risky AI agents,' 40% medium-to-critical risk, only 15% of organisations having near-full agent ownership... numbers not independently verified past search snippet, treat as vendor-marketing-grade ⚠"
Question: Do the cited vendor pages state the 800/40%/15% figures, and does a fresh search change the file's own already-cautious assessment?
Tool: WebSearch "CloudEagle 1Kosmos ghost agent 800 risky AI agents 40% medium-critical risk 15% agent ownership"
Observation: "The average enterprise environment contains over 800 risky AI agents, with 40% carrying medium-to-critical risk factors, and only 15% of organizations having near- to full agent ownership... these ghost agents create persistent, unmonitored access with no accountable human attached." (search summary of 1kosmos.com blog pages)
Draft implies: the three figures exist on the vendor pages and are correctly flagged as vendor-marketing-grade, unverified past the snippet.
Evidence implies: the figures are confirmed present in a 1Kosmos blog summary (matching, in fact, more precisely than a generic "search-summary" — the exact "800 risky AI agents / 40% medium-to-critical / 15% near-to-full ownership" wording recurs), but this remains vendor self-reported data with no stated methodology, so the file's own ⚠ "vendor-marketing-grade" caveat remains the correct classification.
Agreement: agree (figures exist as stated, correctly caveated)
Edit: none — the file's existing ⚠ flag is appropriate and should be kept.

### V37 (covers C37)
Claim: "v2solutions / agility-at-scale / Profit.co RACI pieces... Converging practitioner consensus: an agent can hold R, C, or I in a RACI chart, but never A (Accountable) — every agent-held R needs a human review gate, and Accountable stays with a named person whose accountability increases, not transfers."
Question: Do the three named vendor/practitioner sources converge on the "agent can never be Accountable" RACI rule, as the file claims?
Tool: WebSearch "RACI agentic AI agent can never be Accountable only Responsible v2solutions agility-at-scale Profit.co"
Observation: "AI agents can hold the Responsible, Consulted, and Informed roles in a RACI chart, but the Accountable role must always belong to a named human, with no exceptions... Every agent-held R (Responsible) needs a human review gate, and the Accountable role always stays with a named person whose accountability increases when agents are involved... The search results come from Profit.co, V2Solutions, and Agility-at-Scale—the organizations you mentioned in your query." (search summary of profit.co, v2solutions.com, agility-at-scale.com)
Draft implies: three-source convergence on the never-Accountable rule, human-review-gate requirement, and "accountability increases, not transfers" framing.
Evidence implies: matches closely and confirms all three named sources return consistent content on this point, including the near-verbatim "accountability increases... when agents are involved" phrasing.
Agreement: agree
Edit: none

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/05-human-layer.md (KILLBENCH row, source table) | "KILLBENCH (Lee, Kim, Park)" | "KILLBENCH (Lee, Park)" — pending primary-page confirmation | V35: this pass's search returned only two authors (Sechan Lee, Sangdon Park); no "Kim" found |
| findings/2026-09-17-breadth/05-human-layer.md, §(c)-7/design-consequences (Microsoft WTI trust-lift figure) | "produce a 30-point trust lift" | flag for reconciliation against "20 points higher AI readiness and value" (this pass's search evidence) before treating either number as final | V32 |
| findings/2026-09-17-breadth/05-human-layer.md (insurance market row) | "Coalition added an 'affirmative AI endorsement' covering AI-caused losses and deepfake coverage (Dec 2025)" | consider narrowing to "Coalition added deepfake-related cyber coverage in Dec 2025" unless a primary source confirms the broader endorsement framing | V34 |

## Attribution report
- [WebSearch "SANS 2025 Detection and Response Survey 73% false positives...", stamus-networks.com summary, fetched 2026-09-24] exact match on 73%/>60%/13%->20% figures (supports V11)
- [WebSearch "Three Mile Island valve status light..." and "...100 alarms...", hfdesignworks.com/squawkpoint.com summary, fetched 2026-09-24] confirms both the alarm-flooding detail and the close-signal-vs-position HF principle verbatim (supports V14)
- [WebSearch "Pochampally An Chen Assistant or Actor...", arxiv.org/abs/2607.18257 abstract summary, fetched 2026-09-24] confirms sample, method, delegation-regret construct and irreversibility+visibility finding (supports V20)
- [WebSearch "Microsoft 2026 Work Trend Index...", microsoft.com/worklab summary, fetched 2026-09-24] confirms n=20,000, 26% figure, 1.4x multiplier; surfaces a 20-point (not 30-point) figure for the psychological-safety effect (supports and partially disputes V32)
- [WebSearch "KILLBENCH benchmark...", arxiv.org/abs/2511.13725 summary, fetched 2026-09-24] confirms benchmark and topic; returns a two-author byline (Lee, Park) differing from the file's three-author attribution (supports and partially disputes V35)

Could not verify:
- The exact "wear/reliability-degradation over time" phrasing attributed to ISO 13850 (V8) — likely the drafter's own inference, not a verbatim standard quotation
- IEC 61508's precise three-part (a)/(b)/(c) enumeration (V9) — alarm-non-response element confirmed, full enumeration not independently checked
- Stanford CodeX's exact "terminating the parent doesn't stop the children" quotation (V16) — argument confirmed, exact phrase not
- Staddon's specific car-inspection analogy and the exact "lie-detector problem" framing in the Northeastern piece (V19) — full-page fetch needed
- WRITER's specific COO-reporting financial-services anecdote (V22)
- ISC2's exact quoted sentence "The agent may execute the workflow. But the organization still owns the decision." and the 95%/59% workforce-study figures (V23)
- CSA's specific 18% current-agent-inventory figure (V29) — not returned by this search
- Deloitte's specific 74% by-2027 figure (V31) and Pew's specific 23%-in-2023 figure (V33) — not returned by this search
- ISO/Verisk's standard GenAI-harm CGL exclusion effective date detail (V34)
- All items already correctly flagged [UNVERIFIED] by the prior pass (corpus/verification/05-human-layer.md V5-V7): KPMG/Melbourne 39%/57%/48% figures, Munich Re aiSure trigger mechanism, ACM Computing Surveys DOI content, ISO 13850/IEC 60204-1 Category 0/1 vs. 2 circuit-separation detail — not re-attempted this pass per the loop guard (same blocked hosts, no new tool available)

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7 (each claim resolved in 1 WebSearch call, well under bound); trials 1/3; fallbacks used: WebSearch snippet corroboration throughout (no curl re-probes attempted this pass, since the prior pass already established most primary hosts as unreachable and WebSearch was confirmed working); two claims (V32 Microsoft WTI trust-lift figure, V35 KILLBENCH authorship) produced genuine numeric/attribution discrepancies against the source document and are flagged as disagreements with proposed minimal edits above.
