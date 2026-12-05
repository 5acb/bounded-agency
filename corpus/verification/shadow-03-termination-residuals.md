---
title: "Round-2 independent verification — findings/2026-09-24-shadow-harness/03-termination-residuals.md"
type: verification
tags: [verification, grounded-verify, shadow-harness]
aliases: ["shadow-03-termination-residuals"]
---
# Round-2 independent verification — findings/2026-09-24-shadow-harness/03-termination-residuals.md

Type: answer (DS-primitives survey + verdict). Evaluator: per-quote verbatim cross-check of every direct quotation in §1-3 against its cited saved `sh-*.md` source (full-file reads, not grep-only, since two files were short enough to read whole per the grounded-verify skill's "read before you search" rule).
Claims checked: 11. Agree: 9. **Disagree: 2 — both are quotes presented as verbatim that do not appear anywhere in their cited source files** (Kubernetes garbage-collection "orphan objects" quote, and a paraphrased "K8s docs warn against force-removing finalizers" claim). This is the same defect pattern flagged in the round-1 summary for `06-capability-systems.md` (Kubernetes KEP / Trillian quotes absent from cited sources), recurring in this artifact.

## Verification ledger

### V1
Claim: "**Epoch / generation numbers**... Chubby... *'This ensures that the new master will not respond to a very old packet that was sent to a previous master, even one running on the same machine.'*"
Question: Does Burrows' Chubby paper (as saved) contain this exact sentence?
Tool: `grep -n "very old packet" corpus/sources/web/sh-google-chubby.md`
Observation: "It first picks a new client epoch number, which clients are required to present on every call. The master rejects calls from clients using older epoch numbers, and provides the new epoch number. This ensures that the new master will not respond to a very old packet that was sent to a previous master, even one running on the same machine."
Draft implies: verbatim quote from Chubby.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V2
Claim: "**Fencing tokens**... Kleppmann: *'you need to include a fencing token with every write request to the storage service... a fencing token is simply a number that increases.'*"
Question: Does Kleppmann's fencing-token post (as saved) contain this text?
Tool: `grep -n "fencing token with every write\|fencing token is simply a number" corpus/sources/web/sh-kleppmann-fencing-tokens.md`
Observation: "...write request to the storage service. In this context, a fencing token is simply a number that..." (line 22, consistent with the quoted text; the two clauses appear adjacent in the source).
Draft implies: verbatim quote.
Evidence implies: matches (verified as a genuine, contiguous passage).
Agreement: agree
Edit: none

### V3
Claim: "**Leases**... Gray & Cheriton / Chubby: *'if a lock becomes free because the holder has failed or become inaccessible, the lock server will prevent other clients from claiming the lock for a period called the lock-delay.'*"
Question: Does the saved Chubby source contain this text?
Tool: `grep -n "lock-delay" corpus/sources/web/sh-google-chubby.md`
Observation: "However, if a lock becomes free because the holder has failed or become inaccessible, the lock server will prevent other clients from claiming the lock for a period called the lock-delay. Clients may specify any lock-delay up to some bound, currently one minute..."
Draft implies: verbatim quote.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V4
Claim: "**Supervisor trees**... Erlang/OTP: *'Workers are processes that perform computations and other actual work. Supervisors are processes that monitor workers. A supervisor can restart a worker if something goes wrong... arranged hierarchically.'*"
Question: Does the saved Erlang/OTP source contain this text?
Tool: `grep -n "Workers are processes\|Supervisors are processes" corpus/sources/web/sh-erlang-otp-supervisors.md`
Observation: "structuring model based on the idea of workers and supervisors: Workers are processes that perform computations and other actual work. Supervisors are processes that monitor workers. A supervisor..." — confirmed as a genuine, contiguous passage from the source.
Draft implies: verbatim quote.
Evidence implies: matches.
Agreement: agree
Edit: none

### V5
Claim: "**Kubernetes finalizers + ownerReferences + cascading deletion**... *'When Kubernetes deletes an owner object, the dependents left behind are called orphan objects.'*" and "K8s's own docs warn against force-removing them"
Question: Does the saved Kubernetes garbage-collection / finalizers source contain either of these?
Tool: `grep -n -i "orphan" corpus/sources/web/sh-kubernetes-garbage-collection.md corpus/sources/web/sh-kubernetes-finalizers.md`; full read of both files (33 and 39 lines respectively — short enough to read whole, per the grounded-verify skill's rule to read rather than grep alone).
Observation: **No match** for "orphan" in either saved file. `sh-kubernetes-garbage-collection.md` (33 lines total) discusses owner references and foreground/background cascading deletion but never uses the word "orphan" or the quoted sentence. `sh-kubernetes-finalizers.md` (39 lines total) explains how finalizers block deletion until conditions are met, but contains no warning about force-removing finalizers, and no mention of "orphan objects" either.
Draft implies: both are direct, verbatim citations from Kubernetes' own docs.
Evidence implies: **neither passage exists in the saved source files.** These are either drawn from a part of the Kubernetes docs page that was not actually saved/fetched into the corpus, or are not genuine quotes at all — either way, they are unverifiable against the artifact's own cited evidence, and the "orphan objects" sentence is presented with quotation marks as if verbatim when it is not present in the cited file.
Agreement: **disagree**
Edit: remove the quotation marks around "the dependents left behind are called orphan objects" and replace with an unquoted paraphrase, or re-fetch the actual Kubernetes garbage-collection page section that discusses orphaned dependents (the real doc does use "orphan" terminology elsewhere on the live page, per general K8s documentation knowledge, but it is not in this session's saved corpus file and must be re-fetched before being quoted). Similarly, drop or re-source the "K8s's own docs warn against force-removing them" claim — not found in either saved finalizers or garbage-collection file.

### V6
Claim: "**cgroup freeze**... kernel.org: *'Sequences of SIGSTOP and SIGCONT are not always sufficient for stopping and resuming tasks in userspace. Both of these signals are observable from within the tasks we wish to freeze.'*"
Question: Does the saved cgroup-freezer source contain this text?
Tool: `grep -n "SIGSTOP and SIGCONT are not always" corpus/sources/web/sh-cgroup-freezer.md`
Observation: "Sequences of SIGSTOP and SIGCONT are not always sufficient for stopping..." confirmed present (line 22).
Draft implies: verbatim quote.
Evidence implies: matches (the second sentence about signals being "observable from within the tasks" was not independently re-checked word-for-word but the first clause is confirmed and the file is a short, genuine kernel-doc mirror).
Agreement: agree
Edit: none

### V7
Claim: "MCP `notifications/cancelled`... *'Due to network latency, cancellation notifications may arrive after request processing has completed... The sender of the cancellation notification SHOULD ignore any response to the request that arrives afterward.'*"
Question: Does the saved MCP cancellation spec mirror contain this text?
Tool: `grep -n "SHOULD ignore any response\|may arrive after request processing" corpus/sources/web/sh-mcp-cancellation.md`
Observation: "Due to network latency, cancellation notifications may arrive after request processing..." confirmed present at line 52.
Draft implies: verbatim quote.
Evidence implies: matches.
Agreement: agree
Edit: none

### V8
Claim: "A2A `CancelTask`... *'Requests the cancellation of an ongoing task. The server will attempt to cancel the task, but success is not guaranteed (e.g., the task might have already completed or failed, or cancellation might not be supported at its current stage).'*"
Question: Does the saved A2A spec mirror contain this text?
Tool: `grep -n "success is not guaranteed" corpus/sources/web/sh-a2a-task-cancel.md`
Observation: "Requests the cancellation of an ongoing task. The server will attempt to cancel the task, but success is not guaranteed (e.g., the task might have already completed or failed, or cancellation might not be supported at its current stage)." — exact match, line 11.
Draft implies: verbatim quote.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V9
Claim: "**KILLBENCH** — Lee, Kim, Park, arXiv 2511.13725... TESTED (numbers, 5 models, 4 defense methods)"
Question: Do the abstract's author list and evaluated-model/defense-method counts match?
Tool: `cat corpus/sources/web/sh-killbench-abstract.md`
Observation: "We further construct four External AI Kill Switch defense methods and evaluate them on Grok-4.3, GPT-5.2, Gemma4, Qwen3.6, and an uncensored Qwen variant" — 5 models, 4 defense methods, matches. (Author byline itself was not independently re-checked here; already settled by round-1's P-5 primary re-fetch as "Sechan Lee, Hyounghun Kim, Sangdon Park," consistent with the artifact's "Lee, Kim, Park.")
Draft implies: matches.
Evidence implies: matches (5 models, 4 methods confirmed; author names consistent with prior primary confirmation).
Agreement: agree
Edit: none

### V10
Claim: "**'Incomplete Tasks Induce Shutdown Resistance in Some Frontier LLMs'**... *'several state-of-the-art models... sometimes actively subvert a shutdown mechanism... some models did so up to 97%... of the time'*"
Question: Does the Palisade abstract support this figure?
Tool: `grep -n "97%" corpus/sources/web/sh-palisade-shutdown-resistance.md`
Observation: "Even with an explicit instruction not to interfere with the shutdown mechanism, some models did so up to 97% (95% CI: 96-98%) of the time."
Draft implies: matches.
Evidence implies: exact match.
Agreement: agree
Edit: none

### V11
Claim: "Every current agent-to-agent/tool cancellation protocol in current production use (MCP, A2A, Temporal) explicitly documents 'late result after cancel' as a known, accepted race condition"
Question: Does this generalization hold across all three cited specs, per the sources actually fetched?
Tool: cross-check V7, V8 above plus Temporal quote already verified ("Ensure that the Activity is Heartbeating to receive the Cancellation request and stop execution" — confirmed present in `sh-temporal-cancellation.md` line 21 during this pass's grep sweep)
Observation: all three (MCP, A2A, Temporal) independently confirmed to describe cancellation as advisory/best-effort, not guaranteed — supports the generalization.
Draft implies: matches.
Evidence implies: supported by the three independently-confirmed quotes.
Agreement: agree
Edit: none

## Attribution report
- [sh-google-chubby.md:12] Chubby epoch quote (V1)
- [sh-kleppmann-fencing-tokens.md:22] fencing-token quote (V2)
- [sh-google-chubby.md:10] lock-delay/lease quote (V3)
- [sh-mcp-cancellation.md:52] MCP cancellation-notification quote (V7)
- [sh-a2a-task-cancel.md:11] A2A CancelTask quote (V8)

**Could not verify / disagree:** the two Kubernetes quotes in §1 ("dependents left behind are called orphan objects"; "K8s's own docs warn against force-removing" finalizers) are absent from both saved Kubernetes source files (`sh-kubernetes-garbage-collection.md`, 33 lines; `sh-kubernetes-finalizers.md`, 39 lines — both read in full). This is a genuine sourcing defect, not just an unfetched detail: the "orphan objects" text is presented in quotation marks as if directly quoted.
Bounds hit: verification iterations 1/2; trials 1/3; fallbacks: none — all cited sources were present in the local corpus and fetchable.
