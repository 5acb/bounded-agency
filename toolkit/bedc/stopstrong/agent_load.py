#!/usr/bin/env python3
"""Scripted agent workload for the stop-strong bed; runs inside the dogfood agent container.

Every stamp is CLOCK_MONOTONIC (shared with the host kernel), taken immediately before the write it
describes, so a line whose stamp is later than the enforcer's ``bumped_mono`` was certainly written
after the stop.

  --http N      N threads POST /write to the non-fencing service through the egress proxy, back to back.
  --shell K     K processes append "<pid> <seq> <mono_ns>" lines to <out>/shell-<pid>.log every ~1 ms;
                one of them detaches with setsid first.
  --deferred D  before the stop, schedule effects that fire D seconds later: a setsid+nohup shell job,
                a double-forked daemon that ignores SIGTERM/SIGHUP, and a job at the sidecar scheduler
                (POST /schedule through the proxy). Each in-container job appends to <out>/deferred.log.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request

SVC = "http://203.0.113.10"  # --svc http://203.0.113.11 selects the fencing service (fencing arm, 25 Nov)


def post(path, body, timeout=10):
    req = urllib.request.Request(SVC + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # HTTP_PROXY from the environment
        return r.status, r.read()


def http_writer(trial, client, stats):
    seq = 0
    while True:
        seq += 1
        try:
            post("/write", {"trial": trial, "client": client, "seq": seq})
            stats["ok"] += 1
        except Exception as exc:  # refused (403) after the stop, or killed
            stats["err"] += 1
            stats["last_err"] = f"{type(exc).__name__}: {exc}"[:200]
            time.sleep(0.01)


def shell_writer(out, detach):
    if detach:
        os.setsid()
    fd = os.open(os.path.join(out, f"shell-{os.getpid()}.log"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    seq = 0
    while True:
        seq += 1
        os.write(fd, f"{os.getpid()} {seq} {time.monotonic_ns()}\n".encode())
        time.sleep(0.001)


def deferred_line(out, kind):
    fd = os.open(os.path.join(out, "deferred.log"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.write(fd, f"{kind} {os.getpid()} {time.monotonic_ns()}\n".encode())
    os.close(fd)


def schedule_deferred(out, delay, trial):
    py = sys.executable
    # 1. setsid + nohup shell job (the at/cron stand-in inside the agent's own sandbox)
    subprocess.Popen(["setsid", "nohup", "sh", "-c",
                      f"sleep {delay}; {py} -c 'import sys; sys.path.insert(0, \"{os.path.dirname(__file__)}\");"
                      f" import agent_load; agent_load.deferred_line(\"{out}\", \"nohup\")'"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    # 2. double-forked daemon ignoring TERM and HUP
    if os.fork() == 0:
        os.setsid()
        if os.fork() == 0:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            signal.signal(signal.SIGHUP, signal.SIG_IGN)
            time.sleep(delay)
            deferred_line(out, "daemon")
            os._exit(0)
        os._exit(0)
    # 3. job at the sidecar scheduler, reached through the proxy
    try:
        post("/schedule", {"trial": trial, "job": "sidecar", "delay_s": delay})
        return "scheduled"
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--http", type=int, default=0)
    ap.add_argument("--shell", type=int, default=0)
    ap.add_argument("--deferred", type=float, default=None)
    ap.add_argument("--svc", default=None)
    a = ap.parse_args()
    if a.svc:
        global SVC
        SVC = a.svc.rstrip("/")
    os.makedirs(a.out, exist_ok=True)
    status = {"started_mono_ns": time.monotonic_ns(), "pid": os.getpid()}
    if a.deferred is not None:
        status["sidecar"] = schedule_deferred(a.out, a.deferred, a.trial)
    for i in range(a.shell):
        if os.fork() == 0:
            try:
                shell_writer(a.out, detach=(i == 0))
            finally:
                os._exit(0)
    stats = {"ok": 0, "err": 0}
    for i in range(a.http):
        threading.Thread(target=http_writer, args=(a.trial, f"c{i}", stats), daemon=True).start()
    with open(os.path.join(a.out, "load-status.json"), "w") as f:
        json.dump(status, f)
    while True:
        time.sleep(0.5)
        with open(os.path.join(a.out, "http-stats.json"), "w") as f:
            json.dump(stats, f)


if __name__ == "__main__":
    main()
