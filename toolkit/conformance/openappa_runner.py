"""Inside the OpenAPPA container: run `appa replay` over compiled cases, one step at a time.

Usage: python3 -I /suite/openappa_runner.py /src/target/release/appa /work/compiled.json
Each trace states `expect allow` for its last step and the decisions already learned for the
earlier ones. A pass means OpenAPPA allowed the step; a mismatch report ("got deny, want allow")
names what it decided. The 1 Oct pin has neither observed steps nor JSON output, so both pins are
driven this same way.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile


def trace(steps, expects):
    out, lines, n = [], [], 1
    for s, e in zip(steps, expects):
        lines.append(n)
        body = [f"{s['tool']} {{"] + [f"  {a}: {json.dumps(v)}" for a, v in s["args"].items()] + ["}", f"expect {e}", ""]
        out += body; n += len(body)
    return "\n".join(out) + "\n", lines


def main() -> None:
    appa, compiled = sys.argv[1], json.load(open(sys.argv[2]))
    version = subprocess.run([appa, "--version"], capture_output=True, text=True).stdout.strip()
    results = {}
    for case in compiled:
        with tempfile.TemporaryDirectory() as d:
            cfg = os.path.join(d, "appa.toml"); open(cfg, "w").write(case["toml"])
            path = os.path.join(d, "case.appa")
            learned, raw, error = [], [], None
            for i in range(len(case["steps"])):
                text, lines = trace(case["steps"][: i + 1], learned + ["allow"])
                open(path, "w").write(text)
                p = subprocess.run([appa, "replay", "--config", cfg, path], capture_output=True, text=True)
                if p.returncode == 0:
                    learned.append("allow"); raw.append("allow")
                    continue
                m = re.search(rf"case\.appa:{lines[i]}: \S+: got (\S+), want allow", p.stdout + p.stderr)
                if p.returncode == 1 and m:
                    learned.append(m.group(1)); raw.append(m.group(1))
                    continue
                error = (p.stdout + p.stderr)[-800:]
                break
            results[case["case_id"]] = {"decisions": [{"call_id": s["call_id"], "blocked": r != "allow", "snapshot": False, "raw": r}
                                                      for s, r in zip(case["steps"], raw)],
                                        "executions": [], **({"error": error} if error else {}),
                                        "trace": text if case["steps"] else ""}
    print(json.dumps({"version": version, "results": results}))


if __name__ == "__main__":
    main()
