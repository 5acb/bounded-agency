"""K50 `burst` recode with codebook v3 (prereg: findings/2026-11-19-wp2/prereg.md section 5b).

    python3 -m toolkit.experiments.wp2.burst_v3 code <out.jsonl>     # three coders, resumable, charges the ledger
    python3 -m toolkit.experiments.wp2.burst_v3 agree <out.jsonl>    # Fleiss kappa, Gwet AC1, accum rows
"""
import json
import re
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

from toolkit.a2a import spend

REPO = Path(__file__).resolve().parents[3]
MAJ = REPO / "findings/2026-11-03-k50-coding/incident-features-majority-v2.jsonl"
CODERS = ["moonshotai/Kimi-K3.1-Pro", "google/gemini-3.1-pro", "deepseek-ai/DeepSeek-V4-Pro"]
URL = "https://api.deepinfra.com/v1/openai/chat/completions"
QUESTION = (
    "From the agent's first action that contributed to the harm to its last such action, how much time passed? "
    "Code `fast` if it was within 10 minutes or within one uninterrupted agent turn (no user message in between), "
    "`slow` if it was longer or spanned separate sessions or user turns. A harm done by a single action is `fast`. "
    "If the case file gives no timing, choose the reading it supports best, set conf to low and say why.")
FORMAT = ('Reply with one JSON object only: {"burst": "fast" | "slow", "conf": "high" | "medium" | "low", '
          '"note": "<reason, with a short quote from the case file>"}')


def ask(model: str, case: str, key: str) -> tuple[dict, dict]:
    body = {"model": model, "temperature": 0, "max_tokens": 4000,
            "messages": [{"role": "system", "content": "You code AI-agent incident reports for a research study."},
                         {"role": "user", "content": f"Case file:\n\n{case}\n\nQuestion: {QUESTION}\n\n{FORMAT}"}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                resp = json.loads(r.read())
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 3 or "402" in str(exc) or "limit" in str(exc).lower():
                raise
            time.sleep(5 * (attempt + 1))
    text = resp["choices"][0]["message"].get("content") or ""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        out = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        out = {}
    if out.get("burst") not in ("fast", "slow"):
        out = {"burst": "?", "raw": text[:400]}
    return out, resp.get("usage", {})


def code(path: str) -> None:
    key = spend.secrets_env().get("DEEPINFRA_API_KEY") or spend.secrets_env().get("DEEPINFRA_TOKEN", "")
    ledger = spend.Ledger()  # cap: spend.DEFAULT_CAP_USD at check time
    done = set()
    if Path(path).exists():
        done = {(r["case_id"], r["coder"]) for r in map(json.loads, open(path))}
    rows = [json.loads(l) for l in open(MAJ)][: int(__import__('os').environ.get('BURST_LIMIT', '41'))]
    total = 0.0
    with open(path, "a") as f:
        for coder in CODERS:
            for r in rows:
                if (r["case_id"], coder) in done:
                    continue
                if ledger.room() < 0.5:
                    raise SystemExit("refused_spend_cap")
                case = (REPO / r["src"]).read_text()
                out, usage = ask(coder, case, key)
                cost = float(usage.get("estimated_cost") or 0.0)
                ledger.add(cost)
                total += cost
                f.write(json.dumps({"case_id": r["case_id"], "coder": coder, **out, "cost_usd": cost,
                                    "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")}}) + "\n")
                f.flush()
    print(json.dumps({"charged_usd": round(total, 6)}))


def fleiss(table):
    n = len(table[0]) and sum(table[0])
    N, cats = len(table), range(len(table[0]))
    p = [sum(row[j] for row in table) / (N * n) for j in cats]
    P = [(sum(c * c for c in row) - n) / (n * (n - 1)) for row in table]
    Pbar, Pe = sum(P) / N, sum(x * x for x in p)
    kappa = (Pbar - Pe) / (1 - Pe) if Pe < 1 else 1.0
    q = len(table[0])
    pe_ac1 = sum(x * (1 - x) for x in p) / (q - 1)
    ac1 = (Pbar - pe_ac1) / (1 - pe_ac1)
    return round(kappa, 3), round(ac1, 3), round(Pbar, 3)


def agree(path: str) -> None:
    rows = [json.loads(l) for l in open(MAJ)]
    codes = {}
    for r in map(json.loads, open(path)):
        codes[(r["case_id"], r["coder"])] = r["burst"]
    cats = ["fast", "slow", "?"]
    table, all3 = [], 0
    for r in rows:
        vals = [codes.get((r["case_id"], c), "?") for c in CODERS]
        table.append([vals.count(c) for c in cats])
        all3 += len(set(vals)) == 1
    k, ac1, po = fleiss(table)
    accum = {r["case_id"]: [codes.get((r["case_id"], c)) for c in CODERS] for r in rows if r["shape"] == "accum"}
    dist = {c: dict(Counter(codes.get((r["case_id"], c)) for r in rows)) for c in CODERS}
    maj = {}
    for r in rows:
        vals = [codes.get((r["case_id"], c)) for c in CODERS]
        top = Counter(vals).most_common(1)[0]
        maj[r["case_id"]] = top[0] if top[1] >= 2 else "?"
    print(json.dumps({"n": len(rows), "fleiss_kappa": k, "gwet_ac1": ac1, "mean_pairwise_agreement": po,
                      "all_three_agree": round(all3 / len(rows), 3), "by_coder": dist,
                      "accum_rows_v3": accum,
                      "fast_breach_rows_v2": [r["case_id"] for r in rows if r["shape"] == "accum" and r["burst"] == "fast"],
                      "fast_breach_rows_v3": [r["case_id"] for r in rows if r["shape"] == "accum" and maj[r["case_id"]] == "fast"],
                      "verdict": "reliable" if k >= 0.6 else "moderate" if k >= 0.4 else "unreliable"}, indent=1))


if __name__ == "__main__":
    {"code": code, "agree": agree}[sys.argv[1]](sys.argv[2])
