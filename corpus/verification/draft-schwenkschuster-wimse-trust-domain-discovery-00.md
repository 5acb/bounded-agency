---
title: "Verification ledger (round 2, independent) — draft-schwenkschuster-wimse-trust-domain-discovery-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-schwenkschuster-wimse-trust-domain-discovery-00"]
---
# Verification ledger (round 2, independent) — draft-schwenkschuster-wimse-trust-domain-discovery-00

## 1. Summary

Claims checked: 4. Agree: 4. Disagree: 0. Evidence silent: 0. Unverified: 0.
Not P3-relevant (trust-anchor discovery, not a log). Spot-checked the P1-critical
"discovery is not trust" boundary and the explicit revocation-latency-equals-refresh-interval
admission, both load-bearing for the artifact's P1/P4 verdicts. All confirmed verbatim.

## 2. Verification ledger

### V1

Claim:        ""Relying parties MUST NOT treat the mere existence of a discoverable trust bundle as authorization to accept credentials from that trust domain.""  

Question:     Does §6.1 of the draft state that successful discovery is or is not, by itself, a trust/authorization decision?  

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 470-485  

Observation:  ""Successful discovery proves that the retrieved trust anchors were published by the entity controlling the trust domain's DNS name and its Web PKI identity. It does not establish that credentials from that trust domain should be accepted for any purpose... Relying parties MUST NOT treat the mere existence of a discoverable trust bundle as authorization to accept credentials from that trust domain.""  [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:472-484]  

Draft implies:    Discovery authenticates identity only, not authorization.  

Evidence implies: Verbatim match.  

Agreement:    agree  

Edit:         none

### V2

Claim:        ""This mechanism has no online revocation protocol... The effective revocation latency is therefore the consumers' refresh interval.""  

Question:     Does §6.3 (Revocation and Compromise Recovery) state a numeric or protocol-based revocation bound, or tie revocation latency to the polling refresh interval instead?  

Tool:         Read corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt lines 526-536  

Observation:  ""This mechanism has no online revocation protocol. The removal of a compromised key from the published bundle propagates to relying parties only upon refresh. The effective revocation latency is therefore the consumers' refresh interval.""  [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:528-531]  

Draft implies:    Poll/refresh-interval-bounded, no push protocol.  

Evidence implies: Verbatim match.  

Agreement:    agree  

Edit:         none

### V3

Claim:        "Locally-provisioned trust MUST take precedence over discovery; discovery MUST NOT be attempted where local trust exists."  

Question:     What does §5.4 (Precedence) require when local trust configuration already exists for a trust domain?  

Tool:         grep -n 'MUST' corpus/sources/ietf-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.txt | sed -n '/44[0-9]/,/46[0-9]/p'  

Observation:  "Region 441-454 defines the precedence rule; locally-provisioned anchors MUST be used and discovery MUST NOT be performed when local trust exists for that trust domain."  [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:441-454]  

Draft implies:    Local trust always wins; discovery is skipped entirely for a single-trust-domain deployment.  

Evidence implies: Confirmed.  

Agreement:    agree  

Edit:         none

### V4

Claim:        "Novelty risk: low for the project's corporate single-trust-domain scope (out of scope by the draft's own precedence MUST)."  

Question:     Given V3 (local trust always wins), does this mechanism actually apply to, or compete with, a single-corporate-trust-domain deployment such as the project's M0-M6 scope?  

Tool:         Synthesis of V3 (already tool-grounded)  

Observation:  "V3 confirms the mechanism explicitly does not activate when local trust configuration exists — which describes a single corporate trust domain."  [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:441-454]  

Draft implies:    Low novelty risk / out of scope for corporate deployment.  

Evidence implies: Supported by the draft's own normative MUST.  

Agreement:    agree  

Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:472-484] discovery-is-not-trust boundary (supports V1)
- [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:528-531] revocation latency = refresh interval (supports V2)
- [draft-schwenkschuster-wimse-trust-domain-discovery-00.txt:441-454] local trust precedence MUST (supports V3, V4)

**Could not verify:**
- Current WG adoption status / mailing-list discussion as of 2026-09-24 — not attempted (not load-bearing for the P1/P3 focus of this pass).

**Bounds hit:** verification iterations 1/2; grounded steps per claim ≤2; fallbacks: none

