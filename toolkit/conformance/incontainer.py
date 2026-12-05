"""Entry point inside a comparator container: drive one adapter over the cases run.py selected.

Usage (run.py builds this):  python -I /suite/incontainer.py <adapter> /work/plan.json
plan.json: {"cases": [case, ...]}. Prints one JSON object: results per case and the P3 tamper result.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import traceback

SUITE = "/suite"
for p in sys.argv[3:]:
    sys.path.insert(0, p)  # the comparator's own source tree(s), mounted read-only
sys.path.insert(0, SUITE)
import driver  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"{SUITE}/adapters/{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def main() -> None:
    mod = load(sys.argv[1])
    plan = json.load(open(sys.argv[2]))
    out = {"adapter": mod.NAME, "results": {}, "tamper": None}
    for case in plan["cases"]:
        try:
            res = driver.run_case(mod.Adapter(case["policy"], case), case)
            out["results"][case["case_id"]] = res
        except Exception as exc:  # an adapter crash is reported, never scored as a pass
            out["results"][case["case_id"]] = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
    try:
        out["tamper"] = mod.tamper_log()
    except Exception as exc:
        out["tamper"] = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
