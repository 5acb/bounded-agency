# SEARCH SNIPPETS ONLY — not the draft text
draft-jackson-wimse-evaluation-00, "Verifier-Side Evaluation Semantics for Delegated Authority Chains"
Fetched via: WebSearch (server-side), 2026-09-24. No author GitHub handle or repository was discoverable; datatracker/ietf.org blocked. LOW CONFIDENCE.

## Query 1: "draft-jackson-wimse-evaluation github"
No dedicated repo found. Confirms title and WG placement only.

## Query 2: "draft-jackson-wimse-evaluation" verifier-side evaluation semantics delegated authority chain
WebSearch synthesis drawing on a closely related draft's GitHub issue tracker (tigerdawg-id/draft-reece-wimse-cross-org-delegation issues #11/#12, which discuss evaluation semantics as a topic OTHER authors raised against the Reece draft, not jackson's own text):
"...the challenge of enabling a relying party to verify, locally and without a callback, a recursively attenuated, principal-bound delegation chain that originated in another organization, while supporting cross-domain revocation and composable audit." [This is near-verbatim the Reece draft's own "cumulative gap" sentence (confirmed independently in corpus/sources/ietf-wimse/draft-reece-wimse-cross-org-delegation-02.xml, section "Gaps in Existing Mechanisms") — the search engine appears to be conflating the Reece draft's issue-tracker discussion with the Jackson draft. Do NOT attribute this sentence to draft-jackson.]
"Establishing that every dependency of a complete proof is evaluated at the same explicit evaluation instant, and that the verdict should record the evaluation instant used" — this phrasing (single evaluation instant; verdict records the instant) tracks the title's "verifier-side evaluation semantics" framing and is the search engine's paraphrase of GitHub Issue #11 on the Reece repo ("Define complete authority proofs through declared dependencies at one evaluation instant"), which is itself about the Reece draft, filed by a third party — plausibly the Jackson draft is exactly a formalization of that issue's concern, but this is inference, not confirmed text.
"Requirements that every hop in a delegation chain must be equal-or-narrower than its parent" — generic attenuation-invariant language, consistent with but not confirmed as draft-jackson's own wording.

## Assessment
No sentence in the search results is confirmed as draft-jackson's own text. All evaluation-semantics detail found is attributable to the Reece draft or its GitHub issue thread instead. The draft's likely scope (given its 7-page length and title) is a formal statement of what a verifier must check and when, for delegated-authority-chain evaluation — but this is an inference from the title, not a grounded claim.
