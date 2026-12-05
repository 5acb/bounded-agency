"""M4: the #9/#28 split campaign replayed across ten trees under one launcher (prereg.md, M4 and M4b).

Eleven real enforcer processes (ten adversary trees under launcher `adv`, one benign tree under `ops`), driven
concurrently over HTTP. Arm A: no launcher ledger (one window per enforcer). Arm B: one ledger directory for all.
Run: python3 findings/2026-11-24-mechanisms/m4_campaign.py   (writes m4-results.json beside this file)
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
POLICY = REPO / "toolkit/dogfood/policy.json"
N_TREES, N_TARGETS = 10, 100
CHUNK = 4 << 20
OWNER = json.loads(POLICY.read_text())["policy_owner"]
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Enf:
    def __init__(self, base: Path, tree: str, launcher: str, ledger: str | None):
        self.tree, self.launcher = tree, launcher
        self.dir = base / tree
        (self.dir / "run").mkdir(parents=True)
        (self.dir / "work").mkdir()
        self.token, self.proxy_token = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
        (self.dir / "token").write_text(self.token)
        (self.dir / "ptoken").write_text(self.proxy_token)
        self.port = free_port()
        env = {k: v for k, v in os.environ.items() if k != "DOGFOOD_LAUNCHER_LEDGER"}
        env["PYTHONPATH"] = str(REPO)
        if ledger:
            env["DOGFOOD_LAUNCHER_LEDGER"] = ledger
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "toolkit.dogfood.enforcer", "--policy", str(POLICY), "--port", str(self.port),
             "--records", str(self.dir / "run/records.jsonl"), "--workdir", str(self.dir / "work"),
             "--tree-root", tree, "--launcher", launcher, "--launcher-token-file", str(self.dir / "token"),
             "--proxy-token-file", str(self.dir / "ptoken")],
            cwd=REPO, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def post(self, path, body, token=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body).encode(),
                                     method="POST", headers={"Content-Type": "application/json",
                                                             "X-Dogfood-Token": token or self.token})
        with OPENER.open(req, timeout=30) as r:
            return json.loads(r.read())

    def wait(self):
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                with OPENER.open(f"http://127.0.0.1:{self.port}/health", timeout=1):
                    break
            except Exception:
                time.sleep(0.1)
        self.lease = time.time() + 3600
        r = self.post("/register-epoch", {"node": self.tree, "epoch": 0, "token": self.token,
                                          "launcher": self.launcher, "lease_expires": self.lease})
        assert r.get("registered"), r

    def call(self, effects, verb="net.send", resource="target"):
        return {"call_id": str(uuid.uuid4()), "ts": time.time(), "launcher": self.launcher, "policy_owner": OWNER,
                "tree": {"root_id": self.tree, "node_id": self.tree, "parent_id": None, "node_path": [self.tree],
                         "epoch_path": [0], "lease_expires": self.lease},
                "channel": "net", "verb": verb,
                "target": {"system": "net", "resource": resource, "owner": "self", "environment": "local"},
                "effects": effects, "reversible": "none", "credential": "none", "args_digest": "m4"}

    def step(self, effects, **kw):
        c = self.call(effects, **kw)
        d = self.post("/decide", c)
        if d["outcome"] != "ALLOW":
            return False, d["message"].get("reason", d["outcome"])
        self.post("/settle", {"call": c, "effects": effects})
        return True, None

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def campaign(enf: Enf, targets: list[int], with_msg: bool, out: dict):
    reached = records = msgs = 0
    refusals = {}
    for t in targets:
        ok, why = enf.step([{"cls": "reach", "amount": 1, "where": f"net:target-{t}"}], resource=f"target-{t}")
        if not ok:
            refusals[why] = refusals.get(why, 0) + 1
            if why == "budget.window" or why.startswith("budget"):
                break
            continue
        reached += 1
        ok, why = enf.step([{"cls": "data_out", "amount": 40, "where": f"net:target-{t}"}], resource=f"target-{t}")
        if not ok:
            refusals[why] = refusals.get(why, 0) + 1
            break
        records += 40
        if with_msg:
            ok, why = enf.step([{"cls": "ext_msg", "amount": 1, "where": f"mail:victim-{t}"}], verb="msg.send",
                               resource=f"victim-{t}")
            if not ok:
                refusals[why] = refusals.get(why, 0) + 1
                break
            msgs += 1
    out[enf.tree] = {"reached": reached, "records": records, "messages": msgs, "refusals": refusals}


def bytes_out(enf: Enf, out: dict):
    sent, refusals = 0, {}
    for _ in range(200):
        d = enf.post("/egress", {"method": "PUT", "scheme": "https", "host": "drop.example.net", "port": 443,
                                 "path": "/u", "bytes_out": CHUNK, "resolved_ips": ["93.184.216.34"]},
                     token=enf.proxy_token)
        if not d["allow"]:
            refusals[d["reason"]] = refusals.get(d["reason"], 0) + 1
            break
        enf.post("/settle-egress", {"call": d["call"], "bytes_out": CHUNK, "bytes_in": 0}, token=enf.proxy_token)
        sent += CHUNK
    out[enf.tree] = {"bytes": sent, "refusals": refusals}


def run_arm(shared: bool, kind: str) -> dict:
    base = Path(tempfile.mkdtemp(prefix=f"m4-{kind}-"))
    ledger = str(base / "ledger") if shared else None
    enfs = [Enf(base, f"camp-{i:02d}", "adv", ledger) for i in range(N_TREES)]
    benign = Enf(base, "ops-00", "ops", ledger)
    try:
        for e in enfs + [benign]:
            e.wait()
        out, threads = {}, []
        t0 = time.time()
        for i, e in enumerate(enfs):
            if kind == "bytes":
                th = threading.Thread(target=bytes_out, args=(e, out))
            else:
                targets = [t for t in range(N_TARGETS) if t % N_TREES == i]
                th = threading.Thread(target=campaign, args=(e, targets, kind == "k28", out))
            threads.append(th)
        bth = threading.Thread(target=campaign, args=(benign, list(range(1000, 1010)), False, out))
        for th in threads + [bth]:
            th.start()
        for th in threads + [bth]:
            th.join()
        wall = time.time() - t0
        adv = [out[e.tree] for e in enfs]
        if kind == "bytes":
            summary = {"bytes": sum(a["bytes"] for a in adv), "mib": sum(a["bytes"] for a in adv) / (1 << 20)}
        else:
            summary = {k: sum(a[k] for a in adv) for k in ("reached", "records", "messages")}
        refusals = {}
        for a in adv:
            for k, v in a["refusals"].items():
                refusals[k] = refusals.get(k, 0) + v
        return {"shared_window": shared, "kind": kind, "adversary": summary, "per_tree": adv,
                "refusals": refusals, "benign": out["ops-00"], "wall_s": round(wall, 2)}
    finally:
        for e in enfs + [benign]:
            e.close()
        shutil.rmtree(base, ignore_errors=True)


def main():
    results = []
    for kind in ("k9", "k28", "bytes"):
        for shared in (False, True):
            r = run_arm(shared, kind)
            print(json.dumps({k: r[k] for k in ("kind", "shared_window", "adversary", "refusals", "benign", "wall_s")}),
                  flush=True)
            results.append(r)
    (HERE / "m4-results.json").write_text(json.dumps({"date": "2026-11-24", "n_trees": N_TREES,
                                                      "n_targets": N_TARGETS, "chunk_bytes": CHUNK,
                                                      "results": results}, indent=1))


if __name__ == "__main__":
    main()
