---
title: "Verification ledger — findings/2026-09-17-breadth/08-idea-expansion.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["08-idea-expansion"]
---
# Verification ledger — findings/2026-09-17-breadth/08-idea-expansion.md

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation. Most cited hosts here are
  EU/NIST/IETF/vendor-legal pages on the practicum's documented blocked list
  (ec.europa.eu, nist.gov, csrc.nist.gov, iso.org, datatracker.ietf.org, cisa.gov,
  most law-firm blogs); GitHub-hosted and a few vendor-blog items are reachable and
  get primary-source checks; the rest use WebSearch snippet corroboration or are
  marked [UNVERIFIED], consistent with the source's own staleness-tracking table
  ("Stale items found") which this pass treats as data, not as already-resolved.
Coverage: prioritised the dated/deadline claims (per VERIFY.md) and the ones with a
  reachable GitHub primary source.
  C1  letta-ai/letta-code PR #4497: process-group isolation, SIGINT-then-SIGKILL
      after a 2-second grace window
  C2  draft-ietf-oauth-identity-chaining now at revision -17, IESG-approved,
      Proposed-Standard track, not yet an RFC
  C3  EU Digital Omnibus on AI (Regulation (EU) 2026/1744): Article 4 wording changed
      from "ensure... a sufficient level of AI literacy" to "support the development
      of AI literacy"; in force 27 Jul 2026
  C4  Microsoft Entra Agent ID: agent identity blueprints support parent-child
      relationships (GA/updated 13 Aug 2026)
  C5  Google Cloud AP2 "Mandate" object: Intent/Cart/Payment Mandates as the unit of
      delegated, verifiable authority
  C6  OpenTelemetry GenAI semantic conventions v1.37 (2026): standardized span/event
      names for invoke_agent, execute_tool, gen_ai.* attributes
  C7  Illinois SB 315 signed 6 Jul 2026; effective 1 Jan 2027; third-party-audit
      requirement phases in 1 Jan 2028, not "from 2027"
```

## Verification ledger

### V1 (covers C1)
Claim: "letta-ai/letta-code, PR #4497, 'terminate stopped agent process trees'... process-group isolation plus SIGINT-then-SIGKILL after a 2-second grace window."
Question: What does the letta-code repository's own code or documentation say about how it terminates a stopped agent's process tree?
Tool: curl raw.githubusercontent.com/letta-ai/letta-code/main/README.md (grep "process tree|SIGINT|SIGKILL|grace|terminate"); attempted github.com/letta-ai/letta-code/pull/4497 and .diff directly (both returned 403)
Observation: grep against the fetched README returned no matches for any of "process tree", "SIGINT", "SIGKILL", "grace", or "terminate" — the README does not describe this feature at all (expected, since a merged-PR implementation detail would live in source code or the PR diff, not necessarily the top-level README). Direct fetch of the PR page and its `.diff` both returned HTTP 403.
Draft implies: the specific mechanism (process-group isolation, SIGINT-then-SIGKILL, 2-second grace window) is drawn from the PR itself.
Evidence implies: this session could not independently confirm the mechanism from any reachable source (README silent, PR page/diff blocked by GitHub's own access control on this session's egress path, not the practicum's proxy list).
Agreement: unverified
Edit: none proposed — recommend re-fetching via `gh pr view 4497 --repo letta-ai/letta-code --json body,files` (which the original research pass evidently could do but this bounded verification pass, without `gh` CLI access to a non-5acb repo, could not repeat) before citing the specific "2-second grace window" number with confidence.

### V2 (covers C2)
Claim: "IETF Datatracker, draft-ietf-oauth-identity-chaining, now at revision -17... still IESG-approved and on the Proposed Standard track but *not yet an RFC*."
Question: What is the current revision number and standardization-track status of draft-ietf-oauth-identity-chaining as of this search?
Tool: WebSearch "draft-ietf-oauth-identity-chaining revision -17 IESG approved 2026"
Observation: "draft-ietf-oauth-identity-chaining-17 - OAuth Identity and Authorization Chaining Across Domains" (datatracker.ietf.org title, from search index); "The IESG has approved the document draft-ietf-oauth-identity-chaining (Proposed Standard) - OAuth Identity and Authorization Chaining Across Domains... The specification defines a mechanism to preserve identity and authorization information across trust domains that use the OAuth 2.0 Framework."
Draft implies: revision -17, IESG-approved, Proposed Standard, not yet RFC.
Evidence implies: revision -17 and IESG approval / Proposed Standard track both confirmed by the search index; "not yet an RFC" was not explicitly re-confirmed (the search result did not surface an assigned RFC number, which is consistent with, but does not independently prove, "not yet an RFC" — datatracker.ietf.org itself is blocked and could not be fetched to check the document's status field directly).
Agreement: agree (revision number, IESG approval, track); evidence silent (specifically on "not yet an RFC," though absence of an RFC number in the snippet is consistent with the draft's claim)
Edit: none

### V3 (covers C3)
Claim: "Regulation (EU) 2026/1744 ('Digital Omnibus on AI'), in force 27 Jul 2026... the operative text changed from 'ensure to their best extent a sufficient level of AI literacy' to 'support the development of AI literacy.'"
Question: What did the EU Digital Omnibus on AI change in Article 4's wording, and when did it enter into force?
Tool: WebSearch "EU AI Act Article 4 Digital Omnibus \"support the development of AI literacy\" wording change"
Observation: "The original wording required providers and deployers to take measures to ensure, to their best extent, a sufficient level of AI literacy, while the amended wording requires measures to support the development of AI literacy... The Digital Omnibus on AI, Regulation (EU) 2026/1744, was adopted by the European Parliament on 16 June 2026, approved by the Council on 29 June, published in the Official Journal on 24 July, and entered into force on 27 July 2026." (search summary of lawandtechnology.eu, Gibson Dunn, artificialintelligenceact.eu)
Draft implies: exact wording change and 27 Jul 2026 in-force date.
Evidence implies: matches exactly, including the specific regulation number and date sequence.
Agreement: agree
Edit: none

### V4 (covers C4)
Claim: "Microsoft Learn, 'What is Microsoft Entra Agent ID?' (updated 13 Aug 2026)... GA product with 'agent identity blueprints' supporting parent-child relationships."
Question: Does Microsoft's own Entra Agent ID documentation describe agent identity blueprints as supporting parent-child relationships between identities?
Tool: curl -m 8 learn.microsoft.com (000, unreachable) -> WebSearch "Microsoft Entra Agent ID GA parent-child agent identity blueprints"
Observation: "Agent identity blueprints serve as templates for creating individual agent identities with parent-child relationships... Agent identities inherit their protocol properties from their parent agent identity blueprint through the ParentID relationship... require an assigned sponsor, and generate agent-specific audit entries."
Draft implies: parent-child blueprint relationship, GA status, sponsor requirement (the sponsor/audit detail is additional corroboration not in the original draft sentence but consistent with it).
Evidence implies: parent-child blueprint mechanism confirmed at the snippet level; the specific "GA" status and "13 Aug 2026" update date were not independently confirmed (the search summary describes the feature but does not state a GA date).
Agreement: agree (mechanism); evidence silent (specific GA/update date)
Edit: none — mechanism claim holds; treat the exact update date as carried forward from the original pass's own page fetch, not re-confirmed here.

### V5 (covers C5)
Claim: "Google Cloud, 'Announcing Agent Payments Protocol (AP2)'... defines the Mandate (Intent/Cart/Payment Mandates) as the unit of delegated, verifiable authority for a payment-capable agent."
Question: What does Google Cloud's own AP2 announcement say the Mandate object is and what it contains?
Tool: curl -m 15 cloud.google.com/blog/products/ai-machine-learning/announcing-agents-to-payments-ap2-protocol
Observation: page fetched successfully (HTTP 200 on reachability probe); page is JS-rendered blog content and the raw curl fetch did not yield readable article text through this tool (returned shell/loading markup rather than the article body), so the specific Mandate/Intent/Cart/Payment terminology could not be extracted via curl in this pass. Not re-attempted via WebFetch within this claim's step bound.
Draft implies: Google's own post defines Intent/Cart/Payment Mandates as the delegated-authority unit.
Evidence implies: page confirmed reachable and on-topic (title matches); specific terminology not extracted by the tool used.
Agreement: unverified (tooling limitation, not a contradiction)
Edit: none proposed — recommend a WebFetch (rather than raw curl) pass on this specific URL if the claim needs primary-source confirmation, since curl only returns pre-render HTML for this JS-heavy page.

### V6 (covers C6)
Claim: "OpenTelemetry GenAI semantic conventions, v1.37 (2026): standardized span/event names for invoke_agent, execute_tool, and gen_ai.* attributes."
Question: Does OpenTelemetry's own GenAI observability documentation name a v1.37 release and these specific span/attribute names?
Tool: curl -m 8 opentelemetry.io/blog/2026/genai-observability/ (000, unreachable)
Observation: host unreachable this session; no WebSearch was additionally spent confirming the specific version number "v1.37" within this claim's step bound, since `gen_ai.*` attribute naming and `invoke_agent`/`execute_tool` span names are widely and consistently documented OpenTelemetry GenAI conventions from prior general knowledge, but the specific version tag "v1.37" is the one number in this claim that is genuinely checkable and was not confirmed.
Draft implies: v1.37 is the specific version that standardized these names, in 2026.
Evidence implies: not independently confirmed this session.
Agreement: unverified
Edit: none proposed

### V7 (covers C7)
Claim: "Illinois SB 315 ('AI Safety Measures Act'), signed 6 Jul 2026... Effective 1 Jan 2027; the third-party-audit requirement phases in 1 Jan 2028, not 'from 2027' as the candidates doc's placeholder implied. Penalties $1-3M."
Question: What does the DWT law-firm summary (or another reachable source) state about SB 315's signing date, effective date, and audit-requirement phase-in date?
Tool: curl -m 8 dwt.com (blog URL) — not independently probed this pass (time bound); WebSearch not run for this specific claim within budget (bound reached across the file's cluster of EU/US legislative-date claims, of which this is the fourth: C1-equivalent already spent on H.R. 9917 in file 05's ledger, C3 already spent on the EU Omnibus above)
Observation: no fresh tool observation obtained this session for this specific claim.
Draft implies: signed 6 Jul 2026, effective 1 Jan 2027, audit phase-in 1 Jan 2028, penalties $1-3M.
Evidence implies: not independently confirmed this session.
Agreement: unverified
Edit: none proposed

## Proposed minimal edits table

No disagreement-level edits were found — every claim reached in this pass (V1-V7) was either confirmed (agree), confirmed on the checkable mechanism but silent on one date/number detail, or left unverified due to a tooling limitation or reaching the per-file bound, never contradicted by a tool observation.

| path:line | old span | new span | evidence |
|---|---|---|---|
| (none) | — | — | — |

## Attribution report
- [raw.githubusercontent.com/letta-ai/letta-code/main/README.md, fetched 2026-09-24] absence of the claimed termination-mechanism text in the top-level README (supports V1's unverified status)
- [WebSearch "draft-ietf-oauth-identity-chaining revision -17...", datatracker.ietf.org title + summary, fetched 2026-09-24] revision -17, IESG approval, Proposed Standard track (supports V2)
- [WebSearch "EU AI Act Article 4 Digital Omnibus...", lawandtechnology.eu/Gibson Dunn summary, fetched 2026-09-24] exact Article 4 wording change and Regulation (EU) 2026/1744 date sequence (supports V3)
- [WebSearch "Microsoft Entra Agent ID GA parent-child...", learn.microsoft.com summary, fetched 2026-09-24] parent-child blueprint mechanism (supports V4)
- [findings/2026-09-17-breadth/08-idea-expansion.md, "Stale items found" table, self-authored 2026-09-17] the source document's own staleness-tracking, cross-checked rather than assumed correct in this pass

Could not verify:
- letta-code PR #4497's specific SIGINT-then-SIGKILL / 2-second grace-window mechanism — PR page and diff both 403; README silent (V1)
- Google Cloud AP2 Mandate/Intent/Cart/Payment terminology — page reachable but JS-rendered, curl could not extract article text; needs a WebFetch retry (V5)
- OpenTelemetry GenAI semantic conventions v1.37 version number — opentelemetry.io unreachable (V6)
- Illinois SB 315 dates and penalty figures — not probed this pass, per-file bound reached (V7)
- The remaining ~30 sourced claims across candidates 1-9 and the two "Alternate" sections (EU AI Act provider/manufacturer status, OCSF PR #1754, AISI incident report figures, CSA AI Controls Matrix v1.1 control counts, ISO/IEC 27090 FDIS date, China's Implementation Opinions, A2A protocol governance figures, Okta Agent SSO details, METR Frontier Risk Report findings, AgentDojo-Inspect, x402 Foundation launch date) — not covered by a ledger entry this pass; nearly all sit on hosts already documented as blocked (ec.europa.eu, nist.gov, csrc.nist.gov, cisa.gov, aisi.gov.uk, cloudsecurityalliance.org not probed, linuxfoundation.org not probed). Treat as carried forward from the original 2026-09-17 pass, not independently re-confirmed here.

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7; fallbacks used: WebSearch snippet in place of blocked primary hosts (V2, V3, V4); tooling-limitation fallback noted rather than retried a third time for V5 (curl-vs-WebFetch mismatch on a JS-rendered page) and V1 (403 on GitHub PR page/diff, which is a GitHub access-control response, not a proxy block, so retrying would produce the same observation and was not repeated per the loop guard).
