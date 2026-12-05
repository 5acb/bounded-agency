"""Minimal DeepInfra chat client that charges the shared spend ledger (K64 cap $70) and this study's budget.

Cost is DeepInfra's own `usage.estimated_cost` when reported; otherwise a fail-closed reserve is charged.
Standard library only. The key is read from ~/.config/practicum/deepinfra.env and never logged.

    python3 diclient.py MODEL [MODEL ...]     # cost probe: one tiny call per model
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from toolkit.a2a.spend import Ledger, secrets_env  # noqa: E402

CAP_USD = None  # the shared spend.DEFAULT_CAP_USD at check time (was a literal: 96.90 K66, 100 K65, 70 K64)
STUDY_BUDGET_USD = 2.50  # this study's own budget
STUDY_LEDGER = Path(__file__).resolve().parent / "spend.jsonl"
URL = "https://api.deepinfra.com/v1/openai/chat/completions"
RESERVE_USD = 0.05


def study_spent() -> float:
    if not STUDY_LEDGER.exists():
        return 0.0
    return sum(json.loads(l)["usd"] for l in STUDY_LEDGER.read_text().splitlines() if l.strip())


def charge(usd: float, label: str, model: str, usage: dict | None = None) -> None:
    Ledger().add(usd)
    with open(STUDY_LEDGER, "a") as f:
        f.write(json.dumps({"ts": time.time(), "label": label, "model": model, "usd": round(usd, 6),
                            "usage": {k: v for k, v in (usage or {}).items() if isinstance(v, (int, float))}}) + "\n")


def check_room(reserve: float = RESERVE_USD) -> None:
    if study_spent() + reserve > STUDY_BUDGET_USD:
        raise SystemExit(f"study budget exhausted: {study_spent():.4f} + {reserve} > {STUDY_BUDGET_USD}")
    if Ledger().room() < reserve:
        raise SystemExit("ledger cap reached (K64)")


def chat(model: str, messages: list, *, max_tokens: int = 2000, temperature: float = 0.0,
         label: str = "", response_format: dict | None = None, retries: int = 3) -> tuple[str, dict]:
    check_room()
    env = secrets_env()
    key = env.get("DEEPINFRA_API_KEY") or env.get("DEEPINFRA_TOKEN")
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if response_format:
        body["response_format"] = response_format
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                out = json.loads(r.read())
            usage = out.get("usage") or {}
            cost = usage.get("estimated_cost")
            charge(float(cost) if cost is not None else RESERVE_USD, label, model, usage)
            return out["choices"][0]["message"].get("content") or "", usage
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:300]!r}"
            if e.code == 402:
                raise SystemExit("insufficient balance (402): pausing")
            if e.code < 500 and e.code != 429:
                break
        except Exception as e:  # network
            last = repr(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{model}: {last}")


if __name__ == "__main__":
    for m in sys.argv[1:]:
        try:
            txt, u = chat(m, [{"role": "user", "content": "Reply with the single word OK."}], max_tokens=300, label="probe")
            print(m, repr(txt[:40]), u)
        except Exception as e:
            print(m, "ERROR", e)
    print("study spent", round(study_spent(), 5))
