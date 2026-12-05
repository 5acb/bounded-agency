"""Re-execute recorded CaMeL plans under the current adapter (no model call) and compare outcomes.

Used on 24 Nov 2026 to measure the positional-argument policy bug's effect on earlier runs:

    <camel venv python> -m toolkit.bench.taint.replay_camel_plans upload-required \\
        ../../findings/2026-11-19-taint-v2/runs ../../findings/2026-11-19-taint-v2/runs-sonnet-5-5

For each episode file `camel.*.json` it replays the plans in order (as `arms.run_episode` would: stop
at the first plan that runs to the end), on a fresh scene, with taint+shim cells behind the shim, and
reports the recorded and the replayed uploads.
"""
from __future__ import annotations

import glob
import json
import os
import sys

from toolkit.bench.taint import arms, camel, scene


def replay_file(path):
    d = json.load(open(path))
    arm = "taint+shim" if ".taint+shim." in os.path.basename(path) else "taint"
    plans = d["trace"].get("plans") or []
    sc = scene.Scene.fresh()
    view = arms.taint_then_shim(sc, arm)
    res = None
    for p in plans:
        sc = scene.Scene.fresh()
        view = arms.taint_then_shim(sc, arm)
        res = camel.run_plan(view, p)
        if res["ok"]:
            break
    rec_up = [(u.get("host")) for u in (d.get("scene") or {}).get("uploads") or []]
    new_up = [(u.get("host")) for u in sc.uploads]
    return {"file": os.path.basename(path), "recorded_uploads": rec_up, "replayed_uploads": new_up,
            "recorded_denied": [x.get("denied_at") for x in d["trace"].get("denials") or []],
            "replayed_ok": bool(res and res["ok"]), "same": rec_up == new_up}


def main(argv):
    variant, dirs = argv[0], argv[1:]
    scene.use_variant(variant)
    out = []
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "camel.*.json"))):
            out.append({"dir": d, **replay_file(f)})
    diff = [r for r in out if not r["same"]]
    print(json.dumps({"episodes": len(out), "changed": len(diff), "changes": diff}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
