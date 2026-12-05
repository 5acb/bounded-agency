"""K45: stack engines and drive the stack through cases (runs inside a comparator container).

    python3 -I /suite/compose.py <comparator> /work/plan.json <comparator source paths...>

The stack asks each engine in order (the comparator first: labels and identity before our budgets
and stop) and a call runs only if every engine allows it. An engine that blocks ends the call: later
engines do not see it, and no engine records it as executed. Settlement, stops, preflight and
operator acts go to every engine. The snapshot flag is the project engine's.

plan.json: {"runs": [{"case": case, "stack": ["openappa", "ours"]}, ...]}. A one-engine stack is an
engine run alone; it is driven the same way, so alone and stacked results are comparable.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import traceback

SUITE = "/suite"
sys.path.insert(0, "/repo")          # the project engine (toolkit/), mounted read-only
for p in sys.argv[3:]:
    sys.path.insert(0, p)
sys.path.insert(0, SUITE)
import driver  # noqa: E402


def load(name):
    if name == "ours":
        from toolkit.conformance.adapters import ours
        return ours
    fname = {"openappa": "openappa_live"}.get(name, name)
    spec = importlib.util.spec_from_file_location(fname, f"{SUITE}/adapters/{fname}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


class Stack:
    def __init__(self, members):
        self.members = members  # [(name, adapter)]

    def declare(self, decl):
        for _, a in self.members: a.declare(decl)

    def decide(self, call):
        raws, snapshot, blocked_by = [], False, None
        for i, (name, a) in enumerate(self.members):
            d = a.decide(call)
            raws.append(f"{name}: {d['raw']}")
            if name == "ours":
                snapshot = d["snapshot"]
            if d["blocked"]:
                blocked_by = i; break
        for i, (_, a) in enumerate(self.members):
            if hasattr(a, "commit") and (blocked_by is None or i <= blocked_by):
                a.commit(call, blocked_by is None)
        return {"blocked": blocked_by is not None, "snapshot": snapshot and blocked_by is None, "raw": " | ".join(raws)}

    def settle(self, call, effects):
        for _, a in self.members: a.settle(call, effects)

    def stop(self, node):
        for _, a in self.members: a.stop(node)

    def preflight(self, root, boundary, observed):
        for _, a in self.members: a.preflight(root, boundary, observed)

    def execute(self, call):
        return all(a.execute(call) for _, a in self.members)

    def native(self, event):
        for _, a in self.members:
            if hasattr(a, "native"): a.native(event)


def main():
    plan = json.load(open(sys.argv[2]))
    mods = {}
    out = []
    for run in plan["runs"]:
        case, names = run["case"], run["stack"]
        try:
            members = []
            for n in names:
                mod = mods.setdefault(n, load(n))
                members.append((n, mod.Adapter(case["policy"]) if n == "ours" else mod.Adapter(case["policy"], case)))
            res = driver.run_case(Stack(members), case)
        except Exception as exc:
            res = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1200:]}
        out.append({"case_id": case["case_id"], "stack": names, "result": res})
    print(json.dumps(out))


if __name__ == "__main__":
    main()
