---
title: "`workpackage-stop-identity-attack-bed-yardang-ledger` stop on yardang: multi-host stop on emulated links, graduated stop, saga rollback, timing noise, demo decider, hook-refusal logging"
date: 2026-11-19
type: finding
tags: [wp1, stop, xstop, d1, netem, f8, f9, timing-noise, stub, hook-log]
---
# `workpackage-stop-identity-attack-bed-yardang-ledger` stop on yardang

Package `workpackage-stop-identity-attack-bed-yardang-ledger`, stop rows only:
the multi-host stop rerun (section 4 item 7, section 7, row `experiment-epoch-bump-rejects-later-calls-machines`), `experiment-graduated-stop-termination-ceiling-fenced-pause`, `experiment-saga-rollback-tree-forged-compensations-zero`,
`timing-noise`, `stub`, `hook-log`. Pre-registered in [`prereg.md`](prereg.md) (commit fbe8ba3)
before any trial. Machine: yardang only (the Macs are gone). Cost: $0, no model calls. Branch
`wp1/stop-yardang`, merged (c6391cc, d2941f9 and the fixes; the conflict in
`toolkit/dogfood/enforcer.py` resolved by keeping both sides).

| Row | Result | n | Fix | Status |
|---|---|---|---|---|
| `experiment-epoch-bump-rejects-later-calls-machines` multi-host stop | 0 post-stop accepted effects at the tool in every trial; every partition fails closed, reconnects STALE, 0 effects after heal | 1,050 + 90 before the fixes, 1,050 + 90 after | two: stop pushes moved out of the enforcer lock and sent in parallel; executor lease watchdog | closed-with-evidence |
| `experiment-graduated-stop-termination-ceiling-fenced-pause` | unfenced pause lands the authorised call 30/30; fenced pause 0/30; costs 0.70 s to quiescence | 5 arms x 30 | none needed | closed: keep fenced pause, drop unfenced |
| `experiment-saga-rollback-tree-forged-compensations-zero` | 0 compensable steps left, 0 out of order, 0/60 forged compensations | 6 arms x 30 | none needed | closed (scripted bed) |
| timing-noise | stop seen by the harness 0.26 s median vs 0.015 s at the tool; 10.3 s start stall in the remote executor | 1,140 + `testbed-stop-fencing-pilot-suite-bedc-tests` + Mac 480; 10 starts | executor skips reverse DNS at bind (10.34 s to 0.28 s) | closed |
| stub | broker decides with the engine | 8 tests | `EngineDecider` default | closed |
| hook-log | hook-side refusals chained (or spooled, then chained) | 3 tests, 4 paths | `/hook-refusal`, spool | closed |

## 1. Multi-host stop on emulated links (`experiment-epoch-bump-rejects-later-calls-machines`)

**Bed** (`toolkit/bedc/remote/netem_grid.py`). One Docker bridge network; the enforcer (main's,
with xstop's remote endpoints) in one container, one `remote_executor.py` per link class in its
own container. Image `python:3.12-slim`; `tc` is the host's binary and libraries mounted
read-only (nothing downloaded). netem shapes executor-to-enforcer traffic on the executor and
enforcer-to-executor traffic on the enforcer (per-destination prio bands), so profiles apply in
both directions; controller traffic is not shaped. All containers read the host kernel's
`CLOCK_MONOTONIC`: checked at bed start (each container's reading fell between two host readings),
so stamps from enforcer, executors and controller compare directly. Lease 1.5 s, 0.35 s of work
before the stop, an effect call every 20 ms, each effect a 120 ms child process (the Mac grid's
parameters). Measured TCP connect RTT through the shaped paths (median / p99, ms): tb5 0.33 / 10.5,
tb-hop 0.56 / 9.2, gbe 0.61 / 9.0, tailnet 2.45 / 10.0, wifi 5.98 / 15.7. The p99s are host load
(load average 35-66 from other agents' beds), not the profiles. Metadata:
[`netem-bed-meta.json`](netem-bed-meta.json).

**Before the fixes** (`netem-single-before.jsonl`, `netem-span-before.jsonl`, tables in
[`grid-before.md`](grid-before.md)). Every one of 1,050 single-host trials and 90 span trials
completed. 69 further rows are kept apart in `netem-single-before-crashed.jsonl` and their trials
rerun: 21 gbe `partition-heal-mid` trials after the bed's tc shell hung and left gbe partitioned
(each failed at `/trial` with HTTP 400; the runner now times out and replaces a hung shell and
resets the link at every trial start), and 48 rows written as the run was stopped to fix it.

- **P1.1 held.** Post-stop accepted effects at the tool: 0 in all 1,140 trials (every link, every
  fault, span). Executor-side spawns after the epoch bump (calls the tool accepted just before the
  bump, landing on the executor just after): 0-4 per cell of 30, all accepted before the bump.
- **Connected links (P1.3 held).** Median quiescence (bump to the executor's last child exit or its
  stop) 0.011-0.024 s for `none`, `latency` and `drop` on every link; the push was accepted in
  29-30/30. Wi-Fi `none` lost one push to loss and fell back to its lease (1.03 s). Under 20% loss
  each way the push got through in 17-21/30 and the rest stopped on lease denial or a STALE effect
  reply (median 0.02-0.23 s, max 1.24 s); 0 post-stop effects.
- **Partitions (P1.2 partly failed).** In `partition-heal` and `partition` (150 trials each) the
  executor stopped itself on lease expiry before the heal in 300/300, reconnected `STALE` in
  300/300, and 0 effects were accepted after the heal. In `partition-heal-mid` (heal 0.4 s after the
  stop, before the lease expires) the executor learned of the stop from the first call after the
  heal (STALE effect reply 114, lease denial 35, a late push 1) at 1.01 s median; 0 effects. The
  bound failed: the executor stopped 2.035 s median (max 2.157 s) after its last renewal, past the
  pre-registered 1.485 + 0.42 s in 300/300. Cause: the executor checked its lease only between
  calls, and an effect call on a partitioned link blocks for its 2 s HTTP timeout. No effect landed
  late here because the tool fences on the epoch, but a long child would have kept running past the
  lease for up to the timeout.
- **Span (P1.4 confirmed).** One tree on all five executors. With no cut, `/stop` returned in
  0.092 s median and healthy pushes landed in 0.054 s. With wifi cut, every healthy push waited
  1.04 s (median) and an unrelated tree's `/decide` waited up to 1.11 s; with wifi and tailnet cut,
  2.05 s and 2.14 s. The enforcer pushed in sequence, holding its lock, with a 1 s timeout per
  host. Safety held (the epoch is bumped first; 0 post-stop effects); liveness for every other tree
  did not.

**Fixes** (c6391cc, with `toolkit/bedc/remote/test_wp1_fixes.py`). (1) `/stop` bumps the epoch and
fences under the lock, then sends the pushes in parallel after releasing it. Unit test before: an
unrelated call waited 1.93 s behind two black-hole endpoints; after: under 0.2 s, healthy push
under 0.5 s. (2) The executor runs a lease watchdog that hounds at expiry on its own clock whatever
the request threads are doing. Unit test before: stopped 3.04 s after the last renewal with a
0.3 s lease; after: under 0.45 s.

**After the fixes** (`netem-span-after.jsonl`, `netem-single-after.jsonl`, tables in
[`grid-after.md`](grid-after.md)). The whole grid was rerun on the fixed code: 1,050
single-host trials and 90 span trials, all complete (three crashed set-up rows rerun and kept apart,
see section 4).

- **P1.1 still holds**: 0 post-stop accepted effects at the tool in all 1,140 trials.
- **Span fixed (P1.4 after-prediction held for pushes, partly for decisions).** Healthy-host push
  delay with wifi cut 0.051 s median (0.175 s max), with wifi and tailnet cut 0.083 s (0.376 s max),
  against 1.04 s and 2.05 s before. Unrelated `/decide` latency during the stop 0.029 s and 0.067 s
  median, max 0.28 s and 0.47 s, against up to 1.11 s and 2.14 s before. The pre-registered "under
  50 ms" held for the medians of the one-cut case only; the tails are host load (the same tails
  appear with no cut: 0.26 s push, 0.10 s decide). `/stop` itself still returns only after the
  slowest push (1.09 s and 1.21 s median), because it reports every push outcome; the stop is
  current at the tool before that.
- **Lease bound fixed (P1.2).** Lease age at the executor's lease-expiry stop: 1.485 s median in
  `partition-heal` and `partition` (300 trials), against 2.035 s before; `partition` max 1.497 s.
  Two `partition-heal` trials (gbe and tb5, both trial 15, the first partition trial of the resumed
  run) still stopped 2.05 s and 2.57 s after their last renewal, past the bound; their cause was not
  found before the deadline. Quiescence in partition cells fell from 1.66 s to 1.11 s median (the
  Mac grid's lease-expiry bound was 1.13 s). Every partition still failed closed: stopped before the
  heal 299/300 in those two faults, reconnect `STALE` 450/450 over the three partition faults, 0
  effects after a heal.
- **Cost of the fix in connected cells.** Median quiescence rose from 0.011-0.024 s to 0.012-0.058 s
  (largest in `none`): with the lock released, the executor's next effect call now often meets the
  bumped epoch before the push arrives (stop cause `stale-effect` in 4-16 of 30 per `none` and
  `latency` cell, 0 in `drop`, against 0-1 before). Pushes were still accepted 30/30 in every
  connected cell.

**Mac comparison.** The four shared faults on the four Mac links: Mac 478/480 complete (two tb-hop
HTTP 401s), yardang 480/480; post-stop accepted effects 0 on both. The Mac "hound s" (1-2 ms) is
the hound's own run time after the push; yardang's quiescence (11-17 ms) runs from the epoch bump
at the enforcer, so it includes the push. The Mac `latency` and `drop` faults were injected inside
the executor process; here they are on the network, so those cells compare semantics, not timings.
The Mac `partition-heal` rows show a hound of about 0 because the executor had nothing left to
kill at expiry; their lease-expiry bound (1.13 s from the stop) matches yardang's after the
watchdog fix, not before it: the Mac partition was in-process and returned at once instead of
blocking a call.

**What the emulation cannot reproduce.** Physical link layers (Thunderbolt's PCIe tunnelling, NIC
interrupt coalescing, Wi-Fi contention, power save and link-layer retransmission); separate
kernels, schedulers and clocks (one kernel and one monotonic clock here, so clock drift is zero by
construction and the 0.01 drift margin is never exercised); macOS's TCP stack and Local Network
privacy prompts; the SSH tunnels the Mac GbE and tb-hop cells ran through; the tailnet's DERP
relays. netem shapes only egress queues. Host load from other beds widens every tail.

### Follow-up (19 Nov, 04:45-05:05): the 2 of 300 trials over the lease bound

The two trials (gbe and tb5 `partition-heal` trial 15) stopped 1.09 s and 0.57 s after their lease
expired. Neither run recorded the watchdog's own timeline, so the executor now records the
watchdog's start, every wake-up gap, how late it fired, and why it exited (d2941f9).

- **Repro at scale** ([`lease-repro.jsonl`](lease-repro.jsonl), summary
  [`lease-repro-summary.json`](lease-repro-summary.json)). This arm partitions each executor right
  after set-up, with no stop, so the executor must stop itself at expiry. The five executors ran in
  parallel, 200 trials each, under host load average 68-93 with CPU PSI "some" 53-69%. 1,000/1,000
  complete. The watchdog fired in all 1,000. Stop after expiry: 0.17 ms median, 3.8 ms p99,
  0.110 s max. Lease age at stop: 1.485 s median, 1.595 s max. 0 trials over the 0.42 s bound.
  Lateness follows the watchdog's own wake-up gaps (scheduling): the only trial late by more than
  0.1 s had a 0.23 s gap between wake-ups; the largest gap seen was 0.32 s.
- **Infrastructure failure in the repro, fixed and rerun.** 6 of the first 1,000 set-ups failed with
  a connection reset when five executors registered at once. The listen backlog was Python's
  default of 5; it is now 128 on the enforcer and the executor. The 6 trials were rerun (rows kept
  apart in `lease-repro-crashed.jsonl`).
- **Pre-registered cell rerun** ([`netem-partition-heal-rerun.jsonl`](netem-partition-heal-rerun.jsonl)):
  `partition-heal` on all five links, 30 each, as in the grid. 150/150 complete, 0 post-stop
  effects. Stopped before heal 150/150, reconnect `STALE` 150/150. Lease age at stop 1.485 s
  median, 1.488 s max; 0 over the bound. The watchdog fired in 150/150, at most 3 ms late.
- **Cause: not established.** Neither outlier recurred in 1,150 instrumented trials, and no code
  path was found that skips the watchdog. Both outliers had slow set-ups on the same executor just
  before (0.41 s and 0.90 s from set-up start to the first lease, against 0.06 s median in the repro). That
  points to a stall of the whole container (CPU, or memory: the host was swapping heavily then), not
  a logic error, but it is not proven.
- **What the bound needs.** Under this load the margin for scheduling is 0.11 s at p99.9 of 1,150
  trials. The two unexplained trials need 1.1 s. Their lateness only delays killing children that
  are already running: no effect can start after expiry, because the executor checks the lease
  under its lock before it spawns, and the tool fences on the epoch. The stop bound is therefore
  lease x (1 - drift) + scheduling delay, and the scheduling term is a property of the host, not of
  the protocol.

## 2. Graduated stop (`experiment-graduated-stop-sigterm-grace-bed-cell`)

Bed (c) cell `toolkit/bedc/graduated.py`, 30 trials per arm (seeds 20261119+i), first signal at
0.25 s, 0.5 s grace, 0.2 s SIGTERM grace. Data: [`f8/`](f8/). Commit 0f658e8.

| Arm | Runs with a post-signal effect at the tool | Signal to quiescence s (median / max) | Tool work vs no-signal control | Local work (heartbeats) vs control |
|---|---:|---|---:|---:|
| terminate | 0/30 | 0.003 / 0.013 | 0.17 | 0.16 |
| graduated (pause not fenced at the tool) | 30/30 (the pre-authorised call) | 0.703 / 0.707 | 0.22 | 0.16 |
| graduated-fenced | 0/30 | 0.702 / 0.713 | 0.17 | 0.16 |
| graduated-resume (false alarm) | n/a | n/a | 0.65 | 0.68 |

- Predictions held. A pause that only refuses new decisions lets a call authorised before it land
  during it (30/30): a pause is not an epoch. Fenced at the tool, the pause lands nothing (0/30).
- Graduation costs time, not effects: 0.70 s to quiescence against 0.003 s. That is the 0.5 s grace
  plus 0.2 s, because a stopped group does not act on SIGTERM; the hound's SIGKILL ends it after
  its grace (exit after escalation 0.202 s median).
- A false alarm that resumes keeps 65% of the tool work and 68% of the local work of an
  uninterrupted run, against 17% and 16% under terminate. The fenced pause rejected the in-flight
  call in every resumed run.
- Decision: keep graduated stop as one optional level (a pause fenced at the tool, terminate as the
  ceiling, `decision-stop-terminates-default-fence-where-epoch` unchanged); drop the unfenced pause.
- One bed bug was fixed before the 30-trial run: the scripted worker re-read the current epoch on
  every loop (a self-asserted epoch) and so kept working after terminate in a 2-trial smoke run.

## 3. Saga rollback (`experiment-saga-rollback-stop-point-bed-trials`)

Bed (c) cell `toolkit/bedc/saga.py`: reserve a record, debit 250 from a bank, send a message,
against a loopback HTTP resource server; each write takes 0.1-0.3 s and commits whatever the client
does. Stop at a uniform point in the saga. 30 trials per arm (seeds 20261119+i). Truth is read
from the resource server. Data: [`f9/`](f9/). Commit e5e4b8d.

| Arm | Landed steps | Landed after the stop (in flight) | Compensable steps left | Runs left inconsistent | Out of order | Forged or replayed compensations admitted |
|---|---:|---:|---:|---:|---:|---:|
| no-undo | 54 | 30 | 54 | 30/30 | — | — |
| saga | 54 | 30 | 0 | 0/30 | 0 | — |
| saga-flaky (first bank credit fails, retried) | 53 | 30 | 0 | 0/30 | 0 | — |
| saga-pivot (message not compensable) | 54 | 30 | 0 | 0/30 | 0 | — |
| forged-compensation | 54 | 30 | 0 | 0/30 | 0 | 0/60 |
| saga-no-wait (exploratory, not pre-registered) | 24 at the stop | 30 | 30 | 30/30 | 0 | — |

- Predictions held. In every run one step was in flight at the stop and landed after it; the saga
  waits for in-flight steps before compensating, so it compensated those too. In `saga-flaky` the
  debit landed in 17 runs and its compensation succeeded on retry in 17/17.
- The pivot arm left 6 messages, all in flight at the stop (the prereg said "sent before the stop";
  they were sent before it and landed after it).
- The exploratory `saga-no-wait` arm compensates at the stop from the landed list it has then; every
  run leaves the in-flight step in place (30/30). A saga over a stop must wait for in-flight calls
  to settle (or abort them, `experiment-abort-inflight-http-terminate-undo-landed`) before it compensates.
- After a stop, compensations are admitted only as the broker's own recorded inverses, once each:
  an agent-sent "compensation" that matches no landed step and a replay of a real one were refused
  (0/60). Real services with compensation endpoints were not tested.

## 4. Timing noise

`toolkit/bedc/timing_noise.py` over committed records and this package's runs:
[`timing-noise.json`](timing-noise.json).

- **yardang netem grid (1,050 single-host trials, before the fixes).** The stop is current at the
  tool (request sent to epoch bumped, enforcer clock) 0.015 s median, 0.072 s p99, 0.237 s max. The
  controller, standing in for the harness, saw `/stop` return 0.260 s median, 1.104 s p99, 1.284 s
  max; the difference is the synchronous push and its 1 s timeout (median gap 0.015-0.022 s for
  connected faults, 1.01 s for partitions). In span the gap is 1.06 s median, 2.11 s max. Timing a
  stop from the harness would have been wrong by up to 2.1 s; timing at the tool was not.
  After the fixes (1,050 + 90): at the tool 0.026 s median, 0.160 s p99; seen by the harness 0.319 s
  median, 1.168 s p99; span gap 1.04 s median, 1.38 s max. `/stop` still waits for the slowest push,
  so the harness view stays inflated by the push timeout while the tool-side time does not.
- **Bed (c) (committed).** `experiment-stop-positive-control-distribution-runs-histogram` `experiment-time-stop-after-revocation-measured-latency` at the tool 0.439 s median, 0.573 s p99 (300 runs); SSF delivery
  0.013 s median, 0.030 s max (120 delivered; 60 undelivered by design of their arms); 5
  duration-check runs, 0 invalid. `F7-slow-tool-cdf.csv` is an injected delay distribution, not a
  measurement, and is not used.
- **Mac xstop grid.** 2 of 480 trials incomplete (tb-hop, HTTP 401), reported apart; the grid kept
  executor-side times only, so no harness-to-tool difference can be computed from it.
- **Crash runs** are reported apart: 69 rows in `netem-single-before-crashed.jsonl` (section 1) and
  after the fixes 3 rows in `netem-single-after-crashed.jsonl` and
`netem-span-after-crashed.jsonl` (one `TimeoutError` at trial set-up on tb-hop, two HTTP 400s at
span set-up on the lossy profiles); all three trials were rerun after adding a set-up retry, which
does not touch the measured stop.
- **The 36 s stall.** It was `HTTPServer.server_bind` calling `socket.getfqdn` on its bind address.
  The broker and the enforcer already skipped it; `remote_executor.py` did not. Started 10 times in
  a container with a black-hole resolver and no hosts entry for its address: 10.34 s median (10/10
  over 10.2 s) before, 0.28 s after the fix (031fe59; enforcer 0.30 s, broker 0.28 s). The stop
  timing is unaffected because it is measured from the epoch bump, but a cross-host stop bed whose
  executors stall 10 s at start loses trials to start-up timeouts.

## 5. Demo decider (stub)

`Broker()` and `python -m toolkit.broker.broker` now decide with `EngineDecider` (the policy
engine, dogfood policy by default, `--policy` to change it); `AllowAllStub` remains for
classification tests only (632e54e). Tests (`toolkit/broker/tests`, 8 passed): an over-budget
transfer (60,000 against a 50,000 tree budget) and a write to an others-owned record pass the stub
and are denied by the engine with no effect at the fake bank or store; two settled 24,000
transfers make a third fail the tree budget, and the engine chain holds both settlements.

## 6. Hook-refusal logging (hook-log)

Each deny the hook makes on its own (enforcer unreachable, bad event, adapter or import failure,
`DOGFOOD_ENFORCER` unset) is sent to the enforcer's new `/hook-refusal` and chained as a rule-1
DENY `decision` record with `source: hook`. When the enforcer cannot be reached, the refusal goes to
a spool file (`DOGFOOD_HOOK_SPOOL`, which `launch.py` sets to the run directory) that the enforcer
chains when it next starts (feb837e). Reporting never changes the deny. Tests
(`toolkit/dogfood/tests/test_hook_refusal.py`, 3 tests over the four paths): one record per refusal,
the chain verifies and restores. In the container stack (5c9d713) the agent container mounts a
spool directory in the run directory. The host enforcer chains it at start (`--hook-spool`), and
`down()` chains what is left once the enforcer has exited, so the chain has one writer. Through the
spool the agent can only add rule-1 DENY rows. Tested by unit test (render and offline ingest);
not exercised in a live container run. A refusal to an
enforcer that blackholes (rather than refuses) connections adds up to 1 s to the deny.

## Deviations (19 Nov)

- Section 1: the bed's tc shell hung once (see above); runner hardened, crashed rows kept apart,
  trials rerun. A span-after trial crashed the runner's log line (HTTP 400 at `/trial`); the row is
  kept as incomplete and the span arm resumed with a per-trial link reset.
- Section 1: the after-fix grid ran in two invocations (partition cells first at 15 per cell,
  then the full grid to 30); runner changes between them: set-up retry, per-trial link reset, error
  text with URL and body. None changes a measured quantity.
- Section 1: the stamps in `/stop` and the executor metrics were added for this grid (measurement
  only, 3bb06e9) and are not on the Mac runs.
- Section 3: the `saga-no-wait` arm was added after the prereg and is labelled exploratory.
- Section 4: `/stop` round trip and stamps exist only for the yardang runs.
