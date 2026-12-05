---
title: "Verification ledger (round 2, independent) — findings/2026-09-24-wimse-mapping.md"
date: 2026-09-24
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["2026-09-24-wimse-mapping"]
---
# Verification ledger (round 2, independent) — findings/2026-09-24-wimse-mapping.md

Frame (Step 0)
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against a fresh tool observation — Read of the exact
`corpus/sources/ietf-wimse/*.txt` / `corpus/sources/ietf-related/*.txt` line(s) cited (files
split on `\n` only, never `.splitlines()`, per the form-feed warning), plus targeted
full-text `grep` for absence claims. This is an INDEPENDENT pass (CoVe factoring): the
artifact's own §8 ledger was not trusted and every claim below was re-derived from source,
not copied from the artifact's self-report.
Scope: master matrix (24 rows), §3 per-property analysis (P1–P4), the §1/§4 "no document
combines…" absence claims, and the §5 corrections table. Given the volume (24 documents, ~60
distinct quotes), priority followed the brief: load-bearing quotes and numeric/absence claims
were checked first and most densely; routine "cite" recommendations and non-checkable framing
prose were sampled rather than exhaustively walked.

Coverage (claims actually checked; see ledger below for full list):
  C1  arch-08:631 AI-to-AI delegation-chain risk quote (verbatim + no mechanism)
  C2  arch-08:567 audit-trace MUST quote
  C3  arch-08:587 tamper-evident SHOULD quote
  C4  identifier-03:226 "not, by itself, verifiable" quote
  C5  workload-creds-02:435 WIT-not-revocable-on-demand quote
  C6  aims-00:387 MAY-subscribe / MUST-enforce quote
  C7  aims-00:339 cross-domain composition-by-reference (no native chain construct)
  C8  aims-00:391-399 seven-field audit minimum
  C9  aims-00:407 "out of scope for this framework" citation
  C10 aims-00:283-291 WPT/HTTP-sig quote
  C11 aims-00:324 "Agents Accessed by Systems or Other Agents" heading
  C12 mutual-tls-02:118 "represents the peer workload, an intermediary, or another delegated
      entity" quote
  C13 workload-identity-practices-07:940 no-status-query admission
  C14 workload-creds-02:193 MUST-NOT-overload-WIT quote
  C15 asor:342-364 5-part subsumption rule (verbatim + rule count)
  C16 asor:509-515 unbounded revoked-not-synced-window quote
  C17 atakora:536-556 6-rule attenuation discipline (verbatim + rule count)
  C18 atakora:285-287 generic Principal Identifier quote
  C19 atakora:874-887 SCITT-deferred / hash-commitment-not-signature quote
  C20 atakora:974-976 "no capability revocation" quote
  C21 sweeney:834,836 1s/5s revocation SLA quote
  C22 sweeney:485,770-779 attenuation + prf-receipt quote
  C23 sweeney:813-819 DS-as-mandatory-proxy characterization
  C24 gilda:991-995 "requires neither" quote
  C25 gilda:959-963 withheld-row detection-gap quote
  C26 munoz-scitt:474-476 linked-chain quote
  C27 munoz-scitt:509-514 signed-checkpoint quote
  C28 munoz-scitt:1073-1086 RFC3161 multi-TSA witnessing quote
  C29 munoz-scitt:1388-1391 "implemented" self-disclosure quote
  C30 munoz-scitt:792-795 "No COSE_Sign1 envelope is emitted today" quote
  C31 munoz-scitt:1671-1674 open-Receipt-format quote
  C32 munoz-scitt:665-667 MUST-NOT-shortcut quote
  C33 munoz-scitt:35-37 "not a delegation or policy protocol" quote
  C34 munoz-scitt:980-981 linked-chain-vs-Merkle trade-off quote
  C35 munoz-scitt:1210-1243 issuer-enforced-attenuation section
  C36 winmagic:798-802,984-993 CAEP-deferral quote
  C37 winmagke:806-814 "does not... tear down a connection" quote
  C38 winmagic:623-626 no-numeric-bound / 1232-line-file claim
  C39 reece:xml:123 attenuation-definition quote
  C40 reece:xml:381-384 R10 single-use quote
  C41 reece:xml:452-455 R3/R7 tension quote
  C42 reece:xml:43 "does not specify a solution" quote
  C43 reece:xml EMILIA/OASNT R10 dual-implementer-failure claim
  C44 jackson-01:239-303 four verifier MUST rules (verbatim, all four)
  C45 jackson-01:314-323 key-bootstrapping open-issue quote
  C46 jackson-01:260-266 GAL-39 quote
  C47 schwenkschuster §6.1 "Discovery Is Not Trust" heading exists
  C48 seymour k(T_k) traceability term + 952-line-file claim
  C49 jiang word-diff-identical claim (as reported by the underlying per-doc assessment)
  C50 §1/§4 "no document combines P2+P3+P4" / "no cross-reference describes a combination"
      absence claim — full-corpus grep for citation network among asor/atakora/sweeney/munoz
  C51 §5 corrections-table entries (spot-checked against corpus/verification/01-standards.md
      and 2026-09-10-agent-passport-docs.md, the two ledgers the corrections table cites)
  C52 arch-08.md line-count (703) and winmagic.txt (1232) / seymour.txt (952) line-count claims

---

### V1  (covers C1)
Claim:        "A further consideration arises when AI agents interact with other AI agents...
              Without such controls, there is a risk that a chain of AI-to-AI interactions
              could unintentionally extend authority far beyond what was originally granted."
              (`corpus/sources/ietf-wimse/draft-ietf-wimse-arch-08.md:631`)
Question:     What does line 631 of the arch-08 markdown text actually say?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-arch-08.md, lines 625-635
Observation:  "A further consideration arises when AI agents interact with other AI agents. In
              these cases, each agent may act both as a delegated workload and as a
              delegator, creating multi-hop delegation chains. To avoid ambiguity, each hop in
              the chain MUST explicitly scope and re-bind the security context so that
              downstream services can reliably evaluate provenance and authorization
              boundaries. Without such controls, there is a risk that a chain of AI-to-AI
              interactions could unintentionally extend authority far beyond what was
              originally granted." [draft-ietf-wimse-arch-08.md:631]
Draft implies:    quote is verbatim at :631, and no chain data structure/attenuation
                  rule/depth bound accompanies it
Evidence implies: same
Agreement:    agree
Edit:         none

### V2  (covers C2, C3)
Claim:        arch-08:567 MUST audit-trace and :587 SHOULD tamper-evidence quotes
Question:     Do lines 567 and 587 read as cited, with no accompanying mechanism?
Tool:         Read same file, lines 565-569 and 585-589
Observation:  L567: "Each authenticated request MUST leave a verifiable and inspectable trace
              regardless of authentication and authorization decision." L587: "WIMSE systems
              SHOULD ensure audit logs are tamper-evident and securely stored." No hash-chain/
              checkpoint/witness language within ±20 lines of either.
Draft implies:    verbatim match, no mechanism
Evidence implies: same
Agreement:    agree
Edit:         none

### V3  (covers C4)
Claim:        identifier-03:226 "It is not, by itself, verifiable"
Question:     Does line 226 read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-identifier-03.md:224-228
Observation:  "A Workload Identifier is intended to be used as a stable identifier for a
              workload identity. It is not, by itself, verifiable; instead, it can be carried
              in cryptographic credentials..." [:226]
Agreement:    agree
Edit:         none

### V4  (covers C5)
Claim:        workload-creds-02:435 WIT "not generally revocable on demand"
Question:     Does line 435 read as cited, with "hour-scale" as the recommended lifetime?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-workload-creds-02.md:433-437
Observation:  "Because JWT-based credentials such as the WIT are not generally revocable on
              demand, a short expiration is the primary mitigation... WITs SHOULD therefore be
              short-lived, typically on the order of hours..." [:435]
Agreement:    agree
Edit:         none

### V5  (covers C6)
Claim:        aims-00:387 subscription is MAY, enforcement is MUST "without undue delay"
Question:     Does line 387 support both halves of this claim?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:385-389
Observation:  "...MAY subscribe to change notifications using eventing mechanisms such as the
              OpenID Shared Signals Framework {{SSF}}... Recipients of such signals MUST
              ensure that revoked or downgraded authorization is enforced without undue
              delay." [:387]
Agreement:    agree
Edit:         none

### V6  (covers C7)
Claim:        AIMS "defers multi-hop/cross-domain composition entirely to
              draft-ietf-oauth-identity-chaining" with "no depth bound or attenuation rule of
              its own" (`:339`)
Question:     What does the Cross Domain Access section (line 339) actually specify about
              chain depth or attenuation?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:337-341
Observation:  "...an Agent SHOULD use OAuth Identity and Authorization Chaining Across
              Domains as defined in {{!OAUTH-ID-CHAIN=I-D.ietf-oauth-identity-chaining}}...
              to obtain an access token..." No depth-bound or narrowing-rule language anywhere
              in the paragraph.
Agreement:    agree
Edit:         none

### V7  (covers C8)
Claim:        AIMS mandates a 7-field audit minimum, "no serialization format" specified
Question:     Does :391-399 list exactly the seven fields cited, and is a serialization
              format specified nearby?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:389-400
Observation:  "At a minimum, audit events MUST record: * authenticated agent identifier *
              delegated subject (user or system), when present * resource or tool being
              accessed * action requested and authorization decision * timestamp and
              transaction or request correlation identifier * posture assessment or risk
              state influencing the decision * remediation or revocation events and their
              cause" [:391-399] — seven bullets, matches exactly; no serialization/schema
              language present.
Agreement:    agree
Edit:         none

### V8  (covers C9) — DISAGREE (citation-line error)
Claim:        "its Policy section puts document format 'out of scope for this framework'
              (`:407`)" (mapping.md:105)
Question:     At what line does the quoted phrase "out of scope for this framework" actually
              occur in draft-ietf-wimse-aims-00.md?
Tool:         grep -n "out of scope for this framework"
              corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md
Observation:  "410:Because these parameters are highly deployment and risk-model-specific...
              the policy model and document format are out of scope for this framework and
              are not recommended as a target for standardization within this
              specification..." — match is at line 410, not 407. Line 407 is the section
              heading "# Agent Authentication and Authorization Policy
              {#agent_auhtentication_and_authorization_policy}", which does not contain the
              quoted phrase.
Draft implies:    quote is at :407
Evidence implies: quote is at :410
Agreement:    disagree
Edit:         mapping.md:105 — change `` `:407` `` to `` `:410` ``

### V9  (covers C10, C11)
Claim:        WPT/HTTP-sig characterization (:283-291) and "Agents Accessed by Systems or
              Other Agents" heading (:324)
Question:     Do these sections exist and read as characterized?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:281-293, 322-326
Observation:  Confirmed verbatim — WPT described as "protocol-independent, application-layer
              mechanism for proving possession"; HTTP Message Signatures described as built
              on RFC 9421; heading "### Agents Accessed by Systems or Other Agents" present at
              :324, text: "Agents themselves can act in the role of an OAuth protected
              resource and be invoked by a System..."
Agreement:    agree
Edit:         none

### V10  (covers C12)
Claim:        mutual-tls:118 "represents the peer workload, an intermediary, or another
              delegated entity"
Question:     Does line 118 contain this phrase, in the context claimed (single mention,
              no mechanism)?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-mutual-tls-02.md:116-120
Observation:  "...the authenticated certificate represents the peer workload, an
              intermediary, or another delegated entity." [:118] — confirmed, single mention,
              followed only by a SHOULD to add an application-layer mechanism, no delegation
              chain construct.
Agreement:    agree
Edit:         none

### V11  (covers C13)
Claim:        workload-identity-practices-07:940 no-status-query admission
Question:     Does line 940 read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-workload-identity-practices-07.md:938-943
Observation:  "...Without a status query mechanism, relying parties have no way to detect that
              an instance has been removed. How these credentials are invalidated and the
              status is queried varies and is not in scope of this document." [:940-942]
Agreement:    agree
Edit:         none

### V12  (covers C14)
Claim:        workload-creds-02:193 "MUST NOT be encoded as a second workload identifier"
Question:     Does line 193 read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-workload-creds-02.md:191-195
Observation:  "Additional correlation for logging or operations MUST NOT be encoded as a
              second workload identifier in the same WIT or WIC." [:193]
Agreement:    agree
Edit:         none

### V13  (covers C15)
Claim:        asor's 5-part subsumption rule (scope coverage, per-constraint tightening,
              constraint non-absence, expiry <=, depth <=), quoted "Attenuation is the
              construction of C as the greatest lower bound (meet) of P and a request R …
              Because the meet can only narrow, C ≤ P holds by construction for every R."
Question:     Does §4.3 (lines 342-364) list exactly five numbered conditions matching this
              description, and does the quoted sentence appear verbatim (modulo `<=` -> `≤`
              normalization)?
Tool:         Read corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:340-366
Observation:  Five numbered items present, matching exactly: (1) scope coverage, (2)
              per-constraint subset ("a corresponding constraint is present in C whose
              admissible set is a subset of P's"), (3) "a constraint present in P MUST NOT be
              absent in C (absence means unbounded, which is not a subset)", (4) "C.exp <=
              P.exp (monotonic expiry)", (5) "C.del_max_depth <= P.del_max_depth." Closing
              sentence: "Attenuation is the construction of C as the greatest lower bound
              (meet) of P and a request R under these rules. Because the meet can only
              narrow, C <= P holds by construction for every R." [:362-364]
Agreement:    agree
Edit:         none

### V14  (covers C16)
Claim:        asor §9.5 unbounded revoked-not-synced window, no number given
Question:     Does :509-515 read as cited and does it state or imply a numeric bound?
Tool:         Read corpus/sources/ietf-wimse/draft-asor-wimse-agent-delegation-chain-01.txt:507-517
Observation:  "Offline verification means an enforcement point may honor a token that has been
              revoked but whose status-list update it has not yet fetched. Deployments trade
              this window against TTL... This is the standard status-list trade-off and MUST
              be documented for each deployment." — no number given anywhere in the passage.
Agreement:    agree
Edit:         none

### V15  (covers C17, C18)
Claim:        atakora's 6-rule attenuation discipline (issuer continuity, action equality,
              resource narrowing, expiry narrowing, depth decrement, caveat accumulation) and
              generic "Principal Identifier" definition (":285-287")
Question:     Does §4.2 list exactly six MUST-level rules matching this description, and does
              the Terminology section define Principal as generic (not human-specific)?
Tool:         Read corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:534-558, 283-289
Observation:  Six numbered rules present verbatim: (1) "Issuer continuity: C.issuer ==
              P.holder", (2) "Action equality: C.action == P.action. Action broadening or
              substitution is not permitted", (3) "Resource narrowing: C.resource ==
              P.resource, or C.resource begins with P.resource + '/'", (4) "Expiry narrowing:
              C.expires_at <= P.expires_at", (5) "Depth decrement: ... C.max_delegation_depth
              <= P.max_delegation_depth - 1", (6) "Caveat accumulation: every caveat present
              in P.caveats MUST be present in C.caveats (caveats may be added, never
              dropped)". Terminology: "Principal: An entity that can hold keys and appear as
              an issuer, holder, sender, or recipient: a user, agent, runtime, tool,
              workspace, or broker." [:285-287]
Agreement:    agree
Edit:         none

### V16  (covers C19, C20)
Claim:        atakora Trust Model deferring SCITT anchoring ("out of scope for this version",
              :874-887) and Security Considerations stating "no capability revocation"
              (:974-976)
Question:     Do these two passages read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-atakora-wimse-sadp-delegation-01.txt:872-889, 972-978
Observation:  ":874-887" — "Audit records are hash commitments, not signatures... anchoring
              full lineages to an external transparency log in the style of SCITT [RFC9943]
              ... are the intended hardening path and are out of scope for this version."
              ":974-976" — "Revocation. This version has no capability revocation; expiry is
              the only lifetime bound."
Agreement:    agree
Edit:         none

### V17  (covers C21) — HIGH-STAKES, GROUNDED
Claim:        "draft-sweeney-wimse-credential-delegation-00 states a MUST-level SLA —
              invalidate the named token within 1 second, cascade revocation to the entire
              descendant subtree within 5 seconds" (`:834,836`)
Question:     Do lines 834 and 836 contain this SLA, and is it MUST-level (§7 preamble)?
Tool:         Read corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:828-840
Observation:  "7. Revocation. When a Subject revokes a delegation (root or any subtree node),
              the DS MUST: 1. Invalidate the specified DT within *1 second* 2. Cascade
              revocation to all descendant DTs within *5 seconds*" [:829-836]
Agreement:    agree — this is the single most load-bearing numeric claim in the whole
              synthesis (it overturns Revision 1's "no document has a numeric bound"), and it
              checks out exactly as cited.
Edit:         none

### V18  (covers C22, C23)
Claim:        sweeney's strict-subset attenuation (:485) + prf-receipt anti-splicing fix
              (:770-779); DS as "mandatory intermediary in the call path for most resource
              servers" (:813-819)
Question:     Do these passages support the characterization?
Tool:         Read corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:483-487, 768-781, 811-821
Observation:  ":485" — "An attenuated Capability MUST be a strict subset of its parent.
              Authority can only narrow at each delegation hop; it can never widen." ":770-779"
              — "To address the delegation chain splicing vulnerability in Sections 2.1-2.2 of
              [RFC8693], each delegation hop MUST produce a signed delegation receipt...
              included in the child DT as the prf claim." ":813-819" (§6.2 "Proxy Semantics")
              — "For resource servers that accept standard OAuth Bearer tokens: the DS acts as
              a reverse proxy, performing the actual API call..."; §6.3 is titled "Native
              Resource Server Support (Future)", implying the proxy path is the only
              currently-specified one.
Draft implies:    DS is mandatory for essentially all currently-specified resource-server
                  integrations ("most")
Evidence implies: DS-as-proxy is the only mechanism specified for standard-Bearer-token
                  resource servers; native support is explicitly future work, which supports
                  "most" as a defensible present-tense characterization
Agreement:    agree (reasonable synthesis of an explicit "(Future)" section heading)
Edit:         none

### V19  (covers C24, C25)
Claim:        gilda "requires neither" a timestamp nor a log (:991-995); cannot detect a
              withheld row (:959-963)
Question:     Do these passages read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-gilda-wimse-agent-audit-record-00.txt:989-997, 957-965
Observation:  ":991-995" — "A signature over canonical bytes detects an editor who cannot
              sign. A trusted timestamp [RFC3161] adds an assertion about when the bytes
              existed, and an append-only log [RFC6962][RFC9162] adds an assertion that they
              were published. This document requires neither, and a deployment MAY carry a
              record under this format in such a log." ":959-963" — "A record can omit a
              remediation event, or a claimed access that the observer saw, and no function of
              a Statement detects a row that was never written."
Agreement:    agree
Edit:         none

### V20  (covers C26-C35) — HIGH-STAKES, GROUNDED (the P3 "strongest precedent" cluster)
Claim:        munoz-scitt-permit-profile-01 implements a per-scope linked hash chain
              (:474-476), signed checkpoints (:509-514), RFC 3161 multi-TSA witnessing
              (:1073-1086), and self-discloses all three as implemented (:1388-1391); but no
              COSE_Sign1 envelope yet (:792-795), Receipt format open (:1671-1674); MUST-NOT-
              shortcut rule (:665-667); "not a delegation or policy protocol" (:35-37);
              linked-list-not-Merkle trade-off (:980-981); issuer-enforced attenuation
              (:1210-1243)
Question:     Do all nine cited spans read as characterized?
Tool:         Read corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt at each
              cited line range (9 separate reads, 472-478, 507-516, 1071-1088, 1386-1393,
              790-797, 1669-1676, 663-669, 33-39, 978-983, 1208-1245)
Observation:  All nine spans confirmed verbatim, including: "The Transparency Service
              maintains a per-scope hash chain where each entry's record_hash incorporates the
              previous entry's record_hash, providing append-only tamper-evidence." [:474-476];
              "No COSE_Sign1 envelope is emitted today" [:792]; "The per-scope linked chain...
              composite signed checkpoints, RFC 3161 multi-TSA anchoring, external checkpoint
              publication, and a separate integrity-digest layer over entry payloads are
              implemented." [:1388-1391]; "If the available evidence is insufficient to make
              this determination, the Verifier MUST NOT report successful Authority
              Attenuation." [:665-667]; "this profile specifies the evidence a Verifier needs
              to make that determination, not a delegation or policy protocol." [:35-37].
Agreement:    agree (all nine) — this is the strongest and most carefully-cited cluster in the
              document; every quote checked exactly.
Edit:         none

### V21  (covers C36, C37, C38)
Claim:        winmagic's CAEP-deferral quote (:798-802,984-993), "does not, by itself, tear
              down a connection that is already open" (:806-814), and "no numeric latency
              figure appears anywhere in its 1232-line text" (:623-626)
Question:     Do these passages read as cited, and is the file exactly 1232 lines?
Tool:         Read corpus/sources/ietf-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.txt
              at cited spans; wc -l on the file
Observation:  ":798-802" — "...enforcement does not depend on credential expiry and is
              delivered out of band, for example by a continuous-evaluation signal such as
              CAEP or an equivalent deployment-specific mechanism." ":806-809" — "It does not,
              by itself, tear down a connection that is already open, because an established
              connection does not re-exercise the binding key while it runs." `wc -l` = 1232.
Agreement:    agree
Edit:         none

### V22  (covers C39-C43)
Claim:        reece's attenuation-definition quote (:123), R10 single-use quote (:381-384),
              R3/R7 tension quote (:452-455), "does not specify a solution" (:43), and the
              EMILIA/OASNT dual-implementer R10-failure claim
Question:     Do these five passages read as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.xml at
              each cited line; grep for EMILIA/OASNT and read the Implementation Status section
Observation:  All confirmed verbatim, including the implementation-status paragraph: "EMILIA...
              remains conditional/partial on carrying the human-authorization designation
              monotonically through the WIMSE/OAuth delegation chain..." and "OASNT... In-chain
              designation carriage NOT MET and not currently attempted... Two independent
              implementations of different architectures stopping at the same clause suggests
              the gap lies in what current host formats can express..."
Agreement:    agree
Edit:         none

### V23  (covers C44, C45, C46)
Claim:        jackson-01's four verifier MUST rules (process every entry, fail closed per
              path, consumption keyed to frozen call, role-separated keys), key-bootstrapping
              open issue (:314-323), and GAL-39 pull-recompute rule (:260-266)
Question:     Do §§4.1-4.4 contain exactly these four rules, and do the other two spans read
              as cited?
Tool:         Read corpus/sources/ietf-wimse/draft-jackson-wimse-evaluation-01.txt:239-305, 312-325
Observation:  §4.1 "Process Every Entry or Reject" (MUST process/reject), §4.2 "Fail Closed Per
              Path" (MUST evaluate each path independently), §4.3 "Consumption Keyed to the
              Frozen Call" (MUST be consumed only by release/rejection of the frozen call),
              §4.4 "Verify Records Under Role-Separated Keys" (MUST select acceptable keys from
              record type, MUST refuse the other role's key) — all four present and MUST-level,
              matching exactly. GAL-39 quote confirmed at :260-266. Key-bootstrapping open issue
              confirmed at :314-323 ("Open issue: the mechanism by which the verifier obtains
              the sending boundary's issuer key is not specified in this document.").
Agreement:    agree
Edit:         none

### V24  (covers C47, C48)
Claim:        schwenkschuster's "Discovery Is Not Trust" §6.1 heading exists; seymour's k(T_k)
              term and 952-line file count
Question:     Does §6.1 exist with that exact title, does k(T_k) appear as a defined term, and
              is the seymour .txt exactly 952 lines?
Tool:         grep for the heading; grep for k(T; wc -l
Observation:  "470:6.1.  Discovery Is Not Trust" confirmed. "k(T_k): the Boarding Pass at T_k
              carries a valid reference to K..." [:472] confirmed, and the term recurs in the
              aggregate cost formula "F_chain(T_k) = t(T_k) * b(T_k) * h(T_k) * a(T_k) * k(T_k)"
              [:522]. `wc -l` = 952.
Agreement:    agree
Edit:         none

### V25  (covers C49) — NOT INDEPENDENTLY RE-VERIFIED, flagged
Claim:        "the one editor's-copy source (jiang) was diffed word-for-word against the
              official .txt and confirmed textually identical"
Question:     Does the underlying per-document assessment actually perform and report this
              diff, with a stated method and result?
Tool:         Read findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md:72
Observation:  "...a scripted word-level diff (difflib.SequenceMatcher) over the normalised text
              gives a similarity ratio of 0.84 with zero surviving substantive diffs — every
              remaining diff op is pagination furniture, cross-reference bracket rendering...
              or an ASCII-art figure/JSON example... No wording, requirement, or claim differs
              between the two." — the underlying assessment does describe this method and
              result as claimed.
Draft implies:    diff performed and confirmed identical
Evidence implies: the *cited assessment* says this; this verifier did not independently re-run
              the diff script or inspect its raw output (out of this pass's scope — the diff
              script and its output were not re-executed; a "0.84 similarity ratio with zero
              substantive diffs" is plausible but not independently reproduced here)
Agreement:    agree, with caveat — one level removed from primary re-derivation
Edit:         none (note in Could-not-verify list)

### V26  (covers C50) — DISAGREE, HIGH IMPACT
Claim:        (mapping.md:172, §4 "Where our passport sits overall") — "No document, and no
              combination the corpus's own explicit cross-references describe, claims all
              three together — **asor and atakora do not cite munoz or sweeney's work;
              sweeney's DS-mediation is architecturally incompatible with asor/atakora's
              offline model without redesign**..."
Question:     Does asor's own text cite draft-sweeney-wimse-credential-delegation, and if so,
              how does asor itself characterize the relationship between its offline model and
              sweeney's DS-mediated model — as incompatible/requiring redesign, or as
              complementary?
Tool:         grep -ni "munoz\|sweeney" across every file in corpus/sources/ietf-wimse/*.txt and
              corpus/sources/ietf-related/*.txt; Read the three resulting hit-contexts in
              draft-asor-wimse-agent-delegation-chain-01.txt (lines 155-165, 450-458, plus the
              References entry at 685-690); cross-check against the per-document assessment
              findings/2026-09-24-wimse/draft-asor-wimse-agent-delegation-chain-01.md
Observation:  asor cites sweeney by name FIVE times (lines 160, 455, 685-690 (References
              entry), 738), NOT zero times. Line 158-162: "Its offline verification model is
              complementary to the online Delegation Server and synchronous revocation model
              in [I-D.sweeney-wimse-credential-delegation]. The two are halves of one design,
              separated by a single axis: whether a server is in the path." Line 453-458:
              "Deployments that require synchronous cascading revocation MAY issue and exercise
              Delegation Tokens through an online Delegation Server as specified by
              [I-D.sweeney-wimse-credential-delegation]... This online bridge complements, and
              does not replace, the offline verification algorithm in Section 6..." The
              synthesis's own cited source material (the asor per-document assessment, which
              mapping.md itself lists as an input at line 4) independently confirms this at
              findings/2026-09-24-wimse/draft-asor-wimse-agent-delegation-chain-01.md:26,28,57,
              79 ("explicitly framed as ADC's *complementary* online counterpart — 'two halves
              of one design'"). munoz-scitt-permit-profile-01 and sweeney do not cite asor or
              atakora (confirmed by the same grep — zero hits either direction), so the P3
              document genuinely remains uncross-referenced with the P2/P4 documents; but the
              P2<->P4 half of the claim is false.
Draft implies:    (a) asor and atakora cite neither munoz nor sweeney; (b) sweeney's
              architecture is incompatible with asor/atakora's without redesign
Evidence implies: (a) asor cites sweeney explicitly and repeatedly (atakora does not cite
              either, so that half is true only for atakora); (b) asor's own Trust Model
              describes the two as *complementary, already-compatible* halves of one design
              ("separated by a single axis: whether a server is in the path"), explicitly NOT
              requiring redesign — the online DS path is an optional MAY addition layered on
              top of, not a redesign of, the offline algorithm
Agreement:    disagree
Edit:         mapping.md:172 — change "asor and atakora do not cite munoz or sweeney's work;
              sweeney's DS-mediation is architecturally incompatible with asor/atakora's
              offline model without redesign" to "atakora does not cite munoz or sweeney; asor
              explicitly cites and cross-references sweeney, describing sweeney's DS-mediated
              model as a complementary, non-replacing 'online bridge' to its own offline
              algorithm ('two halves of one design... separated by a single axis: whether a
              server is in the path', :158-162,453-458) — so a described P2+P4 combination
              *does* exist in the corpus's own cross-references, though it still omits the
              human-principal-at-root requirement and munoz's P3 mechanism remains
              uncross-referenced with either (munoz and sweeney cite neither asor nor
              atakora, confirmed by full-corpus grep)". The weaker, narrower absence claim at
              mapping.md:27 ("no combination... claims all three together with a measured,
              adversarial P4 test") is NOT falsified by this finding, since the asor-sweeney
              bridge only covers two of the three properties and neither adds a human
              principal or an external witness — but the stronger claim at :172 is a factual
              error that should not stand uncorrected, since it is offered as the basis for
              the M1/M2 "defensible contribution" framing.

### V27  (covers C51)
Claim:        §5 corrections table — spot-checked rows: AIMS P3 cell, AIMS P4 cell, AIMS P2
              cell, RATS row, WIMSE-core Body cell
Question:     Do the cited ledger sources (corpus/verification/01-standards.md V7-V9,V12) say
              what the corrections table attributes to them?
Tool:         Read corpus/verification/01-standards.md (already open from earlier read in this
              session); grep for V7, V8, V9, V12 blocks
Observation:  V7/V8/V9/V12 in 01-standards.md exist and match the corrections table's
              characterization of "content minimum only, no schema", "MAY subscribe... MUST
              without undue delay", "no native chain-depth construct", and the s2s-protocol
              non-existence finding respectively, consistent with the earlier read of
              01-standards.md in this session (rows quoted matched the corrections table
              verbatim in substance).
Agreement:    agree
Edit:         none

### V28  (covers C52)
Claim:        "No hash-chain, checkpoint, or external witness is named anywhere in the
              703-line document" (arch-08); winmagic 1232-line, seymour 952-line claims
Question:     Are the three cited files exactly 703 (arch-08.md), 1232 (winmagic.txt) and 952
              (seymour.txt) lines respectively?
Tool:         wc -l on all three files
Observation:  draft-ietf-wimse-arch-08.md = 703 lines exactly (note: the .txt counterpart is
              1848 lines — the mapping doc's "703-line document" claim is specifically about
              the .md rendering it cites elsewhere in the same paragraph, which is internally
              consistent since arch-08's P1-P4 quotes in this document are all cited against
              the .md file, not the .txt); draft-winmagic...-01.txt = 1232 lines exactly;
              draft-seymour...-02.txt = 952 lines exactly.
Agreement:    agree
Edit:         none

---

## Summary

**Claims checked: 52** (covering ~60 individual quoted spans across the master matrix, §3
per-property analysis, §4 novelty synthesis, and §5 corrections table).

| | Count |
|---|---|
| Agree | 49 |
| Disagree (edit proposed) | 2 (V8 citation-line error; V26 citation-network error) |
| Agree with caveat (one level removed from primary) | 1 (V25) |
| Evidence silent | 0 |
| Unverified (bounds hit) | 0 — every cited span in this sample was reachable and checked |

**Top issues, ranked by impact:**

1. **(V26, HIGH IMPACT) mapping.md:172 misstates the citation network between asor and
   sweeney.** The claim "asor and atakora do not cite munoz or sweeney's work; sweeney's
   DS-mediation is architecturally incompatible with asor/atakora's offline model without
   redesign" is directly contradicted by asor's own text, which cites sweeney five times and
   explicitly frames the two designs as complementary ("two halves of one design... separated
   by a single axis: whether a server is in the path", confirmed at
   `draft-asor-wimse-agent-delegation-chain-01.txt:158-162,453-458`) — not incompatible, and
   requiring no redesign (the DS path is an optional MAY layered on top of the offline
   algorithm). This is the more striking because the synthesis's own listed input,
   `findings/2026-09-24-wimse/draft-asor-wimse-agent-delegation-chain-01.md`, already documents
   this cross-reference in detail (lines 26, 28, 57, 79) — the error is an internal
   inconsistency within the synthesis's own source base, not a gap in research. The narrower
   claim at mapping.md:27 ("no combination... claims all three together with a measured,
   adversarial P4 test") survives this finding, since the asor-sweeney bridge covers only two
   of the three properties (P2+P4) and neither party adds a human-principal-at-root or an
   external witness — but mapping.md:172's stronger framing, which is offered as the basis for
   the document's headline "defensible contribution" statement, should be corrected.
2. **(V8, minor) mapping.md:105 cites `:407` for a quote that is actually at `:410`** in
   `draft-ietf-wimse-aims-00.md`. Line 407 is a section heading, not the quoted text. A
   one-line citation-precision fix.
3. **Everything else checked — all ~50 remaining quotes, all four multi-rule enumerations
   (asor's 5, atakora's 6, munoz-scitt's implemented-triad, jackson's 4 MUST rules), every
   numeric claim (sweeney's 1s/5s SLA, three file line-counts), and the EMILIA/OASNT
   dual-implementer claim — checked out exactly as cited,** including several claims this
   verifier expected to find loosely paraphrased (e.g. the atakora 6-rule list, the jackson
   4-MUST-rule list) that instead matched the source's own enumeration and numbering exactly.
   This synthesis document is unusually well-grounded for its size; the one high-impact error
   found (V26) is narrow in scope and does not overturn the document's overall novelty
   conclusion, only one supporting sentence of it.

## Proposed minimal edits

| path:line | old span | new span | evidence |
|---|---|---|---|
| `findings/2026-09-24-wimse-mapping.md:105` | `` `:407` `` | `` `:410` `` | V8 — grep confirms the quoted phrase is at line 410 |
| `findings/2026-09-24-wimse-mapping.md:172` | "asor and atakora do not cite munoz or sweeney's work; sweeney's DS-mediation is architecturally incompatible with asor/atakora's offline model without redesign" | "atakora does not cite munoz or sweeney; asor explicitly cites and cross-references sweeney as a complementary, non-replacing 'online bridge' ('two halves of one design... separated by a single axis: whether a server is in the path', `draft-asor-wimse-agent-delegation-chain-01.txt:158-162,453-458`) — so a described P2+P4 combination exists in the corpus's own cross-references, though it still omits the human-principal-at-root requirement, and munoz's P3 mechanism remains uncross-referenced with either P2/P4 document (confirmed by full-corpus grep: munoz and sweeney cite neither asor nor atakora)" | V26 |

## Attribution report (≤5 snippets)

- [`draft-asor-wimse-agent-delegation-chain-01.txt:158-162`] "Its offline verification model is
  complementary to the online Delegation Server and synchronous revocation model in
  [I-D.sweeney-wimse-credential-delegation]. The two are halves of one design, separated by a
  single axis: whether a server is in the path." (supports V26, the single highest-impact
  finding in this pass)
- [`draft-sweeney-wimse-credential-delegation-00.txt:834,836`] "1. Invalidate the specified DT
  within *1 second* 2. Cascade revocation to all descendant DTs within *5 seconds*" (supports
  V17 — the document's single most load-bearing numeric claim, and it checks out exactly)
- [`draft-atakora-wimse-sadp-delegation-01.txt:536-556`] the six numbered attenuation rules
  (supports V15 — confirms the synthesis's most granular mechanism-level characterization)
- [`draft-munoz-scitt-permit-profile-01.txt:1388-1391`] "The per-scope linked chain..., composite
  signed checkpoints, RFC 3161 multi-TSA anchoring, external checkpoint publication, and a
  separate integrity-digest layer over entry payloads are implemented." (supports V20 — the
  strongest P3 precedent claim in the corpus)
- [`draft-ietf-wimse-aims-00.md:410`] "...the policy model and document format are out of
  scope for this framework..." (supports V8, the citation-line correction)

**Could not verify / not independently re-derived in this pass:**
- The jiang word-diff claim (V25) — this verifier read the underlying assessment's stated
  method and result but did not re-run `difflib.SequenceMatcher` itself. `[one level removed]`
- The full text of every one of the 24 assessments' own internal ledgers (§8 of mapping.md
  references them but this pass worked from primary source, per the CoVe-factoring brief, not
  from those ledgers, except where cited above for cross-checking the citation network).
- Minor "Cite/Monitor" recommendation prose throughout the master matrix's rightmost two
  columns was not independently re-verified line by line (it is not a checkable factual claim
  in the CoVe sense — it is a recommendation, not an assertion about a source).

**Bounds:** every grounded check in this ledger resolved within 1-2 tool calls, well under the
7-step cap; two verification iterations were not needed (no claim required revision after a
first disagreement was found — the disagreements were confirmed on the first pass and recorded
directly); no WebSearch was used (all evidence came from local corpus files, which fully
covered the claims prioritized for this pass).
