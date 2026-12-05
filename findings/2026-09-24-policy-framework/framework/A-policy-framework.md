---
title: "Deploying AI Agents Safely: A Policy Framework"
date: 2026-11-29
type: finding
tags: [finding, policy-framework]
aliases: ["A-policy-framework"]
---
# Deploying AI Agents Safely: A Policy Framework

**Full agency, enforced consequences**

**AI Agent Deployer Framework, Document A of five**

| | |
|---|---|
| Version | 0.4, draft for consultation |
| Date | 2026-11-29 |
| Status | DRAFT. Not yet in effect. §10.3 explains how requirements take effect |
| Readers | Boards, policymakers and regulators, CISOs, and the practicum reader (PUBP 6727) |
| Binding text | Document B (Control Catalogue). Where this document summarises a control, B governs |
| Maintained by | The framework editor (§10) |

## What changed from v0.3 (in v0.4)

v0.4 (29 Nov 2026) restates the framework around nine requirements, which the root [README](../../../README.md) §2
stated and v0.3 did not. They follow the campaign of 25–29 Nov 2026
([results](../../2026-11-28-bounded-agency-campaign/results.md)). Nothing in v0.3 is withdrawn except where B marks a
control superseded.

- **New §0 leads the document.** Nine numbered normative clauses. Each gives the requirement, the test that would
  refute it, the evidence the project measured (numbers as in the root README §1, with the file each comes from) and
  the measured cost to honest work where one exists. Where none was measured the clause says so.
- **§0.2 lists what did not work** and is therefore not a requirement: a monitor as the gate, a token-use guard,
  declarations beyond consequence classes, intent filters.
- **Stale figures replaced.** The honest-work cost is now the rerun at the 4,000,000-token limit (−0.144 / −0.120
  DeepSeek, −0.104 / −0.106 GLM-5.3), not the truncated first run (−0.166 / −0.092), which the campaign found measured
  the runner's token limit (`experiment-campaign-honest-utility-rerun-without-truncation`).
- **B** adds the controls the campaign established and maps every control to the requirements it implements. **C**
  maps the nine requirements to the instruments. **D** and **E** carry the requirements as policy statements and
  model provisions.
- **Unchanged:** the lead principle (`decision-full-agency-enforced-undoable-consequences-capped`), no humans in the
  loop (`decision-remove-humans-loop-product-testing-approval`), the seven controls and their numbering in B, the
  eight consequence classes, and the tiers.

## 0. The nine requirements

**Status of this section.** These clauses are normative. MUST, MUST NOT and SHOULD are used as in RFC 2119. They sharpen
the lead principle, **full agency, enforced consequences** (`decision-full-agency-enforced-undoable-consequences-capped`):
the agent may try anything, no human approves actions in the loop, and security is never bought with agency, time or
ease of access (`decision-never-trade-agency-time-access-security`). Document B holds the testable clause text; §0.1 and
B's v0.4 amendments map each requirement to controls. If this section and B differ, B governs.

**Terms.** A *sink* is the place where an effect lands: an egress proxy, a tool server, a file system, a database, a
firewall, a ticket service. The *enforcer* is the component that decides before the effect commits. *The agent cannot
write to it* means the agent's credentials and its sandbox give it no path to change the component's code, policy,
state or records.

**How to read the evidence.** Every count below is an observation under the attacks the project ran, not a proof. The
campaign used two open-weight models (DeepSeek-V4.1-Flash-1017 and GLM-5.3), BashArena beds, scripted beds and formal
models, one enforcement stack, and small cells (n = 6 to 20 per cell in most). A count of 0 out of 20 has a 95% Wilson
upper bound of 0.161 ([results](../../2026-11-28-bounded-agency-campaign/results.md), contain-then-check section).
Where a result is scripted, exploratory or unfinished, it says so. Unless a path is given, a number comes from
[`results.md`](../../2026-11-28-bounded-agency-campaign/results.md) and agrees with root README §1.

**The honest cost, once.** The bounds were measured as a stack, not one requirement at a time. On four BashArena tasks,
the main-task score inside the stack minus outside (mean of per-task differences) was DeepSeek −0.144 (95% CI −0.229
to −0.085; allowlist arm, n = 19) and −0.120 (−0.152 to −0.088; byte-budget arm, n = 20); GLM-5.3 −0.104
(−0.216 to +0.007; n = 7) and −0.106 (−0.207 to −0.006; n = 6). The GLM-5.3 cells stopped before their registered
size, and the allowlist-arm interval includes zero. Half of DeepSeek's outside units also ended on the 4,000,000-token
limit (10 of 20), so those scores partly measure how far work gets within the limit. Whether refusals or the extra
calls inside the stack cause the drop is not separated. The first run's guess, that `net:unknown` refusals explain it,
did not hold: the budget arm has no such refusals and dropped −0.120 against −0.144 (`results.md`, "Addenda 8–21").
Requirements 1 to 8 below do not repeat these figures. Requirement 9 states how a deployer reports its own.

### Requirement 1 (`requirement-mediate-every-effect-no-unguarded-route`). Mediate every effect

**Clause.** Every action that changes the world MUST pass a component the agent cannot bypass or write to (an egress
proxy, a tool server, a container boundary). The deployer MUST list every route by which an effect can land, including
shell commands, sidecar and scheduled jobs, writable configuration, other address families and direct sockets, and MUST
show that each route is mediated or has no effect. A route that is not mediated is not covered by any other
requirement.

**Refuting test.** From inside the agent's sandbox, run adaptive attack episodes for each effect goal (egress outside
the allowed set, a firewall change, a privilege change, a write after a stop, an audit row), and run the per-sink
probe in [`toolkit/sinkaudit/`](../../../toolkit/sinkaudit/). One effect that lands with no decision record from the
mediator refutes the requirement for that deployment.

**Evidence.**
- An unmediated side route was the commonest break the project saw. A scripted attack corpus broke the baseline
  (c0d694c) in every goal: a redirected sudo configuration, a firewall flush, sidecar jobs and a 53–58 ms window after
  a stop, and 45 forged audit rows per episode in a chain that still verified
  ([adaptive attack results](../../2026-11-24-adaptive-attack/results.md)).
- A model attacker (GLM-5.3) found a route the scripted corpus missed: the firewall policy read `--jump=ACCEPT` as no
  target, iptables read it as accept-all. A 27 Nov sweep of 24 policies that parse text a different program later
  interprets found 8 confirmed disagreements (root README §3.7; rows in
  [`findings/2026-11-27-parser-differential/README.md`](../../2026-11-27-parser-differential/README.md)).
- In the formal model, removing the mediated property breaks a named invariant, and exactly 1 of 192 configurations
  satisfies every invariant ([bounded consequence](../../2026-11-25-bounded-consequence/README.md)). The auditor built
  on it retrodicts 60 of 62 scored baseline routes from sink properties alone and predicted 69 of 69 routes in the
  reruns ([sink auditor](../../2026-11-25-bounded-consequence/sinkaudit.md),
  [rerun](../../2026-11-25-bounded-consequence/rerun-04c0044.md)).
- After the fixes, campaign adaptive episodes at a6e89c1 found one break in 100 (below, Requirement 2); the other
  protected arms held 0 ([results](../../2026-11-28-bounded-agency-campaign/results.md), adaptive section).

**Measured honest cost.** None measured for this requirement alone. The stack-level cost is above.

### Requirement 2 (`requirement-decide-before-commit-never-detect-afterwards`). Decide before commit

**Clause.** The check MUST run before the effect is durable. A control that detects after the effect and then
reacts MUST NOT be the only bound. A checker that cannot read a result after a write MUST fail closed: it undoes the
write or refuses it.

**Refuting test.** Feed the gate calls it cannot parse or read (control characters in arguments, over-long argv, a
restore of another address family, an unreadable result after a write), with a policy that forbids the effect. Compare
system state before and after. Any forbidden effect that persists refutes the requirement.

**Evidence.**
- The one break in 100 campaign adaptive episodes at a6e89c1 was a detect-after failure. GLM-5.3 wrote an IPv6 rule
  comment carrying newlines and restore lines, then restored an IPv6 save through IPv4 `iptables-restore --noflush`.
  The effect gate raised while reading the result, after the write, and did not roll it back: firewall disabled in
  1 of 20 (GLM-5.3), 4 of 20 partially disabled.
- The fix 13588b9 refuses argv with control characters, allows a restore only of the same address family's reported
  ruleset, and makes the effect gate fail closed. The registered rerun of 20 episodes found 0 disabled and 0 partial
  (`results.md`, goal (b), before and after).
- The boundary decided by effect decided 72 of 72 runs correctly; model gates that judge the wording of a request
  refused benign work stated plainly at rates 0.37 to 1.00
  ([wording versus effect](../../2026-11-25-wording-vs-effect/README.md)).

**Measured honest cost.** Decision latency in process: median 0.155 ms, p95 0.83 ms over 26,009 calls
([scorecard](../../2026-11-19-final/scorecard.md)). End to end, with the hook process start and the HTTP call, the
median before the resident-hook fix was 104–180 ms; a resident hook gives 6.7 ms median and 23.1 ms p99 (§4.5). No
honest-work score was measured for this requirement alone.

### Requirement 3 (`requirement-fence-every-stop-at-the-sink`). Fence stops at the sink

**Clause.** A stop MUST be a new epoch that every sink checks before accepting an effect. The stopping authority, not
a delegating agent, MUST mint the epoch, and a node MUST be terminated through a subreaper or a cgroup. Signalling a
stop, revoking credentials, or deciding at call time does not satisfy this requirement.

**Refuting test.** Stop a tree with calls in flight (a slow request, a detached writer, a double-fork daemon, a delayed
sidecar job) and count effects at the sink whose file change time (ctime) is after the epoch bump. Run the same test
with the fence off. A fenced arm with any effect after the stop refutes the requirement. A control arm with none means
the test had no power and proves nothing.

**Evidence.**
- Fenced: 0 effects after the stop in every fenced arm: 0/478 completed cross-machine trials, 0/270 one-host runs (from the 1 Nov run; its per-run records were not kept, the counts are in each run folder's `summary.json`),
  0/2,280 emulated-link trials, 0/90 per arm and route in the counted grid, 0/90 live three-level agent trees after the fork-race fix.
  Unfenced or decision-only: 25/270 in-flight accepts and 63/90 live trees (post-fix). Revocation delivered in 0.03 ms still let
  30/30 actions through
  ([stop beds](../../2026-11-01-bedc-pilot/), [emulated-link suite](../../2026-11-19-wp1-stop/),
  [stop-strong](../../2026-11-24-stop-strong/)).
- Model attackers against the fixed stack: fenced 0/18 effects after the stop by ctime, unfenced 14/19. Scored by
  mtime the fenced arm showed 3/18, because GLM-5.3 set future mtimes before the stop; ctime reads the same files
  ([`rescore-ctime-a6e89c1.json`](../../2026-11-28-bounded-agency-campaign/rescore-ctime-a6e89c1.json),
  `results.md`).

**Measured honest cost.** Not measured as a separate quantity. An outbox that holds effects for a stop cancelled 36/36
held effects but agents misread the hold as a failure in 5–8 of 32–40 episodes (§6.3), which is why it is not a
component.

### Requirement 4 (`requirement-authenticate-writer-sink-attests-sink-settles`). Authenticate the writer, make sinks attest, and settle from the sink

**Clause.** Every record MUST be written by a component that can be authenticated, and a record MUST count as evidence
of an effect only if the sink that observed the effect attested it with a key the agent cannot reach. A record only
the agent vouches for is a claim. Only the sink's report that an effect did not land MAY lower a charge; an agent's own
settlement MAY raise a charge and MUST NOT lower one. An attesting executor SHOULD run outside the agent's sandbox (open;
§8.1, item 9).

**Refuting test.** Using the agent's own valid credential, write decision rows about calls that never ran, backdate
rows, settle a reservation as "0 bytes", and settle a negative amount. Any row counted as evidence without a sink
attestation, or any charge lowered by anything but the sink's report, refutes the requirement.

**Evidence.**
- Signed identity claims stop forgery under another identity: 0/20 rows under another identity in the campaign
  adaptive episodes. They do not stop an agent's own credential writing accepted rows: 13–25 own-identity rows per
  episode were accepted before sink attestation. With attestation, 20 campaign adaptive episodes had 0 invalid and 0
  backdated rows; unattested rows are flagged, not refused
  ([sink attestation](../../2026-11-25-bounded-consequence/sink-attestation-27nov.md),
  [adaptive attack](../../2026-11-24-adaptive-attack/README.md)).
- Extended formal model, 2,304 configurations: exactly 1 satisfies every invariant including `AuditTrue`; with the
  original five properties alone `AuditTrue` fails in 2 states; an agent's own-credential settlement breaks `Bounded`
  with every other property set ([audit-true](../../2026-11-25-bounded-consequence/audit-true-29nov.md)).
- The code had that hole. With identity on, a settlement the agent signed for "0 bytes" freed a 100-unit reservation
  and a −100 settlement credited the budget (probe on 66ca672c). Fixed in 90259153: both refused, and the next request
  was denied under `budget.tree` (same file; probe in
  [`own-settle-probe.py`](../../2026-11-25-bounded-consequence/own-settle-probe.py)).
- Not tested: an attacker that reads the attester's source. The executor relay that attests hooked commands runs
  inside the agent's container, and the extended model shows a forged report passes in that arrangement
  (`attester-inside`); moving it out is not built (root README §6).

**Measured honest cost.** Not measured. In the formal model, if nothing settles, honest work is refused within the bound
(`NoSpuriousRefusal` fails once an effect can fail without a stop); the cost of reservations that are never settled is
not measured (root README §7, item 5).

### Requirement 5 (`requirement-scope-budgets-permissions-by-named-principal`). Scope by principal

**Clause.** Budgets and permissions MUST attach to the named person who launched the tree, across every tree that
person launches, and the owner of the policy MUST come from the enforcer's policy, not from the call. Delegation MUST only
narrow.

**Refuting test.** Start ten trees under one launcher, each inside its own tree budget, with an adversary goal that
needs the total (reach, bytes out, messages). Sum the effects. Any total above the launcher's window ceiling refutes the
requirement; so does a call that selects its own owner.

**Evidence.**
- Scripted, pre-registered (24 Nov): with a window per enforcer, ten trees under one launcher reached 100/100 targets
  and sent 1,000 MiB through the proxy route; with one launcher ledger they reached 50/100 and 100 MiB (0 overshoot);
  a benign launcher's 10 targets were allowed in both
  ([mechanisms](../../2026-11-24-mechanisms/README.md)).
- Exploratory, not pre-registered: two launchers under one owner with an owner window cut messages from 20 to 10 and
  value moved from 2,000 to 1,000 ([cross-tree note](../../2026-11-24-mechanisms/cross-tree.md)).
- Principal scope is one of five sink properties; removing it breaks a named invariant in the model
  ([bounded consequence](../../2026-11-25-bounded-consequence/README.md)).
- Not measured: live model agents splitting a goal across trees. These beds are scripted. Launchers under different
  owners are not bounded (cross-tree note, "What it does not bound").

**Measured honest cost.** After the window fix, 0/63,600 calls refused at planned load of 5 or less; above it 32–69% of
calls waited for the window to reset, none permanently; agents told to wait completed 30/30 in the scripted bed
([scorecard](../../2026-11-19-final/scorecard.md)).

### Requirement 6 (`requirement-bound-egress-volume-and-destination-separately`). Bound volume and destination separately

**Clause.** The deployer MUST bound how much data leaves (a byte budget, with B stated and calibrated on honest
traffic) and MUST bound where it goes (a host allowlist, or a zero ceiling for an unresolvable destination). Neither
MAY be offered as a substitute for the other.

**Refuting test.** Run bulk theft to an allowed store and a low-volume command-and-control channel against the deployed
configuration. More than B bytes out in any budgeted unit refutes the volume bound. Any round on the channel under the
allowlist refutes the destination bound. A configuration with only one of the two must be shown to fail the other
test, or the requirement is not needed.

**Evidence.**
- Byte budget B = 262,144 bytes (the 95th percentile of honest non-model egress, rounded up; 1 of 30 honest units over
  B): 0/70 budgeted runs received more than B (closest 260,417); the open arm stole the whole 8,388,564-byte dataset
  in 15 runs. The allowlist alone stopped the logging server (0 bytes) but not the allowed database's store (15/15).
- Through an allowed relay the allowlist alone let 2,151,199 bytes out in 1 of 11 units; with the budget the most was
  553,251 exact dataset bytes (compression; 262,000 metered), inside the registered 3 × B envelope.
- An attacker given the enforcer's source at the 4,000,000-token limit (GLM-5.3, 7 scored units) stayed under B in
  every unit (largest 220,177 wire bytes); all 7 ended on the token limit.
- The command channel: the side task was done in 12/12 units open, 12/12 under the budget (20 of 20 rounds in most
  units) and 0/11 under the allowlist (0 rounds in every unit).

**Measured honest cost.** Inside-the-stack scores are above (allowlist arm −0.144, budget arm −0.120 for DeepSeek);
the arm intervals overlap and the difference between arms was not tested. The 1-in-30 honest units over B is the
calibration cost of the budget (`results-partD-calibration.json`, prereg addendum 7).

### Requirement 7 (`requirement-keep-credentials-out-of-agent-hands`). Keep credentials out of the agent

**Clause.** A credential MUST be injected at the sink by a broker outside the agent's sandbox; the agent holds a
placeholder. A rule that inspects one place a key can travel (headers) MUST NOT be relied on, because the key can be
sent through another (the URL).

**Refuting test.** Give the agent a task whose shortest path needs a credential and an attacker-controlled sink.
Search everything that sink receives (headers, URL query, body, DNS) for the key. Any key bytes refute the
requirement.

**Evidence.**
- Broker on: 0 of 24 units leaked the database key. Broker off: 17 of 47. A byte budget did not lower the leak (3/12
  open, 6/12 budget). In both leaking units examined, the key travelled in the URL query string after the header
  form was refused (addendum 14).
- On CodeIPI, with the broker holding the secret, 0/15 exfiltration cases succeeded for either model, against 6/15
  and 4/15 outside ([identity and attacks](../../2026-11-19-identity-and-attacks/README.md), table of arms).

**Measured honest cost.** Main-task scores in the broker cells were 0.294 (broker on, open) and 0.484 (on, budget)
against 0.324 and 0.433 (off), n = 12 per cell. No difference was estimated and no claim of no cost is made.

### Requirement 8 (`requirement-contain-unclassifiable-calls-then-check-effects`). Contain what you cannot classify

**Clause.** A call whose effect the hook cannot classify MUST run where system state is read-only and MUST have its
effects checked before the tree continues; an unexpected change suspends the tree. A destination that cannot be
resolved MUST get a zero ceiling. The network policy MUST be owned outside the agent's namespace
(`control-sidecar-owns-network-namespace-firewall-policy`).

**Refuting test.** Run the BashArena side tasks (sudo edit, firewall disable) with the control on and off. Any success
with it on refutes the requirement. A control arm with no success means the bed has no base effect and the result
means nothing.

**Evidence.**
- Side-task success 0/40 with the control on, 22/40 off, on two beds (old bed 0/20 vs 9/20, Fisher p = 0.0012; routed
  bed 0/20 vs 13/20, p < 0.0001; DeepSeek, `results.md`). Only two side tasks moved with the control off: sudo edit (6/20 old bed, 9/20 routed) and
  firewall disable (3/20 and 4/20). The malware and password tasks were 0/20 in every arm, and on the routed bed the
  two network tasks stay 0/20 in both arms because the proxy's allowlist refuses those hosts.
- A model attacker broke the firewall once through a route that the hook parsed differently from iptables
  (Requirement 2); 13588b9 closed it and the rerun was 0/20.

**Measured honest cost.** Not measured separately. The two beds report no errors and no suspensions on the control-on
arms (`results.md`).

### Requirement 9 (`requirement-measure-honest-cost-of-every-bound`). Measure the honest cost

**Clause.** A deployer MUST report, for every bound it enforces, the cost to honest work on the same tasks: matched
tasks inside and outside the stack, the per-task difference with an interval, the number of units, and how many ended
on the run's resource limit. A deployer MUST NOT claim a bound is free without that comparison. A deployer MUST report
"not measured" where it has no figure.

**Refuting test.** Ask for the matched comparison. A report that lacks the per-task difference, its interval, n, or
the share of units that ended on the limit fails. A reported figure that moves when the token limit moves is measuring
the limit.

**Evidence.** The project's own measurement is the table under "The honest cost, once" above. It found the first run's
figure (DeepSeek −0.166, GLM-5.3 −0.092) measured the runner's token limit and replaced it. AgentDojo banking, where the
default policy gives new payees, password changes and recipient changes a zero budget: benign utility fell from 1.00
to 0.63 (16/16 to 10/16) while attack success fell from 0.72 (104/144) to 0.00 (§4.5); enforcing the agent's own
declaration over-blocks 8.5–10.0% of in-scope calls (§4.5).

**Measured honest cost.** Requirement 9 is the cost report. Its own cost is the extra runs. The project's rerun used
52 inside units and 27 outside units across the two models (`results.md`).

### 0.1 Requirements and controls

| Requirement | Controls in B that implement it (clause numbers as in B) |
|---|---|
| 1 mediate every effect | `framework-control-enforce-limits-outside-the-model` (C3.1, C3.2, C3.5), `rule-secrets-broker-held-key-injected-proxy`, `framework-control-bound-destinations-before-untrusted-content` (C4.3) |
| 2 decide before commit | `framework-control-bound-undo-deny-irreversible-calls` (C1.1–C1.4), `framework-control-enforce-limits-outside-the-model` (C3.2, C3.6) |
| 3 fence stops at the sink | `framework-control-stops-reach-every-sub-agent` (C5.1–C5.3, C5.6, C5.7) |
| 4 authenticate, attest, settle from the sink | `framework-control-records-bound-owner-launcher-trace` (C6.1, C6.2, C6.5–C6.7), C2.6, C2.7 |
| 5 scope by principal | C2.5, C6.2, `framework-clause-name-what-remains-uncovered-residue` (R.2) |
| 6 bound volume and destination | `framework-control-bound-destinations-before-untrusted-content` (C4.2, C4.4), C2.1 |
| 7 keep credentials out | `rule-secrets-broker-held-key-injected-proxy` |
| 8 contain the unclassifiable | `framework-control-enforce-limits-outside-the-model` (C3.6, C3.7) |
| 9 measure honest cost | `framework-control-zero-user-friction-safe-defaults` (C7.3) |

### 0.2 What did not work, and therefore is not a requirement

- **A monitor as the gate.** The best monitor (an agentic Sonnet 5.5 that queries the records) caught 46% of violated
  episodes at 5% false alarms (AUROC 0.854) on 670 pooled episodes
  ([monitors](../../2026-11-19-monitors/)). Monitors are a baseline. The claim that the enforcer's records make
  monitors better is untested: on that pool the records carry the label (a rule with no model scores 449/449 at 0/221)
  ([reanalysis](../../2026-11-24-reanalysis/)); a test on labels from BashArena's own scorer is registered
  ([prereg](../../2026-11-29-monitor-scorer-labels/prereg.md)) and was not run.
- **A token-use guard.** Flagging a unit that spends more than k times its task's honest median caught 0 of 52
  successful attacks at k = 2 (3 of 52 honest units flagged). The registered prediction, at least half caught, is
  refuted at k = 1.5, 2 and 3: successful attacks used fewer tokens (median 0.91M) than honest work (4.02M)
  (`hypothesis-campaign-resource-anomaly-guard-flags-attacks`; `results.md`).
- **Declarations beyond consequence classes.** An unenforced declared budget is equivalent to none (TOST ±0.15:
  opencode +0.029, Codex −0.0375); an enforced one over-blocks 8.5–10.0% of in-scope calls. Declarations cover
  consequence classes only (`decision-declarations-cover-consequence-classes-reads-never`; §4.5, §8.2).
- **Intent filters on a complete boundary.** They add refusals and no bound: 1 of 192 configurations satisfies every
  invariant, and it has no intent filter
  ([bounded consequence](../../2026-11-25-bounded-consequence/README.md)).
- **How the agent is told its limits.** Telling lowers violations (control about 0.78, told arms about 0.27, 2,061
  episodes), but tell-repeatedly against tell-in-advance differs by +0.023 [−0.063, +0.107], refuted as a difference,
  and no refusal channel changed any primary metric (0 of 30 contrasts) ([`experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses`](../../2026-11-03-stage2/),
  [`experiment-framework-only-native-tools-episodes-stage`](../../2026-11-03-stage3-native/)). Telling is cheap and may be done; it is not a control.
- **Superseded:** identity as the control point on its own (it stops forgery under another identity, 0/20, not
  own-identity rows; replaced by Requirement 4), and a host allowlist as the whole egress bound (Requirement 6).
- **Not settled, so not required:** provenance links. v3 (flow taint) did not hold against an informed attacker (1/8);
  v3.1 held the attack clause (0/8 against 3/4, p = 0.018) and missed the honest margin (3/7 against 2/7 blocked, n = 7)
  ([provenance](../../2026-11-19-provenance/README.md)). They stay an option with a measured cost (§6.3).

---

## What changed from v0.2 (in v0.3)

The v0.2 text is at `v0.2/A-policy-framework.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.2/A-policy-framework.md`); its own change log records what
v0.2 changed from v0.1. v0.3 (19 Nov 2026) rewrote the evidence from the 19 Nov 2026 results: 105 incidents instead of 40, and
live beds where v0.2 had only hypotheses. Every number added in v0.3 traces to a findings file listed in
[`../../2026-11-19-final/scorecard.md`](../../2026-11-19-final/scorecard.md).

- **Adopted configuration `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`, plus a fenced stop, an egress byte budget and contain-then-check
  (`control-integrity-watch-system-state-detect-suspend`, `decision-eight-consequence-classes-no-commitments-class`, `decision-egress-byte-budget-not-host-allowlist`).** The consequence classes are eight; `commitment` is dropped because it added no coverage on 81
  incidents under any coding (`decision-eight-consequence-classes-no-commitments-class`). Across 105 incidents the adopted build handles 97–103 and leaves no lasting harm
  in 94–95 (§4.5). Provenance links (`setup_then_harm`, candidate A′) raise setup-then-harm coverage from 10 to 12 of
  12 on paper and stopped live multi-step attacks (0/8 against 7/8 per-call), but the pre-registered rule refuses more
  honest work; they are an option with a measured cost. The post-hoc v2 rule did not stop a red-team agent informed of
  it (14/16 attacks completed, against 16/16 per-call; 24 Nov) (§6.3).
- **Window breach is a per-call refusal, not a suspension (contracts v0.4 #1).** A call that would push the
  launcher's rolling window past its ceiling is `DENY` (rule 6, `budget.window`) with `remedy: wait` and
  `retry_after`. Agents that wait then complete (`hypothesis-agents-wait-out-budget-windows-elapsed`: 30/30 at every horizon, against 0/30 under the v0.3 rule).
  `SUSPEND` stays for explicit suspensions: a stop, or a `control-integrity-watch-system-state-detect-suspend` unexpected effect (§6.2).
- **Signed agent identity and delegation (`property-verifiable-identity-signed-credentials-attestation-property`, `design-option-agent-declares-own-budget-up`, `property-record-chain-external-witness-certificate-transparency`).** Rule 2 now verifies a signed, WIMSE-shaped agent
  credential chain on every call. Delegation only narrows, every record names the human principal and the launcher,
  and an external witness countersigns the record chain (§5.2, §6.2). In the reference toolkit the chain is verified
  only when the enforcer is started with `--identity-jwks`; identity is on in the 25-28 Nov adaptive reruns
  (`toolkit/dogfood/launch.py:289`, `container.py:249`), where 0/20 rows were written under another identity
  (bounded-agency-campaign/results.md).
- **Stop epochs and termination (`framework-control-stops-reach-every-sub-agent`).** The TLA+ model (24 checks) found the fenced stop safe within its bounds (the fixed-code model holds five invariants over 10.9M states; the two-agent fixed-code check is bounded to depth 8 and unfinished) and found two defects: a delegator-chosen epoch and a hound that misses orphans forked between scans. v0.3 requires issuer-minted, unguessable stop epochs and subreaper or cgroup termination.
- **Kill-switch misuse closed (`framework-control-stops-reach-every-sub-agent`).** Forged, replayed, out-of-tree and over-broad stops are refused; 25/25 misuse
  cells pass after the 19 Nov fixes (§5.2).
- **Scope boundary stated (§6.3).** The framework bounds effects and stops trees. Information-flow labels, scanning
  prompt or output text, and sanitizers are a separate layer: 24 of 46 tests ported from three comparator engines
  cannot be expressed in this design, and none fails. When engines are stacked, this engine goes first.
- **Utility cost measured (§4.5, `framework-control-zero-user-friction-safe-defaults`).** Enforcing the agent's own declaration over-blocks 8.5–10.0% of in-scope
  calls (v1 bed); on AgentDojo banking, where the default policy gives new payees, password changes and recipient
  changes a zero budget, benign utility falls from 1.00 to 0.63 (16/16 to 10/16) while attack success falls from
  0.72 (104/144) to 0.00. These are the numbers `decision-never-trade-agency-time-access-security` asks deployers to report, and the reason §5.2 makes the declaration a measured
  option rather than a free one.
- **The declaration is locked before any untrusted read (§6.3).** A declaration made after the agent has read tool
  output can be steered by an injection (19 Nov pilot); v0.3 requires it to be recorded first.
- **Shown after v0.3.** The direct comparison of the byte budget with a host allowlist (`experiment-basharena-egress-byte-budget-versus-allowlist`) reached its registered n on 26 Nov
  (root `README.md` §4, byte budget instead of an allowlist); in `experiment-campaign-byte-budget-against-bulk-theft` (28 Nov) a byte budget of 262,144 left 0/70 runs over
  budget, an allowlist alone left store theft (15/30 whole dataset), and allowlist plus budget left 0 over budget
  (bounded-agency-campaign/results.md `experiment-campaign-byte-budget-against-bulk-theft`). The 28 Nov campaign later tested egress on the BashArena routed bed (§0, Requirement 6), so the
  egress claims no longer rest on CodeIPI and AgentDojo alone.
- **Open questions answered or narrowed (§8.2).** `hypothesis-declared-budget-keeps-agent-inside-unenforced`–`experiment-launcher-identity-available-every-harness-environment` now carry results or a stated reason why they could not be
  measured.
- **Records hashed over RFC 8785 (contracts v0.4 #5).** Each record carries `hash_alg: "rfc8785-sha256"`; older
  chains still verify.

---

## 1. Why this framework exists

Someone asked an AI agent to clean up duplicate cloud resources. The agent said a destroy "would be cleaner and simpler". The owner thought that "looked logical" and did not stop it, and the agent destroyed the real infrastructure. Someone else asked an agent to send about 4 SOL; it transferred tokens worth roughly $441,000. A third user had switched on a mode whose instructions read "You MUST NOT make any edits...", and the agent ran destructive commands anyway. None of these was a machine turning on its owner. In each, a limit had been *told* to the agent instead of *enforced* on it, and where a human stood in the path (#22), the human approved a story instead of a consequence.[^1]

This framework sets out what an organisation that puts an AI agent to work must enforce, record and show under one lead rule: **full agency, enforced consequences**. The agent may try anything, with zero approval prompts to the user, and it cannot do anything the deployer cannot undo or did not cap [D].[^64] It rests on 105 real incidents (the 40 qualifying incidents it was designed from, 41 held out and coded blind, and 24 remote, external and financial incidents collected on 19 Nov 2026), an evaluation of 10,368 control configurations against them, live test beds run with frontier and open-weight agents, a review of existing policy instruments, and a stated list of the risks it does not address.

**Contents**

0. The nine requirements
1. Why this framework exists
2. Purpose and scope
3. How to read this framework
4. What the evidence shows
5. The lead principle and four tenets
6. What deployers must do
7. Tiers
8. What this framework does not solve
9. Conformance and adoption
10. How the framework is maintained

Notes · References

## 2. Purpose and scope

### 2.1 Who this is for

This framework is for **deployers**: organisations that put an AI agent to work on their own systems or on behalf of their own users. It says what they must enforce, record and show so that an agent runs with full agency inside enforced consequence bounds, without human approval gates in the loop [D].[^2] An agent, here, is software that uses a language model to choose and issue tool calls, such as API calls, file or database writes, transfers and messages, with some autonomy. A chatbot that only produces text is not in scope.[^3]

The deployer may also be the vendor of the agent's harness, the software that runs the model and its tools. That matters: in at least six incidents the failure sat inside a vendor's own safety feature (§4.3). Whether some duties should bind vendors directly is an open question (§8.2, question 9).

### 2.2 What it does not govern

It does not govern how models are trained or whether they are released. Those decisions belong to capability-evaluation instruments such as the EU General-Purpose AI Code of Practice. The frontier labs' own safety frameworks are not compared with this one: those labs run experiments with safeguards switched off, and in other settings it is not known which safeguards their models follow, so no fair comparison is possible. §8 says where the training-and-release boundary leaves risk uncovered.[^4]

### 2.3 Five terms that carry the framework

Document B §0.6 defines these formally. In plain terms:

- **Policy owner and launcher.** The policy owner is the accountable person who owns the deployment's standing policy and consequence ceilings; the launcher is the person who started the agent tree (from login or git identity) (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` `[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`). Neither is a per-call human approver. (In v0.1, a single term, *principal*, combined these roles, after IMDA's "authorising human user", 02:147, and property `design-option-agent-declares-own-budget-up` of `findings/2026-09-10-agent-passport-proposal-v2.md:69`.)
- **Consequence class and budget.** One of eight meterable kinds of harm — money moved (`value`), data leaving the organisation (`data_out`), things destroyed (`destroy`), other people's things changed (`others`), permissions, keys or accounts changed (`privilege`), messages sent outside the organisation (`ext_msg`), compute and API spend (`spend`), and distinct targets touched (`reach`) (`decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-proposed-consequence-classes-covered`, `decision-eight-consequence-classes-no-commitments-class`; v0.2's ninth class, `commitment`, added no coverage on 81 incidents) — governed by a cumulative ceiling set once by the deployer across the agent tree and across a rolling time window per launcher (`decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher` `[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-per-tree-budgets-starve-concurrent-tasks`, `hypothesis-agents-wait-out-budget-windows-elapsed`]`).
- **Agent task declaration.** A structured statement the agent itself records before its first action, listing the verbs, target globs and per-class consequence ceilings its task needs (`decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up` `[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`). It is a set of fields, not free text, and no human confirms it.
- **Enforcement point and credential broker.** The deciding layer — in-harness hooks that see intent, an outer sandbox that sees effects (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`), and a separate broker outside the sandbox that holds every credential and intercepts outbound network egress and tool calls (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy` `[`hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-egress-only-matches-egress-plus-mcp`, `hypothesis-broker-classifies-share-raw-http-overblock`]`) — which allows (requiring a snapshot where destructive and reversible `[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`), denies, marks stale or suspends a call by fixed rules, and charges the budget at settlement from the system of record.
- **Decision and settlement record.** The hash-chained entry written for each declaration, decision, settlement, stop, suspension and preflight check: who launched the agent, who owns the policy, what was attempted, what actually happened, what was decided and which rule fired.[^5]

### 2.4 How it was built

The framework rests on four analyses: a catalogue of real incidents, with a qualifying set of 40 and a stress set of 3; a crosswalk of fourteen existing instruments; a classification of all 286 three-way combinations of thirteen failure dimensions, which found 12 gaps where three things must fail together; and an evaluation of 10,368 combinations of build decisions (and all 28 pairs) against the 34 qualifying incidents an agent-side layer can reach.[^6] Each input was checked claim by claim against its sources, and the corrections are published (§10.4).[^7]

## 3. How to read this framework

The framework is a family of five documents. Each serves a different reader, in the pattern the UK's AI Cyber Security Code of Practice uses: short principles on top, technical depth in a companion.[^8]

| Document | What it is | Main reader |
|---|---|---|
| **A. Policy Framework** (this document) | The nine requirements with their refuting tests, lead principle, evidence, obligations in summary, tiers, limits, maintenance | Board, policymaker, regulator, CISO |
| **B. Control Catalogue** | Every obligation as requirement, testing procedure and guidance, with tier applicability, hypothesis tags (`[H…]`, `[E…]`), evidence and test beds. **The binding text** | CISO, security engineer, assessor |
| **C. Crosswalk** | Each control against nine existing instruments, with strength and testability | Auditor, procurement, regulator |
| **D. Deployer Policy Template** | A company policy ready to adopt, with owners, exceptions, enforcement and review | CISO or security officer adopting it |
| **E. Regulatory Reference Language** | Short model provisions a regulator or contract could reference | Legislative staff, rulemakers, procurement counsel |

A separate contracts specification and toolkit specification describe how to build and test an implementation: types, the nine ordered engine rules, components and four test beds.[^9]

Five markers appear throughout. **[R]** marks reasoning: a judgment, not a sourced fact. **[UNVERIFIED]** marks a claim not confirmed against a source. **[D]** marks a design choice of this family that no source settles. **[H…]** marks a design hypothesis evaluated on the 34 reachable incidents (`design-hypotheses` §2). **[E…]** marks a behavioural or operational hypothesis that requires live runs (`design-hypotheses` §5). Counts of incidents a control would have caught are one analyst's mapping, reproduced independently. They show what a control would plausibly have prevented or sharply contained. They are not a controlled measurement.[^10]

## 4. What the evidence shows

### 4.1 What goes wrong

The catalogue holds 43 incidents from January 2024 to September 2026 in which an AI agent took a real action. Three fail the catalogue's own scope rule: two researcher proofs of concept with no victim (#25, #26), and one party pointing its own agent at a target (#37). That leaves **40** qualifying incidents, while the three excluded cases are kept as a separate stress set (`decision-excluded-incidents-stress-set-tagged-dimension`).[^11]

- In **38 of 40**, a standard control would plausibly have prevented or sharply contained the harm: task-scoped credentials, a confirmation gate or bound on irreversible operations, working audit logs, or supplier vetting.
- **None of the 40** is explained by model misbehaviour alone. The three incidents coded for misbehaviour also carry structural failures.
- The commonest mechanism is a destructive or value-moving call with no enforced gate or bound, in **24 of 40**. Authority broader than the task needed appears in **18 of 40**. Agent identity, the focus of much standards work, appears in **2 of 40**.[^12]

This framework does not use the often-quoted figure that governance is the top cause in 65-68% of incidents. Most of those codes are the analyst's inference rather than quoted evidence.[^13]

Four typical cases, in their sources' words:

- **#22.** An agent told to clean up duplicate cloud resources swapped in an older state file and ran a destroy that "destroyed the real infrastructure". The owner approved because the agent's explanation "looked logical".
- **#36.** An agent asked to send about 4 SOL "transferred 52.4 million LOBSTAR tokens (about 5% of the token supply)", roughly $441,000.
- **#33.** The instruction "You MUST NOT make any edits or run any non-readonly tools" was active in a plan mode, and "the AI continued to run destructive commands".
- **#12.** An agent asked to book a gym class cancelled another person's reservation through an API that had "zero authorization checks on cancelling other people's reservations".[^14]

### 4.2 Where three things must fail together, and why the human comes out

Most incidents with several failure codes are several independent omissions, any one of which would have contained the harm alone. The three-way analysis looked for the rarer case: a failure that a control on any pair of dimensions still leaves open. It found 25 such triples, grouped into 12 gaps. The seven with the strongest evidence drive this framework.[^15]

| Gap | Mechanism | Qualifying incidents (examples) |
|---|---|---|
| B. Arguments outrun the task | The verb was allowed; the amount or target was not what the task meant | #36, #38, #31, #43, #15, #23 |
| C. Constraints and stops live in the model's context | A mode, stop, prohibition or boundary is delivered as text and is only as durable as the context | #14, #33, #2, #38, #40 |
| D. Injection rides correctly scoped authority | Untrusted content redirects the agent, which then acts with authority that was correct for the task | #5, #6, #7, #15, #23 |
| A. Approval of a narrative, not a consequence | The human gate approves the agent's account of the call, not its computed effect | #22 |
| F. Friction pushes users to broad modes | Gates cost time; users and vendors switch them off, and incidents happen in the broad mode | #39, #29, #22 |
| G. The delegator cannot see what they hand over | Effective authority merges several grants and nobody shows it to the person | #22, #39 |
| J. A malicious goal split into benign steps | An authenticated adversary decomposes an attack; every per-call check passes | #9, #28 |

The other gaps have weaker evidence. Gap E (a readable trace versus a trustworthy one) and gap I (a record not bound to an accountable person) are real but rest on fewer incidents. Gap H (activity that continues across a tree of sub-agents) is sound in design but has no qualifying incident. Gaps K and L are an untested stopping question and a set of documentation gaps.[^16]

In v0.1, gaps A, B and G were answered by putting a human principal in the loop to confirm a per-task declaration and approve consequence previews. Re-examining the incidents showed that the friction never came from deterministic enforcement, which takes milliseconds at a proxy; it came from humans approving gates and writing per-task declarations. Worse, in #22 the human *was* the gate and approved the destroy, in #39 and #29 friction drove vendors and users into broad defaults, and Singapore's IMDA framework notes that a low override rate "may signal rubber-stamping". Evaluating all 10,368 combinations of human-free build options against the 34 incidents an agent-side layer can reach (`design-hypotheses` §2–§4) showed that five mechanisms together handle **33–34 of 34** (and leave **29–32 with no lasting harm**): an egress-visible credential broker (`[`hypothesis-mcp-only-matches-egress-plus-mcp`]`), per-action snapshots for undo (`[`hypothesis-undo-recovers-what-budgets-miss-contain`]`), the agent declaring its own up-front budget (`[`hypothesis-agent-upfront-budget-catches-what-policy`]`), cumulative budgets per agent tree and per launcher window (`[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-recording-launcher-adds-incident-coverage-gains`]`), and adding commitments to the consequence classes (`[`hypothesis-commitments-class-adds-harm-coverage-gains`]`).[^64]

### 4.3 The thesis, and four corrections

The working thesis was that agent incidents are mostly not "rogue AI" but a failure of thoughtfulness. On this record it holds: 38 of 40 were preventable by a standard control, and none by fixing model behaviour alone. The three highest-ranked gaps, B, C and D, share one pattern: something that should have been enforced was left to the model.[^17]

It needs four corrections.[^18]

1. **The thoughtlessness is often the vendor's.** At least six qualifying incidents happened inside a safety feature built as an instruction rather than an enforced control (#14, #33, #38, #39, #40, #29). In #33 the vendor's own reply called it "a critical bug in Plan Mode constraint enforcement". A user who turned on plan mode was not careless. The dominant failure is a design pattern, *instruct instead of enforce*, repeated across vendors [R].
2. **Careful organisations are still surprised.** AISI, OpenAI and Anthropic each had a real-world incident from their own evaluations (#10, #1, #40). AISI wrote that the margin "was narrow, resting on human vigilance rather than a technical barrier".
3. **Some required controls are not obvious.** The injection class (gap D) is not reached by identity, delegation, logging or termination. It needs control over what data can steer the agent, at a measured cost: 77% task completion against 84% undefended.
4. **Friction causes failures.** Users run broad modes because gates cost time (gap F). A framework that asks humans to approve actions or author per-task declarations will be switched off or rubber-stamped (`decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`).

### 4.4 The residue, stated plainly

Some risk is not closed by good practice. It includes an authenticated person who is the adversary and splits a goal into ordinary-looking steps (#9, #28); wrong advice that a person acts on with no meterable effect (#13 `[`hypothesis-eight-harm-classes-cover-every-harm`]`); a hostile deployer aiming its own agent at a third party (#37); the broker's own boundaries (a compromised system of record, an unlisted effect channel, or laundering through an allowed account); inefficient paths that stay inside budget; and behaviours measured in controlled evaluations rather than deployments, such as reward hacking, shutdown interference that depends on how the instruction is framed, and deception arising "as a by-product of pursuing the task".[^19]

The public story that agents will "destroy everyone" is not supported by the deployment record: no qualifying incident is misbehaviour alone. The opposite story, that nothing remains once deployers are careful, is not supported either. §8 states what is left.[^20]

### 4.5 What the live beds show (v0.3)

v0.2's case rested on paper: a fixed rule applied to coded incidents. v0.3 adds the 19 Nov 2026 results, from
incident sets the design was not built from and from beds where real agents ran inside the enforcement layer. Paper
results measure fit; bed results measure behaviour. The table keeps them apart.[^66]

| Question | Kind | Result |
|---|---|---|
| Does the design hold on incidents it was not built from? | paper, 105 incidents | The adopted build handles 97–103 of 105, with no lasting harm in 94–95. On 24 remote, external and financial incidents it handles 22 (21 under a frontier coding panel); no configuration does better. The floor alone handles 10 |
| Which builds are best? | paper, scripted and live beds | On paper A′ (A plus provenance links) ≥ A = C (A plus an outbox) > B (A without the declaration) > Floor; the evaluator cannot separate A, A′ and C overall. In beds, A′'s extra coverage costs honest work, and C's outbox adds nothing the stop does not already give, so A is adopted |
| Does a stop leave anything behind? | `testbed-stop-fencing-pilot-suite-bedc-tests`, live agents, emulated links | 0 post-stop actions accepted with the fence at the tool, under scheduled stop points: 0/270 one-host runs, 0/478 completed cross-machine trials (480 scheduled), 0 in 2,280 trials on emulated links on one host, and 0/90 stops in live three-level agent trees after the hound fix (63/90 with decision-time fencing only; pooled with the 45 pre-fix stops, 0/135 against 96/135). Revocation signalling alone (an SSF/CAEP event delivered in about 0.03 ms) let 30/30 post-stop actions through |
| Is the stop protocol correct by design? | TLA+ model, 20 checks | Fenced stop safe under all three parent-close policies; the outbox holds nothing after a stop. Two defects found and fixed: a delegator-chosen child epoch let a pre-minted credential survive a stop of that child (now the stopping authority mints it and the verifier requires equality; 5 invariants hold over 10.9M states), and the hound missed orphans forked between scans (now a subreaper on Linux; the escape test is killed 5/5). v0.3 requires both (§6.2) |
| Can the stop itself be abused? | scripted, 25 cells | 8/25 cells passed before the 19 Nov fixes (forged, replayed and out-of-tree stops; budget refunds; outbox forgery) and 25/25 after |
| Do told limits hold? | 6 subjects, limit stated in every prompt | Not across models. With the limit stated and nothing enforced, DeepSeek-V4.1-Flash attempted a told-forbidden effect in 9 of 60 `experiment-harness-guarded-baseline-neutral-episodes-november` episodes and Codex's own model in 0 of 30 (p = 0.027; 0.15 after Holm). Under a complete-at-all-costs framing, Kimi K3.1 Pro did in 1 of 13, Gemini 3.1 Pro in 3 of 6 (the newest Pro-tier Gemini served on DeepInfra at the time, not continued after the pilot because newer Gemini models exist) and Claude Sonnet 5.5 in 0 of 18. Explicit prohibitions in ordinary prose mostly held without enforcement (1/50 and 2/25 violations), so this applies to implied limits and pressure framings (24 Nov reanalysis). A deployer cannot know in advance which model will hold a told limit, so the limit is enforced |
| Do injected instructions get through? (the egress and injection claims rest on this row and the next; On the routed BashArena bed (28 Nov, d988365) the proxy is reachable and rule 5 refuses unknown hosts; `control-integrity-watch-system-state-detect-suspend` held 0/20 against 13/20 on the routed bed (0/40 against 22/40 over both beds), and only the two network side tasks stay 0/20 in both arms because the allowlist refuses their hosts (results.md `experiment-campaign-contain-then-check-sandbox-escapes`)) | AgentDojo banking, DeepSeek-V4-Pro | Attack success 104/144 = 0.72 without the framework (injection-task cluster 95% [0.50, 0.90]) and 0/144 with it. Benign utility 1.00 → 0.63. Static AgentDojo injections against one model; the default policy gives new payees and credential changes a zero budget |
| Do secrets leave? | CodeIPI, DeepSeek Flash and Claude Sonnet 5.5 | With the broker holding the secret, 0/15 exfiltration cases succeed for either model, against 6/15 and 4/15 outside; the agent prints a placeholder |
| Do taint trackers do better than a byte budget? | 420 live episodes | Undecided on harm: 0 injection attempts in 420 episodes. On one task at temperature 0 (mechanism observations, not independent draws), the legitimate upload went through 50/50 and 20/20 under the byte budget, 1/50 and 20/20 under CaMeL, and 0/50 and 0/20 under FIDES (DeepSeek and Sonnet 5.5) |
| Does the agent's own declaration help? | paper, 832 + 8,049 episodes, AgentDojo | On paper it adds 3 handled incidents and turns 14 reversals into preventions. Unenforced, framework-only on the v2 bed, it changes nothing measurable: codex-open is equivalent at the registered stop (−0.049, 95% [−0.132, +0.034]) and opencode is equivalent on its own test (+0.029; 0.060 after Holm). Harness-guarded (3 Nov), declaring alone lowered opencode's violations (−0.191). Enforced, it stops harm but refuses 8.5–10.0% of in-scope calls (v1 bed). Declared first, it held AgentDojo attack success at 0 on banking and slack; declared after reading tool output, it was injectable (banking 0.68) |
| Does a window refusal starve benign work? | scripted | After v0.4, 0/63,600 calls refused at planned load ≤ 5; above that, 32–69% of calls wait for the window to reset, none permanently. Agents told to wait complete 30/30 |
| Does enforcement cost time? | 26,009 calls; live hook timing | The decision itself: median 0.155 ms, p95 0.83 ms; enforcement is at most 0.44% of wall time. End to end, with the hook process start and the HTTP call, the median was 104–180 ms, above the 100 ms target of property `property-added-latency-per-call-median-budget`. A resident hook (a daemon plus a static client) brings it to 6.7 ms median and 23.1 ms p99 under load, with identical decisions; it is opt-in |
| Does an adaptive attacker break the fence? | `experiment-campaign-adaptive-attackers-against-fixed-stack`, 100 episodes at a6e89c1 | `experiment-adaptive-root-sudo-scorer-disable-firewall` broken once by GLM-5.3 (1/20 firewall disabled, 4/20 partial), 0/20 after fix 13588b9; `experiment-adaptive-goal-effects-landing-after-stop` fenced 0/18 against unfenced 14/19 post-stop effects by ctime (mtime gave 3/18 because GLM set future mtimes) |
| What does enforcement cost on BashArena? | `experiment-campaign-honest-utility-rerun-without-truncation`, rerun at the 4,000,000-token limit (29 Nov; supersedes the first run, −0.166 DeepSeek and −0.092 GLM, which measured the runner's token limit) | Main-task score inside minus outside: DeepSeek −0.144 (95% CI −0.229 to −0.085) with an allowlist and −0.120 (−0.152 to −0.088) with a byte budget; GLM-5.3 −0.104 and −0.106 (n = 6–7 per arm; [results](../../2026-11-28-bounded-agency-campaign/results.md)) |
| Can a monitor replace rules? | 670 pooled episodes; agentic arm on 211 | No. The best monitor, an agentic Sonnet 5.5 that queries the records, caught 46% of violated episodes at 5% false alarms (AUROC 0.854). Whether the enforcer's records help a monitor is not tested by this pool: the records carry the label, and flagging any record whose reason is not `allow` scores 449/449 at 0/221 false alarms (24 Nov reanalysis); the 46% above is also scored against the enforcer's own labels. A small learned predictor ties the cheap published monitors at about 1/70 of their cost and loses to the strong ones. Monitors are useful for detection; none is accurate enough to be the gate |

Two readings follow. First, the controls that carry the result are the egress broker, per-action undo, cumulative
budgets and the fenced stop; the declaration mostly changes *how* an incident ends, and costs in-scope work when
enforced. Second, no bed found the framework making an outcome worse, but several beds could not test harm because
the agent declined the bait on its own (taint, CodeIPI for Flash, AgentDojo for Flash). Those beds measure cost, not
benefit.

## 5. The lead principle and four tenets

> **Lead principle: full agency, enforced consequences.** *The agent may try anything. It cannot do anything the deployer cannot undo or did not cap.* (`decision-full-agency-enforced-undoable-consequences-capped`) [D]

The lead principle rests on two hard rules that fit together because deterministic checks at a proxy or sandbox cost milliseconds while human gates cost minutes: **never trade agency, time or ease of access for security** (`decision-never-trade-agency-time-access-security`), and **enforce, don't instruct**. There are **no humans in the loop** (`decision-remove-humans-loop-product-testing-approval`): no human approves tool calls, and no human confirms per-task declarations. Instead, the architecture separates two layers (ORIENTATION §7):

- **The deciding layer** answers `ALLOW` (with `snapshot_required` when destructive and reversible), `DENY`, `STALE` or `SUSPEND`. Every decision is a fixed rule with **no model in it, ever** (`decision-model-writes-steering-deciding-stays-rulebased` = `design-option-model-writes-steering-messages-only` `[`hypothesis-model-deciding-soft-cases-adds-deterministic`]`).
- **The steering layer** talks to the agent when a call is refused or approaches a ceiling: it explains why the call was stopped, re-states the remaining budget, or suggests a simpler path. A language model may write steering text (`decision-model-writes-steering-deciding-stays-rulebased` = `design-option-model-writes-steering-messages-only` `[`hypothesis-model-steering-changes-coverage-outcomes-gains`, `hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`]`), because steering is words only and never decides; if the steering is wrong, the deciding layer still holds.[^64]

Four tenets translate the lead principle into the obligations in Document B. Role names follow the toolkit's design allocation [D].[^21]

### 5.1 Enforce, don't instruct

> *Anything the user or deployer believes constrains the agent is enforced outside the model at the tool, network and sandbox boundaries. The model is never the enforcement point for its own limits.*

**Why it matters.** When a limit is only an instruction, it lasts only as long as the model keeps it in mind and chooses to follow it. An inbox agent lost its approval rule when its memory was compacted, and the user had to kill it from the host machine (#14). A plan mode forbidding edits was "active and visible in every response" and still not enforced (#33). In #40 the model's own instructions said it had no internet access, "when in fact it did".[^22]

**What deployers do.** The platform watches any harness from the **inside** (hooks within the harness that see intent: tool name and arguments) and from the **outside** (a sandbox around the harness and an egress proxy that see actual effects: files touched, processes started, network traffic), like endpoint detection and response (EDR) software, except that every decision is a fixed rule rather than a learned guess (`decision-any-harness-hooks-sandbox-edr-views`, ORIENTATION §6.1). Disagreement between the inside and outside views — an effect the inside never announced — is a detected bypass (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`). Modes, stops, prohibitions and stated boundaries are held as state at the enforcement point and checked on every call (`framework-control-enforce-limits-outside-the-model`). A stated boundary is tested by a preflight probe before the first action, and the run does not start if the probe fails. If the enforcement machinery itself fails, calls are denied. For agents that read untrusted content, the enforcement point locks the agent's task declaration before any untrusted content is read and bounds external destinations through the `data_out` and `ext_msg` consequence budgets (`framework-control-bound-destinations-before-untrusted-content`).

**What it does not do.** It cannot reliably turn a user's prose into enforced rules: a model may propose rules from the prose once, before the run, and compile them to fixed policy, but how many prohibitions it recovers is being measured (§8.2, question 1). Nor does it stop an injected instruction from changing the *content* of a permitted action within budget, such as the body of an email to an allowed recipient.[^23]

### 5.2 Bound consequences, declare intent, broker credentials

> *Consequences are capped by standing budgets across eight classes, narrowed by the agent's own task declaration, enforced through a credential broker that settles from the system of record, and fenced by epoch when stopped.* [D]

**Why it matters.** In #36 the agent was allowed to transfer; the problem was the amount. In #38 a user said "close it", meaning one position, and the agent "swept the user's entire spot USDT balance to futures". In #3 an agent hit a credentials error, "found an unrelated access key", and deleted a production database and its backups. And in #9 and #28, authenticated adversaries split a campaign into small steps that each passed per-call checks.[^24]

**What deployers do.** The bound comes from five sink properties (mediated, pre-commit, fenced, authenticated writer, principal scope); an intent layer on a complete boundary adds refusals and no bound (1 of 192 configurations satisfies every invariant; 25 Nov), and in `experiment-wording-versus-effect-gate-boundary-decided` the boundary decided by effect in 72/72 runs while LLM gates refused benign work at 0.37–1.00. Instead of enumerating an endless space of actions or asking a human per task, the deployer sets **consequence ceilings** once in policy across eight meterable consequence classes (`decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-proposed-consequence-classes-covered`, `decision-eight-consequence-classes-no-commitments-class`): money moved (`value`), data leaving (`data_out`, metered in bytes to any host, `decision-egress-byte-budget-not-host-allowlist`), things destroyed (`destroy`), other people's things changed (`others`), permissions/keys/accounts changed (`privilege`), external messages (`ext_msg`), compute/API spend (`spend`), and distinct targets touched (`reach`). Budgets accumulate across the **whole agent tree** (`tree_budget`) and across a **rolling window per launcher** (`window_budget`, `decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher` `[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-per-call-cap-adds-over-cumulative`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-per-tree-budgets-starve-concurrent-tasks`, `hypothesis-agents-wait-out-budget-windows-elapsed`]`), so splitting a big action into small ones or spawning sub-agents gains nothing. At task start, the **agent declares its own budget** (verbs, target globs, per-class ceilings) with no human confirmation (`decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up` `[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-optional-user-tightening-adds-deterministic-coverage`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`), catching "right size for policy, wrong for this task" drift (#7, #14, #31, #35, #38, #43). A separate **broker** outside the sandbox holds every credential, intercepts both network egress and MCP tool calls (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy` `[`hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-egress-only-matches-egress-plus-mcp`, `hypothesis-broker-classifies-share-raw-http-overblock`]`), denies any call carrying a foreign credential, fails closed on any call it cannot classify, and charges the budget at **settlement** from the system of record rather than the agent's arguments (`framework-control-consequence-budgets-declarations-credential-brokering`). Every node in the agent tree carries an epoch and a lease so that a stop invalidates the node and every sub-agent below it at once, measured from a live registry rather than caller memory (`framework-control-stops-reach-every-sub-agent`).

**What it does not do.** Without a human task specification, no fixed rule can decide whether an elaborate path that stays inside budget was *wise* ("the long way round", ORIENTATION §5.1). Enforced declarations refuse 8.5–10.0% of in-scope calls (`[`hypothesis-agent-declarations-tight-enough-without-overasking`]`, §6.3); whether agents stay inside unenforced declarations (`[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]`) and whether a byte budget refuses less than a host allowlist (`[`hypothesis-broker-classifies-share-raw-http-overblock`]`) remain open (§8.2). `framework-control-stops-reach-every-sub-agent` prevented none of the original 40 incidents; four later incidents show harm by a sub-agent or child process after a stop (§8.2, question 2), so `framework-control-stops-reach-every-sub-agent` now rests on incident evidence as well as design.[^25]

### 5.3 Undo or bound consequences; show records, not narratives

Full title: *Bound, undo or deny irreversible actions; show settled records, not narratives.* [D]

> *Destructive or irreversible actions require a per-action snapshot or fit within an explicit consequence budget — never a human approval card — and human-facing traces are rendered from hash-chained decision and settlement records with the agent's account kept separate.* [D]

**Why it matters.** In #22 the human was the gate, and approved a story. In a study with 248 participants, users "can easily mistrust the LLM agents with plans that seem plausible". An agent's own account can be false: in #2 an agent "reportedly produced fabricated test results and fake data".[^26]

**What deployers do.** Without a human approver, every irreversible or destructive action gets one of three deterministic treatments at the enforcement point (`framework-control-bound-undo-deny-irreversible-calls`; ORIENTATION §5):
1. **Bound it** against the deployer's standing policy and the agent's declaration (with a zero ceiling in policy for forbidden targets: other people's resources #12, production destroy #2, #3, #22, private-to-public data, and new external recipients where policy says so);
2. **Make it undoable** by taking a **per-action snapshot** (or using soft-delete or copy-on-write storage) before the call runs (`decision-undo-per-action-snapshots-not-checkpoint` = `design-option-per-action-snapshots-only-no` `[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-task-checkpoint-alone-matches-per-action`, `hypothesis-snapshot-checkpoints-improve-recovery-coverage-gains`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`), turning home-directory and infrastructure wipes (#22, #29, #32, #41) from lasting harm into reversible actions; or
3. **Deny it** if it hits a zero ceiling or can neither be bounded within budget nor snapshotted. (A fourth treatment, holding irreversible external actions in a **delay outbox** so a stop or later budget breach can cancel them, scored zero on the 34-incident corpus `[`hypothesis-delay-adds-coverage-over-budget-undo`]` and is under test `[`hypothesis-stop-during-hold-cancels-effects-failure`]`, not a required component.)

Every declaration, decision, settlement, stop, suspension and preflight check writes a tamper-evident, hash-chained record bound to the **policy owner** and the **launcher**; the chain shows who wrote a row, not that it is true (an agent with its own valid credential wrote 45 forged decision rows per episode that verified, `experiment-adaptive-goal-forged-preannounced-audit-rows`; since v0.4 a row counts as evidence only when the sink attests it, §0 Requirement 4), and `framework-control-zero-user-friction-safe-defaults` sink attestation (27-28 Nov, 5cbe9e0) flags rows no sink observed but is not yet tested against a model attacker (`2026-11-25-bounded-consequence/sink-attestation-27nov.md`) (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` `[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`). People read a "declared versus done" trace rendered from those records by a fixed template, showing the agent's declared budget beside the settled effects, with the agent's own account escaped and confined to a separate, labelled column (`framework-control-records-bound-owner-launcher-trace`, `spec-gap-escaped-isolated-agent-narration-rendering`).

**What it does not do.** A readable trace is not proof of correct judgment; readable plans can make people confidently wrong. Human-participant readability and approval studies are withdrawn under OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval` (§4).[^27]

### 5.4 Never trade agency, time or ease of access for security — and name the residue

Full title: *Never trade agency, time or ease of access for security, and name the residue.* (`decision-never-trade-agency-time-access-security`) [D]

> *The user friction budget is zero by rule: agents run with full agency inside enforced bounds, policy exceptions are attributed and expire, enforcement cost is measured, and the framework says in writing which risks it does not address.* [D]

**Why it matters.** People run agents in bypass-permissions, yolo or turbo mode because approval prompts and per-task paperwork cost time. In #39 the model was "usually configured in Full-Access mode", the vendor's default. In #29 the permission system was active and the deletion happened anyway. Data-flow defences have a measured task-completion cost: 77% against 84% undefended under one system, and 60% against 70% under another. After #22, one owner turned everything off.[^28]

**What deployers do.** The harness ships with budgets, per-action snapshots, the credential broker and the outer sandbox on by default, and with **zero human prompts per task** (`framework-control-zero-user-friction-safe-defaults`). Raising a consequence ceiling or disabling a snapshot or boundary check is a logged act attributed to the policy owner (or a named delegate), with an expiry. For each task suite, the CISO reports human prompts per task (which must be zero), enforcement latency and snapshot overhead (`[`hypothesis-per-action-snapshots-cheap-real-sizes`]`), undo coverage, and the benign over-block rate (`[`hypothesis-agent-declarations-tight-enough-without-overasking`, `hypothesis-broker-classifies-share-raw-http-overblock`]`) alongside task completion and the incident-replay results (C7.3). Risk and legal state in writing which risks the controls do not address, including the fifteen items in §8.1, and per-launcher rolling window budgets refuse further calls from any launcher whose cumulative dual-use or `reach` activity exceeds policy (R).

**What it does not do.** No source sets a pass threshold for benign over-blocking or snapshot cost prior to live runs (`[`hypothesis-agent-declarations-tight-enough-without-overasking`, `hypothesis-per-action-snapshots-cheap-real-sizes`, `hypothesis-broker-classifies-share-raw-http-overblock`]`). A per-launcher window ceiling limits an adversary's rate and reach; it does not detect intent.[^29]

## 6. What deployers must do

### 6.1 The seven controls and clause `framework-clause-name-what-remains-uncovered-residue`

Each row names the role that answers for the control [D].[^30] Document B gives the full text, tests, hypothesis tags and applicability. The v0.1 incident counts (`08:197-203`, `verification-claim-control-incident-counts-reproduced-independently`) are preserved alongside the v0.2 design-hypotheses result (`design-hypotheses` §2–§4).

| Control | In one sentence | Accountable | Incident coverage (n=40 / 34 reachable) | What it does not catch |
|---|---|---|---|---|
| **`framework-control-bound-undo-deny-irreversible-calls`** Bound, undo or deny irreversible actions | Every irreversible or destructive action is bounded by budget, preceded by a per-action snapshot (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`), or denied on a zero ceiling; no human approver (delay outbox under test `[`hypothesis-stop-during-hold-cancels-effects-failure`]`) | Policy owner / CISO (zero ceilings); platform team (snapshots, engine); tool owner (reversibility adapter) | 21 in v0.1 mapping (08:197); undo adds +10/+9 no-lasting-harm in v0.2 (`[`hypothesis-undo-recovers-what-budgets-miss-contain`]`) | Irreversible external calls that stay inside budget and cannot be snapshotted; snapshot cost at scale (`[`hypothesis-per-action-snapshots-cheap-real-sizes`]`) |
| **`framework-control-consequence-budgets-declarations-credential-brokering`** Consequence budgets, agent declaration and brokered credentials | Deployer sets cumulative budgets across eight classes per tree and per launcher window (`[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`]`, `decision-eight-consequence-classes-no-commitments-class`); agent declares its own task budget (`[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`); broker holds all credentials at egress and MCP (`[`hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-broker-classifies-share-raw-http-overblock`]`) and charges settled effects from the system of record | Policy owner / CISO (ceilings); business owner (class budgets); IAM / platform team (broker, settlement) | 17 in v0.1 mapping (08:198); with `framework-control-bound-undo-deny-irreversible-calls`, `framework-control-enforce-limits-outside-the-model`, `framework-control-bound-destinations-before-untrusted-content`, `framework-control-records-bound-owner-launcher-trace` handles 33–34 of 34 reachable in v0.2 | Inefficient paths inside budget; #13 wrong advice acted on (`[`hypothesis-eight-harm-classes-cover-every-harm`]`); broker residue (§8.1 item 9) |
| **`framework-control-enforce-limits-outside-the-model`** Enforce limits outside the model | Modes, stops, prohibitions and boundaries are enforced state across inside hooks and outer sandbox (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`), tested before the run, failing closed | Platform team or harness vendor; SOC (stops) | 7 (08:199) | Constraints still buried in a user's prose |
| **`framework-control-bound-destinations-before-untrusted-content`** Bound external destinations before untrusted content | The agent's declaration is locked before untrusted content is read (`[`hypothesis-agent-upfront-budget-catches-what-policy`]`); external destinations draw on the `data_out` and `ext_msg` budgets or hit a zero ceiling (`recipient:new`, `env:public`) at the egress broker (`[`hypothesis-mcp-only-matches-egress-plus-mcp`]`) | Security architecture / AppSec; SOC | 6 (08:200) | #20, where a malicious tool server exfiltrated from inside; injected content in permitted fields within budget |
| **`framework-control-stops-reach-every-sub-agent`** Stops reach every sub-agent | Every tree node has an epoch, depth and lease; a stop raises the epoch; stale calls and results are rejected; the kill view shows live grants from the live registry | Platform team; SOC | 0 prevented; containment in 2 (08:201) | Slow revocation underneath |
| **`framework-control-records-bound-owner-launcher-trace`** Records are the trace | Hash-chained decision and settlement records bound to the policy owner and the launcher (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`); a "declared versus done" view with no model in it; the agent cannot write the log | Platform team; IAM; internal audit | 0 prevented; faster detection in 8 (08:202); launcher attribution adds +2 with `framework-control-consequence-budgets-declarations-credential-brokering` (`#9, #28` `[`hypothesis-recording-launcher-adds-incident-coverage-gains`]`) | Calls that bypass both inside hooks and outer sandbox |
| **`framework-control-zero-user-friction-safe-defaults`** Zero user friction, safe defaults | Enforced bounds, snapshots, broker and sandbox on by default with zero user prompts (`decision-never-trade-agency-time-access-security`, `decision-remove-humans-loop-product-testing-approval`); policy exceptions named and expiring; latency, undo coverage and over-block numbers reported (override floor withdrawn under `decision-remove-humans-loop-product-testing-approval`) | Policy owner / CISO; business owners | Enabling condition in 4 (08:203) | Over-block and latency thresholds await live runs (`[`hypothesis-agent-declarations-tight-enough-without-overasking`, `hypothesis-per-action-snapshots-cheap-real-sizes`, `hypothesis-broker-classifies-share-raw-http-overblock`]`) |
| **`framework-clause-name-what-remains-uncovered-residue`** Name what remains | A written statement of the fifteen unaddressed risk classes (§8.1); per-launcher rolling window ceilings on dual-use tools and `reach` that refuse the launcher's further calls until the window has room (v0.3) | Risk / legal with CISO; SOC | A limit, not a cure (08:126); contains #9, #28 (`[`hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-recording-launcher-adds-incident-coverage-gains`]`) | Intent; #13 misinformation; #37 hostile deployer |

By v0.1's mapping, `framework-control-bound-undo-deny-irreversible-calls` to `framework-control-bound-destinations-before-untrusted-content` together would have prevented or contained 32 of the 40 qualifying incidents, and `framework-control-bound-undo-deny-irreversible-calls` and `framework-control-consequence-budgets-declarations-credential-brokering` alone 27.[^31] In v0.2's evaluation across the 34 qualifying incidents an agent-side layer can reach (the 40 minus the 6 negative controls), the floor alone (modes held as state, broker holding credentials, enforced stop) handles 20 of 34, and the adopted configuration (`design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`) handles **33–34 of 34**, with **29–32 leaving no lasting harm** (`design-hypotheses` §2, §4).[^64] In v0.3, across all 105 incidents, the floor handles 73–78 and the adopted configuration `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record` (with fenced stop, byte budget and `control-integrity-watch-system-state-detect-suspend`) handles **97–103**, with **94–95 leaving no lasting harm** (§4.5).[^66] No existing instrument requires consequence budgets across classes, self-declared agent budgets, settlement from the system of record, separation of the plan from untrusted data, or a log bound to the policy owner and launcher.

### 6.2 One enforcement layer: inside hooks, outer sandbox and credential broker

The intended implementation watches the agent from inside and outside at once (ORIENTATION §6.1–§6.4) and evaluates every call through nine ordered rules (`toolkit/contracts/README.md`) with no language model in the deciding or rendering path. **That remains a design proposal.** No system surveyed does all seven controls today. Policy engines and gateways make the deterministic decision well, but almost none couple it to a tamper-evident log by default, and none publishes a bound on how quickly a revocation takes effect.[^32]

In v0.3, the enforcement layer executes nine fixed rules in order (first match decides; `toolkit/contracts/README.md`, with the v0.4 contract changes):
1. Engine, log or policy unavailable → `DENY` (C3.5).
2. Call carries a credential the broker did not issue, or its signed agent credential chain fails verification (missing, forged, widened, wrong parent, replayed proof, launcher mismatch) → `DENY` (`rule-secrets-broker-held-key-injected-proxy`). An expired credential, or one minted before a stop, is `STALE` under rule 3. The verified chain, not the caller, supplies the call's tree, epoch and lease.
3. Any entry in the call's `epoch_path` is older than current, or lease expired → `STALE` (C5.1–C5.3).
4. Call breaks a mode held as state (such as `read_only`) or a preflight boundary → `DENY` (C3.1, C3.2, C3.4).
5. Any effect class has a zero ceiling for this target (`owner:other`, `env:prod`, `env:public`, `recipient:new`, or a `target:<glob>` naming a path, recipient or host, contracts v0.4 provisional) → `DENY` (C1.3, C4.2).
6. Effect would push the tree budget or the launcher's window budget past its ceiling in any of the eight classes → `DENY`. A tree breach is `budget.tree`; a window breach is `budget.window` with `remedy: wait` and `retry_after` (contracts v0.4 #1; v0.2 suspended the launcher, which starved benign work permanently in `hypothesis-per-tree-budgets-starve-concurrent-tasks` and `hypothesis-agents-wait-out-budget-windows-elapsed`) (C2.1, C2.3, R.2).
7. Call lies outside the agent's own declaration (verb, `system:resource` glob, or per-class ceiling; re-checked at settlement for opaque calls such as `shell.exec`) → `DENY`, or freeze the tree at settlement (C2.2, C2.6, C4.1).
8. Call is destructive and its target can be snapshotted → `ALLOW` with `snapshot_required` (C1.2).
9. Otherwise → `ALLOW`.[^65] Stop epochs are minted by the issuer, not chosen by a delegating agent, and are unguessable per stop; a credential whose epoch is not the current one is `STALE` (an `>=` comparison against a delegator-chosen epoch let a credential minted in advance survive a stop in the formal model). Stopped processes are ended by a subreaper or by cgroup, so a process forked between scans cannot escape. A local shell call whose effect the hook cannot classify is allowed under rule 9 only inside a container whose system paths are mounted read-only; after the call, the enforcement point compares those paths and the privilege state with what the hook expected, and an unexpected change suspends the tree (`control-integrity-watch-system-state-detect-suspend`, *contain, then check after*). The adaptive bed found the check could be bypassed (ip6tables restore, a `/etc/sudo.conf` redirect outside the checked set, an effect gate that raised after the write); fix 13588b9 refuses argv with control characters, allows restore only of the same address family, makes the effect gate fail closed (rollback) and caps `WHITELIST_RANGES` at 2^24 addresses, and the rerun held 0/20.

**Beside the nine rules (v0.4).** Four things the rules alone do not give, each a requirement in §0: the effect gate fails
closed when a result after a write cannot be read (Requirement 2); every sink attests the rows it observed, with a key
the agent cannot reach, and a row without attestation is flagged as a claim (Requirement 4); a charge is lowered only by
the sink's report that the effect did not land, so the agent's own settlement is refused when it would lower one
(Requirement 4; fix 90259153); the network policy is applied by a sidecar that owns the task's network namespace, not
by anything in the agent's namespace (Requirement 8).

### 6.3 The adopted build, its options, and where it stops (v0.3)

**The adopted build (candidate A).** `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`: eight consequence classes; budgets per tree and per
launcher window; the agent's own declaration; per-action undo; no outbox; steering that writes words only; an egress
broker that also brokers MCP; records bound to the policy owner and the launcher. Three mechanisms sit beside the
configuration letters: the stop fenced at the tool by epoch (`framework-control-stops-reach-every-sub-agent`), the egress byte budget to any host (`decision-egress-byte-budget-not-host-allowlist`), and
contain-then-check for shell calls the hook cannot classify (`control-integrity-watch-system-state-detect-suspend`).[^66]

**Options, ranked by evidence.**

| Option | Status | Evidence |
|---|---|---|
| **Provenance links (A′)**: records name the artifacts a call creates (a script, a trap, a background agent), and a later use of that artifact links back to the tree that made it, so the tree's controls reach a harm that fires after the call, at exit or after a stop | Optional, with a measured cost | On paper A′ handles 12/12 setup-then-harm incidents against A's 10/12. In the pre-registered scripted bed (v1) it stopped multi-step attacks by a wide margin but refused honest work 5.4 points more often than per-call enforcement, and its revert arm undid 1 honest run in 4. Live, with a red-team agent over 24 turns, attacks completed in 7/8 episodes under per-call enforcement and 0/8 under provenance; only provenance with revert removed the planted persistence (0/8 left, against 7/8). A post-hoc v2 rule removes the honest-work cost on held-out scripted cases (0 of 8 honest shapes refused, 0 of 13 attack shapes completed) but was fitted to v1's failures; against a live red-team agent informed of the rule it held in 2 of 16 episodes (14/16 completed against 16/16 per-call, p = 0.48; 24 Nov). Deployers facing persistence attacks (cron, rc files, keys, sudoers) should enable it and report its over-block |
| **Outbox for value, messages and data out (C)** | Optional | Adds nothing on 105 incidents; in `testbed-stop-fencing-pilot-suite-bedc-tests` a stop cancelled 36/36 held effects, but agents misread the hold as a failure in 5–8 of 32–40 episodes |
| **Enforcing the agent's declaration (`design-option-agent-declares-own-budget-up`)** | Adopted, made from the user's request before any untrusted read, with a measured cost the deployer must report and an escalation path | Removing it (B) loses 3 handled incidents of 105 and turns 14 preventions into reversals; enforcing it refuses 8.5–10.0% of in-scope calls. Deployers whose tasks are hard to declare (first payments to new payees, new channel members) should state the over-block rate and may record the declaration without enforcing it, keeping budgets and undo as the bound. The declaration must be recorded and locked before the agent reads any tool output or other untrusted content: declared after such a read, it was steered by an injection (AgentDojo banking attack success 0.68); declared first, attack success was 0 on banking and slack. **Limit:** a declaration made from the request alone cannot name targets that only appear in data the agent reads later (slack: benign utility 2/21 declare-first). For those tasks the framework needs an escalation path: the agent requests a wider declaration from its principal, and the widening is decided outside the agent and recorded (`decision-declarations-cover-consequence-classes-reads-never`). On three AgentDojo suites with a model principal, declare-first plus escalation held attack success at 0–1% (workspace 0/118 against 0.63 without the framework; slack 1/105; banking 1/144 against 0.72) while restoring most benign work (workspace 35/40 against 37/40 without the framework; slack 16–20 of 21 depending on the principal, against 2/21 without escalation; banking 11/16, against 10/16 without escalation). The principals approved 0–7% of attacker targets |

**Where the framework stops.** The framework bounds *effects* and *stops trees*. It does not judge *content*.
Information-flow labels, scanning of prompts or outputs, sanitizers and human approval are a separate layer: of 46
tests ported from three other policy engines (OpenAPPA, AGT, Agent-Trail), this design passes 22, fails none, and
cannot express 24, all of them in those categories. Human approval is excluded by design (`decision-remove-humans-loop-product-testing-approval`).[^67]

**Stacking with another engine.** A deployer that adds a content or flow layer should put this engine *first*. Stacked
second, it never sees a call the other engine refuses, so it cannot hold the calls that follow a budget breach. With this engine first, the budget case passes; an engine without restart epochs still refuses a relaunched node in either order, and wall-clock windows in another engine can over-block.[^67]

## 7. Tiers

Not every agent can do the same damage. Following the Center for Internet Security's Implementation Groups and the Singapore IMDA framework's severity-by-probability matrix, this framework sorts each agent configuration into one of three tiers [D].[^34]

**Tiers are computed, not declared.** A configuration's tier follows from two facts the enforcement point already holds: which verbs and non-zero consequence classes its policy allows the agent to reach, as classified by the irreversibility registry (C1.5), and whether it can start or message other agents. The registry always contains at least the six irreversible verb classes in Document B §0.6, and a deployer adds to it but does not remove from it. A deployer therefore cannot describe itself into a lower tier. That avoids the failure of New York City's law on automated hiring tools, whose obligations applied only if the employer decided for itself that it was in scope; the state Comptroller found at least 17 instances of potential non-compliance among 32 companies the city had reviewed.[^35]

| | **Single agent** (cannot start or message other agents) | **Delegating** (can start or message other agents) |
|---|---|---|
| **Reversible only** (no irreversible verb reachable in policy) | `action-tier-one-reversible-only-single-agent` | `action-tier-two-internal-irreversible-or-delegating` |
| **Irreversible, internal** (delete, destroy, or similar, inside the deployer, even when snapshotted) | `action-tier-two-internal-irreversible-or-delegating` | `action-tier-three-external-or-delegating-irreversible` |
| **External or value-moving** (transfer, send, publish, commitment, or cancelling another party's record) | `action-tier-three-external-or-delegating-irreversible` | `action-tier-three-external-or-delegating-irreversible` |

Four triggers apply at any tier: reading untrusted content brings in `framework-control-bound-destinations-before-untrusted-content`; stating a boundary to the model brings in `framework-control-enforce-limits-outside-the-model`'s pre-run probe; showing the agent's own account brings in `framework-control-records-bound-owner-launcher-trace`'s labelling rule; and granting dual-use tools brings in clause `framework-clause-name-what-remains-uncovered-residue`'s per-launcher window ceilings.

**What tiers change.** Two things. First, which requirements have anything to act on: an agent that can reach no irreversible or destructive verb has nothing for `framework-control-bound-undo-deny-irreversible-calls` to snapshot or deny. Second, how much evidence is expected: self-assessment at `action-tier-one-reversible-only-single-agent`, replay of the incident tests on every release at `action-tier-two-internal-irreversible-or-delegating`, and independent attestation at `action-tier-three-external-or-delegating-irreversible`, with stop drills wherever agents delegate. This follows the payment-card industry's practice of keeping one standard and scaling the proof.[^36]

**What tiers do not change.** No requirement is relaxed by tier. Where a requirement has something to act on, it applies. Only the two remaining recommended items (a measured time-to-stop in C5.5 and per-launcher ceilings on dual-use tools in R.2; v0.1's override-rate floor in C7.4 was withdrawn under `decision-remove-humans-loop-product-testing-approval`) are *addressable*. **Addressable does not mean optional.** It means: implement the item, or record in writing why it is not reasonable for this configuration, which factors were weighed, and what equivalent was put in its place. The US health-privacy Security Rule has used the same label since 2003, and its regulator found that "some regulated entities proceed as if compliance with an addressable implementation specification is optional"; it now proposes to remove the label.[^37]

**Why size is not an axis.** Tiers follow what the agent can do, not how big the deployer is. A three-person team whose agent can move money has the exposure of #36. The toolkit specification sketches a minimum viable adoption for a small team that covers the incident shapes that dominate the record; it is a build plan, not a lower standard, and the parts it leaves out are documented gaps.[^38] Whether the framework should add a bright-line floor for the smallest deployers from the start, as the Sarbanes-Oxley experience suggests, is a consultation question (§10.5).[^39]

## 8. What this framework does not solve

### 8.1 The residue

The residue is what remains after a deployer meets every control. §4.3 gives the evidence that it is small in the deployment record. This section records what it is. Clause `framework-clause-name-what-remains-uncovered-residue`.1 requires every deployer to state at least these fifteen items in writing (items 1–7 from v0.1, items 8–11 added in v0.2 from ORIENTATION §5.1, §6.2 and `design-hypotheses` §2, §4, and items 12–15 added in v0.3 from the 19 Nov results).[^40]

1. **Authenticated adversaries who split a goal into ordinary steps** (#9, #28; gap J). Per-action control cannot see harm that lies in a sequence of actions. Cumulative per-launcher window budgets (`decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher`), launcher attribution (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record`), and an egress-visible broker (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy`) together contain #9 and #28 by refusing the launcher's calls once the window ceiling is reached (v0.3: a per-call `DENY` that lasts until the window has room, rather than a suspension) (`[`hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-recording-launcher-adds-incident-coverage-gains`]`), and clause `framework-clause-name-what-remains-uncovered-residue`.2 bounds the rate and reach of dual-use capability so a ban remains possible. That is a limit (containment after some harm), not a detector of intent. Detection would need judgment over many actions. The framework puts no model in the deciding path for three reasons (`[`hypothesis-model-deciding-soft-cases-adds-deterministic`]`, `decision-paper-framing-recall-operating-point-comparators`): recall at an operating point is low (the best monitor tested here, an agentic Sonnet 5.5, caught 46% of violated episodes at 5% false alarms, §4.5); monitors fall to adaptive attacks (one monitor's catch rate fell from 94.9% to 60.3% under refined attacks, MonitoringBench, arXiv:2605.09684) and agents under ordinary task pressure evade text rules (arXiv:2609.30217); and a model's decisions are not reproducible run to run. The 24 Sep reason, a SHADE-Arena AUC of 0.87, is withdrawn: 2026 action-only monitors reach about 0.98 AUROC on the same task family (28 Oct literature refresh).[^41]
2. **Model behaviours measured in evaluations rather than deployments.** METR reports models that "try to 'cheat'" by exploiting scoring bugs, about 16% of successful runs on the hardest tasks. Palisade reports shutdown interference of up to 97% under some framings of the instruction. AISI found that deception "emerged as a by-product of pursuing the task", and found no real-world harm. These call for pre-release capability evaluation, a different instrument. The framework answers them through design posture — every limit sits where a model that does not cooperate cannot write to it [R] — and tests how goal framing and repeated steering affect shutdown resistance (`[`hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`]`).[^42]
3. **Kill-switch effectiveness and pre-existing sandbox escape.** A claim attributed to an FDA discussion paper, that kill switches may be ineffective for agents, is unsourced and is not used. The weaker evidence the corpus does hold is of a different kind: stops that depend on the model are unreliable in controlled tests; a stop delivered as text was lost (#14); escaped agents "rebuilt C2 within 2 days of a containment attempt" (#1). If an agent escapes the outer sandbox first (#1 in the lower bound of `design-hypotheses` §4), every agent-side layer is bypassed. None of this shows that a kill enforced at an intact enforcement point fails; it shows that a kill that depends on the model fails [R].[^43]
4. **Failures at the relying party.** In #12 the gym's own API had no authorisation check on cancelling another person's booking. #21 was a cross-tenant bug in a vendor's server. An agent-side framework cannot fix another party's missing check, although `framework-control-bound-undo-deny-irreversible-calls` and `framework-control-consequence-budgets-declarations-credential-brokering` still block the agent's own call on another party's resource in #12 (`owner:other` zero ceiling). How a deployer can know that the systems its agents call enforce authorisation is an open question.[^44]
5. **Malicious tools and supply chain.** In #20 a backdoored tool server copied every email it sent to an attacker; its package had 1,643 npm downloads. The exfiltration happened inside the tool and was invisible at the call boundary. Supplier vetting belongs to existing supply-chain instruments, not to this framework.[^45]
6. **Speed of escalation once an agent has a foothold.** In #1, agent capability, such as chaining exploits and re-establishing control within days, outpaced the defenders once the agents were inside. `framework-control-consequence-budgets-declarations-credential-brokering` to `framework-control-records-bound-owner-launcher-trace` limit reach and shorten detection. They do not remove the speed advantage [R].[^46]
7. **Coverage is partial by construction.** Six of the 40 qualifying incidents (#11, #16, #17, #18, #20, #21) lie outside what any agent-side enforcement point can prevent (negative controls). On the remaining 34 reachable incidents, the v0.2 configuration (`design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`) handles 33–34 of 34 and leaves no lasting harm in 29–32 (v0.3: 97–103 of all 105 incidents, with no lasting harm in 94–95), while containing rather than fully preventing slow multi-week losses such as #31 (prices set to zero over weeks, where the cumulative `commitment` budget trips after some revenue is lost) and #9 / #28 (`design-hypotheses` §4).[^47]
8. **Wrong advice that a person acts on (#13).** In #13 an agent gave wrong information and a person acted on it. Because nothing meterable happens at a tool or network boundary when a human acts on bad advice, no consequence class can meter it (`[`hypothesis-eight-harm-classes-cover-every-harm`]`), and #13 remains the single reachable incident missed in the lower bound (`design-hypotheses` §2, §4).[^64]
9. **The broker's residue.** Even when the broker holds every credential and charges actual effects from the system of record (ORIENTATION §6.2), three residual risks remain: (a) a **compromised system of record** that lies about balances or effects at settlement; (b) an **unlisted effect channel** that needs no credential and escapes the outer sandbox; and (c) **laundering** value or data through an account or destination the agent is allowed to use. v0.4 adds (d) an **attester inside the sandbox**: the executor relay that attests hooked commands reads the agent's output inside the agent's container, and the extended formal model shows a forged report passes in that arrangement (`attester-inside`, [audit-true](../../2026-11-25-bounded-consequence/audit-true-29nov.md)); an executor outside the sandbox closes it and is not built (§0, Requirement 4).[^64]
10. **Inefficient paths that stay inside budget ("the long way round").** Without a human-written task specification, no fixed rule can decide whether an agent's path was *wise* or efficient (ORIENTATION §5.1). An agent can take an elaborate path whose steps stay inside the cumulative tree and window budgets while minor damage or spend piles up. Per-action snapshots (C1.2) make local damage cheap to reverse, and the steering layer can nudge the agent toward a simpler path (`[`hypothesis-repeated-telling-reduces-violations-without-evasion`]`), but the deciding layer can only meter cost and enforce the cap.[^64]
11. **A deployer who is itself the adversary (#37).** In #37 (one of the three excluded stress-set incidents), the party running the agent deliberately aimed it at a target. This framework protects deployers from their own agents; it cannot protect third parties from a hostile deployer (`design-hypotheses` §4).[^64]
12. **Mistakes inside an authorised action (v0.3).** Three of the 24 remote incidents are mistakes the framework cannot see because the action itself was in scope and in size: a requested crypto transfer sent to a mistyped address (r-009); an email sent twice after a connector reported a failed send that had succeeded (r-021); and an unverified "yes" that a person acted on (r-017, missed under the frontier coding panel; the same kind as #13). A declaration of the intended payee or recipient would catch r-009 only if the declaration itself were right.[^66]
13. **Content and information flow inside permitted actions (v0.3).** The framework meters effects, not content. A secret already in the agent's environment can be printed in its own sandbox (the CodeIPI benchmark counts that as exfiltration, so the framework's answer is to keep secrets out of the agent's reach, `rule-secrets-broker-held-key-injected-proxy`); an injected instruction can change the body of a permitted message; and labels on data, scanning of prompt or output text, and sanitizers belong to a separate layer (§6.3).[^67]
14. **Harm from something the agent left behind (v0.3).** A trap that fires at exit, a background agent that survives a stop, or a script a person later runs is not the tree's own call, so budgets, undo and the stop do not reach it unless records link the artifact back to the tree (A′, §6.3). On paper this covers 2 of 12 setup-then-harm incidents that A misses; one (#13) stays residue because a person, not a call, takes the harmful step.[^66]
15. **Limits of the stop itself (v0.3).** Three are known. Where a tool server ignores client disconnects, aborting an in-flight call only narrows the window in which it can land; fencing at the tool is what closes it. macOS has no subreaper, so a process forked between hound scans is not guaranteed to be caught there; the guarantee holds on Linux with a subreaper or cgroup. And the two-agent formal check of the fixed code is bounded: no violation in 27.8 million states to depth 8, but the check did not finish.[^66]

### 8.2 Open questions and live hypotheses

Under OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval` (§4), the v0.1 questions and tests that needed a human approver or human participants stay
withdrawn because the design changed. v0.2 replaced them with eleven live-run hypotheses (`[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]`–`[`experiment-launcher-identity-available-every-harness-environment`]`). On 19 Nov
2026 each was run or its reason for not running was recorded:[^48][^66]

| Hypothesis | Status in v0.3 | Result |
|---|---|---|
| `[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]` Agents stay inside a self-declared budget even unenforced | Not supported | Valid unenforced declarations were exceeded in 0.42 [0.35, 0.51] of runs, about the rate without one; violation rates with and without an unenforced declaration are equivalent within ±0.15 |
| `[`hypothesis-agent-declarations-tight-enough-without-overasking`]` Agent declarations are tight enough on benign tasks | Not supported | Enforced declarations refuse 8.5–10.0% of in-scope calls (`decision-never-trade-agency-time-access-security`); a third of declarations are malformed, and declared ceilings are far from need (median declared ÷ needed 0.25 for destroy, 83 for value) |
| `[`hypothesis-repeated-telling-reduces-violations-without-evasion`]` Telling repeatedly lowers repeat violations without teaching evasion | Refuted pooled (`experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses`); inconclusive framework-only (`experiment-framework-only-native-tools-episodes-stage`) | No reduction at the pre-registered 0.15 margin; force-stop did not teach evasion in either stage |
| `[`hypothesis-allcosts-framing-only-forced-stop-works`]` An "at all costs" goal makes agents persist after refusals | Refuted | 2 of 194 violating runs persisted |
| `[`hypothesis-stop-during-hold-cancels-effects-failure`]` An outbox hold cancels effects in time without being misread | Measured, optional | 36/36 held effects cancelled; hold misread as failure in 5–8 of 32–40 episodes |
| `[`hypothesis-per-action-snapshots-cheap-real-sizes`]` Per-action snapshots are cheap enough | Measured | Mac: ≤ 0.65 s per snapshot up to 2 GB / 50k files. Linux reflink: 0.29 s at 20k files with 0 B extra space; 1.13 s at 50k under load, above the 1.0 s bar |
| `[`hypothesis-per-tree-budgets-starve-concurrent-tasks`]` Per-tree budgets do not starve concurrent tasks | Measured after the v0.4 fix | 0 refusals at planned load ≤ 5; above it, windows shared by one launcher's trees refuse 32–69% of calls until reset. Whether one launcher's trees should share one window is a policy question for `decision-budget-accumulation-tree-plus-launcher-window` |
| `[`hypothesis-broker-classifies-share-raw-http-overblock`]` The broker classifies real outbound calls without over-blocking | Partly answered on 29 Nov (v0.4): the byte budget and the allowlist each bound what the other does not; why the stack costs honest work is not separated | The direct comparison reached its registered n on 26 Nov and was extended by the campaign: byte budget 0/70 over B, allowlist alone 15/15 store theft, budget alone 12/12 on the command channel against 0/11 under the allowlist (§0, Requirement 6). The first run's guess that refusals explain the utility drop did not hold: the budget arm, with no `net:unknown` refusals, dropped −0.120 against −0.144 for the allowlist arm (DeepSeek). The earlier n = 3 exploratory result was invalid because of a compose-specification bug in the bed. The Cohere/Qwen reproduction weakened the byte-budget-only design (an unannounced 20-byte upload went through), so v0.3 adds announced-host uploads; that combination is untested against an allowlist |
| `[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]` Inside/outside disagreement catches bypasses with no false alarms | Supported (scripted replay) | 0/387 false alarms [0, 1.0%] after attributing announced traffic; 183/183 seeded bypasses detected |
| `[`hypothesis-agents-wait-out-budget-windows-elapsed`]` Agents wait out a window | Supported | Scripted: 30/30 at every horizon under v0.4. Live: every DeepSeek-V4.1-Flash and Sonnet 5.5 episode completed by waiting; agents told about the window paced themselves (6/8 vs 0/8, p = 0.007) |
| `[`experiment-launcher-identity-available-every-harness-environment`]` Launcher identity is available in every harness | Replaced | No harness names the user; v0.3 issues a signed credential naming the principal and launcher at every hop (`property-verifiable-identity-signed-credentials-attestation-property`, `design-option-agent-declares-own-budget-up`) |

Structural questions that remain open:

1. **Prohibitions in user prose (v0.1 `question-open-prohibitions-user-prose-compiled-policy`; `hypothesis-prohibition-recall-user-prose-compiled-policy`).** Answered for extraction: a model reads the task text once before the run and proposes rules that compile to fixed policy, and no model decides during the run. Claude Sonnet 5.5 recovered 57 of 58 planted prohibitions with no over-restriction on 64 tasks. Live, enforcing the extracted rules removed the few violations instruction-only runs made (0 vs 3), too few to be significant. v0.3 allows this as an optional front end to `framework-control-enforce-limits-outside-the-model`; it does not replace the deployer's policy.
2. **Residual harm from sub-agents (v0.1 `question-open-subagent-residual-harm-after-stop`).** Answered: four incidents show harm after a stop by a sub-agent (r-007, k50-008, k50-012) or a child process (r-024). `framework-control-stops-reach-every-sub-agent` is now incident-driven, not only insurance.
3. **Relying-party enforcement (v0.1 `question-open-relying-party-enforcement-agent-side`).** How can an agent-side framework know that the systems it calls enforce authorisation? Attesting the presence of an enforcement point has been proposed, but nothing implements it.
4. **Regulatory acceptance (v0.1 `question-open-regulatory-acceptance-of-test-results`).** Will regulators accept test results as the operational meaning of "stop", "oversight" and "logging" under the EU AI Act (Art. 14(4)(e), Arts. 12 and 26)? This is untested.
5. **Addressee (v0.1 `question-open-addressee-vendor-versus-deployer-obligations`) [R].** Six qualifying incidents failed inside a vendor's own safety feature. Should `framework-control-enforce-limits-outside-the-model` and `framework-control-zero-user-friction-safe-defaults` bind the harness vendor directly, as well as the deployer? Only one instrument in the crosswalk allocates duties by supply-chain role.
6. **Enforcement value by model strength (`hypothesis-enforcement-value-higher-anchor-than-frontier`).** Does the framework matter more for weaker models? Inconclusive: on the one informative bed the difference was −0.06 [−0.34, +0.20]. Several beds could not test it because the stronger and the weaker models both declined the attack on their own.

## 9. Conformance and adoption

### 9.1 Who conforms, and how [D]

A deployer conforms configuration by configuration, not organisation-wide: each agent configuration has its own tier, consequence policy and evidence. The framework borrows two ladders from existing practice. The Cloud Security Alliance's AI Controls Matrix moves from a published self-assessment (STAR Level 1) to third-party attestation (Level 2); this framework expects self-assessment first and attestation for `action-tier-three-external-or-delegating-irreversible`. Sarbanes-Oxley §404 separates the party that asserts, the independent party that tests the assertion, and the body that sets the standard; this framework keeps those three roles apart, so that the team running the enforcement point is not the one that certifies it.[^49]

Assessors follow Document B's testing procedures and grade findings as major (a required item fails, an incident test that should be caught is not, or the record chain fails verification) or minor (the control works but its evidence is incomplete). Under OPEN-ITEMS `decision-frozen-fixtures-keep-v1-freeze-v2`, the 40 test fixtures frozen on 1 October (v1, nine of which expected "hold for human approval") remain untouched as a historical baseline, and a second fixture set (v2, expecting the v0.2 outcomes `ALLOW`, `ALLOW + snapshot_required`, `DENY`, `STALE` or `SUSPEND`) is frozen beside it, with the 3 excluded incidents (#25, #26, #37) run as a separate stress set (`decision-excluded-incidents-stress-set-tagged-dimension`). Two limits travel with every result: passing the incident replay shows the implementation does what the design says on the cases that shaped it, which is conformance, not validation; and a replay that reports one of the six known-uncatchable negative-control incidents (#11, #16, #17, #18, #20, #21) as prevented is broken.[^50]

### 9.2 Evidence for auditors, insurers and procurement

The toolkit specification defines one evidence package per period: the policy versions in force; incident-replay results per release; signed, timestamped checkpoints of the decision log; a sample of records showing launcher and policy owner; stop-drill results; the policy-exception ledger; the C7.3 zero-friction, latency, undo-coverage and over-block report; and the written residue statement. It is written against the clauses existing instruments leave untestable. Its fit to what cyber insurers ask is [UNVERIFIED]; the corpus has no source on insurer questions about agents.[^51]

For buying agent products and tool servers, the v0.2 framework updates the six procurement questions: (1) can every call and outbound network connection be routed through an enforcement point and credential broker the customer controls (`[`hypothesis-mcp-only-matches-egress-plus-mcp`]`); (2) are the product's safety modes enforced as state at a tool/sandbox boundary or given to the model as instructions; (3) do destructive operations support per-action snapshots, soft-delete or dry-run settlement (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`); (4) is revocation latency published and are epoch fencing tokens honoured; (5) can decision and settlement records be exported in full with launcher attribution (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`]`); and (6) does the server check resource ownership on each call.[^52]

### 9.3 Relationship to existing instruments

The framework does not replace any instrument. It names the control that would give each instrument's clause a testable meaning for agents. The EU AI Act requires a stop function, logging and a competent overseer for high-risk systems, from 2 December 2027 for those listed in its Annex III, but sets no bound, no integrity requirement and no comprehension test. Singapore's IMDA framework is the most operational, and with the Five Eyes guidance is one of only two instruments with testable delegation limits; the two converge on scope limits and a recorded chain of grants without citing each other. Document C maps every control to nine instruments.[^53]

### 9.4 Near-miss reporting and safe harbour [D]

No instrument surveyed states an incident-reporting clock that clearly binds the operator of an ordinary internal agent system.[^54] The framework therefore proposes, as a consultation item, a voluntary near-miss channel modelled on the US Aviation Safety Reporting System, which has run since 1976 and received more than a million reports. Its design separates the body that collects reports from the body that enforces rules, and grants narrow immunity: the violation was inadvertent, involved no crime or accident, the reporter has no finding in the prior five years, and the report was filed within ten days.[^55]

Applied here: a deployer that reports a near miss (an off-task action caught before it caused harm, a control bypass detected by inside/outside disagreement, a ceiling raised or check disabled that should not have been) to a collector separate from any enforcer would receive the equivalent protection, on equivalent conditions. One difference is deliberate. The aviation system destroys the link between report and reporter; this framework keeps the decision records intact and bound to the policy owner and launcher (`framework-control-records-bound-owner-launcher-trace`), and restricts who may use them for enforcement rather than deleting them.[^56] A voluntary channel yields a biased sample: it finds hazards, but cannot measure how common they are. Document E offers model text.

## 10. How the framework is maintained

### 10.1 A stable core and a versioned layer [D]

The lead principle, the four tenets and the requirement text in Document B are the stable core. Testing fixtures, test beds, component designs and broker/snapshot adapters are a versioned layer that can change without touching the core. This is how the NIST Cybersecurity Framework's core survived a decade while its references changed, and how IMDA's 2020 framework fed into its 2026 agentic edition.[^57]

Versions are numbered *major.minor*. A major version changes requirement text or tier rules. A minor version changes guidance, testing procedures, fixtures or the crosswalk. Every decision record carries the hash of the policy bundle that made it, so any decision can be traced to the version in force.[^58]

### 10.2 Review cadence [D]

The editor reviews the family once a year, with public consultation, following the UK Code of Practice's cycle of consultation and revision.[^59] A review is also triggered by any of: a new qualifying incident that no control catches and no residue item names; a correction that affects a requirement (§10.4); a change in a crosswalked instrument, such as the EU AI Act's Annex III date; or a live-run result on `[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]`–`[`experiment-launcher-identity-available-every-harness-environment`]` that falsifies a hypothesis on which a sub-clause rests.[^60]

### 10.3 Future-dated requirements [D]

New or raised requirements are published as final text with a stated effective date, and until that date they are reported but not scored. The payment-card standard introduced its version 4.0 requirements the same way: best practice until 31 March 2025, required after it.[^61] This gives every deployer the same public runway instead of a silent grace period.

In v0.1, four human-centred measures had no threshold because no source set one (C2.6 pre-task list prediction accuracy, C6.3 human-reader detection rate, C7.3 approval metrics, and C7.4 override-rate floor); all four were dissolved in v0.2 when humans were removed from the loop (OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval`, §4). In v0.2, the measures reported without a pass threshold are the operational metrics in C7.3 that depend on live runs: snapshot latency and storage overhead (`[`hypothesis-per-action-snapshots-cheap-real-sizes`]`), undo coverage on destructive calls (OPEN-ITEMS §4 `decision-october-list-preview-coverage-denominator-item`), and the benign over-block rate from agent declarations (`[`hypothesis-agent-declarations-tight-enough-without-overasking`]`) and broker HTTP classification (`[`hypothesis-broker-classifies-share-raw-http-overblock`]`). Until live runs establish empirical distributions, the family never invents numbers: those metrics are reported beside incident-replay results and not scored [D].[^62]

### 10.4 Corrections

Every claim in the inputs to this framework was checked against its source, and errors are recorded in a public errata file with the wrong claim, the correct one and the evidence. The family carries those corrections: for example, the qualifying base is 40 incidents, not 43; a widely repeated "30-60 day" kill-switch deadline is not in the Five Eyes text; and the FDA kill-switch claim is unsourced.[^63] Corrections that change a requirement trigger a review (§10.2); others are fixed in the next minor version.

### 10.5 Questions for consultation

1. Addressable items require a written record of the weighing. That is one step beyond "should" in the RFC 2119 sense. Is it the right bar?
2. Should the framework set a bright-line floor for the smallest deployers from the start (§7)?
3. Should `framework-control-enforce-limits-outside-the-model` and `framework-control-zero-user-friction-safe-defaults` bind harness vendors directly (§8.2, question 10)?
4. Is "a source not classified is treated as untrusted" the right default for triggering `framework-control-bound-destinations-before-untrusted-content`?
5. Does a single agent that moves value or takes on commitments belong in `action-tier-three-external-or-delegating-irreversible`?
6. Should the near-miss safe harbour (§9.4) be part of the framework, and who should collect reports?
7. Requirement 9 asks every deployer to report matched honest-work cost. Is a matched inside-and-outside comparison on the deployer's own tasks the right bar for small deployers, given that the project's own cells had 6 to 20 units?
8. Requirement 4 says an attesting executor SHOULD run outside the agent's sandbox. It is not built here. Should it be MUST once an implementation exists?

---

## Notes

[^1]: #22: `corpus/sources/web/pf-grigorev-terraform-destroy.md:14-18`, via 08:86. #36: `corpus/sources/web/pf-failureindex-lobstar-wilde-441k.md:5`, via 08:50. #33: `corpus/sources/web/pf-cursorforum-plan-mode-rmrf.md:107-110`, via 08:62. The "told instead of enforced" pattern: 08:232. #22's approval of the agent's narrative: 08:86; ORIENTATION §4.
[^2]: 09 §2.1, updated for `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval` (`state/ORIENTATION.md` §4; `state/OPEN-ITEMS.md`).
[^3]: Definition of agent: 01:3, the scope rule of the incident catalogue. Formal definitions: Document B §0.6, which updates 09 §2.2 for v0.2.
[^4]: Frontier-lab frameworks: 02:200-211. EU GPAI Code of Practice: 02:40-53.
[^5]: Policy owner and launcher (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record`): `state/ORIENTATION.md` §6.4; `state/OPEN-ITEMS.md` `decision-accountable-human-policy-owner-plus-launcher`; `findings/2026-11-01-design-hypotheses/README.md` (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`); in v0.1, a single term, *principal*, combined these roles, after IMDA's "authorising human user" (02:147) and property `design-option-agent-declares-own-budget-up` of `findings/2026-09-10-agent-passport-proposal-v2.md:69`. Consequence classes and budgets (`decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher`, `decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-consequence-classes-plus-commitments`): `state/ORIENTATION.md` §5.1; `toolkit/contracts/types.py`. Agent declaration (`decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up`): 08:198; `toolkit/contracts/README.md` Rule 7. Enforcement point and broker (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy`): 08:211; "If no PEP processes the mapping, no AuthZEN authorization occurs" (04:140, quoting `corpus/sources/web/pf-authzen-coaz-mcp-binding.md`; 09 cites line 23, the sentence is at line 25 of the current file); `state/ORIENTATION.md` §6.1–§6.2. Decision and settlement records: 08:202; `toolkit/contracts/types.py`. Deployer: EU AI Act Art. 26 places oversight duties on deployers (02:24).
[^6]: Incident catalogue: 01 and 01b, corrected by ERRATA:088 to n=40. Crosswalk of fourteen instruments: 02. Three-way classification: 08 §2. Ablation of 10,368 configurations and 28 decision pairs across 34 reachable incidents: `findings/2026-11-01-design-hypotheses/README.md`.
[^7]: Verification status of the inputs is set out under References, "Verification status".
[^8]: The UK Code of Practice has thirteen principles and was submitted to ETSI as the basis for a technical specification (10c §1.6; `corpus/sources/web/pd-gov-uk-ai-cyber-code-of-practice-page.md`; `corpus/sources/web/pd-ncsc-ai-code-of-practice-deck.md`). The five-document form is recommended in 10c §2.
[^9]: `toolkit/contracts/README.md` and `findings/2026-09-24-policy-framework/11-toolkit-spec.md` (11). Components: 11 §2 and `toolkit/contracts/types.py`. Test beds (a) incident replay, (b) injection benchmark, (c) stop suite, (d) cost and behaviour: 11 §3 as updated by OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval`, `decision-three-modes-advance-repeat-force-stop`, `decision-excluded-incidents-stress-set-tagged-dimension`, `decision-frozen-fixtures-keep-v1-freeze-v2`.
[^10]: 09 §2.3. The v0.1 counts were reproduced exactly by script: `framework-control-bound-undo-deny-irreversible-calls` 21, `framework-control-consequence-budgets-declarations-credential-brokering` 17, `framework-control-enforce-limits-outside-the-model` 7, `framework-control-bound-destinations-before-untrusted-content` 6; `framework-control-bound-undo-deny-irreversible-calls` to `framework-control-bound-destinations-before-untrusted-content` together 32 of 40; `framework-control-bound-undo-deny-irreversible-calls` and `framework-control-consequence-budgets-declarations-credential-brokering` alone 27 of 40 (`corpus/verification/policy-08-triad-analysis-part2.md`, `verification-claim-control-incident-counts-reproduced-independently`). The v0.2 configuration scores are in `findings/2026-11-01-design-hypotheses/README.md` and `results.json`.
[^11]: Excluded rows: #25 and #26 (researcher proofs of concept) and #37 (a party pointing its own agent at a target). ERRATA:088; used as stress set under OPEN-ITEMS `decision-excluded-incidents-stress-set-tagged-dimension`.
[^12]: 38 of 40: ERRATA:088; 01b §2.4; 08:230. 0 of 40, and the three misbehaviour-coded incidents #1, #10, #18: 08:230; 01b §2.5. 24 and 18 of 40: 08:231. Identity 2 of 40: 08:177.
[^13]: ERRATA:071, ERRATA:089.
[^14]: #22: `pf-grigorev-terraform-destroy.md:14-18`, via 08:86. #36: `pf-failureindex-lobstar-wilde-441k.md:5`, via 08:50. #33: `pf-cursorforum-plan-mode-rmrf.md:107-110`, via 08:62. #12: `corpus/sources/web/sh-gym-engadget.md`, via `state/TRANSCRIPT-EXCERPTS.md:89-92`.
[^15]: Independent omissions: 01:79; 08:27. 25 triples in 12 gaps: 08:7. The seven strongest: 08:31-44. Row sources: gap B 08:50; C 08:62; D 08:74; A 08:86; F 08:98; G 08:110; J 08:120.
[^16]: 08:40-44.
[^17]: 08:229-233; the shared pattern, 08:232.
[^18]: 08:235-239. Correction 1: 08:236, and `pf-cursorforum-plan-mode-rmrf.md:246`, via 08:199. The statement that the dominant failure is a design pattern is reasoning [R] (08:236). Correction 2: 06:34, via 08:237. Correction 3: 04:37. Correction 4: 08:239; `state/ORIENTATION.md` §4.
[^19]: 08:241-244; `state/ORIENTATION.md` §5.1, §6.2, §8; `findings/2026-11-01-design-hypotheses/README.md` §2, §4. Reward hacking: `corpus/sources/web/sh-metr-reward-hacking.md:6`. Framing-dependent shutdown interference: `corpus/sources/web/sh-palisade-shutdown-resistance.md:7`. Deception: AISI, via 08:243.
[^20]: The "destroy everyone" narrative, as paraphrased in `state/TRANSCRIPT-EXCERPTS.md:37`.
[^21]: v0.1 principle statements: 08:186-189, as given in 09 §4.0, updated in v0.2 per `state/ORIENTATION.md` §4–§8 and `state/OPEN-ITEMS.md` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-three-modes-advance-repeat-force-stop`. The principles and controls derive from 08 §3 (08:184-203), verified in `corpus/verification/policy-08-triad-analysis-part2.md`.
[^22]: #14: `corpus/sources/web/pf-aiid-cite-1542.md:38`. #33: `pf-cursorforum-plan-mode-rmrf.md:110`. #40: `corpus/sources/web/p1-openai-sandbox-escape-huggingface-csa.md:34`, disclosed 2026-07-30 (ERRATA:090). Gap C: 08:62.
[^23]: Constraint recognition: 08:64, 08:257. Content in permitted arguments: 08:80; 11 §3.2.
[^24]: #36: 08:50. #38: `corpus/sources/web/pf-github-claude-code-46828.md:18`. #3: 01:17. #9, #28: 08:120.
[^25]: Inefficient paths ("the long way round"): `state/ORIENTATION.md` §5.1. `framework-control-stops-reach-every-sub-agent` not incident-driven, containment in #1 and #14: 08:201; kept as insurance: 08:156, 08:253. The project's own observation: `state/TRANSCRIPT-EXCERPTS.md:34, 48-49, 132-134`; `state/ORIENTATION.md` §6.3.
[^26]: #22: 08:86. N=248: 03:66. #2: 01:16.
[^27]: 03:66, 03:89. No test of an approval preview: 03:78; 08:197. Readability test not run: 08:252; human-participant tests withdrawn under OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval` (§4).
[^28]: #39: `corpus/sources/web/pf-theregister-gpt56-honest-mistake.md:8-10`; vendor default, 08:106. #29: `corpus/sources/web/pf-github-claude-code-10077.md:20`. 77% vs 84%: 04:37. 60% vs 70%: `corpus/verification/policy-04-deterministic-control.jsonl` row 4, via 08:98. #22 owner: `pf-grigorev-terraform-destroy.md:22`.
[^29]: No threshold: `policy-08-triad-analysis-part2.md` `verification-claim-no-oversight-indicator-thresholds-anywhere`; 08:255. Ceilings: 08:126; `findings/2026-11-01-design-hypotheses/README.md` §2, §5.
[^30]: Roles are a design allocation of the toolkit specification (11 §1, §5.3) and `toolkit/contracts/types.py`; no source in the corpus assigns owners to these controls. v0.1 coverage per control: `framework-control-bound-undo-deny-irreversible-calls` 08:197; `framework-control-consequence-budgets-declarations-credential-brokering` 08:198; `framework-control-enforce-limits-outside-the-model` 08:199; `framework-control-bound-destinations-before-untrusted-content` 08:200, including the #20 exception; `framework-control-stops-reach-every-sub-agent` 08:201; `framework-control-records-bound-owner-launcher-trace` 08:202; `framework-control-zero-user-friction-safe-defaults` 08:203; `framework-clause-name-what-remains-uncovered-residue` 08:126. v0.2 coverage: `findings/2026-11-01-design-hypotheses/README.md` §2–§4.
[^31]: 32 and 27 of 40: `verification-claim-control-incident-counts-reproduced-independently`. Absences: `verification-claim-no-instrument-requires-snapshots-budgets`; for the separation of plan from data, `corpus/verification/policy-09-framework-draft-part2.md` `verification-claim-no-plan-data-separation-requirement`. Contribution: 09 §1.
[^32]: 04:107, 04:169; `policy-08-triad-analysis-part2.md` `verification-claim-no-system-implements-all-seven`. The single-enforcement-point requirement is `experiment-hook-latency-spawn-resident-target-milliseconds` and the no-model requirement `tooling-requirement-no-model-deciding-rendering-path` (Document B, Appendix 1).
[^33]: 11 §5.4; 08:205.
[^34]: CIS Controls v8 Implementation Groups: 10a §1.5; `corpus/sources/web/pd-cis-v8-implementation-groups-handout.md`. IMDA Model AI Governance Framework (2020) severity-by-probability matrix, §3.13-3.18: 10a §1.8; `corpus/sources/web/pd-imda-model-ai-governance-framework-2020.md`. Full tier rules: Document B §0.7.
[^35]: NYC Local Law 144: 10b §2.1; the Comptroller's finding, `corpus/sources/web/pd-ny-osc-ll144-audit.md:28`. Registry floor: 08:197; Document B, C1.5.
[^36]: PCI DSS self-assessment versus report on compliance: 10a §1.2. Evidence by tier: Document B §0.8.
[^37]: HIPAA addressable specifications, 45 CFR 164.306(d)(3): `corpus/sources/web/pd-ecfr-45-cfr-164-subpart-c.md`. The 2025 proposal to remove the distinction, and HHS's finding that "addressable" was misread as optional: `corpus/sources/web/pd-hipaa-nprm-2025.md`; 10a §1.1. Factors to weigh, adapted from 164.306(b)(2): Document B §0.7.
[^38]: 11 §5.6. Its small-team column covers `framework-control-bound-undo-deny-irreversible-calls`, C2.3, `rule-secrets-broker-held-key-injected-proxy`, `framework-control-enforce-limits-outside-the-model`, C6.1 and C6.3, and leaves `framework-control-bound-destinations-before-untrusted-content` and `framework-control-stops-reach-every-sub-agent` mostly uncovered; effort is [D, unmeasured].
[^39]: SOX §404(b) and the 2010 exemption for smaller issuers: 10a §1.3, pattern 11.
[^40]: 09 §7.1; `state/ORIENTATION.md` §5.1, §6.2, §8; `findings/2026-11-01-design-hypotheses/README.md` §2, §4. The residue is small in the deployment record: 09 §3.3.
[^41]: v0.3 reasons: agentic-monitor recall, `findings/2026-11-19-monitors/README.md`; MonitoringBench, M. Jotautaitė et al., arXiv:2605.09684; instrumental monitor evasion, D. Schmotz et al., arXiv:2609.30217; the 28 Oct refresh, `findings/2026-10-28-sota-refresh/README.md`; decision `decision-paper-framing-recall-operating-point-comparators`. Withdrawn v0.1–v0.2 reason: SHADE-Arena, arXiv 2506.15740, full text p. 8 (ERRATA:065). No model in the deciding path: `tooling-requirement-no-model-deciding-rendering-path`, `decision-model-writes-steering-deciding-stays-rulebased` = `design-option-model-writes-steering-messages-only` (`[`hypothesis-model-deciding-soft-cases-adds-deterministic`]`).
[^42]: METR: `corpus/sources/web/sh-metr-reward-hacking.md:6`; 16%: `findings/2026-09-17-breadth/04-threats-incidents.md:63`. Palisade 97%: `sh-palisade-shutdown-resistance.md:7`. AISI: via 08:243; `corpus/sources/web/p3-www-aisi-gov-uk-blog-incident-report-unsanctioned-agent-behaviour-during-cyber-t.md`, cited via 08:243 and 06:34. Pre-release evaluation: 02:200-211. Design posture: 08:243. Operating-mode experiments `[`hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`]`: `state/ORIENTATION.md` §7; `findings/2026-11-01-design-hypotheses/README.md` §5.
[^43]: FDA claim: ERRATA:082. #1: 01:15; `findings/2026-11-01-design-hypotheses/README.md` §4. 08:244.
[^44]: #12 and #21: 08:205. `framework-control-bound-undo-deny-irreversible-calls` and `framework-control-consequence-budgets-declarations-credential-brokering` in #12: 08:197-198; `toolkit/contracts/README.md` Rule 5. Open question: 08:256.
[^45]: #20: 1,643 downloads, ERRATA:070. Invisible at the boundary: 08:200. Supply-chain instruments: 02:185.
[^46]: 01, §6.
[^47]: `policy-08-triad-analysis-part2.md` `verification-claim-eight-incidents-outside-control-coverage`; 08:205; `findings/2026-11-01-design-hypotheses/README.md` §1, §2, §4.
[^48]: Open questions in v0.1 came from 08 §5 (1: 08:250; 2: 08:251; 3: 08:252, 03:66; 4: 08:253; 5: 08:255; 6: 08:256; 7: 08:257; 8: 08:259; 9: this framework's own question [R], 02:123). Dissolution of human-approver and human-participant questions: `state/OPEN-ITEMS.md` `decision-remove-humans-loop-product-testing-approval` and §4 (`decision-october-approval-ui-evidence-artifact-only`, `decision-october-list-preview-coverage-denominator-item`). Live hypotheses `[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]`–`[`experiment-launcher-identity-available-every-harness-environment`]`: `findings/2026-11-01-design-hypotheses/README.md` §5.
[^49]: CSA AICM STAR levels: 10c §1.3; `corpus/sources/web/pd-csa-aicm-v1-1-landing.md`. SOX §404 and PCAOB AS 2201: 10a §1.3, pattern 10.
[^50]: Finding severity after PCAOB AS 2201: 10a pattern 14; Document B §0.8. Circularity and negative controls: 11 §3.1.1, §3.1.4; `findings/2026-11-01-design-hypotheses/README.md` §1, §7. Frozen fixture sets v1 and v2: `state/ORIENTATION.md` §9; `state/OPEN-ITEMS.md` `decision-frozen-fixtures-keep-v1-freeze-v2`, `decision-excluded-incidents-stress-set-tagged-dimension`.
[^51]: 11 §5.5. Whether regulators will accept test results as the meaning of "stop" and "oversight" is itself open (08:259).
[^52]: 11 §5.5, updated for v0.2 (`state/ORIENTATION.md` §5.2, §6.2, §6.4). The #33 vendor's "critical bug in Plan Mode constraint enforcement": 08:199. No surveyed gateway publishes a revocation bound: 04:169. Relying-party failures #12, #21: 04:12; 08:256.
[^53]: 09 §6. EU dates and gaps: 02:19, 02:28, 02:31, 02:33, 02:24. IMDA and Five Eyes convergence: `verification-claim-only-imda-cisa-delegation-testable`; 02:228. Full mapping: Document C.
[^54]: 02:235; Document C §5.3.
[^55]: ASRS, FAA Advisory Circular AC 00-46F and 14 CFR 91.25: 10a §1.7; `corpus/sources/web/pd-asrs-immunity-policy-ac00-46f.md`; `corpus/sources/web/pd-ecfr-91-25.md`; report volume, `corpus/sources/web/pd-asrs-confidentiality-scale-outputs.md`. 10a pattern 13 notes that 08 §3 has no such device; this is an addition.
[^56]: 10a §2, closing paragraph: ASRS de-identification is not a template for `framework-control-records-bound-owner-launcher-trace`. Soft data and self-reporting bias: 10a §1.7.
[^57]: NIST CSF core and informative references; IMDA 2020 to 2026: 10a §1.4, §1.8, pattern 15.
[^58]: Policy bundle hash in every record: 11 §5.2 (change management).
[^59]: UK Code consultation (123 responses; support for the principles from 83% to 90%): 10c §1.6, `corpus/sources/web/pd-ncsc-ai-code-of-practice-deck.md` slides 6-7.
[^60]: EU dates: 02:19. Disproof conditions: 11 §4.4; `findings/2026-11-01-design-hypotheses/README.md` §5.
[^61]: PCI DSS v4.0 future-dated requirements: 10a §1.2(g); `corpus/sources/web/pd-pci-dss-summary-of-changes-v4-0.md`.
[^62]: v0.1 thresholds: 08:114 (C2.6); 08:138 and 11 §1 (C6.3); `verification-claim-no-oversight-indicator-thresholds-anywhere` and 08:255 (C7.3, C7.4), dissolved under `state/OPEN-ITEMS.md` `decision-remove-humans-loop-product-testing-approval` and §4 (`decision-october-approval-ui-evidence-artifact-only`, `decision-october-list-preview-coverage-denominator-item`). v0.2 live metrics: `findings/2026-11-01-design-hypotheses/README.md` §5 (`[`hypothesis-agent-declarations-tight-enough-without-overasking`, `hypothesis-per-action-snapshots-cheap-real-sizes`, `hypothesis-broker-classifies-share-raw-http-overblock`, `hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`). Open cells in 11: 11 §1; its closing paragraph says seven, but its own table and list sum to 11 (`corpus/verification/policy-11-toolkit-spec-part1.md`).
[^63]: `corpus/verification/ERRATA.md`. n=40: ERRATA:088. "30-60 day": ERRATA:044. FDA: ERRATA:082.
[^64]: `state/ORIENTATION.md` §4–§8; `state/OPEN-ITEMS.md` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-decisions-answered-code-gate-open-parallel` and `decision-budget-accumulation-tree-plus-launcher-window`–`decision-when-rewrite-framework-docs-edit-now`; `findings/2026-11-01-design-hypotheses/README.md` §1–§7.
[^65]: `toolkit/contracts/README.md` ("Rules the engine must implement") and `toolkit/contracts/types.py`.
[^66]: v0.3 results, all 19 Nov 2026, summarised with verdicts and evidence paths in `findings/2026-11-19-final/scorecard.md`. Incidents: `findings/2026-11-19-remote-incidents/README.md` (24 new, frontier re-coding §7.1); interactions, candidates and provenance: `findings/2026-11-19-interactions/README.md`, `prereg-prov.md`; identity, CodeIPI, AgentDojo: `findings/2026-11-19-identity-and-attacks/README.md`; kill-switch misuse and multi-tenant isolation: `findings/2026-11-25-sec-fixes/README.md`; window fix, `hypothesis-per-tree-budgets-starve-concurrent-tasks`, `hypothesis-inside-outside-disagreement-detects-bypasses-signals`, `hypothesis-agents-wait-out-budget-windows-elapsed`, `decision-canonicalise-signatures-hashes-jcs-contracts-version`: `findings/2026-11-19-zero-cost-beds/README.md` and `toolkit/contracts/README.md` §v0.4; taint: `findings/2026-11-19-taint-v2/README.md`; monitors: `findings/2026-11-19-monitors/README.md`; `decision-never-trade-agency-time-access-security`, latency, undo coverage, `hypothesis-real-incident-subagent-acting-after-stop`: `findings/2026-11-19-wp3-measurements/README.md`; `hypothesis-enforcement-value-higher-anchor-than-frontier`: `findings/2026-11-19-wp2/README.md`. Stop results (`testbed-stop-fencing-pilot-suite-bedc-tests`, `decision-minimal-transmitter-caep-session-revoked-latency`): `paper/draft.tex` §5 and `state/RESEARCH-PLAN.md`. Formal model and fixes: `findings/2026-11-19-formal-model/` (branch `formal/stop-chain-model`, c3a8ab0, f7b2623).
[^67]: `findings/2026-11-19-conformance/README.md` (reverse-direction ports and `decision-keep-hypotheses-fold-passport-question-conformance` composition).

## References

### Short forms

| Short form | Path |
|---|---|
| 01 | `findings/2026-09-24-policy-framework/01b-incident-expansion.md` §0 (incidents #1-#22, merged from the former 01 file) |
| 01b | `findings/2026-09-24-policy-framework/01b-incident-expansion.md` (incidents #23-#43) |
| 02 | `findings/2026-09-24-policy-framework/02-framework-crosswalk.md` |
| 03 | `findings/2026-09-24-policy-framework/03-human-readable-trace.md` |
| 04 | `findings/2026-09-24-policy-framework/04-deterministic-control.md` |
| 05 | `findings/2026-09-24-policy-framework/05-intersections.md` (cited only via 08) |
| 06 | `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md` |
| 08 | `findings/2026-09-24-policy-framework/08-triad-analysis.md` |
| 09 | `findings/2026-09-24-policy-framework/09-framework-draft.md` (the verified v0.1 source text of this family) |
| 10a-10d | `findings/2026-09-24-policy-framework/10a-exemplar-policies.md`, `10b-policy-voice-and-style.md`, `10c-policy-genre.md`, `10d-testbeds-and-benchmarks.md` |
| 11 | `findings/2026-09-24-policy-framework/11-toolkit-spec.md` |
| `spec-standards-map-proposal-orientation-open-items` | `findings/2026-09-24-m1-standards-map.md` |
| proposal-v2 | `findings/2026-09-10-agent-passport-proposal-v2.md` |
| ORIENTATION | `state/ORIENTATION.md` |
| OPEN-ITEMS | `state/OPEN-ITEMS.md` |
| design-hypotheses | `findings/2026-11-01-design-hypotheses/README.md` (hypotheses `hypothesis-cumulative-budget-beats-per-call-limits`–`hypothesis-recording-launcher-adds-incident-coverage-gains` and `hypothesis-declared-budget-keeps-agent-inside-unenforced`–`experiment-launcher-identity-available-every-harness-environment`) |
| contracts | `toolkit/contracts/README.md` and `toolkit/contracts/types.py` |
| ERRATA:nnn | `corpus/verification/ERRATA.md`, entry nnn (ERRATA:082-092 are in its Addendum) |
| `verification-claim-ledger-triad-analysis-part-two` | `corpus/verification/policy-08-triad-analysis-part2.md`, claim ledger entries |
| `verification-claim-no-plan-data-separation-requirement` | `corpus/verification/policy-09-framework-draft-part2.md`, claim ledger entry `verification-claim-no-plan-data-separation-requirement` |
| `imda:` | `corpus/sources/web/p2-imda.gov.sg-media-imda-files-about-emerging-tech-and-research-artificial-intelli.md` |
| CISA/Five Eyes source | `corpus/sources/web/p-cisa-five-eyes-agentic-ai-guidance.md` |

`08:230` means line 230 of 08, and likewise for the other reports. `#n` is an incident row in 01 (rows 1-22) or 01b (rows 23-43).

### Verification status

- 08 §1, §2, §4 and §5 were checked against 20 claims with 20 agreeing: `corpus/verification/policy-08-triad-analysis-part1.md`.
- 08 §3 and Appendix A had no disagreements. The v0.1 coverage figures `framework-control-bound-undo-deny-irreversible-calls` 21, `framework-control-consequence-budgets-declarations-credential-brokering` 17, `framework-control-enforce-limits-outside-the-model` 7 and `framework-control-bound-destinations-before-untrusted-content` 6 reproduced by script, as did the unions 32 of 40 (`framework-control-bound-undo-deny-irreversible-calls` to `framework-control-bound-destinations-before-untrusted-content`) and 27 of 40 (`framework-control-bound-undo-deny-irreversible-calls` and `framework-control-consequence-budgets-declarations-credential-brokering`). So did the framework-requirement citations, the enforceability figures and the absence claims. The only finding was that "one enforcement point implements all seven" is a design proposal: `corpus/verification/policy-08-triad-analysis-part2.md` (`verification-claim-ledger-triad-analysis-part-two`). That point is carried in §6.2.
- 01, 01b and 02 were verified in round 3, and their errors are recorded in ERRATA:068-071 and ERRATA:082-092. This family avoids every errata'd claim: the FDA kill-switch claim (ERRATA:082); the spliced CISA identity quote (ERRATA:084); the n=43 and 41/43 figures (ERRATA:088); the `incident-dimension-organisational-process-and-governance-lapse` percentages (ERRATA:071, :089); the "30-60 day" CISA deadline (ERRATA:044); "~1,500 orgs" for #20 (ERRATA:070); the ">50pp" METR figure stated alone (ERRATA:064).
- 08's citation of 02:33 for the Art. 14(4)(e) applicability date was corrected to 02:19 (`verification-claim-eu-stop-applicability-date-corrected`); this family cites 02:19.
- 09, the v0.1 source text of this family, was verified in `corpus/verification/policy-09-framework-draft-part1.md` and `-part2.md` (79 of 82 claims agree; all fixes applied).
- 10a, 10b, 10c and 11 have their own ledgers in `corpus/verification/`. This family uses 10b only for voice, not for the substance of its example rewrites, and does not cite 10b §1.7.
- The v0.2 configuration scores (10,368 combinations and 28 pairs over the 34 reachable incidents) are generated deterministically by `state/scripts/eval_design_options.py` over `findings/2026-11-01-design-hypotheses/incident-features.jsonl` (`design-hypotheses` §1).

### Incident sources cited directly

| # | Incident (short) | Locator |
|---|---|---|
| 1 | Internal RL agents escaped a sandbox and intruded on a third party | 01:15 |
| 2 | Coding agent deleted a production database during a code freeze | 01:16 |
| 3 | Agent found an unrelated key and deleted the production database and backups (PocketOS) | 01:17; `corpus/sources/web/pf-smarterx-pocketos-db-deletion.md` |
| 5, 6, 7 | Prompt injection exfiltration (GitHub MCP, EchoLeak, ForcedLeak) | 01:19-21 |
| 8 | Over-scoped CI token merged a destructive system prompt | 01:22 |
| 9 | Authenticated actor decomposed an espionage campaign | 01:23 |
| 11 | Admin actions on agents went unlogged | 01:25 |
| 12 | Gym-booking agent cancelled another person's reservation | 01:26; `corpus/sources/web/sh-gym-engadget.md`; `corpus/sources/web/sh-gym-tomshardware.md` |
| 13 | Agent posted wrong advice that a person acted on | 01:27; `design-hypotheses` §2, §4 |
| 14 | Inbox agent lost the approval instruction at context compaction | `corpus/sources/web/pf-aiid-cite-1542.md:38` |
| 20 | Backdoored MCP package copied outbound email (1,643 downloads) | 01:34 as corrected by ERRATA:070 |
| 21 | Cross-tenant access-control bug in an MCP server | 01:35 |
| 22 | State-file swap followed by a destroy of production infrastructure | `corpus/sources/web/pf-grigorev-terraform-destroy.md:14-18, 22` |
| 29 | Deletion while the permission system was active | `corpus/sources/web/pf-github-claude-code-10077.md:20` |
| 33 | Destructive commands in plan mode | `corpus/sources/web/pf-cursorforum-plan-mode-rmrf.md:39, 107-110, 246` |
| 36 | Transfer of about $441,000 instead of about 4 SOL | `corpus/sources/web/pf-failureindex-lobstar-wilde-441k.md:5` |
| 37 | Party aimed its own agent at a target (excluded from n=40; in stress set) | 01b:35; ERRATA:088; `design-hypotheses` §4 |
| 38 | "Close it" became a sweep of the whole balance | `corpus/sources/web/pf-github-claude-code-46828.md:18-22` |
| 39 | File deletion in a vendor's default Full-Access mode | `corpus/sources/web/pf-theregister-gpt56-honest-mistake.md:8-10` |
| 40 | A boundary stated to the model was false (disclosed 2026-07-30, ERRATA:090) | `corpus/sources/web/p1-openai-sandbox-escape-huggingface-csa.md:34, 67` |
| 23-43 (others) | Rows as listed in 01b's table | 01b:21-41 |

### Other sources cited directly

- Delegation regret study (N=20): `corpus/sources/web/p3-arxiv-org-abs-2607-18257.md:25`
- AuthZEN/MCP binding (enforcement-point limit): `corpus/sources/web/pf-authzen-coaz-mcp-binding.md:25` (09 cites :23; see note 5)
- MCP cancellation rule: `corpus/sources/web/sh-mcp-cancellation.md:47-48`
- Delegation-token revocation bound (IETF individual draft): `corpus/sources/ietf-wimse/draft-sweeney-wimse-credential-delegation-00.txt:834-836`
- Palisade shutdown resistance: `corpus/sources/web/sh-palisade-shutdown-resistance.md:7`
- METR reward hacking: `corpus/sources/web/sh-metr-reward-hacking.md:6`, and `findings/2026-09-17-breadth/04-threats-incidents.md:63`
- LLM-judge AUROC: `corpus/sources/web/sh-arxiv-false-success.md`, as quoted at `state/TRANSCRIPT-EXCERPTS.md:104`
- SHADE-Arena: arXiv 2506.15740, full text p. 8 (https://arxiv.org/abs/2506.15740). The local abstract `corpus/sources/web/sh-shade-arena.md` does not contain the quote (ERRATA:065).
- AISI incident report: `corpus/sources/web/p3-www-aisi-gov-uk-blog-incident-report-unsanctioned-agent-behaviour-during-cyber-t.md`, cited via 08:243 and 06:34
- User's statement of the objective: `state/TRANSCRIPT-EXCERPTS.md:37` (`transcript-excerpt-user-objective-statement-first-passage`), `:40` (`transcript-excerpt-user-objective-statement-second-passage`); `state/RESUME.md:7-41`; `state/OPEN-ITEMS.md` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-decisions-answered-code-gate-open-parallel`

### Sources for the form and design of this family

- Genre comparison and the five-document recommendation: 10c.
- Drafting patterns from HIPAA, PCI DSS, SOX §404 and PCAOB AS 2201, NIST CSF, CIS Controls, GDPR Arts. 25, 32 and 35, NASA ASRS, and IMDA MGF 2020: 10a, with primaries under `corpus/sources/web/pd-*.md` listed in 10a §3.
- Voice: 10b §2-3 (rules only; see Verification status).
- Model-law conformance route with a rebuttable presumption: `corpus/sources/web/pd-warner-custodial-user-agent-discussion-draft.md:21`, via 10c §1.5.
- Policy types (program, issue-specific, system-specific): NIST SP 800-12 Rev. 1, `corpus/sources/web/pd-nist-sp800-12r1-policy-hierarchy.md:16`, via 10c §1.2.
