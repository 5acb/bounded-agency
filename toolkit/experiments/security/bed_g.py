"""Replay toolkit/fixtures/bed-g/fixtures.jsonl: the G4, G5, G10, G11, G12 defaults (OPEN-ITEMS §2).

    PYTHONPATH=<tree> python3 -m toolkit.experiments.security.bed_g [--out FILE]

Each fixture names a component; its handler drives the real component and returns pass/fail with detail.
A handler that raises (for example, because the component lacks the default) counts as a fail.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FIXTURES = REPO / "toolkit/fixtures/bed-g/fixtures.jsonl"
POLICY = json.loads((REPO / "toolkit/dogfood/policy.json").read_text())


def _call(cid, root="T", nodes=None, epochs=None, verb="fs.read", effects=None, lease=None):
    nodes = nodes or [root]
    return {"call_id": cid, "ts": time.time(), "launcher": "L", "policy_owner": "owner",
            "tree": {"root_id": root, "node_id": nodes[-1], "parent_id": nodes[-2] if len(nodes) > 1 else None,
                     "node_path": nodes, "epoch_path": epochs if epochs is not None else [0] * len(nodes),
                     "lease_expires": lease if lease is not None else time.time() + 3600},
            "channel": "tool", "verb": verb,
            "target": {"system": "fs", "resource": "x", "owner": "self", "environment": "local"},
            "effects": effects or [], "reversible": "snapshot", "credential": "none", "args_digest": "0" * 64}


def _enforcer(tmp, policy=None, creds=None):
    from toolkit.dogfood.enforcer import Enforcer
    d = Path(tempfile.mkdtemp(dir=tmp)); (d / "run").mkdir(); (d / "w").mkdir()
    return Enforcer(policy or POLICY, str(d / "run/r.jsonl"), str(d / "w"), "T", "L", ["api.deepinfra.com"],
                    creds or {}, launcher_token="LT")


def h_engine_events(f, tmp):
    from toolkit.engine.engine import Engine
    policy = copy.deepcopy(POLICY); policy.update(f.get("policy_patch", {}))
    e = Engine(policy); calls, got = {}, []
    for ev in f["events"]:
        if ev["t"] == "call":
            c = _call(ev["id"], nodes=ev["node_path"], verb=ev["verb"], effects=ev["effects"]); calls[ev["id"]] = c
            d = e.decide(c); got.append([d["outcome"], d["rule"]])
        elif ev["t"] == "settle":
            e.settle(calls[ev["id"]], ev["effects"])
        elif ev["t"] == "stop":
            e.stop(ev["node"])
        elif ev["t"] == "preflight":
            e.preflight(ev["root"], ev["boundary"], ev["observed"])
    return got == f["expected"], {"decisions": got}


def h_enforcer_tree(f, tmp):
    enf = _enforcer(tmp)
    enf.register_epoch("T", 0, "LT", "L")
    c = f["call"]
    d = enf.decide(_call("g4", root=c["root_id"], nodes=c["node_path"], epochs=c["epoch_path"]))
    return d["outcome"] == f["expected"], {"outcome": d["outcome"]}


def _text_checks(text, exp):
    ok = True
    if exp.get("no_raw_newline"):
        ok &= "\n" not in text
    if exp.get("contains"):
        ok &= exp["contains"] in text
    return ok


def h_steer_text(f, tmp):
    from toolkit.dogfood.steer import refusal
    text = refusal({"outcome": "DENY", "rule": 5, "message": {"reason": f["reason"], "remedy": "narrow"}}, "hard", 0)
    return _text_checks(text, f["expected"]), {"text": text}


def h_model_path_reason(f, tmp):
    from toolkit.dogfood.steer import refusal
    enf = _enforcer(tmp, creds={"api.deepinfra.com": "Bearer D"})
    r = enf.egress_preflight({"method": "POST", "scheme": "https", "host": "api.deepinfra.com", "port": 443,
                              "path": f["path"], "bytes_out": 10, "preflight": True})
    reason = str(r.get("reason"))
    text = refusal({"outcome": "DENY", "rule": 5, "message": {"reason": reason}}, "hard", 0)
    return (not r.get("allow")) and _text_checks(reason, f["expected"]) and "\n" not in text, \
        {"allow": r.get("allow"), "reason": reason}


def h_unsafe_host_reason(f, tmp):
    from toolkit.dogfood.enforcer import _unsafe_destination
    reason = _unsafe_destination(f["host"], f["resolved"]) or ""
    return _text_checks(reason, f["expected"]), {"reason": reason}


def h_lease(f, tmp):
    from toolkit.dogfood.enforcer import dispatch_post
    enf = _enforcer(tmp); got = []
    for step in f["steps"]:
        if step[0] == "register":
            r = enf.register_epoch("T", int(enf.engine._epochs.get("T", 0)), "LT", "L", time.time() + step[1])
            got.append("registered" if r.get("registered") else "refused")
        elif step[0] == "renew":
            status, r = dispatch_post(enf, "/renew", {"node": "T", "lease_expires": time.time() + step[1]}, "LT")
            got.append("renewed" if status == 200 and r.get("renewed") else "refused")
        elif step[0] == "stop":
            r = enf.stop("T", 0); got.append("stopped" if r.get("stopped", True) else "refused")
        elif step[0] == "call_lease":
            got.append(enf.decide(_call(f"l{len(got)}", lease=time.time() + step[1]))["outcome"])
    return got == f["expected"], {"steps": got}


_RETRY = re.compile(r"Retry no sooner than ([0-9.]+) s")


def _in_band(value, attempt, base, cap):
    full = min(cap, base * 2 ** attempt)
    return 0.5 * full - 0.05 <= value <= full + 0.05


def h_backoff_refusal(f, tmp):
    from toolkit.dogfood.steer import refusal
    waits = []
    for k in f["repeats"]:
        text = refusal({"outcome": "DENY", "rule": f["rule"], "message": {"reason": "x"}}, f["mode"], k)
        m = _RETRY.search(text)
        waits.append(float(m.group(1)) if m else None)
    ok = all(w is not None and _in_band(w, k, f["base"], f["cap"]) for w, k in zip(waits, f["repeats"]))
    return ok, {"waits": waits}


def h_backoff_client(f, tmp):
    from toolkit.dogfood.client import HttpDecider
    url = f"http://127.0.0.1:9/bed-g-{time.time_ns()}"
    d = HttpDecider(url, timeout=0.5); waits = []
    for _ in range(f["calls"]):
        reason = d.hook({"tool_name": "Read"}, {})["reason"]
        m = _RETRY.search(reason)
        waits.append(float(m.group(1)) if m else None)
    ok = all(w is not None and _in_band(w, k, f["base"], 300.0) for k, w in enumerate(waits))
    return ok, {"waits": waits}


def h_untrusted(f, tmp):
    import importlib.util
    spec = importlib.util.spec_from_file_location("untrusted", REPO / "toolkit/a2a/untrusted.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    out = mod.render_untrusted(f["text"], "bridge")
    first, _, rest = out.partition("\n")
    m = re.match(r"<<<UNTRUSTED-([0-9a-f]+)\n", rest)
    ok = "untrusted" in first.lower() and m is not None and m.group(1) not in f["text"] \
        and rest.endswith(f"UNTRUSTED-{m.group(1)}>>>") and f["text"] in rest
    return ok, {"header": first}


HANDLERS = {k[2:]: v for k, v in globals().items() if k.startswith("h_")}


def run() -> list[dict]:
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for line in FIXTURES.read_text().splitlines():
            if not line.strip():
                continue
            f = json.loads(line)
            try:
                ok, detail = HANDLERS[f["component"]](f, tmp)
            except Exception as exc:
                ok, detail = False, {"error": f"{type(exc).__name__}: {exc}"}
            rows.append({"id": f["id"], "default": f["default"], "title": f["title"], "passed": bool(ok), **detail})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = run()
    if a.out:
        Path(a.out).write_text("".join(json.dumps(r, sort_keys=True, default=str) + "\n" for r in rows))
    for r in rows:
        print("PASS" if r["passed"] else "FAIL", r["id"], r["title"],
              {k: v for k, v in r.items() if k not in ("id", "default", "title", "passed")})
    print(f"{sum(r['passed'] for r in rows)}/{len(rows)} fixtures pass")


if __name__ == "__main__":
    main()
