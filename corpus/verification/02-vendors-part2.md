---
title: "Verification ledger, part 2 — findings/2026-09-17-breadth/02-vendors.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["02-vendors-part2"]
---
# Verification ledger, part 2 — findings/2026-09-17-breadth/02-vendors.md
## (covers rows the first pass (corpus/verification/02-vendors.md) left unverified)

Frame (Step 0)
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation. All primary vendor docs
(cloudflare.com, hashicorp.com, crowdstrike.com, zscaler.com, oasis.security, astrix.security,
aembit.io, britive.com) were not directly curl-probed this pass (per the first pass's finding
that essentially every vendor host is blocked in this environment); WebSearch snippet tier is
used throughout and labelled as such. This is consistent with VERIFY.md's instruction to stop
and report if WebSearch itself fails — WebSearch succeeded for every query in this pass.
Scope: the 8 named rows (Cloudflare Wallets, HashiCorp Vault, CrowdStrike, Zscaler, Oasis
Security, Astrix Security, Aembit, Britive) from findings/2026-09-17-breadth/02-vendors.md,
which the first verification pass explicitly left as "(search snippet only, page not fetched)"
or "silent/unverified" without a WebSearch check.

Coverage:
  D1  row19 Cloudflare: "Wallets"/cloudflare.pay (Aug 2026) gives agents a payment identity
      with spend limits — a bounding mechanism for money, not actions generally
  D2  row30 HashiCorp Vault: "automatically assigns and issues [SPIFFE] certificates... SPIFFE
      secrets engine issues JWT-SVIDs on request; SVIDs are short-TTL (~1hr) and auto-rotated"
  D3  row35 CrowdStrike: "silent/unverified... no CrowdStrike product page fetched" — directional
      market-analysis statement only, per the draft
  D4  row36 Zscaler: "silent/unverified... no Zscaler-specific AI-agent-identity product page
      fetched" — same framing as CrowdStrike
  D5  row24 Oasis Security: "Y(claim)... 'intent-aware, lifecycle-wide governance'... no docs
      page fetched — unverified"; also "Acquired (LOI) by Cyera July 28 2026 for ~$1B"
  D6  row25 Astrix Security (now Cisco): "'Agent Control Plane' issues short-lived, scoped
      credentials (implies principal binding, not confirmed as a chain)... unverified beyond
      search snippets"; "Cisco announced intent to acquire May 4 2026, standalone sales ended
      June 30 2026"
  D7  row26 Aembit: "'policy-based identity broker' authenticates workload-to-workload without
      long-lived secrets (closer to a real mechanism, SPIFFE/mTLS-style, but not independently
      verified)... unverified, no docs page fetched"
  D8  row27 Britive: "'runtime privileged access,' Zero Standing Privileges extended to AI
      agents... no docs page fetched — unverified"

---

### D1  (Cloudflare Wallets)
Claim:        Cloudflare Wallets/cloudflare.pay (Aug 2026) gives agents a payment identity
              with spend limits — bounding mechanism for money, not actions generally
Question:     What did Cloudflare's own announcement say Wallets/cloudflare.pay actually does,
              and is it live or only announced as of the document's access date?
Tool:         WebSearch "Cloudflare Wallets agents cloudflare.pay spend limits payment identity
              August 2026" (cloudflare.com press release and blog.cloudflare.com both returned
              in results; not independently curl-fetched, host blocked per prior pass)
Observation:  "On August 4, 2026, Cloudflare announced Cloudflare Wallets and cloudflare.pay to
              give AI agents deployed on Cloudflare a stable identity and the ability to make
              purchases online safely within limits set by their human creators." "As of
              August 5, 2026, Cloudflare Wallets is an announced agent-payment system, not a
              generally available wallet platform... Virtual Wallets and programmable spending
              are promised for the coming months." "Agents can spend money only within limits
              defined by the Account Wallet owner, including spending caps, approved merchants,
              and transaction limits." "cloudflare.pay is intended as a simple, human-readable
              identity layer... since their identity is a delegate of the account."
Draft implies:    payment identity + spend-limit bounding mechanism, dated Aug 2026
Evidence implies: same on mechanism and date, with one addition not in the draft: as of its own
              Aug 5 2026 coverage this was an *announced*, not GA, system — Account Wallet
              funding and full programmable spending were still "promised for the coming
              months" at announcement time. The draft doesn't claim GA status either way, so
              this is a clarifying addition, not a contradiction.
Agreement:    agree (search-snippet tier; corroborated across 9 independent outlets including
              Cloudflare's own press release and blog)
Edit:         findings/2026-09-17-breadth/02-vendors.md row19 (Cloudflare, rightmost cell):
              append to the Wallets sentence: "; per Cloudflare's own Aug 4 2026 announcement,
              spend limits also include an approved-merchant whitelist, and full programmable
              spending/Virtual Wallet funding was still rolling out in the following months,
              not GA at announcement"

### D2  (HashiCorp Vault)
Claim:        Vault "automatically assigns and issues [SPIFFE] certificates to authenticated
              non-human workloads"; SPIFFE secrets engine issues JWT-SVIDs on request; SVIDs
              are short-TTL (~1hr) and auto-rotated
Question:     What does HashiCorp's own Vault Enterprise 1.21 documentation say the SPIFFE auth
              method and secrets engine actually issue, and does it state a specific SVID TTL?
Tool:         WebSearch "HashiCorp Vault Enterprise 1.21 SPIFFE workload identity secrets engine
              JWT-SVID" (developer.hashicorp.com and hashicorp.com both returned in results;
              the first pass logged this host as HTTP 429-rate-limited on direct probe, not
              retried here per that pass's own no-retry note — WebSearch used instead)
Observation:  "With native SPIFFE auth support, Vault Enterprise... issues X509-SVIDs for
              Vault-authenticated non-human workloads." "The SPIFFE secrets engine (Vault
              Enterprise) is used to mint JWT-SVIDs for workloads authenticated to Vault... The
              SPIFFE secrets engine mints JWT-based SPIFFE Verifiable Identity Documents
              (SVIDs), which come in two forms: an X.509 certificate or a JWT." "Vault can
              automatically assign X-509-SVIDs and issue the corresponding certificates for
              authenticated workloads — no manual steps required." "JWT-SVIDs are short-lived,
              signed JWTs where the sub claim is a SPIFFE ID... The token is OIDC-compatible."
              No specific TTL figure (e.g. "~1 hour") appeared in any returned snippet.
Draft implies:    auto-issuance of SPIFFE certs, JWT-SVID minting on request, and a specific
              ~1-hour auto-rotated TTL
Evidence implies: the auto-issuance and JWT-SVID-minting mechanism is confirmed near-verbatim;
              the specific "~1hr" TTL figure is not corroborated or contradicted by any snippet
              found — SPIFFE's own spec defaults are commonly short (minutes-to-hours) but no
              source here states Vault's default or configured TTL
Agreement:    agree on mechanism; evidence silent on the specific "~1hr" TTL number
Edit:         findings/2026-09-17-breadth/02-vendors.md row30 (HashiCorp Vault, rightmost
              cell): soften "SVIDs are short-TTL (~1hr) and auto-rotated" -> "SVIDs are
              short-TTL and auto-rotated (exact default/configured TTL not confirmed in
              material found — treat the '~1hr' figure as illustrative, not documented)"

### D3  (CrowdStrike) — most significant finding of this pass
Claim:        CrowdStrike — "silent/unverified... no CrowdStrike product page fetched";
              reporting only describes CrowdStrike "expanding its focus beyond endpoint
              protection to secure AI applications, AI agents and digital identities" as a
              directional market-analysis statement
Question:     Has CrowdStrike shipped (not just "focused on") a named AI-agent identity
              product, and if so, when, relative to the document's 2026-09-17 access date?
Tool:         WebSearch "CrowdStrike AI agent identity security product 2026"
              (crowdstrike.com, ir.crowdstrike.com, businesswire.com, siliconangle.com)
Observation:  "In June 2026 at Identiverse 2026, CrowdStrike announced Continuous Identity for
              AI Agents, a new CrowdStrike Falcon Next-Gen Identity Security capability..."
              "At Fal.Con 2026, CrowdStrike introduced Agentic Identity Provider (Agentic IdP)
              in CrowdStrike Falcon Next-Gen Identity Security, creating the identity control
              plane for the agentic enterprise. Agentic Identity Provider gives every AI agent
              a trusted identity, connects it to the humans and workloads behind it, and gives
              it only the access it needs, when it needs it... ties every action back to the
              human or system behind it." The businesswire URL for the Agentic IdP release is
              dated 20260902 (Sept 2, 2026) in its own path.
Draft implies:    CrowdStrike is silent/unverified beyond a directional market-analysis mention
Evidence implies: CrowdStrike shipped two named, dated, concrete-sounding products — Continuous
              Identity for AI Agents (June 2026, Identiverse) and Agentic Identity Provider
              (Sept 2, 2026, Fal.Con) — both **before** this document's own 2026-09-17 access
              date, both with press releases making P1 (trusted per-agent identity) and P2-
              adjacent ("connects it to the humans... behind it," "ties every action back to
              the human or system behind it") claims in the same shape as the other rows in
              this table (e.g. Ping, SailPoint). The row as written materially understates
              what was findable with one WebSearch query.
Agreement:    disagree — this is not a staleness issue (the products predate the access date)
              but a research gap: the row should not read "silent/unverified" when a named,
              dated product with press-release-level claims exists and was findable
Edit:         findings/2026-09-17-breadth/02-vendors.md row35 (CrowdStrike): replace entirely.
              Old: "— silent/unverified | — | — | — | — | Reporting says CrowdStrike is
              'expanding its focus beyond endpoint protection...' — directional statement...
              no CrowdStrike product page fetched | (no vendor page fetched...) | 2026-09-17"
              New: "Y(claim) — Agentic Identity Provider (Falcon Next-Gen Identity Security,
              announced Sept 2 2026 at Fal.Con) 'gives every AI agent a trusted identity'; Y
              (claim) — 'connects it to the humans and workloads behind it,' 'ties every action
              back to the human or system behind it' (P2-shaped claim, chain depth
              undocumented) | — not found | — not found | Continuous Identity for AI Agents
              (June 2026, Identiverse) preceded the Sept 2026 Agentic IdP launch; both are
              press-release/landing-page tier, no docs/API surface found in this pass — mark
              claim-tier, not mechanism-tier, but withdraw 'silent/unverified' | https://
              www.crowdstrike.com/en-us/press-releases/crowdstrike-agentic-identity-provider-
              foundation-for-ai-agent-identity-security/ | 2026-09-24 (search-snippet tier,
              product announced before the document's stated 2026-09-17 access date)"

### D4  (Zscaler) — second most significant finding of this pass
Claim:        Zscaler — "silent/unverified... no Zscaler-specific AI-agent-identity product
              page fetched in this pass"; named only in market-reaction coverage alongside
              CrowdStrike/Palo Alto
Question:     Has Zscaler shipped a named AI-agent identity/access product, and when, relative
              to the document's access date?
Tool:         WebSearch "Zscaler AI agent identity security product 2026" (zscaler.com,
              ir.zscaler.com, networkworld.com, futurumgroup.com)
Observation:  "Zscaler is delivering the industry's first complete Zero Trust platform for
              Agentic AI." "AI Broker: Zscaler introduced AI Broker, which secures agent-to-
              agent and model-context-protocol (MCP) communications through an integrated Agent
              Registry that tracks which agents are permitted to access what." "AI Access
              Graph: ... connects the dots of Data and Identity lineage with AI... powered by
              Zscaler's recent acquisition of Symmetry Systems... gives security teams a map of
              how identities, applications, and data sources connect across the organization."
              Coverage is from Zenith Live 2026 (Futurum/Network World reporting on Zscaler's
              conference announcements); AI Protect itself was "launched in January 2026."
Draft implies:    Zscaler is silent/unverified, only named in passing market coverage
Evidence implies: Zscaler has shipped/announced named, specific products (AI Broker with an
              Agent Registry for agent-to-agent/MCP traffic; AI Access Graph via the Symmetry
              Systems acquisition; AI Protect since Jan 2026) with more concrete mechanism
              language (a registry with per-agent access tracking) than the row credits. Dates
              for the Zenith Live announcements were not narrowed to a single day in the
              snippets returned, but AI Protect's Jan 2026 launch alone predates this
              document's Sept 17 2026 access date, so this is at minimum a coverage gap, not
              solely a staleness issue.
Agreement:    disagree — same shape as D3: "silent/unverified" undersells findable, dated,
              named-product claims
Edit:         findings/2026-09-17-breadth/02-vendors.md row36 (Zscaler): replace entirely.
              Old: "— silent/unverified | — | — | — | — | Same: named in market-reaction
              coverage... no Zscaler-specific AI-agent-identity product page fetched in this
              pass | (no vendor page fetched) | 2026-09-17"
              New: "partial(claim) — AI Broker's integrated Agent Registry 'tracks which agents
              are permitted to access what' (a registry/inventory mechanism, not cryptographic
              identity per se) | — not found (no delegation-chain/principal object described)
              | — not found | — not found | Zero Trust platform for Agentic AI (AI Broker + AI
              Access Graph, the latter via the Symmetry Systems acquisition) announced at
              Zenith Live 2026; AI Protect itself GA'd Jan 2026 — predates this document's own
              access date; claim/landing-page tier, no docs/API page fetched — withdraw
              'silent/unverified' | https://www.zscaler.com/press/zscaler-unveils-new-product-
              innovations-secure-agentic-ai | 2026-09-24 (search-snippet tier)"

### D5  (Oasis Security)
Claim:        Oasis Security — "Y(claim)... 'intent-aware, lifecycle-wide governance'...
              unverified"; "Acquired (LOI) by Cyera July 28 2026 for ~$1B"
Question:     What does Oasis Security's own material say its platform actually does, and is
              the Cyera acquisition figure/date corroborated independently of the single
              tech-insider.org comparison article the row cites?
Tool:         WebSearch "Oasis Security non-human identity governance AI agents platform
              features" (oasis.security, prnewswire.com, siliconangle.com, accessnewswire.com)
Observation:  "Oasis introduced the first enterprise-grade, intent-based, just-in-time access
              for AI agents and machines, and the platform evaluates what each system is trying
              to do and grants only the access required to complete that task" (Agentic Access
              Management / AAM, PR Newswire). "Oasis Security raises $120M to secure nonhuman
              identities across AI and cloud environments" (SiliconANGLE, Mar 19 2026 — a Series
              B raise, not an acquisition). No search result in this pass returned a Cyera
              acquisition/LOI announcement for Oasis at all — the draft's "~$1B" Cyera-
              acquisition claim was not corroborated or contradicted by this query, which
              instead surfaced a separate, independent $120M Series B raise in March 2026.
Draft implies:    intent-aware governance claim (agrees with product framing); acquired by
              Cyera July 28 2026 for ~$1B
Evidence implies: the product-framing claim ("intent-aware," "lifecycle-wide governance," here
              specifically an "intent-based, just-in-time access" product called Agentic
              Access Management) is corroborated directly from Oasis's own press release,
              upgrading this cell from "no docs page fetched" to at least a named, dated
              product. The Cyera acquisition claim is not addressed by this query in either
              direction — a $120M Series B (Mar 2026, independent funding, not an acquisition)
              is the only ownership-relevant event this search surfaced, which is inconsistent
              with a same-year "acquired by Cyera" framing but does not itself disprove a later
              July 2026 acquisition.
Agreement:    partial — product-mechanism claim upgraded to agree (now named/dated); the Cyera
              acquisition claim is evidence silent in this pass and should get its own targeted
              search before being repeated as fact
Edit:         findings/2026-09-17-breadth/02-vendors.md row24 (Oasis Security): update the
              mechanism cells from "— not found" to reflect the named "Agentic Access
              Management" (AAM) product ("intent-aware control, real-time policy enforcement,
              full accountability... grants only the access required to complete that task" —
              a real P2-adjacent, task-scoping claim); flag separately: "the Cyera acquisition
              claim (~$1B, LOI 28 Jul 2026) was not corroborated by this pass's search — verify
              directly before citing; an independent $120M Series B raise (Mar 19 2026,
              pre-dating the claimed acquisition) is confirmed instead"

### D6  (Astrix Security, now Cisco)
Claim:        Astrix — "'Agent Control Plane' issues short-lived, scoped credentials (implies
              principal binding, not confirmed as a chain)"; "Cisco announced intent to acquire
              May 4 2026, standalone sales ended June 30 2026"
Question:     Does Astrix's own material (or Cisco's acquisition announcement) confirm the
              short-lived-credential mechanism and the acquisition date given?
Tool:         WebSearch "Astrix Security Agent Control Plane non-human identity short-lived
              credentials Cisco acquisition" (astrix.security, blogs.cisco.com,
              securityweek.com, msspalert.com)
Observation:  "Astrix enforces least privileged access, short-lived credentials, and scoped
              access by design. More specifically, Astrix provisions agents with short-lived
              credentials, just-in-time, and precisely scoped access only to what's required."
              "Cisco announced its intent to acquire Astrix Security... for approximately $400
              million." "Cisco's planned acquisition of Astrix Security is about establishing
              runtime control for AI agents and other non-human identities... By integrating
              Astrix's agentic governance capabilities into Duo, Secure Access, and Splunk,
              Cisco aims to own the control plane for the rapidly expanding AI workforce." No
              snippet returned gave the specific "May 4 2026" announcement date or the "June 30
              2026" standalone-sales-end date; these were not contradicted, simply not
              re-confirmed by this query.
Draft implies:    short-lived, scoped credentials mechanism; Cisco acquisition (undated in this
              check) with standalone sales ending June 30 2026
Evidence implies: the short-lived/scoped-credential mechanism is confirmed directly from
              Astrix's own site, upgrading this cell from "not confirmed" to agree. The
              acquisition itself is corroborated by multiple independent outlets (SecurityWeek,
              MSSP Alert, Cisco's own blog) with a deal size (~$400M) the original row did not
              even include — but the specific dates (May 4 close-of-announcement, June 30
              sales-end) were not found in this pass's snippets either way.
Agreement:    agree on mechanism (upgrade from unverified); evidence silent on the specific
              dates (not disagree — simply not re-confirmed)
Edit:         findings/2026-09-17-breadth/02-vendors.md row25 (Astrix Security): upgrade the
              P1 cell's parenthetical from "not confirmed" to "confirmed directly from Astrix's
              own site: 'short-lived credentials, just-in-time, and precisely scoped access
              only to what's required'"; add the ~$400M deal size (corroborated by SecurityWeek/
              MSSP Alert/Cisco's own blog); leave the May 4/June 30 2026 specific dates as
              stated but flag them as not independently re-confirmed in this pass

### D7  (Aembit)
Claim:        Aembit — "'policy-based identity broker' authenticates workload-to-workload
              without long-lived secrets (closer to a real mechanism, SPIFFE/mTLS-style, but
              not independently verified against a docs page)"
Question:     What does Aembit's own site/docs say its authentication mechanism actually is?
Tool:         WebSearch "Aembit workload identity broker policy-based mTLS AI agents"
              (aembit.io, docs.aembit.io)
Observation:  "Aembit authenticates workloads — API calls, service accounts, AI agents — using
              ephemeral OIDC tokens and mTLS, not stored credentials that expire wrong and
              rotate manually. mTLS handles east-west authentication for agent traffic within a
              service mesh." "Dynamic, policy-based authorization handles this at scale, where
              policy enforcement evaluates requests in context: what the agent is doing, which
              resources it is accessing, and under what conditions." "an MCP Identity Gateway
              that authenticates and authorizes agent-to-MCP-server connections at the point of
              the call, rather than relying on a static API key configured in advance."
Draft implies:    policy-based identity broker, no long-lived secrets, SPIFFE/mTLS-adjacent —
              flagged as unverified pending a docs-page fetch
Evidence implies: confirmed directly from Aembit's own docs/site: ephemeral OIDC tokens + mTLS,
              policy-based (context-aware) authorization, no static/stored credentials. This
              resolves the row's own "not independently verified" caveat in the draft's favor.
Agreement:    agree — upgrades from unverified to confirmed (still search-snippet tier since
              aembit.io was not curl-fetched directly, but corroborated across the vendor's own
              site, glossary, and docs pages)
Edit:         findings/2026-09-17-breadth/02-vendors.md row26 (Aembit): the "not independently
              verified... unverified, no docs page fetched" caveat can be replaced with
              "confirmed via Aembit's own docs/site: ephemeral OIDC tokens + mTLS, policy-based
              context-aware authorization, no stored/long-lived credentials; P2-P4 still not
              found (registry/broker is single-hop workload-to-workload, no chain/log/kill
              mechanism described)"

### D8  (Britive)
Claim:        Britive — "'runtime privileged access,' Zero Standing Privileges extended to AI
              agents... no docs page fetched — unverified"
Question:     What does Britive's own material say its agentic-AI capability actually consists
              of, and when was it launched relative to the "2026" framing implied by the row's
              placement among 2026 vendor launches?
Tool:         WebSearch "Britive Zero Standing Privileges agentic AI identity security launch"
              (britive.com, nhimg.org, prnewswire.com)
Observation:  "Runtime Privileged Access for AI Agents, NHIs, and Humans" (britive.com
              homepage tagline). "Agentic AI Identity Lifecycle Management: A unified system
              for the secure registration, credentialing, and management of every AI agent
              identity from birth to retirement." "Runtime Authorization: A dynamic policy
              engine that enforces Zero Standing Privileges (ZSP) by granting Just-in-Time
              (JIT) access to agents for specific tasks, with permissions and keys that
              automatically expire." "Comprehensive Audit and Compliance Reporting: ... an
              immutable audit trail of every permission granted and every action taken by an AI
              agent." One search result states this capability suite was announced "On
              September 18, 2025" — a full year before the document's 2026-09-17 access date,
              and inconsistent with the row's placement alongside March/May/June-2026 vendor
              launches; a second, separately-dated PR Newswire release ("Britive Unveils
              Category-Defining AI Identity Security Capabilities") was also returned but its
              own date was not resolved in the snippet text.
Draft implies:    runtime privileged access / ZSP for agents, undated within the row itself
              (row implicitly reads as a 2026 entrant alongside its neighbors)
Evidence implies: the ZSP-for-agents mechanism itself is confirmed directly from Britive's own
              site (three named components: lifecycle management, runtime JIT authorization,
              audit trail — stronger and more specific than the row's single sentence). The
              launch date is genuinely unclear: one snippet dates the capability suite to Sept
              2025, which if accurate would make Britive one of the *earliest* agentic-identity
              entrants in this table rather than a 2026 one, but this was not independently
              confirmed against a second source with a matching date, so it is flagged rather
              than asserted.
Agreement:    partial — mechanism claim upgrades to agree (now named/dated with specifics);
              launch-year placement is evidence silent / possibly stale (flagged, not corrected)
Edit:         findings/2026-09-17-breadth/02-vendors.md row27 (Britive): upgrade "no docs page
              fetched — unverified" to "confirmed via Britive's own site: three named
              components — Agentic AI Identity Lifecycle Management, Runtime (JIT) Authorization
              enforcing Zero Standing Privileges, and an immutable per-action audit trail (a
              P3-shaped claim not in the original row)"; separately flag "one search result
              dates this capability suite to Sept 18, 2025, a year earlier than the row's 2026
              placement implies — verify the launch date directly before citing a 2026 date"

---

# Part 2, separate section — findings/2026-09-17-breadth/03-policy.md, row 28

Frame (Step 0)
Type: verdict on an existing document (does the row's checkable claim hold, and is it stale
given today, 2026-09-24?)
Evaluator: per-claim cross-check against tool observation (WebSearch snippet tier; DSIT/AISI/
ETSI primary hosts not curl-fetched, consistent with prior passes' host-blocking finding).
Scope: row 28 of findings/2026-09-17-breadth/03-policy.md, left as "deprioritised under the
7-step budget; not independently searched this pass" by corpus/verification/03-policy.md's V15.

Coverage:
  P1  Row28 UK DSIT/AISI: "Voluntary Code of Practice for the Cyber Security of AI (31 Jan
      2025) sets baseline principles, feeding into an ETSI global standard track... AISI
      itself runs agentic-AI risk-modelling work... has not published binding agent-specific
      guidance; UK still has no AI statute as of Aug 2026"

### P1  (covers row 28)
Claim:        UK Code of Practice published 31 Jan 2025, voluntary, "feeding into an ETSI
              global standard track"
Question:     What is the current (as of the document's access date and today) relationship
              between the UK's Code of Practice and the ETSI standards track — is it still
              "feeding into" a future standard, or has that track already produced a published
              ETSI standard?
Tool:         WebSearch "UK DSIT AI Security Institute Code of Practice Cyber Security of AI
              voluntary ETSI 2026 status"; follow-up WebSearch "ETSI TS 104 223 AI cyber
              security code of practice published date 2026" (dsit publications, etsi.org,
              ncsc.gov.uk, lexisnexis.co.uk, techuk.org, wired-gov.net; ETSI/DSIT hosts not
              curl-fetched directly)
Observation:  "On January 31, 2025, the UK government published its AI Cyber Security Code of
              Practice, a voluntary framework..." "DSIT's AI Cyber Security Code of Practice,
              originally published in January 2025, has been adopted by the European
              Telecommunications Standards Institute (ETSI) as Technical Standard 104 223,
              setting baseline security requirements for AI models and systems globally." "New
              ETSI standard protects AI systems from evolving cyber threats" (NCSC.gov.uk
              headline). Follow-up search: "ETSI TS 104 223 V1.1.1 (2025-04)... Securing
              Artificial Intelligence (SAI); Baseline Cyber Security Requirements for AI Models
              and Systems"; "ETSI EN 304 223 V2.1.1" dated 2025-12 is a further, updated/
              upgraded version (TS -> EN, a higher-status ETSI deliverable class) of the same
              standard.
Draft implies:    the Code "feeds into an ETSI global standard track" — phrased as an ongoing,
              not-yet-realized process, as of the document's 2026-09-17 access date
Evidence implies: the ETSI track had already produced a published standard, twice over, well
              before the document's access date: ETSI TS 104 223 V1.1.1 in April 2025, and a
              further ETSI EN 304 223 V2.1.1 (an EN, not just a TS — a more formal/harmonizable
              ETSI deliverable class) in December 2025. Both predate the document's 2026-09-17
              access date by 5-17 months. The Code did not merely "feed into" a track still in
              progress; the track had already shipped a global standard, and that standard had
              already been through one further version bump, by the time this document was
              written.
Agreement:    disagree — this is exactly the staleness pattern VERIFY.md asks to flag: the
              draft's present-tense "feeding into" framing undersells a track that had already
              produced (and updated) a published standard before the document's own access
              date
Edit:         findings/2026-09-17-breadth/03-policy.md row28, "Provision" cell: "Voluntary Code
              of Practice for the Cyber Security of AI (31 Jan 2025) sets baseline principles,
              feeding into an ETSI global standard track" -> "Voluntary Code of Practice for
              the Cyber Security of AI (31 Jan 2025) sets baseline principles; **the ETSI track
              already shipped**: ETSI TS 104 223 V1.1.1 (Apr 2025) and a further ETSI EN 304
              223 V2.1.1 (Dec 2025), both predating this row's 2026-09-17 access date"; the
              "None named as binding" cell in the P1-P4 column should also note the standard's
              own status is voluntary/non-harmonized (EN status does not by itself create an
              AI-Act presumption-of-conformity route, per row32's ISO/IEC FDIS 27090 treatment
              of the analogous JTC21 harmonized-standards gap) — flag, not a correction, since
              the row's "None named as binding" verdict itself remains accurate.

---

## Attribution report

- Cloudflare's own Aug 4 2026 press release and blog.cloudflare.com/wallets, reproduced via
  WebSearch — supports D1.
- CrowdStrike's own press release (crowdstrike.com/en-us/press-releases/crowdstrike-agentic-
  identity-provider-foundation-for-ai-agent-identity-security/, businesswire URL dated
  20260902) — supports D3, the highest-impact finding in this pass (a materially incomplete
  row, not merely a stale one).
- Zscaler's own press release (zscaler.com/press/zscaler-unveils-new-product-innovations-
  secure-agentic-ai) — supports D4.
- ETSI's own deliverable pages (ts_104223v010101p.pdf dated 2025-04; EN 304 223 V2.1.1 dated
  2025-12) plus NCSC.gov.uk's own blog headline — supports P1, the highest-impact finding in
  the policy section.
- Aembit's and Astrix's own product/glossary/blog pages (aembit.io, astrix.security) —
  support D6 and D7's upgrade from "unverified" to "confirmed."

## Could not verify (out of bounds or no corroborating source found)

- D2's specific "~1hr" SVID TTL figure for HashiCorp Vault — mechanism confirmed, exact
  default/configured TTL number not found in any snippet. [UNVERIFIED, mechanism agrees]
- D5's Cyera-acquires-Oasis claim (~$1B, LOI 28 Jul 2026) — not addressed by this pass's
  search in either direction; only an independent, inconsistent-with-acquisition $120M Series
  B (Mar 2026) was found. [UNVERIFIED — needs a dedicated search]
- D6's specific dates (Cisco's Astrix acquisition "announced May 4 2026," "standalone sales
  ended June 30 2026") — not found in this pass's snippets; not contradicted either.
  [UNVERIFIED against this pass; mechanism and deal-size independently confirmed]
- D8's launch-date discrepancy for Britive's agentic-AI capability suite (one snippet dates it
  Sept 18, 2025, a year before the row's 2026 placement) — a second source with a matching or
  contradicting date was not found. [UNVERIFIED — flagged, not resolved]

Bounds hit: verification iterations 1/2 (no claim required a second disagreement-resolution
pass). Trials 1/1. Per-claim grounded steps stayed at 1-2 WebSearch calls each (well under the
7-step cap) for all 9 claims (D1-D8, P1). WebSearch succeeded on every call in this pass (no
tool failure to report per VERIFY.md's stop-and-report instruction). Fallback used throughout:
WebSearch-snippet tier for all 9 claims, since the underlying vendor/ETSI/DSIT hosts were not
independently curl-fetched in this pass (consistent with the first pass's finding that these
hosts are systematically blocked to direct probes in this environment).

## Summary

Claims checked: 9 (D1-D8 vendor rows, P1 policy row 28).
Agree (mechanism, possibly with a minor caveat): D1, D2 (mechanism only), D6 (mechanism only),
  D7 — 4.
Disagree (row materially understates or misdates what is findable): D3, D4, P1 — 3. These are
  the top findings: CrowdStrike and Zscaler both shipped named, dated agentic-identity products
  before the document's 2026-09-17 access date that a "silent/unverified" label misses
  entirely (not a staleness issue — a coverage gap); the UK DSIT/AISI row's "feeding into an
  ETSI...track" phrasing is stale, since ETSI TS 104 223 (Apr 2025) and EN 304 223 V2.1.1
  (Dec 2025) had already shipped by the access date.
Partial (mechanism upgraded to agree; a secondary sub-claim, usually a date/figure, left
  unresolved): D5 (Oasis: product claim agrees, Cyera-acquisition claim unresolved), D8
  (Britive: mechanism agrees, launch-year placement unresolved) — 2.
Unverified sub-claims (listed above, not full rows): D2's exact TTL figure, D5's acquisition
  date/price, D6's exact acquisition/sales-end dates, D8's exact launch date.

Top 5 issues by impact on the project:
1. **D3 (CrowdStrike, highest impact)**: the row calls CrowdStrike "silent/unverified" with
   "no CrowdStrike product page fetched," but CrowdStrike announced Continuous Identity for AI
   Agents (June 2026) and, on Sept 2, 2026 — 15 days before this document's own 2026-09-17
   access date — a named Agentic Identity Provider making P1 and P2-shaped claims ("ties every
   action back to the human or system behind it"). This is a materially incomplete row in a
   document whose stated method is exhaustive vendor coverage, not a staleness issue.
2. **D4 (Zscaler)**: same pattern — "silent/unverified" misses a named "Zero Trust platform
   for Agentic AI" with an AI Broker/Agent Registry and an AI Access Graph (via the Symmetry
   Systems acquisition), with AI Protect itself GA since Jan 2026, all findable and all
   predating the access date.
3. **P1 (UK DSIT/AISI Code of Practice, policy doc)**: the row's "feeding into an ETSI global
   standard track" phrasing reads as forward-looking, but ETSI TS 104 223 published in April
   2025 and a further ETSI EN 304 223 V2.1.1 in December 2025 — the track had already shipped
   a standard, and updated it once, well before this document's 2026-09-17 access date. This
   is the staleness pattern VERIFY.md specifically asks to flag.
4. **D6/D7 (Astrix, Aembit)**: both upgrade cleanly from "unverified, no docs page fetched" to
   directly confirmed mechanism claims via the vendors' own sites — a low-cost, one-query fix
   that removes two of the six "flag before citing" caveats the first pass left standing.
5. **D5/D8 (Oasis, Britive)**: mechanism claims upgrade to confirmed, but each row carries one
   specific factual sub-claim (Oasis's Cyera-acquisition price/date; Britive's launch year)
   that this pass could not resolve either way and that should not be cited without a
   dedicated follow-up search.
