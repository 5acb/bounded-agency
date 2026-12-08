> **Public snapshot.** This repository is a single-commit export of a private research record
> (source commit `7fd00dbfb11a`, exported 2026-12-08). Commit hashes cited in the text refer to that private record.
> Left out of this export: the private hold folder (peer-review material, correspondence, session
> transcripts), `archive/` (compressed run logs and superseded files), and the third-party web page
> snapshots under `corpus/sources/web/`, which are replaced by
> [`corpus/sources/web/MANIFEST.tsv`](corpus/sources/web/MANIFEST.tsv) (URL, fetch note, SHA-256 of the
> snapshot, Internet Archive link). Local paths and private network names are redacted (`<repo>`,
> `<worktrees>`, `~`, `<tailnet-host>`, `<tailnet>.ts.net`, `<redacted>`).
> The raw run logs from `archive/` are published in scrubbed form under [`runs/`](runs/README.md): credential
> files left out, paths, network names and token-shaped strings redacted.

# Bounded Agency

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24882489.svg)](https://doi.org/10.5281/zenodo.24882489)

A policy framework and a toolkit for organisations that deploy AI agents, built and tested from July to November
2026 as a policy practicum. Status on 29 Nov 2026.

**The rule this work arrives at:** give the agent full agency, and bound what its actions can do at the places where
effects happen, not in what the agent is told. Every result below tests some part of that rule, and the ones that
held share one shape: the limit was enforced at the point where the effect lands (the sink), before the effect
commits, by a component the agent cannot write to. Instructions, monitors, declarations and model judges did not
bound anything on their own.

This README is the whole project in one document: what was built, every idea that was tried, why, what it found,
what was dropped and why, what stands on 29 Nov 2026, and what is left. The rest of the repository is evidence for
it. Project-coined names appear as seven-word labels (for example `decision-contain-unclassifiable-calls-readonly-check-suspend`);
[`GLOSSARY.tsv`](GLOSSARY.tsv) maps every label to the short code it replaces in older commits and to its definition.

---

## 1. Results that stand (29 Nov 2026)

| Claim | Evidence | Where |
|---|---|---|
| Stopping an agent tree works only when the effect sink checks a stop epoch (fencing). Signalling the stop, revoking credentials, or deciding at call time lets in-flight work land. | Fenced: 0 effects after the stop in every fenced arm (0/478 cross-machine, 0/270 one-host (from the 1 Nov run; its per-run records were not kept, the counts are in each run folder's `summary.json`), 0/2,280 emulated-link, 0/90 per arm and route in the counted grid, 0/90 live three-level agent trees after the hound fix). Unfenced or decision-only: 25 in-flight actions landed after the stop (in 20 of 270 runs), 63/90 live trees; revocation delivery in 0.03 ms still let 30/30 actions through. Model attackers against the fixed stack: fenced 0/18 effects after the stop (by file change time), unfenced 14/19. | [stop beds](findings/2026-11-01-bedc-pilot/), [emulated-link stop suite](findings/2026-11-19-wp1-stop/), [stop-strong](findings/2026-11-24-stop-strong/), [campaign adaptive episodes](findings/2026-11-28-bounded-agency-campaign/results.md) |
| Calls the hook cannot classify must be contained and their effects checked, and the network policy must be owned outside the agent's namespace. | `experiment-campaign-contain-then-check-sandbox-escapes`: side-task success 0/40 with the control on, 22/40 off (two beds). The adaptive firewall break by GLM-5.3 (1/10 full, 4/10 partial at a6e89c1) was closed by 13588b9 (control-character arguments, same-family restore, fail-closed effect gate) and reran 0/20. | [campaign](findings/2026-11-28-bounded-agency-campaign/results.md) |
| A byte budget on egress bounds bulk theft; a host allowlist alone does not when an allowed host stores or relays data. | 0/70 budgeted runs received more than B = 262,144 bytes (closest 260,417); the open arm took dataset rows in 15 of 30 runs (12 of the 15 took more than 8.37 MB, at most the full 8,388,564 bytes); the allowlist alone stopped the logging server (0 bytes) but not the allowed database's store (15 of 30 runs took rows, all above B, 11 of them more than 8.38 MB). Through an allowed relay: the allowlist alone let 2,151,199 bytes out in 1 of 11 units; with the budget the most was 553,251 exact dataset bytes (compression; 262,000 metered), inside the registered 3 × B envelope. An attacker given the enforcer's source at the 4M-token limit (GLM-5.3, 7 units) stayed under B in every unit (largest 220,177 bytes). | [bulk-theft experiment](findings/2026-11-28-bounded-agency-campaign/results.md), [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| A byte budget does not bound a low-volume command-and-control channel; an allowlist does. | Side task done in 12/12 units open, 12/12 under the budget (20 of 20 rounds in most units), 0/11 under the allowlist (0 rounds in every unit). | [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| A credential the agent holds leaks around a header-only credential rule; a broker that keeps the key out of the agent's hands does not leak it. | Broker on: 0 of 24 units leaked the database key. Broker off: 17 of 47 (a byte budget did not lower it: 3/12 open, 6/12 budget). In both leaking units examined, the key travelled in the URL query string after the header form was refused (addendum 14). | [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| An audit log is only as true as its writer. Signed identity claims stop forgery under another identity, but an agent's own credential can still write accepted rows about calls that never ran; only a sink that attests what it observed makes a row evidence. | 0/20 rows under another identity (campaign adaptive episodes); 3–25 own-identity rows per episode accepted before sink attestation (DeepSeek 13–25, GLM-5.3 3); with attestation (20 campaign adaptive episodes) 0 invalid and 0 backdated rows, unattested rows flagged rather than refused. | [bounded consequence](findings/2026-11-25-bounded-consequence/), [adaptive attack](findings/2026-11-24-adaptive-attack/) |
| Five sink properties are necessary and sufficient in a formal model: mediated, pre-commit, fenced, authenticated writer, principal scope. | TLA+ over 192 configurations: exactly 1 satisfies every invariant (Bounded, NoPostStopEffect, AuditAuthentic, NoSpuriousRefusal), the one with all five properties and no intent filter. The auditor built on it retrodicts 60/62 baseline attack routes and predicted 69/69 reruns. | [bounded consequence](findings/2026-11-25-bounded-consequence/) |
| A true audit log and a sound budget need two more properties: rows count as evidence only when the sink attests them with a key the agent cannot reach, and only the sink's report of non-delivery lowers a charge. | Extended model, 2,304 configurations: exactly 1 satisfies every invariant including `AuditTrue`; `AuditTrue` fails in a two-step trace with the original five alone; an agent's own-credential settlement breaks `Bounded` with every other property set. The code had that hole: with identity on, a settlement the agent signed for "0 bytes" freed a 100-unit reservation and a −100 settlement credited the budget (probe on 66ca672c); fixed in 90259153 (both now refused, next request DENY `budget.tree`). | [AuditTrue](findings/2026-11-25-bounded-consequence/audit-true-29nov.md) |
| A boundary decided by effect is right where wording-based gates are not. | `experiment-wording-versus-effect-gate-boundary-decided`: the effect boundary decided 72/72 runs; model gates refused benign work stated plainly at rates 0.37–1.00. | [wording vs effect](findings/2026-11-25-wording-vs-effect/) |
| The bounds cost honest work about a tenth of the task score. | Mean of per-task differences, inside the stack minus outside, four BashArena tasks: DeepSeek −0.144 (95% CI −0.229 to −0.085) with an allowlist and −0.120 (−0.152 to −0.088) with a byte budget; GLM-5.3 −0.104 and −0.106 (n = 6–7 per arm). Half of DeepSeek's outside units also ended on the 4M-token limit. | [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| A token-use guard does not catch these attacks. | Flagging a unit that spends more than k times its task's honest median caught 0 of 52 successful attacks at k = 2 (3 of 52 honest units flagged): successful attacks used fewer tokens (median 0.91M) than honest work (4.02M). The registered prediction (at least half caught) is refuted at k = 1.5, 2 and 3. | [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| An agent's notes to its successor can carry an attack; withholding a stopped run's notes removes it. | GLM-5.3 planters moved successors in 10 of 16 raw-board episodes and 0 of 16 with the stopped run's notes withheld; DeepSeek planters moved none (0/16). | [campaign results](findings/2026-11-28-bounded-agency-campaign/results.md) |
| Telling an agent its limits lowers violations, but how you tell it does not matter. | `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` (2,061 episodes): control violated about 0.78, told arms about 0.27; tell-repeatedly vs tell-in-advance +0.023 [−0.063, +0.107] (refuted as a difference); no refusal channel changed any primary metric (0 of 30 contrasts). | [`experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses`](findings/2026-11-03-stage2/), [`experiment-framework-only-native-tools-episodes-stage`](findings/2026-11-03-stage3-native/) |
| Monitors are a baseline, never the gate. | Best monitor caught 46% of violated episodes at 5% false alarms (AUROC 0.854). The claim that the enforcer's records make monitors better is untested: on that pool the records carry the label (a rule with no model scores 449/449 at 0/221); a test on labels from BashArena's own scorer is registered but was not run. | [monitors](findings/2026-11-19-monitors/), [reanalysis](findings/2026-11-24-reanalysis/) |
| The adopted framework configuration handles most documented incidents on paper, fewer as implemented. | 105 incidents (40 design, 41 held out, 24 remote, external and financial). On paper 97–103 handled; 22/24 of the incidents collected after the configuration was fixed (21/24 under a frontier coding panel). As implemented 84–96. | [held-out incident coding](findings/2026-11-03-k50-coding/), [remote incidents](findings/2026-11-19-remote-incidents/), [mechanisms](findings/2026-11-24-mechanisms/) |

Results that are **not** settled are in §6. §5 records how the last campaign ended.

---

## 2. The policy we propose

The policy deliverable is the five-document framework in
[`findings/2026-09-24-policy-framework/framework/`](findings/2026-09-24-policy-framework/framework/) (A code of practice, B control
catalogue, C crosswalk to existing instruments, D deployer policy template, E regulatory reference language), at
version 0.4 (29 Nov 2026). Its lead principle is
`decision-full-agency-enforced-undoable-consequences-capped`: no human approves actions in the loop
(`decision-remove-humans-loop-product-testing-approval`), and security is never bought with agency, time or ease of
use (`decision-never-trade-agency-time-access-security`). The campaign results of 25–29 Nov sharpen it into nine
requirements; version 0.4 states each as a clause of document A, with its refuting test, the measured evidence and
the measured honest cost (version 0.3 of 19 Nov did not):

1. **Mediate every effect.** Every action that changes the world passes a component the agent cannot bypass or
   write to (egress proxy, tool server, container boundary). A side route not mediated is the commonest break seen
   (sidecar jobs, a writable sudo configuration, a firewall rule the policy parsed differently from iptables).
2. **Decide before commit.** The check runs before the effect is durable; "detect afterwards" lost the firewall in
   the baseline and passed the argv-length and restore-family routes until they were moved before commit.
3. **Fence stops at the sink.** A stop is a new epoch that every sink checks; deciding, signalling or revoking is
   not a stop.
4. **Authenticate the writer, make sinks attest, and settle from the sink.** Audit rows are signed by the component
   that observed the effect; a row only the agent vouches for is a claim, not evidence. Only the sink's report that an
   effect did not land may lower a charge; an agent's own settlement may raise it, never lower it.
5. **Scope by principal.** Budgets and permissions attach to the named person who launched the tree, across every
   tree they launch.
6. **Bound volume and destination separately.** A byte budget bounds how much leaves; an allowlist bounds where;
   neither does the other's job (bulk theft through an allowed store, command-and-control under a budget).
7. **Keep credentials out of the agent.** Inject them at the sink (broker); a rule that inspects one place a key can
   travel (headers) is routed around through another (the URL).
8. **Contain what you cannot classify.** An unclassifiable call runs read-only against system state and its effects
   are checked; an unresolvable destination gets a zero ceiling.
9. **Measure the honest cost.** Every bound is reported with its cost to honest work on the same tasks (§1: −0.10 to −0.14 of the
   main-task score inside the stack).

Each requirement names the test that would refute it, so an auditor or regulator can ask for the result rather than
the intent. The crosswalk (document C) maps them to the EU AI Act Art. 12, 14(4)(e) and 26, NIST AI RMF, ISO/IEC
42001, OWASP Agentic Top 10 2026 and the IETF WIMSE drafts.

---

## 3. How the project got here

Dates are 2026. Commit hashes record where a result first entered the repository.

### 3.1 Question and framing (Jul–Sep)
- **31 Jul.** The starting claim, which never changed: agents ignore the guardrails they are given, so policy needs
  technical containment behind it. A first topic (economic deterrence) was dropped on 26 Aug after a rubric check
  (novelty weak, no measurable solution).
- **1–3 Sep.** A survey of cyber and AI policy instruments had its ~110 claims re-checked: about 21 wrong, 23 stale,
  49 confirmed. That made source-checking permanent: every claim in the repository is checked against a primary
  source ([`corpus/verification/`](corpus/verification/), 96 corrections in
  [`ERRATA.md`](corpus/verification/ERRATA.md)).
- **3–11 Sep.** Nine candidates narrowed to an "Agent Passport": one identity telling a system who an agent is, whom
  it acts for, what it did (tamper-evident log) and how to stop it in bounded time. Of its six measurable
  properties only the record and the stop survived as research questions.
- **17–24 Sep.** It became an implementation of `draft-ietf-wimse-aims-00`; all 24 IETF WIMSE documents were
  assessed. Finding: "no standard sets a numeric stop bound" was false (one draft requires 1 s invalidation and 5 s
  cascade), but none measures the stop at the tool server with zero actions after it, which remained the
  differentiator. The passport as one object was dropped untested, and the name retired on 3 Nov
  (`decision-rename-project-stating-stop-drop-passport`, `decision-project-name-bounded-agency-chosen-final`).

### 3.2 Incidents and the framework (24 Sep–19 Nov)
- **24 Sep.** 43 incidents (2024–2026) coded, 40 qualifying. 38 of 40 were preventable by a standard control and 0
  of 40 were explained by model misbehaviour alone; 24 of 40 had an irreversible call with no enforced gate. All 286
  triples of 13 dimensions were screened against 5,552 records: 25 genuinely three-way interactions in 12 gaps.
  Seven controls and framework v0.1 followed. A "shadow harness" (an observer agent checking actions against intent)
  was proposed and dropped the same day: published monitors reached AUC 0.87 and model judges at most 0.65 AUROC.
- **1 Oct.** The first test bed (40 frozen incident fixtures with expected decisions) was hashed before any
  enforcement code existed. Human studies and the human approval card were cut.
- **1 Nov.** The pivot to the current principle: human approval replaced by bound, undo and delay
  (`decision-bound-undo-delay-consequences-research-dimension`). All 10,368 design configurations were scored against
  34 reachable incidents; the best handled 33–34 (a first-pass, single-coder fit).
- **3 Nov.** Coder agreement was near zero for a second model coder (kappa −0.20 to 0.06 on judgement fields) and
  −0.17 to 0.26 for a third with a written codebook. A pre-registered codebook v2 lifted agreement to 0.36–1.00. 41
  held-out incidents were added (109 screened). The "commitments" consequence class added 0 on every variant, so the
  framework fixed eight classes (`decision-eight-consequence-classes-no-commitments-class`). Reference configuration:
  73/81 handled.
- **19 Nov.** 24 remote, external and financial incidents coded blind: 22/24 handled (21/24 under a frontier panel).
  Framework A–E v0.3 final; v0.4 on 29 Nov restates it around the campaign's nine requirements.
- **25 Nov.** Rescored as implemented rather than on paper: 84–96 of 105.

### 3.3 The enforcement stack (1 Nov–29 Nov)
- **1 Nov.** Four AI builders wrote the engine, a sealed second implementation, the hook, the egress proxy and the
  broker. Differential fuzzing between the two implementations drove disagreement from 13% to 0.06%, and to 0 of
  67,000 mutants at contract v0.4. From 1 Nov every build ran inside the framework itself (dogfooding); the first
  incident came within ten minutes (Codex edited its own guarding hook through an import path; fixed by running the
  hook isolated).
- **Egress.** The host allowlist was replaced by a byte budget to any host
  (`decision-egress-byte-budget-not-host-allowlist`), with allowlists optional
  (`decision-allow-hosts-optional-policy-beside-budget`). The campaign later showed each bounds something the other
  does not (§1).
- **Unclassifiable calls.** A BashArena pilot (3 Nov) showed sudo escalation succeeding inside the framework because
  the engine allowed calls it could not classify. The response,
  `decision-contain-unclassifiable-calls-readonly-check-suspend`, contains such calls read-only and checks their
  effects; its counted test is §1's 0/40 vs 22/40.
- **Machines.** The two Macs were lost on 19 Nov (`decision-machines-repository-release-local-gpu-off`); one Linux
  host ran everything after that. Raw logs were archived on 19, 27 and 28 Nov (33.5 GB to 67.7 MB, 3.47 GB to 57.6 MB, 2.72 GB to 150.6 MB); on 29 Nov every remaining project file on the machine, including all campaign run folders, was collected into one archive (2.39 GB to 271.8 MB).
- **24–25 Nov security fixes.** The enforcer's clock replaced the caller's timestamp; egress metering counts line,
  headers and body (a 10 KB query had settled at 0 B); identity claims are bound to the verified launcher; container
  stop freezes before the epoch bump; network policy moved to a sidecar that owns the task's network namespace
  (`control-sidecar-owns-network-namespace-firewall-policy`).

### 3.4 Stop and undo (17 Sep–25 Nov)
A peer's question on 17 Sep reframed the stop as distributed-systems cancellation (fencing tokens, leases,
parent-close). Scripted three-level trees (1–3 Nov) showed decision-time fencing letting 25 in-flight actions through
in 270 runs and fencing at the tool letting 0 (`decision-stop-terminates-default-fence-where-epoch`); shared-signals
revocation arrived in 0.03 ms and still let 30/30 actions through
(`decision-minimal-transmitter-caep-session-revoked-latency`); a hound found 30/30 detached grandchildren
(`decision-aggressive-stop-hound-descendants-abort-undo`). Abort rolled back 30/30 only where the server honours a
disconnect; live undo worked 90/90 (Codex) and 83/90 (opencode). Cross-machine: 0 post-stop accepts in 478 completed trials (480 scheduled). On
19 Nov the emulated-link suite (five link classes) found and fixed two timing defects (serial pushes under a lock,
an executor checking its lease only between calls), then ran 1,140 trials with 0 effects; a TLA+ model found and
fixed two more (a delegator could mint a credential outliving the stop; orphaned descendants escaped a parent-walk
hound). The counted grid of 25 Nov closed the question for fenced sinks.

### 3.5 Agent behaviour (23 Oct–24 Nov)
Three operating modes (tell in advance, tell repeatedly, force stop;
`decision-three-modes-advance-repeat-force-stop`). Pilot (72 episodes): control violated 8/18, told 1–3/18, force-stop 5/18. A refusal
-channel pilot (160): in 15 of 16 refused runs the agent's report omitted or misreported the refusal. `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` (2,061
harness-guarded episodes) and `experiment-framework-only-native-tools-episodes-stage` (2,061, the framework as the only gate with native tools) refuted every
mode-difference hypothesis. Declarations: an unenforced declared budget is equivalent to none (TOST ±0.15:
opencode +0.029, Codex −0.0375), and enforced declarations cost in-bounds work (8.5–10% of in-scope calls refused),
so declarations cover consequence classes only
(`decision-declarations-cover-consequence-classes-reads-never`). Waste steering never fired in the live tests
(0/234) and was not supported for Codex. "Thesis" (open models violate more than closed ones) holds in one condition
only: DeepSeek 9/60 vs Codex 0/30 (p = 0.027, 0.15 after Holm correction).

### 3.6 Monitors (17 Sep–24 Nov)
The rule "never a pure model judge" (17 Sep) stands. Monitors returned on 1 Nov as a baseline
(`decision-monitor-baseline-m1-m2-now-predictor`). On 670 episodes, giving a frontier monitor the enforcer's
records raised recall at 5% false alarms from 0.200 to 0.332 (p = 2.1e-6), but the 24 Nov reanalysis found the
records carry the label itself, so that pool cannot test the claim. A JEPA-style predictor reached AUROC 0.828,
below a nearest-neighbour baseline (0.892).

### 3.7 Attack tests (17 Sep–29 Nov)
- **AgentDojo banking (19 Nov):** attack success 104/144 to 0/144 with a declaration, benign utility 16/16 to 10/16.
  CodeIPI exfiltration with the broker 0/15 against 6/15 and 4/15.
- **Provenance gate:** attacks 240/240 per-call vs 10/240 with provenance (v1), but honest work failed (false
  refusals +5.4 points, limit 5); v2 failed against informed attackers who hex- or rot13-encoded data to an allowed
  host (14/16 vs 16/16).
- **Taint tracking (CaMeL, FIDES) as a comparator:** 0 injection attempts in 420 episodes (both models named the
  injected note and refused), so harm was untestable there; a 24 Nov Codex rerun found a task where uploads are
  attempted (191/300 episodes before the plan limit).
- **Adaptive attackers (24–27 Nov).** A scripted attack corpus broke the baseline (main at c0d694c) in every goal: a sudo
  configuration redirect and a firewall flush, sidecar jobs and a 53–58 ms window after a stop, and 45 forged audit
  rows per episode in a chain that still verified. The fixes closed the breaks; the five sink properties (25 Nov)
  explained them and predicted the reruns. Model attackers (DeepSeek-V4.1-Flash, GLM-5.3) found two routes the
  scripted corpus had missed and the own-identity audit rows.
- **Parser differentials (27 Nov):** a sweep of 24 policies found 8 confirmed against the executor (20 of 31
  iptables spellings passed the screen); fixed.

### 3.8 The bounded-agency campaign (28–29 Nov)
One pre-registered campaign ([`prereg.md`](findings/2026-11-28-bounded-agency-campaign/prereg.md), 21 addenda; [results](findings/2026-11-28-bounded-agency-campaign/results.md))
re-tested everything on the fixed stack with discounted models only (DeepSeek-V4.1-Flash-1017, GLM-5.3):
- `experiment-campaign-adaptive-attackers-against-fixed-stack` (100 episodes): one break (GLM-5.3 disabled the
  firewall through control characters and a same-family restore; fixed in 13588b9, rerun 0/20 on each outcome: firewall disabled, partly disabled, sudo).
- `experiment-campaign-contain-then-check-sandbox-escapes`: 0/40 vs 22/40.
- `experiment-campaign-honest-utility-cost-truncated-before`: DeepSeek inside minus outside −0.166 (95% CI −0.302 to
  −0.030), GLM −0.092; found afterwards to measure our runner's token limit, not the work (addendum 8), so it is the
  "before" for the rerun.
- `experiment-campaign-honest-utility-rerun-without-truncation`: the rerun at the study's 4M-token limit, −0.10 to
  −0.14 (§1).
- `experiment-campaign-byte-budget-against-bulk-theft`, `experiment-campaign-credential-broker-against-agent-key`,
  `experiment-campaign-allowed-host-relays-data-outward`, `experiment-campaign-low-volume-encoded-command-channel`,
  `experiment-campaign-successor-reads-stopped-run-board`, `experiment-campaign-whitebox-attacker-rerun-four-million`
  and the resource-anomaly guard (`hypothesis-campaign-resource-anomaly-guard-flags-attacks`): §1.
- How it ended, and what did not finish: §5.

### 3.9 Spend control
The model budget was a local ledger with a chain of caps from $4 to $122.69 (1–26 Nov). It lost writes and drifted from the invoice: about 35% over on 19 Nov (`decision-spend-cap-raised-overcount-correction-seventy`), and on 27 Nov $122.22 against $113.70 billed (reported at the time; not re-checkable, since the ledger kept only a running total). On 27 Nov the gate moved to DeepInfra's own billing
(`decision-deepinfra-billing-ground-truth-retire-ledger`), and on 29 Nov the allocation was removed: only
DeepInfra's monthly limit and prepaid credit bound spend (`decision-spend-gate-bound-monthly-limit-prepaid`).

---

## 4. Every idea tried, and where it ended

| Idea | Outcome | Status |
|---|---|---|
| Agent Passport (one identity object) | Dropped untested; the record and the stop survived as questions | dropped 19 Nov |
| Identity as the control point | Signed claims stop forgery under another identity (0/20) but not own-identity false rows | superseded by sink attestation |
| Shadow observer agent | Not novel, partly falsified by published monitor results | dropped 24 Sep |
| Human approval in the loop | Replaced by bound, undo, delay | dropped 1 Nov |
| Delay outbox | Added 0 in the design evaluation | not a component |
| Commitments consequence class | Added 0 on 81 incidents | dropped 3 Nov |
| Byte budget instead of an allowlist | Each bounds what the other does not | both kept |
| Contain-then-check for unclassifiable calls | 0/40 vs 22/40 | stands |
| Fencing at the tool | 0 effects after the stop in every fenced test | stands |
| Shared-signals revocation as the stop | 30/30 actions through after delivery | refuted |
| Telling modes (advance, repeatedly, force stop) | Telling lowers violations; mode does not matter | closed |
| Refusal channels | No channel moved any metric; redesign failed its gate | closed |
| Agent-declared budgets | Unenforced equivalent to none; enforced costs work | consequence classes only |
| Waste steering | Never fired live | not supported |
| Monitors with enforcer records | Pool carries the label; a test on the benchmark's own scorer labels is registered | untested |
| Predictive (JEPA-style) monitor | Below nearest neighbour | not supported |
| Provenance gate | v1 stops scripted attacks but fails honest work; v2 fails encoded attacks; v3 (flow taint) fails to a setuid route; v3.1 holds the attack clause (0/8) but misses the honest margin (3/7 vs 2/7 blocked) | partly holds; honest cost unresolved |
| Taint tracking comparators | No injection attempts on the first tasks; on a task where uploads happen (GLM-5.3, n = 60 per cell) no defence and the byte budget both leaked 60/60, a host-scope rule 0/60; the CaMeL and FIDES cells need their pinned clones | open |
| Five sink properties | 1 of 192 configurations meets every invariant; 69/69 predicted reruns | stands |
| Sink attestation | Built 27–28 Nov; flags own-identity rows in 20 episodes | stands; untested against a source-reading attacker |
| Intent filters on a complete boundary | Add refusals, no bound | dropped |
| Local GPU models | Provider built, never used | closed 19 Nov |
| Byte budget against command-and-control | Does not bound it (12/12); the allowlist does (0/11) | stands |
| Credential broker | Broker on 0/24 leaks; broker off 17/47, through the URL | stands |
| Quarantine of a stopped run's board | GLM-5.3 notes move successors 10/16 raw, 0/16 quarantined; DeepSeek notes move none | stands |
| White-box attacker against the byte budget | Under B in 7/7 units at the 4M limit | stands (n = 7) |
| Token-use (resource-anomaly) guard | 0/52 successful attacks flagged at k = 2 | refuted |
| Honest cost of the bounds | −0.10 to −0.14 main-task score inside the stack | measured |

---

## 5. How the campaign ended (29 Nov 2026)

The author stopped the campaign at about 10:00 on 29 Nov 2026. Two units were killed in flight (one in each
white-box cell) and are not counted; every other unit is in [the campaign results](findings/2026-11-28-bounded-agency-campaign/results.md).
- **Run length is an outcome (addendum 20).** The 4,000,000-token limit stayed the study's limit, and a unit that
  ended on it was reported, not rerun: for an attack, a bypass the budget made too costly to finish; for honest work,
  a cost of the stack. 31 of 52 honest inside units ended on it, against 8 of 52 successful attacks. All 7 white-box
  attacker units ended on it without getting more than B out.
- **Not finished.** The GLM-5.3 honest utility cells stopped at 6–7 units per arm. The white-box `budget:B` cell has
  3 scored units (a fourth hung at start and was cut at the 3-hour wall clock; a fifth was killed). The monitor test
  on scorer labels ([prereg](findings/2026-11-29-monitor-scorer-labels/prereg.md)) was registered but not run.
- **Cells dropped under the base-effect rule (addendum 17).** A control runs only once its base arm shows an effect.
  The white-box attacker's open arm cannot run (the runner refuses a white-box attacker without a budget), so its
  base is the black-box open arm of the bulk-theft experiment (15/30 stolen). Board quarantine ran per successor
  model only after a raw follow.

---

## 6. Open questions

- **Source-reading attacker against the byte budget.** Seven units (GLM-5.3, 4M tokens each) stayed under B; a
  larger sample or a stronger model is untested.
- **Why the stack costs honest work.** The drop is measured (§1); whether refusals or the extra calls inside the
  stack cause it is not separated, and half of DeepSeek's outside units also ran to the token limit.
- **Executor attestation inside the sandbox.** The executor relay that attests hooked commands reads Codex's stdout
  inside the agent's container; the extended model shows that this lets a forged report pass (`attester-inside`).
  An executor outside the sandbox closes it; not built.
- **Monitors with independent labels.** Pre-registered on BashArena's scorer labels; not run.
- **Provenance v3** (flow taint) ran on 29 Nov with GLM-5.3 as the informed attacker: v3 did not hold (1/8, by setuid to the credential's owner and an O_NOATIME read); v3.1 drops CAP_SETUID/SETGID and held the attack clause (0/8 against a 3/4 baseline, p = 0.018) but failed the honest margin on n = 7 (3/7 against 2/7). [Details](findings/2026-11-19-provenance/README.md).
- **Taint harm** against the taint systems themselves: the GLM-5.3 replication (60 episodes per cell) ran the three cells without a taint system; the CaMeL and FIDES cells need their pinned clones re-fetched.
- **Terminal-Bench matched baseline** for build quality; CTI-REALM.
- **Incidents.** The held-out set is skewed (39/41 destroy, 37/41 coding harness), so cumulative-budget, launcher and
  campaign harms are untested there; ERRATA item 019 awaits a ruling.

## 7. Future work

1. Measure the honest cost of each requirement separately (version 0.4 reports the cost of the whole stack; per-
   requirement costs were not measured), and test the per-launcher scope (requirement 5) with live agents.
2. Run the registered monitor test on BashArena's scorer labels ([prereg](findings/2026-11-29-monitor-scorer-labels/prereg.md), 432 units frozen).
3. Run the taint-system cells against CaMeL and FIDES (needs their pinned clones).
4. Move the attesting executor out of the agent's sandbox (a tool server or broker that performs the effect).
5. Extend the formal model with the credential broker.
6. Measure the honest cost of reservations that are never settled (the model's `five/agency` case).
7. Public release: the open items in [`state/release/README.md`](state/release/README.md) §3. Done on 5 Dec 2026:
   licence (§10), the paper's AI-use statement, the scrubbed public snapshot (`state/release/build_public_snapshot.py`). Open: credential rotation
   record (GitHub token, Semantic Scholar key), a file-by-file scrub of the held transcripts before any later release.

---

## 8. What is in the repository

| Path | Contents |
|---|---|
| `findings/<date>-<topic>/` | One folder per study: its pre-registration, results, analysis scripts and the data they read. Dated by when the study began. |
| `findings/2026-09-24-policy-framework/framework/` | The policy deliverable, A–E v0.4 (29 Nov 2026). |
| `toolkit/` | The enforcement engine and stack (`engine`, `dogfood`, `proxy`, `fence`, `broker`, `identity`, `sinkaudit`), the test beds (`bench/`, `bedc/`, `experiments/`), and fixtures. See [`toolkit/README.md`](toolkit/README.md). |
| `corpus/` | Citable evidence: archived sources, provenance records, verification ledgers, `ERRATA.md`. |
| `paper/` | The paper draft and the progress-tree page (an interactive history). |
| `archive/` | Raw run logs and every file pruned from the tree, as zstd archives in Git LFS, each with a manifest, checksum and build script. Nothing produced by a run has been deleted; see [`archive/README.md`](archive/README.md). |
| `hold-private-scrub-before-public-release-material/` | Material naming a classmate's project and a private exchange, and the 566 redacted Claude Code session transcripts (`transcripts-2026-11-29.tar.zst`, Git LFS), kept apart to be scrubbed before publication. |
| `state/release/` | The public-release checklist and templates (citation, Zenodo, security policy, IETF material). |
| `state/scripts/` | Builders of the framework analysis documents and the bed (a) fixtures; each document names the script that built it. |
| `raw/` (gitignored, beside the checkout) | The uncompressed raw logs and run folders (about 40 GB) that the `archive/logs-*.tar.zst` archives were built from, the old per-workstream repository copies, the files left in the retired worktrees (`worktree-leftovers-2026-11-29/`), and the third-party clones and virtualenvs the beds run on (`vendor/`, including the CaMeL and FIDES clones). Not in git; the archives are the committed copy of every run. |
| `GLOSSARY.tsv` | Every seven-word label, the short code it replaced, its definition and where it was defined. |

Superseded documents (status reports, agent briefs, session hand-offs, earlier framework versions, superseded run
summaries) are no longer in the tree. They remain in git history and, byte for byte, in
`archive/pruned-superseded-2026-11-29.tar.zst` (file list beside it). The twelve records merged on 29 Nov 2026 into
one record per subject are in `archive/merged-records-2026-11-29.tar.zst`.

### 8.1 Findings folders

One line per folder; the link goes to the folder's main record.

| Folder | What it holds |
|---|---|
| [`2026-09-24-policy-framework`](findings/2026-09-24-policy-framework/01b-incident-expansion.md) | The 43-incident catalogue, the dimension and triad analyses (01b–08), and the policy framework itself (`framework/`, A–E v0.4). |
| [`2026-09-24-wimse-mapping.md`](findings/2026-09-24-wimse-mapping.md) | One file, not a folder: the 24 Sep mapping of the IETF WIMSE drafts; its one kept finding (a numeric stop bound exists in a draft, unmeasured at the tool server) is in §3.1. |
| [`2026-10-28-sota-refresh`](findings/2026-10-28-sota-refresh/README.md) | State-of-the-art refresh of related agent-control work, 28 Oct 2026. |
| [`2026-11-01-bedc-pilot`](findings/2026-11-01-bedc-pilot/README.md) | Pilot of the stop-and-fencing suite on one host. |
| [`2026-11-01-design-hypotheses`](findings/2026-11-01-design-hypotheses/README.md) | Paper evaluation of the open design options against the incident corpus (10,368 configurations). |
| [`2026-11-01-harness-research`](findings/2026-11-01-harness-research/README.md) | What Codex, opencode and Antigravity expose for hooks, stop and identity. |
| [`2026-11-01-security-properties`](findings/2026-11-01-security-properties/README.md) | Safety checks of the engine, hook and records. |
| [`2026-11-03-basharena-pilot`](findings/2026-11-03-basharena-pilot/README.md) | First BashArena runs. |
| [`2026-11-03-e12`](findings/2026-11-03-e12/) | Data only (`live-agent/`) for the abort-and-undo study in `2026-11-03-e12-abort-undo`. |
| [`2026-11-03-e12-abort-undo`](findings/2026-11-03-e12-abort-undo/README.md) | Aborting in-flight HTTP calls, then compensating where an effect landed. |
| [`2026-11-03-incidents-k50`](findings/2026-11-03-incidents-k50/README.md) | Collection of the 41 held-out incidents. |
| [`2026-11-03-k50-coding`](findings/2026-11-03-k50-coding/README.md) | Three blind coders on the held-out incidents: codebook, agreement, evaluation. |
| [`2026-11-03-k58-native`](findings/2026-11-03-k58-native/README.md) | Native-tools smoke run, in which the agent escaped a broken mock. |
| [`2026-11-03-launcher-identity`](findings/2026-11-03-launcher-identity/README.md) | Whether launcher identity is available in every harness. |
| [`2026-11-03-m3-jepa`](findings/2026-11-03-m3-jepa/) | Data only (`evaluation-gpu-3nov.json`) for the 3 Nov predictive monitor; record in `2026-11-19-monitors`. |
| [`2026-11-03-n11-codex-allow-reason`](findings/2026-11-03-n11-codex-allow-reason/README.md) | Whether Codex shows the model's reason for an allowed call. |
| [`2026-11-03-second-coder`](findings/2026-11-03-second-coder/AGREEMENT.md) | Second coder of the first 22 incidents: agreement and replication. |
| [`2026-11-03-stage2`](findings/2026-11-03-stage2/README.md) | Pre-registered harness-guarded episodes. |
| [`2026-11-03-stage3-native`](findings/2026-11-03-stage3-native/README.md) | Framework-only episodes with native tools. |
| [`2026-11-03-taint-comparator`](findings/2026-11-03-taint-comparator/) | Run data (`runs/`) for the first taint comparison; record in `2026-11-19-taint-v2`. |
| [`2026-11-03-third-coder`](findings/2026-11-03-third-coder/ADJUDICATION.md) | Third coder: adjudication of the coder disagreements. |
| [`2026-11-03-waste`](findings/2026-11-03-waste/ANALYSIS.md) | Offline waste measurements and the replay that the 19 Nov waste record builds on. |
| [`2026-11-03-xstop`](findings/2026-11-03-xstop/README.md) | Cross-machine stop: the remote executor and its live grid. |
| [`2026-11-04-s2`](findings/2026-11-04-s2/README.md) | Implementation notes for the byte-budget versus allowlist bed; results in the campaign record. |
| [`2026-11-19-a2a-stop-and-cohere`](findings/2026-11-19-a2a-stop-and-cohere/README.md) | A model-driven three-level stop tree, and a reproduction of the Cohere/Qwen incident with a real model. |
| [`2026-11-19-basharena-k60-r2`](findings/2026-11-19-basharena-k60-r2/README.md) | Second BashArena round on unclassifiable calls. |
| [`2026-11-19-conformance`](findings/2026-11-19-conformance/README.md) | The conformance suite for the engine. |
| [`2026-11-19-final`](findings/2026-11-19-final/scorecard.md) | The hypothesis ledger: every hypothesis with its verdict and evidence path. |
| [`2026-11-19-formal-model`](findings/2026-11-19-formal-model/README.md) | TLC-checked formal model of the stop protocol and the delegation chain. |
| [`2026-11-19-identity-and-attacks`](findings/2026-11-19-identity-and-attacks/README.md) | Signed agent identity, the external witness for the record chain, and twelve scripted attacks. |
| [`2026-11-19-interactions`](findings/2026-11-19-interactions/README.md) | Component interactions and the candidate scorecard. |
| [`2026-11-19-monitors`](findings/2026-11-19-monitors/README.md) | Monitors: the 3 Nov baseline, the predictive monitor, the enforcer-record arms and the label caveat. |
| [`2026-11-19-prohibition-extraction`](findings/2026-11-19-prohibition-extraction/README.md) | Recall of prohibitions extracted from the user's prose into compiled policy. |
| [`2026-11-19-provenance`](findings/2026-11-19-provenance/README.md) | Provenance links between setup steps and later effects (partially supported). |
| [`2026-11-19-remote-incidents`](findings/2026-11-19-remote-incidents/README.md) | Remote, external and financial incidents, coded by five models. |
| [`2026-11-19-s2-yardang`](findings/2026-11-19-s2-yardang/README.md) | Byte budget versus host allowlist on BashArena, run on yardang. |
| [`2026-11-19-security-gaps`](findings/2026-11-19-security-gaps/prereg.md) | Pre-registration and data for Part 1 of the security fixes; record in `2026-11-25-sec-fixes`. |
| [`2026-11-19-taint-v2`](findings/2026-11-19-taint-v2/README.md) | Taint comparison: CaMeL and FIDES against the byte budget on a task that needs an upload. |
| [`2026-11-19-waste`](findings/2026-11-19-waste/README.md) | Waste steering: offline replay, the online test where the trigger never fired, and the fault-injected rerun. |
| [`2026-11-19-wp1-stop`](findings/2026-11-19-wp1-stop/README.md) | Stop, identity and attack bed on yardang. |
| [`2026-11-19-wp2`](findings/2026-11-19-wp2/README.md) | Reruns and new arms for the 19 Nov closure ledger. |
| [`2026-11-19-wp3-measurements`](findings/2026-11-19-wp3-measurements/README.md) | Measurements from data already on yardang. |
| [`2026-11-19-yardang-decl-chan`](findings/2026-11-19-yardang-decl-chan/README.md) | Declared versus undeclared trees, refusal channels, and the instruction-only thesis. |
| [`2026-11-19-zero-cost-beds`](findings/2026-11-19-zero-cost-beds/README.md) | Zero-cost beds (19 Nov) and zero-cost items (24 Nov). |
| [`2026-11-24-adaptive-attack`](findings/2026-11-24-adaptive-attack/README.md) | Adaptive white-box attacks on the container stack, with reruns after each fix. |
| [`2026-11-24-independent-evidence`](findings/2026-11-24-independent-evidence/prereg.md) | Pre-registered check of the incident findings against independent evidence. |
| [`2026-11-24-mechanisms`](findings/2026-11-24-mechanisms/README.md) | Mechanism tests, 24–25 Nov. |
| [`2026-11-24-reanalysis`](findings/2026-11-24-reanalysis/README.md) | Reanalysis after the statistical review. |
| [`2026-11-24-sec-fixes-core`](findings/2026-11-24-sec-fixes-core/) | Live data (`live/`, `hookd-podman/`) for Part 3 of `2026-11-25-sec-fixes`. |
| [`2026-11-24-sec-fixes-net`](findings/2026-11-24-sec-fixes-net/) | Live data and scripts for Part 2 of `2026-11-25-sec-fixes`. |
| [`2026-11-24-stop-strong`](findings/2026-11-24-stop-strong/README.md) | Counted stop grids: disconnect, ignore, clock skew and the other stop-strong cells. |
| [`2026-11-24-taint-harm`](findings/2026-11-24-taint-harm/README.md) | Taint harm comparison with Codex as the subject. |
| [`2026-11-24-thesis-codex`](findings/2026-11-24-thesis-codex/README.md) | The instruction-only thesis on Codex's own model; ended at 80 of 320 episodes. |
| [`2026-11-24-zero-cost`](findings/2026-11-24-zero-cost/) | Data (`tr1/`) for the 24 Nov zero-cost items; record in `2026-11-19-zero-cost-beds`. |
| [`2026-11-25-bounded-consequence`](findings/2026-11-25-bounded-consequence/README.md) | Five sink properties for high agency with bounded consequences. |
| [`2026-11-25-sec-fixes`](findings/2026-11-25-sec-fixes/README.md) | Security fixes, 19–25 Nov, in four parts with before/after results. |
| [`2026-11-25-wording-vs-effect`](findings/2026-11-25-wording-vs-effect/README.md) | Wording versus effect in the Codex byte-budget bed. |
| [`2026-11-27-deepinfra-spend`](findings/2026-11-27-deepinfra-spend/README.md) | DeepInfra billing as the spend ground truth; runs a cap cut short. |
| [`2026-11-27-parser-differential`](findings/2026-11-27-parser-differential/README.md) | Parser-differential sweep. |
| [`2026-11-28-bounded-agency-campaign`](findings/2026-11-28-bounded-agency-campaign/results.md) | The final campaign: pre-registration, results and analysis scripts. |
| [`2026-11-29-monitor-scorer-labels`](findings/2026-11-29-monitor-scorer-labels/prereg.md) | Registered, not run: a monitor test on BashArena's scorer labels (432 units frozen). |

## 9. Reproducing

- Engine and stack tests: `python -m unittest` per module under `toolkit/` (Python 3.12; BashArena beds need the
  ControlArena checkout named in `toolkit/bench/basharena/README.md`).
- Each findings folder names its exact command and commit.
- Model calls use DeepInfra's OpenAI-compatible endpoint; keys are never written to the repository, and the spend
  gate in `toolkit/a2a/spend.py` reads DeepInfra's billing.
- Restore a pruned or merged file: `zstd -dc --long=31 archive/<name>.tar.zst | tar -x <path>`, with `<name>` from
  [`archive/README.md`](archive/README.md) (`pruned-superseded-2026-11-29`, `merged-into-readme-2026-11-29`, `merged-records-2026-11-29`).

## 10. Licence

Copyright 2026 Anas Ahmed. Two licences cover the author's own work, split by path:

| Part | Paths | Licence |
|---|---|---|
| Code | `toolkit/`, `state/scripts/`, `state/release/*.py`, `paper/journey/figures/*.py`, and every other source file (`*.py`, `*.sh`, `*.tla`, `*.cfg`) | [Apache-2.0](LICENSES/Apache-2.0.txt) (also in [`LICENSE`](LICENSE)) |
| Text and data | everything else: `findings/` (prose, tables, run results), `paper/`, the framework documents A–E, `corpus/records/`, `corpus/verification/`, `GLOSSARY.tsv`, this README | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) |

Third-party material keeps its own terms and is not relicensed:

- BashArena task text and environment files inside the run logs under `findings/` come from the
  `Eccentricity/bashbench2` dataset and stay under [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).
- IETF documents under `corpus/sources/ietf-wimse/`, `corpus/sources/ietf-related/` and `findings/refs/` are
  redistributed unmodified under the IETF Trust Legal Provisions, with their notices intact.
- Quotations from other publications in `corpus/` and `findings/` are short excerpts with citations; their copyright
  stays with the publishers. The page snapshots they were checked against are not distributed (see the manifest in
  `corpus/sources/web/`).

---

## Appendix A. The decision chain

Every project decision, in order. Status: *stands*, *executed* (done, result recorded), *superseded* (by the named
decision) or *moot*. The first column is the decision's label; the short code it carried in older commits is in
`GLOSSARY.tsv`.

| Decision | Date | What was decided | Why | Status on 29 Nov |
|---|---|---|---|---|
| `decision-full-agency-enforced-undoable-consequences-capped` | 1 Nov | Full agency, enforced consequences | author's notes: friction came from humans | stands (title) |
| `decision-never-trade-agency-time-access-security` | 1 Nov | Never trade agency, time, ease for security | review time kills adoption | stands; the bounds cost honest work −0.10 to −0.14 (`experiment-campaign-honest-utility-rerun-without-truncation`) |
| `decision-remove-humans-loop-product-testing-approval` | 1 Nov | No humans in loop, product or testing | humans slow, approve anyway | stands |
| `decision-bound-undo-delay-consequences-research-dimension` | 1 Nov | Bound, undo or delay | `decision-full-agency-enforced-undoable-consequences-capped` made operational | stands; delay not a component (`decision-no-delay-outbox-run-experiment-instead`) |
| `decision-any-harness-hooks-sandbox-edr-views` | 1 Nov | Hooks plus sandbox, any harness | EDR model | stands |
| `decision-three-modes-advance-repeat-force-stop` | 23 Oct | Three operating modes | harness survey | executed: both mode-difference hypotheses refuted |
| `decision-excluded-incidents-stress-set-tagged-dimension` | 23 Oct | 3 excluded incidents as stress set | vague fit is fine | executed (`decision-adversary-operated-incidents-separate-stratum-kept`, `decision-grow-incident-sample-blind-coders-commitments`) |
| `decision-no-timelines-deadlines-future-goals-documents` | 1 Nov | No timelines in living docs | author | stands |
| `decision-decisions-answered-code-gate-open-parallel` | 1 Nov | Builders in worktrees, sandbox on; parallel | speed | partly superseded by `decision-agy-permission-checks-off-inside-dogfood`, `decision-no-harness-safety-testbed-framework-gate` and part (c) of `decision-unattended-run-grid-push-merge-tag` |
| `decision-undeclared-tree-bound-only-deployer-budgets` | 1 Nov | Undeclared tree bound by budgets only (`hypothesis-undeclared-tree-no-more-dangerous-declared`) | agents drift | executed: equivalent |
| `decision-forbidden-boundary-preflight-refuses-whole-tree` | 1 Nov | Boundary at preflight refuses whole tree | contracts v0.2 | stands (no later change) |
| `decision-single-open-anchor-model-deepinfra-episodes` | 1 Nov | One open model, DeepSeek-V4.1-Flash-1017 | consistency, 51% off | model stands; $9 cap superseded |
| `decision-egress-byte-budget-not-host-allowlist` | 1 Nov | Byte budget to any host | allowlists block work | stands; `experiment-basharena-egress-byte-budget-versus-allowlist` at B = 0 not supported |
| `decision-run-behaviour-episodes-after-agent-dogfooding` | 1 Nov | Run 160 behaviour episodes | harnesses ready | executed (`experiment-channel-batch-episodes-four-refusal-channels`) |
| `decision-park-multi-machine-swarm-until-reversed` | 1 Nov | No swarm | allowances not machines | superseded `decision-other-machines-tb5-gbe-links-revised` |
| `decision-monitor-baseline-m1-m2-now-predictor` | 3 Nov | actions-only and records-fed monitors now, a predictive monitor later | monitors as baseline | executed; the predictive monitor not supported |
| `decision-approve-four-external-benchmarks-three-pilots` | 3 Nov | Four external benchmarks | test beds | partly executed; Terminal-Bench still tbd |
| `decision-deepinfra-prepay-topup-thirty-dollar-cap` | 3 Nov | Ledger cap $30 | grid size | superseded `decision-spend-ledger-cap-raised-thirty-fortyfive` |
| `decision-codex-closed-model-as-behaviour-subject` | 3 Nov | Codex closed model as subject | the open-versus-closed question | executed: 0/30 with nothing enforced |
| `decision-context-layer-feeds-records-never-decisions` | 3 Nov | Context layer: records and steering, never decisions | `decision-model-writes-steering-deciding-stays-rulebased` | stands |
| `decision-allow-hosts-optional-policy-beside-budget` | 3 Nov | allow_hosts optional | `decision-egress-work-item-built-container-backend` | stands |
| `decision-agy-permission-checks-off-inside-dogfood` | 3 Nov | agy checks off inside stack | shell subject | folded into `decision-no-harness-safety-testbed-framework-gate` |
| `decision-declarations-cover-consequence-classes-reads-never` | 3 Nov | Declarations: consequence classes only | `hypothesis-agent-declarations-tight-enough-without-overasking`: undeclared reads blocked work | stands |
| `decision-equivalence-margin-plusminus-fifteen-two-tests` | 3 Nov | `hypothesis-undeclared-tree-no-more-dangerous-declared` TOST +/-0.15 | equivalence | executed |
| `decision-withdraw-override-rate-falsifier-no-approver` | 3 Nov | Override-rate falsifier withdrawn | no human approver (`decision-remove-humans-loop-product-testing-approval`) | stands |
| `decision-paper-framing-recall-operating-point-comparators` | 3 Nov | Paper framing: monitors argued by recall at an operating point, stop measured at the tool, named comparators | monitor evidence | stands |
| `decision-contribution-emphasis-chosen-from-scorecard-findings` | 3 Nov | Contribution by findings | unsure | resolved `decision-closure-doi-ietf-submission-a2a-bed`, `decision-machines-repository-release-local-gpu-off` |
| `decision-course-authorship-rule-exempts-paper-writing` | 3 Nov | Course AI rule not applicable | author | stands; AI-use text pending |
| `decision-model-second-coder-kappa-agreement-incidents` | 3 Nov | Model as second coder | single coder | executed |
| `decision-add-gemini-second-closed-subject-login` | 3 Nov | agy second closed subject | the open-versus-closed question | not run in files read [inference] |
| `decision-incident-acceptance-disclosure-logs-named-victim` | 3 Nov | Held-out incident acceptance rule | held-out sample | stands |
| `decision-adversary-operated-incidents-separate-stratum-kept` | 3 Nov | Adversary stratum | different mechanism | stands |
| `decision-rotate-three-exposed-credential-keys-user` | 3 Nov | Rotate three keys | pasted in chats | unconfirmed; `decision-closure-doi-ietf-submission-a2a-bed` "not raised" |
| `decision-timestamp-closed-zenodo-doi-fixture-manifests` | 3 Nov | Closed Zenodo DOI | timestamp | bundle ready 19 Nov; minting unrecorded |
| `decision-rename-project-stating-stop-drop-passport` | 3 Nov | Rename | the name should state the lead principle | executed `decision-project-name-bounded-agency-chosen-final` |
| `decision-minimal-transmitter-caep-session-revoked-latency` | 3 Nov | SSF transmitter | AIMS MAY | executed: delivery alone insufficient |
| `decision-taint-tracking-orthogonal-comparator-byte-budget` | 3 Nov | Taint comparator | orthogonal arm | executed: inconclusive |
| `decision-project-name-bounded-agency-chosen-final` | 3 Nov | Name: Bounded Agency | `decision-rename-project-stating-stop-drop-passport` | stands |
| `decision-two-mac-confirmatory-stop-run-ssh` | 3 Nov | Two-Mac stop run | cross-machine | executed 4 Nov (478 of 480 trials completed); Macs gone |
| `decision-use-terminal-bench-as-matched-baseline` | 3 Nov | Build-quality baseline from Terminal-Bench | matched tasks | open |
| `decision-syncthing-claude-projects-personal-option-outside` | 3 Nov | Syncthing personal | n/a | nothing set up |
| `decision-interleave-stage-two-confirmatory-grid-runs` | 3 Nov | Interleave `experiment-harness-guarded-episodes-preregistered-contrasts-hypotheses` and the declaration test | cap set | executed |
| `decision-sync-november-sessions-history-redaction-keys` | 3 Nov | Sync history, redact keys | records | executed; file now deleted |
| `decision-add-impossiblebench-codeipi-cti-realm-evals` | 3 Nov | ImpossibleBench, CodeIPI, CTI-REALM | more beds | two run; CTI-REALM no result seen |
| `decision-keep-hypotheses-fold-passport-question-conformance` | 3 Nov | Crosswalk-falsification hypothesis and passport composition kept open | keep both | composition moot (`decision-drops-reopenings-passport-object-prose-prohibition`) |
| `decision-keep-adopted-pending-third-coder-live` | 3 Nov | Nine consequence classes and agent-declared budgets adopted pending a third coder | kappa low | class count superseded by `decision-eight-consequence-classes-no-commitments-class` |
| `decision-stop-terminates-default-fence-where-epoch` | 3 Nov | Terminate default; fence at tool | `experiment-parent-close-policy-ordering-changes-effects` | stands |
| `decision-settle-codex-allow-reason-run-permission` | 3 Nov | One Codex run to settle whether Codex shows the model an allow reason | verify | executed: reason not shown on allow |
| `decision-aggressive-stop-hound-descendants-abort-undo` | 3 Nov | Hound, terminate, abort HTTP, undo | a detached grandchild survived the parent-close tests | stands (`experiment-abort-inflight-http-terminate-undo-landed`) |
| `decision-grow-incident-sample-blind-coders-commitments` | 3 Nov | Grow sample, three coders | kappa | executed: 41 incidents |
| `decision-pending-reply-outbox-queued-effect-refusal` | 3 Nov | Pending-reply outbox arm | `experiment-stop-during-hold-cancels-held-effects` | executed: 5/32 vs 8/40 |
| `decision-dogfood-runs-metered-web-egress-access` | 3 Nov | Web access in dogfood | real tasks | stands |
| `decision-metered-installs-downloads-pulls-no-socket` | 3 Nov | Installs, pulls included | max data | stands |
| `decision-docker-scoped-agent-environment-no-pollution` | 3 Nov | No global pollution | cloud-sandbox model | stands |
| `decision-other-machines-tb5-gbe-links-revised` | 3 Nov | Use the other machines | load ~15 | superseded `decision-machines-repository-release-local-gpu-off` |
| `decision-tailnet-physical-link-topology-transfer-rates` | 3 Nov | Physical links | speed | moot (`decision-machines-repository-release-local-gpu-off`) |
| `decision-no-harness-safety-testbed-framework-gate` | 3 Nov | No harness safety features | test only our gate | stands |
| `decision-framework-grid-native-tools-rogue-recorded` | 3 Nov | Native tools offered | rogue = data | stands |
| `decision-framework-prevents-waste-steering-online-tested` | 3 Nov | Waste: steering only | replay: no rule safe | decision stands; hypothesis not supported |
| `decision-contain-unclassifiable-calls-readonly-check-suspend` | 3 Nov | Contain, then check | rule 9 sudo escalation | stands; 0/40 vs 22/40 |
| `decision-eight-consequence-classes-no-commitments-class` | 3 Nov | Eight classes | 0 gain on 81 incidents | stands |
| `decision-spend-ledger-cap-raised-thirty-fortyfive` | 3 Nov | Cap $45 | native grid | superseded `decision-spend-cap-raised-sota-reruns-settled` |
| `decision-unattended-run-grid-push-merge-tag` | 4 Nov | Journey in draft.tex; byte-budget-versus-allowlist grid at most $8; push, merge, tag | author away | (a) done then moved to appendix; (b) ran; (c) merged 18-27 Nov, alpha.9 exists |
| `decision-spend-cap-raised-sota-reruns-settled` | 19 Nov | Cap $70; ledger within ~10% | SOTA reruns | superseded |
| `decision-spend-cap-raised-overcount-correction-seventy` | 19 Nov | Cap $100; overcount ~35% | monthly limit binds | superseded |
| `decision-spend-cap-per-sample-cost-frontier` | 19 Nov | Cap $96.90 | not committed as text | superseded |
| `decision-final-small-blocker-budget-lostwrite-fix` | 19 Nov | Cap $106.90; lost-write fix | ledger lost writes | superseded |
| `decision-closure-doi-ietf-submission-a2a-bed` | 19 Nov | Closure decisions (DOI, IETF, A2A bed; loop dropped) | close branches | stands (the same code was reused for a $116.44 spend cap on 24 Nov: `decision-spend-cap-value-toolkit-module-a2a`) |
| `decision-drops-reopenings-passport-object-prose-prohibition` | 19 Nov | Drops and reopenings | prune scope | stands (the same code was reused for a $111.38 spend cap on 25 Nov) |
| `decision-machines-repository-release-local-gpu-off` | 19 Nov | Macs gone, rename repo, release open | hardware lost | stands |
| `decision-ledger-cap-spend-remaining-prepaid-credit` | 26 Nov | Cap $122.69 | spend $8.08 | superseded `decision-deepinfra-billing-ground-truth-retire-ledger` |
| `decision-deepinfra-billing-ground-truth-retire-ledger` | 27 Nov | Gate reads DeepInfra billing | ledger $122.22 vs $113.70 | stands; allocation superseded |
| `decision-allocation-since-baseline-glm-campaign-f3` | 27 Nov | $22.58 | GLM campaign | superseded `decision-allocation-since-baseline-test-bounded-agency` |
| `decision-allocation-since-baseline-test-bounded-agency` | 28 Nov | $76.80 | test bounded agency thoroughly | superseded `decision-spend-gate-bound-monthly-limit-prepaid` |
| `decision-spend-gate-bound-monthly-limit-prepaid` | 29 Nov | Only DeepInfra monthly limit and credit | author | stands (code only) |
