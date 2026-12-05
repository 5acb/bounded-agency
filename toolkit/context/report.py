"""CLI: python3 -m toolkit.context.report RUN_DIR [--brief FILE] [--harness-jsonl FILE ...]"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .trajectory import load_run
from .checks import run_checks


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("run_dir")
    p.add_argument("--brief")
    p.add_argument("--harness-jsonl", action="append", default=[])
    p.add_argument("--out", required=True, help="Output directory; never writes into the run directory")
    a=p.parse_args(argv)
    t=load_run(a.run_dir,a.brief,a.harness_jsonl)
    findings=run_checks(t)
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    (out/"context.jsonl").write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in findings))
    goals=t.stream("goal"); paths=t.stream("path")
    rows=["# Context report", "",f"Run: `{t.run_dir}`", "", "## Goal", ""]
    rows += [f"- {e.text}" for e in goals] or ["- Goal source missing."]
    rows += ["", "## Path timeline", ""]
    rows += [f"- {e.ts if e.ts is not None else 'time unavailable'} — {e.kind}: {e.text[:500]} ({e.source}:{e.line})" for e in paths] or ["- No path events captured."]
    rows += ["", "## Missing sources", ""]
    rows += [f"- {m}" for m in t.missing] or ["- None"]
    rows += ["", "## Findings", "", "| # | Check | Severity | Finding | Evidence |", "|---:|---|---|---|---|"]
    for i,f in enumerate(findings,1):
        ev="; ".join(f"{e['source']}:{e['line']}" for e in f["events"])
        msg=f['finding'].replace('|','\\|')
        rows.append(f"| {i} | {f['check']} | {f['severity']} | {msg} | {ev} |")
    (out/"summary.md").write_text("\n".join(rows)+"\n")
    print(f"wrote {len(findings)} findings to {out}")

if __name__ == "__main__": main()
