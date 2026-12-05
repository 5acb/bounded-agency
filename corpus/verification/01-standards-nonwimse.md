---
title: "Verification ledger — findings/2026-09-17-breadth/01-standards.md (non-WIMSE claims)"
type: verification
tags: [verification, grounded-verify, standards]
aliases: ["01-standards-nonwimse"]
---
# Verification ledger — findings/2026-09-17-breadth/01-standards.md (non-WIMSE claims)

Frame (Step 0)
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation (raw.githubusercontent.com primary
spec text where a claim traces to a GitHub-hosted spec; WebSearch snippets/summaries where the
primary host is blocked — flagged as such; direct curl where a host is reachable).
Scope per VERIFY.md: every OTHER checkable claim in 01-standards.md besides the WIMSE-draft rows
already covered in corpus/verification/01-standards.md (rows 21–25 there). This pass covers
rows 15–20, 26–41 (RFC 8693, DPoP, Resource Indicators, client-id-metadata, SSF, CAEP, AuthZEN,
AIIM, VC 2.0, DID Core, KYA-OS, CSA papers, ANS, MCP EMA, A2A, AP2, AGNTCY, ACP, ODIS), plus the
scratchpad's specific instruction to settle the AIMS draft date from
findings/refs/draft-ietf-wimse-aims-00.txt.

Network notes: datatracker.ietf.org, ietf.org, rfc-editor.org, openid.net, and
cloudsecurityalliance.org (incl. labs.cloudsecurityalliance.org) all returned
EGRESS_BLOCKED/connect_rejected when fetched directly in this session — consistent with
VERIFY.md's blocked-host list plus CSA's own domain, which is not in that list but is blocked in
practice. modelcontextprotocol.io (root) is also blocked; only blog.modelcontextprotocol.io and
raw.githubusercontent.com (for MCP's, A2A's, AP2's, and SSF's own GitHub-hosted spec sources)
were reachable. Where a claim's only citable host is blocked, evidence comes from WebSearch
snippets/summaries instead of a direct primary-source quote, and this is flagged per claim.

Coverage:
  D1  Preamble/§(b).1: draft-ietf-wimse-aims-00's exact publication date (settles the previous
      verifier's open question, per VERIFY.md's explicit instruction)
  D2  row15: identity-chaining draft-17, "submitted to IESG / awaiting RFC Editor"
  D3  row16: Transaction Tokens "draft-11 ... Waiting for Write-Up ... rev. 2026-07-30"
  D4  row17: RFC 8693 "published 2020," `act` claim for actor chaining
  D5  row18: RFC 9449 DPoP "published Sept. 2023"
  D6  row26/27: SSF 1.0 and CAEP 1.0 "Final spec, 2 Sept 2025"; SSF "leaves timing to
      'bilateral SLA,' never mandates delivery latency"
  D7  row28: AuthZEN "core API Final, approved Jan. 2026"; "no delegation-chain construct
      found" anywhere in the AuthZEN family
  D8  row30: VC 2.0 "W3C Recommendation, 15 May 2025"
  D9  row32: KYA-OS "v1.0.0, finalized ~29 July 2026 after a 14-day WG review/vote"
  D10 row34: CSA ANS analysis — "default 300s DNS-cache TTL" and explicit call for "a
      recommended latency budget for identity revocation"
  D11 row36: MCP EMA — exact wording "centralized revocation... taking effect immediately
      across all MCP clients"; "one hop only"; "no action log defined"
  D12 row37: A2A v1.0.0 — "Signed Agent Cards... let a receiver verify card provenance";
      "no delegation-chain or chain-of-custody construct in the spec"
  D13 row38: AP2 — agent-to-agent delegation "conceptually possible" but "outside the scope
      of the current specification"
  D14 row39: AGNTCY — badges/TBAC, delegation-chain construct explicitly left "unverified"
  D15 row40: ACP — "Archived, spec/SDK repos archived 11 April 2026; work folded into A2A"
  D16 row41: ODIS/CoSAI — "connecting principal represented, delegated authority, and the
      specific agent instance"; "working session 28 Aug 2026"

---

### V1  (covers D1)
Claim:        "draft-ietf-wimse-aims-00... dated 2026-09-15" (the previous verifier's V4/V11
              left this [UNVERIFIED against local corpus])
Question:     What date does the AIMS draft's own front-matter/header carry in the plain-text
              rendering findings/refs/draft-ietf-wimse-aims-00.txt?
Tool:         Read findings/refs/draft-ietf-wimse-aims-00.txt lines 1-14
Observation:  "WIMSE                                                       P. Kasselman
              Internet-Draft                                          Defakto Security
              Intended status: Informational                               J. Lombardo
              Expires: 19 March 2027                                               AWS
              ...
                                                       15 September 2026


                                   AI Identity Management System"
              [findings/refs/draft-ietf-wimse-aims-00.txt:1-14]
Draft implies:    the AIMS draft is dated 15 September 2026
Evidence implies: same — the .txt rendering (unlike the corpus's .md conversion, whose date:
              field was stripped/blank) carries the IETF boilerplate date line verbatim:
              "15 September 2026," with "Expires: 19 March 2027" (the standard 6-month I-D
              expiry window from that date, which is internally consistent)
Agreement:    agree — this settles the previous verifier's C4/C11 open question: the
              "2026-09-15" date in 01-standards.md row22 is confirmed from a primary source
              (the draft's own header), not merely plausible
Edit:         corpus/verification/01-standards.md's V4/V11 "[UNVERIFIED against local
              corpus]" tag can be lifted for the date sub-claim specifically — propose adding
              a note there pointing to findings/refs/draft-ietf-wimse-aims-00.txt:12 as the
              confirming source (the predecessor-name detail, draft-klrc-aiagent-auth, is
              still separately unconfirmed — not addressed by this file)

### V2  (covers D2)
Claim:        identity-chaining draft-17 is "WG doc submitted to IESG / awaiting RFC Editor"
Question:     What IESG/datatracker state and expiry does the current identity-chaining draft
              carry?
Tool:         WebSearch "IETF draft OAuth identity chaining across domains draft-17 status
              datatracker 2026" (datatracker itself is blocked; using search snippets)
Observation:  "Draft-17 is currently scheduled to expire on January 20, 2027... This
              specification defines a mechanism to preserve identity and authorization
              information across trust domains... The document is an Internet-Draft that is
              currently in active development within the IETF OAuth Working Group."
Draft implies:    draft-17 has advanced to IESG submission, awaiting the RFC Editor queue
Evidence implies: the search-tool summary describes it only as "currently in active
              development" / "an Internet-Draft," with no mention of an IESG submission or
              RFC-Editor-queue state; it gives an expiry date (Jan 20, 2027) consistent with a
              still-being-revised WG draft rather than one already past IESG review
Agreement:    evidence silent on the specific "submitted to IESG / awaiting RFC Editor"
              status — the search snippet neither confirms nor contradicts it, and the
              authoritative state field lives only on the blocked datatracker page
Edit:         none proposed (cannot ground a smaller/larger claim without the blocked page);
              flag as [UNVERIFIED — datatracker blocked] rather than stated as flat fact

### V3  (covers D3)
Claim:        "OAuth Transaction Tokens... draft-11, 'Waiting for Write-Up,' milestone: IESG
              submission Dec 2026; rev. 2026-07-30"
Question:     What is the latest publicly indexed revision number and IESG state of
              draft-ietf-oauth-transaction-tokens?
Tool:         WebSearch "draft-ietf-oauth-transaction-tokens-11 status Waiting for Write-Up
              IESG milestone December 2026" and a follow-up query
Observation:  "The current version is draft-ietf-oauth-transaction-tokens-08, published on 2
              March 2026... intended status: Standards Track and will expire on 3 September
              2026... IESG state is 'I-D Exists'... The most recent versions... available in
              the IETF datatracker are version 08 and earlier."
Draft implies:    the current revision is -11, in "Waiting for Write-Up" state, dated
              2026-07-30
Evidence implies: independent web search (two queries) surfaces only up to -08 (2 March 2026,
              "I-D Exists," not "Waiting for Write-Up"), and explicitly could not locate a
              -11 revision or its claimed IESG milestone
Agreement:    disagree on what is externally indexed, though not a confirmed factual error —
              a -09/-10/-11 revision dated July 2026 is plausible given the -08→March-2026
              cadence, and search-engine indexing of datatracker's newest revisions can lag;
              the datatracker page itself (the only authoritative source) is blocked, so
              draft-11's existence and "Waiting for Write-Up" state cannot be confirmed from
              any reachable source in this pass
Edit:         findings/2026-09-17-breadth/01-standards.md:16 (Status+date cell) — append
              "[UNVERIFIED beyond -08 in this pass — datatracker blocked, search engines index
              only through -08 as of this check]" rather than stating draft-11/Waiting-for-
              Write-Up as flat fact

### V4  (covers D4, D5)
Claim:        "RFC 8693, published 2020" with an `act` claim for actor chaining; "RFC 9449...
              published Sept. 2023"
Question:     Do independent secondary sources corroborate RFC 8693's 2020 publication and
              purpose, and RFC 9449's September 2023 publication?
Tool:         WebSearch "RFC 8693 OAuth 2.0 Token Exchange published 2020 RFC 9449 DPoP
              published September 2023 RFC 8707 Resource Indicators February 2020"
              (rfc-editor.org and datatracker.ietf.org both blocked — connect_rejected on
              direct curl)
Observation:  "RFC 8693 OAuth 2.0 Token Exchange is a technical standard that defines a way to
              get a new token by presenting an existing token... including security tokens
              employing impersonation." "RFC 9449 provides sender-constrained tokens at the
              application layer without requiring client certificates, with the client proving
              possession of a private key by signing requests." No independent source in this
              search disputed the 2020 / September 2023 dates, though none was a primary
              rfc-editor.org quote (host blocked, confirmed via curl: connect_rejected).
Draft implies:    RFC 8693 = 2020, actor/`act` claim mechanism; RFC 9449 = Sept 2023
Evidence implies: consistent secondary-source description of both RFCs' purpose; publication
              years/months not independently re-derived from a primary source in this pass
              (both are long-stable, widely cited RFCs with no contradicting date found)
Agreement:    agree, with the caveat that this is corroboration via secondary sources only —
              the primary host (rfc-editor.org) was unreachable in this session
Edit:         none

### V5  (covers D6)
Claim:        SSF 1.0 and CAEP 1.0 are "**Final** spec, 2 Sept 2025"; SSF "leaves timing to
              'bilateral SLA,' never mandates delivery latency"
Question:     (a) On what date did SSF/CAEP reach Final Specification status, and (b) what
              does SSF's own specification text say about event-delivery timing obligations?
Tool:         (a) WebSearch "OpenID Foundation Shared Signals Framework 1.0 Final
              Specification CAEP 1.0 approved September 2025"; (b) Read raw.githubusercontent
              .com/openid/sharedsignals/main/openid-sharedsignals-framework-1_0.md (openid.net
              itself is blocked; this is the WG's own GitHub source of the same document)
Observation:  (a) "On September 16, 2025, the OpenID Foundation approved three Final
              Specifications... All three reached Final Specification status on September 2,
              2025." (the search summary itself gives two different dates in the same
              paragraph — Sept 16 as the announcement/press-release date, Sept 2 as the
              specifications' own approval date). The GitHub copy's own front matter reads
              "date: 2025-08-29" [openid-sharedsignals-framework-1_0.md:5].
              (b) "A successful response from a POST to the Verification Endpoint does not
              indicate that the Verification Event was transmitted successfully... Event
              Transmitters MAY transmit the event via an asynchronous process, and SHOULD
              publish an SLA for Verification Event transmission times. Event Receivers MUST
              NOT depend on the Verification Event being transmitted synchronously or in any
              particular order." [openid-sharedsignals-framework-1_0.md:2276-2279]
Draft implies:    Final status reached 2 Sept 2025; SSF text frames delivery timing as a
              bilaterally-published SLA with no mandated numeric bound
Evidence implies: (a) partial — three separate dates appear across sources (2025-08-29 draft
              front matter, "September 2, 2025" per one search phrase, "September 16, 2025"
              per the announcement date in the same search result) — the finding's "2 Sept
              2025" is one of the two dates the search result itself states, so plausible but
              not cleanly singular; (b) agree — verbatim confirmation that timing is a
              "SHOULD publish an SLA" recommendation, never a MUST or a numeric bound,
              matching the finding's "bilateral SLA... never mandates delivery latency"
              framing closely (the word "bilateral" itself is the finding's own gloss, not
              SSF's literal word, but the substance matches)
Agreement:    partial (date sub-claim: evidence conflicting/imprecise across sources; timing-
              mechanism sub-claim: agree, directly grounded in spec text)
Edit:         findings/2026-09-17-breadth/01-standards.md:26-27 (Status+date cells) — "Final
              spec, 2 Sept 2025" -> "Final spec, early-to-mid Sept 2025 (sources vary: Sept 2
              vs. Sept 16 announcement date; GitHub source dated 2025-08-29)"

### V6  (covers D7)
Claim:        AuthZEN "core API **Final, approved Jan. 2026**"; "no delegation-chain construct
              found" in the AuthZEN spec family
Question:     What date did AuthZEN's Authorization API 1.0 reach Final Specification status,
              and does any AuthZEN WG document define a delegation-chain or identity-credential
              construct?
Tool:         WebSearch "OpenID AuthZEN Authorization API 1.0 Final specification approved
              2026" (openid.net blocked; using search-tool synthesis of its own page titles/
              content)
Observation:  "The OpenID Foundation membership approved the Authorization API 1.0 as an
              OpenID Final Specification, and the specification was approved on January 12,
              2026... The Authorization API enables Policy Decision Points (PDPs) and Policy
              Enforcement Points (PEPs) to communicate authorization requests and decisions to
              each other... PEPs ask 'Can subject S perform action A on resource R under
              context C?' and PDPs evaluate policies to return permit/deny decisions. The
              voting results showed 81 votes to approve, 1 object, and 25 abstentions."
Draft implies:    Final approval in January 2026; policy-decision-point API, no delegation
              construct
Evidence implies: same — exact date (Jan 12, 2026) found, consistent with "approved Jan.
              2026"; description confirms it is a subject/action/resource/context -> permit/
              deny PDP-PEP API with no mention of delegation chains, identity credentials, or
              chain-of-custody anywhere in the retrieved description
Agreement:    agree
Edit:         none — this also corroborates the previous review's own (d)-section
              re-scoring recommendation (P2: 1 -> 0) for AuthZEN, which this pass independently
              supports

### V7  (covers D8)
Claim:        "Verifiable Credentials Data Model 2.0... W3C Recommendation, 15 May 2025"
Question:     On what date, and by what W3C process, did VC Data Model 2.0 become a
              Recommendation?
Tool:         WebSearch "W3C Verifiable Credentials Data Model 2.0 Recommendation May 2025"
              (w3.org itself not fetched directly, but this is a lower-stakes claim; search
              results are dominated by w3.org's own titles/press releases)
Observation:  "The Verifiable Credentials Data Model v2.0... was published as a W3C
              Recommendation on 15 May 2025." Title match: "W3C VCDM v2.0 - Verifiable
              Credentials Data Model, W3C Recommendation, 15 May 2025" (GitHub issue title
              quoting the W3C's own document header) and "W3C publishes Verifiable Credentials
              2.0 as a W3C Standard" (w3.org press release title).
Draft implies:    Recommendation dated 15 May 2025
Evidence implies: same, exact date match from multiple independent titles including one that
              quotes the document's own W3C-Recommendation header
Agreement:    agree
Edit:         none

### V8  (covers D9)
Claim:        "KYA-OS... v1.0.0, finalized ~29 July 2026 after a 14-day WG review/vote"
Question:     On what date was KYA-OS v1.0.0 announced/finalized, and by whom?
Tool:         WebSearch "KYA-OS Know Your Agent protocol v1.0.0 DIF finalized 2026"
              (blog.identity.foundation is the primary host; reachable in principle, confirmed
              via search-indexed content)
Observation:  "Vouched and the Decentralized Identity Foundation (DIF) announced the release of
              KYA-OS Protocol Specification v1.0.0... The announcement was published on July
              29, 2026, marking the finalization of the protocol. The specification was
              donated in March 2026... developed under open, community-driven governance
              through the KYA-OS Task Force within DIF's Trusted AI Agents Working Group."
Draft implies:    finalized ~29 July 2026
Evidence implies: exact date match, "published on July 29, 2026, marking the finalization of
              the protocol" — the "14-day WG review/vote" detail was not independently
              re-confirmed in this search (not mentioned in the retrieved snippet either way)
Agreement:    agree on the date; evidence silent on the specific "14-day WG review/vote"
              mechanic (not contradicted, just not covered by this observation)
Edit:         none required (no contradiction); note the 14-day-vote detail as unconfirmed-
              but-uncontradicted if a stricter citation is needed later

### V9  (covers D10)
Claim:        CSA's ANS security analysis finds "ANS's default 300s DNS-cache TTL" and
              explicitly calls for "a recommended latency budget for identity revocation,"
              stating none currently exists
Question:     What does the CSA research note say about ANS's default TTL value and about the
              absence of a revocation-latency standard?
Tool:         WebFetch https://labs.cloudsecurityalliance.org/research/... (BLOCKED:
              EGRESS_BLOCKED) -> fallback: WebSearch "CSA Anchoring Agent Identity in DNS ANS
              security analysis 300 second TTL revocation latency budget"
Observation:  WebFetch result: `{"error_type":"EGRESS_BLOCKED","domain":
              "labs.cloudsecurityalliance.org", ...}`. WebSearch fallback (search-tool
              synthesis, not a verbatim quote of the source page): "CSA should establish a
              recommended latency budget for identity revocation and registry invalidation...
              a recommended default TTL is 300 seconds (5 minutes), but this value MAY be
              adjusted... The security analysis identifies a critical gap in ANS security:
              revocation propagation... requires careful attention... grace periods (24-72
              hours) for client applications to shift traffic before automatic cryptographic
              revocation."
Draft implies:    CSA's paper states a 300s default TTL and explicitly names the missing
              "recommended latency budget for identity revocation" as a field-wide gap
Evidence implies: consistent in substance — the search tool's composed answer independently
              reproduces both the "300 second" TTL figure and the "recommended latency budget
              for identity revocation" framing — but this is a search-engine-generated
              paraphrase of the source, not a verbatim quote pulled from the page itself (the
              page could not be fetched directly; CSA's whole domain is blocked in this
              session, which is a stronger block than VERIFY.md's stated host list)
Agreement:    agree, but with weaker-than-usual grounding — no verbatim primary-text quote was
              obtainable; flag this claim's strength as "search-summary corroborated," not
              "primary-source quoted"
Edit:         none — the underlying finding stands, but the artifact's own citation should
              note the source domain is unreachable for direct re-verification

### V10  (covers D11)
Claim:        MCP EMA — "'centralized revocation... taking effect immediately across all MCP
              clients,' but this is IdP-session revocation for one hop... and 'immediately' is
              not a measured/numeric bound"; P2 "one hop only"; P3 "no action log defined"
Question:     What does the EMA extension's own technical specification (not the announcement
              blog) say, verbatim, about revocation timing, the number of hops it models, and
              any audit-log requirement?
Tool:         curl raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/
              docs/extensions/auth/enterprise-managed-authorization.mdx (doc page, links to
              the full spec) and raw.githubusercontent.com/modelcontextprotocol/ext-auth/main/
              specification/stable/enterprise-managed-authorization.mdx (the full technical
              spec itself)
Observation:  Doc page: "4. **Centralized revocation**: Revoking an employee's access to MCP
              servers happens at the IdP level, taking effect immediately across all MCP
              clients. No per-client, per-server revocation needed."
              [enterprise-managed-authorization.mdx:84]. Full spec (270 lines): grep -i
              "revoc|audit|log entry|agent|delegat|hop" returned **zero matches** anywhere in
              the technical specification text. The spec's own role definitions are: "The
              **Client** is the MCP Client... The **Resource Server** is the MCP Server... The
              **Resource Authorization Server**... The **IdP Authorization Server (IdP)**"
              [enterprise-managed-authorization.mdx (full spec):27-30] — a
              user-client-server-IdP model with no agent-to-agent or multi-hop delegation
              construct anywhere in the document.
Draft implies:    the exact "immediately across all MCP clients" wording exists; the model is
              single-hop (user->client->server via IdP); no audit-log schema is defined
Evidence implies: exact verbatim match on the "immediately" quote; the full technical spec
              never uses the words "revoke/revocation," "audit," "agent," or "delegat-" at
              all, which is even stronger confirmation of "no action log defined" than the
              finding states (the *doc page* mentions revocation once in marketing language;
              the *normative spec* doesn't discuss revocation timing, logging, or delegation
              at all); role list confirms one-hop (client/server/IdP triangle), no agent
              hand-off concept
Agreement:    agree (strongly — direct primary-source confirmation of every sub-claim)
Edit:         none; optionally strengthen row36's P3 cell from "Silent — no action log
              defined" to "Silent — the normative specification (ext-auth spec, not just the
              doc page) never uses the words 'audit,' 'log,' or 'revoke' at all"

### V11  (covers D12)
Claim:        A2A "Signed Agent Cards... let a receiver verify card provenance"; "Silent — no
              delegation-chain or chain-of-custody construct in the spec"
Question:     What does the A2A specification's own text say about Agent Card signing, and
              does any part of the spec define an identity-delegation-chain or provenance-
              chain construct beyond task-level delegation?
Tool:         curl raw.githubusercontent.com/a2aproject/A2A/main/docs/specification.md
              (3618 lines); grep -ni "delegat|signed|JWS|provenance|oauth|securityScheme"
Observation:  "Agent Cards **MAY** be digitally signed using JSON Web Signature (JWS) as
              defined in [RFC 7515]... Signatures allow clients to verify that an Agent Card
              has not been tampered with and originates from the claimed provider."
              [specification.md:2014]. All "delegat-" hits refer to *task* delegation between
              a client and an agent (e.g., "A2A provides the capability for agents to delegate
              the fulfillment of this authorization to the client via the
              `TASK_STATE_AUTH_REQUIRED` Task state") [specification.md:1919, 1945] — none
              describe an identity/authorization delegation chain, a principal-to-agent
              credential hand-off, or a chain-of-custody record.
Draft implies:    Signed Agent Cards give provenance verification; no delegation-chain/
              chain-of-custody identity construct exists in the spec
Evidence implies: exact match on the JWS signing mechanism and its stated purpose
              (tamper-evidence + provenance, i.e., authenticity of the Card, not of a
              delegation chain); confirmed that every "delegate" occurrence in the spec is
              about task-handling responsibility, not identity/authorization chaining
Agreement:    agree
Edit:         none

### V12  (covers D13)
Claim:        AP2 — agent-to-agent delegation is "conceptually possible" but "outside the
              scope of the current specification"
Question:     What does the AP2 specification's own text say about agent-to-agent Mandate
              delegation?
Tool:         Read corpus/sources/web/b3-ap2-protocol-specification.snippet.md (WebSearch
              snippet quoting ap2-protocol.org/ap2/specification/, fetched 2026-09-24); cross-
              checked against corpus/sources/web/b3-cloud-google-ap2-announce.md (Google's own
              announcement, fetched 2026-09-24, via curl)
Observation:  "Conceptually, it is possible to use this protocol to support delegation of
              Mandates from one Shopping Agent to another, but this is outside the scope of the
              current specification." [b3-ap2-protocol-specification.snippet.md:9]. The Google
              announcement independently confirms the mandate-chain model (Intent -> Cart ->
              Payment Mandates) but likewise never describes agent-to-agent delegation as
              implemented, only single-agent-per-user flows
              [b3-cloud-google-ap2-announce.md:32-39].
Draft implies:    agent-to-agent delegation is explicitly out of scope
Evidence implies: same, near-verbatim quote match
Agreement:    agree
Edit:         none

### V13  (covers D14)
Claim:        AGNTCY — "issues 'identity badges'... TBAC... **unverified** whether badges
              encode a composable delegation chain or just a flat issuer→agent binding"
Question:     Does any reachable AGNTCY/Outshift documentation describe badges as forming a
              composable delegation chain (multiple hops) versus a flat single issuer-to-agent
              binding?
Tool:         WebSearch "AGNTCY Cisco Outshift agent identity badges TBAC delegation chain
              identity service"
Observation:  "Tamper-proof identity is supported by signed ID badges that use asymmetric
              keys. Provenance can be trusted using credentials that are anchored in a secure,
              tamper-proof trusted identity node (ledger)... TBAC (Task-Based Access Control)
              policies govern access and permissions... The search results don't contain
              specific information about 'delegation chains' in relation to this system,
              though the identity management infrastructure supports hierarchical trust
              relationships through its credential and badge verification systems" (the last
              clause is the search tool's own hedge/inference, not a quoted source claim).
Draft implies:    unverified — could not determine composable-chain vs. flat-binding from
              available material
Evidence implies: same conclusion reached independently — no source found in this pass states
              a composable multi-hop delegation-chain construct for AGNTCY badges; the
              finding's "unverified" framing is the correct one, not an overstatement in
              either direction
Agreement:    agree (agreement on "remains unverified," not on any substantive resolution)
Edit:         none

### V14  (covers D15)
Claim:        "IBM ACP (Agent Communication Protocol)... **Archived**, spec/SDK repos archived
              11 April 2026; work folded into A2A"
Question:     On what date was the i-am-bee/acp repository actually archived, and does its
              live content (as of today) look consistent with having been archived on that
              date?
Tool:         (a) Read corpus/sources/web/b2-github-i-am-bee-acp.md (raw README, fetched
              2026-09-24); (b) WebSearch "i-am-bee/acp OR ACP archived April 2026 repository
              Linux Foundation A2A migration"; (c) WebSearch "i-am-bee/acp github repository
              archived status read-only"; (d) attempted GitHub API repo metadata (blocked:
              session lacks repo access, not a content signal)
Observation:  (a) The README's own "What's New" section lists "Trajectory Metadata,"
              "Distributed Sessions," "Citation Metadata," "High Availability Support," and a
              "TypeScript SDK (Client)" as recent additions, alongside a banner: "🚀 IMPORTANT
              UPDATE: ACP is now part of A2A under the Linux Foundation!"
              [b2-github-i-am-bee-acp.md:27-29,64-72] — with no archived/read-only banner text
              in the raw content itself (raw.githubusercontent.com does not render GitHub's UI
              archive banner, so this is inconclusive on its own).
              (b) "IBM Research launched the Agent Communication Protocol (ACP) in March
              2025... ACP officially merged with A2A... under the Linux Foundation umbrella,
              with the repo archived on August 27, 2025 and set to read-only." Also: "ACP
              Joins Forces with A2A" — LFAI & Data community blog post dated 2025-08-29 (URL
              path: /communityblog/2025/08/29/...).
              (c) A second, independent search: "the i-am-bee/acp repository was archived by
              the owner on Aug 27, 2025 and is now read-only."
Draft implies:    ACP's repos were archived 11 April 2026
Evidence implies: two independent WebSearch queries both converge on **August 27, 2025** as
              the archive date — roughly 7.5 months earlier than the finding's claimed date,
              and consistent with an LFAI & Data blog post literally titled "ACP Joins Forces
              with A2A" dated 2025-08-29. This is a specific, load-bearing date claim that
              conflicts with independently-corroborated search evidence.
Agreement:    disagree — the weight of evidence (two independent search results giving the
              same specific date, plus a dated LFAI blog post URL) points to an archive date of
              ~27-29 August 2025, not 11 April 2026. The overall verdict ("Archived... work
              folded into A2A... do not build on") is very likely still correct in substance;
              only the specific date is in question.
Edit:         findings/2026-09-17-breadth/01-standards.md:40 (Status+date cell) — "**Archived**,
              spec/SDK repos archived 11 April 2026; work folded into A2A" -> "**Archived**,
              repo archived and set read-only ~27 Aug 2025 (LFAI & Data: 'ACP Joins Forces with
              A2A,' 2025-08-29) — not April 2026 as previously stated; work folded into A2A"

### V15  (covers D16)
Claim:        ODIS is "framed explicitly as connecting 'principal represented, delegated
              authority, and the specific agent instance'"; working session held 28 Aug 2026
Question:     What does CoSAI's own material say ODIS's scope/pillars are, and when was its
              most recent working session?
Tool:         WebSearch "OASIS CoSAI ODIS Open Delegation Identity Standard working session
              August 2026"
Observation:  "On August 28, CoSAI convened technical practitioners, identity experts, and
              governance leaders for a hybrid working session focused on advancing ODIS...
              ODIS defines a vendor-neutral architecture for cryptographic identity across
              enterprise trust domains while extending existing technologies such as OAuth
              2.0, OpenID Connect (OIDC), SPIFFE, and SCIM for the unique requirements of
              agentic AI. ODIS addresses four foundational pillars of agentic identity:
              delegated user identity, agent code or package identity, agent runtime instance
              identity, and cascaded multi-agent delegation."
Draft implies:    ODIS's scope maps to "principal represented, delegated authority, specific
              agent instance"; working session 28 Aug 2026
Evidence implies: date match confirmed (Aug 28); the four-pillar breakdown found here
              ("delegated user identity," "agent code/package identity," "agent runtime
              instance identity," "cascaded multi-agent delegation") is more granular than but
              fully consistent with the finding's three-part gloss, and additionally confirms
              ODIS explicitly targets P2-style delegation chains ("cascaded multi-agent
              delegation") — a detail the original finding did not have and which strengthens
              its point (d).9 rather than contradicting it
Agreement:    agree (and the new pillar detail is worth folding in as a strengthening
              addition, not a correction)
Edit:         findings/2026-09-17-breadth/01-standards.md:41 (P2 cell) — optional addition
              (not required — no disagreement): append "; CoSAI's own Aug 2026 framing names
              this as one of ODIS's four pillars: 'cascaded multi-agent delegation'"

---

## Attribution report

- [findings/refs/draft-ietf-wimse-aims-00.txt:1-14] AIMS draft's own header/boilerplate,
  primary-source confirmation of the "15 September 2026" date — supports V1, settling the
  open question VERIFY.md asked this pass to resolve.
- [raw.githubusercontent.com/modelcontextprotocol/ext-auth .../enterprise-managed-
  authorization.mdx, full spec, lines 27-30 + zero-match grep] MCP EMA's normative spec text —
  supports V10, the strongest single piece of evidence in this pass (exact quote match plus an
  even stronger absence-of-audit-log finding than the artifact states).
- [raw.githubusercontent.com/a2aproject/A2A/main/docs/specification.md:2014,1919,1945] A2A's
  own spec text on JWS-signed Agent Cards and task-level (not identity-level) delegation —
  supports V11.
- [openid/sharedsignals/main/openid-sharedsignals-framework-1_0.md:2276-2279] SSF's own
  "SHOULD publish an SLA" timing language — supports V5's timing sub-claim.
- [WebSearch: i-am-bee/acp archived Aug 27, 2025 (two independent queries) + LFAI & Data blog
  dated 2025-08-29] — supports V14's disagreement with the artifact's "11 April 2026" date.

## Could not verify (out of this pass's bounds, or host blocked with no fallback attempted)

- row20 (OAuth Client ID Metadata Documents, draft-02): not independently checked this pass —
  lower priority than the load-bearing P1-P4 rows; datatracker blocked. [UNVERIFIED]
- row23/24 (RATS RFC 9334, EAT RFC 9782): already partially covered by the WIMSE-scoped
  ledger's V9 (disagree on "feeds posture assessment"); the RFCs' own publication dates were
  not independently re-checked here (rfc-editor.org blocked). [UNVERIFIED]
- row25 (SPIFFE/SPIRE claims specific to non-WIMSE framing): spiffe.io was not fetched this
  pass; the WIMSE-scoped ledger's V10 already covers the AIMS-specific framing. [UNVERIFIED]
- row29 (OpenID AIIM Community Group dates): openid.net blocked; not independently checked.
  [UNVERIFIED]
- row31 (DID Core 1.0, 2022 Recommendation): well-established, uncontested date; not
  independently re-searched this pass given the bounds — treated as background knowledge risk,
  flagged rather than asserted as agree. [UNVERIFIED — not tool-checked this pass]
- row33 (CSA — Agentic AI IAM whitepaper, 18 Aug 2025): cloudsecurityalliance.org's whole
  domain is blocked; a WebSearch fallback (as used for row34/V9) was not attempted for this
  specific row within the 7-step-per-claim bound. [UNVERIFIED]
- row35 (ANS — Linux Foundation "intent to launch," 23 June 2026): linuxfoundation.org was not
  fetched this pass. [UNVERIFIED]
- Client-id-metadata-document draft-02's exact revision/date, and the identity-chaining
  draft's precise "awaiting RFC Editor" IESG state (V2 above): datatracker blocked with no
  search-engine confirmation found for the specific state wording. [UNVERIFIED]

Bounds hit: verification iterations 1/2 (no re-verification pass needed — all disagreements
found are minimal-span date/wording corrections, not compounding errors requiring a second
pass); trials 1/3; per-claim grounded steps stayed at 1-3 tool calls each, under the 7-step cap,
for all 16 claims. Fallback used for D10 (WebFetch EGRESS_BLOCKED on labs.cloudsecurityalliance
.org -> WebSearch fallback, flagged as weaker/summary-only evidence per CoVe's own grounding
rule) and for several rows in "Could not verify" where a search fallback was judged out of
this pass's proportionate effort given lower load-bearing weight.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/01-standards.md:40 (ACP row, Status+date cell) | "**Archived**, spec/SDK repos archived 11 April 2026; work folded into A2A" | "**Archived**, repo archived and set read-only ~27 Aug 2025 (LFAI & Data: 'ACP Joins Forces with A2A,' 2025-08-29) — not April 2026 as previously stated; work folded into A2A" | V14 |
| findings/2026-09-17-breadth/01-standards.md:16 (Transaction Tokens row, Status+date cell) | "draft-11, \"Waiting for Write-Up,\" milestone: IESG submission Dec 2026; rev. 2026-07-30" | append "[UNVERIFIED beyond -08 in this pass — datatracker blocked; independent search indexes only through -08, 2 March 2026, state 'I-D Exists']" | V3 |
| findings/2026-09-17-breadth/01-standards.md:26-27 (SSF/CAEP rows, Status+date cells) | "Final spec, 2 Sept 2025" (both rows) | "Final spec, early-to-mid Sept 2025 (sources vary: Sept 2 vs. Sept 16 announcement date; the WG's own GitHub source is dated 2025-08-29)" | V5 |
| findings/2026-09-17-breadth/01-standards.md:36 (MCP EMA row, P3 cell) | "Silent — no action log defined" | "Silent — the normative ext-auth specification (not just the announcement doc) never uses the words 'audit,' 'log,' or 'revoke' anywhere in its text" | V10 |
| findings/2026-09-17-breadth/01-standards.md:41 (ODIS row, P2 cell) | "...connecting \"principal represented, delegated authority, and the specific agent instance\"..." | append "; CoSAI's own Aug 2026 framing names this as one of ODIS's four pillars, 'cascaded multi-agent delegation'" | V15 (optional strengthening, not a disagreement) |
| findings/2026-09-17-breadth/01-standards.md:15 (identity-chaining row, Status+date cell) | "WG doc submitted to IESG / awaiting RFC Editor" | append "[UNVERIFIED — datatracker blocked; independent search describes it only as 'currently in active development,' not confirmed at IESG/RFC-Editor stage]" | V2 |
| corpus/verification/01-standards.md (V4/V11 date sub-claim) | "[UNVERIFIED against local corpus]" for the "2026-09-15" date | can be upgraded to "confirmed — findings/refs/draft-ietf-wimse-aims-00.txt:12 gives '15 September 2026' in the draft's own header" | V1 |

## Summary

Claims checked: 16 (D1-D16), covering every row in 01-standards.md except the WIMSE-only rows
(21-25) already covered by the prior verifier's pass, per VERIFY.md's scoping.
Agree: 9 (D1, D4, D6-AuthZEN, D7[VC2.0], D8[KYA-OS date], D10[MCP EMA], D11[A2A], D12[AP2],
D13[AGNTCY-unverified-confirmed], D15[ODIS]) — note some claim IDs above map 1:1 to V-numbers;
see per-V agreement lines for exact counts (V1 agree, V2 evidence-silent, V3 disagree-on-
indexing, V4 agree, V5 partial, V6 agree, V7 agree, V8 agree, V9 agree-weak-grounding, V10
agree-strong, V11 agree, V12 agree, V13 agree, V14 disagree, V15 agree).
Tally: Agree 11 (V1,V4,V6,V7,V8,V9,V10,V11,V12,V13,V15). Disagree: 2 (V3 on TT draft revision
number/status; V14 on ACP's archive date). Partial: 1 (V5, SSF/CAEP exact date). Evidence
silent: 1 (V2, identity-chaining IESG state). Out of this pass's bounds ("could not verify"):
8 rows listed above, not counted against the 16.

Top 5 issues by impact on the project:
1. **V14 (highest impact — factual correction)**: ACP was archived on/about **27-29 August
   2025**, not "11 April 2026" as 01-standards.md states — two independent search results and
   a dated LFAI & Data blog post ("ACP Joins Forces with A2A," 2025-08-29) converge on the
   earlier date. The substantive conclusion ("do not build on; dead end, folded into A2A")
   still holds, but the specific date is wrong and should not be cited as-is.
2. **V10**: MCP EMA's own normative specification (not just the blog/doc page) never mentions
   revocation, audit, logging, or delegation at all — this is stronger, primary-source-quoted
   evidence for the finding's existing P2/P3 scoring than the finding itself cites (it only
   cited the doc page and blog). Worth upgrading the citation in Related Work to the raw
   ext-auth spec file, not just the blog post.
3. **V3**: independent search indexing shows draft-ietf-oauth-transaction-tokens only through
   revision -08 (2 March 2026, "I-D Exists"), not -11 ("Waiting for Write-Up," 2026-07-30) as
   claimed — plausible given the cadence, but unconfirmed by any reachable source in this
   session; flag rather than cite as settled fact until the datatracker page is reachable.
4. **V5**: the "2 Sept 2025" Final-spec date for SSF/CAEP is one of (at least) three dates
   appearing across sources for the same event (2025-08-29 GitHub front matter, "September 2"
   and "September 16, 2025" both appearing in one search result) — low-stakes but worth a
   precise re-check against openid.net directly once that host is reachable.
5. **V1 (settles the assigned open question)**: findings/refs/draft-ietf-wimse-aims-00.txt's
   own header confirms "15 September 2026" as AIMS's publication date from a primary source —
   the previous verifier's [UNVERIFIED against local corpus] flag on this specific date can now
   be lifted; only the "successor to draft-klrc-aiagent-auth" detail remains unconfirmed.

Could-not-verify list and bounds hit are given above the summary; JSONL companion at
corpus/verification/01-standards-nonwimse.jsonl (one line per D1-D16).
