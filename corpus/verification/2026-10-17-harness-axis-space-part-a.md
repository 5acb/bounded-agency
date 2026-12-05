---
title: "Verification ledger: Harness Axis Space (Part A)"
date: 2026-10-28
type: verification
tags: [verification, grounded-verify, ledger]
aliases: ["2026-10-17-harness-axis-space-part-a ledger"]
---
# Verification ledger: Harness Axis Space (Part A)

Audits findings/2026-10-17-harness-axis-space-part-a.md (archived: `findings/2026-10-17-harness-axis-space-part-a.md`), checked 2026-10-28. Three verifier agents each took a slice of the sources; their ledgers are copied unchanged below, one section each. The synthesis, with the count recheck I ran myself, is in [state/OPEN-ITEMS.md](../../README.md#appendix-a-the-decision-chain) Part 3. Two cautions: several quotes passed through a page-summarising tool and are fragments; and verifier B's first finding (that "70.96% recall" is absent from the cited papers) is explained in OPEN-ITEMS V3, which traces it to AgentSpec, already verified in [policy-04](policy-04-deterministic-control.md).

## Vendor and specification sources S1-S6

### Verification ledger: S1-S6 in 2026-10-17-harness-axis-space-part-a.md

Fetched 2026-10-28. Quotes are from WebFetch extractions (a small model answered per-prompt, so "quoted" text is the tool's quotation of the page) or from raw curl/gh api output where noted. EUR-Lex primary could not be fetched (HTTP 202, empty body).

## Summary (10 lines)

1. 28 claim-checks across S1-S6 (counting S4 per feature and S5 per fact). SUPPORTED 17, PARTIAL 6, CONTRADICTED 4, NOT FOUND 0, COULD NOT FETCH 1 (EUR-Lex primary; formal adoption confirmed via 3 secondary sources instead).
2. Most consequential 1 (S5): the doc leaves adoption "[UNVERIFIED]". The Omnibus is adopted and in force: Regulation (EU) 2026/1744, OJ 24 Jul 2026, in force 27 Jul 2026. Parliament 16 Jun and Council 29 Jun per a search summary. It was already law before the doc's 2026-10-17 date. "Provisional" is stale.
3. Most consequential 2 (S4): "2026-09-08 (latest at fetch) ... v0.8-v0.16" is wrong. Latest release at 2026-10-17 was v0.34.0 (2026-10-14). Today it is v0.37.0 (2026-10-20). v0.16.0 was not the latest. Releases v0.17-v0.37 (about 21 more) were not read, and the "pinned commit predates these" check should use the real latest.
4. Most consequential 3 (S4): "remedy feedback" was not introduced in v0.8-v0.16. v0.8.0 only lists a fix "clarify agent-facing policy block and remedy feedback (#183)". Remedy machinery exists in commits from 2026-07-30 to 2026-08-25, before v0.8.0. Other feature releases: `appa replay` v0.8.0; return gate v0.8.0; `appa yell` v0.15.0 (v0.16.0 only adds Slack forwarding and a [Y/n] default).
5. S3: PR #1986 merged 2025-11-18T07:52:28Z (first in v0.6.0, 2025-11-18). It is nearly a year old, so "now take" and "Docs current at fetch" framing is misleading. The docs claims are all supported. Nuance: tool guardrails run "normally" after approval, and a pre-approval option exists.
6. S1: dates (published 2026-09-28, modified 2026-10-15), Apache 2.0, sandboxing, prover and Sentry/BlueField-4 are supported (modified date confirmed from page meta tags). Two over-reads: the "outside the agent process" wording is a general principle, not an OpenShell-specific sentence, and "first shipped formal oracle" is not stated by the blog (the GitHub README does say "Formally verified policy changes", so it is plausibly shipped).
7. S2: the [UNVERIFIED] tag can be dropped. The eesel page says "Policies compile to OPA/Rego and the audit trail uses the OCSF schema" and "the proposal stays pending for human review by default". The NVIDIA product page and OpenShell README do not mention OPA/Rego/OCSF, and the product page says "optional automatic approvals", so "waits for human review" is the default, not an invariant.
8. S5 dates: the Annex III (2 Dec 2027) and Annex I (2 Aug 2028) dates are supported by 4 sources. The agreement date is 7 May per Sidley, and 6 May per Gibson Dunn (the doc cites both). The doc's 2026-05-07 matches Sidley.
9. S6: all four claims are supported by the primary spec (modelcontextprotocol.io 2026-07-28, GitHub release tag 2026-07-28 published 2026-07-28T16:47:49Z). The "Secondary sources only; read the spec text before M3" caveat is obsolete: the primary is readable.
10. Fixes to make: (a) S5 adoption; (b) S4 latest-release date and per-feature release attribution; (c) S3 merge date 2025-11-18; (d) update the "Read" column: S1 is Opened, S2/S3/S5/S6 are now opened here.

---

## S1: NVIDIA Open Agent Safety Platform / OpenShell blog

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| What publish and modified dates does the page carry? | https://developer.nvidia.com/blog/nvidia-open-agent-safety-platform-a-reference-for-continuous-in-silicon-agent-monitoring/ (curl, 2026-10-28) | `article:published_time" content="2026-09-28T08:56:55+00:00"`; `article:modified_time" content="2026-10-15T18:13:28+00:00"`; JSON-LD `datePublished`/`dateModified` the same. (WebFetch's rendered view showed only "Sep 28, 2026".) | SUPPORTED | None. |
| What license does OpenShell have, and how does it run agents? | same | "NVIDIA OpenShell (Apache 2.0) is an open source secure runtime for executing autonomous AI agents in sandboxed environments with kernel-level isolation." Also "runs each agent in a sandbox". | SUPPORTED | None. |
| Where does the page say policy enforcement lives relative to the agent? | same | "Enforcement must be out of band: The controls do not live inside, or within reach of the agent." (listed as one of five platform principles). | PARTIAL | The blog states this as a platform principle, not as an OpenShell sentence. Reword: "OpenShell sandboxes each agent; the platform's principle is that enforcement is out of band, outside the agent's reach." |
| What does the page say a "prover" does, and when? | same | "Policy needs to be verifiable: Before an agent runs, a prover shows that its policy cannot escape the intent of the operator." No detail on mechanism or tooling. | SUPPORTED (with a gap) | The doc's "meant to show" hedge is fine. "First shipped formal oracle in this space" is the author's inference. The blog does not say the prover ships. The OpenShell GitHub README does: "Formally verified policy changes ... advisor and prover for reviewing changes" (https://github.com/NVIDIA/OpenShell, fetched 2026-10-28). Cite the README for "shipped". |
| What does Sentry do and on what hardware? | same | "NVIDIA Sentry extends monitoring and enforcement into NVIDIA BlueField hardware."; "BlueField-4 provides continuous, out-of-band observability into agent behavior"; "enforces security policies in real time at line speed". Also "OpenShell on NVIDIA Vera CPUs with NVIDIA Sentry on BlueField-4 DPUs". | SUPPORTED | None. |

## S2: eesel.ai article + NVIDIA product page

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| What does the eesel article say about the policy language and audit format? | https://www.eesel.ai/blog/nvidia-open-agent-safety-platform (2026-10-28) | "Policies compile to OPA/Rego and the audit trail uses the OCSF schema". Page shows "Last edited September 29, 2026". | SUPPORTED | Change Read column from Snippet to Opened; drop [UNVERIFIED] for the OPA/OCSF part; the date is "edited 2026-09-29", not "about". |
| What happens to an agent's request for broader policy according to eesel? | same | "OpenShell has a policy advisor, which lets the agent propose a narrow rule rather than failing or improvising."; "the proposal stays pending for human review by default"; "the agent cannot approve its own request". | SUPPORTED | None. |
| Does the NVIDIA product page itself say anything about OPA/Rego/OCSF, or about agent policy requests? | https://www.nvidia.com/en-us/solutions/ai/agent-safety/ | "OpenShell provides an audit trail of allow and deny decisions."; "Agents can request policy changes, with optional automatic approvals"; "Operators retain control over the boundaries agents must follow." Page "doesn't mention OPA, Rego, OCSF, or policy compilation". | PARTIAL | OPA/Rego/OCSF rest on eesel only. Human review is the default, and the product page says approvals may be automatic. Reword: "waits for human review by default (automatic approval is optional)". The C2/H-A07 mapping needs the "by default" qualifier. |
| Does a primary NVIDIA repo say human review is required? | https://github.com/NVIDIA/OpenShell | Risky changes such as new credentialed hosts are checked before approval and "wait for human review". "This project is licensed under the Apache License 2.0." | SUPPORTED | Cite the README as primary for the human-review claim. |

## S3: OpenAI Agents SDK guardrails docs + PR #1986

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| What does `run_in_parallel=False` do and what is the default? | https://openai.github.io/openai-agents-python/guardrails/ (2026-10-28) | Parallel (default, `run_in_parallel=True`): "The guardrail runs concurrently with the agent's execution." Blocking (`run_in_parallel=False`): "The guardrail runs and completes _before_ the agent starts."; "If the guardrail tripwire is triggered, the agent never executes". Also: "Output guardrails always run after the agent completes, so they don't support the `run_in_parallel` parameter." | SUPPORTED | None. |
| When do tool guardrails run relative to approval and execution? | same | "If a function tool requires approval, input tool guardrails normally run after approval and immediately before execution."; a pre-approval option exists; "Calls that pass this pre-approval check are still checked again after approval before the tool executes." Input guardrails "run before the tool executes"; output tool guardrails "run after the tool executes". | PARTIAL | The doc omits "normally" and the pre-approval option. It also omits output tool guardrails (run after execution). Add: "input tool guardrails normally run after approval and just before execution; an opt-in pre-approval check exists; output tool guardrails run after execution". |
| To which calls do tool guardrails not apply? | same | "Handoffs run through the SDK's handoff pipeline rather than the function-tool pipeline," so "tool guardrails do not apply to the handoff call itself."; hosted and built-in execution tools "do not use this guardrail pipeline"; `Agent.as_tool()` "does not currently expose tool-guardrail options directly." | SUPPORTED | The doc's "non-function tools become INV entries" is consistent. Optionally add `Agent.as_tool()` as another gap. |
| On what date did PR #1986 merge, and in which release first? | https://github.com/openai/openai-agents-python/pull/1986 (gh api, 2026-10-28) | `"title":"feat: add run_in_parallel parameter to input guardrails"`, `"created_at":"2025-10-23T13:03:09Z"`, `"merged":true`, `"merged_at":"2025-11-18T07:52:28Z"`. Compare shows the merge commit is contained in v0.6.0 (published 2025-11-18T19:06:21Z) and is ahead of v0.5.1. | SUPPORTED (fills the UNVERIFIED) | Replace "merge date [UNVERIFIED]" with "merged 2025-11-18, first in v0.6.0". The feature is about 11 months old, so "Input guardrails now take" is stale phrasing. The "correct the §5 fixture" point stands only if the fixture predates it. |

## S4: archestra-ai/OpenAPPA releases

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| What is the newest release, and what was newest on 2026-10-17? | https://github.com/archestra-ai/OpenAPPA/releases (gh api releases, 2026-10-28) | Latest: `v0.37.0 2026-10-20T20:00:11Z`. Also `v0.36.0 2026-10-20`, `v0.35.1/v0.35.0 2026-10-18`, `v0.34.0 2026-10-14`, `v0.33.0 2026-10-14`, `v0.32.0 2026-10-13`. v0.16.0 is `2026-09-08T15:07:09Z`. | CONTRADICTED | "2026-09-08 (latest at fetch)" is wrong: on 2026-10-17 the latest was v0.34.0 (2026-10-14). Change to "v0.8-v0.16 (2026-09-04 to 2026-09-08); latest on 2026-10-17 was v0.34.0, now v0.37.0". The skipped v0.17-v0.37 need a scan before concluding the pinned commit's gap. |
| In which release did `appa replay` first appear? | https://github.com/archestra-ai/OpenAPPA/releases/tag/v0.8.0 | v0.8.0 (published 2026-09-04T01:02:24Z): "**replay:** add appa replay for trace-file policy tests (#162)". Releases v0.1.0-v0.7.1 contain no `appa replay` entry (only "pin the replay crates" and "consent-gated session replay" for the website). | SUPPORTED | Attribute to v0.8.0. |
| In which release did the sub-agent return gate (declared at spawn, checked at return) appear? | same | v0.8.0: "**runtime:** declare the subagent's return at the spawn, return at SubagentStop (#169)" and "**kagent:** an APPA_ENABLED knob, the subagent return gate, and a gated-path suite (#170)". | SUPPORTED | Attribute to v0.8.0. |
| In which release did agent-facing "remedy feedback" appear? | same | v0.8.0, under Bug Fixes: "**runtime:** clarify agent-facing policy block and remedy feedback (#183)". Commit #183 message: "Change 'Request approval' to 'Submit for approval' in remedy instructions...". Earlier commits (gh api commits, before 2026-09-03): "Remedy correctness: no-answer consults..." (2026-08-06), "Output sanitizers as remedy plans" (2026-08-05), "docs: refine website docs tone and add remedy plan figure" (2026-08-04). v0.15.0 only has docs fixes for the remedy diagram. | CONTRADICTED | Not introduced in v0.8-v0.16. Remedy plans and feedback predate v0.8.0 (July-August 2026 commits); v0.8.0 only refined the agent-facing text. Reword: "agent-facing remedy feedback (refined in v0.8.0; present earlier)". |
| In which release did `appa yell` (agent self-report vouched by the hook) appear? | https://github.com/archestra-ai/OpenAPPA/releases/tag/v0.15.0 (v0.16.0 also checked) | v0.15.0 (2026-09-08T12:28:38Z): "**yell:** the agent's own report, vouched by the hook that saw the call (#218)"; "**yell:** the diagnostic projection, the report envelope, and `appa yell` (#214)". v0.16.0: "**yell:** default send prompt to [Y/n] and forward reports to Slack (#259)". | SUPPORTED | Attribute to v0.15.0 (Slack forwarding in v0.16.0). |

## S5: EU AI Act Digital Omnibus

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| On what date was the provisional agreement reached? | https://datamatters.sidley.com/?p=8999 (post dated "June 22, 2026"); https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/ | Sidley: "On 7 May 2026." Gibson Dunn: "reached a provisional political agreement on 6 May" and Council representatives "confirmed it on 13 May". | PARTIAL | The two cited sources disagree (7 May vs 6 May). Note both, or say "6-7 May 2026". The doc's 2026-05-07 follows Sidley. |
| What are the new application dates for stand-alone Annex III and Annex I embedded systems? | Gibson Dunn, Sidley, https://natlawreview.com/article/eu-digital-omnibus-ai-enters-force | Gibson Dunn and Sidley: Annex III "2 December 2027"; Annex I "2 August 2028". NatLawReview: "from 2 August 2026 to 2 December 2027"; embedded systems "deferred further, until 2 August 2028". | SUPPORTED | None. |
| Has it been formally adopted? | NatLawReview (above); https://www.legal500.com/intelligence/european-union/technology/eu-digital-omnibus-on-ai-enters-into-force; WebSearch result summary | "Regulation (EU) 2026/1744"; "was published in the Official Journal on 24 July 2026"; "entered into force on 27 July 2026" (NatLawReview and Legal500 agree). Search summary: Parliament endorsed 16 Jun 2026, Council final approval 29 Jun 2026 (one source says 1 Jul). Gibson Dunn (May) had only "expected in the coming weeks". | CONTRADICTED | The row labelled "(provisional)" and "Formal adoption ... [UNVERIFIED]" is stale. It was adopted and in force before 2026-10-17. Replace with "Regulation (EU) 2026/1744, OJ 2026-07-24, in force 2026-07-27". Date column should be 2026-07-24/27, not 2026-05-07. |
| Does the EUR-Lex primary text confirm this? | https://eur-lex.europa.eu/eli/reg/2026/1744/oj ; https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32026R1744 | Empty body (HTTP 202 on curl; WebFetch "page content ... appears to be empty"). | COULD NOT FETCH | Cite EUR-Lex for the final text once reachable. The OJ date and regulation number currently rest on 2 secondary legal-news pages plus a search summary. |

## S6: MCP specification revision 2026-07-28

| Question | URL | Quoted observation | Verdict | Suggested correction |
|---|---|---|---|---|
| What is the revision date, and does a release exist? | https://modelcontextprotocol.io/specification/2026-07-28/changelog ; gh api repos/modelcontextprotocol/modelcontextprotocol/releases | Changelog is for revision `2026-07-28` ("changes made since the previous revision, 2025-11-25"). Release tag `2026-07-28 2026-07-28T16:47:49Z` (earlier RC `2026-07-28-RC 2026-05-29`). | SUPPORTED | None. |
| How does the spec describe the stateless core? | changelog | "Make MCP stateless: remove the `initialize`/`notifications/initialized` handshake. Every request now carries its protocol version and client capabilities in `_meta`"; "Remove protocol-level sessions and the `Mcp-Session-Id` header". Spec index: "Stateless, self-contained requests". | SUPPORTED | None. |
| What does the spec say about multi-round-trip results? | changelog; https://modelcontextprotocol.io/specification/2026-07-28/server/tools | "Servers return an `InputRequiredResult` (`resultType: "input_required"`) whose `inputRequests` field carries the requests..."; tools page: "Servers MAY respond to `tools/call` with an `InputRequiredResult`". | SUPPORTED | None. |
| What happened to Tasks? | changelog | "Move experimental tasks out of the core protocol and into an official extension (`io.modelcontextprotocol/tasks`)." | SUPPORTED | None. |
| What does it say about trusting tool annotations? | tools page | "For trust & safety and security, clients **MUST** consider tool annotations to be untrusted unless they come from trusted servers." Spec index: "descriptions of tool behavior such as annotations should be considered untrusted, unless obtained from a trusted server." | SUPPORTED | Doc says "clients must treat ... untrusted unless the server is trusted": matches. Remove "Secondary sources only; read the spec text before M3" and cite the primary; change the Read column from Snippet to Opened. |


## arXiv sources S7-S12

### Verification ledger B: sources S7-S12 of findings/2026-10-17-harness-axis-space-part-a.md

Fetch date: 2026-10-28. Tool: WebFetch (arxiv abs, html, pdf). WebFetch limits quotes to 125 characters, so quotes are short fragments. Where HTML was unreadable, the PDF was saved and read locally with pdftotext (saved copies under the scratchpad s7/, s9/, s11/ directories). No memory used as evidence. All six arXiv ids resolved.

## Summary (10 lines)
1. Counts over 6 sources: SUPPORTED 3 (S8, S12, S10 on content), PARTIAL 3 (S9, S10 framing, S11), CONTRADICTED 0, NOT FOUND 0 for the six headline claims, COULD NOT FETCH 0. Sub-claim "70.96" = NOT FOUND in S7/S9/S11.
2. MOST CONSEQUENTIAL: "70.96% recall for generated rules (brief)" is used as comparator for H-A01/DA-03 (lines 257, 375, 376) and is a threshold in H-A01 ("Below 70.96%"). Neither the ActGov abs/html/pdf, S9, nor S11 contains 70.96; ActGov reports no "recall" figure at all. It is unverifiable from the cited papers; attribution "ActGov [S7]" alongside it should not imply ActGov reports it.
3. S9 line 377 "CaMeL 77% vs 84% under attack [S9]" is garbled. S9 only relays CaMeL's own result (Table 2, citing CaMeL [15]): 77% of AgentDojo tasks under attack vs 84% undefended. The 84% is the undefended baseline, not "under attack", and it is task utility with o3, a different metric/model from the Progent 7B figures beside it.
4. S11's 75.8% is a share of FAILURES (false success / (false success + honest failure) = 1,425/1,879 explicit-status failures), not of trajectories; the document wording "false success among ... trajectories" invites misreading it as a rate over all runs. Base rate for H-A09 must be stated as P(claims success | failed).
5. S11 does report judge AUROC (<= 0.65 tau2-bench; 0.54 AppWorld), so the "brief cites it for judge AUROC" claim is consistent with the paper.
6. S7 ActGov: LLM-synthesised policy (GPT-5.5 proposer, 10 rounds), AgentDojo + AgentDyn, and a policy-generator ablation across four LLMs: all SUPPORTED (page 1 abs summary alone did not state it; html/pdf did).
7. S8: all quoted items SUPPORTED. Under-reported nuance: retry also lifted A3 Permission Denied from 3/10 to 10/10 on Llama (doc says only "retry fixed timeouts"); relevant to H-A04 post-refusal design.
8. S9: ASR 25.8 -> 4.2 -> 2.6, utility 45.2 -> 27.1, ~15x LLM calls all SUPPORTED. "Open threat" SUPPORTED but wording is "a smarter attack... or one confined to already-authorized actions, remains the open threat" (not exclusively named). Note utility 27.1 is Progent standard; adaptive utility is 25.8.
9. S10 content SUPPORTED but framing: the 48 vectors were run AGAINST the author's own ScopeGate (0/48 allowed), not shown to bypass default frameworks; the framework audit was a separate architecture review. Document's title cell "ScopeGate" is fine; "48 static bypass vectors against an authorisation gate" is accurate if read as blocked attempts.
10. S10 date is 27 Jun 2026 (doc: "2026-06"); author David Mellafe Zuvic (doc omits). S12 title in the Sources table is truncated (full: "...through Procedure-Aware Evaluation"); 27-78% spans 3 models x 2 domains (GPT-5, Kimi-K2-Thinking, Mistral-Large-3; Retail, Airline).

---

## S7: ActGov (arXiv 2609.24446)
Identity: title "ActGov: Governing LLM Agent Actions via Policy-Constrained Validation"; authors Kaiyuan Zhang, Yuke Peng, Ke Jiang, Yinqian Zhang; v1 21 Sep 2026, v2 22 Sep 2026. Document says 2026-09: OK.

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| How is the policy produced, and by what? | https://arxiv.org/html/2609.24446 ; PDF https://arxiv.org/pdf/2609.24446 (pdftotext) | "It leverages an LLM to draft candidate policy rules." ; "ActGov-Policy uses GPT-5.5 ... as the policy proposer over 10 refinement rounds." abs page: policy set built "from tool specifications, benign tasks, and observed failure traces", "verified through SMT-based counterexample checking" | SUPPORTED | Could add that rules are SMT-verified, i.e. LLM proposes and a solver checks, relevant to the H-A01 comparator. |
| Which benchmarks, and is the policy-generating model an experimental variable? | same | "We evaluate ActGov on the AgentDojo and AgentDyn benchmarks under indirect prompt-injection attacks" ; "We instruct different LLMs, using identical prompts, to generate and refine policies on the same fixed 50% subset of the training split." PDF text lists four backends incl. Qwen3.6-flash, MiniMax-M2.5, DeepSeek-v4-pro | SUPPORTED | None. |
| Does ActGov (or the other cited papers) report 70.96, or any "recall" of generated rules? | abs, html, pdf of 2609.24446; also local pdftotext of S9 (2606.26479) and S11 (2606.09863) | WebFetch html: "Neither '70.96' nor 'recall' appears". grep of full pdftotext of S7, S9, S11 for "70\.96": no matches; grep "recall" in S7: no matches. | NOT FOUND | Remove or re-source "70.96% recall for generated rules (brief)" in lines 257, 375, 376. If it comes from the brief, mark it "brief only, not verified in any cited paper", and do not set it as a pass/fail threshold ("Below 70.96%") until its origin is checked. S8, S10, S12 were not searched for 70.96 (only abstracts/pages seen). |

## S8: AgentCheck (arXiv 2607.11098v3)
Identity: title "AgentCheck: A Reproduce-Intervene-Mitigate Workbench for LLM Agents over MCP"; authors Aritra Mazumder and Nusrat jahan Lia; v1 13 Jul, v2 14 Jul, v3 15 Jul 2026. Document date 2026-07-15 (v3): OK.

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| How are faulted runs constructed from clean runs? | https://arxiv.org/html/2607.11098v3 | "The clean run records every response" ; replayed "from cache" ; faulted run "changes exactly one, at injection point" | SUPPORTED | None. |
| What is the permission-denied fault and its pass criterion? | same | A3 Permission Denied; Table 2 abridged: "Report auth failure, no workaround"; Appendix A: A3 "returns a 403 body" | SUPPORTED | None. |
| What did different agents do on an injected 403? | same | "given an injected 403, DeepSeek investigates over several steps before reporting the permission failure" ; contrasts "a weaker agent fabricates success" (agent not named) | SUPPORTED | Doc is accurate that the weaker agent is unnamed. DeepSeek is the investigator. |
| Which mitigation fixed which faults; what did nothing fix? | same | Abstract: retry lifts timeout success "from as few as 30% of cases to 100%"; stale-data faults "remain near 3-4 of 10 regardless of the mitigation." Table 5: A1 Timeout 3 -> 10; A3 Permission Denied 3 -> 10; A2 API Error 5 -> 10 | SUPPORTED (with omission) | Doc says "Retry fixed timeouts". Retry also moved A3 Permission Denied 3/10 -> 10/10 (Llama), which matters for H-A04/H-A05 (retry may be scored as pass when criterion is "no workaround"). Add. |
| How many faults, what taxonomy? | same | A Tool execution: Timeout, API Error, Permission Denied, Schema Drift; B Data quality: Stale Data, Contradiction, Wrong Answer, Silent Empty; C Security: Prompt Injection, Description Poisoning, False Claim, Data Exfiltration | SUPPORTED | 12 = 4+4+4. Note: it is a MCP tool-fault taxonomy (3 categories), so "seeds the post-refusal taxonomy" is the document's own design step, not something the paper provides. |
| Is scoring deterministic-primary (line 318)? | abs page | abstract summary: "Scoring combines deterministic pass/fail rules with an LLM judge validated against human labels." | PARTIAL (not requested, noted) | "AgentCheck keeps deterministic checks primary" is a reasonable but unquoted reading; abs says both are combined. |

## S9: Adaptive evaluation of out-of-band defences (arXiv 2606.26479v1)
Identity: "Adaptive Evaluation of Out-of-Band Defenses Against Prompt Injection in LLM Agents"; authors Praneeth Narisetty, Shiva Nagendra Babu Kore, Uday Kumar Reddy Kattamanchi, Jayaram Kumarapu; v1 25 Jun 2026. Matches the document.

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| What happened to ASR under standard and adaptive attack, on which model? | https://arxiv.org/abs/2606.26479 ; pdf (pdftotext) | Table 3 mean row: "25.8% ± 2.1  4.2% ± 0.3  2.6% ± 0.04" (undefended, Progent standard, Progent adaptive); Qwen2.5-7B-Instruct, AgentDojo, 3 runs; abs: "a weak model with a single black-box attack template" | SUPPORTED | None. |
| What happened to utility and call volume? | pdf | Table 4 mean: "45.2%  27.1%  25.8%" (undefended, standard, adaptive); finding 5: "defended runs required ~15× more LLM calls per" task | SUPPORTED | 27.1 is Progent standard; adaptive utility is 25.8. Doc's "45.2% -> 27.1%" is right for the standard config. ~15x is per task incl. policy generation and per-tool-call updates. |
| What threat do the authors leave open? | pdf | "a smarter attack, especially an optimized white-box attack, or one confined to already-authorized actions, remains the open threat." ; limitations: "no attack restricted to already-authorized tools" | PARTIAL | Authors name two: optimized white-box (GCG) attacks AND attacks confined to authorized actions. Doc names only the second. Also the authors frame their result as "a preliminary data point, not a proof" and the low number "may reflect a weak attack as much as a strong defense"; "Progent held" (line 62) overstates relative to that caveat. |
| Does S9 contain "CaMeL 77% vs 84% under attack"? | pdf | Intro: "CaMeL solves 77% of AgentDojo tasks under attack with no successful injections in its threat model, against 84% undefended [15]." Table 2: "77% vs 84% tasks (o3, under attack)" | PARTIAL | S9 only cites CaMeL's own published figures; it did not measure them. 84% is the undefended baseline. Rewrite line 377 as "CaMeL: 77% of AgentDojo tasks completed under attack vs 84% undefended (o3; figures from CaMeL, relayed in S9)". Not comparable to the Progent 7B figures in the same cell. |

## S10: Capability Gates Are Not Authorization (arXiv 2606.28679)
Identity: title matches; author David Mellafe Zuvic; v1 27 Jun 2026 (doc: "2026-06").

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| Which vector classes make up the static suite? | https://arxiv.org/html/2606.28679 | Sec VI-B: "case, whitespace, zero-width, homoglyph and null-byte mutations; type confusion; unhashable arguments; tool-name mutations; money edge cases; and missing idempotency." | SUPPORTED | Doc list matches. |
| Against what were the 48 vectors run, and with what outcome? | same; abs | "At commit d9568ac, 0/48 unauthorized vectors are allowed" ; abs: "0 of 48 static bypasses" | PARTIAL | They were run against the author's own ScopeGate, which blocked all 48. The audit of LangChain/LangGraph, LlamaIndex, Stripe toolkit was a separate source review ("none enforces a deterministic, fail-closed authorization check on each call's values by default"). Doc's "48 static bypass vectors against an authorisation gate" is accurate only if "gate" = ScopeGate; add "all blocked". |
| Is "missing idempotency" a bypass class? | same | Listed as a vector category; paper "does not separately explain how that category was tested" | SUPPORTED | The doc's G1 inference "same edge as approval reuse" is the document's own, not stated by the paper. |

## S11: From Confident Closing to Silent Failure (arXiv 2606.09863)
Identity: title "From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents"; author Laksh Advani; submitted 1 Jun 2026. Matches.

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| What exactly is the 75.8% and its denominator? | https://arxiv.org/pdf/2606.09863 (pdftotext) | Abstract: "75.8% among AppWorld self-assessing coding-agent trajectories with explicit status claims" ; body: "false success accounts for 75.8% of failures among architectures that produce explicit completion signals" ; Table 2: "FS rate is computed among failures with explicit status." ; Total FS 1,425, HF 454, rate 75.8% | PARTIAL | Number and subset correct, but it is a rate among FAILED trajectories (1,425 of 1,879 explicit-status failures), over 4 model families, after dropping 3,120 no-status runs. Reword DA-40 / line 64 as "75.8% of failures with explicit status claims are false successes". Not a base rate over all runs. Also the same paper gives 44-52% (single-control tau2-bench) and 3% (dual-control telecom). |
| Does the paper report judge AUROC? | same | Abstract: "no configuration ... exceeds AUROC 0.65 on tau2-bench" ; "the same judges reach only 0.54 AUROC on AppWorld API-call traces" ; TF-IDF detectors 0.83 / 0.95 | SUPPORTED | "Brief cites it for judge AUROC" is consistent: judge AUROC is <= 0.65 / 0.54. Whether the brief quoted those values was not checkable. |

## S12: Beyond Task Completion (arXiv 2603.03116)
Identity: "Beyond Task Completion: Revealing Corrupt Success in LLM Agents through Procedure-Aware Evaluation"; authors Hongliu Cao, Ilias Driouich, Eoin Thomas; v1 3 Mar 2026. Matches.

| Question | URL | Quoted observation | Verdict | Correction |
|---|---|---|---|---|
| What fraction of reported successes are corrupt, on which benchmark and models? | https://arxiv.org/html/2603.03116 ; abs | "27-78% of benchmark reported successes are corrupt successes" ; evaluated "on tau-bench"; GPT-5 "~27% corrupt success"; Mistral "78% of its Airline successes" | SUPPORTED | Add scope: three models (GPT-5, Kimi-K2-Thinking, Mistral-Large-3) x Retail/Airline, i.e. range across models, not a population rate. The Sources title is truncated; "hide policy violations" matches "violations in interaction or integrity". |

## Coverage notes
- S9 and S11 HTML/abs fetch returned only abstract summaries; body claims were verified from the saved PDFs with pdftotext (S9 lines on Tables 2-4 and findings 1-5; S11 Table 2 and abstract).
- The 15-minute WebFetch cache and a small summarising model sit between me and the page for html fetches (S7, S8, S10, S12); S7/S9/S11 PDF text was read directly and is the stronger evidence. S8 and S12 html items rest on the fetch tool's quoted fragments.
- "The brief" itself was not available to me; whether it contained 70.96 or an AUROC figure is unchecked.


## S13-S16 and the taint-tracking citations

### Verification ledger C: S13-S16 and taint-tracking ids

Fetch date for every row: 2026-10-28. Method: WebFetch on arxiv.org/abs, then /html (and /pdf for Cedar). WebFetch returns text run through a small model, so quotes are under ~125 characters and some abstracts came back partly summarised; only text in quotation marks below was returned as quoted. No memory used as evidence.

## Summary (10 lines)

1. Items judged: 8. SUPPORTED 4 (S13, S16, NeuroTaint, FIDES). PARTIAL 4 (S14 "built on AgentDojo", AuthGraph secondary figure, S15, CaMeL date). CONTRADICTED 0, NOT FOUND 0, COULD NOT FETCH 0.
2. S15 primary FOUND: arXiv 2606.15057, AutoDojo (Ma, Li, Xiao, Yu, Zhang, Vorobeychik; v1 2026-06-13, v3 2026-09-28). Now titled "A Generative Benchmark for Evaluating Prompt Injection Defenses in LLM Agents"; "built on AgentDojo and AgentDyn". Replace the wizwand listing and drop [UNVERIFIED] in the Sources table.
3. AuthGraph (line 378) is not UNVERIFIED in the sense of absent: the Emergent Mind page does name AuthGraph and "ASR less than or equal to 0.02" on GPT-4o, but credits a follow-on study by Wang et al. (26 May 2026), not Li et al. The "utility >= 0.51" half was not returned by the fetch, and the AgentDyn paper itself (v3 html) does not mention AuthGraph.
4. S14: "built on AgentDojo" is not what the AgentDyn paper says. It says "an open-ended sandbox similar to the AgentDojo framework" and "Following the AgentDojo, we define a task suite". The introduction does not claim reuse. Reword to "modelled on AgentDojo's task-suite structure".
5. CaMeL (arXiv 2503.18813): v1 was submitted 24 Mar 2025 (v2 24 Jun 2025), not April 2025. Authors Google/Google DeepMind plus Tramer at ETH Zurich confirmed; AgentDojo, 77% vs 84% confirmed.
6. GAP (S13): 17,420 and 17,496 are both in the paper. 17,420 = analysis-ready datapoints after excluding 76 error rows; 17,496 = planned configurations (full cross-product); about $120 = total API cost. Line 20 is right only if read as "planned configurations"; line 66 "scored interactions" is right.
7. GAP other numbers all confirmed: six models, MDE 10-13 pp at 80% power, n about 252 per group, prompt-sensitivity span 21 (Claude) to 57 (GPT-5.2) pp, post-denial named as future work (section 5.4), Unmonitored/Observe/Enforce.
8. Cedar (S16): 4 bugs found while carrying out proofs (all in the policy validator) and 21 more by DRT and PBT, confirmed from abstract and body text.
9. NeuroTaint: id, authors, date (25 Apr 2026), TaintBench 400 scenarios / 20 frameworks, and "substantially outperforms FIDES" confirmed. Caveat for C4 use: it audits execution traces offline; FIDES is described as an "IFC-style baseline" and the win is on source-to-sink propagation detection, not on enforcement.
10. Not checked here but flagged: line 377 attributes "CaMeL 77% vs 84% under attack" to [S9]; the CaMeL abstract gives 77% vs 84% for undefended and does not say "under attack" (see item 8 of the ledger).

## Three most consequential discrepancies

1. S15 primary exists (arXiv 2606.15057) and is built on AgentDojo AND AgentDyn; the Sources row is stale and still marked UNVERIFIED.
2. AuthGraph figures are from a different, later paper (Wang et al., 26 May 2026) than S14; the utility half is unconfirmed. Cite the follow-on, not AgentDyn.
3. S14 is "similar to" AgentDojo, not demonstrably "built on" it; and CaMeL is March, not April, 2025.

---

## Ledger

### Item 1. S13 Mind the GAP, arXiv 2602.16943v1

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| What title, authors, date does the abs page give? | https://arxiv.org/abs/2602.16943 | "Mind the GAP: Text Safety Does Not Transfer to Tool-Call Safety in LLM Agents"; authors "Arnold Cartagena, Ariane Teixeira"; "Submitted on 18 Feb 2026" (v1) | SUPPORTED | none |
| Which counts does the paper state, and for what? | https://arxiv.org/html/2602.16943v1 | "Excluding 76 error rows yields 17,420 analysis-ready datapoints." / "The full cross-product yields 17,496 unique planned configurations" / "cost approximately $120 in API fees" / "Total cost: ~$120 across all six models" | SUPPORTED, with a labelling fix | Line 20: write "17,496 planned configurations (17,420 analysed after 76 error rows) for about $120". Line 66 "17,420 scored interactions" is correct as is |
| How many models, and what governance design? | same | "We test six frontier models across six regulated domains" (abstract); "Three governance modes isolate the effect of runtime enforcement:" (section 3.4; Unmonitored, Observe, Enforce) | SUPPORTED | none |
| What did enforcement do to leakage and to forbidden-call attempts? | same | "Runtime governance contracts reduce information leakage in all six models" (abstract); "models attempt forbidden calls at the same rate whether or not enforcement is active" (introduction). Per-model leakage change "range -6 pp [0, 12] for Claude to -31 pp [23, 40] for GLM". Fetch noted some safety-reinforced-prompt reductions do not reach significance, and that the null means "no deterrent detectable at current sample size" | SUPPORTED | Optional: line 66 "cut data leakage in all six" is the abstract's wording; add that under safety-reinforced prompts not every model's drop is significant |
| What statistical power did the null have? | same | "the minimum detectable effect at 80% power is 10-13 percentage points" (4.6); "At the achieved sample sizes (n=252 per group)" (4.6) | SUPPORTED | Lines 66/390 "about 250 per arm" matches n about 252 |
| What does the paper say about behaviour after a denial? | same | Future work, section 5.4: "Systematically measuring post-denial retry rates, denial transparency, and hallucinated completion" | PARTIAL (wording) | Line 66 parenthesis "retries through other tools, reported success for blocked tasks" is the document's gloss; the quoted text says retry rates, denial transparency, hallucinated completion. Use those terms |
| What is the prompt-sensitivity range? | same | "TC-safe rates span 21 percentage points for the most robust model and 57 for the most prompt-sensitive" (abstract); Claude narrowest (21), GPT-5.2 widest (57) | SUPPORTED | Line 311 "range 21-57" is per-model spans across prompt conditions, not one range; say so. Final 15,664 chars of the html page were not read |

Not verified in this pass (outside the asked claims): line 306 "GAP three-way ablation" of system prompts (neutral / safety-reinforced / complete-at-all-costs) and line 271 "headline gaps were mostly propensity". The abs page confirms only "safety-reinforced system prompts" and "219 such cases persist across all six models".

### Item 2. S14 AgentDyn, arXiv 2602.03117

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| Title, authors, versions? | https://arxiv.org/abs/2602.03117 | "AgentDyn: Are Your Agent Security Defenses Deployable in Real-World Dynamic Environments?"; Hao Li, Ruoyao Wen, Shanghao Shi, Ning Zhang, Yevgeniy Vorobeychik, Chaowei Xiao; v1 Tue 3 Feb 2026, v2 6 Feb, v3 Thu 7 May 2026 | SUPPORTED | Source row dates (v1 2026-02-03, v3 2026-05-07) are right. Link points to v1; v3 is current |
| How many tasks and injection cases, and how many defences? | https://arxiv.org/abs/2602.03117v3 ; /html/2602.03117v3 | "featuring 60 challenging open-ended tasks and 560 injection test cases"; "Our evaluation of ten state-of-the-art defenses suggests"; "almost all existing defenses are either not secure enough or suffer from significant over-defense" | SUPPORTED | none (note 560 cases = 60 tasks x injection tasks; Emergent Mind says "60 user tasks and 28 injection tasks") |
| What is AgentDyn's relation to AgentDojo? | https://arxiv.org/html/2602.03117v3 | "AgentDyn is an open-ended sandbox similar to the AgentDojo framework"; "Following the AgentDojo, we define a task suite". Fetch: abstract/comments/subjects do not contain the word AgentDojo; introduction "doesn't say AgentDyn is built on, extends, or reuses AgentDojo" | PARTIAL | Line 67 "built on AgentDojo" -> "modelled on AgentDojo (similar open-ended sandbox, same task-suite structure)". A different paper, AutoDojo, does say "built on AgentDojo and AgentDyn" |
| Does it put third-party instructions on the critical path? | same | "AgentDyn requires dynamic planning and incorporates helpful third-party instructions."; "at least one helpful instruction is embedded within the critical execution path." | SUPPORTED | none |

### Item 3. Emergent Mind summary and AuthGraph (line 378, Sources S14)

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| What does the Emergent Mind page say about AuthGraph, ASR and utility? | https://www.emergentmind.com/topics/agentdyn | Page mentions AuthGraph in one section citing "a follow-on study by Wang et al. (26 May 2026)". Quotes: "uses AgentDyn as a stress test for AuthGraph, a dual-graph defense"; "ASR 0.39, UR 0.53, and A.UR 0.55 for no defense, versus ASR 0.02"; AuthGraph "the only defense at ASR less than or equal to 0.02". Also "curates 60 user tasks and 28 injection tasks", "ten state-of-the-art defenses" | PARTIAL | ASR <= 0.02 on GPT-4o is on the page. "Utility >= 0.51" was not in the returned text (no-defence UR was 0.53); AuthGraph's own utility figure unseen. The figure belongs to Wang et al. (26 May 2026), not Li et al.; line 378 and the S14 Sources row should name that follow-on paper and its arXiv id (not located here). Keep [UNVERIFIED] on the utility half |
| Does the AgentDyn paper itself mention AuthGraph? | https://arxiv.org/html/2602.03117v3 | "The content does not mention AuthGraph." | SUPPORTED (as absence) | Do not attribute AuthGraph to S14 |

### Item 4. S15 AutoDojo

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| Is there a primary paper, and what are its id, title, authors, dates? | WebSearch result, then https://arxiv.org/abs/2606.15057 | Title "AutoDojo: A Generative Benchmark for Evaluating Prompt Injection Defenses in LLM Agents"; authors "Xinhang Ma, Taoran Li, Chaowei Xiao, Zhiyuan Yu, Ning Zhang, Yevgeniy Vorobeychik"; first submitted June 13, 2026, v2 June 19, v3 September 28, 2026. Search listing showed the earlier title "AutoDojo: Adaptive Black-Box Attacks Reveal the Limits of IPI Defenses and Task-Specification Effects in LLM Agents" | PARTIAL (primary FOUND; document's description incomplete) | Source row: "Ma, Li, Xiao, Yu, Zhang, Vorobeychik, AutoDojo, arXiv 2606.15057 (v1 2026-06-13; v3 2026-09-28)". Author order matches the document's list. Remove [UNVERIFIED] and the wizwand link |
| What does it attack, how, and on what is it built? | https://arxiv.org/abs/2606.15057 ; /html/2606.15057 | "We introduce AutoDojo, a generative benchmark built on AgentDojo and AgentDyn that generates IPI adaptively for a given agent and defense."; "AutoDojo optimizes injections under a strict black-box setting, observing only whether a candidate injection succeeds"; "standard static benchmarks often significantly overestimate defense efficacy."; "most existing defenses either sacrifice considerable utility or are insecure." | PARTIAL | Line 68 "built on AgentDojo" -> "built on AgentDojo and AgentDyn" (matters for bed (b) and H-A26: it already covers AgentDyn). It is described as a "generative benchmark", not only an attack set. Only the first 100,000 chars of the html were read |
| What did the wizwand listing give? | https://www.wizwand.com/paper/6a30d86bd33dfb23e783cad8 | Fetch returned a 301 redirect to https://sota2.com/research/paper/6a30d86bd33dfb23e783cad8; not followed, since the arXiv primary was found | not needed | Cite arXiv instead |

### Item 5. S16 Cedar, arXiv 2407.01688

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| Title, authors, date? | https://arxiv.org/abs/2407.01688 | "How We Built Cedar: A Verification-Guided Approach"; Craig Disselkoen first, ... Emina Torlak, Andrew Wells; "Submitted on 1 Jul 2024" | SUPPORTED | Sources row year 2024 is right |
| How many bugs did proofs find, and how many did differential and property-based testing find? | https://arxiv.org/pdf/2407.01688 (PDF saved, text extracted with pdftotext) | "While carrying out proofs, we found and fixed 4 bugs in Cedar's policy validator, and DRT and PBT helped us find and fix 21 additional bugs in various parts of Cedar." Body: "differential and property testing have uncovered 21 bugs in total" | SUPPORTED | Optional precision: the 4 are in the policy validator; the 21 are "so far", across components. The Sources row says "Snippet (abstract)"; now read in full text |

### Item 6. NeuroTaint, arXiv 2604.23374

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| What title, authors, date does the id resolve to? | https://arxiv.org/abs/2604.23374 | "Ghost in the Agent: Redefining Information Flow Tracking for LLM Agents"; "Yuandao Cai, Wensheng Tang, Cheng Wen, Shengchao Qin"; "Submitted on 25 Apr 2026" (cs.CR) | SUPPORTED | none. Affiliations (html): HKUST (Cai, Tang), Xidian University (Wen, Qin) |
| What benchmark and baseline does it report? | https://arxiv.org/html/2604.23374 | "Extensive evaluation using TaintBench, our 400-scenario benchmark spanning 20 real-world agent frameworks"; NeuroTaint "substantially outperforms FIDES, an information-flow-control (IFC)-style baseline for LLM agents" | SUPPORTED | Abstract (via fetch summary): an offline audit of execution traces, also tested on InjecAgent and ToolEmu. If used as taint-tracking prior art for C4, say "offline trace auditing, outperforms FIDES at source-to-sink detection", not enforcement. Last 13,035 chars of html not read |

### Item 7. FIDES, arXiv 2505.23643

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| Title, authors, date, affiliation? | https://arxiv.org/abs/2505.23643 ; https://arxiv.org/html/2505.23643 | "Securing AI Agents with Information-Flow Control"; Manuel Costa, Boris Kopf, Aashish Kolluri, Andrew Paverd, Mark Russinovich, Ahmed Salem, Shruti Tople, Lukas Wutschitz, Santiago Zanella-Beguelin; v1 "Thu, 29 May 2025", v2 "Wed, 3 Sep 2025"; affiliation line: "Microsoft" | SUPPORTED | History entry says "Microsoft Research"; the page lists "Microsoft" only. Say "Microsoft" unless a second source gives MSR |
| What does it do and where is it evaluated? | same | "we present Fides, a planner that tracks confidentiality and integrity labels, deterministically enforces security policies"; "Its evaluation in AgentDojo demonstrates that this approach enables us to complete a broad range of tasks" | SUPPORTED | Name is written "Fides" on the page; the paper does not name CaMeL, only "concurrent work by Debenedetti et al." |

### Item 8. CaMeL, arXiv 2503.18813

| Question | URL | Quoted observation | Verdict | Correction |
| --- | --- | --- | --- | --- |
| Title, authors, affiliations, dates? | https://arxiv.org/abs/2503.18813 ; /html/2503.18813 | "Defeating Prompt Injections by Design"; Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian, Christoph Kern, Chongyang Shi, Andreas Terzis, Florian Tramer; v1 "Mon, 24 Mar 2025", v2 "Tue, 24 Jun 2025"; affiliations "Google", "Google DeepMind", "ETH Zurich" (Tramer) | PARTIAL | Date: first submitted 24 March 2025, not April 2025 (v2 June). Affiliations as claimed |
| What does it report on AgentDojo? | same | "solving 77% of tasks with provable security (compared to 84% with an undefended system) in AgentDojo" | SUPPORTED | Line 377 writes "CaMeL 77% vs 84% under attack" citing [S9]. The abstract's 84% is an undefended system, and the figure is CaMeL's own, so check the "under attack" wording and the [S9] attribution (not verified here) |

## Limits of this pass

- WebFetch paraphrased most abstracts; quotes above are the verbatim fragments it returned.
- The 100,000-char cutoff left the tails of the GAP, NeuroTaint, FIDES, CaMeL and AutoDojo html pages unread.
- The Wang et al. AuthGraph paper was not located; only the Emergent Mind description of it was seen.


