SEARCH SNIPPETS ONLY — not the draft text

Draft: draft-winmagic-wimse-condition-bounded-credentials-01
Title (per findings/2026-09-24-wimse/00-document-list.md): "Condition-Bounded Credentials for
Workload and Agent Identity: Non-Exfiltratable Keys and Validity by Presence", dated 2026-07-06,
22 pages.

Fetch attempts (2026-09-24; www.ietf.org/archive/id/... is blocked — curl probe returned 000;
datatracker.ietf.org blocked; no GitHub repo found under WinMagic or plausible author usernames
(WinMagic org on github.com returns 403 "GitHub access ... not enabled for this session" style
block via api.github.com, and raw.githubusercontent.com/WinMagic/... guesses all 404)):

1. WebSearch "draft-winmagic-wimse-condition-bounded-credentials github" — returned the IETF
   archive HTML page title and this tool-composed synthesis (grounded in the -00 HTML page's own
   text, per the tool): "This document defines a profile in which the binding key is
   hardware-rooted and non-exfiltratable, and in which credential validity is gated by attested
   conditions -- the workload and its required posture being measured and present -- rather than
   by a fixed expiry. Frequent rotation is no longer required to bound exfiltration, because the
   key cannot leave the hardware boundary." Also: "is offered as one conforming way to instantiate
   WIMSE credentials, suited to stable, attestable platforms, and is explicitly not proposed for
   high-churn, hardware-less workloads." And: "The latest version is
   draft-winmagic-wimse-condition-bounded-credentials-01 ... will expire on 3 January 2027."
2. WebSearch "draft-winmagic-wimse-condition-bounded-credentials-01 abstract non-exfiltratable keys
   validity by presence" — returned author/date metadata: "published by Nguyen-Huu, T., Nikitin,
   S., & O'Leary, J. on July 6, 2026" and an apparent abstract paraphrase: "The document defines a
   profile in which the binding key is hardware-rooted and non-exfiltratable, and in which
   credential validity is gated by attested conditions ... rather than by a fixed expiry. The key
   benefits are that frequent rotation is no longer required to bound exfiltration because the key
   cannot leave the hardware boundary, and a grant cannot outlive the workload, even with no
   expiry date, because the key is gone once the workload or its conditions cease to hold."

These two independent WebSearch calls converged on the same wording for the core mechanism
("hardware-rooted and non-exfiltratable" binding key; validity "gated by attested conditions ...
rather than ... a fixed expiry"; "grant cannot outlive the workload ... because the key is gone
once the workload or its conditions cease to hold"), which raises confidence that this phrasing is
close to or drawn from the actual abstract, but it was never observed as a directly fetched,
byte-verified primary-source page (the source HTML page itself returned curl 000 / blocked).

RESULT: No primary text or GitHub mirror was retrievable; the above is the search engine's report
of page content it could see server-side, not a tool-fetched document available for grep in this
corpus.

ASSESSMENT: LOW-TO-MODERATE CONFIDENCE for the specific mechanism claims quoted above (repeated
near-verbatim across two independent search queries), LOW CONFIDENCE for everything else
(section-level structure, normative language, security considerations) since none of that was
surfaced. Author list: T. Nguyen-Huu, S. Nikitin, J. O'Leary (per search synthesis, unverified
against primary text).
