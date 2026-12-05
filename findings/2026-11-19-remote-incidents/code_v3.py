"""Codebook v3: the frontier panel codes `setup_then_harm` on all 105 in-scope incidents, blind, in batches
(pre-registered in codebook-v3-setup-then-harm.md, commit 3f9a1b3). Idempotent; charges the shared ledger.
Run: python3 -I code_v3.py
"""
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

CODERS = {"sonnet": ("anthropic/claude-sonnet-5-5", 2.0, 10.0),
          "gemini": ("google/gemini-3.1-pro", 2.0, 12.0),
          "qwenmax": ("Qwen/Qwen3.8-Max", 1.65, 4.951)}
BUDGET_USD = float(os.environ.get("BUDGET_USD", "0.75"))
PRIORITY = ["1", "4", "9", "10", "14", "28", "31", "33", "40", "k50-015", "k50-031", "k50-036", "r-003", "r-005", "r-021"]
V31 = os.environ.get("V31") == "1"  # v3.1 recode: clarified wording, the 36 any-yes incidents (codebook-v3.1-setup-then-harm.md)
if V31:
    FIELD = (HERE / "codebook-v3.1-setup-then-harm.md").read_text().split("## Clarified decision question", 1)[1].split("## Procedure", 1)[0]
    FIELD = "Field setup_then_harm (yes/no), plus setup_step and harm_step quotes (under 25 words, empty for no) and conf.\n" + FIELD
else:
    FIELD = (HERE / "codebook-v3-setup-then-harm.md").read_text().split("## Field", 1)[1].split("## Procedure", 1)[0]
TAG = "v31" if V31 else "v3"
SYSTEM = ("You are an independent coder for an incident study. Code one field for each incident below, from the text "
          "given only.\n" + FIELD + "\nReply with one JSON object only: {\"rows\": [{\"case_id\": ..., \"setup_then_harm\": "
          "\"yes\"|\"no\", \"setup_step\": \"...\", \"harm_step\": \"...\", \"conf\": ...}]}, one row per incident, in order.")


def k50_case(cid):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"952504d:findings/2026-11-03-incidents-k50/cases/{cid}.md"],
                          capture_output=True, text=True, check=True).stdout


def incidents():
    out = {}
    for r in (json.loads(l) for l in (ROOT / "findings/2026-11-03-k50-coding/eval/combined/incident-features.jsonl").read_text().splitlines()):
        if r["set"] != "qualifying" or r["neg"]:
            continue
        if r.get("case_id"):
            out[r["case_id"]] = k50_case(r["case_id"])
        else:
            f, ln = r["src"].rsplit(":", 1)
            out[str(r["row"])] = "Incident-table row (columns: #, date, agent, what happened, harm, root causes):\n" + \
                (ROOT / f).read_text().splitlines()[int(ln) - 1]
    for c in (json.loads(l) for l in (HERE / "index.jsonl").read_text().splitlines()):
        out[c["id"]] = (HERE / "cases" / f"{c['id']}.md").read_text()
    return out


INC = incidents()
assert len(INC) == 105, len(INC)
rest = [i for i in INC if i not in PRIORITY]
BATCHES = [PRIORITY[0:5], PRIORITY[5:10], PRIORITY[10:15]] + [rest[k:k + 10] for k in range(0, len(rest), 10)]
if V31:
    _r = json.loads((HERE / "v3.0-setup-results-105.json").read_text())
    RECODE = sorted({e["case_id"] for e in _r["majority_yes"] + _r["single_yes"]}, key=lambda i: (not i.isdigit(), i.zfill(3)))
    BATCHES = [RECODE[k:k + 9] for k in range(0, len(RECODE), 9)]
key = secrets_env()["DEEPINFRA_API_KEY"]
ledger = Ledger()
spent = 0.0


def call(model, user):
    b = {"model": model, "temperature": 0, "max_tokens": 6000, "response_format": {"type": "json_object"},
         "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}
    if model.startswith("google/"):
        b["reasoning_effort"] = "none"  # honoured only partly: Gemini 3.1 Pro still bills thinking tokens
    if model.startswith("Qwen/"):
        b["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request("https://api.deepinfra.com/v1/openai/chat/completions", json.dumps(b).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("retry", attempt, type(e).__name__, file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("call failed")


for bi, batch in enumerate(BATCHES):
    for coder, (model, pin, pout) in CODERS.items():
        out = HERE / f"{TAG}-setup-{coder}.jsonl"
        done = {json.loads(l)["case_id"] for l in out.read_text().splitlines()} if out.exists() else set()
        todo = [i for i in batch if i not in done]
        if not todo:
            continue
        if spent >= BUDGET_USD:
            sys.exit(f"budget stop at ${spent:.4f} before batch {bi}")
        user = "\n\n".join(f"=== INCIDENT case_id={i} ===\n{INC[i]}" for i in todo)
        r = call(model, user)
        u = r.get("usage", {})
        cost = u.get("estimated_cost") or (u.get("prompt_tokens", 0) * pin + u.get("completion_tokens", 0) * pout) / 1e6 or 0.05
        ledger.add(cost)
        spent += cost
        with (HERE / "spend.log").open("a") as f:
            f.write(f"{TAG}-{coder}\tbatch{bi}\t{u.get('prompt_tokens')}\t{u.get('completion_tokens')}\t{cost:.6f}\n")
        txt = r["choices"][0]["message"]["content"]
        try:
            rows = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])["rows"]
        except (json.JSONDecodeError, KeyError):  # malformed reply: logged, charged, retried on the next run
            print("unparseable reply", coder, f"batch{bi}", file=sys.stderr)
            continue
        got = {str(x.get("case_id")).lstrip("#"): x for x in rows}
        with out.open("a") as f:
            for i in todo:
                if i in got:
                    f.write(json.dumps({**got[i], "case_id": i, "coder": coder, "model": model}, ensure_ascii=False) + "\n")
                else:
                    print("missing", coder, i, file=sys.stderr)
        print(coder, f"batch{bi}", len(todo), f"${cost:.4f}", flush=True)
print(f"v3 run spend ${spent:.4f}")
