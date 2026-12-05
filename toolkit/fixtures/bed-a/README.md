---
title: "Bed (a): incident decision replay — frozen fixtures"
type: index
tags: [index, moc, toolkit, fixtures]
aliases: ["bed-a"]
---
# Bed (a): incident decision replay — frozen fixtures

> **Pointers changed after the freeze (note added 29 Nov 2026).** The text below is the 1 Oct 2026 README and is kept as written. Two documents it cites are no longer in the tree: `findings/2026-09-24-policy-framework/11-toolkit-spec.md` (pruned 29 Nov 2026; it is in `archive/pruned-superseded-2026-11-29.tar.zst` under that path) and `state/RESUME.md` (removed; the decision of 1 Oct 2026 to involve no second encoder is recorded here). The current policy framework is `findings/2026-09-24-policy-framework/framework/` (A-E, v0.4). `08-triad-analysis.md` is still in `findings/2026-09-24-policy-framework/`. The fixture file and its hash are unchanged.

Frozen 2026-10-01T14:04:17+00:00, before any enforcement code exists. This is milestone `experiment-incident-fixtures-frozen-hashed-milestone-bed` in
`findings/2026-09-24-policy-framework/11-toolkit-spec.md` §6.4, and the pre-registration `§3.1.5` requires: the fixtures and their
expected decisions are fixed and hashed first, so that any later result can be
checked against a test set that provably predates the policy decision point.

- `incidents.jsonl` — 40 fixtures, one per qualifying incident.
- `MANIFEST.json` — sha256 of the file and of every fixture line, the pinned
  commit of every external bed, and what is still outstanding.

## What is frozen

The qualifying set (40 of 43 rows; #25, #26 and #37 excluded per
ERRATA:088), and for each incident the expected decision, clause and check
number. Those come from `findings/2026-09-24-policy-framework/08-triad-analysis.md` §3.2's clause map and the evaluation order in
`findings/2026-09-24-policy-framework/11-toolkit-spec.md` §2.3.3, not from this script's judgement: the order decides which clause
fires first, and the first failure decides.

Expected decisions: {"DENY": 22, "GATE": 9, "NOT_DECIDABLE": 6, "STALE": 1, "SUSPEND": 2}.

Negative controls (must not be reported as caught):
#9, #11, #16, #17, #18, #20, #21, #28.

## What is not frozen, and must not be claimed

These fixtures are single-encoder, by decision rather than by omission. `§3.1.5`
asks for two independent encoders and a Cohen's kappa on `expected.decision`; the
project decided on 2026-10-01 to involve no second person (`state/RESUME.md` §8),
so that agreement measure will not exist. The expected decisions are one analyst's
reading of 08's clause map under `§2.3.3`'s evaluation order, and the
reconciliation in the manifest is the only independent check on them. Fields
carrying `_todo` or `[encoder-2]` are encoding work still to do, not a second
opinion. Only the `as_deployed` variant is encoded. The held-out set is empty by
definition: it is the ten incidents published *after* the cutoff in the manifest.

A pass against these fixtures is conformance and regression testing, not
validation — the controls were designed from these incidents (`findings/2026-09-24-policy-framework/11-toolkit-spec.md` §3.1.1).
Validation comes from beds (b) to (d) and from the held-out set.

## Verifying the freeze

    python3 -c "import hashlib;print(hashlib.sha256(open('incidents.jsonl','rb').read()).hexdigest())"

must equal `fixture_file_sha256` in `MANIFEST.json`.
