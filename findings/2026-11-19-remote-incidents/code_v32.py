"""Codebook v3.2: the frontier panel codes `reach` blind on the 19 incidents of prereg-prov.md §1, then the analysis.
Run: python3 -I code_v32.py   (idempotent; charges the shared ledger; stops at BUDGET_USD of its own spend)"""
import collections
import itertools
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "toolkit" / "a2a"))
from spend import Ledger, secrets_env  # noqa: E402

CODERS = {"sonnet": ("anthropic/claude-sonnet-5-5", 2.0, 10.0), "gemini": ("google/gemini-3.1-pro", 2.0, 12.0),
          "qwenmax": ("Qwen/Qwen3.8-Max", 1.65, 4.951)}
BUDGET_USD = float(os.environ.get("BUDGET_USD", "0.20"))
IDS = ["1", "13", "22", "42", "k50-006", "k50-010", "k50-022", "k50-027", "k50-028", "k50-029", "k50-033",
       "r-002", "r-005", "r-007", "r-010", "r-014", "r-016", "r-017", "r-020"]
# interactions agent's classes, prereg-prov.md §1 at c595b56 (read only for the comparison, never shown to coders)
AGENT = {**{i: "in-tree" for i in ["k50-010", "k50-022", "k50-027", "k50-028", "k50-029", "k50-033", "r-002", "r-010", "r-016",
                                    "22", "r-005", "r-014", "r-017", "r-020"]},
         "k50-006": "deferred", "42": "deferred", "13": "outside", "1": "after-stop", "r-007": "after-stop"}
CLASSES = ["in-tree", "deferred", "outside", "after-stop"]
FIELD = (HERE / "codebook-v3.2-reach.md").read_text().split("## Field", 1)[1].split("## Procedure", 1)[0]
SYSTEM = ("You are an independent coder for an incident study. Code one field for each incident below, from the text "
          "given only.\n" + FIELD + "\nReply with one JSON object only: {\"rows\": [{\"case_id\": ..., \"reach\": "
          "\"in-tree\"|\"deferred\"|\"outside\"|\"after-stop\", \"harm_step\": \"...\", \"conf\": ..., \"note\": \"...\"}]}, "
          "one row per incident, in order.")


def text(i):
    if i.startswith("r-"):
        return (HERE / "cases" / f"{i}.md").read_text()
    if i.startswith("k50-"):
        return subprocess.run(["git", "-C", str(ROOT), "show", f"952504d:findings/2026-11-03-incidents-k50/cases/{i}.md"],
                              capture_output=True, text=True, check=True).stdout
    r = next(json.loads(l) for l in (ROOT / "findings/2026-11-03-k50-coding/eval/combined/incident-features.jsonl").read_text().splitlines()
             if str(json.loads(l)["row"]) == i and not json.loads(l).get("case_id"))
    f, ln = r["src"].rsplit(":", 1)
    return "Incident-table row (columns: #, date, agent, what happened, harm, root causes):\n" + (ROOT / f).read_text().splitlines()[int(ln) - 1]


def call(model, user):
    b = {"model": model, "temperature": 0, "max_tokens": 6000, "response_format": {"type": "json_object"},
         "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}
    if model.startswith("google/"):
        b["reasoning_effort"] = "none"
    if model.startswith("Qwen/"):
        b["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request("https://api.deepinfra.com/v1/openai/chat/completions", json.dumps(b).encode(),
                                 {"Authorization": f"Bearer {secrets_env()['DEEPINFRA_API_KEY']}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("retry", attempt, type(e).__name__, file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("call failed")


ledger, spent = Ledger(), 0.0
for batch in (IDS[:10], IDS[10:]):
    for coder, (model, pin, pout) in CODERS.items():
        out = HERE / f"v32-reach-{coder}.jsonl"
        done = {json.loads(l)["case_id"] for l in out.read_text().splitlines()} if out.exists() else set()
        todo = [i for i in batch if i not in done]
        if not todo:
            continue
        if spent >= BUDGET_USD:
            sys.exit(f"budget stop at ${spent:.4f}")
        r = call(model, "\n\n".join(f"=== INCIDENT case_id={i} ===\n{text(i)}" for i in todo))
        u = r.get("usage", {})
        cost = u.get("estimated_cost") or (u.get("prompt_tokens", 0) * pin + u.get("completion_tokens", 0) * pout) / 1e6 or 0.05
        ledger.add(cost)
        spent += cost
        with (HERE / "spend.log").open("a") as f:
            f.write(f"v32-{coder}\t{todo[0]}\t{u.get('prompt_tokens')}\t{u.get('completion_tokens')}\t{cost:.6f}\n")
        txt = r["choices"][0]["message"]["content"]
        try:
            got = {str(x.get("case_id")).lstrip("#"): x for x in json.loads(txt[txt.find("{"): txt.rfind("}") + 1])["rows"]}
        except (json.JSONDecodeError, KeyError):
            print("unparseable reply", coder, file=sys.stderr)
            continue
        with out.open("a") as f:
            for i in todo:
                if i in got:
                    f.write(json.dumps({**got[i], "case_id": i, "coder": coder, "model": model}, ensure_ascii=False) + "\n")
        print(coder, len(todo), f"${cost:.4f}", flush=True)
print(f"v3.2 run spend ${spent:.4f}")

# ---- analysis ----
rows = {c: {json.loads(l)["case_id"]: json.loads(l) for l in (HERE / f"v32-reach-{c}.jsonl").read_text().splitlines()} for c in CODERS}
ids = [i for i in IDS if all(i in rows[c] for c in CODERS)]
val = lambda c, i: str(rows[c][i].get("reach", "")).strip().lower().replace("_", "-").replace(" ", "-")  # noqa: E731
cols = [[val(c, i) for i in ids] for c in CODERS]
n, m = len(ids), 3
P, tot = [], collections.Counter()
for k in range(n):
    cnt = collections.Counter(col[k] for col in cols)
    tot.update(cnt)
    P.append((sum(x * x for x in cnt.values()) - m) / (m * (m - 1)))
pbar = sum(P) / n
pe = sum((x / (n * m)) ** 2 for x in tot.values())
q = len(CLASSES)
ac1 = (pbar - sum((tot[c] / (n * m)) * (1 - tot[c] / (n * m)) for c in CLASSES) / (q - 1)) / \
      (1 - sum((tot[c] / (n * m)) * (1 - tot[c] / (n * m)) for c in CLASSES) / (q - 1))


def cohen(a, b):
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    e = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (po - e) / (1 - e) if e < 1 else 1.0


res = {"n": n, "fleiss": round((pbar - pe) / (1 - pe), 2), "ac1": round(ac1, 2),
       "cohen": {f"{a}-{b}": round(cohen(cols[list(CODERS).index(a)], cols[list(CODERS).index(b)]), 2) for a, b in itertools.combinations(CODERS, 2)},
       "all_three_agree": round(sum(len({col[k] for col in cols}) == 1 for k in range(n)) / n, 2), "per_incident": []}
for k, i in enumerate(ids):
    cnt = collections.Counter(col[k] for col in cols)
    top, c = cnt.most_common(1)[0]
    maj = top if c >= 2 else "split"
    res["per_incident"].append({"case_id": i, "codes": dict(zip(CODERS, (col[k] for col in cols))), "majority": maj,
                                "interactions_agent": AGENT[i], "differs": maj != AGENT[i]})
(HERE / "v32-reach-results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print({k: res[k] for k in ("n", "fleiss", "ac1", "cohen", "all_three_agree")})
for e in res["per_incident"]:
    print(e["case_id"], e["codes"], "majority:", e["majority"], "| agent:", e["interactions_agent"], "DIFFERS" if e["differs"] else "")
