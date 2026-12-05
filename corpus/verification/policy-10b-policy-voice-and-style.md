---
title: "Verification: findings/2026-09-24-policy-framework/10b-policy-voice-and-style.md (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-10b-policy-voice-and-style"]
---
# Verification: findings/2026-09-24-policy-framework/10b-policy-voice-and-style.md (round 3)

Independent verifier per VERIFY3.md / VERIFY2.md / VERIFY.md. Scope: all four VERIFY3 checklist
items — (1) Mamdani role/dates and EO/memo/platform quotes against primaries; (2) NYC LL144
Comptroller audit + FAccT study verbatim; (3) AI Bill of Rights structure, CA SB 53, FTC
click-to-cancel + vacatur, GOV.UK content principles; (4) before/after rewrites of C1/C3/C7
against 08 §3.2 / 09 for obligation-strength drift.

Type: verdict on an existing document. Evaluator: per-claim tool observation (grep against
saved `corpus/sources/web/pd-*.md`, live re-fetch via curl/WebFetch where a snapshot is thin
or truncated, and a from-scratch word-count re-computation for the two "own count" claims).
Checked ERRATA.md: no prior errata entries touch this artifact's sources.

## Summary

Claims checked: 33 (recorded as 33 JSONL lines). Agree: 23. Disagree: 9. Evidence
silent/unverifiable: 1. Unverified (bounds hit): 0.

**Top issues, ranked by impact:**
1. **§1.7's entire "communication craft" paragraph is unsupported by its sole citation.** The
   quote `"like a conversation you'd have with a friend"`, the "no-meme restraint policy," and
   "short, informal video explainers rather than press-release prose" do not appear anywhere in
   `pd-mamdani-bulletproof-communication.md` — that source is about Mamdani's interview/speaking
   style, never mentions video, memes, or "friend." (V29, disagree)
2. **The C7 before/after rewrite (§3.10) silently drops the control's core obligation.** 08/09's
   C7 requires "gating on and scope narrow by default; disabling either is attributed, logged and
   expires" (C7.1/C7.2, both MUST). The rewrite's *Obligation* paragraph never states this — it
   only covers reporting metrics, and even there swaps 09's "task completion rate" for "how many
   incident-response drills the system passed," a metric neither 08 nor 09 lists for C7. This is
   a real weakening of the tested clause, not just a register change. (V31, disagree)
3. **§2.1's Pinnacle Group quote reassigns which number "83 buildings" modifies.** The primary
   says "more than 5,000 housing violations, 14,000 complaints across 83 buildings"; the artifact
   quotes it as "5,000+ violations across 83 buildings with 14,000 complaints," attaching the
   building count to the wrong figure while presenting it as a direct quote. (V11, disagree)
4. **§2.1's FAccT quote "vague definitions, weak enforcement mechanisms, and structural
   misalignments" does not exist in the paper**, checked against both the saved (truncated)
   snapshot and the full live text — a fabricated composite of real themes. (V17, disagree)
5. **§1.2's "uniformly ≤5 words" platform-headline claim is false on re-count**: "Housing by and
   for New York." and "Baby baskets for New York's newborns" are each 6 words, not ≤5. This
   claim is then load-bearing for the §3.8 style-guide rule. (V27, disagree)
6. **§2.3's SB 53 finding-count is off by one letter/one finding**: the findings block runs
   (a)–(p) (16 findings), not "(a)–(o)" (15) as stated. (V21, disagree)
7. **The C1 before/after rewrite (§3.10) narrows the obligation's trigger** from the general
   "irreversible or externally visible" category to four enumerated verbs, dropping "destroy"
   and "send" and contradicting 09's C1.5 (irreversibility decided by a registry, not a fixed
   list). (V30, disagree)
8. **§2.1's "19 publicly posted audits"** is a paraphrase quoted as verbatim; the source says "19
   who have publicly posted audits." (V18, disagree — minor)
9. **The C3 rewrite drops "prohibitions"** as a named tracked category. (V32, disagree — low
   severity)

## Verification ledger

### V1 — Mamdani sworn in as 112th Mayor, Jan 1 2026, and holds office as of 2026-09-24
Claim (§1.1): "Mamdani was sworn in as the 112th Mayor of New York City on January 1, 2026 ...
As of this writing (2026-09-24), nyc.gov's mayoral news feed carries entries dated September
21–23, 2026 under his name."
Question: Does the live nyc.gov mayoral news feed, fetched today, carry the three named
headlines, and does the EO11 press release confirm the mayoral byline?
Tool: `curl -A "Mozilla/5.0..." https://www.nyc.gov/mayors-office` (today, UA header needed —
plain curl gets HTTP 403 from bot protection)
Observation: live page contains "Mayor Mamdani Joins the "Building an Economy for the Many"
Breakfast", "Mayor Mamdani Wins Record $131.5 Million From DoorDash for Delivery Workers",
"Mayor Mamdani Holds Press Availability at Gracie Mansion" verbatim.
Draft implies: these three headlines exist on nyc.gov today, confirming current office-holder
status.
Evidence implies: same, confirmed live.
Agreement: agree
Edit: none

### V2 — EO 11 WHEREAS clauses, NOW THEREFORE, deadline "two ways", signature line
Claim (§1.5): four WHEREAS clauses, "too many small business owners are forced to close because
keeping a business afloat costs too much"; "NOW, THEREFORE, by the power vested in me as Mayor
of the City of New York, it is hereby ordered:"; "By no later than April 14, 2026, which is
ninety (90) days from the date of this Order..."; six numbered sections; closes "Zohran Kwame
Mamdani / Mayor."
Question: Does the primary EO 11 text (saved snapshot, then live if thin) contain these spans
verbatim, and how many numbered sections does the order actually have?
Tool: grep on `corpus/sources/web/pd-mamdani-eo11-primary-text.md`; the saved snapshot is
truncated mid-sentence at §3 ("...such initial fees" with no closing punctuation, 78 lines/6179
bytes) — reconciled with a live fetch (`curl -A "Mozilla/5.0..."` — plain curl 403s;
UA header gets 200, 487847 bytes).
Observation: saved file has WHEREAS x4 and "NOW, THEREFORE..." verbatim, and the April 14/
ninety-day clause verbatim, but only Section 1/§2/§3 before truncation. Live fetch shows §4,
§5, §6 exist ("§ 6. This Order shall take effect immediately.") and the signature block:
"_________________________\nZohran Kwame Mamdani\nMayor" immediately after §6.
Draft implies: 6 sections, signature "Zohran Kwame Mamdani / Mayor."
Evidence implies: same, confirmed via live primary; saved snapshot alone would not have
supported the claim.
Agreement: agree (evidence from live fetch; flag that the saved corpus snapshot is too thin to
support this claim on its own — a corpus-quality issue, not a content error)
Edit: none to the artifact's claim; recommend re-saving a complete `pd-mamdani-eo11-primary-text.md`
snapshot so the claim is grounded from the corpus, not a live fetch outside it.

### V3 — DCS memo total budget $1.1B = $605M transferred + $455M new
Claim (§1.3): "The budget for the Department of Community Safety will be $1.1B, approximately
$605M of which represents transfers of existing programs into the DCS, and $455M of which
represents new funding needs."
Tool: grep `pd-mamdani-community-safety-memo.md`
Observation: line 51 area — quote appears verbatim (same wording, same figures).
Draft implies / Evidence implies: identical.
Agreement: agree
Edit: none

### V4 — DCS memo per-line-item costs ($362.8M, $60M, $10M, $25M, $337M, $40.3M)
Claim (§1.3): six specific program costs quoted or closely paraphrased.
Tool: grep `pd-mamdani-community-safety-memo.md` lines 51/189/193/200/230/352.
Observation: "for a cost of $362.8M", "Its total cost is $60M", "Its total cost is $10M", "Its
total cost is $25M", "The total cost for these investments is $337M", "The total cost for these
investments is $40.3M" — all found verbatim at those figures.
Agreement: agree
Edit: none

### V5 — Fountain House $4,000/member comparator, Richmond ONS 62%/79%
Claim (§1.3): "$4,000 to provide services for each member annually ... roughly the same amount
it costs for a two day hospital stay ... or three days on Rikers Island"; Richmond "homicides
fell 62 percent and firearm assaults dropped 79 percent."
Tool: grep `pd-mamdani-community-safety-memo.md` lines 75, 296.
Observation: both spans found verbatim, including "In the first 15 years ONS operated, homicides
fell 62 percent and firearm assaults dropped 79 percent."
Agreement: agree
Edit: none

### V6 — CMS 275% increase; hate-violence funding $3M→$26M (800%+); BHEARD 150%
Claim (§1.3): three percentage-increase figures.
Tool: grep `pd-mamdani-community-safety-memo.md` lines 144, 309, 321.
Observation: "Increase the funding dedicated to the Crisis Management System by 275 percent"
(309); "from $3 million currently to approximately $26 million—an over 800 percent increase"
(321); "representing a 150 percent increase in funding" (144, BHEARD context) — all verbatim.
Agreement: agree
Edit: none

### V7 — Gothamist tax-plan figures (8.85%→11.5%, ~1,000 companies, $5B; 2% surcharge, $4B)
Claim (§1.4).
Tool: grep `pd-mamdani-gothamist-tax-plan.md` lines 45, 49, 61.
Observation: "raise the state corporate tax rate from 8.85% to 11.5%"; "roughly 1,000 of the
most profitable companies"; "a 2% surcharge"; "$5 billion a year ... $4 billion" — all verbatim
or accurate paraphrase.
Agreement: agree
Edit: none

### V8 — "Both components ... require approval from lawmakers in Albany" / Cato $3.8B dispute
Claim (§1.4).
Tool: grep `pd-mamdani-gothamist-tax-plan.md`.
Observation: "Both components of his plan will require approval from lawmakers in Albany" (found,
minor punctuation difference — source has no closing period issue, matches); "arguing that
Mamdani's corporate tax increase would only raise an amount closer to $3.8 billion" — verbatim.
Agreement: agree
Edit: none

### V9 — Empire Center: "$12 billion A YEAR", "not just exaggerated, but directionally wrong",
"$2 billion more in federal taxes for 2022 ... at the effective rate in 2017"
Claim (§1.4).
Tool: grep `pd-mamdani-empire-center-tax-fact.md`.
Observation: "collective $12 billion A YEAR in federal tax cuts" (42); "This statistic is not
just exaggerated, but directionally wrong" (44); "In New York, millionaires paid almost $2
billion more in federal taxes for 2022 than they would have paid at the effective rate in 2017"
(66-68, wrapped across lines in the HTML source but contiguous) — all verbatim.
Agreement: agree
Edit: none

### V10 — Tenant-protection EOs: Cea Weaver appointment, Bozorg/Kerson, LIFT July 1 2026 deadline
Claim (§1.5).
Tool: grep `pd-mamdani-eo-protect-tenants.md`.
Observation: "appointment of nationally recognized tenant organizer and housing advocate Cea
Weaver as Director of the newly revitalized Mayor's Office to Protect Tenants" (verbatim);
"LIFT will be overseen by Deputy Mayor Leila Bozorg" and "overseen by Leila Bozorg, Deputy Mayor
for Housing and Planning, and Julia Kerson, Deputy Mayor of Operations" (verbatim); "identify
sites suitable for housing development no later than July 1, 2026" (verbatim).
Agreement: agree
Edit: none

### V11 — Pinnacle Group: "5,000+ violations across 83 buildings with 14,000 complaints"
Claim (§1.5): press release "adds one concrete, checkable bad-actor example (Pinnacle Group:
'5,000+ violations across 83 buildings with 14,000 complaints')."
Question: What is the exact source sentence, and does "83 buildings" modify violations (as the
artifact's quote implies) or complaints?
Tool: grep `pd-mamdani-eo-protect-tenants.md` line 31.
Observation: "a landlord responsible for more than 5,000 housing violations, 14,000 complaints
across 83 buildings, and money owed to the City of New York."
Draft implies: the quoted string "5,000+ violations across 83 buildings with 14,000 complaints"
is how the source states it, with 83 buildings attached to the violations count.
Evidence implies: the source's own comma structure attaches "across 83 buildings" to the 14,000
complaints figure, not the 5,000 violations figure; and the quoted string is not a contiguous
span of the source at all (words reordered).
Agreement: **disagree**
Edit: path `findings/2026-09-24-policy-framework/10b-policy-voice-and-style.md:56` — old span:
`"5,000+ violations across 83 buildings with 14,000 complaints"` — new span (not a formatted
quote; paraphrase or exact source order): `more than 5,000 housing violations and 14,000
complaints across 83 buildings` (drop the quotation marks, since this is not a verbatim span).

### V12 — MTA bus pilot: ridership, cost, per-route assault deltas
Claim (§1.6): "Ridership increased on all routes"; "a loss of approximately $16.5 million";
B60 −28.6%, Bx18A/B −71.4%, M116 −40.0%; "Limited new ridership: existing riders used the
[free bus] more."
Tool: grep `pd-mta-fare-free-bus-pilot-eval.md`.
Observation: "Ridership increased on all routes." (63); "The total pilot represents a loss of
approximately $16.5 million" (476); route table gives B60 14→10 (−28.6%), Bx18A/B 7→2 (−71.4%),
M116 10→6 (−40.0%) exactly; "Limited new ridership: existing riders used the" (67, continues) /
"Limited new ridership: existing route riders took most of the new trips" (303, a second
instance in the summary) — the artifact's bracketed "[free bus]" is a reasonable editorial
insertion for the first instance.
Agreement: agree
Edit: none

### V13 — LL144 DCWP plain-language summary (bias audit, public summary, 10 business days)
Claim (§2.1 opening).
Tool: grep `pd-nyc-ll144-dcwp.md`.
Observation: line 31, "prohibits employers and employment agencies from using an automated
employment decision tool unless the tool has been subject to a bias audit within one year ...
information about the bias audit is publicly available, and certain notices have been provided";
line 51, "10 business days."
Agreement: agree (accurate paraphrase, no quote marks used)
Edit: none

### V14 — NY OSC audit: "did not investigate whether the complaint intake process worked" /
"identified at least 17 instances of potential non-compliance under LL144" / self-classification
structural-flaw quote
Claim (§2.1).
Tool: grep `pd-ny-osc-ll144-audit.md`.
Observation: "Despite receiving only two AEDT complaints during the audit's scope, DCWP did not
investigate whether the complaint intake process worked" (matches quoted fragment exactly); "We
reviewed the same companies and identified at least 17 instances of potential non-compliance
under LL144" (matches exactly); "LL144 requires posting of bias audits and disclosures to
candidates if an employer determines it needs to comply with LL144" (the artifact's quote drops
the trailing "with LL144" without an ellipsis — minor precision issue, does not change meaning).
Agreement: agree, with a minor note (trailing words silently dropped from an otherwise verbatim
quote at line 85 — should use "..." or close the quote before "if").
Edit: `10b...md:85` — `"if an employer determines it needs to comply"` → `"if an employer
determines it needs to comply..."` (or extend the quote to include "with LL144").

### V15 — FAccT: "has failed to create an effective auditing regime", "16 expert interviews"
Claim (§2.1): "A peer-reviewed 2024/2025 empirical study (FAccT) based on 16 expert interviews
concludes the law 'has failed to create an effective auditing regime'".
Tool: the saved snapshot `pd-arxiv-auditing-work-ll144.md` is truncated at 428 lines / 20172
bytes, cutting off mid-sentence in §3.2 (before the Findings/Discussion sections where these
claims would be sourced) — re-fetched live: `curl -s -m 20 https://arxiv.org/html/2402.08101v1`
(200, 146946 bytes), stripped to plain text.
Observation: "Using qualitative interviews with 16 experts and practitioners working within the
regime, we find LL 144 has failed to create an effective / auditing regime" (abstract,
line-wrapped in source).
Draft implies / Evidence implies: matches (line-wrap normalised).
Agreement: agree — but the saved corpus snapshot alone does not support this claim; it is
grounded only via live re-fetch outside the corpus. Recommend re-saving a fuller snapshot.
Edit: none to the artifact's prose; corpus-completeness note only.

### V16 — FAccT: "creates huge loopholes", "lobbying efforts", "imposes no obligations to cease
using any system"
Claim (§2.1).
Tool: same live re-fetch as V15.
Observation: "'[the AEDT definition] creates huge loopholes'. Participants with knowledge of the
law-drafting process pointed to lobbying efforts by both AI vendors and large employers to water
down the definition."; "The law imposes no obligations to cease using any system that an audit
discovers to cause disparate impact."
Draft implies / Evidence implies: matches verbatim (the artifact's "even one an audit finds
discriminatory" is its own gloss, correctly kept outside the quotation marks).
Agreement: agree (again, not supported by the saved/truncated snapshot alone — live-only)
Edit: none

### V17 — FAccT: "vague definitions, weak enforcement mechanisms, and structural misalignments"
Claim (§2.1): "A peer-reviewed 2024/2025 empirical study (FAccT) ... concludes the law ... because
of 'vague definitions, weak enforcement mechanisms, and structural misalignments.'"
Question: Does this exact phrase, or any close variant, appear anywhere in the paper?
Tool: `grep -i` for "vague", "weak enforcement", "misalignment", "structural" across the full
live-fetched plain text (74200 chars, the complete arXiv HTML paper including Discussion and
Conclusion).
Observation: "vague" appears twice — "what exactly constitutes a legitimate auditor remains
vague and undefined" and "its vague definitions and narrow scope ultimately failed to drive a
robust implementation" — neither matches the quoted phrase. Zero matches anywhere in the
document for "weak enforcement", "misalignment", or "structural" (as a term describing the law's
flaws).
Draft implies: this three-part phrase is a verbatim quote from the FAccT paper.
Evidence implies: no such phrase, or close paraphrase of it, exists in the paper (checked full
text, not just the truncated snapshot).
Agreement: **disagree**
Edit: path `10b...md:86` — old span: `"vague definitions, weak enforcement mechanisms, and
structural misalignments"` — remove the quotation marks (it is not a verbatim quote) and replace
with the paper's own language, e.g. cite instead "its vague definitions and narrow scope
ultimately failed to drive a robust implementation of bias audits" (verified verbatim, live
fetch) or drop the specific three-part framing.

### V18 — FAccT: "19 publicly posted audits"
Claim (§2.1): "despite thousands of covered employers, researchers found only '19 publicly
posted audits'".
Tool: same live re-fetch as V17.
Observation: "Of the thousands of employers in NYC, we could find only 19 who have publicly
posted audits."
Draft implies: the source states "19 publicly posted audits" as a contiguous phrase.
Evidence implies: the source's phrase is "19 who have publicly posted audits" — not the same
word string; the quoted span is a compressed paraphrase presented with quotation marks.
Agreement: **disagree** (minor relative to V17, but same class of error: paraphrase quoted as
verbatim)
Edit: path `10b...md:86` — old span: `"19 publicly posted audits"` — new span: `only 19
employers who have publicly posted audits` (paraphrase, no quote marks) or `"19 who have
publicly posted audits"` (if quote marks are kept, match the source order).

### V19 — AI Bill of Rights: five principles, 3-part repeating structure, key section headers
Claim (§2.2): five one-sentence principles; "WHY THIS PRINCIPLE IS IMPORTANT" /
"WHAT SHOULD BE EXPECTED OF AUTOMATED SYSTEMS" / "HOW THESE PRINCIPLES CAN MOVE INTO PRACTICE";
"The examples provided are not critiques or endorsements, but rather are offered as illustrative
cases"; principle #1 is 9 words.
Tool: grep `pd-ai-bill-of-rights-full-pdf.md`.
Observation: five `^You should` principle openers found (lines 142, 157, 202, 225, 242); all
three section headers found (536/584, 606/648/690, 733); "The examples provided are not critiques
or endorsements, but rather are offered as illustrative cases to help" (509) — verbatim.
"You should be protected from unsafe or ineffective systems." = 9 words by direct count.
Agreement: agree
Edit: none

### V20 — Debevoise assessment: "AI Storytelling", scope-boundary criticism, "national values
statement"
Claim (§2.2).
Tool: grep `pd-debevoise-aibor-assessment.md` and `pd-ai-bill-of-rights-full-pdf.md`.
Observation: "AI Storytelling uses these kinds of concrete examples of AI risks to allow
policymakers and AI developers to engage more effectively" (18, artifact's ellipsis correctly
elides "to allow ... to"); "nowhere in the Blueprint can you find examples of low-risk automated
systems that are expressly out of scope" (24, verbatim); "there will be pressure from regulators
and compliance professionals to bring those systems under the compliance regime as a matter of
prudence" (26 — artifact substitutes "[more]" for "those" with brackets, a proper editorial
convention); "a national values statement" (pd-ai-bill-of-rights-full-pdf.md:121, verbatim).
Agreement: agree
Edit: none

### V21 — SB 53 findings block: "(15 lettered findings, (a)–(o))"
Claim (§2.3): "a SECTION 1 'Legislature finds and declares' block (15 lettered findings, (a)–(o),
558 words — own count)".
Question: How many lettered findings does SECTION 1 actually contain, and what is the last
letter used?
Tool: grep `pd-ca-sb53-tfaia.md` for `^([a-z])` at the start of a finding line.
Observation: findings run `(a)` through `(p)` — line 153: "(p) It is the intent of the
Legislature to create more transparency, but collective safety will depend in part on ..." — a
16th, distinct finding after (o).
Draft implies: 15 findings, ending at (o).
Evidence implies: 16 findings, ending at (p).
Agreement: **disagree**
Edit: path `10b...md:100` — old span: `15 lettered findings, (a)–(o), 558 words` — new span:
`16 lettered findings, (a)–(p), ~547 words` (re-counted word count for (a)-(p) inclusive is 547
by a simple `.split()` count of the letter-stripped block; treat as approximate, own-count
convention, not authoritative to the word).

### V22 — SB 53 thresholds ($500M revenue, 10²⁶ FLOPs), 15-day/24-hour incident reporting, AG
enforcement
Claim (§2.3).
Tool: grep `pd-ca-sb53-tfaia.md`.
Observation: "annual gross revenues in excess of five hundred million dollars ($500,000,000)"
(195); "'Frontier model' means a foundation model that was trained using a quantity of computing
power greater than 10^26 integer or floating-point operations" (192); "shall report any critical
safety incident ... to the Office of Emergency Services within 15 days" (255); "shall disclose
that incident within 24 hours" (258); "A civil penalty ... shall be recovered in a civil action
brought only by the Attorney General" (311).
Agreement: agree
Edit: none

### V23 — Carnegie SB 53 assessment: "lighter touch", federal-deference mechanism, DeepSeek gap,
incident-bar critique, audit requirement removed
Claim (§2.3).
Tool: grep `pd-carnegie-sb53-assessment.md`.
Observation: "SB-53 takes a lighter touch, offering a more flexible framework with requirements
that companies can fill in as they establish best practices" (77, verbatim); "a novel mechanism
for federal deference" (105, verbatim); "DeepSeek's latest models would not be captured by this
threshold" (85, verbatim); "only incidents causing death, bodily injury, or materialized
catastrophic harm ... might also hamper the ability of governments to address future harms"
(102, verbatim); "This provision was removed before final passage" (109, verbatim, re: third-
party audit requirement).
Agreement: agree
Edit: none

### V24 — FTC press release: complaint trend, Khan quote, negative-list obligation phrase
Claim (§2.4).
Tool: grep `pd-ftc-click-to-cancel.md`.
Observation: "the number of complaints has been steadily increasing over the past five years and
in 2024 the Commission received nearly 70 consumer complaints per day on average, up from 42 per
day in 2021" (298, verbatim); "Too often, businesses make people jump through endless hoops just
to cancel a subscription ... Nobody should be stuck paying for a service they no longer want"
(291, verbatim, correct ellipsis for the middle sentence); "failing to provide a simple mechanism
to cancel the negative option feature and immediately halt charges" (303, verbatim).
Agreement: agree
Edit: none

### V25 — FTC vacatur: Eighth Circuit, "failed to conduct...", "$100 million" threshold, "could
open the door to future manipulation", "in full", July 2025
Claim (§2.4): "the rule was vacated in full by the Eighth Circuit in July 2025 — not on
substance, but because 'the FTC failed to conduct a required preliminary regulatory analysis'
once an internal estimate showed the rule's economic impact would exceed the $100M statutory
trigger ...; the court warned this shortcut 'could open the door to future manipulation of the
rulemaking process'".
Tool: `pd-sidley-ftc-click-to-cancel-vacated.md` is itself a WebFetch-tool paraphrase/summary
(its own header says so — direct curl is Cloudflare-blocked, confirmed again this session: plain
curl → 403), so re-verified with a fresh WebFetch on the live URL.
Observation (this session's WebFetch): "**Scope of Vacatur:** The Eighth Circuit vacated the rule
in its entirety, not just part of it." / "**Exact Date:** July 8, 2025" / "'the court held that
the Rule must be vacated in its entirety.'" / "'the U.S. Court of Appeals for the Eighth Circuit
vacated the Federal Trade Commission's ... Negative Option Rule ... on procedural grounds.'" —
the saved snapshot's own quotes ("the FTC failed to conduct a required preliminary regulatory
analysis", "$100 million", "could open the door to future manipulation of the rulemaking
process") match this session's fresh fetch too.
Draft implies: vacated in full, July 2025, procedural (not substantive) grounds, $100M trigger.
Evidence implies: same, confirmed by an independent live fetch this session.
Agreement: agree
Edit: none

### V26 — GOV.UK content principles: plain-English checklist, active-voice study (Flower, Hayes &
Swarts 1983), refund example, "direct but not too chatty" / complete-fill in / receive-get
Claim (§2.5).
Tool: grep `pd-govuk-content-principles.md`.
Observation: "use short sentences and paragraphs" (627); "regulation language spontaneously
translated passive sentences" (825, continues "into active sentences"); "Flower, L., Hayes J. R.,
and Swarts," (813) and "(Flower, Hayes and Swarts, 1983)" (827); "the passive sentence 'a refund
will be sent' implies that someone will send it and [someone will receive it, but neither party
is identified]. 'You will be sent a refund' [identifies the recipient] ... 'we will send you a
refund' is even more informative" (830-832, spans reconstructed across wrapped lines, verbatim);
"was offensive because it suggested they were childish and greedy" (686, verbatim); "The study
participants preferred language that was direct but not too / chatty. They preferred, for
example: complete to fill in; receive to get." (687-688, verbatim, line-wrapped in source).
Agreement: agree
Edit: none

### V27 — Platform headline word counts "uniformly ≤5 words across all ten policies"
Claim (§1.2): "Word count of the headline is uniformly ≤5 words across all ten policies (own
count from the saved text)."
Question: Re-running the count directly on the ten headline strings in
`pd-mamdani-platform.md` (lines 20-28), what is each headline's word count?
Tool: python `.split()` word count on each of the ten headline lines as they appear in the saved
file.
Observation: Freeze the rent.=3; Fast, fare free buses.=4; The Department of Community Safety=5;
No cost childcare.=3; City-owned grocery stores.=3; **Housing by and for New York.=6**; Cracking
down on bad landlords.=5; $30/hour by 2030.=3; **Baby baskets for New York's newborns=6**.
Draft implies: all ten headlines are ≤5 words.
Evidence implies: two of the ten ("Housing by and for New York."; "Baby baskets for New York's
newborns") are 6 words each.
Agreement: **disagree**
Edit: path `10b...md:26` — old span: `Word count of the headline is uniformly ≤5 words across
all ten policies` — new span: `Word count of the headline is ≤5 words for eight of the ten
policies; two ("Housing by and for New York.", "Baby baskets for New York's newborns") run to 6
words`. Also affects §3.8's rule ("A headline ... ≤5 words, matching every one of Mamdani's ten
platform headlines") at `10b...md:160` — same correction needed ("matching eight of Mamdani's
ten platform headlines").

### V28 — Rent-freeze and childcare section word counts (122-123 words, headline included)
Claim (§1.2): "The rent-freeze and childcare sections are both 122–123 words end to end,
headline included (own word count on the saved text)."
Tool: python `.split()` word count on the exact headline+paragraph spans transcribed from
`pd-mamdani-platform.md` lines 33-35 (rent-freeze) and 47-49 (childcare).
Observation: rent-freeze = 123 words; childcare = 122 words.
Draft implies / Evidence implies: 122-123 words for both, exactly as claimed.
Agreement: agree — re-computation confirms this claim precisely, unlike V27's headline-count
claim from the same paragraph.
Edit: none

### V29 — §1.7 communication-craft paragraph sourced to `pd-mamdani-bulletproof-communication.md`
Claim (§1.7): "Coverage of Mamdani's campaign video/communications team (a marketing-and-politics
blog, not a policy-design review) documents a deliberate register choice: short, informal video
explainers rather than press-release prose, an explicit 'no-meme' restraint policy, and a house
style described as feeling 'like a conversation you'd have with a friend'
(`pd-mamdani-bulletproof-communication.md`)."
Question: Does the cited file discuss a video/communications team, a no-meme policy, or contain
the quoted "conversation you'd have with a friend" phrase?
Tool: full read of `pd-mamdani-bulletproof-communication.md` (96 lines, complete article — a
media-training blog post about Mamdani's interview/speaking style, ends with the site's own
footer, not truncated).
Observation: the closest textual match is "He sounds, somehow, like a person having a
conversation" (line 31) — no "friend." No mention anywhere in the file of video, video
explainers, memes, a "no-meme" policy, or a communications/video team; the piece is about
interview answers and media-training technique, not campaign video content strategy.
Draft implies: the source documents a video team's deliberate register choice including a
no-meme policy, and contains the "conversation you'd have with a friend" line.
Evidence implies: none of this is in the source; the quoted phrase does not appear at all, and
the topic (video/memes) is absent from the entire piece.
Agreement: **disagree**
Edit: path `10b...md:70` — the whole sentence should be struck or re-sourced. If a source
exists elsewhere in the corpus discussing Mamdani's campaign video strategy specifically (a
commonly-reported real phenomenon, distinct from this citation), re-cite that source instead;
otherwise remove the claim and its quote entirely, since as written it is unsupported by, and in
its quoted phrase contradicted by, the only citation given.

### V30 — Before/after rewrite C1: does the obligation preserve 08 §3.2's scope?
Claim (§3.10, Rewrite 1): "Before" is quoted verbatim from 08 §3.2 (confirmed: `08-triad-
analysis.md`'s C1 clause cell matches character-for-character). "After" obligation: "Before the
agent runs a delete, transfer, publish, or cancel action, the enforcement point must show the
approver what the action will affect ... If the system cannot generate that preview, it must
deny the action rather than guess."
Question: Does the "after" obligation's action-type list and the general trigger condition match
08 §3.2's C1 clause and 09's C1.1-C1.5?
Tool: Read `08-triad-analysis.md:199` (C1 row) and `09-framework-draft.md:306-320` (C1.1-C1.5).
Observation: 08's C1 clause covers "Irreversible or externally visible calls (delete, destroy,
transfer, send, publish, cancel another party's record)" — six example verbs under a general
category. 09's C1.1 covers "every irreversible action" generally, with C1.5 stating irreversibility
is "decided by a registry of verbs and resources held at the enforcement point, not by the
model's judgment" — i.e., explicitly not limited to a fixed enumerated list. The rewrite's
Obligation names only four verbs ("delete, transfer, publish, or cancel"), omitting "destroy"
and "send", and drops the general "irreversible or externally visible" framing entirely.
Draft implies: the rewrite is a faithful restatement of the same obligation.
Evidence implies: the rewrite narrows the clause's trigger condition to four enumerated verb
types, contradicting 09's explicit design choice (C1.5) that the trigger is not a closed
enumerated list.
Agreement: **disagree** (this is check-4's exact target: an "after" version that narrows an
obligation)
Edit: path `10b...md:188` — old span: `Before the agent runs a delete, transfer, publish, or
cancel action` — new span: `Before the agent runs an irreversible or externally visible action —
such as a delete, destroy, transfer, send, publish, or cancel` (restores the general trigger and
the two dropped verbs).

### V31 — Before/after rewrite C7: does the obligation preserve 08 §3.2 / 09's C7.1-C7.4?
Claim (§3.10, Rewrite 3): "Before" quoted verbatim from 08 §3.2 (confirmed exact match). "After"
Obligation: "The deployer names one accountable reviewer for oversight metrics. Every month, that
reviewer receives a report showing: how many approvals were requested per task, what share were
overridden, how long review took, and how many incident-response drills the system passed. ..."
Question: Does the rewrite's Obligation paragraph state the "gating on and scope narrow by
default; disabling either is attributed, logged and expires" requirement that 08's own quoted
"Before" text (and 09's C7.1/C7.2) make MUST-level obligations, and does its metrics list match
09's C7.3?
Tool: Read `08-triad-analysis.md:199` (C7 row, the same text the artifact quotes as "Before") and
`09-framework-draft.md:406-417` (C7.1-C7.4).
Observation: 09's C7.1: "The deployer MUST ship the harness with gating on and scope narrow by
default." C7.2: "Turning off a gate, or widening scope beyond the task declaration, MUST be a
logged act attributed to a named person, with an expiry." C7.3 metrics: "approvals per task;
override rate ...; median review time; task completion rate." The rewrite's Obligation paragraph
contains no sentence stating the default-on/attributed-disable requirement (C7.1/C7.2) — the
Principle and Why-this-matters paragraphs discuss it narratively, but the testable Obligation
clause, per the style guide's own rule #3, is supposed to be "the testable clause itself, kept
separate." Additionally the rewrite's fourth metric, "how many incident-response drills the
system passed," replaces 09's fourth metric "task completion rate" — a genuinely different
measurement, not present in either 08 or 09's C7 text at all.
Draft implies: the rewrite is a faithful restatement, moving the same testable content into a
better-organized form.
Evidence implies: the rewrite's Obligation section omits C7.1/C7.2 (the default-on, attributed-
disable requirement) entirely, and silently substitutes a new, uncited metric for "task
completion rate."
Agreement: **disagree** — this is the report's most consequential before/after gap: rule #3's
own promise ("the testable clause itself... kept separate... never folded into the narrative
paragraph") is violated by moving a MUST-level requirement out of the Obligation and into
un-testable narrative prose, and a metric is swapped without acknowledgment.
Edit: path `10b...md:206` — insert a sentence into the Obligation, before "The deployer names one
accountable reviewer...": `The system ships with every safety gate on and every scope narrowed
to the task by default. Turning a gate off, or widening scope, is only ever a logged act with a
named person's name on it and a built-in expiry date.` Also revert `how many incident-response
drills the system passed` → `what share of tasks were completed` (matching 09 C7.3's "task
completion rate"), or explicitly flag the drills metric as a proposed addition beyond 09.

### V32 — Before/after rewrite C3: does the obligation preserve 08 §3.2's "prohibitions" clause?
Claim (§3.10, Rewrite 2): "Before" quoted verbatim (confirmed exact match: "Modes, stops,
prohibitions and environmental boundaries..."). "After" Obligation: "The enforcement point — not
the agent — tracks every active mode, stop, and boundary..."
Question: Does the rewrite's enumerated list of tracked items ("mode, stop, and boundary") cover
everything the "Before" text's list ("Modes, stops, prohibitions and environmental boundaries")
covers?
Tool: close read of both spans, cross-checked against 09's C3.1 ("every mode, stop, prohibition
and environmental boundary").
Observation: the rewrite's Obligation names "mode, stop, and boundary" but never uses the word
"prohibition" or a clear synonym for it; 08 and 09 both explicitly list "prohibitions" as a
fourth, distinct tracked category (separate from "environmental boundary").
Draft implies: the rewrite fully covers the "Before" text's four-part list.
Evidence implies: one category ("prohibitions") is not named in the rewrite's Obligation, though
it may be intended to fall under "boundary" — ambiguous, not a clean substitution.
Agreement: disagree, but low-severity (an omission/ambiguity, not a stated contradiction) —
recorded separately from V30/V31's higher-severity findings.
Edit: path `10b...md:197` — old span: `tracks every active mode, stop, and boundary` — new span:
`tracks every active mode, stop, prohibition, and boundary` (restores the fourth category by
name).

### V33 — DCS memo "38-page report" characterization
Claim (§1.3): "The Department of Community Safety memo (... a Google Doc linked from the
platform, 38-page report)."
Tool: `pd-mamdani-community-safety-memo.md` is a plain-text export ("Via: docs.google.com
export?format=txt") which does not preserve the source Google Doc's page breaks/pagination; the
file's own internal cross-references only go up to "page 8" and give no total.
Observation: no page-count metadata is present in the saved snapshot or derivable from it; a
live re-fetch of a Google Doc export URL likewise would not reveal the rendered page count
without opening the document in an editor/viewer that paginates it.
Draft implies: the source document is 38 pages.
Evidence implies: neither confirmed nor contradicted — the corpus format cannot answer this
question.
Agreement: evidence silent / unverifiable from available tools within this session's bounds
Edit: none proposed; recommend either dropping the specific "38-page" figure or sourcing it to a
page-count-preserving format (PDF export) if the claim is to remain.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| `10b-policy-voice-and-style.md:56` | `"5,000+ violations across 83 buildings with 14,000 complaints"` | `more than 5,000 housing violations and 14,000 complaints across 83 buildings` (drop quote marks) | V11, `pd-mamdani-eo-protect-tenants.md:31` |
| `10b-policy-voice-and-style.md:86` | `"vague definitions, weak enforcement mechanisms, and structural misalignments"` | drop quote marks / re-cite as `"its vague definitions and narrow scope ultimately failed to drive a robust implementation of bias audits"` | V17, live arxiv.org/html/2402.08101v1 fetch, this session |
| `10b-policy-voice-and-style.md:86` | `"19 publicly posted audits"` | `"19 who have publicly posted audits"` (match source order) or drop quotes | V18, same live fetch |
| `10b-policy-voice-and-style.md:100` | `15 lettered findings, (a)–(o), 558 words` | `16 lettered findings, (a)–(p), ~547 words` | V21, `pd-ca-sb53-tfaia.md:132-153` |
| `10b-policy-voice-and-style.md:26` | `Word count of the headline is uniformly ≤5 words across all ten policies` | `≤5 words for eight of the ten; two run to 6 words ("Housing by and for New York.", "Baby baskets for New York's newborns")` | V27, `pd-mamdani-platform.md:20-28` |
| `10b-policy-voice-and-style.md:160` | `matching every one of Mamdani's ten platform headlines` | `matching eight of Mamdani's ten platform headlines` | V27 (same) |
| `10b-policy-voice-and-style.md:70` | entire sentence about video team / no-meme policy / "conversation you'd have with a friend" | strike, or re-cite to an actual source about Mamdani's campaign video strategy | V29, `pd-mamdani-bulletproof-communication.md` (full read, no match) |
| `10b-policy-voice-and-style.md:188` | `Before the agent runs a delete, transfer, publish, or cancel action` | `Before the agent runs an irreversible or externally visible action — such as a delete, destroy, transfer, send, publish, or cancel` | V30, `08-triad-analysis.md:199` C1 row, `09-framework-draft.md:306-320` |
| `10b-policy-voice-and-style.md:206` | Obligation paragraph lacks default-on/attributed-disable clause; `how many incident-response drills the system passed` | insert default-on/attributed-disable sentence; revert to `what share of tasks were completed` (or flag drills as an addition) | V31, `08-triad-analysis.md:199` C7 row, `09-framework-draft.md:406-417` |
| `10b-policy-voice-and-style.md:197` | `tracks every active mode, stop, and boundary` | `tracks every active mode, stop, prohibition, and boundary` | V32, `08-triad-analysis.md:199` C3 row, `09-framework-draft.md:155` |

## Attribution report (≤5 snippets)

1. "we find LL 144 has failed to create an effective / auditing regime" — arxiv.org/html/2402.08101v1, live fetch this session (abstract).
2. "The law imposes no obligations to cease using any system that an audit discovers to cause disparate impact." — same live fetch.
3. "Zohran Kwame Mamdani\nMayor" (EO 11 signature block, after "§ 6. This Order shall take effect immediately.") — live fetch of nyc.gov/mayors-office/news/2026/01/executive-order-11 with browser UA (plain curl 403s).
4. "(p) It is the intent of the Legislature to create more transparency..." — `corpus/sources/web/pd-ca-sb53-tfaia.md:153`.
5. "He sounds, somehow, like a person having a conversation." — `corpus/sources/web/pd-mamdani-bulletproof-communication.md:31` (the actual closest text to the artifact's fabricated "like a conversation you'd have with a friend").

## Could-not-verify list

- §1.3's "38-page report" page count (V33) — format (txt export) cannot answer this.
- The precise SB 53 findings-block word count beyond an approximate re-count (V21) — own-count
  conventions differ on tokenization of dollar figures and exponents.

## Bounds hit

None — every claim checked resolved to agree, disagree, or evidence-silent within the 7-step
budget; no claim required a third iteration.
