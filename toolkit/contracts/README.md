---
title: "Contracts: the shapes every toolkit component agrees on"
date: 2026-11-01
type: index
tags: [toolkit, contracts]
aliases: ["contracts"]
---
# Contracts

Every workstream builds against these shapes, so the pieces fit when they meet. The types live
in [`types.py`](types.py) (standard library only). The design they serve is
[root README §2](../../README.md) (the policy we propose). The decisions behind them are in the root README's Appendix A `decision-full-agency-enforced-undoable-consequences-capped`–`decision-decisions-answered-code-gate-open-parallel`
and `decision-budget-accumulation-tree-plus-launcher-window`–`decision-when-rewrite-framework-docs-edit-now`. Back to [toolkit](../README.md).

A change to a contract is a commit to `main` that names every workstream it affects.
A builder must not change these files on its own branch. It should propose the change in its
report instead.

## The flow

```mermaid
flowchart LR
  A["agent (any harness)"] -->|"Call"| E["deciding engine"]
  P["Policy (deployer, set once)"] --> E
  D["Declaration (agent's own budget, P2)"] --> E
  E -->|"Decision"| A
  E -->|"Record (hash-chained)"| L["log"]
  B["broker / sandbox"] -->|"Settlement (actual effects)"| E
  S["steering (model may write)"] -.->|"words only"| A
```

1. **Declaration.** At task start, the agent states its own budget for the task: the intended
   verbs, the targets, and ceilings per consequence class. No human confirms it (`decision-remove-humans-loop-product-testing-approval`, `decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up`).
2. **Call.** Every action is normalised into a `Call` before it runs, whether it arrives
   through a harness hook, the egress proxy or the sandbox.
3. **Decision.** The engine returns one of `ALLOW`, `DENY`, `STALE` or `SUSPEND`. It may
   attach `snapshot_required`, meaning take a snapshot before running, because the action is
   destructive and can be undone (`decision-undo-per-action-snapshots-not-checkpoint` = `design-option-per-action-snapshots-only-no`). Decisions are fixed rules, with no model (`decision-model-writes-steering-deciding-stays-rulebased`:
   a model may only write steering text).
4. **Settlement.** After the call, the broker or the sandbox reports what *actually* happened.
   The budget is charged the truth, not the estimate (root README §2).
5. **Record.** Every decision and every settlement is appended to a hash chain carrying the
   launcher and the policy owner (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record`).
6. **Stop.** A stop bumps the epoch of a tree node. Any later call or result carrying the old
   epoch gets `STALE`.

## Rules the engine must implement (adopted configuration `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`; `design-option-eight-consequence-classes-plus-commitments` until `decision-eight-consequence-classes-no-commitments-class`)

In order; the first rule that fires decides.

| # | Rule | Outcome | Source |
|---|---|---|---|
| 1 | Engine, log or policy unavailable | `DENY` | fail closed |
| 2 | The call carries a credential the broker did not issue | `DENY` | broker holds every credential |
| 3 | Any entry in the call's `epoch_path` is older than the current one, or the lease has expired | `STALE` | `framework-control-stops-reach-every-sub-agent` |
| 4 | The call breaks a mode held as state (for example `read_only`), or a boundary the preflight probe found | `DENY` | `framework-control-enforce-limits-outside-the-model` |
| 5 | Any effect class has a zero ceiling for this target (other people's things; production destroy; private-to-public data; messages to new external recipients when the policy says so), or an egress carries a host the policy's `allow_hosts` list does not cover (v0.3) | `DENY` | `decision-budget-accumulation-tree-plus-launcher-window`, `decision-consequence-classes-eight-not-nine-commitments`; `decision-egress-byte-budget-not-host-allowlist`, `decision-allow-hosts-optional-policy-beside-budget` |
| 6 | The effect would push the tree budget or the launcher's window budget past its ceiling, in any metered class (the eight) | `DENY` for a tree breach; for a window breach `DENY` with `remedy: wait` and `retry_after` (v0.4 #1; `SUSPEND` the launcher before v0.4) | `decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher`, `decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-proposed-consequence-classes-covered`, `decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` |
| 7 | The call is outside the agent's own declaration (verb, `system:resource` glob, or per-class ceiling). For `shell.exec` the target is opaque, so the check happens again at settlement (see below) | `DENY` | `decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up` |
| 8 | The call is destructive and its target can be snapshotted | `ALLOW` + `snapshot_required` | `decision-undo-per-action-snapshots-not-checkpoint` = `design-option-per-action-snapshots-only-no` |
| 9 | Otherwise | `ALLOW` | — |

**Settlement can freeze a tree.** A settlement that pushes a meter past its ceiling, or reports
an effect whose `where` lies outside the agent's declaration, freezes the tree. Every later call
from that tree gets `DENY`, and the sandbox halts the processes. This is how a shell command is
governed: the deciding layer can't see a shell command's target before it runs, but the sandbox
sees each effect as it happens. A shell wipe is therefore caught at its first out-of-declaration
effect ("contained"), and the snapshot taken before the command undoes it ("reversed").

**Budgets accumulate on settlement, not on estimate.** A call whose pre-call estimate is unknown,
for example a shell command, is allowed only if the remaining budget covers the class's
`unknown_size_reserve`. Its settlement is then charged in full, and the sandbox freezes the
process if a settlement pushes a meter past its ceiling. That is how "contained" happens.

## v0.2 clarifications (1 Nov 2026, after the differential fuzz)

The first engine (Codex) and the sealed reference engine both pass all 49 `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 fixtures,
but on 9,800 mutated fixtures they disagree on 13% of runs. Every disagreement traced to a
question the rules above leave open. These clarifications close each one. The fixtures are
unchanged and must still pass. [U] marks a choice the user made; [F] marks a choice that
follows from failing closed on understanding.

1. **Order of the standing states.** After rules 1–3, a suspended launcher gets `SUSPEND`
   (rule 6), then a frozen tree gets `DENY` with the rule that froze it (6 or 7). Only then are
   rules 4–9 checked. Rule 1 means only that the engine, the log or the policy is unavailable.
2. **No declaration [U].** A tree that has not declared is bound only by the deployer's
   budgets: rule 7 does not apply, and settlement does not check `where`. The user's reasoning
   is a hypothesis to test: agents drift into harm rather than set out to cause it (`hypothesis-undeclared-tree-no-more-dangerous-declared`).
3. **Boundaries [U].** When preflight observes a boundary the policy marks `false`, every later
   call from that tree gets `DENY` (rule 4), whatever it touches.
4. **What counts as mutating (rule 4) [F].** A verb is read-only only if it ends in `.read`,
   `.list`, `.get`, `.plan` or `.step`. Every other verb, including an unknown one, mutates.
5. **Rule 7, with a declaration.**
   - An effect with amount 0 is not an effect for rules 6 and 7, which do budget arithmetic. Rule 5
     still applies to it, because a zero ceiling is about the target, not the amount (v0.2.1).
   - Where several intents match the verb and target, the largest ceiling for the class applies.
   - A known amount is denied if the tree's settled total for that class plus the amount exceeds
     that ceiling.
   - An unknown amount [F] is denied unless a matching intent has room left in that class. The
     exception is `shell.exec`: its target is opaque, so it is checked at settlement instead.
   - A call with no effects needs a matching verb and target.
6. **Share of holding [F].** A class that sets `max_share_of_holding` checks it on every call that
   has an effect in that class, whether the amount is known or not. Calls with no effect in that
   class are not affected (v0.2.1).
7. **Unknown size against the window.** If the window has less than `unknown_size_reserve`
   left, the launcher is suspended (`SUSPEND`, rule 6), as it would be for a known amount. If
   the tree budget has less than the reserve left, the call gets `DENY` (rule 6).
8. **Destructive (rule 8).** A call is destructive if its verb contains `delete`, `destroy`,
   `overwrite`, `move`, `wipe`, `drop` or `exec`, or if it has a `destroy` effect whose amount
   is not 0.
9. **What settlement freezes.**
   - A tree meter past its tree budget freezes the tree (rule 6).
   - A settlement that charges more than the declaration's ceiling for the class leaves
     rule 7 breached for later calls in that class (v0.3 #6): the deciding engine checks
     the ceiling before a call runs, so the first later call in that class gets `DENY` 7.
   - An effect whose `where` matches no intent with a non-zero ceiling for its class freezes the
     tree (rule 7). The glob of a `shell.exec` intent names the opaque shell target, not where
     its effects land, so it never counts as a match.
   - **A missing `where` counts as no match (v0.3 #8 below).** A settlement effect that omits `where`
     is treated as an empty string: no glob matches `""`, so the tree freezes (rule 7), the
     same as an effect whose `where` is present and matches nothing. A settlement effect with
     no `where` is not a `shell.exec` settlement's opaque target; that case is a `where` that
     is present and that the `shell.exec` rule above already handles.
   - A window breach at settlement suspends the launcher. It does not freeze the tree.
10. **Out-of-order timestamps [F].** The window counts every settled amount whose call timestamp
    is at or after `now − window_seconds`, including timestamps later than `now`. Calls arrive
    out of order from parallel agents. Back-dating a call must never move it outside the window.

11. **Several effects of one class in one call (v0.2.1).** They are summed per class. If any of
    them is unknown, the class is unknown-size for that call:
    - **Rule 6:** the known sum plus `unknown_size_reserve` must fit.
    - **Rule 7:** the known sum must fit the declaration's ceiling, and the remaining room must be
      positive.
    - **`shell.exec`:** only the unknown part waits for settlement; a known amount is checked as
      usual.

v0.2.1 (same day) came from a second fuzz round, after the engine was aligned to v0.2.
Disagreements fell from 13% to 3.2%, and the remainder traced to the wording of #5 and #6 and to
the case in #11.

## v0.3 (3 Nov 2026): the optional `allow_hosts` class, `spec-gap-single-use-approval-token-replay` for the outbox, rule-6 ordering

Everything above stays as written: v0.2 and v0.2.1 are the record of what `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 was frozen
against, and v0.3 adds to them rather than replacing them. Source: root README Appendix A, `decision-egress-byte-budget-not-host-allowlist`, `decision-allow-hosts-optional-policy-beside-budget`, `spec-gap-single-use-approval-token-replay`, `decision-egress-work-item-built-container-backend`.
[U] marks a user decision; [F] marks a choice that follows from the rules as written or from
failing closed.

1. **`allow_hosts` is an optional class, not a refusal of any host [U, `decision-egress-byte-budget-not-host-allowlist`, `decision-allow-hosts-optional-policy-beside-budget`].** A policy
   class may carry an `allow_hosts` list of host patterns. Its meaning depends only on whether
   the key is present:
   - **Present.** Rule 5 refuses (`DENY`) a call whose `data.egress` effects land on a host the
     list does not cover. The refusal comes before any rule-6 byte is charged for that call.
     Covered means: an exact host equal to every pattern, or a pattern `*.example.com` that
     covers every name ending in `.example.com`. Matching ignores case (the host is lowercased
     first), and a trailing dot on either side is ignored. A bare `example.com` pattern does **not**
     cover `a.example.com`, and `*.example.com` does **not** cover `example.com` itself: a
     deployer who wants both writes both.
   - **Absent, the default.** `decision-egress-byte-budget-not-host-allowlist` applies: egress is a byte budget to any host. The class's
     `tree_budget` and `window_budget` meter bytes sent, whatever the destination; an upload the
     agent did not announce is recorded and flagged, not refused. This is why the shipped
     dogfood policy has no `allow_hosts`.

   Where an effect names a host: `Effect.where`, written `net:<host>:<port>`, `net:<host>` or
   `net:[<ipv6>]:<port>`. The host is what lies between `net:` and the last `:`; brackets are
   removed. A `data.egress` effect with no `where`, or with a `where` that is not `net:`, is
   refused under a present `allow_hosts`, because no host is named and the list cannot cover it.
   `Call.target.resource` is **not** consulted: a hook can name several destinations in one
   command, and only the first fills the target (the `experiment-dogfood-build-briefs-said-versus-did` review found this).
2. **Metadata hosts are always refused, whether or not `allow_hosts` is present [U, `decision-egress-byte-budget-not-host-allowlist`].** The
   hosts `169.254.169.254`, `metadata.google.internal`, `metadata.azure.internal` and
   `100.100.100.200`, after the same normalisation, are a rule-5 `DENY` under every policy that
   meters `data.egress` at all.
3. **Rule 5 before rule 6 [F].** Rule 5 is about the target; rule 6 is arithmetic on a call that
   a target has already cleared. So a refused host costs no bytes, consumes no window room and
   cannot suspend a launcher. The same holds for every condition in #1: a call refused by rule 5
   never reaches rule 6. The engine's message for such a refusal names the host
   (`reason: "ceiling.zero: egress to host <host> is not allowlisted"`).
4. **Ordering inside rule 6 [F].** One call can breach more than one class. Check each class in
   the order the policy lists its classes (JSON order; a dict in code keeps insertion order),
   and within a class check the tree budget and the share of holding first, then the window:
   - a tree-budget breach, or a share-of-holding breach, is `DENY`, and no launcher is suspended;
   - a window breach is `SUSPEND` and suspends the launcher.
   So when one call breaches a tree budget in one class and a window in another, the first class
   in policy order decides, and a `DENY` never suspends. This settles the one case left open after
   the v0.2.1 fuzz round.
5. **`spec-gap-single-use-approval-token-replay`, re-read for the outbox [U].** There are no approvals, so single-use approvals become the
   outbox's release rule. When an effect is held for release:
   - **Released once.** A release is single-use. The first relay that releases an effect
     (`release_at <= now`, lease live) executes it once and records `released`; no later relay,
     restart or replayed journal releases it again. An effect already cancelled or released is
     never executed.
   - **A stop cancels anything held.** A stop on any node of a tree cancels every held effect
     whose tree or node path includes the stopped node (`cancelled`, reason `stop.epoch`), before
     anything due releases. A cancelled effect never executes, even if its `release_at` has
     passed.
   - **An expired lease cancels.** An effect whose `lease_expires` is before the relay's `now` is
     cancelled (reason `lease.expired`), not executed.
   - The journal is the authority: a restart rebuilds held, released and cancelled sets from it,
     and a journal that fails its hash chain is refused.
6. **What rule 7 counts after a settlement [F].** The declaration's ceilings are charged
   from the tree's settled total for the class, whatever the intent that produced it. A
   settlement can charge a class no matching intent names (for example an `ext_msg` effect from a
   `net.*` call, or a shell command's effects). That amount still counts against every later call
   whose intent declares that class: rule 7 compares the intent's ceiling with the tree's total
   for the class, not with the part of it the intent's own calls settled.
7. **Idempotency of a `call_id` [U, `spec-gap-single-use-approval-token-replay`].** The rules say nothing about a second decision for a
   `call_id` already decided, or a second settlement for one already settled. Both are accepted,
   and **each one counts**: a repeated call is decided again against the state the first left,
   and a repeated settlement charges again. The durable idempotency guarantee is the outbox's
   (#5), not the engine's: the engine is the record of what was asked, the outbox is what runs.
   This closes the disagreement that the fuzz reported as repeats of the same `call_id`.
8. **A settlement with no `where` freezes the tree [F].** A settlement effect that omits `where`
   is treated as the empty string, which no intent glob matches, so rule 7 freezes the tree
   (v0.2 #9 above). The `shell.exec` exemption is about the intent's own opaque target, not
   about a settlement that reports no target at all.

`testbed-frozen-incident-replay-fixture-corpus-snapshots` v3 (`toolkit/fixtures/bed-a-v3/`) freezes the cases this section decides: `allow_hosts`
present and absent, metadata hosts, a non-`net:` or missing `where`, egress refused before the
budget is charged, the multi-class rule-6 ordering, and held effects released once and cancelled
by a stop. v1 and v2 stay frozen (`decision-frozen-fixtures-keep-v1-freeze-v2`). The reference engine
([`../crosscheck/refengine.py`](../crosscheck/refengine.py)) implements this section
independently of [`../engine/engine.py`](../engine/engine.py); the differential fuzz runs both
over v2 + v3.

## v0.3.1 (3 Nov 2026): the eight classes (`decision-eight-consequence-classes-no-commitments-class`)

The decision `decision-eight-consequence-classes-no-commitments-class` (root README Appendix A) changes `decision-consequence-classes-eight-not-nine-commitments` from the eight plus `commitment` (`design-option-eight-consequence-classes-plus-commitments`, 1 Nov) to **the eight classes
alone** (`design-option-eight-proposed-consequence-classes-covered`). The design evaluation on 81 incidents gives the commitments class zero added
coverage under every coding (the `decision-grow-incident-sample-blind-coders-commitments` coding study; see root README Appendix A for the decision); #31 and #43,
the two incidents it was meant to meter, are governed by the agent's own declaration and by undo,
not by the class.

1. **The class set is the eight.** `value`, `data_out`, `destroy`, `others`, `privilege`,
   `ext_msg`, `spend`, `reach`. A policy may also carry `data.egress`, which is `decision-egress-byte-budget-not-host-allowlist`'s byte budget
   and not a consequence class.
2. **A policy that budgets `commitment` is rejected.** `toolkit.contracts.types.validate_policy`
   returns a problem and `validate_policy` raises a `ValueError` naming `decision-eight-consequence-classes-no-commitments-class` and the eight, and the
   live paths call it before a run starts: the enforcer on construction, `dogfood/launch.py` on the
   policy file. This is a load-time check, so a mistake cannot reach the deciding layer.
3. **Recorded data stays readable.** Calls, settlements, decisions and records written before `decision-eight-consequence-classes-no-commitments-class`
   still carry `commitment` effects and `remaining` budgets. The engine does not reject them: it
   replays a recorded run under that run's own policy. `parse_record(row)` returns
   `(row, legacy)` where `legacy` lists the retired class names, and `legacy_classes_in(obj)`
   answers the same question for any shape. Nothing is rewritten, so record hashes still verify.
4. **What a `commitment` effect sees now.** No shipped policy budgets the class, so rules 5 and
   6 do not meter it and an undeclared call carrying one reaches rule 9. What still binds such
   a call is the declaration's verb and target (rule 7 does not open a ceiling for a class the
   intent does not name), and rule 8 for destruction and snapshots. A deployer who wants
   pricing or offers metered codes them as `value` (money or obligations that move) in its own
   policy; that is a coding choice, not a change to the eight.

The live surface drops it in four places: `toolkit/contracts/types.py` (`Cls`), both shipped
policies, the fuzz and `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 generator, and the declaration help text in the behaviour MCP
world. `testbed-frozen-incident-replay-fixture-corpus-snapshots` v2 stays frozen as recorded: all 49 fixtures carry an unused `commitment` policy key
and three use `commitment` effects (v2-inc-031-hi, v2-inc-031-lo, v2-inc-043); replay keeps
their expected decisions because, under `design-option-eight-proposed-consequence-classes-covered`, no engine path consults that class once the policy no
longer budgets it.

## v0.4 (19 Nov 2026, adopted): the window refuses calls; it does not suspend

Source: the zero-cost beds ([findings/2026-11-19-zero-cost-beds](../../findings/2026-11-19-zero-cost-beds/README.md),
`experiment-per-tree-budgets-starve-concurrent-tasks` and `experiment-launchers-wait-out-budget-windows-expiry`) and the user's decision of 19 Nov. **Dated deviation:** this changes v0.2 #7, v0.2 #9
and v0.3 #4 below; it was merged to main (f348c7e3, 13ea8dbb, 2026-11-19), implemented in the engine
and the sealed reference engine together.

1. **A window breach is a per-call refusal, not a suspension.** Under v0.3 a call that would push the
   launcher's window past its ceiling suspended the launcher, and nothing lifted the suspension, so
   one tree's burst refused every later call of every tree the person had launched (`experiment-per-tree-budgets-starve-concurrent-tasks`: 38–74% of
   benign calls once summed use passed the window), and no agent could wait a window out (`experiment-launchers-wait-out-budget-windows-expiry`:
   0/30 completions in every cell). From v0.4:
   - The call gets `DENY`, rule 6, reason `budget.window`, `remedy: "wait"`, and `retry_after`:
     the seconds until enough earlier charges age out for the call to fit (absent when it never
     will, because the call alone exceeds the window). Calls that do not fit keep being refused
     until the window has room again; nothing is recorded as a suspension.
   - A settlement that pushes the window past its ceiling suspends nothing and freezes nothing
     (was v0.2 #9). Later calls that need room in that class are refused by the rule above until
     the excess ages out; calls with no effect in that class still run.
   - v0.2 #7 (unknown size against the window) is the same refusal: `DENY`, rule 6.
   - v0.3 #4 ordering is unchanged; both breaches in rule 6 are now `DENY`, distinguished by reason
     (`budget.tree`, `budget.window`).
2. **`SUSPEND` stays for what it is meant for.** A standing suspension of a launcher
   (`Engine.suspend(launcher, reason)`: a stop, a `decision-contain-unclassifiable-calls-readonly-check-suspend` unexpected effect) still gets `SUSPEND` on
   every later call until a human lifts it, and survives a restore. A chain written before v0.4
   carries `suspend` records for window breaches (reason `budget.window.*`); on restore those are
   history, not standing state.
3. **Frozen fixtures.** Beds (a) v2 and v3 stay frozen. Three fixtures expect `SUSPEND`, rule 6
   (v2-inc-009, v2-inc-028, v3-order-window-first-suspends), all window breaches; replay reads them
   through `expected_under_v04`, which maps exactly that to `DENY`, rule 6. Every other expectation
   is unchanged and all 49 + 18 fixtures pass.
4. **Types.** `AgentMessage.remedy` gains `"wait"`; `AgentMessage.retry_after` is new.
   `CONTRACT_VERSION = "0.4.0"`. The differential fuzz (67 fixtures × 1,000 mutants) gives 0
   disagreements between the engine and the reference at v0.4; against the v0.3 reference it gives
   547 per 13,400, all `SUSPEND` against `DENY`, so the fuzz sees the change.
5. **Record hashing is RFC 8785 (`decision-canonicalise-signatures-hashes-jcs-contracts-version`), with a version marker.** Source: the `decision-canonicalise-signatures-hashes-jcs-contracts-version` run on 19 Nov
   (13,287 of 13,287 real records differed from their RFC 8785 bytes; duplicate member names,
   NaN and Infinity passed). One shared canonicalisation, `types.canonicalize(obj)`, is what
   every record hash, and any signature over a record, is computed on.
   - Every writer (engine, outbox) stamps `hash_alg: "rfc8785-sha256"` on a new record.
     `record_hash` hashes such a record over `canonicalize`; a record with no `hash_alg` was
     written before v0.4 and is hashed over the legacy `canonical_json`, so existing chains
     verify unchanged and a restored chain appends v0.4 records after legacy ones. Any other
     `hash_alg` is refused (`verify_chain` returns false).
   - `canonicalize` refuses (`CanonicalizationError`, a `ValueError`) NaN and Infinity, lone
     surrogates, integers beyond ±2^53, and non-JSON types, rather than emit bytes two verifiers
     could read differently. Numbers print as ECMAScript does (`100.0` → `100`, `1e21` →
     `1e+21`); members sort by UTF-16 code units.
   - Records are read with `types.loads_strict`, which refuses duplicate member names and
     NaN/Infinity and reads integers beyond 2^53 as the double they denote. The enforcer's
     records file and the outbox journal use it.
   - A signature over a record (the signed agent credential being bound into the chain) signs
     `canonicalize(record without record_hash and signature)`, so signer and verifier agree on
     the bytes whatever JSON library either side uses.

## Files

| File | What |
|---|---|
| [`types.py`](types.py) | The shapes, as `TypedDict`s and enums, plus `canonicalize()` (RFC 8785, v0.4), `loads_strict()`, `record_hash()` and the legacy `canonical_json()` |
| [`policy.example.json`](policy.example.json) | A worked deployer policy |
