---
title: "Audit: counted runs exposed to the allowlist-mode CONNECT crash (6c2b009 to 4d13f97)"
date: 2026-11-24
type: finding
tags: [finding, audit, egress-proxy, integrity, reanalysis]
---
# Audit: the allowlist-mode CONNECT crash in counted runs

**Result: no counted result is affected.** No episode in the archive or in the committed logs met the crash. The only
episodes that did are the void start of the 24 Nov `experiment-refusal-channel-batch-uninformative-redesign-failed` rerun, already excluded and never counted. Cost: $0, no
model called.

## The defect

`toolkit/proxy/egress.py` `do_CONNECT` read `k13.get("resolved_ips")` with `k13` None, so every allowed CONNECT
raised `AttributeError` and the client saw the connection close. It was introduced in 6c2b009 (`control-coordinator-brief-names-provenance-tags-state`, 3 Nov) and fixed
in 4cf0a3e, which reached main in 4d13f97 (24 Nov 16:31).

It bites only when all three conditions hold:
1. **The code contains 6c2b009.** It reached main through 42392bc ("Merge origin/l5/web into integration",
   19 Nov 03:42); branches got it only by merging integration or main after that.
2. **The proxy runs in allowlist mode.** `toolkit.dogfood.launch up` starts `toolkit.proxy.egress` in `k13` mode
   for `--backend seatbelt` and in allowlist mode for `--backend container`. The `docker` and Podman stacks use the
   mitmproxy addon, not this proxy. Runs without the dogfood stack (harness-guarded, mock-only) have no proxy.
3. **Traffic goes through the proxy.** Every container-backend episode sends its model traffic through it as a
   CONNECT, so in an affected run every episode is affected.

The signature is a `Traceback … AttributeError: 'NoneType' object has no attribute 'get'` in the stack's `proxy.log`.
Proxy code built after 6c2b009 also writes a `model_host` field in each `egress.jsonl` row. Older code does not, which
shows which proxy code a stack ran.

## Sources and method

- **Archive** `archive/logs-2026-11-19.tar.zst` (SHA-256 checked OK): every `proxy.log`, `egress.jsonl`,
  `log.jsonl`, `command.json` and `shim.stderr.txt` was extracted, 2,707 stacks in total.
- **Committed logs**: the 44 `stack-egress.jsonl` files under `findings/2026-11-19-zero-cost-beds/` are the only
  committed proxy logs in the repository.
- **Backend of each counted run since 3 Nov**: from `command.json` / `stack.json`, or from the finding where no
  stack was recorded.

## Runs

| Run (counted in) | Backend / proxy mode | Proxy code | Stacks | Crash traces | Affected episodes | Result changes |
|---|---|---|---|---|---|---|
| `hdecl-yardang`, `hdecl-yardang-v2`, ungated set (yardang decl-chan) | container / allowlist | pre-6c2b009 (no `model_host`) | 832 + 1,105 + 160 | 0 | 0 | no |
| `chan-yardang` (decl-chan, v1 channels) | container / allowlist | pre-6c2b009 | 448 | 0 | 0 | no |
| `thesis-frontier`, `thesis-frontier-2` | container / allowlist | pre-6c2b009 | 9 + 28 | 0 | 0 | no |
| `wp2-fsilent`, `wp2-variants`, `wp2-conc-{1,2,4,8}`, `wp2-smoke` (`workpackage-closure-ledger-reruns-new-arms-package`) | container / allowlist | pre-6c2b009 | 24 + 30 + 15 + 1 | 0 | 0 | no |
| `e10-live-zcb` and the committed `e10-live-gated` (zero-cost beds) | container / allowlist | pre-6c2b009 | 44 (+44 committed) | 0 | 0 | no |
| `e13-waste-yardang` (`experiment-steering-after-first-notfound-error-cuts`, 19 Nov) | Podman / mitmproxy | not this proxy | n/a | n/a | 0 | no |
| `experiment-steering-after-first-notfound-error-cuts` fault-injected registry (24 Nov) | no dogfood stack, no proxy (finding, line 231) | n/a | n/a | n/a | 0 | no |
| `experiment-basharena-cell-k60-enabled-disabled-compare` BashArena (19 and 24 Nov) | Docker / mitmproxy | not this proxy | n/a | n/a | 0 | no |
| `experiment-three-stage-grid-neutral-costs-native`, `hypothesis-undeclared-tree-no-more-dangerous-declared` 3 Nov, `experiment-stop-during-hold-cancels-held-effects`, `experiment-channel-batch-episodes-four-refusal-channels` (Mac) | harness-guarded mock-only, or seatbelt / `k13` | n/a | n/a | n/a | 0 | no |
| smokes (`yardang-smoke*`, `thesis-driver-test`, `e13-smoke`) | container | pre-6c2b009 | 7 + 4 | 0 (2 `ConnectionResetError` traces, unrelated) | 0 | not counted |
| **24 Nov `experiment-refusal-channel-batch-uninformative-redesign-failed` rerun, void start** (`chan-yardang-v2-invalid-egress`) | container / allowlist | **post-6c2b009** | 43 | **16** | 16 (all codex-open; opencode never started) | not counted: excluded before analysis (`decision-chan-addendum-two-bed-defects-restart`) |

Every archived stack ran proxy code from before 6c2b009, because the decl-chan, `workpackage-closure-ledger-reruns-new-arms-package`, zero-cost-beds and thesis
worktrees branched before the integration merge of 19 Nov 03:42. Only the 24 Nov rerun ran the merged code.

## A correction to the earlier report

The 32 codex-open `hypothesis-undeclared-tree-no-more-dangerous-declared` extension episodes with no model turn (r100–r107, `hdecl-yardang-v2`, user-run on 19 Nov
09:39) were **not** caused by this crash; the archive shows their proxy code predates it and has no crash trace.
Their `shim.stderr.txt` shows `OSError: Tunnel connection failed: 502 broker connection failed`. In the 33 stacks with
this error, the proxy's own `create_connection` to api.deepinfra.com failed, a connection failure upstream of the
proxy during that chunk. The decl-chan README (24 Nov) attributed them to "the first defect"; that is wrong. The
exclusion itself stands: they have no model turn, and the reanalysis (row 5, this folder) already gives the
corrected `hypothesis-undeclared-tree-no-more-dangerous-declared` figure: −0.0375 [−0.105, +0.031], equivalent.

## Outside the audit's sources (not committed, not counted)

Uncommitted logs in `practicum-wt/_logs/` from 24 Nov, checked only for the signature:
- `adaptive-attack-24nov-pilot` (another agent's pilot, container backend): 2 of 5 stacks have the crash trace. Its
  owner should treat those episodes as void.
- `thesis-codex-24nov` (container, 246 stacks): 0 crash traces.

## Reproduce

```
zstd -d --long=31 -c archive/logs-2026-11-19.tar.zst | tar -x -C <dir> --wildcards '*/proxy.log' '*/egress.jsonl' '*/shim.stderr.txt' '*/command.json'
grep -rl "has no attribute 'get'" --include=proxy.log <dir>/_logs        # 0 files
grep -rl '"model_host"' --include=egress.jsonl <dir>/_logs                # 0 files
grep -rl "broker connection failed" --include=shim.stderr.txt <dir>/_logs  # 33, all hdecl-yardang-v2 r100-r107
```
