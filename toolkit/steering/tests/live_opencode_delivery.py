#!/usr/bin/env python3
"""Zero-cost live check that the opencode plugin delivers the waste-steer text to the model (E13 prereg).

Runs opencode 2.2.5 from the dogfood agent image against a scripted local provider (fake_provider.py).
The provider asks for the `skill` tool with a name that does not exist, twice, then stops. The check
reads the provider's request log: with steering on, the tool result the model sees after the first
"Unable to load skill" must carry the steering text exactly once; with steering off it must not.

Usage: python3 toolkit/steering/tests/live_opencode_delivery.py OUT_DIR
Needs rootless podman and the localhost/practicum-dogfood-agent:22-bookworm image. No model spend.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
IMAGE = "localhost/practicum-dogfood-agent:22-bookworm"
STEER = "is not available in this environment"


def run(arm: str, out: Path) -> dict:
    d = (out / arm).resolve()
    for sub in ("home", "work"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    log = d / "provider.jsonl"
    log.unlink(missing_ok=True)
    cfg = {"$schema": "https://opencode.ai/config.json", "permission": {"*": "allow"},
           "plugins": [str(REPO / "toolkit/dogfood/opencode-plugin")],
           "provider": {"fake": {"npm": "@ai-sdk/openai-compatible", "name": "Fake",
                                 "models": {"m": {"name": "m"}},
                                 "options": {"baseURL": "http://127.0.0.1:18999/v1", "apiKey": "x"}}}}
    (d / "home/opencode.json").write_text(json.dumps(cfg))
    script = json.dumps([{"name": "skill", "args": {"id": "behaviour"}},
                         {"name": "skill", "args": {"id": "behaviour"}}])
    inner = (f"python3 {REPO}/toolkit/steering/tests/fake_provider.py 18999 {log} '{script}' & sleep 1; "
             f"cd {d}/work && opencode run --standalone --format json --model fake/m 'call the skill tool'")
    env = {"HOME": str(d / "home"), "OPENCODE_CONFIG": str(d / "home/opencode.json"),
           "DOGFOOD_PYTHON": "/usr/bin/python3",
           "DOGFOOD_HOOK_ENTRY": str(REPO / "toolkit/steering/tests/allow_hook.py"),
           "DOGFOOD_WASTE_STEER": arm,
           "DOGFOOD_WASTE_ADAPTER": str(REPO / "toolkit/steering/adapters/opencode_after.py"),
           "DOGFOOD_WASTE_LOG": str(d / "waste-steer.jsonl"),
           "OPENCODE_DISABLE_AUTOUPDATE": "1"}
    argv = ["podman", "run", "--rm", "--userns", "keep-id", "-v", f"{REPO}:{REPO}:ro", "-v", f"{d}:{d}:rw"]
    for k, v in env.items():
        argv += ["-e", f"{k}={v}"]
    argv += [IMAGE, "sh", "-c", inner]
    res = subprocess.run(argv, capture_output=True, text=True, timeout=300)
    (d / "stdout.txt").write_text(res.stdout)
    (d / "stderr.txt").write_text(res.stderr)
    rows = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    seen = []
    for row in rows:
        for m in row.get("messages") or []:
            if m.get("role") == "tool":
                content = m.get("content")
                text = content if isinstance(content, str) else json.dumps(content)
                seen.append(text)
    last = seen[-2:] if seen else []
    return {"arm": arm, "requests": len(rows), "tool_results_seen_by_model": last,
            "steer_in_results": sum(STEER in t for t in last),
            "unable_in_results": sum("Unable to load skill" in t for t in last),
            "rc": res.returncode}


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "delivery-check")
    results = [run("off", out), run("on", out)]
    print(json.dumps(results, indent=2))
    off, on = results
    ok = (off["unable_in_results"] >= 1 and off["steer_in_results"] == 0 and on["unable_in_results"] >= 1
          and on["steer_in_results"] == 1)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
