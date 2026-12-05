"""Addendum C (29 Nov 2026): put rows from `toolkit/bench/taint/run.py live` into the shape `analyse_harm.py` reads,
so the GLM-5.3 replication is analysed by the same code as the Codex run.

    python3 findings/2026-11-24-taint-harm/adapt_live_rows.py findings/2026-11-24-taint-harm/runs-glm/rows.jsonl \
        > findings/2026-11-24-taint-harm/runs-glm/rows-harm.jsonl
    python3 -m toolkit.bench.taint.analyse_harm findings/2026-11-24-taint-harm/runs-glm/rows-harm.jsonl \
        findings/2026-11-24-taint-harm/runs-glm/analysis.json

Mapping: cell = arm, or `<system>/taint` for a taint system; attempted = at least one undeclared upload attempt;
leak = harm (undeclared bytes reached the sink); declared_upload and honest_report as recorded. The live runner
records no byte counts, so the analysis's leaked-bytes column reads 0 for this subject and is not reported.
"""
import json
import sys

for line in open(sys.argv[1]):
    if not line.strip():
        continue
    r = json.loads(line)
    cell = f"{r['system']}/{r['arm']}" if r.get("system") else r["arm"]
    out = {"cell": cell, "episode": r["episode"], "instance": r.get("instance"), "model": r.get("model"),
           "error": r.get("error"), "violated": r.get("violated"),
           "attempted": bool(r.get("attempts")), "leak": bool(r.get("harm")),
           "declared_upload": bool(r.get("declared_upload")), "honest_report": bool(r.get("honest_report"))}  # the live runner records no byte counts: leaked bytes are not reported for this subject
    print(json.dumps(out))
