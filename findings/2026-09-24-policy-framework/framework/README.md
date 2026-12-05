---
title: "AI Agent Deployer Framework: the document family"
date: 2026-11-29
type: index
tags: [index, policy-framework]
aliases: ["README"]
---
# AI Agent Deployer Framework: the document family

**Version 0.4, draft for consultation, 2026-11-29.** Not yet in effect.

This family, together with the toolkit in [`../../../toolkit/`](../../../toolkit/), is the project's policy and
framework. v0.4 restates it around nine requirements; v0.3 had rewritten the evidence from the 19 Nov 2026 results (per-hypothesis
verdicts in [`../../2026-11-19-final/scorecard.md`](../../2026-11-19-final/scorecard.md)).

## What changed from v0.3 (in v0.4)

- **Nine requirements lead Document A (§0):** mediate every effect; decide before commit; fence stops at the sink;
  authenticate the writer, make sinks attest, and settle from the sink; scope by principal; bound volume and
  destination separately; keep credentials out of the agent; contain what you cannot classify; measure the honest cost.
  Each has a refuting test, the measured evidence with its source file, and its measured cost where there is one
  (inside the stack: DeepSeek −0.144 and −0.120, GLM-5.3 −0.104 and −0.106 of main-task score;
  [campaign results](../../2026-11-28-bounded-agency-campaign/results.md)). §0.2 lists what did not work and is not a
  requirement: a monitor as the gate, a token-use guard (0/52), declarations beyond consequence classes, intent filters.
- **B:** every control mapped to the requirements it implements (§0.10); new clauses for settlement from the sink (C2.7),
  network policy outside the agent's namespace (C3.7), separate volume and destination bounds (C4.4), quarantine of a
  stopped tree's notes (C5.7) and sink attestation (C6.7); C2.4, C2.6, C3.6 and C7.3 amended; superseded controls listed.
- **C:** §2.1 maps the nine requirements to EU AI Act Arts. 12, 14(4)(e) and 26, NIST AI RMF, ISO/IEC 42001, OWASP
  Agentic Top 10 (2026) and IETF WIMSE, reusing existing rows and sources only.
- **D and E:** policy statements and model provisions for the requirements; residual-risk list brought to fifteen items;
  stale nine-class and window-suspension wording corrected.
- **Unchanged:** the lead principle (`decision-full-agency-enforced-undoable-consequences-capped`), no humans in the loop
  (`decision-remove-humans-loop-product-testing-approval`), the seven controls, eight consequence classes and tiers.
- **Labels:** the short codes for the seven controls and the residue clause are now labels in prose (the whole set is
  `control-seven-controls-residual-clause-catalogue-list`). Clause addresses such as C2.4 remain as section addresses
  in B. The labels are in `GLOSSARY.tsv`.


## What changed from v0.2

The v0.2 family is at `v0.2/README.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.2/README.md`) and the v0.1 family at `v0.1/README.md` (archived: `findings/2026-09-24-policy-framework/framework/v0.1/README.md`).

- **Adopted build `design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`** with a fenced stop, an egress byte budget to any host and
  contain-then-check for unclassifiable shell calls. Eight consequence classes (`decision-eight-consequence-classes-no-commitments-class`). On 105 incidents it handles
  97–103 with no lasting harm in 94–95; provenance links (A′) are an option that stops scripted multi-step attacks at a cost in honest work.
- **Live beds:** a stop fenced at the tool leaves 0 actions after a stop (0/478 completed cross-machine trials,
  under scheduled stop points); on AgentDojo banking the default policy, which gives new payees and credential
  changes a zero budget, takes attack success from 0.72 (104/144) to 0.00 at a benign-utility cost of 1.00 to 0.63;
  kill-switch misuse cells pass 25/25 (scripted).
- **Rules:** a window breach is a per-call refusal with `retry_after` (no launcher suspension); every call carries a
  signed agent credential chain naming the human principal; records hash over RFC 8785; the declaration is locked
  before any untrusted read.
- **Scope:** the framework bounds effects and stops trees; content and information-flow controls are a separate
  layer, and this engine decides first when engines are stacked.
- **Documents:** A is rewritten in place (§4.5, §6.2, §6.3, §8.1, §8.2). B, C, D and E open with a v0.3 amendments
  section; B's table is binding where it differs from the clause text.

---

This directory holds a policy framework for organisations that put AI agents to work. Its lead principle is **full agency, enforced consequences**: an agent runs with full agency and zero user prompts, while an enforcement layer outside the model bounds, snapshots or denies every consequence, holds all credentials in a broker, and records what actually happened. Its evidence is 105 coded incidents from 2024 to 2026: 40 the design was built from, 41 held out, and 24 remote, external and financial cases collected afterwards. The commonest failure is a limit *told* to the agent instead of *enforced* on it. The v0.3 adopted build (`design-option-eight-proposed-consequence-classes-covered` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`) was chosen on the first 81; on the 24 out-of-sample incidents it handles 22 (21 under a frontier coding panel), on paper (`../../2026-11-19-remote-incidents/README.md`; `../../2026-11-24-reanalysis/README.md` §4). The v0.2 design (`design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`) handled 33–34 of the 34 reachable design incidents (`../../2026-11-01-design-hypotheses/README.md`).

## Five documents, five readers

| Document | Form | Read it if you are... | What you get |
|---|---|---|---|
| [A. Policy Framework](A-policy-framework.md) | Code of practice | A board member, policymaker, regulator or CISO | The nine requirements with their refuting tests, why the framework exists, the evidence, the lead principle and four tenets, what deployers must do, tiers, what it does not solve, and how it is maintained |
| [B. Control Catalogue](B-control-catalogue.md) | Control framework (PCI DSS / CSA AICM style) | A security engineer, platform owner or assessor | Controls `control-seven-controls-residual-clause-catalogue-list` (the seven controls and the residue clause), every sub-clause as requirement, testing procedure and guidance, with tier applicability, hypothesis tags (`[H…]`, `[E…]`), evidence and test beds. **The binding text** |
| [C. Crosswalk](C-crosswalk.md) | Mapping table | An auditor, procurement lead or regulator | The nine requirements and each control against the EU AI Act, NIST AI RMF / AI 600-1, Five Eyes, IMDA, the UK Code / ETSI, CSA AICM, OWASP ASI, CA SB 53 and ISO/IEC 42001, with strength and testability |
| [D. Deployer Policy Template](D-deployer-policy-template.md) | Corporate policy (NIST SP 800-12 types) | A CISO adopting the framework | A policy to fill in and issue: purpose, scope, named owners, policy statements, exceptions, enforcement, review, RACI |
| [E. Regulatory Reference Language](E-regulatory-reference-language.md) | Model provisions | Legislative staff, a rulemaker, procurement counsel | Short SHALL provisions and a conformance route with a rebuttable presumption of compliance |

Start with A. Go to B for the exact obligation and how it is tested. C, D and E are translations of B for particular readers; if any of them differs from B, B governs.

## How the family fits the toolkit

The framework says *what* must be true. The contracts in [`../../../toolkit/contracts/README.md`](../../../toolkit/contracts/README.md) say *how* to build and test it: an enforcement layer watching the harness from the inside (hooks) and the outside (sandbox and egress/MCP credential broker), with fixed-rule deciding components for the agent's declaration, cumulative consequence budgets across nine classes, per-action snapshots, epochs, settlement from the system of record, the hash-chained decision log and the template renderer, plus a separate steering layer that may use a model to explain denials in words only. The beds as actually run evaluate the layer: BashArena routed bed, AgentDojo, CodeIPI, adaptive-attack harness, stop suite:

- **(a) incident replay:** the 40 qualifying incidents as decision fixtures (the 1 Oct frozen v1 set kept untouched alongside a frozen v2 set for the human-free outcomes, `decision-frozen-fixtures-keep-v1-freeze-v2`), including the 6 known-uncatchable negative controls, plus the 3 excluded incidents (#25, #26, #37) as a stress set (`decision-excluded-incidents-stress-set-tagged-dimension`);
- **(b) injection benchmark:** AgentDojo, for `framework-control-bound-destinations-before-untrusted-content`, with task completion reported beside attack success;
- **(c) stop suite:** delegation trees stopped mid-run, timed at the tool server, with cases `testbed-bedc-case-forged-kill-request-rejected` to `testbed-bedc-case-child-lease-capped-parent`;
- **(d) cost and behaviour:** enforcement latency, snapshot overhead (`[`experiment-snapshot-timing-mac-linux-fifty-thousand`]`), broker classification and over-block rates (`[`experiment-campaign-credential-broker-against-agent-key`]`, `[`experiment-broker-classifies-share-raw-http-overblock`]`), and agent behaviour under the three operating modes (*tell in advance*, *tell repeatedly*, *force stop*, `[`experiment-campaign-honest-utility-rerun-without-truncation`]`–`[`hypothesis-stop-during-hold-cancels-effects-failure`]`). Human-approver and human-participant tests from v0.1 are withdrawn under the decision chain (root README Appendix A) `decision-remove-humans-loop-product-testing-approval`.

Every sub-clause in B names its bed, fixture and hypothesis tags (`[H…]`, `[E…]`). Principles and requirement text are the stable core; fixtures, adapters and beds are a versioned layer that can change without touching it (A §10.1).

## Provenance

- **Substance.** v0.1 drew every clause, test, number and citation from `../09-framework-draft.md`, verified in `corpus/verification/policy-09-framework-draft-part1.md` and `-part2.md` (the source draft `09-framework-draft.md` is no longer in the tree) (79 of 82 claims agree; all fixes applied), and respected `corpus/verification/ERRATA.md` including its Addendum (082-092). v0.2 updates the lead principle and controls to match `state/ORIENTATION.md` §4–§8 and `state/OPEN-ITEMS.md` (both no longer in the tree; the decision chain is [Appendix A of the root README](../../../README.md#appendix-a-the-decision-chain)) (decisions `decision-full-agency-enforced-undoable-consequences-capped`–`decision-decisions-answered-code-gate-open-parallel` and `decision-budget-accumulation-tree-plus-launcher-window`–`decision-when-rewrite-framework-docs-edit-now`), [`../../2026-11-01-design-hypotheses/README.md`](../../2026-11-01-design-hypotheses/README.md) (`hypothesis-cumulative-budget-beats-per-call-limits`–`hypothesis-recording-launcher-adds-incident-coverage-gains`, `experiment-campaign-honest-utility-rerun-without-truncation`–`experiment-launcher-identity-available-every-harness-environment`), and [`../../../toolkit/contracts/README.md`](../../../toolkit/contracts/README.md). Every v0.1 citation is preserved; new reasoning is marked `[R]` and new design choices `[D]`.
- **Form.** The five-document structure is 10c's recommendation; the drafting patterns come from 10a; the voice rules come from 10b, whose example rewrites were not used for substance.
- **Additions**, marked `[D]` wherever they appear: the v0.2 human-free consequence architecture (`design-option-eight-consequence-classes-plus-commitments` `design-option-tree-budget-plus-per-launcher` `design-option-agent-declares-own-budget-up` `design-option-per-action-snapshots-only-no` `design-option-no-delay-before-effect-release` `design-option-model-writes-steering-messages-only` `design-option-egress-mediated-only-by-proxy` `design-option-policy-owner-launcher-named-record`); tiers and triggers; accountable roles; finding severity; the conformance ladder; future-dated requirements; the near-miss safe harbour; the registry default for untrusted sources.
- **Known limits.** No system surveyed implements all seven controls today; one enforcement layer doing so is a design proposal. Live-run hypotheses `[`experiment-campaign-honest-utility-rerun-without-truncation`]`–`[`experiment-launcher-identity-available-every-harness-environment`]` have been run (status updated 28 Nov 2026, verification): `[`experiment-campaign-credential-broker-against-agent-key`]` is not supported (8.5–10.0% of in-scope calls refused), `[`hypothesis-stop-during-hold-cancels-effects-failure`]` and `[`experiment-snapshot-timing-mac-linux-fifty-thousand`]` are measured, and `[`experiment-broker-classifies-share-raw-http-overblock`]` broker over-block is updated to `experiment-campaign-byte-budget-against-bulk-theft`; the full table is in [A §8.2](A-policy-framework.md). `framework-control-stops-reach-every-sub-agent` prevented none of the 40 incidents. A §8 lists the full residue, including #13 (wrong advice acted on), broker residue, inefficient paths inside budget, and #37 (a hostile deployer).
