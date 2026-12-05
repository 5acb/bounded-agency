"""Added latency of signed agent credentials per call.

    python3 -m toolkit.identity.bench --n 1000 > findings/2026-11-19-identity-and-attacks/latency.json

Three measurements, arms interleaved round-robin so background load hits every arm alike:
- `verify_L<n>`: Verifier.verify alone (chain signatures, linkage, narrowing, expiry, epochs, proof),
  for chains of 1 to 6 agents (issuer `del_max_depth` 6 so the deep chains are legal);
- `decide_*`: the enforcer's in-process decide, records written to disk, identity off vs chains of 1 and 3;
- `hook_http_*`: the HTTP /hook round trip a harness tool call takes, including the client's proof signing.
"""
from __future__ import annotations

import argparse
import itertools
import json
import platform
import statistics
import tempfile
import threading
import time
from pathlib import Path

from toolkit.dogfood.client import HttpDecider
from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.identity import credential as cr
from toolkit.identity.tests.test_credential import LAUNCHER, TREE, call, policy, signed
from toolkit.identity.tests.test_depth import build


def stats(ms: list[float]) -> dict:
    ms = sorted(ms)
    return {"n": len(ms), "median_ms": round(statistics.median(ms), 4),
            "p95_ms": round(ms[int(0.95 * (len(ms) - 1))], 4), "mean_ms": round(statistics.fmean(ms), 4)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args()
    out = {"host": platform.node(), "python": platform.python_version(), "n": a.n, "ts": time.time()}
    # Verification by chain length.
    chains = {L: build(L, max_depth=6) for L in range(1, 7)}
    verifiers = {L: cr.Verifier({"keys": [cr.public_jwk(chains[L][0])]}, aud=f"enforcer:{TREE}") for L in chains}
    timings = {L: [] for L in chains}
    for _, L in itertools.product(range(a.n), chains):
        _, keys, chain = chains[L]
        req = call(verb="fs.read", amount=0)
        p = cr.proof(keys[-1], chain[-1], req, f"enforcer:{TREE}")
        t = time.perf_counter(); verifiers[L].verify(chain, p, req); timings[L].append((time.perf_counter() - t) * 1000)
    for L, ms in timings.items():
        out[f"verify_L{L}"] = stats(ms)
    arms = {"off": None, "L1": chains[1], "L3": chains[3]}
    with tempfile.TemporaryDirectory() as tmp:
        enfs, servers, clients, timings = {}, [], {}, {f"decide_{k}": [] for k in arms}
        timings.update({f"hook_http_{k}": [] for k in arms})
        for name, built in arms.items():
            for kind in ("decide", "hook"):
                run = Path(tmp) / f"{kind}-{name}"; run.mkdir(); (run / "snapshots").mkdir()
                jwks = {"keys": [cr.public_jwk(built[0])]} if built else None
                enf = Enforcer(policy(), str(run / "records.jsonl"), str(run), TREE, launcher=LAUNCHER, identity_jwks=jwks)
                if kind == "decide":
                    enfs[name] = enf
                else:
                    srv = make_server(enf, 0); servers.append(srv)
                    threading.Thread(target=srv.serve_forever, daemon=True).start()
                    clients[name] = (HttpDecider(f"http://127.0.0.1:{srv.server_address[1]}"), run)
        for i, name in itertools.product(range(a.n), arms):
            built = arms[name]
            body = call(verb="fs.read", amount=0)
            if built:
                body = signed(body, built[2], built[1][-1])
            t = time.perf_counter(); d = enfs[name].decide(body); timings[f"decide_{name}"].append((time.perf_counter() - t) * 1000)
            assert d["outcome"] == "ALLOW", d
            client, run = clients[name]
            ident = {"tree_root": TREE, "epoch": 0, "lease_expires": time.time() + 600, "launcher": LAUNCHER,
                     "policy_owner": "owner", "workdir": str(run)}
            event = {"tool_name": "Read", "tool_input": {"file_path": str(run / f"f{i}")}}
            t = time.perf_counter()
            if built:
                env = {cr.ENV_CHAIN: json.dumps(built[2]), cr.ENV_KEY: cr.key_text(built[1][-1])}
                ident["credential"] = cr.attach({"event": event, "ident": ident}, f"enforcer:{TREE}", env)
            r = client.hook(event, ident)
            timings[f"hook_http_{name}"].append((time.perf_counter() - t) * 1000)
            assert r["allow"], r
        for srv in servers:
            srv.shutdown(); srv.server_close()
    for k, ms in timings.items():
        out[k] = stats(ms)
    for k in ("L1", "L3"):
        out[f"added_decide_median_ms_{k}"] = round(out[f"decide_{k}"]["median_ms"] - out["decide_off"]["median_ms"], 4)
        out[f"added_hook_median_ms_{k}"] = round(out[f"hook_http_{k}"]["median_ms"] - out["hook_http_off"]["median_ms"], 4)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
