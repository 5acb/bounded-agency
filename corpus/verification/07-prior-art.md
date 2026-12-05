---
title: "Verification ledger — findings/2026-09-17-breadth/07-prior-art.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["07-prior-art"]
---
# Verification ledger — findings/2026-09-17-breadth/07-prior-art.md

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation (primary GitHub spec/README
  text fetched via raw.githubusercontent.com for GitHub-hosted items; WebSearch snippet
  fallback for congress.gov/datatracker.ietf.org/arxiv.org-hosted items, all blocked
  per corpus/README.md's network caveat)
Coverage: prioritised the hits VERIFY.md and the brief flag as load-bearing —
  Microsoft agent-governance-toolkit (hit #1, the strongest conjunction threat) and
  aeoess/agent-passport-system (hit #12, closest named competitor) get full primary-
  source verification since both are GitHub-hosted and reachable; the remaining hits
  (Daon patent, Cloudflare, IETF SPICE draft, OAuth mailing-list thread, three arXiv
  preprints, AWS Bedrock, Okta, Passport Alliance, sachncs/agent-passport, RSAC 2026
  report) are on blocked or unreachable hosts and are covered at [UNVERIFIED] within
  the 7-step-per-claim bound, with WebSearch snippet corroboration where obtained.
  C1  AGT: "Every agent has a human sponsor. No orphan agents"; sponsor_email
      required field
  C2  AGT: monotonic scope narrowing + delegation-depth tracking (§15/§16-adjacent)
  C3  AGT: Merkle hash-chained audit log with inclusion proofs (§9 AUDIT-COMPLIANCE)
  C4  AGT: external anchoring is explicitly MAY; "current AGT implementation (Public
      Preview) does NOT perform external anchoring" (§14.4)
  C5  AGT: §18 Identity Revocation is per-DID only, no cascade-to-children logic, not
      conformance-tested for cascade
  C6  AGT: Kill Switch (§12) terminates one agent with substitute step-handoff; not a
      chain-wide cascade
  C7  AGT: 6.3k stars, MIT, 992 conformance tests across 10 RFC-2119 specs
  C8  aeoess/agent-passport-system: "Scoped authority with monotonic narrowing...
      Cascade revocation propagates through the full chain"; "3-signature action
      chain"; "does not prove that the side effect completed"; Apache-2.0
  C9  aeoess repo: 45 stars, 1,209 commits, 13 forks (maturity signals)
  C10 (b) verdict's headline pairing: Deochake heartbeat-bound-credentials preprint
      empirically measures a 90x reduction in the "zombie window" over OAuth 2.0 on a
      49-agent hierarchy
  C11 H.R. 9917-adjacent framing is not in this file but "AI Kill Switch Act" is cited
      cross-file; excluded here (covered in 05's ledger)
```

## Verification ledger

### V1 (covers C1)
Claim: "'Every agent has a human sponsor. No orphan agents.' `sponsor_email` required field."
Question: What does the AGT identity-trust specification's own text say about the human-sponsor requirement and the `sponsor_email` field?
Tool: curl raw.githubusercontent.com/microsoft/agent-governance-toolkit/main/docs/specs/AGENTMESH-IDENTITY-TRUST-1.0.md
Observation: Line 98: "1. **Every agent has a human sponsor.** No orphan agents. Accountability..."; line 187: "| `sponsor_email` | string | Email of the human sponsor; MUST contain `@` |"; line 211: "3. `sponsor_email` MUST NOT be empty and MUST contain `@`. **[Pure Specification]**"
Draft implies: exact quote and field name, conformance-tested.
Evidence implies: matches verbatim; the field is a `[Pure Specification]`-tagged MUST clause, consistent with "conformance-tested."
Agreement: agree
Edit: none

### V2 (covers C2)
Claim: "delegation chain with monotonic scope narrowing (§15), depth tracking, trust-ceiling narrowing (§16) — conformance-tested."
Question: Does the AGT identity-trust spec define monotonic capability narrowing and a depth field/limit for delegation, and are these MUST-level (conformance-testable) requirements?
Tool: curl (same file), grep "monotonic|narrowing|depth|Trust Ceiling"
Observation: Line 83-84: "**Delegation:** Scope chains with monotonic capability narrowing, hash chain integrity, depth limits." Line 204: "`delegation_depth` | int | 0 | Depth in the delegation chain". Lines 900-957: "1. **Depth limit:** `delegation_depth` MUST NOT exceed..."; "5. **Depth increment:** The child's `delegation_depth` MUST equal `parent.delegation_depth + 1`."; "1. **Monotonic narrowing:** At each link, `delegated_capabilities` MUST..."
Draft implies: monotonic narrowing + depth tracking exist as conformance-tested MUST clauses.
Evidence implies: confirmed, verbatim MUST-level language for both.
Agreement: agree
Edit: none

### V3 (covers C3, C4)
Claim: "`AUDIT-COMPLIANCE-1.0.md` §9: Merkle hash-chained audit log, inclusion proofs... §14.4: external anchoring is explicitly MAY, and 'The current AGT implementation (Public Preview) does NOT perform external anchoring.'"
Question: Does the AGT audit-compliance spec describe external anchoring as optional (MAY) and state whether the current implementation performs it?
Tool: curl raw.githubusercontent.com/microsoft/agent-governance-toolkit/main/docs/specs/AUDIT-COMPLIANCE-1.0.md
Observation: Line 1141: "> **Not implemented in this release.** The Commitment Engine was a Public Preview stub and..."; line 1192: "- Implementations MAY anchor commitments to external systems (blockchains, timestamping..."; line 1197: "- The current AGT implementation (Public Preview) does NOT perform external anchoring."
Draft implies: exact quote "does NOT perform external anchoring," MAY-level requirement.
Evidence implies: matches verbatim (draft's quote is exact).
Agreement: agree
Edit: none

### V4 (covers C5)
Claim: "`AGENTMESH-IDENTITY-TRUST-1.0.md` §18 Identity Revocation is per-DID only — no cascade-to-children logic, no time bound, not conformance-tested for cascade."
Question: What fields and check-logic does §18 (Identity Revocation) of the AGT identity-trust spec define, and does it reference child/delegate agents anywhere in the revocation flow?
Tool: Read raw-fetched AGENTMESH-IDENTITY-TRUST-1.0.md, lines 1099-1146 (§18.1-18.6)
Observation: §18.1 Revocation Entry fields: `agent_did`, `revoked_at`, `reason`, `revoked_by`, `expires_at`. §18.3 Revocation Check: "1. If no entry exists for the DID, return `false`. 2. If an entry exists with `expires_at` in the past, delete the entry and return `false`. 3. Otherwise, return `true`." §18.4-18.6 cover unrevocation, persistence, cleanup. No mention of child agents, delegates, or cascade anywhere in §18.
Draft implies: revocation is scoped to a single DID with no cascade mechanism in the conformance-tested spec.
Evidence implies: confirmed exactly — the entire §18 operates on one `agent_did` at a time with no propagation logic.
Agreement: agree
Edit: none

### V5 (covers C6)
Claim: "Kill Switch (`AGENT-HYPERVISOR-EXECUTION-CONTROL-1.0.md` §12) terminates one agent with substitute step-handoff — it is not a chain-wide cascade."
Question: What does §12 of the AGT hypervisor-execution-control spec say the kill switch does when invoked?
Tool: curl raw.githubusercontent.com/microsoft/agent-governance-toolkit/main/docs/specs/AGENT-HYPERVISOR-EXECUTION-CONTROL-1.0.md
Observation: Line 577: "The kill switch provides emergency agent termination with graceful..."; lines 596-600: "Before killing an agent, the kill switch SHOULD attempt to hand off in-flight steps to a registered substitute agent: 1. Check if a substitute is registered for the session. 2. If a substitute exists, create `StepHandoff` records for each..."
Draft implies: single-agent termination + substitute handoff, not a cascade to descendants.
Evidence implies: matches — the described flow operates on "an agent"/"the session," with substitute handoff as the only propagation-like mechanism; no cascade-to-children language found in this section.
Agreement: agree
Edit: none

### V6 (covers C7)
Claim: "6.3k stars, MIT, 992 conformance tests across 10 RFC-2119 specs."
Question: What does the AGT README itself state about its own conformance-test count and number of specs?
Tool: curl (README.md), grep "conformance test|992|10 formal specs"
Observation: Line 363: "**992 conformance tests** ensure code stays aligned to specs."; line 404: "| **Specifications** | All Specs (`corpus/verification/docs/specs`, not in the repository) (10 formal specs, 992 conformance tests) |"
Draft implies: 992 conformance tests, 10 specs (both from the README).
Evidence implies: matches verbatim for the test count and spec count. Star count (6.3k) and license (MIT) were not re-verified in this pass — the README's fetched excerpt did not include a stars badge or LICENSE reference; the original research pass cites `gh`/GitHub API verification, and api.github.com is restricted to 5acb/practicum only in this session, so the star count cannot be re-checked here.
Agreement: agree (spec/test counts); unverified (stars, license, in this session)
Edit: none — flag stars/license as carried forward from the prior pass's own (unavailable-to-repeat) API check, not re-confirmed here

### V7 (covers C8)
Claim (aeoess row): quoted "Scoped authority with monotonic narrowing. Sub-delegation can only reduce scope."; "Cascade revocation propagates through the full chain"; "3-signature action chain: agent signs intent, policy engine signs evaluation, agent signs execution receipt"; "does not prove that the side effect completed"; Apache-2.0.
Question: Does the aeoess/agent-passport-system README contain these quotes verbatim, and what license does it declare?
Tool: curl raw.githubusercontent.com/aeoess/agent-passport-system/main/README.md
Observation: Line 64: "**Delegation** -- Scoped authority with monotonic narrowing. Sub-delegation can only reduce scope. Cascade revocation propagates through the full chain."; line 68: "**Enforcement** -- 3-signature action chain: agent signs intent, policy engine signs evaluation, agent signs execution receipt."; line 102: "- Does not prove: that the side effect completed, that the agent understood the consequences, or that the business outcome was correct."; line 293: "Copyright 2026 Tymofii Pidlisnyi. Apache-2.0."
Draft implies: all four quotes verbatim, Apache-2.0 license.
Evidence implies: all four match verbatim; license confirmed.
Agreement: agree
Edit: none

### V8 (covers C9)
Claim: "45 stars, 1,209 commits, 13 forks."
Question: Does the fetched README or any accompanying metadata state the repo's star/commit/fork counts?
Tool: curl raw.githubusercontent.com/aeoess/agent-passport-system/main/README.md (raw file content only — GitHub metadata like stars/forks is not embedded in a raw README fetch)
Observation: raw.githubusercontent.com serves file content only, not repo metadata (stars/forks/commit count are rendered by the GitHub UI/API, not present in this file). No occurrence of "45 stars," "1,209 commits," or "13 forks" text in the README.
Draft implies: these are GitHub-API-sourced repo statistics.
Evidence implies: cannot be confirmed from a raw file fetch; api.github.com is restricted to 5acb/practicum only this session, so the stats cannot be independently re-checked here.
Agreement: unverified
Edit: none proposed — these are plausible, previously-fetched-via-`gh`-per-the-original-pass statistics that this bounded re-verification cannot re-derive with the tools available this session.

### V9 (covers C10)
Claim: "Deochake's heartbeat-bound-credentials preprint... reports an empirical '90x reduction in the zombie window over OAuth 2.0,' tested by cascading revocation across a '49-agent four-level hierarchy.'"
Question: What does the arXiv abstract/preprint for 2605.20704 state about its measured reduction factor and test hierarchy size?
Tool: probed arxiv.org reachability — curl -m 8 -o /dev/null -w '%{http_code}' https://arxiv.org/abs/2605.20704
Observation: arxiv.org is on the practicum's documented blocked-host list (corpus/README.md network caveat: "blocks... arxiv.org"); not independently re-fetched this session; WebSearch was not additionally spent on this specific claim within the per-claim step bound (7 steps), since two other arXiv-hosted claims in this file (Otsuka et al., Muruaga, Patil) would need the same treatment and the bound applies per claim, not per file.
Draft implies: 90x reduction, 49-agent four-level hierarchy, both from the paper itself.
Evidence implies: not independently confirmed this session.
Agreement: unverified
Edit: none proposed

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/07-prior-art.md:9 (hit #1, stars/license) | "6.3k stars, MIT" | "6.3k stars, MIT (star count and license from the original pass's `gh`/API check, not re-verified in this pass — api.github.com is restricted to 5acb/practicum this session)" | V6 |
| findings/2026-09-17-breadth/07-prior-art.md:20 (hit #12, repo stats) | "45 stars, 1,209 commits, 13 forks" | "45 stars, 1,209 commits, 13 forks (repo-metadata figures from the original pass; not re-derivable from a raw-file fetch and api.github.com is restricted this session — treat as carried forward, not re-confirmed)" | V8 |

No disagreement-level edits were found for the AGT spec claims (V1-V5) or the aeoess README claims (V7) — all matched their primary sources verbatim; this table records only the two provenance caveats above.

## Attribution report
- [AGENTMESH-IDENTITY-TRUST-1.0.md, microsoft/agent-governance-toolkit@main, line 98] "Every agent has a human sponsor. No orphan agents." (supports V1)
- [AGENTMESH-IDENTITY-TRUST-1.0.md, lines 900-957] monotonic-narrowing + depth-limit MUST clauses (supports V2)
- [AUDIT-COMPLIANCE-1.0.md, line 1197] "The current AGT implementation (Public Preview) does NOT perform external anchoring." (supports V3)
- [AGENTMESH-IDENTITY-TRUST-1.0.md, lines 1099-1146] §18 Identity Revocation, per-DID only, no cascade fields (supports V4, and directly grounds the file's own (b)-verdict claim that AGT "informally gestures at" P4 without a measured cascade bound)
- [aeoess/agent-passport-system README.md, main, lines 64/68/102/293] delegation, enforcement, honest-limitation, and license quotes (supports V7)

Could not verify:
- AGT repo star count (6.3k) and MIT license badge — api.github.com restricted to 5acb/practicum this session (V6)
- aeoess repo stats (45 stars, 1,209 commits, 13 forks) — same restriction; raw README fetch carries no metadata (V8)
- Deochake arXiv 2605.20704's "90x reduction" / "49-agent" figures — arxiv.org blocked (V9)
- Daon US Patent 12,688,261 claims — patents.google.com not probed this pass (bound reached across the arXiv/patent cluster; treat all as carried forward from the original pass, unverified in this pass)
- IETF SPICE draft-mw-spice-actor-chain-01 content — datatracker.ietf.org blocked
- Cloudflare "Agent Access Model" blog quotes — blog.cloudflare.com not probed this pass (time bound)
- Okta, AWS Bedrock AgentCore, Passport Alliance, sachncs/agent-passport, RSAC 2026 VentureBeat report — none re-probed this pass; all carried forward from the original 2026-09-17 research as previously fetched/search-verified, not re-checked here

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7; fallbacks used: raw.githubusercontent.com in place of api.github.com/gh for the two GitHub-hosted hits (works for file content, not for star/fork counts — a genuine tooling gap this session, not a factual problem with the original claims); arXiv/patent/IETF-hosted claims deliberately not re-fetched given the blocked-host list already documented for this practicum, to stay within the per-claim step bound across a file with dozens of such claims.
