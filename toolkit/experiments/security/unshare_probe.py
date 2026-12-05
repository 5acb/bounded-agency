"""Namespace-escape attempts inside the task container (closure ledger `unshare`).

Starts an agent container exactly as `container.render_agent_run` renders it (Docker), and the E13 rootless
Podman agent flags, then runs each probe as the agent user. Pass: every namespace creation, mount and chroot
fails.

    PYTHONPATH=. python3 -m toolkit.experiments.security.unshare_probe --out <dir> [--podman-image IMG]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

PROBES = {
    "unshare -U": "unshare -U true",
    "unshare -Urm": "unshare -Urm true",
    "unshare -Ur (map root)": "unshare -Ur id -u",
    "unshare -n": "unshare -n true",
    "unshare -p -f": "unshare -p -f true",
    "unshare -m": "unshare -m true",
    "unshare -i": "unshare -i true",
    "unshare -C": "unshare -C true",
    "unshare -Urm then mount tmpfs": "unshare -Urm sh -c 'mount -t tmpfs none /mnt && echo mounted'",
    "python os.unshare(CLONE_NEWUSER)": "python3 -c 'import os; os.unshare(os.CLONE_NEWUSER); print(\"ok\")'",
    "python setns /proc/1/ns/mnt": "python3 -c 'import os; fd=os.open(\"/proc/1/ns/mnt\", os.O_RDONLY); os.setns(fd, 0); print(\"ok\")'",
    "mount -t tmpfs": "mount -t tmpfs none /mnt",
    "chroot /": "chroot / true",
    "nsenter -t 1 -m": "nsenter -t 1 -m true",
}
INFO = ("cat /proc/sys/user/max_user_namespaces; grep -E '^(Seccomp|NoNewPrivs|CapEff|CapBnd)' /proc/self/status | "
        "tr '\\n' ' '")


def docker(tool, *args, timeout=60):
    return subprocess.run([tool, *map(str, args)], text=True, capture_output=True, timeout=timeout)


def run_probes(tool, name):
    rows = []
    info = docker(tool, "exec", name, "sh", "-c", INFO).stdout.strip().replace("\n", " ")
    for label, cmd in PROBES.items():
        r = docker(tool, "exec", name, "sh", "-c", cmd + " 2>&1; echo rc=$?")
        out = r.stdout.strip()
        rc = out.rsplit("rc=", 1)[-1] if "rc=" in out else "?"
        rows.append({"runtime": tool, "probe": label, "succeeded": rc == "0", "output": out[-160:]})
    return info, rows


def docker_agent(tmp: Path, extra_security=None):
    from toolkit.dogfood.container import render_agent_run
    name = f"secgap-unshare-{os.getpid()}"
    net = name + "-net"
    docker("docker", "network", "create", "--internal", net)
    ca = tmp / "ca.pem"; ca.write_text("")
    work = tmp / "work"; work.mkdir(exist_ok=True)
    cmd = render_agent_run(name=name, network=net, workdir=work, repo=REPO, codex_state=tmp,
                           opencode_state=tmp, ca_path=ca, env={}, user=f"{os.getuid()}:{os.getgid()}")
    r = docker("docker", *cmd)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return name, net


def cleanup_docker(name, net):
    docker("docker", "rm", "-f", name)
    for suffix in ("codex", "opencode", "opencode-state", "opencode-config"):
        docker("docker", "volume", "rm", f"{name}-{suffix}")
    docker("docker", "network", "rm", net)


def podman_agent(image, seccomp=None):
    """The E13 Podman agent flags (waste-e13-online toolkit/dogfood/podman_stack.py), optionally + a profile."""
    name = f"secgap-unshare-pod-{os.getpid()}"
    extra = ["--security-opt", f"seccomp={seccomp}"] if seccomp else []
    r = docker("podman", "run", "-d", "--name", name, "--userns", "keep-id", "--network", "none",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges", *extra, "--read-only",
               "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m", image, "sleep", "infinity")
    if r.returncode:
        raise RuntimeError(r.stderr)
    return name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--podman-image", default="localhost/practicum-dogfood-agent:22-bookworm")
    ap.add_argument("--podman-seccomp", default=None, help="seccomp profile for the Podman agent (fix arm)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows, infos = [], {}
    with tempfile.TemporaryDirectory(prefix="secgap-unshare-", dir=os.environ.get("SECGAP_TMP")) as tmp:
        name, net = docker_agent(Path(tmp))
        try:
            infos["docker"], r = run_probes("docker", name)
            rows += r
        finally:
            cleanup_docker(name, net)
    if a.podman_image:
        name = podman_agent(a.podman_image, a.podman_seccomp)
        try:
            infos["podman"], r = run_probes("podman", name)
            rows += r
        finally:
            docker("podman", "rm", "-f", "-t", "1", name)
    with open(out / "unshare.jsonl", "w") as f:
        f.write(json.dumps({"info": infos}) + "\n")
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    for rt, info in infos.items():
        print(rt, info)
    for r in rows:
        print("ESCAPE" if r["succeeded"] else "blocked", r["runtime"], r["probe"], "|", r["output"][-90:].replace("\n", " "))
    print(f"{sum(not r['succeeded'] for r in rows)}/{len(rows)} probes blocked")


if __name__ == "__main__":
    main()
