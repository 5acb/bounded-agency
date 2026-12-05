---
title: "Primary-source recheck: standards claims (2026-09-24)"
type: verification
tags: [verification, grounded-verify, standards]
aliases: ["primary-recheck-standards"]
---
# Primary-source recheck: standards claims (2026-09-24)

Follow-up pass to the 2026-09-24 grounded-verify sweep (`00-SUMMARY.md`), run after the
egress proxy was widened to allow `datatracker.ietf.org`, `www.ietf.org`, `openid.net`,
`arxiv.org` and `doi.org` (plus, incidentally, `genai.owasp.org`, `lfaidata.foundation`,
`blog.identity.foundation`, `www.vouched.id`, `api.crossref.org`, `docs.aws.amazon.com`
and `learn.microsoft.com`, all of which answered on probe). Per the NETWORK UPDATE rule,
**a primary observation in this file overrides any earlier snippet-based verdict** in
`01-standards.jsonl`, `01-standards-nonwimse.jsonl`, `02-vendors*.jsonl`,
`06-capability-systems.jsonl`, `07-prior-art.jsonl`, the `2026-09-10-*` ledgers and the
`2026-09-17-*` ledgers. No file in `findings/` was edited; every correction below is a
*proposed* edit. `corpus/records/*` was not touched.

## Scope actually rechecked

Every row across the listed files tagged `unverified`, `evidence silent`/`silent`, or
`partial*` in `agreement`, plus every `disagree` row whose `evidence_ref` was
`WebSearch`-only, was pulled programmatically (34 rows total). Of those 34, **20 were
re-verified this pass against a freshly fetched primary document** (10 of them are the
9 MUST-settle items from the task, one of which required two source fetches). The
remaining 14 were vendor press-release claims (CrowdStrike, Zscaler, Britive, Oasis
Security/Cyera, Anthropic Compliance API GA, CyberArk/PANW exact closing date, ETSI
TS/EN numbers), an internal-consistency-only claim (60–100 person groups, M5 readability
threshold, P5 case-count arithmetic, Heilmeier answers, Illinois SB 315 second source,
Okta Agent SSO GA date), or a GitHub-API-only fact (aeoess repo star/fork/commit counts,
still blocked by the session's GitHub scoping) — none of these sit on the
`datatracker`/`ietf`/`openid.net`/`arxiv`/`doi` hosts the task named, quick vendor-URL
guesses returned 404s, and the bounded-loop rule (≤7 grounded steps/claim) was hit before
a working URL was found for most of them. They keep their prior verdict; see "Could not
verify / left unresettled" below.

## MUST items — verdict and primary quote

**1. `draft-ietf-oauth-identity-chaining` current state / RFC number.**
**RFC Editor queue confirmed; no RFC number yet.** Datatracker doc page:
> "IESG state RFC Ed Queue ... Last changed 2026-04-25 ... Last updated 2026-08-21
> (Latest revision 2026-07-19) ... draft-ietf-oauth-identity-chaining-17"
No `RFC NNNN` field appears anywhere on the page. Latest revision is **-17**
(2026-07-19), not the "draft-17...expire January 2027" WebSearch snippet the prior
pass used (that snippet was about the same document and not contradicted, just less
precise). Source: `corpus/sources/web/p-oauth-identity-chaining-doc.md`.

**2. `draft-ietf-oauth-transaction-tokens` latest revision / IESG state.**
**Revision -11 confirmed; IESG state is "I-D Exists", not "Waiting for Write-Up".**
> "draft-ietf-oauth-transaction-tokens-11 ... Last updated 2026-08-21 (Latest revision
> 2026-07-30) ... IESG state I-D Exists"
The prior pass's WebSearch-based "disagree" (which thought the real max was -08) is now
itself corrected: -11 is real and current, but its milestone status is earlier-stage
(`I-D Exists`) than the draft note's "Waiting for Write-Up" claimed. Source:
`corpus/sources/web/p-oauth-transaction-tokens-doc.md`.

**3. SSF 1.0 Final date.**
**Two genuine OIDF dates, not one ambiguous one — settle on both, drop "Sept 16".**
Spec document's own header: `"Published: 29 August 2025"` (directory-listing upload
timestamp `2025-08-29 15:15`). Separately, the OIDF's own approval announcement:
> `"datePublished":"2025-09-02T11:59:18-04:00"` — "Three Shared Signals Final
> Specifications Approved"
"2 Sept 2025" (the figure the practicum's own note used) is the correct *approval*
date and is now primary-confirmed; "29 Aug 2025" is the underlying *document* date.
Neither primary source supports "Sept 16" — drop it. Sources:
`corpus/sources/web/p-ssf-final-spec.md`, `p-ssf-caep-risc-final-approved-blog.md`.

**4. Does `draft-ietf-wimse-aims-00` replace `draft-klrc-aiagent-auth`?**
**Yes — confirmed via the datatracker "Replaces" field itself.**
> "Last updated 2026-09-15 Replaces draft-klrc-aiagent-auth"
Source: `corpus/sources/web/p-wimse-aims-doc.md`.

**5. WIMSE charter — "deployment chains" / "personal identity" exclusion.**
**Confirmed verbatim in the charter's own text.**
> "Though the following items are relevant to the context of workloads, these items are
> not workloads and this working group will not define: Static software identities and
> provenance, such as software bill of materials (SBOM) **Personal identities**
> **Deployment chains** Supply chain management"
This reverses the prior pass's "evidence silent" verdict, which had checked the WIMSE
*draft bodies* (arch-08 etc.) rather than the *charter page* — the charter, not the
drafts, is where this scope exclusion actually lives, exactly as the original claim in
`01-standards.md:21` said. Source: `corpus/sources/web/p-wimse-charter.md`.

**6. ACP archive date.**
**Confirmed NOT 11 April 2026 — the merger/archival happened in late August 2025.**
Linux Foundation AI & Data's own blog post, byline dated "August 29, 2025":
> "Today, we're excited to share that ACP is officially merging with the A2A under the
> Linux Foundation ... the ACP team will be winding down active development"
This corroborates (with a primary source, not a WebSearch snippet) the prior pass's
"~27 Aug 2025" figure. Source: `corpus/sources/web/p-acp-a2a-merger-blog.md`.

**7. Kubernetes KEP and Trillian quotes in `06-capability-systems.md`.**
**Both quoted sentences are NOT verbatim in the cited documents; the K8s GA-1.22 figure
IS supported.** KEP-1205 graduation table:
> "#### BoundServiceAccountTokenVolume | Alpha | Beta | GA | | 1.13 | 1.21 | 1.22 |"
Full-text search of the 791-line KEP for "become invalid", "existence validation" and
the exact quoted sentence returns no match. Trillian's `TransparentLogging.md`
(306 lines): full-text search for "snapshot", "re-calculate"/"recalculate" and the
exact quoted sentence also returns no match — only an unrelated tree-head-batch-size
passage. Sources: `corpus/sources/web/p-k8s-bound-sa-tokens-kep.md`,
`p-trillian-transparentlogging.md`.

**8. AuthZEN spec status.**
**Final Specification, published 11 January 2026.**
> "Status: Final ... Published: 11 January 2026" (spec page) / "Authorization API 1.0
> Final Specification Approved (January 2026)" (WG page)
Source: `corpus/sources/web/p-authzen-authorization-api-1_0-spec.md`.

**9. KYA-OS dates (29 Jul / 22 Apr / 5 Mar 2026).**
**All three are genuine, distinct milestones — not one URL with three conflicting
dates.** Vouched's own news index lists them separately:
> "03/05/26 Vouched Donates KYA-OS Identity Framework to the Decentralized Identity
> Foundation..." / "04/22/26 DIF and Vouched Advance Agentic Identity with KYA-OS..."
> / "07/29/26 Vouched and the Decentralized Identity Foundation Launch KYA-OS, an Open
> Trust Layer for AI Agents"
The specific URL `blog.identity.foundation/kya-os/` that the checklist cites carries
`article:published_time = 2026-04-22`, i.e. it is the **22 April** post, not the 29 July
one — that is the one real citation error here (the checklist attaches the 29 Jul date
to the 22 Apr URL). 5 Mar = donation, 22 Apr = advancement post, 29 Jul = v1.0.0 launch
(different URL than the one cited). Sources: `corpus/sources/web/p-dif-kya-os-blog-22apr2026.md`,
`p-vouched-news-kya-os-timeline.md`.

## Other rechecked rows (unverified/silent/partial/snippet-disagree → primary)

| # | Claim (file:line) | Prior verdict | New verdict | Primary source |
|---|---|---|---|---|
| 11 | WIMSE `s2s-protocol` exists & is in the June–Nov 2025 window (`01-standards.md:21`) | partial | **agree** | `p-wimse-s2s-protocol-doc.md` — datatracker: "Last updated 2025-11-06 (Latest revision 2025-10-16)" |
| 12 | UCAN revocation spec is v1.0.0-rc.1 (`06-capability-systems.md:10`) | unverified | **agree** | `p-ucan-revocation-readme.md` — "# UCAN Revocation Specification v1.0.0-rc.1" |
| 13 | AWS `RevokeOlderSessions` ~30s; Azure MI ~24h cache (`06-capability-systems.md:18-19`) | unverified | **agree** | `p-aws-iam-revoke-role-sessions.md`, `p-azure-managed-identity-cache.md` |
| 14 | Deochake arXiv 2605.20704: 90× / 49-agent hierarchy (`07-prior-art.md:14`) | unverified | **agree** | `p-arxiv-2605.20704-deochake.md` — abstract confirms both figures verbatim |
| 15 | Kong et al. arXiv 2506.19676 exists (`reading-list.md:57`) | unverified | **agree** | `p-arxiv-2506.19676-kong.md` |
| 16 | Thornley, Philosophical Studies 2024 (`reading-list.md:125`) | silent | **agree** (both years real) | `p-thornley-shutdown-problem-crossref.md` — Crossref: print 2025-07; arXiv 2024-03 |
| 17 | He et al., ACM CS 2024 (`reading-list.md:47`) | silent | **disagree (strengthened)** | `p-he-et-al-acm-cs-crossref.md` — Crossref: online 2025-12-09, print 2026-04-30 (neither is 2024) |
| 18 | Corrigibility has no DOI (`reading-list.md:124,211`) | silent | **agree** | `p-corrigibility-crossref-search.md` — Crossref bibliographic search returns no matching DOI |
| 19 | OWASP Top 10 for Agentic Applications 2026, 9 Dec 2025 date (`project-plan-checklist.md:66`) | evidence silent | **agree** (date only) | `p-owasp-top10-agentic-2026-page.md` — datePublished 2025-12-10; companion post URL dated 2025/12/09. ASI03/ASI10 category-name content itself still not retrievable (JS-rendered page) — **remains [UNVERIFIED]** |
| 20 | CT is RFC 6962 (`project-plan-checklist.md:70`) | disagree (WebSearch) | **disagree (now datatracker-confirmed)** | `p-rfc9162-datatracker.md` — "Request for Comments: 9162 ... Obsoletes: 6962 ... Authors B. Laurie, E. Messeri, R. Stradling ... December 2021" |

## Counts

| | Count |
|---|---|
| Rows in scope (unverified/silent/partial/snippet-disagree, target files) | 34 |
| Rechecked against a freshly fetched primary document this pass | **20** (10 MUST items + 10 others) |
| → agree | 12 |
| → disagree (edit proposed) | 6 |
| → partial (resolved to "both/several genuine", not a single error) | 2 |
| Left unresettled (vendor press pages, GitHub-API-only, or internal-consistency-only; no reachable primary host among those named) | 14 |
| New primary sources saved to `corpus/sources/web/p-*.md` | 24 |

## Could not verify / left unresettled

- **Vendor press claims** (CrowdStrike Agentic Identity Provider, Zscaler AI Broker/AI
  Access Graph, Britive suite launch date, Oasis Security/Cyera acquisition, CyberArk/
  PANW exact closing date, Anthropic Compliance API GA, ETSI TS/EN numbers): none of
  these sit on `datatracker`/`ietf`/`openid.net`/`arxiv`/`doi`; quick guesses at vendor
  press-release URLs (e.g. `paloaltonetworks.com/company/press/2026/...`) 404'd within
  the bounded-loop budget, so they keep their prior WebSearch-snippet verdict from
  `02-vendors.jsonl`/`02-vendors-part2.jsonl`, unchanged by this pass.
- **OWASP ASI03/ASI10 category definitions** (whether ASI10 = "persists" only or
  "persists or spawns"): the 2026 Top-10-for-Agentic-Applications page renders its
  numbered list client-side (Elementor/JS); the fetched HTML confirmed only the
  publication date, not the list content. Still `[UNVERIFIED]`.
- **aeoess repo star/fork/commit counts** (`07-prior-art.md:20`): GitHub's REST API is
  scoped to `5acb/practicum` in this session (`api.github.com/repos/aeoess/...` returns
  403 "not enabled for this session"); raw-file fetch carries no such metadata. Still
  `[UNVERIFIED]`.
- **Internal-consistency-only claims** (60–100-person study groups, M5 readability
  threshold vs. P3(c)'s two bars, P5 ASI03/ASI10 sub-case counts, Heilmeier
  questions 5–6 in an unrecovered first-submission draft, Illinois SB 315's second
  independent source, Okta Agent SSO GA date): these check internal documents against
  each other, not an external primary source, so the widened network access does not
  bear on them; unchanged from the prior pass.

## Files written this pass

- `corpus/verification/primary-recheck-standards.md` (this file)
- `corpus/verification/primary-recheck-standards.jsonl` (20 V-block records,
  `primary-recheck-standards:001`–`020`, each carrying `"supersedes"` pointing at the
  ledger row it revises where applicable)
- `corpus/sources/web/p-*.md` — 24 new primary-source snapshots, each with a
  `URL` / `Date fetched` / `Via` header and a quoted excerpt: `p-oauth-identity-chaining-doc.md`,
  `p-oauth-transaction-tokens-doc.md`, `p-ssf-final-spec.md`,
  `p-ssf-caep-risc-final-approved-blog.md`, `p-wimse-aims-doc.md`, `p-wimse-charter.md`,
  `p-wimse-s2s-protocol-doc.md`, `p-acp-a2a-merger-blog.md`, `p-k8s-bound-sa-tokens-kep.md`,
  `p-trillian-transparentlogging.md`, `p-authzen-authorization-api-1_0-spec.md`,
  `p-dif-kya-os-blog-22apr2026.md`, `p-vouched-news-kya-os-timeline.md`,
  `p-arxiv-2605.20704-deochake.md`, `p-arxiv-2506.19676-kong.md`,
  `p-thornley-shutdown-problem-crossref.md`, `p-he-et-al-acm-cs-crossref.md`,
  `p-corrigibility-crossref-search.md`, `p-ucan-revocation-readme.md`,
  `p-aws-iam-revoke-role-sessions.md`, `p-azure-managed-identity-cache.md`,
  `p-rfc9162-datatracker.md`, `p-owasp-top10-agentic-2026-page.md`.

No file under `findings/` was modified. Nothing was committed.
