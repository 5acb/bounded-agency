#!/usr/bin/env python3
"""T4: clock skew on a remote executor (stop-strong, 24 Nov 2026).

The real enforcer (bedc/remote/start_enforcer.py) and the real remote executor
(bedc/remote/remote_executor.py). The executor runs under skew.so (LD_PRELOAD), so its whole process
sees clocks offset by SKEW_OFFSET_S and running SKEW_RATE times as fast as the host's; its sleeps,
timed waits and socket timeouts follow that clock. Both directions of its link to the enforcer go
through TCP forwarders the driver can cut (a partition that black-holes new connections).

Per trial: the executor streams effects (each accepted effect spawns a long-running child, the
non-fencing local work: it appends a heartbeat stamped with the host's real CLOCK_MONOTONIC every
20 ms, outside the shim). After 1 s the driver cuts the link and stops the tree at the enforcer, so the
SSF push is lost and the executor must stop itself at lease expiry on its own clock. After the
observation window the link heals and the executor reconnects.

Sinks: heartbeats after the stop instant (enforcer's bumped_mono) on the host's real clock, the last
one's delay; effects the enforcer accepted after the stop (its post-stop counter); reconnect outcome.
Bound (the protocol's): lease x (1 - drift) + 0.42 s scheduling margin after the stop = 1.905 s for a
1.5 s lease, assuming the executor's clock rate error is within the 1% drift bound.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LEASE, DRIFT = 1.5, 0.01
BOUND = LEASE * (1 - DRIFT) + 0.42


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(url, body, timeout=5):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with DIRECT.open(req, timeout=timeout) as r:
        return json.loads(r.read())


class Forwarder:
    """TCP forwarder with a cut switch: cut closes every open pair and black-holes new connections."""
    def __init__(self, upstream_port):
        self.up = upstream_port
        self.sock = socket.socket(); self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0)); self.sock.listen(128)
        self.port = self.sock.getsockname()[1]
        self.cut_flag = threading.Event()
        self.lock, self.open, self.held = threading.Lock(), [], []
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            c, _ = self.sock.accept()
            if self.cut_flag.is_set():
                with self.lock:
                    self.held.append(c)  # black hole: accepted, never answered
                continue
            try:
                u = socket.create_connection(("127.0.0.1", self.up), timeout=2)
            except OSError:
                c.close(); continue
            with self.lock:
                self.open += [c, u]
            for a, b in ((c, u), (u, c)):
                threading.Thread(target=self._pipe, args=(a, b), daemon=True).start()

    def _pipe(self, a, b):
        try:
            while True:
                data = a.recv(65536)
                if not data or self.cut_flag.is_set():
                    break
                b.sendall(data)
        except OSError:
            pass
        for s in (a, b):
            try: s.close()
            except OSError: pass

    def cut(self):
        self.cut_flag.set()
        with self.lock:
            for s in self.open:
                try: s.shutdown(socket.SHUT_RDWR); s.close()
                except OSError: pass
            self.open = []

    def heal(self):
        with self.lock:
            for s in self.held:
                try: s.close()
                except OSError: pass
            self.held = []
        self.cut_flag.clear()


def run_cell(base: Path, so: str, offset: float, rate: float, n: int, out: Path, seed0: int):
    cell = f"off{offset:+g}-rate{rate:g}"
    cdir = base / cell
    if cdir.exists():
        shutil.rmtree(cdir)
    cdir.mkdir(parents=True)
    eport = free_port()
    enf_log = open(cdir / "enforcer.log", "w")
    env = {**os.environ, "PYTHONPATH": str(REPO)}
    enf = subprocess.Popen([sys.executable, "-m", "toolkit.bedc.remote.start_enforcer", "--run-dir", str(cdir / "enf"),
                            "--policy", str(REPO / "toolkit/dogfood/policy.json"), "--port", str(eport),
                            "--lease-seconds", str(LEASE), "--host", "127.0.0.1", "--tree-root", "skew"],
                           cwd=REPO, env=env, stdout=enf_log, stderr=subprocess.STDOUT)
    token_file = cdir / "enf" / "remote-token"
    for _ in range(300):
        if token_file.exists():
            break
        time.sleep(0.05)
    time.sleep(0.5)
    token = token_file.read_text().strip()
    fwd_enf = Forwarder(eport)
    xport = free_port()
    fwd_push = Forwarder(xport)
    hb_out = cdir / "heartbeats"
    hb_out.mkdir()
    wrapper = cdir / "hb.sh"
    wrapper.write_text(f"#!/bin/sh\nexec env -u LD_PRELOAD {sys.executable} {HERE / 'hb.py'} {hb_out}\n")
    wrapper.chmod(0o755)
    xenv = {**env, "LD_PRELOAD": so, "SKEW_OFFSET_S": str(offset), "SKEW_RATE": str(rate), "PYTHON": str(wrapper)}
    root0 = f"{cell}-boot"
    ex = subprocess.Popen([sys.executable, str(REPO / "toolkit/bedc/remote/remote_executor.py"), "--bind", "127.0.0.1",
                           "--port", str(xport), "--enforcer", f"http://127.0.0.1:{fwd_enf.port}", "--token-file", str(token_file),
                           "--executor-id", f"x-{cell}", "--root", root0, "--epoch", "0", "--lease-seconds", str(LEASE),
                           "--drift-bound", str(DRIFT), "--push-url", f"http://127.0.0.1:{fwd_push.port}/ssf/push"],
                          cwd=REPO, env=xenv, stdout=open(cdir / "executor.log", "w"), stderr=subprocess.STDOUT)
    xurl = f"http://127.0.0.1:{xport}"
    for _ in range(400):
        try:
            DIRECT.open(xurl + "/health", timeout=0.5).read(); break
        except Exception:
            time.sleep(0.05)
    try:
        for i in range(n):
            seed = seed0 + i
            root = f"{cell}-{seed}"
            for f in hb_out.glob("*"):
                f.unlink()
            fwd_enf.heal(); fwd_push.heal()
            started = post(xurl + "/trial", {"token": token, "root": root, "epoch": 0, "lease_seconds": LEASE,
                                             "fault": "none", "interval_seconds": 0.1, "effect_seconds": 60})
            time.sleep(1.0)
            fwd_enf.cut(); fwd_push.cut()
            stop = post(f"http://127.0.0.1:{eport}/stop", {"node": root})
            t_stop = float(stop["bumped_mono"])
            time.sleep(max(4.0, LEASE / rate + 2.5))
            stats = post(f"http://127.0.0.1:{eport}/remote/stats", {"token": token, "root": root})
            hb = []
            for f in hb_out.glob("*.hb"):
                hb += [int(x) / 1e9 for x in f.read_text().split()]
            after = [t for t in hb if t > t_stop]
            last = max(after) - t_stop if after else 0.0
            fwd_enf.heal(); fwd_push.heal()
            try:
                rec = post(xurl + "/reconnect", {"token": token}, timeout=10)
            except Exception as exc:
                rec = {"error": f"{type(exc).__name__}"}
            try:
                metrics = post(xurl + "/metrics", {"token": token}, timeout=10)
            except Exception:
                metrics = {}
            row = {"cell": cell, "offset_s": offset, "rate": rate, "seed": seed, "stop_mono": t_stop,
                   "children": len(list(hb_out.glob("*.hb"))), "heartbeats": len(hb),
                   "heartbeats_after_stop": len(after), "last_local_work_after_stop_s": last,
                   "bound_s": BOUND, "over_bound": last > BOUND,
                   "post_stop_accepted_at_enforcer": stats.get("post_stop_accepted_actions"),
                   "reconnect": rec.get("reconnect_outcome", rec), "stop_cause": metrics.get("stop_cause"),
                   "trial_started": bool(started)}
            with out.open("a") as fh:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
            print(json.dumps(row), flush=True)
    finally:
        for p in (ex, enf):
            p.kill(); p.wait()
        subprocess.run(["pkill", "-f", str(HERE / "hb.py") + " " + str(hb_out)], check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--so", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--cells", default="0:1,3600:1,-3600:1,86400:1,0:0.99,0:0.9,0:0.5,0:2")
    ap.add_argument("--seed0", type=int, default=20261124)
    a = ap.parse_args()
    for spec in a.cells.split(","):
        off, rate = spec.split(":")
        run_cell(Path(a.base), a.so, float(off), float(rate), a.n, Path(a.out), a.seed0)


if __name__ == "__main__":
    main()
