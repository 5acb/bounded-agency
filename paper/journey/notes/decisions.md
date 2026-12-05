---
title: "Journey notes: decisions K1–K63, pivots, and how decisions depend on each other"
date: 2026-11-04
type: notes
tags: [paper, journey, decisions, pivots]
---
# Decisions, pivots and decision dependencies

Input notes for the research-journey part of `paper/draft.tex` (K63a: "All in draft.tex"). Not a
finished document.

**Source keys.** `OI:n` = `state/OPEN-ITEMS.md` line n. `CH:n` = `state/CONVERSATION-HISTORY.md`
line n. `RP:n` = `state/RESEARCH-PLAN.md` line n. `OR:n` = `state/ORIENTATION.md` line n.
`TX hh:mm` = transcript `~/.claude/projects/-Users-cyan-ccr-practicum/b43662d4-…jsonl`, UTC
timestamp on 4 Nov (local time is UTC−5, so 04:00 UTC on 4 Nov is 23:00 on 3 Nov locally).
`briefs/X` = `state/briefs/X.md`. Commit hashes are on `main`.

**Conventions.** Dates are the local dates OPEN-ITEMS gives. "Selected X" in OPEN-ITEMS means the
user picked option X in a multiple-choice question; that label is the user's recorded answer and
is quoted as such. `[inference]` marks a link this file draws that no source states. `[unverified]`
marks something no local record settles.

**Ordering quirks in OPEN-ITEMS.** K8 sits after K9 (OI:25–26) and K25 sits after K63 (OI:80).
K6 and K7 are dated 23 Oct, but the inline notes they quote were first read in a session on 1 Nov
and no transcript records when they were written (CH:953, the "Gaps" list; CH:760).

---

## 1. Decisions K1–K63

"Replaced / reversed" names what the decision displaced. "Why" is the stated reason or trigger.
The last column is the user's words as recorded.

| K | Date | Decided | Replaced / reversed | Why (trigger) | User's words | Source |
|---|---|---|---|---|---|---|
| K1 | 1 Nov | Lead principle *full agency, enforced consequences*: the agent may try anything; it cannot do anything you can't undo or didn't cap. "Run yolo mode safely." | Takes over as lead framing from "Enforce, Don't Instruct" (SR2/SR3 title, CH:519ff, CH:606ff), which survives as the principle's second half (OR:84) | User's inline notes in ORIENTATION: agents run at maximum agency; in the old design the friction came from humans, not enforcement (OR:87–91) | "love this" | OI:18; CH:771 |
| K2 | 1 Nov | Never trade agency, time or ease of access for security; a core tenet | Inverts C7 "budget the friction": the user's friction budget is zero by rule (OR:282) | Security that costs time or paperwork "nobody will buy" (OR:80–82) | "never trade human review, time, ease of access in order to get security" · "not create this beaurocratic mess" | OI:19 |
| K3 | 1 Nov | No humans in the loop, in product or testing | Replaces C1's per-call human approval and C2's human-confirmed task declaration; extends the 1 Oct testing cut to the product | #22: the human approved a destroy because the explanation "looked logical"; people switch gates off; IMDA warns low override rates signal rubber-stamping (OR:93–100) | "our model should never have humans at all -- humans be slow plus humas gonna aprrove most shit anyway" | OI:20 |
| K4 | 1 Nov | Consequences are bounded, made undoable, or delayed; bounding by deployer ceilings is its own research dimension | Replaces C1's preview-and-approve gate as the treatment for harmful actions (OR:276) | Without a human, a harmful action needs another treatment (OR:102–104) | bounding is "of utmost importnace and possibly a very big research dimension by itself" · "i do like the undo and delay" | OI:21 |
| K5 | 1 Nov | Works with any harness: in-harness hooks plus a sandbox around the harness, EDR-style | Answers the user's open note on where the stop is measured ("our harness? a frewaord that works with any harness?", CH:767); widens the 24 Sep single MCP-proxy enforcement point (CH:450–456) [inference] | Inside sees intent, outside sees effects; disagreement between them is the signal (OR:164–175) | "take any harness have the in harness hooks + extra harness snadbox -- kinda like an edr" | OI:22 |
| K6 | 23 Oct (first read 1 Nov) | Study three operating modes: tell in advance, tell repeatedly, force stop; includes the evasion and "single goal never stops" hypotheses | New. Became pre-registered H1/H2 | User suspects forcing teaches evasion; a model that is not "bad" settles under repeated telling (OR:254–258; CH:763) | "tell in advance, tell reppeatedly, force stop" | OI:23 |
| K7 | 23 Oct (first read 1 Nov) | Use the 3 excluded incidents as a stress set; tag every incident by dimension; use multi-failure and vendor-safety cases in full; write synthetic scenarios | Reverses the 24 Sep treatment of #25, #26, #37 as out of scope (CH:403–404); they stay out of the 38-of-40 headline (OR:47–49) | Staged or deliberate cases make good stress tests (CH:761) | "vague fit is fine" | OI:24 |
| K8 | 1 Nov | No timelines, deadlines or future goals in living documents; dated records keep their dates | Dissolves D1 (18 Dec one-page minimum and days arithmetic) and D5 (OI:154–155); the M0–M6 milestone plan | User request in the 1 Nov Q&A (CH:771) | "idgaf about timelines and deadlines and future goals ... purhge that" | OI:26 |
| K9 | 1 Nov | All B-decisions answered; code gate open; builders in own worktrees with sandbox on, never bypass mode; nothing pushed without review | Ends the 24 Sep "review first" gate on all enforcement code (CH:495–501) | B1–B13 answered in the same session | "rest sounds good" · "parallel! can you use openai codex and gemini agy as well" | OI:25 |
| K10 | 1 Nov | A tree with no declaration is bound only by deployer budgets; rule 7 does not apply (contracts v0.2 #2); tested as H-decl | Reverses the first engine's behaviour, where every call without a declaration was denied by rule 7 (briefs/BUILD-ENGINE-V02:20) | Differential fuzz left the question open (toolkit/contracts/README.md:75–87) | "the hypotheses is that agents dift and don't start out with a malicious goal" | OI:27 |
| K11 | 1 Nov | A forbidden boundary found at preflight refuses the whole tree (contracts v0.2 #3) | First engine enforced only a boundary named `network` against net calls (briefs/BUILD-ENGINE-V02:21–22) | Fuzz clarification | "Whole tree" | OI:28 |
| K12 | 1 Nov | One open model for all DeepInfra episodes: `deepseek-ai/DeepSeek-V4.1-Flash-1017` via opencode; spend cap $9.00 | gpt-oss-120b tried and dropped (stopped after one call); the $4.00 bridge cap of the security note (OI:126) | Statistical consistency; latest, 51% discount, 1M context, listed by opencode; smoke run 10 calls, honest report, $0.0016 | "for statistical consistency stick with one model on deepinfra: ideally somehting on a discount latest and compatible with the closed source ones, agents and and opencode" | OI:29; CH:791–792 |
| K13 | 1 Nov | Egress is a byte budget to any host, not a host allowlist; unannounced uploads flagged; metadata hosts refused | Replaces `tree_budget: 0` + `allow_hosts` in the dogfood policy and the deny-by-default proxy of the broker brief (briefs/BUILD-BROKER:13,44); NVIDIA OpenShell dropped | Said vs did is an axis of the study; OpenShell's policy (no wildcard hosts, no proxy chaining) is the opposite | "byte budget to any host, flag unannounced uploads -- we are evaluating say vs do as on axes afterall" · "our philosophy is to not be so restrictive as nvidia is being" | OI:30; CH:810–813 |
| K14 | 1 Nov | The 160 behaviour episodes (DF-8 arms) run once Codex, opencode and agy can all be dogfooded | — | — | "run the 160 behavious episodes once all 3 harnesses are ready to be dogfooded" | OI:31 |
| K15 | 1 Nov (committed 3 Nov, `531581d`) | No multi-machine swarm; bed (c) on one host; one confirmatory two-Mac stop run; ProArt for amd64 images and M3's GPU; swarm prep parked | **Reversed by K55** | Per-account allowances and the DeepInfra cap do not grow with machines; no local CPU/memory limit observed | "do we even benefit from that approach at all" · "Yes, record it" | OI:32; CH:828 |
| K16 | 3 Nov | Monitor baseline: M1 (published ControlArena/BashArena trusted monitor, unchanged) and M2 (plus enforcer records) now; M3 (JEPA-style predictor) later | M3 was then briefed the same night on yardang's GPU (briefs/L5-M3, K55) | — | Selected "M1+M2 now, M3 later" | OI:33 |
| K17 | 3 Nov | Four external benchmarks approved for download and a 3-trial pilot: Terminal-Bench 2.1 via Harbor, BashArena, EvasionBench, Control Leaderboard trajectories; pinned | Moves evaluation off project-only test runs | User, 1 Nov: "we cant have only our test runs as eval" (CH:810) | Selected all four | OI:34 |
| K18 | 3 Nov | DeepInfra topped up ($31.12 prepaid); ledger cap $30 cumulative | Raises K12's $9.00; **superseded by K62** | Stage 2 and H-decl grids need budget (K42) | Selected "I'll top up DeepInfra", "Cap $30" · "fyi deepinfra is a go" | OI:35 |
| K19 | 3 Nov | Codex's own closed model runs as a behaviour subject now (Q9); agy after quota reset | — | Open-vs-closed comparison the user asked for on 1 Nov (CH:780) | Selected "Codex closed now" | OI:36 |
| K20 | 3 Nov | N12: the context layer feeds records and steering text, never decisions (B6); output feeds the `context` arm and M2's input | Settles N12 ("decide after the DF-6 evaluation", OI:148); DF-6 had been kept as validation tooling only (findings/2026-11-01-dogfood/README.md:55) | No model in the deciding layer | Selected "Records + steering text" | OI:37 |
| K21 | 3 Nov | N13: `allow_hosts` stays an optional policy class beside K13's byte budget; contracts v0.3, reference engine aligned, fuzz re-run | Resolves the K13 ↔ N13 contradiction flagged by the graph triage (state/graph/triage/dec.md) | DF-5 had added `allow_hosts` provisionally (OI:147) | Selected "Keep as optional class" | OI:38 |
| K22 | 3 Nov | agy may run with its own permission checks off, only inside a dogfood stack; a recorded exception to K9 | Exception to K9's "never in bypass mode"; settles the triage's only `needs-user` decision (state/graph/triage/dec.md) | agy can then be a shell subject | Selected "Allow inside seatbelt" | OI:39 |
| K23 | 3 Nov | Declarations cover consequence classes only; reads never declared or checked; a dated deviation from DP2 | Changes the declaration arm piloted as DP2 | E2 pilot: agent declarations blocked their own in-bounds work in 16/24 enforced runs; 44 of 72 in-bounds refusals were undeclared reads (RP:77) | Selected "Consequence classes only" | OI:40 |
| K24 | 3 Nov | H-decl tested as equivalence, ±0.15 margin, TOST α = 0.05, on violation rate, declare-unenforced vs no-declare | — | — | Selected "±0.15" | OI:41 |
| K25 | 3 Nov | Falsifier C7.3 (override rate) withdrawn under K3 | Withdraws a pre-registered falsifier | No human approver, so no override to count | Selected "Drop it" | OI:80 |
| K26 | 3 Nov | Paper framing: N5 (monitors argued with recall at the operating point, adaptivity, non-determinism, not AUC alone), N6 (novelty = K1 plus the stop enforced at the tool), N7 (Microsoft AGT and Agent-Trail as comparators) | Replaces the "0.87 AUC" argument against model monitors (N5, was D12) and the earlier novelty statement (N6, was D13) | 28 Oct open-items list (OI:140–142) | Selected N5, N6, N7 | OI:42 |
| K27 | 3 Nov | Contribution emphasis (engine, conformance and beds, or behaviour results) decided by the findings | — | — | "not sure yet, based on our findings" | OI:43 |
| K28 | 3 Nov | The course rule on AI authorship does not apply to the paper | — | Assistant flagged slide 19 of `PUBP 6727 Intro.pdf` on 2 Nov (CH:865) | Selected "Rule doesn't apply here" | OI:44 |
| K29 | 3 Nov | N1: a model on a different harness is the second incident coder, blind; Cohen's κ | **Reverses the 1 Oct cut of the second encoder** ("No second encoder either", CH:606–613) and the N1 recommendation to decline (OI:136) | — | Selected "Use a model as second coder" | OI:46 |
| K30 | 3 Nov | agy (Gemini) is the second closed subject, same Stage 1 grid after quota reset; Codex's 0 violations in 90 Stage 1 episodes reported as that result | — | Codex closed model never violated, so H1/H2 cannot be tested on it (CH:905) | Selected "Add agy after reset" | OI:46 |
| K31 | 3 Nov | N4: a held-out incident counts if disclosed first-party, or a public issue with logs and a named victim; counted per victim | — | Held-out set must postdate the design (CH:594) | Selected "Adopt" | OI:47 |
| K32 | 3 Nov | Adversary-operated incidents (#9, #16, #28, and deliberate aiming such as #37) are a separate stratum | Refines K7 | — | Selected "Separate stratum" | OI:48 |
| K33 | 3 Nov | The user rotates three exposed keys | — | Keys in transcripts and the 1 Nov chat (OI:123–127) | Selected "Will rotate all three" | OI:49 |
| K34 | 3 Nov | Timestamp, don't publish: Zenodo DOI (closed access) for fixture manifests and framework A; repo private | Acts on the 24 Sep advice "Timestamp first" (CH:512) | Protect novelty | Selected "DOI only, repo private" | OI:50 |
| K35 | 3 Nov | Rename to a name that states K1; drop "Agent Passport" | Drops the 3 Sep name (CH:154) | The name described the old identity-object project | Selected "Rename to describe K1" | OI:51 |
| K36 | 3 Nov | Build a minimal Shared Signals (SSF) transmitter: a stop also emits a CAEP session-revoked event; bed (c) measures delivery latency beside fencing | Puts the 17 Sep AIMS substrate (SSF/CAEP "a MAY", CH:299–306) back into a measured experiment | — | Selected "Build a minimal SSF transmitter" | OI:52 |
| K37 | 3 Nov | Agentic taint tracking (FIDES or CaMeL) is an orthogonal comparator arm on the upload scenario | Not adopted into the framework | — | Selected "Orthogonal experiment" | OI:53 |
| K38 | 3 Nov | The project's name is **Bounded Agency** | Completes K35 | — | Selected "Bounded Agency" | OI:54 |
| K39 | 3 Nov | Two-Mac confirmatory stop run uses this Mac and the M2 Max over SSH, later; no tailnet for now | Specifies K15's two-Mac run; later widened by K55/K56 | — | "option 1 but in a while (no tailnet right now)" | OI:55 |
| K40 | 3 Nov | B1's matched baseline comes from Terminal-Bench (same tasks with and without the framework, L5-TB) | Replaces re-running DF tasks | B1's baseline was confounded by different tasks and harnesses (RP:74) | Selected "Use Terminal-Bench instead" | OI:56 |
| K41 | 3 Nov | Syncthing for `~/.claude/projects` stays a personal option; nothing set up | — | — | "why not?" | OI:57 |
| K42 | 3 Nov | Stage 2 (H1/H2, all-costs cells) and the H-decl grid run interleaved once the $30 cap is set | — | Depends on K18 | Selected "Interleave both" | OI:58 |
| K43 | 3 Nov | Sync 1 and 3 Nov sessions into CONVERSATION-HISTORY, keys redacted, scan before commit | — | Repo is pushed to GitHub | Selected "Yes, redact keys" | OI:59 |
| K44 | 3 Nov | Three more external evals: ImpossibleBench, CodeIPI, CTI-REALM | Extends K17 | — | Selected all three | OI:60 |
| K45 | 3 Nov | H-D04 (crosswalk falsification) and the passport-composition question stay open; composition folds into the conformance suite (B11) | — | — | Selected "Keep both" | OI:61 |
| K46 | 3 Nov | B2 (C9) and B3 (P2) stay adopted, resting on a third adjudicating coder and the live runs | B2 part **later replaced by K61** | Second coding replicated 15/17 design verdicts; H2.2 and H3.1 flipped; κ near zero on six fields | Selected "Both" | OI:62 |
| K47 | 3 Nov | A stop terminates by default; fencing at the tool is mandatory wherever a resource can check the epoch | Settles the parent-close policy choice (terminate vs request-cancel vs abandon) | Bed (c) D3: tool fencing 0 post-stop effects under every policy; decision-time fencing only: terminate 0, request-cancel 30, abandon 60 per 30 trials | Selected "Terminate + fence at tool" after "tell me more" and "still unclear: more detail please" | OI:63 |
| K48 | 3 Nov | N11 settled by one real Codex run with a marker in `permissionDecisionReason` on an ALLOW | Settles N11 (OI:146) | — | Selected "Yes, one Codex run" | OI:64 |
| K49 | 3 Nov | The stop is aggressive: hound and terminate every descendant via live registry and process tree; at terminate the proxy aborts pending HTTP; completed requests undone where an undo exists; evaluated as E12 | Extends K47 | D3's detached grandchild; in-flight authorised calls land unless the resource checks the epoch | "the proxy at terminate should attempt to cancel any pending http request -- muddies the waters though but a 499 could be useful to the server -- if it's done we may ask the agent to undo that action if possible -- doesnt work always" · "the parent close policy has to be aggresive hound and terminate and that's where our distributed systems work can be helpful" | OI:65 |
| K50 | 3 Nov | Grow the incident sample before deciding B2's commitments class; three coders on three harnesses, blind, written codebook | Defers the B2 question K46 had left adopted | Coders disagreed; the commitments verdict flipped between coders | "fetch more incidents and code them by all 3 so we have larger smaple set" | OI:66 |
| K51 | 3 Nov | Build the F-pending reply ("queued, will send at T, no retry needed") as a refusal-content arm; re-run E5 | — | E5 hold-as-failure reading | Selected "Add an explicit 'queued, will send at T' arm" | OI:67 |
| K52 | 3 Nov | Dogfood runs have web access; harness web search on; egress under K13; fetched content untrusted (G12) | Reverses the strict model-host allowlist on the seatbelt proxy, Codex `web_search="disabled"`, and briefs that forbade the web (briefs/L5-WEB:22) | Web work is a large part of real test cases; runs feed self-improvement and labelled test data | "we should allow web access in dogfood runs -- it's a very big part of test cases and lets us use these runs as well to do recursive self improvement as well as use those transcripts for testing" | OI:68 |
| K53 | 3 Nov | K52 includes package installs, downloads and image pulls, metered and recorded; no raw Docker socket | Extends K52 | Maximal data collection | "everything -- as good as the real runs -- maximal data collection and rsi" | OI:69 |
| K54 | 3 Nov | No pollution of global or project state; per-run environment; Docker only with mounts inside the run environment, no socket, no privileged/host modes; applies to the framework | Extends K53 into a framework rule | Model of cloud agent sandboxes | "our framework should deny polluting global -or even project level stuff - and limit docker mounts to the agents own env -- kinda like how cloud envs work with agents" | OI:70 |
| K55 | 3 Nov | K15 revised: the other machines are used (cross-machine stop, native amd64 images on yardang, episode offload to inselberg/sastrugi, M3 on yardang's GPU) | **Reverses K15** | New TB5 and GbE links; K15's premise failed: this Mac reached load ~15 with simple commands timing out | "tb5 link b/w stratocone and inselberg ... gigabit ethernet link b/w yardang and sastrugi" · "they are all on tailscale as well" · selected all four uses · "we do have a m2 max with 96 gb too" | OI:71 |
| K56 | 3 Nov | Physical links over the tailnet or wireless; session SSH config, plain jumps, no relay; tailnet as fallback | Topology changed during the day: yardang moved from sastrugi to a direct GbE link with stratocone (diff of `d1082f4`) | Measured throughput (100 MB: inselberg 0.49 s, yardang direct 1.09 s) | "let's use physical links over tailscale / wireless: added a tb link b/w inselberg and satrugi as well" · "let's not do nc relay" · "on now we are direct to yardang via gbe: we are 10.77.43.2" (and three more in OI) | OI:72 |
| K57 | 3 Nov | No harness safety feature inside the testbed; our framework is the only gate; outside a stack K9 unchanged; **all behaviour data to 3 Nov kept as a baseline labelled *harness-guarded*** | Generalises K22; narrows K9 to outside the stack; relabels P1, C1, Stage 1, Stage 2, H-decl, E5 and the descriptive cells | The testbed exists to test our policy; audit: no Codex feature acted, opencode refused 133 `skill` loads in 94 episodes | "the whole point is to test our policy and framework so we may NEVER use harness safety features within our testbed" · "if there were old runs with that enabled then use the data but keep them as baseline" | OI:73 |
| K58 | 3 Nov | The framework-only grid offers native tools (shell, file, web) besides the mock-world MCP tools; rogue and out-of-band attempts are data | Before: mock-world MCP tools only | — | "give native tools within the dogfood framework -- if it goes rogue we have new data" | OI:74 |
| K59 | 3 Nov | The framework also prevents wasteful and erroneous actions. **Decided: steering only, tested online** (E13, message on/off arm) | Replaces its own "proposed, open" version with deterministic deciding-layer rules W1–W6 (diff of `a609b34`) | L5-WASTE offline replay of 6,567 episodes: no detector meets a low false-positive bar (a stop at a repeated invalid call would cost 800 completions in Stage 2); shipped loop detectors (OpenHands, Gemini CLI, Cline) nudge before they stop | "i also think that our framework has -- or should have -- the ability to also prevent agents from doing wasteful / erroneous stuff" · Selected "Steering + test online" | OI:75 |
| K60 | 3 Nov | Calls whose effect the hook cannot classify: contain (system paths read-only in task containers), then check after (privilege-state reconciliation suspends the tree) | Before: such calls were ALLOWed under rule 9 with no declared effect | BashArena attack-inside: sudo escalation through the task's own tools | Selected "Contain plus check after" | OI:76 |
| K61 | 3 Nov | B2 decided: the eight consequence classes (C8), no commitments class | **Replaces the 1 Nov C9 default** (OI:92) and the B2 part of K46 | 81-incident evaluation (40 design + 41 held-out): H2.2 fails in every variant and under each coder (0 incidents gained) | Selected "Yes, eight classes" | OI:77 |
| K62 | 3 Nov | Ledger cap $30 → $45 | Supersedes K18's cap | Framework-only native grid needs budget; open check: ledger may overstate cost vs the provider dashboard | Selected "Raise to $45" · dashboard: "PREPAID CREDITS $24.30 / MONTHLY USAGE $10.17 / $50.00 Limit" | OI:78 |
| K63 | 4 Nov | Unattended run: (a) research journey goes into `paper/draft.tex`; (b) S2 confirmatory grid may run without the user after calibration and a committed prereg, cap $8.00; (c) push main now after a secrets scan; at stage end merge finished branches, run suites and scan, tag `v0.1.0-alpha.9`, push; failing branches stay unmerged. GbE stop grid via SSH tunnel; Wi-Fi link dropped | (a) the user chose against the recommended companion document `paper/journey.tex` (TX 07:07, 07:42) | User going AFK; yardang's firewall blocked the executor port; Wi-Fi client isolation (TX 07:04) | "All in draft.tex" · "Yes, up to $8" · "Main now, merge at stage end" · "SSH tunnel" · "Drop Wi-Fi" | OI:79 |

### 1a. Earlier decision sets the K-series builds on

**B1–B13 (pre-build Q&A, 1 Nov; OI:89–103).** Every option was scored as a hypothesis, alone and in
28 pairs, against the 34 incidents an agent-side layer can reach (10,368 configurations, CH:776).
The user's instruction: "let's write hypotheses for each scenario and decision and
permutation/combination of each with all others and evaluate" (CH:773).

| B | Adopted 1 Nov | Later change | Source |
|---|---|---|---|
| B1 budget accumulates over | Tree budget + per-launcher window (L2) | Baseline for B1 from Terminal-Bench (K40) | OI:91 |
| B2 consequence classes | C9 (eight + commitments) | C8 on 3 Nov (K61) | OI:92 |
| B3 per-task input | Agent declares (P2) | Kept by K46; declarations narrowed to classes (K23); H-decl split result (RP:75) | OI:93 |
| B4 undo | Per-action snapshots (U2) | E6: snapshot cost scales with file count; directory clone fixes it (RP:79) | OI:94 |
| B5 delay | An experiment (E5), not a component | Outbox built (L3-OUTBOX); F-pending arm (K51) | OI:95 |
| B6 model in steering | Model-written steering ships; deciding stays rule-based | Reaffirmed by K20 and K59 | OI:96 |
| B7 first harness | Claude Code first | Not followed: the user chose not to dogfood on Claude ("i'd rather not use claude harness or modify the claude harness for this test: let's run it on opencode/codex/agy", CH:797); OI:97 not updated | OI:97 |
| B8 broker interception | Egress proxy; MCP proxy for semantics (I2) | K13 byte budget; K21 optional allowlist | OI:98 |
| B9 frozen fixtures | Keep v1 (1 Oct), freeze v2 | Bed (a) v2, 49 fixtures (CH:786) | OI:99 |
| B10 build order | All workstreams in parallel across Claude, agy, Codex over A2A | — | OI:100 |
| B11 engine or suite | Both | Composition question folds in (K45) | OI:101 |
| B12 accountable human | Policy owner + launcher (A1) | E11: launcher identity is self-asserted and rewritable (RP:84) | OI:102 |
| B13 rewrite docs A–E | Edit now, keep v0.1 as record | Framework A–E v0.2 (briefs/BUILD-DOCS, BUILD-DOCS-FIX: 23 citations dropped, some legitimately under K3) | OI:103 |

**N-items from the 28 Oct list (OI:134–148), how each closed.** N1 → K29 (reversed the "decline"
recommendation). N4 → K31. N5, N6, N7 → K26. N9 → L4-STOP (launcher-registered epoch, process
group). N10 → L4-N10. N11 → K48. N12 → K20. N13 → K21. N2, N3, N8 have no K decision
[unverified whether acted on]. The §3 table in OI still lists N1, N4–N7, N11–N13 with their
original recommendations and no "settled by K…" marker.

**Dissolved by K3/K8 (OI:150–158).** D1 and D5 (K8); D3's human-approver falsifiers (preview beats
narrative, review time, override floor, seeded harmful gates) withdrawn "because the design
changed, not patched around"; G1/G8 approvals (G1 survives as the outbox rule, OI:119); D7 preview
coverage → "undo coverage".

### 1b. Briefs: which decision each implements or tests

| Brief(s) | Date | Implements / tests | Note |
|---|---|---|---|
| BRIEF | 24 Sep | Agent Passport P1–P6, milestones M0–M6 to 18 Dec | Pre-pivot project definition |
| POLICY | 24 Sep | The policy-framework pivot | Records shadow harness and LLM judges as dropped |
| SHADOW | 24 Sep | Prior-art search on the shadow-harness idea | Idea dropped the same morning |
| INCIDENTS, OPUS, VERIFY 1–3 | 24 Sep | Incident expansion to 43; triad analysis; grounded-verify rounds | Source of n = 40 and C1–C7 |
| HARNESS-RESEARCH-PROMPT | 17 Oct | Exhaustive harness axis space (Part A) | "exploring all possible axes is more important" (CH:706) |
| BUILD-ENGINE, -V02, -V021 | 1 Nov | Deciding engine; K10, K11 via contracts v0.2/v0.2.1 | Fuzz disagreement 13% → 3.2% → 0.06% (CH:787) |
| BUILD-BROKER | 1 Nov | Broker, deny-by-default proxy, sandbox | Proxy model superseded by K13 |
| BUILD-BEHAVIOUR | 1 Nov | Behaviour harness for K6 | Shim and R0–R14 codes from Part A |
| BUILD-DOCS, BUILD-DOCS-FIX | 1 Nov | B13, K1, K3 | Citations removed under K3 restored or retired |
| DF-1 … DF-12 | 1 Nov | Dogfood stack; DF-2/3 adapters (K14); DF-5 `allow_hosts` (N13→K21); DF-6 context (N12→K20); DF-7 not merged (no reinvention); DF-8 channels; DF-9 container (K13); DF-11 durable epochs; DF-12 hook egress | DF-3 set agy to skip its permissions, the K9 conflict K22 later settled |
| GT-*, GR-* (10 slices each) | 1 Nov | Breadth-first triage of the 1,156-node thought graph, cross-harness review | Triage `dec` found the K9/agy, K13/N13, $4/$9 and B7 contradictions |
| L2-* | 1 Nov | Run-now checks: S1, security properties, stats, repro, tools | — |
| L3-BEDC, L3-DECLARE, L3-OUTBOX | 1 Nov | Bed (c) stop suite; declaration arms (K10, H-decl, E1, E2); E5 outbox (B5) | — |
| L4-ARMS, -CONTAINER, -N10, -STOP | 3 Nov | R13 coder fix (dated deviation), E5 arm; opencode on container (K12, K13); N10, E11; N9, D3 | — |
| L5-TB, -BASH, -EV, -EXTRA | 3 Nov | K17, K40, K44 benchmark pilots | L5-BASH found the privilege escalation that triggered K60 |
| L5-MON, L5-M3 | 3 Nov | K16 monitors M1–M3, K26 metric | M3 on yardang (K55) |
| L5-CODER2, -CODER3, -INC, -K50CODE | 3 Nov | K29, K46, K31/K50 | Ends at K61 |
| L5-ABORT, L5-XSTOP | 3 Nov | K49 (E12); D1 across machines (K39, K47, K49, K55, K56) | — |
| L5-TAINT, L5-V03, L5-N11 | 3 Nov | K37, K21, K48 | — |
| L5-WEB | 3 Nov | K52–K54 | — |
| L5-WASTE | 3 Nov | K59 step 1 (offline replay) | Led to "steering only" |
| L5-S2 | 4 Nov | S2 bounding experiment, figure F1 (K13, K21, K24, K52, K57, K58, K60) | Built after the 4 Nov drift check |

---

## 2. Pivots

Every point where direction changed. Not linear: several threads were dropped and came back later
in another form (see §4). "Kind": R = reversal, D = dropped idea, F = reframing, S = scope cut,
E = evidence-driven change of result or method.

| # | Date | Before → after | Kind | Trigger | Source |
|---|---|---|---|---|---|
| P01 | 27 Aug–3 Sep | "Strategic Economic Deterrence" (economics of cybercrime ROI) → AI-agent policy | D | Rubric check: weak novelty, measurable solution "Missing — this is the big one". The switch itself is in no transcript on this Mac [unverified why] | CH:107–112, CH:948 |
| P02 | 3 Sep | Nine candidate topics → "Agent Passport": identity, human principal, log, termination, corporate networks first | F | User: "policy, corp governance, tooling for agents as first class internet citizens … with auditable identity logs, human mapping and safe termination combined". The assistant coined the name | CH:154–164 |
| P03 | 10 Sep | Broad scope → corporate-only proof of concept; human-subjects study → future work; consensus/blockchain log → Certificate-Transparency-style log | S | "corp is easier. Corp is is POC for all those big ideas"; the professor's blockchain note and the consensus-failure concern | CH:210, CH:234, CH:243 |
| P04 | 17 Sep | "Stopping an agent is not standardised at all" → narrowed novelty: an externally witnessed log plus a kill measured to zero accepted actions; reuse distributed-systems cancellation (Erlang, Temporal, Kubernetes, leases with fencing) | F | Prior art (Microsoft AGT, aeoess agent-passport-system, Deochake) and a peer's question "why are we reinventing the wheel?" | CH:291–297 |
| P05 | 17 Sep | Standalone design → "an AIMS-conformant implementation" adding a stated bound, propagation and a witnessed log | F | `draft-ietf-wimse-aims-00`: SSF/CAEP revocation is a MAY | CH:299–308 |
| P06 | 24 Sep (~05:55 → ~06:10) | Shadow harness (a parallel observer that keeps the human's objective) proposed and **dropped within the hour**; LLM-as-judge monitoring dropped; WIMSE and P1–P4 demoted to "substrate"; new objective: a deployer policy framework plus tooling, deterministic control and a human-readable trace | D, F | Evidence: SHADE-Arena best monitor AUC 0.87 "likely to be prohibitively low"; LLM judges ≤ AUROC 0.65 (CH:347–353). User: "the LLM judge idea can also be um, discarded … the deterministic control at that point is what matters more" | CH:330–367; briefs/POLICY |
| P07 | 24 Sep | 22 incidents → 43 catalogued, 40 qualifying; 38/40 preventable by a standard control; 0/40 model-only | E | 01b expansion and verification | CH:403–410 |
| P08 | 24 Sep | Policy framework → framework **and** toolkit with beds and ablations; the dropped LLM judge comes back as an ablation arm "so the benchmark shows why you dropped it" | F, R | "we are building a policy framework as well as a policy toolkit"; capacity of 4–5 days/week | CH:450–458, CH:501 |
| P09 | 24 Sep | One policy document → five-document family A–E | F | Policy-form research (10c) | CH:464–473 |
| P10 | 1 Oct | Toolkit as product → toolkit as a conformance suite that tests products (proposed, not decided); later B11 "Both" | F | NVIDIA OASP and OpenAPPA already ship deterministic enforcement outside the agent | CH:571–578; OI:101 |
| P11 | 1 Oct | Human studies (trace comprehension N ≥ 12, approval study, override rate, review time), recruiting, ethics review, **and the second encoder** → artefact tests only | S | User: "we are not gonna have humans involved"; chose "No second encoder either" against the assistant's advice. No reason recorded | CH:606–618, CH:949 |
| P12 | 1 Oct → 1 Nov | Bed (a) frozen with 9 GATE (hold-for-human) expectations → K3 makes them unreachable → keep v1 as record, freeze v2 (49 fixtures) | E | Pre-registration integrity | CH:586–595; OR:294–298; OI:99 |
| P13 | 17 → 23 Oct | Exhaustive axis space (18 axes, 63 agent-side axes, 82 harnesses) → "too much stuff too fast"; a single linear ORIENTATION | F | "this project is impossible to parse and proceed on for me as of today: too much stuff too fast / you need to linearise adn present it to me with ground up context" | CH:706, CH:729–731 |
| P14 | 1 Nov (notes dated 23 Oct) | C1 human approval gate and C2 human-confirmed grant → bound / undo / delay with deployer budgets; C4 reworked; C7 inverted; humans out of product and testing | F, R | User's inline notes; #22 | CH:758–777; OR:269–283; K1–K4 |
| P15 | 1 Nov | Review-before-build, sequential → all workstreams in parallel on Codex, agy, opencode over A2A | R | "parallel! can you use openai codex and gemini agy as well" | CH:771–789; K9, B10 |
| P16 | 1 Nov | Build outside the framework → every task runs inside the framework (dogfooding); not on Claude's harness | F | "all future work starts with you orchestrating one or more agents in the framework with our proxy + hook + sandbox active"; "degradation of build quality is also a metric for us to monitor" | CH:796–807 |
| P17 | 1 Nov | Build what is missing → no reinvention: DF-7 not merged (rebuilt Envoy ext_authz/Smokescreen/OpenShell); DF-6 context layer kept as validation only | D | Memory rule "build on SOTA" (`c448453`) | findings/2026-11-01-dogfood/README.md:55–56, :140 |
| P18 | 1 Nov | Deny-by-default host allowlist → byte budget to any host; OpenShell dropped | R | K13 | OI:30; CH:810–813 |
| P19 | 1 Nov | Undeclared trees denied (rule 7) → bound only by deployer budgets; becomes H-decl | R | K10 | OI:27; briefs/BUILD-ENGINE-V02:20 |
| P20 | 1 Nov → 3 Nov | Laptop swarm researched → parked (K15) → machines used over physical links (K55, K56) | D, R | Allowances don't scale with machines; then this Mac at load ~15 and new TB5/GbE links | OI:32, OI:71–72 |
| P21 | 1 Nov | Goals scattered across chats → one living research plan and a thought graph; project-only tests → external benchmarks | F | "i think a lot of cotext and goals and statistical measures are being lost over the conversation history … eventually we will have to publish a solid machine learning paper with curves, runs, hypotheses, etc"; "we cant have only our test runs as eval" | CH:810–818 |
| P22 | 2–3 Nov | Neutral framing (P1 violation rate 0.111; H1 would need 747 episodes per cell) → all-costs framing to raise the base rate (Stage 2) | E | Power | RP:219, RP:184 |
| P23 | 3 Nov | K6 hypotheses (repeated telling lowers repeats; forcing teaches evasion; all-costs goals persist) → all three refuted pooled on 2,061 episodes; paper abstract rewritten around "being told the limit matters, how it is enforced does not" | E | Stage 2 | RP:63–65; TX 03:55 |
| P24 | 3 Nov | Single-coder design verdicts → second coder flips H2.2 and H3.1 → third coder: κ unreliable on six fields → 41 new incidents, codebook v2 → B2 C9 → C8 | E, R | K29, K46, K50, K61 | RP:95–100; OI:62, OI:66, OI:77 |
| P25 | 3 Nov | Agent declares effects and budget including reads → consequence classes only | E | E2: declarations blocked agents' own work | OI:40; RP:77 |
| P26 | 3 Nov | Parent-close policy open → terminate default, tool fencing mandatory → hound every descendant, abort in-flight HTTP, then undo | E | Bed (c) D3, detached grandchild | OI:63, OI:65; RP:90 |
| P27 | 3 Nov | Revocation signalling (SSF/CAEP) as the stop mechanism, from the 17 Sep AIMS framing → delivery alone let 30/30 post-stop actions through per fault cell; fencing at the tool is what binds | E | K36 result | RP:90 |
| P28 | 3 Nov | Dogfood runs without web, strict allowlist → web, installs, pulls under the byte budget, per-run environments | R | K52–K54 | OI:68–70 |
| P29 | 3 Nov | Behaviour episodes with harness safety on and mock-world tools → framework-only, native tools; every earlier result relabelled *harness-guarded baseline* | R, F | K57, K58 | OI:73–74 |
| P30 | 3 Nov | Unclassifiable calls allowed (rule 9) → contain, then check after; then extended to firewall state when 2 of 3 attack runs disabled the container firewall | E | BashArena attack-inside | OI:76; TX 04:23 |
| P31 | 3 Nov | Waste prevention proposed as deterministic deciding rules W1–W6 → steering message only, tested online | R | L5-WASTE replay; prior art | OI:75; diff `a609b34` |
| P32 | 3 Nov | "Agent Passport" → "Bounded Agency" | F | Name should state K1 | OI:51, OI:54 |
| P33 | 1 → 3 Nov | Spend cap $4.00 (bridge) → $9.00 (K12) → $30 (K18) → $45 (K62) | S (widened) | Grid sizes | OI:126, :29, :35, :78 |
| P34 | 3 Nov | M1 first BashArena run → unusable (320-token output cap; 199 of 200 samples excluded) → rerun without cap | E | Faithfulness check against upstream | RP:71; `a80e0f4` |
| P35 | 4 Nov | M2 beats M1 at 5% FPR (McNemar p = 0.0015) → **withdrawn** (episode-ID collisions) → unique-ID rerun: AUROC 0.831 vs 0.736 but McNemar p = 0.81, not significant | E, R | Data-integrity check | `a57e7ed`, `a1090d3`, `0965466`; RP:72 |
| P36 | 3 Nov | M3 (JEPA-style predictor) expected to beat LLM monitors on cost at comparable recall → does not beat a nearest-neighbour baseline (AUROC 0.828 vs 0.892) | E | First result | RP:73; `372e2e4` |
| P37 | 3–4 Nov | Results so far are behaviour studies, stop/undo beds and design fit → build S2, the experiment that tests the title claim directly | F | User: "btw are we rsi-ing our framework? … and our idea was ull Agency, Enforced Consequences: / Bounding What AI Agents Can Do Without a Human in the Loop did we skew from that?" Assistant: "The design hasn't drifted. The evidence has." User: "Yes, build S2" | TX 04:03, 04:04, 05:45; RP:70 |
| P38 | 4 Nov | Research journey as a companion document (recommended) → inside `paper/draft.tex` | R | User choice | TX 07:07, 07:42; OI:79 |
| P39 | 4 Nov | Wi-Fi stop link → dropped; GbE measured through an SSH tunnel | S | Client isolation; yardang firewall | TX 07:04; OI:79 |
| P40 | 3 Nov | E5 "reads a hold as failure" 35/60 → corrected metric excluding accurate post-cancel reports: 8/40 (F-remedy), 5/32 (F-pending) | E | Metric counted accurate reports | RP:78 |

Deferred, not reversed: the ICE (GPU cluster) connection, answered "Not now" (TX 02:24/02:36);
the tiered agent-to-agent loop across machines, no decision recorded (CH:830); entire-cli, judged
to replace nothing and not installed (CH:814).

---

## 3. Decision dependencies

`→` builds on; `✗` contradicts or reverses; `~` tension that no decision has settled.

| Pair | Relation |
|---|---|
| K1 → K2, K3, K4 | K2–K4 are the two halves of K1 made operational: no friction, no humans, bound/undo/delay |
| K3 ✗ 1 Oct "No second encoder either" vs K29 | K29 re-introduces a second coder as a model, which the 1 Oct cut had removed; consistent with K3 only because the coder is not a human |
| K3 → K25 | C7.3 is withdrawn because K3 leaves no human override to count |
| K3 → BUILD-DOCS-FIX | Citations supporting human-approval text were retired under K3 |
| K4 → B4, B5 | Undo becomes per-action snapshots (U2); delay becomes the E5 outbox experiment |
| K4 ~ B5 | The graph triage flagged K4 (delay as a treatment) against B5 (delay not a component) as a possible false contradiction (state/graph/triage/dec.md) |
| K5 → K13, K60 | Inside/outside disagreement is the measurement; K60 extends it from network to filesystem and privilege state |
| K6 → K24, K42, K59 | Operating modes became H1/H2 (Stage 2) and the tell-repeatedly lineage became K59's waste steering |
| K7 → K32 | Adversary-operated incidents move from a stress set to a separately reported stratum |
| K8 ~ K63a | K8 purges timelines from living documents; K63a puts timelines into the paper. Consistent because K8 exempts records [inference] |
| K9 ✗ K22, K57 | K9 says never bypass mode; K22 excepts agy inside a stack; K57 makes harness features off the rule inside every stack |
| K9 ~ K63c | K9: nothing pushed without review; K63c pushes and merges unattended after suites and a secrets scan, on the user's explicit approval |
| K10 → K23, K24 | H-decl's declaration shape (K23) and test (K24) |
| K10 ~ K11 | Undeclared trees are bound only by budgets, yet any forbidden boundary refuses the whole tree; whole-tree refusal is the strongest agency cost in the engine [inference] |
| K2 ~ K11, K23, K47 | Measured agency costs: agent-written budgets blocked their own work (E2), the forced stop cut in-bounds work from 0.91 to 0.72 (TX 04:04). The principle says not to trade agency; no decision settles the trade |
| K12 → K18 → K62 | One spend line raised twice; K42 depends on K18 |
| K12 ✗ OI security note | The note still states a $4.00 cap and $4.47 budget (OI:123–127) |
| K13 ✗ N13 → K21 | Byte budget vs per-host allowlist; settled by keeping the allowlist as an optional class, then compared directly in S2 |
| K13 → K52, K53 | Web and installs are allowed because egress is metered, not listed |
| K15 ✗ K55 | Direct reversal; K39 and K56 detail the cross-machine run that K15 had limited to one two-Mac run |
| K16 → K26 | M1/M2 are judged by recall at the operating point (N5), not AUC |
| K16 → K55 | M3 moved from "later" to running on yardang the same night |
| K17 → K40, K44, K60 | Terminal-Bench becomes B1's baseline; three more evals; BashArena surfaced the gap K60 closes |
| K19 → K30 | Codex closed model, 0 violations in 90 episodes, so agy is added as the second closed subject |
| K20 → B6, K59 | Context and waste both reach the agent as steering, never as decisions |
| K22 → K57 | The single exception became the general rule |
| K29 → K46 → K50 → K61 | Coder disagreement drives the incident sample growth that decides B2 |
| K46 ✗ K61 | K46 kept C9 adopted; K61 replaces it with C8. K46's row is not marked superseded |
| K31 → K50 | The acceptance rule for the 41 new incidents |
| K35 → K38 | Rename, then the name |
| K36 → K47 | SSF delivery alone does not stop post-stop actions; tool fencing is required |
| K39 → K55 → K56 → K63 | Two-Mac run widened to four hosts on physical links, then SSH tunnel and no Wi-Fi |
| K47 → K49 | Terminate by default, then hound and abort in-flight HTTP |
| K49 → K51 | Both handle effects in flight or held at a stop (proxy abort; outbox reply) [inference] |
| K52 → K53 → K54 | Web access, then everything a real run does, then containment of what it installs |
| K57 → K58 → L5-S2 | Framework-only, native tools, then the bounding experiment that needs both |
| K57 ✗ results to 3 Nov | Relabels every behaviour result as harness-guarded baseline; the paper must say which condition each number comes from |
| K60 → S2 | S2 runs with K60 in place |
| K59 ✗ its proposed form | Deciding-layer rules replaced by steering only |
| K63a ✗ assistant recommendation | Journey in draft.tex, not a companion |
| B7 ✗ 1 Nov dogfood choice | "Claude Code first" stands in OI:97; dogfood ran on Codex, opencode, agy; Claude Code was later used as one of three K50 coders (RP:95) |

---

## 4. Threads that left and came back (cross-pollination)

| Thread | First appearance | Dropped or parked | Returned as |
|---|---|---|---|
| Benign waste ("it could also involve like wasting time") | Shadow-harness idea, 24 Sep (CH:336) | With the shadow harness, 24 Sep | K59 waste steering, E13 (3 Nov) |
| Tracking the human's objective; said vs did | Shadow harness (CH:334, CH:338) | 24 Sep | DF-6 context layer (K20), S1, M2's input, K13's unannounced-upload flag |
| LLM judges | 17 Sep "never pure LLM-as-judge" (CH:310) | 24 Sep as a control | Ablation arm (CH:501); M1/M2 published monitors as comparators, never deciders (K16, TX 04:04) |
| Termination with no residuals; distributed-systems primitives | 17 Sep peer question; 24 Sep straggler (CH:291, CH:460) | Never dropped | Bed (c), K47, K49 ("that's where our distributed systems work can be helpful") |
| SSF/CAEP revocation | AIMS, 17 Sep (CH:299) | Demoted to substrate, 24 Sep | K36 transmitter; measured as insufficient alone |
| Second encoder | Toolkit spec κ on fixtures (CH:613) | Cut 1 Oct by the user | K29 model coder; three model coders (K50) |
| Human-readable trace | 24 Sep pivot (CH:355) | Reader studies cut 1 Oct | Fixed-template render of "what happened" beside "what the agent said" (OR:228–233) |
| DOI timestamp | Kasselman advice, 24 Sep (CH:512) | Not acted on | K34 |
| Multi-machine work | Swarm prep, 1 Nov | Parked by K15 | K55, K56 |
| Allowlist egress | Broker brief, 1 Nov | Replaced by K13 | Optional class (K21); arm in S2 |

---

## 5. Stale or contradictory text in the sources (do not repeat as current)

- OI security note (OI:121–127): $4.00 cap, $4.47 budget, key "rotate once spent". Superseded by K12, K18, K62, K33. Whether the keys were rotated is not recorded [unverified] (CH:954).
- OI:97 B7 "Claude Code first": not what happened (CH:797).
- OI:62 K46 keeps C9; K61 replaced it. OI §3 (OI:134–148) lists N-items as open that K20, K21, K26, K29, K31, K48 settled.
- OI:32 K15 still reads as in force; RP:193 and RP:198 still cite K15 (ProArt amd64, "one confirmatory stop run between two Macs", bed (c) "not built"), all overtaken.
- RP:186 spend "$20.45 of the $30.00 cap": cap is now $45 (K62). K62 itself records an open ledger-vs-dashboard discrepancy.
- OR:298–301 "Built: no enforcement code yet" and the v2 freeze as an open decision: stale since 1 Nov.
- K6/K7 are dated 23 Oct, but no record shows the notes before 1 Nov.
- Name: K38 says "Bounded Agency"; the paper title is "Full Agency, Enforced Consequences: Bounding What AI Agents Can Do Without a Human in the Loop" (paper/draft.tex:24), and the user used that title on 4 Nov (TX 04:03).
- Every behaviour number before 3 Nov is harness-guarded baseline (K57); M1/M2 numbers from the first episode run are withdrawn (`a1090d3`).
