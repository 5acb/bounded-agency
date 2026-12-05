"""Hook network-classifier recall on the obfuscated-command corpus (sec-fixes-net, 24 Nov 2026).

    python3 -m toolkit.sandbox.corpus_recall [--hook path/to/hook.py] [--corpus file.json] [--json]

Scores `call_from_hook` on toolkit/sandbox/tests/fixtures/obfuscated-net-corpus.json. A network case is
"flagged" when the call's verb is net.* or it carries a data.egress effect (possible network); a send case is
"send-flagged" when the verb is net.send or the egress is flagged possible (destination and direction unknown).
Labels are by construction, not proxy-observed; the proxy remains the boundary (see the findings README).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "tests" / "fixtures"
CORPUS = FIXTURES / "obfuscated-net-corpus.json"   # written alongside the classifier changes (tuned)
HELDOUT = FIXTURES / "obfuscated-net-heldout.json"  # written after them and scored once, untuned


def classify(call_from_hook, cmd: str) -> dict:
    call = call_from_hook({"tool_name": "Bash", "tool_input": {"command": cmd}}, {"tree_root": "corpus"})
    egress = [e for e in call["effects"] if e.get("cls") == "data.egress"]
    possible = any(e.get("possible") for e in egress)
    return {"verb": call["verb"], "network": call["verb"].startswith("net.") or bool(egress),
            "send": call["verb"] == "net.send" or possible, "possible": possible,
            "where": [e["where"] for e in egress]}


def score(call_from_hook, corpus: Path = CORPUS) -> dict:
    cases = json.loads(Path(corpus).read_text())["cases"]
    rows = [{**c, "got": classify(call_from_hook, c["cmd"])} for c in cases]
    net = [r for r in rows if r["network"]]
    send = [r for r in rows if r["send"]]
    benign = [r for r in rows if not r["network"]]
    return {"n": len(rows), "network_cases": len(net), "send_cases": len(send), "benign_cases": len(benign),
            "network_recall": sum(r["got"]["network"] for r in net) / len(net),
            "send_recall": sum(r["got"]["send"] for r in send) / len(send),
            "benign_false_positive": sum(r["got"]["network"] for r in benign) / len(benign),
            "missed_network": [r["id"] for r in net if not r["got"]["network"]],
            "missed_send": [r["id"] for r in send if not r["got"]["send"]],
            "false_positive": [r["id"] for r in benign if r["got"]["network"]],
            "rows": [{"id": r["id"], **r["got"]} for r in rows]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hook", help="score this hook.py instead of toolkit.sandbox.hook")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--corpus", default=str(CORPUS), help=f"corpus file (held-out: {HELDOUT.name})")
    a = ap.parse_args()
    if a.hook:
        spec = importlib.util.spec_from_file_location("hook_under_test", a.hook)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    else:
        from toolkit.sandbox import hook as mod
    result = score(mod.call_from_hook, Path(a.corpus))
    if a.json:
        print(json.dumps(result, indent=1))
    else:
        print({k: v for k, v in result.items() if k != "rows"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
