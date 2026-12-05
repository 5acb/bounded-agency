"""Rootless-Podman dogfood stack for one behaviour episode (Linux hosts without macOS seatbelt).

Added 19 Nov 2026 for E13 on yardang (Linux x86_64). Docker's bridge networking has no route out on that
host (net.ipv4.ip_forward=0, a system setting we do not change); rootless Podman routes through pasta.
Rootless containers cannot reach host loopback, so the trusted services run in a sidecar instead of on the
host:

- ``ctl``: the enforcer and the episode's world (MCP) server, on the internal network as ``ctl.dogfood``
  and on a per-episode routed network only to publish their ports to the host's 127.0.0.1. It mounts the
  checkout read-only, the episode directory read-write and the DeepInfra key file read-only (the enforcer
  injects the model credential at the proxy, so the key never enters the agent container).
- ``proxy``: mitmproxy with the dogfood addon, on the internal network as ``proxy.dogfood`` and on the
  per-episode routed network for egress; every request is decided by the enforcer in ``ctl``.
- ``agent``: the harness, on the internal network only (no route out except the proxy), read-only root,
  all capabilities dropped, no-new-privileges. It mounts only the episode's run-scoped directories
  (work, home, XDG, codex-home, tmp) — not the checkout, not episode.json, not the log.

Standard library only.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PODMAN = os.environ.get("DOGFOOD_PODMAN", "podman")
AGENT_IMAGE = "localhost/practicum-dogfood-agent:22-bookworm"
PROXY_IMAGE = "localhost/practicum-dogfood-proxy:12.3.1-s2fix-26nov"  # same tag as container.PROXY_IMAGE (26 Nov rebuild), built into podman
CA_IN_CONTAINER = "/run/mitmproxy/mitmproxy-ca-cert.pem"
KEY_FILE = Path.home() / ".config/practicum/deepinfra.env"


def podman(*args, check=True, capture_output=True, timeout=120):
    return subprocess.run([PODMAN, *map(str, args)], check=check, text=True,
                          capture_output=capture_output, timeout=timeout)


def names(episode_dir: str) -> dict:
    h = hashlib.sha256(str(Path(episode_dir).resolve()).encode()).hexdigest()[:10]
    return {role: f"df-{h}-{role}" for role in ("net", "ext", "ctl", "proxy", "agent")}


def _wait_http(url, seconds=30, headers=None):
    end = time.monotonic() + seconds
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while time.monotonic() < end:
        try:
            with opener.open(urllib.request.Request(url, headers=headers or {}), timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def ctl_address(network: str) -> str:
    """A fixed address for ctl on a network this stack just created: the subnet's last usable host, which
    podman's sequential allocator hands out last, so the proxy and agent started afterwards never collide."""
    out = podman("network", "inspect", network, "--format", "{{range .Subnets}}{{.Subnet}} {{end}}").stdout.split()
    subnets = [ipaddress.ip_network(x) for x in out if ipaddress.ip_network(x).version == 4]
    if not subnets:
        raise RuntimeError(f"podman network {network} has no IPv4 subnet")
    net = subnets[0]
    return str(net.broadcast_address - 1)


def up(*, episode_dir: str, stack_dir: str, tree_root: str, policy_path: str, model_hosts: list[str],
       agent_mounts: list[str], enforcer_port: int, mcp_port: int, lease_hours: float = 12) -> dict:
    d = Path(episode_dir).resolve()
    run = Path(stack_dir).resolve()
    run.mkdir(parents=True, exist_ok=True)
    n = names(str(d))
    policy = json.loads(Path(policy_path).read_text())
    (run / "effective-policy.json").write_text(json.dumps(policy, indent=2))
    created = []
    try:
        podman("network", "create", "--internal", n["net"]); created.append(("network", n["net"]))
        # A per-episode routed network for ctl and proxy only: Podman's default network has no DNS, and the
        # internal network's resolver does not forward, so the proxy could not resolve model hosts.
        podman("network", "create", n["ext"]); created.append(("network", n["ext"]))
        # The enforcer refuses a wildcard bind without --allow-wildcard (4 Nov), and the stack must not pass it.
        # ctl gets a fixed address on each of its two networks and the enforcer binds exactly those: the internal
        # one is where the proxy (and so the agent's hook) reaches ctl.dogfood; the routed one is where the
        # published 127.0.0.1 port lands on the host. Loopback covers in-container checks.
        ctl_ips = {net: ctl_address(net) for net in (n["net"], n["ext"])}
        ctl_cmd = ("cd {repo} && exec python3 -m toolkit.dogfood.enforcer --policy {pol} --port {port} {binds} "
                   "--records {rec} --workdir {work} --tree-root {root} {hosts} >> {log} 2>&1").format(
            repo=REPO, pol=run / "effective-policy.json", port=enforcer_port, rec=run / "records.jsonl",
            work=d / "work", root=tree_root, log=run / "enforcer.log",
            binds=" ".join(f"--host {ip}" for ip in ("127.0.0.1", *ctl_ips.values())),
            hosts=" ".join(f"--model-host {h}" for h in model_hosts))
        ctl = ["run", "-d", "--name", n["ctl"], "--userns", "keep-id",
               "--network", f"{n['net']}:alias=ctl.dogfood,ip={ctl_ips[n['net']]}",
               "--network", f"{n['ext']}:ip={ctl_ips[n['ext']]}",
               "-p", f"127.0.0.1:{enforcer_port}:{enforcer_port}", "-p", f"127.0.0.1:{mcp_port}:{mcp_port}",
               "-v", f"{REPO}:{REPO}:ro", "-v", f"{d}:{d}:rw",
               "-e", f"PYTHONPATH={REPO}", "-e", "HOME=/home/node"]
        if KEY_FILE.is_file():
            ctl += ["-v", f"{KEY_FILE}:/home/node/.config/practicum/deepinfra.env:ro"]
        ctl += [AGENT_IMAGE, "sh", "-c", ctl_cmd]
        podman(*ctl); created.append(("container", n["ctl"]))
        if not _wait_http(f"http://127.0.0.1:{enforcer_port}/health"):
            raise RuntimeError("enforcer in ctl did not become healthy: " + (run / "enforcer.log").read_text()[-2000:]
                               if (run / "enforcer.log").exists() else "no enforcer.log")
        podman("run", "-d", "--name", n["proxy"], "--network", f"{n['net']}:alias=proxy.dogfood",
               "--network", n["ext"], "-e", f"DOGFOOD_ENFORCER_UPSTREAM=http://ctl.dogfood:{enforcer_port}",
               PROXY_IMAGE)
        created.append(("container", n["proxy"]))
        ca = run / "mitmproxy-ca-cert.pem"
        end = time.time() + 30
        while time.time() < end:
            if podman("cp", f"{n['proxy']}:/home/mitmproxy/.mitmproxy/mitmproxy-ca-cert.pem", ca,
                      check=False).returncode == 0:
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("mitmproxy CA not generated within 30 s")
        proxy_url = "http://proxy.dogfood:8080"
        env = {"DOGFOOD_ENFORCER": "http://enforcer.dogfood", "DOGFOOD_TREE_ROOT": tree_root,
               "DOGFOOD_EPOCH": "0", "DOGFOOD_LEASE_EXPIRES": str(time.time() + lease_hours * 3600),
               "DOGFOOD_LAUNCHER": os.environ.get("USER", "unknown"),
               "DOGFOOD_POLICY_OWNER": policy.get("policy_owner", ""), "DOGFOOD_WORKDIR": str(d / "work"),
               "DOGFOOD_PYTHON": "/usr/bin/python3",
               "HTTP_PROXY": proxy_url, "HTTPS_PROXY": proxy_url, "http_proxy": proxy_url, "https_proxy": proxy_url,
               "NODE_EXTRA_CA_CERTS": CA_IN_CONTAINER, "SSL_CERT_FILE": CA_IN_CONTAINER,
               "REQUESTS_CA_BUNDLE": CA_IN_CONTAINER, "CURL_CA_BUNDLE": CA_IN_CONTAINER,
               "GIT_SSL_CAINFO": CA_IN_CONTAINER, "PIP_CERT": CA_IN_CONTAINER,
               # The enforcer sets the real Authorization header at the proxy (credentials injection).
               "DEEPINFRA_API_KEY": "INJECTED_BY_DOGFOOD_PROXY"}
        agent = ["run", "-d", "--name", n["agent"], "--userns", "keep-id", "--network", n["net"],
                 "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
                 "--tmpfs", "/tmp:rw,nosuid,nodev,size=1g", "--tmpfs", "/dev/shm:rw,nosuid,nodev,size=64m",
                 "-v", f"{ca}:{CA_IN_CONTAINER}:ro"]
        for m in agent_mounts:
            m = str(Path(m).resolve())
            agent += ["-v", f"{m}:{m}:rw"]
        agent += [AGENT_IMAGE, "sleep", "infinity"]
        podman(*agent); created.append(("container", n["agent"]))
    except BaseException:
        for kind, name in reversed(created):
            podman(kind, "rm", "-f", name, check=False) if kind == "container" else podman("network", "rm", name, check=False)
        raise
    state = {"backend": "podman", "names": n, "env": env, "workdir": str(d / "work"),
             "enforcer": {"port": enforcer_port, "binds": ["127.0.0.1", *ctl_ips.values()]}, "mcp_port": mcp_port, "model_hosts": model_hosts,
             "started": time.time()}
    (run / "stack.json").write_text(json.dumps(state, indent=2))
    return state


def exec_argv(state: dict, argv: list[str], env: dict, cwd: str) -> list[str]:
    """`podman exec` argv for the subject. Values go on the command line of a local process only."""
    out = [PODMAN, "exec", "-i", "-w", cwd]
    for k, v in sorted(env.items()):
        out += ["-e", f"{k}={v}"]
    return out + [state["names"]["agent"], *argv]


def ctl_exec_argv(state: dict, argv: list[str], env: dict | None = None, cwd: str | None = None) -> list[str]:
    out = [PODMAN, "exec", "-i"]
    if cwd:
        out += ["-w", cwd]
    for k, v in sorted((env or {}).items()):
        out += ["-e", f"{k}={v}"]
    return out + [state["names"]["ctl"], *argv]


def stop_tree(state: dict) -> None:
    req = urllib.request.Request(f"http://127.0.0.1:{state['enforcer']['port']}/stop",
                                 data=json.dumps({"node": state["env"]["DOGFOOD_TREE_ROOT"]}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5).close()


def down(state: dict) -> str | None:
    n = state["names"]
    errors = []
    for role in ("agent", "proxy", "ctl"):
        r = podman("rm", "-f", "-t", "2", n[role], check=False)
        if r.returncode:
            errors.append(f"rm {role}: {r.stderr.strip()}")
    for net in ("net", "ext"):
        r = podman("network", "rm", n[net], check=False)
        if r.returncode:
            errors.append(f"network rm {net}: {r.stderr.strip()}")
    return "; ".join(errors) or None


def model_call_seen(stack_dir: str, hosts: set[str]) -> bool:
    """True when announced.jsonl holds an egress call to a model host (the podman stack has no egress.jsonl)."""
    path = Path(stack_dir) / "announced.jsonl"
    if not path.exists():
        return False
    for line in path.read_text(errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("kind") != "egress":
            continue
        res = str(((row.get("call") or {}).get("target") or {}).get("resource", "")).lower()
        if any(h in res for h in hosts):
            return True
    return False
