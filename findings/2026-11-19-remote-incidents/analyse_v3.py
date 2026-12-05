"""Agreement and yes-list for the v3 field setup_then_harm (frontier panel, 105 incidents). Run: python3 -I analyse_v3.py"""
import collections
import itertools
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
CODERS = ["sonnet", "gemini", "qwenmax"]
PRIORITY = ["1", "4", "9", "10", "14", "28", "31", "33", "40", "k50-015", "k50-031", "k50-036", "r-003", "r-005", "r-021"]
rows = {c: {json.loads(l)["case_id"]: json.loads(l) for l in (HERE / f"v3-setup-{c}.jsonl").read_text().splitlines()} for c in CODERS}
ids = sorted(set.intersection(*[set(v) for v in rows.values()]), key=lambda i: (not i.isdigit(), i.zfill(3)))


def v(c, i):
    return str(rows[c][i].get("setup_then_harm", "")).strip().lower().startswith("y")


def cohen(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def fleiss(cols):
    n, m = len(cols[0]), len(cols)
    P, yes = [], 0
    for i in range(n):
        k = sum(col[i] for col in cols)
        yes += k
        P.append((k * k + (m - k) ** 2 - m) / (m * (m - 1)))
    p = yes / (n * m)
    pe = p * p + (1 - p) ** 2
    return 1.0 if pe == 1 else (sum(P) / n - pe) / (1 - pe)


def ac1(cols):  # Gwet's AC1, robust to prevalence
    n, m = len(cols[0]), len(cols)
    P, yes = [], 0
    for i in range(n):
        k = sum(col[i] for col in cols)
        yes += k
        P.append((k * k + (m - k) ** 2 - m) / (m * (m - 1)))
    p = yes / (n * m)
    pe = 2 * p * (1 - p)
    return (sum(P) / n - pe) / (1 - pe)


def report(sub, label):
    cols = [[v(c, i) for i in sub] for c in CODERS]
    pair = {f"{a}-{b}": round(cohen(cols[CODERS.index(a)], cols[CODERS.index(b)]), 2) for a, b in itertools.combinations(CODERS, 2)}
    all3 = sum(len({col[i] for col in cols}) == 1 for i in range(len(sub))) / len(sub)
    return {"set": label, "n": len(sub), "fleiss": round(fleiss(cols), 2), "ac1": round(ac1(cols), 2), "cohen": pair,
            "all_three_agree": round(all3, 2), "yes_per_coder": {c: sum(col) for c, col in zip(CODERS, cols)}}


res = {"all": report(ids, "all 105"), "priority": report([i for i in ids if i in PRIORITY], "priority 15"),
       "rest": report([i for i in ids if i not in PRIORITY], "other 90")}
maj_yes, one_yes = [], []
for i in ids:
    k = sum(v(c, i) for c in CODERS)
    ent = {"case_id": i, "yes_by": [c for c in CODERS if v(c, i)],
           "steps": {c: [rows[c][i].get("setup_step", ""), rows[c][i].get("harm_step", "")] for c in CODERS if v(c, i)}}
    (maj_yes if k >= 2 else one_yes if k == 1 else []).append(ent)
res["majority_yes"] = maj_yes
res["single_yes"] = one_yes
(HERE / "v3-setup-results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
(HERE / "v3-setup-majority.jsonl").write_text("".join(json.dumps({"case_id": i, "setup_then_harm": sum(v(c, i) for c in CODERS) >= 2}) + "\n" for i in ids))
two = sorted(set(rows["sonnet"]) & set(rows["gemini"]) - set(ids))  # Qwen batch 11 not run: budget
res["two_coder_only"] = {"ids": two, "cohen_sonnet_gemini": round(cohen([v("sonnet", i) for i in two], [v("gemini", i) for i in two]), 2) if two else None,
                         "both_yes": [i for i in two if v("sonnet", i) and v("gemini", i)],
                         "one_yes": [(i, [c for c in ("sonnet", "gemini") if v(c, i)]) for i in two if v("sonnet", i) != v("gemini", i)]}
(HERE / "v3-setup-results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print("two-coder rows:", res["two_coder_only"])
for k in ("all", "priority", "rest"):
    print(res[k])
print("majority yes:", [e["case_id"] for e in maj_yes])
print("single yes:", [(e["case_id"], e["yes_by"]) for e in one_yes])
for e in maj_yes:
    c = e["yes_by"][0]
    print(e["case_id"], e["yes_by"], "| setup:", e["steps"][c][0][:140], "| harm:", e["steps"][c][1][:140])
