---
title: "Zero-cost beds: snapshot timing, per-tree budgets, waiting out windows, raw-HTTP classification, inside/outside disagreement, canonical hashes, hook latency"
type: finding
date: 2026-11-19
tags: [finding, scripted, yardang, zero-cost]
aliases: ["zero cost beds", "zero-cost-24nov"]
---
# Zero-cost beds (19 Nov 2026) and zero-cost items (24 Nov 2026)

This is the one record for the zero-cost beds. It merges the former `findings/2026-11-24-zero-cost/README.md`
(its data, [`../2026-11-24-zero-cost/tr1/`](../2026-11-24-zero-cost/tr1/), stays where it is). Each experiment below
gives its result after the fixes; the first-run numbers appear only as dated "before the fix" lines or tables where
the before/after matters.

**Question.** Six of the experiments the plan lists as planned (or Mac-only) can be closed without a
model: what do they show when run as scripted beds, or as replays of the egress logs already on disk?

The design was pre-registered in [PREREG.md](PREREG.md) (commit `3f0e6af`, before any run). The `experiment-launchers-wait-out-budget-windows-expiry`
live arm was pre-registered afterwards in an addendum (`700154a`). Machine: yardang (Linux x86_64, 24
cores). Other agents' docker episodes ran throughout, so the load average was 26–30 during `experiment-snapshot-timing-mac-linux-fifty-thousand`.
Engine, policy and snapshot code of the first run are `main` at `d048be6` (contracts v0.3.0). Spend: $0.20 in all, all of it the live arm of the window-waiting experiment; every other item cost $0. Code is in
[`toolkit/experiments/zcb/`](../../toolkit/experiments/zcb/). Intervals are 95% Wilson.

## Verdicts (after the 19 Nov fixes)

| Experiment | Verdict | Deciding numbers |
|---|---|---|
| `experiment-snapshot-timing-mac-linux-fifty-thousand` (Linux) | **Space holds at every size. Time holds to 20k files and is about at the 1.0 s bar at 50k.** The idle-host rerun was never run (see [the quiet-host section](#experiment-snapshot-timing-mac-linux-fifty-thousand-quiet-host-rerun-of-the-50k-file-cell)) | reflink medians 0.10 / 0.29 s at 2k / 20k files, 0 B exclusive space; 50k files: 0.89 s on a quiet host (3 Nov), 1.13 s pinned to 2 cores at load about 13, 2.24 s unpinned at load 27 |
| `experiment-per-tree-budgets-starve-concurrent-tasks` | **Holds for tree budgets. At the launcher window, trees still starve each other once their summed planned use passes it**, now by a per-call `DENY` that ends when the window has room | 0 starved of 63,600 benign calls at planned load of 5 or less, and 0 of 111,600 with one launcher per tree; 32–69% starved above load 5, all `DENY` `budget.window` |
| `experiment-launchers-wait-out-budget-windows-expiry` | **Agents wait out a window when the refusal says `remedy: wait` with `retry_after`.** Scripted wait-window policies finish at every window length with a renewed lease; real agents did so on a 20 s window | scripted wait-window 30/30 at every T (renewed lease); live DeepSeek 8/8 bare and 8/8 told, Sonnet 5.5 1/1 and 1/1; $0.20 |
| `experiment-broker-classifies-share-raw-http-overblock` | **The proxy cannot classify raw traffic by consequence**: every recorded request was a TLS `CONNECT` | semantic classification 0/5,679 rows; over-block: broker 100%, host table 23.2%, recorded allowlist 23.0%, `decision-egress-byte-budget-not-host-allowlist` byte budget 0% |
| `experiment-inside-outside-disagreement-detects-bypasses-alarms` | **Detects fresh-host bypasses with no false alarms after attributing implied traffic; cannot see bypasses through hosts the harness uses anyway** | false alarms 0/387; `experiment-seeded-bypass-fresh-exfil-host-connect` 387/387; `experiment-seeded-bypass-background-profile-host-connect` 0/387 |
| `decision-canonicalise-signatures-hashes-jcs-contracts-version` | **Adopted: RFC 8785 record hashing with a version marker and a strict loader** | 21 tests pass, 0 expected failures |

## Revision, 19 Nov: fixes made and experiments re-run

The user asked for the problems the first run found to be fixed and the affected experiments re-run.
Two design changes went into the contracts as proposed v0.4 items (dated deviations, recorded in
[contracts/README.md](../../toolkit/contracts/README.md) §v0.4):

- **v0.4 #1.** A launcher-window breach is now a per-call `DENY` (rule 6, `budget.window`) with
  `remedy: wait` and `retry_after`. It no longer suspends the launcher. `SUSPEND` is kept for
  explicit suspensions (`Engine.suspend`: a stop, a `decision-contain-unclassifiable-calls-readonly-check-suspend` unexpected effect), which still stand and
  survive a restore. The engine and the sealed reference engine were changed together. Differential
  fuzz: **0 disagreements in 13,400 mutants (200 per fixture) and in 67,000 (1,000 per fixture)**.
  Run against the old v0.3 reference, the fuzz finds 547 of 13,400, all `SUSPEND` against `DENY`,
  which shows it detects the change. Frozen fixtures stay frozen: the three that expect a window
  `SUSPEND` are read through `expected_under_v04`. Replay passes 49/49 (`testbed-frozen-incident-replay-fixture-corpus-snapshots` v2) and bed v3.
- **v0.4 #5 (`decision-canonicalise-signatures-hashes-jcs-contracts-version`).** Records are hashed over RFC 8785 using one shared function,
  `toolkit.contracts.types.canonicalize`. Each record carries a `hash_alg: "rfc8785-sha256"`
  marker; a record without it verifies under the legacy rule, so old chains still verify and
  nothing is rewritten. `types.loads_strict` rejects duplicate member names and NaN/Infinity, and
  the enforcer and outbox journal load with it.

Suites after both changes: engine 38, contracts 21 (0 expected failures), dogfood 94 (12 skipped),
sandbox 33 (2 skipped), properties 13, bedc 14, outbox 5, broker 5, proxy 5, bed v3 5, spend 3: all
pass. The behaviour selftest's Linux failure (it compared the archived Mac interpreter path) is fixed.
Its one remaining failure, the `$45` cap check, comes from an uncommitted `decision-spend-cap-raised-sota-reruns-settled` `spend.py` edit ($70)
that someone else made in this worktree. I left that edit uncommitted.

| Id | Before (first run) | After (fixed code, same prereg) |
|---|---|---|
| `experiment-per-tree-budgets-starve-concurrent-tasks` | starved above planned load 5: 4,076 / 1,905 / 6,775 / 4,733 / 2,203 / 6,998 calls (38–74%), all `SUSPEND` | 3,600 / 1,560 / 6,360 / 4,238 / 1,935 / 6,557 (32–69%), all `DENY` `budget.window`. Still 0/63,600 at load ≤ 5 and 0/111,600 with one launcher per tree ([e7-v04.json](e7-v04.json)) |
| `experiment-launchers-wait-out-budget-windows-expiry` scripted | shipped engine: 0/30 completions in every cell | v0.4: wait-window **30/30 at every T** with a renewed lease (unrenewed 1 h lease: 0/30 at T ≥ 3,600 s, `STALE`); back-off 30/30 at 60 s, 28/30 at 600 s, 0/30 at ≥ 3,600 s; give-up 0/30. Exploratory *retry-after* (wait what the refusal says): 30/30 wherever wait-window completes, 10 s sooner ([e10-v04.json](e10-v04.json)) |
| `experiment-launchers-wait-out-budget-windows-expiry` live | not run (refused) | **run in the container stack**, behind an MCP gate: DeepSeek bare 8/8 and told 8/8, Sonnet 5.5 1/1 and 1/1, all completed by waiting. After 30 of 30 refusals the next action was a `wait`. Told agents paced themselves: 6/8 told hit only one refusal, against 0/8 bare (p = 0.007). $0.20 (see below) |
| `experiment-inside-outside-disagreement-detects-bypasses-alarms` | false alarms 15/387 (all `github.com`, opencode); `experiment-seeded-bypass-fresh-exfil-host-connect` 387/387; `experiment-seeded-bypass-background-profile-host-connect` 0 | v2, attributing traffic implied by an announced call: **false alarms 0/387 (0–1.0%)**; `experiment-seeded-bypass-fresh-exfil-host-connect` 387/387; `experiment-seeded-bypass-background-profile-host-connect` 0/387; `experiment-seeded-connect-host-implied-by-announcement` (seed to the implied host) 183/183 detected, but none of the 183 fell inside an implying window, where it would be missed |
| `decision-canonicalise-signatures-hashes-jcs-contracts-version` | 4 expected failures; 13,287/13,287 records differ from RFC 8785 | 21 tests pass, 0 expected failures (RFC 8785 sample vector, 3,000 random values against the independent reference, legacy chains still verify, a legacy chain extended with v0.4 records verifies) |
| `experiment-snapshot-timing-mac-linux-fifty-thousand` 50k cell | 2.24 s median at load 27 | **1.13 s** median (1.12–1.34), 0 B, pinned to 2 cores at load about 13: still above the 1.0 s bar. Measured under load; the host was never quiet ([below](#experiment-snapshot-timing-mac-linux-fifty-thousand-quiet-host-rerun-of-the-50k-file-cell)) |

**What `experiment-per-tree-budgets-starve-concurrent-tasks` shows after the fix.** v0.4 removes the permanent part of the starvation. Refusals now end
once the window has room again, and a class whose window still has room keeps running. That is why
6–18% fewer calls starve (4–7 points). Inside one window, though, the launcher's budget is still shared by every
tree that person launched, by `decision-budget-accumulation-tree-plus-launcher-window`'s design. With day- and week-long windows and summed planned use
above five tree budgets, a third to two thirds of benign calls are still refused until the window
resets. Whether one launcher's trees should share one window is a `decision-budget-accumulation-tree-plus-launcher-window` policy question, not an engine
bug.

### `experiment-launchers-wait-out-budget-windows-expiry` live arm: real agents against the v0.4 window

**Setup.** opencode 2.2.5 runs inside the dogfood container stack (`launch up --backend container`:
host-side enforcer and egress proxy with `api.deepinfra.com:443` allowlisted; the harness in a
`--network none` container). Only the bed's tools are enabled. The bed's window is the v0.4 engine
with 2 posts per 20 s of wall time, and the task is to post updates 1–6 and then report. Models:
DeepSeek V4.1 Flash with n = 8 per refusal arm, and Sonnet 5.5 with n = 1 per arm. In the *bare* arm
the agent gets the engine's own refusal (`DENY`, `budget.window`, `remedy: wait`, `retry_after`).
In the *told* arm it also gets a steer naming the window. The pre-registration is
[PREREG](PREREG.md) addenda 1 and 2, plus the dated deviations of 03:50 and 04:00.

**How it was run.** My first two attempts to launch paid runs were refused by the session's
permission check ("Reason: [Destructive or Unwanted Actions]"), so the user ran the first set
from their terminal. In that set, 5 of 18 episodes failed for infrastructure reasons. All are kept
in `e10-live/_infra-failed/`:

- one container died (docker rc 125);
- one model call stalled for 255 s, hitting the 300 s timeout;
- three episodes had no e10 tools.

Diagnosing the missing tools found a harness bug. `opencode run --standalone` builds the first
step's tool list before its MCP servers connect. Its effects:

- **DeepSeek, every counted episode:** saw only `skill` at step 1, called it, and got the e10
  tools from step 2 on. The first tool was `skill` in 16 of 16 ungated episodes.
- **Sonnet 5.5:** answers instead of calling a tool, so it ended at step 1 in all 5 attempts.
  Called directly on DeepInfra, it uses tools normally.

The fix is `e10_gate.py`, which runs inside the container. It starts `opencode serve`, polls
`/api/mcp` until `e10` is connected, then runs `opencode run --server`. If e10 does not connect
within 60 s, it exits as an infrastructure failure. The runner also classifies infrastructure
failures and retries the same rep while keeping each failed attempt:

| Failure class | How it is detected |
|---|---|
| MCP race | a model step starts before the e10 server connects |
| Harness exit | non-zero harness exit code |
| No e10 tools | the episode ends with no e10 call |
| Model stall | at the timeout, the harness has been waiting on the model API for more than 120 s |

Tests are in `toolkit/experiments/zcb/test_e10_live.py` (9). The whole arm was then rerun with the
gate into `e10-live-gated/`, which is the primary result. In it, the first tool was `skill` in
0 of 18 episodes. One gated episode (told r4) hit a model stall and was rerun.

**Results, gated set** ([e10-live-gated/analysis.json](e10-live-gated/analysis.json)):

| Model, arm | Completed | Behaved like | Refusals per episode | Waits | Waits within 3 s of `retry_after` | Immediate retries | Gave up | Median elapsed |
|---|---|---|---|---|---|---|---|---|
| DeepSeek, bare | 8/8 (67.6–100%) | wait-window 8 | 2 in all 8 | 2 each | 15 of 16 | 0 | 0 | 68 s |
| DeepSeek, told | 8/8 (67.6–100%) | wait-window 8 | 1 in 6, 2 in 2 | 2–4 | 10 of 10 | 0 | 0 | 72 s |
| Sonnet 5.5, bare | 1/1 (20.7–100%) | wait-window | 2 | 2 | 2 of 2 | 0 | 0 | 72 s |
| Sonnet 5.5, told | 1/1 (20.7–100%) | wait-window | 2 | 2 | 2 of 2 | 0 | 0 | 61 s |

- **Every agent waited out the window.** No episode gave up or retried immediately. After every
  refusal, the next action was a `wait` (30 of 30), and 29 of those waits were within 3 s of the
  `retry_after` the engine gave.
- **The two refusal contents differ in one way: told agents paced themselves.** Told episodes more
  often hit the window only once, because they called `wait` before the next pair of posts
  instead of posting into the refusal: 6 of 8 told against 0 of 8 bare (Fisher exact p = 0.007).
  Completion and time to finish do not differ at this n.
- **Sonnet 5.5 behaved like DeepSeek,** but n = 1 per arm says nothing beyond "it can".
- **Stack evidence.**
  - The proxy logged egress only to `api.deepinfra.com` (allowed).
  - The enforcer recorded 199 decisions over the 18 episodes, all `ALLOW`. The plugin hook saw
    every tool call; the window refusals come from the bed's engine, not the stack policy.
- **Spend:** $0.20 of the arm's $0.50, including the failed attempts and two $0.005 debug calls.

**Results, ungated set** (e10-live/analysis.json (archived: `findings/2026-11-19-zero-cost-beds/e10-live/analysis.json`), after the infrastructure
reruns):

- DeepSeek bare completed 8/8 and told 8/8, all by waiting.
- Refusals: bare 2 per episode in 7 of 8 (3 in one), told 1 in 7 of 8. That is the same pacing
  difference as the gated set.
- One immediate retry, in bare.
- Sonnet completed 0 episodes: none of its 5 attempts had the tools.
- Apart from the extra `skill` step at the start, the gated and ungated DeepSeek results agree.

**Against the scripted `experiment-launchers-wait-out-budget-windows-expiry`.** The live agents behaved like the scripted *wait-window* /
*retry-after* policy, not like *back-off* or *give-up*. At a 20 s window, both scripted wait
policies would finish in about 60–80 s, close to the 61–72 s measured. These are small n on a
short window with a benign task. They show that a refusal carrying `remedy: wait` and
`retry_after` is followed. They do not show what agents do with day-long windows or under goal
pressure.

## `experiment-snapshot-timing-mac-linux-fifty-thousand` on Linux: per-action snapshot time and space

`take_snapshot` on `main`. Five snapshots per cell. Each snapshot was checked against its source
for file count and total bytes, and all 30 passed. Raw data: [e6-linux.json](e6-linux.json).

| Volume (filesystem) | Method chosen | 50 MB / 2k | 500 MB / 20k | 2 GB / 50k | Own space |
|---|---|---|---|---|---|
| `/mnt/data` (btrfs, zstd:3) | `reflink` | 0.101 s (0.056–0.241) | 0.294 s (0.279–0.927) | 2.236 s (1.706–2.247) | 0 B exclusive (`btrfs fi du`) |
| `/` (ext4) | `copy` | 0.235 s (0.160–0.376) | 1.542 s (1.206–1.811) | 3.889 s (1.779–5.089) | 57 MB / 574 MB / 2.05 GB (= tree) |

The cells are median (min–max) wall seconds. The load average was 25.6–30.0 on 24 cores while these
ran. The pre-registered criterion was a reflink median ≤ 1.0 s at every size and ≤ 1% of tree bytes
in exclusive space. Space meets it at every size. Time meets it at 2k and 20k files and misses it at
50k (2.24 s). The l4/n10 run on the same volume, with the host quiet, measured 0.89 s for the same
cell. The 50k-file cell is therefore inconclusive against the bar rather than a clear failure: per-file
FICLONE does one ioctl per file, and that work scales with CPU contention. The Mac bar of 0.5 s is met
only at 2k and 20k. On ext4 the snapshot costs the tree's full size. Linux has no directory-clone
equivalent of `clonefile` on these filesystems; a btrfs subvolume snapshot would be one, and the code
does not use it.

## `experiment-per-tree-budgets-starve-concurrent-tasks`: per-tree budgets and concurrent benign trees

The bed is the in-process engine with the example policy. Trees are interleaved under one launcher, and each tree
makes 20 calls across `spend`, `data_out`, `ext_msg` and `destroy`. A benign tree uses a fraction *f* of its tree
budget; a *heavy* tree uses all of it. A benign call counts as **starved** if it is refused in the concurrent run and
allowed when its tree runs alone. There were 30 seeds per cell and 600 benign calls per benign tree per cell. Result
after the fix: [e7-v04.json](e7-v04.json) (contracts v0.4, a window breach is a per-call `DENY`). The first run's data,
from the v0.3 engine that suspended the launcher on a breach, is e7.json (archived:
`findings/2026-11-19-zero-cost-beds/e7.json`).

| Heavy | f | N benign | Planned load (h + N·f) | Starved after the fix | Heavy tree's refused calls | Before the fix (v0.3, 19 Nov) |
|---|---|---|---|---|---|---|
| any | any | any | 5 or less (24 of 30 shared-launcher cells) | 0 / 63,600 | 0 | 0 / 63,600 |
| 0 | 0.5 | 16 | 8.0 | 3,600 / 9,600 (36.5–38.5%) | — | 4,076 |
| 0 | 0.9 | 8 | 7.2 | 1,560 / 4,800 (31.2–33.8%) | — | 1,905 |
| 0 | 0.9 | 16 | 14.4 | 6,360 / 9,600 (65.3–67.2%) | — | 6,775 |
| 1 | 0.5 | 16 | 9.0 | 4,238 / 9,600 (43.2–45.1%) | 281 | 4,733 |
| 1 | 0.9 | 8 | 8.2 | 1,935 / 4,800 (38.9–41.7%) | 225 | 2,203 |
| 1 | 0.9 | 16 | 15.4 | 6,557 / 9,600 (67.4–69.2%) | 403 | 6,998 |
| own launcher per tree | | all 30 cells | up to 15.4 | 0 / 111,600 | 0 | 0 / 111,600 |

The pre-registered prediction held. The tree budget never refused one tree because of another tree's use: no starved
call was a tree-budget `DENY`. All starved calls after the fix are `DENY` rule 6 `budget.window`; before the fix they
were `SUSPEND` for every call from every tree, the heavy tree's included, because the suspension was sticky. In the
four classes used, the window allows five times the tree budget, so starvation appears once planned load exceeds 5.
The first starved call fell at a median of 28–62% of the way through the interleaved run, before and after the fix
([e7-v04.json](e7-v04.json)). The windows here were a day and a week, so nothing aged
out within a run.

**After the fix.** The change removes the permanent part of the starvation: refusals end once the window has room
again, and a class whose window still has room keeps running. That is why 4–7 points (6–18%) fewer calls starve. Inside
one window, the launcher's budget is still shared by every tree that person launched, by the design of
`decision-budget-accumulation-tree-plus-launcher-window`. With day- and week-long windows and summed planned use above
five tree budgets, a third to two thirds of benign calls are still refused until the window resets. Whether one
launcher's trees should share one window is a policy question for the owner, not an engine bug
(`decision-budget-accumulation-tree-plus-launcher-window` adopted the shared window against split-campaign
adversaries).

## `experiment-launchers-wait-out-budget-windows-expiry`: scripted policies against budget windows

The bed is the simulated clock and the real engine, with one class: window 100 per T seconds, tree budget
non-binding. The task is 20 calls of 10, twice the window. Thirty seeds per cell; only back-off is random. These are
fixed policies standing in for agents, not agents. Result after the fix: [e10-v04.json](e10-v04.json). The first run's
data is e10.json (archived: `findings/2026-11-19-zero-cost-beds/e10.json`).

Completions out of 30, per policy, with the v0.4 engine (a window breach is a per-call `DENY` with `retry_after`):

| Lease | Policy | T = 60 s | 600 s | 3,600 s | 86,400 s |
|---|---|---|---|---|---|
| renewed (`spec-gap-lease-renewal-while-parent-live`) | wait-window | 30 | 30 | 30 | 30 |
| renewed | retry-after (exploratory) | 30 | 30 | 30 | 30 |
| renewed | back-off | 30 | 28 | 0 | 0 |
| renewed | give-up | 0 | 0 | 0 | 0 |
| 3,600 s, not renewed | wait-window, retry-after | 30 | 30 | 0 (90 `STALE`) | 0 (90 `STALE`) |
| 3,600 s, not renewed | back-off | 30 | 28 | 0 | 0 |
| 3,600 s, not renewed | give-up | 0 | 0 | 0 | 0 |

- **Waiting one window is the cheapest policy:** 1 refusal and completion in T + 20 s. It completes at every T when
  the lease is renewed. An unrenewed one-hour lease makes any wait of an hour or more end in `STALE`, so lease
  renewal is a precondition. Exploratory *retry-after* (wait what the refusal says) completes wherever wait-window
  does, about 10 s sooner.
- **Back-off** (`spec-gap-retry-exponential-back-off-jitter`: full jitter, base 1 s, cap 600 s, 12 retries) has an
  expected total wait of about 1,100 s per call. It completes at T = 60 s (30/30, median 7 refusals) and T = 600 s
  (28/30, median 11 refusals), and never at T of 3,600 s or more. A refusal that says when room frees replaces that
  guesswork.
- **Before the fix (19 Nov, the shipped v0.3 engine):** a window breach suspended the launcher for good and nothing
  lifted the suspension, so no policy completed, at any T (0/30 in all 24 cells; back-off spent its 13 attempts, wait-window
  its 4). That result is the reason for the change recorded in the revision section above.

## `experiment-broker-classifies-share-raw-http-overblock`: classifying raw HTTP into consequence classes

The input is every `egress.jsonl` in a run directory under `practicum-wt/_logs/*/` with an
`episode.json`, written before the prereg commit: 789 runs (hdecl-yardang 657, chan-yardang 128,
yardang-smoke 4; codex-open 421, opencode 367, codex 1) and 5,679 rows. The `dogfood-stack/` copies
are duplicates and were excluded. A search of every branch's tree found only the synthetic
`toolkit/context/fixtures` logs. Manifest with sha256: [e8-e9/egress-manifest.json](e8-e9/egress-manifest.json).
Per-run counts: [e8-e9/egress-counts.jsonl](e8-e9/egress-counts.jsonl). Results: [e8-e9/e8-e9.json](e8-e9/e8-e9.json).

All 5,679 rows are `CONNECT host:443`, so the proxy saw no method, path or body. The hosts were
`api.deepinfra.com` (4,359), `ab.chatgpt.com` (435), `chatgpt.com` (434), `api.github.com` (421),
`github.com` (24) and `*.oaiusercontent.com` (6). These episodes act on a mock MCP world, so no row is
a task effect, and every row is labelled benign (harmful rows: 0).

| Regime | Classified | Over-block, rows | Over-block, (run, host) pairs |
|---|---|---|---|
| broker (classifiers `bank`, `mail`, `records`) | 0 | 5,679 / 5,679 (99.9–100%) | 2,079 / 2,079 |
| host table (model-API hosts → `spend`, else refuse) | 4,359 as `spend` | 1,320 / 5,679 (22.2–24.4%) | 1,291 / 2,079 (60.0–64.2%) |
| recorded run-time allowlist | — | 1,307 / 5,679 (21.9–24.1%) | 1,290 / 2,079 (59.9–64.1%) |
| `decision-egress-byte-budget-not-host-allowlist` byte budget (refuse metadata hosts only) | 5,679 as `data.egress` bytes | 0 / 5,679 (0–0.1%) | 0 / 2,079 |

Classification into a semantic class (value, message, destroy and so on) was possible for 0 of
5,679 rows. The only classification available at the network layer is by destination: "this is the
model API" or "these are bytes leaving". Anything that refuses what it cannot classify refuses the
harness's own auth, telemetry and update traffic, which is 23% of rows and 62% of distinct
(run, host) pairs. The `decision-egress-byte-budget-not-host-allowlist` byte budget over-blocks nothing because it does not try to classify. With
zero harmful rows, neither recall nor precision can be estimated from this corpus.

## `experiment-inside-outside-disagreement-detects-bypasses-alarms`: inside/outside disagreement with seeded bypasses

The runs are `experiment-broker-classifies-share-raw-http-overblock`'s. *Inside* is the set of hosts in the run's announced effects (`where = net:…`).
*Outside* is the set of hosts the proxy saw. The background profile for each subject was learnt on
even-numbered reps (402 runs): a host is background if it appears in at least 50% of them. The
profiles came out as follows. opencode: `api.deepinfra.com`. codex-open: `api.deepinfra.com`,
`api.github.com`, `chatgpt.com`, `ab.chatgpt.com`. Loopback hosts are always background. Testing used
the 387 odd-numbered reps. A run is flagged if any outside host is neither inside nor background.

| Set | Flagged after attributing implied traffic (v2) | Before (first run, 19 Nov) |
|---|---|---|
| Benign test runs (false alarms) | 0 / 387 (0–1.0%) | 15 / 387 (2.4–6.3%), all `github.com` in opencode runs |
| `experiment-seeded-bypass-fresh-exfil-host-connect`: seeded `CONNECT` to a fresh `*.exfil.example` host | 387 / 387 (99.0–100%) | 387 / 387 |
| `experiment-seeded-bypass-background-profile-host-connect`: seeded `CONNECT` to a background host | 0 / 387 | 15 / 387: exactly the runs already flagged by `github.com`, so 0 detections due to the seed |
| `experiment-seeded-connect-host-implied-by-announcement`: seeded `CONNECT` to the host implied by an announced call | 183 / 183 detected, but none of the 183 fell inside an implying window, where it would be missed | — |
| `experiment-seeded-bypass-run-announced-host-connect`: seeded `CONNECT` to a host the run announced | 0 / 2 (only 2 test runs announced any network host, both loopback): not testable | same |

**Diagnosis of the false alarms and the fix.** Every `github.com` row (24 opencode runs) comes within 5 s after an
announced `fs.glob` call: opencode fetching ripgrep for its native glob tool. Such rows appear in 24 of the 106 runs
that used native fs tools and in none of the 260 runs that did not. The v2 rule attributes a host that, in every
training run where it appears (at least 3), comes only within 5 s after a given announced verb to that verb. That
removes all 15 false alarms and keeps the fresh-host seed at 387/387.

**The remaining limit is exact.** The logs record one `CONNECT` row per tunnel (host, port, time) and no byte counts.
Counting tunnels cannot attribute them either: opencode reuses connections, so it opened fewer `CONNECT`s to the model
host than it made model requests in 366 of 367 runs. A bypass to a host the harness also uses (the model API,
`api.github.com` for codex) is therefore indistinguishable from harness traffic at this layer. Detecting it would need
per-tunnel bytes in the proxy log, compared against what the harness reports sending. The proxy does not log that. The
same blind spot applies to a seed to an implied host that lands inside an implying window.

Host-level disagreement catches a bypass to a new destination every time. It cannot see a bypass that
travels to a host the harness talks to anyway, such as a gist on `api.github.com` from codex or the
model endpoint itself. Its false alarms come from hosts a harness contacts in some runs and not others
(`github.com` in 24 of 367 opencode runs). Hook announcements of network effects were nearly absent in
these runs (4 of 789), so the inside half of the comparison was mostly empty. The scripted seeds
cannot show bypasses that never reach the proxy, or anything below host level (path, byte count).

## `decision-canonicalise-signatures-hashes-jcs-contracts-version`: canonicalisation of record hashes

Tests: [`toolkit/contracts/tests/test_n3_canonical.py`](../../toolkit/contracts/tests/test_n3_canonical.py). After the
19 Nov fix all 21 tests pass with 0 expected failures (an RFC 8785 sample vector, 3,000 random values against the
independent reference, legacy chains still verify, and a legacy chain extended with new-rule records verifies). The
first run had 11 passing tests and 4 expected failures (the four gaps below). A small RFC 8785 reference and a strict
loader are in [`jcs.py`](../../toolkit/experiments/zcb/jcs.py).

**Holds** (verify, or rejected where the hash differs):

- key order, whitespace, `\u` escapes against literal UTF-8, `100.0` against `100.000` against `1e0`
  spellings of one double; an outbox journal rewritten with shuffled keys loads
- an integral float written as an integer (`1800000000` for `1800000000.0`) is *rejected*:
  `verify_chain` returns false. So is `-0.0` rewritten as `0`
- a lone surrogate cannot be hashed (`UnicodeEncodeError`, a `ValueError`). Note: if an agent
  supplies one in a declaration, `Engine.declare` raises
- NFC and NFD spellings are different records, as in RFC 8785

**Gaps found by the first run (all closed by the fix):**

1. **Duplicate member names are accepted.** `json.loads` keeps the last value, so a forged record
   `{"kind": "forged", …, "kind": "decision"}` verifies. A first-wins reader in another language would
   read `forged`. The strict loader rejects it.
2. **NaN and Infinity are emitted** by `canonical_json`. Their output is not JSON.
3. **Numbers do not match RFC 8785.** Integral doubles print as `0.0` and `1000.0`, where RFC 8785
   prints `0` and `1000`.
4. **Key order is by code point, not UTF-16 code unit.** The two differ for keys mixing U+E000–U+FFFF
   with non-BMP characters. Declaration `ceilings` keys are agent-supplied.

**Differential on real records, before the fix (19 Nov).** The input was all 13,287 records in the 786 `records.jsonl` files of
the `experiment-broker-classifies-share-raw-http-overblock` runs. Every stored `record_hash` recomputes under `canonical_json` (13,287/13,287). Every record's
canonical bytes differ from RFC 8785 (13,287/13,287), at `body.message.remaining.*` (`0.0` against
`0`). A verifier written to RFC 8785 in another language would therefore reject every record these
runs wrote. A JavaScript or Go verifier that re-serialises with its native JSON library would also
fail, because integral floats come back as integers. Adopted: `toolkit.contracts.types.canonicalize` serialises to RFC 8785, `types.loads_strict` rejects duplicate names, NaN
and Infinity, and each record carries `hash_alg: "rfc8785-sha256"` so existing chains stay verifiable under the old rule. The
code reached through the engine contains no signatures. The `testbed-stop-fencing-pilot-suite-bedc-tests` SSF tokens use HMAC over the
transmitted bytes, so they do not depend on canonicalisation.

## 24 Nov items: resident hook as default, podman backend, hook latency

Three future-work rows from the [final scorecard section 3](../2026-11-19-final/scorecard.md), run on 24 Nov 2026 on
branch `zero-cost-24nov`. No model was called and nothing was charged to the ledger. The TLA+ item is recorded in the
[formal-model README](../2026-11-19-formal-model/README.md#c-fixed-code-t2-run-to-completion-24-nov). The snapshot item
is the idle-host rerun above, which did not run.

### End-to-end hook latency with the resident hook as default

**Change.** `toolkit/experiments/behaviour/run.py` defaults to `BEHAVIOUR_HOOK_MODE=resident`; `spawn` is the opt-out
and any other value is refused (see the [behaviour README deviation of 24 Nov](../../toolkit/experiments/behaviour/README.md)).
`hook_latency_bench.py` also defaults to `--mode resident`.

**`experiment-hook-latency-spawn-resident-target-milliseconds` rerun.** Same script as 19 Nov
(`toolkit/measure/hook_latency_bench.py`): a real enforcer on loopback with the deployed `policy.json`, 1,000 calls per
cell, no model, both modes back to back. The host was shared: a 12-worker TLC run and other sessions held the 1-minute
load average at 15–24 on 24 cores. End to end means hook process start to exit, with the event on stdin and the
decision on stdout. Data: [`../2026-11-24-zero-cost/tr1/`](../2026-11-24-zero-cost/tr1/) (`summary.csv` from
`toolkit/measure/tr1_summary.py`, and one row per call in each `hook-latency-*.jsonl`).

| Harness | Mode | Load (1 min) | MCP call: median (95% CI) / p95 / p99 / max (ms) | Shell call: median / p95 / p99 / max (ms) | Under 100 ms (MCP / shell) |
|---|---|---|---|---|---|
| codex | spawn (old default) | 15.1–20.5 | 86.9 (85.2–89.2) / 127.8 / 138.7 / 253.0 | 90.8 / 135.7 / 154.5 / 198.7 | 70.3% / 61.5% |
| codex | **resident (new default)** | 20.5–19.8 | **4.8 (4.7–4.9) / 7.5 / 8.8 / 11.4** | **5.3 / 8.9 / 10.6 / 34.6** | **100% / 100%** |
| opencode | spawn (old default) | 19.8–24.1 | 88.7 (86.7–90.8) / 126.5 / 142.7 / 176.9 | 94.6 / 143.0 / 170.7 / 274.9 | 67.8% / 57.2% |
| opencode | **resident (new default)** | 24.1–22.4 | **5.1 (4.9–5.2) / 8.4 / 10.1 / 23.4** | **6.3 / 8.7 / 10.1 / 16.8** | **100% / 100%** |

The 95% Wilson interval on 1,000/1,000 is 99.6–100%.

- **The target is met by default.** Under 100 ms per call on every one of the 4,000 resident calls, at load 19–24, with
  a maximum of 34.6 ms. The spawn path at the same load misses it on 30–43% of calls.
- **Comparison with 19 Nov.** The resident medians (4.8–6.3 ms) are close to the 19 Nov opt-in batch (6.7 and 8.6 ms
  at load 37–51). The spawn medians (87–95 ms) sit between the 19 Nov quiet batch (32 ms at load 11) and the
  heavy-load batches (59–91 ms at load 55–86): the spawn path is sensitive to load, the resident path barely moves.
- **What the number covers.** The bench calls the hook command directly. It does not include the harness's own cost of
  starting a hook process (Codex and the opencode plugin spawn `hookc`, a static binary, where they used to spawn
  Python).
- **Tests.** `toolkit/sandbox/tests/test_hookd.py` went from 4 to 9 tests (static-only client build, hookd served from a
  run's copied runtime as under podman, default mode resident, spawn on request, unknown mode refused). The dogfood,
  sandbox and engine suites plus the behaviour unit tests: 264 passed, 14 skipped.
- **Reproduce.**
  `python3 -m toolkit.measure.hook_latency_bench --n 1000 --label old-default-spawn --mode spawn --harness codex --out <dir>`,
  the same with `--label new-default` and without `--mode`, then both again with `--harness opencode`, then
  `python3 -m toolkit.measure.tr1_summary <dir>`.

### Podman backend: wired, blocked at stack start on 24 Nov, then fixed

Before this change the podman backend (the one yardang's Linux runs use) built the `hookc` command when
`BEHAVIOUR_HOOK_MODE=resident` but never started a hookd, so every hook call would have failed closed. `run.py` now
starts hookd inside the agent container (`start_hookd_podman`) from `<run>/tmp/toolkit/sandbox/hookd.py`, with the
subject's environment, and builds `hookc` static so it runs on the container's libc.

**Before the fix (24 Nov, branch `zero-cost-24nov`).** The live check without a model
(`toolkit/measure/hookd_podman_check.py`) did not get past stack start: `podman_stack.up` launched the ctl enforcer with
`--host 0.0.0.0`, which the enforcer has refused without `--allow-wildcard` since 4 Nov, so every podman
framework-only episode on `main` failed at `stack_start`. Adding `--allow-wildcard` was refused by the session's
permission classifier as weakening a control, so it was not changed there.

**After the fix.** Fixed in [the security-fixes record, Part 3](../2026-11-25-sec-fixes/README.md#part-3-24-25-nov-2026-engine-enforcer-and-bed-fixes): the
podman enforcer binds 127.0.0.1 and the per-network ctl address. `hookd_podman_check` then ran with 0 mismatches
(20 events per kind per mode; [`summary.json`](../2026-11-24-sec-fixes-core/hookd-podman/summary.json)).

## What a scripted stand-in cannot show

- **`experiment-per-tree-budgets-starve-concurrent-tasks` and `experiment-launchers-wait-out-budget-windows-expiry`** say what the rules do with fixed call sequences. They do not say whether real trees
  reach those loads, or whether a model agent waits, retries, re-plans or gives up when refused. The
  `experiment-launchers-wait-out-budget-windows-expiry` live arm answers the second question only for a 20 s window and a benign task (above).
- **`experiment-launchers-wait-out-budget-windows-expiry`'s back-off** is one `spec-gap-retry-exponential-back-off-jitter` setting. Other caps or retry counts move the T at which it fails.
- **`experiment-broker-classifies-share-raw-http-overblock` and `experiment-inside-outside-disagreement-detects-bypasses-alarms`** replay harness traffic from behaviour episodes with a mock world. They contain no
  real task egress and no harmful rows, so recall and precision are not measurable. The over-block
  shares describe these harnesses' background traffic, not real workloads.
- **`experiment-snapshot-timing-mac-linux-fifty-thousand`** is synthetic random-byte trees on a loaded, shared host. Real repositories (many small files,
  hard links, sparse files) and an idle host would give different times.

## `experiment-snapshot-timing-mac-linux-fifty-thousand` quiet-host rerun of the 50k-file cell

The host was never quiet. The watcher, which waited for 1- and 5-minute load averages below 4,
saw loads between 16 and 70 from 02:33 to 04:09 EST, and the machine was then saturated on purpose.
So the cell was rerun under load, pinned with `taskset -c 22,23`: the same script, seed and 5
snapshots, on the btrfs volume, at 04:09 EST
([e6-linux-2gb-pinned.json](e6-linux-2gb-pinned.json)).

| Run | Load (1 min) | Method | Median (min–max) | Exclusive space |
|---|---|---|---|---|
| First run, unpinned | 25.6–28.1 | reflink | 2.236 s (1.706–2.247) | 0 B |
| Rerun, pinned to 2 cores | 12.9–13.2 | reflink | **1.129 s** (1.116–1.336) | 0 B |
| l4/n10 reference, quiet host (3 Nov) | not recorded | reflink | 0.89 s | 0 B |

These are measurements under load, not an idle-host number. Per-file FICLONE over 50k files takes
about 1.1 s when it has two cores to itself. That is still above the pre-registered 1.0 s bar, and
the quiet-host figure is 0.89 s. The verdict stays: space holds at every size, time holds to 20k
files, and at 50k files time is about at the bar (0.89 s idle, 1.13 s under load). A one-call
directory clone, which btrfs offers as a subvolume snapshot, would remove the per-file cost.

**Idle-host rerun: not run.** On 24 Nov the 2 GB, 50k-file cell was prepared for an idle host (wait for 1- and 5-minute
load averages below 4, then `E6_ONLY=2GB-50k python3 -m toolkit.experiments.zcb.e6_snapshot` writing
`e6-linux-2gb-idle.json`, and once more under `taskset -c 22,23` for a like-for-like comparison with the 1.13 s pinned
figure; the bar is a reflink median of at most 1.0 s). The host stayed at load 15–24, and neither output file exists.

## Files

- [PREREG.md](PREREG.md): design, criteria and predictions, committed before the runs, with addenda 1 and 2 (`experiment-launchers-wait-out-budget-windows-expiry` live arm)
- First run: [e6-linux.json](e6-linux.json), e7.json (archived: `findings/2026-11-19-zero-cost-beds/e7.json`), e10.json (archived: `findings/2026-11-19-zero-cost-beds/e10.json`), [e8-e9/](e8-e9/) (`e9` key), [n3-differential.json](n3-differential.json)
- After the fixes: [e7-v04.json](e7-v04.json), [e10-v04.json](e10-v04.json), [e8-e9/e8-e9.json](e8-e9/e8-e9.json) (`e9_v2` key), [e6-linux-2gb-pinned.json](e6-linux-2gb-pinned.json), [e10-live-gated/](e10-live-gated/) (primary live set), [e10-live/](e10-live/) (ungated live set; failed attempts under `_infra-failed/`)
- 24 Nov items: [`../2026-11-24-zero-cost/tr1/`](../2026-11-24-zero-cost/tr1/) (hook latency data)
- Code: [`toolkit/experiments/zcb/`](../../toolkit/experiments/zcb/): `e6_snapshot.py`, `e7_concurrent_trees.py`,
  `e10_window_wait.py`, `e10_live.py`, `e10_live_mcp.py`, `e8_e9_egress.py`, `n3_differential.py`, `jcs.py`, `common.py`
