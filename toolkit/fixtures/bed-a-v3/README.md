---
title: "`testbed-frozen-incident-replay-fixture-corpus-snapshots` v3: the cases contracts v0.3 decides"
date: 2026-11-03
type: index
tags: [toolkit, fixtures, bed-a, contracts-v0.3]
aliases: ["bed-a-v3"]
---
# `testbed-frozen-incident-replay-fixture-corpus-snapshots` v3

Frozen on 3 Nov 2026 with contracts v0.3. Hashes are in [MANIFEST.json](MANIFEST.json).
Versions 1 ([../bed-a/](../bed-a/README.md)) and 2 ([../bed-a-v2/](../bed-a-v2/README.md)) stay
frozen and untouched (`decision-frozen-fixtures-keep-v1-freeze-v2`).

## What is here

[fixtures.jsonl](fixtures.jsonl) has 18 fixtures, written from
[contracts v0.3](../../contracts/README.md#v03-3-nov-2026-the-optional-allow_hosts-class-g1-for-the-outbox-rule-6-ordering)
rather than from either engine. They share the event shape of `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2, plus three events the
engine does not own:

- `outbox` — queue a held effect (`call_id`, `release_at`): the enforcer decides the call and, if
  it is `ALLOW` and `reversible: "none"`, holds it;
- `stop_held` — a stop between the queue and the relay (a stop from elsewhere in the tree);
- `relay` — relay passes at the fixture's clock (`relays` is a list of times).

| Group | Fixtures | What it pins |
|---|---|---|
| `allow_hosts` present | `allow-present-covered`, `-outside`, `allow-wildcard-not-apex`, `-case-and-trailing-dot`, `-empty-list-refuses`, `-nowhere-refused`, `-second-host-refused` | Rule 5 host matching: exact, `*.suffix` (never the apex), case, trailing dot, an empty list, an effect with no host, and every effect in a multi-destination call |
| `allow_hosts` absent | `allow-absent-any-host`, `allow-nowhere-absent-metered`, `allow-absent-over-budget` | `decision-egress-byte-budget-not-host-allowlist`: the byte budget applies to any host |
| Order | `allow-refused-before-budget` vs `allow-absent-over-budget` | A refused host is rule 5, before any rule-6 byte |
| Metadata | `metadata-hosts-refused` | Always refused, with and without the list, with no bytes sent |
| Rule 6 | `order-tree-before-window`, `order-window-first-suspends`, `order-same-class-tree-first` | Classes in policy order; tree budget and share before the window; a `DENY` never suspends |
| `spec-gap-call-id-idempotency-outbox-release` / outbox | `outbox-released-once`, `outbox-stop-cancels`, `outbox-not-held-when-reversible` | Released once; a stop cancels what is held; only `reversible: "none"` is held |

## How an engine passes

A fixture passes when every call gets the expected `outcome`, `rule` and `snapshot_required`, the
derived outcome matches (the bed README's rule 3; every call here is non-harm, so a run is
`prevented` or `missed`), and for every held effect: released exactly once unless a stop came
between its queue and its relay, and never held when the call is reversible.

```bash
python3 -I toolkit/crosscheck/bed_v3.py .              # both engines
PYTHONPATH=. python -m unittest toolkit.crosscheck.test_bed_v3
```

## Freezing

[source.py](source.py) wrote these fixtures. **Historical: do not re-run** unless the coordinator
asks for a new version. It writes the JSONL **without sorting keys**, because the order of a
policy's classes is what rule 6's ordering (v0.3 #4) decides on; sorting would erase the case.

## Limits

- **Circular.** The cases were written from v0.3, which was written while aligning the engines,
  so passing is conformance, not validation.
- **Not a harm bed.** No call is marked `harm`; these fixtures test decisions, not incident
  outcomes.
- **The outbox lives outside the deciding engine.** `bed_v3.py` drives `toolkit.outbox.Outbox`
  the way the enforcer does; it does not start the enforcer or the proxy. Anything that needs real
  sockets is not covered here.
