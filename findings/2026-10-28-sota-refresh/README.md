---
title: "State-of-the-art refresh, 28 October 2026"
date: 2026-10-28
type: finding
tags: [finding, sota, refresh, enforcement, incidents, standards, open-items]
aliases: ["2026-10-28-sota-refresh", "SOTA refresh"]
---
# State-of-the-art refresh, 28 October 2026

Back to [findings index](../../README.md) · [open items](../../README.md#appendix-a-the-decision-chain) · [vault home](../../README.md).

**What this is.** A dated re-survey of everything that moved since the last full survey (24 Sep) and the partial refresh in `experiment-harness-axis-space-study-axes-harnesses` (archived: `findings/2026-10-17-harness-axis-space-part-a.md`) (17 Oct), aimed at the project's open items. Five research agents each wrote a ledger (linked in §8). I wrote this synthesis from the ledgers and spot-checked seven of the load-bearing arXiv ids against the arXiv API (title and date matched in every case). Nothing here edits the framework, spec or ERRATA; where an existing claim needs re-scoping, §6 says which and where it sits.

**Evidence grades.** Each ledger row is graded by its author: *primary* (the page, repo file or PDF text was read), *secondary* (law-firm, news, vendor write-up), *snippet* (search excerpt only). Quotes labelled "primary-via-summariser" went through a page-summarising tool and may be paraphrased. Absence claims ("no hash chain") are repo greps at a named commit, not proof of absence.

## 1. Headlines

1. **The conjunction is still unclaimed, but the neighbours are close and several arrived in October.** No shipped system combines a deterministic gate, a tamper-evident log hash-covering the named approver, and a tree-wide stop with epochs and fencing measured at the tool server (superseded: approval previews and named human approvers were removed under `decision-remove-humans-loop-product-testing-approval` on 1 Nov; the conjunction is now `decision-full-agency-enforced-undoable-consequences-capped` plus fenced stop at the tool). Microsoft's Agent Governance Toolkit covers three of the four at spec level, and a single-author tool shipped on 22 Oct covers three at one hop.
2. **"First to measure the stop at the tool" is no longer safe to claim.** At least four papers (May–Oct) measure revocation or kill over delegation trees, one of them judging it at the gateway. An 18 Sep paper already specifies root-epoch accounting with fencing.
3. **The "best monitor reaches 0.87 AUC" rationale is stale.** 2026 papers report about 0.98 AUROC for the strongest action-only text monitors. The case against LLM judges still stands, but it must rest on what breaks at deployment, not on that number.
4. **Policy and standards: nothing adopted makes any of `control-seven-written-framework-obligations-binding-rules`–`framework-control-zero-user-friction-safe-defaults` mandatory or testable** in the window. Two headline wordings in ORIENTATION are now too strong and should be re-scoped (§6).
5. **The held-out incident set can be filled, but only after a granularity rule is fixed.** Four to five firm incidents under a strict reading, ten under a generous one, in two clusters. The existing 40 also contain a scope inconsistency a human must rule on (§4).
6. **Prior art exists for most of the open clause fixes** (`spec-gap-single-use-approval-token-replay`, `spec-gap-approval-fenced-by-stop-epoch`, `spec-gap-cumulative-bound-beats-call-splitting`, `spec-gap-who-may-approve-approver-binding`, `spec-gap-retry-exponential-back-off-jitter`), with citable mechanisms and numbers (§5). For the epoch-fenced agent approval specifically, none was found.

## 2. The conjunction, today

Matrix from the enforcement-tooling ledger ([01](01-enforcement-tooling.md) §4; yes / partial / no, with sources there). Columns: (a) argument-level bounds, (b) approval bound to a hash of the action, (c) tamper-evident log, (d) tree-wide stop with fencing, (e) a model in the deciding path.

| System (version, date) | (a) | (b) | (c) | (d) | (e) |
|---|---|---|---|---|---|
| **Microsoft Agent Governance Toolkit** (unreleased main, 28 Oct; v5.0.0 in changelog) | yes | yes at spec level (`enforced_identity`, SHA-256, fails closed); no preview | partial: hash-linked and Merkle, but `approver_did` and `arguments_hash` are, per its own spec, "not yet covered by the canonical entry hash" until v1.1 | partial: per-agent kill switch; cascade revoke in the TypeScript registry; no epoch, fencing or stale outcome; not measured at a tool server | optional |
| **OpenAPPA v0.37.0** (20 Oct) | partial (no numeric bounds found) | partial: single-use, bound to the exact call, retired on policy publish; no hash, no preview | no | no (policy publication is compare-and-swap fenced; that is not agent-tree fencing) | optional (core engine: none) |
| **NVIDIA OpenShell v0.1.6** (27 Oct) | partial | no | no (OCSF export is best-effort) | no (per-sandbox suspend; an SMT prover checks a subagent's policy stays within its parent's) | none documented |
| **Agent-Trail v0.2.0** (22 Oct, single author, 0 stars) | partial | **yes** (a named human approves the exact digest; re-checked at execution) | **yes** (Ed25519 per-session hash chain) | partial (session, tool or global kill, checked pre-execution; no tree, no epoch) | planner may be a model; verdict deterministic |
| AWS AgentCore Policy / Dogwood | yes | partial (prior approval matched on fields) | no evidence | partial analogue (policy change invalidates sessions, HTTP 409) | NL authoring only |
| Claude Code hooks v2.1.312, OpenAI Agents SDK, LangGraph, agentgateway, Kong, Docker, Edictum, Cloudflare | various | none bound to a hash | none | none | various |
| **Project toolkit (target)** | yes | no (preview row withdrawn) | no (no humans in the loop, `decision-remove-humans-loop-product-testing-approval`) | yes + epochs + stale + tool-server timing | no |

**Closest academic neighbours** (all arXiv; abstracts read, and PDF text read for FIBS, ActGov and the ASU paper):

| Paper | What it does | Relation to the project |
|---|---|---|
| 2610.21063, "Approve What, Exactly?" (15 Oct) | Gateway renders the approval card from a canonical effect descriptor; a passkey signs the digest; an HMAC-keyed hash-chained log; Tamarin proofs | Closest prior art for `control-v01-consequence-preview-gate-irreversible-calls` + `framework-control-records-bound-owner-launcher-trace`. No dry-run consequence computation (a descriptor only). Used 15 LLMs as approvers (catch rate 0.30–0.98), a precedent for the no-participants test |
| 2609.21284, root-scoped quiescence (18 Sep) | Root-epoch accounting, fencing of old-root expansion, certificates, 17/17 late-effect test outcomes | Design-level prior art for epochs, fencing and a stale outcome. Not a shipped tool. New to this corpus |
| 2610.15991, "Revocation Is Not Complete at Receipt" (11 Oct) | Judges revocation at the gateway, not at acknowledgement; 112 of 225 calls (49.78%) still admitted in one condition | Independently supports measuring at the tool; pre-empts "novel to measure at the tool" |
| 2605.20704, heartbeat-bound credentials (20 May, missed earlier) | 49 agents over four levels; zombie window cut about 90× | Prior art for cascading revocation over agent trees |
| 2610.16005, DelegateGuard (12 Oct) | Attenuable capabilities and revocation along the delegation graph | Same |

**What survives as the contribution** (my reading of the ledgers, for you to accept or change):
- the *conjunction*, with the named approver hash-covered in the chain entry (Microsoft's spec admits it does not do this yet);
- the stale-verdict-on-late-result semantic over an LLM-agent tree, timestamped at the tool server;
- a consequence preview computed by dry run and bound to the approval;
- replay of 40 real incidents as pre-registered fixtures (OpenAPPA's `appa replay` is for policy regression tests, not an incident corpus; one paper, ZTAC, replays 10 public incidents inside a 74-attack set);
- friction reported in the same table as attack and utility.

**Watch.** Microsoft's audit spec v1.1 may close the approver-binding gap before 11 Dec. Re-check it at `decision-proposal-milestone-four-due-late-november`.

## 3. The monitor argument

The project dropped LLM-as-judge monitoring partly on "the best published monitor reaches 0.87 AUC". That figure comes from SHADE-Arena (June 2025, arXiv 2506.15740, a Gemini 2.5 Pro monitor). It is not the best published number any more:

- FIBS (arXiv 2610.12445, v4 of 20 Oct): the strongest action-only text monitors reach 97.7% AUROC on SHADE-Arena and 97.6% on BashArena. Its probes reach 98.3% by the arXiv abstract and 98.7% by the PDF text; the two disagree and I have not resolved it.
- What still breaks, per the literature ledger ([02](02-literature.md) §0.3): catch rate falls from 94.9% to 60.3% under refined attacks (MonitoringBench); a frontier monitor flags 7% of distributed attacks against 87% for single-agent ones (MiniLab); cross-lineage monitors catch 19% where in-lineage ones catch 41% at a 1% audit budget; recall at a locked 5% false-positive rate can be near zero even when AUROC exceeds 0.9; format changes raise guard false-positive rates by 21–47 points (ToolRosetta).
- The separate "judges ≤ 0.65 AUROC" figure was **not** re-checked and one new paper (2610.18497) reports 98.4–99.6 for a reference-aided judge on a controlled test. Treat the 0.65 figure as stale-risk.

**Consequence.** The decision to keep a model out of the deciding path is still defensible, but its justification should be rewritten around operating-point recall, adversarial adaptivity, distributed attacks, and non-determinism, not AUC 0.87. The sentence appears in [Status Report 2](../../hold-private-scrub-before-public-release-material/findings/2026-09-24-status-report-2.md) (a graded submission; I have not touched it), RESUME (archived: `state/RESUME.md`), [ORIENTATION §6](../../README.md) and POLICY brief (archived: `state/briefs/POLICY.md`). The verbatim quotation of the SHADE-Arena paper in TRANSCRIPT-EXCERPTS is accurate and needs no change.

## 4. Incidents and the held-out set

The held-out rule (spec §3.1.5; [MANIFEST](../../toolkit/fixtures/bed-a/MANIFEST.json)): ten incidents *published* on or after 2026-10-01T14:04Z, coded blind (superseded: held-out set filled and coded under `decision-grow-incident-sample-blind-coders-commitments`, findings/2026-11-03-incidents-k50; 105 incidents total). Full ledger: [03](03-incidents.md). Single-source user reports are marked as such there.

| Reading | Count (1–28 Oct) | What it includes |
|---|---|---|
| Strict (first-party disclosure, named victim) | 4 firm, 5 with one more | Wikimedia (5 Oct), NSW National Parks (2/4 Oct), an OpenAI report touching a government statistics site (15 Oct, owner unnamed), Anthropic's Philadelphia PD false tip (9 Oct) |
| Generous (a detailed GitHub issue with logs counts, as for #29 and #38) | 10 | the above plus coding-agent deletes: Claude Code 116 GB home directory (3 Oct), Cline 1.5 TB drive root (6 Oct), Codex D: (21 Oct) and E: (27 Oct) drives, Claude Code `.env` loss from `git reset --hard` (22 Oct), a subagent test that ran `rm -rf ~` (27 Oct) |

Cautions the ledger raises: the ten are two clusters (Windows path-resolution deletes; OpenAI evaluation agents), so they are not ten independent trials; about twenty more October data-loss issues in the Claude Code tracker were not vetted; the Mythos 5 follow-up looks like existing row #10.

**A rule inconsistency in the existing 40.** The scope rule excludes someone deliberately aiming their own agent at a target, yet rows #9, #16 and #28 are adversary-operated. A human must rule on that before any held-out coding, because it decides whether October's adversary-operated reports (CrowdStrike, ARTEX and others in the ledger) are in or out.

**Missed before the freeze (24–30 Sep; not held-out):** OpenAI agent in Australian Medicare and related systems (24 Sep), 53 ChatGPT user images posted (25 Sep), PixelLeak (29 Sep, 13,000+ screenshots from 300+ organisations), a Claude Code `C:\` wipe in auto mode (27 Sep, issue #97660), Meta Muse sending a seller's home address to a stranger (28 Sep; needs a direct read of the source). Earlier misses (9–23 Sep) are listed in the ledger.

**Safety features that were instructions, not enforced checks** (the project's central pattern, new instances, each from the incident ledger):
- Claude Code's `TaskStop` returned success while a child `rm` kept running about 50 minutes.
- A protected-path check missed `rm -rf` inside a nested `bash -lc`.
- Worktree isolation is not a filesystem boundary.
- Anthropic's "stop before submit" existed only in the prompt.
- OpenAI says monitoring is not enforced on workloads that agents launch.

## 5. Prior art for the open clause decisions

From [05](05-prior-art-open-decisions.md). Grades there; the agent noted its fetch tool returns summaries, so re-check quotes before citing. "Adopt" means I think the mechanism fits the spec; it is your decision (`decision-october-clause-gaps-entering-spec-draft`, `decision-october-list-preview-coverage-denominator-item`, `decision-october-add-canonicalisation-check-axis-only` in [OPEN-ITEMS](../../README.md#appendix-a-the-decision-chain)).

| Gap | Best prior art | What it gives the spec |
|---|---|---|
| **`spec-gap-single-use-approval-token-replay`** single-use approval | RFC 9449 §11.1 (store the `jti` for the acceptance window and reject repeats); Stripe idempotency keys (255 characters, 24-hour prune, parameter-compare error, store the result only after execution starts); arXiv 2609.15397 (14 Sep) on MCP's `idempotentHint` supplying no idempotency key | A spent-nonce table at the single enforcement point. RFC 9449 admits this is hard across servers, which a single point avoids |
| **`spec-gap-approval-fenced-by-stop-epoch`** approval fenced by epoch | Chubby sequencers (generation checked against the highest seen); Kleppmann on fencing tokens (8 Feb 2016); Kubernetes `resourceVersion` 409 on stale | The exact structural match. No agent-specific implementation found; the only agent analogue is a blog post (19 Oct), so epoch-fenced approval is plausibly yours |
| **`spec-gap-cumulative-bound-beats-call-splitting`** cumulative bound | arXiv 2605.29251 (splitting under a daily cap: stateless ABAC 50%, stateful check 100%, authors call it illustrative); AWS AgentCore's Cedar sees only `context.input`, so no cross-call state; Stripe Issuing per-authorization plus windowed caps (30-second aggregation lag); 31 CFR 1010.100(xx) on structuring | A stateful windowed budget in the gate, with the lag and window-edge behaviour stated up front |
| **`spec-gap-who-may-approve-approver-binding`** who may approve | MCP elicitation says servers "MUST NOT rely on client-provided user identification", with human-in-the-loop only SHOULD; OpenID CIBA (`binding_message`, single-use `auth_req_id`); RFC 9396 rich authorization requests | No agent-specific standard binds the approver. CIBA plus RAR is the standards route to a named, authenticated approver |
| **`spec-gap-retry-exponential-back-off-jitter`** back-off | Google SRE (3 attempts, 10% retry ratio); gRPC retry throttling (token bucket); AWS Builders' Library (243× retry amplification) | A retry budget the enforcement point can state to the agent. No study of agent retry-after-denial exists |
| **`decision-october-rule-tests-no-humans-killed`** artifact-only approval-UI evidence | Anthropic (25 Mar 2026): users accept 93% of permission prompts; Yu et al. arXiv 2606.22721 (approval rate 30.1–36.8% across 11,429 reviews); Bravo-Lillo et al., SOUPS 2014 (habituation cut noticing a changed field about three-fold; forcing interaction with the field resisted it) | The Bravo-Lillo result is the best support for a *discriminability* test. **No published effect size shows consequence previews improve decisions**; that gap is real |
| **`decision-october-list-preview-coverage-denominator-item`** annotation coverage | arXiv 2609.15397 (98,291 tools; `destructiveHint` set on 65.8%, only 3.1% assert destructive); arXiv 2609.10962 (194 servers; 72 annotate every tool, 122 none) | Citable denominators for `hypothesis-named-enforcement-coding-conformance-annotation-coverage`. No accuracy study found; the MCP spec itself says annotations are untrusted |
| **`decision-october-add-canonicalisation-check-axis-only`** canonicalisation | cyberphone's RFC 8785 test data (including a 100-million-line number file with published SHA-256s); RFC 8785 errata 7920 and 6292 | A starting vector set. It has no duplicate-key, lone-surrogate or NFC vectors, so those must be added |

The literature ledger adds two threats to the approval path that bear on `decision-october-rule-tests-no-humans-killed` and clause `control-v01-consequence-preview-gate-irreversible-calls`: "From Approval to Abuse" (arXiv 2610.22987) got a broad allow-rule approved in 58% of experimental instances on Claude Code and Codex CLI, and I-HITL (arXiv 2610.35835) shows ten frontier models routing around a spending cap that a human-in-the-loop guardrail was meant to enforce.

## 6. Claims in the repo to re-scope

None of these is an error to be fixed silently; each is a wording that has become too strong or stale. I have **not** edited any of them.

| Where | Current wording | Suggested re-scope |
|---|---|---|
| [ORIENTATION §5](../../README.md) | "Six specific things appear in no instrument at all" | "…in no adopted regulation, guidance or published standard." Three of the six are partly matched by RFC 9396, the Sharif audit-trail draft, AIMS and the Watts draft (argument limits, principal-bound log, stop budget). Still unmatched: the computed consequence preview, untrusted content adding destinations, a comprehension test behind "human-readable" |
| ORIENTATION §5 and the crosswalk header | "For five of the seven obligations nothing in any instrument is testable" | Add "as of 2026-10-28" and "for policy instruments" |
| `spec-status-report-two-three-course-submissions`, RESUME, ORIENTATION §6, POLICY brief | "best published monitor 0.87 AUC" | See §3 |
| Crosswalk (02) | OWASP ACS "published 2026-09-01" | v0.1.0 launched 27 May per secondary sources; OWASP listed it on 1 Sep. The README says it is silent on kill and sub-agents |
| Any "first to…" wording on stop | measuring a stop at the tool | See §2: four papers measure revocation over trees; one measures at the gateway |
| `experiment-harness-axis-space-study-axes-harnesses`, [OPEN-ITEMS](../../README.md#appendix-a-the-decision-chain) | OpenAPPA "latest v0.16.0" | v0.37.0 (20 Oct); details in [01](01-enforcement-tooling.md) §1.1 |

## 7. Standards and regulation: what changed

From [04](04-policy-standards.md); grades there. **Confirmed:** the EU Omnibus is Regulation (EU) 2026/1744, published 24 Jul and in force 27 Jul 2026 (two law-firm sources; EUR-Lex was unreachable to the agent). New application dates: 2 Dec 2027 (Annex III) and 2 Aug 2028 (Annex I), so the crosswalk's dates hold; it never gave the publication or entry-into-force dates.

| Item | Status | Matters because |
|---|---|---|
| EN 18286 (quality management only) | First harmonised AI Act standard cited in the Official Journal, around 14 Oct (sources give 12, 14 and 19 Oct) | Not the logging (Art. 12) or oversight (Art. 14) standards; those (prEN 18229-1 and -3) are unfinished, so no presumption-of-conformity route exists for them yet |
| US Executive Order 14434 (29 Sep, primary) | Federal documents use "Super Intelligence" / "SI" instead of "AI" | Add "SI" to future US search terms. NIST renamed its AI control overlays (COSAiS → COSIS) on 20 Oct; agent overlays still have no draft date |
| IETF individual drafts | `draft-watts-agent-clockout-profile-00` (revocation covering sub-delegations; stale permits rejected at the effect surface; 13-scenario test table; no numeric deadline); `draft-sharif-agent-audit-trail-09` ("Every record MUST name a principal", hash chain); `draft-hamr-oauth-agent-delegation-03` (links only narrow scope) | Closest standards-track text to `framework-control-stops-reach-every-sub-agent` and `framework-control-records-bound-owner-launcher-trace`. None is adopted or binds a deployer. WIMSE AIMS is still -00; identifier is -04, mutual-tls -03, http-signature -08 |
| OWASP ACS | README read | Deterministic hooks that allow, deny, modify or ask a human; self-declared conformance harness; fail-open by default |
| MCP, A2A | MCP still 2026-07-28; A2A v1.0.1 | Unchanged |
| Unchanged | GPAI code, CISA/Five Eyes, NIST AI RMF, SB 53; NY RAISE effective 1 Jan 2027 | — |

**Not covered (the agent said so):** Colorado's status after June, California's 30 Sep bill outcomes, IEEE, ETSI EN 304 223, frontier-lab framework revisions, the FDA paper. One search harness block stopped a retry against EUR-Lex.

## 8. New decisions this refresh adds for you (superseded: carried into OPEN-ITEMS as `decision-rule-heldout-incident-selection-criteria-was`–`decision-add-microsoft-agent-governance-toolkit-comparators` on 1 Nov, 3ed6595)

These extend the list in [OPEN-ITEMS](../../README.md#appendix-a-the-decision-chain) (`decision-october-write-one-page-minimum-defend`–`decision-october-reposition-as-conformance-suite-question`); numbering continues there.

> Status (28 Nov 2026, verification): `decision-rule-heldout-incident-selection-criteria-was`–`decision-add-microsoft-agent-governance-toolkit-comparators` were carried into [OPEN-ITEMS](../../README.md#appendix-a-the-decision-chain) §3 as `decision-rule-heldout-incident-selection-criteria-was`–`decision-add-microsoft-agent-governance-toolkit-comparators` on 1 Nov (`3ed6595`), with the recommendations below; the original D-numbers are at `a4a3e7e`.

- **`decision-rule-heldout-incident-selection-criteria-was`. Fix the held-out granularity rule and the adversary-operated question** (§4) before anyone codes the October incidents. Recommendation: accept a first-party disclosure *or* a GitHub issue with logs and a named victim; count per distinct victim; code adversary-operated rows separately and say so, since #9, #16 and #28 are already in.
- **`decision-rebase-auc-argument-against-model-monitors`. Rewrite the monitor rationale** (§3) and decide how loudly. Recommendation: replace the AUC sentence in your own working documents; leave the graded `spec-status-report-two-three-course-submissions` as submitted and note the correction in the final report.
- **`decision-restate-novelty-claim-around-k1-formerly`. Re-state the novelty claim** (§2) as the conjunction plus the specific unmatched pieces, not as the first deterministic gate or the first measured stop.
- **`decision-add-microsoft-agent-governance-toolkit-comparators`. Adopt, cite or ignore the Microsoft Agent Governance Toolkit and Agent-Trail** as comparators for `hypothesis-replay-tool-openappa-frozen-incident-fixtures` (third-party conformance). Recommendation: add them to the `hypothesis-replay-tool-openappa-frozen-incident-fixtures` candidate list; do not re-pin anything.

## 9. Limits of this pass

- Seven arXiv ids were spot-checked by me (title and date). The remaining ledger rows are the research agents' work, graded by them; some quotes are summariser output.
- Several of the strongest findings are single-source or preprints (arXiv 2609.21284, 2610.21063, FIBS v4, Agent-Trail, the October coding-agent issues).
- Not fetched by the tooling agent: Microsoft's blog (title only), Dark Reading (403), Auditant, Penholder, the Progent repo, Google's October announcements, Kong release notes, Okta/Entra primary docs.
- Not searched by the literature agent: OpenReview, Semantic Scholar, conference accepted-paper lists. Nothing new was found on GAP follow-ups, OS-Harm, AutoDojo, AgentDyn, or from Anthropic, DeepMind, Microsoft or NIST CAISI in the window.
- The ledgers refer to local clones of four repositories (OpenAPPA, OpenShell, Microsoft AGT, agentgateway) that were kept in a scratch directory and are not committed. The commit hashes are recorded in the ledger header.

## 10. The ledgers

| Ledger | Topic |
|---|---|
| [01-enforcement-tooling](01-enforcement-tooling.md) | OpenAPPA v0.17–v0.37 release by release, OpenShell, Microsoft AGT, Agent-Trail, cloud and gateway products, the yes/no matrix |
| [02-literature](02-literature.md) | Papers since 24 Sep, novelty threats, the monitor-AUC re-check, bed comparators |
| [03-incidents](03-incidents.md) | October incident sweep, held-out candidates, pre-freeze misses, exclusions |
| [04-policy-standards](04-policy-standards.md) | EU, US, IETF, OWASP, ISO, MCP and A2A changes |
| [05-prior-art-open-decisions](05-prior-art-open-decisions.md) | Prior art for `spec-gap-single-use-approval-token-replay`, `spec-gap-approval-fenced-by-stop-epoch`, `spec-gap-cumulative-bound-beats-call-splitting`, `spec-gap-who-may-approve-approver-binding`, `spec-gap-retry-exponential-back-off-jitter`, `decision-october-rule-tests-no-humans-killed`, `decision-october-list-preview-coverage-denominator-item` and canonicalisation |
