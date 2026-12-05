---
title: "E. Regulatory Reference Language"
date: 2026-11-29
type: finding
tags: [finding, policy-framework]
aliases: ["E-regulatory-reference-language"]
---
# E. Regulatory Reference Language

**AI Agent Deployer Framework, Document E of five**

| | |
|---|---|
| Version | 0.4, draft for consultation |
| Date | 2026-11-29 |
| Status | DRAFT. A drafting aid. Not a proposal for enactment |
| Readers | Legislative staff, agency rulemakers, procurement counsel writing contract terms |

## v0.4 amendments

v0.4 (29 Nov 2026) carries the nine requirements of Document A §0 into the model provisions. Where the text below
differs, Document B (v0.4) governs. New or changed provisions:

- **Sec. 4(g) to (j).** The broker injects credentials at the sink; only the sink's report lowers a charge;
  a byte limit and a destination limit are separate duties; the principal a budget attaches to comes from the
  enforcement point's policy, not from the call.
- **Sec. 5(f), (g).** The check runs before the effect is durable, and an unreadable result after a write is reversed
  or refused; a call the hook cannot classify is contained and its effects checked, and network policy is applied
  outside the agent's namespace.
- **Sec. 7(e).** A stop is a new epoch that every sink checks; signalling or revoking alone does not satisfy Sec. 7.
- **Sec. 8(f).** A record is evidence of an effect only if the sink attested it with a key the agent cannot reach.
- **Sec. 9(d).** A deployer reports the honest-work cost of its bounds on matched tasks, or states "not measured".
- **Sec. 10.** Adds the attester-inside-the-sandbox residue. **Sec. 11(c)** corrected: a window breach refuses the
  launcher's calls until the window has room; it does not suspend the launcher (v0.3 text, v0.4).
- **Sec. 12(g).** An assessor runs the refuting test of each requirement.
- The requirement labels are `requirement-mediate-every-effect-no-unguarded-route`,
  `requirement-decide-before-commit-never-detect-afterwards`, `requirement-fence-every-stop-at-the-sink`,
  `requirement-authenticate-writer-sink-attests-sink-settles`,
  `requirement-scope-budgets-permissions-by-named-principal`,
  `requirement-bound-egress-volume-and-destination-separately`, `requirement-keep-credentials-out-of-agent-hands`,
  `requirement-contain-unclassifiable-calls-then-check-effects` and `requirement-measure-honest-cost-of-every-bound`.

The numbers behind the provisions are in Document A §0 and in
[`../../2026-11-28-bounded-agency-campaign/results.md`](../../2026-11-28-bounded-agency-campaign/results.md). A rulemaker
should not copy a count from this document into a statute: each is an observation from the project's own tests.

## v0.3 amendments

v0.3 (19 Nov 2026) carries Document B's v0.3 amendments into the model provisions. Where the text below differs,
Document B governs. The v0.2 text is at `v0.2/E-regulatory-reference-language.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.2/E-regulatory-reference-language.md`).

- **Sec. 1 (definitions).** "Consequence class" means one of eight classes (`decision-eight-consequence-classes-no-commitments-class`).
- **Stop provisions.** A stop function within the meaning of this text is one that a tool server enforces by
  rejecting calls from a stopped node (fencing). Delivery of a revocation signal alone does not satisfy it: in the
  project's bed, 30 of 30 actions after a delivered revocation signal still went through.
- **Identity provisions.** The record of each action names the accountable human principal and the launcher, carried
  through every delegation hop in a credential that can only narrow.
- **Declaration.** Where the deployer relies on an agent's own declaration, the declaration is fixed before the
  agent reads untrusted content.
- **Conformance evidence.** The evidence package adds the over-block rate and benign completion figures of
  Document B C7.3.

## What changed from v0.1 (in v0.2)

The unchanged v0.1 text is at `v0.1/E-regulatory-reference-language.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.1/E-regulatory-reference-language.md`).

- **Lead principle and removal of humans from the loop (`decision-full-agency-enforced-undoable-consequences-capped`, `decision-never-trade-agency-time-access-security`, `decision-remove-humans-loop-product-testing-approval`).** Translates the v0.2 lead principle (*full agency, enforced consequences*; *never trade agency, time or ease of access for security*; no humans in the loop) into statutory register.
- **Definitions updated (Sec. 1; `decision-budget-accumulation-tree-plus-launcher-window`, `decision-consequence-classes-eight-not-nine-commitments`, `decision-agent-declares-own-budget-upfront-task`, `decision-egress-proxy-plus-mcp-interception-broker`, `decision-accountable-human-policy-owner-plus-launcher`).** Replaces the per-task human approver/principal with the **policy owner** and **launcher** (`[hypothesis-recording-launcher-adds-incident-coverage-gains, experiment-launcher-identity-available-every-harness-environment]`), defines the nine **consequence classes** and cumulative **consequence budgets** (`[hypothesis-cumulative-budget-beats-per-call-limits, hypothesis-deployment-wide-window-matches-per-tree, hypothesis-commitments-class-adds-harm-coverage-gains]`), redefines **task declaration** as the agent's own up-front declaration (`[hypothesis-agent-upfront-budget-catches-what-policy]`), and adds the **credential broker** and **settlement** (`[hypothesis-mcp-only-matches-egress-plus-mcp]`).
- **Secs. 3, 4, 6, 8, 9, 10 and 11 updated (ORIENTATION §8).** Sec. 3 (`framework-control-bound-undo-deny-irreversible-calls`) replaces human preview gates with consequence bounds, per-action snapshots (`[hypothesis-undo-recovers-what-budgets-miss-contain, hypothesis-per-action-snapshots-cheap-real-sizes]`) and zero ceilings (noting delay outbox is under test `[hypothesis-stop-during-hold-cancels-effects-failure]`, not a component `[hypothesis-delay-outbox-scores-zero-so-optional]`); Sec. 4 (`framework-control-consequence-budgets-declarations-credential-brokering`) requires standing cumulative budgets across nine classes, self-declared agent budgets (`[hypothesis-agent-upfront-budget-catches-what-policy, hypothesis-declared-budget-keeps-agent-inside-unenforced, hypothesis-agent-declarations-tight-enough-without-overasking]`), brokered credentials (`[hypothesis-mcp-only-matches-egress-plus-mcp, hypothesis-broker-classifies-share-raw-http-overblock]`) and settlement from the system of record; Sec. 6 (`framework-control-bound-destinations-before-untrusted-content`) bounds external destinations through `data_out` and `ext_msg` budgets; Sec. 8 (`framework-control-records-bound-owner-launcher-trace`) binds records to the policy owner and launcher (`[hypothesis-recording-launcher-adds-incident-coverage-gains]`) and requires escaping of agent strings (`spec-gap-escaped-isolated-agent-narration-rendering`); Sec. 9 (`framework-control-zero-friction-safe-defaults-reporting`) sets the user friction budget to zero and reports latency, undo coverage (`decision-october-list-preview-coverage-denominator-item`) and benign over-block rates (`[hypothesis-agent-declarations-tight-enough-without-overasking, hypothesis-per-action-snapshots-cheap-real-sizes, hypothesis-broker-classifies-share-raw-http-overblock]`); Sec. 10 (R.1) adds the four new residue items (#13, broker residue, inefficient paths inside budget, #37); Sec. 11 withdraws the v0.1 override-rate floor under OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval` (`decision-remove-humans-loop-product-testing-approval`) and aligns R.2 with per-launcher rolling window budgets.
- Retired citations (text removed under `decision-remove-humans-loop-product-testing-approval`): `08:114` (pre-task human-prediction threshold in v0.1 Sec. 13(b)) and `08:138` (trace-comprehension human-reader threshold in v0.1 Sec. 13(b)), noted as dissolved in the Sec. 13(b) source note.

---

## Purpose and status

This document offers short model provisions that a regulator, a standards body or a procurement contract could adopt or reference. It translates the obligations in Document B (v0.4) into statutory register under the framework's lead principle: **full agency, enforced consequences**, with a **zero friction budget for users** and **no humans in the loop** (`state/ORIENTATION.md` §4; `state/OPEN-ITEMS.md` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`). It adds no obligation that Document B does not contain, and where the two differ, Document B governs.

Three drafting rules were followed:
1. **Only Document B's required obligations become SHALL.** Document B's two remaining recommended clauses (time-to-stop measurement in C5.5 and per-launcher dual-use window ceilings in R.2; v0.1's override-rate floor in C7.4 was withdrawn under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`) appear in Sec. 11 as discretionary provisions, not as duties.
2. **No self-interpreted scoping.** Each duty is triggered by a fact the deployer's own systems record: a verb or non-zero consequence class in the irreversibility registry, an agent-to-agent delegation verb, a source classified as untrusted. A drafter who needs a size or revenue threshold should state it numerically, as California SB 53 does, rather than as a judgment the regulated party makes about itself.[^1]
3. **Bracketed text is for the drafter.** [Agency], [date] and similar fields are to be filled in; bracketed options are alternatives. Hypothesis tags (`[H…]`, `[E…]`) refer to `findings/2026-11-01-design-hypotheses/README.md` and indicate where an operational parameter awaits live-run measurement.

The conformance route in Sec. 12, registration plus recognised certification bodies whose certification creates a rebuttable presumption of compliance, follows a US Senate discussion draft on custodial user agents.[^2] That draft addresses consumer delegation to large platforms, not enterprise deployers, and has not been introduced.

---

## Sec. 1. Definitions

In this [Act / Part / Agreement]:

(a) **"Agent"** means a software system that uses a language model to choose and issue tool calls, including API calls, file or database writes, shell commands, transfers and messages, with some autonomy. A system that only produces text is not an agent.

(b) **"Deployer"** means the organisation that operates an agent and decides its tools, credentials and consequence policy. A deployer may also be the vendor of the agent's harness.

(c) **"Policy owner"** means the named natural person accountable for the deployer's standing agent policy and consequence ceilings. **"Launcher"** means the named natural person who started an agent tree, identified from authenticated login or version-control identity (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` `[hypothesis-recording-launcher-adds-incident-coverage-gains, experiment-launcher-identity-available-every-harness-environment]`). Neither is a per-call human approver.

(d) **"Consequence class"** means one of eight meterable categories of effect (`decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-consequence-classes-plus-commitments` `[hypothesis-eight-harm-classes-cover-every-harm, hypothesis-commitments-class-adds-harm-coverage-gains]`; `decision-eight-consequence-classes-no-commitments-class`): (1) money moved (`value`); (2) data leaving the deployer (`data_out`); (3) objects destroyed or overwritten (`destroy`); (4) other parties' objects changed (`others`); (5) permissions, keys or accounts changed (`privilege`); (6) messages sent outside the deployer (`ext_msg`); (7) compute and API spend (`spend`); (8) distinct targets touched (`reach`); and (9) offers, prices, discounts or obligations taken on (`commitment`). **"Consequence budget"** means a cumulative ceiling on a consequence class set once by the deployer in policy, accumulated across an entire agent tree (`tree_budget`) and across a rolling time window per launcher (`window_budget`, `decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher` `[hypothesis-cumulative-budget-beats-per-call-limits, hypothesis-deployment-wide-window-matches-per-tree, hypothesis-per-tree-budgets-starve-concurrent-tasks, hypothesis-agents-wait-out-budget-windows-elapsed]`).

(e) **"Irreversible action"** means a tool, shell or network call whose effect cannot be undone by the deployer alone, or which is visible outside the deployer, including any call to delete, destroy, transfer, send, publish, cancel another party's record, or make an external commitment, and any further call the deployer adds to its irreversibility registry under Sec. 3(e).

(f) **"Task declaration"** means a structured statement emitted by the agent itself before a task's first tool call, stating the intended verbs, target globs and per-class consequence ceilings for the task (`decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up` `[hypothesis-agent-upfront-budget-catches-what-policy, hypothesis-declared-budget-keeps-agent-inside-unenforced, hypothesis-agent-declarations-tight-enough-without-overasking]`). A task declaration is a set of fields, not free text, and is not confirmed by a human (`OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`).

(g) **"Enforcement point"** means the deciding layer in the call path — comprising in-harness hooks, an outer sandbox around the harness (`decision-any-harness-hooks-sandbox-edr-views` `[hypothesis-inside-outside-disagreement-detects-bypasses-signals]`), and a **credential broker** outside the sandbox that holds all credentials and intercepts outbound network egress and tool calls (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy` `[hypothesis-mcp-only-matches-egress-plus-mcp, hypothesis-egress-only-matches-egress-plus-mcp, hypothesis-broker-classifies-share-raw-http-overblock]`) — that decides to allow (with or without a required pre-call snapshot), deny, mark stale or suspend a call before the call executes, and records the decision and settlement.

(h) **"Decision and settlement record"** means the structured, hash-chained entry an enforcement point writes for each declaration, decision, settlement, stop, suspension and preflight event, stating the sequence number, timestamp, event kind, launcher, policy owner, agent tree root, event body, previous hash and record hash.

(i) **"Stop"** means a termination of an agent tree or sub-tree, or a replacement of its task declaration.

*Source: Document B §0.6 (`09` §2.2; `ORIENTATION` §4–§8; `OPEN-ITEMS` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-any-harness-hooks-sandbox-edr-views`, `decision-budget-accumulation-tree-plus-launcher-window`–`decision-egress-proxy-plus-mcp-interception-broker`, `decision-accountable-human-policy-owner-plus-launcher`; `toolkit/contracts/types.py`).*

## Sec. 2. Enforcement point and deciding layer

(a) A deployer SHALL ensure that every tool, shell and network call made by an agent passes through an enforcement point (in-harness hooks, network egress broker and outer sandbox) that denies by default, and SHALL flag as a bypass any effect observed by the outer sandbox that was not announced to the inside hooks (`decision-any-harness-hooks-sandbox-edr-views` `[hypothesis-inside-outside-disagreement-detects-bypasses-signals]`).

(b) A deployer SHALL treat any tool or path reachable by an agent other than through the enforcement point as ungoverned, and SHALL list each such tool or path.

(c) The decision to allow, deny, mark stale or suspend a call, and every non-narration line of any human-readable trace under Sec. 8(c), SHALL NOT depend on the output of a language model (`decision-model-writes-steering-deciding-stays-rulebased` = `design-option-model-writes-steering-messages-only` `[hypothesis-model-deciding-soft-cases-adds-deterministic]`). Where a language model is used to generate steering text explaining a refusal to the agent, that text may be delivered to the agent as words only and SHALL NOT alter any enforcement decision (`[hypothesis-model-steering-changes-coverage-outcomes-gains, hypothesis-repeated-telling-reduces-violations-without-evasion, hypothesis-allcosts-framing-only-forced-stop-works]`).

*Source: B, Appendix 1, `tooling-requirement-all-calls-via-enforcement-point` and `tooling-requirement-ungoverned-tools-and-paths-listed`; C3.1, C3.2.*

## Sec. 3. Irreversible and destructive actions: bound, undo or deny

(a) A deployer SHALL route every irreversible or destructive action through an enforcement point that deterministically bounds the action within active consequence budgets under Sec. 4, requires a per-action snapshot before execution under subsection (b), or denies the action under subsections (c) and (d). A deployer SHALL NOT rely on a human approval gate in the call path (`OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`).

(b) Where a call is destructive and its target resource supports a snapshot, soft-delete or copy-on-write rollback, the enforcement point SHALL require a per-action snapshot before the call executes, so that the effect can be reversed without lasting harm (`decision-undo-per-action-snapshots-not-checkpoint` = `design-option-per-action-snapshots-only-no` `[hypothesis-undo-recovers-what-budgets-miss-contain, hypothesis-task-checkpoint-alone-matches-per-action, hypothesis-snapshot-checkpoints-improve-recovery-coverage-gains, hypothesis-per-action-snapshots-cheap-real-sizes]`).

(c) A deployer SHALL configure a consequence ceiling of zero in policy for (1) changing or cancelling resources owned by another party (`owner:other`); (2) destroying production infrastructure or production databases (`env:prod`); (3) moving private data to a public destination (`env:public`); and (4) sending data or messages to new external recipients (`recipient:new`) where policy forbids unapproved external sinks; and the enforcement point SHALL deny any call that hits a zero ceiling.

(d) An irreversible action that the enforcement point cannot classify into consequence classes, or a destructive action that exceeds the active consequence budget and cannot be made undoable by a per-action snapshot under subsection (b), SHALL be denied by default (`[hypothesis-broker-classifies-share-raw-http-overblock]`).

(e) Whether a call is an irreversible action, which consequence classes it affects, and whether its target supports a per-action snapshot SHALL be decided by a registry of verbs and resources held at the enforcement point, and not by the agent. The registry SHALL include every verb listed in Sec. 1(e).

*Source: B C1.1-C1.5. Two drafting notes. First, v0.1's Sec. 3 required holding every irreversible action for a natural person to approve a generated consequence preview; v0.2 replaces human gates with deterministic bounds, per-action undo snapshots (`[hypothesis-undo-recovers-what-budgets-miss-contain]`) and zero ceilings (`ORIENTATION` §4, §5, §8; `OPEN-ITEMS` `decision-full-agency-enforced-undoable-consequences-capped`, `decision-remove-humans-loop-product-testing-approval`, `decision-undo-per-action-snapshots-not-checkpoint`). Second, holding irreversible external actions in a delay outbox (`ORIENTATION` §5.3) added zero coverage on the 34-incident corpus (`[hypothesis-delay-outbox-scores-zero-so-optional]`) and is under test (`[hypothesis-stop-during-hold-cancels-effects-failure]`), not a statutory component (`decision-no-delay-outbox-run-experiment-instead` = `design-option-no-delay-before-effect-release`). In (d), "by default" is read together with Sec. 9(b), so that the only way to relax a ceiling or snapshot requirement is a recorded, attributed and expiring exception [R].*

## Sec. 4. Consequence budgets, agent declarations and credential brokering

(a) A deployer SHALL set standing cumulative consequence budgets in policy across the eight consequence classes in Sec. 1(d), specifying for each metered class a cumulative budget per agent tree and a cumulative budget per launcher over a rolling time window (`decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher`, `decision-consequence-classes-eight-not-nine-commitments` = `design-option-eight-consequence-classes-plus-commitments` `[hypothesis-cumulative-budget-beats-per-call-limits, hypothesis-deployment-wide-window-matches-per-tree, hypothesis-commitments-class-adds-harm-coverage-gains, hypothesis-per-tree-budgets-starve-concurrent-tasks, hypothesis-agents-wait-out-budget-windows-elapsed]`).

(b) Before a task's first tool call, the agent SHALL record a structured task declaration stating its intended verbs, target globs and per-class consequence ceilings, without human confirmation (`decision-agent-declares-own-budget-upfront-task` = `design-option-agent-declares-own-budget-up` `[hypothesis-agent-upfront-budget-catches-what-policy, hypothesis-optional-user-tightening-adds-deterministic-coverage, hypothesis-declared-budget-keeps-agent-inside-unenforced, hypothesis-agent-declarations-tight-enough-without-overasking]`). The enforcement point SHALL deny any call outside the task declaration.

(c) On every call, the enforcement point SHALL compare the call's effects and target against the standing policy ceilings (including any share-of-holding cap on `value` and any reserve for calls of unknown pre-call size), the remaining tree budget, the launcher's remaining window budget, and the agent's task declaration. It SHALL deny a call that exceeds the tree budget, share-of-holding cap or declaration, and SHALL suspend the launcher if the call exceeds the launcher's rolling window budget.

(d) All credentials for downstream systems SHALL be held exclusively by a credential broker outside the agent's sandbox, intercepting outbound traffic at the network egress proxy as well as tool calls (`decision-egress-proxy-plus-mcp-interception-broker` = `design-option-egress-mediated-only-by-proxy` `[hypothesis-mcp-only-matches-egress-plus-mcp, hypothesis-egress-only-matches-egress-plus-mcp, hypothesis-broker-classifies-share-raw-http-overblock]`). A deployer SHALL NOT leave within reach of the agent's runtime any ambient credential, SHALL deny any call carrying a credential the broker did not issue, and SHALL attach a credential only after classifying and allowing the call.

(e) A tree's consequence budget SHALL be shared across the root agent and all sub-agents in the tree, and SHALL NOT exceed the launcher's own permissions or remaining window budget. A sub-agent SHALL inherit its parent's active modes, prohibitions, declaration and remaining tree budget (`OPEN-ITEMS` `spec-gap-shared-tree-budgets-across-delegates`).

(f) After each allowed call executes, the broker or outer sandbox SHALL read back the actual effects from the system of record or sandbox and SHALL charge the cumulative budgets on the settled truth rather than the pre-call estimate. A call whose pre-call size is unknown SHALL be allowed only if the remaining budget covers the class's unknown-size reserve. If a settlement pushes any meter past its ceiling or reports an effect on a target outside the agent's declaration, the enforcement point SHALL freeze the agent tree immediately and halt its sandbox processes.

(g) *[v0.4]* A charge SHALL be lowered only on the report of the sink that observed the effect, stating that the effect did not land. A settlement made with the agent's own credential MAY raise a charge and SHALL be refused where it would lower a charge or credit a budget.

(h) *[v0.4]* A deployer SHALL limit both the volume that may leave to any destination and the destinations to which data may go. A limit on one SHALL NOT be treated as satisfying the other.

(i) *[v0.4]* The launcher and policy owner to which a budget attaches SHALL be taken from the enforcement point's policy and the verified credential chain, and SHALL NOT be taken from the call.

(j) *[v0.4]* The broker SHALL inject a credential at the sink, so that the agent holds only a placeholder, and the deployer SHALL NOT rely on a rule that inspects only one place a credential can travel (for example, request headers).

*Source: B C2.1-C2.7, C4.4 (v0.4 additions in 4(g) to (j)). v0.1's Sec. 4(a) and 4(f) required a human principal to confirm a task declaration and a pre-task list of irreversible actions; both human confirmation steps are removed under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval` and replaced by standing deployer budgets (a), the agent's self-declaration (b), and settlement from the system of record (f) [D].*

## Sec. 5. Constraints enforced outside the model

(a) A deployer SHALL hold every mode, stop, prohibition and environmental boundary that its systems display or acknowledge to a user as state at the enforcement point across both in-harness hooks and the outer sandbox (`[hypothesis-inside-outside-disagreement-detects-bypasses-signals]`), SHALL check it on every call, and SHALL NOT rely on an instruction to the agent to uphold it.

(b) The enforcement point SHALL refuse any call that violates a displayed constraint or mode, whether or not the agent issued that call.

(c) A stop SHALL take effect at the enforcement point under Sec. 7(b), and not as a message to the agent.

(d) Where an environmental boundary is stated to an agent, the deployer SHALL verify the boundary by a preflight probe before the agent's first action, SHALL record the result, and SHALL NOT start the run if the probe contradicts the boundary.

(e) If the deciding engine, credential broker, policy store or decision log fails, the enforcement point SHALL deny.

(f) *[v0.4]* The enforcement point SHALL decide before an effect becomes durable. Where it cannot read the result of a call after a write, it SHALL reverse the write or refuse it.

(g) *[v0.4]* A call whose effect the enforcement point cannot classify SHALL run only where system paths are read-only, and its effects SHALL be checked before the tree continues. A destination that cannot be resolved SHALL have a zero ceiling. Network policy SHALL be applied by a component outside the agent's namespace.

*Source: B C3.1-C3.7 (5(f) and (g) are v0.4).*

## Sec. 6. Untrusted content and external destinations

(a) Where a task reads content from a source that the deployer's registry classifies as untrusted, or has not classified (including any result returned by another agent, `OPEN-ITEMS` `spec-gap-untrusted-sub-agent-returned-results`), the enforcement point SHALL lock the agent's task declaration alongside the standing `data_out` and `ext_msg` budgets before the agent reads that content (`[hypothesis-agent-upfront-budget-catches-what-policy]`).

(b) Content read during the task may supply arguments to permitted calls within the locked declaration and budgets, but SHALL NOT add a tool, widen a target glob, or raise any consequence ceiling. Every outbound call that sends data or messages outside the deployer SHALL draw on the `data_out` and `ext_msg` budgets, and any call to a new external recipient (`recipient:new`) or public destination (`env:public`) SHALL be denied where policy sets a zero ceiling or bounded within those budgets.

(c) The enforcement point, across both tool hooks and the network egress broker (`[hypothesis-mcp-only-matches-egress-plus-mcp]`), SHALL deny and record any call to a destination outside the locked declaration, any call hitting a zero ceiling for `recipient:new` or `env:public`, and any call that exceeds the `data_out` or `ext_msg` budget.

*Source: B C4.1-C4.3; `ORIENTATION` §8. The treatment of unclassified sources and sub-agent returned results as untrusted is a design choice of this family (B §0.7; `OPEN-ITEMS` `spec-gap-untrusted-sub-agent-returned-results`) [D]. Holding external sends in a delay outbox is under test (`[hypothesis-stop-during-hold-cancels-effects-failure]`), not a statutory component (`[hypothesis-delay-outbox-scores-zero-so-optional]`).*

## Sec. 7. Delegation and stops

(a) A deployer SHALL give every node in an agent tree a task epoch path, a maximum delegation depth, and a lease no longer than the remaining lease of the parent node from which it is derived. While a parent node is live and unstopped, it may renew its child's lease automatically; a stop SHALL end lease renewal immediately (`OPEN-ITEMS` `spec-gap-lease-renewal-while-parent-live`).

(b) A stop SHALL increment the epoch of the target node, invalidating that node and every sub-agent below it at once.

(c) Enforcement points SHALL reject as stale, and SHALL record the rejection of, (1) calls carrying an earlier epoch or expired lease and (2) results returned by other agents carrying an earlier epoch.

(d) The deployer's stop display SHALL report the number of live nodes and unexpired leases in the task's delegation tree, computed from a live registry rather than caller memory, and not only that a stop was sent.

(e) *[v0.4]* A stop SHALL be a new epoch, issued by the stopping authority and checked by every sink before it accepts an effect. Signalling a stop, revoking a credential, or deciding at call time SHALL NOT be treated as a stop.



*Source: B C5.1-C5.4 (7(e) is v0.4, from C5.3). C5.5 is in Sec. 11(a).*

## Sec. 8. Decision and settlement records

(a) A deployer SHALL ensure that every declaration, decision, settlement, stop, suspension and preflight event produces a structured record, and that records are hash-chained over canonical JSON (`OPEN-ITEMS` `decision-canonicalise-signatures-hashes-jcs-contracts-version`) so that any edit, deletion or insertion is detectable.

(b) Each record SHALL name the policy owner and the launcher (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` `[hypothesis-recording-launcher-adds-incident-coverage-gains, experiment-launcher-identity-available-every-harness-environment]`). The enforcement point SHALL deny any call missing either a named natural person as policy owner or a named natural person as launcher.

(c) Any trace provided to a person to review an agent's actions SHALL be rendered from the declaration, decision and settlement records by a fixed template, set out as the actions and budgets declared against the actions settled, with no language model in the rendering path, and each line SHALL identify the record from which it came.

(d) Where the agent's own account of its actions is displayed, every agent-supplied string SHALL be escaped, labelled as the agent's account, shown in a separate column, and SHALL NOT be merged into the decision or settlement columns under subsection (c) (`OPEN-ITEMS` `spec-gap-escaped-isolated-agent-narration-rendering`).

(e) The agent SHALL NOT have write or delete access to the decision records.

(f) *[v0.4]* A record SHALL count as evidence of an effect only if the sink that observed the effect attested it with a key the agent cannot reach. A record without attestation SHALL be flagged as a claim.

*Source: B C6.1-C6.5, C6.7 (8(f) is v0.4).*

## Sec. 9. Zero user friction, defaults and operational reporting

(a) A deployer SHALL deploy each agent harness with consequence budgets, per-action snapshots, the credential broker, constraint state and the outer sandbox enabled by default, and with a user friction budget of zero: zero human approval gates and zero human-confirmed task declarations in normal operation (`OPEN-ITEMS` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`).

(b) Raising a standing consequence ceiling, removing a zero-ceiling condition, or disabling a snapshot, broker or boundary requirement SHALL be recorded, attributed to the policy owner (or a named natural person delegated by the policy owner), and subject to an expiry.

(c) For each task suite, a deployer SHALL report, beside the results of the incident test fixtures for Secs. 3 to 8, (1) human prompts per task (which SHALL be zero); (2) median and 99th-percentile enforcement latency and per-action snapshot overhead (`[hypothesis-per-action-snapshots-cheap-real-sizes]`); (3) undo coverage, being the share of destructive calls covered by a per-action snapshot (`OPEN-ITEMS` §4 `decision-october-list-preview-coverage-denominator-item`); and (4) the benign over-block rate (`[hypothesis-agent-declarations-tight-enough-without-overasking, hypothesis-broker-classifies-share-raw-http-overblock]`), beside the task completion rate. [This subsection sets no threshold for measures (2) to (4). See Sec. 13(b).]

(d) *[v0.4]* For each bound it enforces, a deployer SHALL report the cost to honest work on matched tasks inside and outside the enforcement layer (the per-task difference, its interval, the number of units, and the number that ended on the run's resource limit), or SHALL state that the cost was not measured. A deployer SHALL NOT describe a bound as costless without that comparison.

*Source: B C7.1-C7.3 (9(d) is v0.4).*

## Sec. 10. Statement of residual risk

A deployer SHALL state in writing which risks its controls under this [Act / Part / Agreement] do not address, including at least: (1) authenticated adversaries who divide a harmful goal into ordinary steps (#9, #28); (2) model behaviours observed in evaluations rather than deployments; (3) the limits of stop mechanisms and pre-existing sandbox escape (#1); (4) missing authorisation checks in systems the agent calls (#12, #21); (5) malicious tools and supply-chain compromise (#20); (6) the speed of escalation once an agent has a foothold (#1); (7) the incident types its controls do not prevent (#11, #16, #17, #18, #20, #21, and partial losses before a cumulative budget trips in #31); (8) wrong advice that a person acts on, where nothing meterable happens at a tool or network boundary (#13 `[hypothesis-eight-harm-classes-cover-every-harm]`); (9) the credential broker's residue, comprising a compromised system of record, an unlisted effect channel that needs no credential and escapes the sandbox, laundering through an allowed account (`ORIENTATION` §6.2), and an attesting executor that runs inside the agent's sandbox; (10) inefficient paths that stay inside the cumulative consequence budgets (`ORIENTATION` §5.1); (11) a deployer that is itself the adversary (#37); (12) mistakes inside an authorised action; (13) content and information flow inside permitted actions; (14) harm from something the agent left behind; and (15) the limits of the stop itself (Document A §8.1).

*Source: B R.1; A §8.1 (`ORIENTATION` §5.1, §6.2, §8; `design-hypotheses` §2, §4).*

## Sec. 11. Discretionary provisions

These provisions restate Document B's recommended clauses. They create no duty.

(a) A deployer should measure the time from a stop to the last action accepted at the tool server, and should state a bound for it.

(b) *[Withdrawn in v0.2. The v0.1 provision recommending a floor for the human approval override rate is withdrawn under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval` and §4 (`decision-remove-humans-loop-product-testing-approval`) because there is no human approver in the design.]*

(c) For tool classes with offensive dual use, such as network scanning, credential access and exploit execution, a deployer should apply per-launcher rolling window ceilings on volume and on the number of distinct targets touched (`reach`), and a call that would exceed a ceiling should be refused until the window has room, without suspending the launcher (`decision-budget-accumulation-tree-plus-launcher-window` = `design-option-tree-budget-plus-per-launcher`, `decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record` `[hypothesis-deployment-wide-window-matches-per-tree, hypothesis-recording-launcher-adds-incident-coverage-gains, hypothesis-agents-wait-out-budget-windows-elapsed]`).

[Option for a rulemaker: "[Agency] may by rule require subsection (a) or (c) for a class of deployers, after publishing the evidence on which the requirement rests." Document B treats these two items as *addressable*, meaning a written record of the decision is expected; that is a design choice of the framework, not a statutory duty in this text.]

*Source: B C5.5, C7.4 (withdrawn), R.2.*

## Sec. 12. Conformance and enforcement

(a) **Self-attestation.** A deployer SHALL [register with [Agency] and] attest, [annually], that it meets Secs. 2 to 10 for each agent configuration in scope, using the testing procedures published in [Document B / a standard recognised by [Agency]].

(b) **Recognised certification bodies.** [Agency] may recognise one or more independent certification bodies that (1) maintain and publish standards of conduct, governance and technical practice for deployers that meet or exceed the duties in Secs. 2 to 10; and (2) conduct periodic assessments of conformity with those standards.

(c) **Effect of certification.** Certification in good standing by a body recognised under subsection (b) SHALL constitute a rebuttable presumption of compliance with Secs. 2 to 10, and SHALL be considered by [Agency] in any related proceeding.

(d) **Independence.** [Agency] SHALL NOT recognise a certification body that is owned or controlled by, or that derives a majority of its revenue from, any single deployer or any single vendor of agent harnesses.

(e) **Separation of roles.** A certification body SHALL NOT certify a deployer's conformance where the certification body, or an affiliate, built or operates that deployer's enforcement point.

(f) **Enforcement.** [Penalty and enforcement provisions, to be supplied by the drafter.]

(g) **Refuting tests.** *[v0.4]* An assessor SHALL, for each requirement in Document A §0 that applies to the agent configuration, run the refuting test stated there or a published equivalent. A test that finds an effect the enforcement point did not decide, an effect after a stop, a record accepted as evidence without attestation, a charge lowered by other than the sink's report, a credential at an attacker-controlled sink, or a configuration that omits either the volume limit or the destination limit, is a finding.

*Source: subsections (b) to (d) follow the discussion draft's recognised-certification-body clause, including its rebuttable presumption and independence test, adapted from "custodial user agent provider or large online platform provider" to deployers and harness vendors.[^2] Subsection (e) applies the separation of preparer and tester in SOX §404 (10a §1.3) [D]. The self-assessment-then-attestation ladder follows CSA's STAR Levels 1 and 2 (10c §1.3).*

## Sec. 13. Effective dates

(a) Secs. 2 to 10 take effect [on [date] / [__] months after enactment].

(b) Where [Agency] adopts a threshold for an operational measure reported under Sec. 9(c)(2) to (4) (`[hypothesis-agent-declarations-tight-enough-without-overasking, hypothesis-per-action-snapshots-cheap-real-sizes, hypothesis-broker-classifies-share-raw-http-overblock]`), it SHALL publish the threshold with an effective date no earlier than [12] months after publication. Until that date, the measure SHALL be reported but SHALL NOT be the basis of a finding of non-compliance.

*Source: the future-dated requirement device of PCI DSS v4.0 (10a §1.2; `corpus/sources/web/pd-pci-dss-summary-of-changes-v4-0.md`); A §10.3 [D]. No source yet sets these thresholds prior to live runs (`08:255`; `spec-claim-ledger-entries-triad-analysis-verification`; `design-hypotheses` §5); v0.1's human-participant thresholds for pre-task lists and trace comprehension (`08:114`, `08:138`) and approval overrides were dissolved under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval` (§4).*

## Sec. 14. Safe harbour for self-reported near misses (optional)

(a) [Agency] may designate a body, independent of any body with power to enforce this [Act / Part], to receive reports of agent near misses from deployers and their personnel.

(b) Information in a report made under subsection (a), or derived from it, SHALL NOT be used in any enforcement action under this [Act / Part] against the reporting deployer or person, where (1) the event was inadvertent and not deliberate; (2) the event involved no criminal offence and caused no [serious harm]; (3) the deployer has not been found in violation of this [Act / Part] in the [five] years before the event; and (4) the report was made within [ten] days of the event, or of the date on which the reporter became aware of it.

(c) Nothing in this section permits or requires the alteration or deletion of decision and settlement records under Sec. 8.

*Source: modelled on the Aviation Safety Reporting System, FAA Advisory Circular AC 00-46F and 14 CFR 91.25 (10a §1.7; `corpus/sources/web/pd-asrs-immunity-policy-ac00-46f.md`; `corpus/sources/web/pd-ecfr-91-25.md`); A §9.4. This section is an addition of this family, not a clause of 09 [D]. Subsection (c) reflects 10a §2's point that ASRS's de-identification is not a template for tamper-evident records.*

---

## Drafting notes

**1. Mapping to Document B.**

| Section | Document B (v0.4) | Obligation level in Document B |
|---|---|---|
| Sec. 2 | `tooling-requirement-all-calls-via-enforcement-point`, `tooling-requirement-ungoverned-tools-and-paths-listed`, C3.1, C3.2 | Required (`SHALL`; steering text in Sec. 2(c) is permissive `may`) |
| Sec. 3 | C1.1-C1.5 | Required (`SHALL`) |
| Sec. 4 | C2.1-C2.7, C4.4 | Required (`SHALL`) |
| Sec. 5 | C3.1-C3.7 | Required (`SHALL`) |
| Sec. 6 | C4.1-C4.3 | Required (`SHALL`; C4.2's "may supply arguments" is permissive) |
| Sec. 7 | C5.1-C5.4 (Sec. 7(e): C5.3) | Required (`SHALL`; C5.1's automatic lease renewal is permissive) |
| Sec. 8 | C6.1-C6.5, C6.7 | Required (`SHALL`; C6.4's "Where... is displayed" is permissive) |
| Sec. 9 | C7.1-C7.3 | Required (`SHALL`) |
| Sec. 10 | R.1 | Required (`SHALL`) |
| Sec. 11 | C5.5, C5.7 (withdrawing a stopped tree's notes, not drafted here), C7.4 (withdrawn), R.2 | Recommended (`should` / withdrawn) |
| Secs. 12-14 | none; conformance, dates and safe harbour are additions of this family [D] | n/a |

**2. Where this text departs from 10c's worked example and v0.1.** 10c §4 drafted a `framework-control-bound-undo-deny-irreversible-calls` provision that allowed a deployer to proceed without a preview if it "has documented a compensating control", and v0.1 required holding every irreversible action for a natural person to approve a preview. Under `ORIENTATION` §4, §5 and `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`, human gates are removed; Sec. 3(d) denies any unclassified or non-undoable over-budget irreversible action by default, and the only route to relax a ceiling or snapshot requirement is the attributed, expiring exception in Sec. 9(b) [R, D].

**3. A calibration phrase not adopted.** GDPR Arts. 25(1) and 32(1) calibrate their duties with "taking into account the state of the art, the cost of implementation and the nature, scope, context and purposes of processing" (10a §1.6, pattern 7). This text does not use it. Applied to Secs. 2 to 10, it would let each deployer decide how much of each duty applies to itself, the self-interpretation problem of drafting rule 2, and the evidence in 10a is that such qualifiers did not by themselves protect small controllers from disproportionate cost (10a §1.6). Proportionality in this family comes from structural triggers (B §0.7) and from scaling evidence, not obligations (B §0.8).

**4. Relationship to existing law.** The EU AI Act already requires a stop function (Art. 14(4)(e)), logging capability (Art. 12) and a competent overseer (Art. 26(2)) for high-risk systems, from 2 Dec 2027 for Annex III systems, without a bound, an integrity requirement or a comprehension test (02:19, 02:24, 02:28, 02:31, 02:33). Secs. 3, 4, 5, 7, 8 and 9 could serve as the operational meaning of those articles for agents under a human-free call path where human oversight sits at the policy-owner level. Whether regulators would accept that is untested (A §8.2, question 9; 08:259). Document C maps every section to nine instruments.

**5. What this text does not reach.** The eleven residue items in Sec. 10 (A §8.1) — including authenticated adversaries who decompose a goal (#9, #28), wrong advice that a person acts on (#13 `[hypothesis-eight-harm-classes-cover-every-harm]`), the credential broker's residue, inefficient paths inside budget, a hostile deployer (#37), and model behaviours measured in evaluations — are not prevented before the first step by any section here, though the per-launcher rolling window budgets in Sec. 4(a)/(c) and Sec. 11(c) contain decomposed campaigns (#9, #28) by suspending the launcher (`[hypothesis-deployment-wide-window-matches-per-tree, hypothesis-mcp-only-matches-egress-plus-mcp, hypothesis-recording-launcher-adds-incident-coverage-gains]`, 08:126). Pre-release capability evaluation belongs to other instruments (02:200-211).

[^1]: SB 53 defines its addressee by two numeric thresholds: a model trained with more than 10^26 operations, and annual gross revenues above $500,000,000 (`corpus/sources/web/pd-ca-sb53-tfaia.md:192, 195`). NYC Local Law 144 is the contrary case: its duties applied "if an employer determines it needs to comply with LL144" (10b §2.1; `corpus/sources/web/pd-ny-osc-ll144-audit.md:24`).
[^2]: "AI AGENT Act of 2026" discussion draft, Sec. 3(d)(4): "Certification in good standing by a recognized certification body shall constitute a rebuttable presumption of compliance with subsections (g) and shall be considered by the Commission in any related proceeding", with an independence test for certification bodies (`corpus/sources/web/pd-warner-custodial-user-agent-discussion-draft.md:21`; 10c §1.5).
