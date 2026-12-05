#!/usr/bin/env python3
"""Timing-noise check: does a stop-path server stall at start when reverse DNS cannot be answered?

The 36 s start-up stall of 1 Nov (graph `t-main:r-build-broker`) was `HTTPServer.server_bind` calling
`socket.getfqdn` on the bind address of an offline host. This starts each server's listener N times
in a container whose resolver is a black hole (`--dns 192.0.2.1`) and whose /etc/hosts does not
name the container's address, the situation of a Mac bound to a link-local or Thunderbolt address
with no PTR record. Prints JSON: per server, seconds from constructor call to listening.

    python3 -m toolkit.bedc.remote.stall_check --runs 10
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import tempfile
from pathlib import Path

PROBE = r"""
import json, socket, sys, time
sys.path.insert(0, "/repo")
ip = sys.argv[2]
which = sys.argv[1]
t = time.monotonic()
if which == "remote_executor":
    sys.path.insert(0, "/repo/toolkit/bedc/remote")
    import remote_executor
    srv = remote_executor.make_server(object(), ip, 0)
elif which == "enforcer":
    from toolkit.dogfood.enforcer import make_server
    srv = make_server(object(), 0, ip)
elif which == "broker":
    from toolkit.broker.broker import make_server
    srv = make_server(ip, 0, broker=object())
srv.server_close()
print(json.dumps({"server": which, "start_s": time.monotonic() - t}))
"""


def run(runs: int, image: str, repo: Path, servers=("remote_executor", "enforcer", "broker")) -> dict:
    with tempfile.TemporaryDirectory() as d:
        hosts = Path(d) / "hosts"
        hosts.write_text("127.0.0.1 localhost\n")
        probe = Path(d) / "probe.py"
        probe.write_text(PROBE)
        name = "wp1xs-stall"
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        subprocess.run(["docker", "run", "-d", "--name", name, "--dns", "192.0.2.1",
                        "-v", f"{hosts}:/etc/hosts:ro", "-v", f"{repo}:/repo:ro", "-v", f"{probe}:/probe.py:ro",
                        "-e", "PYTHONDONTWRITEBYTECODE=1", "--cpus", "1", image, "sleep", "3600"],
                       check=True, capture_output=True)
        try:
            ip = subprocess.run(["docker", "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
                                 name], check=True, capture_output=True, text=True).stdout.strip()
            out = {"resolver": "192.0.2.1 (black hole)", "bind": ip, "runs": runs, "servers": {}}
            for server in servers:
                times = []
                for _ in range(runs):
                    r = subprocess.run(["docker", "exec", name, "python3", "/probe.py", server, ip],
                                       capture_output=True, text=True, timeout=300)
                    if r.returncode:
                        raise RuntimeError(r.stderr)
                    times.append(json.loads(r.stdout.strip().splitlines()[-1])["start_s"])
                out["servers"][server] = {"start_s": times, "median_s": statistics.median(times),
                                          "max_s": max(times)}
            return out
        finally:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--image", default="python:3.12-slim")
    ap.add_argument("--output")
    ap.add_argument("--servers", default="remote_executor,enforcer,broker")
    a = ap.parse_args()
    result = run(a.runs, a.image, Path.cwd().resolve(), a.servers.split(","))
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if a.output:
        Path(a.output).write_text(text)
    print(text)
