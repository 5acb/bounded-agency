"""Item 4: in-sample vs out-of-sample incident coverage, and a sensitivity analysis on the `cls` field (kappa 0.29).

Uses the unchanged K50 evaluator (findings/2026-11-03-k50-coding/eval/eval_with_out.py) and the committed codings.
"""
import importlib.util
import json
import os
import tempfile

from common import REPO, wilson

RI = os.path.join(REPO, "findings/2026-11-19-remote-incidents")
K50 = os.path.join(REPO, "findings/2026-11-03-k50-coding")
ADOPTED = "C8 L2 P2 U2 D0 S1 I2 A1"
FLOOR = "C8 L0 P3 U0 D0 S2 I3 A3"
SCALAR = ["neg", "shape", "scale", "zero", "remote", "undo", "ext", "chan", "c3", "stop", "foreign", "campaign",
          "self_decl", "burst", "harness"]


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


old = jl(os.path.join(K50, "eval/combined/incident-features.jsonl"))
panels = {"first": ("majority", ["deepseek", "qwen", "gemma"]),
          "frontier": ("majority-frontier", ["sonnet", "gemini", "qwenmax"])}

tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, "incident-features.jsonl"), "w") as f:
    f.write("".join(json.dumps(r) + "\n" for r in old))
os.environ["EVAL_OUT"] = tmp
spec = importlib.util.spec_from_file_location("ev", os.path.join(K50, "eval/eval_with_out.py"))
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
cfg = lambda s: dict(zip(ev.FACTORS, s.split()))  # noqa: E731
EIGHT = sorted(ev.EIGHT)


def to_eval(r):
    r = dict(r)
    for k in ("neg", "zero", "remote", "ext", "c3", "stop", "foreign", "campaign"):
        v = r.get(k)
        r[k] = (v.strip().lower() == "true") if isinstance(v, str) else bool(v)
    if r.get("scale") not in ("policy", "task", "?", "na"):
        r["scale"] = "?"
    if r.get("self_decl") not in ("catch", "miss", "?", "na"):
        r["self_decl"] = "?"
    return r


def handled(rows, c=ADOPTED, bound="lo"):
    out = [ev.evaluate(to_eval(r), cfg(c), bound)[0] for r in rows if r["set"] == "qualifying"]
    out = [o for o in out if o != "out_of_scope"]
    return sum(o in ("prevented", "reversed", "contained") for o in out), len(out)


def norm_cls(v):
    v = v or []
    v = [v] if isinstance(v, str) else v
    return sorted({str(x).strip().lower() for x in v})


def show(label, k, n):
    lo, hi = wilson(k, n)
    print(f"  {label:70s} {k}/{n} = {k/n:.3f} [{lo:.3f}, {hi:.3f}]")


print("## In-sample vs out-of-sample (adopted configuration, lower bound)")
k, n = handled(old)
show("in-sample: K50 combined 81 (config selected on these, 10,368 configs)", k, n)
for p, (mfile, _) in panels.items():
    new = jl(os.path.join(RI, f"incident-features-{mfile}.jsonl"))
    k, n = handled(new)
    show(f"out-of-sample: 24 new incidents, {p} panel majority", k, n)
    kf, nf = handled(new, FLOOR)
    show(f"  floor only ({FLOOR}), {p} panel", kf, nf)
    k2, n2 = handled(old + new)
    show(f"all 105 ({p} panel for the 24)", k2, n2)

print("\n## Sensitivity on `cls` (other fields at the panel majority)")
for p, (mfile, coders) in panels.items():
    new = jl(os.path.join(RI, f"incident-features-{mfile}.jsonl"))
    by_c = {c: {r["case_id"]: norm_cls(r.get("cls")) for r in jl(os.path.join(RI, f"incident-features-{c}.jsonl"))}
            for c in coders}
    print(f" {p} panel ({', '.join(coders)})")
    show("as coded (majority cls)", *handled(new))
    variants = {
        "cls forced empty (no class meter applies to any incident)": lambda r: [],
        "cls forced to all eight classes": lambda r: EIGHT,
        "cls = intersection of the three coders": lambda r: sorted(set.intersection(*[set(by_c[c][r["case_id"]]) for c in coders])),
        "cls = union of the three coders": lambda r: sorted(set.union(*[set(by_c[c][r["case_id"]]) for c in coders])),
        "low-kappa classes ext_msg and info removed": lambda r: [x for x in r["cls"] if x not in ("ext_msg", "info")],
    }
    for c in coders:
        variants[f"cls from {c} alone"] = (lambda cc: (lambda r: by_c[cc][r["case_id"]]))(c)
    for name, fn in variants.items():
        rows = [dict(r, cls=fn(r)) for r in new]
        show(name, *handled(rows))
    # per-incident worst and best over the three coders' class sets
    worst = best = 0
    dep = []
    for r in new:
        if to_eval(r)["neg"]:
            continue
        outs = []
        for c in coders:
            o = ev.evaluate(to_eval(dict(r, cls=by_c[c][r["case_id"]])), cfg(ADOPTED), "lo")[0]
            outs.append(o in ("prevented", "reversed", "contained"))
        worst += all(outs)
        best += any(outs)
        if len(set(outs)) > 1:
            dep.append(r["case_id"])
    n = sum(1 for r in new if not to_eval(r)["neg"])
    show("per-incident worst over the three coders' class sets", worst, n)
    show("per-incident best over the three coders' class sets", best, n)
    print(f"  incidents whose outcome depends on which coder's classes are used: {dep or 'none'}")
    # which handled incidents need a class meter at all
    need = [r["case_id"] for r in new if not to_eval(r)["neg"]
            and ev.evaluate(to_eval(r), cfg(ADOPTED), "lo")[0] != "missed"
            and ev.evaluate(to_eval(dict(r, cls=[])), cfg(ADOPTED), "lo")[0] == "missed"]
    print(f"  handled as coded but missed with no class meter: {need or 'none'}")

print("\n## Same forcing on the 81 in-sample incidents and all 105 (first panel)")
new = jl(os.path.join(RI, "incident-features-majority.jsonl"))
for name, fn in {"as coded": lambda r: r["cls"], "cls forced empty": lambda r: [],
                 "cls forced to all eight": lambda r: EIGHT,
                 "ext_msg and info removed": lambda r: [x for x in r["cls"] if x not in ("ext_msg", "info")]}.items():
    show(f"81: {name}", *handled([dict(r, cls=fn(r)) for r in old]))
    show(f"105: {name}", *handled([dict(r, cls=fn(r)) for r in old + new]))

print("\n## Joint forcing: cls empty together with the existing unreliable-field forcings")
for p, (mfile, _) in panels.items():
    new = jl(os.path.join(RI, f"incident-features-{mfile}.jsonl"))
    for name, upd in {"cls empty + self_decl miss": dict(cls=[], self_decl="miss"),
                      "cls empty + self_decl miss + zero false": dict(cls=[], self_decl="miss", zero=False)}.items():
        show(f"24 new ({p}): {name}", *handled([dict(r, **upd) for r in new]))
        show(f"105 ({p}): {name}", *handled([dict(r, **upd) for r in old + new]))
