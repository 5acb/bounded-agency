SEARCH SNIPPETS ONLY — not the draft text

Draft: draft-schwenkschuster-wimse-trust-domain-discovery-00
Title (per findings/2026-09-24-wimse/00-document-list.md): "WIMSE Trust Domain Discovery", dated
2026-07-03, 14 pages.

Fetch attempts (2026-09-24; datatracker.ietf.org and www.ietf.org blocked; no GitHub repo found —
the same author (A. Schwenkschuster, Defakto Security) has a public repo pattern for a DIFFERENT,
related draft, draft-schwenkschuster-wimse-credential-exchange, but no repo was found specifically
for trust-domain-discovery; guessed usernames schwenkschuster/, aschwenkschuster/,
defakto-security/ all 404 on raw.githubusercontent.com):

1. WebSearch "draft-schwenkschuster-wimse-trust-domain-discovery github" — tool synthesis:
   "authored by A. Schwenkschuster from Defakto Security and Y. Rosomakho from Zscaler ...
   intended status of Standards Track. ... The WIMSE architecture scopes workload identifiers to a
   trust domain, and to validate a workload identity credential, a relying party must securely
   obtain the cryptographic trust anchors associated with the credential's trust domain through a
   secure mechanism. This document defines a mechanism for open environments in which no prior
   trust relationship exists between the relying party and the trust domain." Also: "The draft
   defines the WIMSE Trust Bundle format (JWK Set with wimse-jwt and wimse-x509 use values, refresh
   hint, sequence number) and discovery through a Trust Domain Metadata document at the
   /.well-known/wimse-trust-domain URI, referencing the trust bundle endpoint."
2. WebSearch "draft-schwenkschuster-wimse-trust-domain-discovery abstract well-known trust bundle" —
   converging, more abstract-like synthesis: "This document specifies the WIMSE Trust Bundle, a
   document that conveys the trust anchors of a trust domain for both JWT-based and X.509-based
   workload identity credentials, and a discovery mechanism based on a well-known HTTPS endpoint
   that allows a relying party to resolve a trust domain name. ... The WIMSE architecture requires
   that this mapping between a trust domain and its trust anchors is obtained through a secure
   mechanism, but leaves that mechanism undefined. This document defines such a mechanism for open
   environments in which no prior trust relationship exists between the relying party and the
   trust domain."

Both queries independently produced the same core facts: authors A. Schwenkschuster (Defakto
Security) and Y. Rosomakho (Zscaler); defines a "WIMSE Trust Bundle" (JWK Set, wimse-jwt /
wimse-x509 use values, refresh hint, sequence number); discovery via a well-known HTTPS endpoint
("/.well-known/wimse-trust-domain") resolving a Trust Domain Metadata document that references a
trust bundle endpoint; explicitly targets "open environments in which no prior trust relationship
exists between the relying party and the trust domain," addressing a gap left open by
draft-ietf-wimse-arch (WIMSE-arch "requires that this mapping ... is obtained through a secure
mechanism, but leaves that mechanism undefined").

RESULT: No primary text or GitHub mirror was retrievable; the above is the search engine's report
of page content, not a tool-fetched document available for grep.

ASSESSMENT: MODERATE CONFIDENCE for the mechanism-level claims above (converged across two
independent queries, and internally consistent/specific enough — a well-known URI path, a JWK Set
profile with named "use" values — to look like real spec content rather than generic paraphrase).
LOW CONFIDENCE for anything not stated above (normative keywords, security considerations,
IANA actions).
