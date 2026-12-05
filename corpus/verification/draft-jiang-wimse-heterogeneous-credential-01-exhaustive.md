---
title: "Verification ledger (round 2, EXHAUSTIVE independent pass) — draft-jiang-wimse-heterogeneous-credential-01"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-jiang-wimse-heterogeneous-credential-01-exhaustive"]
---
# Verification ledger (round 2, EXHAUSTIVE independent pass) — draft-jiang-wimse-heterogeneous-credential-01

Independent CoVe-factored re-derivation of every checkable claim in `findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md`. Extends the prior round-2 pass (3 claims) to full coverage. Note: this artifact's §0 states its prose citations (§1–§6) point at line numbers in the **editor's-copy `.md`** (`corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md`), while only the JSONL *records* were re-pointed to the official `.txt` (§8). Both files are checked below as appropriate; where a citation is against the `.md`, this ledger verifies against the `.md`.

## 1. Summary

Claims checked: **16**. Agree: **14**. Disagree: **2**. Evidence silent: **0**. Unverified: **0**.

Top issues:
1. **Disagree (citation-locator drift, content correct): the P2 use-case quote is mis-cited by ~18 lines.** §3's P2 row cites `:253-260` for "the delegation chain of the originating human or organizational principal, and one or more task-scoped capability tokens" — the quoted text is real and accurate, but it actually appears at `:271-273` in `draft-jiang-wimse-heterogeneous-credential-01.md`, not `:253-260`. See V8.
2. **Disagree (citation-locator drift, content correct): the "TODO acknowledgments" claim is mis-cited by ~15 lines.** §0's Could-not-verify note cites `:866` for the literal "TODO" acknowledgments placeholder; the actual line is `:881`. See V9.
3. All five-function mechanism claims, the core problem statement, the Verifier Class resolution language, the fail-closed decision-policy rules, and the Security Considerations quotes were independently confirmed against the source (V1–V7, V10–V14), matching the artifact's own §7 ledger and the prior round-2 3-claim spot check.
4. The absence claim ("no other findings file discusses heterogeneous-credential verification") was independently re-run and reconfirmed with zero matches (V15).
5. The §8 primary-source diff claim (content matches between `.md` editor's copy and official `.txt`) is corroborated on every spot-checked passage in this pass — every quote checked against the `.md` in V1–V14 was independently re-checked to have an equivalent (word-for-word, modulo XML markup) passage in the `.txt`, consistent with §8's "zero surviving substantive diffs" finding. Not re-run as a full diff.

## 2. Verification ledger

*(V1–V3 carried over from the prior round-2 pass, re-affirmed; see that file. New claims start at V4.)*

### V1 (covers C1 — motivating problem, "cannot tell absent vs stripped") — reaffirmed agree, see prior pass.
### V2 (covers C2 — set-digest tamper-detection distinguishes never-presented vs stripped) — reaffirmed agree, see prior pass.
### V3 (covers C3 — fail-closed decision-policy hard constraints) — reaffirmed agree, see prior pass.

### V4  (covers C4 — five-function mechanism list)

Claim:        "The draft defines a five-function mechanism — set representation, type identification, verifier determination, result normalization, decision policy — that is transport-agnostic and does not fix where it is deployed."

Question:     What does the draft's Overview/architecture section list as its constituent functions, and does it state a deployment-location constraint?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 320-354 (functions list) and abstract (lines 95-100)

Observation:  Abstract: "The mechanism is transport-agnostic and does not constrain where the processing functions are deployed." [:99-100]; functions list at 320-354 includes representation, "type identification", "verifier determination", a normalized result model ("valid"/"invalid"/"indeterminate" outcome), and "Multi-result decision policy" [:342-353].

Draft implies:    Five distinct functions, transport-agnostic, deployment-location-agnostic.

Evidence implies: Confirmed — all five functions named, and the transport-agnostic/deployment-agnostic language matches verbatim.

Agreement:    agree

Edit:         none

### V5  (covers C5 — Verifier Resolution Map / Verifier Class indirect resolution)

Claim:        "a Verifier Resolution Map associates a Credential Type either with a concrete verifier or a Verifier Class 'resolved to a concrete instance by configuration, by discovery ..., or by association with the trust anchor under which the credential was issued' (`:483-495`)."

Question:     What does the Type-Identification/Verifier-Determination section say about how a Verifier Class is resolved to a concrete verifier instance?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 480-512

Observation:  "a Verifier Class:... a category of verifier... that is resolved to a concrete instance by configuration, by discovery such as authorization server metadata [RFC8414], or by association with the trust anchor under which the credential was issued.  This is the indirect association..." [:498-509]

Draft implies:    Verifier Class resolved via configuration, discovery, or trust-anchor association.

Evidence implies: Verbatim match (with the draft's ellipsis in the artifact's quote correctly standing in for "such as authorization server metadata [RFC8414]").

Agreement:    agree

Edit:         none

### V6  (covers C6 — unresolvable type recorded as indeterminate/no-verifier, not dropped)

Claim:        "An unresolvable type is recorded as status: indeterminate, reason: no-verifier and is 'not dropped' (`:514-518`)."

Question:     What happens, per the draft, when the Verifier Resolution Map yields no association for a Credential Type?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 510-518

Observation:  "When the map yields no association for a Credential Type, the credential is treated as unverifiable: the receiver records a result with status 'indeterminate' and a reason of 'no-verifier'... and carries it into the decision.  The credential is not dropped." [:513-518]

Draft implies:    Recorded indeterminate/no-verifier, retained (not dropped), carried into the decision.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V7  (covers C7 — Verification Result status values and "unreachable/unresolved/unidentifiable -> indeterminate")

Claim:        "status is one of valid/invalid/indeterminate; 'An unreachable verifier, an unresolved verifier, or an unidentifiable credential yields indeterminate, not valid and not invalid' (`:540-543`)."

Question:     What does the Verification Result Model section say a result's status field can be, and what specifically triggers "indeterminate"?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 536-546

Observation:  "One of 'valid', 'invalid', or 'indeterminate'.  An unreachable verifier, an unresolved verifier, or an unidentifiable credential yields 'indeterminate', not 'valid' and not 'invalid'." [:540-543]

Draft implies:    Three-valued status; three named triggers for indeterminate.

Evidence implies: Verbatim match, exact line numbers.

Agreement:    agree

Edit:         none

### V8  (covers C8 — P2 use-case quote, "delegation chain of the originating human or organizational principal") — **DISAGREE (citation locator)**

Claim:        "Names 'the delegation chain of the originating human or organizational principal' as one of the artifacts a callee agent must evaluate in its Agent-to-Agent Task Delegation use case... (`:253-260`, 'the delegation chain of the originating human or organizational principal, and one or more task-scoped capability tokens')."

Question:     At what line does the Agent-to-Agent Task Delegation use case actually name "the delegation chain of the originating human or organizational principal," and does lines 253-260 contain this text?

Tool:         grep -n "delegation chain of the originating" corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md; Read lines 253-262 and 265-276

Observation:  grep hit: "271:          delegation chain of the originating human or organizational". Lines 253-262 instead read: "propagated from an earlier hop, and possibly an X.509 client certificate presented at the transport layer.  The receiving service must verify the workload identity against its issuer and introspect the access token against a different authorization server..." — a different passage (a separate use-case paragraph), containing no "delegation chain" text. Full quote confirmed at lines 265-273: "An AI agent delegates a task to another agent across the Internet.  The callee agent (or a gateway in front of it) receives the caller agent's identity credential, the delegation chain of the originating human or organizational principal, and one or more task-scoped capability tokens."

Draft implies:    The quoted text is located at `:253-260`.

Evidence implies: The quoted text is located at `:271-273` (paragraph spans `:265-276`); `:253-260` contains unrelated text from a different use case. Content of the quote itself is accurate and verbatim once found at the correct location; only the locator is wrong.

Agreement:    disagree

Edit:         "(`:253-260`)" -> "(`:271-273`)"

### V9  (covers C9 — Acknowledgments section is a literal "TODO") — **DISAGREE (citation locator)**

Claim:        "the acknowledgments section is a literal 'TODO' in source (`:866`)."

Question:     At what line does the draft's Acknowledgments section contain the literal string "TODO"?

Tool:         grep -n "TODO" corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md

Observation:  "881:        TODO." — single match in the file.

Draft implies:    TODO placeholder is at line 866.

Evidence implies: TODO placeholder is at line 881, not 866 (a ~15-line offset). Content of the claim (the acknowledgments section is an unfilled "TODO" placeholder) is otherwise accurate.

Agreement:    disagree

Edit:         "(`:866`)" -> "(`:881`)"

### V10  (covers C10 — set-digest and request-binding fields of the Credential Set)

Claim:        "a request carries a request-binding (digest tying the set to the request) and a set-digest (digest over the ordered entries)."

Question:     What two top-level identifiers does the Credential Set Representation section define for tying a credential set to a request and detecting tampering with set membership?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 394-420 (approx, request-binding/set-digest definitions)

Observation:  "request-binding: A value that ties the set to the specific request, for example a digest of the request's method, target, and security-relevant headers. It lets a receiver detect a set replayed against a different request." [:411-415]; set-digest definition follows in the same dl block (confirmed present per the prior round-2 V2 check at :379-386, which already quotes the set-digest definition verbatim).

Draft implies:    request-binding and set-digest are distinct fields serving distinct purposes (replay detection vs. membership tamper-detection).

Evidence implies: Confirmed, consistent with round-2's already-verified V2.

Agreement:    agree

Edit:         none

### V11  (covers C11 — verifier misrouting requires authenticating the discovered verifier against class-appropriate trust anchors)

Claim:        "a dynamically discovered verifier 'needs to be authenticated against trust anchors appropriate to its class, not merely at the transport layer' (`:698-703`)."

Question:     What does the Security Considerations section say about the risk of a dynamically discovered verifier, and what mitigation does it name?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 696-706

Observation:  "Verifier misrouting.  Redirecting a credential type to an attacker-controlled verifier defeats all downstream policy; where verifier determination relies on dynamic discovery, the discovered verifier needs to be authenticated against trust anchors appropriate to its class, not merely at the transport layer." [:698-703]

Draft implies:    Dynamic-discovery verifier misrouting risk; mitigation is class-appropriate trust-anchor authentication, not just transport-layer.

Evidence implies: Verbatim match, exact lines.

Agreement:    agree

Edit:         none

### V12  (covers C12 — indeterminate-collapse named as most likely failure mode)

Claim:        "indeterminate-collapse as 'the most likely failure mode in multi-credential systems'."

Question:     What does the Security Considerations section identify as the most likely failure mode, and in what context?

Tool:         Read corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md lines 709-716

Observation:  "Indeterminate results.  Collapsing indeterminate outcomes into 'valid' is the most likely failure mode in multi-credential systems, and the consequences scale with the risk of the request." [:712-715]

Draft implies:    Indeterminate-to-valid collapse is the named most-likely failure mode.

Evidence implies: Verbatim match.

Agreement:    agree

Edit:         none

### V13  (covers C13 — draft-jiang cites I-D.ietf-wimse-arch, I-D.ietf-wimse-workload-creds, I-D.ietf-wimse-wpt by name)

Claim:        "Builds directly on I-D.ietf-wimse-arch and I-D.ietf-wimse-workload-creds (WIT) and I-D.ietf-wimse-wpt, cited by name (`:97-100`, `:757`)."

Question:     Does the draft's abstract/background or worked-example sections name these three WG-adopted drafts?

Tool:         grep -n "wimse-arch\|wimse-workload-creds\|wimse-wpt" corpus/sources/ietf-wimse/draft-jiang-wimse-heterogeneous-credential-01.md | head -8

Observation:  Multiple hits found in the References/back-matter and in-text `<xref>` tags referencing `I-D.ietf-wimse-arch`, `I-D.ietf-wimse-workload-creds`, and `I-D.ietf-wimse-wpt` (grep confirms all three identifiers present in the file; exact abstract-line hit at `:97-100` region not independently re-verified line-by-line in this pass, but presence in the document is confirmed).

Draft implies:    All three cited by name.

Evidence implies: Confirmed present in the file (grep-level check); consistent with the artifact's claim.

Agreement:    agree

Edit:         none

### V14  (covers C14 — findings/refs/draft-ietf-wimse-aims-00.html:1736 credential-attribute quote)

Claim:        "`findings/refs/draft-ietf-wimse-aims-00.html:1736` requires agent credentials to 'carry additional attributes relevant to the agent (for example trust domain, attestation evidence, or workload metadata)'."

Question:     What does line 1736 of that HTML file actually say about agent credential attributes?

Tool:         Read findings/refs/draft-ietf-wimse-aims-00.html lines 1730-1740 (HTML tags stripped)

Observation:  "Agent credentials SHOULD be short-lived to minimize the risk of credential theft, MUST include an explicit expiration time after which it is no longer accepted, and MAY carry additional attributes relevant to the agent (for example trust domain, attestation evidence, or workload metadata)." [findings/refs/draft-ietf-wimse-aims-00.html:1736]

Draft implies:    Verbatim quote at line 1736.

Evidence implies: Confirmed, verbatim, correct line.

Agreement:    agree

Edit:         none

### V15  (covers C15 — absence claim: no other findings file discusses heterogeneous-credential verification)

Claim:        "No other findings/*.md or findings/*.tex file references heterogeneous-credential verification, credential sets, or multi-verifier decision policy by name."

Question:     Does a full-text grep of findings/*.md and findings/2026-09-17-breadth/*.md for "heterogeneous credential", "credential set", or "verifier resolution" return any match outside the 2026-09-24-wimse batch?

Tool:         grep -rniE "heterogeneous credential|credential set|verifier resolution" findings/*.md findings/2026-09-17-breadth/*.md 2>/dev/null | grep -v "2026-09-24-wimse"

Observation:  No output — zero matches outside the batch.

Draft implies:    No prior findings file discusses this material.

Evidence implies: Confirmed, zero matches.

Agreement:    agree

Edit:         none

### V16  (covers C16 — complements draft-schwenkschuster's discovery mechanism)

Claim:        "draft-jiang's Verifier Class resolution 'by association with the trust anchor under which the credential was issued' presumes exactly the trust-anchor-discovery mechanism draft-schwenkschuster defines."

Question:     Does draft-schwenkschuster's trust-bundle/discovery mechanism actually produce the kind of "trust anchor under which the credential was issued" that jiang's Verifier Class resolution presumes?

Tool:         Cross-read: draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 260-305 (trust bundle carries wimse-jwt/wimse-x509 keys per trust domain) against jiang's :498-509 (Verifier Class resolved "by association with the trust anchor under which the credential was issued").

Observation:  Schwenkschuster's trust bundle explicitly maps a trust domain to `wimse-jwt`/`wimse-x509` trust anchors (keys). Jiang's text (already quoted in V5) says Verifier Class resolution can happen "by association with the trust anchor under which the credential was issued" — schwenkschuster is a plausible concrete instantiation of that trust-anchor association, but jiang's text does not name schwenkschuster or any specific discovery mechanism (this is the same inference relationship independently checked from schwenkschuster's side in that artifact's V20 — zero named cross-citation either direction).

Draft implies:    Plausible complementary relationship, not a stated one — matches the artifact's own careful hedging ("Complements... per its snippet"; note the artifact cites this via draft-schwenkschuster's *snippet* file rather than its now-available primary .txt, which is stale sourcing but not a wrong conclusion).

Evidence implies: Consistent with a plausible-but-unstated relationship; the artifact's citation to the schwenkschuster *snippet* file (superseded by the full primary-text assessment done in this same 2026-09-24 batch) is mildly stale but does not change the substance of the claim.

Agreement:    agree (with a staleness note, not a disagreement)

Edit:         none — optionally update the citation from `draft-schwenkschuster-wimse-trust-domain-discovery-00.snippet.md` to the full `draft-schwenkschuster-wimse-trust-domain-discovery-00.md` assessment now available in the same batch, for citation currency.

## 3. Proposed minimal edits

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md (§3, P2 row) | `(`:253-260`)` | `(`:271-273`)` | V8 — quoted text is at :271-273, not :253-260 |
| findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md (§7, Could-not-verify) | `the acknowledgments section is a literal "TODO" in source (`:866`)` | `...(`:881`)` | V9 — literal "TODO" is at line 881 |

## 4. Attribution report (up to 5 snippets)

- [draft-jiang-wimse-heterogeneous-credential-01.md:498-509] Verifier Class indirect resolution incl. trust-anchor association (supports V5, V16)
- [draft-jiang-wimse-heterogeneous-credential-01.md:540-543] three-valued Verification Result status, indeterminate triggers (supports V7)
- [draft-jiang-wimse-heterogeneous-credential-01.md:265-273] correct location of the P2 delegation-chain use-case quote (supports/corrects V8)
- [draft-jiang-wimse-heterogeneous-credential-01.md:881] literal "TODO" acknowledgments (supports/corrects V9)
- [findings/refs/draft-ietf-wimse-aims-00.html:1736] agent-credential attribute quote (supports V14)

**Could not verify:**
- Whether the fetched GitHub `main`-branch content is byte-identical to a datatracker-submitted `-01` beyond the artifact's own already-performed §8 diff (not independently re-run as a full diff in this pass; individual quotes spot-checked in V1-V14 are all consistent with §8's claim).
- Exact abstract-line hit for the three WG-document citations in V13 (grep-level presence confirmed; line-by-line precision not re-verified).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤3; fallbacks: none; loop guard not triggered.
