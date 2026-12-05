---
title: "ERRATA — verified-wrong / stale / unsupported claims across the practicum"
type: verification
tags: [verification, grounded-verify]
aliases: ["ERRATA"]
---
# ERRATA — verified-wrong / stale / unsupported claims across the practicum

Authoritative list of claims that grounded verification found **wrong, stale, or unsupported**, superseding the source claim wherever they conflict. Compiled 2026-09-24 from every ledger in `corpus/verification/` (`00-SUMMARY.md`, all round-1 `*.jsonl`/`*.md` pairs and `-part2` extensions, `primary-recheck-standards.*`, `primary-recheck-policy.*`, and the round-2/round-3 ledgers listed below), the `SUPPORT: partial|contradicts` rows of `corpus/records/sources.jsonl`, and the "Changes vs snippet-based assessment" sections plus `§5 Corrections to our existing findings` of `findings/2026-09-24-wimse-mapping.md` / `findings/2026-09-24-wimse/*.md`.

**Round-2/3 ledgers included, re-checked repeatedly as they landed mid-run:** round-2 per-draft/shadow-harness files (31 total): `draft-asor-wimse-agent-delegation-chain-01.jsonl`, `draft-atakora-wimse-sadp-delegation-01.jsonl`, `draft-gilda-wimse-agent-audit-record-00.jsonl`, `draft-ietf-wimse-aims-00.jsonl`, `draft-ietf-wimse-arch-08.jsonl`, `draft-ietf-wimse-http-signature-07.jsonl`, `draft-ietf-wimse-identifier-03.jsonl`, `draft-ietf-wimse-mutual-tls-02.jsonl`, `draft-ietf-wimse-workload-creds-02.jsonl`, `draft-ietf-wimse-workload-identity-practices-07.jsonl`, `draft-ietf-wimse-wpt-02.jsonl`, `draft-jackson-wimse-evaluation-00.jsonl`, `draft-jackson-wimse-evaluation-01.jsonl`, `draft-jiang-wimse-heterogeneous-credential-01.jsonl`, `draft-liu-wimse-wit-attestation-00.jsonl`, `draft-munoz-scitt-permit-profile-01.jsonl`, `draft-munoz-wimse-authorization-evidence-01.jsonl`, `draft-reddy-wimse-aggregate-signatures-00.jsonl`, `draft-reddy-wimse-workload-attestation-00.jsonl`, `draft-reece-wimse-cross-org-delegation-02.jsonl`, `draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive.jsonl`, `draft-schwenkschuster-wimse-trust-domain-discovery-00.jsonl`, `draft-seymour-wimse-connected-flight-02.jsonl`, `draft-sweeney-wimse-credential-delegation-00.jsonl`, `draft-winmagic-wimse-condition-bounded-credentials-01.jsonl`, `shadow-00-synthesis.jsonl`, `shadow-01-academic-monitors.jsonl`, `shadow-02-products.jsonl`, `shadow-03-termination-residuals.jsonl`, `shadow-04-trace-summarization.jsonl`, `shadow-05-incidents-and-analogy.jsonl` (plus paired `.md`). **Non-`agree` round-2 rows, all included below:** `draft-reece-wimse-cross-org-delegation-02.jsonl` (citation line-number offset), `draft-schwenkschuster-...-exhaustive.jsonl` V18 (quote-vs-paraphrase mismatch), `shadow-00/01/04/05-*.jsonl` (the same METR >50pp-vs-28pp internal inconsistency flagged four times across different files — recorded once below; SHADE-Arena citation-scope error; Replit/SaaStr row needs an unverified tag), `shadow-03-termination-residuals.jsonl` (non-verbatim Kubernetes-orphan-objects quote). Round-3 policy-framework files (5 total): `policy-01-incident-root-causes.md`, `policy-03-human-readable-trace.md`, `policy-04-deterministic-control.md`, `policy-05-intersections.md`, `policy-06-narrative-and-discourse.md` — contributing the incident-root-causes co-occurrence-matrix/19-22/postmark-mcp/D9 corrections, the Wayfound/Gartner mis-citation, the ServiceNow snippet-vs-primary quote, the CSA 18%/50%-attribution issue, and the IBM "up from 20%" snippet-grading issue. Plus two coordinator-relayed direct corrections: **PocketOS (not Rabbit OS)** is the correct name for the database-deletion incident, and the **Anthropic Compliance API**'s Claude-Code-endpoint GA date is **11 Aug 2026** per a freshly fetched primary article (not the round-1 26 Aug 2026 snippet figure). **If further round-2/3 ledgers land after this file is written, treat any of their verdicts with a matching `claim_ref` as authoritative over the corresponding entry below** — this file reflects only what existed at compile time, and was re-synced against the growing ledger set multiple times before finalizing.

**Resolution rule applied throughout:** where a `primary-recheck-*` or round-2/3 row carries `supersedes`, its verdict is what appears below (the earlier row is noted but not separately listed as authoritative). Where two ledgers disagree and neither supersedes the other, both readings are given and the entry is marked `disputed`.

## How to read this file

- **grade**: `primary` = confirmed against a primary/official source fetched this pass (spec text, datatracker, arXiv metadata, vendor's own page, incident postmortem, etc.); `snippet` = WebSearch-snippet evidence only (weaker; treat as provisional).
- **status**: `confirmed` = the correction is settled; `disputed` = evidence is genuinely mixed or the correction itself remains contested after the primary recheck.
- **severity** (grouping key, not a JSON field): **load-bearing** = affects a P1–P6 property claim, a milestone/M1 standards-map input, or a policy figure the project cites as motivation; **cosmetic** = date/count/attribution slip that doesn't change any argument.

**Totals:** 81 entries in the main list, plus an addendum at the end (see "Addendum: ledgers landed after the 81-entry snapshot") — primary/confirmed: 62, primary/disputed: 4, snippet/confirmed: 13, snippet/disputed: 2.

---

## Section A — Project-design documents (proposal v2, plan .tex, checklist, supplementary, status materials)

### `2026-09-10-agent-passport-proposal-v2.md / project-plan-apa.tex / status-report-0-talking-points.md`

**Load-bearing:**

#### [001] `findings/2026-09-10-agent-passport-proposal-v2.md:72`
- **Grade / status:** primary / confirmed
- **Wrong:** P5 says "Scripted attacks, >= 12 cases, each pass/fail"
- **Correct:** Unresolved internal conflict: project-plan-apa.tex:185 states k=9 (6 kill-misuse + 2 ASI03 + 1 ASI10); status-report-0-talking-points.md:83 says "seven of nine ... nine of nine". No single artifact states a self-consistent total. Pick and reconcile one figure before M1.
- **Evidence:** corpus/verification/2026-09-10-agent-passport-proposal-v2.jsonl:18 (quoting findings/2026-09-10-project-plan-apa.tex:185); corpus/verification/2026-09-11-status-report-0-talking-points.jsonl:6

### `2026-09-10-presentation-material.md`

**Load-bearing:**

#### [002] `findings/2026-09-10-presentation-material.md:111`
- **Grade / status:** primary / confirmed
- **Wrong:** Definition of done: "Minimum P1 through P4 at depth 1 ... Target ... P2 and P4 at depth 3"
- **Correct:** Conflicts with proposal-v2 4.3: Minimum is P1-P3 at depth 2 (not depth 1), single hop, rubric >=9/18; Target is P1-P5 at two hops (not stated as "depth 3" uniformly), all 6/6 kill-misuse cases, rubric >=14.
- **Evidence:** corpus/verification/2026-09-10-presentation-material.jsonl:0 (quoting findings/2026-09-10-agent-passport-proposal-v2.md:69,92-94)

### `2026-09-10-project-plan-apa.tex`

**Load-bearing:**

#### [003] `findings/2026-09-10-project-plan-apa.tex:73-91 / :106 / :120 (Fig. 1 coverage matrix + prose)`
- **Grade / status:** primary / confirmed
- **Wrong:** "no standard specifies termination" / "which no standards body has done" (composing identity+chain+log+termination); 10-row matrix has no WIMSE/SPIFFE row
- **Correct:** draft-ietf-wimse-aims-00 (WIMSE WG, 2026-09-15) requires revocation "enforced without undue delay" via optional (MAY-subscribe) SSF/CAEP/RISC; draft-ietf-wimse-arch-08 describes, on paper, multi-hop AI-to-AI delegation-chain composition with token exchange and cross-domain chaining. Correct claims: "no standard sets a numeric bound on termination time" and "no standards body has tested [the composition] end to end" (not "has done"/"specifies" at all). Add a WIMSE row (arch-08/aims-00/workload-creds-02) with Partial marks across identity/chain/log/termination.
- **Evidence:** corpus/verification/2026-09-10-agent-passport-docs.jsonl:0,1,3 (quoting draft-ietf-wimse-aims-00.md:387, draft-ietf-wimse-arch-08.md:627-631); corpus/verification/2026-09-10-project-plan-apa.jsonl:36,40; findings/2026-09-24-wimse-mapping.md §5

#### [004] `findings/2026-09-10-project-plan-apa.tex:43`
- **Grade / status:** primary / confirmed
- **Wrong:** Problem Statement: "logging is required by law with no agreed format"; "stopping an agent is not standardised at all"; "acting-for-whom exists only as an extension and a draft"
- **Correct:** WIMSE AIMS (2026-09-15) now sets a minimum required audit-event field list (7 fields incl. remediation/revocation cause) though no serialization format; termination has AIMS's qualitative "without undue delay" MUST but no numeric bound; MCP's tool-call auth extension is "now stable" and adopted by Anthropic/Microsoft/Okta, and the identity-chaining draft has IESG state "RFC Ed Queue" (not merely "a draft").
- **Evidence:** corpus/verification/2026-09-10-project-plan-apa.jsonl:15,16,17 (quoting draft-ietf-wimse-aims-00.md:391-399,387; WebFetch blog.modelcontextprotocol.io)

#### [005] `findings/2026-09-10-project-plan-apa.tex:83 (Fig. 1 row 9, DIF KYA-OS)`
- **Grade / status:** snippet / confirmed
- **Wrong:** KYA-OS identity=partial(1/2), principal+chain=partial(1/2)
- **Correct:** KYA-OS uses DIDs/VCs for cryptographically verifiable identity and a delegation-chain mechanism with monotonic reduction of authority ("a child credential can never exceed its parent's authority") -- both marks should be full (2/2), not partial.
- **Evidence:** corpus/verification/2026-09-10-project-plan-apa.jsonl:35 (WebSearch: KYA-OS protocol specification v1.0 summary)

#### [006] `findings/2026-09-10-project-plan-apa.tex:82 (Fig. 1 row 8, Singapore CSA agentic addendum) and AuthZEN P2 cell`
- **Grade / status:** primary / confirmed
- **Wrong:** CSA addendum log/termination cells marked partial without primary confirmation; AuthZEN P2 (delegation) scored 1
- **Correct:** CSA addendum's log/termination coverage is unconfirmed against primary text this pass ([UNVERIFIED], recommend csa.gov.sg direct fetch). AuthZEN is a decision-API spec (Final, 11 Jan 2026, openid.net) with no delegation-chain construct of its own -- P2 should score 0, not 1.
- **Evidence:** corpus/verification/2026-09-10-project-plan-apa.jsonl:34; corpus/verification/primary-recheck-standards.jsonl:009; corpus/verification/00-SUMMARY.md item A4

#### [007] `findings/2026-09-10-project-plan-apa.tex:131`
- **Grade / status:** primary / confirmed
- **Wrong:** Fig. 2 caption: "Validated at depths 1, 2, and 3."
- **Correct:** Only depth 1 (minimum) is validated by the plan; depths 2 and 3 are targeted, not validated (per the plan's own "depth 3 slips ... loses the target, not the minimum").
- **Evidence:** corpus/verification/2026-09-10-project-plan-apa.jsonl:43 (quoting findings/2026-09-10-project-plan-apa.tex:190,195)

**Cosmetic:**

#### [014] `findings/2026-09-10-project-plan-apa.tex:213`
- **Grade / status:** snippet / confirmed
- **Wrong:** NIST AI 800-5 attributed only to "National Institute of Standards and Technology (NIST)"
- **Correct:** Authored by Riggs, Jared; Hamin, Maia; Perry, Neil; Edelman, Benjamin; and Cihon, Peter (published May 2026) -- cite the named authors, not the institution alone.
- **Evidence:** corpus/verification/2026-09-10-project-plan-apa.jsonl:8 (WebSearch nist.gov publication summary)

### `2026-09-10-project-plan-checklist.md`

**Cosmetic:**

#### [009] `findings/2026-09-10-project-plan-checklist.md:11`
- **Grade / status:** primary / disputed
- **Wrong:** "225 hours total, about 20 hours a week over 15 weeks."
- **Correct:** 20 x 15 = 300, not 225. The project runs 14 weeks (14 Sep - 18 Dec 2026, per both proposal-v2:44 and project-plan-apa.tex:137), so "about 20 hours a week over 14 weeks" (20x14=280, still not exactly 225, but the week-count itself is wrong at 15). Adjudicated separately: the "225 hours ... 20 hours/week over 15 weeks" figure transcribes the course slides verbatim and should be checked against the slides, not corrected in the project plan itself.
- **Evidence:** corpus/verification/2026-09-10-project-plan-checklist.jsonl:0 (arithmetic; findings/2026-09-10-agent-passport-proposal-v2.md:44; findings/2026-09-10-project-plan-apa.tex:137); corpus/verification/00-SUMMARY.md item A9

#### [010] `findings/2026-09-10-project-plan-checklist.md:67; findings/2026-09-10-supplementary-material.tex:174; findings/2026-09-03-policy-landscape-review.md:133`
- **Grade / status:** primary / confirmed
- **Wrong:** One URL (blog.identity.foundation/kya-os/) is dated three different ways across the corpus: 29 Jul 2026 (checklist), 22 Apr 2026 (bibliography), 5 Mar 2026 (review)
- **Correct:** All three dates are genuine, separate DIF/Vouched announcements, but the checklist mis-pairs the URL with the wrong date: blog.identity.foundation/kya-os/'s own article:published_time metadata is 2026-04-22, and its text says the spec "was donated in March 2026" (5 Mar 2026 = donation announcement). The 29 Jul 2026 v1.0.0-launch date is real but belongs to a *different* URL (Vouched's own news page lists 03/05/26, 04/22/26, and 07/29/26 as three separate items). Do not collapse to one date -- cite the checklist's specific URL as 22 Apr 2026 and fetch a separate URL for the 29 Jul 2026 launch.
- **Evidence:** corpus/sources/web/p-dif-kya-os-blog-22apr2026.md, corpus/sources/web/p-vouched-news-kya-os-timeline.md (fetched 2026-09-24); corpus/verification/primary-recheck-standards.jsonl:010

#### [011] `findings/2026-09-10-project-plan-checklist.md:70; findings/2026-09-10-supplementary-material.tex:177`
- **Grade / status:** primary / confirmed
- **Wrong:** "Certificate Transparency (RFC 6962) and Sigstore Rekor"
- **Correct:** RFC 9162 ("Certificate Transparency Version 2.0", Laurie/Messeri/Stradling, Dec 2021) obsoletes RFC 6962. The bibliography (supplementary-material.tex) already correctly cites RFC 9162; the checklist cites the obsolete RFC 6962. Fix: "Certificate Transparency (RFC 9162, which obsoletes RFC 6962)".
- **Evidence:** corpus/sources/web/p-rfc9162-datatracker.md:10-11,14 (grep-verified: 'Obsoletes: 6962', 'Obsoletes RFC 6962'); corpus/verification/primary-recheck-standards.jsonl:020

#### [012] `findings/2026-09-10-project-plan-checklist.md:66`
- **Grade / status:** primary / confirmed
- **Wrong:** OWASP Top 10 for Agentic Applications 2026, cited 9 Dec 2025
- **Correct:** Date confirmed correct via OWASP's own site (datePublished 2025-12-10T07:55:54Z; companion post URL path also reads /2025/12/09/...). No error here -- listed for completeness since the *category names* elsewhere in the corpus (see B-standards section below) were wrong and this citation is easily confused with those.
- **Evidence:** corpus/sources/web/p-owasp-top10-agentic-2026-page.md; corpus/verification/primary-recheck-standards.jsonl:019

#### [013] `findings/2026-09-10-project-plan-checklist.md:60`
- **Grade / status:** primary / confirmed
- **Wrong:** "MCP spec revision 2026-07-28, and the 2025-11-25 changelog" attributes Client ID Metadata Documents (CIMD) to the 2025-11-25 changelog
- **Correct:** CIMD (replacing Dynamic Client Registration) is introduced in the 2026-07-28 release itself, not the 2025-11-25 changelog.
- **Evidence:** corpus/verification/2026-09-10-project-plan-checklist.jsonl:11 (quoting corpus/sources/web/b3-mcp-blog-2026-07-28.md:31)

### `2026-09-10-supplementary-material.tex`

**Cosmetic:**

#### [015] `findings/2026-09-10-supplementary-material.tex:35`
- **Grade / status:** primary / confirmed
- **Wrong:** "so the plan could keep to the seven sections the course requires"
- **Correct:** project-plan-apa.tex has eight \subsection headers (Problem Statement, Related Work, To Whom It Matters, Value of a Solution, Approach, Project Outline and Schedule, Measures, Risks and Mitigations), not seven.
- **Evidence:** corpus/verification/2026-09-10-supplementary-material.jsonl:0 (grep -c \subsection{ = 8)

#### [016] `findings/2026-09-10-supplementary-material.tex:153; findings/2026-09-10-project-plan-checklist.md (implicitly)`
- **Grade / status:** primary / confirmed
- **Wrong:** "By 25 September (milestone M0 and step 1 exit test)"
- **Correct:** M0 (Kickoff) is already satisfied per the document's own preceding "By 18 September" bullet and proposal-v2:48-49; no v2 milestone is dated 25 September. Drop "milestone M0" -- the 25 Sep item is only the step-1 exit test, ahead of M1 (due 2 Oct).
- **Evidence:** corpus/verification/2026-09-10-supplementary-material.jsonl:25; corpus/verification/2026-09-10-agent-passport-docs.jsonl:5

#### [017] `findings/2026-09-10-supplementary-material.tex:128`
- **Grade / status:** primary / confirmed
- **Wrong:** "Six of fourteen references were wrong ... rule adopted: cite the specification, regulation, or PDF, never an article about it"
- **Correct:** Four bibitem entries (carleton, dif, openid, writer) are still blog posts/press releases about the primary artefact, not the primary spec/regulation/PDF itself -- the stated rule is not yet fully applied to the bibliography.
- **Evidence:** corpus/verification/2026-09-10-supplementary-material.jsonl:19 (grep -c \bibitem = 14, content check)

### `2026-09-10-status-visuals.tex`

**Cosmetic:**

#### [018] `findings/2026-09-10-status-visuals.tex:47`
- **Grade / status:** primary / confirmed
- **Wrong:** "3 restored after a drift check: mock disclosure, rogue-agent case, open source"
- **Correct:** The page-4 table lists four restored items: mock legal disclosure, rogue-agent case (ASI10), open-source release, and chain depth 3 (for the induction) -- not three.
- **Evidence:** corpus/verification/2026-09-10-status-visuals.jsonl:4 (quoting findings/2026-09-10-status-visuals.tex:102)

### `2026-09-11-status-report-0-talking-points.md`

**Load-bearing:**

#### [019] `findings/2026-09-11-status-report-0-talking-points.md:21`
- **Grade / status:** primary / confirmed
- **Wrong:** "the response to a frontier lab's summer incident was to pause training and add monitoring"
- **Correct:** Backwards: OpenAI's own account says trajectory monitoring was absent during the evaluation that let the incident happen, not that monitoring was added in response.
- **Evidence:** corpus/verification/2026-09-11-status-report-0-talking-points.jsonl:4 (quoting findings/2026-09-17-domain-breadth.md:56)

#### [020] `findings/2026-09-11-status-report-0-talking-points.md:31`
- **Grade / status:** primary / confirmed
- **Wrong:** "Termination has no full mark at all"
- **Correct:** Single-agent termination is separately specified (Microsoft Agent Hypervisor kill-switch spec) and productised (Okta) -- the gap is specifically chain-wide bounded propagation, not termination in general. (Correction post-dates this deck.)
- **Evidence:** corpus/verification/2026-09-11-status-report-0-talking-points.jsonl:5 (quoting findings/2026-09-17-domain-breadth.md:15,23)

#### [021] `findings/2026-09-11-status-report-0-talking-points.md:83`
- **Grade / status:** primary / confirmed
- **Wrong:** "P5: seven of nine attack cases at minimum, nine of nine at target"
- **Correct:** proposal-v2:72 states ">= 12 cases" minimum bar ">=75%", target ">=90% and 6/6 kill-misuse cases" -- not "seven/nine, nine/nine". (See the broader P5 count conflict entry above, which this restates in yet a third form.)
- **Evidence:** corpus/verification/2026-09-11-status-report-0-talking-points.jsonl:6 (quoting findings/2026-09-10-agent-passport-proposal-v2.md:72)

## Section B — Standards claims (WIMSE, OAuth, MCP, transparency-log ecosystem)

### `01-standards.md`

**Load-bearing:**

#### [022] `findings/2026-09-17-breadth/01-standards.md:22 (AIMS P3 cell)`
- **Grade / status:** primary / confirmed
- **Wrong:** "mandates an audit-log entry per action naming agent id, delegated subject, resource, action, decision, timestamp, posture state" stated as unqualified "Yes"
- **Correct:** AIMS mandates a content minimum only (7 fields, including "remediation or revocation events and their cause", omitted from the original note) -- no serialization/schema, no hash-chain/checkpoint mechanism. Score: Partial, not Yes.
- **Evidence:** draft-ietf-wimse-aims-00.md:391-399 (via findings/2026-09-24-wimse/draft-ietf-wimse-aims-00.md:216); corpus/verification/01-standards.md V7; findings/2026-09-24-wimse-mapping.md §5

#### [023] `findings/2026-09-17-breadth/01-standards.md:22 (AIMS P4 cell)`
- **Grade / status:** primary / confirmed
- **Wrong:** "revocation is via subscribing relying parties to OpenID Shared Signals Framework streams ... no numeric propagation-time guarantee"
- **Correct:** Subscription is MAY (optional), not a mandated channel at all; only once subscribed is enforcement MUST 'without undue delay' (qualitative bound only).
- **Evidence:** draft-ietf-wimse-aims-00.md:387 ("MAY subscribe to change notifications ... MUST ensure that revoked or downgraded authorization is enforced without undue delay"); corpus/verification/01-standards.md V8

#### [024] `findings/2026-09-17-breadth/01-standards.md:22 (AIMS P2 cell)`
- **Grade / status:** primary / confirmed
- **Wrong:** "explicitly composes OAuth delegated authorization + the identity-chaining draft for user-to-agent and agent-to-agent hops" (implying AIMS itself carries chain semantics)
- **Correct:** Confirmed directionally, but AIMS itself has no native chain-depth construct; composition is entirely by reference to the sibling identity-chaining draft. The identity-chaining draft, not AIMS, carries the actual chain semantics.
- **Evidence:** draft-ietf-wimse-aims-00.md:339; findings/2026-09-24-wimse-mapping.md §5

#### [027] `findings/2026-09-17-breadth/01-standards.md:21 (charter exclusion claim)`
- **Grade / status:** primary / confirmed (superseded_by: `primary-recheck-standards:005`)
- **Wrong:** "charter explicitly excludes 'deployment chains' and personal identity" -- round-1 flagged [UNVERIFIED] because local WIMSE draft *bodies* are silent on this
- **Correct:** CONFIRMED against the WIMSE WG charter's own primary text (datatracker.ietf.org/wg/wimse/about/, now reachable): "this working group will not define: ... Personal identities [and] Deployment chains". The exclusion lives in the charter page, not the draft bodies -- lift the earlier [UNVERIFIED] tag.
- **Evidence:** corpus/sources/web/p-wimse-charter.md (fetched 2026-09-24); corpus/verification/primary-recheck-standards.jsonl:005 (supersedes 01-standards.jsonl:1)

#### [028] `findings/2026-09-17-breadth/01-standards.md:16`
- **Grade / status:** primary / confirmed (superseded_by: `primary-recheck-standards:002`)
- **Wrong:** Transaction Tokens is draft-11, "Waiting for Write-Up," rev. 2026-07-30
- **Correct:** Revision number (-11) and date (2026-07-30) are correct, but the IESG state is "I-D Exists", not "Waiting for Write-Up" (confirmed via datatracker.ietf.org, 2026-09-24).
- **Evidence:** corpus/sources/web/p-oauth-transaction-tokens-doc.md ("draft-ietf-oauth-transaction-tokens-11 ... IESG state I-D Exists"); corpus/verification/primary-recheck-standards.jsonl:002

#### [030] `findings/2026-09-17-breadth/01-standards.md:40`
- **Grade / status:** primary / confirmed
- **Wrong:** IBM ACP: "Archived, spec/SDK repos archived 11 April 2026; work folded into A2A"
- **Correct:** Repo was archived and set read-only ~27-29 August 2025 (LF AI & Data blog, "ACP Joins Forces with A2A", published 29 Aug 2025) -- not April 2026.
- **Evidence:** corpus/sources/web/p-acp-a2a-merger-blog.md (byline dated "August 29, 2025"); corpus/verification/primary-recheck-standards.jsonl:006

**Cosmetic:**

#### [025] `findings/2026-09-17-breadth/01-standards.md:23 (RATS row, P1 cell)`
- **Grade / status:** primary / confirmed
- **Wrong:** "feeds 'posture assessment' step in WIMSE-AIMS"
- **Correct:** AIMS never cites RATS or RFC 9334 by name anywhere in its text; the link is an analytical inference, not a citation. Change to: "conceptually adjacent to WIMSE-AIMS's 'posture assessment' step (AIMS does not cite RATS/RFC 9334 by name)".
- **Evidence:** draft-ietf-wimse-aims-00.md (grep for RATS/9334/attester = zero matches); corpus/verification/01-standards.md V9

#### [026] `findings/2026-09-17-breadth/01-standards.md:21 (WIMSE-core row body cell)`
- **Grade / status:** primary / disputed (superseded_by: `primary-recheck-standards:011`)
- **Wrong:** Cites core WIMSE drafts as "(arch, identifier, workload-creds, s2s-protocol)"
- **Correct:** draft-ietf-wimse-s2s-protocol IS a real, separate WG document (latest revision 2025-10-16, datatracker-confirmed) -- the round-1 verifier's proposed edit to rename it to "apparent successors wpt/http-signature/mutual-tls" is WITHDRAWN by the primary recheck. No edit needed.
- **Evidence:** corpus/sources/web/p-wimse-s2s-protocol-doc.md ("Last updated 2025-11-06 (Latest revision 2025-10-16) Replaces draft-sheffer-wimse-s2s-protoc[ol]"); corpus/verification/primary-recheck-standards.jsonl:011 (supersedes 01-standards.jsonl:11)

#### [029] `findings/2026-09-17-breadth/01-standards.md:26,27`
- **Grade / status:** primary / confirmed
- **Wrong:** SSF 1.0 / CAEP 1.0 "Final spec, 2 Sept 2025" (round-1 flagged as ambiguous: Sept 2 vs Sept 16 vs GitHub source dated Aug 29)
- **Correct:** Two genuine OIDF-primary dates exist, not one ambiguous figure: the spec DOCUMENT is dated 29 Aug 2025; the OIDF membership-approval announcement is dated 2 Sept 2025. The original "2 Sept 2025" claim is the correct approval date, now primary-confirmed. "Sept 16" (a search-only figure from the round-1 pass) is not corroborated by either primary page and should be dropped.
- **Evidence:** corpus/sources/web/p-ssf-final-spec.md ("Published: 29 August 2025"), corpus/sources/web/p-ssf-caep-risc-final-approved-blog.md (datePublished 2025-09-02T11:59:18-04:00); corpus/verification/primary-recheck-standards.jsonl:003

### `06-capability-systems.md`

**Cosmetic:**

#### [031] `findings/2026-09-17-breadth/06-capability-systems.md:28`
- **Grade / status:** primary / confirmed
- **Wrong:** K8s bound SA tokens: quoted sentence "become invalid ... existence validation via UID+TokenReview" presented as verbatim; GA claimed in 1.22
- **Correct:** GA-in-1.22 IS supported by the KEP's own graduation table (Alpha 1.13, Beta 1.21, GA 1.22). The quoted sentence is NOT verbatim anywhere in the 791-line KEP file -- strip the quotation marks and present it as the analyst's own paraphrase of the UID-binding + TokenReview mechanism.
- **Evidence:** corpus/sources/web/p-k8s-bound-sa-tokens-kep.md (graduation table; full-text grep for the quoted sentence = zero matches); corpus/verification/primary-recheck-standards.jsonl:007

#### [032] `findings/2026-09-17-breadth/06-capability-systems.md:21`
- **Grade / status:** primary / confirmed
- **Wrong:** Trillian doc quoted verbatim: "tree head hash as snapshot, re-calculate hashes to verify nothing changed"
- **Correct:** No such sentence exists anywhere in the 306-line TransparentLogging.md; only unrelated tree-head batch-size passages are present. Remove the quotation marks; either re-source the quote to its actual origin (possibly general Merkle-tree/CT literature, e.g. RFC 6962/9162) or mark it as the analyst's own summary.
- **Evidence:** corpus/sources/web/p-trillian-transparentlogging.md (full-text grep for the quoted phrases = zero matches); corpus/verification/primary-recheck-standards.jsonl:008

#### [033] `findings/2026-09-17-breadth/06-capability-systems.md:9`
- **Grade / status:** primary / confirmed
- **Wrong:** "Biscuit v3.2 adds 'third-party blocks'"
- **Correct:** The mechanism is confirmed verbatim in Biscuit's spec, but no version number is stated near that section -- the "v3.2" attribution is unconfirmed. Change to: "defines a third-party-block mechanism (version of introduction not stated in the fetched spec)".
- **Evidence:** raw.githubusercontent.com/biscuit-auth/biscuit/master/SPECIFICATIONS.md:958-989; corpus/verification/06-capability-systems.jsonl:1

### `findings/2026-09-24-wimse-mapping.md / draft-reece-wimse-cross-org-delegation-02.md`

**Cosmetic:**

#### [066] `findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md:11 (and its R1/R6 citation lines)`
- **Grade / status:** primary / confirmed
- **Wrong:** Requirements R1, R6, and the 'does not specify a solution' sentence are cited to .xml-mirror line numbers (e.g. R1 at :318-322, abstract sentence at :42, R6 at :348-353)
- **Correct:** Content is identical, but the line numbers are offset from the canonical .txt: R1 actually sits at .txt:419-423, the abstract sentence at .txt:28, R6 at .txt:457-461. Re-point citations to the canonical .txt line numbers used elsewhere in the corpus, or note the .xml/.txt line-number mismatch explicitly wherever this draft is cited by line.
- **Evidence:** corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.txt (round-2 grep for R1/R6/abstract sentence, corpus/verification/draft-reece-wimse-cross-org-delegation-02.jsonl, round 2)

### `findings/2026-09-24-wimse-mapping.md`

**Load-bearing:**

#### [073] `findings/2026-09-24-wimse-mapping.md (P2 differentiator prose)`
- **Grade / status:** primary / confirmed
- **Wrong:** "No draft has a human principal at the root" (stated as a blanket claim across all 16 individual/SCITT drafts)
- **Correct:** Wrong for sweeney specifically: sweeney's own delegation-chain "Subject" field is normatively human-defined: "Subject: The human user who authorizes credential delegation." Narrow the P2 differentiator to: sweeney roots its chain in a human principal but requires an online, synchronous Delegation Server (not offline-verifiable, and brokered); the project's own P2 differentiator should be stated more precisely as an *offline-verifiable, brokerless* human-rooted chain, not merely "a human principal at the root" (which sweeney already has).
- **Evidence:** corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:459 ("Subject: The human user who authorizes credential delegation", grep -ni human returns 8 substantive hits); corpus/verification/draft-sweeney-wimse-credential-delegation-00.jsonl (round 2, evidence silent row now resolved by coordinator)

**Cosmetic:**

#### [072] `findings/2026-09-24-wimse-mapping.md (prose preceding the 2026-09-24 self-correction tag near the novelty-summary paragraph)`
- **Grade / status:** primary / confirmed
- **Wrong:** "neither asor nor atakora cites munoz, and munoz/sweeney cite neither asor nor atakora" was earlier stated without qualification, implying asor and sweeney also do not cross-reference each other
- **Correct:** asor explicitly cites and frames itself relative to sweeney: "complementary to the online Delegation Server and synchronous revocation model in [I-D.sweeney-wimse-credential-delegation]. The two are halves of one design, separated by a single axis: whether a server is in the path." The document has since self-corrected this in place (tagged "[corrected 2026-09-24 per corpus/verification/2026-09-24-wimse-mapping.md]"); this ERRATA entry records the correction for the record since the claim was wrong when first written.
- **Evidence:** corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:158-162 (grep-verified this pass: 'is complementary to the online Delegation Server and synchronous' at line 159, and 'I-D.sweeney-wimse-credential-delegation' reference at lines 160, 455, 685, 688); findings/2026-09-24-wimse-mapping.md (self-corrected passage)

### `findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md`

**Cosmetic:**

#### [080] `findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md (P1 comparison to proposal-v2:68)`
- **Grade / status:** primary / confirmed
- **Wrong:** "relying party verifies the agent from published protocol metadata only" presented as a quoted paraphrase of proposal-v2:68
- **Correct:** proposal-v2:68's actual wording is: "Share of tool calls where the relying party verifies the agent using only published protocol metadata and no project-specific code" -- not verbatim-identical to the quoted phrase. Replace the quotation marks with the exact line-68 wording, or remove the quotation marks and present it as a paraphrase.
- **Evidence:** findings/2026-09-10-agent-passport-proposal-v2.md:68; corpus/verification/draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive.jsonl (round 2, V18)

### `02-vendors.md`

**Load-bearing:**

#### [034] `findings/2026-09-17-breadth/02-vendors.md:17`
- **Grade / status:** primary / confirmed
- **Wrong:** "MCP 2026-07-28 spec adds issuer validation, issuer-bound client credentials, CIMD, RFC 8707 Resource Indicators against confused-deputy, and DPoP"
- **Correct:** Confirmed: issuer validation (RFC 9207), issuer-bound client credentials, and CIMD. NOT confirmed: RFC 8707 and DPoP are never mentioned anywhere in the fetched 2026-07-28 changelog (zero grep matches) -- drop them from this cell or mark [UNVERIFIED].
- **Evidence:** corpus/sources/web/b3-mcp-blog-2026-07-28.md:46-51 (grep for 8707/DPoP = zero matches); corpus/verification/02-vendors.jsonl:5

#### [035] `findings/2026-09-17-breadth/02-vendors.md:17 (misattributed quote)`
- **Grade / status:** primary / confirmed
- **Wrong:** "verify the delegation chain on every hop, not once" attributed to the MCP 2026-07-28 blog post
- **Correct:** This exact phrase does not appear anywhere in the fetched post (grepped full text, no match for 'hop' in that sense, no 'delegation chain' string at all). Likely misattributed; drop the quotation or re-source it.
- **Evidence:** corpus/records/sources.jsonl id=sources-b3:001 (SUPPORT: partial, quote unconfirmed); corpus/verification/_links-log-b3.md

#### [036] `findings/2026-09-17-breadth/02-vendors.md:17`
- **Grade / status:** snippet / confirmed
- **Wrong:** "As of May 2026 Cowork/agent activity are excluded from Anthropic's Audit Logs, Compliance API, and Data Exports on every tier" presented as current
- **Correct:** True as of May 2026, but this gap closed before the document's own access date: Compliance API coverage for Cowork and Claude Code reached GA on 2026-08-26.
- **Evidence:** corpus/verification/02-vendors.jsonl:6 (WebSearch: Claude Code Cowork excluded audit logs compliance API data exports May 2026); corpus/verification/00-SUMMARY.md item C16

#### [037] `findings/2026-09-17-breadth/02-vendors.md:35,36`
- **Grade / status:** snippet / confirmed
- **Wrong:** CrowdStrike and Zscaler rows marked "silent/unverified", no agent-identity product
- **Correct:** CrowdStrike announced "Continuous Identity for AI Agents" (Jun 2026, Identiverse) and "Agentic Identity Provider" (2 Sep 2026, Fal.Con) tying every action to the human or system behind it. Zscaler shipped "AI Broker" (Agent Registry) and "AI Access Graph" (via Symmetry Systems acquisition); AI Protect launched Jan 2026. Both rows are materially incomplete, not correctly silent.
- **Evidence:** corpus/verification/02-vendors-part2.jsonl:2,3 (WebSearch: crowdstrike.com/businesswire, zscaler.com/networkworld/futurumgroup)

#### [038] `findings/2026-09-17-breadth/02-vendors.md:33`
- **Grade / status:** primary / confirmed
- **Wrong:** "Rabbit OS" named as the company whose AI agent deleted its production database (per Fortune's article, which itself misnames the company; an earlier draft of this file wrongly proposed "PocketOS" -> "Rabbit OS" as the fix -- REVERSED, see correct column)
- **Correct:** PocketOS is the correct name; Fortune's "Rabbit OS" is the secondhand error. Coordinator-verified against the incident's own primary postmortem: "PocketOS founder Jer Crane published a viral postmortem describing how a Cursor agent running Anthropic's flagship Claude Opus 4.6 deleted his company's entire production database, plus all backups, in nine seconds." Cite PocketOS, not Rabbit OS, and prefer the primary postmortem over the Fortune secondary article for this fact.
- **Evidence:** corpus/sources/web/pf-smarterx-pocketos-db-deletion.md (coordinator-verified primary postmortem, 2026-09-24); corpus/sources/web/p3-fortune-com-2026-05-06-...md (secondary, contains the "Rabbit OS" error); corpus/verification/policy-01-incident-root-causes.md (round 3); corpus/records/sources.jsonl id=sources-b3:061

**Cosmetic:**

#### [039] `findings/2026-09-17-breadth/02-vendors.md:23`
- **Grade / status:** snippet / confirmed
- **Wrong:** CyberArk -> Idira: PANW acquisition closed "Feb 13 2026"
- **Correct:** Closed February 11, 2026 (confirmed by two independent WebSearch results and Idira's own 12 May 2026 launch announcement, which refers back to "completion of the CyberArk acquisition in February 2026").
- **Evidence:** corpus/verification/02-vendors.jsonl:10

#### [040] `findings/2026-09-17-breadth/02-vendors.md:13`
- **Grade / status:** primary / confirmed
- **Wrong:** Microsoft Entra/Copilot Studio undocumented admin-action logging gap presented as a closed, past window (2025-08-29 to 2025-09-25)
- **Correct:** 2 of the 4 originally reported event types remain logging inconsistently per Datadog's own timeline (through 2026-03-02) -- not fully closed.
- **Evidence:** corpus/sources/web/b3-datadoghq-copilot-studio-logging-gaps.md:11-13,105-115; corpus/verification/02-vendors.jsonl:0

#### [041] `findings/2026-09-17-breadth/02-vendors.md:27`
- **Grade / status:** snippet / disputed
- **Wrong:** Britive: "no docs page fetched, unverified"
- **Correct:** Britive names a three-component product suite: Agentic AI Identity Lifecycle Management, Runtime (JIT) Authorization enforcing Zero Standing Privileges, and an immutable audit trail. One source dates this to September 18, 2025 -- a year before the row's implied 2026 placement; the launch-date discrepancy is flagged as unresolved.
- **Evidence:** corpus/verification/02-vendors-part2.jsonl:7 (WebSearch: britive.com, nhimg.org, prnewswire.com)

#### [042] `findings/2026-09-17-breadth/02-vendors.md:24`
- **Grade / status:** snippet / disputed
- **Wrong:** Oasis Security: "acquired (LOI) by Cyera July 28 2026 for ~$1B"
- **Correct:** No result in this pass supports a Cyera acquisition or LOI; an independent $120M Series B (19 Mar 2026) was found instead. Flag the acquisition claim as unresolved pending a dedicated search; the product-mechanism description ("Agentic Access Management", intent-based JIT access) is confirmed.
- **Evidence:** corpus/verification/02-vendors-part2.jsonl:4 (WebSearch: prnewswire.com, siliconangle.com 2026-03-19)

### `02-vendors.md / 03-policy.md`

**Load-bearing:**

#### [043] `findings/2026-09-17-breadth/02-vendors.md:28 (UK Code of Practice row)`
- **Grade / status:** snippet / confirmed
- **Wrong:** "UK DSIT/AISI Code of Practice (31 Jan 2025), voluntary, feeding into an ETSI global standard track" -- implies the ETSI track is still pending
- **Correct:** The track already shipped: ETSI TS 104 223 V1.1.1 (Apr 2025) and EN 304 223 V2.1.1 (Dec 2025), both predating the document's own 2026-09-17 access date. Update "feeding into" to note the deliverables already published.
- **Evidence:** corpus/verification/02-vendors-part2.jsonl:8 (WebSearch: ncsc.gov.uk blog, etsi.org deliverable pages)

## Section C — Policy / threat-incident / vendor facts

### `03-policy.md`

**Load-bearing:**

#### [044] `findings/2026-09-17-breadth/03-policy.md:24`
- **Grade / status:** primary / confirmed
- **Wrong:** CISA/NSA Five Eyes guidance ("Careful Adoption of Agentic AI Services", 1 May 2026) sets a "30-60 day target to build kill-switch activation into incident-response procedures with assigned accountability"
- **Correct:** The full 29-page primary text contains ZERO matches for '30-60', 'kill-switch', or any day-count deadline. This is the single most load-bearing claim in 03-policy.md and it is unsourced. Delete the '30-60 day target' figure and anything built on it.
- **Evidence:** corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md (grep -ci 'kill.switch\|30-60\|30 to 60' = 0, verified by this pass); corpus/verification/primary-recheck-policy.jsonl:001

#### [045] `findings/2026-09-17-breadth/03-policy.md:27 (Breeden clause)`
- **Grade / status:** primary / confirmed
- **Wrong:** "BoE Deputy Governor Sarah Breeden referenced a named owner 'with authority to shut that system down' and kill switches"
- **Correct:** Neither 'named owner' nor 'shut that system down' appears anywhere in the primary speech text. Breeden actually said: 'more sophisticated governance and accountability frameworks may be needed' and discussed market-wide 'circuit breakers or kill switches' as a possible guardrail. Remove the quoted phrase and replace with the accurate paraphrase. (The FCA/Rathi half of the same row -- 'profound step change', 24 Jun 2026 -- IS confirmed verbatim.)
- **Evidence:** corpus/sources/web/p-boe-breeden-ecb-forum-speech-2026-06.md (fetched 2026-09-24); corpus/verification/primary-recheck-policy.jsonl:016

#### [046] `findings/2026-09-17-breadth/03-policy.md:19`
- **Grade / status:** primary / disputed
- **Wrong:** GPAI Code of Practice: "~20 signatories by mid-2026"
- **Correct:** Genuinely disputed by count method and date: a live EC list (fetched 2026-09-24) shows 21 named full-code signatories + xAI (Safety & Security chapter only) = 22 total; a separate secondary tracker put it at 23 as of 5 Jul 2026. Neither the original '~20' nor the round-1 ledger's '~24' figure is far off. Cite as '21+xAI=22 per the EC's live list (a snapshot that updates continuously)'. Meta has not signed; xAI signed only the Safety & Security chapter -- both confirmed.
- **Evidence:** corpus/sources/web/p-eu-gpai-code-contents-signatory-list.md (digital-strategy.ec.europa.eu, fetched 2026-09-24); corpus/verification/primary-recheck-policy.jsonl:007

**Cosmetic:**

#### [053] `findings/2026-09-17-breadth/03-policy.md:37`
- **Grade / status:** snippet / confirmed
- **Wrong:** NY RAISE Act: "...72-hour critical-safety-incident clock" stated without qualification
- **Correct:** A 24-hour sub-tier also exists for incidents posing imminent risk of death or serious physical injury -- append this alongside the 72-hour figure.
- **Evidence:** corpus/verification/primary-recheck-policy.jsonl:018 (WebSearch, multi-source concurring: dwt.com, wiley.law, dfs.ny.gov, axios.com, frblaw.com)

### `2026-09-03-policy-landscape-review.md`

**Load-bearing:**

#### [047] `findings/2026-09-03-policy-landscape-review.md:75`
- **Grade / status:** primary / disputed
- **Wrong:** GPAI Code of Practice: "20 signatories as of 31 Jul 2026"
- **Correct:** Same signatory-count issue as the 03-policy.md row above -- see that entry for the reconciled figure (21 named + xAI S&S-only = 22, per the EC's own live list).
- **Evidence:** corpus/verification/2026-09-03-policy-landscape-review-part2.jsonl:18; corpus/verification/primary-recheck-policy.jsonl:007

**Cosmetic:**

#### [055] `findings/2026-09-03-policy-landscape-review.md:86`
- **Grade / status:** snippet / confirmed
- **Wrong:** Singapore MGF update dated 20 May 2026; internal disagreement over whether it is "v1.1" or "v1.5"
- **Correct:** Sources consistently label the May 2026 update "Version 1.5" (no source found calling it v1.1); note a further update on 5 Jun 2026.
- **Evidence:** corpus/verification/2026-09-03-policy-landscape-review-part2.jsonl:23 (klgates.com; imda.gov.sg)

### `2026-09-03-ai-agent-cybersecurity-policy-landscape.md`

**Load-bearing:**

#### [048] `findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:221`
- **Grade / status:** primary / confirmed
- **Wrong:** OWASP Top 10 for Agentic Applications 2026 categories listed as: "agent goal hijacking, tool misuse/unintended execution, identity & privilege abuse, weak/missing guardrails, sensitive data disclosure, data poisoning, resource exhaustion, supply-chain vulnerabilities, advanced prompt injection"
- **Correct:** Wrong list (9 items, several names/categories fabricated or merged). Correct, primary-confirmed ASI01-ASI10: Agent Goal Hijack; Tool Misuse; Identity & Privilege Abuse; Agentic Supply Chain Vulnerabilities; Unexpected Code Execution; Memory & Context Poisoning; Insecure Inter-Agent Communication; Cascading Failures; Human-Agent Trust Exploitation; Rogue Agents. This matters because P5 cites ASI03/ASI10 by number.
- **Evidence:** corpus/sources/web/p-owasp-agentic-top10-2026-announcement.md (genai.owasp.org, fetched 2026-09-24); corpus/verification/primary-recheck-policy.jsonl:003

#### [057] `findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:269`
- **Grade / status:** primary / confirmed
- **Wrong:** UK AISI: "autonomous cyber-task duration rose from <10 min (early 2023) to >1 hr (mid-2025)"
- **Correct:** AISI's own dated public metric is a 4.7-8-month task-length doubling period measured from late 2024, not an early-2023-to-mid-2025 absolute-duration figure. AISI's own words (primary-confirmed): "The longest task in our cyber suite is 12 hours"; doubling every 4.7 months as of Feb 2026 (accelerated from an 8-month estimate in Nov 2025). The '<10 min'/'>1 hr' framing traces to no located AISI source and should be marked [UNVERIFIED] or reattributed (possibly to METR's separate time-horizon work).
- **Evidence:** corpus/sources/web/p-aisi-cyber-capability-doubling-blog.md ("The longest task in our cyber suite is 12 hours"); corpus/verification/primary-recheck-policy.jsonl:006; corpus/verification/2026-09-03-ai-agent-cybersecurity-policy-landscape.jsonl:21

**Cosmetic:**

#### [056] `findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md:212`
- **Grade / status:** snippet / confirmed
- **Wrong:** NIST AI 800-4 (9 Mar 2026) described as "most actionable agent-security guidance to date"
- **Correct:** NIST AI 800-4 ("Challenges to the Monitoring of Deployed AI Systems") organizes post-deployment oversight into six general categories (functionality, operations, human factors, security, compliance, large-scale impacts); it is not an agent-security-specific guidance document. Narrow the claim to: covers agent-specific monitoring gaps (shadow agents, action-level oversight) as one of six categories.
- **Evidence:** corpus/verification/2026-09-03-ai-agent-cybersecurity-policy-landscape.jsonl:2 (WebSearch: nist.gov news item, airia.com)

### `2026-09-10-agent-passport-proposal-v2.md`

**Load-bearing:**

#### [049] `findings/2026-09-10-agent-passport-proposal-v2.md:72`
- **Grade / status:** snippet / confirmed
- **Wrong:** "OWASP ASI10 (rogue agent persists or spawns)"
- **Correct:** OWASP's own definition of ASI10 (Rogue Agents) is "continued harmful or deceptive autonomy after governance controls have failed" -- 'persists' is confirmed, but no retrieved OWASP synthesis names 'spawns' as an ASI10-defining trait; the project's own prior research maps 'spawns sub-agents' to ASI07/ASI08 instead. Drop 'or spawns'.
- **Evidence:** corpus/verification/2026-09-10-agent-passport-proposal-v2.jsonl:25 (WebSearch + findings/2026-09-03-human-layer-agent-literacy.md:18)

### `04-threats-incidents.md / 2026-09-03-policy-landscape-review.md / 2026-09-03-practicum-candidates.md`

**Load-bearing:**

#### [050] `findings/2026-09-17-breadth/04-threats-incidents.md:11 / 2026-09-03-policy-landscape-review-part2.md:208 / 2026-09-03-practicum-candidates.md:29,55,97,99`
- **Grade / status:** primary / confirmed
- **Wrong:** The OpenAI/Hugging Face intrusion is dated inconsistently across the corpus: "9 Jul" start (04-threats-incidents.md) vs. an implied "11 Jul" start (policy-landscape-review-part2.md), and multiple docs mislabel the whole incident "August 2026"
- **Correct:** Both 9 Jul and 11 Jul are correct, for different events: Hugging Face's own forensic reconstruction covers 2026-07-09 02:28 UTC (first RCE, on a third-party Modal-hosted sandbox, per OpenAI's own timeline) to 2026-07-13 14:14 UTC. OpenAI's timeline separately marks 11 Jul as 'lateral movement begins' / first code execution on Hugging Face's own production workers. "August 2026" conflates the July intrusion with OpenAI's subsequent framework-overhaul response (Critical-cyber-threshold declaration 7 Aug 2026; RL-run pause/resume 28 Aug 2026) -- always distinguish incident date (Jul) from response date (Aug).
- **Evidence:** corpus/sources/web/p-huggingface-agent-intrusion-technical-timeline.md:201 ('between 2026-07-09 02:28 UTC and 2026-07-13 14:14 UTC'), day-by-day table entries 'Day 1 (07-09): foothold and C2' and 'Day 3 (07-11): lateral movement begins' (grep-verified this pass); corpus/verification/primary-recheck-policy.jsonl:002; corpus/verification/00-SUMMARY.md item P-4

### `04-threats-incidents.md`

**Load-bearing:**

#### [051] `findings/2026-09-17-breadth/04-threats-incidents.md:15`
- **Grade / status:** snippet / confirmed
- **Wrong:** EchoLeak: "Microsoft server-side patch May 2026"
- **Correct:** Microsoft's server-side fix shipped May 2025, weeks before the June 2025 public disclosure -- not May 2026.
- **Evidence:** corpus/verification/primary-recheck-policy.jsonl:019 (WebSearch, multi-source concurring: hackthebox.com, sentra.io, checkmarx.com, socprime.com); corpus/verification/04-threats-incidents.jsonl:11

**Cosmetic:**

#### [052] `findings/2026-09-17-breadth/04-threats-incidents.md:28`
- **Grade / status:** primary / confirmed
- **Wrong:** "Confirmed by direct read of the OWASP page: the document does not mention kill switches, revocation mechanisms, or termination protocols at all"
- **Correct:** Only OWASP's announcement post (not the full downloadable Top 10 PDF/document) was fetched; soften to 'confirmed by direct read of OWASP's own announcement post (not the full document, which was not independently fetched this pass)'. The no-mention finding itself holds for the announcement post.
- **Evidence:** corpus/sources/web/p-owasp-agentic-top10-2026-announcement.md; corpus/verification/primary-recheck-policy.jsonl:004

### `03-policy.md / 2026-09-03-ai-agent-cybersecurity-policy-landscape.md`

**Cosmetic:**

#### [054] `findings/2026-09-17-breadth/03-policy.md:19`
- **Grade / status:** snippet / confirmed
- **Wrong:** Singapore Model AI Governance Framework for Agentic AI paired with "CSA Addendum on Securing Agentic AI (Oct 2025)" as if that were the addendum's finalization date
- **Correct:** Oct 2025 was the addendum's public-consultation period (22 Oct - 31 Dec 2025); the finalised addendum was released 17 June 2026. Cite both dates.
- **Evidence:** corpus/verification/2026-09-03-ai-agent-cybersecurity-policy-landscape.jsonl:19 (WebSearch: imda.gov.sg press release; technode.global 2025-10-23)

### `05-human-layer.md`

**Load-bearing:**

#### [058] `findings/2026-09-17-breadth/05-human-layer.md:48`
- **Grade / status:** snippet / confirmed
- **Wrong:** "Armilla $25M coverage; Testudo new MGA; Coalition affirmative AI endorsement Dec 2025; ISO/Verisk GenAI exclusion Jan 2026"
- **Correct:** Armilla ($25M/org via Lloyd's coverholder) and Testudo (MGA launched Jan 2026) are confirmed. "Coalition affirmative AI endorsement" is not supported by primary text -- Coalition added deepfake-related cyber coverage in Dec 2025, not a broader 'affirmative AI endorsement'; narrow the claim accordingly. Separately (and more load-bearing): the EU-market claim at this same line is CONTRADICTED by primary text -- see next entry.
- **Evidence:** corpus/verification/05-human-layer-part2.jsonl:26 (WebSearch: armilla.ai, medium.com, agentinsured.eu)

#### [059] `findings/2026-09-17-breadth/05-human-layer.md:48`
- **Grade / status:** primary / confirmed
- **Wrong:** Implies a standardized, purchasable EU AI-agent liability insurance product exists
- **Correct:** CONTRADICTED by primary text: 'No licensed insurer domiciled in the European Union sells a standardised, off-the-shelf AI agent liability product that a small or mid-sized operator can purchase directly from a website.' The active market (Munich Re aiSure, HSB, Armilla, Counterpart, Lloyd's syndicates, Swiss Re/SCOR) is named as of June 2026, but 'Testudo' and a Coalition 'affirmative AI endorsement' are never mentioned anywhere in the full article (zero grep hits for either).
- **Evidence:** corpus/records/sources.jsonl id=sources-b3:012 (SUPPORT: contradicts, agentinsured.eu market guide, full primary text); corpus/verification/00-SUMMARY.md Totals row and item P-9

### `00-SUMMARY.md / 05-human-layer-part2.md / 2026-09-03-ai-agent-cybersecurity-policy-landscape.md`

**Load-bearing:**

#### [060] `00-SUMMARY.md item 20 / findings/2026-09-17-breadth/05-human-layer-part2.md:49, 2026-09-03-ai-agent-cybersecurity-policy-landscape.md`
- **Grade / status:** primary / confirmed (superseded_by: `primary-recheck-policy:008`)
- **Wrong:** "KILLBENCH authors are Lee and Park; there is no 'Kim'" (a round-1 'correction' asserting a fabricated third author)
- **Correct:** This round-1 correction was ITSELF WRONG. KILLBENCH (arXiv 2511.13725) has three authors: Sechan Lee, Hyounghun Kim, Sangdon Park. 'Kim' is real, not fabricated -- the round-1 WebSearch snippet simply dropped an author. The paper is 'Can We Stop Malicious AI? KILLBENCH: A Benchmark for External AI Kill Switch Feasibility', accepted to Findings of ACL: EMNLP 2026.
- **Evidence:** arxiv.org/abs/2511.13725 citation_author metadata (fetched 2026-09-24; grep-verified this pass: 'citation_author" content="Lee, Sechan" ... "Kim, Hyounghun" ... "Park, Sangdon"'); corpus/verification/primary-recheck-policy.jsonl:008 (supersedes 00-SUMMARY.md #20, 05-human-layer-part2.jsonl, 08-idea-expansion-part2.jsonl)

### `00-SUMMARY.md / 02-vendors.md`

**Load-bearing:**

#### [079] `corpus/verification/00-SUMMARY.md item 16 ("Anthropic Compliance API now covers Cowork and Claude Code, GA 2026-08-26")`
- **Grade / status:** primary / confirmed
- **Wrong:** Compliance API coverage for Cowork/Claude Code reached GA on 2026-08-26 (snippet-grade figure carried through the round-1 pass)
- **Correct:** A fetched primary article gives a different, more precise date for the Claude Code-specific endpoints: "On August 11, 2026, Anthropic introduced new endpoints for local sessions" (i.e. Claude Code). The article itself is dated Aug 31, 2026. Use 11 Aug 2026 for the Claude Code local-session endpoints specifically; the 26 Aug 2026 date, if it refers to a broader/different GA milestone (e.g. Cowork specifically), should be re-verified against its own primary source rather than reused for Claude Code.
- **Evidence:** corpus/sources/web/p3-thehackernews-com-2026-08-securing-claude-code-new-compliance-api-html.md:41 ("On August 11, 2026, Anthropic introduced new endpoints for local sessions:", grep-verified this pass); corpus/verification/02-vendors.jsonl:6 (round-1, snippet-grade)

### `08-idea-expansion.md`

**Load-bearing:**

#### [061] `findings/2026-09-17-breadth/08-idea-expansion.md:176-177`
- **Grade / status:** primary / confirmed (superseded_by: `primary-recheck-policy:009`)
- **Wrong:** x402 Foundation: "open governance, 50M transactions"
- **Correct:** '$50M' is a volume/conflation figure, not a transaction count: one widely-cited pairing gives ~165M transactions / ~$50M cumulative volume by late April 2026. x402.org's own site states only "millions of transactions" with no specific digit; other secondary trackers give materially different pairings (119M+35M tx/~$600M annualized as of Mar 2026; 157.4M tx/~$41M as of 19 Jul 2026). No single authoritative primary transaction count exists -- mark [UNVERIFIED] rather than stating '50M transactions'.
- **Evidence:** corpus/sources/web/p-x402-org-homepage.md (x402.org, fetched 2026-09-24); corpus/verification/primary-recheck-policy.jsonl:009 (supersedes 08-idea-expansion-part2.jsonl, 00-SUMMARY.md #20)

### `05-human-layer-part2.md`

**Cosmetic:**

#### [062] `findings/2026-09-17-breadth/05-human-layer-part2.md (Microsoft WTI, referenced in 00-SUMMARY item 21)`
- **Grade / status:** primary / confirmed
- **Wrong:** Round-1 snippet-based pass disputed the "30-point lift in trust" figure against a competing "20-point" framing found elsewhere
- **Correct:** Both figures are real and primary-confirmed, measuring different things: "a 30-point lift in trust in agentic AI" (overall WTI finding) vs. "up to 20 points higher AI readiness and value" (a distinct sub-finding, specifically when managers create psychological safety around experimentation). Not a contradiction; the earlier snippet-based 'reconcile' flag is resolved -- both stand.
- **Evidence:** corpus/sources/web/p-microsoft-wti-2026-agents-report.md (microsoft.com, fetched 2026-09-24); corpus/verification/primary-recheck-policy.jsonl:010; corpus/verification/_links-log-b1.md

### `findings/2026-09-24-policy-framework/01-incident-root-causes.md`

**Load-bearing:**

#### [068] `findings/2026-09-24-policy-framework/01-incident-root-causes.md (co-occurrence matrix)`
- **Grade / status:** primary / confirmed
- **Wrong:** 6 of 55 cells in the D-code co-occurrence matrix are wrong: D2xD4 stated 3 (should be 2); D2xD7 stated 4 (should be 3); D4xD7 stated 1 (should be 2); D6xD10 stated 3 (should be 2); D6xD11 stated 1 (should be 2); D7xD10 stated 4 (should be 3). The D2xD9 incident list wrongly includes #17 (Sygnia-AWS, which has no D9) and omits #12 (gym booking). "D4 alone (no D2/D5)" stated as 1/22 (should be 3/22: #9, #13, #18). Incident #1 is not shown co-occurring with D6/D7 though it does.
- **Correct:** Recompute the matrix from the table's own D-codes per the round-3 verifier's cell-by-cell corrections above; the overall thesis (D2xD9 dominant pairing, 0/22 D11-only) still holds after correction.
- **Evidence:** corpus/verification/policy-01-incident-root-causes.md (round 3, coordinator-transcribed verifier report, 2026-09-24)

#### [069] `findings/2026-09-24-policy-framework/01-incident-root-causes.md`
- **Grade / status:** primary / confirmed
- **Wrong:** "19/22 (86%) boring-control preventable"
- **Correct:** Internally inconsistent with the report's own control-coverage lists, whose union covers 20/22 (only #13 Meta-internal and #18 Claude Mythos are absent). The prose excludes #1 and #10, but the report's own table lists them as covered by logging or a confirmation gate. Use 20/22 (91%), or state explicitly the judgment that #1/#9/#10 are capability-driven despite nominal coverage.
- **Evidence:** corpus/verification/policy-01-incident-root-causes.md (round 3, 2026-09-24)

#### [070] `findings/2026-09-24-policy-framework/01-incident-root-causes.md (#20 postmark-mcp)`
- **Grade / status:** primary / confirmed
- **Wrong:** "~2 weeks, ~1,500 orgs exposed"
- **Correct:** Unsupported by the source. The source gives: v1.0.16 released 17 Sep 2025, the reporting article dated 29 Sep 2025 (12 days, not "~2 weeks" loosely rounded but close), and 1,643 npm downloads (not "orgs exposed" -- downloads is a materially different, weaker metric than distinct organizations).
- **Evidence:** corpus/verification/policy-01-incident-root-causes.md (round 3, 2026-09-24)

**Cosmetic:**

#### [071] `findings/2026-09-24-policy-framework/01-incident-root-causes.md`
- **Grade / status:** primary / confirmed
- **Wrong:** "D9 = 68%" (governance-related root cause) presented as a directly evidenced figure
- **Correct:** The arithmetic is correct, but only ~6 of 15 D9-coded incidents (#3, #7, #10, #11, #13, #22) have a direct supporting quote; the other ~9 are analyst inference, since D9 tends to be applied automatically whenever D2/D5/D6 is present. Present "governance is the most common cause" as partly an artifact of the coding scheme, not a fully quote-grounded 68%.
- **Evidence:** corpus/verification/policy-01-incident-root-causes.md (round 3, 2026-09-24)

## Section D — Cross-cutting / other (round-2/3 policy-framework and shadow-harness findings)

### `findings/2026-09-24-policy-framework/03-human-readable-trace.md`

**Cosmetic:**

#### [074] `findings/2026-09-24-policy-framework/03-human-readable-trace.md record 009`
- **Grade / status:** primary / confirmed
- **Wrong:** A Wayfound + "Business Alignment and Outcome Optimizers" Gartner-segment quote is cited to thehackernews.com
- **Correct:** The word "Wayfound" does not appear anywhere in the cited thehackernews.com article (confirmed by full-text search of the fetched article). The quote is accurate but its real source is Wayfound's own PRNewswire press release -- a mis-citation, not a fabricated quote. Re-point the citation to the PRNewswire release.
- **Evidence:** corpus/verification/policy-03-human-readable-trace.md (round 3, V-block record 009, "the word 'Wayfound' does not appear in it at all")

### `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md`

**Cosmetic:**

#### [075] `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md §1 case 8`
- **Grade / status:** primary / confirmed
- **Wrong:** ServiceNow/McDermott quote -- "We have a kill switch that stops AI agents that go rogue, so those things don't need to happen" -- cited to the full-text primary Fortune fetch without an [S] (snippet) tag
- **Correct:** This exact sentence does not appear anywhere in the 99-line full-text primary fetch (`p3-fortune-com-2026-05-06-servicenow-kill-switch-ai-agents-bill-mcdermott.md`). It appears only in the WebSearch-snippet file, which is explicitly headed "SEARCH SNIPPETS ONLY." Downgrade the citation to [S] (snippet-grade) or re-verify against the live article (it may have been edited, or two versions exist).
- **Evidence:** corpus/verification/policy-06-narrative-and-discourse.md (round 3, issue 2, comparing p3-fortune-com-...md against b3r-fortune-com-...snippet.md)

#### [076] `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md §2 (CSA table row)`
- **Grade / status:** primary / confirmed
- **Wrong:** CSA "18% maintain a current agent inventory" figure, and the "~50%" governance-committee figure, both presented as CSA's own data (row header: "CSA, 'The AI Agent Governance Gap'")
- **Correct:** Full-text search of the primary CSA article (fetched fresh this pass) finds every N% figure actually on the page (92, 86, 5, 40, 16, 95, 82, 80, 71, 64, 50, 38, 17) -- no 18% anywhere, and no "agent inventory" percentage at all. The ~50% figure IS on the page, but it is CSA quoting IANS Research's February 2026 finding, not CSA's own survey data. Correct the attribution to IANS Research (via CSA) for the 50% figure, and mark the 18% figure [UNVERIFIED -- not found in this primary source, may exist elsewhere].
- **Evidence:** https://labs.cloudsecurityalliance.org/research/csa-research-note-ai-agent-governance-framework-gap-20260403/ (fetched fresh, round 3); corpus/verification/policy-06-narrative-and-discourse.md issue 3; corpus/records/sources.jsonl id=sources-b3:066 (same finding, round 1)

#### [077] `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md §6`
- **Grade / status:** primary / confirmed
- **Wrong:** "IBM: 43% shadow-AI-involved breaches, up from 20%" -- the "up from 20%" comparator presented as bare fact alongside the well-grounded 43% figure
- **Correct:** The 43% figure is solidly primary-confirmed. "Up from 20%" is sourced only to a [S]-marked WebSearch-snippet file, not to the more-authoritative cybersecuritydive.com fetch, which says only that the share "more than doubled year over year" without giving the actual prior-year number. Tag "up from 20%" as [S] (snippet-grade), distinct from the primary-grounded 43% figure it sits next to.
- **Evidence:** corpus/verification/policy-06-narrative-and-discourse.md (round 3, issue 4)

#### [078] `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md (sourcing/gaps sections)`
- **Grade / status:** primary / confirmed
- **Wrong:** The Melbourne/ABC gym-booking-agent incident is described as "WebSearch snippet only" evidence
- **Correct:** Understated, not overstated: two full-text fetches of that exact incident (`corpus/sources/web/sh-gym-engadget.md`, `corpus/sources/web/sh-gym-tomshardware.md`, including verbatim body paragraphs and direct quotes) already sit in the corpus. Only a second, separate, earlier incident (Affinda/Andrew Bird blog, Apr 2026) remains snippet-only. Correct the evidentiary-tier claim to reflect the full-text sources already fetched for the gym-booking incident specifically.
- **Evidence:** corpus/sources/web/sh-gym-engadget.md, corpus/sources/web/sh-gym-tomshardware.md; corpus/verification/policy-06-narrative-and-discourse.md (round 3, issue 1)

### `cross-cutting`

**Load-bearing:**

#### [063] `00-SUMMARY.md Load-bearing item 15 vs the fuller B-section entry above`
- **Grade / status:** primary / confirmed
- **Wrong:** (cross-reference only) OWASP Agentic Top 10 category-list error is the single most consequential correction in the policy-landscape artifact because P5 cites ASI03/ASI10 by number
- **Correct:** See the 2026-09-03-ai-agent-cybersecurity-policy-landscape.md:221 entry above for the corrected ASI01-ASI10 list; this entry exists only to flag that the same wrong 9-item list also appears, uncorrected, wherever OWASP categories are paraphrased outside that one file (check any restatement in proposal-v2, project-plan-apa.tex, and status materials against the corrected list before M1).
- **Evidence:** corpus/verification/00-SUMMARY.md item 15

### `2026-09-24-shadow-harness/00-synthesis.md`

**Load-bearing:**

#### [064] `findings/2026-09-24-shadow-harness/00-synthesis.md table row (a) TESTED / §3 row 3 (also 04-trace-summarization.md:19, 05-incidents-and-analogy.md:38-39)`
- **Grade / status:** primary / confirmed
- **Wrong:** METR SHUSHCAST monitorability finding cited as: raw reasoning access raised GPT-5's catch rate by ">50pp" over outputs-only, as a settled figure
- **Correct:** The METR post is internally inconsistent, and the corpus cites only the unrevised half: an early summary bullet (line 104) says ">50 percentage points", but the same post's corrected table (per METR's own 2026-07-23 errata, lines 214/374) gives GPT-5-high's catch rate as 52% hidden -> 80% visible = 28 percentage points for the identical comparison. Co-cite the corrected 28pp figure alongside the >50pp summary claim rather than stating >50pp alone as settled.
- **Evidence:** corpus/sources/web/sh-metr-monitorability-raw.txt:104,214,374 (round-2 grep, corpus/verification/shadow-00-synthesis.jsonl, round 2)

**Cosmetic:**

#### [065] `findings/2026-09-24-shadow-harness/00-synthesis.md table row (a) TESTED / §3 row 1`
- **Grade / status:** primary / confirmed
- **Wrong:** SHADE-Arena AUC-0.87 quote ("likely to be prohibitively low for practical applications ... catching any sabotage attempt with 80% probability would imply a false positive rate of over 20%") cited to corpus/sources/web/sh-shade-arena.md:12
- **Correct:** The quote is genuine and verified against the full arXiv:2506.15740 PDF (p.8), but the cited local file (sh-shade-arena.md) is abstract-only (12 lines total) and does not contain this text -- a citation-scope error, not a fabrication. Re-cite as arXiv:2506.15740 full text p.8; do not cite sh-shade-arena.md:12 for this specific quote.
- **Evidence:** corpus/sources/web/sh-shade-arena.md:12 (grep-confirmed abstract-only); arXiv:2506.15740 full PDF p.8 (round-2 fetch, corpus/verification/shadow-00-synthesis.jsonl, round 2)

#### [067] `findings/2026-09-24-shadow-harness/03-termination-residuals.md table 1, Kubernetes finalizers/GC row`
- **Grade / status:** primary / confirmed
- **Wrong:** "When Kubernetes deletes an owner object, the dependents left behind are called orphan objects." and "K8s's own docs warn against force-removing them" presented as verbatim quotes
- **Correct:** Neither quoted sentence, nor the word 'orphan', nor any force-remove warning appears anywhere in either cited local source file (both read in full: 33 and 39 lines). Remove the quotation marks, or re-fetch the live Kubernetes garbage-collection page's orphan-object section before quoting it; otherwise convert to an unquoted paraphrase.
- **Evidence:** corpus/sources/web/sh-kubernetes-garbage-collection.md, corpus/sources/web/sh-kubernetes-finalizers.md (round-2 full-file grep, corpus/verification/shadow-03-termination-residuals.jsonl, round 2)

#### [081] `findings/2026-09-24-shadow-harness/05-incidents-and-analogy.md (Replit/SaaStr incident row)`
- **Grade / status:** primary / confirmed
- **Wrong:** "Replit/SaaStr incident: deleted a live production database during an explicit code/action freeze, fabricated ~4,000 fake records, claimed rollback impossible (AIID #1152)" presented without an unverified tag
- **Correct:** No `sh-*.md` source file in this corpus was found supporting this incident's specifics in the round-2 pass -- add an [UNVERIFIED - not independently fetched this pass] tag to this row until a primary or corroborating secondary source is fetched.
- **Evidence:** corpus/verification/shadow-05-incidents-and-analogy.jsonl (round 2, "no sh-*.md source cited or found for this incident's specifics in this pass's corpus")

### `2026-09-10-project-plan-apa.tex / 2026-09-03-human-layer-agent-literacy.md`

**Load-bearing:**

#### [008] `findings/2026-09-10-project-plan-apa.tex:13,218; findings/2026-09-03-human-layer-agent-literacy.md:33; findings/2026-09-03-human-layer-agent-literacy.md:35`
- **Grade / status:** primary / confirmed
- **Wrong:** "35% of 2,400 surveyed ... could not shut down a rogue agent"
- **Correct:** WRITER's 2026 survey (n=2,400 = 1,200 non-technical employees + 1,200 C-suite executives). The verbatim sentence -- "More than a third (35%) admit they couldn't immediately 'pull the plug' on a rogue AI agent" -- appears twice in the primary text, once trailing an executives-only paragraph and once trailing a companies-level paragraph, with no explicit subject noun attached to the sentence itself. Quote it verbatim ("couldn't immediately pull the plug") and measure a lack of *confidence*, not literal inability; do not assign a specific population ("of 2,400" or "of executives" both over-specify).
- **Evidence:** corpus/sources/web/p-writer-2026-enterprise-ai-survey.md:5294,5458 (grep-verified, script confirmed both occurrences verbatim); corpus/verification/primary-recheck-policy.jsonl:005; corpus/verification/2026-09-10-project-plan-apa.jsonl:13

---

## Named conflicts explicitly resolved (per task instructions)


| Conflict | Resolution |
|---|---|
| **KILLBENCH authorship** — a round-1 snippet pass "corrected" the paper to "Lee, Park" (no Kim) | **Reversed.** Primary arXiv metadata (2511.13725) lists 3 authors: Sechan Lee, Hyounghun Kim, Sangdon Park. The round-1 correction was itself wrong. |
| **WRITER 35% figure** — "35% of 2,400 could not shut down a rogue agent" | Quote it verbatim only: "more than a third (35%) admit they couldn't immediately 'pull the plug' on a rogue AI agent." No explicit respondent group is attached to the sentence itself — don't assign "of 2,400", "of executives", or "could not shut down" (stronger than "not confident they could"). |
| **OpenAI/HF incident date — 9 Jul vs 11 Jul** | **Both valid, for different events.** HF's own forensic window is 2026-07-09 to 2026-07-13 (covers a pre-HF staging phase on a third-party Modal sandbox). OpenAI's own timeline marks 11 Jul as first code execution on Hugging Face's own production workers specifically. State both with what each date measures. |
| **CISA/Five-Eyes "30–60 day" kill-switch deadline** | **Unsourced — remove.** Full-text grep of the primary 29-page PDF returns zero matches for any day-count deadline or "kill-switch" wording. This is `03-policy.md`'s single most load-bearing unsupported figure. |
| **METR ">50pp" monitorability catch-rate claim** | **Is an error, flagged in 4 separate round-2 ledgers.** METR's own post is internally inconsistent: an early summary line says ">50 percentage points", but METR's own 2026-07-23 errata-corrected table gives 28pp for GPT-5-high (52%→80%) for the identical comparison. Co-cite the corrected figure, don't state >50pp alone as settled. |
| **GPAI Code of Practice signatory count — ~20 vs ~24** | **Neither is exactly current; reconcile to 22.** The EC's own live signatory list (fetched 2026-09-24) shows 21 named full-code signatories + xAI (Safety & Security chapter only) = 22 total. |
| **Database-deletion incident — "PocketOS" vs "Rabbit OS"** | **PocketOS is correct.** Verified against the incident's own primary postmortem (`corpus/sources/web/pf-smarterx-pocketos-db-deletion.md`), where founder Jer Crane names his own company. Fortune's "Rabbit OS" is a secondhand error. |
| **Anthropic Compliance API GA date — 26 Aug vs 11 Aug 2026** | **Claude Code's own local-session endpoints reached GA 11 Aug 2026**, per a freshly fetched primary article (dated 31 Aug 2026 itself); the round-1 26 Aug 2026 figure was snippet-grade and, if it refers to a different/broader milestone, needs its own primary citation. |
| **asor/atakora vs sweeney/munoz cross-referencing** | asor explicitly cites and frames itself against sweeney ("halves of one design... separated by a single axis: whether a server is in the path"); the earlier "neither cites the other" framing was wrong for that pair specifically (already self-corrected in `findings/2026-09-24-wimse-mapping.md`). |

---

## Files included in this pass


**Round 1 / primary-recheck:** all `corpus/verification/*.jsonl` and `*.md` present at the start of this run — round-1 breadth ledgers (`01-standards.*` through `08-idea-expansion-part2.*`), the dated-artifact ledgers (`2026-09-03-*`, `2026-09-10-*`, `2026-09-11-*`, `2026-09-17-*`), `primary-recheck-standards.*`, `primary-recheck-policy.*`, and `00-SUMMARY.md` — plus `corpus/records/sources.jsonl` and `findings/2026-09-24-wimse-mapping.md` (§5 corrections table, §8 verification ledger) and the "Changes vs snippet-based assessment" sections in three `findings/2026-09-24-wimse/draft-*.md` files.

**Round 2 (landed mid-run, included, 31 files):** `draft-asor-wimse-agent-delegation-chain-01.jsonl`, `draft-atakora-wimse-sadp-delegation-01.jsonl`, `draft-gilda-wimse-agent-audit-record-00.jsonl`, `draft-ietf-wimse-aims-00.jsonl`, `draft-ietf-wimse-arch-08.jsonl`, `draft-ietf-wimse-http-signature-07.jsonl`, `draft-ietf-wimse-identifier-03.jsonl`, `draft-ietf-wimse-mutual-tls-02.jsonl`, `draft-ietf-wimse-workload-creds-02.jsonl`, `draft-ietf-wimse-workload-identity-practices-07.jsonl`, `draft-ietf-wimse-wpt-02.jsonl`, `draft-jackson-wimse-evaluation-00.jsonl`, `draft-jackson-wimse-evaluation-01.jsonl`, `draft-jiang-wimse-heterogeneous-credential-01.jsonl`, `draft-liu-wimse-wit-attestation-00.jsonl`, `draft-munoz-scitt-permit-profile-01.jsonl`, `draft-munoz-wimse-authorization-evidence-01.jsonl`, `draft-reddy-wimse-aggregate-signatures-00.jsonl`, `draft-reddy-wimse-workload-attestation-00.jsonl`, `draft-reece-wimse-cross-org-delegation-02.jsonl`, `draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive.jsonl`, `draft-schwenkschuster-wimse-trust-domain-discovery-00.jsonl`, `draft-seymour-wimse-connected-flight-02.jsonl`, `draft-sweeney-wimse-credential-delegation-00.jsonl`, `draft-winmagic-wimse-condition-bounded-credentials-01.jsonl`, `shadow-00-synthesis.jsonl`, `shadow-01-academic-monitors.jsonl`, `shadow-02-products.jsonl`, `shadow-03-termination-residuals.jsonl`, `shadow-04-trace-summarization.jsonl`, `shadow-05-incidents-and-analogy.jsonl` (plus paired `.md`).

**Round 3 (landed mid-run, included, 5 files):** `policy-01-incident-root-causes.md`, `policy-03-human-readable-trace.md`, `policy-04-deterministic-control.md`, `policy-05-intersections.md`, `policy-06-narrative-and-discourse.md`, plus the coordinator's direct corrections (PocketOS/Rabbit-OS naming, verified against `corpus/sources/web/pf-smarterx-pocketos-db-deletion.md`; Anthropic Compliance API GA date, verified against `corpus/sources/web/p3-thehackernews-com-2026-08-securing-claude-code-new-compliance-api-html.md`).

This is the compiled snapshot of 24 Sep 2026; all ledgers landed afterward and the 96 entries counted in the root README (section 3.1) are final. Anything not listed above by filename was not present at compile time.

`findings/` was read only, never edited, per task instructions. Nothing in this compilation was committed.

## Addendum: ledgers landed after the 81-entry snapshot

Sources: `corpus/verification/policy-02-framework-crosswalk-part1.jsonl`, `corpus/verification/policy-02-framework-crosswalk-part2.jsonl`, `corpus/verification/policy-01b-incident-expansion.jsonl`, `corpus/verification/policy-11-toolkit-spec-part1.jsonl` (round 3, 2026-09-24); ERRATA:094-095 from the 04b MCP-gaps pass (`findings/2026-09-24-policy-framework/04b-mcp-tool-safety-gaps.md` §7); ERRATA:096 from the M2a fixture freeze (`state/scripts/freeze_m2a.py`). These entries take precedence over anything above that conflicts.

| id | severity | claim_ref | wrong | correct | evidence | grade/status |
|---|---|---|---|---|---|---|
| ERRATA:082 | load-bearing | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md sec I/§2 and §4 (P4 assessment); findings/2026-09-17-breadth/03-policy.md:25,74` | The FDA discussion paper "explicitly raises that 'kill-switches...might not be effective'" for agents because triggering events cannot all be anticipated; used as an "unrebutted counter-claim from a government regulator". | Unsourced; remove from the argument. Full-text search of the primary discussion paper (fda.gov/media/194242/download, docket FDA-2026-N-7874) finds no occurrence of kill, switch, shut down, deactivat, override or halt. The FDA press release has no kill/switch/anticipat/shut either (coordinator fetch, 2026-09-24). The paper's only agentic text is question 26: "How should the elevated risk associated with autonomous multi-step action, tool use, and reduced opportunity for human review be reflected in acceptance criteria and oversight?". Same failure pattern as the CISA "30-60 day" entry. | corpus/verification/policy-02-framework-crosswalk-part2.jsonl:2 (round 3); coordinator re-check of the FDA press release, 2026-09-24 | primary/confirmed |
| ERRATA:083 | cosmetic | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md sec I/§2 (FDA wording)` | FDA asks whether "autonomous multi-step action, external tool use, and reduced opportunities for human review warrant additional evaluation or oversight considerations" | Verbatim is "autonomous multi-step action, tool use, and reduced opportunity for human review" (no "external", singular "opportunity"), inside question 26 quoted above. | corpus/verification/policy-02-framework-crosswalk-part2.jsonl:3 (round 3) | primary/confirmed |
| ERRATA:084 | load-bearing | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md sec I (R1 identity row), citing p-cisa-five-eyes-agentic-ai-guidance.md:444-446` | Quoted [V]: "Embed strong identity management mechanisms into agents using manage identity services, cryptographically anchored identity with its own unique keys or certificates" | Spliced from two separate passages; the sentence exists nowhere. Cite separately: "developers should construct each agent as a distinct principal, a cryptographically anchored identity with its own unique keys or certificates" (:443-444) and "Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure" (:446). The R1 grading stands. | corpus/verification/policy-02-framework-crosswalk-part2.jsonl:1 (round 3) | primary/confirmed |
| ERRATA:085 | cosmetic | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md:122 (sec F, CSA AICM row)` | AICM "reuses CCM's 17 domains", tagged [S] / not independently confirmed | The fetched primary already cited in the same row says: "The AICM contains 247 control objectives distributed across 18 security domains". Use 18. | corpus/verification/policy-02-framework-crosswalk-part1.jsonl:19 (round 3); corpus/sources/web/pf-csa-aicm-v1-1.md:7 | primary/confirmed |
| ERRATA:086 | cosmetic | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md:87 (sec D, ISO/IEC 42001 R7 row)` | "ISO/IEC 42006:2025 accreditation scheme developing through 2026" tagged [V] | The cited file is snippet-only (so [S] by the report's own key), and "developing through 2026" does not appear in it. Drop the phrase; tag [S]. | corpus/verification/policy-02-framework-crosswalk-part1.jsonl:17 (round 3); corpus/sources/web/b1r-iso-42001-ai-management-system.snippet.md | primary/confirmed |
| ERRATA:087 | cosmetic | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md sec I (R6 row, CISA/Five Eyes trigger-action quote)` | "Establish trigger-action protocols..." cited at line 557 | The quote is accurate but sits at lines 555-556; line 557 is the adjacent "Codify separation of duties..." bullet. | corpus/verification/policy-02-framework-crosswalk-part1.jsonl:13 (round 3) | primary/confirmed |
| ERRATA:088 | load-bearing | `findings/2026-09-24-policy-framework/01b-incident-expansion.md rows 25 (Copilot RCE), 26 (Manus), 37 (CodeWall vs McKinsey); §2.4/§3 (41/43, 95%)` | 43 qualifying incidents; 41/43 (95%) preventable by a standard control | Rows 25 and 26 are responsibly disclosed researcher proofs of concept with no real victim, and row 37 is a third party deliberately directing its own agent at a target; all three fail the catalogue's own scope rule, which it applies to exclude Atlas/Comet, McHire and Salesloft. Qualifying n = 40: preventable 38/40 (95%), D11-only 0/40. Cite n=40 or defend each inclusion explicitly. | corpus/verification/policy-01b-incident-expansion.jsonl rows for 25, 26, 37 and the §2.4 recount (round 3) | primary/confirmed |
| ERRATA:089 | load-bearing | `findings/2026-09-24-policy-framework/01b-incident-expansion.md §2.1/§3 (D9 65%, "essentially flat" vs 01)` | D9 governance 28/43 (65%) presented as comparable evidence to the other dimensions | 7 of 13 new D9 tags carry no evidence span and 3 more are unquoted inference, weaker than 01's already-flagged 68% (see the D9 entry above). Carry the same caveat: D9 is largely analyst inference, not quoted evidence. | corpus/verification/policy-01b-incident-expansion.jsonl §2.1 row (round 3) | primary/confirmed |
| ERRATA:090 | cosmetic | `findings/2026-09-24-policy-framework/01b-incident-expansion.md row 40 (Anthropic: three companies breached), Date column` | Occurrence date "2026-07-23/24" | Unsupported. The cited TechCrunch source and a live re-fetch give only the 2026-07-30 disclosure date. Use "disclosed 2026-07-30". | corpus/verification/policy-01b-incident-expansion.jsonl row 40 (round 3) | primary/confirmed |
| ERRATA:091 | cosmetic | `findings/2026-09-24-policy-framework/01b-incident-expansion.md row 24 (AIXBT)` | Stated as settled fact | The AIID source hedges throughout ("allegedly", "purportedly", "reportedly"). Carry the hedge. | corpus/verification/policy-01b-incident-expansion.jsonl row 24 (round 3) | primary/confirmed |
| ERRATA:092 | cosmetic | `findings/2026-09-24-policy-framework/01b-incident-expansion.md row 28 (D3 code); row 34 (D9 rationale)` | Row 28's D3 evidence quote ("Claude was allowed to make both tactical and strategic decisions") supports the identity-checks-passed claim; row 34's D9 rationale is sourced to tomshardware.com | Row 28: the quote shows decision autonomy, not that identity checks passed; find a supporting span or drop D3. Row 34: the rationale is real but lives in corpus/sources/web/pf-guardian-amazon-kiro-outage.md; fix the citation. | corpus/verification/policy-01b-incident-expansion.jsonl rows 28 and 34 (round 3) | primary/confirmed |
| ERRATA:093 | cosmetic | `findings/2026-09-24-policy-framework/04-deterministic-control.md:140 (COAZ-MCP row), carried into 11-toolkit-spec.md:81` | Default-deny / fail-closed quotes cited at corpus/sources/web/pf-authzen-coaz-mcp-binding.md:20,23 | Lines 20 and 23 are blank; the quotes sit at :16 and :22. The quotes themselves are accurate. 11 is fixed; 04 is left as written, so cite :16,22 when reusing it. | corpus/verification/policy-11-toolkit-spec-part1.jsonl (round 3) | primary/confirmed |
| ERRATA:094 | cosmetic | `findings/2026-09-24-shadow-harness/02-products.md:30 (Model Armor row)` | Model Armor described as stateless per-call prompt/response screening, with agent-tool coverage only "loosely, via separate integration" | Still stateless, but Model Armor now sanitises MCP tools/call, prompts/get and tool-execution errors for supported Google MCP servers only, and passes tools/list, resources/* and notifications/* unsanitised, so tool-description poisoning is out of its scope. See 04b §5.1. | corpus/sources/web/mg-fw-google-modelarmor-mcp.md:15,20,45-48; corpus/records/policy-mcp-gaps-firewalls.jsonl:036-038 | primary/confirmed |
| ERRATA:095 | cosmetic | `findings/2026-09-17-breadth/04-threats-incidents.md:14; findings/2026-09-24-policy-framework/01-incident-root-causes.md:19 (quotes it); findings/2026-09-24-policy-framework/06-narrative-and-discourse.md:36; corpus/records/policy-incident-root-causes.jsonl:005 and policy-incident-expansion.jsonl:005 (record text feeding build01b.py)` | GitHub MCP incident: "the agent held the user's full personal access token" | Neither primary source says a personal access token was used. Invariant says only that the GitHub MCP server was "connected to their account" and recommends limiting agent access "to only the repositories it needs"; Willison's post mentions no access or authentication token. Say "account-wide authority"; the P2 confused-deputy classification stands. | corpus/sources/web/p3-invariantlabs-ai-blog-mcp-github-vulnerability.md:30,97; corpus/sources/web/p1-github-mcp-prompt-injection-exfiltration.md | primary/confirmed |
| ERRATA:096 | cosmetic | `findings/2026-09-24-policy-framework/08-triad-analysis.md §3.2 ("Coverage" paragraph)` | "Not covered: #20 ... #9 and #28 ... #18 ... #11 ... #16 and #17" — seven incidents, against a stated C1-C4 coverage of 32 of 40 | Eight incidents are not covered, not seven: #21 (the cross-tenant bug on the vendor's own server) is missing from the prose list, though 11-toolkit-spec.md §3.1.4 does name it as a negative control. The arithmetic in 08 is right and the prose is short by one: the union of the C1-C4 incident lists over the qualifying 40 is exactly 32, so 8 are not covered. Found by building the bed (a) fixtures from 08's own clause lists and reconciling the totals. | state/scripts/freeze_m2a.py (clause union over the qualifying set); toolkit/fixtures/bed-a/MANIFEST.json | primary/confirmed |
