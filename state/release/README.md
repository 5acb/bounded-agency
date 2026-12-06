---
title: "Public release checklist"
date: 2026-11-29
type: state
tags: [state, release, security, licensing, provenance]
aliases: ["release templates", "PUBLIC-RELEASE", "public release"]
---
# Public release checklist (29 Nov 2026)

The one checklist for making the repository (`5acb/bounded-agency-framework`, private) public and archiving it on
Zenodo. It replaces the readiness audit of 19 Nov 2026 (`state/PUBLIC-RELEASE.md`, run against `main` at `63bea1a`),
whose still-open items are folded in below. Nothing in this folder takes effect here: each template becomes live when
moved to the repository root after its placeholders are filled. Release item 7 of the root
[README](../../README.md) §7 points here. Back to [state index](../../README.md).

**Verdict on 29 Nov 2026: not ready to publish.** No licence is chosen, the credential-rotation record is not
confirmed, and the held and archived material still has to be scrubbed (below).

**Status on 5 Dec 2026.** Route: a fresh-history public repository built from a scrubbed snapshot
(`python3 -I state/release/build_public_snapshot.py OUT_DIR`); this private repository and its history stay as they are.
The builder drops the hold folder, `archive/`, the third-party web snapshots and the mitmproxy certificates, and
redacts local paths, the tailnet address and name, and the resolver search domains agents read from the host,
including inside `.gz` and Inspect `.eval` files. Its patterns live in a private file in the hold folder. A byte-level sweep
of the snapshot (gzip and zip members included) found no classmate or instructor name, private exchange, local
path, tailnet value or live credential. Decisions by the author: licence Apache-2.0 + CC BY 4.0 (item 1, done);
incident reporters' GitHub handles kept, the issues being public (item 4, done); transcripts stay private for this
release and get a file-by-file scrub before any later one (item 3); the DeepInfra key rotated, confirmed by the author on 5 Dec 2026;
the GitHub token and the Semantic Scholar key not yet confirmed (item 2, open for those two; neither is in the
snapshot or in any commit). Items 7 and 8 are handled by the builder. Item 10 done: the paper's AI-use statement is final (full disclosure;
the author is responsible for every claim).

## 1. Release material in this folder

| File | Becomes | Placeholders left |
|---|---|---|
| [`CITATION.cff`](../../CITATION.cff) | moved to the root on 5 Dec 2026, licence filled | version, release date, DOI |
| [`.zenodo.json`](../../.zenodo.json) | moved to the root on 5 Dec 2026 after Zenodo failed to load `CITATION.cff` for v1.0.0 ("Citation metadata load failed"; the licence list is the likely cause); licence `apache-2.0`, the split stated in `notes` | DOI after the v1.0.1 release |
| [`SECURITY.md`](../../SECURITY.md) | moved to the root on 5 Dec 2026 (GitHub private reporting, 14 days) | none |
| [ietf/](ietf/README.md) | not a repository file | Three unsent Internet-Drafts and notes (termination bound, spec feedback, WIMSE list note); the author sends them |
| [k34-deposit/](k34-deposit/README.md) | a closed-access Zenodo deposit | The author uploads it; separate from the public release |
| `LICENSE`, `LICENSES/` | added on 5 Dec 2026: Apache-2.0 for code, CC BY 4.0 for text and data, CC BY-SA 4.0 kept for BashArena material (root README §10); texts verbatim from the SPDX licence list | none |
| `corpus/sources/web/MANIFEST.tsv` | written into the public snapshot by `build_public_snapshot.py` | none |

The scripts in `state/scripts/` (builders of the framework analysis documents) are code; they take the code licence.

## 2. What the 29 Nov prune did

- **Framework** A–E are at v0.4 (29 Nov 2026); the deposit and drafts must name v0.4 (done in the files here).
- **Held, not published:** [`hold-private-scrub-before-public-release-material/`](../../hold-private-scrub-before-public-release-material/)
  holds the classmate's peer-feedback reports, the status report with the instructor's feedback, the conversation
  history, the triage graph, and two archives: 566 session transcripts of the project's two Claude Code folders and
  four loose scripts (849 MB to 115.5 MB, Git LFS, manifest and checksum; 63 files redacted for the DeepInfra key,
  token patterns and private-key bodies) and the pipeline model outputs. The packed archive was scanned clean.
- **Archived, not deleted:** every run log, run folder and superseded prose file is in [`archive/`](../../archive/README.md)
  (zstd, Git LFS, checksums, manifests). The run folders' credential files (`launcher-token`, `proxy-token`,
  `auth.json`, `broker-credentials.json`, `sink-attest.key`) are left out of the 28 and 29 Nov archives only.
  **Correction of 5 Dec 2026:** the 19 Nov archive holds 2,707 `launcher-token` files and the 27 Nov archive holds
  510 `launcher-token`, 136 `proxy-token` and 284 Codex `auth.json` files (a live ChatGPT login: access, refresh and
  id tokens), under `toolkit/bench/basharena/runtime/stacks/*/codex-state/`. Both archives are in this private
  repository's history. The public run archives are rebuilt by `scrub_run_archive.py`, which drops these files. The author revoked
  that ChatGPT login on 5 Dec 2026.
  The uncompressed run data is ignored (`/raw/` in `.gitignore`).
- **Blockers 1–3 of the 19 Nov audit** (a classmate's reports, the course slide deck, third-party snapshots) are
  handled in the tree: the reports and the conversation history moved to the hold folder; `PUBP 6727 Intro.pdf` is no
  longer in the tree. The third-party web snapshots are still in `corpus/sources/web/` (section 4).

## 3. Open items before the first public push

| # | Item | Where | Action |
|---|---|---|---|
| 1 | Licence not chosen | no `LICENSE` file | Choose (section 5) |
| 2 | Credential rotation: a DeepInfra key was pasted in the 1 Nov chat; a GitHub token and a Semantic Scholar key appeared in session transcripts. No scan found any of them in a commit; rotation (`decision-rotate-three-exposed-credential-keys-user`) was not confirmed on 3 Nov | the author's accounts | The author confirms the rotation and writes the date here |
| 3 | Scrub the hold folder and the transcripts before it is ever published or its archives made public; the 63-file redaction is a first pass, not a clearance | `hold-private-scrub-before-public-release-material/`, `archive/` | Re-scan with gitleaks and a pattern scan; decide per file whether it stays private |
| 4 | Third-party GitHub handles in the 24 remote-incident case files | `findings/2026-11-19-remote-incidents/cases/r-001.md` to `r-024.md` | Review each handle; replace with "a user" or keep only where the issue is public and cited |
| 5 | Instructor: the name is acceptable to the author; verbatim feedback quotations are in the status reports and the paper's appendix | `paper/draft.tex`, `findings/2026-09-24-status-report-2.*` (held), `corpus/records/` | Paraphrase or ask the instructor before publishing verbatim quotes |
| 6 | Private LinkedIn exchange with a named standards author | `hold-private-scrub-before-public-release-material/state/CONVERSATION-HISTORY.md` | Keep private (it is in the hold folder); check that no other file reproduces it |
| 7 | Local paths `~/...` (428 tracked files outside the hold and archive folders on 29 Nov) and tailnet machine names | `toolkit/`, `findings/` | Redact or accept; the author decides |
| 8 | `mitmproxy-ca-cert.pem`: 10 tracked copies of the local interception proxy's public certificate | `findings/2026-11-19-basharena-k60-r2/` run folders and others | Remove before publishing (no private key; no research value) |
| 9 | Third-party e-mail addresses (author headers of published Internet-Drafts, about 278 addresses) | `corpus/sources/ietf-wimse/`, `findings/refs/` | Already public in the IETF datatracker; they disappear with the snapshots |
| 10 | AI-use statement in the paper is a draft with bracketed choices | `paper/draft.tex` before Appendix A | The author completes it |
| 11 | Course rules: confirm with the instructor that the course's AI rule ("Authorship" and "Re-writing" listed as irresponsible use) does not bar publishing while the course is open (`decision-course-authorship-rule-exempts-paper-writing` records the author's position); check the syllabus, the Georgia Tech Honor Code and IP policy for student work, and the classmate's consent for anything about their project | outside the repository | The author checks |
| 12 | Zenodo: the earlier decision was "DOI only, repo private" (`decision-timestamp-closed-zenodo-doi-fixture-manifests`); publishing reverses it. Zenodo's GitHub integration archives public repositories only (confirm); a private repository can be archived by uploading a release archive by hand | Zenodo | Decide the route; rename the repository before enabling so the archived URL is final |

## 4. Third-party material in the tree

| Material | Size | Owner and terms | Recommendation |
|---|---|---|---|
| `corpus/sources/web/`: 944 files (full snapshots of vendor pages, arXiv papers, OWASP/CSA/OpenID/OASIS pages, government pages, news, plus search snippets) | 26 MB | Each publisher. Government works and openly licensed pages may be redistributable; vendor pages, news and most arXiv papers are not | Keep the text private. Publish a manifest (URL, fetch date, SHA-256, Internet Archive link) so every quote stays checkable; keep only items whose licence is confirmed |
| `corpus/sources/web/pf-openai-operator-system-card.pdf` | 1.4 MB | OpenAI | Remove; link to the publisher |
| `corpus/sources/ietf-wimse/` and `corpus/sources/ietf-related/`, `findings/refs/draft-ietf-wimse-aims-00.*` | 1.8 MB | IETF Trust; the Trust Legal Provisions allow redistribution of IETF documents unmodified with notices intact | The author confirms against the current provisions |
| BashArena task workspaces (`toolkit/bench/basharena/runtime/`) | | Derived from the `Eccentricity/bashbench2` dataset, CC BY-SA 4.0 | Attribute; those files stay under CC BY-SA 4.0. ControlArena itself is not vendored |
| `findings/figures/fig2-agent-passport.jpg` | 440 KB | Image generated from prompts in `findings/2026-09-10-figure2-image-prompt*.md` | Check the image tool's terms; copyright in AI-generated images is unsettled |

## 5. Licence options

The author can licence only what they own; third-party material keeps its own terms. A `LICENSE` file covers the whole
repository unless the README says otherwise, so a split needs a statement of which licence covers which paths.

| Part | Paths | Option | For | Against |
|---|---|---|---|---|
| Code | `toolkit/`, `state/scripts/`, `paper/journey/figures/*.py` | MIT | Shortest, widest reuse | No explicit patent grant |
| | | Apache-2.0 | Explicit patent licence; `NOTICE` mechanism; common for security tooling | Longer; one-way compatible with GPLv2 |
| Text | `findings/`, `paper/`, framework documents A–E | CC BY 4.0 | Standard for open research text; adapt with attribution | Allows commercial reuse and derivative policy texts without share-alike |
| | | CC BY-SA 4.0 | Derivatives stay open; matches OWASP's licence | Harder to combine with documents under other licences |
| Data | `corpus/records/`, `corpus/verification/*.jsonl`, `toolkit/fixtures/`, run results under `findings/` | CC BY 4.0 or CC0 1.0 | CC0 imposes no conditions; CC BY keeps attribution | Attribution stacking (CC BY) |

A common combination is Apache-2.0 or MIT for code and CC BY 4.0 for everything else. No choice is made here.

## 6. History

The held and archived files and the third-party snapshots are in git history as well as in the tree on the branches
that carried them; removing them from the tree alone is not enough.

- **Rewrite in place (not done):** freeze merges; `git filter-repo` to drop paths; `--replace-text` to redact names and
  paths; rescan; force-push every ref. Every commit hash changes, so the hashes cited throughout the repository break
  and the sealed hashes of frozen fixtures must be re-checked.
- **Fresh squashed export (simpler and safer):** `git archive main` into a new directory; remove and redact; add the
  snapshot manifest, licences, `CITATION.cff`, `.zenodo.json` and `SECURITY.md`; scan; commit once; push to the public
  repository; tag a release. State in the public README that cited commit hashes refer to the private record. To keep
  the pre-registration claims checkable, publish the hashes of the pre-registration commits and of the frozen fixtures.
- **Before every public push:** re-run a gitleaks history scan on every branch being merged and add a pre-push hook or
  CI job. The 19 Nov scans (gitleaks 8.21.2 over all refs, a pattern scan of every patch, a file-name scan of history)
  found no live credential; every finding was a published example token, a public site key, a documentation
  placeholder, a benchmark fixture, a test literal or a public certificate.

## 7. After the licence is chosen

Move `CITATION.cff`, `zenodo.json` (as `.zenodo.json`) and `SECURITY.md` to the root and fill the placeholders. On
Zenodo: sign in with GitHub, enable the repository, publish a GitHub release (each release gets a version DOI and the
record a concept DOI), then replace the DOI placeholders and add a DOI badge to the root README.
