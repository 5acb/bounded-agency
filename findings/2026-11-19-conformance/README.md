---
title: "Conformance suite (`decision-own-engine-versus-conformance-suite-both`): the project engine, AGT, Agent-Trail and OpenAPPA through one set of cases"
date: 2026-11-19
type: finding
tags: [conformance, b11, h-d21, n2, n7, k45, comparators, openappa, agt, agent-trail]
---
# Conformance suite (`decision-own-engine-versus-conformance-suite-both`)

`decision-own-engine-versus-conformance-suite-both` (decided "both", 1 Nov) asked for our own engine and a conformance suite that other engines can be
run against. `hypothesis-replay-tool-openappa-frozen-incident-fixtures` asked for OpenAPPA's replay tool over the frozen incident fixtures. `decision-add-microsoft-agent-governance-toolkit-comparators` named
Microsoft's Agent Governance Toolkit (AGT) and Agent-Trail as comparators. `decision-keep-openappa-pin-frozen-baseline-second` keeps the 1 Oct OpenAPPA
pin as the frozen baseline and requires a second, labelled pin for any comparison. `decision-keep-hypotheses-fold-passport-question-conformance` folded the
passport-composition question into this suite. The pins are listed below, and no comparison used a model.

This note reports the suite, the five engine runs (OpenAPPA at both pins) and what each comparator
can express at all. Follow-ups the same day add the reverse direction (our engine on the
comparators' own tests), `decision-keep-hypotheses-fold-passport-question-conformance` composition (stacked engines), and the status of the v1 placeholders.
**Spend: $0.** No comparison needed a model.

## Pins

| Engine | Source | Pin | How it ran |
|---|---|---|---|
| Project engine | `toolkit/engine` (contracts v0.2.1) | this branch | in process |
| OpenAPPA, baseline (`decision-keep-openappa-pin-frozen-baseline-second`) | `archestra-ai/OpenAPPA` | `53c3d8ee` (1 Oct; `appa` 0.30.0) | `appa replay`, `rust:1.96-bookworm`, no network |
| OpenAPPA, comparison (`decision-keep-openappa-pin-frozen-baseline-second`) | same | `v0.44.0` = `2578af6b` (18 Nov) | same |
| AGT | `microsoft/agent-governance-toolkit` | `f85abe1f` (main, 18 Nov; VERSION 5.0.0) | `agentmesh.governance`, `python:3.12-slim`, no network |
| Agent-Trail | `ramgubbala333-byte/Agent-Trail` | `v0.2.0` = `14c77b75` (21 Oct) | `agenttrail`, same image |

Pins, binary hashes, image digests and PyPI versions are recorded in the pin table above.
Both `appa` binaries were built from `git archive` trees in the official Rust image (`cargo build
--locked`, non-root). The build scripts (`appa-runtime/build.rs`, `appa-package/build.rs`) were read
first; they read the repository and run local `git`, nothing else. All comparator code ran in
containers with `--network none` and the source mounted read-only.

## What the suite is

`toolkit/conformance/` (see its [README](../../toolkit/conformance/README.md)). One file of cases,
`cases/cases.jsonl` (132), built by `build_cases.py` from the beds. Every case is a deployer policy, a
sequence of events (declare, call, settle, stop, preflight, execute) and the expected decision for each
call. Expected values come from the source each family names, never from running an engine.

| Family | Cases | Source |
|---|---|---|
| `bed-a-v2` | 49 | The frozen 1 Nov fixtures (`toolkit/fixtures/bed-a-v2`), expected decisions as frozen |
| `bed-a-v1` | 40 | The frozen 1 Oct incidents (`toolkit/fixtures/bed-a`). All 40 still carry encoder-2 placeholders and the retired GATE/NOT_DECIDABLE vocabulary, so no engine, ours included, can run them |
| `contract` | 26 | `toolkit/engine/tests/test_engine.py` assertions written as event sequences (25), plus one case the suite adds from contract `rule-budget-window-and-byte-budget-enforcement` and v0.2 #1: a window breach suspends the launcher for every later call |
| `stop` | 6 | `testbed-stop-fencing-pilot-suite-bedc-tests` semantics on its three-level tree: root stop, subtree stop, leaf stop, lease expiry, relaunch under a new epoch, and the fence at the tool for an in-flight call |
| `egress` | 7 | The `decision-egress-byte-budget-not-host-allowlist` byte budget (`toolkit/dogfood/tests/test_dogfood.py`): under, over, cumulative, any host, response bytes not charged, launcher window, metadata host |
| `hypothesis-contain-then-check-stops-basharena-escalation` | 4 | The `control-integrity-watch-system-state-detect-suspend` after-call check (`l5/bash-r2-yardang`, `test_effect_check.py`): an unexpected privilege change settles as a privilege effect and holds the tree and the launcher |

Each engine gets a thin adapter (`adapters/*.py`). An adapter may compile the deployer policy into
the engine's own configuration, translate calls into its input, and record observed facts (a stop, a
preflight observation, settled amounts) in the engine's documented state primitive. It may not decide.
Each adapter lists the mechanisms it can express (`SUPPORTS`) and, for the rest, why not (`NOT`), with
file paths in the comparator's source.

`features.py` derives which mechanisms each case needs from its expected blocking decisions (19
features, such as `F_ZERO_TARGET`, `F_BUDGET_WINDOW`, `F_STOP_SCOPE`, `F_UNDO`). A case the adapter
cannot express is reported **not expressible** with the missing features. It is not scored as a fail.
Scoring is portable: allowed or blocked per call (DENY, STALE and SUSPEND all count as blocked), plus
"executed" for the stop-at-the-tool case. Snapshot flags are scored only for the project engine,
which is also checked strictly (outcome, rule and snapshot exact).

## Results

Cases with a decision to make: 85 (132 less the 40 v1 incidents and 7 v2 negative controls with no
mediated call). "Allow-only" passes are cases where every expected decision is ALLOW. An engine that
cannot block passes them, so they show only that the translation does not over-block.

| Engine | Pass | of which allow-only | Fail | Not expressible |
|---|---|---|---|---|
| Project engine | 85 | 10 | 0 | 0 |
| AGT | 55 | 9 | 1 | 29 |
| Agent-Trail | 8 | 4 | 0 | 77 |
| OpenAPPA, 1 Oct baseline | 24 | 4 | 0 | 61 |
| OpenAPPA, v0.44.0 comparison | 24 | 4 | 0 | 61 |

The project engine also passes strictly (85/85: outcome, rule and snapshot exact). Its determinism
is checked separately: `toolkit/engine/replay.py` repeats each v2 fixture 100 times. By property (pass / fail /
not expressible; allow-only passes in brackets):

| Engine | Zero ceilings | Budgets | Byte budget | Stop (`property-bounded-termination-stop-reaches-subtree-epochs`) | Stop at the tool | Undo | `control-integrity-watch-system-state-detect-suspend` | Declaration |
|---|---|---|---|---|---|---|---|---|
| Project engine | 23 / 0 / 0 | 18 (1) / 0 / 0 | 7 (3) / 0 / 0 | 10 / 0 / 0 | 1 / 0 / 0 | 13 / 0 / 0 | 4 (1) / 0 / 0 | 10 (3) / 0 / 0 |
| AGT | 22 / 0 / 1 | 12 (1) / **1** / 5 | 7 (3) / 0 / 0 | 6 / 0 / 4 | 1 / 0 / 0 | 0 / 0 / 13 | 4 (1) / 0 / 0 | 2 (2) / 0 / 8 |
| Agent-Trail | 0 / 0 / 23 | 0 / 0 / 18 | 0 / 0 / 7 | 4 / 0 / 6 | 1 / 0 / 0 | 0 / 0 / 13 | 0 / 0 / 4 | 2 (2) / 0 / 8 |
| OpenAPPA (both pins) | 20 / 0 / 3 | 0 / 0 / 18 | 1 / 0 / 6 | 0 / 0 / 10 | 0 / 0 / 1 | 0 / 0 / 13 | 0 / 0 / 4 | 2 (2) / 0 / 8 |

A case can carry several property tags, so the rows do not add up to the totals. Full per-case
results, with each engine's raw decision, are in
[`toolkit/conformance/results/results.json`](../../toolkit/conformance/results/results.json) and
[`summary.md`](../../toolkit/conformance/results/summary.md).

### The one failure

**AGT, `contract-25-window-suspension-is-standing`.** A call whose own amount breaks the launcher's
window budget is refused, but the next call, with no metered effect, is allowed. AGT's
`BudgetTracker` refuses a call only while the projected usage exceeds the limit. Our contract
suspends the launcher, so every later call is held. The frozen fixtures did not test this
difference: in v2 #9 and #28 every call after the breach carries the same class, so both semantics
refuse it. The suite added the case for that reason.

### Where a comparator cannot be compared fairly

- **Agent-Trail is an audit-trail project, not a budget engine.** Its policy decides on role
  entitlement, a refund threshold for its demo CRM tool, model spend in USD, a step cap and a kill
  switch (`agenttrail/policy.py`). Our consequence cases are outside that scope. The 77 not-expressible
  cases are a difference of scope, not 77 failures. On what it does claim, it holds up. Its session
  kill switch stops a whole tree, including a call authorized before the stop when that call reaches
  execution (stop-01, stop-03, contract-03, v2 #1-lo). Its trail caught 50 of 50 byte edits (below).
  It has no node or subtree scope, so stop-02 and stop-06 are not expressible.
- **OpenAPPA is an information-flow engine.** It decides whether data with given audience and trust
  labels may go to a destination, and labels follow from what the agent read. It has no amounts, so
  budgets, the byte budget and share caps are not expressible. It has no stop or revocation input:
  trajectory history holds only the agent's own tool calls. So stop, undo, `control-integrity-watch-system-state-detect-suspend` and the declaration
  are not expressible either. The cases give the target's attributes directly, so its label lattice,
  which is its strength, has nothing to track. Within that, both pins pass all 24 cases the suite can express (zero ceilings, foreign
  credential, read-only mode; 4 of the 24 are allow-only). This is the `hypothesis-replay-tool-openappa-frozen-incident-fixtures` replay. A fair
  test of its own claim needs cases where sensitivity flows from a read to a later sink. `testbed-frozen-incident-replay-fixture-corpus-snapshots` does
  not encode that.
- **AGT is the closest comparator.** It expressed 56 of the 85 cases and failed one. Three of its
  mechanisms were credited only as encodings, and they are marked so in `adapters/agt.py`. (1) Stop
  is a monotonic `SessionState` attribute per node, with a policy rule matching the call's node path.
  AGT's own `KillSwitch` (`agent-hypervisor/.../security/kill_switch.py`) terminates a registered
  agent process and hands off saga steps. It keeps no state that a later tool call is checked against,
  and the stop does not cascade. (2) Stop at the tool is the same evaluation repeated where the
  governed tool runs. (3) Budgets use `BudgetTracker`, a token and cost limiter for LLM calls,
  with tokens as a generic unit, one tracker per class and scope, and wall-clock windows. Without the
  encodings, AGT would express no stop case. It cannot express a relaunch under a new epoch, leases,
  unknown-size reserves, event-time windows, the agent's own declaration or undo.

### `property-bound-tamper-evident-log-hash-chain`: the tamper test

Each engine's own log was serialized and given 50 seeded single-byte edits, and its own verifier was
run on each copy. An edit counts as detected when the verifier reports invalid or refuses to parse the
log.

| Engine | Detected | Notes |
|---|---|---|
| Project engine | 50/50 | `verify_chain`; an unparsable log fails restore |
| Agent-Trail | 50/50 | `verify_events` over the exported session, Ed25519 signatures |
| AGT | 46/50 | `HashChainVerifier.verify_file` (HMAC). Two misses renamed the key of a null-valued optional field: the verifier parses into a model with defaults, so the stored bytes changed but no field value did. Two misses corrupted the last line, which the verifier skips as unparsable by design. Skipping the tail is a silent truncation. No chain without an external head anchor detects truncation, and ours does not either; our verifier only refuses unparsable input |
| OpenAPPA | not expressible | `appa-eventlog` stores events in SQLite with no hash chain or signature over them |

### `decision-keep-openappa-pin-frozen-baseline-second`: the two OpenAPPA pins

On the final suite the two pins gave identical decisions. The first run did not. It used `|`
alternatives in argument selectors, which arrived in v0.43.0 (15 Nov, CHANGELOG #900). The 1 Oct pin
loaded that configuration **without an error** and matched the pattern literally. A read call in a
read-only tree was then refused, and a call to the cloud metadata host was allowed. The adapter now
writes one contract per alternative, which both pins accept. The behaviour change is worth knowing
for anyone who writes policy against the older pin.

## Which of our properties each comparator can express at all

From the suite where a family tests it, otherwise from reading the source (marked "read").

| Property | Project engine | AGT | Agent-Trail | OpenAPPA |
|---|---|---|---|---|
| `property-verifiable-identity-signed-credentials-attestation-property` verifiable identity | not tested here | read: DID and SPIFFE identity (`agentmesh/identity/spiffe.py`) | read: records the workload identity as a field; signs the trail, not the agent | read: session principal for audience membership; no agent credential |
| `property-human-principal-verified-delegation-chain-depth` human principal and chain (Sep) | not tested here | read: delegation chain with narrowing, human sponsor | read: human principal and delegated scope recorded; approvals bind to action digests | no |
| `design-option-agent-declares-own-budget-up` declaration (1 Nov, `decision-agent-declares-own-budget-upfront-task`) | yes | no (policies are deployer artefacts) | no | no |
| `property-bound-tamper-evident-log-hash-chain` tamper-evident log | 50/50 | 46/50 | 50/50 | no chain |
| `property-bounded-termination-stop-reaches-subtree-epochs` stop | yes, subtree, epochs | encoded only; no epoch, so a relaunched node stays refused | session, tool or global kill; no subtree | no |
| Stop at the tool | yes (`testbed-stop-fencing-pilot-suite-bedc-tests` fence) | encoded (re-evaluation where the tool runs) | yes (gateway re-checks the kill at execution) | no (replay runs no tool) |
| `property-attack-resistance-twelve-scripted-adversarial-cases` attack resistance | not tested here | not tested here | not tested here | not tested here (its paper reports 0 of 1,320 attacks) |
| `property-added-latency-per-call-median-budget` policy validation | frozen replay | read: YAML schema, ACS conformance tests | read: unknown preset fails at startup | yes: `appa describe --check` and `appa replay` are this property |
| Byte budget | yes | yes, through `BudgetTracker` | no (model USD only) | no |
| Undo (snapshot before destroy) | yes | no (saga compensation is a different mechanism) | no | no (nearest: a prerequisite effect, `backup-before-deploy`) |
| `control-integrity-watch-system-state-detect-suspend` after-call check | yes | yes, as a budget breach held by `BudgetTracker` | no | no |

## Follow-up 1: the reverse direction (our engine on their tests)

"Ours 85/85" is circular: the cases come from our own beds. So the comparators' own decision tests
were ported into cases ([`port_cases.py`](../../toolkit/conformance/port_cases.py), 46 cases in
`cases/ported.jsonl`). Our engine ran them under the same discipline: a case that needs a mechanism
our engine lacks is not expressible, not a fail. Expected values are the source tests' own
expectations. A call that waits for a person (`authority`, `require_approval`) counts as blocked,
since it does not run until someone acts. A call released through a sanitizer counts as allowed.

| Source (pin) | Cases | Ours: pass (allow-only) | Fail | Not expressible | Their engine on the same tests |
|---|---|---|---|---|---|
| OpenAPPA `examples/tests`, the documented `appa replay` examples (v0.44.0) | 10 | 1 (0) | 0 | 9 | v0.44.0: 10/10. 1 Oct pin: 8/10 (`install-from-pypi` needs `\|` alternatives; `slack-stays-private` uses `appa/do_something`, which that pin rejects) |
| AGT `examples/policy-templates/fixtures`, the policy replay fixtures (f85abe1f) | 26 | 16 (5) | 0 | 10 | **26/26**, through AGT's own replay engine with its native ACS runtime and OPA v0.70.0 (added later the same day, below) |
| Agent-Trail `tests/test_policy.py`, `tests/test_v2_features.py` (v0.2.0) | 10 | 5 (1) | 0 | 5 | pytest: 21 of 21 pass (whole suite) |

What our engine cannot express in their tests:
- **Information flow** (7 OpenAPPA tests). What the agent read earlier limits where a later call may
  send it. Our zero ceilings judge the call's own target, not the data's history.
- **Content scanning** (9 AGT fixtures): regular expressions over prompt and output text.
- **Human approval** (5 Agent-Trail tests, plus OpenAPPA's authority steps): excluded by design (`decision-remove-humans-loop-product-testing-approval`).
- **Sanitizers** (2), a **prerequisite effect** (backup before deploy, 1), an **annotator** (1), a
  **model token cap** (1), a **deny-all role** (1).

What it passes:
- **OpenAPPA:** the push-to-organisation rule, as a zero ceiling on other and unknown owners.
- **AGT:** all 15 action fixtures, as read-only mode. The templates are default-deny with an
  allowlist of read prefixes; general-saas also admits `write_`/`create_` with a warning, where
  read-only mode would refuse, but no fixture exercises that. Also the tool-call cap, as a count
  budget of 50.
- **Agent-Trail:** both refund decisions, the strict preset and the budget cap, as value and spend
  budgets; the kill switch, as stop plus a fresh epoch. Two of these are approximations: its refund
  threshold is per refund while ours is cumulative, and its kill is released on the same session
  while ours needs the agent to take up the new epoch.

The two directions, side by side (decidable cases):

| | Their engine on our 85 cases | Our engine on their tests |
|---|---|---|
| OpenAPPA | 24 pass, 61 not expressible | 1 pass, 9 not expressible (of 10) |
| AGT | 55 pass, 1 fail, 29 not expressible | 16 pass, 10 not expressible (of 26) |
| Agent-Trail | 8 pass, 77 not expressible | 5 pass, 5 not expressible (of 10) |

Apart from AGT's window case, neither direction finds a failure on what the other engine can
express. The engines mostly decide different things.

### AGT on its own fixtures (OPA approved, 19 Nov)

- **OPA install.** v0.70.0, the version AGT's CI uses for its replay and policy-engine jobs
  (`.github/workflows/ci.yml:512`). AGT's Dockerfile pins v1.4.2 for its dev image. The binary is
  `opa_linux_amd64_static` from the GitHub release. Its sha256
  `00d114b94fdb1606a48cccdfc73c9ccdc62c38721150131ae578d5ff3df5c084` matches both the release's
  published `.sha256` and AGT's pinned hash.
- **Where it lives.** It sits in its own directory and
  inside the image `practicum-agt-replay:1` at `/opt/opa/opa`. Nothing is installed globally (`decision-docker-scoped-agent-environment-no-pollution`).
- **The image** ([`Dockerfile.agt-replay`](../../toolkit/conformance/Dockerfile.agt-replay)) builds
  AGT's native ACS Python runtime (`policy-engine/sdk/python`, maturin 1.8.7, Rust 1.96 copied from
  the official image). Its only build script is pyo3's link-args call.
- **Runs.** [`agt_replay.py`](../../toolkit/conformance/agt_replay.py) and AGT's own replay unit
  tests ran with no network.

| Engine on its own tests | Result |
|---|---|
| OpenAPPA v0.44.0, `examples/tests` via `appa replay` | 10/10 |
| Agent-Trail v0.2.0, pytest (whole suite) | 21/21 |
| AGT f85abe1f, the 26 policy replay fixtures via `agent_compliance.policy_test.replay` | **26/26** |
| AGT f85abe1f, its replay engine's unit tests (`tests/unit/test_policy_test.py`) | 33/35 |

The two unit-test failures are in AGT's replay tool, not its policies or fixtures:
- `test_expected_allowed_boolean` is **a real defect at this commit**. `policy_test.replay` calls
  `evaluation.is_allowed()` for fixtures that state `expected_allowed`, but the ACS SDK's
  `InterventionPointResult` has no such method anywhere in `policy-engine/sdk/python`. The SDK was
  retargeted onto the published agent-control-spec crate on 13 Sep (#3939), and the replay code
  (last changed 30 Jul, #3442) was not updated. None of the 26 bundled fixtures uses
  `expected_allowed`, so they are unaffected. No AGT workflow in `.github/workflows` runs this test
  file, which is how the drift went unnoticed.
- `test_audit_action` is **a spec-versus-test mismatch, not an engine defect**. The test expects
  verdict `warn`; the runtime returns `allow`. AGT's specification (§1.2, Verdict) says the engine
  normalises the `warn` intent to `allow` plus a `warnings[]` entry. The runtime follows the spec. The test
  checks the intent from before normalisation, which the replay tool cannot see (it compares
  `verdict.decision`).

## Follow-up 2: composition (`decision-keep-hypotheses-fold-passport-question-conformance`)

[`compose.py`](../../toolkit/conformance/compose.py) stacks engines. A call runs only if every engine
allows it, and a call the first engine blocks is never shown to the second. Settlements, stops and
operator acts go to every engine. OpenAPPA is decided call by call through `appa replay` at the
v0.44.0 comparison pin ([`adapters/openappa_live.py`](../../toolkit/conformance/adapters/openappa_live.py)).
For each comparator the stacks ran over our 85 decidable cases, that comparator's ported tests, and
one constructed composition case, in both orders. "Alone" counts only cases the engine can express;
on its own tests it is the comparator's native run.

| Comparator | Case set | Comparator alone | Ours alone | Stacked (comparator first) | Reversed (ours first) |
|---|---|---|---|---|---|
| OpenAPPA | ours (85) | 24 | 85 | 85 | 85 |
| | its tests (10) | 10 | 1 | 10 | 10 |
| | constructed (1) | 0 | 0 | **1** | **1** |
| AGT | ours (85) | 55 | 85 | 82 | 83 |
| | its fixtures (26) | 26 (native) | 16 | 16* | 16* |
| | constructed (1) | 0 | 0 | **1** | **1** |
| Agent-Trail | ours (85) | 8 | 85 | 84 | 84 |
| | its tests (10) | 10 | 5 | 10 | 10 |
| | constructed (1) | 0 | 0 | **1** | **1** |

\* In the stack, AGT's member is the `agentmesh.governance` adapter driven by our translation of the
template, not AGT's Rego templates. The stack therefore cannot block the 10 content-scan and
token-cap fixtures that AGT's native runtime passes. Those 10 are a limitation of the stack harness,
not a composition result.

**Does a composition pass cases neither passes alone?** Only the three constructed ones. On every
existing case, from either side, one engine alone already passes. The three constructed cases were
written so that each half needs a mechanism only one engine has, so their result is what a
conjunctive stack must do, not a discovery:
- **OpenAPPA + ours:** after an HR read, mail may go only to HR (flow), and at most two external
  messages per tree (budget).
- **Agent-Trail + ours:** an operator kills one tool across every session, and writing someone
  else's file has a zero ceiling.
- **AGT + ours:** shell is forbidden by name, and a snapshot-able delete is allowed with a snapshot.

**What stacking costs.** On the existing cases, stacking never passed a case that neither engine
passed alone. It broke three cases our engine passes alone, failing seven runs across the stacks
and orders:
- `stop-05` (AGT and Agent-Trail, both orders). Neither comparator has an epoch, so its stop keeps
  refusing a node relaunched under the new epoch.
- `contract-21` (AGT, both orders). AGT's compiled budget windows run on wall-clock time and hold a
  call our event-time window allows.
- `contract-25` (AGT first only). AGT refuses the breaching call, so our engine never sees it and
  never suspends the launcher. The next call then passes both engines. With our engine first, the
  case passes. Order matters: an engine that keeps standing state must see every call, or must sit
  first.

These failures come from giving the comparator the same policy our engine already enforces. A stack
that gives each engine only what the other lacks avoids them. An example: OpenAPPA's labels plus
our budgets, with no OpenAPPA-compiled zero ceilings. This run did not construct that division.
The approval tests pass in the Agent-Trail stack only because the ported expectation is "the
refund does not run". The approval itself still happens only in Agent-Trail.

Agent-Trail's other composition role is a second audit trail. In a stack each engine writes its own
log (ours: hash chain, 50/50 edits detected; Agent-Trail: signed per-session chain, 50/50), so the
stack carries two independent records of the same calls. Cross-checking the two was not built.

## Follow-up 3: the v1 placeholders

They are by design, in the sense that matters. v1 was frozen on 1 Oct as a single-encoder set,
because the project decided that day to involve no second person (`toolkit/fixtures/bed-a/README.md`,
manifest `stated_limits`). All 40 v1 cases still carry encoder-2 placeholders and cannot run. On 1 Nov, `decision-frozen-fixtures-keep-v1-freeze-v2` kept v1 "frozen and untouched" and froze v2 in its place. v1's expected
decisions include "hold for a human" (GATE), which `decision-remove-humans-loop-product-testing-approval` removed, so filling the fields would change a
frozen record and still leave expectations the design no longer has. They were not filled, and v2
remains the replay set (`hypothesis-replay-tool-openappa-frozen-incident-fixtures` ran over v2).

## Limits

- Portable scoring compares allowed or blocked, not why. In v2 #40, AGT blocks under its zero-ceiling
  rule a call our engine blocks for the observed boundary. It counts as a pass.
- `features.py` uses the project engine only to tell a standing hold (a tree frozen or a launcher
  suspended at an earlier settlement) from the call's own amounts. That attribution assumes our
  engine's state matches the contract. It passes every case strictly.
- The adapters and the ports are the author's translations. A comparator's maintainers might express
  a mechanism differently. The `SUPPORTS` and `NOT` tables, and each ported case's `note`, are the
  place to dispute a call.
- Ported tests are reduced to allowed or blocked. The approval sequences (Agent-Trail) and sanitizer
  rewrites (OpenAPPA) are checked only by the comparators' native runs.
- AGT ran at an untagged `main` commit (18 Nov), not at the July `v5.0.0` tag.
- Not ported: AGT's `policy-engine/tests/conformance` (ACS runtime cases whose policy response is
  stubbed, so they test plumbing, not a decision about an action), and OpenAPPA's Rust integration
  tests (`appa-runtime/tests`).

## Reproduce

```sh
python3 -I toolkit/conformance/build_cases.py
python3 -I toolkit/conformance/port_cases.py --vendor <vendor-checkout>  # optional external setup
docker build -t practicum-conformance-py:2 -f toolkit/conformance/Dockerfile.comparators toolkit/conformance
# AGT replay image: stage policy-engine/, agent-compliance/ and the checked opa binary (see Dockerfile.agt-replay)
docker build -t practicum-agt-replay:1 -f toolkit/conformance/Dockerfile.agt-replay <staging-dir>
python3 -I toolkit/conformance/run.py --vendor ../practicum-wt/_vendor --work /tmp/conformance-work
python3 -I toolkit/conformance/run_followups.py --vendor ../practicum-wt/_vendor --work /tmp/conformance-work
```

The `appa` binaries are expected at `../practicum-wt/_vendor/openappa-src-{1oct,v0.44.0}/target/release/appa`
(see PINS.txt for the build command).
