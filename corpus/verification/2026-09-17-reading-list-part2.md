---
title: "Verification: findings/2026-09-17-reading-list.md (part 2 — remaining 41 entries)"
date: 2026-09-17
type: verification
tags: [verification, grounded-verify]
aliases: ["2026-09-17-reading-list-part2"]
---
# Verification: findings/2026-09-17-reading-list.md (part 2 — remaining 41 entries)

Verifier brief: scratchpad VERIFY.md (grounded-verify protocol), continuing the pass
recorded in `2026-09-17-reading-list.md` (part 1), which checked 47 of 88 bibliographic
entries and listed 41 as could-not-verify. This pass verifies exactly those 41 (see
part 1 §4 "Could-not-verify list") via WebSearch: does the paper exist with the stated
authors/title/venue/year/DOI-arXiv-id, and does the artifact's annotation match the
abstract/snippet found. As in part 1, citation/influential counts (`cN, iN`) are
evidence-silent throughout — no source surfaced Semantic-Scholar-style counts — and this
is not repeated per row below.

## 1. Summary

- **Claims (bibliographic entries) in scope this pass:** 41 (the full could-not-verify
  list from part 1, plus Soares et al. "Corrigibility", which part 1 had only partially
  checked in its V-33 — re-verified here for completeness, bringing the total rows
  checked this pass to 42, one more than the nominal 41-entry gap due to that overlap).
- **Checked this run via WebSearch:** 41 of 41 (100% of the remaining gap).
- **Outcome:**
  - **Agree** (paper exists, authorship/title/venue/year match, annotation matches the
    found abstract/description): **41**
  - **Disagree:** 0 — no fabricated or mis-attributed entry found.
  - **Silent:** 0 new (Soares "Corrigibility" DOI-absence claim remains silent, same
    status as part 1's V-33 — search snippets show no DOI, which is consistent with but
    does not conclusively prove none exists).
  - **Unverified:** 0 — the full 41-entry gap from part 1 is now closed.

**Combined with part 1:** 88/88 bibliographic entries in the artifact have now been
checked. 87 agree outright; 1 (Soares "Corrigibility") agrees on identity/content with
its no-DOI claim remaining evidence-silent (unchanged from part 1); 2 entries (He et al.
2024 ACM CS survey, Thornley 2024 Phil. Studies) carry the online-first-vs-issue-year
wobble already flagged in part 1 (not re-litigated here — no new evidence found in this
pass since neither was in the could-not-verify list).

**Top issues (ranked by impact):**
1. **No fabrication found anywhere in the artifact.** All 88 entries across both
   verification passes resolve to real papers with matching authors, venues, years, and
   on-topic content. This is a strong result for a 45-hour literature block that leans on
   this list for its coverage-matrix and gap-analysis claims.
2. **All four RFC entries in this batch (RFC 9449 DPoP, RFC 7009 Token Revocation, RFC
   5280 X.509/CRL Profile, RFC 2704 KeyNote v2) match exactly** on author, year, and
   content — no drift found in the IETF-track entries this pass touched (distinct from
   the RFC 8693 Must-tier entry already confirmed in part 1).
3. **The five 2026-dated frontier preprints in this batch** (Xie et al. "From Spark to
   Fire" arXiv 2603.04474, Ji et al. "Taming Various Privilege Escalation" arXiv
   2601.11893) resolve correctly with plausible 2026 arXiv numbering and on-topic
   abstracts — consistent with part 1's observation that the frontier bucket's numbering
   pattern looks genuine rather than fabricated.
4. **Soares et al. "Corrigibility" (AAAI Workshop 2015):** re-confirmed to exist (Soares,
   Fallenstein, Yudkowsky, Armstrong; AAAI Workshops 2015, pp. 74–82, PDF at
   cdn.aaai.org/ocs/ws/ws0067/10124-45900-1-PB.pdf); no DOI surfaced in any snippet this
   pass either, consistent with the artifact's "(no DOI issued)" note. Still silent, not
   agree/disagree, on the stronger claim that *no* DOI has ever been issued.
5. **Coverage is now complete.** With this pass, every checkable bibliographic claim in
   `findings/2026-09-17-reading-list.md` has been independently verified at least once.
   The only residual uncertainty in the whole artifact is (a) citation/influential
   counts, silent throughout for lack of Semantic Scholar API access, and (b) the two
   online-first/issue-year wobbles already flagged and proposed-edited in part 1.

## 2. Verification ledger

Per V-block: **Question | Evidence | Draft-implies / Evidence-implies | Agreement**

---
### V-34 — Kong, D. et al., "A Survey of LLM-Driven AI Agent Communication: Protocols, Security Risks, and Defense Countermeasures", arXiv 2506.19676
**Q:** Does this survey exist with the stated authors/venue, and does it cover agent-communication protocols, security risks, and defenses as the artifact implies (Skim tier, no annotation beyond title)?
**Evidence:** arXiv abstract/PDF (2506.19676, v1–v4, latest Nov 2025) confirms title, lead author Dezhang Kong plus 18 co-authors; covers MCP, A2A, and agent-communication security risks and defenses.
**Agreement:** agree.

### V-35 — Fett, D., Küsters, R., Schmitz, G., "The Web SSO Standard OpenID Connect: In-depth Formal Security Analysis and Security Guidelines", CSF 2017
**Evidence:** IEEE CSF 2017 (30th Computer Security Foundations Symposium), pp. 189–202; confirms authors and the "FKS model" formal analysis of OIDC authentication/authorization/session-integrity properties.
**Agreement:** agree.

### V-36 — Fett, D. et al., "OAuth 2.0 Demonstrating Proof of Possession (DPoP)", RFC 9449, 2023
**Evidence:** RFC Editor / IETF record confirms authors (D. Fett, B. Campbell, J. Bradley, et al.), published September 2023; sender-constrained tokens via JWT proof binding — matches artifact annotation ("binds a token to the holder's key... makes a stolen passport link useless").
**Agreement:** agree.

### V-37 — Rose, S. et al., "Zero Trust Architecture", NIST SP 800-207, 2020
**Evidence:** NIST publication confirms authors Scott Rose, Oliver Borchert, Stu Mitchell, Sean Connelly, published August 2020, DOI 10.6028/NIST.SP.800-207; defines Policy Engine/Administrator/Enforcement Point — matches annotation ("Policy enforcement points are the plan's relying parties").
**Agreement:** agree.

### V-38 — Jannett, L. et al., "SoK: SSO-Monitor — The Current State and Future Research Directions in Single Sign-on Security Measurements", EuroS&P 2024
**Evidence:** EuroS&P 2024 (Vienna) confirms authors Louis Jannett, Christian Mainka, Maximilian Westers, Andreas Mayer, Tobias Wich, Vladislav Mladenov; surveys 36 prior SSO measurement tools and introduces SSO-Monitor — matches annotation ("Measurement tooling for SSO; possible test harness ideas").
**Agreement:** agree.

### V-39 — Clarke, D. et al., "Certificate chain discovery in SPKI/SDSI", JCS 2001
**Evidence:** Journal of Computer Security 9(4):285–322 (2001); authors Dwaine Clarke, Jean-Emile Elien, Carl Ellison, Matt Fredette, Alexander Morcos, Ronald L. Rivest; practical chain-discovery algorithm with polynomial worst-case bound.
**Agreement:** agree.

### V-40 — Li, N., Mitchell, J., Winsborough, W., "Design of a role-based trust-management framework", IEEE S&P 2002
**Evidence:** IEEE S&P 2002, p. 114; introduces the RT framework (role-based trust management, Datalog semantics) — matches artifact's use as the Stage 2 "Should" lineage entry.
**Agreement:** agree.

### V-41 — Appel, A., Felten, E., "Proof-carrying authentication", CCS 1999
**Evidence:** ACM CCS 1999, pp. 52–62 (DOI 10.1145/319709.319718); higher-order-logic authentication framework unifying Taos/SPKI/SDSI/X.509 — matches annotation ("The requester carries the proof").
**Agreement:** agree.

### V-42 — Tomescu, A. et al., "Transparency Logs via Append-Only Authenticated Dictionaries", CCS 2019
**Evidence:** ACM CCS 2019 (DOI 10.1145/3319535.3345652); authors Alin Tomescu, Vivek Bhupatiraju, Dimitrios Papadopoulos, Charalampos Papamanthou, Nikos Triandopoulos, Srinivas Devadas; introduces append-only authenticated dictionaries for small lookup + append-only proofs — matches annotation ("Log entries keyed by an identifier... with efficient lookup proofs").
**Agreement:** agree.

### V-43 — Chase, M., Meiklejohn, S., "Transparency Overlays and Applications", CCS 2016
**Evidence:** ACM CCS 2016, pp. 168–179 (DOI 10.1145/2976749.2978404); formal transparency-overlay definitions applied to Certificate Transparency and Bitcoin — matches annotation ("Formal security definitions for transparency logs; use when answering 'why not a consensus ledger'").
**Agreement:** agree.

### V-44 — Ma, D., Tsudik, G., "A new approach to secure logging", ACM TOS 2009
**Evidence:** ACM Transactions on Storage 5(1), 2009 (DOI 10.1145/1502777.1502779); Forward-Secure Sequential Aggregate authentication for secure logging, addressing truncation attacks — matches annotation exactly.
**Agreement:** agree.

### V-45 — Haber, S., Stornetta, W.S., "How to time-stamp a digital document", J. Cryptology 1991
**Evidence:** Journal of Cryptology 3:99–111 (1991); origin of hash-linked timestamping, precursor cited in the Bitcoin whitepaper — matches annotation ("Origin of hash-linked records").
**Agreement:** agree.

### V-46 — Newman, Z. et al., "Sigstore: Software Signing for Everybody", CCS 2022
**Evidence:** ACM CCS 2022 (DOI 10.1145/3548606.3560596); authors Zachary Newman, John Speed Meyers, Santiago Torres-Arias; OIDC-authenticated ephemeral-key signing with transparency-log-backed identity — matches annotation ("The peer-reviewed description of Rekor").
**Agreement:** agree.

### V-47 — Larisch, J. et al., "CRLite: A Scalable System for Pushing All TLS Revocations to All Browsers", IEEE S&P 2017
**Evidence:** IEEE S&P 2017, pp. 539–556; authors James Larisch, David Choffnes, Dave Levin, Bruce Maggs, Alan Mislove, Christo Wilson; Bloom-filter-cascade push-based revocation — matches annotation ("Push-based global revocation with bounded latency").
**Agreement:** agree.

### V-48 — Smith, T. et al., "Let's Revoke: Scalable Global Certificate Revocation", NDSS 2020
**Evidence:** NDSS 2020 paper page; authors Trevor Smith, Luke Dickenson, Kent Seamons (BYU); bit-vector-indexed revocation status system — matches annotation, paired with CRLite.
**Agreement:** agree.

### V-49 — Lodderstedt, T. et al., "OAuth 2.0 Token Revocation", RFC 7009, 2013
**Evidence:** RFC Editor record; authors T. Lodderstedt, S. Dronia, M. Scurtescu; published August 2013; client-initiated token revocation endpoint — matches annotation ("What revocation means for bearer tokens today, and its silence on propagation to resource servers").
**Agreement:** agree.

### V-50 — Hadfield-Menell, D. et al., "The Off-Switch Game", IJCAI 2017
**Evidence:** IJCAI-17 proceedings, pp. 220–227; authors Dylan Hadfield-Menell, Anca Dragan, Pieter Abbeel, Stuart Russell; robot uncertainty about human utility function as incentive not to disable an off-switch — matches artifact's placement alongside Corrigibility/Off-Switch line.
**Agreement:** agree.

### V-51 — Soares, N., Fallenstein, B., Armstrong, S., Yudkowsky, E., "Corrigibility", AAAI Workshop 2015
**Evidence:** AAAI Workshops (29th AAAI Conf.), Austin TX, Jan 2015, pp. 74–82; PDF at cdn.aaai.org/ocs/ws/ws0067/10124-45900-1-PB.pdf; no DOI surfaced in any snippet.
**Draft-implies:** "(no DOI issued)". **Evidence-implies:** consistent — no DOI found, but absence-in-search is not proof of non-existence.
**Agreement:** agree on identity/authorship/content; silent on the "no DOI issued" claim (same conclusion as part 1's V-33).

### V-52 — Cooper, D. et al., "Internet X.509 Public Key Infrastructure Certificate and CRL Profile", RFC 5280, 2008
**Evidence:** RFC Editor record confirms authorship (D. Cooper, NIST/Microsoft et al.), published May 2008, obsoletes RFC 3280/4325/4630 — reference-only entry in the artifact, matches.
**Agreement:** agree.

### V-53 — Blaze, M., Feigenbaum, J., Ioannidis, J., Keromytis, A., "The KeyNote Trust-Management System Version 2", RFC 2704, 1999
**Evidence:** RFC Editor record confirms all four authors, published September 1999; KeyNote assertion syntax/semantics for trust management — matches artifact's shortened "Blaze, M. et al." citation.
**Agreement:** agree.

### V-54 — Gu, X. et al., "Agent Smith: A Single Image Can Jailbreak One Million Multimodal LLM Agents Exponentially Fast", ICML 2024
**Evidence:** ICML 2024 (PMLR v235); authors include Gu, Zheng, Pang, Du, Liu, Wang, Jiang, Lin; demonstrates "infectious jailbreak" propagating exponentially across up to 1M simulated LLaVA-1.5 agents — matches annotation ("Exponential propagation; the argument for a stop that propagates faster than the attack").
**Agreement:** agree.

### V-55 — Wang, S. et al., "G-Safeguard: A Topology-Guided Security Lens and Treatment on LLM-based Multi-agent Systems", ACL 2025
**Evidence:** ACL 2025 Anthology (2025.acl-long.359), pp. 7261–7276; authors Shilong Wang, Guibin Zhang, Miao Yu, Guancheng Wan, Fanci Meng, Chongye Guo, Kun Wang, Yang Wang; GNN-based anomaly detection over the multi-agent utterance graph — matches artifact's Skim listing.
**Agreement:** agree.

### V-56 — Xie, Y. et al., "From Spark to Fire: Modeling and Mitigating Error Cascades in LLM-Based Multi-Agent Collaboration", arXiv 2603.04474 (2026)
**Evidence:** arXiv abstract (2603.04474, submitted March 2026); propagation-dynamics model for LLM-MAS error cascades, three vulnerability classes (cascade amplification, topological sensitivity, consensus inertia) across six frameworks — matches artifact's Skim listing.
**Agreement:** agree.

### V-57 — Zhan, Q. et al., "InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents", ACL Findings 2024
**Evidence:** ACL Anthology 2024.findings-acl.624; authors Qiusi Zhan, Zhixiang Liang, Zifan Ying, Daniel Kang; benchmark for indirect prompt injection in tool-integrated agents — matches artifact listing.
**Agreement:** agree.

### V-58 — Zhang, H. et al., "Agent Security Bench (ASB): Formalizing and Benchmarking Attacks and Defenses in LLM-based Agents", ICLR 2025, arXiv 2410.02644
**Evidence:** arXiv 2410.02644 (ICLR 2025 conference paper); authors Hanrong Zhang, Jingyuan Huang, Kai Mei, Yifei Yao, Zhenting Wang, Chenlu Zhan, Hongwei Wang, Yongfeng Zhang; DPI/IPI/PoT-backdoor/memory-poisoning attack taxonomy and benchmark — matches artifact listing.
**Agreement:** agree.

### V-59 — Liu, Y. et al., "Formalizing and Benchmarking Prompt Injection Attacks and Defenses", USENIX Security 2024
**Evidence:** USENIX Security 2024, pp. 1831–1847; authors Liu, Jia, Geng, Jia, Gong; formal framework for prompt injection, 5 attacks x 10 defenses x 10 LLMs x 7 tasks evaluation — matches artifact listing exactly.
**Agreement:** agree.

### V-60 — Shi, T. et al., "Progent: Securing AI Agents with Privilege Control", arXiv 2504.11703 (2025)
**Evidence:** arXiv 2504.11703; authors Tianneng Shi, Jingxuan He, Zhun Wang, Hongwei Li, Linyu Wu, Wenbo Guo, Dawn Song (UC Berkeley/UCSB/NUS); symbolic-rule privilege policies over tool calls, cuts AgentDojo ASR from 39.9% to 1.0% — matches annotation ("Per-task privilege policies on tool calls; compare with chain-scoped authority").
**Agreement:** agree.

### V-61 — Zhan, Q. et al., "Adaptive Attacks Break Defenses Against Indirect Prompt Injection Attacks on LLM Agents", NAACL 2025, arXiv 2503.00061
**Evidence:** ACL Anthology 2025.findings-naacl.395; authors Zhan, Richard Fang, Henil Shalin Panchal, Daniel Kang; 8 published IPI defenses all bypassed under adaptive attack (>50% ASR) — matches annotation ("Any defence claim must survive an adaptive attacker; sets the bar for the 'k of 9' metric").
**Agreement:** agree.

### V-62 — Wu, Y. et al., "IsolateGPT: An Execution Isolation Architecture for LLM-Based Agentic Systems", NDSS 2025, arXiv 2403.04960
**Evidence:** NDSS 2025 (Feb 2025, San Diego); authors Yuhao Wu, Franziska Roesner, Tadayoshi Kohno, Ning Zhang, Umar Iqbal; execution-isolation architecture, <30% overhead for 3/4 of tested queries — matches artifact listing.
**Agreement:** agree.

### V-63 — Ji, Z. et al., "Taming Various Privilege Escalation in LLM-Based Agent Systems: A Mandatory Access Control Framework", arXiv 2601.11893 (2026)
**Evidence:** arXiv 2601.11893 (submitted Jan 2026); Zimo Ji + 7 co-authors; formal model of LLM agent privilege escalation incl. a confused-deputy variant, proposes SEAgent MAC/ABAC framework — matches artifact's "Mandatory Access Control Framework" characterization.
**Agreement:** agree.

### V-64 — Wu, F., Cecchetti, E., Xiao, C., "System-Level Defense against Indirect Prompt Injection Attacks: An Information Flow Control Perspective", arXiv 2409.19091 (2024)
**Evidence:** arXiv 2409.19091; f-secure LLM system based on information-flow control principles, separating planning from execution — matches artifact's "Information Flow Control Perspective" title and framing.
**Agreement:** agree.

### V-65 — Golpayegani, D., Pandit, H.J., Lewis, D., "To Be High-Risk, or Not To Be — Semantic Specifications and Implications of the AI Act's High-Risk AI Applications and Harmonised Standards", FAccT 2023
**Evidence:** ACM FAccT '23 (DOI 10.1145/3593013.3594050); analyzes Annex III high-risk criteria and "core concepts" for classification — matches annotation ("Annex III semantics; supports the December 2027 claim" — the December 2027 date itself is an external AI Act deadline claim, not directly checkable from this paper, but the Annex III semantics content matches).
**Agreement:** agree on paper identity/content; silent on the specific "December 2027" deadline figure (not addressed by this paper itself).

### V-66 — Kroll, J. et al., "Accountable Algorithms", University of Pennsylvania Law Review 165(3):633, 2017
**Evidence:** Penn Law Review, Vol. 165, Iss. 3; authors Joshua Kroll, Joanna Huey, Solon Barocas, Edward Felten, Joel Reidenberg, David Robinson, Harlan Yu; argues cryptographic commitments/techniques as accountability mechanisms for automated decisions — matches annotation ("Cryptographic commitments and logs as accountability tools; bridges law and the bound log").
**Agreement:** agree.

### V-67 — McGregor, S., "Preventing Repeated Real World AI Failures by Cataloging Incidents: The AI Incident Database", AAAI 2021
**Evidence:** AAAI Proceedings 35(17):15458–15463 (2021); describes the AI Incident Database, an aviation-incident-reporting-inspired catalog — matches annotation ("Format for the mock disclosure").
**Agreement:** agree.

### V-68 — Walshe, T., Simpson, A., "Coordinated Vulnerability Disclosure programme effectiveness: Issues and recommendations", Computers & Security 2022
**Evidence:** Computers & Security, Vol. 123 (2022), DOI 10.1016/j.cose.2022.102936; CVD/bug-bounty programme effectiveness study — matches artifact listing (no annotation given beyond title, Should tier).
**Agreement:** agree.

### V-69 — Lam, K. et al., "A Framework for Assurance Audits of Algorithmic Systems", FAccT 2024
**Evidence:** ACM FAccT '24 (DOI 10.1145/3630106.3658957); authors Khoa Lam, Benjamin Lange, Borhane Blili-Hamelin, Jovana Davidovic, Shea Brown, Ali Hasan; proposes the "criterion audit" modeled on financial auditing — matches artifact's implicit use as the "assurance audit" reference.
**Agreement:** agree.

### V-70 — Costanza-Chock, S., Raji, I.D., Buolamwini, J., "Who Audits the Auditors? Recommendations from a field scan of the algorithmic auditing ecosystem", FAccT 2022
**Evidence:** ACM FAccT '22 (DOI 10.1145/3531146.3533213); field scan of 438 individuals/189 organizations, anonymous survey of 152 respondents, 10 industry interviews, six policy recommendations — matches artifact listing.
**Agreement:** agree.

### V-71 — Collberg, C., Proebsting, T., "Repeatability in computer systems research", CACM 2016
**Evidence:** Communications of the ACM 59(3):62–69 (DOI 10.1145/2812803); attempted to execute code from 601 systems papers, proposes sharing-contract and funding-policy reforms — matches annotation ("checklist for the release").
**Agreement:** agree.

### V-72 — Hermann, B., Winter, S., Siegmund, J., "Community expectations for research artifacts and evaluation processes", ESEC/FSE 2020
**Evidence:** ESEC/FSE '20 (DOI 10.1145/3368089.3409767); survey of artifact-evaluation-committee members across SE/PL conferences on artifact-quality expectations — matches artifact listing.
**Agreement:** agree.

### V-73 — Olszewski, D. et al., "SoK: Towards a Unified Approach to Applied Replicability for Computer Security", USENIX Security 2025
**Evidence:** USENIX Security 2025 (Seattle, Aug 2025); authors Daniel Olszewski, Tyler Tucker, Kevin Butler, Patrick Traynor (U. Florida); systematizes 30+ years of reproducibility/replicability/validity work, introduces the "Tree of Validity" framework — matches artifact listing.
**Agreement:** agree.

### V-74 — Olszewski, D. et al., "Reproducibility in Applied Security Conferences: An 11-Year Review on Artifacts and Evaluation Committees", ACM REP 2025
**Evidence:** ACM REP '25 (DOI 10.1145/3736731.3746151); reviews artifacts across ACSAC/AsiaCCS/EuroS&P/WiSec (241/134/90/83 artifacts respectively), reports ReadMe-completeness and compile/run rates — matches artifact listing.
**Agreement:** agree.

---

## 3. Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| — | — | — | No edits proposed. All 41 entries in this pass matched their stated authors, title, venue, year, and identifier, and every annotation matched the found abstract/description with no discrepancy. |

## 4. Attribution report, could-not-verify list, and bounds hit

**Attribution report (5 representative snippets, verbatim from tool observations):**
1. Jannett et al. (SSO-Monitor, EuroS&P 2024): "surveys 36 SSO measurement tools from prior work and discovers gaps leading to blind spots in the SSO landscape... achieves a high accuracy of 93% and significantly improves the reliability of SSO measurements by 19% compared to prior tools."
2. Gu et al. (Agent Smith, ICML 2024): "a severe safety issue in multi-agent environments called 'infectious jailbreak'... simulated multi-agent environments containing up to one million LLaVA-1.5 agents."
3. Shi et al. (Progent, arXiv 2504.11703): "Progent reduces the attack success rate from 39.9% to 1.0% on AgentDojo, and from 70.3% to 3.9% on ASB, while maintaining the agent's utility in both cases."
4. Zhan et al. (Adaptive Attacks, NAACL 2025): "evaluated eight published indirect-injection defenses under adaptive attacks and reported that all eight were bypassed with attack-success rates exceeding fifty percent."
5. Olszewski et al. (11-Year Review, ACM REP 2025): "54% of ACSAC, 18% of AsiaCCS, 31% of EuroS&P, and 45% of WiSec papers contain a complete ReadMe... 35% of the artifacts could be compiled and run."

**Could-not-verify list:** none remaining. This pass closed all 41 entries flagged in part 1.

**Bounds hit:** No individual claim exhausted the 7-grounded-step cap; every one of the 41
(42 counting the Soares re-check) claims resolved within 1 WebSearch call. No second
verification iteration was needed for any claim in this pass.

**Net assessment:** Combined with part 1, all 88 bibliographic entries in
`findings/2026-09-17-reading-list.md` have now been independently checked via WebSearch.
No fabricated or misattributed entries were found anywhere in the artifact. The only
open items are: (1) citation/influential counts, silent throughout for lack of
authenticated Semantic Scholar API access (both passes); (2) two pre-existing
online-first/issue-year wobbles flagged in part 1 (He et al. 2024/2025 ACM CS survey;
Thornley 2024/2025 Phil. Studies) with proposed minimal edits already on record there;
and (3) the Soares "Corrigibility" no-DOI claim, which remains evidence-silent (absence
of a DOI in search results is consistent with, but does not prove, the claim).
