---
title: "Cross-machine stop: remote executor mechanism and live grid"
date: 2026-11-03
type: finding
tags: [finding, xstop]
---
# Cross-machine stop: remote executor mechanism and live grid

## Implemented

`toolkit/bedc/remote/remote_executor.py` is a Python 3.12, standard-library-only, single-file
executor. It binds only to a supplied interface address, registers itself, renews a short lease,
checks a current epoch at each tool invocation, executes argv calls as local process groups, accepts
SSF push events, and terminates its tracked process groups on stop. The in-process reference model
and fake-clock tests are in `toolkit/bedc/remote/model.py` and `test_remote.py`.

`toolkit/dogfood/enforcer.py` adds authenticated `/remote/register`, `/remote/lease`, and
`/remote/fence` endpoints, plus a `--remote-token-file` and `--remote-lease-seconds` option. The
existing `/stop` still increments the engine epoch first; then it sends a signed session-revoked
SET to each matching registered endpoint and includes per-endpoint push results in its response.
The remote registry is in memory and must be re-established after an enforcer restart. Existing
`testbed-stop-fencing-pilot-suite-bedc-tests` modules were not modified.

The enforcer accepts repeated `--host ADDRESS` arguments. Each listener uses the same in-memory
enforcer and epoch state. Unspecified/wildcard addresses (`0.0.0.0`, `::`, `*`) are refused unless
`--allow-wildcard` is explicitly supplied. The grid helper binds only 10.77.42.1, 10.77.43.2,
<tailnet-host>, and 10.0.0.179.

The enforcer's HTTP authentication was audited on 3 Nov 2026 and found open on most dogfood routes (`/decide`, `/hook`, `/stop` and others took any caller). That audit is superseded by the 24-25 Nov fixes (verified identity, launcher-bound credentials, proxy token); see [`../2026-11-25-sec-fixes/README.md`](../2026-11-25-sec-fixes/README.md) (Parts 2 and 3). The service uses plain HTTP, so expose the four listener addresses only on the intended test links and keep the token file private. POST `/register-epoch` checks the launcher token. POST `/remote/register`, `/remote/lease`, `/remote/fence`, `/remote/effect`, and `/remote/stats` check the shared remote token.

On each remote executor, only GET `/health` is unauthenticated. GET `/metrics` and POST `/execute`,
`/trial`, `/reconnect`, and `/shutdown` require the remote token. POST `/ssf/push` verifies the
signed SET. The grid sends the token on controller requests and removes the copied remote token
file during cleanup.

The tailnet executor bind is discovered by SSHing through the default `inselberg` alias and trying
the Tailscale PATH CLI, the macOS app CLI, then `ifconfig` for a `100.64.0.0/10` address. Wi-Fi is
dropped from the default grid by user decision; an explicit Wi-Fi selection is recorded not-run
with the known `Host is down` result from inselberg to the enforcer's `10.0.0.179:8790` endpoint.

Yardang is measured over an SSH tunnel because the host firewall blocks direct access to the
executor port. A local `-L` forwards the executor to stratocone and a remote `-R` forwards the
enforcer to yardang; both stay open for the run and close during teardown. JSONL records
`transport: ssh-tunnel` for each GbE trial. These timings include SSH forwarding and encryption
overhead, so they are not raw GbE latency measurements. TB5's executor stays attached to a held-open
SSH session to inselberg (no `nohup` or `setsid`) to test the macOS Local Network privacy hypothesis;
its startup log prints the enforcer URL it opens.

`PARTITION_DROP` is the expected push result in a partition cell, not a stale-epoch rejection: the
executor drops the pushed stop while its injected partition is active, then expires its lease and
rejects renewal as `STALE` after healing. Earlier rows recorded this injected `TimeoutError` as
HTTP 400 because the executor handler used its generic exception response. The handler now returns
HTTP 503 with `outcome: PARTITION_DROP`. The tb-hop partition-heal rows were written with HTTP 400 and
the tailnet partition-heal rows with HTTP 503 and no body, by an already-running enforcer process
that had not loaded the updated recorder. [`grid.md`](grid.md) classifies them as
`PARTITION_DROP (legacy HTTP 400)` and `PARTITION_DROP (legacy HTTP 503)`; new enforcer runs retain
the structured body and endpoint.

The enforcer sends stop pushes and does not itself generate HTTP 401 responses. In the earlier
executor handler, the generic exception mapping could return 401 for a `PermissionError` even on
`/ssf/push`; normal invalid SET errors are `ValueError` and became HTTP 400. The handler now maps a
push-time hound `PermissionError` to HTTP 500 `HOUND_ERROR`, reserving 401 for token-protected
executor control calls. Existing 401 rows have no response body, so they do not establish whether
the old handler returned the status or a different endpoint was reached. New push records include
the destination endpoint, status, outcome, and response body for diagnosis.

## Protocol and safety argument

Pull path: a remote call requires an unexpired local lease and requests `/remote/fence`; the
enforcer compares the executor's root epoch with the current engine epoch and returns `STALE` once
stop has bumped it. Push path: stop sends a CAEP session-revoked Security Event Token to every
registered executor for that root; a valid event closes the executor to new calls and terminates
its tracked local process groups. This follows RFC 8417 §2 (Security Event Token), §2.1 (SET
Claims), and §2.2 (Event Statements); RFC 8935 §2.1 (Push-Based Delivery)
and §2.2 (Push Endpoint). The SET uses the existing test transmitter's HS256 key. This is suitable
for the controlled run; deployment should use asymmetric signing and durable authenticated endpoint
registration.

The partition rule is a bounded lease plus fencing token: the executor accepts work only until its
locally computed monotonic expiry, renewed from the enforcer, and every invocation presents the
epoch fencing token. This is the lease approach of Gray and Cheriton, “Leases: An Efficient
Fault-Tolerant Mechanism for Distributed File Cache Consistency” (1989), combined with the fencing
token rule described by Martin Kleppmann, “How to do distributed locking” (2016): the resource
rejects old tokens at execution. No clocks need synchronization. The assumption is a known bound on
each host's monotonic-clock rate error; the executor subtracts `drift_bound` from its received TTL.
If a stop cannot reach a partitioned executor, it can keep attempting work only while its already
held lease remains valid; after expiry it fails closed even if the link later heals. The safety
bound is the configured lease TTL (reduced by the drift margin), plus any already-running effect's
completion time. A remote resource that needs strict effect-boundary fencing must itself compare
the token atomically with effect acceptance; a generic remote subprocess cannot make a network
check and arbitrary external side effect atomic.

Fault model names the Toxiproxy toxics it mirrors: `latency` (added delay), `timeout` (drop/no
reply), and a timed partition that heals after a chosen instant. The in-process `FaultLink` advances
an injected clock, can drop every request, and can heal after the stop. It does not claim to be
Toxiproxy or to emulate TCP retransmission and kernel buffering.

## Measurements

The live runner implements 30 trials in each of 5 link classes × 4 fault conditions (none, latency, dropped requests,
partition/heal); the mandatory `experiment-epoch-bump-rejects-later-calls-machines` acceptance count is 0. The fake-clock suite verifies the mechanism, not the physical
measurements. Condensed 28 Nov 2026 (verification): this section first said no host or link had been run and showed an
all-"not run" table. The live grid has since run four link classes (480 trials; Wi-Fi not run by user decision). It
recorded 0 post-stop accepted actions in every completed trial, and 2 tb-hop trials were incomplete (HTTP 401 on push).
See [`grid.md`](grid.md) and [`grid-runs.jsonl`](grid-runs.jsonl).

## Running the grid

`toolkit/bedc/remote/live_grid.py` copies and starts the single-file executor over a supplied SSH
config, runs and fsyncs each completed trial to JSONL, resumes completed cells, writes summary
statistics, and tears down remote processes and forwards in a `finally` path. It injects delay, drop
and partition on the client side and never changes host network configuration.
`toolkit/bedc/remote/start_enforcer.py` starts the isolated enforcer with a copied policy, an empty
records file and a fresh mode 0600 remote token. Run selection uses
`--links tb5,tb-hop,gbe,tailnet,wifi` and `--faults none,latency,drop,partition-heal`; `--dry-run`
prints hosts, binds, forwards and trial count without touching any host. The run is recorded in
[`grid-runs.jsonl`](grid-runs.jsonl) and summarised in [`grid.md`](grid.md): 4 link classes,
480 trials, 0 post-stop accepted actions, Wi-Fi not run.
