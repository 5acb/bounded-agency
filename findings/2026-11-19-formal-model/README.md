---
title: "Formal model: the stop protocol and the delegation chain, checked with TLC"
date: 2026-11-19
type: finding
tags: [finding, stop, identity, formal-methods, tla]
aliases: ["formal-model", "tla-stop-model"]
---
# Formal model: the stop protocol and the delegation chain, checked with TLC

**Question.** Does the stop protocol on `main` keep its promise in every interleaving, not only in
the ones `testbed-stop-fencing-pilot-suite-bedc-tests` happened to schedule? Does the signed delegation chain on
`p1p2-identity-p5-attacks` stay narrowing-only, and does a revoked or expired parent invalidate
its subtree?

**Answer, in one paragraph.** Within the bounds below, yes for the core safety claim: with
fencing at the tool (`decision-stop-terminates-default-fence-where-epoch`), no effect from the stopped tree is accepted after the stop at a tool
that checks the epoch, under all three parent-close policies, and a stop leaves nothing held in
the outbox (`experiment-stop-during-hold-cancels-held-effects`). Remove tool fencing and TLC finds `testbed-stop-fencing-pilot-suite-bedc-tests`'s `experiment-post-stop-effects-land-without-fencing` counterexample in four steps,
including under terminate, where the bed's 0 comes from the fixture's scheduling rather than the
protocol. Two findings are new. (1) **The hound (`decision-aggressive-stop-hound-descendants-abort-undo`) is best effort.** A descendant that is
forked and orphaned between two periodic scans is never discovered, so "every descendant is
eventually terminated" fails as implemented. It holds with a subreaper variant. Safety at fenced
tools does not depend on the hound. (2) **A delegator can make a child's credential outlive a
stop of that child.** The branch's verifier accepts a link when `epc >= current epoch`, and
`epc` is chosen by the delegating agent (`delegate --epoch`), so a credential pre-minted with a
higher `epc` survives `stop(child)`, and `stop(parent)` too when the inflated link is the parent.
Narrowing-only delegation and expiry hold.

**Fixed on this branch, same day** ([Fixes and re-checks](#fixes-and-re-checks-19-nov)). The
credential epoch is now issuer-controlled: each link must carry exactly the current value, which
the enforcer mints at random at each stop of a non-root agent. The launcher is the tree's Linux
subreaper, so orphans stay findable. The proxy stop notification is sent before the stop lock is
released. The model checks the fixed epoch design and the abort ordering; unit and live tests
check the code, and each new test fails before its fix and passes after it.

The model was reopened from the 1 Nov out-of-scope item ("mechanised TLA+ or Alloy model
checking of the chain invariant").

## Tools and reproduction

TLA+ with TLC (`tla2tools.jar` from the tlaplus GitHub release `v1.8.0`, reporting
`TLC2 Version 2026.11.15.002146`), run on OpenJDK 21.0.13 already installed on yardang. The jar is the tlaplus GitHub release `v1.8.0` (nothing installed globally).

```sh
python3 findings/2026-11-19-formal-model/model/run_all.py            # all 24 checks
python3 findings/2026-11-19-formal-model/model/run_all.py --only S-fence-terminate
```

`run_all.py` writes one config per check to [`model/cfg/`](model/cfg/), the full TLC output (with
every trace) to [`results/<check>.out`](results/), and one row per check to
[`results/summary.json`](results/summary.json). Checks where a counterexample is expected run
with one worker, so breadth-first search reports a shortest trace. Exhaustive checks use 12
workers and an 8 GB heap (4 and 3 GB in the first pass; see Deviations).

| File | What it is |
|---|---|
| [`model/StopProtocol.tla`](model/StopProtocol.tla) | Root stop: fencing, outbox, hound, parent-close, abort-in-flight, lease |
| [`model/DelegationChain.tla`](model/DelegationChain.tla) | Credential chain: mint, narrowing, expiry, per-link epoch, stop |
| [`model/run_all.py`](model/run_all.py) | Config generator and runner |

## Model 1: the stop protocol

### What is modelled

One tree `r -> c -> g` (root, child, grandchild), one stop of the root. Agents are unconstrained:
any process may spawn its child, exit, decide, queue, or send at any time, in any order, or never.
Only the stop machinery is fair (the hound's scan and kill, the proxy notification, the clock, and
eventual resolution of a request on the wire). Two kinds of resource: a **fenced** tool that can
re-check the epoch (`testbed-stop-fencing-pilot-suite-bedc-tests`'s tool sink) and a **plain** one that cannot (`experiment-abort-inflight-http-terminate-undo-landed`'s HTTP server).

A call has two in-flight stages, because they fail differently at a stop: **authorized** (decided,
still inside the agent process, dies with it) and **wire** (sent; survives the process, and only
the proxy abort can stop it). Once the proxy knows of the stop, it closes any new request from the
tree before forwarding a byte (`EgressProxy.register`, `_stopped_trees`), so a plain request
authorised before the stop but sent after the notification never reaches the server.

### Bounds

| Bound | Value | Code value |
|---|---|---|
| Nodes | 3, depth 3 (`r -> c -> g`) | `testbed-stop-fencing-pilot-suite-bedc-tests`: binary tree, depth 3 (7 nodes) |
| Stops | 1, of the root | `testbed-stop-fencing-pilot-suite-bedc-tests` and `experiment-post-stop-effects-land-without-fencing`: one root stop |
| Calls per node (decisions plus outbox queues) | 1 | unbounded |
| Hound rounds | 10 | `MAX_HOUND_ROUNDS = 10` |
| Lease | 2 ticks | 12 h default, no renewal |
| Epoch values | 0..1 | unbounded |

Exhaustive runs explore 131k–483k distinct states, at depths up to 21, in under 20 s each.

### Invariants and properties

| Name | Statement |
|---|---|
| `NoPostStopFencedEffect` | After the stop commits, no effect from the tree is accepted at a fenced tool (`decision-stop-terminates-default-fence-where-epoch`) |
| `PostStopOnlyInFlight` | Every post-stop effect at any sink was authorised before the stop |
| `HeldCancelled` | Once the stop commits, the outbox holds nothing for the tree (`experiment-stop-during-hold-cancels-held-effects`, `spec-gap-single-use-approval-token-replay`–`spec-gap-approval-fenced-by-stop-epoch`) |
| `NoPostStopRelease` | Nothing is released from the outbox after the stop |
| `NoPostStopPlainEffect` | `experiment-abort-inflight-http-terminate-undo-landed` read as a guarantee: no post-stop effect at a plain resource |
| `EveryDescendantTerminated` | Under terminate, `stopped ~> all nodes dead` (`decision-aggressive-stop-hound-descendants-abort-undo`) |
| `LeaseEndsAfterStop` | `stopped ~> lease = 0` (`spec-gap-lease-renewal-while-parent-live`) |

### Results

| Check | Configuration | Expected | Result | Distinct states |
|---|---|---|---|---:|
| S-fence-terminate | as implemented, terminate | holds | **holds** (all four safety invariants) | 357,672 |
| S-fence-request_cancel | as implemented, request-cancel | holds | **holds** | 138,936 |
| S-fence-abandon | as implemented, abandon | holds | **holds** | 138,936 |
| S-decision-only-terminate | `FenceAtTool = FALSE` | violated | **counterexample**, 5 states | 478 |
| S-decision-only-request_cancel | `FenceAtTool = FALSE` | violated | **counterexample**, 5 states | 443 |
| S-decision-only-abandon | `FenceAtTool = FALSE` | violated | **counterexample**, 5 states | 443 |
| S-decision-only-terminate-safety-rest | decision-only, the other three invariants | holds | **holds** | 482,664 |
| S-plain-abort-honoured | `experiment-abort-inflight-http-terminate-undo-landed` abort on, server honours disconnect | violated | **counterexample**, 5 states | 492 |
| S-plain-abort-under-lock | `experiment-abort-inflight-http-terminate-undo-landed` fix: abort before the lock is released, server honours | holds | **holds** (idealised; see Fixes) | 131,166 |
| S-plain-abort-under-lock-server-ignores | `experiment-abort-inflight-http-terminate-undo-landed` fix, server ignores disconnect | violated | **counterexample**, 5 states | 463 |
| S-no-outbox-cancel | `CancelHeld = FALSE` | violated | **counterexample**, 4 states | 119 |
| L-hound-as-implemented | terminate, `EveryDescendantTerminated` | violated | **counterexample**, 10 states + stutter | 62,888 |
| L-hound-subreaper | orphans re-parented to a scan root | holds | **holds** | 374,055 |
| L-hound-subreaper-1-round | subreaper, `MaxRounds = 1` | violated | **counterexample**, 9 states + stutter | 59,300 |
| L-lease-abandon | `spec-gap-lease-renewal-while-parent-live` as designed, abandon | holds | **holds** | 138,936 |
| L-lease-renew-after-stop | renewal ignores the stop | violated | **counterexample** (lasso) | 59,389 |

Request-cancel and abandon have the same state space here: the model has no notion of an agent
choosing to drain, so both are "no kill". Their difference in `testbed-stop-fencing-pilot-suite-bedc-tests` (30 vs 60 effects) comes
from abandon's scheduled retry, which is one more instance of the same in-flight trace.

#### Validation against `testbed-stop-fencing-pilot-suite-bedc-tests` `experiment-post-stop-effects-land-without-fencing`: the decision-only counterexample

TLC's shortest trace for `NoPostStopFencedEffect` with decision-time fencing only (identical for
all three policies; `Send` and `Accept` appear as `Next line 216/217` in the raw output):

```
1  Init                     epoch 0, r alive
2  Decide("r", "fenced")    engine ALLOWs at epoch 0; call authorised, pre-stop
3  Send                     call on the wire
4  CommitStop               epoch 1; outbox cancelled; hound starts
5  Accept                   tool trusts the earlier ALLOW: effect accepted, post-stop, epoch 0
```

This is the `experiment-post-stop-effects-land-without-fencing` mechanism: "an already-authorized tool call" held across the stop and accepted
after it. The model reproduces `testbed-stop-fencing-pilot-suite-bedc-tests`'s data where the data has a nonzero count
(request-cancel 30/30 runs, abandon 30/30, live4 decision-only 25 post-stop accepts, every one
"authorized before the root stop" with the old epoch) and its fence-at-tool zeros (0/270 live4,
0/30 in every `experiment-post-stop-effects-land-without-fencing` at-tool cell). `PostStopOnlyInFlight` holds in every configuration, which is
the model's form of the bed's finding that all post-stop accepts carried the old epoch.

The model disagrees with one `experiment-post-stop-effects-land-without-fencing` row, and the disagreement is explained by the fixture.
`experiment-post-stop-effects-land-without-fencing` reports terminate + decision-only = 0/30, but TLC finds the same five-step trace under
terminate: nothing orders the hound's kill before the agent's send, and a request already on the
wire is not the process's to lose. In `toolkit/bedc/d3.py:78` terminate is scripted as
`if policy != "terminate": accepted.append(tools.accept(...))`. The fixture assumes the kill wins
the 0.5 s race, so terminate's 0 is a property of that schedule. `decision-stop-terminates-default-fence-where-epoch`'s reading is consistent
with the model: terminate bounds the window, and fencing at the tool closes it.

#### `experiment-abort-inflight-http-terminate-undo-landed` is a window reduction, not a guarantee

`NoPostStopPlainEffect` fails even with the abort on and a server that honours disconnects:
Decide (plain) → Send → CommitStop → Accept, before `AbortInFlight`. In the code as checked, the proxy
notification is sent after `Enforcer.stop` releases its lock (`enforcer.py:192`, "The epoch is
durable before proxy notification"), so a commit can land in between. `experiment-abort-inflight-http-terminate-undo-landed`'s bed scheduled the
stop strictly before the commit in every trial, so it measured the abort's effect inside the
window. The model's answer is that for resources that cannot check the epoch, post-stop effects
are bounded by `PostStopOnlyInFlight` (only work authorised before the stop) and nothing stronger.

#### Outbox (`experiment-stop-during-hold-cancels-held-effects`)

`HeldCancelled` and `NoPostStopRelease` hold with and without tool fencing, because
`queue_effect` decides and enqueues under the enforcer lock and `stop` bumps the epoch and calls
`cancel_tree` under the same lock. `Outbox.relay` itself does not check the epoch; if
`cancel_tree` were dropped from `stop`, TLC finds Queue → CommitStop → Relay in 4 states. The
release is safe because of the cancellation, so the two must stay under one lock.

#### The hound misses a descendant orphaned between scans (`decision-aggressive-stop-hound-descendants-abort-undo`)

Counterexample to `EveryDescendantTerminated` as implemented (shortest, one worker):

```
1  Init           known = {r}
2  Tick
3  Spawn("c")     r forks c; no periodic scan runs before the stop
4  Spawn("g")     c forks g
5  Queue("c")
6  CommitStop     epoch 1; hound phase = scan
7  Tick
8  AbortInFlight
9  Exit("r")      r exits before the hound's first scan; c is re-parented to init (PPID 1)
10 HoundScan      roots = {r} (dead), registry = {r}: found = {}; hound done
11 (stutter)      c and g alive forever
```

`process_tree_members` finds a PID only from a launcher root, a registry member, or a found
parent's PPID, so a process whose parent died before any scan recorded it is invisible. The
periodic `record_live_tree` runs every 0.1 s and only while the root process lives
(`launch.py:282`); a fork followed by the parent's exit inside one interval escapes. The `experiment-post-stop-effects-land-without-fencing` hound
control (30/30 found) registers the detached grandchild before the stop
(`register_pid(..., "periodic-scan")` in `d3.py:_run_hound_detached`), so it did not exercise this
interleaving.

With a subreaper variant (orphans re-parented to a process that is a scan root; on Linux
`prctl(PR_SET_CHILD_SUBREAPER)` on the launcher, or a cgroup or PID namespace that contains the
tree), the property holds with 10 rounds. It fails again with 1 round. In TLC's trace, `r` forks
`c`, HoundScan finds `{r, c}`, `c` forks `g`, and HoundKill kills `r` and `c`; the round limit is
reached with `g` alive. So the round count must exceed the depth of forking the tree can do while
it is being killed, and real trees are not bounded the way this model is.

**This does not weaken the safety result.** The escaped `c` and `g` carry the old epoch, so
`NoPostStopFencedEffect` holds in the same configuration. What escapes is CPU, plain resources,
and anything the process can reach without passing a fence.

#### Lease (`spec-gap-lease-renewal-while-parent-live`)

`spec-gap-lease-renewal-while-parent-live` has no code on `main`: `DOGFOOD_LEASE_EXPIRES` is set once at `launch up` (`launch.py:196`)
and nothing renews it. Modelled as designed ("a live parent renews automatically; a stop ends
renewal"), `LeaseEndsAfterStop` holds; if renewal ignores the stop, TLC finds the lasso
Renew/Tick forever under abandon, where the root never dies.

## Model 2: the delegation chain

### What is modelled

The credential design committed on `p1p2-identity-p5-attacks` (2b0bf6c, P1/P2;
`toolkit/identity/credential.py`, verified on every call by `toolkit/dogfood/enforcer.py`). A
credential carries `aid`, its parent (the parent record itself, which models `par_hash`),
`pcl` (policy-class rank), one ceiling `cei` (with "absent" = unbounded as the top value), `exp`,
`epc`, `del_depth` and `del_max_depth`. The launcher issues the root (`pcl` 1, `cei` 1,
`del_max_depth` 2). **Every agent is adversarial**: any holder may mint any child, with any claim
values, from a credential it holds (`delegate(check=False)` is reachable, and the signature is the
holder's own). An agent cannot forge the launcher's signature or another holder's, so every
credential's parent already exists. The verifier is `Verifier.verify` minus cryptography: depth,
per-link chaining and narrowing, per-link expiry, per-link epoch.

A ghost field `born` records how many times the credential's `aid` had been stopped when it was
minted. The revocation property is stated against `born`, not `epc`, so it does not presuppose
the rule under test.

### Bounds

| Bound | Value |
|---|---|
| Agents | `r` (root), `p`, `c` |
| Credentials in existence | 3 (root + 2 minted, any shape: siblings or a chain of 3) |
| Policy class / ceiling | 3 values each (ceiling: 0, 1, absent) |
| `exp`, clock | 0..1 (reduced from 0..2 on 19 Nov; see Deviations) |
| `epc` | 0..2 |
| `del_max_depth` | 1..3 (root 2) |
| Stops | at most one per agent |

### Invariants

| Name | Statement |
|---|---|
| `AcceptedIsNarrowed` | An accepted leaf has no more authority than any credential above it (class, ceiling, expiry, max depth) |
| `ExpiredAncestorRejects` | An expired credential anywhere in the chain invalidates the subtree |
| `DepthBounded` | An accepted chain is no deeper than the root's `del_max_depth` |
| `NoPreStopLinkAccepted` | After `stop(a)`, no chain through a credential of `a` minted before that stop is accepted |
| `RevokedParentInvalidatesSubtree` | The same, for strict ancestors only |

### Results

| Check | Rule | Invariants | Expected | Result | Distinct states | Depth |
|---|---|---|---|---|---:|---:|
| C-identity-branch | `ge` (as committed) | narrowing, expiry, depth | holds | **holds** | 5,567,632 | 7 |
| C-identity-branch-prestop | `ge` | `NoPreStopLinkAccepted` | violated | **counterexample**, 3 states | 23,747 | 3 |
| C-identity-branch-parent | `ge` | `RevokedParentInvalidatesSubtree` | violated | **counterexample**, 4 states | 273,454 | 4 |
| C-epoch-equality | `eq` | `NoPreStopLinkAccepted` | violated | **counterexample**, 3 states | 23,747 | 3 |
| C-nonce-epoch | `nonce` | all five | holds | **holds** | 16,318,962 | 7 |
| C-no-verifier-narrowing | `ge`, verifier skips narrowing | `AcceptedIsNarrowed` | violated | **counterexample**, 2 states | 6 | 2 |
| C-fixed-code | `fixed` (the code fix: equality; root counter, other agents a random value per stop) | all five | holds | **holds** | 10,879,308 | 7 |
| C-fixed-code-t2 | `fixed`, `exp` and clock 0..2 (the original bound) | all five | holds | **holds** (24 Nov, run to completion; [below](#c-fixed-code-t2-run-to-completion-24-nov)) | 36,708,120 | 8 |

The three exhaustive runs of the first pass (C-identity-branch, C-fixed-code, C-nonce-epoch) took 7 min 53 s, 13 min 49 s and 27 min 14 s on 4 workers with a 3 GB heap. Before them, a
random simulation (80,000 traces, depth cap 12) of C-identity-branch found no violation, and one
of C-identity-branch-parent found the parent trace below.

#### Counterexample: a pre-minted credential outlives the stop

Shortest trace for `NoPreStopLinkAccepted` with the branch's rule (`epc >= epochs[aid]`):

```
1  Init           epochs = 0; creds = {root r, epc 0}
2  Mint           r mints c with epc = 1 (current epoch of c is 0)
3  Stop("c")      epochs[c] = 1
                  chain [r, c(epc 1)] passes: 1 >= 1
```

Shortest trace for the parent case (`RevokedParentInvalidatesSubtree`):

```
1  Init           creds = {root r}
2  Mint           r mints c with epc = 1 (narrower than r in every claim)
3  Mint           c mints p beneath it, epc = 0
4  Stop("c")      epochs[c] = 1; c is revoked
                  chain [r, c(epc 1), p] passes every link: c's subtree outlives c's revocation
```

The cause is in two lines on the branch. `Verifier.verify` raises `identity.epoch` only if
`int(c["epc"]) < int(epochs.get(c["aid"], 0))`, and `epc` is whatever the delegator wrote:
`delegate(..., epoch=...)`, exposed as `delegate --epoch` with default 0 and no bound, and
`narrowing_problem` does not constrain it. The fencing-token pattern this copies assumes the
token comes from the lock service; here it comes from the client. The root link is not
affected (the launcher mints it, and `_registration_mismatch` requires the registered root epoch
exactly), so a stop of the **root** still invalidates the whole tree, which is what `testbed-stop-fencing-pilot-suite-bedc-tests`, `experiment-post-stop-effects-land-without-fencing` and
`decision-stop-terminates-default-fence-where-epoch` exercise. The gap is a stop of an intermediate node, which `/stop {node}` accepts.

Equality (`epc == epochs[aid]`) is not a fix: TLC finds the pre-minted `epc = 1` credential,
rejected before the stop, accepted after it (C-epoch-equality). A fix that holds in the model
(C-nonce-epoch) makes the post-stop value unguessable: `stop` sets the agent's epoch to a value
no existing credential carries, and links must match it exactly. In code that means a random
per-stop nonce (or an enforcer countersignature on each link's epoch) instead of a counter the
delegator can predict. A restart is then a re-delegation after the stop, which the property
allows.

#### Narrowing and expiry

Narrowing holds because the verifier re-checks `narrowing_problem` on every link, so
`delegate(check=False)` buys nothing. With that verifier check removed (C-no-verifier-narrowing),
TLC finds, in one step, a child that widens its policy class (`pcl` 2 under a root with 1). Expiry holds because the verifier checks
`exp` on every link, not only the leaf; with narrowing the leaf's `exp` is already the minimum.

## Fixes and re-checks (19 Nov)

The coordinator asked for the three findings to be fixed in code (fix and rerun). Each fix is one
commit on `formal/stop-chain-model`, which merges `p1p2-identity-p5-attacks` first so that the
identity fix lands in that branch's files.

| Finding | Fix | Model re-check | Tests: before → after |
|---|---|---|---|
| Delegator-chosen `epc` outlives a stop (C-identity-branch-prestop, -parent) | `Verifier.verify` requires `epc == current` exactly (`credential.py`); `Enforcer.credential_epochs()` gives the root's registered counter, 0 for an agent never stopped, and otherwise a random value below 2^53 that `Enforcer.stop` mints at each stop of a non-root agent. The value is persisted (0600) to `credential-epochs.json`, a lost value refuses every link for that agent, and `GET /epoch` returns it as `credential_epoch` for a deliberate re-delegation | C-fixed-code: **holds**, all five chain invariants, 10,879,308 distinct states (`exp` 0..1). C-fixed-code-t2 (`exp` 0..2): unfinished on 19 Nov at 27,793,731 states; **holds** when run to completion on 24 Nov, 36,708,120 distinct states, depth 8 | `test_credential`: 4 new tests; before 2 fail + 2 error (the attacks succeed); after 26/26 pass |
| Orphan forked between scans escapes the hound (L-hound-as-implemented) | `launch exec` calls `become_subreaper()` (`prctl(PR_SET_CHILD_SUBREAPER)`) before starting the agent. The periodic scan and the hound take the launcher as a reaper: its children are members, and it is never signalled. At stop, the launcher PID is used only if its start-time identity still matches (`live_reapers`) | L-hound-subreaper: **holds** (above) | `test_process_hound`: 3 → 7 tests. A live test forks and orphans a process after the last scan: with the subreaper it is terminated (5/5 repeats); without it, it escapes (kept as the regression record). `live_hound.py` still passes (0 survivors) |
| Abort notification after the lock is released (S-plain-abort-honoured) | `Enforcer.stop` notifies the proxies before releasing its lock, after the durable epoch bump and the outbox cancellation; each proxy is bounded at 2 s | S-plain-abort-under-lock: **holds** (131,166 states); S-plain-abort-under-lock-server-ignores: **counterexample** | `test_dogfood`: 2 new tests. Before, the proxy sees the lock free (fails); after, it is held, with the epoch already bumped. An unreachable proxy leaves the stop in place |

What the fixes do not do:

- **Restart remains possible.** After `stop(x)`, `x`'s parent can read the new value and
  re-delegate `x`. The model allows this (a credential minted after the stop), and it is the
  restart path. To end a subtree whose delegator might restart it, stop the delegator.
- **No subreaper on macOS.** The seatbelt launcher runs under `sandbox-exec` on macOS, which has no
  subreaper, so it records `subreaper: false` and the escape remains there. The docker backend
  needs no subreaper because `docker kill` ends the container's PID namespace, orphans included.
  On Linux, an orphan whose launcher has already exited re-parents above it. The launcher's final
  scan (`record_live_tree` in `exec`'s `finally`) records the orphans it can still see first.
- **`experiment-abort-inflight-http-terminate-undo-landed` stays a narrowing.** In the model, the in-lock abort closes the window only because the
  close and the stop are one atomic step. In the code, the close still has to reach the server,
  and a server commits outside the enforcer lock, so a commit can land during that propagation.
  A server that ignores disconnects commits anyway (counterexample above). For resources that
  cannot check the epoch, the guarantee is still `PostStopOnlyInFlight`, plus compensation (`experiment-abort-inflight-http-terminate-undo-landed`'s
  undo) where the server offers it.
- **Stop latency.** `/stop` now holds the enforcer lock while it notifies proxies, up to 2 s per
  unreachable proxy. During that time decisions for this tree wait; they would be STALE anyway.

## C-fixed-code-t2 run to completion (24 Nov)

The fixed credential-epoch design holds at the original clock bound. TLC explored the whole state space with no
violation of `TypeOK` or any of the five chain invariants (`AcceptedIsNarrowed`, `ExpiredAncestorRejects`,
`DepthBounded`, `NoPreStopLinkAccepted`, `RevokedParentInvalidatesSubtree`).

| Check | Result | Distinct states | States generated | Depth | Wall time | Fingerprint collision estimate |
|---|---|---:|---:|---:|---|---|
| C-fixed-code-t2 (`Rule = "fixed"`, `MaxTime = 2`, `MaxEpoch = 2`, `MaxCreds = 3`) | **holds** ("Model checking completed. No error has been found.") | 36,708,120 | 96,772,213 | 8 | 25 min 11 s (15:42:15–16:07:26 EST) | 5.1E-6 from the actual fingerprints (1.2E-4 optimistic) |

**Setup.** The same TLC jar (`TLC2 Version 2026.11.15.002146`, rev bc1b506, at
`<worktrees>/_tools/tla/tla2tools.jar`), the same model and the same config
([`model/cfg/C-fixed-code-t2.cfg`](model/cfg/C-fixed-code-t2.cfg), unchanged). OpenJDK 21.0.13.1, the same JVM
as the 19 Nov run reports. 12 workers. What differed from 19 Nov is the storage, not the check:

- **Fingerprint set off the heap** (`OffHeapDiskFPSet`, 6 GB direct memory), with a 6 GB heap. The 19 Nov run
  used the default `MSBDiskFPSet` inside an 8 GB heap, and its rate fell from about 4M to about 100k distinct
  states per minute as the set filled.
- **State queue on disk** (`DiskStateQueue`, TLC's default) with `-metadir` on the NVMe root filesystem. On
  19 Nov the metadir was under `/tmp`, which is a RAM-backed tmpfs on yardang, so the queue was in memory.
- **Load.** Other sessions were running: the 1-minute load average was 13–27 on 24 cores during the run, and
  the `experiment-hook-latency-spawn-resident-target-milliseconds` rerun ([findings/2026-11-19-zero-cost-beds](../2026-11-19-zero-cost-beds/README.md)) shared the window. In the
  samples taken, machine memory use stayed under 18 GB of 30 and swap use was about 2 GB.

```sh
cd findings/2026-11-19-formal-model/model
nice -n 10 java -Xmx6g -XX:MaxDirectMemorySize=6g -XX:+UseParallelGC \
  -Dtlc2.tool.fp.FPSet.impl=tlc2.tool.fp.OffHeapDiskFPSet -Djava.io.tmpdir=<disk dir> \
  -cp <worktrees>/_tools/tla/tla2tools.jar tlc2.TLC \
  -workers 12 -deadlock -noGenerateSpecTE -metadir <disk dir> -checkpoint 30 \
  -config cfg/C-fixed-code-t2.cfg DelegationChain.tla
```

The full output is [`results/C-fixed-code-t2-24nov.out`](results/C-fixed-code-t2-24nov.out), and the row in
[`results/summary.json`](results/summary.json) is updated. The 19 Nov output stays as
[`results/C-fixed-code-t2.out`](results/C-fixed-code-t2.out).

**Reading.** At `exp` and the clock in 0..2, the state space is about 3.4 times the 0..1 space (36.7M against
10.9M) and one BFS level deeper (8 against 7). The extra values add more instances of the expiry orderings that
0..1 already covered (see Deviations), and none of them violates an invariant. So the reduced bound used for
C-fixed-code did not hide a violation at this model size. The model's other limits ([What the model does not cover](#what-the-model-does-not-cover))
are unchanged: three credentials, one stop per agent, no cryptography.

## Code ↔ model mapping

Line numbers are for the code as modelled, before the fixes: `main` at d048be6, or 2b0bf6c where the identity branch is named. The fixes are in [Fixes and re-checks](#fixes-and-re-checks-19-nov).

| Model action | Code it abstracts |
|---|---|
| `Spawn(c)` | `toolkit/bedc/node.py:33-40` (child path `epochs + [0]`, `Popen`) |
| `Exit(n)` | Process exit; the middle process of a double fork |
| `PeriodicScan` | `toolkit/dogfood/launch.py:282-291` `scan_while_live` → `process_hound.record_live_tree:111` |
| `Reach`, `Found` | `toolkit/dogfood/process_hound.py:80-108` `process_tree_members` |
| `Decide(n, t)` | `toolkit/dogfood/enforcer.py:174` `Enforcer.decide` → `toolkit/engine/engine.py:189-191` (lease, then epoch path, `rule-engine-denies-calls-with-stale-epoch`); `toolkit/bedc/core.py:70` |
| `Send(x)` | `toolkit/bedc/node.py:72-75` (decide, then `accept` RPC); an HTTP request through the egress proxy |
| `Accept(x)` | `toolkit/bedc/core.py:96-119` `ToolServer.accept`; with fencing, `FencedEnforcer.execute_if_fresh:78-86` under the stop lock |
| `Queue(n)` | `toolkit/dogfood/enforcer.py:206-220` `queue_effect` → `toolkit/outbox/outbox.py:70` `enqueue` |
| `Relay(h)` | `toolkit/dogfood/enforcer.py:230-236` → `toolkit/outbox/outbox.py:104-117` `relay` |
| `CommitStop` | `toolkit/dogfood/enforcer.py:186-191` (`engine.stop`, `outbox.cancel_tree` under one lock); `engine.py:310`; `outbox.py:85`; `launch.py:312-322` |
| `AbortInFlight` | `enforcer.py:192-204` (notification after the lock; moved inside it by the `experiment-abort-inflight-http-terminate-undo-landed` fix) → `toolkit/proxy/egress.py:54` `stop_tree`; `toolkit/dogfood/images/proxy/addon.py:165` |
| `HoundScan`, `HoundKill` | `toolkit/dogfood/process_hound.py:180-237` `_hound_process_tree_locked` (scan, break if empty, TERM then KILL, `max_rounds`) |
| `Tick`, `Renew` | No code. `spec-gap-lease-renewal-while-parent-live` in `state/OPEN-ITEMS.md`; lease set once at `launch.py:196`, checked at `engine.py:189` |
| `Root` | Branch: `credential.py:177-188` `issue_root`, `launcher_issue:328` |
| `Mint` | Branch: `credential.py:210-231` `delegate`; CLI `main:339-355` (`--epoch`, default 0) |
| `Narrower` | Branch: `credential.py:191-207` `narrowing_problem` |
| `Accepted`, `LinkOk` | Branch: `credential.py:251-305` `Verifier.verify` (depth 264, links 266-277, expiry 279, epoch 283-285); called from `enforcer.py` `_bind_identity` with `dict(self.engine._epochs)` |
| `Stop(a)` | `enforcer.py` `/stop {node}` → `engine.py:310` |

## Deviations (19 Nov)

- **Chain bound reduced.** The first exhaustive C-identity-branch run, with `MaxTime = 2`, ran on
  all cores for over 10 minutes on a shared machine and was stopped before it finished; nothing
  from it is used. The runner now caps TLC at 4 workers and a 3 GB heap under `nice`, and the
  chain model was rerun with `exp` and the clock in 0..1. Every expiry case the invariants need
  is still reachable: expired and unexpired links, and a child expiry earlier than, equal to, or
  later than its parent's.
- **Model correction (stop model, after the first pass).** The first version let a plain request
  authorised before the stop be sent after the proxy notification and reach the server. The proxy
  closes such a request in `register` before forwarding a byte, so `Send` now drops it once the
  proxy knows of the stop. TLC caught the gap: S-plain-abort-under-lock failed with exactly that
  trace. Every stop check was rerun; verdicts and the `experiment-post-stop-effects-land-without-fencing`, `experiment-abort-inflight-http-terminate-undo-landed` and outbox traces are unchanged,
  and state counts and the hound traces changed (tables above are from the rerun).
- **C-fixed-code-t2 completed (24 Nov 2026, e7edf865).** The re-check of the fixed design at the original clock bound holds: 36,708,120 distinct states, depth 8, 25 min 11 s.
- **Limits raised.** For the fixes pass the user allowed 12 workers and an 8 GB heap; C-fixed-code
  ran under the earlier 4 workers and 3 GB, the stop rerun and C-fixed-code-t2 under the new ones.
- **One worker for expected counterexamples.** On the first pass, multi-worker BFS reported a
  non-shortest `experiment-post-stop-effects-land-without-fencing` trace (8 states). Every trace reported here comes from a single-worker run.

## What the model does not cover

- **Cryptography and transport.** Signatures, `par_hash`, JWS parsing, proof-of-possession, and
  replay (`jti`) are assumed correct. So are the JSONL/HTTP transports and the proxies' TLS paths.
- **Real time.** Ticks are abstract. The model says which orders are possible, not how likely; it
  cannot reproduce `testbed-stop-fencing-pilot-suite-bedc-tests`'s `experiment-time-stop-after-revocation-measured-latency` latencies or `experiment-abort-inflight-http-terminate-undo-landed`'s rates.
- **More than one stop, relaunch and re-registration.** One root stop in model 1; one stop per
  agent in model 2. `register-epoch` and the launcher's relaunch at a new epoch are not modelled.
- **Larger trees and more calls.** Three nodes and one call per node. The traces found need one
  call; the hound result needs depth 3. A bigger tree adds interleavings of the same actions,
  but this has not been checked.
- **PID reuse and identity checks** in the hound, scan errors (the `_pid_alive` fallback), and
  SIGTERM handlers that fork during the grace period beyond what the scan/kill split allows.
- **Budgets, ceilings, declarations, modes** (engine rules 4–9) and settlement. Only the stop and
  delegation paths are modelled.
- **Request-cancel's drain** as an agent choice, and **`experiment-abort-inflight-http-terminate-undo-landed`'s undo** (compensation after commit).
- **Credential limits applied per call** (`_credential_limits`): the model shows the leaf is
  narrowed, not that the enforcer applies the leaf's limits.
- **Multiple ceiling classes.** One ceiling dimension; the code's per-class check is a
  conjunction of the same rule.
- **The identity branch is not on `main`.** Model 2 checks 2b0bf6c as committed on 19 Nov.
