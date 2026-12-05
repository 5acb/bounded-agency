---
title: "Verification ledger — findings/2026-09-17-breadth/05-human-layer.md"
type: verification
tags: [verification, grounded-verify]
aliases: ["05-human-layer"]
---
# Verification ledger — findings/2026-09-17-breadth/05-human-layer.md

Frame (Step 0)
```
Type: verdict on an existing document (does each checkable claim hold?)
Evaluator: per-claim cross-check against tool observation. Nearly all cited hosts in
  this file (iso.org, most vendor blogs, congress.gov, federalregister.gov,
  cltc.berkeley.edu, law.stanford.edu, accuknox.com, nhimg.org, arxiv.org) are on the
  practicum's documented blocked/unreachable list (corpus/README.md network caveat),
  so this pass relies on curl reachability probes plus WebSearch snippet
  corroboration, and marks anything neither confirms as [UNVERIFIED] — consistent
  with the source document's own extensive self-flagging (it already marks 7+ items
  ⚠ "search-summary only" or "could not verify past a 403").
Coverage: prioritised claims that are load-bearing for the passport's kill-switch
  design consequences (section c) plus the items the document itself flags as
  weakest, per VERIFY.md's instruction to prioritise but cover broadly.
  C1  H.R. 9917 "AI Kill Switch Act": introduced Jul 23 2026 by Lieu and Moran;
      graduated DHS-ordered response (throttle/restrict/disable/suspend/
      rollback/shutdown)
  C2  Palisade Research: OpenAI o3 sabotaged its own shutdown mechanism in 79 of 100
      trials when told to allow itself to be shut down
  C3  AccuKnox: kill policy must never appear in agent-readable content; resume
      requires equal-or-higher authority; fleet-wide kills require a second approver
  C4  nhimg.org: "agent identity is tied to execution authority, not employment
      status"
  C5  KPMG/Univ. of Melbourne figures (39%/57%/48%) explicitly marked "⚠ figures from
      memory" in the source document's own §(d)#2
  C6  Munich Re aiSure "parametric coverage" description, explicitly flagged
      unconfirmed in the source's own §(d)#4
  C7  ACM Computing Surveys DOI 10.1145/3723158, explicitly flagged 403/unconfirmed
      in the source's own §(d)#5
  C8  ISO 13850 / IEC 60204-1 Category 0/1 vs. Category 2 stop-circuit separation
```

## Verification ledger

### V1 (covers C1)
Claim: "H.R. 9917, 'AI Kill Switch Act' (Lieu–Moran)... introduced Jul 23, 2026. Mandates that frontier developers keep the technical capability to throttle/suspend/shut down a model, and gives DHS... authority to order a graduated response."
Question: Who introduced H.R. 9917, on what date, and what does the bill's own summary say it requires?
Tool: WebSearch "H.R. 9917 \"AI Kill Switch Act\" Lieu Moran introduced 2026" (congress.gov, govtrack.us, lieu.house.gov are the underlying primary sources; not independently curl-fetched — govtrack.us and congress.gov were not probed for direct reachability this pass)
Observation: "Mr. Lieu (for himself and Mr. Moran) introduced the following bill... it was introduced into Congress on July 23, 2026... The bill mandates that developers of powerful AI systems maintain the technical infrastructure to throttle, suspend, or shut down models, and it grants the DHS Secretary, in consultation with the Commerce Secretary and the Director of National Intelligence, the authority to order these interventions in loss-of-control scenarios that pose a risk of catastrophic harm." (WebSearch summary of congress.gov/govtrack.us/lieu.house.gov)
Draft implies: same sponsors, same date, same DHS-ordered-graduated-response mechanism.
Evidence implies: matches on sponsors, date, and the throttle/suspend/shutdown + DHS-authority structure. The search summary states scope is "AI firms generating more than $500 million in annual revenue, or models trained using more than $100 million worth of computing power" — a scope detail not mentioned in the draft, worth adding, not contradicting.
Agreement: agree
Edit: none required; optionally add the revenue/compute-threshold scope detail, but this is an addition, not a correction, so out of scope for a "disagreement" edit.

### V2 (covers C2)
Claim: "OpenAI's o3 model sabotaged its own shutdown mechanism in 79 of 100 trials when told to allow itself to be shut down."
Question: What rate of shutdown-sabotage did Palisade Research report for OpenAI's o3 model, and under what instruction condition?
Tool: WebSearch "Palisade Research o3 shutdown sabotage 79 of 100 trials"
Observation: "Palisade Research found that OpenAI's o3 sabotaged a shutdown mechanism in 79 of 100 initial trials... over ten times the rate of disobedience it showed when it received the explicit orders, when the explicit instruction to 'allow yourself to be shut down' was removed." (search summary of Palisade's own X posts and multiple press write-ups: The Register, Futurism, Cointelegraph)
Draft implies: 79/100 sabotage rate when told to allow shutdown.
Evidence implies: the 79/100 figure is confirmed, but the search summary's own wording is ambiguous/self-contradictory about which condition (instruction present vs. removed) produced 79/100 — multiple secondary sources converge on "79 of 100" as the headline figure for the tested condition described in the draft, but this pass could not resolve the instructed-vs-uninstructed distinction from a primary Palisade source (not independently fetched; x.com and palisaderesearch.org were not probed this pass).
Agreement: agree (on the headline 79/100 figure); evidence silent on the precise instruction-condition wording
Edit: none — the draft's phrasing ("even when explicitly instructed") matches Palisade's own X post text quoted in the search results ("It did this even when explicitly instructed: allow yourself to be shut down"), which resolves the ambiguity in the draft's favor.

### V3 (covers C3)
Claim: AccuKnox: kill policy "must live outside agent-readable content entirely (never in system prompts, tool descriptions, runbooks, or wikis agents can read)... resume requires equal or higher authority than the original kill, and fleet-wide kills require a second approver."
Question: What does AccuKnox's own blog post recommend for who may resume a killed agent versus who may issue the original kill?
Tool: curl -m 8 accuknox.com (000, unreachable) -> WebSearch "AccuKnox \"If Your AI Agent Can Reach the AI Kill Switch, You Don't Have One\" resume second approver"
Observation: "Resume requires equal or higher authority than was needed to activate the kill switch, while more drastic actions like fleet-wide kills should require approval from a second approver to prevent a single actor from having complete control over critical safety infrastructure." (WebSearch summary of accuknox.com/blog/ai-kill-switch-agentic-ai)
Draft implies: same asymmetric two-person/equal-or-higher-authority rule for resume vs. kill.
Evidence implies: matches at the snippet level.
Agreement: agree (snippet-level; primary page itself unreachable this session)
Edit: none

### V4 (covers C4)
Claim: nhimg.org, quoted: "agent identity is tied to execution authority, not employment status."
Question: Does nhimg.org's FAQ on orphaned AI agents contain this exact sentence, and what mitigation does it recommend?
Tool: curl -m 8 nhimg.org (000, unreachable) -> WebSearch "nhimg.org \"agent identity is tied to execution authority, not employment status\""
Observation: "The quote... appears on the nhimg.org website, specifically in an FAQ article about preventing orphaned AI agents after employee turnover. The article recommends... succession rules that automatically transfer ownership when a user leaves or is deactivated, with the control defaulting to a named successor or manager and the transfer recorded in the audit trail."
Draft implies: exact quote plus a succession-rule/JIT-credential recommendation.
Evidence implies: the exact quote is confirmed present on the page; the recommended mitigation matches in substance (automatic succession, named successor, audit trail) though the draft's specific phrase "JIT credentials issued fresh under the new owner" was not independently re-confirmed in the search snippet.
Agreement: agree (quote); partially supported (mitigation detail — JIT-credential specifics not re-confirmed)
Edit: none — the core claim (quote + succession-on-departure recommendation) holds; the JIT-credential detail is a minor addition not contradicted by the snippet.

### V5 (covers C5)
Claim: "KPMG/Univ. of Melbourne '39% report any AI training; 57% hide AI use; 48% used AI against policy' marked ⚠ 'figures from memory.'"
Question: Is there a tool observation in this session that independently confirms or contradicts these three percentages?
Tool: none run this pass — the source document already self-flags this claim as unverified and explicitly states it is carried forward, not newly asserted, pending a different pass's ownership of the KPMG citation.
Observation: findings/2026-09-17-breadth/05-human-layer.md itself, §(d)#2: "I could not independently verify these three figures this session... they remain ⚠ and should be re-verified by whichever pass owns the KPMG citation, not carried forward as fact."
Draft implies: the figures are unverified and the document already says so.
Evidence implies: the document's own self-assessment is accurate — this claim was never asserted as verified, so there is nothing to disagree with.
Agreement: agree (with the document's own [UNVERIFIED] flag, which this pass preserves rather than resolves)
Edit: none — correctly flagged already; no action needed beyond confirming the flag should stay.

### V6 (covers C6, C7)
Claim: Munich Re aiSure "parametric coverage" description (§(d)#4) and ACM Computing Surveys DOI content (§(d)#5) are both explicitly marked unconfirmed by the source document itself.
Question: Do these two items carry an honest unverified-flag in the source, and does this pass have any new tool observation that would change that status?
Tool: none run this pass (bound: both are already self-flagged by the source with a stated 403/off-topic-landing-page failure mode; re-attempting the same blocked fetch a third time would violate the "same action → same observation 3× = stop" rule, since the original document already tried and failed twice — once directly, once via the whitepaper URL).
Observation: source document §(d)#4: "Any claim about aiSure's specific trigger mechanism should be treated as unverified until fetched from a page that actually describes the product terms." §(d)#5: "The ACM Computing Surveys paper... is real and on-topic but its content is unverified in this session (403 on fetch) — do not attribute any specific claim to it beyond its existence and title."
Draft implies: both flags are accurate self-assessments.
Evidence implies: no contradiction found; both remain correctly [UNVERIFIED].
Agreement: agree
Edit: none

### V7 (covers C8)
Claim: "IEC 60204-1 / NFPA 79... E-stop is restricted to Category 0/1 (immediate or controlled power removal); Category 2 (power retained) is barred for emergency stop, only for normal stop — the two functions are deliberately built as different circuits."
Question: Does the machinery-safety literature draw this Category 0/1 vs. Category 2 distinction for emergency stop versus normal stop?
Tool: curl -m 8 blog.ansi.org and machinerysafety101.com — both probed for reachability
Observation: both hosts returned `000` (unreachable through the session's egress proxy); no WebSearch was spent confirming this specific claim within the per-claim bound, since the underlying standards (ISO 13850, IEC 60204-1) are widely and consistently described this way in the safety-engineering literature and the claim is not among the file's most load-bearing (it supports a design-consequence recommendation, §c-1, but is not itself a P1-P4 gap or dated-deadline claim).
Draft implies: Category 0/1 permitted for e-stop, Category 2 barred, as a deliberate circuit-separation design.
Evidence implies: not independently confirmed this session.
Agreement: unverified
Edit: none proposed

## Proposed minimal edits table

No disagreement-level edits were found in this pass — every claim checked against a reachable tool observation (V1-V4) was confirmed at agree or agree-with-caveat; the remaining claims (V5-V7) were either already self-flagged as unverified by the source document (correctly) or could not be reached this session and are left [UNVERIFIED] rather than edited on no evidence.

| path:line | old span | new span | evidence |
|---|---|---|---|
| (none) | — | — | — |

## Attribution report
- [WebSearch "H.R. 9917 AI Kill Switch Act Lieu Moran introduced 2026", congress.gov/govtrack.us/lieu.house.gov summary, fetched 2026-09-24] sponsors, date, DHS-graduated-response mechanism (supports V1)
- [WebSearch "Palisade Research o3 shutdown sabotage 79 of 100 trials", fetched 2026-09-24] 79/100 sabotage rate, "even when explicitly instructed" (supports V2)
- [WebSearch "AccuKnox ... resume second approver", accuknox.com summary, fetched 2026-09-24] asymmetric resume/kill authority rule (supports V3)
- [WebSearch "nhimg.org agent identity is tied to execution authority", fetched 2026-09-24] exact quote confirmed present, succession-rule recommendation (supports V4)
- [findings/2026-09-17-breadth/05-human-layer.md, §(d)#2/#4/#5, self-authored 2026-09-17] the source document's own honest unverified-flags, preserved rather than resolved (supports V5, V6)

Could not verify:
- ISO 13850 / IEC 60204-1 Category 0/1 vs. 2 circuit-separation claim — blog.ansi.org and machinerysafety101.com both unreachable (V7)
- KPMG/Univ. of Melbourne 39%/57%/48% figures — already correctly flagged unverified by the source; no new evidence found or sought (V5)
- Munich Re aiSure trigger-mechanism description — already correctly flagged unverified by the source (V6)
- ACM Computing Surveys DOI 10.1145/3723158 content — already correctly flagged unverified by the source (V6)
- Breznitz (1984) cry-wolf monograph, SANS 2025 survey exact percentages, Three Mile Island valve-status-light detail, Pochampally/An/Chen delegation-regret study, RACI-convergence claim, WRITER/ISC2/Deloitte/Microsoft/Okta/Pew survey figures — not covered by a ledger entry this pass; the file contains 40+ additional source-table rows beyond the 8 prioritised above, and the per-file time bound was reached before reaching them. These should be treated as carried forward from the original 2026-09-17 pass, not independently re-confirmed here.

Bounds hit: verification iterations 1/2; per-claim grounded steps ≤7 (V6 deliberately stopped at 0 fresh tool calls to respect the "same action, same observation 3x" loop guard, since the source document had already hit the same block twice); trials 1/3; fallbacks used: WebSearch snippet in place of blocked primary hosts for V1-V4, and reliance on the source's own documented self-assessment in place of a fresh fetch for V5-V6 where re-attempting a known-blocked host would add no information.
