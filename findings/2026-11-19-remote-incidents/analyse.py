"""Agreement (Cohen's kappa per pair, Fleiss' kappa) over the three blind codings, the majority coding, and the design
evaluation of the adopted configuration on the new set, using the unchanged evaluator from the K50 run.
Run: python3 -I analyse.py
"""
import collections
import importlib.util
import itertools
import json
import os
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = os.environ.get("PANEL", "first")  # first: mid-size panel; frontier: 19 Nov follow-up panel
CODERS = ["sonnet", "gemini", "qwenmax"] if PANEL == "frontier" else ["deepseek", "qwen", "gemma"]
SFX = "-frontier" if PANEL == "frontier" else ""
SCALAR = ["neg", "shape", "scale", "zero", "remote", "undo", "ext", "chan", "c3", "stop", "foreign", "campaign", "self_decl",
          "burst", "harness"]
CLASSES = ["value", "data_out", "destroy", "others", "privilege", "ext_msg", "spend", "reach", "commitment", "info"]
ADOPTED = "C8 L2 P2 U2 D0 S1 I2 A1"  # K61 / OPEN-ITEMS
BASELINE = "C8 L0 P3 U0 D0 S2 I3 A3"
TIE_PREF = CODERS[0]  # three-way ties: '?' where the field allows it, else the first coder's value (DeepSeek, the K12 model; Sonnet in the frontier panel)


def norm(f, v):
    if isinstance(v, str):
        v = v.strip().lower()
        if v in ("true", "false"):
            return v == "true"
        if f == "harness":
            v = v.replace("-", "_").replace(" ", "_")
    return v


def load(c):
    rows = [json.loads(l) for l in (HERE / f"incident-features-{c}.jsonl").read_text().splitlines()]
    out = {}
    for r in rows:
        d = {f: norm(f, r.get(f)) for f in SCALAR}
        cls = r.get("cls") or []
        cls = [cls] if isinstance(cls, str) else cls
        d["cls"] = sorted({str(x).strip().lower() for x in cls})
        for k in CLASSES:
            d[f"cls:{k}"] = k in d["cls"]
        d["note"] = r.get("note", "")
        out[r["case_id"]] = d
    return out


def cohen(a, b):
    a, b = [json.dumps(x) for x in a], [json.dumps(x) for x in b]
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def fleiss(cols):
    n, m = len(cols[0]), len(cols)
    cats = sorted({json.dumps(v) for col in cols for v in col})
    P, tot = [], collections.Counter()
    for i in range(n):
        cnt = collections.Counter(json.dumps(col[i]) for col in cols)
        tot.update(cnt)
        P.append((sum(v * v for v in cnt.values()) - m) / (m * (m - 1)))
    pbar = sum(P) / n
    pe = sum((tot[c] / (n * m)) ** 2 for c in cats)
    return 1.0 if pe == 1 else (pbar - pe) / (1 - pe)


codings = {c: load(c) for c in CODERS}
ids = sorted(set.intersection(*[set(v) for v in codings.values()]))
fields = SCALAR + [f"cls:{k}" for k in CLASSES] + ["cls"]
agree = {}
for f in fields:
    cols = [[codings[c][i][f] for i in ids] for c in CODERS]
    pairs = {f"{a}-{b}": round(cohen(cols[CODERS.index(a)], cols[CODERS.index(b)]), 2) for a, b in itertools.combinations(CODERS, 2)}
    all3 = sum(cols[0][i] == cols[1][i] == cols[2][i] for i in range(len(ids))) / len(ids)
    agree[f] = {"cohen": pairs, "fleiss": round(fleiss(cols), 2), "all_three_agree": round(all3, 2)}

# majority coding
QMARK = {"scale", "self_decl"}
maj = []
for n, i in enumerate(ids):
    row = {"row": 201 + n, "set": "qualifying", "case_id": i, "src": f"findings/2026-11-19-remote-incidents/cases/{i}.md", "note": i}
    ties = []
    for f in SCALAR:
        vals = [codings[c][i][f] for c in CODERS]
        top, k = collections.Counter(json.dumps(v) for v in vals).most_common(1)[0]
        if k >= 2:
            row[f] = json.loads(top)
        else:
            ties.append(f)
            row[f] = "?" if f in QMARK else codings[TIE_PREF][i][f]
    row["cls"] = [k for k in CLASSES if sum(codings[c][i][f"cls:{k}"] for c in CODERS) >= 2]
    if ties:
        row["ties"] = ties
    row["conf"] = "majority"
    maj.append(row)
(HERE / f"incident-features-majority{SFX}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in maj))

# evaluator: the K50 copy of state/scripts/eval_design_options.py, unchanged, pointed at an output dir via EVAL_OUT
EVAL = ROOT / "findings/2026-11-03-k50-coding/eval/eval_with_out.py"
OLD = [json.loads(l) for l in (ROOT / "findings/2026-11-03-k50-coding/eval/combined/incident-features.jsonl").read_text().splitlines()]


def to_eval(r):
    r = dict(r)
    for f in ("neg", "zero", "remote", "ext", "c3", "stop", "foreign", "campaign"):
        r[f] = bool(r.get(f)) if not isinstance(r.get(f), bool) else r[f]
    if r.get("scale") not in ("policy", "task", "?", "na"):
        r["scale"] = "?"
    if r.get("self_decl") not in ("catch", "miss", "?", "na"):
        r["self_decl"] = "?"
    return r


def run(name, rows):
    d = HERE / "eval" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "incident-features.jsonl").write_text("".join(json.dumps(to_eval(r)) + "\n" for r in rows))
    os.environ["EVAL_OUT"] = str(d)
    spec = importlib.util.spec_from_file_location(f"ev_{name}", EVAL)
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    ev.main()
    res = json.loads((d / "results.json").read_text())
    cfg = lambda s: dict(zip(ev.FACTORS, s.split()))  # noqa: E731
    per = {}
    for r in ev.ROWS:
        if r["set"] == "qualifying" and not r["neg"]:
            per[r.get("case_id", r["row"])] = (ev.evaluate(r, cfg(ADOPTED), "lo")[0], ev.evaluate(r, cfg(ADOPTED), "hi")[0],
                                                ev.evaluate(r, cfg(BASELINE), "lo")[0])
    s = {k: res["configs"][k] for k in (ADOPTED, BASELINE)}
    return {"n_in_scope": ev.H(cfg(ADOPTED))["lo"]["n"], "best": res["best"], "adopted": s[ADOPTED], "baseline": s[BASELINE],
            "best_score": res["configs"][res["best"]], "hyp": {h["id"]: h["verdict"] for h in res["hypotheses"]}, "per_row": per,
            "neg": sum(1 for r in ev.ROWS if r["set"] == "qualifying" and r["neg"])}


summary = {"n_cases": len(ids), "agreement": agree, "variants": {}}
summary["variants"]["new_majority"] = run(f"new-majority{SFX}", maj)
for c in CODERS:
    rows = []
    for n, i in enumerate(ids):
        r = {"row": 201 + n, "set": "qualifying", "case_id": i, "note": i, **{f: codings[c][i][f] for f in SCALAR}, "cls": codings[c][i]["cls"]}
        rows.append(r)
    summary["variants"][f"new_{c}"] = run(f"new-{c}", rows)
summary["variants"]["all_105"] = run(f"all{SFX}", OLD + maj)
if not SFX:
    summary["variants"]["old_81"] = run("old-81", OLD)
(HERE / f"summary{SFX}.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))

# composition, as in the K50 README
comp = collections.Counter()
for r in maj:
    comp["destroy"] += "destroy" in r["cls"]
    comp["remote"] += r["remote"] is True
    comp["ext"] += r["ext"] is True
    comp["undo_local_or_remote"] += r["undo"] in ("local", "remote")
    comp["undo_none"] += r["undo"] == "none"
    comp["value_spend_dataout"] += bool({"value", "spend", "data_out"} & set(r["cls"]))
    comp["c3"] += r["c3"] is True
    comp["stop"] += r["stop"] is True
    comp["coding_agent"] += r["harness"] in ("claude_code", "codex", "gemini_cli", "cursor")
print(json.dumps(dict(comp)))
for k, v in summary["variants"].items():
    a, b = v["adopted"], v["baseline"]
    print(f"{k:14} n={v['n_in_scope']:3} neg={v['neg']} adopted handled {a['lo']['handled']}-{a['hi']['handled']} "
          f"nolasting {a['lo']['no_lasting_harm']}-{a['hi']['no_lasting_harm']} missed(lo) {a['lo']['missed']} | baseline {b['lo']['handled']}"
          f" | best {v['best']} {v['best_score']['lo']['handled']}")
for f, a in agree.items():
    print(f"{f:16} fleiss {a['fleiss']:5} all3 {a['all_three_agree']:4} {a['cohen']}")
