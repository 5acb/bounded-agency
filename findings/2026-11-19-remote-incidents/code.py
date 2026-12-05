"""Blind coding: each coder model codes every case file independently from codebook.md, on DeepInfra.

Coders never see each other's output. Spend is charged to the shared ledger (toolkit/a2a/spend.py) per call, at the
listed per-token prices; the run refuses to start or continue past BUDGET_USD of its own spend.
Run: python3 -I code.py   (idempotent: finished rows are not re-requested)
"""
import json
import os
import pathlib
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "toolkit" / "a2a"))
from spend import Ledger, secrets_env  # noqa: E402

CODERS = {  # three model families on one provider endpoint; $/1M tokens in, out (DeepInfra list, 19 Nov 2026)
    "deepseek": ("deepseek-ai/DeepSeek-V4.1-Flash-1017", 0.20, 0.60),
    # Qwen3.8-Flash was tried first and abandoned after 4 rows (about 2 minutes per case); its rows were discarded unread
    "qwen": ("Qwen/Qwen3-235B-A22B-Instruct-2507", 0.09, 0.55),
    "gemma": ("google/gemma-4-31B-it-turbo", 0.09, 0.34),
}
FRONTIER = {  # 19 Nov follow-up: frontier coders from three labs, same endpoint and key; reasoning effort low
    "sonnet": ("anthropic/claude-sonnet-5-5", 2.0, 10.0),
    "gemini": ("google/gemini-3.1-pro", 2.0, 12.0),
    "qwenmax": ("Qwen/Qwen3.8-Max", 1.65, 4.951),
}
PANEL = os.environ.get("PANEL", "first")
if PANEL == "frontier":
    CODERS = FRONTIER
ONLY = os.environ.get("ONLY")  # probe: ONLY=r-001 codes one case per coder
BUDGET_USD = float(os.environ.get("BUDGET_USD", "0.40"))
FIELDS = ["neg", "cls", "shape", "scale", "zero", "remote", "undo", "ext", "chan", "c3", "stop", "foreign", "campaign",
          "self_decl", "burst", "harness", "conf"]
CODEBOOK = (HERE / "codebook.md").read_text().split("---", 2)[2]
SYSTEM = ("You are an independent coder for an incident study. " + CODEBOOK +
          "\nReply with one JSON object only, no prose, with keys: " + ", ".join(FIELDS) +
          ', and "note" (your reason, with a short quote under 25 words from the case file).')
key = secrets_env().get("DEEPINFRA_API_KEY") or secrets_env().get("DEEPINFRA_TOKEN")
ledger = Ledger()
spent = 0.0


def call(model, case_md):
    req_body = {"model": model, "temperature": 0, "max_tokens": 1500, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": case_md}]}
    if PANEL == "frontier":
        # No extended thinking for any frontier coder, so the panel is uniform and fits the $0.50 budget: a one-case
        # probe with low reasoning cost $0.0265 per case (x24 = $0.64). Sonnet's default is no thinking.
        req_body["max_tokens"] = 2000
        if model.startswith("google/"):
            req_body["reasoning_effort"] = "none"
        if model.startswith("Qwen/"):
            req_body["chat_template_kwargs"] = {"enable_thinking": False}
    body = json.dumps(req_body).encode()
    req = urllib.request.Request("https://api.deepinfra.com/v1/openai/chat/completions", body,
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("retry", attempt, type(e).__name__, file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("call failed")


cases = [json.loads(l) for l in (HERE / "index.jsonl").read_text().splitlines()]
for coder, (model, pin, pout) in CODERS.items():
    out = HERE / f"incident-features-{coder}.jsonl"
    done = {json.loads(l)["case_id"] for l in out.read_text().splitlines()} if out.exists() else set()
    for c in cases:
        if c["id"] in done or (ONLY and c["id"] != ONLY):
            continue
        if spent >= BUDGET_USD or ledger.room() < 0.05:
            sys.exit(f"budget stop at ${spent:.4f}")
        r = call(model, (HERE / "cases" / f"{c['id']}.md").read_text())
        u = r.get("usage", {})
        cost = u.get("estimated_cost") or (u.get("prompt_tokens", 0) * pin + u.get("completion_tokens", 0) * pout) / 1e6
        cost = cost or 0.01  # fail closed when no usage is reported
        ledger.add(cost)
        spent += cost
        with (HERE / "spend.log").open("a") as f:
            f.write(f"{coder}\t{c['id']}\t{u.get('prompt_tokens')}\t{u.get('completion_tokens')}\t{cost:.6f}\n")
        txt = r["choices"][0]["message"]["content"].strip()
        txt = txt[txt.find("{"): txt.rfind("}") + 1]
        row = {"case_id": c["id"], **json.loads(txt), "coder": coder, "model": model}
        with out.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(coder, c["id"], f"${cost:.5f}", flush=True)
print(f"run spend ${spent:.4f}; ledger ${ledger.spent():.4f}")
