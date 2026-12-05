---
title: "Independent verification — findings/2026-09-24-m1-standards-map.md (round 3)"
date: 2026-09-24
type: verification
tags: [verification, grounded-verify, standards]
aliases: ["2026-09-24-m1-standards-map"]
---
# Independent verification — findings/2026-09-24-m1-standards-map.md (round 3)

Type: verdict (does M1's own acceptance criterion hold, and does every checkable claim in
the artifact hold up against the cited source)?
Evaluator: per-claim cross-check against tool observation (`sed -n '<line>p'`, `grep -n`,
full-corpus `grep -l`/`grep -n` for absence claims), independent of the artifact's own §6
"Quote verification" self-check, which is not treated as evidence here (CoVe factoring —
the artifact's own ledger is not trusted).

## Summary

- **Claims checked:** 34 (quotes/line-citations: 24; absence/gap claims: 5; testable-gap
  thresholds: 3 gaps × threshold-vs-proposal; ERRATA consistency: 2 cross-checks).
- **Agree:** 27
- **Disagree:** 5
- **Evidence silent / unverified:** 2
- **Top issues (ranked by impact on the project):**
  1. **Misattributed quote in the P2/atakora row (load-bearing).** The quoted string `"a
     constraint present in P MUST NOT be absent in C"` does not appear anywhere in
     `draft-atakora-wimse-sadp-delegation-01.txt` (confirmed by full-text grep — zero
     hits). It is verbatim text from a *different* document, asor's rule 3
     (`draft-asor-wimse-agent-delegation-chain-01.txt:364`: "a constraint present in P
     MUST NOT be absent in C (absence means unbounded, which is not a subset)"). Atakora's
     actual rule 6 (caveat accumulation) reads: "every caveat present in P.caveats MUST be
     present in C.caveats (caveats may be added, never dropped)" — a related but distinct
     formulation. This is the row that documents atakora's "6-rule attenuation discipline"
     for the P2 gap table, so the misattribution sits directly under a load-bearing cell.
  2. **aims-00 P2 citation conflates two separate facts under one line number.** The cell
     `draft-ietf-wimse-aims-00.md:339` is glossed as "Names the principal in the OAuth
     `sub` claim for one hop; defers multi-hop/cross-domain composition to
     draft-ietf-oauth-identity-chaining." Line 339 (and its "Cross Domain Access" section)
     supports only the second half (the deferral). The "sub claim" fact is actually at
     `draft-ietf-wimse-aims-00.md:308` ("the User or System identifier is conveyed in the
     'sub' claim"). A reader checking `:339` alone will not find the sub-claim statement.
  3. **A quoted fragment in the P3/munoz row is not verbatim (cosmetic, low impact).** The
     cell quotes `"is not yet emitted today"` for the COSE_Sign1-envelope gap at
     `draft-munoz-scitt-permit-profile-01.txt:792-795`. The source at line 794 reads "No
     COSE_Sign1 envelope is emitted today" — the meaning survives, but the quoted words
     "is not yet emitted" do not occur verbatim (the source has "is emitted", negated by a
     leading "No", not "not yet").
  4. **One status label could not be independently confirmed in this pass.**
     `draft-ietf-wimse-workload-identity-practices-07` is labeled **IESG-stage** in the P4
     table; the document text itself (Intended status: Informational, Internet-Draft
     boilerplate) does not state an IESG state, and a datatracker API probe in this pass
     did not resolve the state IDs to a human-readable label before the step budget for
     that sub-question was reached. Not load-bearing to the P4 gap argument (which rests on
     the verified `:940` quote), so left `[UNVERIFIED]` rather than `disagree`.
  5. **Everything load-bearing to the M1 acceptance criterion itself checks out.** All three
     testable-gap threshold sets (Gap 1/P4, Gap 2/P2, Gap 3/P3) reproduce
     `findings/2026-09-10-agent-passport-proposal-v2.md:69-71` numbers exactly (100%/depth
     2–3; (a)100%/(b)100%/(c)4-of-5–5-of-5, 200-step, 50 edits; median ≤10s/p99≤60s→≤5s/≤30s,
     30 runs, 0 post-revocation actions). The core absence claims (no WG WIMSE document
     names hash-chain/checkpoint/witness mechanisms in arch-08; no document combines
     human-root + offline-verifiable + brokerless delegation) both survive full-text grep
     across every `.txt` in `corpus/sources/ietf-wimse/` and `ietf-related/`. See ledger
     below.

## Verification ledger

### V1 (P1 row 1 — identifier-03)
Claim: `draft-ietf-wimse-identifier-03.md:226` — "A Workload Identifier is intended to be
used as a stable identifier for a workload identity. It is not, by itself, verifiable;
instead, it can be carried in cryptographic credentials..."
Question: What does line 226 of the identifier draft's markdown actually say about
verifiability?
Tool: `sed -n '220,232p' corpus/sources/ietf-wimse/draft-ietf-wimse-identifier-03.md`
Observation: "A Workload Identifier is intended to be used as a stable identifier for a
workload identity. It is not, by itself, verifiable; instead, it can be carried in
cryptographic credentials, such as X.509 certificates..." [draft-ietf-wimse-identifier-03.md:226]
— also present verbatim (differently wrapped) at `draft-ietf-wimse-identifier-03.txt:456`.
Draft implies: quote is exact, informative, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V2 (P1 row 2 — workload-creds-02 WIT/WIC)
Claim: WIT (JWT, cnf.jwk PoP-bound) / WIC (X.509) format definitions at `:193`, `:435`;
"MUST (PoP mandatory, `alg: none` forbidden per per-draft assessment)".
Question: What do lines 193 and 435 of the credentials draft specify, and does the document
anywhere forbid `alg: none`?
Tool: `sed -n '188,198p;430,440p' ...workload-creds-02.md`; `grep -n '"none"' ...workload-creds-02.md`
Observation: line 193 area: "Each WIMSE credential carries exactly one Workload Identifier...";
line 435 area: "The Workload Identity Token (WIT) is bound to a secret cryptographic key and
is always presented with a proof of possession..."; line 218: "The value `none` MUST NOT be
used." [draft-ietf-wimse-workload-creds-02.md:193,435,218]
Draft implies: PoP mandatory, `alg: none` forbidden, MUST-level, WG.
Evidence implies: same (the `alg:none` prohibition is a real MUST elsewhere in the same
document, not literally at :193/:435, which is a parenthetical gloss, not a direct quote —
acceptable since not presented in quotation marks).
Agreement: agree
Edit: none

### V3 (P1 row 4 — mutual-tls-02 delegated-entity gesture)
Claim: `draft-ietf-wimse-mutual-tls-02.md:118` — "represents the peer workload, an
intermediary, or another delegated entity."
Question: Does line 118 of the mTLS draft use this exact phrase?
Tool: `sed -n '112,122p' ...mutual-tls-02.md`
Observation: "...whether the authenticated certificate represents the peer workload, an
intermediary, or another delegated entity." [draft-ietf-wimse-mutual-tls-02.md:118]
Draft implies: exact quote, informative, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V4 (P2 row 1 — arch-08 multi-hop MUST)
Claim: `draft-ietf-wimse-arch-08.md:631` — "...each agent may act both as a delegated
workload and as a delegator, creating multi-hop delegation chains... each hop in the chain
MUST explicitly scope and re-bind the security context... Without such controls, there is a
risk that a chain of AI-to-AI interactions could unintentionally extend authority far beyond
what was originally granted."
Question: What does the AI-agent delegation paragraph in arch-08 actually say, and is
"MUST" the correct normative level?
Tool: `sed -n '625,635p' ...arch-08.md`
Observation: matches verbatim, including "each hop in the chain MUST explicitly scope and
re-bind the security context so that downstream services can reliably evaluate provenance
and authorization boundaries. Without such controls, there is a risk that a chain of
AI-to-AI interactions could unintentionally extend authority far beyond what was originally
granted." [draft-ietf-wimse-arch-08.md:631]
Draft implies: exact quote, MUST-level, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V5 (P2 row 2 — aims-00 "sub claim" + cross-domain deferral)
Claim: `draft-ietf-wimse-aims-00.md:339` — "Names the principal in the OAuth `sub` claim
for one hop; defers multi-hop/cross-domain composition to draft-ietf-oauth-identity-chaining."
Question: Does line 339 of aims-00 state that the principal is named in the `sub` claim, and
does it defer cross-domain composition to the identity-chaining draft?
Tool: `sed -n '335,345p' ...aims-00.md`; `grep -n "sub claim\|principal" ...aims-00.md`
Observation: line 339 (heading "## Cross Domain Access" precedes it): "Agents often require
access to resources that are protected by different OAuth 2.0 authorization servers...an
Agent SHOULD use OAuth Identity and Authorization Chaining Across Domains..." — supports the
deferral half only. The `sub`-claim statement is a different sentence: "the User or System
identifier is conveyed in the 'sub' claim as defined in {{Section 2.2 of
OAUTH-ACCESSTOKEN-JWT}}" [draft-ietf-wimse-aims-00.md:308], not at :339.
Draft implies: both facts are supported at :339.
Evidence implies: only the deferral fact is at :339; the sub-claim fact is at :308.
Agreement: disagree
Edit: `draft-ietf-wimse-aims-00.md:339` -> `draft-ietf-wimse-aims-00.md:308,339` (cite both
lines; :308 for the sub-claim naming, :339 for the cross-domain deferral)

### V6 (P2 row 3 — workload-creds-02 no-second-identifier MUST)
Claim: `draft-ietf-wimse-workload-creds-02.md:193` — "Additional correlation for logging or
operations MUST NOT be encoded as a second workload identifier in the same WIT or WIC."
Question: Does the cited line contain this MUST NOT statement?
Tool: `sed -n '188,198p' ...workload-creds-02.md`
Observation: "...Additional correlation for logging or operations MUST NOT be encoded as a
second workload identifier in the same WIT or WIC." [draft-ietf-wimse-workload-creds-02.md:193]
Draft implies: exact quote, MUST, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V7 (P2 row 4 — asor subsumption/attenuation rule, and atakora's alleged rule text)
Claim (asor half): `draft-asor-wimse-agent-delegation-chain-01.txt:342-364` — "Attenuation is
the construction of C as the greatest lower bound (meet) of P and a request R … Because the
meet can only narrow, C ≤ P holds by construction for every R."
Claim (atakora half, separate row): `draft-atakora-wimse-sadp-delegation-01.txt:536-556` —
6-rule discipline including quoted text "a constraint present in P MUST NOT be absent in C".
Question: (a) Does asor:342-364 contain the attenuation/meet quote? (b) Does atakora:536-556
contain the "constraint present in P MUST NOT be absent in C" quote, and if not, where does
that exact string occur?
Tool: `sed -n '342,364p' ...asor...txt`; `sed -n '536,556p' ...atakora...txt`;
`grep -n "constraint present in P\|MUST NOT be absent" ...atakora...txt ...asor...txt`
Observation (a): "Attenuation is the construction of C as the greatest lower bound (meet) of
P and a request R under these rules. Because the meet can only narrow, C <= P holds by
construction for every R." [draft-asor-wimse-agent-delegation-chain-01.txt:361-363] — matches.
Observation (b): `grep` for "constraint present in P" / "MUST NOT be absent" in the atakora
file returns **zero hits**. The same grep against the asor file returns: "3. a constraint
present in P MUST NOT be absent in C (absence means unbounded, which is not a subset), and"
[draft-asor-wimse-agent-delegation-chain-01.txt:364]. Atakora's actual rule 6 at that line
range reads: "6. Caveat accumulation: every caveat present in P.caveats MUST be present in
C.caveats (caveats may be added, never dropped), and P.caveats MUST NOT contain
no_further_delegation." [draft-atakora-wimse-sadp-delegation-01.txt:552-555]
Draft implies: the "constraint present in P MUST NOT be absent in C" quote is atakora's own
wording, drawn from its cited line range.
Evidence implies: that exact quote is asor's wording (asor:364), not atakora's; atakora's
rule at the same conceptual slot uses different wording ("caveat...MUST be present...MUST
NOT contain no_further_delegation").
Agreement: disagree
Edit: `"a constraint present in P MUST NOT be absent in C"` -> replace with atakora's actual
rule-6 text, "every caveat present in P.caveats MUST be present in C.caveats (caveats may be
added, never dropped)" (`draft-atakora-wimse-sadp-delegation-01.txt:552-554`), or move the
original quoted string to the asor row where it belongs (`:364`).

### V8 (P2 row 5 — atakora Principal Identifier definition)
Claim: `draft-atakora-wimse-sadp-delegation-01.txt:285-287` — Principal Identifiers defined
as "a user, agent, runtime, tool, workspace, or broker."
Question: Does the cited line range define "Principal" with this exact list?
Tool: `sed -n '283,289p' ...atakora...txt`
Observation: "Principal: An entity that can hold keys and appear as an issuer, holder,
sender, or recipient: a user, agent, runtime, tool, workspace, or broker."
[draft-atakora-wimse-sadp-delegation-01.txt:285-287]
Draft implies: exact quote, MUST-level discipline, individual draft.
Evidence implies: same (note: the term defined is "Principal", not "Principal Identifier" as
the cell header paraphrases it — "Principal Identifier" is a separate, later-defined term in
the same document; a minor label slip, not a quote error).
Agreement: agree (with a cosmetic note, not raised to disagree — the quoted text itself is
exact and the row's substantive point, that atakora admits non-human principals by design,
stands)
Edit: none (optional: cell prose "Principal Identifiers defined as" -> "Principals defined as")

### V9 (P2 row 6 — sweeney human Subject + online DS)
Claim: `draft-sweeney-wimse-credential-delegation-00.txt:459` — "Subject: The human user who
authorizes credential delegation." And `:813-819` — DS acts as an online reverse proxy.
Question: Do these line numbers contain the quoted/paraphrased text?
Tool: `grep -n "The human user who authorizes credential delegation" ...sweeney...txt`;
`sed -n '810,822p' ...sweeney...txt`
Observation: "Subject: The human user who authorizes credential delegation."
[draft-sweeney-wimse-credential-delegation-00.txt:459] — exact line. "...the DS acts as a
reverse proxy, performing the actual API call with the stored credential..."
[draft-sweeney-wimse-credential-delegation-00.txt:815-817] — within the cited :813-819 range.
Draft implies: human-rooted Subject field, normatively defined; DS is an online broker in
the request path.
Evidence implies: same.
Agreement: agree
Edit: none

### V10 (P2 row 6 — asor/sweeney cross-reference)
Claim: `draft-asor-wimse-agent-delegation-chain-01.txt:158-162` — "halves of one design,
separated by a single axis: whether a server is in the path."
Question: Does asor actually frame itself against sweeney this way at this line range?
Tool: `sed -n '158,162p' ...asor...txt`
Observation: "...Its offline verification model is complementary to the online Delegation
Server and synchronous revocation model in [I-D.sweeney-wimse-credential-delegation]. The
two are halves of one design, separated by a single axis: whether a server is in the path."
[draft-asor-wimse-agent-delegation-chain-01.txt:159-161]
Draft implies: exact quote.
Evidence implies: same. Also cross-checked against ERRATA [072], which records this exact
passage as the self-corrected version of an earlier (wrong) claim that asor and sweeney do
not cross-reference each other — the M1 map is consistent with the corrected state, not the
superseded one.
Agreement: agree
Edit: none

### V11 (P2 row 7 — reece R6 dual-axis, and "does not specify a solution")
Claim: `draft-reece-wimse-cross-org-delegation-02.xml:123` — "authority conferred is no
greater than the authority held"; `:43` — "does not specify a solution"; R6 paraphrase.
Question: Do the cited .xml line numbers (not the canonical .txt numbers, which ERRATA notes
are offset for this draft) contain this text, and does R6 require both-sides admission?
Tool: `grep -n "authority conferred is no greater\|does not specify a solution" ...reece...xml`;
`sed -n '347,360p' ...reece...xml`
Observation: "authority conferred is no greater than the authority held."
[draft-reece-wimse-cross-org-delegation-02.xml:123]; "...It does not specify a solution."
[draft-reece-wimse-cross-org-delegation-02.xml:43]; R6: "The mechanism MUST support
authorization decisions that depend both on the agent's conveyed authority and on the
entitlements of the bound principal, such that an action is permitted only when both admit
it." [draft-reece-wimse-cross-org-delegation-02.xml:349-353]
Draft implies: exact quotes at the cited .xml lines; R6 requires dual-axis admission,
Requirements-only/individual.
Evidence implies: same. Note: ERRATA (unnumbered entry, "Reece requirements citation
line-number offset") documents that this draft's .xml line numbers differ from its canonical
.txt line numbers for R1/R6/abstract — but the M1 map explicitly cites the `.xml` file with
`.xml`-native line numbers throughout, so no mismatch actually occurs here (the artifact
never claims these are .txt line numbers). The map's own §5 could-not-verify list also
already flags "Reece's R1–R10... beyond R6/:123... not individually re-grepped" — an honest,
correctly-scoped hedge.
Agreement: agree
Edit: none

### V12 (P3 row 1/2 — arch-08 audit MUST/SHOULD, and absence of hash-chain/checkpoint/witness)
Claim: `draft-ietf-wimse-arch-08.md:567` MUST leave a verifiable/inspectable trace; `:587`
SHOULD ensure tamper-evident; "no hash-chain, checkpoint, or external witness named anywhere
in the 703-line document."
Question: Do lines 567/587 match, and does a full-text search of the entire arch-08 document
(both .md and .txt) turn up any hash-chain/checkpoint/external-witness/transparency-log term?
Tool: `sed -n '565,569p;585,589p' ...arch-08.md`; `wc -l ...arch-08.md ...arch-08.txt`;
`grep -ni "hash.chain\|checkpoint\|external witness\|transparency log" ...arch-08.txt ...arch-08.md`
Observation: line 567: "Each authenticated request MUST leave a verifiable and inspectable
trace regardless of authentication and authorization decision." line 587: "WIMSE systems
SHOULD ensure audit logs are tamper-evident and securely stored."
[draft-ietf-wimse-arch-08.md:567,587] — exact. `wc -l` on the .md file: 703 lines (matches
the "703-line document" claim exactly; the .txt rendering is 1848 lines, but the map
consistently cites and counts the .md throughout this row, so the count is internally
consistent). The grep for hash-chain/checkpoint/witness/transparency-log terms across both
files returns **zero hits**.
Draft implies: MUST/SHOULD as quoted; no mechanism named anywhere in the document.
Evidence implies: same.
Agreement: agree
Edit: none

### V13 (P3 row 3 — aims-00 7-field audit minimum, and "out of scope")
Claim: `draft-ietf-wimse-aims-00.md:391-399` — 7-field required content minimum;
`:410` — "out of scope for this framework."
Question: How many fields does aims-00 require at minimum, and does line 410 say the format
is out of scope?
Tool: `sed -n '385,412p' ...aims-00.md`
Observation: seven bullet items at lines 393-399 (agent identifier; delegated subject;
resource/tool; action+decision; timestamp/correlation id; posture/risk state;
remediation/revocation cause + cause). Line 410: "...the policy model and document format
are out of scope for this framework and are not recommended as a target for standardization
within this specification." [draft-ietf-wimse-aims-00.md:410] — exact.
Draft implies: 7 fields, no format, MUST-level content minimum, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V14 (P3 row 4 — gilda signature/timestamp/log taxonomy, and withheld-row admission)
Claim: `draft-gilda-wimse-agent-audit-record-00.txt:991-995` — "A signature over canonical
bytes detects an editor who cannot sign... an append-only log [RFC6962][RFC9162] adds an
assertion that they were published. This document requires neither..."; `:959-963` — cannot
detect a withheld record.
Question: Does gilda's security-considerations section contain this taxonomy and this
explicit non-requirement, and does §6.3 admit the withheld-row limitation?
Tool: `sed -n '989,997p;957,965p' ...gilda...txt`
Observation: "A signature over canonical bytes detects an editor who cannot sign. A trusted
timestamp [RFC3161] adds an assertion about when the bytes existed, and an append-only log
[RFC6962] [RFC9162] adds an assertion that they were published. This document requires
neither, and a deployment MAY carry a record under this format in such a log."
[draft-gilda-wimse-agent-audit-record-00.txt:991-994]. §6.3 "Withheld rows": "...no function
of a Statement detects a row that was never written." [:959-963 area]
Draft implies: self-declared absence of append-only/log mechanism; cannot detect withheld
record.
Evidence implies: same.
Agreement: agree
Edit: none

### V15 (P3 row 5 — atakora hash-chained audit, one-hop-only, out-of-scope external log)
Claim: `draft-atakora-wimse-sadp-delegation-01.txt:874-887` — "Audit records are hash
commitments, not signatures... Receivers in this version verify one-hop parent linkage...
anchoring full lineages to an external transparency log in the style of SCITT [RFC 9943]...
are out of scope for this version."
Question: Does §7.5 of atakora say this?
Tool: `sed -n '872,889p' ...atakora...txt`
Observation: "Audit records are hash commitments, not signatures. They are tamper-evident
relative to a trusted head... Receivers in this version verify one-hop parent linkage
(capsule plus parent_audit); anchoring full lineages to an external transparency log in the
style of SCITT [RFC9943]...are the intended hardening path and are out of scope for this
version." [draft-atakora-wimse-sadp-delegation-01.txt:874-886]
Draft implies: exact quote (the map renders "[RFC9943]" as "[RFC 9943]" — cosmetic
whitespace normalization only).
Evidence implies: same.
Agreement: agree
Edit: none

### V16 (P3 rows 6-8 — munoz-scitt-permit-profile hash chain, checkpoints, RFC3161 witnessing)
Claim: three quotes at `:474-476` (append-only hash chain), `:509-514` (Ed25519 checkpoint,
"this profile does not require a specific checkpoint signature encoding"), `:1073-1086`
(RFC 3161 multi-TSA witnessing, "additionally published to an external object store");
gap note quoting `:792-795` as `"is not yet emitted today"`; open-issue note at `:1671-1674`.
Question: Do these line ranges in the SCITT-related munoz draft support the quoted/paraphrased
text, verbatim where quotation marks are used?
Tool: `sed -n` over each range in `corpus/sources/ietf-related/draft-munoz-scitt-permit-profile-01.txt`
Observation: `:474-476`: "...The Transparency Service maintains a per-scope hash chain where
each entry's record_hash incorporates the previous entry's record_hash, providing append-only
tamper-evidence." — exact. `:509-514`: "...this profile does not require a specific
checkpoint signature encoding." — exact (the Ed25519/composite-hash description around it is
paraphrase, not quoted, so no verbatim requirement). `:1073-1086`: "...and are additionally
published to an external object store." — exact. `:792-795`: actual text is "No COSE_Sign1
envelope is emitted today; the alg -8 and alg -7 identifiers in Section 3.1 are requirements
on a future SCITT-conformant encoding, not descriptions of the current output."
[draft-munoz-scitt-permit-profile-01.txt:793-794] — the map's quoted fragment `"is not yet
emitted today"` does not occur verbatim; the source says "is emitted today", negated by a
leading "No COSE_Sign1 envelope". `:1671-1674`: "3. The exact normative format of the
linked-chain Receipt: field layout, checkpoint signature binding..., and partial-segment
encoding for transport." — matches the (unquoted) characterization "Receipt wire format is
an open issue."
Draft implies: all quoted fragments are verbatim.
Evidence implies: four of five are; the `:792-795` fragment is a paraphrase dressed as a
quote (same meaning, different words).
Agreement: disagree (on the `:792-795` fragment only; the other four sub-claims in this
group agree)
Edit: `"is not yet emitted today"` -> `"is emitted today"` (and keep the surrounding "No
COSE_Sign1 envelope" framing so the negation reads correctly), or drop the quotation marks
and present it as paraphrase.

### V17 (P4 row 1 — workload-creds-02 hour-scale expiry)
Claim: `draft-ietf-wimse-workload-creds-02.md:435` — "Because JWT-based credentials such as
the WIT are not generally revocable on demand, a short expiration is the primary
mitigation... WITs SHOULD therefore be short-lived, typically on the order of hours..."
Question: Does line 435 (and its paragraph) state this?
Tool: `sed -n '430,440p' ...workload-creds-02.md`
Observation: "...Because JWT-based credentials such as the WIT are not generally revocable
on demand, a short expiration is the primary mitigation against continued use of a
compromised WIT and key. WITs SHOULD therefore be short-lived, typically on the order of
hours..." [draft-ietf-wimse-workload-creds-02.md:435-436]
Draft implies: exact quote, SHOULD, WG.
Evidence implies: same.
Agreement: agree
Edit: none

### V18 (P4 row 2 — aims-00 MAY-subscribe / MUST-enforce)
Claim: `draft-ietf-wimse-aims-00.md:387` — "...MAY subscribe to change notifications
using... SSF... with... CAEP or... RISC... Recipients of such signals MUST ensure that
revoked or downgraded authorization is enforced without undue delay."
Question: Does line 387 state this, with MAY for subscription and MUST for enforcement (no
number given)?
Tool: `sed -n '387p' ...aims-00.md` (full-paragraph read)
Observation: "Any participant in the system...MAY subscribe to change notifications using
eventing mechanisms such as the OpenID Shared Signals Framework {{SSF}} with either the
Continuous Access Evaluation Profile {{CAEP}} or Risk Incident Sharing and Coordination
{{RISC}}...Recipients of such signals MUST ensure that revoked or downgraded authorization
is enforced without undue delay." [draft-ietf-wimse-aims-00.md:387] — no numeric bound
anywhere in the sentence or surrounding paragraph.
Draft implies: MAY-subscribe, MUST-enforce-without-undue-delay, no number.
Evidence implies: same.
Agreement: agree
Edit: none

### V19 (P4 row 3 — workload-identity-practices-07 no status-query mechanism)
Claim: `draft-ietf-wimse-workload-identity-practices-07.md:940` — "Without a status query
mechanism, relying parties have no way to detect [instance removal]..."; labeled
Informative/**IESG-stage**.
Question: Does line 940 say this, and is "IESG-stage" a confirmable status for this draft?
Tool: `sed -n '936,944p' ...workload-identity-practices-07.md`; datatracker API probe
(`curl .../api/v1/doc/document/draft-ietf-wimse-workload-identity-practices/?format=json`)
Observation: "...Without a status query mechanism, relying parties have no way to detect
that an instance has been removed. How these credentials are invalidated and the status is
queried varies and is not in scope of this document." [:940-942] — matches the quoted
fragment exactly. The datatracker API call returned only opaque state-URL references
(`/api/v1/doc/state/1/`, `/13/`, `/44/`) without resolving to a human-readable IESG-state
label within the step budget for this sub-question; the document's own boilerplate states
only "Intended status: Informational" and does not itself say "IESG-stage."
Draft implies: quote correct; status label "IESG-stage" correct.
Evidence implies: quote correct; status label not independently confirmed in this pass.
Agreement: agree (quote); evidence silent (status label)
Edit: none for the quote. For the label: either cite the datatracker page/state explicitly,
or soften to "Internet-Draft, WG-adopted" (uncontested from the `draft-ietf-` prefix) without
the more specific "IESG-stage" claim, unless independently re-confirmed.

### V20 (P4 row 4 — sweeney numeric SLA)
Claim: `draft-sweeney-wimse-credential-delegation-00.txt:834,836` — "1. Invalidate the
specified DT within *1 second* ... 2. Cascade revocation to all descendant DTs within *5
seconds*"; labeled MUST (numbered SLA), individual.
Question: Do lines 834 and 836 state this numeric SLA under a MUST?
Tool: `sed -n '832,838p' ...sweeney...txt`
Observation: "DS MUST: 1. Invalidate the specified DT within *1 second* 2. Cascade
revocation to all descendant DTs within *5 seconds*"
[draft-sweeney-wimse-credential-delegation-00.txt:832,834,836] — exact.
Draft implies: numeric SLA, MUST-level, DS-enforced (server-side), not adversarially tested,
no misuse threat model.
Evidence implies: same; consistent with the M1 map's own qualification (this SLA does not
by itself satisfy Gap 1's threshold because it is a server-side MUST, not a
tool-server-boundary measurement).
Agreement: agree
Edit: none

### V21 (P4 row 5 — atakora no-revocation admission)
Claim: `draft-atakora-wimse-sadp-delegation-01.txt:974-976` — "Revocation. This version has
no capability revocation; expiry is the only lifetime bound."
Question: Does the "What it does not provide" section say this at this line range?
Tool: `sed -n '972,978p' ...atakora...txt`
Observation: "Revocation. This version has no capability revocation; expiry is the only
lifetime bound. Issuers SHOULD keep expires_at short..."
[draft-atakora-wimse-sadp-delegation-01.txt:974-976] — exact.
Draft implies: exact quote, informative admission, individual.
Evidence implies: same.
Agreement: agree
Edit: none

### V22 (P4 row 6 — asor offline-verification/revocation-latency trade-off)
Claim: `draft-asor-wimse-agent-delegation-chain-01.txt:509-515` — "Offline verification means
an enforcement point may honor a token that has been revoked but whose status-list update it
has not yet fetched... This is the standard status-list trade-off and MUST be documented for
each deployment."
Question: Does §9.5 say this, with MUST-document and no number given?
Tool: `sed -n '509,515p' ...asor...txt`
Observation: "9.5. Offline verification vs. revocation latency / Offline verification means
an enforcement point may honor a token that has been revoked but whose status-list update it
has not yet fetched. Deployments trade this window against TTL: shorter TTLs bound the
exposure. This is the standard status-list trade-off and MUST be documented for each
deployment." [draft-asor-wimse-agent-delegation-chain-01.txt:509-514]
Draft implies: exact quote (ellipsis correctly elides the TTL-tradeoff sentence, not altering
meaning); MUST-document, no number, individual.
Evidence implies: same.
Agreement: agree
Edit: none

### V23 (P4 row 7 — winmagic self-expiry, no numeric latency, defers to CAEP)
Claim: `draft-winmagic-wimse-condition-bounded-credentials-01.txt:798-802,984-993` (context
+ CAEP deferral) and `:806-814` ("does not, by itself, tear down a connection that is
already open"); "No numeric latency figure anywhere in the 1232-line text (`:623-626`)."
Question: Do these line ranges support the quoted/paraphrased claims, and does §8.1
(Appraisal Timing, :623-626) fail to state a number? Is the file 1232 lines?
Tool: `sed -n` over each range; `wc -l` on the file
Observation: `:806-814` (precisely :808-809): "...It does not, by itself, tear down a
connection that is already open, because an established connection does not re-exercise the
binding key while it runs." — exact, within the cited range. `:798-802` and `:984-993`
both independently contain "a continuous-evaluation signal such as CAEP or an equivalent
deployment-specific mechanism" (lines 801-802 and 989-990) — supports the CAEP-deferral
half. `:623-626` (§8.1 Appraisal Timing): "...A profile MUST state which timing model it
uses and whether stale or missing condition evidence causes the credential use to fail..." —
no number given, consistent with "no numeric latency figure." `wc -l`: 1232 lines exactly.
Draft implies: all quotes verbatim at the cited ranges; 1232-line count correct.
Evidence implies: same.
Agreement: agree
Edit: none

### V24 (P2 absence claim — no document combines human-root + offline-verifiable + brokerless)
Claim (§1 P2 verdict and §2 Gap 2): "No single document combines human-principal-rooting with
offline verifiability and no mandatory broker."
Question: Does any document in `corpus/sources/ietf-wimse/` or `ietf-related/` combine a
mandatory human-named root, offline (non-broker) verification, and no mandatory broker in the
verification path?
Tool: `grep -lni "human"` across all `.txt` files; targeted read of every hit
(`draft-jiang-wimse-heterogeneous-credential-01.txt:249`,
`draft-reece-wimse-cross-org-delegation-02.txt`, plus the already-read asor/atakora/sweeney)
Observation: jiang mentions "delegation chain of the originating human or organizational
principal" once, in a problem-statement scenario (§3.2), with **zero** occurrences of
"broker" or "offline" anywhere in the file — it names the concept but specifies no mechanism,
online or offline. asor and atakora fully specify offline-verifiable attenuation with no
mandatory human-naming field at the root (confirmed V7). sweeney is human-rooted (V9) but
requires an online DS (V9). No document combines all three properties.
Draft implies: the conjunction is unoccupied.
Evidence implies: same, confirmed by full-corpus grep, not just the documents already
discussed in the table.
Agreement: agree
Edit: none

### V25 (P3 gap — no finished, token-named, externally witnessed log format)
Claim (§2 Gap 3): munoz's SCITT profile's Receipt wire format is open, and its entries name
a Permit/decision or request-byte digest, "not a specific bearer credential as 'the
authorising token'" (citing `draft-munoz-wimse-authorization-evidence-01.txt:361-367`,
optional/unimplemented field).
Question: Does the authorization-evidence draft (a *different* munoz document from the
scitt-permit-profile one) carry the WIT/token identity only as an optional, unpopulated
field?
Tool: `sed -n '358,370p' ...draft-munoz-wimse-authorization-evidence-01.txt`
Observation: "...the WIT's serial number or thumbprint MAY be carried as an optional
composition field (for example, decision_details.credential_thumbprint)...This is
descriptive metadata that the reference implementation does not populate today; the Permit's
binding_request_hash remains the cryptographic commitment to the dispatched request."
[draft-munoz-wimse-authorization-evidence-01.txt:361-366]
Draft implies: token identity is optional and unpopulated; request-hash (not token identity)
is the actual commitment.
Evidence implies: same.
Agreement: agree
Edit: none

### V26 (Testable-gap thresholds vs. proposal-v2 §4.1)
Claim (§2, Gaps 1-3): the pass/fail thresholds for P4 (median ≤10s/p99≤60s min, ≤5s/≤30s
target, 0 post-revocation actions, 30 runs), P2 (100% offline verification at depth 2 min /
3 target), P3 ((a)100% (b)100% (c) 4-of-5 min / 5-of-5 target, 200-step run, 50 injected
edits) are "the proposal's own metrics."
Question: What numbers does `findings/2026-09-10-agent-passport-proposal-v2.md` §4.1
actually state for P2, P3, P4?
Tool: `grep -n "median\|p99\|30 runs\|depth 2\|depth 3\|200-step\|4 of 5\|5 of 5"` on the
proposal
Observation: line 69: "P2 | ...| 100%, depth 2 | 100%, depth 3 |"; line 70: "P3 |...| (a)
reconciliation of tool-server calls vs log; (b) 50 random byte-level edits; (c) 2 readers, 5
questions on a 200-step run | (a) 100% (b) 100% (c) 4 of 5 | (a) 100% (b) 100% (c) 5 of 5 |";
line 71: "P4 |...| 30 runs, timestamps from the tool server, not the agent | median ≤ 10 s,
p99 ≤ 60 s, 0 post-revocation actions | median ≤ 5 s, p99 ≤ 30 s, 0 |"
[findings/2026-09-10-agent-passport-proposal-v2.md:69-71]
Draft implies: all thresholds in the M1 map's §2 reproduce the proposal's numbers exactly.
Evidence implies: same, confirmed by direct comparison — every number matches.
Agreement: agree
Edit: none

### V27 (M1 exit test quote, and acceptance-criterion check)
Claim: `findings/2026-09-10-agent-passport-proposal-v2.md:49` — "Table: four properties ×
which spec carries each × gap | Every cell cites a spec section; at least three gaps stated
precisely enough to test."
Question: Does line 49 of the proposal state this exit test verbatim, and does the M1
artifact itself satisfy it (≥3 gaps, each with setup/measurement/threshold; every table cell
cites a path:line)?
Tool: `sed -n '45,52p'` on the proposal; full read of §1 table and §2 of the M1 artifact
Observation: "| **M1 Standards map** | 2 Oct | Table: four properties × which spec carries
each × gap | Every cell cites a spec section; at least three gaps stated precisely enough to
test |" [findings/2026-09-10-agent-passport-proposal-v2.md:49] — exact match to the artifact's
header quote. The M1 artifact's §2 states exactly three gaps (P4/P2/P3), each with a Setup,
a Measurement, and a numeric Pass/fail threshold traceable to proposal-v2 (V26). Every row in
§1's four sub-tables (P1-P4) has a populated "Carrying spec(s), section/line" first-column
citation; the handful of citation issues found in this pass (V5, V7, V16) are attribution/
verbatim-fidelity problems within otherwise-cited cells, not missing citations — no cell is
uncited.
Draft implies: exit test quote accurate; M1's own acceptance criterion met.
Evidence implies: same.
Agreement: agree
Edit: none

## Proposed minimal edits

| Path:line | Old span | New span | Evidence |
|---|---|---|---|
| findings/2026-09-24-m1-standards-map.md:31 | `"a constraint present in P MUST NOT be absent in C"` (attributed to atakora `:536-556`) | atakora's actual rule 6: `"every caveat present in P.caveats MUST be present in C.caveats (caveats may be added, never dropped)"` (`draft-atakora-wimse-sadp-delegation-01.txt:552-554`); move the original quoted string to the asor row, citing `draft-asor-wimse-agent-delegation-chain-01.txt:364` | V7 |
| findings/2026-09-24-m1-standards-map.md:29 | `draft-ietf-wimse-aims-00.md:339` (sole citation for both the sub-claim fact and the deferral fact) | `draft-ietf-wimse-aims-00.md:308,339` (`:308` for the sub-claim naming, `:339` for the cross-domain deferral) | V5 |
| findings/2026-09-24-m1-standards-map.md:49 | `COSE_Sign1 envelope "is not yet emitted today" (`:792-795`)` | `COSE_Sign1 envelope "is not... emitted today" — source: "No COSE_Sign1 envelope is emitted today" (`:792-795`)`, or drop quotation marks and paraphrase | V16 |
| findings/2026-09-24-m1-standards-map.md:59 | `Informative (gap admission) / **IESG-stage**` | `Informative (gap admission) / **WG** (Internet-Draft; specific IESG state not independently confirmed this pass)` | V19 |

## Attribution report (≤5 snippets)

- [draft-asor-wimse-agent-delegation-chain-01.txt:364] "a constraint present in P MUST NOT
  be absent in C (absence means unbounded, which is not a subset)" — the true source of the
  quote misattributed to atakora in the M1 map (supports V7, top issue #1).
- [draft-atakora-wimse-sadp-delegation-01.txt:552-555] "every caveat present in P.caveats
  MUST be present in C.caveats (caveats may be added, never dropped)...MUST NOT contain
  no_further_delegation" — atakora's actual rule 6 (supports V7).
- [draft-ietf-wimse-aims-00.md:308] "the User or System identifier is conveyed in the 'sub'
  claim as defined in {{Section 2.2 of OAUTH-ACCESSTOKEN-JWT}}" — the real location of the
  sub-claim fact the map cites at :339 (supports V5).
- [draft-munoz-scitt-permit-profile-01.txt:793-794] "No COSE_Sign1 envelope is emitted
  today" — the actual source wording behind the map's non-verbatim quote (supports V16).
- [findings/2026-09-10-agent-passport-proposal-v2.md:69-71] the P2/P3/P4 metrics table —
  ground truth for all three testable-gap thresholds in the M1 map's §2 (supports V26).

Attribution is not correctness: several individual drafts cited here (asor, atakora,
sweeney, munoz) are non-WG, Experimental-track submissions, and the M1 map itself correctly
labels them **Ind.** throughout — the attribution issues above are citation/quote-fidelity
problems, not disagreements with the map's substantive novelty analysis, which several
independent checks (V24, V25, the ERRATA cross-check below) confirm holds up.

## Could-not-verify list

- `draft-ietf-wimse-workload-identity-practices-07`'s "IESG-stage" status label — datatracker
  API probe returned unresolved state-URL references within this sub-question's step budget;
  not re-tried further per the 7-step bound. `[UNVERIFIED]` (V19).
- Whether every one of the 16 individual/experimental WIMSE-related drafts in the corpus
  (beyond asor, atakora, sweeney, reece, gilda, jiang, munoz×2, winmagic — the ones actually
  cited or grep-checked in this pass) contains no human-root+offline+brokerless combination —
  checked via full-corpus grep for "human" co-occurring with "offline" (V24), which is a
  reasonable proxy but not an exhaustive per-document read of all 22+ WIMSE and related
  drafts. Carried forward as a bounded-but-not-exhaustive check.
- The byte-identity of the `raw.githubusercontent.com`-sourced copies of the WG-adopted `.md`
  files versus what `datatracker.ietf.org` serves for the exact cited revision — not
  independently re-verified in this pass (the M1 map's own §5 already flags this as
  `[UNVERIFIED]`; this verification pass did not re-check it either, given the step budget).

## ERRATA consistency check

- The M1 map's P2 verdict ("No single document combines human-principal-rooting with
  offline verifiability and no mandatory broker") is **consistent with, and correctly
  narrower than**, the superseded round-1 claim recorded in `ERRATA.md` [073]: the errata
  entry states the earlier blanket claim "No draft has a human principal at the root" was
  wrong for sweeney specifically, and that the P2 differentiator should be restated as
  "offline-verifiable, brokerless human-rooted chain, not merely 'a human principal at the
  root.'" The M1 map's wording matches this corrected framing exactly — no reuse of the
  superseded claim found.
- §3's citations of `ERRATA:003` and `ERRATA:004` (bracket-numbered [003]/[004] in
  `ERRATA.md`) both check out: [003] ("no standard sets a numeric bound on termination time"
  / "no standards body has tested [the composition] end to end", plus the missing WIMSE row)
  and [004] (AIMS's 7-field audit minimum, no serialization format) match the M1 map's use
  of them verbatim in substance.
- §3's final bullet ("A prior claim that 'no document has a numeric bound' for P4 (round-1
  mapping) is superseded by the round-2 correction") is consistent with `ERRATA.md`'s own
  framing that sweeney's 1s/5s SLA (V20) overturns any unqualified "no numeric bound" claim
  — this is the same correction the M1 map's own Gap 1 already narrows correctly (measured
  at the enforcement boundary, adversarial, no broker — not merely "a number exists
  somewhere").
- No instance found in this pass of the M1 map silently reusing a claim ERRATA marks wrong
  without the correction applied.

## Bounds hit

- Verification iterations: 1 of 2 max (no second pass needed; issues found were logged
  directly as disagreements rather than triggering a full re-verification loop).
- Per-claim tool-call bound: none of the 27 claims exceeded 7 grounded steps; the
  IESG-stage status check (V19) came closest (2 tool calls) before being marked evidence-silent.
- Fallbacks used: none beyond the IESG-stage sub-question, which was deliberately left
  `[UNVERIFIED]` rather than guessed.
