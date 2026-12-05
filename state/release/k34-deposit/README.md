---
title: "`decision-timestamp-closed-zenodo-doi-fixture-manifests` Zenodo deposit: what to upload and how to mint it"
date: 2026-11-19
type: state
tags: [state, release, zenodo, k34]
aliases: ["decision-timestamp-closed-zenodo-doi-fixture-manifests deposit"]
---
# `decision-timestamp-closed-zenodo-doi-fixture-manifests` Zenodo deposit (closed access)

**Decision.** `decision-timestamp-closed-zenodo-doi-fixture-manifests` (3 Nov 2026), confirmed by the author on 19 Nov: timestamp the work with a Zenodo DOI under closed
access, covering the fixture manifests and framework A. The repository was private when the decision was made; a public release is planned (root `README.md` §7, item 7). This deposit is separate from
any later public release through the GitHub integration (`state/release/README.md` and `state/release/zenodo.json`).

**What goes in.** The list in [`build_bundle.py`](build_bundle.py): framework documents A–E v0.4 (29 Nov 2026) and their index;
the hypothesis ledger (`findings/2026-11-19-final/scorecard.md`); the three `testbed-frozen-incident-replay-fixture-corpus-snapshots` fixture manifests; the contracts specification. The bundle records the
commit it was built from and a SHA-256 for every file.

**Steps for the author.** The author does all of these; the agent does not contact Zenodo.

1. On the final integration branch, run `python3 -I state/release/k34-deposit/build_bundle.py /tmp/k34-bundle`.
2. Sign in to zenodo.org and create a new upload.
3. Upload every file in `/tmp/k34-bundle`, including `SHA256SUMS` and `SOURCE-COMMIT`.
4. Fill the form from [`zenodo-deposit.json`](zenodo-deposit.json): title, upload type (publication, working paper),
   description, creator with the ORCID iD, keywords, version 0.4, and access **closed**.
5. Publish. Zenodo assigns the DOI at this point; it cannot be withdrawn afterwards, although closed access keeps the
   files private.
6. Record the DOI against `decision-timestamp-closed-zenodo-doi-fixture-manifests` in Appendix A of the root `README.md` and in `CITATION.cff` when it moves to the repository root.

**Check before publishing.** The bundle holds no transcripts, keys or third-party text. The framework documents quote
incident sources briefly (under 25 words each) with citations; if the author prefers, replace A–E with their SHA-256
values only and deposit the hashes.
