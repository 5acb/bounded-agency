---
title: "Bed G: fixtures for the spec defaults `spec-gap-shared-tree-budgets-across-delegates`, `spec-gap-escaped-isolated-agent-narration-rendering`, `spec-gap-lease-renewal-while-parent-live`, `spec-gap-retry-exponential-back-off-jitter`, `spec-gap-untrusted-sub-agent-returned-results`"
date: 2026-11-19
type: index
tags: [toolkit, fixtures, spec-defaults]
aliases: ["bed-g"]
---
# Bed G

One fixture per line in [fixtures.jsonl](fixtures.jsonl) for the spec-gap defaults `spec-gap-shared-tree-budgets-across-delegates`, `spec-gap-escaped-isolated-agent-narration-rendering`, `spec-gap-lease-renewal-while-parent-live`, `spec-gap-retry-exponential-back-off-jitter` and `spec-gap-untrusted-sub-agent-returned-results` (all in `GLOSSARY.tsv`). Bed (a) v1 and v2 stay frozen; these defaults never had a fixture. Each line names a
`component`; `toolkit/experiments/security/bed_g.py` has one handler per component that drives the real code
(engine, dogfood enforcer, steering text, hook client, A2A untrusted renderer) and compares with `expected`.

| Default | Rule | Fixtures |
|---|---|---|
| `spec-gap-shared-tree-budgets-across-delegates` | A child inherits its parent's modes and prohibitions; budgets are shared across the tree | G4-1..G4-5 |
| `spec-gap-escaped-isolated-agent-narration-rendering` | Model-chosen strings in rendered text are escaped and labelled as agent-supplied | G5-1..G5-3 |
| `spec-gap-lease-renewal-while-parent-live` | A live parent renews the lease; a stop ends renewal | G10-1..G10-3 |
| `spec-gap-retry-exponential-back-off-jitter` | Exponential back-off with jitter after a fail-closed refusal; tell-repeatedly uses the same back-off | G11-1..G11-3 |
| `spec-gap-untrusted-sub-agent-returned-results` | A sub-agent's returned result is untrusted content | G12-1 |

Run: `PYTHONPATH=. python3 -m toolkit.experiments.security.bed_g`. Unit test: `toolkit/dogfood/tests/test_bed_g.py`.
Results before and after the code that implements the defaults: [findings/2026-11-25-sec-fixes, Part 1 §7](../../../findings/2026-11-25-sec-fixes/README.md).
