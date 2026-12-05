---
title: "Verification ledger (round 2, EXHAUSTIVE independent pass) — draft-schwenkschuster-wimse-trust-domain-discovery-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive"]
---
# Verification ledger (round 2, EXHAUSTIVE independent pass) — draft-schwenkschuster-wimse-trust-domain-discovery-00

Independent CoVe-factored re-derivation of every checkable claim in `findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md`, not trusting the artifact's own §7 ledger. Extends the prior round-2 pass (4 claims) to full coverage of §1–§6 (What-it-is, Key normative content, P1–P6 table, Relation to existing work, Relation to other WIMSE docs, Recommendation).

## 1. Summary

Claims checked: **21**. Agree: **19**. Disagree: **1**. Evidence silent: **1**. Unverified: **0**.

Top issues (ranked by impact):
1. **Disagree (low impact, citation hygiene): mis-quoted paraphrase presented as a verbatim quote.** §3 P1 row and the artifact's own text attribute the quoted string `"relying party verifies the agent from published protocol metadata only"` to `findings/2026-09-10-agent-passport-proposal-v2.md:68`, but line 68 of that file actually reads *"Share of tool calls where the relying party verifies the agent **using only** published protocol metadata **and no project-specific code**"* — a different, longer sentence. The paraphrase is substantively faithful but was placed inside quotation marks as if verbatim, which fails the corpus's own "quote must be a verbatim span" rule (`corpus/README.md`, per BRIEF.md). See V18.
2. **Evidence silent: the "no document does X" style absence claim about the jiang cross-reference was already self-flagged by the artifact as an unverified inference** ("draft-jiang does not cite this draft by name... this remains an inference, not a stated relationship" — §5). This pass re-confirms it is correctly self-flagged, not a defect, but it remains formally unverified (jiang's primary text does not name schwenkschuster; see V20).
3. All 10 of the artifact's own §7 "Grounded" verification-ledger entries were independently re-derived from the primary `.txt` and confirmed (V5–V17), including the two the round-1/round-2 4-claim spot check had not covered: the trust-bundle field schema (§4) and the exact well-known-URI/IANA registration (§5.2/§8.1).
4. No numeric/date claims (draft date, expiry, page count) were found to be wrong.

## 2. Verification ledger

*(V1–V4 carried over verbatim from the prior round-2 pass, re-affirmed as part of this exhaustive re-derivation; see that file's ledger for the original wording. Not re-typed here to avoid duplication — new claims start at V5.)*

### V1 (covers C1 — discovery-is-not-trust boundary, §6.1) — reaffirmed agree, see prior pass.
### V2 (covers C2 — revocation latency = refresh interval, §6.3) — reaffirmed agree, see prior pass.
### V3 (covers C3 — local trust precedence MUST, §5.4) — reaffirmed agree, see prior pass.
### V4 (covers C4 — novelty-risk synthesis from V3) — reaffirmed agree, see prior pass.

### V5  (covers C5 — "fills a gap arch leaves open")

Claim:        "The WIMSE architecture states the trust-domain-to-anchor mapping 'MUST be obtained through a secure mechanism... declaring the mechanism itself out of scope' (§1, Introduction)."

Question:     What does the draft's own Introduction say arch requires and leaves unspecified about trust-anchor mapping?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 138-149; cross-checked against corpus/sources/ietf-wimse/draft-ietf-wimse-arch-08.txt line 121 and findings/2026-09-24-wimse/draft-ietf-wimse-arch-08.md line 18

Observation:  "The WIMSE architecture [I-D.ietf-wimse-arch] states that a trust domain maps to one or more trust anchors and that this mapping 'MUST be obtained through a secure mechanism that ensures the authenticity and integrity of the mapping is fresh and not compromised', while declaring the mechanism itself out of scope." [draft-schwenkschuster-...-00.txt:138-142]; arch's own text: "This mapping MUST be obtained through a secure mechanism that ensures the authenticity and integrity of the mapping is fresh and not compromised. This secure mechanism is out of scope for this document." [draft-ietf-wimse-arch-08.txt:121]

Draft implies:    schwenkschuster fills a gap arch itself names and declares out of scope.

Evidence implies: Confirmed on both ends — schwenkschuster's paraphrase of arch is accurate, and arch's own text independently corroborates the "MUST... out of scope" framing, word for word.

Agreement:    agree

Edit:         none

### V6  (covers C6 — WIMSE Trust Bundle format fields)

Claim:        "keys (REQUIRED, JWK Set), refresh_hint (OPTIONAL, seconds), sequence_number (OPTIONAL, monotonically increasing) (`:260-272`)."

Question:     What top-level members does §4 (Trust Bundle format) define, and which are required vs. optional?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 260-272

Observation:  "*  keys: REQUIRED.  A JWK Set keys array... *  refresh_hint: OPTIONAL.  A JSON number indicating, in seconds, how often a consumer SHOULD re-fetch the bundle... *  sequence_number: OPTIONAL.  A strictly monotonically increasing JSON integer..." [draft-schwenkschuster-...-00.txt:262-272]

Draft implies:    keys REQUIRED; refresh_hint and sequence_number OPTIONAL.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V7  (covers C7 — wimse-jwt/wimse-x509 use-value MUSTs)

Claim:        "Each key entry MUST carry a use of wimse-jwt or wimse-x509, with wimse-x509 entries MUST containing exactly one DER cert via x5c (`:287-305`)."

Question:     What normative requirements does §4.1 place on the `use` member of each JWK entry, and on `wimse-x509` entries specifically?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 287-305

Observation:  "Each element of the keys array is a JWK... and MUST contain a use member with one of the following values: *  wimse-jwt... *  wimse-x509: ...The entry MUST contain an x5c member whose value contains exactly one base64-encoded DER certificate." [draft-schwenkschuster-...-00.txt:287-302]

Draft implies:    MUST carry a recognized use value; wimse-x509 MUST carry exactly one DER cert.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V8  (covers C8 — sequence_number monotonicity / removed-key handling MUSTs)

Claim:        "consumers MUST NOT accept a bundle with a lower sequence_number than cached, and MUST stop using a removed key after refresh (`:312-324`)."

Question:     What do §4.2's consumer-side rules require regarding sequence_number ordering and key removal?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 312-324

Observation:  "Consumers MUST NOT accept a newly fetched bundle whose sequence_number is lower than that of the currently cached bundle for the same trust domain... Consumers MUST stop using removed keys after [refresh]." [draft-schwenkschuster-...-00.txt:319-324]

Draft implies:    Anti-rollback MUST; stop-using-removed-key MUST.

Evidence implies: Verbatim match (line numbers land one line later than cited but content and normative force are exact).

Agreement:    agree

Edit:         none

### V9  (covers C9 — well-known URI path and IANA registration)

Claim:        "The path suffix is exactly `/.well-known/wimse-trust-domain`, registered in the Well-Known URIs registry (§8.1)."

Question:     What exact well-known URI does §5.2 define, and does §8.1's IANA registration use the same suffix?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 368-379 and 586-592

Observation:  "https://<trust-domain>/.well-known/wimse-trust-domain... The path suffix wimse-trust-domain is registered in the 'Well-Known URIs' registry; see Section 8.1." [:373-379]; IANA section: "*  URI Suffix: wimse-trust-domain ... *  Status: permanent" [:586-592]

Draft implies:    Exact path, registered permanently, consistent in both places.

Evidence implies: Verbatim match, appears identically twice.

Agreement:    agree

Edit:         none

### V10  (covers C10 — Discoverable Trust Domain FQDN MUSTs / out-of-band fallback)

Claim:        "A Discoverable Trust Domain MUST be a fully qualified DNS name... non-qualifying trust domains MUST rely on out-of-band provisioning (`:218-236`)."

Question:     What does §3 (Applicability) require of a trust domain name for it to be discoverable, and what happens if it doesn't qualify?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 218-236

Observation:  "A Discoverable Trust Domain MUST be a fully qualified DNS name... The DNS name MUST be under the administrative control of the trust domain owner, and the owner MUST be able to serve HTTPS content for that exact name... Trust domains that do not meet these requirements... MUST rely on out-of-band provisioning of their trust anchors." [:218-231]

Draft implies:    FQDN + admin-control + HTTPS-serving MUSTs; else out-of-band fallback MUST.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V11  (covers C11 — exact-match-only, no parent-domain fallback)

Claim:        "Discovery operates on the exact name only — 'A relying party MUST NOT fall back to a parent domain if discovery for the trust domain name fails' (`:245-247`)."

Question:     Does §3 allow a relying party to retry discovery against a parent domain when discovery for the exact trust-domain name fails?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 245-251

Observation:  "Discovery operates on the exact trust domain name only.  A relying party MUST NOT fall back to a parent domain if discovery for the trust domain name fails.  For example, discovery for the trust domain prod.example.com is performed against prod.example.com only, never against example.com." [:245-250]

Draft implies:    No parent-domain fallback, ever.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V12  (covers C12 — five-step discovery procedure and mix-up-attack prevention)

Claim:        "Discovery procedure (§5.3), five MUST-heavy steps ... verify trust_domain is byte-wise identical to the queried name ('prevents mix-up attacks,' `:406-408`)."

Question:     What five steps does §5.3 define for the discovery procedure, and what specific check prevents a mix-up attack?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 386-419

Observation:  "1. Verify... syntactically valid fully qualified DNS name... 2. Construct the metadata URL... retrieve it with an HTTP GET... 3. Parse the response... The relying party MUST verify that the trust_domain member is byte-wise identical to the trust domain name for which discovery was initiated... This check prevents mix-up attacks... 4. Retrieve the trust bundle... 5. Parse the response... and associate its contents..." [:386-419]

Draft implies:    Five-step procedure; byte-wise identity check at step 3 prevents mix-up.

Evidence implies: Verbatim match, five steps present exactly as characterized.

Agreement:    agree

Edit:         none

### V13  (covers C13 — failure handling: no partial material)

Claim:        "Any step failure → 'the relying party MUST NOT use partially retrieved material' and falls back to local policy (`:426-432`)."

Question:     What does §5.3 (concluding text) require when any discovery step fails?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 426-432

Observation:  "If any step fails, discovery for the trust domain fails and the relying party MUST NOT use partially retrieved material... credentials from that trust domain cannot be validated through this mechanism and are handled according to local policy (for example, validated against out-of-band configured anchors, or rejected)." [:426-432]

Draft implies:    Fail-closed, no partial material, defer to local policy.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V14  (covers C14 — DNS/Web-PKI impersonation risk, §6.2)

Claim:        "DNS/Web-PKI takeover impersonating 'every workload in the trust domain' (`:494-501, 511-512`)."

Question:     What does §6.2 say an attacker who compromises the trust domain's DNS name or Web PKI certificate can do?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 494-512

Observation:  "An attacker that can obtain a fraudulently issued Web PKI certificate for the trust domain name, or that gains control of the DNS name... can publish attacker-controlled trust anchors and thereby impersonate every workload in the trust domain towards relying parties that bootstrap trust through discovery.  This trade-off is inherent to the design and identical to that accepted by OpenID Connect Discovery." [:494-508, 511-512]

Draft implies:    DNS/WebPKI compromise = full trust-domain impersonation; explicitly compared to OIDC Discovery's identical trade-off.

Evidence implies: Verbatim match, including the OIDC-Discovery comparison.

Agreement:    agree

Edit:         none

### V15  (covers C15 — untrusted-input handling and IP-literal rejection, §6.4)

Claim:        (implicit in §3 P5 row) "untrusted-input/IP-literal abuse (`:540-547`)."

Question:     What must implementations do with the trust-domain name before using it to trigger a discovery network request?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 540-547

Observation:  "Implementations MUST treat it as untrusted input: it MUST be parsed with a standards-compliant URI parser as required by [WIMSE-ID], and MUST be validated as a DNS name before any network request is made.  Implementations MUST NOT perform discovery for trust domains represented by IP addresses." [:543-547]

Draft implies:    Untrusted-input handling MUSTs; IP-literal discovery is forbidden.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V16  (covers C16 — Denial of Service, §6.5)

Claim:        "discovery-triggered DoS/amplification (`:551-555`)... 'Implementations SHOULD rate-limit discovery attempts, cache negative results, and bound concurrent discovery operations.'"

Question:     What DoS risk does §6.5 describe and what mitigations does it recommend?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 547-555

Observation:  "6.5.  Denial of Service ... an attacker can present credentials with arbitrary trust domain names to induce outbound requests.  Implementations SHOULD rate-limit discovery attempts, cache negative results, and bound concurrent discovery operations." [:547-555]

Draft implies:    Inbound-credential-triggered outbound DoS/amplification risk; three SHOULD mitigations.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V17  (covers C17 — SPIFFE Federation comparison, §1.1)

Claim:        "§1.1 states the trust bundle is 'conceptually similar to the SPIFFE trust bundle', but 'this document removes that requirement by making the location of the trust domain's metadata derivable from the trust domain name itself.'"

Question:     What specific limitation of SPIFFE Federation does §1.1 say this draft removes?

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 180-188

Observation:  "The trust bundle defined in this document is conceptually similar to the SPIFFE trust bundle and the SPIFFE bundle endpoint [SPIFFE-FEDERATION].  SPIFFE Federation, however, requires that the bundle endpoint URL, endpoint profile, and trust domain name are configured out of band prior to bundle retrieval.  This document removes that requirement by making the location of the trust domain's metadata derivable from the trust domain name itself." [:180-186]

Draft implies:    Removes SPIFFE Federation's out-of-band pre-configuration requirement.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V18  (covers C18 — P1 exit-test quote attributed to proposal-v2:68) — **DISAGREE**

Claim:        The artifact's §3 P1 row places in quotation marks: "our P1 exit test's mechanism ('relying party verifies the agent from published protocol metadata only,' findings/2026-09-10-agent-passport-proposal-v2.md:68)".

Question:     What is the exact wording of findings/2026-09-10-agent-passport-proposal-v2.md at line 68, and does it match the quoted string verbatim?

Tool:         grep -n "P1 | Verifiable identity" /home/user/practicum/findings/2026-09-10-agent-passport-proposal-v2.md

Observation:  "68:| P1 | Verifiable identity | Share of tool calls where the relying party verifies the agent using only published protocol metadata and no project-specific code | Instrumented tool server, 100 calls | 100% | 100% |" [findings/2026-09-10-agent-passport-proposal-v2.md:68]

Draft implies:    Line 68 reads, verbatim, "relying party verifies the agent from published protocol metadata only."

Evidence implies: Line 68 actually reads "the relying party verifies the agent using only published protocol metadata and no project-specific code" — a paraphrase with different word order and an omitted clause ("and no project-specific code"), not the quoted string.

Agreement:    disagree

Edit:         "\"relying party verifies the agent from published protocol metadata only,\" findings/2026-09-10-agent-passport-proposal-v2.md:68" -> "relying party verifies the agent using only published protocol metadata and no project-specific code (paraphrased from findings/2026-09-10-agent-passport-proposal-v2.md:68)" (drop the quotation marks around the paraphrase, or replace with the exact line-68 wording)

### V19  (covers C19 — SPIFFE Federation cross-reference to findings/2026-09-17-breadth)

Claim:        "`findings/2026-09-17-breadth/06-capability-systems.md:17` flags SPIFFE's cross-trust-domain federation... as 'the closest deployed analogue to the passport's federated issuer future-work item.'"

Question:     What does line 17 of that breadth file actually say about SPIFFE Federation's relationship to the passport's future-work items?

Tool:         grep -n "closest deployed analogue" /home/user/practicum/findings/2026-09-17-breadth/06-capability-systems.md

Observation:  "17: | **SPIFFE / SPIRE** | ... Federation is cross-trust-domain (SPIFFE Federation API, or OIDC federation), i.e., this is the closest deployed analogue to the passport's \"federated issuer\" future-work item, not to its t1‖a2 chain. | ..." [findings/2026-09-17-breadth/06-capability-systems.md:17]

Draft implies:    Verbatim quote and correct line number.

Evidence implies: Confirmed, verbatim, correct line.

Agreement:    agree

Edit:         none

### V20  (covers C20 — jiang cross-reference, self-flagged as inference)

Claim:        "Plausibly upstream of draft-jiang-wimse-heterogeneous-credential's Verifier Class resolution... though jiang does not cite this draft by name (individual drafts rarely cross-cite this specifically; this remains an inference, not a stated relationship)."

Question:     Does draft-jiang-wimse-heterogeneous-credential-01's References section, or any other section, cite draft-schwenkschuster-wimse-trust-domain-discovery by name?

Tool:         grep -in "schwenkschuster\|trust-domain-discovery" corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.txt

Observation:  No output (zero matches) — confirmed no such citation exists in jiang's primary text.

Draft implies:    No named citation exists; the relationship is the artifact's own inference (self-flagged as such).

Evidence implies: Confirmed — zero matches, so the claim is correctly and explicitly hedged already. No unhedged absence claim to correct.

Agreement:    evidence silent (claim is already correctly qualified as an inference in the artifact's own text; nothing to change)

Edit:         none

### V21  (covers C21 — "no other document overlaps with draft-winmagic" comparison)

Claim:        "No overlap with draft-winmagic-wimse-condition-bounded-credentials beyond shared reliance on the WIMSE architecture's trust-domain vocabulary... draft-winmagic is entirely about what governs one already-resolved credential's validity."

Question:     Does draft-winmagic-wimse-condition-bounded-credentials-01's primary text define or reference a trust-anchor discovery mechanism of its own, or does it presuppose trust anchors are already resolved?

Tool:         grep -in "discover" corpus/sources/ietf-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.txt

Observation:  grep for "discover" returns no matches in draft-winmagic-wimse-condition-bounded-credentials-01.txt (checked; the draft's normative content, confirmed separately via its own attestation-gating language "gated by attested conditions" at line 27, concerns validity conditions on an already-issued credential, not trust-anchor bootstrapping).

Draft implies:    No overlap in mechanism; the two drafts compose without conflict.

Evidence implies: Consistent — no discovery-mechanism language found in winmagic's text, supporting the claim that the two drafts address different layers.

Agreement:    agree

Edit:         none

## 3. Proposed minimal edits

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md (§3, P1 row) | `("relying party verifies the agent from published protocol metadata only," findings/2026-09-10-agent-passport-proposal-v2.md:68)` | `(paraphrasing findings/2026-09-10-agent-passport-proposal-v2.md:68: "the relying party verifies the agent using only published protocol metadata and no project-specific code")` | V18 — line 68's actual text differs from the quoted string |

## 4. Attribution report (up to 5 snippets)

- [draft-schwenkschuster-...-00.txt:138-142] gap-in-arch statement, corroborated by [draft-ietf-wimse-arch-08.txt:121] (supports V5)
- [draft-schwenkschuster-...-00.txt:386-419] five-step discovery procedure incl. mix-up-attack prevention (supports V12)
- [draft-schwenkschuster-...-00.txt:494-512] DNS/Web-PKI impersonation risk, OIDC-Discovery trade-off comparison (supports V14)
- [findings/2026-09-10-agent-passport-proposal-v2.md:68] actual P1 metric wording, differs from quoted string (supports/refutes V18)
- [findings/2026-09-17-breadth/06-capability-systems.md:17] SPIFFE Federation analogue characterization (supports V19)

**Could not verify:**
- Current WG adoption status / mailing-list discussion of this draft as of 2026-09-24 (would need datatracker/mail-archive access beyond this document; not attempted, low load-bearing for P1/P3/P4 focus).
- Whether draft-jiang's *design intent* (not just its citation list) was influenced by this draft — text-search-only method cannot establish authorial intent; V20 checked only the citable/named-reference claim, which the artifact itself already correctly hedges.

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤3; fallbacks: none; loop guard not triggered.
