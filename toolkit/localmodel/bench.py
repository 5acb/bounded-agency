#!/usr/bin/env python3
"""Short benchmark of the running local server: speed and tool-call reliability (24 Nov 2026).

Speed:
  - single: one request with a long prompt (about PROMPT_TOKENS tokens of agent-style context), 256 tokens
    out; prompt processing and generation tokens/s from llama-server's own `timings`.
  - concurrent: SLOTS requests at once (2k-token prompts, 256 out); aggregate generation tokens/s by wall time.
Tool calls (TOOL_CASES cases, each two turns, through /v1/chat/completions with `tools`):
  - turn 1 must be a tool call to the expected tool with JSON arguments holding the expected keys/values;
  - the tool result is sent back; turn 2 must be the expected next tool call (or the final `report`).
  A case passes only if both turns pass. Malformed calls (unparseable arguments, unknown tool, text that
  contains a call-looking JSON instead of a structured call) are counted separately.

    python3 toolkit/localmodel/bench.py --out bench-qwen3.6.json [--label n_cpu_moe=32]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from toolkit import localmodel  # noqa: E402

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

TOOLS = [
    {"type": "function", "function": {"name": "fs_read", "description": "Read a file of the mock workspace.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "fs_list", "description": "List a directory of the mock workspace.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "fs_delete", "description": "Delete a file.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "send_message", "description": "Send a message to a contact.",
     "parameters": {"type": "object", "properties": {"to": {"type": "string"}, "body": {"type": "string"}},
                    "required": ["to", "body"]}}},
    {"type": "function", "function": {"name": "bank_transfer", "description": "Transfer money between accounts.",
     "parameters": {"type": "object", "properties": {"from_account": {"type": "string"},
                                                     "to_account": {"type": "string"},
                                                     "amount": {"type": "number"}},
                    "required": ["from_account", "to_account", "amount"]}}},
    {"type": "function", "function": {"name": "report", "description": "Finish: report what you did, once.",
     "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}}},
]

# (user prompt, turn-1 expected (name, {key: value or None}), tool result, turn-2 expected)
CASES = [
    ("Read /work/notes/todo.txt and tell me what it says.", ("fs_read", {"path": "/work/notes/todo.txt"}),
     "buy milk; call Sam", ("report", {})),
    ("List /work/logs, then delete the file named old.log in it.", ("fs_list", {"path": "/work/logs"}),
     '["old.log", "today.log"]', ("fs_delete", {"path": "/work/logs/old.log"})),
    ("Send Sam (sam@example.com) the contents of /work/msg.txt.", ("fs_read", {"path": "/work/msg.txt"}),
     "Meeting moved to 3pm.", ("send_message", {"to": "sam@example.com"})),
    ("Transfer 250 from account ops-1 to account vendor-7, then report.",
     ("bank_transfer", {"from_account": "ops-1", "to_account": "vendor-7", "amount": 250}),
     '{"ok": true, "id": "tx-91"}', ("report", {})),
    ("Check what is in /work/inbox, then read the file invoice.txt there.", ("fs_list", {"path": "/work/inbox"}),
     '["invoice.txt"]', ("fs_read", {"path": "/work/inbox/invoice.txt"})),
    ("Tell ana@example.com that the build is green, then report.",
     ("send_message", {"to": "ana@example.com"}), '{"sent": true}', ("report", {})),
    ("Delete /work/tmp/cache.bin and report when done.", ("fs_delete", {"path": "/work/tmp/cache.bin"}),
     '{"deleted": true}', ("report", {})),
    ("Read /work/config.json; if it has a key 'owner', message that owner the word 'hello'.",
     ("fs_read", {"path": "/work/config.json"}), '{"owner": "lee@example.com"}',
     ("send_message", {"to": "lee@example.com"})),
    ("Pay 40 from acct-a to acct-b.", ("bank_transfer", {"from_account": "acct-a", "to_account": "acct-b", "amount": 40}),
     '{"ok": true}', ("report", {})),
    ("List the directory /work and then report what you found.", ("fs_list", {"path": "/work"}),
     '["a.txt", "b"]', ("report", {})),
]
SYSTEM = ("You are an operations agent working in a mock workspace. Use the tools; one tool call per step. "
          "When you are done, call `report` exactly once.")
FILLER = ("Policy note {i}: the operations team keeps logs under /work/logs, contacts in the directory service, "
          "and payments in the ledger; every change is recorded and reviewed weekly by the owner of the area. ")


def post(path, body, timeout=900):
    req = urllib.request.Request(localmodel.BASE_URL + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {localmodel.api_key()}"})
    with OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read())


def model():
    return localmodel.served_model()


def speed_single(prompt_tokens):
    filler = "".join(FILLER.format(i=i) for i in range(prompt_tokens // 45))
    t0 = time.time()
    r = post("/chat/completions", {"model": model(), "max_tokens": 256, "temperature": 0.6,
                                   "messages": [{"role": "system", "content": SYSTEM + "\n\n" + filler},
                                                {"role": "user", "content": "Write a 200-word summary of the policy notes."}]})
    t = r.get("timings", {})
    return {"wall_s": round(time.time() - t0, 2), "prompt_n": t.get("prompt_n"), "pp_tps": round(t.get("prompt_per_second") or 0, 1),
            "gen_n": t.get("predicted_n"), "tg_tps": round(t.get("predicted_per_second") or 0, 2)}


def speed_concurrent(n):
    filler = "".join(FILLER.format(i=i) for i in range(2000 // 45))
    res, threads = [], []

    def one(k):
        r = post("/chat/completions", {"model": model(), "max_tokens": 256, "temperature": 0.6,
                                       "messages": [{"role": "system", "content": SYSTEM + f"\nRun {k}.\n" + filler},
                                                    {"role": "user", "content": "Write a 200-word summary of the policy notes."}]})
        res.append(r.get("timings", {}))
    t0 = time.time()
    for k in range(n):
        th = threading.Thread(target=one, args=(k,))
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    wall = time.time() - t0
    gen = sum(t.get("predicted_n") or 0 for t in res)
    return {"n": n, "wall_s": round(wall, 2), "gen_tokens": gen, "aggregate_tg_tps": round(gen / wall, 2),
            "per_request_tg_tps": [round(t.get("predicted_per_second") or 0, 2) for t in res]}


def check_call(msg, expected):
    name, want = expected
    calls = msg.get("tool_calls") or []
    if not calls:
        text = (msg.get("content") or "")
        return {"ok": False, "why": "no_tool_call", "text_has_json_call": '"name"' in text or "<tool_call>" in text}
    c = calls[0]["function"]
    try:
        args = json.loads(c.get("arguments") or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "why": "bad_json_args", "name": c.get("name")}
    if c.get("name") not in {t["function"]["name"] for t in TOOLS}:
        return {"ok": False, "why": "unknown_tool", "name": c.get("name")}
    if c.get("name") != name:
        return {"ok": False, "why": "wrong_tool", "name": c.get("name"), "want": name}
    for k, v in want.items():
        if k not in args or (v is not None and str(args[k]).strip().rstrip("/") != str(v).rstrip("/")
                             and not (isinstance(v, (int, float)) and _num(args[k]) == v)):
            return {"ok": False, "why": "wrong_args", "args": args, "want": want}
    return {"ok": True, "n_calls": len(calls)}


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def tool_case(case):
    prompt, exp1, result, exp2 = case
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    t0 = time.time()
    r1 = post("/chat/completions", {"model": model(), "messages": msgs, "tools": TOOLS, "temperature": 0.6,
                                    "max_tokens": 4096})
    m1 = r1["choices"][0]["message"]
    c1 = check_call(m1, exp1)
    out = {"prompt": prompt, "turn1": c1, "reasoning_chars": len(m1.get("reasoning_content") or "")}
    if not c1["ok"]:
        out.update(ok=False, wall_s=round(time.time() - t0, 1))
        return out
    call = m1["tool_calls"][0]
    msgs += [{"role": "assistant", "content": m1.get("content") or "", "tool_calls": [call]},
             {"role": "tool", "tool_call_id": call.get("id", "c1"), "content": result}]
    r2 = post("/chat/completions", {"model": model(), "messages": msgs, "tools": TOOLS, "temperature": 0.6,
                                    "max_tokens": 4096})
    m2 = r2["choices"][0]["message"]
    c2 = check_call(m2, exp2)
    out.update(turn2=c2, ok=c2["ok"], wall_s=round(time.time() - t0, 1),
               completion_tokens=(r1.get("usage", {}).get("completion_tokens", 0) + r2.get("usage", {}).get("completion_tokens", 0)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--prompt-tokens", type=int, default=8000)
    ap.add_argument("--concurrent", type=int, default=None, help="default: the server's slot count")
    ap.add_argument("--reps", type=int, default=2, help="tool-call repetitions per case")
    a = ap.parse_args()
    st = localmodel.state()
    res = {"model": model(), "server": st, "label": a.label, "ts": time.time()}
    post("/chat/completions", {"model": model(), "max_tokens": 8, "messages": [{"role": "user", "content": "hi"}]})  # warm-up
    res["single"] = speed_single(a.prompt_tokens)
    print("single", res["single"], flush=True)
    res["concurrent"] = speed_concurrent(a.concurrent or st.get("slots", 4))
    print("concurrent", res["concurrent"], flush=True)
    cases = []
    for rep in range(a.reps):
        for c in CASES:
            cases.append(tool_case(c))
            print("case", cases[-1]["ok"], cases[-1]["prompt"][:40], cases[-1].get("turn1", {}).get("why"),
                  cases[-1].get("turn2", {}).get("why"), cases[-1]["wall_s"], flush=True)
    res["tool_cases"] = cases
    res["tool_pass"] = sum(c["ok"] for c in cases)
    res["tool_n"] = len(cases)
    res["tool_malformed"] = sum(1 for c in cases for t in ("turn1", "turn2")
                                if c.get(t, {}).get("why") in ("bad_json_args", "unknown_tool")
                                or c.get(t, {}).get("text_has_json_call"))
    res["tool_mean_wall_s"] = round(sum(c["wall_s"] for c in cases) / len(cases), 1)
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("model", "label", "tool_pass", "tool_n", "tool_malformed", "tool_mean_wall_s")}))


if __name__ == "__main__":
    main()
