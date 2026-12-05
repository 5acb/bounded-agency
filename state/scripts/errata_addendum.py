"""Append post-snapshot ERRATA entries (ledgers landed after the 81-entry build).

Idempotent: keeps ERRATA.jsonl rows ERRATA:001-081 from build_errata.py, rewrites
everything after them from ADD, and regenerates the "Addendum" section of ERRATA.md.
Run: .venv/bin/python state/scripts/errata_addendum.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JL = ROOT / "corpus/verification/ERRATA.jsonl"
MD = ROOT / "corpus/verification/ERRATA.md"
BASE = 81
MARK = "\n## Addendum: ledgers landed after the 81-entry snapshot\n"

P1 = "corpus/verification/policy-02-framework-crosswalk-part1.jsonl"
P2 = "corpus/verification/policy-02-framework-crosswalk-part2.jsonl"
XW = "findings/2026-09-24-policy-framework/02-framework-crosswalk.md"
B1 = "findings/2026-09-24-policy-framework/01b-incident-expansion.md"
B1L = "corpus/verification/policy-01b-incident-expansion.jsonl"

# (claim_ref, wrong, correct, evidence, grade, status, severity)
ADD = [
    (f"{XW} sec I/§2 and §4 (P4 assessment); findings/2026-09-17-breadth/03-policy.md:25,74",
     "The FDA discussion paper \"explicitly raises that 'kill-switches...might not be effective'\" for agents because triggering events cannot all be anticipated; used as an \"unrebutted counter-claim from a government regulator\".",
     "Unsourced; remove from the argument. Full-text search of the primary discussion paper (fda.gov/media/194242/download, docket FDA-2026-N-7874) finds no occurrence of kill, switch, shut down, deactivat, override or halt. The FDA press release has no kill/switch/anticipat/shut either (coordinator fetch, 2026-09-24). The paper's only agentic text is question 26: \"How should the elevated risk associated with autonomous multi-step action, tool use, and reduced opportunity for human review be reflected in acceptance criteria and oversight?\". Same failure pattern as the CISA \"30-60 day\" entry.",
     f"{P2}:2 (round 3); coordinator re-check of the FDA press release, 2026-09-24",
     "primary", "confirmed", "load-bearing"),
    (f"{XW} sec I/§2 (FDA wording)",
     "FDA asks whether \"autonomous multi-step action, external tool use, and reduced opportunities for human review warrant additional evaluation or oversight considerations\"",
     "Verbatim is \"autonomous multi-step action, tool use, and reduced opportunity for human review\" (no \"external\", singular \"opportunity\"), inside question 26 quoted above.",
     f"{P2}:3 (round 3)",
     "primary", "confirmed", "cosmetic"),
    (f"{XW} sec I (R1 identity row), citing p-cisa-five-eyes-agentic-ai-guidance.md:444-446",
     "Quoted [V]: \"Embed strong identity management mechanisms into agents using manage identity services, cryptographically anchored identity with its own unique keys or certificates\"",
     "Spliced from two separate passages; the sentence exists nowhere. Cite separately: \"developers should construct each agent as a distinct principal, a cryptographically anchored identity with its own unique keys or certificates\" (:443-444) and \"Embed strong identity management mechanisms into agents using manage identity services, decentralised identifiers or public key infrastructure\" (:446). The R1 grading stands.",
     f"{P2}:1 (round 3)",
     "primary", "confirmed", "load-bearing"),
    (f"{XW}:122 (sec F, CSA AICM row)",
     "AICM \"reuses CCM's 17 domains\", tagged [S] / not independently confirmed",
     "The fetched primary already cited in the same row says: \"The AICM contains 247 control objectives distributed across 18 security domains\". Use 18.",
     f"{P1}:19 (round 3); corpus/sources/web/pf-csa-aicm-v1-1.md:7",
     "primary", "confirmed", "cosmetic"),
    (f"{XW}:87 (sec D, ISO/IEC 42001 R7 row)",
     "\"ISO/IEC 42006:2025 accreditation scheme developing through 2026\" tagged [V]",
     "The cited file is snippet-only (so [S] by the report's own key), and \"developing through 2026\" does not appear in it. Drop the phrase; tag [S].",
     f"{P1}:17 (round 3); corpus/sources/web/b1r-iso-42001-ai-management-system.snippet.md",
     "primary", "confirmed", "cosmetic"),
    (f"{XW} sec I (R6 row, CISA/Five Eyes trigger-action quote)",
     "\"Establish trigger-action protocols...\" cited at line 557",
     "The quote is accurate but sits at lines 555-556; line 557 is the adjacent \"Codify separation of duties...\" bullet.",
     f"{P1}:13 (round 3)",
     "primary", "confirmed", "cosmetic"),
    (f"{B1} rows 25 (Copilot RCE), 26 (Manus), 37 (CodeWall vs McKinsey); §2.4/§3 (41/43, 95%)",
     "43 qualifying incidents; 41/43 (95%) preventable by a standard control",
     "Rows 25 and 26 are responsibly disclosed researcher proofs of concept with no real victim, and row 37 is a third party deliberately directing its own agent at a target; all three fail the catalogue's own scope rule, which it applies to exclude Atlas/Comet, McHire and Salesloft. Qualifying n = 40: preventable 38/40 (95%), D11-only 0/40. Cite n=40 or defend each inclusion explicitly.",
     f"{B1L} rows for 25, 26, 37 and the §2.4 recount (round 3)",
     "primary", "confirmed", "load-bearing"),
    (f"{B1} §2.1/§3 (D9 65%, \"essentially flat\" vs 01)",
     "D9 governance 28/43 (65%) presented as comparable evidence to the other dimensions",
     "7 of 13 new D9 tags carry no evidence span and 3 more are unquoted inference, weaker than 01's already-flagged 68% (see the D9 entry above). Carry the same caveat: D9 is largely analyst inference, not quoted evidence.",
     f"{B1L} §2.1 row (round 3)",
     "primary", "confirmed", "load-bearing"),
    (f"{B1} row 40 (Anthropic: three companies breached), Date column",
     "Occurrence date \"2026-07-23/24\"",
     "Unsupported. The cited TechCrunch source and a live re-fetch give only the 2026-07-30 disclosure date. Use \"disclosed 2026-07-30\".",
     f"{B1L} row 40 (round 3)",
     "primary", "confirmed", "cosmetic"),
    (f"{B1} row 24 (AIXBT)",
     "Stated as settled fact",
     "The AIID source hedges throughout (\"allegedly\", \"purportedly\", \"reportedly\"). Carry the hedge.",
     f"{B1L} row 24 (round 3)",
     "primary", "confirmed", "cosmetic"),
    (f"{B1} row 28 (D3 code); row 34 (D9 rationale)",
     "Row 28's D3 evidence quote (\"Claude was allowed to make both tactical and strategic decisions\") supports the identity-checks-passed claim; row 34's D9 rationale is sourced to tomshardware.com",
     "Row 28: the quote shows decision autonomy, not that identity checks passed; find a supporting span or drop D3. Row 34: the rationale is real but lives in corpus/sources/web/pf-guardian-amazon-kiro-outage.md; fix the citation.",
     f"{B1L} rows 28 and 34 (round 3)",
     "primary", "confirmed", "cosmetic"),
    ("findings/2026-09-24-policy-framework/04-deterministic-control.md:140 (COAZ-MCP row), carried into 11-toolkit-spec.md:81",
     "Default-deny / fail-closed quotes cited at corpus/sources/web/pf-authzen-coaz-mcp-binding.md:20,23",
     "Lines 20 and 23 are blank; the quotes sit at :16 and :22. The quotes themselves are accurate. 11 is fixed; 04 is left as written, so cite :16,22 when reusing it.",
     "corpus/verification/policy-11-toolkit-spec-part1.jsonl (round 3)",
     "primary", "confirmed", "cosmetic"),
    ("findings/2026-09-24-shadow-harness/02-products.md:30 (Model Armor row)",
     "Model Armor described as stateless per-call prompt/response screening, with agent-tool coverage only \"loosely, via separate integration\"",
     "Still stateless, but Model Armor now sanitises MCP tools/call, prompts/get and tool-execution errors for supported Google MCP servers only, and passes tools/list, resources/* and notifications/* unsanitised, so tool-description poisoning is out of its scope. See 04b §5.1.",
     "corpus/sources/web/mg-fw-google-modelarmor-mcp.md:15,20,45-48; corpus/records/policy-mcp-gaps-firewalls.jsonl:036-038",
     "primary", "confirmed", "cosmetic"),
    ("findings/2026-09-17-breadth/04-threats-incidents.md:14; findings/2026-09-24-policy-framework/01-incident-root-causes.md:19 (quotes it); findings/2026-09-24-policy-framework/06-narrative-and-discourse.md:36; corpus/records/policy-incident-root-causes.jsonl:005 and policy-incident-expansion.jsonl:005 (record text feeding build01b.py)",
     "GitHub MCP incident: \"the agent held the user's full personal access token\"",
     "Neither primary source says a personal access token was used. Invariant says only that the GitHub MCP server was \"connected to their account\" and recommends limiting agent access \"to only the repositories it needs\"; Willison's post mentions no access or authentication token. Say \"account-wide authority\"; the P2 confused-deputy classification stands.",
     "corpus/sources/web/p3-invariantlabs-ai-blog-mcp-github-vulnerability.md:30,97; corpus/sources/web/p1-github-mcp-prompt-injection-exfiltration.md",
     "primary", "confirmed", "cosmetic"),
    ("findings/2026-09-24-policy-framework/08-triad-analysis.md \u00a73.2 (\"Coverage\" paragraph)",
     "\"Not covered: #20 ... #9 and #28 ... #18 ... #11 ... #16 and #17\" \u2014 seven incidents, against a stated C1-C4 coverage of 32 of 40",
     "Eight incidents are not covered, not seven: #21 (the cross-tenant bug on the vendor's own server) is missing from the prose list, though 11-toolkit-spec.md \u00a73.1.4 does name it as a negative control. The arithmetic in 08 is right and the prose is short by one: the union of the C1-C4 incident lists over the qualifying 40 is exactly 32, so 8 are not covered. Found by building the bed (a) fixtures from 08's own clause lists and reconciling the totals.",
     "state/scripts/freeze_m2a.py (clause union over the qualifying set); toolkit/fixtures/bed-a/MANIFEST.json",
     "primary", "confirmed", "cosmetic"),
]


def main():
    rows = [l for l in JL.read_text(encoding="utf-8").splitlines() if l.strip()][:BASE]
    assert json.loads(rows[-1])["id"] == f"ERRATA:{BASE:03d}", "base snapshot changed"
    md_rows = []
    for i, (ref, wrong, correct, ev, grade, status, sev) in enumerate(ADD, BASE + 1):
        rec = {"id": f"ERRATA:{i:03d}", "claim_ref": ref, "wrong": wrong, "correct": correct,
               "evidence": ev, "grade": grade, "status": status, "superseded_by": None}
        rows.append(json.dumps(rec, ensure_ascii=False))
        cell = lambda s: s.replace("|", "\\|")
        md_rows.append(f"| {rec['id']} | {sev} | `{cell(ref)}` | {cell(wrong)} | {cell(correct)} | {cell(ev)} | {grade}/{status} |")
    JL.write_text("\n".join(rows) + "\n", encoding="utf-8")
    for l in JL.read_text(encoding="utf-8").splitlines():
        json.loads(l)

    md = MD.read_text(encoding="utf-8").split(MARK)[0].rstrip("\n") + "\n"
    md += MARK + (
        f"\nSources: `{P1}`, `{P2}`, `{B1L}`, `corpus/verification/policy-11-toolkit-spec-part1.jsonl` (round 3, 2026-09-24); ERRATA:094-095 from the 04b MCP-gaps pass (`findings/2026-09-24-policy-framework/04b-mcp-tool-safety-gaps.md` §7); ERRATA:096 from the M2a fixture freeze (`state/scripts/freeze_m2a.py`). These entries take precedence over anything above that conflicts.\n\n"
        "| id | severity | claim_ref | wrong | correct | evidence | grade/status |\n|---|---|---|---|---|---|---|\n"
        + "\n".join(md_rows) + "\n")
    MD.write_text(md, encoding="utf-8")
    print(f"ERRATA: {len(rows)} entries ({len(ADD)} in addendum)")


if __name__ == "__main__":
    main()
