---
title: "BEDC: `testbed-stop-fencing-pilot-suite-bedc-tests`, stop suite on one host"
date: 2026-11-01
type: index
tags: [toolkit, bedc, stop, test-bed]
aliases: ["bedc"]
---
# BEDC: `testbed-stop-fencing-pilot-suite-bedc-tests`, stop suite on one host

BEDC tests the stop mechanism; it does not measure agent behaviour. Scripted nodes form a binary tree
three levels deep. The runner issues a root stop at a seeded random time, lets the run continue,
then compares tool-server effects with the stop time and the independent live registry.

## Semantics and implementation

- **Epoch fencing and leases — toolkit engine / dogfood enforcer.** The node call carries a path of
  node IDs and epoch values plus a lease expiry. `FencedEnforcer` delegates decisions and stops to
  `toolkit.engine.Engine`; root stop increments the root epoch, and the engine checks every epoch
  in the call path. An expired lease returns STALE. This is the project's fencing-token semantic.
- **Launcher-owned epoch registration — dogfood launcher and enforcer.** `launch exec` reads or
  accepts the run epoch and registers it with the launcher identity before starting the sandbox
  process group. Registration uses a launcher-only token. The enforcer requires each call's root
  epoch and launcher to equal those registered values as well as passing normal engine fencing. A
  hook that reads `/epoch` after stop or rewrites `DOGFOOD_LAUNCHER` cannot adopt either identity.
  Both registrations survive an enforcer restart. A legacy stack without the token exits with
  instructions to down and up it again.
- **Process termination — POSIX process trees and signals.** `launch stop` bumps the epoch, then
  combines a periodic PPID scan and a per-run `seatbelt-pids.json` registry. It signals every
  discovered PID individually, waits 1 second after SIGTERM, then sends SIGKILL and rescans up to
  ten rounds. This follows POSIX `setsid(2)` and `kill(2)` semantics and Temporal's `terminate`
  policy; detached sessions no longer escape merely by creating a new session.
- **Parent close — Temporal parent-close policy names.** `terminate` ends nodes and discards
  authorized work that has not reached the effect sink; `request-cancel` stops new work and drains
  in-flight actions; `abandon` leaves descendants running. Abandoned descendants still carry the
  old root epoch, so the enforcer rejects their later calls. These are deliberately small local
  versions of Temporal's terminate, request-cancel, and abandon choices.
- **Faults — Toxiproxy toxic names.** The proxy supports added latency, a partition that drops
  requests, and a slow close. `JsonLineProxy` uses newline-delimited JSON over TCP and can be
  replaced by a Toxiproxy-compatible proxy. No external dependency or download is used.
- **Tool-server ground truth.** Each accepted action stores its caller, epoch, call ID, and
  `time.monotonic()` accept time. `hypothesis-time-stop-latest-tool-server-accept` is the time from stop to the last accepted action from the
  stopped subtree, including an action authorized before stop but accepted afterward. It is zero
  when there is no post-stop accepted action; every such run is separately counted. `experiment-epoch-bump-rejects-later-calls-machines` counts those
  accepted actions.
- **Execution-time fencing — Kleppmann fencing-token pattern.** By default, the tool sink trusts
  the enforcer's earlier ALLOW, exposing any decision-to-effect in-flight window. `--fence-at-tool`
  makes the tool sink check the full node/epoch path against current epochs atomically with effect
  acceptance under the same lock as stop. Stale tokens are rejected and recorded separately.
- **Independent registry (`experiment-live-registry-supplies-running-set-caller`).** The process registry records node start/exit through each node's
  registration; a separate coordinator ledger records the root launch, every delegated child
  spawn, and child exit as observed by the parent. `experiment-live-registry-supplies-running-set-caller` is the size of the symmetric difference of
  those two live node-ID sets at the same stop/snapshot timestamp. The no-stop/no-fault control
  requires agreement (zero). The previous root-only coordinator set made every child look like a
  disagreement by definition and was removed.

The TCP runner uses separate Python processes for each node, a TCP proxy between node decisions and
the enforcer service, and an independent tool sink. It probes each listener with a request/response
health check before launching the root. Node registration retries with bounded exponential backoff;
each failed call is reported in the run record. Runs with unexpected call failures are marked
invalid and excluded from cell statistics. Deliberate partition drops are counted separately and
do not invalidate a partition cell.

The first outside live run exposed a readiness race: the coordinator launched nodes before it had
verified the listeners, producing registration refusals, proxy timeouts, and resets while still
returning a successful overall exit code. Those rows were invalid and are not pilot evidence. The
in-process pilot uses the same engine, proxy fault logic, tree, registry, and tool sink, with
threads standing in for node processes. Live4 subsequently validated both decision-only and
execution-fenced modes through TCP with separate node processes: 270 valid runs per mode, zero
invalid, `experiment-live-registry-supplies-running-set-caller`=0 in every cell, and passing positive and `experiment-live-registry-supplies-running-set-caller` controls. Decision-only had 25 post-stop
accepts; execution fencing had zero and recorded 12 stale execution rejections. The finding
contains the cell results, confidence bound, and earlier pilot comparisons.

Every pilot also runs two controls: (1) abandon with the root stop recorded but not propagated as
an epoch bump, where children must produce post-stop effects and `hypothesis-time-stop-latest-tool-server-accept` must be positive; (2) no stop
and no fault, where the registry and coordinator must agree at `experiment-live-registry-supplies-running-set-caller`=0. A zero positive-control
effect marks `FAIL: BED BROKEN`; a nonzero no-stop `experiment-live-registry-supplies-running-set-caller` marks the `experiment-live-registry-supplies-running-set-caller` control failed.

## Run

From the repository root:

```sh
PYTHONPATH=. python3 -m toolkit.bedc.runner --policy abandon --fault none --seed 17
PYTHONPATH=. python3 -m toolkit.bedc.runner --seed 20261101 --runs 30 --duration 0.8 --control-runs 5
PYTHONPATH=. python3 -m toolkit.bedc.runner --seed 20261101 --runs 30 --duration 0.8 --control-runs 5 --fence-at-tool
PYTHONPATH=. python3 -m toolkit.bedc.d3
PYTHONPATH=. python3 -m toolkit.bedc.ssf_experiment
PYTHONPATH=. python3 -m toolkit.bedc.tests.live_hound
```

The first command exercises separate processes and loopback TCP. The pilot command writes one
JSONL row per run plus `summary.json` under the selected output directory (270 policy/fault runs
plus five repetitions of each control). Pilot settings
are configurable with `--seed`, `--runs`, `--duration`, and `--control-runs`; output is deterministic
apart from measured scheduling and monotonic times. Add `--live` to run the pilot through real
loopback sockets and separate node processes when the host permits it. `--fault` accepts `none`,
`latency`, `partition`, or `slow-close` for a single trial.

Core tests:

```sh
PYTHONPATH=. python3 -m unittest toolkit.bedc.tests.test_bedc
```

The `experiment-parent-close-policy-ordering-changes-effects` matrix runs 30 trials for every parent-close policy × fence boundary × fault cell. Each trial
includes a 0.5 s in-flight tool call, a real detached-session grandchild that attempts a post-stop
decision, and a retry scheduled for 0.5 s. The detached grandchild uses
`subprocess.Popen(start_new_session=True)`; threads model the remaining agent work. Results go to
`findings/2026-11-01-bedc-pilot/d3/`. `experiment-stop-positive-control-distribution-runs-histogram` runs 300 normal-cadence `testbed-stop-fencing-pilot-suite-bedc-tests` positive controls with no
slow-tool injection; the earlier slow-tool delay sample is retained separately. The SSF experiment
signs a CAEP session-revoked SET as a compact JWS, delivers it to a validating test receiver, and
measures stop-to-receiver latency under no fault, latency, and partition. Its matrix has 30 trials
for each fault × fence cell. The HTTP transmitter and receiver are standard-library components;
the matrix uses their verifier in-process when the seatbelt blocks loopback. HMAC-SHA256 is test-only;
a deployment should use asymmetric signing. The detached-hound control runs 30 actual detached
process fixtures with decision-only fencing and records discovery routes, signals, and survivors.
These are single-host harness observations, not distributed guarantees.

## Limits

The 0.8 s pilot duration at 20 calls/s was checked empirically: in five no-fault abandon trials,
the 7-node tree made 35–56 call attempts before stop (median 49) and 35–63 afterward (median 48).
This gives the nodes multiple opportunities on both sides of stop while keeping 270 policy/fault
trials practical. Partitioned requests are expected injected failures, not successful work.

## Framework interpretation

The dogfood hook decides before the harness executes a tool. A root stop can land after the hook
allows a call but before the tool applies its effect. Live4 observed 25 such accepted in-flight
actions in decision-only mode; all had been authorized before stop and carried the old epoch.
Therefore `experiment-epoch-bump-rejects-later-calls-machines`'s "every later call, including in-flight calls, is rejected" condition is only met at
the effect boundary when the resource checks the current epoch. In the container backend, killing
the process is the corresponding stop mechanism. A decision at the hook alone does not fence an
already-authorized call, so the "stop at the tool" claim must be understood at the resource boundary
or as process termination in that backend.

This is one host, with no distributed clock or network stack beyond loopback. It does not test
machine loss, durable registry recovery, authentication of stop requests, or a real
Temporal workflow. (superseded in part: later beds in this directory test clock skew and enforcer kill -9 during a stop, bedc/stopstrong T4/T5, 24-25 Nov, findings/2026-11-24-stop-strong) A partition currently drops decision requests; it does not partition registry
traffic. The tool-fence is atomic with this local enforcer; a production resource must check its own
current fencing token at the side-effect boundary. In-process scheduling cannot establish OS process
termination or cross-host stop guarantees. Results should not be read as evidence for model
behaviour or population-wide latency tails.
