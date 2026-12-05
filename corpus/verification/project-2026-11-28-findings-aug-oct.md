---
title: "Verification ledger: findings 2026-08 to 2026-10 (28 Nov 2026)"
date: 2026-11-28
type: verification
tags: [verification, ledger, grounded-verify]
---
# Verification ledger: findings dated 2026-08, 2026-09, 2026-10

## Frame

```
Type: artifact (factual claims across the slice), with pruning of stale status
Evaluator: per-claim tool observation (record counts, script reruns, git objects, corpus source greps)
Slice: 102 .md files under findings/2026-09-* and findings/2026-10-* (no 2026-08 directory exists).
       findings/figures (one .jpg) and findings/refs (AIMS draft .html/.txt) contain no claims.
Coverage (checkable claims, prioritised):
  C1  corpus record counts cited by slice docs (18 files)
  C2  commit shas cited (e9ca2af, 3392234, c3a8ab0, f7b2623, a4a3e7e)
  C3  every backticked repo path and every relative markdown link (158 links) resolves
  C4  01b combined incident statistics (n=43 tables, 41/43, D11, D4-alone)
  C5  08-triad-analysis Appendix A and the n=40 D5/D2 recount
  C6  05/07 corpus-size claims (5,435 records in 72 files; 5,552; 793 zero-dimension; 286 triples)
  C7  framework v0.3 headline numbers (framework/README.md, A-policy-framework.md change list and §4.5 table)
  C8  corpus/verification/ERRATA.md entries that target slice docs (85 entries): applied or not
  C9  10a source-table and record-tag counts
  C10 harness-axis-space Part A structural counts (axes, harnesses, matrix rows)
  C11 stale status words that a later record resolves
Sampled, not exhaustive: framework A was checked on its change list and the §4.5 result table (about 45
numbers); B, C, D, E and the v0.1/v0.2 snapshots were not read claim by claim. Literature claims were
checked only through ERRATA entries that cite a local corpus source, plus spot greps of those sources.
```

## Verification ledger

### V1 (C1) record counts
Tool: `grep -c . corpus/records/<f>.jsonl` for each cited file.
Observation: policy-incident-root-causes 22, policy-human-readable-trace 22, policy-deterministic-control 28,
policy-narrative 20, policy-testbeds 41, shadow-monitors 63 (33 source + 30 fact), shadow-products 23,
shadow-termination 17, shadow-analogy 7, shadow-incidents 8, policy-mcp-gaps-{poisoning 74, owasp 61,
benchmarks 80, firewalls 58}, policy-crosswalk 25, policy-incident-expansion 43, policy-design-exemplars 63,
four WIMSE draft record files 41/22/44/27.
Draft implies = evidence implies for all 18. Agreement: agree. Edit: none.

### V2 (C2) shas
Tool: `git log -1 <sha>`.
Observation: 3392234 = "findings: 10c policy genre ... pd-* primary sources so far" (2026-09-24);
c3a8ab0 and f7b2623 = the two formal-model commits on `formal/stop-chain-model` (2026-11-19); a4a3e7e exists.
`e9ca2af` (policy-landscape-review "Reviewed against commit") is not in this repository: history begins
2026-09-24 (529c260), after the 3 Sep review. Agreement: agree for four; e9ca2af evidence silent. Edit: none.

### V3 (C3) paths and links
Tool: python walk of every backticked `corpus/|findings/|toolkit/|state/|paper/...` path and every relative link.
Observation: 158 relative links, 0 broken; 2 unresolved backticked paths, both intentional
(`state/scripts/_build08_triads_out/` is a generated output dir; `p2-imda...md` is an abbreviation of an
existing file). Agreement: agree. Edit: none.

### V4 (C4) 01b combined statistics
Tool: copied `state/scripts/build01b.py` to scratchpad, ran with `python3 -I` from repo root.
Observation: frequency table, 11×11 matrix, top-10 triples, `{'both': 6, 'boring': 35, 'novel': 2}`,
41/43, D11 3/43 and 0 D11-only, D4-alone 3/43: identical to 01b §2.1-2.6. First-22 subset: D9 15/22 (68%),
D2 11/22 (50%), top pair D2×D9 8; new 21 all boring/both. Excluding rows 025, 026, 037 (ERRATA:088): 38/40.
Draft implies 41/43 as the qualifying count; evidence (ERRATA:088 scope rule, confirmed by the row texts
"A researcher showed...", "CodeWall's autonomous agent...") implies 40 qualifying, 38/40.
Agreement: script output agree; qualifying count disagree. Edit: correction note added at 01b §2.4.
Unverified: "13 of them are a destructive/irreversible action with no confirmation gate" (new-21 D5 count is 16;
13 may be a sub-class).

### V5 (C5) 08 Appendix A and n=40 recount
Tool: copied `state/scripts/build08_triads.py` to scratchpad (output dir there), ran it.
Observation: generated appendix.md (286 triple rows) is a byte-identical substring of 08; inc40.json gives
D5 24/40, D2 18/40 (08:238 says 24 and 18). Agreement: agree. Edit: none.

### V6 (C6) corpus size at build time
Tool: `git ls-tree` + `git show <c>:<file> | grep -c .` across every commit touching corpus/records.
Observation: commits 587c8c8, f229cf1, 3e26157 hold 72 files / 5,435 records (05's figure); d2961af and 0c10764
hold 77 / 5,552 (07's figure). `_dimension-tags.jsonl` 5,552 rows, 793 with empty dims; `_triads.json` 286 rows.
Agreement: agree. Edit: none.

### V7 (C7) framework v0.3 numbers
Tool: grep of findings/2026-11-* READMEs, scorecard.md, reanalysis outputs, paper/draft.tex.
Observation (sample): 97–103 / 94–95 (interactions:43,181); 22/24 and 21/24 (remote-incidents:14,
reanalysis:161-162); 104/144 → 0/144, utility 16/16 → 10/16 (identity-and-attacks:490-491); B-late 78/115 = 0.68
(:285); 0/478 of 480 (wp1-stop:108, timing-noise.json:310); 0/90 vs 63/90, pooled 0/135 vs 96/135
(reanalysis:357); SSF 30/30 decision-only, 0.032 ms median (bedc-pilot K36 table); 25/25 after, 8/25 before
(security-gaps:20); 20/20 TLC checks, 10.9M states (scorecard:82, formal-model:390); 9/60 vs 0/30 p = 0.027,
Holm 0.15, Kimi 1/13, Gemini 3/6, Sonnet 0/18, 1/50 and 2/25 (reanalysis i01, i07); CodeIPI 0/15 vs 6/15 and 4/15
(identity-and-attacks:149-154); taint 420 episodes, CaMeL 1/50, FIDES 0/50 and 0/20 (taint-harm:20,233); 0/63,600
and 32–69% (zero-cost-beds:47,202); 26,009 calls, 0.155 ms, p95 0.83, 0.44%, 104–180 ms (wp3-measurements:46,144,119);
resident hook 6.7 / 23.1 ms (draft.tex:264); F-AGENT 0.457 at 5% FPR, AUROC 0.854 on 211 (monitors:41);
449/449 at 0/221 (reanalysis summary item 2); 1/70 cost (monitors:110); 46 ported tests, 24 not expressible
(scorecard:118); provenance 0/8 vs 7/8 and v2 14/16 vs 16/16, p = 0.48 (provenance:21,491); E10 30/30 vs 0/30
(zero-cost-beds:48); opencode +0.029 (yardang-decl-chan:62); −0.191 (reanalysis:217).
Agreement: agree on every sampled number. Edit: none.

### V8 (C8) ERRATA entries targeting the slice
Tool: parsed corpus/verification/ERRATA.md (85 entries naming slice .md files); `grep -cF` of each entry's
wrong span in its target; spot-checked entries against the cited local sources.
Observation: most entries were never applied in text and 25 of 26 target docs carried no pointer to ERRATA.
Applied already: 064 (METR 28 pp in shadow-harness), 038 (PocketOS), 061 (x402), 072. Wrong span not found by
exact grep, so probably applied or reworded: 073, 027, 029, 032, 043, 083, 087, 094.
Spot checks of the cited sources:
- 044: `grep -ciE 'kill.switch|30-60|30 to 60' p-cisa-five-eyes-agentic-ai-guidance.md` → 0; "immediately terminate" → 0.
- 045: "named owner|shut that system" in p-boe-breeden-...md → 0; "circuit breakers or kill switches" present.
- 082: both local FDA files → 0 matches for kill|switch.
- 084: guidance :443-444 "a cryptographically anchored identity with its own unique keys or certificates";
  :446-447 "Embed strong identity management ... decentralised identifiers or public key infrastructure".
- 030: p-acp-a2a-merger-blog.md "dated 29 August 2025".
- 085: pf-csa-aicm-v1-1.md "247 control objectives distributed across 18 security domains".
- 064: sh-metr-monitorability-raw.txt "52% ... roughly 28 percentage points, up to 80%".
- 034: 8707|dpop in b3-mcp-blog-2026-07-28.md → 0; 035: "delegation chain" → 0.
- 048: ASI01-ASI10 names read from p-owasp-agentic-top10-2026-announcement.md.
- 057: p-aisi-cyber-capability-doubling-blog.md "The longest task in our cyber suite is 12 hours".
- 008: p-writer-2026-enterprise-ai-survey.md "a third (35%) admit they couldn't immediately "pull the plug"".
- 070: pf-thehackernews-postmark-mcp.md "a total of 1,643 downloads"; no "1,500".
- 069: union of 01 §4's four control lists = 20 of 22 (missing #13, #18), recomputed by hand from 01:100-103.
- 068: pairs recomputed from policy-incident-expansion rows 001-022: D2×D4 2, D2×D7 3, D4×D7 2, D6×D10 2,
  D6×D11 2, D7×D10 3 (01's matrix: 3, 4, 1, 3, 1, 4).
- 095: no "personal access token" or "PAT" in any of 11 local Invariant/GitHub-MCP/Willison files.
- 019: **ERRATA itself doubtful.** The local OpenAI post (archive.org snapshot) says "We are also investing
  significantly more compute resources into chain-of-thought monitoring" as a response. The talking point
  ("pause training and add monitoring") is broadly supported; ERRATA:019 calls it backwards. Talking points
  not edited; noted in their pointer.
Agreement: disagree (claims in slice) for the entries below. Edits (inline, minimal, each tagged
"Correction (28 Nov 2026, verification)" with the entry id; original wording kept):
- 03-policy.md: CISA row and §3 item 3 (044); BoE row (045); FDA row and "New angle" bullet (082).
- 2026-09-17-domain-breadth.md: CISA bullet (044).
- 02-framework-crosswalk.md: FDA paragraph withdrawn and P4 summary clause (082); R1 identity quote split
  into its two source passages with line numbers (084); AICM 18 domains (085).
- 01-standards.md: Txn-Tokens IESG state (028); AIMS P3 Partial (022); AIMS P4 MAY-subscribe (023); ACP archive
  date (030).
- 02-vendors.md: RFC 8707/DPoP (034); "every hop" quote (035).
- 2026-09-03-ai-agent-cybersecurity-policy-landscape.md: OWASP ASI list (048); AISI duration (057).
- 2026-09-03-human-layer-agent-literacy.md: WRITER 35% (008).
- 01-incident-root-causes.md: postmark-mcp (070); D4-alone 3/22 (068); combined 20/22 (069); matrix cells (068);
  GitHub MCP PAT (095).
- 01b-incident-expansion.md: row 40 date (090); §2.4 n=40, 38/40, D9 caveat (088, 089).
- 04-threats-incidents.md: GitHub MCP PAT (095); EchoLeak patch May 2025 (051).
- 06-narrative-and-discourse.md: GitHub MCP PAT (095).
- shadow-harness 00-synthesis (065), 03-termination-residuals (067), 05-incidents-and-analogy (081).
- Every one of the 26 target docs now opens with a one-line pointer listing its ERRATA entries (inline-marked
  vs not), so the remaining unapplied entries (cosmetic, snippet-grade or disputed) are visible from the doc.

### V9 (C9) 10a sources
Tool: count of table rows in 10a §3; python count of `quote_check` and status fields.
Observation: the table has 24 rows (pd-hhs snippet included); 10 records carry near-verbatim/elided;
59 grounded + 3 partially-grounded + 1 snippet-only = 63. Prose says "the 25-file list above"; the doc already
records the independent recount of 24 and the missing pd-cis-implementation-groups-page.md.
Agreement: agree (the 25-vs-24 slip is already disclosed in place). Edit: none.

### V10 (C10) Part A counts
Tool: count of `| H-` rows in the harness index, axis rows in A1.1, rows in the A2 matrix.
Observation: 82 harnesses, 18 axes; the matrix has 38 rows (C1 5, C2 6, C3 5, C4 3, C5 5, C6 5, C7 4, R 2, TR 2,
Tiering 1), and A2's own prose says "Crossing 38 framework rows". §0 says "37 × 12".
Agreement: disagree on 37. Edit: bracketed correction in §0 (doc is a verbatim ingest; wording kept).

### V11 (C11) stale statuses
- framework/README.md Provenance: "`[E1]`–`[E11]` ... await experimental runs" vs A §8.2 table (all run; E8 open).
  Edit: replaced with the dated outcome and a link to A §8.2.
- framework/v0.1/README.md: "live documents one folder up are v0.2" vs framework/README.md v0.3 (19 Nov).
  Edit: updated, link to v0.2 snapshot.
- framework/v0.2/README.md: no snapshot banner although v0.3 is live. Edit: snapshot note added.
- 09-framework-draft.md "Status: DRAFT": superseded by framework/ v0.1→v0.3. Edit: status line.
- 11-toolkit-spec.md "Status: DRAFT v0.1": partly superseded per framework/README.md. Edit: status line.
- shadow-harness/README.md warning rests on "AUC 0.87 / AUROC ≤ 0.65", flagged stale by sota-refresh §3 and
  OPEN-ITEMS N5. Edit: dated update line with the project's own monitor result (46% at 5% FPR, monitors:41).
- sota-refresh §8 "New decisions D11–D14": OPEN-ITEMS §3 carries them as N4–N7 since 1 Nov (3ed6595).
  Edit: status line.

## Pruning record

No text was deleted or condensed. Reasons, per candidate:
- framework/v0.1/ and v0.2/ (about 5,000 lines duplicating the live family's structure): released snapshots,
  linked from the live README's "What changed" and kept deliberately as the evolution record; they are the only
  in-tree copy of those versions. Left in place; banners now say they are snapshots. **Coordinator decision:**
  delete them and rely on git, if wanted.
- 09-framework-draft.md and 11-toolkit-spec.md: superseded, but cited by line from A, B, 08, 10d, ERRATA and
  status report 2; condensing would break those citations. Status lines added instead.
- 2026-09-24-status-report-2.md, 2026-09-11-status-report-0-talking-points.md, peer-feedback reports: graded or
  delivered submissions, left as submitted (SOTA refresh §3 made the same call).
- 01/01b incident tables: superseded as an evidence base by the 105-incident set, but they are the source of
  the 40-incident fixtures and the only prose account of each row. Corrected, not condensed.
- No RESUME/WIP files exist in the slice.

## Attribution report

- `corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md` (920 lines): zero kill-switch / 30–60 matches;
  :443-447 identity passages (supports V8 044, 084).
- `state/scripts/build01b.py` output (scratchpad copy): 01b tables reproduce; 38/40 after the scope rule (V4).
- `state/scripts/build08_triads.py` output (scratchpad copy): Appendix A byte-identical; D5 24/40 (V5).
- `git ls-tree` of 587c8c8 and d2961af: 72/5,435 and 77/5,552 records (V6).
- `findings/2026-11-24-reanalysis/README.md` §1, §4, summary table, and `outputs/i07.txt`: thesis counts, Holm
  0.15, out-of-sample 22/24 and 21/24 (V7).
Attribution is not correctness: ERRATA entries graded "snippet" were not re-checked and were left as pointers;
ERRATA:019 looks wrong on the local OpenAI source.

## Could not verify (14)

1. `e9ca2af` (policy-landscape-review rev. 2): predates this repository's history.
2. sota-refresh 01 ledger clone shas (fe49707, d4e3226, 1b68053, a94094d): external repos in an uncommitted scratch dir.
3. 05-intersections `gap_records.jsonl` 223 records and `tag_dimensions.py`: scratchpad outputs, not committed.
4. 01b "13 of them" destructive/no-gate new incidents: D5 on the new 21 is 16; sub-class not coded.
5. sota-refresh "spot-checked seven arXiv ids": no log of the check.
6. Status report 2 "93 corrected errors (81 + 12)": the ERRATA addendum has since grown to 15; the 24 Sep count
   is not recoverable from the file as it stands (it may be right for its date).
7. ERRATA entries graded snippet (036, 037, 039, 041, 042, 046, 047, 049, 051 partially, 053, 054, 055, 056, 058):
   not re-checked; left as pointers.
8. ERRATA:019: disputed by the local source (see V8); needs a human ruling.
9. ERRATA:001/021 (P5 case counts ≥12 vs 9 vs "seven of nine"): an internal conflict with no single right value.
10. Part A "14 families of agent-interaction axes": not counted.
11. framework B, C, D, E and the v0.1/v0.2 snapshots: not read claim by claim.
12. 10d, 10a, 10b, 10c, 04b literature claims beyond their record counts.
13. WIMSE per-draft assessments: line-number citations into the IETF .txt files were not re-checked (beyond 066).
14. m1-standards-map claims: rely on ERRATA:003 and verification jsonl rows; not re-derived.

## Bounds hit

Verification iterations 1/2 (no second pass needed after edits; link check rerun after edits: 0 broken).
Trials 1/3. Fallbacks: sampling inside framework A and the literature docs, as stated in the frame.
No model or API calls, no containers, no network. Scripts were copied to the scratchpad and run with `python3 -I`.
