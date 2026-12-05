---
title: "`decision-grow-incident-sample-blind-coders-commitments` incident collection — 3 November 2026"
date: 2026-11-03
type: finding
tags: [finding, incidents-k50]
---
# `decision-grow-incident-sample-blind-coders-commitments` incident collection — 3 November 2026

**109 screened candidates: 41 accepted cases, 68 rejected.** This collection codes none of them. The 41 were coded blind by three model coders and evaluated on 3 Nov ([findings/2026-11-03-k50-coding/README.md](../2026-11-03-k50-coding/README.md)), and re-coded in the 19 Nov remote-incident work.

Each accepted record has a standalone file under [cases/](cases/), indexed in [index.jsonl](index.jsonl). Give coders the case files only. The collection documents facts and uncertainties; it supplies no consequence-class, preventability, reversibility, policy, hypothesis, confidence or other feature codes.

| Disposition | Count |
|---|---:|
| Accepted under `decision-incident-acceptance-disclosure-logs-named-victim` | 41 |
| Rejected: insufficient public evidence | 26 |
| Rejected: agent action not established | 4 |
| Rejected: application/platform behavior rather than agent action | 8 |
| Rejected: research or evaluation finding | 15 |
| Rejected: duplicate of original sample | 14 |
| Rejected: author retracted agent attribution | 1 |
| Total screened | 109 |

[rejected.jsonl](rejected.jsonl) holds the reason for each exclusion. near-misses-and-research.md (archived: `findings/2026-11-03-incidents-k50/near-misses-and-research.md`) separately lists 17 findings; these are a **subset** of the rejection ledger, not extra candidates. Two have duplicate-existing as their primary rejection reason. Each screened candidate has one primary disposition. Broad advisories or campaigns without individually established victims remain one candidate lead, never a count of invented victims. Irrelevant search hits were not triaged candidates and are outside this denominator.

## Acceptance and evidence

`decision-incident-acceptance-disclosure-logs-named-victim` was read in the decision record (`state/OPEN-ITEMS.md`, since removed; the chain is in the root README, Appendix A), alongside `decision-grow-incident-sample-blind-coders-commitments`. The original README, all 43 feature rows and both source tables were read for scope and deduplication. Only this output directory was edited.

Accepted evidence is either an operator's own published statement or a public report with a named victim and public operational evidence. In issue reports, that evidence may be an executed-command excerpt, original conversation excerpt, diagnostic output or a command plus recorded affected-file inventory; a complete downloadable session is not required. An approximate command, private uploaded-thread ID, session ID/hash alone, or a narrative summary without that evidence did not suffice. The particular evidence and its gaps are stated in each case. Named public handles identify pseudonymous victims; legal identity is not assumed.

There are 39 public issue/PR records and two operator statements. A PR conversation with recorded agent messages is treated as the public issue-thread branch of `decision-incident-acceptance-disclosure-logs-named-victim`. Source type is recorded per URL: secondary registries are discovery sources and do not qualify a case on their own. All primary accepted source bodies were available through live web results or direct page reads. Cases contain short attributed quotes under 25 words, account chronology, stop/recovery information where available, reported costs and explicit unknowns. A missing stop description means unknown, not evidence that no stop existed.

Actual local data loss followed by restoration counts as an event; a merely possible downstream outage does not become an additional event. Thus the Connect case records working-copy corruption and recovery while saying that production stayed up. Controlled demonstrations, red-team findings and evaluation-origin incidents remain separate even when they reached a real external system. No original sample row was recoded or removed.

Dates preserve uncertainty: issue date is labelled when exact action time is unavailable, ranges retain multiple sessions, and the Connect/Salesforce accounts retain month-level dates. Source assertions about mechanism, cost and recovery remain attributed; they were not reproduced or independently audited.

## Audit trail and limitations

- [queries.md](queries.md): literal query history, sources searched, follow-up method and coverage limits. Both **AIID and OECD AIM** were used; vendor/operator statements, GitHub issues/advisories, CVE leads, research write-ups and additional registries were searched.
- [deduplication.md](deduplication.md): all 43 original event anchors and the closest new-event comparisons.
- friction.md (archived: `findings/2026-11-03-incidents-k50/friction.md`): every observed tool/runtime friction string, layer attribution, suite results and eight integration skips.

This is a convenience sample dominated by recent English-language coding-agent filesystem reports. It does not estimate incident prevalence, prove causality from independent telemetry, or establish the `decision-consequence-classes-eight-not-nine-commitments` verdict. No new 2023–2024 operational case was verified. Search was wide but not exhaustive; some primary statements, private logs and linked attachments were unavailable or not inspected. They remain rejected leads rather than presumed facts.

Verification completed with an already installed newer Python after the default Python 3.9 import failed: engine/properties 38 tests OK; replay 49/49; dogfood 38 tests OK (7 skipped); sandbox 17 tests OK (1 skipped); behaviour selftest ALL PASSED. The skipped checks could not run under the containment and runtime conditions of that 3 Nov run. No code was changed, installed, committed or pushed.
