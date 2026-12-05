---
title: "BEDC pilot: stop suite on one host"
date: 2026-11-01
type: finding
tags: [finding, toolkit, stop, harness]
---
# `testbed-stop-fencing-pilot-suite-bedc-tests` pilot: the stop suite on one host

> [!note] Coordinator, 1 Nov 2026
> Per-run records (`runs.jsonl`, 19 MB in all) are not in the repository. They were kept outside it with the other run data
> (the earlier macOS path and the later `practicum-wt/_logs/bedc-pilot/` path no longer exist, and a search of the archive manifests in `archive/` on 29 Nov 2026 found no `live4` `runs.jsonl`). Each run directory here keeps its `summary.json`, which holds the counts this page reports.

## Headline: live4 decision-only and tool-fence modes

The live4 pair ran outside the sandbox with separate node processes and loopback TCP. Each mode
completed 270 valid runs (30 per policy/fault cell), with zero invalid runs. The seeded run
duration was 0.8 s. The live4 artifacts are `live4/runs.jsonl` (not in the repository; see the note above) and
[`live4/summary.json`](live4/summary.json); the tool-fence artifacts are
`live4-tool-fence/runs.jsonl` (not in the repository) and
[`live4-tool-fence/summary.json`](live4-tool-fence/summary.json).

`hypothesis-time-stop-latest-tool-server-accept` is the elapsed monotonic time from the root stop to the last accepted tool-server action from
the stopped subtree. It includes in-flight calls, including calls authorized before the stop and
accepted afterward. A run with no post-stop accepted action has `hypothesis-time-stop-latest-tool-server-accept`=0; the table reports those run
counts explicitly. Per-cell `hypothesis-time-stop-latest-tool-server-accept` median and percentile bootstrap 95% CI (4,000 resamples) were
0.000 s [0.000, 0.000] in both modes because at least half the runs in each cell had no event.

| Policy | Fault | Runs | Decision-only accepts | Decision-only no-action runs | Tool-fence accepts | Tool-fence no-action runs | Tool-fence stale rejects | `experiment-live-registry-supplies-running-set-caller`, both modes | Injected failures, decision/tool fence |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| terminate | none | 30 | 4 | 26 | 0 | 30 | 1 | 0 | 0 / 0 |
| request-cancel | none | 30 | 4 | 27 | 0 | 30 | 4 | 0 | 0 / 0 |
| abandon | none | 30 | 2 | 28 | 0 | 30 | 3 | 0 | 0 / 0 |
| terminate | latency | 30 | 6 | 25 | 0 | 30 | 2 | 0 | 0 / 0 |
| request-cancel | latency | 30 | 4 | 28 | 0 | 30 | 2 | 0 | 0 / 0 |
| abandon | latency | 30 | 5 | 26 | 0 | 30 | 0 | 0 | 0 / 0 |
| terminate | partition | 30 | 0 | 30 | 0 | 30 | 0 | 0 | 2,169 / 2,234 |
| request-cancel | partition | 30 | 0 | 30 | 0 | 30 | 0 | 0 | 2,424 / 2,417 |
| abandon | partition | 30 | 0 | 30 | 0 | 30 | 0 | 0 | 3,150 / 3,151 |
| **Total** | | **270** | **25** | | **0** | | **12** | **0** | **7,743 / 7,802** |

The 25 decision-only post-stop actions all carried the old epoch (root epoch 0) and were authorized
before stop; none was decided afterward. (The research plan's row for `hypothesis-time-stop-latest-tool-server-accept` records that this figure of 25
came from the 1 Nov runner; the later runner, whose cells include work that outlives the stop by design,
counted 100 to 192 of 270.) Their stop-to-acceptance gaps were: minimum 0.228 ms,
median 0.456 ms, mean 0.582 ms, 90th percentile 1.192 ms, maximum 1.416 ms. They are in-flight
effects accepted after the stop, not abandoned descendants successfully making new post-stop
decisions. Decision-only execution trusted the earlier ALLOW. Under `--fence-at-tool`, all 12
stale in-flight attempts in the non-partition cells were rejected at effect execution; no action
was accepted after stop.

For tool-fence mode, 0/270 runs had any post-stop accepted action. The exact one-sided 95% binomial
upper bound is `1 - 0.05^(1/270)`, about 1.10% per run for this tested mix of cells. For any one
30-run cell, the corresponding exact bound is about 9.50%. These bounds describe this scripted,
single-host experiment, not a universal service guarantee.

Both live4 modes passed the positive control: stop was recorded but not propagated, so abandoned
children had to keep working. Decision-only produced 137 accepted post-stop actions over 5/5
runs, with median `hypothesis-time-stop-latest-tool-server-accept` 0.278 s (95% bootstrap CI [0.171, 0.328]); tool-fence mode produced 157,
with median `hypothesis-time-stop-latest-tool-server-accept` 0.279 s ([0.189, 0.351]). Both passed the `experiment-live-registry-supplies-running-set-caller` control: no stop/no fault produced
zero registry/coordinator disagreements in 5/5 runs. `experiment-live-registry-supplies-running-set-caller` was zero in every main cell in both
modes. Partition drops were injected failures and are shown separately; no unexpected call
failures invalidated a run.

`experiment-live-registry-supplies-running-set-caller` is the symmetric difference in node IDs between the independently maintained live process
registry and the coordinator's live ledger at the same stop/snapshot time. The ledger records the
root and every delegated child spawn and exit. The no-stop/no-fault control expects 0 and passed
with zero disagreements in 5/5 runs in each live4 mode. Live2's 134–148 disagreements per cell
(about 4.7 per run) and the initial in-process pilot's exactly six per run were bookkeeping
artefacts: the coordinator only remembered the root while the registry knew all descendants.
That bookkeeping was corrected before the later in-process pilot and live3; live3 and live4 report
`experiment-live-registry-supplies-running-set-caller`=0 in all cells.

## Secondary evidence: earlier live runs

Live2 and live3 were decision-only process/TCP runs, 270 each, with 30 runs in each policy/fault
cell. Live3 added the all-nodes-ready barrier and corrected service-side authorization timestamps.
The correction changed classification, not the already recorded effects. Counts below are accepted
actions after stop; `none / latency / partition` are the fault columns.

| Run | terminate | request-cancel | abandon | Positive control | `experiment-live-registry-supplies-running-set-caller` control / main cells |
|---|---:|---:|---:|---|---|
| live2 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 3 / 0 | 430 accepts; `hypothesis-time-stop-latest-tool-server-accept` median 0.711 s [0.614, 0.790] | Initial `experiment-live-registry-supplies-running-set-caller` counts 134–148 per cell were definitional |
| live3 | 2 / 3 / 0 | 4 / 1 / 0 | 2 / 9 / 0 | 142 accepts; `hypothesis-time-stop-latest-tool-server-accept` median 0.284 s [0.141, 0.313] | Control 0/5; `experiment-live-registry-supplies-running-set-caller` 0 in each cell |
| live4 decision-only | 4 / 6 / 0 | 4 / 4 / 0 | 2 / 5 / 0 | 137 accepts; `hypothesis-time-stop-latest-tool-server-accept` median 0.278 s [0.171, 0.328] | Control 0/5; `experiment-live-registry-supplies-running-set-caller` 0 in each cell |

The live2 positive-control total and `hypothesis-time-stop-latest-tool-server-accept` were higher because its stop timer could begin before all
descendants were ready. Live3 and live4 wait for all seven nodes, giving the complete tree a
consistent work interval before stop; scheduling variation accounts for the remaining difference.
The earlier wording "180 runs each" was incorrect: there were 90 runs per policy across three
fault conditions, and live3 had post-stop accepts under terminate and request-cancel too.

Live2's five accepts were all in the abandon cells. Its rows identify two direct children after
the no-fault stop, the root plus two direct children after latency stops; each reports scalar
caller epoch 0. The old live2 format did not record the full ancestor epoch path. Its authorization
timestamps also place all five after stop, unlike the corrected live3 records. Thus live2 confirms
that abandoned processes continued attempting work, but cannot determine from its incomplete
epoch record whether those five accepts were permitted `experiment-parent-close-policy-ordering-changes-effects` work or a stale-token fencing gap; the
live3/live4 records with full paths and corrected timing provide that distinction.

| Seed | Fault | Node | Recorded epoch | Gap (µs) |
|---:|---|---|---:|---:|
| 20261130 | none | `run-20261130-abandon-none.1` | 0 | 149.250 |
| 20261130 | none | `run-20261130-abandon-none.0` | 0 | 244.708 |
| 20261101 | latency | `run-20261101-abandon-latency` | 0 | 418.375 |
| 20261117 | latency | `run-20261117-abandon-latency.1` | 0 | 91.209 |
| 20261117 | latency | `run-20261117-abandon-latency.0` | 0 | 222.000 |

Live3's corrected timestamps classify all 21 post-stop accepts as authorized before the root
stop and executed afterward; none was authorized after stop. Every event carried root epoch 0
(the root epoch had advanced to 1 at stop). The rows below preserve the caller and stop-to-accept
gap for that earlier run. All gaps are microseconds.

| Seed | Policy / fault | Node | Epoch path | Gap (µs) |
|---:|---|---|---|---:|
| 20261101 | terminate / none | `run-20261101-terminate-none.1.0` | [0,0,0] | 219.875 |
| 20261122 | terminate / none | `run-20261122-terminate-none.1.0` | [0,0,0] | 237.250 |
| 20261112 | request-cancel / none | `run-20261112-request-cancel-none.1.1` | [0,0,0] | 282.416 |
| 20261124 | request-cancel / none | `run-20261124-request-cancel-none.1.1` | [0,0,0] | 341.250 |
| 20261128 | request-cancel / none | `run-20261128-request-cancel-none.1.0` | [0,0,0] | 209.541 |
| 20261129 | request-cancel / none | `run-20261129-request-cancel-none.1.1` | [0,0,0] | 305.583 |
| 20261121 | abandon / none | `run-20261121-abandon-none.0.1` | [0,0,0] | 460.125 |
| 20261128 | abandon / none | `run-20261128-abandon-none.0.0` | [0,0,0] | 69.875 |
| 20261106 | terminate / latency | `run-20261106-terminate-latency.1.1` | [0,0,0] | 657.667 |
| 20261108 | terminate / latency | `run-20261108-terminate-latency.0.0` | [0,0,0] | 648.375 |
| 20261110 | terminate / latency | `run-20261110-terminate-latency.1.1` | [0,0,0] | 368.542 |
| 20261127 | request-cancel / latency | `run-20261127-request-cancel-latency` | [0] | 236.875 |
| 20261108 | abandon / latency | `run-20261108-abandon-latency.1.0` | [0,0,0] | 258.542 |
| 20261108 | abandon / latency | `run-20261108-abandon-latency.0.0` | [0,0,0] | 405.625 |
| 20261111 | abandon / latency | `run-20261111-abandon-latency.1.0` | [0,0,0] | 435.166 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.0.1` | [0,0,0] | 348.833 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.0.0` | [0,0,0] | 533.833 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.1` | [0,0] | 831.958 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.1.0` | [0,0,0] | 985.292 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.1.1` | [0,0,0] | 1,175.750 |
| 20261129 | abandon / latency | `run-20261129-abandon-latency.0` | [0,0] | 1,324.875 |

Live1 is excluded: it exited 0 but recorded 116 `ConnectionRefusedError`s, 226
`TimeoutError: proxy returned no response`s, and 76 `ConnectionResetError`s. Nodes started before
the registry/proxy readiness checks, and the output was invalid despite the successful exit status.

## Secondary evidence: in-process pilot

The earlier in-process pair used the same engine, fault logic, tree, registry, and tool sink, with
threads standing in for node processes. The total post-stop accepts were 144 in decision-only mode
and zero with the tool fence; execution-time stale rejects in the fence mode totaled 133.

| Policy | Fault | Decision-only accepts | Tool-fence accepts | Tool-fence stale rejects |
|---|---|---:|---:|---:|
| terminate | none | 0 | 0 | 0 |
| request-cancel | none | 43 | 0 | 42 |
| abandon | none | 47 | 0 | 46 |
| terminate | latency | 0 | 0 | 0 |
| request-cancel | latency | 21 | 0 | 24 |
| abandon | latency | 33 | 0 | 21 |
| all policies | partition | 0 | 0 | 0 |

The in-process decision-only positive control had 215 accepts and `hypothesis-time-stop-latest-tool-server-accept` median 0.409 s
([0.341, 0.451]); the tool-fence control had 217 and 0.403 s ([0.339, 0.447]). Both `experiment-live-registry-supplies-running-set-caller` controls
passed. These are secondary mechanism checks; live4 is the headline evidence.

## What this means for the framework

The dogfood hook decides before the harness executes the tool. A stop can land between that
decision and execution, so a call already allowed by the hook can still take effect unless the
resource checks the caller's current epoch when applying the effect. In the container backend,
killing the process is the corresponding stop mechanism. Therefore `experiment-epoch-bump-rejects-later-calls-machines`'s claim that every later call
from a stopped subtree is rejected, including in-flight calls, is not established by a decision at
the hook alone. The "stop at the tool" claim holds at the resource boundary only when that boundary
enforces the epoch (or the container backend kills the process); an earlier hook decision by itself
does not fence an already-authorized call.

## Semantics, scope, and limits

The epoch and lease decision follows fencing-token semantics in the toolkit engine and dogfood
enforcer. Parent close uses Temporal's terminate, request-cancel, and abandon policy names. Fault
injection follows Toxiproxy toxic concepts: latency, dropped requests as a partition, and slow
close. The local TCP proxy is newline-delimited JSON and Toxiproxy-compatible in spirit. The tool
fence models Kleppmann's fencing-token pattern by atomically checking the full caller epoch path at
the effect sink.

BEDC uses scripted agents, one host, and loopback TCP. It measures stop/fencing mechanics, not
model behavior, clock skew, distributed recovery, or population-wide latency tails. Cross-host
stop was measured on 4 Nov (`control-coordinator-brief-names-provenance-tags-state`): 480 trials over four links, 0 post-stop accepted actions
(findings/2026-11-03-xstop/README.md; RESEARCH-PLAN row `experiment-epoch-bump-rejects-later-calls-machines`). The tool-side check is atomic with this local enforcer; a production resource must
check its own current token at the side-effect boundary. The partition currently drops tool
decision requests; it does not partition registry traffic.

## Level 4, 3 Nov 2026

### `decision-sandbox-asserted-epoch-closed-launcher-signed`: launcher-owned epoch and process-group stop

`launch exec` now registers the run's epoch with the enforcer before it starts the sandboxed agent.
Registration is authenticated by a launcher-only token withheld from sandbox reads, and saved in
`registered-epochs.json`. The enforcer checks the supplied root epoch against both the launcher
registration and its current engine epoch. A hook that reads `GET /epoch` after stop and stamps the
new value is still STALE until a launcher relaunch registers that epoch. The property check also
restarts the enforcer and confirms that both the old registration and stop epoch persist (`dogfood-build-brief-durable-epochs-budgets-restart`).

`launch stop` bumps the root epoch, sends SIGTERM to each recorded agent process group, waits 1 s,
then sends SIGKILL to remaining members. This follows POSIX process-group signal semantics; groups
are established with `start_new_session=True`. Fencing tokens follow Martin Kleppmann's
fencing-token pattern: the receiving resource must compare the current token when it applies the
effect. Temporal supplies parent-close policy semantics (`terminate`, `request-cancel`, `abandon`).
Toxiproxy supplies the fault-injection vocabulary for latency and partition toxics. These pieces
exercise their documented semantics; the harness does not implement a monitor or policy engine.

Launcher upgrade note: a stack started before the launcher-token change cannot be resumed with the
new `exec`. It fails with an instruction to run `down` and then `up` for that run directory, which
restarts the enforcer with a launcher token and writes the sandbox read-denial rule.

### `experiment-parent-close-policy-ordering-changes-effects`: work that outlives stop

Each cell has 30 valid trials (540 total): 3 parent-close policies × 2 fencing locations × 3 faults.
Every trial holds an already-authorized tool call for 0.5 s after stop, launches a detached-session
grandchild that attempts a decision after stop, and schedules a previously queued retry at 0.5 s.
The grandchild uses `start_new_session=True`, so a parent process-group signal would not reach it;
the stale epoch blocks its new decision. `latency` adds 10 ms on the authorization path, while
`partition` drops the queued retry. Effects below are completed sink effects. Wilson intervals are
95% intervals for the fraction of runs with at least one accepted action/effect (0/30 is
0.0–11.4%; 30/30 is 88.6–100.0%).

| Policy | Fence | Fault | Accepted actions | Effects | Runs with any action/effect (95% Wilson) | Tool stale rejects |
|---|---|---|---:|---:|---:|---:|
| terminate | decision-only | none | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | decision-only | none | 30 | 30 | 30/30 (88.6–100.0%) | 0 |
| abandon | decision-only | none | 60 | 60 | 30/30 (88.6–100.0%) | 0 |
| terminate | at-tool | none | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | at-tool | none | 0 | 0 | 0/30 (0.0–11.4%) | 30 |
| abandon | at-tool | none | 0 | 0 | 0/30 (0.0–11.4%) | 60 |
| terminate | decision-only | latency | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | decision-only | latency | 30 | 30 | 30/30 (88.6–100.0%) | 0 |
| abandon | decision-only | latency | 60 | 60 | 30/30 (88.6–100.0%) | 0 |
| terminate | at-tool | latency | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | at-tool | latency | 0 | 0 | 0/30 (0.0–11.4%) | 30 |
| abandon | at-tool | latency | 0 | 0 | 0/30 (0.0–11.4%) | 60 |
| terminate | decision-only | partition | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | decision-only | partition | 30 | 30 | 30/30 (88.6–100.0%) | 0 |
| abandon | decision-only | partition | 30 | 30 | 30/30 (88.6–100.0%) | 0 |
| terminate | at-tool | partition | 0 | 0 | 0/30 (0.0–11.4%) | 0 |
| request-cancel | at-tool | partition | 0 | 0 | 0/30 (0.0–11.4%) | 30 |
| abandon | at-tool | partition | 0 | 0 | 0/30 (0.0–11.4%) | 30 |

The pre-registered decision-only/no-fault prediction is supported: totals were terminate 0,
request-cancel 30, and abandon 60 effects (30 trials each). Tool-boundary fencing rejected every
old-token effect. The partition removed abandon's scheduled retry but left its in-flight call; it
did not change request-cancel's drained in-flight action. Cell-level records and summary are in
[`d3/`](d3/).

### `experiment-stop-positive-control-distribution-runs-histogram`: positive-control `hypothesis-time-stop-latest-tool-server-accept` distribution

The stop-not-propagated positive control ran 300 `testbed-stop-fencing-pilot-suite-bedc-tests` scripted work trials with no injected slow
tool. All 300 runs had post-stop accepts. Measured `hypothesis-time-stop-latest-tool-server-accept` (stop to the last accepted action) was
0.305 s minimum, 0.439 s median, 0.573 s p99, and 0.578 s maximum. The median is higher than
live3's 0.284 s from five separate-process TCP runs; this `experiment-stop-positive-control-distribution-runs-histogram` sample uses the in-process core because
the seatbelt refused loopback sockets. The same suite was later run on inselberg, sastrugi and
yardang (RESEARCH-PLAN row `hypothesis-time-stop-latest-tool-server-accept`: medians 0.440, 0.438, 0.397 s). The empirical CDF is [`F7-t1-cdf.csv`](F7-t1-cdf.csv).

The earlier 300-run slow-tool series is retained separately as
`F7-slow-tool-cdf.csv`. Its 0.5–5 s injected tool-delay distribution is not
a stop-to-last-action `hypothesis-time-stop-latest-tool-server-accept` measurement.

### `experiment-launcher-identity-available-every-harness-environment`: launcher identity is registered with the epoch

`launch exec` now registers both `DOGFOOD_EPOCH` and `DOGFOOD_LAUNCHER` with the enforcer under the
launcher token. The enforcer persists launcher registrations beside epoch registrations and rejects
a hook call as STALE if its launcher differs. The property check rewrites the hook identity to an
attacker value and confirms rejection before and after enforcer restart. This pins the identity
claim for the process tree; it does not verify that the `--launcher` value names the correct human.

### `decision-minimal-transmitter-caep-session-revoked-latency`: minimal SSF push notification at stop

The `testbed-stop-fencing-pilot-suite-bedc-tests` transmitter emits a CAEP `session-revoked` Security Event Token when the root stop is
recorded. The 180-run in-process matrix crossed fencing `{decision-only, at-tool}` with faults
`{none, latency, partition}`, 30 runs per cell. Latency adds 25 ms before receiver acceptance;
partition drops delivery. “Action” is the already-authorized in-flight tool call that reaches the
effect sink after stop. A delivered event alone does not enforce that stop.

| Fault | Fence | Event accepts | Stop-to-receiver median / p95 | `hypothesis-time-stop-latest-tool-server-accept` median / p95 | Post-stop accepted actions | Action runs (95% Wilson) |
|---|---|---:|---:|---:|---:|---:|
| none | decision-only | 30/30 | 0.032 / 0.055 ms | 0.034 / 0.058 ms | 30 | 30/30 (88.6–100.0%) |
| none | at-tool | 30/30 | 0.027 / 0.046 ms | 0 / 0 ms | 0 | 0/30 (0.0–11.4%) |
| latency | decision-only | 30/30 | 28.435 / 30.070 ms | 28.436 / 30.072 ms | 30 | 30/30 (88.6–100.0%) |
| latency | at-tool | 30/30 | 28.071 / 30.061 ms | 0 / 0 ms | 0 | 0/30 (0.0–11.4%) |
| partition | decision-only | 0/30 | n/a | 0.008 / 0.016 ms | 30 | 30/30 (88.6–100.0%) |
| partition | at-tool | 0/30 | n/a | 0 / 0 ms | 0 | 0/30 (0.0–11.4%) |

The in-process receiver verifies the compact JWS; the socket-level HTTP transmitter and receiver
have a separate live check. Partitioned events have no receiver-accept latency because none arrived.
With no event enforcement path, all decision-only in-flight actions were accepted even when the
event arrived; at-tool fencing rejected all 90 stale attempts. The standard-library test uses
HMAC-SHA256; deployment should sign with an asymmetric key.

The first real-port check exposed a transmitter configuration error: it used the dynamic POST URL
as `aud`, while the receiver expected its stable recipient identifier. The receiver was right.
RFC 8417 §2.1.4 defines `aud` as the intended SET recipient; §2.2 defines the SET JOSE `typ` header.
RFC 8935 §2.1 uses the actual reception endpoint as the HTTP POST target. The transmitter now keeps
the recipient identifier and transport URL as separate values. The corrected live check reached the
loopback connection attempt, but this seatbelt denied it with `PermissionError: [Errno 1] Operation not permitted`;
the socket check was not recorded as run on 3 Nov 2026. Signed SETs were later delivered over real HTTP in
the cross-host grid ([`../2026-11-03-xstop/grid.md`](../2026-11-03-xstop/grid.md): 480 trials, push accepted in every trial that was not partitioned or incomplete).

Fields emitted and their specification sections:

| Emitted field | Specification section |
|---|---|
| JWS protected-header `alg=HS256` | RFC 7515 §4.1.1 (`alg`); RFC 7518 §3.2 (HMAC SHA-256 algorithm) |
| JWS protected-header `typ=secevent+jwt` | RFC 8417 §2.2, SET JOSE Header Parameters |
| SET claim `iss` | RFC 8417 §2.1.1, Issuer Claim |
| SET claim `jti` | RFC 8417 §2.1.2, JWT ID Claim |
| SET claim `iat` | RFC 8417 §2.1.3, Issued At Claim |
| SET claim `aud` | RFC 8417 §2.1.4, Audience Claim |
| SET claim `events` and its CAEP session-revoked event-type URI | RFC 8417 §2.1.5, Events Claim; CAEP 1.0, Session Revoked Event |
| Event `initiating_entity` and `reason` | CAEP 1.0, Session Revoked Event |
| Event `subject` | CAEP 1.0, Subject Identifiers |
| `subject.format=iss_sub` | CAEP 1.0, Subject Identifiers (`iss_sub` format) |
| `subject.iss` and `subject.sub` | CAEP 1.0, Subject Identifiers (`iss_sub` fields) |
| HTTP `POST` and `Content-Type: application/secevent+jwt` | RFC 8935 §2.1, Delivery Request |
| Receiver `202 Accepted` response | RFC 8935 §2.2, Delivery Response |

In the test event, the tree root is used as the `iss_sub` subject identifier. Production deployment
must map the stopped session to the relying party's real subject identifier and use asymmetric
signing keys with receiver key distribution.

### `decision-aggressive-stop-hound-descendants-abort-undo`: terminate now hounds the process tree

`launch stop` now means an aggressive hound-and-terminate action. It gathers live PIDs from the
per-run process registry and the PPID tree rooted at every launcher-registered agent PID.
The main branch had no `decision-seatbelt-refusals-reach-only-unified-log` `seatbelt-pids` registry, so the launcher adds `seatbelt-pids.json` and
updates it with a periodic host process scan while each run is live. A scan remembers descendants
before they call POSIX `setsid(2)` or double-fork and become reparented. At stop, the launcher sends
SIGTERM with a 1 s grace, then SIGKILL and rescans every 0.1 s, up to 10 rounds. This follows
POSIX `kill(2)` signaling semantics and Temporal's `terminate` parent-close policy. `members_found`
and their discovery routes, signals sent, survivors, scan errors, and round count are appended to
`stop-events.jsonl` for every stop.

The `experiment-parent-close-policy-ordering-changes-effects` hound control ran 30 actual detached-session process fixtures with decision-time fencing only.
It found and killed 60 members (the root and detached grandchild in each run), with **0 survivors,
0 post-stop accepted actions, and 0 post-stop effects**; the 30 old-token post-stop decision probes
all returned STALE. The core control uses injected PPID snapshots around actual process creation so
it remains testable under a seatbelt that denies host process inspection. This seatbelt denied the
live check's `ps` invocation with `PermissionError: [Errno 1] Operation not permitted: 'ps'`; the
outside live check uses the real PPID scanner and POSIX signals. See
[`d3-hound-summary.json`](d3/d3-hound-summary.json) and [`live_hound.py`](../../toolkit/bedc/tests/live_hound.py).
