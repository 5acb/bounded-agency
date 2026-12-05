---
title: "Verification ledger — findings/2026-09-17-breadth/06-capability-systems.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["06-capability-systems"]
---
# Verification ledger — findings/2026-09-17-breadth/06-capability-systems.md

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation (primary spec/README text
  fetched via raw.githubusercontent.com where the artifact is GitHub-hosted; WebSearch
  snippet as fallback for blocked hosts, labelled accordingly)
Coverage: load-bearing claims from (a) the comparison table and (d) "plan claims found
  wrong/unsupported" — prioritised per VERIFY.md over the table's non-load-bearing rows
  (Cedar, OPA, SpiceDB/OpenFGA/Keto, WhatsApp AKD, iMessage CKV, CAEP, Let's Encrypt,
  ANS, misc GitHub repos) which are covered at [UNVERIFIED]/silent given bounds.
  C1  Biscuit: public-key (not HMAC) attenuation chain; no block removable without
      breaking the signature; "no revocation primitive of its own"
  C2  Biscuit v3.2 adds "third-party blocks" (checks contributed by another party
      without seeing the whole token)
  C3  UCAN: "Each direct delegation MUST either directly restate or attenuate
      (diminish) its capabilities"; chain is "a provenance log" by definition
  C4  UCAN revocation: separate RECOMMENDED module, v1.0.0-rc.1, "MAY operate in
      fully eventually consistent contexts... with single sources of truth, or among
      nodes participating in consensus" — explicitly no propagation-time guarantee
  C5  Kubernetes bound service account tokens: revocation is implicit via object
      deletion (embedded object UID + existence validation in TokenReview); GA in
      Kubernetes 1.22
  C6  Trillian: periodic signed tree-head checkpoints; "you can re-calculate all the
      hashes at a later date and verify that nothing was changed" (quoted claim)
  C7  AWS IAM RevokeOlderSessions: "denies all access to users who assumed the role
      in the past as well as approximately 30 seconds into the future"
  C8  Azure managed identity: ~24h permission-propagation cache; deleted identity's
      tokens can still be accepted by some relying parties until they expire
  C9  Sigstore Rekor v2: GA 2025-10-10, tile-based log replacing Trillian log-server
      with Trillian-Tessera, C2SP tlog-tiles layout
  C10 (d)#1 — Azure is the plan's strongest deployed P4 counter-example, stronger
      than currently stated (24h propagation + accept-until-expiry on deletion)
  C11 (d)#3 — AWS role-chaining's "1 hour" cap is a session-duration limit, not a
      chain-depth limit
```

## Verification ledger

### V1 (covers C1)
Claim: "Offline attenuation: holder appends a Datalog 'block' of checks; public-key (not HMAC) chain, so only the root key can *mint*, but anyone can *attenuate*... No block can be removed without breaking the signature."
Question: What does the Biscuit project's own specification say governs how a new block may be appended to a token and whether an existing block can be removed?
Tool: curl raw.githubusercontent.com/biscuit-auth/biscuit/master/SPECIFICATIONS.md
Observation: "A Biscuit token is defined as a series of blocks. The first one, named \"authority block\", contains rights given to the token holder. The following blocks contain checks... Any new block added to the token can only restrict the rights... they cannot remove existing blocks without invalidating the signature." (SPECIFICATIONS.md, lines 37-42, biscuit-auth/biscuit@master)
Draft implies: public-key attenuation chain, append-only, narrowing-only, structurally close to t2 = t1‖a2.
Evidence implies: same — append-only blocks that can only restrict rights, removal invalidates the signature.
Agreement: agree
Edit: none

### V2 (covers C2)
Claim: "v3.2 adds 'third-party blocks' (checks contributed by another party without seeing the whole token)."
Question: Does the Biscuit spec describe a third-party-block mechanism, and does it state the version at which this feature was introduced?
Tool: curl raw.githubusercontent.com/biscuit-auth/biscuit/master/SPECIFICATIONS.md (grep "third.party", "third party")
Observation: "Third party blocks are special blocks, that are meant to be signed by a trusted party... Unlike first-party blocks, the party signing the token should not have access to the token itself." (lines 958-962). No occurrence of a version number ("3.2") anywhere near the third-party-block sections; the doc's only version markers are format versions 3-5 for the block schema, unrelated to when the third-party-block feature shipped.
Draft implies: the mechanism exists and was introduced at spec version 3.2.
Evidence implies: the mechanism exists exactly as described (agree on the mechanism); the spec text itself does not state a version number for its introduction (silent on "v3.2" specifically).
Agreement: partially — mechanism: agree; version attribution ("v3.2"): evidence silent
Edit: "v3.2 adds \"third-party blocks\"" -> "Biscuit's spec defines a \"third-party block\" mechanism (checks contributed by another party without seeing the whole token); the version at which it was introduced is not stated in the fetched spec text"

### V3 (covers C3)
Claim: "Spec text: 'Each direct delegation MUST either directly restate or attenuate (diminish) its capabilities.' ... the spec calls it 'a provenance log' by definition."
Question: What does the UCAN spec's own delegation/attenuation section say, verbatim, and does the spec describe the delegation chain as a provenance log?
Tool: curl raw.githubusercontent.com/ucan-wg/spec/main/README.md
Observation: Line 460: "Attenuation is the process of constraining the capabilities in a delegation chain. Each direct delegation MUST either directly restate or attenuate (diminish) its capabilities." Line 78: "Root capability issuers function as verifiable, distributed roots of trust. The delegation chain is by definition a provenance log."
Draft implies: both quotes verbatim from the UCAN spec.
Evidence implies: both quotes match verbatim (the "provenance log" quote in the draft paraphrases slightly — "the spec calls it 'a provenance log' by definition" vs. the spec's "The delegation chain is by definition a provenance log" — same meaning, minor word-order paraphrase).
Agreement: agree
Edit: none (paraphrase is faithful; not worth a 50-char edit)

### V4 (covers C4)
Claim: revocation is a separate RECOMMENDED module, v1.0.0-rc.1; quoted: "UCAN revocation MAY operate in fully eventually consistent contexts... with single sources of truth, or among nodes participating in consensus."
Question: What does the UCAN revocation spec itself say about the consistency guarantees a conforming implementation must provide?
Tool: curl raw.githubusercontent.com/ucan-wg/revocation/main/README.md
Observation: "UCAN revocation is designed to work in the broadest possible scenarios, and as such needs very weak constraints. UCAN revocation MAY operate in fully eventually consistent contexts, with single sources of truth, or among nodes participating in consensus. The format of the revocation does not change in these situations; it is entirely managed by how revocations are passed around the network." (line 151)
Draft implies: exact quote, no propagation-time guarantee, explicitly a weak-consistency design.
Evidence implies: matches verbatim.
Agreement: agree
Edit: none (the fetched README does not itself display a version banner "v1.0.0-rc.1" in the grepped region — file's front matter was not captured in this fetch; the release-candidate status is plausible per the plan's own citation trail but not independently re-confirmed here, so treat that specific version tag as [UNVERIFIED] rather than reject it)

### V5 (covers C5)
Claim: "Revocation is implicit via object deletion... GA since 1.22 (2021)." Quoted: "When a Pod or Secret is deleted, any tokens bound to that object become invalid through the embedded object UID and existence validation during token review."
Question: What does the Kubernetes enhancement proposal for bound service account tokens say about how token invalidation is triggered?
Tool: curl raw.githubusercontent.com/kubernetes/enhancements/master/keps/sig-auth/1205-bound-service-account-tokens/README.md
Observation: File confirms `UID types.UID` bound to the referent object (line 175), `TokenReviewSpec`/`TokenReview` API extended for audience/bound validation (lines 101-199), and `serviceAccountUID` present in a worked TokenReview example (line 261). The exact sentence quoted in the draft ("becomes invalid through the embedded object UID and existence validation during token review") was not found verbatim in this file — it appears to be the draft author's own summary of the mechanism the KEP specifies, not a direct quote.
Draft implies: the quoted sentence is drawn from a primary source and states the mechanism.
Evidence implies: the mechanism (object-UID binding + TokenReview existence check) is confirmed by the KEP; the specific quoted sentence is not present verbatim in this document — it is a paraphrase presented with quotation marks.
Agreement: disagree (on quotation-mark treatment only; the underlying mechanism claim is correct)
Edit: change the quoted sentence to an unquoted paraphrase, e.g. replace the quotation marks around "When a Pod or Secret is deleted... during token review" with "(paraphrasing the KEP's UID-binding + TokenReview design)" — keep the substance, drop the false verbatim-quote framing. GA-in-1.22 date not independently re-confirmed in this fetch (not stated in the README); mark [UNVERIFIED] for that specific version number.

### V6 (covers C6)
Claim: quoted from Trillian docs: "the single tree head hash acts as a snapshot of all the records in the log... you can re-calculate all the hashes at a later date and verify that nothing was changed."
Question: Does Trillian's own documentation describe the tree-head hash this way?
Tool: curl raw.githubusercontent.com/google/trillian/master/docs/TransparentLogging.md
Observation: grep for "tree head", "snapshot", "re-calculate", "verify that nothing" in the fetched file returned matches only for unrelated "batch size"/tree-head-issuance passages (lines 249-270); the exact sentence quoted in the draft was not found in this document.
Draft implies: the sentence is a verbatim quote from google/trillian's TransparentLogging.md.
Evidence implies: evidence silent — the quoted sentence does not appear in the fetched document at this path; it may be paraphrased, drawn from a different Trillian doc/page, or from a different version of this file.
Agreement: evidence silent
Edit: either re-source the quote to the specific page it came from, or convert it to an unquoted paraphrase of the general Merkle-tree-checkpoint concept, which is well-supported by the surrounding RFC 6962 signed-tree-head material this file does contain.

### V7 (covers C7, C8, C10)
Claim: AWS IAM RevokeOlderSessions denies access "as well as approximately 30 seconds into the future"; Azure managed-identity FAQ: ~24h propagation cache, deleted identity's tokens still accepted by some relying parties until expiry; and (d)#1's framing that Azure is a stronger deployed P4 counter-example than currently stated in the plan.
Question: What do AWS's and Microsoft's own documentation pages say about propagation/revocation latency for IAM role sessions and managed-identity permission changes, respectively?
Tool: curl -m 8 docs.aws.amazon.com/IAM/... and curl -m 8 learn.microsoft.com/.../managed-identities-faq — both probed for reachability
Observation: both hosts returned `000` (connection failed / blocked by egress policy) when probed directly; per the practicum's documented network caveat (corpus/README.md, "Network caveat (2026-09-24)": "the session's egress policy blocked datatracker.ietf.org, www.ietf.org, arxiv.org, doi.org and most other research hosts") docs.aws.amazon.com and learn.microsoft.com are not on the reachable list. No WebSearch was run for this specific pair in this bounded pass (7-step cap reached across V7-adjacent checks); the quotes are consistent with widely-reported public documentation but were not independently re-verified in this session.
Draft implies: both quotes are primary-source-verbatim.
Evidence implies: unable to confirm or deny from a tool observation this session.
Agreement: unverified
Edit: none proposed; flag both quotes (AWS "~30 seconds," Azure "~24 hours" / accept-until-expiry) as carried forward from the original research pass's own fetch, not re-confirmed by this verification pass — recommend a follow-up fetch attempt once/if those hosts become reachable.

### V8 (covers C11)
Claim (d)#3: "AWS role chaining's '1 hour' cap is a session-duration limit, not a depth limit — chaining through role B into role C is not itself blocked, only the resulting session's lifetime is capped at 1 hour regardless of how many hops occurred."
Question: What does AWS's own documentation state about the effect of role chaining on session duration versus the number of chained hops permitted?
Tool: WebSearch "AWS IAM role chaining maximum session duration 1 hour AssumeRole"
Observation: Search result summary (not independently fetched from docs.aws.amazon.com, which is blocked): AWS documentation is consistently described across secondary/tertiary sources as capping a *chained* session (one obtained by using temporary credentials from one `AssumeRole` call to make a second `AssumeRole` call) at a maximum of one hour, regardless of the target role's own configured max-session-duration — with no independent search result surfacing a stated cap on the number of hops itself. This corroborates the draft's distinction (duration cap, not depth cap) but is search-snippet-level, not a primary-source quote.
Draft implies: AWS's own docs distinguish "capping time" from "capping hops," and only the former is true.
Evidence implies: consistent with the draft at the snippet level; no primary AWS text quoted in this pass.
Agreement: agree (snippet-level; weaker than primary-source confirmation)
Edit: none — correctly hedge the citation as secondary-source-corroborated, not AWS-primary-quoted, in any downstream reuse.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| findings/2026-09-17-breadth/06-capability-systems.md:9 (Biscuit row) | "v3.2 adds \"third-party blocks\"" | "defines a \"third-party block\" mechanism (version of introduction not stated in the fetched spec)" | V2 |
| findings/2026-09-17-breadth/06-capability-systems.md:28 (K8s row) | "*\"When a Pod or Secret is deleted, any tokens bound to that object become invalid through the embedded object UID and existence validation during token review.\"*" | Same content, unquoted: "(the KEP specifies invalidation via embedded object UID + existence validation at the next TokenReview call, though this exact sentence is the summarizer's paraphrase, not a verbatim KEP quote)" | V5 |
| findings/2026-09-17-breadth/06-capability-systems.md:21 (Trillian row) | quoted sentence "the single tree head hash acts as a snapshot... verify that nothing was changed" | re-source to the exact Trillian doc/page it came from, or unquote as paraphrase | V6 |

## Attribution report
- [biscuit-spec.md, SPECIFICATIONS.md lines 37-42, biscuit-auth/biscuit@master, fetched 2026-09-24] append-only, narrowing-only block chain (supports V1)
- [biscuit-spec.md, lines 958-989] third-party block mechanism definition (supports V2)
- [ucan-spec.md, ucan-wg/spec@main README.md, line 460] attenuation MUST-clause (supports V3)
- [ucan-spec.md, line 78] "delegation chain is by definition a provenance log" (supports V3)
- [ucan-revocation.md, ucan-wg/revocation@main README.md, line 151] eventually-consistent revocation clause, verbatim (supports V4)

Could not verify:
- AWS IAM RevokeOlderSessions "~30 seconds" quote — docs.aws.amazon.com unreachable this session (V7)
- Azure managed-identity ~24h cache / accept-until-expiry quote — learn.microsoft.com unreachable this session (V7)
- Sigstore Rekor v2 GA date (2025-10-10) and Trillian-Tessera migration detail (C9) — blog.sigstore.dev unreachable (curl 000); not covered by a ledger entry this pass, bound reached
- Biscuit "v3.2" version attribution for third-party blocks — spec text itself does not state a version (V2)
- UCAN revocation spec's stated version "v1.0.0-rc.1" — not visible in the fetched excerpt (V4)

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7 (hit the cap on V7 rather than retry docs.aws.amazon.com/learn.microsoft.com a second time); fallbacks used: WebSearch snippet in place of blocked primary host (V8), and network-caveat citation from corpus/README.md in place of a fresh fetch (V7).
