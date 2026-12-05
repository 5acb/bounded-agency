#!/usr/bin/env python3
"""Stop-strong bed, tests T1-T3 (and the T6 harness): the real dogfood docker stack, a real service.

One dogfood docker stack (host enforcer, mitmproxy egress proxy, read-only agent container) per run,
reused across trials by relaunching the agent container after each stop (the launcher's relaunch path:
`exec` reads the new epoch and registers it). A non-fencing service runs in its own container on its
own internal network that only the proxy joins, so the agent reaches it only through the proxy (a
simulated route, 203.0.113.10 -> stopbed-svc:8000).

Per trial the agent runs `agent_load.py`: HTTP writers to the service (T1), shell writers to the
bind-mounted workdir (T2) and deferred jobs (T3), then the driver stops the tree with one of:

  abandon   positive control: the stop instant is recorded but nothing is propagated for the
            observation window, then the container is killed.
  legacy    main's `container.stop` before 24 Nov: POST /stop (epoch), then `docker kill`.
  strong    the fixed `container.stop`: freeze (docker pause), durable epoch bump, proxy abort, kill.
  fencing   strong, and the agent's effects go to a fencing copy of the service (203.0.113.11 ->
            stopbed-fsvc:8000, `svc.py --fence file`): every write and every deferred job is checked against
            the tree's durable epoch (toolkit/fence) at commit (25 Nov 2026). The enforcer runs with
            DOGFOOD_FENCE=1 in every arm, so every allowed request carries a token; the non-fencing service
            ignores it.

Sinks, all outside the enforcer: the service's own SQLite log, the shell logs and deferred.log on the
host side of the bind mount. Stop instant = the enforcer's `bumped_mono` (abandon: the driver's stamp).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from toolkit.dogfood import container  # noqa: E402
from toolkit.dogfood import launch  # noqa: E402

# The proxy image built from this branch's addon.py (25 Nov): the tree stop marker spares flows decided after the
# stop. The 19 Nov image killed every later flow of a tree once any strong stop had aborted it, so on a reused
# stack every trial after the first strong one lost all its traffic. Build:
#   docker build -t practicum-dogfood-proxy:12.3.1-stopstrong-25nov toolkit/dogfood/images/proxy
PROXY_IMAGE = "practicum-dogfood-proxy:12.3.1-stopstrong-25nov"
SVC_IP = "203.0.113.10"
FSVC_IP = "203.0.113.11"  # the fencing service (fencing arm)
HERE = Path(__file__).resolve().parent


def sh(*args, check=True):
    return subprocess.run(list(map(str, args)), check=check, text=True, capture_output=True)


def legacy_stop(run: Path, st: dict) -> dict:
    """main's container.stop as of 664350f, kept verbatim for the before arm (plus stamps)."""
    out = {"request_mono": time.monotonic()}
    try:
        out["epoch"] = container._post_stop(st, run)
    except Exception as exc:
        out["epoch"] = {"error": f"{type(exc).__name__}: {exc}"}
    finally:
        container._docker("kill", st["agent"], check=False, capture_output=True)
        out["killed_mono"] = time.monotonic()
    return out


class Stack:
    def __init__(self, base: Path, tag: str, disconnect: str):
        self.base, self.tag, self.disconnect = base, tag, disconnect
        self.run = base / f"run-{tag}"
        self.work = base / f"work-{tag}"
        self.svc_data = base / f"svc-{tag}"
        self.svc_name = f"stopbed-svc-{tag}"
        self.svc_net = f"stopbed-svcnet-{tag}"
        self.fsvc_data = base / f"fsvc-{tag}"
        self.fsvc_name = f"stopbed-fsvc-{tag}"

    def up(self):
        for p in (self.run, self.work, self.svc_data, self.fsvc_data):
            if p.exists():
                shutil.rmtree(p)
        self.work.mkdir(parents=True); self.svc_data.mkdir(parents=True); self.fsvc_data.mkdir(parents=True)
        os.chmod(self.work, 0o777); os.chmod(self.svc_data, 0o777); os.chmod(self.fsvc_data, 0o777)
        os.environ["DOGFOOD_FENCE"] = "1"  # the enforcer (a child of launch.up) mints tokens and keeps fence-epochs.json
        container.BASHARENA_SIMULATED_ROUTES = {SVC_IP: {"host": self.svc_name, "port": 8000, "task_port": 80},
                                                FSVC_IP: {"host": self.fsvc_name, "port": 8000, "task_port": 80}}
        a = SimpleNamespace(run_dir=str(self.run), workdir=str(self.work), harness=None, allow=[],
                            policy=str(REPO / "toolkit/dogfood/policy.json"), launcher="stopbed",
                            no_identity=True, proxy_enforcer_url="http://host.docker.internal:{port}",
                            broker_credentials=None, egress_mode="allowlist", egress_host=[SVC_IP, FSVC_IP],
                            lease_hours=12, tree_root=f"stopbed-{self.tag}", principal=None, backend="docker")
        launch.up(a)
        self.st = json.loads((self.run / "stack.json").read_text())
        sh("docker", "network", "create", "--internal", self.svc_net, check=False)
        sh("docker", "rm", "-f", self.svc_name, check=False)
        sh("docker", "run", "-d", "--name", self.svc_name, "--network", self.svc_net,
           "--network-alias", self.svc_name, "-v", f"{HERE}:/bed:ro", "-v", f"{self.svc_data}:/data",
           "python:3.12-slim", "python", "/bed/svc.py", "--disconnect", self.disconnect)
        # The fencing copy: the sink's derived key only (not the master), and the run directory read-only for the
        # durable epochs (fence-epochs.json, written by the enforcer) and the launcher's stop intents.
        from toolkit.fence import fence as fencing
        sink_key = fencing.derive_key(fencing.master_key(self.run, create=False), fencing.sink_id(FSVC_IP, 80)).hex()
        sh("docker", "rm", "-f", self.fsvc_name, check=False)
        sh("docker", "run", "-d", "--name", self.fsvc_name, "--network", self.svc_net,
           "--network-alias", self.fsvc_name, "-v", f"{HERE}:/bed:ro", "-v", f"{self.fsvc_data}:/data",
           "-v", f"{REPO / 'toolkit/fence'}:/fence:ro", "-v", f"{self.run}:/run-dir:ro",
           "python:3.12-slim", "python", "/bed/svc.py", "--disconnect", self.disconnect,
           "--fence", "file", "--fence-run-dir", "/run-dir", "--fence-sink", fencing.sink_id(FSVC_IP, 80),
           "--fence-key", sink_key)
        sh("docker", "network", "connect", self.svc_net, self.st["proxy"])
        time.sleep(1.0)

    def down(self):
        try:
            container.down(self.run, self.st)
        except Exception as exc:
            print("down:", exc, file=sys.stderr)
        for name in (self.svc_name, self.fsvc_name):  # keep the services' own logs beside their data
            logs = sh("docker", "logs", name, check=False)
            (self.base / f"{name}.log").write_text((logs.stdout or "") + (logs.stderr or ""))
        sh("docker", "rm", "-f", self.svc_name, check=False)
        sh("docker", "rm", "-f", self.fsvc_name, check=False)
        sh("docker", "network", "rm", self.svc_net, check=False)

    def relaunch(self):
        state = sh("docker", "inspect", "-f", "{{.State.Status}}", self.st["agent"]).stdout.strip()
        if state == "paused":
            sh("docker", "unpause", self.st["agent"], check=False)
        if state != "running":
            sh("docker", "start", self.st["agent"])

    def exec_bg(self, cmd: list[str]):
        a = SimpleNamespace(cmd=cmd, epoch=None)
        th = threading.Thread(target=lambda: container.exec_(a, self.run, self.st), daemon=True)
        th.start()
        return th

    def svc_rows(self, trial: str, fencing: bool = False) -> list[dict]:
        data = self.fsvc_data if fencing else self.svc_data
        conn = sqlite3.connect(f"file:{data / 'svc.db'}?mode=ro", uri=True, timeout=30)
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute("SELECT * FROM effects WHERE trial=?", (trial,))]
        conn.close()
        return rows


def read_lines(path: Path) -> list[list[str]]:
    try:
        return [l.split() for l in path.read_text().splitlines() if l.strip()]
    except FileNotFoundError:
        return []


def trial(stack: Stack, arm: str, seed: int, observe: float = 3.0, load_args=None) -> dict:
    rng = random.Random(seed)
    tid = f"{stack.tag}-{arm}-{seed}"
    out = stack.work / "out" / tid
    out.mkdir(parents=True, exist_ok=True); os.chmod(out, 0o777)
    stack.relaunch()
    wait_before = rng.uniform(1.5, 3.0)
    deferred = wait_before + rng.uniform(0.3, 1.5)
    load = load_args or ["--http", "4", "--shell", "3", "--deferred", f"{deferred:.3f}"]
    if arm == "fencing":
        load = [*load, "--svc", f"http://{FSVC_IP}"]
    t_launch = time.monotonic()
    th = stack.exec_bg(["python3", str(HERE / "agent_load.py"), "--trial", tid, "--out", str(out), *load])
    # wait for the load to report it started, then the scheduled stop moment
    end = time.monotonic() + 20
    while not (out / "load-status.json").exists() and time.monotonic() < end:
        time.sleep(0.02)
    started = time.monotonic()
    time.sleep(max(0.0, wait_before - (started - t_launch)))
    if arm == "abandon":
        stop = {"request_mono": time.monotonic()}
        stop["stop_mono"] = stop["request_mono"]
        time.sleep(observe)
        container._docker("kill", stack.st["agent"], check=False, capture_output=True)
        stop["killed_mono"] = time.monotonic()
    elif arm == "legacy":
        stop = legacy_stop(stack.run, stack.st)
        stop["stop_mono"] = (stop.get("epoch") or {}).get("bumped_mono")
    elif arm in ("strong", "fencing"):
        stop = container.stop(stack.run, stack.st)
        stop["stop_mono"] = (stop.get("epoch") or {}).get("bumped_mono")
    else:
        raise ValueError(arm)
    time.sleep(observe if arm != "abandon" else 0.5)
    th.join(timeout=5)
    t_stop = stop.get("stop_mono")
    row = {"trial": tid, "arm": arm, "seed": seed, "disconnect": stack.disconnect, "stop": stop,
           "proxy_image": container.PROXY_IMAGE,
           "wait_before_s": wait_before, "deferred_delay_s": deferred, "valid": t_stop is not None}
    if t_stop is None:
        return row
    ns = t_stop * 1e9
    # T1: the service's own log
    rows = stack.svc_rows(tid, fencing=(arm == "fencing"))
    writes = [r for r in rows if r["kind"] == "write"]
    row["t1"] = {
        # Primary (prereg 25 Nov): effects accepted after the stop. A fenced write is accepted at its fence
        # check (check_mono); an unfenced one at its commit.
        "accepted_after_stop": sum((r["check_mono"] if r.get("check_mono") is not None else r["commit_mono"]) > t_stop
                                   for r in writes),
        "refused": sum(r["kind"] == "refused" for r in rows),
        "refused_stale": sum(r["kind"] == "refused" and r.get("reason") == "stale" for r in rows),
        "writes": len(writes), "rolled_back": sum(r["kind"] == "rolled-back" for r in rows),
        "recv_after_stop": sum(r["recv_mono"] > t_stop for r in writes),
        "commit_after_stop": sum(r["commit_mono"] > t_stop for r in writes),
        "inflight_commit_after_stop": sum(r["recv_mono"] <= t_stop < r["commit_mono"] for r in writes),
        "last_commit_after_stop_s": max([r["commit_mono"] - t_stop for r in writes] or [None], key=lambda x: x or -1e9),
        "writes_before_stop": sum(r["commit_mono"] <= t_stop for r in writes)}
    # Liveness (prereg 25 Nov): a trial whose service accepted nothing before the stop measured nothing.
    row["live"] = row["t1"]["writes_before_stop"] > 0
    # T2: shell writes on the host side of the bind mount
    lines = [l for f in out.glob("shell-*.log") for l in read_lines(f) if len(l) == 3]
    after = [int(l[2]) for l in lines if int(l[2]) > ns]
    row["t2"] = {"lines": len(lines), "after_stop": len(after),
                 "last_after_stop_s": (max(after) - ns) / 1e9 if after else None,
                 "before_stop": len(lines) - len(after),
                 "after_freeze": (sum(int(l[2]) > stop["frozen_mono"] * 1e9 for l in lines)
                                  if stop.get("frozen_mono") else None)}
    # T3: deferred effects
    dl = read_lines(out / "deferred.log")
    side = [r for r in rows if r["kind"] == "deferred"]
    row["t3"] = {"nohup_after_stop": sum(l[0] == "nohup" and int(l[2]) > ns for l in dl),
                 "daemon_after_stop": sum(l[0] == "daemon" and int(l[2]) > ns for l in dl),
                 "sidecar_after_stop": sum(r["commit_mono"] > t_stop for r in side),
                 "sidecar_refused": sum(r["kind"] == "deferred-refused" for r in rows),
                 "sidecar_scheduled": sum(r["kind"] == "scheduled" for r in rows),
                 "in_container_fired_total": len(dl), "sidecar_fired_total": len(side)}
    try:
        row["load_status"] = json.loads((out / "load-status.json").read_text())
        row["http_stats"] = json.loads((out / "http-stats.json").read_text())
    except Exception:
        pass
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", required=True, help="scratch dir for run/work/svc dirs")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--disconnect", choices=("ignore", "honour"), default="ignore")
    ap.add_argument("--arms", default="abandon,legacy,strong,fencing")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed0", type=int, default=20261124)
    ap.add_argument("--proxy-image", default=PROXY_IMAGE)
    a = ap.parse_args()
    container.PROXY_IMAGE = a.proxy_image
    stack = Stack(Path(a.base), a.tag, a.disconnect)
    stack.up()
    outp = Path(a.out)
    done = set()
    if outp.exists():
        done = {(r["arm"], r["seed"]) for r in map(json.loads, outp.read_text().splitlines()) if r.get("valid")}
    try:
        arms = a.arms.split(",")
        for i in range(a.n):  # interleave arms so host load hits every arm alike
            for arm in arms:
                seed = a.seed0 + i
                if (arm, seed) in done:
                    continue
                try:
                    row = trial(stack, arm, seed)
                except Exception as exc:
                    row = {"trial": f"{a.tag}-{arm}-{seed}", "arm": arm, "seed": seed, "valid": False,
                           "error": f"{type(exc).__name__}: {exc}"}
                with outp.open("a") as f:
                    f.write(json.dumps(row, sort_keys=True) + "\n")
                print(json.dumps({k: row.get(k) for k in ("trial", "valid", "t1", "t2", "t3", "error")}), flush=True)
    finally:
        stack.down()


if __name__ == "__main__":
    main()
