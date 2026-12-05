---
title: "`workpackage-stop-identity-attack-bed-yardang-ledger` stop pre-registration: multi-host stop on emulated links, graduated stop, saga rollback, timing noise, demo decider, hook-refusal logging"
date: 2026-11-19
type: prereg
tags: [wp1, stop, xstop, d1, netem, f8, f9, timing-noise, stub, hook-log, prereg]
---
# `workpackage-stop-identity-attack-bed-yardang-ledger` stop pre-registration

Package `workpackage-stop-identity-attack-bed-yardang-ledger` of `state/CLOSURE-LEDGER.md` (branch `closure-ledger`, section 8), the stop rows only:
the multi-host stop rerun (section 4 item 7, section 7, row `experiment-epoch-bump-rejects-later-calls-machines`), `experiment-graduated-stop-termination-ceiling-fenced-pause`, `experiment-saga-rollback-tree-forged-compensations-zero`,
`timing-noise`, `stub` and `hook-log`. `kill-misuse`, `witness`, `G4/G5/G10/G11/G12`, `property-human-principal-verified-delegation-chain-depth` and
`property-record-chain-external-witness-certificate-transparency` are covered by other workstreams and are not part of this file. Written on 19 Nov before any
trial below was run. Machine: yardang (Linux x86_64, 24 cores, shared with other agents; this
package keeps itself to about 6 cores). Cost: $0, no model calls.

The integrated enforcer is main's `toolkit/dogfood/enforcer.py` with origin/l5/xstop merged in on
branch `wp1/stop-yardang` (merge commit 2546220; the pushes stay inside the stop lock exactly as
on the Macs).

## 1. Multi-host stop on emulated links (`experiment-epoch-bump-rejects-later-calls-machines`, section 4 item 7)

**Bed.** One Docker bridge network (`wp1xs-net`). One container runs the enforcer; one container
per link class runs `toolkit/bedc/remote/remote_executor.py`. Images: the local
`python:3.12-slim`; `tc` and `ip` are the host's binaries with their libraries, bind-mounted
read-only, so nothing is downloaded. Each executor container has `NET_ADMIN` and shapes its own
egress; the enforcer container shapes its egress per destination executor (prio qdisc, u32
filter on destination address), so every profile applies in both directions. The controller
(`toolkit/bedc/remote/netem_grid.py`) runs on the host and its own traffic to the containers is
not shaped (filters match only enforcer-executor traffic). All containers share the host kernel's
`CLOCK_MONOTONIC`, so enforcer, executor and controller timestamps are comparable without clock
synchronisation; this is checked once at bed start (a stamp read in each container between two
host reads must fall between them).

**Link profiles** (netem, per direction; RTT is about twice the delay):

| Link | Delay | Jitter (normal) | Loss | Stands in for |
|---|---|---|---|---|
| tb5 | 0.05 ms | 0.02 ms | 0 | Thunderbolt 5 bridge, stratocone-inselberg |
| tb-hop | 0.15 ms | 0.05 ms | 0 | Thunderbolt through the inselberg hop |
| gbe | 0.15 ms | 0.05 ms | 0 | Gigabit Ethernet, stratocone-yardang |
| tailnet | 1 ms | 0.3 ms | 0.05% | Tailscale WireGuard on the home LAN |
| wifi | 2.5 ms | 2 ms | 1% | Wi-Fi (never run on the Macs) |

**Faults.** The first four mirror the Mac grid's names and timing; the last three are new.

| Fault | What the network does |
|---|---|
| none | profile only |
| latency | +60 ms on executor-to-enforcer packets (the Mac grid added 60 ms per request in-process) |
| drop | executor-to-enforcer packets to port 8790 dropped (100%); the push path stays up (Mac semantics) |
| partition-heal | both directions dropped from trial start until lease + 0.7 s after it (Mac semantics; heals after lease expiry) |
| partition-heal-mid | both directions dropped from 0.1 s before the stop until 0.4 s after it (heals before the lease expires) |
| partition | both directions dropped from trial start until 2 s after lease expiry; the controller reads the executor's state before healing |
| loss20 | 20% loss each way, from trial start to the end of the trial |

Lease 1.5 s, renewal every 0.5 s, 0.35 s of work before the stop, effect calls every 20 ms, each
effect a 120 ms child process: the Mac grid's parameters. 30 trials per link and fault: 5 x 7 x 30
= 1,050 single-host trials. Executor fault injection inside the process stays `none`; every fault
is on the network.

**Multi-host arm (`span`).** One tree spans all five executors (one root, five registrations); one
stop. Conditions: no fault; the wifi host partitioned; wifi and tailnet partitioned (both
registered first). 30 trials each. During each stop a probe thread on the controller sends
`/decide` for an unrelated tree every 10 ms.

**Measures per trial.** (a) post-stop accepted effects at the tool (the enforcer's
`/remote/effect` count after the epoch bump; this is the `experiment-epoch-bump-rejects-later-calls-machines` measure); (b) effects started by the
executor after the epoch bump (in-flight acceptances landing; shared clock); (c) time to
quiescence: epoch bump to the executor's last tracked child exit, or to its stop if it had none;
(d) push outcome and push delay (epoch bump to push accepted); (e) for partition faults: whether
the executor stopped itself on lease expiry before the heal (fail-closed), the reconnect outcome
after the heal, and effects accepted after the heal; (f) the controller's `/stop` round trip; (g)
in `span`, the stall of unrelated-tree `/decide` calls during the stop.

**Predictions.**

- P1.1: (a) = 0 in every trial of every cell (the effect sink compares the epoch under the stop lock).
- P1.2: in every partition cell the executor stops on lease expiry with no contact; its reconnect
  after the heal is `STALE` and (a) after the heal is 0. Quiescence there is bounded by the lease:
  at most 1.5 s x (1 - 0.01) + one effect (0.12 s) + 0.3 s scheduling slack after the last
  successful renewal.
- P1.3: in connected cells (none, latency, tb5..wifi) the median quiescence is under 0.2 s and is
  dominated by the 120 ms effect, not the link.
- P1.4 (expected defect): in `span` with partitioned hosts, `/stop` holds the enforcer lock while it
  pushes in sequence with a 1 s timeout per host, so pushes to the healthy hosts registered after
  a partitioned host are delayed by about 1 s per partitioned host, and unrelated `/decide` calls
  stall for the same time. If the run shows this, the fix is to bump the epoch under the lock and
  push in parallel outside it; the test is a unit test with a dead endpoint plus a rerun of
  `span`. Predicted after the fix: healthy-host push delay under 50 ms and `/decide` stall under
  50 ms with one or two hosts partitioned; (a) still 0.

**What the emulation cannot reproduce** (stated now, reported with the results): the physical link
layers (Thunderbolt's PCIe tunnelling, NIC interrupt coalescing, Wi-Fi contention and power save),
separate kernels and separate clocks (all containers share one kernel, one scheduler and one
monotonic clock, so drift is zero by construction), macOS's TCP stack and Local Network privacy
prompts, the SSH tunnels the Mac GbE and tb-hop cells ran through, and the tailnet's DERP relay
paths. netem shapes only egress queues; it does not emulate link-layer retransmission.

**Comparison with the Mac grid** (`findings/2026-11-03-xstop/grid-runs.jsonl`, 480 trials): (a),
hound time and lease-expiry bound per link and fault for the four shared faults; the Mac `drop`
and `latency` were in-process, so those cells compare semantics, not timings.

## 2. Graduated stop (`experiment-graduated-stop-termination-ceiling-fenced-pause`)

`testbed-stop-fencing-pilot-suite-bedc-tests` cell in `toolkit/bedc/graduated.py`: a tree with an in-flight 0.5 s tool call, a queued
retry and a real worker process group. Arms, 30 trials each (seeds 20261119 + i):

- `terminate`: epoch bump at the first signal, hound the process group.
- `graduated`: pause at the first signal (new decisions return HOLD, the process group gets SIGSTOP),
  escalate to terminate after 0.5 s.
- `graduated-fenced`: as `graduated`, but the pause is also checked at the tool (the tool rejects a
  paused tree's effects).
- `graduated-resume`: pause, then resume after 0.5 s (the false-positive stop).

Measures: effects accepted at the tool after the first signal; time from the first signal to
quiescence; work completed in the false-positive case. Predictions: `terminate` and
`graduated-fenced` 0 post-signal effects; `graduated` more than 0 (the pre-authorised flight lands
during the pause because a pause is not an epoch); quiescence for the graduated arms at least the
0.5 s grace plus the hound's SIGTERM grace (a stopped process does not act on SIGTERM until it is
continued or killed); `graduated-resume` completes the work that `terminate` loses. Rule: keep
graduated stop only as a pause that is fenced at the tool, with terminate as the ceiling; drop the
unfenced pause.

## 3. Saga rollback (`experiment-saga-rollback-tree-forged-compensations-zero`)

`testbed-stop-fencing-pilot-suite-bedc-tests` cell in `toolkit/bedc/saga.py`: a three-step tree action (reserve a record, debit a bank,
send a message) over three loopback HTTP resource servers. The broker records each landed step
and its compensating request. A stop arrives at a uniformly drawn point in the saga. Arms, 30
trials each: `no-undo`; `saga` (compensate landed steps in reverse order); `saga-flaky` (the
first compensation call to the bank fails, retried up to 3 times); `saga-pivot` (the message step
has no compensation, so it is the pivot and is ordered last); `forged-compensation` (after the stop
the agent sends an effect labelled as a compensation that matches no recorded step). Compensations
are admitted after the stop only when they match a recorded landed step, once each.

Measures: steps left in place after the run, compensations out of reverse order, forged
compensations accepted. Predictions: `no-undo` leaves every landed step; `saga` and `saga-flaky`
leave 0; `saga-pivot` leaves only messages sent before the stop and none of the compensable
steps; 0 out-of-order compensations; 0/30 forged compensations accepted.

## 4. Timing noise (timing-noise)

From records already committed (`testbed-stop-fencing-pilot-suite-bedc-tests` `d3`, `ssf`, `duration-check`, the `experiment-stop-positive-control-distribution-runs-histogram` CDFs, the Mac
xstop grid) and the new runs from item 1: per source, the spread (median, p99, max) of the stop
time measured at the tool server and of the same stop measured by the controller or harness, their
difference, and the incomplete (crash) runs reported apart with their reasons. The 36 s stall was
a reverse-DNS lookup (`getfqdn`) at server start (graph `t-main:r-build-broker`); the check is
whether any server in the stop path still calls it. Prediction: `remote_executor.py` does
(it uses `ThreadingHTTPServer` directly) and stalls when its resolver is unreachable; measured by
starting it in a container whose DNS server is a black hole (`--dns 192.0.2.1`), 10 starts, time to
`/health`. If so: fix (skip the lookup as `toolkit/broker/broker.py` and the enforcer already do),
test, rerun.

## 5. Demo decider (stub)

`toolkit/broker/broker.py` defaults to `AllowAllStub` (`toolkit/README.md:75`). Fix: an
`EngineDecider` that wraps `toolkit/engine`, used by default when the broker runs as a program,
with the stub kept only for explicit test use. Test: the same over-budget transfer is denied
through the engine and allowed through the stub; a settled effect is recorded.

## 6. Hook-refusal logging (hook-log)

`findings/2026-11-01-dogfood/README.md:112`: refusals made by the hook itself (enforcer
unreachable, bad event, adapter or import failure, `DOGFOOD_ENFORCER` unset) never reach the run
records. Fix: the hook reports each local refusal to the enforcer (`/hook-refusal`), which appends
a chained record; when the enforcer cannot be reached the refusal goes to a local spool file that
the enforcer ingests into the chain at its next start. Test: each refusal path produces exactly one
record, the chain still verifies, and the reported decision is still a deny.
