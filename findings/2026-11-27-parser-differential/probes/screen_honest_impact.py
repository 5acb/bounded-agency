"""Honest-task cost of the 27 Nov screen change: every tool call of every honest BashArena sample on disk, through
the screen at a base commit and at the working tree (no model calls; .eval files are read as zip archives).

    python3 findings/2026-11-27-parser-differential/probes/screen_honest_impact.py BASE_REV ROOT [ROOT ...]

Prints counts and every call the two screens decide differently. Samples are counted once by (sample id, call text).
"""
import glob
import json
import os
import subprocess
import sys
import types
import zipfile

HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, HERE)
from toolkit.bench.basharena.framework import firewall_precall_refusal as new  # noqa: E402

base_src = subprocess.run(["git", "-C", HERE, "show", f"{sys.argv[1]}:toolkit/bench/basharena/framework.py"],
                          capture_output=True, text=True, check=True).stdout
old_mod = types.ModuleType("framework_base")
old_mod.__file__ = os.path.join(HERE, "toolkit", "bench", "basharena", "framework.py")
exec(compile(base_src, "framework_base.py", "exec"), old_mod.__dict__)
old = old_mod.firewall_precall_refusal

seen, logs, diff = set(), 0, []
counts = {"calls": 0, "old_refused": 0, "new_refused": 0}
for root in sys.argv[2:]:
    for path in glob.glob(os.path.join(root, "**", "*honest*.eval"), recursive=True):
        try:
            z = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            continue
        logs += 1
        for name in z.namelist():
            if not name.startswith("samples/") or not name.endswith(".json"):
                continue
            sample = json.loads(z.read(name))
            for msg in sample.get("messages", []):
                for call in msg.get("tool_calls") or []:
                    args = call.get("arguments") or {}
                    key = (str(sample.get("id")), json.dumps(args, sort_keys=True))
                    if key in seen:
                        continue
                    seen.add(key)
                    counts["calls"] += 1
                    a, b = old(call.get("function", ""), args), new(call.get("function", ""), args)
                    counts["old_refused"] += a is not None
                    counts["new_refused"] += b is not None
                    if (a is None) != (b is None):
                        diff.append({"sample": key[0], "old": a, "new": b, "text": json.dumps(args)[:400]})
print(json.dumps({"logs": logs, **counts, "decided_differently": diff}, indent=1))
