---
title: "Verification ledger — findings/2026-09-17-breadth/01-standards.md"
type: verification
tags: [verification, grounded-verify, standards]
aliases: ["01-standards"]
---
# Verification ledger — findings/2026-09-17-breadth/01-standards.md

Frame (Step 0)
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation (Read of exact draft text in
corpus/sources/ietf-wimse/; grep for date/adoption/scope fields not found in local text ->
evidence silent, not memory-checked).
Scope per VERIFY.md: WIMSE/IETF-draft claims in 01-standards.md checked against exact texts in
corpus/sources/ietf-wimse/ (draft-ietf-wimse-aims-00.md, -arch-08, -identifier-03,
-workload-creds-02, -http-signature-07, -mutual-tls-02, -workload-identity-practices-07,
-wpt-02). Non-WIMSE IETF/OAuth/OpenID/W3C claims in the same document have no matching file in
this corpus directory and are out of this pass's evaluator; they are listed under
Could-not-verify rather than silently passed.
Coverage:
  C1  row21 WIMSE-core: identifier is "the WG's central deliverable"
  C2  row21 WIMSE-core: WG "does not natively express a human-principal chain" because
      "charter explicitly excludes 'deployment chains' and personal identity"
  C3  row21 WIMSE-core: revocation "explicitly out of charter scope"
  C4  row22 AIMS: "adopted by WIMSE (successor to individual draft-klrc-aiagent-auth)", "dated
      2026-09-15"
  C5  row22 AIMS P1: "WIMSE/SPIFFE identifier + X.509-SVID/JWT-SVID/WIT-SVID, short-lived"
  C6  row22 AIMS P2: "explicitly composes OAuth delegated authorization + the
      identity-chaining draft for user->agent and agent->agent hops"
  C7  row22 AIMS P3: "mandates an audit-log entry per action naming agent id, delegated
      subject, resource, action, decision, timestamp, posture state"
  C8  row22 AIMS P4: revocation "via subscribing relying parties to OpenID Shared Signals
      Framework streams, which terminates local sessions/cached tokens on receipt; no numeric
      propagation-time guarantee"
  C9  row23 RATS: attester/evidence/verifier model "feeds 'posture assessment' step in
      WIMSE-AIMS"
  C10 row25 SPIFFE: "referenced normatively by WIMSE-AIMS"; "no native delegation-chain
      construct; WIMSE/AIMS layers that on top"
  C11 §(b).1: draft-ietf-wimse-aims-00 is "00-revision" and "brand new... 2026-09-15"
  C12 row21: "several active drafts, most recent revs June-Nov 2025" (arch/identifier/
      workload-creds/s2s-protocol)

---

### V1  (covers C1)
Claim:        "workload identifier + credential format is the WG's central deliverable"
Question:     What does the Workload Identifier draft's own abstract/introduction say the
              identifier is used for and how central it is to the WG's architecture?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-identifier-03.md
Observation:  "This document defines the Workload Identifier used by the Workload Identifier
              in Multi-System Environments (WIMSE) architecture {{?ARCH=I-D.ietf-wimse-arch}}."
              and "Agents MUST be uniquely identified in order to support authentication,
              authorization, auditing, and delegation." [draft-ietf-wimse-identifier-03.md:57,
              and draft-ietf-wimse-aims-00.md:220]
Draft implies:    identifier is the WG's central deliverable
Evidence implies: identifier is explicitly the naming layer the WIMSE architecture and AIMS
              both build authN/authZ/audit/delegation on
Agreement:    agree
Edit:         none

### V2  (covers C2)
Claim:        "charter explicitly excludes 'deployment chains' and personal identity, so it
              does not natively express a human-principal chain"
Question:     Where in the local WIMSE draft texts (arch/identifier) is a scope exclusion for
              deployment chains or personal/human identity stated?
Tool:         Grep -i "deployment chain|personal identity|out of scope|human" over
              draft-ietf-wimse-arch-08.md and draft-ietf-wimse-identifier-03.md
Observation:  Only two "out of scope" hits, neither about deployment chains or personal
              identity: "This secure mechanism is out of scope for this document."
              (draft-ietf-wimse-arch-08.md:121) and "Policy details and message-level
              authorization formats are out of scope for this architecture."
              (draft-ietf-wimse-arch-08.md:410). No occurrence of "deployment chain" or
              "personal identity" in either file.
Draft implies:    the WG charter states this exclusion in those words
Evidence implies: the local draft texts are silent on any such exclusion; the phrase
              "deployment chains" traces to the WG charter page
              (datatracker.ietf.org/wg/wimse/about/), which is not in this corpus and was a
              blocked host per BRIEF.md's network note
Agreement:    evidence silent (source document for this specific sub-claim is not in the
              checked corpus; cannot confirm or contradict from ietf-wimse/ text)
Edit:         none — flag for a follow-up fetch of the charter page once reachable, or cite
              corpus/sources/web/ if a charter snapshot exists there [checked: none does, per
              `ls corpus/sources/web/` at verification time]

### V3  (covers C3)
Claim:        "revocation is not discussed" / "[revocation] Silent" for the WIMSE core-draft
              set (row21)
Question:     Do the WIMSE core drafts (arch-08, identifier-03, workload-creds-02) contain any
              revocation, session-termination, or kill-signal discussion?
Tool:         Grep -i "revoc|terminat|kill" over draft-ietf-wimse-arch-08.md,
              draft-ietf-wimse-identifier-03.md, draft-ietf-wimse-workload-creds-02.md
Observation:  No matches for "revoc" or "kill" in any of the three files (grep returned empty
              for all three on those terms).
Draft implies:    row21's core WIMSE drafts do not discuss revocation
Evidence implies: same — confirmed absence of the term in all three checked files
Agreement:    agree
Edit:         none

### V4  (covers C4)
Claim:        "draft-ietf-wimse-aims-00... adopted by WIMSE (successor to individual
              draft-klrc-aiagent-auth), dated 2026-09-15"
Question:     What does the AIMS draft's own front matter say about its date and its
              predecessor document?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md lines 1-40; grep -i
              "klrc|aiagent-auth|predecessor" over the same file
Observation:  Front matter: "docname: draft-ietf-wimse-aims-latest ... workgroup: WIMSE ...
              date:" (the `date:` field is present but left blank in this corpus copy)
              [draft-ietf-wimse-aims-00.md:6-13]. Grep for "klrc"/"aiagent-auth" returned no
              matches anywhere in the file.
Draft implies:    aims-00 is dated 2026-09-15 and is the named successor to
              draft-klrc-aiagent-auth
Evidence implies: the docname/workgroup fields confirm it is a current WIMSE WG document (not
              an individual draft), which is consistent with "adopted by WIMSE", but the local
              text has no populated date and never names draft-klrc-aiagent-auth as a
              predecessor
Agreement:    partial — "adopted by WIMSE" agrees (docname prefix + workgroup field); the
              specific date "2026-09-15" and the predecessor-name detail are evidence silent
              (not present in this file; both likely came from the datatracker history page,
              a blocked host)
Edit:         Findings row22 status cell "adopted by WIMSE (successor to individual
              draft-klrc-aiagent-auth), dated **2026-09-15**" -> keep "adopted by WIMSE"
              (grounded via docname/workgroup); mark the predecessor name and exact date
              "[UNVERIFIED against local corpus — datatracker blocked]" rather than stating
              them as flat fact

### V5  (covers C5)
Claim:        AIMS P1 = "WIMSE/SPIFFE identifier + X.509-SVID/JWT-SVID/WIT-SVID, short-lived"
Question:     What credential formats does the AIMS draft itself list for agent identity, and
              does it describe them as short-lived?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md around line 233 and
              261
Observation:  "WIMSE defines two credential formats... the Workload Identity Token (WIT) and
              the transport-layer X.509 Workload Identity Certificate (WIC)... SPIFFE defines
              three credential formats: the X.509-SVID, WIT-SVID, and JWT-SVID... JWT-SVIDs are
              short-lived bearer credentials" (draft-ietf-wimse-aims-00.md:233); "The use of
              short-lived credentials provides a significant improvement in the risk profile"
              (draft-ietf-wimse-aims-00.md:261)
Draft implies:    AIMS uses a WIMSE/SPIFFE identifier with X.509-SVID/JWT-SVID/WIT-SVID,
              short-lived
Evidence implies: same, verbatim match on all three credential names and the short-lived
              framing
Agreement:    agree
Edit:         none

### V6  (covers C6)
Claim:        AIMS P2 = "explicitly composes OAuth delegated authorization + the
              identity-chaining draft for user->agent and agent->agent hops"
Question:     Which OAuth mechanisms does the AIMS draft cite for (a) a user delegating to an
              agent and (b) cross-domain/agent-to-agent authorization?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md sections "Leverage
              OAuth 2.0 as a Delegation Authorization Framework" and the identity-chaining
              paragraph (lines 302-343)
Observation:  "When a User delegates authorization to an Agent, the Authorization Code Grant
              as described in Section 4.1 of {{OAUTH-FRAMEWORK}} is the appropriate mechanism."
              (draft-ietf-wimse-aims-00.md:317); "an Agent SHOULD use OAuth Identity and
              Authorization Chaining Across Domains as defined in
              {{!OAUTH-ID-CHAIN=I-D.ietf-oauth-identity-chaining}}... The agent first exchanges
              its current access token or transaction token for a JWT authorization grant...
              and then presents that grant to obtain an access token for the target resource"
              (draft-ietf-wimse-aims-00.md:339); Resource servers "whether they are LLMs, Tools
              or Agents (in the Agent-to-Agent case)" (draft-ietf-wimse-aims-00.md:331)
Draft implies:    AIMS composes OAuth 2.0 delegated authZ (user->agent) with the
              identity-chaining draft (agent->agent / cross-domain)
Evidence implies: same, both mechanisms are named and mapped to those two hop types
              essentially verbatim
Agreement:    agree
Edit:         none

### V7  (covers C7)
Claim:        AIMS P3 = "mandates an audit-log entry per action naming agent id, delegated
              subject, resource, action, decision, timestamp, posture state"
Question:     What does the AIMS draft's audit-events list actually require, word for word?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md lines 389-399
Observation:  "deployments MUST produce durable audit logs covering authorization decisions
              and subsequent remediations... At a minimum, audit events MUST record: *
              authenticated agent identifier * delegated subject (user or system), when
              present * resource or tool being accessed * action requested and authorization
              decision * timestamp and transaction or request correlation identifier * posture
              assessment or risk state influencing the decision * remediation or revocation
              events and their cause" (draft-ietf-wimse-aims-00.md:389-399)
Draft implies:    per-action audit MUST include agent id, delegated subject, resource, action,
              decision, timestamp, posture state
Evidence implies: exact match, field for field (plus one extra required field the finding did
              not list: "remediation or revocation events and their cause")
Agreement:    agree
Edit:         optional addition, not a disagreement: could append "(and remediation/revocation
              cause)" to the row22 P3 cell for completeness — not required since no
              contradiction exists

### V8  (covers C8)
Claim:        AIMS P4 = revocation "via subscribing relying parties to OpenID Shared Signals
              Framework streams, which terminates local sessions/cached tokens on receipt; no
              numeric propagation-time guarantee"
Question:     What obligation, if any, does the AIMS draft place on timing when a
              relying party receives an SSF/CAEP signal, and is subscription mandatory or
              optional?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md line 387
Observation:  "Any participant... MAY subscribe to change notifications using eventing
              mechanisms such as the OpenID Shared Signals Framework {{SSF}} with either the
              Continuous Access Evaluation Profile {{CAEP}} or Risk Incident Sharing and
              Coordination {{RISC}}... Upon receipt of a relevant signal... the recipient
              SHOULD remediate by attenuating access, such as terminating local sessions,
              discarding cached tokens... Recipients of such signals MUST ensure that revoked
              or downgraded authorization is enforced without undue delay." (line 387)
Draft implies:    revocation propagation happens via SSF subscription (terminating sessions/
              discarding cached tokens) with no numeric time bound
Evidence implies: same — subscription is optional (MAY, not MUST), remediation action list
              matches ("terminating local sessions, discarding cached tokens"), and the only
              timing language is the qualitative "without undue delay" — no number anywhere in
              this paragraph or the file (grep for digits+"second"/"ms" near this section
              returned nothing)
Agreement:    agree
Edit:         none — optionally strengthen row22's P4 note to flag that subscription itself is
              framed as MAY (optional), not a mandatory revocation channel, which is an even
              weaker guarantee than the finding's phrasing implies; minimal-edit candidate:
              "revocation is via subscribing" -> "revocation is via *optionally* subscribing"

### V9  (covers C9)
Claim:        RATS "feeds 'posture assessment' step in WIMSE-AIMS"
Question:     Does the AIMS draft cite RATS (RFC 9334) or the attester/evidence/verifier model
              by name anywhere it discusses posture assessment?
Tool:         Grep -i "RATS|9334|attester|evidence|verifier" over
              draft-ietf-wimse-aims-00.md; Read the "posture assessment" passage at line 250
Observation:  Grep found no "RATS", "9334", "attester", or "verifier" (RATS sense) anywhere in
              the file. Line 250: "Deployed workload identity systems commonly perform some
              form of posture assessment as part of credential provisioning... a provisioning
              component gathers workload and execution context signals, verifies them
              according to local policy, and, if verification succeeds, issues short-lived
              credentials" — generic language, no RATS citation.
Draft implies:    RATS explicitly feeds AIMS's posture-assessment step
Evidence implies: AIMS has a posture-assessment concept but never cites RATS/RFC 9334 or the
              RATS attester/evidence/verifier terminology anywhere in the text checked
Agreement:    disagree (on the word "feeds" as a textual/citation claim) — the underlying
              conceptual similarity is real (both describe an attestation-like
              gather-verify-issue flow) but this is an analytical link the review is drawing,
              not something AIMS states
Edit:         findings/01-standards.md row23 P1 cell: "feeds 'posture assessment' step in
              WIMSE-AIMS" -> "conceptually adjacent to WIMSE-AIMS's 'posture assessment' step
              (AIMS does not cite RATS/RFC 9334 by name)"

### V10  (covers C10)
Claim:        SPIFFE "referenced normatively by WIMSE-AIMS"; "no native delegation-chain
              construct; WIMSE/AIMS layers that on top"
Question:     How does the AIMS draft's normative-references block and body text treat SPIFFE?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md lines 105-115, 183,
              233
Observation:  "SPIFFE-X509-SVID: ... target: https://github.com/spiffe/spiffe/...
              SPIFFE-JWT-SVID: ... SPIFFE-WIT-SVID: ..." listed under the references block
              (lines 105-115); "This document describes how AI Agents should leverage existing
              standards defined by SPIFFE {{SPIFFE}}, WIMSE, OAuth and OpenID SSF {{SSF}}."
              (line 183); credential-format paragraph at line 233 uses SPIFFE's three SVID
              types as the credential vocabulary, with delegation handled separately via the
              OAuth/identity-chaining sections (302-343), not via any SPIFFE-native construct.
Draft implies:    SPIFFE is referenced normatively for identity/credentials; delegation is a
              layer AIMS adds on top via OAuth, not something SPIFFE itself defines
Evidence implies: same
Agreement:    agree
Edit:         none

### V11  (covers C11)
Claim:        AIMS is "00-revision" and "brand new... 2026-09-15"
Question:     What revision number does the file name / docname carry, and is a date visible
              anywhere in this corpus copy of the draft?
Tool:         Bash filename check (`draft-ietf-wimse-aims-00.md`) and grep -n "date" over the
              file
Observation:  Filename and internal docname both resolve to revision -00
              (`draft-ietf-wimse-aims-00.md`; front matter `docname: draft-ietf-wimse-aims-latest`
              with no `-NN` suffix shown, but the corpus filename itself is the -00 revision
              per corpus/README.md's "one file per exact revision" convention). `grep -n
              -i "date"` shows only the empty `date:` front-matter field (line 9) and two
              unrelated `date: 2026` occurrences inside informative-reference metadata for
              other documents (lines 74, 122), not the draft's own publication date.
Draft implies:    revision -00, dated 2026-09-15
Evidence implies: revision -00 confirmed (filename/corpus convention); the 2026-09-15
              publication date is not present anywhere in the file's own text
Agreement:    partial — revision number agrees; the specific date is evidence silent from this
              file (same gap as V4)
Edit:         none beyond V4's proposed edit (they cover the same underlying date claim)

### V12  (covers C12)
Claim:        WIMSE core drafts (arch, identifier, workload-creds, s2s-protocol) have "most
              recent revs June-Nov 2025"
Question:     Do the local copies of these drafts carry any populated date field, and what
              revision numbers do they show?
Tool:         Grep -n -i "^date" over draft-ietf-wimse-arch-08.md,
              draft-ietf-wimse-identifier-03.md, draft-ietf-wimse-workload-creds-02.md; note
              "s2s-protocol" file absence
Observation:  All three files show an empty `date:` front-matter field (or no date field for
              arch-08); revision suffixes are -08, -03, -02 respectively per filename. A
              separate grep of draft-ietf-wimse-arch-08.md found the WG previously named a
              distinct document `I-D.ietf-wimse-s2s-protocol` (cited at
              draft-ietf-wimse-arch-08.md:107,111,481-482) that is not itself present as a file
              in corpus/sources/ietf-wimse/ (only wpt-02, http-signature-07, mutual-tls-02 are
              present, which appear to be that protocol's split/renamed successors).
Draft implies:    these four named drafts are current, with revisions dated June-Nov 2025
Evidence implies: revision numbers are confirmed by filename only; no date field is populated
              in any of the three checked files, and "s2s-protocol" is not a file in this
              corpus (it survives only as a cross-reference inside arch-08) — so "s2s-protocol"
              as a standalone, currently-active row21 citation cannot be confirmed to still
              exist as such
Agreement:    partial — revision numbers plausible/consistent; "most recent revs June-Nov
              2025" is evidence silent (no date in local text); "s2s-protocol" identification
              is stale/imprecise since no such file exists in the corpus (it appears
              superseded by wpt/http-signature/mutual-tls)
Edit:         findings/01-standards.md row21 "Body" cell: "(arch, identifier, workload-creds,
              s2s-protocol)" -> "(arch, identifier, workload-creds, and s2s-protocol's
              apparent successors wpt/http-signature/mutual-tls)" — smallest span that avoids
              citing a draft name not resolvable in the corpus

---

## Attribution report

- [draft-ietf-wimse-aims-00.md:389-399] AIMS's exact MUST-record audit-event list — supports
  V7, and the field-by-field basis for row22's P3 cell.
- [draft-ietf-wimse-aims-00.md:387] AIMS's SSF/CAEP remediation paragraph, "MAY subscribe...
  SHOULD remediate... without undue delay" — supports V8, the P4 "no numeric bound" finding.
  Note: this is the AIMS draft's own text, not a review of the SSF spec itself; SSF's own
  "bilateral SLA" language (cited elsewhere in 01-standards.md) is a separate document not in
  this corpus and was not re-checked here.
- [draft-ietf-wimse-aims-00.md:302-343] OAuth delegation + identity-chaining composition
  section — supports V6.
- [draft-ietf-wimse-aims-00.md:233] SPIFFE/WIMSE credential-format paragraph — supports V5,
  V10.
- [draft-ietf-wimse-arch-08.md:107,111,481-482] cross-references to `I-D.ietf-wimse-s2s-protocol`
  as a document distinct from the files present in this corpus — supports V12's staleness flag.

## Could not verify (out of this pass's scope or bounds hit)

- C2 (WG charter's "deployment chains"/personal-identity exclusion): the WG charter itself
  (datatracker.ietf.org/wg/wimse/about/) is not in corpus/sources/ietf-wimse/ and that host is
  blocked per BRIEF.md; no snapshot found under corpus/sources/web/ either. [UNVERIFIED]
- Exact publication dates for aims-00 (2026-09-15) and for arch/identifier/workload-creds
  ("June-Nov 2025"): every local file's `date:` front-matter field is blank in this corpus's
  markdown conversion. [UNVERIFIED against local corpus]
- The "successor to individual draft-klrc-aiagent-auth" detail: not named anywhere in
  draft-ietf-wimse-aims-00.md. [UNVERIFIED against local corpus]
- All non-WIMSE IETF/OAuth/OpenID/W3C claims in 01-standards.md (identity-chaining draft-17,
  Transaction Tokens draft-11, RFC 8693, RFC 9449 DPoP, RFC 8707, client-id-metadata draft-02,
  SSF/CAEP final-spec text, AuthZEN, VC 2.0, DID Core, KYA-OS, CSA papers, ANS, MCP EMA, A2A,
  AP2, AGNTCY, ACP, ODIS): none of these documents' texts are present in
  corpus/sources/ietf-wimse/, which VERIFY.md scopes this pass to. They are out of this ledger,
  not silently passed — a separate verification pass would need corpus/sources/web/ snapshots
  or a reachable host for each.

Bounds hit: verification iterations 1/2 (no disagreement required a second pass except the
edits proposed above, which are minimal-span and do not need re-verification); trials 1/3;
per-claim grounded steps stayed under the 7-step cap for all 12 claims (1-3 tool calls each);
fallbacks used: none (all claims resolved to agree/disagree/partial/silent from direct file
reads, no WebSearch needed for the WIMSE-scoped claims).

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/01-standards.md:22 (AIMS row, Status+date cell) | "adopted by WIMSE (successor to individual draft-klrc-aiagent-auth), dated **2026-09-15**" | "adopted by WIMSE (docname/workgroup confirm WG status); predecessor name and exact date **[UNVERIFIED against local corpus — datatracker blocked]**" | V4, V11 |
| findings/2026-09-17-breadth/01-standards.md:22 (AIMS row, P4 cell) | "revocation is via subscribing relying parties to **OpenID Shared Signals Framework** streams" | "revocation is via *optionally* subscribing (SSF text says MAY, not MUST) relying parties to **OpenID Shared Signals Framework** streams" | V8 |
| findings/2026-09-17-breadth/01-standards.md:23 (RATS row, P1 cell) | "feeds 'posture assessment' step in WIMSE-AIMS" | "conceptually adjacent to WIMSE-AIMS's 'posture assessment' step (AIMS's text does not cite RATS/RFC 9334 by name)" | V9 |
| findings/2026-09-17-breadth/01-standards.md:21 (WIMSE-core row, Body cell) | "(arch, identifier, workload-creds, s2s-protocol)" | "(arch, identifier, workload-creds, and s2s-protocol's apparent successors wpt/http-signature/mutual-tls)" | V12 |
| findings/2026-09-17-breadth/01-standards.md:21 (WIMSE-core row, P2 cell) | "charter explicitly excludes 'deployment chains' and personal identity" | same, but append "**[not found in local WIMSE draft texts — charter page not in corpus, host blocked]**" | V2 |

## Summary

Claims checked: 12 (C1-C12, all WIMSE/IETF-draft claims from 01-standards.md that have a
corresponding file in corpus/sources/ietf-wimse/, per VERIFY.md's scoping instruction).
Agree: 6 (C1, C3, C5, C6, C7, C10). Disagree: 1 (C9 — "feeds" overstates an uncited link).
Partial (part agrees, part evidence-silent within the same claim): 4 (C4, C8's optional-nuance,
C11, C12). Evidence silent / unverified against local corpus: 1 standalone (C2), plus the date
sub-parts of C4/C11/C12. Unverified/out-of-scope: all non-WIMSE claims in the document (listed
above), not counted against the 12.

Top 5 issues by impact on the project:
1. **C8 (highest impact)**: AIMS's own text says relying parties "MAY subscribe" to SSF/CAEP —
   subscription is optional, not a mandated channel — and its only timing language is "without
   undue delay," confirming (more strongly than the finding states) that no IETF WIMSE text
   gives a numeric revocation bound. This directly grounds the practicum's core P4 gap claim,
   so it is worth strengthening rather than just flagging.
2. **C9**: the RATS-to-AIMS "feeds posture assessment" link is the review's own inference, not
   a citation in the draft — AIMS never names RATS or RFC 9334. If the M1 writeup repeats this
   as a sourced fact rather than an analytical link, it would overstate the evidence.
3. **C4/C11 (date claims)**: the single most load-bearing "freshness" claim in the whole
   document — "draft-ietf-wimse-aims-00... dated 2026-09-15, two days before this review" —
   cannot be confirmed from the local corpus copy at all (the `date:` field is blank). The
   claim may well be correct (it likely came from the datatracker page before that host was
   blocked), but as written it reads as grounded-in-corpus when it is not.
4. **C12**: "s2s-protocol" is cited as one of four current WIMSE core drafts, but no such file
   exists in this corpus; arch-08 references it only as an external, seemingly superseded
   document. Citing it by that name risks pointing M1/M2 readers at a dead draft name.
5. **C2**: the "charter explicitly excludes deployment chains and personal identity" claim,
   which is the stated basis for scoring WIMSE's P2 as "Partial," has no support in any of the
   three core WIMSE draft texts checked. It may be accurate (charter text is a different
   document, on a blocked host) but should not be treated as text-verified until the charter
   itself is read.

Could-not-verify list and bounds hit are given above the summary; JSONL companion at
corpus/verification/01-standards.jsonl (one line per C1-C12).
