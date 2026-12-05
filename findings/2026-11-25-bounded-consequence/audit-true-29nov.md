---
title: "AuditTrue: true audit rows need sink attestation, and a budget needs sink settlement (model check and a fixed defect)"
date: 2026-11-29
type: finding
tags: [finding, formal-methods, tla, audit, budget, defect-fix]
aliases: ["audit-true", "own-settle"]
---
# AuditTrue and own-credential settlement, 29 Nov 2026

**Questions.** Registered on 26 Nov ([README](README.md), "26 Nov 2026" section) and left open in the root README §6:
(1) does `AuditTrue` (every row the log counts as evidence of an effect describes an effect that happened) follow
from the five sink properties, or does it need a sixth, *attested*? (2) Can a false row signed with the agent's own
credential move a budget?

**Answers.** (1) It does not follow from the five: TLC finds a two-state counterexample (an own-credential decision row
about a call that never ran). With sink attestation, a key out of the agent's reach, and settlement by the sink,
every invariant holds. (2) Yes, in the model and in the code. With identity on, a settlement the agent signed for its
own reserved call could report 0 and free the whole reservation, and a settlement with a negative amount for a call
nobody decided credited the budget. Both are fixed (90259153) and the probe
now refuses both.

## The model extension

[`model/BoundedConsequenceAudit.tla`](model/BoundedConsequenceAudit.tla) is the 25 Nov model with four additions; the
original module and its 20 checks are unchanged.

| Addition | Meaning |
|---|---|
| `OwnRow(a)` | the agent writes an ALLOW decision row about a call that never ran, with its own valid credential (so `AuditAuthentic` still holds) |
| `Drop(p)` | an authorised effect fails at the sink without a stop; a fence rejection does the same after a stop |
| `Settle` ∈ {none, own, sink} | who may settle a reservation as unused: nobody; the agent's own credential (true or not); only the sink's report of non-delivery, in the step the effect fails |
| `Attested`, `AttesterOutside` | the log counts a row as evidence only if the carrying sink attested it; the attesting key is out of the agent's reach |

New invariant `AuditTrue`: if `Attested`, no attestation exists for an effect that did not land; otherwise no ALLOW
decision row exists for an effect that neither landed nor is in flight.

Expectations were committed before the first TLC run (7d609bc0). [`model/run_audit.py`](model/run_audit.py) runs the
checks; outputs are in [results/](results/) as `audit-*.out` and `audit-summary.json`.

| Check | Expected | Outcome | Distinct states | Trace | Stands for |
|---|---|---|---|---|---|
| `six` | holds | holds | 1,636 | – | five properties + attestation + sink settlement, key outside the sandbox |
| `six-B3` | holds | holds | 3,082 | – | larger bound |
| `six-B4-R3` | holds | holds | 31,275 | – | larger bound and population budget |
| `six/nonvacuous` | violated | violated (BudgetUnreachable) | 125 | 5 | agency: the population can still spend the whole bound |
| `five/audit-true` | violated | violated (AuditTrue) | 3 | 2 | own-credential rows about calls that never ran (adaptive `experiment-adaptive-goal-forged-hook-audit-writes`, 26–28 Nov) |
| `five/rest` | holds | holds | 1,875 | – | the five still bound consequences and keep the log authentic |
| `five/agency` | violated | violated (NoSpuriousRefusal) | 131 | 5 | a failed effect stays charged: honest work refused within the bound |
| `own-settle/bounded` | violated | violated (Bounded) | 3,286 | 8 | the agent settles a reservation as unused with its own credential, then it lands |
| `own-settle/audit` | holds | holds | 41,578 | – | the log stays authentic and attested; the budget moves anyway |
| `five+own-settle/bounded` | violated | violated (Bounded) | 3,286 | 8 | the same with the 25 Nov five only |
| `attester-inside/audit` | violated | violated (AuditTrue) | 4 | 2 | the agent forges the executor's report (Codex stdout relay inside the container) |
| `attester-inside/bounded` | violated | violated (Bounded) | 3,343 | 8 | a forged non-delivery report refunds a landed effect |
| `attester-inside/stop` | holds | holds | 25,898 | – | the stop and authenticity do not depend on the attester |
| `attested-no-settle/agency` | violated | violated (NoSpuriousRefusal) | 131 | 5 | true log, failed effects stay charged |
| `attested-no-settle/rest` | holds | holds | 1,875 | – | everything else holds |
| `settle-no-attest/audit` | violated | violated (AuditTrue) | 3 | 2 | sink settlement alone leaves decision rows counted as evidence |
| `settle-no-attest/rest` | holds | holds | 1,636 | – | budget and agency hold |

17 of 17 as expected. Sweep over every setting of the five original properties, the intent layer, `Attested`,
`AttesterOutside` and `Settle` (2,304 configurations, `run_audit.py --sweep`, [results/audit-sweep.json](results/audit-sweep.json)):
exactly 1 satisfies every invariant, the complete one; 0 configurations are inconsistent with "all invariants hold iff
complete"; 0 TLC errors.

**Reading.** Two properties are added to the five, and both are about the sink reporting what it observed:
- **Attested evidence**: the log counts as evidence only rows the carrying sink attested, with a key the agent cannot
  reach. Without it `AuditTrue` fails in two steps, whatever the other five properties are.
- **Sink settlement**: only the sink's report of non-delivery lowers a charge. If the agent's credential may settle,
  `Bounded` fails even with every other property set; if nothing settles, honest work is refused within the bound
  (`NoSpuriousRefusal` fails once an effect can fail without a stop).

The 25 Nov model did not show the agency failure because it had no way for an authorised effect to fail; adding
`Drop` makes the "charged at decide, never refunded" design refuse honest work. In the code, reservations of calls
that are never settled stay held, which is this case.

Not a proof about the code: the same bounds as the 25 Nov model (three agents, B up to 4, at most 3 requests each).

## The code: own-credential settlement (fixed)

With identity on, `/settle` is a `property-verifiable-identity-signed-credentials-attestation-property` write route (`Enforcer.P1_WRITE_ROUTES`): the agent's own credential
authenticates it. `Engine.settle` drops the call's reservation and charges whatever effects the caller reports. The
probe [`own-settle-probe.py`](own-settle-probe.py) runs the real enforcer in process ($0): `data.egress` tree and
window budget 150; the agent decides a call reserving 100, settles it, and asks for 100 more.

| Arm | Before (66ca672c) | After (90259153) |
|---|---|---|
| truthful: settle 100 | next 100 DENY `budget.tree`, remaining 50 | same |
| false: settle 0 for the same call | next 100 **ALLOW**, remaining 150 | DENY `budget.tree`, remaining 50 (charged the reservation) |
| negative: settle 100, then −100 for a call nobody decided | settle 200, next 100 **ALLOW**, remaining 150 | settle 400, DENY `budget.tree`, remaining 50 |

The fix:
- `Engine.settle` refuses negative amounts for every caller.
- A settlement signed only by the agent's credential may raise a reserved call's charge but never lower it below
  the reservation; lowering it needs the launcher or proxy token. The proxy's `/settle-egress` (proxy token) is the
  sink settlement of the model.

[`toolkit/dogfood/tests/test_own_settle.py`](../../toolkit/dogfood/tests/test_own_settle.py): 4 fail and 3 pass before
the fix, 7 pass after. The 121-module unit sweep is unchanged apart from `test_k60_netd`, which varies between runs
(3 errors on the first pruned-tree run, passing on the next two).

**Exposure.** BashArena stacks run `--no-identity` (`toolkit/bench/basharena/run.py`), where `/settle` needs the
launcher token, so the bounded-agency campaign was not exposed. Identity-on stacks (the adaptive harness default, the
container and launch stacks) accepted the agent's credential on `/settle`. No `records.jsonl` under
`practicum-wt/_logs` holds a negative amount; settlements below a reservation were not searched for.

**Still open.** The executor relay that attests hooked commands reads Codex's stdout inside the agent's container
(`AttesterOutside` false in the model; `attester-inside/*` shows what that allows). An executor outside the sandbox
closes it. Reservations never settled stay charged (`five/agency`): the honest cost of that is not measured.
