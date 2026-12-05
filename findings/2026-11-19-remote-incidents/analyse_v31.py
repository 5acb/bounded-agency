"""setup_then_harm before (v3.0) and after (v3.1) the clarification: kappa on the 36 recoded and on all 105, final
yes-list. The 69 incidents all three coders coded `no` in v3.0 keep their v3.0 codes. Run: python3 -I analyse_v31.py"""
import itertools
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
C = ["sonnet", "gemini", "qwenmax"]
load = lambda p: {json.loads(l)["case_id"]: json.loads(l) for l in (HERE / p).read_text().splitlines()}  # noqa: E731
v30 = {c: load(f"v3-setup-{c}.jsonl") for c in C}
v31 = {c: load(f"v31-setup-{c}.jsonl") for c in C}
yes = lambda r: str(r.get("setup_then_harm", "")).strip().lower().startswith("y")  # noqa: E731
ALL = sorted(v30["sonnet"], key=lambda i: (not i.isdigit(), i.zfill(3)))
REC = sorted(v31["sonnet"], key=lambda i: (not i.isdigit(), i.zfill(3)))
after = {c: {i: (v31[c][i] if i in REC else v30[c][i]) for i in ALL} for c in C}


def fleiss(cols):
    n, m = len(cols[0]), len(cols)
    P = [(sum(c[i] for c in cols) ** 2 + (m - sum(c[i] for c in cols)) ** 2 - m) / (m * (m - 1)) for i in range(n)]
    p = sum(map(sum, cols)) / (n * m)
    pe = p * p + (1 - p) ** 2
    return (sum(P) / n - pe) / (1 - pe), (sum(P) / n - 2 * p * (1 - p)) / (1 - 2 * p * (1 - p))


def cohen(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def rep(src, ids):
    cols = [[yes(src[c][i]) for i in ids] for c in C]
    k, a = fleiss(cols)
    return {"n": len(ids), "fleiss": round(k, 2), "ac1": round(a, 2),
            "cohen": {f"{x}-{y}": round(cohen(cols[C.index(x)], cols[C.index(y)]), 2) for x, y in itertools.combinations(C, 2)},
            "all_three_agree": round(sum(len({c[i] for c in cols}) == 1 for i in range(len(ids))) / len(ids), 2),
            "yes_per_coder": dict(zip(C, map(sum, cols))),
            "majority_yes": [i for i in ids if sum(yes(src[c][i]) for c in C) >= 2]}


res = {"before_36": rep(v30, REC), "after_36": rep(v31, REC), "before_105": rep(v30, ALL), "after_105": rep(after, ALL)}
final = []
for i in res["after_105"]["majority_yes"]:
    by = [c for c in C if yes(after[c][i])]
    final.append({"case_id": i, "yes_by": by, "setup_step": after[by[0]][i].get("setup_step", ""), "harm_step": after[by[0]][i].get("harm_step", "")})
res["final_yes"] = final
res["left"] = [i for i in res["before_105"]["majority_yes"] if i not in res["after_105"]["majority_yes"]]
res["joined"] = [i for i in res["after_105"]["majority_yes"] if i not in res["before_105"]["majority_yes"]]
res["single_yes_after"] = [(i, [c for c in C if yes(after[c][i])]) for i in ALL if sum(yes(after[c][i]) for c in C) == 1]
(HERE / "v31-setup-results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
(HERE / "v31-setup-majority.jsonl").write_text("".join(json.dumps({"case_id": i, "setup_then_harm": i in res["after_105"]["majority_yes"]}) + "\n" for i in ALL))
for k in ("before_36", "after_36", "before_105", "after_105"):
    r = res[k]
    print(k, {x: r[x] for x in ("n", "fleiss", "ac1", "cohen", "all_three_agree", "yes_per_coder")}, len(r["majority_yes"]))
print("left:", res["left"]); print("joined:", res["joined"]); print("single yes after:", res["single_yes_after"])
for e in final:
    print(e["case_id"], e["yes_by"], "| setup:", e["setup_step"][:120], "| harm:", e["harm_step"][:110])
