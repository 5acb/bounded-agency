---
title: "Verification ledgers"
type: index
tags: [index, moc, verification, grounded-verify]
aliases: ["verification"]
---
# 📁 corpus/verification/

> **Verbatim records.** The ledgers quote the documents they checked, as those documents read on the date of the check,
> including the short codes (D3, P4, M0, …) the project used then. The 29 Nov 2026 relabel first rewrote codes in 28
> ledgers, some inside quotations and with the wrong sense; that was undone the same day (stale-status corrections
> made by the consolidation pass were kept), because changing a quotation falsifies the record. `GLOSSARY.tsv` maps every such code to its seven-word label, and the
> root README holds the current account.

Grounded-verify ledgers over the practicum's own artifacts and over every WIMSE draft. One ledger per artifact (same file stem as its target), recording each checkable claim, the tool observation that grounded it, and the verdict. Wrong / stale / unsupported claims are collected in [ERRATA.md](ERRATA.md). Back to [corpus/](../README.md) · [vault home](../../README.md).

> [!IMPORTANT]
> **Start with [00-SUMMARY.md](00-SUMMARY.md)** for the pass over all artifacts (its inventory of what was checked, 00-document-list.md, is archived: `corpus/verification/00-document-list.md`). [ERRATA.md](ERRATA.md) holds 96 logged corrections — the point of the ledger is that wrong claims are *recorded and fixed*, not quietly deleted.

## Entry points
| Ledger | Scope |
|---|---|
| [00-SUMMARY.md](00-SUMMARY.md) | Pass over all practicum artifacts (its check, 00-SUMMARY-check.md, is archived: `corpus/verification/00-SUMMARY-check.md`) |
| [ERRATA.md](ERRATA.md) | Verified-wrong / stale / unsupported claims (96 entries) |
| [primary-recheck-policy.md](primary-recheck-policy.md) · [primary-recheck-standards.md](primary-recheck-standards.md) | Independent re-checks against primary sources |

84 notes live in this folder: 79 per-artifact ledgers (7 of them from the 28 Nov whole-repo pass), 00-SUMMARY, 2 primary re-checks, ERRATA and this README. [All ledgers](#all-ledgers) also lists the ledgers that have been archived, marked as such.

## How to read a ledger
Each ledger's stem matches the artifact it audits:
- `01-standards.md` … `08-idea-expansion.md` → the breadth sweep (archived: `findings/2026-09-17-breadth/README.md`)
- `policy-*.md` → the policy-framework build (archived: `findings/2026-09-24-policy-framework/README.md`)
- `shadow-*.md` → the shadow-harness notes (archived: `findings/2026-09-24-shadow-harness/README.md`)
- `draft-*.md` → the WIMSE draft assessments (archived: `findings/2026-09-24-wimse/README.md`)
- `2026-*.md` → the dated top-level [findings](../../README.md)

The record schema and rebuild/query instructions are in [corpus/README.md](../README.md).

## All ledgers

Per-artifact ledgers (79 in this folder, plus the archived ones marked as such), grouped by what they audit. The third column links the audited note where its file stem matches; "—" means the stem has no one-to-one note (see the groupings above).

### Dated findings

| Ledger | Audits |
|---|---|
| [2026-09-03-ai-agent-cybersecurity-policy-landscape](2026-09-03-ai-agent-cybersecurity-policy-landscape.md) | 2026-09-03-ai-agent-cybersecurity-policy-landscape.md (archived: `findings/2026-09-03-ai-agent-cybersecurity-policy-landscape.md`) |
| [2026-09-03-human-layer-agent-literacy](2026-09-03-human-layer-agent-literacy.md) | 2026-09-03-human-layer-agent-literacy.md (archived: `findings/2026-09-03-human-layer-agent-literacy.md`) |
| [2026-09-03-human-layer-agent-literacy-part2](2026-09-03-human-layer-agent-literacy-part2.md) | 2026-09-03-human-layer-agent-literacy.md (archived: `findings/2026-09-03-human-layer-agent-literacy.md`) |
| [2026-09-03-policy-landscape-review](2026-09-03-policy-landscape-review.md) | 2026-09-03-policy-landscape-review.md (archived: `findings/2026-09-03-policy-landscape-review.md`) |
| [2026-09-03-policy-landscape-review-part2](2026-09-03-policy-landscape-review-part2.md) | 2026-09-03-policy-landscape-review.md (archived: `findings/2026-09-03-policy-landscape-review.md`) |
| 2026-09-03-practicum-candidates (archived: `corpus/verification/2026-09-03-practicum-candidates.md`) | 2026-09-03-practicum-candidates.md (archived: `findings/2026-09-03-practicum-candidates.md`) |
| 2026-09-03-practicum-candidates-part2 (archived: `corpus/verification/2026-09-03-practicum-candidates-part2.md`) | 2026-09-03-practicum-candidates.md (archived: `findings/2026-09-03-practicum-candidates.md`) |
| 2026-09-10-agent-passport-docs (archived: `corpus/verification/2026-09-10-agent-passport-docs.md`) | — |
| 2026-09-10-agent-passport-proposal-v2 (archived: `corpus/verification/2026-09-10-agent-passport-proposal-v2.md`) | 2026-09-10-agent-passport-proposal-v2.md (archived: `findings/2026-09-10-agent-passport-proposal-v2.md`) |
| 2026-09-10-presentation-material (archived: `corpus/verification/2026-09-10-presentation-material.md`) | 2026-09-10-presentation-material.md (archived: `findings/2026-09-10-presentation-material.md`) |
| 2026-09-10-project-plan-apa (archived: `corpus/verification/2026-09-10-project-plan-apa.md`) | — |
| 2026-09-10-project-plan-checklist (archived: `corpus/verification/2026-09-10-project-plan-checklist.md`) | 2026-09-10-project-plan-checklist.md (archived: `findings/2026-09-10-project-plan-checklist.md`) |
| 2026-09-10-status-visuals (archived: `corpus/verification/2026-09-10-status-visuals.md`) | — |
| 2026-09-10-supplementary-material (archived: `corpus/verification/2026-09-10-supplementary-material.md`) | — |
| 2026-09-11-status-report-0 (archived: `corpus/verification/2026-09-11-status-report-0.md`) | 2026-09-11-status-report-0-talking-points.md (archived: `findings/2026-09-11-status-report-0-talking-points.md`) |
| 2026-09-11-status-report-0-talking-points (archived: `corpus/verification/2026-09-11-status-report-0-talking-points.md`) | 2026-09-11-status-report-0-talking-points.md (archived: `findings/2026-09-11-status-report-0-talking-points.md`) |
| [2026-09-17-domain-breadth](2026-09-17-domain-breadth.md) | 2026-09-17-domain-breadth.md (archived: `findings/2026-09-17-domain-breadth.md`) |
| [2026-09-17-reading-list](2026-09-17-reading-list.md) | 2026-09-17-reading-list.md (archived: `findings/2026-09-17-reading-list.md`) |
| [2026-09-17-reading-list-part2](2026-09-17-reading-list-part2.md) | 2026-09-17-reading-list.md (archived: `findings/2026-09-17-reading-list.md`) |
| [2026-09-24-m1-standards-map](2026-09-24-m1-standards-map.md) | 2026-09-24-m1-standards-map.md (archived: `findings/2026-09-24-m1-standards-map.md`) |
| [2026-09-24-wimse-mapping](2026-09-24-wimse-mapping.md) | [2026-09-24-wimse-mapping.md](../../findings/2026-09-24-wimse-mapping.md) |
| [2026-10-17-harness-axis-space-part-a](2026-10-17-harness-axis-space-part-a.md) | 2026-10-17-harness-axis-space-part-a.md (archived: `findings/2026-10-17-harness-axis-space-part-a.md`) |

### Breadth sweep

| Ledger | Audits |
|---|---|
| [01-standards](01-standards.md) | 01-standards.md (archived: `findings/2026-09-17-breadth/01-standards.md`) |
| [01-standards-nonwimse](01-standards-nonwimse.md) | 01-standards.md (archived: `findings/2026-09-17-breadth/01-standards.md`) |
| [02-vendors](02-vendors.md) | 02-vendors.md (archived: `findings/2026-09-17-breadth/02-vendors.md`) |
| [02-vendors-part2](02-vendors-part2.md) | 02-vendors.md (archived: `findings/2026-09-17-breadth/02-vendors.md`) |
| [03-policy](03-policy.md) | 03-policy.md (archived: `findings/2026-09-17-breadth/03-policy.md`) |
| [04-threats-incidents](04-threats-incidents.md) | 04-threats-incidents.md (archived: `findings/2026-09-17-breadth/04-threats-incidents.md`) |
| [05-human-layer](05-human-layer.md) | 05-human-layer.md (archived: `findings/2026-09-17-breadth/05-human-layer.md`) |
| [05-human-layer-part2](05-human-layer-part2.md) | 05-human-layer.md (archived: `findings/2026-09-17-breadth/05-human-layer.md`) |
| [06-capability-systems](06-capability-systems.md) | 06-capability-systems.md (archived: `findings/2026-09-17-breadth/06-capability-systems.md`) |
| [07-prior-art](07-prior-art.md) | 07-prior-art.md (archived: `findings/2026-09-17-breadth/07-prior-art.md`) |
| [08-idea-expansion](08-idea-expansion.md) | 08-idea-expansion.md (archived: `findings/2026-09-17-breadth/08-idea-expansion.md`) |
| [08-idea-expansion-part2](08-idea-expansion-part2.md) | 08-idea-expansion.md (archived: `findings/2026-09-17-breadth/08-idea-expansion.md`) |

### Policy framework

| Ledger | Audits |
|---|---|
| [policy-01-incident-root-causes](policy-01-incident-root-causes.md) | 01-incident-root-causes.md (merged into [01b-incident-expansion.md](../../findings/2026-09-24-policy-framework/01b-incident-expansion.md) on 29 Nov 2026; original in `archive/merged-records-2026-11-29.tar.zst`) |
| [policy-01b-incident-expansion](policy-01b-incident-expansion.md) | [01b-incident-expansion.md](../../findings/2026-09-24-policy-framework/01b-incident-expansion.md) |
| [policy-02-framework-crosswalk-part1](policy-02-framework-crosswalk-part1.md) | [02-framework-crosswalk.md](../../findings/2026-09-24-policy-framework/02-framework-crosswalk.md) |
| [policy-02-framework-crosswalk-part2](policy-02-framework-crosswalk-part2.md) | [02-framework-crosswalk.md](../../findings/2026-09-24-policy-framework/02-framework-crosswalk.md) |
| [policy-03-human-readable-trace](policy-03-human-readable-trace.md) | 03-human-readable-trace.md (archived: `findings/2026-09-24-policy-framework/03-human-readable-trace.md`) |
| [policy-04-deterministic-control](policy-04-deterministic-control.md) | 04-deterministic-control.md (archived: `findings/2026-09-24-policy-framework/04-deterministic-control.md`) |
| [policy-05-intersections](policy-05-intersections.md) | 05-intersections.md (archived: `findings/2026-09-24-policy-framework/05-intersections.md`) |
| [policy-06-narrative-and-discourse](policy-06-narrative-and-discourse.md) | 06-narrative-and-discourse.md (archived: `findings/2026-09-24-policy-framework/06-narrative-and-discourse.md`) |
| [policy-08-triad-analysis-part1](policy-08-triad-analysis-part1.md) | [08-triad-analysis.md](../../findings/2026-09-24-policy-framework/08-triad-analysis.md) |
| [policy-08-triad-analysis-part2](policy-08-triad-analysis-part2.md) | [08-triad-analysis.md](../../findings/2026-09-24-policy-framework/08-triad-analysis.md) |
| [policy-09-framework-draft-part1](policy-09-framework-draft-part1.md) | 09-framework-draft.md (archived: `findings/2026-09-24-policy-framework/09-framework-draft.md`) |
| [policy-09-framework-draft-part2](policy-09-framework-draft-part2.md) | 09-framework-draft.md (archived: `findings/2026-09-24-policy-framework/09-framework-draft.md`) |
| [policy-10a-exemplar-policies](policy-10a-exemplar-policies.md) | 10a-exemplar-policies.md (archived: `findings/2026-09-24-policy-framework/10a-exemplar-policies.md`) |
| [policy-10b-policy-voice-and-style](policy-10b-policy-voice-and-style.md) | 10b-policy-voice-and-style.md (archived: `findings/2026-09-24-policy-framework/10b-policy-voice-and-style.md`) |
| [policy-10c-policy-genre](policy-10c-policy-genre.md) | 10c-policy-genre.md (archived: `findings/2026-09-24-policy-framework/10c-policy-genre.md`) |
| [policy-11-toolkit-spec-part1](policy-11-toolkit-spec-part1.md) | 11-toolkit-spec.md (archived: `findings/2026-09-24-policy-framework/11-toolkit-spec.md`) |
| [policy-11-toolkit-spec-part2](policy-11-toolkit-spec-part2.md) | 11-toolkit-spec.md (archived: `findings/2026-09-24-policy-framework/11-toolkit-spec.md`) |

### Shadow harness

| Ledger | Audits |
|---|---|
| [shadow-00-synthesis](shadow-00-synthesis.md) | 00-synthesis.md (archived: `findings/2026-09-24-shadow-harness/00-synthesis.md`) |
| [shadow-01-academic-monitors](shadow-01-academic-monitors.md) | 01-academic-monitors.md (archived: `findings/2026-09-24-shadow-harness/01-academic-monitors.md`) |
| [shadow-02-products](shadow-02-products.md) | 02-products.md (archived: `findings/2026-09-24-shadow-harness/02-products.md`) |
| [shadow-03-termination-residuals](shadow-03-termination-residuals.md) | 03-termination-residuals.md (archived: `findings/2026-09-24-shadow-harness/03-termination-residuals.md`) |
| [shadow-04-trace-summarization](shadow-04-trace-summarization.md) | 04-trace-summarization.md (archived: `findings/2026-09-24-shadow-harness/04-trace-summarization.md`) |
| [shadow-05-incidents-and-analogy](shadow-05-incidents-and-analogy.md) | 05-incidents-and-analogy.md (archived: `findings/2026-09-24-shadow-harness/05-incidents-and-analogy.md`) |

### WIMSE draft

| Ledger | Audits |
|---|---|
| [draft-asor-wimse-agent-delegation-chain-01](draft-asor-wimse-agent-delegation-chain-01.md) | draft-asor-wimse-agent-delegation-chain-01.md (archived: `findings/2026-09-24-wimse/draft-asor-wimse-agent-delegation-chain-01.md`) |
| [draft-atakora-wimse-sadp-delegation-01](draft-atakora-wimse-sadp-delegation-01.md) | draft-atakora-wimse-sadp-delegation-01.md (archived: `findings/2026-09-24-wimse/draft-atakora-wimse-sadp-delegation-01.md`) |
| [draft-gilda-wimse-agent-audit-record-00](draft-gilda-wimse-agent-audit-record-00.md) | draft-gilda-wimse-agent-audit-record-00.md (archived: `findings/2026-09-24-wimse/draft-gilda-wimse-agent-audit-record-00.md`) |
| [draft-ietf-wimse-aims-00](draft-ietf-wimse-aims-00.md) | draft-ietf-wimse-aims-00.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-aims-00.md`) |
| [draft-ietf-wimse-arch-08](draft-ietf-wimse-arch-08.md) | draft-ietf-wimse-arch-08.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-arch-08.md`) |
| [draft-ietf-wimse-http-signature-07](draft-ietf-wimse-http-signature-07.md) | draft-ietf-wimse-http-signature-07.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-http-signature-07.md`) |
| [draft-ietf-wimse-identifier-03](draft-ietf-wimse-identifier-03.md) | draft-ietf-wimse-identifier-03.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-identifier-03.md`) |
| [draft-ietf-wimse-mutual-tls-02](draft-ietf-wimse-mutual-tls-02.md) | draft-ietf-wimse-mutual-tls-02.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-mutual-tls-02.md`) |
| [draft-ietf-wimse-workload-creds-02](draft-ietf-wimse-workload-creds-02.md) | draft-ietf-wimse-workload-creds-02.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-workload-creds-02.md`) |
| [draft-ietf-wimse-workload-identity-practices-07](draft-ietf-wimse-workload-identity-practices-07.md) | draft-ietf-wimse-workload-identity-practices-07.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-workload-identity-practices-07.md`) |
| [draft-ietf-wimse-wpt-02](draft-ietf-wimse-wpt-02.md) | draft-ietf-wimse-wpt-02.md (archived: `findings/2026-09-24-wimse/draft-ietf-wimse-wpt-02.md`) |
| [draft-jackson-wimse-evaluation-00](draft-jackson-wimse-evaluation-00.md) | draft-jackson-wimse-evaluation-00.md (archived: `findings/2026-09-24-wimse/draft-jackson-wimse-evaluation-00.md`) |
| [draft-jackson-wimse-evaluation-01](draft-jackson-wimse-evaluation-01.md) | draft-jackson-wimse-evaluation-01.md (archived: `findings/2026-09-24-wimse/draft-jackson-wimse-evaluation-01.md`) |
| [draft-jiang-wimse-heterogeneous-credential-01](draft-jiang-wimse-heterogeneous-credential-01.md) | draft-jiang-wimse-heterogeneous-credential-01.md (archived: `findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md`) |
| [draft-jiang-wimse-heterogeneous-credential-01-exhaustive](draft-jiang-wimse-heterogeneous-credential-01-exhaustive.md) | draft-jiang-wimse-heterogeneous-credential-01.md (archived: `findings/2026-09-24-wimse/draft-jiang-wimse-heterogeneous-credential-01.md`) |
| [draft-liu-wimse-wit-attestation-00](draft-liu-wimse-wit-attestation-00.md) | draft-liu-wimse-wit-attestation-00.md (archived: `findings/2026-09-24-wimse/draft-liu-wimse-wit-attestation-00.md`) |
| [draft-munoz-scitt-permit-profile-01](draft-munoz-scitt-permit-profile-01.md) | draft-munoz-scitt-permit-profile-01.md (archived: `findings/2026-09-24-wimse/draft-munoz-scitt-permit-profile-01.md`) |
| [draft-munoz-wimse-authorization-evidence-01](draft-munoz-wimse-authorization-evidence-01.md) | draft-munoz-wimse-authorization-evidence-01.md (archived: `findings/2026-09-24-wimse/draft-munoz-wimse-authorization-evidence-01.md`) |
| [draft-reddy-wimse-aggregate-signatures-00](draft-reddy-wimse-aggregate-signatures-00.md) | draft-reddy-wimse-aggregate-signatures-00.md (archived: `findings/2026-09-24-wimse/draft-reddy-wimse-aggregate-signatures-00.md`) |
| [draft-reddy-wimse-workload-attestation-00](draft-reddy-wimse-workload-attestation-00.md) | draft-reddy-wimse-workload-attestation-00.md (archived: `findings/2026-09-24-wimse/draft-reddy-wimse-workload-attestation-00.md`) |
| [draft-reece-wimse-cross-org-delegation-02](draft-reece-wimse-cross-org-delegation-02.md) | draft-reece-wimse-cross-org-delegation-02.md (archived: `findings/2026-09-24-wimse/draft-reece-wimse-cross-org-delegation-02.md`) |
| [draft-schwenkschuster-wimse-trust-domain-discovery-00](draft-schwenkschuster-wimse-trust-domain-discovery-00.md) | draft-schwenkschuster-wimse-trust-domain-discovery-00.md (archived: `findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md`) |
| [draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive](draft-schwenkschuster-wimse-trust-domain-discovery-00-exhaustive.md) | draft-schwenkschuster-wimse-trust-domain-discovery-00.md (archived: `findings/2026-09-24-wimse/draft-schwenkschuster-wimse-trust-domain-discovery-00.md`) |
| [draft-seymour-wimse-connected-flight-02](draft-seymour-wimse-connected-flight-02.md) | draft-seymour-wimse-connected-flight-02.md (archived: `findings/2026-09-24-wimse/draft-seymour-wimse-connected-flight-02.md`) |
| [draft-sweeney-wimse-credential-delegation-00](draft-sweeney-wimse-credential-delegation-00.md) | draft-sweeney-wimse-credential-delegation-00.md (archived: `findings/2026-09-24-wimse/draft-sweeney-wimse-credential-delegation-00.md`) |
| [draft-winmagic-wimse-condition-bounded-credentials-01](draft-winmagic-wimse-condition-bounded-credentials-01.md) | draft-winmagic-wimse-condition-bounded-credentials-01.md (archived: `findings/2026-09-24-wimse/draft-winmagic-wimse-condition-bounded-credentials-01.md`) |

### Whole-repo pass, 28 Nov 2026

One ledger per slice. Corrections in the audited notes are inline and dated "Correction (28 Nov 2026, verification)".

| Ledger | Audits |
|---|---|
| [project-2026-11-28-findings-aug-oct](project-2026-11-28-findings-aug-oct.md) | findings 2026-09-* and 2026-10-* |
| [project-2026-11-28-findings-2026-11-01](project-2026-11-28-findings-2026-11-01.md) | findings/2026-11-01-* |
| [project-2026-11-28-findings-1103-1104](project-2026-11-28-findings-1103-1104.md) | findings/2026-11-03-* and 2026-11-04-* |
| [project-2026-11-28-findings-19nov-a-p](project-2026-11-28-findings-19nov-a-p.md) | findings/2026-11-19-* (a–p) |
| [project-2026-11-28-findings-1119-r-to-z](project-2026-11-28-findings-1119-r-to-z.md) | findings/2026-11-19-* (r–z) |
| [project-2026-11-28-findings-24nov](project-2026-11-28-findings-24nov.md) | findings/2026-11-24-* |
| [project-2026-11-28-findings-25-27-28-and-index](project-2026-11-28-findings-25-27-28-and-index.md) | findings 2026-11-25 to 2026-11-28 and findings/README.md |
| project-2026-11-28-paper-state-toolkit (archived: `corpus/verification/project-2026-11-28-paper-state-toolkit.md`) | paper/, state/ and toolkit READMEs |
