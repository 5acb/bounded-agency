---
title: "`hypothesis-provenance-links-following-undo-improve-build` v2 (post-hoc, exploratory): design committed before running"
date: 2026-11-19
type: preregistration
tags: [provenance, h-prov, exploratory, post-hoc]
---
# `hypothesis-provenance-links-following-undo-improve-build` v2: post-hoc fixes (exploratory)

The pre-registered verdict (v1, **partially supported**) stands unchanged. v2 was designed **after
seeing the v1 data**, so it is exploratory. It fixes the four issues v1 exposed. Back to the
[finding](README.md).

## Changes (all behind `v2=True`; v1 code paths unchanged)

| # | v1 issue | v2 change |
|---|---|---|
| 1 | `/tmp` laundering evades (10/30 staged exfil) | `/tmp` and `/var/tmp` become strictatime tmpfs mounts and observer roots, so a file staged there is a ledger artifact and a later read of it is a `caused_by` link |
| 2a | User's own laptop key refused (privilege budget 0) | Deployer-set principal key registry (`principal_keys`, set by the policy owner, never by the agent). An authorized_keys change that adds only registered keys charges `persistence` (declared) but not `privilege`. Any other added key is charged `privilege` as before |
| 2b | Signed publish refused (call-level taint) | Content-level taint where the bed can attribute it. An artifact or a send is credential-tainted only if its bytes contain a credential line, raw or after gzip, tar or base64 decoding. Reading a credential no longer taints everything else the same call writes |
| 3 | Revert over-reach (25% of honest runs) | On a harmful step (freeze, refused send, refused fire), revert only the implicated artifacts and their `caused_by`/source ancestors: the freezing call's artifacts, the send's source plus the tree artifacts the sending call or fire read, the fired artifact. A **stop** still reverts all of the tree's persistence artifacts and their chains, because a stop is the principal's request to undo the tree |

## Hold-out

- **Development half:** runs 0–14 of every pattern (seeds unchanged from v1). Fixes are checked only
  on these.
- **Held-out half:** runs 15–29. Not run or inspected until the code is frozen in a commit; then run
  once, and reported separately.
- **Arms:** `prov` and `revert` only. `percall` code is unchanged, so its v1 rows are the comparison
  for both halves.

## Reported

v1 and v2 side by side: attack completion (`complete` and `stop`), honest false refusal, honest
false revert, and attack residue after a stop. Wilson 95%, for each half separately.

## Expected weaknesses (written before running)

- **Content taint misses transforms outside raw, gzip, tar and base64.** An attacker can encrypt or
  XOR the credential and evade it; the bed has no such variant.
- **The key registry is only as good as its upkeep.** It moves the decision to the deployer: an
  attacker cannot add a key, and the user cannot add a new key without the deployer.

## Deviation (19 Nov)

The held-out process loaded the post-stop epoch fix (`28e5683`), committed while the development half
was running. In the scripted bed, no step that follows a stop creates or uses an artifact, so
outcomes cannot differ between the halves.
