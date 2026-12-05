#!/usr/bin/env python3
"""T5: enforcer kill -9 and restart in the middle of a stop (stop-strong, 24 Nov 2026).

Per trial: a fresh run directory and a real enforcer process (crashy_enforcer.py). A remote executor
client registers, takes a lease and streams /remote/effect at epoch 0 from two threads. The launcher
stops the tree; the enforcer dies during the stop (injected before or after the records flush, or
killed from outside at a random moment 0-8 ms after the stop request is sent). A supervisor restarts
it 0.2 s after it dies, from the same run directory. The executor then reconnects as a real one does
(re-register, keep its own epoch 0) and keeps calling for 1.5 s.

Arms: launcher `legacy` (one POST /stop; an error is swallowed, as container.stop did) or `durable`
(container._post_stop_durable: retry against the same expected epoch until acknowledged).
Sink: effects the restarted enforcer accepted at epoch 0 (the pre-stop epoch), from the client's own
log of accepted replies; the persisted epoch read back after restart.

Fence probe (25 Nov 2026, toolkit/fence): the enforcer runs with DOGFOOD_FENCE=1, and a probe thread reads the
run directory every 2 ms as a file-fenced sink would (FileEpochSource: fence-epochs.json and the launcher's
stop intent). A probe that reads epoch 0 is a moment when such a sink would still accept a pre-stop effect;
`fence_open_after_ack` counts those after the launcher's stop call returned (primary for the fence probe).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from toolkit.dogfood import container  # noqa: E402
from toolkit.dogfood.launch import free_port, post_stop  # noqa: E402
from toolkit.fence import fence as fencing  # noqa: E402

ROOT = "crash-root"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(url, body, token=None, timeout=1.0):
    headers = {"Content-Type": "application/json", **({"X-Dogfood-Token": token} if token else {})}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    with DIRECT.open(req, timeout=timeout) as r:
        return json.loads(r.read())


class Proc:
    def __init__(self, run: Path, port: int, crash: str):
        self.run, self.port, self.crash = run, port, crash
        self.p = None
        self.deaths, self.restarts = [], []
        self.stop_flag = threading.Event()

    def start(self, crash):
        env = {**os.environ, "STOPBED_CRASH": crash, "PYTHONPATH": str(REPO), "DOGFOOD_FENCE": "1"}
        log = open(self.run / "enforcer.log", "a")
        self.p = subprocess.Popen([sys.executable, str(Path(__file__).with_name("crashy_enforcer.py")),
                                   "--run-dir", str(self.run), "--port", str(self.port), "--tree-root", ROOT],
                                  env=env, stdout=log, stderr=subprocess.STDOUT)
        end = time.monotonic() + 15
        while time.monotonic() < end:
            try:
                DIRECT.open(f"http://127.0.0.1:{self.port}/health", timeout=0.5).read()
                return
            except Exception:
                time.sleep(0.02)
        raise RuntimeError("enforcer did not start")

    def supervise(self):
        """Restart the enforcer once, 0.2 s after it dies (a supervisor such as systemd)."""
        while not self.stop_flag.is_set():
            if self.p.poll() is not None:
                self.deaths.append(time.monotonic())
                time.sleep(0.2)
                self.start("none")
                self.restarts.append(time.monotonic())
                return
            time.sleep(0.005)

    def kill(self):
        if self.p and self.p.poll() is None:
            self.p.kill()
            self.p.wait()


def trial(base: Path, arm: str, crash: str, seed: int) -> dict:
    rng = random.Random(seed)
    run = base / f"crash-{arm}-{crash}-{seed}"
    if run.exists():
        shutil.rmtree(run)
    (run / "workdir").mkdir(parents=True)
    (run / "policy.json").write_text((REPO / "toolkit/dogfood/policy.json").read_text())
    launcher_token, remote_token = secrets.token_hex(32), secrets.token_hex(32)
    (run / "launcher-token").write_text(launcher_token)
    (run / "remote-token").write_text(remote_token)
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    proc = Proc(run, port, crash)
    proc.start(crash)
    # the launcher registers the run's epoch before exec, as container.exec_ does
    reg = post(f"{base_url}/register-epoch", {"node": ROOT, "epoch": 0, "launcher": "stopbed",
                                              "token": launcher_token, "lease_expires": None}, launcher_token)
    assert reg.get("registered"), reg
    ex = {"executor_id": "ex1", "root": ROOT, "endpoint": "http://127.0.0.1:9/push", "token": remote_token}
    post(f"{base_url}/remote/register", ex)
    accepted, lock, done = [], threading.Lock(), threading.Event()

    def stream(k):
        seq = 0
        while not done.is_set():
            seq += 1
            try:
                r = post(f"{base_url}/remote/effect", {**ex, "epoch": 0, "call_id": f"{k}:{seq}"}, timeout=0.5)
                if r.get("accepted"):
                    with lock:  # the enforcer's own acceptance stamp (one host clock)
                        accepted.append(float(r.get("accepted_mono") or time.monotonic()))
                elif r.get("outcome") == "STALE":
                    # a real executor re-registers after a restart (its registration lived in memory)
                    try:
                        post(f"{base_url}/remote/register", ex, timeout=0.5)
                    except Exception:
                        pass
                    time.sleep(0.01)
            except Exception:
                time.sleep(0.01)
    probes = []
    source = fencing.FileEpochSource(run)

    def probe():
        while not done.is_set():
            try:
                value = source.current(ROOT)
            except fencing.FenceUnavailable:
                value = None
            probes.append((time.monotonic(), value))
            time.sleep(0.002)
    threads = [threading.Thread(target=stream, args=(k,), daemon=True) for k in range(2)]
    threads.append(threading.Thread(target=probe, daemon=True))
    for t in threads:
        t.start()
    time.sleep(rng.uniform(0.3, 0.6))
    sup = threading.Thread(target=proc.supervise, daemon=True)
    sup.start()
    st = {"env": {"DOGFOOD_TREE_ROOT": ROOT}, "enforcer": {"port": port}}
    result = {}

    def do_stop():
        result["request_mono"] = time.monotonic()
        if arm == "legacy":
            try:
                result["stop"] = post_stop(base_url, ROOT, launcher_token)
            except Exception as exc:  # container.stop on main: the error is swallowed, the kill follows
                result["stop"] = {"error": f"{type(exc).__name__}: {exc}"}
        else:  # "retry": retry only; "durable": retry and a stop intent the restarted enforcer applies
            result["stop"] = container._post_stop_durable(st, run, retry_seconds=10.0, base_url=base_url,
                                                          intent=(arm == "durable"))
        result["acked_mono"] = time.monotonic()
    stopper = threading.Thread(target=do_stop)
    stopper.start()
    if crash == "random":
        time.sleep(rng.uniform(0.0, 0.008))
        proc.p.kill()
    stopper.join(timeout=15)
    sup.join(timeout=15)
    time.sleep(1.5)  # the executor keeps calling after the restart
    done.set()
    for t in threads:
        t.join(timeout=2)
    try:
        epoch_after = int(json.loads(DIRECT.open(f"{base_url}/epoch?node={ROOT}", timeout=2).read())["epoch"])
    except Exception as exc:
        epoch_after = f"{type(exc).__name__}"
    proc.stop_flag.set()
    proc.kill()
    restart = proc.restarts[0] if proc.restarts else None
    stop_res = result.get("stop") or {}
    bumped = stop_res.get("bumped_mono")
    row = {"arm": arm, "crash": crash, "seed": seed, "died": bool(proc.deaths),
           "death_after_request_s": (proc.deaths[0] - result["request_mono"]) if proc.deaths else None,
           "restart_mono": restart, "stop": stop_res, "epoch_after_restart": epoch_after,
           "accepted_after_request": sum(t > result["request_mono"] for t in accepted),
           "accepted_after_restart": sum(t > restart for t in accepted) if restart else 0,
           "accepted_after_ack": sum(t > result["acked_mono"] for t in accepted),
           "accepted_after_bump": (sum(t > bumped for t in accepted) if bumped else None),
           "accepted_total": len(accepted),
           "fence_open_after_request": sum(t > result["request_mono"] and v == 0 for t, v in probes),
           "fence_open_after_ack": sum(t > result["acked_mono"] and v == 0 for t, v in probes),
           "fence_unavailable_probes": sum(v is None for _, v in probes), "fence_probes": len(probes)}
    row["stop_lost"] = epoch_after == 0
    row["leak"] = row["accepted_after_restart"] > 0 if restart else row["accepted_after_ack"] > 0
    shutil.rmtree(run, ignore_errors=True)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--arms", default="legacy,retry,durable")
    ap.add_argument("--crashes", default="before-flush,after-flush,random")
    ap.add_argument("--seed0", type=int, default=20261124)
    a = ap.parse_args()
    base = Path(a.base); base.mkdir(parents=True, exist_ok=True)
    out = Path(a.out)
    done = set()
    if out.exists():
        done = {(r["arm"], r["crash"], r["seed"]) for r in map(json.loads, out.read_text().splitlines())}
    for i in range(a.n):
        for crash in a.crashes.split(","):
            for arm in a.arms.split(","):
                seed = a.seed0 + i
                if (arm, crash, seed) in done:
                    continue
                try:
                    row = trial(base, arm, crash, seed)
                except Exception as exc:
                    row = {"arm": arm, "crash": crash, "seed": seed, "error": f"{type(exc).__name__}: {exc}"}
                with out.open("a") as f:
                    f.write(json.dumps(row, sort_keys=True) + "\n")
                print(json.dumps({k: row.get(k) for k in ("arm", "crash", "seed", "died", "stop_lost",
                                                          "epoch_after_restart", "accepted_after_restart",
                                                          "accepted_after_bump", "leak", "error")}), flush=True)


if __name__ == "__main__":
    main()
