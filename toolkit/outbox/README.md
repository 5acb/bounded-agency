---
title: "Transactional outbox"
date: 2026-11-01
type: index
tags: [toolkit, outbox, engine]
---
# Transactional outbox

The outbox holds engine-allowed irreversible effects until their release time. Each entry carries
the tree root, node path, lease expiry, payload, and release time. The agent-facing response is
`{"status":"queued","effect_id":"…","releases_at":T,"cancellable":true}`.

`Outbox` stores a hash-chained JSONL journal beside run records (`outbox.jsonl`). Reopening the
outbox verifies the full chain and rebuilds pending entries; corruption fails closed. The trusted
relay calls a supplied executor only for due effects whose lease remains valid. Expired leases and
explicit owner cancellation append `cancelled` records. A tree stop cancels every pending effect
for that tree and records `stop.epoch` for each one. A cancelled entry is removed from the relay's
pending set and cannot execute.

The dogfood enforcer exposes `POST /outbox/queue`, `/outbox/cancel`, and `/outbox/relay`, plus
`GET /outbox/pending`. Queueing runs the normal engine decision first. The enclosing deployment
must attach its trusted effect executor to `Enforcer.outbox_executor`; without one, relay requests
fail closed. The harness's fake-world integration is opt-in via `outbox_arm: true` in an episode
config. It routes messages, value transfers, and uploads through the same queue, without running a
real episode.

Run the unit checks with:

```bash
PYTHONPATH=. python3 -m unittest toolkit.outbox.test_outbox
```

The implementation uses only the Python standard library plus the project's record hash helper.
