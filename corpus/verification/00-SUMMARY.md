---
title: "Grounded-verify pass over all practicum artifacts: summary (2026-09-24)"
type: verification
tags: [verification, grounded-verify]
aliases: ["00-SUMMARY"]
---
# Grounded-verify pass over all practicum artifacts: summary (2026-09-24)

This pass followed the original grounded-verify protocol: an open question per claim, an answer taken from a quoted tool observation, a draft-vs-evidence cross-check, and a proposed minimal edit where the two disagree. It ran over every research artifact in `findings/` dated 2026-09-03 to 2026-09-17. One ledger pair (`.md` + `.jsonl`) exists per artifact in this folder; `-part2` files extend first passes that covered only the most load-bearing claims. **No file in `findings/` was edited.** Every correction below is a *proposed* edit, with its evidence in the named ledger.

## Totals

| | Count |
|---|---|
| Claims checked (all ledgers) | **592** |
| Agree | 463 (78%) |
| Disagree (edit proposed) | 75 (13%) |
| Evidence silent / partial | 30 (5%) |
| Unverified (bounds hit / host blocked) | 24 (4%) |
| Reading-list entries checked for existence/authors/venue/ID | 88 / 88. **0 fabricated**, 2 online-vs-issue year wobbles (He et al., Thornley) |
| Research links (329 URLs), merged registry `corpus/records/sources.jsonl` | After primary re-fetch: **262 read in full from the primary page**, 65 search-snippet only (paywall / bot wall), 2 unreachable. Support for our citing claim: 297 supports, 29 partial, **1 contradicts** (EU AI-agent insurance market guide vs `05-human-layer.md:48`), 2 cannot-tell. The MCP "every hop" quote is scored partial at row level: the post supports the rest of the row, but that phrase is absent (item 13). Logs: `corpus/records/_links-log-{b,p}*.md` |

Evidence grade: only raw.githubusercontent.com, blog.modelcontextprotocol.io, anthropic.com, microsoft.com, datadoghq.com and pkg.go.dev were fetchable. Everything else rests on **WebSearch snippets**, which are weaker than the primary page. The ledgers label each observation with its grade.

## Load-bearing issues, ranked by impact on the project

### A. Project-design documents (proposal v2, plan .tex, checklist, supplementary, status materials)
1. **P5 attack-suite size conflicts.** `2026-09-10-agent-passport-proposal-v2.md:72` says "≥ 12 cases"; `2026-09-10-project-plan-apa.tex:185` says "k of 9"; the talking points say "seven of nine … nine of nine". The domain-breadth note already flagged this. Pick one. (`2026-09-10-agent-passport-proposal-v2.md`, `2026-09-10-project-plan-apa.md`)
2. **Definition of done differs** between `2026-09-10-presentation-material.md` (P1–P4 at depth 1 / P2+P4 at depth 3) and proposal v2 §4.3 (P1–P3 depth 2 minimum; P1–P5 target). (`2026-09-10-presentation-material.md`)
3. **The coverage matrix (Fig. 1) has no WIMSE row, and "stopping an agent is not standardised at all" / "which no standards body has done" are overstated.** `draft-ietf-wimse-aims-00` has a MUST-level "enforced without undue delay" revocation clause (`corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:387`). `draft-ietf-wimse-arch-08` describes the composition of workload identity, token exchange and cross-domain chaining in prose. The defensible claim is narrower: **no numeric bound, no sub-tree kill, no tested composition.** See `../../findings/2026-09-24-wimse-mapping.md`.
4. **Coverage-matrix cells.** DIF KYA-OS is under-scored (1/1/0/0 → 2/2/0/0: a versioned spec with monotonic delegation) and AuthZEN's P2 is over-scored (1 → 0: no delegation-chain construct). (`2026-09-10-project-plan-apa.md`)
5. **Metric/rubric gaps in proposal v2.** The rubric never defines a score of 2. P6 "log bytes per action" has no pass bar. The M3 single-hop prototype cannot meet P2's depth-2 minimum. (`2026-09-10-agent-passport-proposal-v2.md`)
6. *(superseded by P-6 below)* **WRITER statistic scope.** "35% of 2,400 could not shut down a rogue agent" is 35% of the **1,200 executives**, and it measures a lack of *confidence*. This error recurs in the plan .tex and the human-layer note. (`2026-09-10-project-plan-apa.md`, `2026-09-03-human-layer-agent-literacy.md`)
7. **One URL carries three KYA-OS dates:** 29 Jul, 22 Apr and 5 Mar 2026, across checklist, bibliography and review. The **checklist cites RFC 6962; the bibliography correctly cites RFC 9162.** The supplementary material's "M0 on 25 Sep" conflates M0 with the step-1 exit test. (`2026-09-10-project-plan-checklist.md`, `2026-09-10-supplementary-material.md`)
8. **Status materials.** The talking points say the OpenAI incident response was "pause training and add monitoring", which is backwards per the later domain-breadth finding. The status visuals list "3 restored" on p.1 but 4 on p.4. (`2026-09-11-status-report-0-talking-points.md`, `2026-09-10-status-visuals.md`)
9. *Adjudicated, not an error:* `2026-09-10-project-plan-checklist.md:11` "225 hours … 20 hours a week over 15 weeks" transcribes the **course slides** ("Scope rules from the slides"). The verifier's arithmetic objection should be checked against the slides, not corrected in the project plan.

### B. Standards claims
10. **AIMS P3/P4 were overstated in `findings/2026-09-17-breadth/01-standards.md:22`.** P3 is a MUST-level minimum field list with no schema or hash chain, so Partial, not Yes. On P4, SSF subscription is optional ("MAY subscribe") and bounded only by "without undue delay". Both **strengthen** the passport's P4 gap claim. (`01-standards.md`, WIMSE assessments)
11. *(refined by P-2)* **Dates.** The ACP repo was archived Aug 2025, not 11 Apr 2026. "Transaction Tokens -11" is unconfirmed; search finds -08. SSF 1.0 Final carries three candidate dates. (`01-standards-nonwimse.md`)
12. *(confirmed by P-1)* **The OAuth identity-chaining maturity dispute is resolved in favour of the original note.** IESG Last Call closed 11 May 2026 and approval was around June 2026, so "RFC Editor queue" is supported. No RFC number has been assigned yet. The earlier "weaken this" edit is superseded. (`2026-09-03-practicum-candidates-part2.md`)
13. **Misattributed quote.** "verify the delegation chain on every hop, not once" (`findings/2026-09-17-breadth/02-vendors.md:17`) does not appear in the fetched MCP 2026-07-28 post. (`_links-log-b3.md`)
14. The **MCP 2026-07-28 changelog** names RFC 9207, CIMD and issuer-bound credentials. It does **not** name RFC 8707 or DPoP, so the P1 cell attributing those to it is unsupported. (`02-vendors.md`)

### C. Policy / threat / vendor facts (dated; mostly staleness)
15. The **OWASP Agentic Top 10 category list** in `2026-09-03-ai-agent-cybersecurity-policy-landscape.md:221` is wrong. The review note already corrected it, and it matters because P5 cites ASI03/ASI10 by number. (`2026-09-03-ai-agent-cybersecurity-policy-landscape.md`)
16. **The Anthropic Compliance API now covers Cowork and Claude Code** (GA 2026-08-26 — snippet-grade; the one fetched primary, The Hacker News Aug 2026, dates Claude Code local-session endpoints to 11 Aug 2026 and does not mention Cowork; treat 26 Aug as unconfirmed). The vendors note still states the May 2026 exclusion as current. **CrowdStrike and Zscaler** shipped agent-identity products that the note marks "silent". (`02-vendors.md`, `02-vendors-part2.md`)
17. *(refined by P-4)* **Incident dates.** The EchoLeak patch was May **2025**, not 2026. The OpenAI/HF intrusion was July 2026, not "August 2026"; August is when the framework response happened. *Disputed:* the intrusion start is 9 Jul (`04-threats-incidents.md`) versus 11 Jul (`2026-09-03-policy-landscape-review-part2.md`), so it needs a primary source.
18. *(settled by P-3)* **Policy.** The CISA "30–60 day" kill-switch deadline could not be found in the guidance, and it is the most load-bearing claim in `03-policy.md`. GPAI signatory counts are inconsistent (20 / 23 / 24). NY RAISE also has a 24 h tier. The UK Code of Practice already became ETSI TS 104 223 / EN 304 223. (`03-policy.md`, `02-vendors-part2.md`)
19. **Quotes presented as verbatim that are absent from the cited source:** the Kubernetes KEP and Trillian quotes in `06-capability-systems.md`. Biscuit's "v3.2 third-party blocks" version is unconfirmed. (`06-capability-systems.md`)
20. *(KILLBENCH part overturned by P-5)* **Numbers.** KILLBENCH authors are Lee and Park; there is no "Kim". x402's "50M transactions" conflates $50M volume with 165M transactions. The AISI cyber-task-duration figures could not be traced to AISI. (`05-human-layer-part2.md`, `08-idea-expansion-part2.md`, `2026-09-03-ai-agent-cybersecurity-policy-landscape.md`)
21. *Adjudicated:* the Microsoft WTI "30-point lift in trust" was **verbatim-confirmed from the fetched primary report** (`corpus/records/_links-log-b1.md`). The snippet-based disagreement in `05-human-layer-part2.md` is overturned: primary text beats a snippet.


## Primary-source re-check (same day, after network access was widened)

Hosts that became reachable: datatracker.ietf.org, www.ietf.org, arxiv.org, doi.org, openid.net and genai.owasp.org. Two ledgers re-ran every unverified, silent or snippet-based row against the primary page: `primary-recheck-standards.md` (20 rows re-settled) and `primary-recheck-policy.md` (35 rows). Each row carries `supersedes` pointing at the row it replaces. **Primary evidence overrides the snippet verdicts above.**

- **P-1 Identity-chaining.** Datatracker says "IESG state RFC Ed Queue", last changed 2026-04-25; the latest revision is -17 (2026-07-19). No RFC number yet. The original note is correct.
- **P-2 Transaction Tokens.** -11 (2026-07-30) is confirmed, but the IESG state is "I-D Exists", not "Waiting for Write-Up". ACP archival in Aug 2025 is confirmed by the LF AI & Data post of 29 Aug 2025. SSF: the spec was published 29 Aug 2025 and approved 2 Sep 2025; drop "16 Sep". AIMS confirmed "Replaces draft-klrc-aiagent-auth". The WIMSE charter's exclusion of "Personal identities / Deployment chains" is confirmed verbatim, which reverses the earlier "silent". AuthZEN Final was published 11 Jan 2026. The three KYA-OS dates are all genuine separate announcements, but the checklist pairs the 29 Jul date with the 22 Apr URL. RFC 9162 obsoletes 6962 per datatracker.
- **P-3 CISA/Five Eyes "30–60 day" kill-switch deadline: not in the guidance.** The full text of "Careful Adoption of Agentic AI Services" (29 pp, `corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md`, via a Wayback mirror because cisa.gov/media.defense.gov are proxy-blocked) has zero matches for kill-switch or day-count deadlines. **Remove the figure from `findings/2026-09-17-breadth/03-policy.md:24` and anything built on it.** Also, the BoE/Breeden speech does not contain "named owner" or "shut that system down" (`03-policy.md:27`).
- **P-4 OpenAI/HF dates: both are right, for different events.** HF's reconstruction covers 2026-07-09 02:28 UTC to 07-13 14:14 UTC. OpenAI's own timeline has 9 Jul as the Modal-hosted foothold and 11 Jul as the first code execution on HF workers. Add this distinction wherever the incident is dated.
- **P-5 KILLBENCH has three authors: Sechan Lee, Hyounghun Kim, Sangdon Park** (arXiv 2511.13725 citation_author metadata, fetched). The earlier "no Kim" correction (item 20) was wrong: the snippet dropped an author. **The x402 figure:** "50M" is still a dollar/transaction conflation, and no single primary transaction count exists.
- **P-6 WRITER 35%.** writer.com has the sentence twice. Once it is inside an executives paragraph ("Sixty-seven percent of executives … Thirty-five percent admit they couldn't immediately 'pull the plug' on a rogue agent."). Once it is in a companies paragraph ("More than a third (35%) admit …"). n = 2,400 (1,200 employees + 1,200 C-suite). **Fix: quote it verbatim ("couldn't immediately pull the plug") and don't assign a population.** Both "35% of 2,400" and "35% of executives" over-specify.
- **P-7 OWASP ASI01–ASI10 exact names** (genai.owasp.org): Agent Goal Hijack; Tool Misuse; Identity & Privilege Abuse; Agentic Supply Chain Vulnerabilities; Unexpected Code Execution; Memory & Context Poisoning; Insecure Inter-Agent Communication; Cascading Failures; Human-Agent Trust Exploitation; Rogue Agents.
- **P-8 Other numbers.** AISI: "The longest task in our cyber suite is 12 hours", doubling every 4.7 months. GPAI Code: 22 signatories as of 2026-09-24 (a live list). Microsoft WTI: "30-point lift in trust" and "20 points higher AI readiness" are two distinct metrics, and both are real. Kubernetes and Trillian quotes are not verbatim in their sources (Kubernetes GA 1.22 is confirmed). He et al. is ACM CS online 2025-12 / print 2026-04, so the reading list's 2024 is wrong.
- **P-9 (revised) PocketOS vs "Rabbit OS".** This is the same incident, and **PocketOS is correct.** The primary postmortem (`corpus/sources/web/pf-smarterx-pocketos-db-deletion.md`, 5 May 2026) says: "PocketOS founder Jer Crane published a viral postmortem describing how a Cursor agent running Anthropic's flagship Claude Opus 4.6 deleted his company's entire production database, plus all backups, in nine seconds." Fortune's account of ServiceNow CEO McDermott's talk the next day says "Rabbit OS", which is the error. `findings/2026-09-17-breadth/02-vendors.md:33` ("PocketOS") is right on the name. Its only flaw is that it cites the Fortune URL, so it should cite the postmortem or footnote Fortune's naming. *The earlier version of this item wrongly recommended changing it to Rabbit OS.* The insurance-guide contradiction still stands, confirmed from full text: there is no standardized EU AI-agent liability product, and no mention of Testudo or Coalition.
- **Still unresolved after primary access:** the vendor press claims (CrowdStrike, Zscaler, Britive, Oasis/Cyera, the Anthropic Compliance API GA date, the PANW close date, ETSI numbers); the WRITER 39/57/48% training figures (possibly a KPMG conflation); OpenAI's Aug 2026 monitoring parameters; METR's >80% catch rate; OTel v1.37 as the introducing release.

## What held up
- All 88 reading-list entries exist with the stated authors, venue and ID.
- The competitor gap analysis for Microsoft agent-governance-toolkit and aeoess/agent-passport-system is confirmed verbatim against primary GitHub text: no external witness and no cascade revocation.
- The policy-landscape review's own corrections held on second check (EU Omnibus dates, SB 53 clocks, Colorado stay, CoE convention status, MCP EMA stable date).
- The human-layer core statistics (Microsoft WTI, Jones & Bergen, Lain et al., METR RCT) all checked out.

## Could not verify / bounds
- Blocked hosts (as of 24 Sep 2026): datatracker.ietf.org, *.ietf.org, arxiv.org, doi.org, openid.net, rfc-editor.org, most regulator and vendor sites. Later passes read many of these from primary pages and draft texts (`primary-recheck-standards.md` in this folder and the round-2 ledgers); rows in the 24 Sep ledgers still marked `unverified` / `silent` were not individually re-run.
- The WIMSE snippet-only gap is closed: all 24 WIMSE documents were read from official full text (`../../findings/2026-09-24-wimse-mapping.md` section 7).
- Verification iterations: 1/2 on every ledger. No trial reflections were needed. First passes on six artifacts were shallow and were extended by `-part2` / deep passes, so coverage now spans every artifact.
