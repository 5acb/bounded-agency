SEARCH SNIPPETS ONLY — not the draft text

Draft: draft-liu-wimse-wit-attestation-00
Title (per findings/2026-09-24-wimse/00-document-list.md): "Carrying Remote Attestation Evidence in
Workload Identity Tokens (WIT)", dated 2026-03-25, 17 pages — "expires soon" per the document list.

Fetch attempts (2026-09-24; datatracker.ietf.org / www.ietf.org blocked; no GitHub repo found for
"Liu" as this draft's author; guessed raw.githubusercontent.com/liu/draft-liu-wimse-wit-attestation
404):

1. WebSearch "draft-liu-wimse-wit-attestation github" — tool synthesis: "The document specifies how
   Remote Attestation evidence, as defined by the IETF RATS architecture, can be conveyed within a
   Workload Identity Token (WIT) as used in the WIMSE ... framework. The WIT includes attestation
   measurements that enable fast-path policy evaluation without requiring immediate access to full
   evidence. The WIT is bound to the HTTP request using OAuth 2.0 Demonstrating Proof-of-Possession
   (DPoP), ensuring that attestation claims are protected against replay and token theft. The
   specification defines a two-tier verification model: lightweight verification using embedded
   measurements for common scenarios, and deep verification using externalized evidence for
   high-assurance requirements."
2. WebSearch ""wimse-wit-attestation" OR "wit-attestation" github Liu RATS" — added: "The document
   addresses a key use case: to support confidential computing and remote attestation across
   administrative domains (e.g., multi-cloud), the WIT needs to carry verifiable attestation
   evidence." Also surfaced a sibling/related but DISTINCT draft, draft-mw-wimse-transitive-
   attestation-00 ("Transitive Attestation for Sovereign Workloads: A WIMSE Profile") — not to be
   conflated with draft-liu-wimse-wit-attestation.
3. WebSearch "draft-liu-wimse-wit-attestation abstract DPoP two-tier verification" — converging,
   same wording as (1): two-tier verification model, DPoP binding, RATS evidence in WIT.

Three independent queries converged on the same specific mechanism description (WIT carries RATS
attestation evidence; two-tier lightweight-embedded-measurement vs. deep-externalized-evidence
verification; DPoP binding for replay/theft protection; multi-cloud / cross-administrative-domain
confidential-computing use case).

RESULT: No primary text or GitHub mirror was retrievable.

ASSESSMENT: MODERATE CONFIDENCE for the mechanism description above (converged across three
queries, internally consistent and specific). LOW CONFIDENCE for authorship, normative
requirements, and security considerations (not surfaced by any query). Note per the document list
this draft "expires soon" (dated 2026-03-25), so it may already be a lapsed/stale individual draft.
