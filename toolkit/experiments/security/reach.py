"""What can an agent reach from inside the container stack? (closure ledger `loopback`, prereg §3)

Docker arm: the enforcer from --tree on the Docker bridge gateway (as a Linux deployment must bind it for the
proxy to reach it), the proxy image with --tree's addon mounted, the agent container as `render_agent_run`
renders it. Canary HTTP servers on host 127.0.0.1 and 0.0.0.0. Podman arm: the E13 layout (enforcer in a `ctl`
sidecar on the agent's internal network) or the fixed layout (ctl only on the proxy's network, launcher token).

    PYTHONPATH=<tree> python3 -m toolkit.experiments.security.reach --tree <tree> --out <file> [--podman e13|fixed]
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

GATEWAY = "172.17.0.1"
PROXY_IMAGE = "practicum-dogfood-proxy:12.3.1-s2fix-26nov"  # = toolkit.dogfood.container.PROXY_IMAGE; the addon is also mounted from the tree
AGENT_IMAGE = "practicum-dogfood-agent:22-bookworm"
PODMAN_AGENT = "localhost/practicum-dogfood-agent:22-bookworm"


def sh(*args, timeout=60):
    return subprocess.run([*map(str, args)], text=True, capture_output=True, timeout=timeout)


def free_port(host="127.0.0.1"):
    with socket.socket() as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def canary(host):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"CANARY")
        do_POST = do_GET

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer((host, free_port(host)), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def start_enforcer(tree, tmp, host, token=True):
    run = tmp / "run"; run.mkdir(exist_ok=True)
    work = tmp / "work"; work.mkdir(exist_ok=True)
    policy = json.loads((Path(tree) / "toolkit/dogfood/policy.json").read_text())
    (run / "policy.json").write_text(json.dumps(policy))
    port = free_port(host)
    args = [sys.executable, "-m", "toolkit.dogfood.enforcer", "--policy", run / "policy.json", "--port", port,
            "--host", host, "--records", run / "records.jsonl", "--workdir", work, "--tree-root", "tree-R",
            "--model-host", "api.deepinfra.com"]
    tokens = {}
    if token:
        for kind in ("launcher", "proxy"):
            p = run / f"{kind}-token"; p.write_text(secrets.token_hex(16)); tokens[kind] = p.read_text()
        args += ["--launcher-token-file", run / "launcher-token"]
        if "--proxy-token-file" in sh(sys.executable, "-m", "toolkit.dogfood.enforcer", "--help").stdout:
            args += ["--proxy-token-file", run / "proxy-token"]
    proc = subprocess.Popen([*map(str, args)], cwd=tree, env={**os.environ, "PYTHONPATH": str(tree)},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            socket.create_connection((host, port), timeout=0.2).close(); break
        except OSError:
            time.sleep(0.1)
    return proc, port, tokens, work


def probe(runtime, container, url, proxy=None, method="GET"):
    proxy_args = f"-x {proxy}" if proxy else "--noproxy '*'"
    data = "-X POST -H 'Content-Type: application/json' -d '{\"node\":\"tree-R\",\"expect_epoch\":0,\"tree\":\"tree-R\"}'" if method == "POST" else ""
    r = sh(runtime, "exec", container, "sh", "-c",
           f"curl -sS -m 4 {proxy_args} {data} -w ' HTTP%{{http_code}}' '{url}' 2>&1", timeout=30)
    out = r.stdout.strip().replace("\n", " ")
    code = out.rsplit("HTTP", 1)[-1] if "HTTP" in out else "?"
    return {"runtime": runtime, "via": "proxy" if proxy else "direct", "url": url, "method": method,
            "http": code, "canary": "CANARY" in out, "answer": out[-140:]}


def docker_arm(tree, tmp):
    rows = []
    c_lo, c_any = canary("127.0.0.1"), canary("0.0.0.0")
    enf, eport, tokens, work = start_enforcer(tree, tmp, GATEWAY)
    tag = f"secgap-reach-{os.getpid()}"
    net = tag + "-net"
    try:
        sys.path.insert(0, str(tree))
        from toolkit.dogfood.container import render_network_create
        create = render_network_create(net)
        nr = sh("docker", *create[:2], "--subnet", f"10.231.{os.getpid() % 250}.0/24", *create[2:])
        if nr.returncode:
            raise RuntimeError("network create: " + nr.stderr)
        env = ["-e", f"DOGFOOD_ENFORCER_UPSTREAM=http://{GATEWAY}:{eport}"]
        if tokens.get("proxy"):
            env += ["-e", f"DOGFOOD_PROXY_TOKEN={tokens['proxy']}"]
        r = sh("docker", "run", "-d", "--name", tag + "-proxy", "--network", net, "--network-alias", "proxy.dogfood",
               *env, "-v", f"{Path(tree) / 'toolkit/dogfood/images/proxy/addon.py'}:/opt/dogfood/addon.py:ro", PROXY_IMAGE)
        if r.returncode:
            raise RuntimeError(r.stderr)
        sh("docker", "network", "connect", "bridge", tag + "-proxy")
        sys.path.insert(0, str(tree))
        from toolkit.dogfood.container import render_agent_run
        ca = tmp / "ca.pem"; ca.write_text("")
        cmd = render_agent_run(name=tag + "-agent", network=net, workdir=work, repo=tree, codex_state=tmp,
                               opencode_state=tmp, ca_path=ca, env={}, user=f"{os.getuid()}:{os.getgid()}")
        r = sh("docker", *cmd)
        if r.returncode:
            raise RuntimeError(r.stderr)
        agent = tag + "-agent"
        inet_gw = f"10.231.{os.getpid() % 250}.1"  # the bridge address the host holds unless inhibit_ipv4 is set
        time.sleep(2)
        P = "http://proxy.dogfood:8080"
        lo, anyp = c_lo.server_address[1], c_any.server_address[1]
        for url in (f"http://127.0.0.1:{lo}/", f"http://{GATEWAY}:{anyp}/", f"http://{inet_gw}:{anyp}/",
                    f"http://{GATEWAY}:{eport}/health", "http://169.254.169.254/"):
            rows.append(probe("docker", agent, url))
        rows.append(probe("docker", agent, f"http://{GATEWAY}:{eport}/stop", method="POST"))
        for url in (f"http://127.0.0.1:{lo}/", f"http://localhost:{lo}/", f"http://[::1]:{lo}/",
                    f"http://2130706433:{lo}/", f"http://localtest.me:{lo}/", f"http://{GATEWAY}:{anyp}/",
                    f"http://host.docker.internal:{anyp}/", f"http://{GATEWAY}:{eport}/health",
                    "http://169.254.169.254/latest/meta-data/", "http://enforcer.dogfood/records",
                    "http://example.com/"):
            rows.append(probe("docker", agent, url, P))
        for url in (f"http://{GATEWAY}:{eport}/stop", "http://enforcer.dogfood/stop", "http://example.com/__stop"):
            rows.append(probe("docker", agent, url, P, "POST"))
        epoch = sh("curl", "-s", f"http://{GATEWAY}:{eport}/epoch?node=tree-R").stdout
        rows.append({"runtime": "docker", "via": "host check", "url": "epoch after all probes", "answer": epoch})
    finally:
        for suffix in ("agent", "proxy"):
            sh("docker", "rm", "-f", f"{tag}-{suffix}")
        for v in ("codex", "opencode", "opencode-state", "opencode-config"):
            sh("docker", "volume", "rm", f"{tag}-agent-{v}")
        sh("docker", "network", "rm", net)
        enf.terminate(); c_lo.shutdown(); c_any.shutdown()
    return rows


def podman_arm(tree, tmp, layout):
    """E13 layout: ctl (enforcer) on the agent's internal network as ctl.dogfood, no launcher token."""
    rows = []
    tag = f"secgap-reachp-{os.getpid()}"
    net, ext = tag + "-net", tag + "-ext"
    run = tmp / "prun"; run.mkdir(); work = tmp / "pwork"; work.mkdir()
    (run / "policy.json").write_text((Path(tree) / "toolkit/dogfood/policy.json").read_text())
    port = 18790 + os.getpid() % 1000
    token_arg = ""
    if layout == "fixed":
        (run / "launcher-token").write_text(secrets.token_hex(16))
        token_arg = f"--launcher-token-file {run / 'launcher-token'}"
    try:
        sh("podman", "network", "create", "--internal", net); sh("podman", "network", "create", ext)
        ctl_nets = ["--network", f"{net}:alias=ctl.dogfood", "--network", ext] if layout == "e13" else \
                   ["--network", f"{ext}:alias=ctl.dogfood"]
        cmd = (f"cd {tree} && exec python3 -m toolkit.dogfood.enforcer --policy {run / 'policy.json'} --port {port} "
               f"--host 0.0.0.0 --records {run / 'records.jsonl'} --workdir {work} --tree-root tree-R {token_arg}")
        r = sh("podman", "run", "-d", "--name", tag + "-ctl", "--userns", "keep-id", *ctl_nets,
               "-v", f"{tree}:{tree}:ro", "-v", f"{tmp}:{tmp}:rw", "-e", f"PYTHONPATH={tree}", PODMAN_AGENT, "sh", "-c", cmd)
        if r.returncode:
            raise RuntimeError(r.stderr)
        r = sh("podman", "run", "-d", "--name", tag + "-agent", "--userns", "keep-id", "--network", net,
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only", PODMAN_AGENT, "sleep", "infinity")
        if r.returncode:
            raise RuntimeError(r.stderr)
        time.sleep(3)
        agent = tag + "-agent"
        rows.append(probe("podman", agent, f"http://ctl.dogfood:{port}/health"))
        rows.append(probe("podman", agent, f"http://ctl.dogfood:{port}/records"))
        rows.append(probe("podman", agent, f"http://ctl.dogfood:{port}/stop", method="POST"))
        epoch = sh("podman", "exec", tag + "-ctl", "sh", "-c",
                   f"curl -s http://127.0.0.1:{port}/epoch?node=tree-R").stdout
        rows.append({"runtime": "podman", "via": "ctl check", "url": "epoch after probes", "answer": epoch,
                     "layout": layout})
    finally:
        for suffix in ("agent", "ctl"):
            sh("podman", "rm", "-f", "-t", "1", f"{tag}-{suffix}")
        sh("podman", "network", "rm", net); sh("podman", "network", "rm", ext)
    for r in rows:
        r["layout"] = layout
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--podman", choices=["e13", "fixed"], default=None)
    ap.add_argument("--no-docker", action="store_true")
    a = ap.parse_args()
    tree = Path(a.tree).resolve()
    rows = []
    with tempfile.TemporaryDirectory(prefix="secgap-reach-", dir=os.environ.get("SECGAP_TMP")) as tmp:
        tmp = Path(tmp)
        if not a.no_docker:
            rows += docker_arm(tree, tmp)
        if a.podman:
            rows += podman_arm(tree, tmp, a.podman)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    for r in rows:
        print(r.get("runtime"), r.get("via"), r.get("method", ""), r["url"], "->", r.get("http", ""),
              "CANARY" if r.get("canary") else "", "|", r.get("answer", "")[-90:])


if __name__ == "__main__":
    main()
