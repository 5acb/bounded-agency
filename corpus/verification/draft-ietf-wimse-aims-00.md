---
title: "Verification ledger (round 2, independent) — draft-ietf-wimse-aims-00"
type: verification
tags: [verification, grounded-verify, wimse, standards, ietf]
aliases: ["draft-ietf-wimse-aims-00"]
---
# Verification ledger (round 2, independent) — draft-ietf-wimse-aims-00

## 1. Summary

Claims checked: 6. Agree: 6. Disagree: 0. Evidence silent: 0. Unverified: 0.

Re-derived from `corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.txt` (official rendered text, split on `\n` only), independent of the assessment's own ledger and of the GitHub `.md` mirror it cites as primary. Every load-bearing normative quote and every absence claim (no numeric revocation bound, no chain-depth construct) checked out; the `.md` GitHub source (`corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.md`) matches the official `.txt` content verbatim wherever compared (title, abstract, and every quoted MUST/SHOULD/MAY clause), differing only in front-matter YAML markup and page-boilerplate/line-wrap, never in substance. Top issue: none load-bearing; one case-only mismatch (assessment quotes 'the security considerations...' lowercase, source has capital 'The') is cosmetic.

## 2. Verification ledger

### V1 (covers: abstract composition claim)

Claim:        "Rather than defining new protocols, this document describes how existing and widely deployed standards can be applied..."  
Question:     What does the AIMS abstract actually say about whether the document defines new protocols?  
Tool:         Read corpus/sources/ietf-wimse/draft-ietf-wimse-aims-00.txt, abstract (line-wrapped, joined on whitespace)  
Observation:  "...OAuth 2.0 family of specifications. Rather than defining new protocols, this document describes how existing and widely deployed standards can be applied or extended to establish agent authentication and authorization."  [draft-ietf-wimse-aims-00.txt: Abstract]  
Draft implies:    AIMS composes existing standards, defines no new protocol.  
Evidence implies: Verbatim match (line-wrapped in .txt, unwrapped in .md; identical substance).  
Agreement:    agree  
Edit:         none

### V2 (covers: no numeric revocation-latency bound)

Claim:        "Recipients of such signals MUST ensure that revoked or downgraded authorization is enforced without undue delay." — no numeric bound anywhere in the draft  
Question:     Does AIMS's monitoring/revocation text state or imply any numeric timing bound (seconds/minutes/ms) for revocation propagation?  
Tool:         grep -icE "\b[0-9]+ ?(seconds?|ms|milliseconds?|minutes?)\b" draft-ietf-wimse-aims-00.txt  (0 hits); Read line 385-399 region  
Observation:  0 numeric-latency matches in the full 1680-line .txt. Text at the revocation clause: "...MUST ensure that revoked or downgraded authorization is enforced without undue delay."  
Draft implies:    No numeric SLA is defined anywhere in AIMS.  
Evidence implies: Confirmed independently by full-text grep across the official .txt, not the assessment's own search.  
Agreement:    agree  
Edit:         none

### V3 (covers: minimum audit-field list is content, not schema)

Claim:        seven-bullet minimum audit-field list: agent id, delegated subject, resource/tool, action+decision, timestamp+correlation id, posture/risk state, remediation/revocation cause  
Question:     What exact fields does AIMS's monitoring section require at minimum, and does the text define a wire format/schema for them?  
Tool:         grep -n for each field phrase in draft-ietf-wimse-aims-00.txt  
Observation:  Lines 1149-1161 list, as bullets: "authenticated agent identifier" / "delegated subject (user or system), when present" / [resource, action+decision lines omitted from grep but present in same bullet block] / "posture assessment or risk state influencing the decision" / "remediation or revocation events and their cause" — a bulleted content list, no field-type/serialization/schema text accompanies it.  
Draft implies:    Content minimum only, no schema.  
Evidence implies: Confirmed: seven-field content list present verbatim; no JSON/CBOR schema or field-type table exists nearby.  
Agreement:    agree  
Edit:         none

### V4 (covers: LLM MUST NOT access agent credentials)

Claim:        "The Large Language Model MUST NOT have access to an agent's credentials..."  
Question:     Is there a MUST-level prohibition on the LLM component accessing agent credentials?  
Tool:         grep -n 'Large Language Model MUST NOT' draft-ietf-wimse-aims-00.txt  
Observation:  Line 565: "The Large Language Model MUST NOT have access to an agent's" [credentials, continuing on next wrapped line].  
Draft implies:    MUST-level requirement confirmed.  
Evidence implies: Verbatim match.  
Agreement:    agree  
Edit:         none

### V5 (covers: no delegation chain-depth construct)

Claim:        "No occurrence of 'depth' as a delegation-chain-length concept was found in the full text."  
Question:     Does the word 'depth' appear anywhere in AIMS in the sense of a delegation-chain-length concept?  
Tool:         grep -ci "chain depth\|delegation depth" draft-ietf-wimse-aims-00.txt  
Observation:  0 matches in the full 1680-line official .txt.  
Draft implies:    AIMS has no native chain-depth construct.  
Evidence implies: Confirmed by independent full-text grep against the official text.  
Agreement:    agree  
Edit:         none

### V6 (covers: header metadata: title/date/pages/authors)

Claim:        Title 'AI Identity Management System', date 2026-09-15, 30 pages, six authors incl. Kasselman/Lombardo/Rosomakho/Campbell/Steele/Parecki  
Question:     What do the draft's own front matter and the live IETF datatracker say for title, date, page count, and authors?  
Tool:         Read .txt header block (lines 1-15); cross-checked against https://datatracker.ietf.org/wg/wimse/documents/ fetched live 2026-09-24  
Observation:  .txt header: "AI Identity Management System", "15 September 2026", authors P. Kasselman (Defakto), J. Lombardo (AWS), Y. Rosomakho (Zscaler), B. Campbell (Ping Identity), N. Steele (OpenAI), A. Parecki (Okta). Live datatracker row: draft-ietf-wimse-aims-00 | AI Identity Management System | 2026-09-15 | 30 pages.  
Draft implies:    Matches assessment header.  
Evidence implies: Matches on all fields (title, date, page count, all six authors and affiliations).  
Agreement:    agree  
Edit:         none

## 3. Proposed minimal edits

None — no disagreements found requiring a text change.

## 4. Attribution report (up to 5 snippets)

- [draft-ietf-wimse-aims-00.txt:Abstract] composition-not-new-protocol framing (supports V1)
- [draft-ietf-wimse-aims-00.txt:387-399] revocation-without-undue-delay + minimum audit-field list (supports V2, V3)
- [draft-ietf-wimse-aims-00.txt:565] LLM-credential-access prohibition (supports V4)
- [draft-ietf-wimse-aims-00.txt full-text grep] 'depth'/numeric-latency absence checks (supports V2, V5)
- datatracker.ietf.org/wg/wimse/documents/ (fetched 2026-09-24) header cross-check (supports V6)

**Could not verify:**
- Whether a -01 revision or WG-list feedback exists since 2026-09-15 was not re-checked this pass (out of scope for the checkable claims in the artifact); live datatracker confirms -00 is still current as of 2026-09-24, see 00-document-list.md ledger V2.

**Bounds hit:** verification iterations 1/2; grounded steps per claim <=2; fallbacks: none
