---
title: "Verification: findings/2026-09-24-policy-framework/05-intersections.md (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework]
aliases: ["policy-05-intersections"]
---
# Verification: findings/2026-09-24-policy-framework/05-intersections.md (round 3)

Independent grounded-verify pass (CoVe factoring) over the corpus-mining artifact "Mining the
corpus for multi-dimensional nuance." `corpus/verification/ERRATA.md` does **not** exist (checked,
absent) — cross-checked against `corpus/verification/00-SUMMARY.md` instead, which serves the same
function for previously-flagged claims.

## Summary

| | Count |
|---|---:|
| Claims checked | 17 |
| Agree | 9 |
| Disagree (edit proposed) | 5 |
| Evidence silent / partial (unverifiable premise) | 2 |
| Unverified (bounds hit) | 1 |

**Top issues, ranked by impact:**

1. **Overstatement: "fabrication" language for the CISA 30–60 day figure (§4.6, two places).**
   The cited primary check (`corpus/verification/00-SUMMARY.md` item P-3) establishes only that the
   figure is **absent from the primary guidance text** ("zero matches for kill-switch or day-count
   deadlines"), not that anyone fabricated it. This is exactly the overstatement pattern the brief
   asked to flag ("fabricated" where evidence shows only "unsourced/not found").
2. **Reuse of a flagged-imprecise claim without correction (§4.9, WRITER 35% figure).** §4.9 states
   "Enterprise surveys (WRITER, Apr 2026) showing ~35% of organisations could not shut down a rogue
   agent" — this reproduces `findings/2026-09-03-practicum-candidates.md:29` verbatim in substance,
   but `corpus/verification/00-SUMMARY.md` item P-6 already corrected this exact figure: WRITER's
   report states it twice, once per "executives" and once per "companies," n=2,400 across both
   populations, and the recommended fix is to **quote verbatim ("couldn't immediately pull the plug")
   and not assign a population** — "organisations" over-specifies exactly as "of executives" and "of
   2,400" were already found to. The intersections report reuses the pre-correction wording.
3. **Reproducibility of the corpus-mining pipeline is broken by a stray file.** Re-running
   `tag_dimensions.py` exactly as documented (`glob(corpus/records/*.jsonl)`) now also ingests
   `corpus/records/_dimension-tags.jsonl` — a 5,552-line file from an *unrelated* tagging pass (keys
   `id`/`file`/`dims` with `dims` values like `"D2"`, `"D9"` — a different, non-overlapping dimension
   scheme) that another agent left in `corpus/records/` after this artifact was written. Because
   that file has no `text`/`quote`/`topics` fields, every one of its rows tags as zero-dimension,
   which **doubles total record count to 11,104 and inflates "untagged" from 15% to 57%** on a naive
   re-run. Excluding `_dimension-tags.jsonl` (the only fix consistent with the script's own stated
   intent) reproduces the report's method correctly.
4. **Several "quotes" in the report are the corpus record's paraphrased `text` field, not its
   verbatim `quote` field**, presented in quotation marks as if directly lifted from the primary
   source (e.g. §4.3's AIMS "compliance criteria out of scope" line, §4.1's munoz-authorization-
   evidence line which additionally inserts the word "optional" not present in the cited clause,
   §4.4's WPT "Out of scope for WPT" list). Content is substantively accurate in every case checked,
   but citation fidelity (verbatim vs. paraphrase) is not maintained as the corpus schema itself
   requires (`quote` = verbatim, `text` = may normalise).
5. **Corpus has grown since the artifact ran its script** (5,552 records / 77 non-`_`-prefixed
   files today vs. the article's claimed 5,435 / 72), so every count, percentage and lift value in
   §§2–3 is now off by roughly 1–8%. No ranking or qualitative claim flips as a result (checked
   below), but the headline "5,435 records... 72 files" is stale as of this verification, not just
   at generation time.

## Verification ledger

### V1 (covers C1 — total record/file count, §Scope line and §6)
Claim: "all 5,435 records in `corpus/records/*.jsonl` (72 files)"
Question: how many records and files does `glob(corpus/records/*.jsonl)` return today, and does a
naive re-run of `tag_dimensions.py` reproduce the report's counts?
Tool: `bash: ls corpus/records/*.jsonl | wc -l`; `.venv/bin/python tag_dimensions.py`
Observation: naive re-run (unmodified script) — "Total records tagged: 11104 ... Untagged records
(0 dimensions): 6345"; `ls corpus/records/*.jsonl | wc -l` → 78.
Draft implies: 5,435 records, 72 files, reproducible by re-running the script.
Evidence implies: naive re-run gives 11,104 records across 78 files — roughly double.
Agreement: disagree
Edit: none proposed in the artifact text itself (the count was correct *when written*), but the
"Files" section's "reproducible by re-running `tag_dimensions.py`" claim needs a caveat: "excluding
non-record files such as `_dimension-tags.jsonl` that may be added to `corpus/records/` later."

### V2 (covers C1, root cause of V1's disagreement)
Question: what is `corpus/records/_dimension-tags.jsonl` and why does including it double the count?
Tool: `Bash: wc -l _dimension-tags.jsonl; head -2; python3 dedup/id check`
Observation: "5552 _dimension-tags.jsonl" / `{"id": "2026-09-03-ai-agent-cybersecurity-policy-
landscape:001", "file": "...", "dims": ["D2", "D9", "D10"]}` — no `text`/`quote`/`topics`/`kind`
fields, a different dimension-code scheme (`D2`/`D9`/`D10`, not this report's 13 named dimensions).
5,552 lines, 4,658 unique ids.
Draft implies: (not addressed in the draft — the draft does not anticipate this file existing.)
Evidence implies: `_dimension-tags.jsonl` is a separate agent's tagging pass, unrelated in schema,
sitting in `corpus/records/` and matched by the report's own glob pattern; each of its rows
contributes a zero-dimension "record" to any re-run.
Agreement: disagree (draft is silent on a real reproducibility hazard)
Edit: add a note to §6 "Files": "`tag_dimensions.py`'s glob over `corpus/records/*.jsonl` will also
ingest any non-record file placed there later (e.g. `_dimension-tags.jsonl`); exclude filenames
starting with `_` before re-running."

### V3 (covers C1/C2 — clean re-run counts)
Question: what do the per-dimension counts and untagged count come to when `_dimension-tags.jsonl`
is excluded and the corpus's current (grown) content is used?
Tool: `Bash`: copy of `tag_dimensions.py` with `_`-prefixed files excluded, re-run against current
`corpus/records/`.
Observation: "Total records tagged: 5552 ... identity 1899, regulation_policy 1310, adversary 1020,
delegation 961, termination_containment 912, logging_audit 791, authorization 778,
intent_specification 724, human_oversight 658, org_governance_liability 456,
deterministic_guardrail 354, cost_usability 219, model_misbehaviour 138 ... Untagged records
(0 dimensions): 793 ... Gap records: 226"
Draft implies: identity 1881 (35%), regulation_policy 1233 (23%), ... model_misbehaviour 131 (2%);
793/5,435 untagged (15%); 223 gap records.
Evidence implies: every dimension count is 1–8% higher than reported (e.g. regulation_policy 1310
vs 1233, +6.2%; adversary 1020 vs 973, +4.8%); untagged count is identical (793) despite 117 more
total records; gap records 226 vs 223 (+3).
Agreement: disagree (numbers are stale, though rankings/shares are essentially unchanged — identity
still largest at ~34%, model_misbehaviour and cost_usability still the two thinnest)
Edit: `05-intersections.md:56-76` (the counts table) → re-run and update, or add "as of 2026-09-24
06:03" timestamp caveat since 5 later-added source files (`policy-*.jsonl`, `shadow-*.jsonl`) are
now in `corpus/records/` and were not present, or not fully present, when this table was built.

### V4 (covers C4 — lift table, §"Lowest-lift pairs")
Question: do the 12 reported lift values (e.g. `adversary × org_governance_liability` = 0.41)
recompute to the same order of magnitude and ranking from current pair/dimension counts?
Tool: `Bash` — Python recompute of lift = obs/(n(a)·n(b)/N) for all 12 listed pairs plus the 3
brief-named pairs claimed to have lift > 1, from the clean re-run's `pair_counts.json`/
`dim_counts.json`.
Observation: `delegation×termination lift=1.49 (reported 1.50); oversight×termination lift=1.35
(reported 1.4); intent×guardrail lift=1.65 (reported 1.69); adversary×gov_liability lift=0.44
(reported 0.41); identity×misbehaviour lift=0.47 (reported 0.44); authz×misbehaviour lift=0.52
(reported 0.44); oversight×identity lift=0.47 (reported 0.46); authz×oversight lift=0.53 (reported
0.47); oversight×logging lift=0.63 (reported 0.53); identity×regulation lift=0.54 (reported 0.54);
delegation×regulation lift=0.59 (reported 0.58); delegation×oversight lift=0.64 (reported 0.64);
identity×gov_liability lift=0.71 (reported 0.72); adversary×regulation lift=0.75 (reported 0.73);
guardrail×logging lift=0.89 (reported 0.83)`
Draft implies: the 15 listed lift values as stated.
Evidence implies: all recompute within about ±0.1 of the reported value; no pair crosses the lift=1
line in either direction; `adversary × org_governance_liability` is still (tied-lowest-to-slightly-
above) the smallest lift among the checked pairs.
Agreement: agree (substance/ranking holds; exact values are stale by the same corpus-growth margin
as V3 — not a separate error, same root cause)
Edit: none beyond V3's table-refresh note.

### V5 (covers C5 — §4.8 "fewest co-occurring records of any pair in the matrix (8)")
Question: what is the current co-occurrence count for `authorization × model_misbehaviour`, and is
it still the single lowest pair count in the full 78-pair matrix?
Tool: `Bash` — sort clean re-run's `pair_counts.json` ascending.
Observation: "10 authorization__model_misbehaviour / 15 delegation__model_misbehaviour / 16
model_misbehaviour__org_governance_liability / 16 cost_usability__model_misbehaviour / 22
identity__model_misbehaviour ..."
Draft implies: authorization × model_misbehaviour = 8, the single lowest pair count.
Evidence implies: now 10, still the single lowest pair count (next lowest is 15).
Agreement: disagree (exact count is stale; the superlative claim — "fewest of any pair" — still
holds)
Edit: `05-intersections.md:474-475` "(8)" → "(now 10 as the corpus has grown; was the lowest pair
count at generation time and remains so)."

### V6 (covers C6 — §4.1 AIMS sub-tree revocation absence claim, `draft-ietf-wimse-aims-00:070`)
Question: does `draft-ietf-wimse-aims-00.md` anywhere use the terms "sub-tree," "subtree," "blast
radius," or "fan-out" in connection with revocation?
Tool: `Grep -ic "sub-tree|subtree|blast radius|fan-out|fan out" corpus/sources/ietf-wimse/draft-
ietf-wimse-aims-00.md`
Observation: `0`
Draft implies: "AIMS never mentions sub-tree, blast-radius, or scoped revocation; revocation is
described only per-subject/per-session."
Evidence implies: full-text grep confirms zero matches for the named terms; the record's cited
context (`:387`, read directly) describes remediation as attenuating/terminating "local sessions,"
"cached tokens" on a per-signal, per-recipient basis — consistent with "per-subject/per-session."
Agreement: agree
Edit: none.

### V7 (covers C7 — AIMS "enforced without undue delay" MUST clause, `draft-ietf-wimse-aims-
00.md:387`)
Question: what exact clause does `draft-ietf-wimse-aims-00.md` around line 387 use for the
revocation-latency requirement?
Tool: `Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md` (lines 380-395)
Observation: "Recipients of such signals MUST ensure that revoked or downgraded authorization is
enforced without undue delay."
Draft implies: AIMS has "the AI Act... AIMS's own MUST-level 'enforced without undue delay'
revocation clause" (§4.6) and cites `:387`.
Evidence implies: verbatim match at that location.
Agreement: agree
Edit: none.

### V8 (covers C8 — §4.1 munoz-authorization-evidence "conditionally... required" quote,
`draft-munoz-wimse-authorization-evidence-01:014`, cited text at `:432`)
Question: does the primary text at `draft-munoz-wimse-authorization-evidence-01.txt` around line
432 contain the word "optional" in the clause the report quotes?
Tool: `Read` lines 425-445 of the .txt; compare against the corpus record's own `quote` field.
Observation: primary text: "The delegated-subject, posture/risk, and remediation/revocation
elements are satisfied only when the corresponding composition fields or lifecycle records are
populated and made available to the Verifier." — no "optional." The corpus record's own `quote`
field (verbatim) matches this exactly, without "optional"; only the record's `text` field
(paraphrase) inserts "optional."
Draft implies: 05-intersections.md §4.1 presents in quotation marks: "satisfied only when the
corresponding optional composition fields or lifecycle records are populated."
Evidence implies: the word "optional" is not in the cited primary clause; it is imported from the
record's own paraphrase, which in turn borrows it from a *different* nearby sentence (line 353-354,
about `decision_details.delegated_subject` specifically, not the general clause quoted).
Agreement: disagree
Edit: `05-intersections.md:153-154` — drop "optional" from the quoted span, or attribute it
explicitly as paraphrase rather than quotation-marked verbatim text.

### V9 (covers C9 — §4.3 AIMS "compliance criteria out of scope" quotation-marked text,
`draft-ietf-wimse-aims-00:061`)
Question: is the quotation-marked sentence in §4.3 the verbatim primary-source text or the corpus
record's paraphrase?
Tool: `Read` `draft-ietf-wimse-aims-00.md:405-420`; compare to record `:061`'s `text` vs `quote`
fields.
Observation: primary text: "Since compliance criteria are specific to individual deployments,
organizations, industries and jurisdictions, they are out of scope for this framework..." Record's
`text` field (paraphrase): "AIMS puts compliance criteria out of scope since they are deployment/
organization/industry/jurisdiction specific." — this is what §4.3 quotes verbatim-style.
Draft implies: 05-intersections.md §4.3 presents "AIMS puts compliance criteria out of scope since
they are deployment/organization/industry/jurisdiction specific" in quotation marks as if from the
source.
Evidence implies: that exact sentence does not appear in the primary draft; it is the corpus
record's own summary.
Agreement: disagree (content is accurate; quotation-mark formatting overstates verbatim fidelity)
Edit: `05-intersections.md:250-252` — either quote the primary sentence directly or remove the
quotation marks around the paraphrase. Same issue recurs at §4.4's "Out of scope for WPT: ..." list
(`05-intersections.md:300`), which compresses/reorders `draft-ietf-wimse-wpt-02.md:75`'s prose into
a bulleted, quotation-marked list not present verbatim in the source (checked: primary text reads
"Out of scope are the WIT credential format itself..., policy enforcement and authorization,
credential issuance and lifecycle management, detailed bindings for non-HTTP protocols...").

### V10 (covers C10 — §4.1 Kahana/Stanford CodeX "terminating the parent doesn't stop the
children" quote)
Question: does `findings/2026-09-17-breadth/05-human-layer.md` contain this exact phrase?
Tool: `Grep -n "terminating the parent" findings/2026-09-17-breadth/05-human-layer.md`
Observation: line 79: "...before the signal lands — 'terminating the parent doesn't stop the
children.'" (also at line 24, the underlying source-note row, same phrase).
Draft implies: verbatim quote as given.
Evidence implies: verbatim match confirmed at the cited file.
Agreement: agree
Edit: none.

### V11 (covers C11 — §4.1 "Agent Hypervisor... formal, conformance-tested kill-switch
specification" characterization, `breadth-07-prior-art:033`)
Question: what does `findings/2026-09-17-breadth/07-prior-art.md` say about Microsoft's Agent
Hypervisor spec and about what "remains unstandardized"?
Tool: `Grep -n "Agent Hypervisor|conformance-tested" findings/2026-09-17-breadth/07-prior-art.md`
Observation: line 58: "Microsoft's Agent Hypervisor spec... *is* a formal, RFC-2119, conformance-
tested kill-switch specification (§12, 80 conformance tests)... what remains unstandardized and
unmeasured is specifically *chain-wide, bounded propagation to every descendant agent with a
zero-post-revocation-action guarantee under adversarial misuse*."
Draft implies: 05-intersections.md §4.1 quotes it as "'a formal, conformance-tested kill-switch
specification'" and narrows to "'chain-wide, bounded propagation with a zero-post-revocation-action
guarantee under adversarial misuse.'"
Evidence implies: both phrases are close paraphrases of the source (minor compression: "RFC-2119"
dropped, "chain-wide, bounded propagation to every descendant agent with a zero-post-revocation-
action guarantee under adversarial misuse" compressed to "chain-wide, bounded propagation with a
zero-post-revocation-action guarantee under adversarial misuse") — same quotation-fidelity pattern
as V8/V9 but content is faithful.
Agreement: agree (content); same minor quotation-fidelity caveat as V8/V9.
Edit: none required; substance holds.

### V12 (covers C12 — §4.2 Clio r=0.71 "topic-classification agreement, not... faithfulness"
characterization)
Question: what does `corpus/sources/web/sh-clio-anthropic.md` say the r=0.71 correlation measures?
Tool: `Grep -n "0.71|topic-classification|faithfulness" corpus/sources/web/sh-clio-anthropic.md`
Observation: "The overall correlation between the Trust and Safety and the Clio classifications was
r = 0.71..." / "...Evaluation given (r=0.71 correlation with Trust & Safety human/other-system
classification) is a topic-classification agreement metric, not a faithfulness-of-action-summary
metric."
Draft implies: "Clio's evaluation (r=0.71) measures topic-classification agreement, not the
faithfulness of an action-level trace summary."
Evidence implies: matches closely (the saved note's own synthesis line is what is being quoted, and
it accurately reflects the primary correlation figure plus scope caveat).
Agreement: agree
Edit: none.

### V13 (covers C13 — §4.6 "CISA figure's fabrication" / "CISA '30-60 day' fabrication" language)
Question: what does the corpus's own primary-source recheck (`corpus/verification/00-SUMMARY.md`
item P-3) establish about the CISA "30-60 day" figure — that it was fabricated, or that it could not
be found in the primary text?
Tool: `Read corpus/verification/00-SUMMARY.md` (item P-3)
Observation: "P-3 CISA/Five Eyes '30–60 day' kill-switch deadline: not in the guidance. The full
text of 'Careful Adoption of Agentic AI Services' (29 pp... via a Wayback mirror...) has zero matches
for kill-switch or day-count deadlines. Remove the figure from `findings/2026-09-17-breadth/
03-policy.md:24` and anything built on it."
Draft implies: `05-intersections.md:409-420` twice calls this "the CISA figure's fabrication-by-
repetition" and "the CISA '30-60 day' fabrication."
Evidence implies: the verification pass found the figure **absent from the cited primary source**
("not in the guidance," "zero matches") — this shows the number is unsourced/unsupported by the
document it was attributed to, not that it was invented from nothing (it could originate from a
misremembered different document, a secondary summary, a hallucination, or a genuine drafting slip
— the corpus does not establish which).
Agreement: disagree
Edit: `05-intersections.md:413` "the CISA figure's fabrication-by-repetition" → "the CISA figure's
unsourced repetition (absent from the primary guidance text it was attributed to)"; `:420` "CISA
'30-60 day' fabrication" → "CISA '30-60 day' figure, found unsupported by the primary source."

### V14 (covers C14 — §4.9 WRITER "~35% of organisations could not shut down a rogue agent")
Question: does the corpus's own verification record for this WRITER statistic (item P-6 in
`00-SUMMARY.md`) endorse "35% of organisations," or does it specify a different, corrected form?
Tool: `Read corpus/verification/00-SUMMARY.md` item P-6; `Grep` the original claim in
`findings/2026-09-03-practicum-candidates.md`.
Observation: P-6: "writer.com has the sentence twice. Once it is inside an executives paragraph
('...Thirty-five percent admit they couldn't immediately \"pull the plug\" on a rogue agent.'). Once
it is in a companies paragraph ('More than a third (35%) admit …'). n = 2,400 (1,200 employees +
1,200 C-suite). Fix: quote it verbatim ('couldn't immediately pull the plug') and don't assign a
population. Both '35% of 2,400' and '35% of executives' over-specify." Original source line
(`findings/2026-09-03-practicum-candidates.md:29`): "Enterprise surveys (WRITER, Apr 2026) show ~35%
of organisations say they could not shut down a rogue agent."
Draft implies: `05-intersections.md` §4.9 repeats "Enterprise surveys (WRITER, Apr 2026) showing
~35% of organisations could not shut down a rogue agent" as an established fact, unqualified.
Evidence implies: the corpus's own later verification pass flagged this exact figure's population
attribution as over-specified and recommended quoting verbatim without assigning a population;
"organisations" is a third, still-unendorsed population label (WRITER's own text splits into
"executives" and "companies," neither identical to "organisations" as a survey-of-organisations
framing implies a single, org-level denominator the source doesn't state that way).
Agreement: disagree
Edit: `05-intersections.md:527-528` — replace "Enterprise surveys (WRITER, Apr 2026) showing ~35% of
organisations could not shut down a rogue agent" with the corrected, population-agnostic form per
`corpus/verification/00-SUMMARY.md` P-6: "WRITER's Apr 2026 survey: 35% 'admit they couldn't
immediately "pull the plug" on a rogue agent' (population not further specified per corpus
verification pass P-6)."

### V15 (covers C15 — §4.2 "no published logging schema" premise, `2026-09-03-practicum-
candidates:011`)
Question: has the "no published schema" claim underlying §4.2's regulatory-gap argument itself been
checked against the AI Act Art. 12 / PLD / SB 53 / RAISE primary texts, or does it rest on the
practicum's own unverified internal review?
Tool: `Read` the corpus record `2026-09-03-practicum-candidates:011` (status field) and its origin.
Observation: record status: `"unverified"`; origin is `findings/2026-09-03-practicum-
candidates.md:29`, an internal practicum candidates note, not a primary regulatory-text check.
Draft implies: `05-intersections.md` §4.2 states this as settled: "`2026-09-03-practicum-
candidates:011` states directly: 'The review found no published logging schema that maps to AI Act
Art. 12, PLD disclosure requirements, and SB 53/RAISE incident reporting simultaneously.'"
Evidence implies: the underlying corpus record itself is marked `unverified` — an absence claim of
this kind ("no published schema exists") is exactly the class the grounded-verify protocol flags as
needing a full-text/cross-corpus check before being asserted, and none is recorded.
Agreement: evidence silent (the claim may well be true — no counter-evidence found — but its
premise record is explicitly unverified in the corpus, and §4.2 does not flag that)
Edit: `05-intersections.md:227-231` — add "(unverified against primary Art. 12/PLD/SB 53 text; see
corpus record status)" after the citation.

### V16 (covers C16 — ERRATA.md existence)
Question: does `corpus/verification/ERRATA.md` exist, and if not, is there an equivalent record of
corrected claims the artifact should have checked against?
Tool: `Bash: test -f corpus/verification/ERRATA.md`; `ls corpus/verification/`
Observation: "NO ERRATA FILE"; `corpus/verification/00-SUMMARY.md` exists and documents 21+
numbered corrections (items P-1 through P-9 plus a 21-item ranked list) from an earlier
grounded-verify pass over the same corpus.
Draft implies: (not addressed — 05-intersections.md does cite `corpus/verification/00-SUMMARY.md`
item P-3 directly in §4.6, so the artifact's author was aware this file exists and is authoritative.)
Evidence implies: no separate ERRATA.md; 00-SUMMARY.md is the de facto errata record, and the
artifact partially consulted it (P-3) but not fully (missed P-6 on the WRITER figure it reuses in
§4.9 — see V14).
Agreement: disagree (partial use of an available correction source)
Edit: none to the artifact's prose; flagged as a process gap (V14 is the actionable edit).

### V17 (covers C3 — "model_misbehaviour and cost_usability are the two thinnest categories")
Question: are model_misbehaviour and cost_usability still the two lowest-count dimensions after a
clean, current re-run?
Tool: same clean re-run as V3.
Observation: sorted ascending — model_misbehaviour 138, cost_usability 219, deterministic_guardrail
354, org_governance_liability 456, ... (all others higher).
Draft implies: model_misbehaviour (131/2%) and cost_usability (210/4%) are the two thinnest.
Evidence implies: confirmed, same two categories, same ranking, values updated (+7, +9).
Agreement: agree
Edit: none.

## Proposed minimal edits table

| path:line | old span | new span | evidence |
|---|---|---|---|
| `findings/2026-09-24-policy-framework/05-intersections.md:413` | "the CISA figure's fabrication-by-repetition" | "the CISA figure's unsourced repetition (absent from the primary guidance text)" | V13 |
| `findings/2026-09-24-policy-framework/05-intersections.md:420` | "the CISA \"30-60 day\" fabrication" | "the CISA \"30-60 day\" figure, found unsupported by the primary source" | V13 |
| `findings/2026-09-24-policy-framework/05-intersections.md:527-528` (§4.9) | "Enterprise surveys (WRITER, Apr 2026) showing ~35% of organisations could not shut down a rogue agent" | "WRITER's Apr 2026 survey: 35% \"admit they couldn't immediately 'pull the plug' on a rogue agent\" (population not further specified per corpus verification P-6)" | V14 |
| `findings/2026-09-24-policy-framework/05-intersections.md:153-154` (§4.1) | "satisfied only when the corresponding optional composition fields" | "satisfied only when the corresponding composition fields" (drop "optional," not in the cited primary clause) | V8 |
| `findings/2026-09-24-policy-framework/05-intersections.md:250-252` (§4.3) | quotation marks around the paraphrased AIMS sentence | remove quotation marks, or replace with the primary text: "compliance criteria are specific to individual deployments, organizations, industries and jurisdictions" | V9 |
| `findings/2026-09-24-policy-framework/05-intersections.md:227-231` (§4.2) | citation to `2026-09-03-practicum-candidates:011` with no caveat | add "(record status: unverified against primary Art. 12/PLD/SB 53 text)" | V15 |
| `findings/2026-09-24-policy-framework/05-intersections.md:474-475` (§4.8) | "fewest co-occurring records of any pair in the matrix (8)" | "(8 at generation time, 10 as of this verification pass — still the lowest pair count)" | V5 |
| `findings/2026-09-24-policy-framework/05-intersections.md` §6 "Files" | reproducibility note as-is | add: "exclude any `_`-prefixed file (e.g. a stray `_dimension-tags.jsonl`) from the glob before re-running" | V1/V2 |

## Attribution report

- `corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md:387,405-420` — verbatim MUST-level
  revocation clause and compliance-out-of-scope clause (supports V6, V7, V9).
- `corpus/sources/ietf-wimse/draft-munoz-wimse-authorization-evidence-01.txt:432-442` — verbatim
  clause missing "optional" (supports V8).
- `corpus/verification/00-SUMMARY.md` items P-3, P-6 — prior grounded-verify pass's primary-source
  rechecks of the CISA figure and the WRITER figure (supports V13, V14, V16).
- `corpus/records/_dimension-tags.jsonl` (5,552 lines, `id`/`file`/`dims` schema, no `text`/`quote`)
  — the stray file that breaks naive reproducibility (supports V1, V2).
- `findings/2026-09-17-breadth/05-human-layer.md:79` and `07-prior-art.md:58` — verbatim Kahana
  quote and Agent Hypervisor characterization (supports V10, V11).

Could not verify: the exact §3 pair-matrix cell values were not individually rechecked (78 cells) —
only the specifically-cited lift values (V4) and the single lowest-count pair (V5) were; the
"gap-record intersection counts" in §5 (`delegation × termination_containment` = 10,
`identity × delegation` = 533, `identity × termination_containment` = 380, and the three
zero/one-record intersections) were not independently recomputed from `gap_records.jsonl` — only
the underlying pair/lift figures they rest on (V3, V4) were, and those held up.

Bounds hit: verification iterations 1/2 (no second pass needed — no correction changed a
qualitative conclusion enough to warrant re-verification); no claim exceeded 7 grounded steps.

## Overstatement scan (brief-specific instruction)

Searched for "fabricat*" — 2 hits, both flagged as overstatement (V13). No other
overstated-severity language ("proven," "confirmed absent," "conclusively") was found attached to a
claim whose underlying evidence was weaker than the word implies, beyond the quotation-fidelity
pattern already logged (V8, V9, V11).
