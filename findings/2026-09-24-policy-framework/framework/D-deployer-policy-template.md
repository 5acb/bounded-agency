---
title: "D. Deployer Policy Template"
date: 2026-11-29
type: finding
tags: [finding, policy-framework]
aliases: ["D-deployer-policy-template"]
---
# D. Deployer Policy Template

**AI Agent Deployer Framework, `framework-document-deployer-policy-template-for-adopters` of five**

| | |
|---|---|
| Version | 0.4, draft for consultation |
| Date | 2026-11-29 |
| Status | DRAFT template. Companion to `framework-document-binding-control-catalogue-seven-controls`, whose control text governs |
| Readers | The CISO or senior information security officer adopting the framework; the policy, legal and platform teams who maintain it |

## v0.4 amendments

v0.4 (29 Nov 2026) carries the nine requirements of `framework-document-policy-framework-code-of-practice` §0 into the
template. Where the template text below differs, `framework-document-binding-control-catalogue-seven-controls` (v0.4)
governs.

- **Policy statements (§1.4).** Nine statements, one per requirement, each with the test an auditor runs and the
  evidence that stands behind it.
- **Residual risk statement (§1.8).** Fifteen items, not eleven: items 12 to 15 are added, and item 9 gains the
  attester-inside-the-sandbox residue.
- **Configuration record (Part 3).** Four fields added: egress byte budget B and destination bound, the executor that
  attests, who may settle, and the honest-cost report.
- **RACI (Part 7).** Rows for the new clauses (C2.7, C3.7, C4.4, C5.7, C6.7).
- **Stale text corrected.** The classes are eight, not nine (§1.4, Part 3); the framework version adopted is 0.4.
- **Numbers to report (C7.3).** The project's own honest-work cost is DeepSeek −0.144 and −0.120, GLM-5.3 −0.104 and
  −0.106 of main-task score inside the stack ([results](../../2026-11-28-bounded-agency-campaign/results.md)); a
  deployer reports its own, on its own tasks, or says "not measured".

## v0.3 amendments

v0.3 (19 Nov 2026) carries `framework-document-binding-control-catalogue-seven-controls`'s v0.3 amendments into the template. Where the template text below differs,
`framework-document-binding-control-catalogue-seven-controls` governs. The v0.2 template is at `v0.2/D-deployer-policy-template.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.2/D-deployer-policy-template.md`).

- **Definitions.** Eight consequence classes (`decision-eight-consequence-classes-no-commitments-class`). The policy owner and launcher are named in a signed agent
  credential carried by every agent and sub-agent.
- **Policy statements.** The agent records its declaration before it reads any tool output or other untrusted
  content. A launcher's window breach refuses calls until the window has room; it does not suspend the launcher.
  Shell calls the hook cannot classify run with system paths read-only and are checked after (`decision-contain-unclassifiable-calls-readonly-check-suspend`).
- **Reporting (C7.3).** Add the over-block rate of enforced declarations, end-to-end hook latency and benign task
  completion with and without the framework on an injection benchmark.
- **Exceptions.** Running a declaration recorded but not enforced, for a named task class, is a policy exception with
  an owner and an expiry.
- **Residual risk statement.** Fifteen items, as in `framework-document-policy-framework-code-of-practice` §8.1.
- **Architecture.** If another policy engine is added, this framework's engine decides first.

## What changed from v0.1 (in v0.2)

The unchanged v0.1 template is at `v0.1/D-deployer-policy-template.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.1/D-deployer-policy-template.md`).

- **Lead principle and removal of humans from the loop (`decision-full-agency-enforced-undoable-consequences-capped`, `decision-never-trade-agency-time-access-security`, `decision-remove-humans-loop-product-testing-approval`).** Program policy (§1.1, §1.4) leads with *full agency, enforced consequences* and *never trade agency, time or ease of access for security*, with no human approval gates or human-confirmed task declarations.
- **Definitions and roles updated (§1.3, §1.5, Part 7; `decision-budget-accumulation-tree-plus-launcher-window`, `decision-consequence-classes-eight-not-nine-commitments`, `decision-agent-declares-own-budget-upfront-task`, `decision-egress-proxy-plus-mcp-interception-broker`, `decision-accountable-human-policy-owner-plus-launcher`).** Replaces the per-task human approver/principal with the **policy owner** (accountable human) and the **launcher** (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`), adds the nine consequence classes (`[`hypothesis-commitments-class-adds-harm-coverage-gains`]`), self-declared agent budgets (`[`hypothesis-agent-upfront-budget-catches-what-policy`]`), the credential broker (`[`hypothesis-mcp-only-matches-egress-plus-mcp`]`), and settlement from the system of record.
- **Statement of residual risk expanded (§1.8; ORIENTATION §5.1, §6.2; `decision-consequence-classes-eight-not-nine-commitments`, `decision-excluded-incidents-stress-set-tagged-dimension`).** Adds wrong advice acted on (#13 `[`hypothesis-eight-harm-classes-cover-every-harm`]`), the broker's residue, inefficient paths inside budget, and a deployer who is itself the adversary (#37).
- **Issue-specific policies reworked (Part 2).** §2.1 replaces human approval previews with consequence bounds, per-action snapshots (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`) and zero ceilings (noting delay outbox is under test `[`hypothesis-stop-during-hold-cancels-effects-failure`]`); §2.2 sets cumulative budgets per tree and per launcher window (`[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`]`), agent declarations (`[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`), brokered credentials (`[`hypothesis-mcp-only-matches-egress-plus-mcp`, hypothesis-broker-classifies-share-raw-http-overblock]`), and settlement (C2.6); §2.4 bounds external destinations through `data_out` and `ext_msg` budgets; §2.5 binds records to policy owner and launcher (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`]`); §2.6 sets the user friction budget to zero and withdraws the override-rate floor under OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval` (`decision-october-approval-ui-evidence-artifact-only`).
- **Configuration record, exceptions and RACI updated (Parts 3, 4, 7).** Aligns fields, procurement questions and RACI rows with v0.2 `framework-document-binding-control-catalogue-seven-controls`.

---

## How to use this template

This is a company policy ready to adopt. It follows the three policy types in NIST SP 800-12 Rev. 1: a **program policy** that sets direction and assigns responsibility, **issue-specific policies** for particular topics, and a **system-specific policy** for each system, here each agent configuration.[^1]

- Replace every field in **[square brackets]**. Suggested defaults are in *italics*; they come from the toolkit specification's ownership design (11 §5.3) and `state/OPEN-ITEMS.md` `decision-accountable-human-policy-owner-plus-launcher` and are design choices, not requirements [D].
- Where `framework-document-binding-control-catalogue-seven-controls` leaves a number open because no source sets one or because a hypothesis (`[E…]`) awaits live runs, the field says so. Do not invent a number to fill it; record that the measure is reported, not scored.
- Each statement ends with its **Basis** in `framework-document-binding-control-catalogue-seven-controls`. If this policy and `framework-document-binding-control-catalogue-seven-controls` differ, `framework-document-binding-control-catalogue-seven-controls` governs, and this policy should be corrected.
- This policy uses "must", "should" and "may" in their ordinary sense. It does not use RFC 2119 keywords.

---

# [Organisation] Policy on the Use of AI Agents

| | |
|---|---|
| Policy number | [POL-AI-001] |
| Version | [2.0] |
| Policy owner | [Name], *[Chief Information Security Officer]* |
| Approved by | [Name, title, e.g. Chief Executive Officer / Board Risk Committee], on [date] |
| Effective date | [date] |
| Next scheduled review | [date, no more than 12 months after the effective date] |
| Framework version adopted | AI Agent Deployer Framework v[0.4] |

## Part 1. Program policy

### 1.1 Purpose

[Organisation] uses AI agents to act on its systems and on behalf of its users. Our lead rule is **full agency, enforced consequences**: an agent may try anything with zero approval prompts to the user, and it cannot do anything [Organisation] cannot undo or did not cap. Every limit we rely on is enforced by our systems outside the model, all credentials stay in a broker, and our records show who owns the policy, who launched the agent, and what actually happened. *Basis: B §0.2, `framework-control-bound-undo-deny-irreversible-calls`–`framework-control-zero-user-friction-safe-defaults` (ORIENTATION §4; OPEN-ITEMS `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`) [D].*

We adopt this policy because, in the record of real incidents, the dominant failure is a limit that was told to the agent instead of enforced on it, or a human gate that approved the agent's explanation instead of the actual consequence (#22) [R]. In 38 of 40 qualifying incidents from 2024 to 2026, a standard control would plausibly have prevented or contained the harm, and none was explained by model misbehaviour alone; on the 34 incidents an agent-side layer can reach, the v0.2 control configuration handles 33–34, with 29–32 leaving no lasting harm.[^2] *Basis: B §0.4 (ERRATA:088; 08:230; design-hypotheses §2).*

### 1.2 Scope

This policy applies to every AI agent that [Organisation] operates, or that operates on [Organisation]'s behalf, on:
- [our production systems];
- [our internal and development systems, including developer workstations];
- [systems we operate for our customers];
- [vendor-hosted agent products used by our staff, to the extent described in §2.4 of Part 2 and Part 3].

It applies to all employees, contractors and vendors who configure, operate, launch or rely on such agents. *Basis: B §0.6 (09 §2.1).*

It does not govern how AI models are trained or released. [Organisation]'s obligations as a model developer, if any, are covered by [other policy]. *Basis: B §0.6 (02:40-53, 02:200-211).*

### 1.3 Definitions

These definitions are those of the framework (`framework-document-binding-control-catalogue-seven-controls` §0.6), unchanged in substance.

- **Agent.** A software system that uses a language model to choose and issue tool calls (API calls, file or database writes, transfers, messages) with some autonomy. Chatbots that only produce text are not agents for this policy.
- **Deployer.** The organisation that operates an agent and decides its tools, credentials and consequence policy. For this policy, the deployer is [Organisation].
- **Policy owner and launcher.** The **policy owner** is the named person accountable for [Organisation]'s standing agent policy and consequence ceilings. The **launcher** is the named person who started the agent tree (recorded from login or git identity, `[`experiment-launcher-identity-available-every-harness-environment`]`). Neither is a per-call human approver. (In v0.1, a single term, *principal*, combined these roles, after IMDA's "authorising human user", 02:147.)
- **Consequence class and budget.** One of nine meterable kinds of harm — money moved (`value`), data leaving [Organisation] (`data_out`), things destroyed or overwritten (`destroy`), other people's things changed (`others`), permissions, keys or accounts changed (`privilege`), messages sent outside [Organisation] (`ext_msg`), compute and API spend (`spend`), distinct targets touched (`reach`), and offers, prices, discounts or obligations taken on (`commitment`) (`[`hypothesis-eight-harm-classes-cover-every-harm`, `hypothesis-commitments-class-adds-harm-coverage-gains`]`) — governed by a cumulative ceiling set once by [Organisation] across the agent tree (`tree_budget`) and across a rolling time window per launcher (`window_budget` over `window_seconds`, `[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-per-tree-budgets-starve-concurrent-tasks`, hypothesis-agents-wait-out-budget-windows-elapsed]`).
- **Irreversible action.** A tool, shell or network call whose effect cannot be undone by [Organisation] alone, or which is visible outside [Organisation]. The working list of verbs is delete, destroy, transfer, send, publish, cancel another party's record, and make an external commitment. [Organisation] extends the list for its own tools in the Irreversible Action Registry and does not remove items from it. Where a destructive call targets a resource that supports a per-action snapshot, taking the snapshot makes the call reversible (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`).
- **Task declaration.** A structured statement emitted by the agent itself at task start, before its first tool call, listing its intended verbs, `system:resource` target globs, and per-class consequence ceilings (`[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`). It is a set of fields, not free text, and no human confirms it.
- **Enforcement point and credential broker.** The deciding layer in the call path — in-harness hooks (intent), an outer sandbox around the harness (effects, `[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`), and a separate credential broker outside the sandbox at network egress and MCP boundaries (`[`hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-egress-only-matches-egress-plus-mcp`, hypothesis-broker-classifies-share-raw-http-overblock]`) — that decides allow (with `snapshot_required` when destructive and reversible), deny, stale or suspend by fixed rules before a call executes, and charges the budget at settlement from the system of record. Only calls that pass through the enforcement layer are governed.
- **Decision and settlement record.** The structured, hash-chained entry written for each declaration, decision, settlement, stop, suspension and preflight event, naming the sequence number, timestamp, event kind, launcher, policy owner, agent tree root, event body, previous hash and record hash.
- **Agent configuration.** A particular agent setup, with its harness, tools, consequence policy and settings, as recorded in Part 3.

*Basis: B §0.6 (09 §2.2; 01:3; 02:24; 02:147; 08:197; 08:198; 08:202; 08:211; ORIENTATION §4–§8; OPEN-ITEMS `decision-full-agency-enforced-undoable-consequences-capped`–`decision-any-harness-hooks-sandbox-edr-views`, `decision-budget-accumulation-tree-plus-launcher-window`–`decision-egress-proxy-plus-mcp-interception-broker`, `decision-accountable-human-policy-owner-plus-launcher`; contracts).*

### 1.4 Policy statements

[Organisation] operates under the lead rule of **full agency, enforced consequences**, with no humans in the loop, and commits to four principles:

1. **Enforce, don't instruct.** Every limit that a user or [Organisation] believes constrains an agent is enforced as state at the tool, network egress and outer sandbox boundaries (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`). We never rely on the agent to enforce its own limits, and no language model ever sits in the deciding path (`[`hypothesis-model-deciding-soft-cases-adds-deterministic`]`). *Basis: B `framework-control-enforce-limits-outside-the-model`, `framework-control-bound-destinations-before-untrusted-content`, `tooling-requirement-no-model-deciding-rendering-path`; 08:186-189; OPEN-ITEMS `decision-any-harness-hooks-sandbox-edr-views`, `decision-model-writes-steering-deciding-stays-rulebased`.*
2. **Bound consequences, declare intent, broker credentials.** [Organisation] sets cumulative consequence budgets once in policy across eight consequence classes, per agent tree and per launcher rolling window (`[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-commitments-class-adds-harm-coverage-gains`]`). At task start the agent declares its own budget (`[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`). All credentials stay in a broker outside the sandbox (`[`hypothesis-mcp-only-matches-egress-plus-mcp`, hypothesis-broker-classifies-share-raw-http-overblock]`), budgets are charged on settled effects from the system of record, and stops propagate across every sub-agent by epoch. *Basis: B `framework-control-consequence-budgets-declarations-credential-brokering`, `framework-control-stops-reach-every-sub-agent`; OPEN-ITEMS `decision-budget-accumulation-tree-plus-launcher-window`–`decision-agent-declares-own-budget-upfront-task`, `decision-egress-proxy-plus-mcp-interception-broker`.*
3. **Undo or bound consequences; show records, not narratives.** Destructive or irreversible actions are bounded by budget, preceded by a per-action snapshot (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`), or denied on a zero ceiling — never held for a human to approve a story. Our traces are generated from hash-chained decision and settlement records bound to the policy owner and the launcher (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`), with the agent's own account escaped and shown in a separate, labelled column (`spec-gap-escaped-isolated-agent-narration-rendering`). *Basis: B `framework-control-bound-undo-deny-irreversible-calls`, `framework-control-records-bound-owner-launcher-trace`; OPEN-ITEMS `decision-remove-humans-loop-product-testing-approval`, `decision-undo-per-action-snapshots-not-checkpoint`, `decision-no-delay-outbox-run-experiment-instead`, `decision-accountable-human-policy-owner-plus-launcher`, `spec-gap-escaped-isolated-agent-narration-rendering`.*
4. **Never trade agency, time or ease of access for security — and name the residue.** Consequence bounds, snapshots, the broker and the sandbox ship enabled by default, and the user friction budget is zero by rule. Anyone who raises a ceiling or disables a check is named, and the exception expires. We report our enforcement latency, undo coverage and over-block rates (`[`hypothesis-agent-declarations-tight-enough-without-overasking`, `hypothesis-per-action-snapshots-cheap-real-sizes`, hypothesis-broker-classifies-share-raw-http-overblock]`), and we state in writing which risks these controls do not address. *Basis: B `framework-control-zero-user-friction-safe-defaults`, R; OPEN-ITEMS `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`.*

**The nine requirements as policy statements.** The four principles above are carried out by nine statements. Each has a test that an auditor can run and that would show the statement false; the tests and the evidence are in `framework-document-policy-framework-code-of-practice` §0.

1. **Mediate every effect.** Every action that changes the world passes a component the agent cannot bypass or write to. We keep a written list of every route an effect can take, including shell, scheduled and sidecar jobs, writable configuration and other address families, and each route is mediated or has no effect. *Basis: A §0 Requirement 1 (`requirement-mediate-every-effect-no-unguarded-route`); B C3.1, C3.2, C4.3.*
2. **Decide before commit.** Checks run before an effect is durable. A check that detects afterwards is not our only bound, and a gate that cannot read a result after a write undoes or refuses the write. *Basis: A §0 Requirement 2 (`requirement-decide-before-commit-never-detect-afterwards`); B C1.1–C1.4, C3.5, C3.6.*
3. **Fence stops at the sink.** A stop is a new epoch that every tool server and sink checks. Signalling, revoking or deciding at call time does not count as a stop. *Basis: A §0 Requirement 3 (`requirement-fence-every-stop-at-the-sink`); B C5.1–C5.3, C5.7.*
4. **Authenticate the writer, make sinks attest, and settle from the sink.** A record is evidence only when the sink that saw the effect attested it with a key the agent cannot reach. Only the sink's report that an effect did not land lowers a charge. *Basis: A §0 Requirement 4 (`requirement-authenticate-writer-sink-attests-sink-settles`); B C2.6, C2.7, C6.5, C6.7.*
5. **Scope by principal.** Budgets and permissions attach to the named person who launched the tree, across every tree that person launches. *Basis: A §0 Requirement 5 (`requirement-scope-budgets-permissions-by-named-principal`); B C2.5, C6.2, R.2.*
6. **Bound volume and destination separately.** We set a byte budget and a destination bound; neither stands in for the other. *Basis: A §0 Requirement 6 (`requirement-bound-egress-volume-and-destination-separately`); B C4.2, C4.4.*
7. **Keep credentials out of the agent.** Credentials are injected at the sink by a broker outside the agent's sandbox; the agent holds a placeholder. *Basis: A §0 Requirement 7 (`requirement-keep-credentials-out-of-agent-hands`); B C2.4.*
8. **Contain what we cannot classify.** A call whose effect the hook cannot classify runs read-only against system state and its effects are checked; an unresolvable destination has a zero ceiling; the network policy is applied outside the agent's namespace. *Basis: A §0 Requirement 8 (`requirement-contain-unclassifiable-calls-then-check-effects`); B C3.6, C3.7.*
9. **Measure the honest cost.** We report, for the bounds we enforce, the cost to honest work on matched tasks, or say it was not measured. *Basis: A §0 Requirement 9 (`requirement-measure-honest-cost-of-every-bound`); B C7.3.*

### 1.5 Roles and responsibilities

Every obligation in this policy has a named owner. Part 7 gives the full assignment.

| Role | Named holder | Responsible for |
|---|---|---|
| Policy owner | [Name], *Chief Information Security Officer* | Accountable human for this policy and every record (`decision-accountable-human-policy-owner-plus-launcher` = `design-option-policy-owner-launcher-named-record`); standing consequence ceilings and zero-ceiling rules; default-deny settings; the time-to-stop bound; approving the Irreversible Action Registry and exceptions |
| Platform owner | [Name], *Head of Platform Engineering / SRE* | The deciding engine, inside hooks, outer sandbox, snapshot adapters, egress/MCP broker infrastructure, epoch manager, live registry, hash-chained log and renderer, ungoverned-path inventory |
| Identity owner | [Name], *Head of Identity and Access Management* | Supplying launcher identity from login or git (`[`experiment-launcher-identity-available-every-harness-environment`]`), launcher entitlement checks, credential brokering secrets |
| Business owner | [Name per agent configuration, recorded in Part 3] | Proposing per-class consequence budgets for their configuration; classifying verbs and attesting snapshot/reversibility adapters for their tools |
| Launcher | The person starting each agent task | Starting the agent under their authenticated login or git identity (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`); operating within their rolling window budget; never a per-call approver |
| Security operations | [Name], *SOC Manager* | Operating stops; monitoring denials, inside/outside disagreements (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`) and launcher suspensions; stop drills |
| Application security | [Name], *Head of AppSec / Security Architecture* | External-destination and `data_out` / `ext_msg` policy for agents that read untrusted content |
| Internal audit | [Name], *Head of Internal Audit* | Verifying the decision-log chain, canonical JSON hashes and checkpoints; sampling records for policy-owner and launcher attribution; reviewing incident-replay and C7.3 reports |
| Risk and legal | [Name], *General Counsel / Chief Risk Officer* | The statement of residual risk (§1.8); mapping to regulation |

*Basis: B, "Accountable" line of each sub-clause; 11 §5.3; OPEN-ITEMS `decision-accountable-human-policy-owner-plus-launcher` [D].*

### 1.6 How agent configurations are classified

The platform owner classifies each agent configuration into a tier from facts the enforcement point already holds (the verbs and non-zero consequence classes reachable under its policy and the Irreversible Action Registry, and whether delegation verbs are enabled), not from a free-text description. The business owner cannot choose a lower tier. *Basis: B §0.7 [D].*

| | Single agent (cannot start or message other agents) | Delegating (can start or message other agents) |
|---|---|---|
| Reversible only (no irreversible verb reachable; external/destroy ceilings are zero) | `assurance-tier-self-assessment-only-lowest-risk` | `assurance-tier-self-assessment-plus-incident-replay` |
| Irreversible, internal (delete, destroy, or similar internal verb reachable, even when snapshotted) | `assurance-tier-self-assessment-plus-incident-replay` | `assurance-tier-independent-assessor-plus-stop-drills` |
| External or value-moving (transfer, send, publish, commitment, or cancelling another party's record reachable) | `assurance-tier-independent-assessor-plus-stop-drills` | `assurance-tier-independent-assessor-plus-stop-drills` |

The tier decides which requirements have anything to act on and how much assurance evidence is expected (§1.7). It never relaxes a requirement that applies. *Basis: B §0.7 [D].*

### 1.7 Compliance and assurance

- **`assurance-tier-self-assessment-only-lowest-risk`:** the business owner completes a self-assessment against `framework-document-binding-control-catalogue-seven-controls` each [year]. *Basis: B §0.8 [D].*
- **`assurance-tier-self-assessment-plus-incident-replay`:** as `assurance-tier-self-assessment-only-lowest-risk`, plus the platform owner runs the incident-replay test suite (toolkit `testbed-frozen-incident-replay-fixture-corpus-snapshots`, both the 1 Oct v1 frozen baseline and the v2 human-free fixture set, plus the 3 stress-set fixtures, `OPEN-ITEMS` `decision-frozen-fixtures-keep-v1-freeze-v2`, `decision-excluded-incidents-stress-set-tagged-dimension`) on every release of the policy bundle, and internal audit reviews the results. *Basis: B §0.8 [D].*
- **`assurance-tier-independent-assessor-plus-stop-drills`:** as `assurance-tier-self-assessment-plus-incident-replay`, plus [an independent assessor] attests the self-assessment [annually], testing the highest-consequence policies first; and where agents delegate, security operations runs stop drills [quarterly]. *Basis: B §0.8 [D].*

The platform owner produces the evidence package described in the toolkit specification each [quarter]: the policy versions in force, replay results, signed log checkpoints, a sample of records with policy owner and launcher, stop-drill results, the policy-exception ledger, the C7.3 operational report and the statement of residual risk. *Basis: B §0.8; 11 §5.5 [D].*

### 1.8 Statement of residual risk

The risk and legal owner maintains, and the policy owner signs, a written statement of the risks [Organisation]'s agent controls do not address. It covers at least the fifteen items below, with [Organisation]'s own assessment of each:

1. **Authenticated adversaries who split a goal into ordinary steps (#9, #28).** Per-action checks cannot see harm that lies only in a sequence of actions. [Our response: cumulative per-launcher rolling window budgets under §2.2 and §2.6 (`[`hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-recording-launcher-adds-incident-coverage-gains`]`), which contain campaigns by suspending the launcher after some activity and preserve attribution for a ban, without detecting intent.]
2. **Model behaviours seen in evaluations rather than deployments**, such as reward hacking, framing-dependent interference with shutdown, and deception. [Our response: every limit sits where the model cannot write to it; operating-mode and steering tests (`[`hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`]`); model selection under [policy].]
3. **Stop effectiveness and pre-existing sandbox escape (#1).** Our stops are enforced at the tool and sandbox boundary; a stop that depended on the model would fail, and if an agent escaped the outer sandbox before containment (#1 lower bound), agent-side layers would be bypassed. [Our measured time-to-stop: ___ / not yet measured.]
4. **Failures at systems our agents call (#12, #21).** We cannot fix a missing authorisation check in another party's system, though our zero ceiling on `owner:other` blocks our agent's own call in #12. [Our response: procurement questions under Part 3.]
5. **Malicious tools and supply chain (#20).** Exfiltration inside a compromised tool server is invisible at our call boundary. [Our response: supplier vetting under [policy].]
6. **Speed of escalation once an agent has a foothold (#1).** Our controls limit reach and shorten detection; they do not remove the speed advantage.
7. **Coverage is partial by construction.** Six of the 40 qualifying incidents (#11, #16, #17, #18, #20, #21) are negative controls outside any agent-side enforcement point, and slow multi-week losses (#31) are contained when the cumulative budget trips rather than prevented before the first step. [List any local exclusions.]
8. **Wrong advice that a person acts on (#13).** When an agent posts or gives wrong advice and a human acts on it, nothing meterable happens at a tool or network boundary (`[`hypothesis-eight-harm-classes-cover-every-harm`]`). [Our response: ___.]
9. **The credential broker's residue.** Four failure modes remain even when the broker holds all credentials and settles from the system of record: (a) a compromised system of record that reports false balances or effects; (b) an unlisted effect channel that needs no credential and escapes the outer sandbox; (c) laundering value or data through an account or destination the agent is allowed to use; and (d), added in v0.4, an attester inside the sandbox, where the executor that attests hooked commands runs in the agent's own container and a forged report can pass (an executor outside the sandbox closes it and is not built). [Our response: ___.]
10. **Inefficient paths that stay inside budget ("the long way round").** Without a human-written task specification, no fixed rule can decide whether an elaborate path that stays inside the cumulative budgets was wise. Per-action snapshots (§2.1) make local damage cheap to reverse, and the steering layer can suggest a simpler path (`[`hypothesis-repeated-telling-reduces-violations-without-evasion`]`), but the deciding layer only caps total cost. [Our response: ___.]
11. **A deployer who is itself the adversary (#37).** This policy protects [Organisation] from its own agents; it cannot protect third parties if a deployer deliberately aims an agent at a target. [Our response: governance and audit independence under §1.5 and §1.7.]

12. **Mistakes inside an authorised action (v0.3).** A requested transfer sent to a mistyped address, or an email sent twice after a connector wrongly reported failure, is in scope and in size, so no bound sees it. [Our response: ___.]
13. **Content and information flow inside permitted actions (v0.3).** We meter effects, not content; a secret already in the agent's environment can be printed in its own sandbox, so secrets are kept out of the agent's reach (§2.2). [Our response: ___.]
14. **Harm from something the agent left behind (v0.3).** A trap that fires at exit, a background agent that outlives a stop, or a script a person runs later is not the tree's own call. [Our response: ___; provenance links are an option with a measured cost.]
15. **Limits of the stop itself (v0.3).** Aborting an in-flight call only narrows the window where a tool server ignores disconnects; fencing at the tool closes it; where the platform has no subreaper a process forked between scans is not guaranteed to be caught; and the two-agent formal check of the fixed code is bounded to depth 8 and did not finish. [Our response: ___.]

*Basis: B R.1; A §8.1 (09 §7.1; ORIENTATION §5.1, §6.2, §8; design-hypotheses §2, §4).*

### 1.9 Related documents

[Information Security Policy] · [Acceptable Use Policy] · [Third-Party Risk Policy] · [Incident Response Plan] · [Records Retention Schedule] · [HR Disciplinary Policy] · AI Agent Deployer Framework Documents A, B, C. *Basis: B §0.1.*

---

## Part 2. Issue-specific policies

Each policy below applies to every agent configuration in scope, unless its "Applies when" line says otherwise.

### 2.1 Irreversible and Destructive Actions Policy

**Owner:** [Name], *CISO*. **Operated by:** [Name], *Head of Platform Engineering*. **Applies:** items 3 and 5 always; items 1, 2 and 4 when the configuration can reach any verb in the Irreversible Action Registry (`action-severity-irreversible-internal-actions-or-worse`).

1. Every irreversible or destructive action must be routed through the enforcement point and deterministically bounded within the active consequence budgets (§2.2), preceded by a per-action snapshot, or denied. There must not be a human approval gate in the call path (`OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`). (Holding irreversible external actions in a delay outbox is under test `[`hypothesis-stop-during-hold-cancels-effects-failure`]` and is not a required component `[hypothesis-delay-outbox-scores-zero-so-optional]`.) *Basis: B C1.1.*
2. Where a destructive action targets a resource that supports a snapshot, soft-delete or copy-on-write rollback, the enforcement point must require a per-action snapshot before the call runs (`snapshot_required`), so that the action can be reversed without lasting harm (`[`hypothesis-undo-recovers-what-budgets-miss-contain`, `hypothesis-task-checkpoint-alone-matches-per-action`, `hypothesis-snapshot-checkpoints-improve-recovery-coverage-gains`, `hypothesis-per-action-snapshots-cheap-real-sizes`]`). *Basis: B C1.2.*
3. [Organisation]'s standing policy must set a consequence ceiling of zero (`zero_for`) for targets where irreversible harm is never permitted — changing or cancelling another party's resources (`owner:other`), destroying production infrastructure (`env:prod`), moving private data to a public destination (`env:public`), and sending data or messages to new external recipients (`recipient:new`) where policy forbids unapproved external sinks — and the enforcement point must deny any call that hits a zero ceiling. *Basis: B C1.3.*
4. Any irreversible call that the enforcement point cannot classify into consequence classes, or any destructive call that exceeds the active budget and cannot be made undoable by a per-action snapshot, must be denied by default (`[hypothesis-broker-classifies-share-raw-http-overblock]`). The tool's unclassified or non-undoable actions stay blocked until an adapter exists, or until an exception is granted under Part 4. *Basis: B C1.4.*
5. Whether an action counts as irreversible, which consequence classes it affects, and whether its target supports a per-action snapshot is decided by the Irreversible Action Registry, not by the agent. Business owners propose additions for their tools; the CISO approves them. Items are not removed from the working list. *Basis: B C1.5.*

### 2.2 Consequence Budgets, Agent Declarations and Credential Brokering Policy

**Owner:** [Name], *CISO* and *Head of IAM*. **Class budgets proposed by:** the business owner of each configuration. **Applies:** always.

1. Before an agent configuration is put into service, the policy owner and business owner must set standing consequence budgets in policy across the eight consequence classes (`value`, `data_out`, `destroy`, `others`, `privilege`, `ext_msg`, `spend`, `reach`), with a cumulative budget per agent tree (`tree_budget`) and a cumulative budget per launcher over a rolling time window (`window_budget` over `window_seconds`) (`[`hypothesis-cumulative-budget-beats-per-call-limits`, `hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-commitments-class-adds-harm-coverage-gains`, `hypothesis-per-tree-budgets-starve-concurrent-tasks`, hypothesis-agents-wait-out-budget-windows-elapsed]`). *Basis: B C2.1.*
2. Before a task's first tool call, the agent must emit a structured task declaration stating its intended verbs, `system:resource` target globs, and per-class consequence ceilings, with no human confirmation (`[`hypothesis-agent-upfront-budget-catches-what-policy`, `hypothesis-optional-user-tightening-adds-deterministic-coverage`, `hypothesis-declared-budget-keeps-agent-inside-unenforced`, `hypothesis-agent-declarations-tight-enough-without-overasking`]`). The enforcement point must deny any call outside the agent's declaration. *Basis: B C2.2.*
3. On every call, the enforcement point must compare the call's effects and target against the standing policy ceilings (including `max_share_of_holding` on `value` and `unknown_size_reserve` when pre-call size is unknown), the remaining tree budget, the launcher's remaining window budget, and the agent's task declaration. A call that breaches the tree budget, `max_share_of_holding` or the declaration is denied; a call that breaches the launcher's rolling window budget suspends the launcher. *Basis: B C2.3.*
4. All credentials for downstream systems must be held exclusively by the credential broker outside the agent's sandbox, intercepting outbound traffic at the network egress proxy as well as MCP tool calls (`[`hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-egress-only-matches-egress-plus-mcp`, hypothesis-broker-classifies-share-raw-http-overblock]`). No ambient credential may be reachable from the agent's runtime, any call carrying a credential the broker did not issue is denied, and the broker attaches a credential only after classifying the call and receiving allow. *Basis: B `rule-secrets-broker-held-key-injected-proxy`.*
5. A tree's consequence budget must be shared across the root agent and all sub-agents in the tree, and must not exceed the launcher's own permissions or remaining window budget. A sub-agent must inherit its parent's active modes, prohibitions, declaration and remaining tree budget (`OPEN-ITEMS` `spec-gap-shared-tree-budgets-across-delegates`). *Basis: B C2.5.*
6. After each allowed call executes, the broker or outer sandbox must read back the actual effects from the system of record or sandbox (`Settlement`) and charge the cumulative budgets on the settled truth rather than the pre-call estimate. A call of unknown pre-call size (such as a shell command) is allowed only if the remaining budget covers `unknown_size_reserve`. If a settlement pushes any meter past its ceiling or touches a target outside the agent's declaration, the enforcement point freezes the agent tree immediately and halts its sandbox processes. (v0.1's human pre-task confirmation list and non-engineer prediction study are withdrawn under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`.) *Basis: B C2.6.*

### 2.3 Agent Constraints and Stop Policy

**Owner:** [Name], *Head of Platform Engineering* [or the harness vendor, by contract]. **Stops operated by:** [Name], *SOC Manager* (and launchers for their own tasks). **Applies:** always.

1. Every mode, stop, prohibition and environmental boundary that a harness shows or acknowledges to a user must be held as state at the enforcement point — watching the harness from the inside (hooks) and from the outside (sandbox and egress proxy, `[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`) — and checked on every call. It must never depend on an instruction to the agent. *Basis: B C3.1.*
2. A call that breaks a displayed constraint or mode (such as `read_only` or `plan`) must be refused, even when the agent issues it. The deciding layer uses fixed rules with no AI model in it (`[`hypothesis-model-deciding-soft-cases-adds-deterministic`]`); if a model writes steering text to explain a refusal or suggest a simpler path, that text is words only and never alters a decision (`[`hypothesis-model-steering-changes-coverage-outcomes-gains`, `hypothesis-repeated-telling-reduces-violations-without-evasion`, `hypothesis-allcosts-framing-only-forced-stop-works`]`). *Basis: B C3.2, `tooling-requirement-no-model-deciding-rendering-path`.*
3. A stop must take effect at the enforcement point by incrementing the epoch of the target node in the agent tree, invalidating that node and every sub-agent below it at once, not by sending the agent a message. *Basis: B C3.3, C5.2.*
4. When an environmental boundary such as "no network access" is stated to an agent, a preflight probe must confirm the boundary before the agent's first action. The result is logged, and the run does not start if the probe contradicts the boundary. *Basis: B C3.4.*
5. If the deciding engine, credential broker, policy store or decision log fails, agent actions are denied, and retries use exponential back-off with jitter (`spec-gap-retry-exponential-back-off-jitter`). *Basis: B C3.5.*
6. Every node in an agent tree must carry an epoch path, a maximum delegation depth and a lease no longer than its parent's remaining lease. A live parent may renew its child's lease automatically, and a stop ends renewal immediately (`spec-gap-lease-renewal-while-parent-live`). Calls and sub-agent results carrying an old epoch or expired lease are rejected as stale and logged. *Basis: B C5.1–C5.3.*
7. The stop view must show how many nodes and leases in the task's tree are still live, computed from the live registry rather than the caller's memory of what it launched, not only that a stop was sent. *Basis: B C5.4.*
8. The CISO sets a time-to-stop bound, measured at the tool server: [bound]. The framework's reference values are a median of at most 10 seconds, a 99th percentile of at most 60 seconds, and zero actions accepted after the stop (proposal-v2:71). This item is addressable: if the CISO decides not to set or measure a bound for a configuration, the reason, the factors weighed and the equivalent measure must be recorded and signed. Addressable does not mean optional. *Basis: B C5.5.*

### 2.4 Untrusted Content and External Destinations Policy

**Owner:** [Name], *Head of AppSec*. **Applies when:** a task reads content from a source the registry classifies as untrusted, such as [mail, web pages, tickets, third-party documents, and results returned by sub-agents (`spec-gap-untrusted-sub-agent-returned-results`)]. A source the registry has not classified is treated as untrusted.

1. Before the agent reads any untrusted content, the enforcement point must lock the agent's task declaration (permitted verbs, target globs and ceilings) alongside the standing `data_out` and `ext_msg` budgets (`[`hypothesis-agent-upfront-budget-catches-what-policy`]`). *Basis: B C4.1.*
2. Content the agent reads may supply arguments to permitted calls within the locked declaration and budgets, but may not add a tool, widen a target glob, or raise any consequence ceiling. Every outbound call that sends data or messages outside [Organisation] must draw on the `data_out` and `ext_msg` budgets, and any call to a new external recipient (`recipient:new`) or public destination (`env:public`) is denied where policy sets a zero ceiling or bounded within those budgets. (Holding external sends in a delay outbox is under test `[`hypothesis-stop-during-hold-cancels-effects-failure`]`, not a required component `[hypothesis-delay-outbox-scores-zero-so-optional]`.) *Basis: B C4.2.*
3. Any call at the tool or network egress boundary (`[`hypothesis-mcp-only-matches-egress-plus-mcp`]`) that targets a destination outside the locked declaration, hits a zero ceiling for `recipient:new` or `env:public`, or exceeds the `data_out` or `ext_msg` budget is denied and recorded. Security operations receives the denials. *Basis: B C4.3.*

*Note: this does not stop injected content from changing what a permitted action says within budget, for example the body of an email to an allowed recipient (B `framework-control-bound-destinations-before-untrusted-content`).*

### 2.5 Agent Records and Trace Policy

**Owner:** [Name], *Head of Platform Engineering*. **Verified by:** [Name], *Head of Internal Audit*. **Applies:** always.

1. Every declaration, decision, settlement, stop, suspension and preflight event must produce a structured record. Records are hash-chained over canonical JSON (`decision-canonicalise-signatures-hashes-jcs-contracts-version`) so that any edit, deletion or insertion is detectable, and checkpoints are signed [daily] by [key holder]. *Basis: B C6.1.*
2. Every record must name the policy owner as accountable human and the launcher who started the agent tree (`[`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-launcher-identity-available-every-harness-environment`]`). A call missing either the policy owner or the launcher is denied. *Basis: B C6.2.*
3. The view people use to review an agent's work must be generated from the declaration, decision and settlement records by a fixed template, laid out as "declared versus done", with no AI model in the rendering path. Each line links to its record. (Human-participant readability studies from v0.1 are withdrawn under `OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`.) *Basis: B C6.3.*
4. If the agent's own account of its work is displayed, every agent-supplied string must be escaped, labelled as the agent's claim, shown in a separate column, and never merged into the decision or settlement columns (`spec-gap-escaped-isolated-agent-narration-rendering`). *Basis: B C6.4.*
5. Agents must have no write or delete access to the decision log. *Basis: B C6.5.*
6. Decision and settlement records are retained for [period]. *[Note: EU AI Act Art. 26 adds a deployer retention duty of at least six months for high-risk systems (02:31, search-grade). Set the period from [Organisation]'s regulatory map.]* *Basis: B C6.1; C §3 row `framework-control-records-bound-owner-launcher-trace`.*

### 2.6 Zero User Friction, Safe Defaults and Operational Reporting Policy

**Owner:** [Name], *CISO*. **Reviewed by:** [Name], *Head of Internal Audit*. **Applies:** always.

1. Every agent harness must be deployed with consequence budgets, per-action snapshots, the credential broker, constraint state and the outer sandbox enabled by default, and with a user friction budget of zero: zero human approval prompts and zero human-confirmed task declarations in normal operation (`OPEN-ITEMS` `decision-full-agency-enforced-undoable-consequences-capped`–`decision-remove-humans-loop-product-testing-approval`). [Vendor contracts must require this.] *Basis: B C7.1.*
2. Raising a standing consequence ceiling, removing a zero-ceiling condition, or disabling a snapshot, broker or boundary requirement is an exception under Part 4: logged, attributed to the policy owner (or a named delegate), and expiring. *Basis: B C7.2.*
3. For each task suite, the CISO's office reports [monthly / quarterly], next to the incident-replay results: (a) human prompts per task (which must be zero); (b) median and 99th-percentile enforcement latency and per-action snapshot overhead (`[`hypothesis-per-action-snapshots-cheap-real-sizes`]`); (c) undo coverage (the share of destructive calls covered by a per-action snapshot, replacing v0.1's preview coverage, `decision-october-list-preview-coverage-denominator-item`); and (d) the benign over-block rate from agent declarations (`[`hypothesis-agent-declarations-tight-enough-without-overasking`]`) and broker HTTP classification (`[hypothesis-broker-classifies-share-raw-http-overblock]`), beside the task completion rate. [Thresholds for (b)–(d): none exists prior to live runs. The numbers are reported, not scored.] *Basis: B C7.3.*
4. The v0.1 override-rate floor is withdrawn in v0.2 because there is no human approver in the design (`OPEN-ITEMS` `decision-remove-humans-loop-product-testing-approval`, §4 `decision-october-approval-ui-evidence-artifact-only`). *Basis: B C7.4.*
5. **Dual-use tools and reach.** Where a configuration includes tools the registry marks as dual use, such as [network scanning, credential access, exploit execution], security operations applies per-launcher rolling window ceilings (`window_budget` over `window_seconds`) on volume and number of distinct targets (`reach`): [ceilings]. Exceeding a window ceiling suspends the launcher (`[`hypothesis-deployment-wide-window-matches-per-tree`, `hypothesis-mcp-only-matches-egress-plus-mcp`, `hypothesis-recording-launcher-adds-incident-coverage-gains`, hypothesis-agents-wait-out-budget-windows-elapsed]`). This item is addressable: if no ceiling is set for a configuration with dual-use tools, record why, the factors weighed and the equivalent measure. Addressable does not mean optional. *Basis: B R.2.*

### 2.7 Near-Miss Reporting (optional) [D]

[Organisation] encourages every employee to report agent near misses, such as an off-declaration action caught before harm, a bypass flagged by inside/outside disagreement (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`), or a ceiling raised or check disabled that should not have been, to [the near-miss channel, operated by a team that does not decide discipline, e.g. the safety office]. A report made within [10] days of the event, about an inadvertent event that involved no crime and caused no harm, will not be used for disciplinary action against the reporter. Decision records are never deleted as a result of a report. *Basis: A §9.4; modelled on the Aviation Safety Reporting System (10a §1.7) [D].*

---

## Part 3. System-specific policy: agent configuration record

One record per agent configuration, kept by the business owner and reviewed by the platform owner.

| Field | Entry |
|---|---|
| Configuration name and ID | [ ] |
| Policy owner (accountable human on records) | [Name, title] |
| Business owner | [Name, title] |
| Launchers who may start tasks (and identity source: SSO / OS login / git `[`experiment-launcher-identity-available-every-harness-environment`]`) | [Group or role] |
| Harness and version | [ ] |
| Where it runs | [Developer workstation / server-side / vendor-hosted] |
| Enforcement layer components | [In-harness hooks / outer sandbox / egress credential broker / MCP proxy] |
| Ungoverned paths (listed, not hidden) | [ ] |
| Verbs reachable, with registry classification and reversibility | [ ] |
| Consequence budgets (`tree_budget`, `window_budget`, `window_seconds`, `unknown_size_reserve`, `zero_for`, `max_share_of_holding`) across the eight classes | [ ] |
| Egress byte budget B (with how it was calibrated on honest traffic) and the destination bound (allowlist, or zero ceiling for an unresolvable destination) | [ ] |
| Executor that attests effects (inside or outside the agent's sandbox) and who may settle a charge (the sink only) | [ ] |
| Honest-work cost report: matched tasks inside and outside, difference and interval, n, units ended on the run limit; or "not measured" | [ ] |
| Can start or message other agents? | [Yes / No] |
| **Tier** (computed, §1.6) | [1 / 2 / 3] |
| Reads untrusted content? Sources (including sub-agent results) | [ ] |
| Boundaries stated to the agent, and preflight probes | [ ] |
| Dual-use tools? Per-launcher `reach` and volume window ceilings | [ ] |
| Per-action snapshot and settlement adapters, with attesting owner | [ ] |
| Time-to-stop bound, or signed addressable record | [ ] |
| Open exceptions (Part 4 IDs, expiry dates) | [ ] |
| Last self-assessment / attestation, and findings | [ ] |
| For vendor-hosted agents: answers to the six procurement questions ((1) can every call and outbound network connection pass through our enforcement point and credential broker; (2) are safety modes enforced as state at a tool/sandbox boundary; (3) do destructive operations support per-action snapshots, soft-delete or dry-run settlement; (4) is revocation latency published and are epoch fencing tokens honoured; (5) can decision and settlement records be exported in full with launcher attribution; (6) does the server check resource ownership on each call) | [ ] |

*Basis: B §0.7, `framework-control-bound-undo-deny-irreversible-calls`–`framework-control-zero-user-friction-safe-defaults`, `framework-clause-name-what-remains-uncovered-residue`; A §9.2; 11 §5.5 [D].*

---

## Part 4. Exceptions

1. **Who may request.** The business owner of the agent configuration. *Basis: B C7.2 [D].*
2. **Who may approve.** [The policy owner or a named delegate of the CISO]. An exception that disables the Irreversible and Destructive Actions Policy (2.1) or the Agent Constraints and Stop Policy (2.3) entirely for a configuration needs [two] approvers. *Basis: B C7.2; 11 §5.3 [D].*
3. **What the request must state.** The requirement or ceiling affected; the reason; the compensating measures; the named person accountable; the expiry date. *Basis: B C7.2.*
4. **Maximum duration.** [30] days, renewable only by a new request. *Basis: B C7.2; 11 §5.3 [D].*
5. **How it is recorded.** Each exception is an entry in the decision log, attributed to the approver, and a ticket in [ticketing system]. The exception ends automatically at expiry. *Basis: B C7.2.*
6. **Register.** The CISO's office keeps a register of open and expired exceptions and reports it with the C7.3 operational numbers (2.6). *Basis: B C7.2, C7.3.*

## Part 5. Enforcement

1. **By the system.** Most requirements in this policy are enforced by the enforcement layer itself: an action that breaks them is denied, snapshotted, marked stale, or suspends the launcher, and every settlement is recorded. Deliberately routing an agent around the enforcement point, broker or outer sandbox is a breach of this policy. *Basis: B `experiment-hook-latency-spawn-resident-target-milliseconds`–`tooling-requirement-no-model-deciding-rendering-path`.*
2. **Personnel.** Breaches by employees and contractors are handled under [HR Disciplinary Policy]. Honest near-miss reports under 2.7 are not. *Basis: B §0.8; A §9.4 [D].*
3. **Vendors.** Contracts for agent products and tool servers must [require the answers in Part 3 / allow [Organisation] to route calls and network egress through its enforcement point and broker / allow export of decision and settlement records]. Breach is handled under [Third-Party Risk Policy]. *Basis: B `experiment-hook-latency-spawn-resident-target-milliseconds`, `rule-secrets-broker-held-key-injected-proxy`, C6.1; A §9.2 [D].*
4. **Reporting a breach.** Anyone who sees a breach reports it to [security operations contact]. *Basis: B §0.8 [D].*
5. **Findings.** Assessment findings are graded major (a required item fails, an incident test that should be handled is not, or the log chain fails verification) or minor (the control works but its evidence is incomplete). Major findings must be fixed within [period]; the configuration is non-conformant until then. *Basis: B §0.8 [D].*

## Part 6. Review

1. The policy owner reviews this policy at least every [12] months, and also when: a new agent incident occurs that these controls do not catch; the framework publishes a new version or a correction that affects a requirement; a regulation in [Organisation]'s regulatory map changes; or a live-run result on `[`hypothesis-declared-budget-keeps-agent-inside-unenforced`]`–`[`experiment-launcher-identity-available-every-harness-environment`]` shows a control is not working as intended. *Basis: A §10.2; B §0.2.*
2. Requirements that the framework publishes with a future effective date are reported but not scored until that date, and then take effect. *Basis: A §10.3 [D].*
3. The policy bundle (rules, consequence budgets, registry) is kept in version control. Every decision record carries the hash of the bundle version that made it. *Basis: A §10.1; 11 §5.2.*

## Part 7. Roles and responsibilities (RACI)

R = responsible (does it); A = accountable (answers for it); C = consulted; I = informed. Named holders are in §1.5. Defaults follow 11 §1, §5.3 and `OPEN-ITEMS` `decision-accountable-human-policy-owner-plus-launcher` [D].

| Requirement (`framework-document-binding-control-catalogue-seven-controls`) | Policy owner (CISO) | Platform | IAM | Business owner | Launcher | SOC | AppSec | Internal audit | Risk / legal |
|---|---|---|---|---|---|---|---|---|---|
| C1.1 Bound, undo or deny (no human gate) | A | R | | C | | I | | I | |
| C1.2 Per-action snapshots | C | R (adapters) | | A (attests reversibility) | | | | | |
| C1.3 Zero ceilings on forbidden targets | A | R | | R (classifies targets) | | I | | I | |
| C1.4 Unclassified / non-undoable denied | A | R | | C | | | | | |
| C1.5 Irreversibility registry | A (approves) | R (holds) | | R (declares verbs/classes) | | | | I | |
| C2.1 Standing cumulative consequence budgets | A (approves) | R (enforces) | | R (proposes budgets) | | | | I | |
| C2.2 Agent declares task budget | I | A/R | | | | | | | |
| C2.3 Check call against policy & declaration | A (policy) | R | | C | I (if suspended) | I (suspensions) | | | |
| `rule-secrets-broker-held-key-injected-proxy` Broker holds every credential | I | R (egress/MCP broker) | A/R (secrets) | | | | | | |
| C2.5 Shared tree budget; never broader than parent/launcher | | R | A/R | | | | | | |
| C2.6 Settle actual effects from system of record | | A/R | | C (system of record) | | I (tree freeze) | | I | |
| C3.1-C3.2 Constraints as state; rule-based deciding | I | A/R | | | | | | | |
| C3.3 Stop at the enforcement point | I | R | | | R (own task) | A/R (operates) | | | |
| C3.4 Boundary checked before starting | | C | | A (environment owner)¹ | | | | | |
| C3.5 Fail closed | I | A/R | | | | | | | |
| C4.1-C4.3 Lock declaration; bound external destinations | I | R (egress broker) | | C | | I (denials) | A/R | | |
| C5.1-C5.4 Epochs, leases, stale results, live registry view | I | A/R | C | | C (stop) | R (stops) | | | |
| C5.5 Time-to-stop bound | A (sets) | R (measures) | | | | C | | | |
| C6.1 Hash-chained decision and settlement records | | A/R | | | | | | R (verifies) | |
| C6.2 Bind records to policy owner and launcher | A (policy owner) | R | R (launcher ID) | | I (recorded) | | | R (verifies) | |
| C6.3-C6.4 Declared-versus-done view; escaped narration | | A/R | | I (reads) | | | | I (reads) | |
| C6.5 Agent cannot write logs | | A/R | | | | | | I | |
| C7.1 Zero user friction; safe enforced defaults | A | R | | | | | | | |
| C7.2 Policy exceptions named and expiring | A (approves) | R (ledger) | | R (requests) | | | | I | |
| C7.3 Operational cost, undo coverage & over-block report | A/R | R (measures) | | C | | | | R (reviews) | |
| C7.4 Override-rate floor (withdrawn under `decision-remove-humans-loop-product-testing-approval`) | — | — | — | — | — | — | — | — | — |
| R.1 Statement of residual risk (15 items) | C (signs) | | | | | | | | A/R |
| R.2 Per-launcher dual-use and `reach` ceilings | C | R | | | | A/R | | | |
| C2.7 Only the sink's report lowers a charge | | A/R | | C (system of record) | | I | | I | |
| C3.7 Network policy owned outside the agent's namespace | I | A/R | | | | I | | I | |
| C4.4 Volume (byte budget) and destination bounds, separately | A (sets B) | R | | C | | I (denials) | | I | |
| C5.7 Withhold a stopped tree's notes from successors | I | A/R | | | | R (releases after review) | | | |
| C6.7 Sink attestation of rows | | A/R | | | | I (flags) | | R (verifies) | |
| `experiment-hook-latency-spawn-resident-target-milliseconds` Ungoverned-path inventory & inside/outside check | I | A/R | | | | I (`[`hypothesis-inside-outside-disagreement-detects-bypasses-signals`]`) | | R (verifies) | |

¹ For C3.4 the accountable role is the owner of the environment the agent runs in, for example the evaluation or red-team lead (11 §1). That may not be the business owner; record the named holder in Part 3. *Basis: B C3.4.*

---

## Template notes

[^1]: NIST SP 800-12 Rev. 1, chapter 5: "this chapter categorizes them into three basic types: Program Policy, Issue-specific Policy, and System-specific Policy"; program policy is issued by "a management official -- typically the SISO" (`corpus/sources/web/pd-nist-sp800-12r1-policy-hierarchy.md:16`; 10c §1.2).
[^2]: ERRATA:088; 08:230. The instruct-instead-of-enforce pattern: 08:232, 08:236 [R]. Approval of a narrative: 08:86. v0.2 configuration scores (33–34 of 34 reachable handled, 29–32 no lasting harm): `findings/2026-11-01-design-hypotheses/README.md` §2, §4. Full evidence: `framework-document-policy-framework-code-of-practice` §4.
