SEARCH SNIPPETS ONLY — not the draft text

Draft: draft-reddy-wimse-workload-attestation-00
Title (per findings/2026-09-24-wimse/00-document-list.md): "WIMSE Workload Attestation", dated
2026-06-07, 13 pages.

Fetch attempts (2026-09-24; datatracker.ietf.org / www.ietf.org blocked; likely author github user
"tireddy2" (Tirumaleswar Reddy) exists and has 51 repos, but no repo matching this draft's name was
surfaced or confirmed; guessed raw.githubusercontent.com paths (treddy/, tireddy2/, tireddy/) all
404):

1. WebSearch "draft-reddy-wimse-workload-attestation github" — tool synthesis: "This document
   extends the WIMSE workload-to-workload authentication architecture with a mechanism for
   conveying attestation across TLS-terminating proxies, a deployment topology where TLS-layer
   attestation mechanisms lose their end-to-end security properties. ... authored by T. Reddy from
   Nokia along with N. Ritz". Did not find a dedicated repo.
2. WebSearch "draft-reddy-wimse-workload-attestation abstract TLS-terminating proxy" — converging,
   more detailed synthesis: "This document extends the WIMSE workload-to-workload authentication
   architecture with a mechanism for conveying attestation across TLS-terminating proxies ... The
   document addresses a specific challenge: when TLS does not extend end-to-end to the backend
   workload, the attestation binding does not reach the backend, and the backend workload receives
   no cryptographic evidence of the original caller's platform and key state. The proposed solution
   leverages existing WIMSE mechanisms: since the WIT and WPT already travel end-to-end as HTTP
   headers through TLS-terminating proxies, attestation information can travel alongside them in
   the same way. The approach notably requires no changes to TLS, no changes to proxy
   infrastructure, and no modifications to existing systems."
3. WebSearch "tireddy2 github wimse-workload-attestation" — confirmed tireddy2 = Tirumaleswar Reddy
   exists on GitHub with many repos (including unrelated pqc-for-engineers), and surfaced this
   additional detail (source unclear, likely from an -00 archive page or a related WIMSE doc):
   "The draft document describes how the Workload Proof Token (WPT) closes the gap of proving
   possession of the private key, and together with the Workload Identity Token (WIT), establishes
   both who the caller is and that the caller is the legitimate holder of that identity." No repo
   name was confirmed for this specific draft.

Two independent queries (1 and 2) converged closely on the same wording for the problem statement
and mechanism (attestation info riding alongside WIT/WPT as HTTP headers through TLS-terminating
proxies; "no changes to TLS, no changes to proxy infrastructure").

RESULT: No primary text or GitHub mirror was retrievable.

ASSESSMENT: MODERATE CONFIDENCE for the core mechanism description above (converged, specific).
LOW CONFIDENCE for authorship (T. Reddy, Nokia; N. Ritz — unverified against primary text) and for
anything not quoted above (normative requirements, security considerations).
