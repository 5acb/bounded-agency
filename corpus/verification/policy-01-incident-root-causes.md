---
title: "Verification: findings/2026-09-24-policy-framework/01-incident-root-causes.md (round 3)"
type: verification
tags: [verification, grounded-verify, policy-framework, incidents]
aliases: ["policy-01-incident-root-causes"]
---
# Verification: findings/2026-09-24-policy-framework/01-incident-root-causes.md (round 3)

The verifier agent returned this report in its hand-back message without writing a ledger file. The coordinator transcribed it here on 2026-09-24 and checked the PocketOS quote.

**Headline:** the direction of the conclusions holds (the thesis is substantially supported; D2×D9 is the dominant pairing; 0/22 incidents are D11-only). Three items need correction before citing:
1. **Co-occurrence matrix: 6 of 55 cells are wrong** (recomputed from the table's own codes): D2×D4 3→2; D2×D7 4→3; D4×D7 1→2; D6×D10 3→2; D6×D11 1→2; D7×D10 4→3.
   - The D2×D9 list wrongly includes #17 (Sygnia-AWS, which has no D9) and omits #12 (gym booking).
   - "D4 alone (no D2/D5)" is 3/22 (#9, #13, #18), not 1/22.
   - D1 (#1) also co-occurs with D6 and D7.
2. **"19/22 (86%) boring-control preventable" is wrong and internally inconsistent.** The union of the report's own control-coverage lists covers 20/22. Only #13 (Meta internal) and #18 (Claude Mythos) are absent. The prose excludes #1 and #10, but the report's own table lists them as covered by logging or a confirmation gate. Either use 20/22 (91%), or state explicitly the judgment that #1/#9/#10 are capability-driven despite nominal coverage.
3. **#20 postmark-mcp.** "~2 weeks, ~1,500 orgs exposed" is unsupported. The source gives v1.0.16 released 17 Sep 2025, the article on 29 Sep 2025, and 1,643 npm downloads.

**Caveat on D9 = 68%.** The arithmetic is correct, but only ~6 of 15 D9 codes have a direct quote (#3, #7, #10, #11, #13, #22). The other ~9 are analyst inference, because D9 tends to be applied whenever D2/D5/D6 is present. Present "governance is the most common cause" as partly an artifact of the coding scheme.

**Adjudication, PocketOS vs Rabbit OS:** these are the same incident, and **PocketOS is correct**. Coordinator verified at `corpus/sources/web/pf-smarterx-pocketos-db-deletion.md`: "PocketOS founder Jer Crane published a viral postmortem describing how a Cursor agent running Anthropic's flagship Claude Opus 4.6 deleted his company's entire production database, plus all backups, in nine seconds." Fortune's "Rabbit OS" (`p3-fortune-com-2026-05-06-…md`) is a secondhand error.

**Spot checks.**
- Agree: #1, #2, #5–#9, #12, #14, #18, #22 (quotes verified).
- Dates unconfirmed but not contradicted: #13, #15, #16, #17, #19 (the AIID date fields are JS-rendered and blank in the saved captures).
- #21 Asana is snippet-only, as the report itself states.
