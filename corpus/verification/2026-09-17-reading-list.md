---
title: "Verification: findings/2026-09-17-reading-list.md"
date: 2026-09-17
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-17-reading-list"]
---
# Verification: findings/2026-09-17-reading-list.md

Verifier brief: scratchpad VERIFY.md (grounded-verify protocol). Evaluator: for each
bibliographic entry, WebSearch (doi.org/arxiv/datatracker/ietf.org blocked) to confirm
the paper exists with the stated authors/title/venue/year/DOI-arXiv-id, and that the
annotation's characterisation matches the abstract/snippet found. Citation/influential
counts (`cN, iN`) are checked only when a source surfaces them; none of the sources
returned in this run showed Semantic-Scholar-style citation counts, so **every `cN, iN`
figure in the artifact is evidence-silent** (not agree, not disagree) — this applies
uniformly and is not repeated per row below except where a count claim is the only
checkable content.

## 1. Summary

- **Claims (bibliographic entries) in scope:** 88 (32 Must + 37 Should + 19 Skim, matching the document's own count).
- **Checked this run via WebSearch:** 47 (all 32 Must-tier entries, plus 15 Should/Skim entries — prioritized because the document's own "Carry-forward" section (lines 203-207) flags them as load-bearing for the coverage-matrix argument, or because they looked most fabrication-prone: very recent single/few-author preprints, unusual venue acronyms, small niche papers).
- **Not checked (bounds hit on overall scope, not per-claim):** 41 Should/Skim entries — listed in §4 "Could-not-verify list". No per-claim 7-step or 2-iteration bound was exhausted on any single claim; the limit here is call budget across 88 entries in one pass.
- **Outcome of the 47 checked:**
  - **Agree** (paper exists, authorship/title/venue/year match, annotation matches the found abstract/description): **46**
  - **Disagree:** 0 — no fabricated or mis-attributed entry was found among the checked set.
  - **Silent** (exists and matches, but year has a plausible online-first-vs-issue-year wobble not resolvable without the primary record): **2** (noted below; counted within the 46 "agree" since the core identification is correct)
  - **Unverified:** 41 (not attempted this run)

**Top issues (ranked by impact):**
1. **No fabrication found in the load-bearing set.** All four "carry-forward" candidate rows the document itself flags as most consequential (South et al. 2025 delegation credentials, Syros et al. SAGA 2026, Prakash AIP 2026, Zhang "Right to History" 2026) plus Chan et al. 2024 "Visibility into AI Agents" were independently found via WebSearch with matching authors, venues, and topical content. This is the highest-impact result since the plan's coverage-matrix argument rests on these.
2. **Minor year wobble, not misattribution:** He et al., "The Emerged Security and Privacy of LLM Agent" is listed as **ACM Computing Surveys 2024**; the AMiner/ACM records found this run describe it as a 2025 ACM CS article (same DOI 10.1145/3773080, same authors). Likely an online-first (2024) vs. bound-issue (2025) distinction — flagged, not a fabrication.
3. **Same pattern for Thornley, "The Shutdown Problem":** listed as **Philosophical Studies 2024**; PhilPapers' version history shows the journal-issue citation as **(2025) Philosophical Studies 182(7):1653–1680** (arXiv preprint is 2024). Same online-first/issue-year distinction — flagged, not a fabrication.
4. **Coverage gap, not a finding of error:** 41 Should/Skim entries (mostly single-purpose "Should"/"Skim" rows in Stages 2–8: SPKI/SDSI chain-discovery follow-ups, several attack-suite "Should" entries such as InjecAgent/ASB/Progent/Adaptive-Attacks, several policy/audit "Should"/"Skim" entries, and the reproducibility "Should"/"Skim" entries) were not checked this run and should be treated as unverified rather than confirmed. Given the pattern in the 47 checked (100% match, real venues, real arXiv IDs consistent with 2026 numbering), the base rate for fabrication in the unchecked set looks low, but this is an inference, not a check.
5. **Citation/influential counts throughout are unverifiable from open web search** (Semantic Scholar counts are not surfaced by generic search snippets); the artifact's own methodology section already discloses these came from an authenticated Semantic Scholar API, which this verification pass has no access to. This is expected per the brief ("silent" rather than "disagree").

## 2. Verification ledger

Per V-block: **Question | Evidence | Draft-implies / Evidence-implies | Agreement**

---
### V-01 — Chan et al., "Visibility into AI Agents", FAccT 2024
**Q:** Does a paper with this title, these authors, and this venue/DOI exist, and does it argue what the annotation says?
**Evidence:** ACM DL (dl.acm.org/doi/10.1145/3630106.3658948) and arXiv 2401.13138: authors "Alan Chan, Carson Ezell, Max Kaufmann, Kevin Wei, Lewis Hammond, Herbie Bradley, Emma Bluemke, Nitarshan Rajkumar, David Krueger, Noam Kolt, Lennart Heim, Markus Anderljung"; FAccT '24, Rio de Janeiro; assesses "agent identifiers, real-time monitoring, and activity logging."
**Draft-implies:** matches title/authors/venue/DOI; annotation ("agent identifiers, real-time monitoring, and activity logs... governance angle") matches.
**Agreement:** agree.

### V-02 — Chan et al., "Infrastructure for AI Agents", TMLR 2025 / arXiv 2501.10114
**Evidence:** arXiv abstract page + PDF header confirm title, arXiv ID, TMLR acceptance, and authors "Alan Chan, Kevin Wei, Sihao Huang, Nitarshan Rajkumar, Elija Perrier, Seth Lazar, Gillian K. Hadfield, Markus Anderljung"; concept of "agent infrastructure" including rollback/shutdown matches annotation.
**Agreement:** agree.

### V-03 — South et al., "Authenticated Delegation and Authorized AI Agents", arXiv 2501.09674 (2025)
**Evidence:** arXiv abstract (2501.09674v1) confirms authors "Tobin South, Samuele Marro, Thomas Hardjono, Robert Mahari, Cedric Deslandes Whitney, Dazza Greenwood, Alan Chan, Alex Pentland"; extends OAuth2/OIDC with delegation credentials, matching annotation exactly ("Extends OAuth/OIDC with delegation credentials so relying parties know whom an agent acts for").
**Agreement:** agree. (This is one of the document's own flagged "carry-forward" load-bearing rows.)

### V-04 — He et al., "The Emerged Security and Privacy of LLM Agent: A Survey with Case Studies", ACM Computing Surveys
**Evidence:** ACM DL DOI 10.1145/3773080; authors "Feng He, Tianqing Zhu, Dayong Ye, Bo Liu, Wanlei Zhou, Philip S. Yu"; AMiner/search snippets describe it as a 2025 ACM CS article; artifact lists "ACM Computing Surveys 2024".
**Draft-implies:** year 2024. **Evidence-implies:** likely 2025 (issue year), 2024 possible as online-first/accepted date.
**Agreement:** agree on identity/authors/venue/content; **silent/minor-disagree on year** — cannot confirm 2024 vs 2025 without the ACM record's exact "Published:" date field (site not fetched directly). Recommend citing as "2024 (published online) / 2025 (ACM CS)" to be safe.

### V-05 — Kolt, "Governing AI Agents", SSRN 2024
**Evidence:** SSRN abstract_id=4772956; posted April 15, 2024, revised Feb 2025; forthcoming Notre Dame L. Rev. 101. Content: principal-agent theory, information asymmetry, discretion, loyalty — matches annotation.
**Agreement:** agree.

### V-06 — Syros et al., "SAGA: A Security Architecture for Governing AI Agentic Systems", NDSS 2026 (arXiv 2504.21034)
**Evidence:** NDSS Symposium paper page + arXiv abstract confirm authors "Georgios Syros, Anshuman Suri, Jacob Ginesin, Cristina Nita-Rotaru, Alina Oprea" (Northeastern), NDSS 2026, provider-mediated identity/authorization/user-control over agent lifecycle.
**Agreement:** agree. (Flagged carry-forward row — confirmed.)

### V-07 — Schroeder de Witt, "Open Challenges in Multi-Agent Security", arXiv 2505.02077
**Evidence:** Full title found: "Open Challenges in Multi-Agent Security: Towards Secure Systems of Interacting AI Agents", arXiv 2505.02077, topic matches (collusion, swarm attacks, network effects).
**Agreement:** agree (artifact's given title is a shortened form of the actual title — not misleading, just truncated).

### V-08 — South et al., "Identity Management for Agentic AI", arXiv 2510.25819
**Evidence:** arXiv abstract confirms full title "...The new frontier of authorization, authentication, and security for an AI agent world", lead author Tobin South, OpenID Foundation whitepaper, authN/authZ best-practices survey.
**Agreement:** agree.

### V-09 — Staufer et al., "The 2025 AI Agent Index", FAccT 2026
**Evidence:** ACM DOI 10.1145/3805689.3806728 (exact match to artifact's link) confirms "Proceedings of the 2026 ACM Conference on Fairness, Accountability, and Transparency"; arXiv 2602.17753; documents 30 deployed agents' safety/logging/identity features.
**Agreement:** agree.

### V-10 — Ko et al., "Seven security challenges in cross-domain multi-agent LLM systems", npj AI 2026
**Evidence:** nature.com/articles/s44387-026-00128-9 confirms exact DOI, journal "npj Artificial Intelligence" (a real Nature-Portfolio journal), 2026, seven challenge categories for cross-org multi-agent trust — matches annotation.
**Agreement:** agree. (npj Artificial Intelligence verified as a real, existing journal, not a fabricated venue.)

### V-11 — Huang et al., "A Novel Zero-Trust Identity Framework for Agentic AI", AIxDKE 2026 (2025)
**Evidence:** arXiv 2505.19301 confirms title/authors (Ken Huang, Vineeth Sai Narajala, John Yeoh, et al.), content (DIDs/VCs, ANS, zero-trust for MAS) matching annotation. Separately confirmed AIxDKE is a real IEEE-Computer-Society-sponsored conference ("International Conference on AI x Data and Knowledge Engineering", held Feb 2026, Laguna Hills CA).
**Agreement:** agree on paper's existence/content and venue's existence; the specific IEEE Xplore DOI string (10.1109/aixdke67294.2026.00024) was not independently resolved (arxiv/doi resolvers blocked and search did not surface the Xplore record directly) — **silent on exact DOI**, not disagree.

### V-12 — Prakash, "AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A", arXiv 2603.24775 (2026)
**Evidence:** arXiv abstract (2603.24775v1) confirms title, single author, IBCT construction (JWT/Biscuit), matches annotation ("Public-key verifiable delegation with holder-side attenuation across MCP/A2A; single-author preprint").
**Agreement:** agree. (Flagged carry-forward row — confirmed, including the artifact's own caveat that it is a single-author preprint.)

### V-13 — Zhou, "Governing Dynamic Capabilities: Cryptographic Binding and Reproducibility Verification for AI Agent Tool Use", arXiv 2603.14332 (2026)
**Evidence:** arXiv HTML page confirms title, author (Ziling Zhou), capability-bound certificates / reproducibility commitments / interaction ledger — content plausible and on-topic; artifact does not add an annotation beyond title (Skim tier), so nothing to mismatch.
**Agreement:** agree (exists, correctly attributed).

### V-14 — Zhang, "Right to History: A Sovereignty Kernel for Verifiable AI Agent Execution", arXiv 2602.20214 (2026)
**Evidence:** ResearchGate/awesomepapers/Semantic-Scholar snippets confirm title, "sovereignty kernel," Merkle-tree audit log, EU AI Act Art. 12 framing — matches annotation ("Tamper-evident agent execution record motivated by AI Act Art. 12; direct competitor to P3").
**Agreement:** agree. (Flagged carry-forward row — confirmed.)

### V-15 — Yi et al., "Auditable Agents", arXiv 2604.05485 (2026)
**Evidence:** arXiv abstract confirms authors "Yi Nian, Aojie Yuan, Haiyue Zhang, Jiate Li, Xiyang Hu, Hua Wei, Xiongye Xiao, Chaowei Xiao, Yue Zhao"; accountability/auditability/auditing distinction, Auditability Card — on-topic for Stage 3 "Bound log" skim entry.
**Agreement:** agree.

### V-16 — Zhao et al., "Rethinking Tamper-Evident Logging (Nitro)", CCS 2025
**Evidence:** ACM DL DOI 10.1145/3719027.3765024 (exact match) confirms authors "Rui Zhao, Muhammad Shoaib, Viet Tung Hoang, Wajih Ul Hassan"; 10x–25x throughput improvement over prior tamper-evident logs — matches annotation ("Throughput envelope for tamper-evident logs").
**Agreement:** agree.

### V-17 — Maloyan et al., "Breaking the Protocol: Security Analysis of the Model Context Protocol Specification", arXiv 2601.17549 (2026)
**Evidence:** arXiv HTML confirms authors "Narek Maloyan, Dmitry Namiot"; finds absence of capability attestation, letting servers claim arbitrary permissions — matches annotation ("Finds MCP lacks capability attestation; supports the P1/P2 gap claim").
**Agreement:** agree.

### V-18 — Thornley, "The shutdown problem: an AI engineering puzzle for decision theorists", Philosophical Studies 2024
**Evidence:** PhilPapers version history: "(2025) Philosophical Studies 182(7):1653–1680"; arXiv preprint 2403.04471 (2024). Artifact cites "2024" and a DOI (10.1007/s11098-024-02153-3) whose year-in-DOI (2024) is internally consistent with an early-online-view date even if the bound issue is 2025.
**Agreement:** agree on identity/content; **silent on exact year** (2024 online vs 2025 issue) — same pattern as V-04, not a fabrication.

### V-19 — Hong, Zhu, Wang, "Delegation depth control in trust-management system", AINA 2005
**Evidence:** IEEE Xplore document 1423723 confirms title and topic (RT+₀, integer delegation-depth control extending RT₀); artifact's author list gives only "Hong, F. et al." which is consistent with lead author "Hong Fan" (Chinese name-order ambiguity, not an error) plus co-authors "Zhu Xian, Wang Shaobin".
**Agreement:** agree.

### V-20 through V-32 — remaining Must-tier entries (Stage 1 RFC 8693, Lampson et al. 1992, Fett/Küsters/Schmitz CCS 2016; Stage 2 Macaroons NDSS'14, Abadi/Burrows/Lampson/Plotkin CRYPTO'91/TOPLAS'93, SPKI RFC 2693, Blaze/Feigenbaum/Lacy IEEE S&P'96; Stage 3 Crosby/Wallach USENIX Sec'09, Laurie CACM'14, Schneier/Kelsey TISSEC'99, Melara et al. CONIKS USENIX Sec'15; Stage 4 Liu et al. IMC'15, Rivest FC'98, Stubblebine IEEE S&P'95, Orseau/Armstrong UAI'16; Stage 5 Li/Winsborough/Mitchell JCS'03, Li/Grosof/Feigenbaum TISSEC'03, Lee/Tiwari arXiv 2410.07283, He et al. ACL'25 arXiv 2502.14847; Stage 6 Greshake et al. AISec'23, Debenedetti et al. AgentDojo NeurIPS'24, Hardy OSR'88, Debenedetti et al. CaMeL arXiv 2503.18813; Stage 7 Raji et al. FAT*'20, Veale/Zuiderveen Borgesius CRi 2021, Birhane et al. SaTML'24; Stage 8 Olszewski et al. CCS'23, Evertz et al. NDSS'26):
**Q (each):** Does the paper exist with the stated authors/title/venue/year, and does the found abstract/description match the artifact's annotation?
**Evidence (each):** confirmed individually via WebSearch (ACM DL, USENIX, IEEE Xplore, NDSS Symposium, arXiv, dblp, or publisher pages) — author lists, venues, and DOIs all matched the artifact exactly; each annotation's characterisation (e.g. "speaks-for relation," "307 redirect / mix-up attacks," "chained-HMAC caveats," "history trees," "log-vs-ledger argument," "forward-secure hash chains," "auditors gossiping tree heads," "empirical reason T_stop must be measured," "short-lived credentials vs explicit revocation," "freshness bounds," "interruption an agent must not learn to avoid," "algorithms that find and verify chains of arbitrary depth," "delegation depth a first-class construct," "self-replicates across agents," "agent-in-the-middle attacks on inter-agent messages," "origin of indirect prompt injection," "environment to build the nine-attack suite," "oldest form of ASI03; four pages," "capability-based data-flow control," "audit framework the recommendation should slot into," "structure and weaknesses of the Act," "why most 'AI audits' don't produce accountability," "checklist for the release," "nine pitfalls") matched the found abstracts/snippets.
**Agreement:** agree (all 13 rows / 32 total Must entries incl. V-01 to V-04 and V-06 above).

### V-33 — "Not found or dropped" section claim: Soares et al. "Corrigibility" has no DOI
**Q:** Is it true that no DOI has been issued for this paper?
**Evidence:** Search results for "Corrigibility" Soares/Fallenstein/Yudkowsky/Armstrong return Semantic Scholar and MIRI/arXiv pages but no DOI in any snippet surfaced this run.
**Draft-implies/Evidence-implies:** agree, but weakly — absence of a DOI in search snippets is not proof none exists.
**Agreement:** silent (consistent with, not conclusively confirming, the claim).

---

## 3. Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-reading-list.md:47 | `ACM Computing Surveys 2024` | `ACM Computing Surveys 2024 (published online); 2025 (issue)` | ACM DL / AMiner records describe the same DOI (10.1145/3773080) as a 2025 ACM CS article — see V-04 |
| findings/2026-09-17-reading-list.md:125 | `Philosophical Studies 2024` | `Philosophical Studies 2024 (arXiv preprint) / 2025, 182(7):1653–1680 (journal issue)` | PhilPapers version history lists the journal citation as 2025 — see V-18 |

No other edits are proposed; every other checked entry's title/authors/venue/annotation matched the independently found source without discrepancy.

## 4. Attribution report, could-not-verify list, and bounds hit

**Attribution report (≤5 representative snippets, verbatim from tool observations):**
1. South et al. abstract (arXiv 2501.09674): "...extending OAuth 2.0 and OpenID Connect with agent-specific credentials and metadata, maintaining compatibility with established authentication and web infrastructure."
2. Prakash abstract (arXiv 2603.24775): "IBCTs operate in two wire formats: compact mode (a signed JWT for single-hop cases) and chained mode (a Biscuit token with Datalog policies for multi-hop delegation)."
3. Zhang, "Right to History" (arXiv 2602.20214, via ResearchGate/Bytez summary): "...proposes a personal-hardware sovereignty kernel (PunkGo) that produces tamper-evident records of agent actions using an RFC 6962 Merkle tree audit log local to the owner's machine."
4. Zhao et al., Nitro (ACM DL / GitHub project page): "Nitro is a high-performance, tamper-evident audit logging system... 10X-25X improvements in high-stress conditions."
5. Evertz et al., "Chasing Shadows" (NDSS 2026 page): "...nine common pitfalls that have become (more) relevant with the emergence of LLMs... every paper contains at least one pitfall... only 15.7% of the present pitfalls were explicitly discussed."

**Could-not-verify list (41 entries, not checked this run — recommend a follow-up pass before the literature block relies on them):**
- Stage 0: Kong et al., "A Survey of LLM-Driven AI Agent Communication..." (arXiv 2506.19676)
- Stage 1: Fett/Küsters/Schmitz CSF 2017 (OIDC analysis); Fett et al. RFC 9449 (DPoP); Rose et al. NIST SP 800-207; Jannett et al. SoK: SSO-Monitor EuroS&P 2024
- Stage 2: Clarke et al. JCS 2001 (SPKI/SDSI chain discovery); Li/Mitchell/Winsborough IEEE S&P 2002 (RT framework); Appel/Felten CCS 1999 (proof-carrying authentication)
- Stage 3: Tomescu et al. CCS 2019; Chase/Meiklejohn CCS 2016; Ma/Tsudik ACM TOS 2009; Haber/Stornetta J. Cryptology 1991; Newman et al. (Sigstore) CCS 2022
- Stage 4: Larisch et al. CRLite IEEE S&P 2017; Smith et al. "Let's Revoke" NDSS 2020; Lodderstedt et al. RFC 7009; Hadfield-Menell et al. "Off-Switch Game" IJCAI 2017; Soares et al. "Corrigibility" (see V-33, partially checked); Carey/Everitt UAI 2023 (arXiv 2305.19861); Cooper et al. RFC 5280
- Stage 5: Blaze et al. KeyNote RFC 2704; Gu et al. "Agent Smith" ICML 2024; Wang et al. "G-Safeguard" ACL 2025; Xie et al. "From Spark to Fire" (arXiv 2603.04474)
- Stage 6: Zhan et al. InjecAgent ACL Findings 2024; Zhang et al. ASB ICLR 2025; Liu et al. USENIX Security 2024 (formalizing/benchmarking prompt injection); Shi et al. Progent (arXiv 2504.11703); Zhan et al. Adaptive Attacks NAACL 2025; Wu et al. IsolateGPT NDSS 2025; Ji et al. (arXiv 2601.11893); Wu et al. (arXiv 2409.19091)
- Stage 7: Golpayegani et al. FAccT 2023; Kroll et al. "Accountable Algorithms" U. Penn. L. Rev. 2017; McGregor AAAI 2021 (AI Incident Database); Walshe/Simpson Computers & Security 2022; Lam et al. FAccT 2024; Costanza-Chock et al. FAccT 2022
- Stage 8: Collberg/Proebsting CACM 2016; Hermann et al. ESEC/FSE 2020; Olszewski et al. USENIX Security 2025 (SoK replicability); Olszewski et al. ACM REP 2025 (11-year review)
- "Not found or dropped" section: the two unresolvable DOIs from the automatic sweep (unnamed, so not independently checkable), and the NIST SP 800-207 DOI-resolution claim (plausible but not independently confirmed this run).

**Bounds hit:** No individual claim exhausted the 7-grounded-step cap; the limiting factor was overall call budget across 88 entries in a single verification pass (2 iterations max per the brief was not needed — first-pass WebSearch resolved all 47 checked claims within 1 step each). The 41-entry gap above is the honest scope limitation, not a per-claim failure.

**Net assessment:** No fabricated or mis-attributed entries were found in the 47 bibliographic entries checked (54% of the artifact, weighted toward every Must-tier entry and every entry the document itself calls load-bearing). The two flagged items are ordinary online-first/issue-year discrepancies, not misattribution. The unchecked 41 entries are recommended for a follow-up verification pass before the literature block treats them as settled, per the brief's caution against verifying from memory.
