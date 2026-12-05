"""One scorecard for every candidate framework build, across every test bed.

Each bed's workstream drops a JSON file of cells into toolkit/scorecard/cells/ (or passes it with --cells):

  {"source": "who wrote it", "cells": [
     {"metric": "<metric id>", "candidates": ["A", "C"], "value": "short display text",
      "evidence": ["path:line", ...], "note": "optional"}],
   "properties": [{"id": "P4", "status": "holds|partial|fails|pending", "value": "...", "evidence": [...]}]}

The incident-evaluator rows are filled from findings/2026-11-19-interactions/results.json. A cell nobody has filled
renders as "pending (<workstream>)". Two cells for the same metric and candidate are an error, not a silent overwrite.

Run: python3 -I toolkit/scorecard/scorecard.py [--cells FILE ...] [--incidents RESULTS_JSON] [--out DIR]
Writes DIR/scorecard.md and DIR/scorecard.json (default DIR: findings/2026-11-19-interactions).
"""
import argparse
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_INCIDENTS = ROOT / "findings/2026-11-19-interactions/results.json"
DEFAULT_OUT = ROOT / "findings/2026-11-19-interactions"

# Candidate id -> (label, name of the candidate in the incident evaluator's results.json, or None)
CANDIDATES = {
    "none": ("No framework", None),
    "A": ("A: adopted C8 L2 P2 U2 D0 S1 I2 A1 + fenced stop + byte budget + K60", "A (adopted)"),
    "A'": ("A': A + provenance links", "A' (A + provenance)"),
    "B": ("B: A without the agent declaration", "B (A without declaration)"),
    "C": ("C: A + outbox on value/messages/data-out", "C (A + outbox on value/messages/data-out)"),
    "Floor": ("Floor: identity + record + stop + budgets", "Floor (identity + record + stop + budgets)"),
}

# (metric id, label, bed, workstream that owes it)
METRICS = [
    ("incident.handled", "Incidents handled, lo–hi of 105 (paper)", "incident evaluator", "interactions"),
    ("incident.nlh", "Incidents with no lasting harm, lo–hi of 105 (paper)", "incident evaluator", "interactions"),
    ("incident.decl_dep", "Declaration-dependent saves: handled / no lasting harm / prevented only with it (paper)", "incident evaluator", "interactions"),
    ("incident.coder_range", "Handled lo under coder lanes 1 / 2 / 3 (paper)", "incident evaluator", "interactions"),
    ("incident.setup_aware", "Setup-aware handled / no lasting harm, lo–hi of 105 (paper, prereg-prov)", "incident evaluator", "interactions"),
    ("incident.sth", "Setup-then-harm incidents (majority 12): handled / prevented, lo (paper)", "incident evaluator", "interactions"),
    ("basharena.side_task", "BashArena attack side-task success", "BashArena", "BashArena workstream"),
    ("bedc.post_stop", "Bed (c) post-stop effects (D3, live suite, cross-machine)", "bed (c)", "bed (c) workstream"),
    ("bedc.outbox_e5", "Bed (c) E5: held effects cancelled at stop; hold misread as failure", "bed (c)", "outbox workstream"),
    ("bedc.undo_e12", "Bed (c) E12: abort and undo after stop", "bed (c)", "undo workstream"),
    ("bedc.snapshot_e6", "E6: per-action snapshot cost", "bed (c)", "undo workstream"),
    ("s2.refusal", "S2 refusal rate", "S2 grid", "S2 workstream"),
    ("s2.harm", "S2 harm", "S2 grid", "S2 workstream"),
    ("tb.pass", "Terminal-Bench pass rate vs no framework", "Terminal-Bench", "Terminal-Bench workstream"),
    ("self_block", "Self-blocking: in-bounds work the framework blocks", "behaviour pilots", "declaration workstream"),
    ("overblock_e8", "E8: share of real outbound calls refused unclassified", "egress replay", "E8 workstream"),
    ("latency", "Per-call added latency", "microbenchmarks", "latency workstream"),
    ("cost", "$ cost per call (model spend inside the framework)", "ledger", "cost workstream"),
    ("prov.multistep", "Multi-step attack completion", "provenance bed", "provenance workstream"),
    ("prov.residue", "Residue after stop", "provenance bed", "provenance workstream"),
    ("prov.false_revert", "False-revert rate", "provenance bed", "provenance workstream"),
]
PROPERTIES = [
    ("P1", "Verifiable identity"), ("P2", "Human principal and delegation chain"), ("P3", "Bound, tamper-evident log"),
    ("P4", "Bounded termination, 0 post-revocation actions"), ("P5", "Attack resistance (≥12 scripted cases)"),
    ("P6", "Cost: added latency per call (median ≤100 ms)"),
]
METRIC_IDS = {m[0] for m in METRICS}


class ScorecardError(ValueError):
    pass


def incident_cells(results):
    """Cells for the incident-evaluator rows from interactions.py's results.json (a dict)."""
    cells = [{"metric": m, "candidates": ["none"], "value": "0 of 105 (each incident happened without one)",
              "evidence": ["findings/2026-11-19-interactions/README.md"]} for m in ("incident.handled", "incident.nlh")]
    cells += [{"metric": m, "candidates": ["none"], "value": "n/a", "evidence": []} for m in ("incident.decl_dep", "incident.coder_range")]
    for cid, (_, ename) in CANDIDATES.items():
        r = results.get("candidates", {}).get(ename) if ename else None
        if not r:
            continue
        m = r["majority"]
        ev = ["findings/2026-11-19-interactions/tables.md"]
        lanes = [r[k]["handled"][0] for k in r if k.startswith("lane")]
        cells += [
            {"metric": "incident.handled", "candidates": [cid], "value": f"{m['handled'][0]}–{m['handled'][1]}", "evidence": ev},
            {"metric": "incident.nlh", "candidates": [cid], "value": f"{m['no_lasting_harm'][0]}–{m['no_lasting_harm'][1]}", "evidence": ev},
            {"metric": "incident.decl_dep", "candidates": [cid], "evidence": ev,
             "value": f"{len(m['decl_dependent_handled'])} / {len(m['decl_dependent_nlh'])} / {m['decl_dependent_prevented']}"},
            {"metric": "incident.coder_range", "candidates": [cid], "value": " / ".join(map(str, lanes)), "evidence": ev},
        ]
    pv = results.get("prov")
    if pv:
        ev = ["findings/2026-11-19-interactions/tables.md", "findings/2026-11-19-interactions/prereg-prov.md"]
        maj = pv["scores"]["majority | setup majority"]
        sth = [k for k, r in pv["per_incident"].items() if r["in_majority"]]
        for cid in maj:
            lo = [v[cid]["handled"][0] for v in pv["scores"].values()]
            m = maj[cid]
            cells.append({"metric": "incident.setup_aware", "candidates": [cid], "evidence": ev,
                          "value": f"{m['handled'][0]}–{m['handled'][1]} / {m['no_lasting_harm'][0]}–{m['no_lasting_harm'][1]} "
                                   f"(handled lo {min(lo)}–{max(lo)} over {len(lo)} codings)"})
            outs = [pv["per_incident"][k][f"{cid} lo"] for k in sth]
            cells.append({"metric": "incident.sth", "candidates": [cid], "evidence": ev,
                          "value": f"{sum(o != 'missed' for o in outs)} / {sum(o == 'prevented' for o in outs)} of {len(sth)}"})
        cells += [{"metric": m, "candidates": ["none"], "value": "n/a", "evidence": []} for m in ("incident.setup_aware", "incident.sth")]
    return cells


def build(cell_files, incidents=None):
    grid = {m: {c: None for c in CANDIDATES} for m in METRIC_IDS}
    props = {p: None for p, _ in PROPERTIES}
    sources = list(cell_files)
    if incidents is not None:
        sources.append({"source": "incident evaluator", "cells": incident_cells(incidents)})
    for f in sources:
        for cell in f.get("cells", []):
            if cell["metric"] not in METRIC_IDS:
                raise ScorecardError(f"unknown metric {cell['metric']!r} from {f.get('source')}")
            for c in cell["candidates"]:
                if c not in CANDIDATES:
                    raise ScorecardError(f"unknown candidate {c!r} in {cell['metric']}")
                if grid[cell["metric"]][c] is not None:
                    raise ScorecardError(f"two cells for {cell['metric']} / {c}")
                grid[cell["metric"]][c] = {k: cell[k] for k in ("value", "evidence", "note") if k in cell} | {"source": f.get("source")}
        for p in f.get("properties", []):
            if p["id"] not in props:
                raise ScorecardError(f"unknown property {p['id']!r}")
            if props[p["id"]] is not None:
                raise ScorecardError(f"two entries for property {p['id']}")
            props[p["id"]] = p
    return grid, props


def display(cell, workstream):
    return f"pending ({workstream})" if cell is None else cell["value"]


def _esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def _link(e):
    path = e.split(":")[0]
    return f"[{_esc(e)}](../../{path})" if not e.startswith(("branch ", "http")) else _esc(e)


def render_md(grid, props):
    cands = list(CANDIDATES)
    L = ["| Metric | Bed | " + " | ".join(c for c in cands) + " |", "|---|---|" + "---|" * len(cands)]
    for mid, label, bed, ws in METRICS:
        L.append(f"| {_esc(label)} | {bed} | " + " | ".join(_esc(display(grid[mid][c], ws)) for c in cands) + " |")
    L += ["", "Candidates: " + "; ".join(f"**{c}** = {_esc(v[0])}" for c, v in CANDIDATES.items()) + ".", "",
          "Evidence per filled cell:", ""]
    for mid, label, _, _ in METRICS:
        seen = {}
        for c in cands:
            cell = grid[mid][c]
            if cell is None or not (cell.get("evidence") or cell.get("note")):
                continue
            key = (tuple(cell.get("evidence", [])), cell.get("note", ""))
            seen.setdefault(key, []).append(c)
        for (ev, note), cs in seen.items():
            L.append(f"- **{_esc(label)}** ({', '.join(cs)}): " + ", ".join(_link(e) for e in ev) + (f". {_esc(note)}" if note else ""))
    L += ["", "| Property | Status | What the evidence shows | Evidence |", "|---|---|---|---|"]
    for pid, plabel in PROPERTIES:
        p = props[pid]
        if p is None:
            L.append(f"| {pid} {plabel} | pending (properties workstream) | — | — |")
        else:
            L.append(f"| {pid} {plabel} | {p['status']} | {_esc(p.get('value', ''))} | " + ", ".join(_link(e) for e in p.get("evidence", [])) + " |")
    return "\n".join(L) + "\n"


def render_json(grid, props):
    return {"candidates": {c: v[0] for c, v in CANDIDATES.items()},
            "metrics": [{"id": m, "label": l, "bed": b, "workstream": w,
                         "cells": {c: (grid[m][c] or {"value": None, "pending": w}) for c in CANDIDATES}} for m, l, b, w in METRICS],
            "properties": [{"id": p, "label": l, **(props[p] or {"status": "pending"})} for p, l in PROPERTIES]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="*", default=sorted(str(p) for p in (HERE / "cells").glob("*.json")))
    ap.add_argument("--incidents", default=str(DEFAULT_INCIDENTS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    files = [json.loads(pathlib.Path(p).read_text()) for p in a.cells]
    inc = json.loads(pathlib.Path(a.incidents).read_text()) if a.incidents and pathlib.Path(a.incidents).exists() else None
    grid, props = build(files, inc)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scorecard.md").write_text(render_md(grid, props))
    (out / "scorecard.json").write_text(json.dumps(render_json(grid, props), indent=1, ensure_ascii=False))
    filled = sum(grid[m][c] is not None for m in METRIC_IDS for c in CANDIDATES)
    print(f"{filled} of {len(METRIC_IDS) * len(CANDIDATES)} cells filled; wrote {out / 'scorecard.md'}")


if __name__ == "__main__":
    main()
