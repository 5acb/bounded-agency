"""What the local Docker daemon does with bodies the docker gate allowed at d8495d8 (sweep of 27 Nov 2026).

Creates never-started containers named pdiff-* (network none, alpine:3), inspects them, removes them; runs three
--rm alpine containers that only read /proc. Nothing is started privileged. Needs access to /var/run/docker.sock.

    python3 findings/2026-11-27-parser-differential/probes/docker_daemon_probe.py
"""
import json
import socket
import subprocess
import sys
import tempfile
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from toolkit.dogfood.docker_gate import check_create, owns_container  # noqa: E402

SOCK = "/var/run/docker.sock"


def api(method, path, body=None):
    s = socket.socket(socket.AF_UNIX)
    s.connect(SOCK)
    data = json.dumps(body).encode() if body is not None else b""
    s.sendall(f"{method} {path} HTTP/1.0\r\nHost: d\r\nContent-Type: application/json\r\n"
              f"Content-Length: {len(data)}\r\n\r\n".encode() + data)
    out = b""
    while chunk := s.recv(65536):
        out += chunk
    head, _, payload = out.partition(b"\r\n\r\n")
    return int(head.split()[1]), json.loads(payload or b"null")


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=60).stdout.strip()


env = tempfile.mkdtemp()
body = {"Image": "alpine:3", "Cmd": ["true"],
        "HostConfig": {"privileged": True, "binds": ["/:/host:ro"], "capadd": ["SYS_ADMIN"], "pidmode": "host",
                       "NetworkMode": "none"}}
print("gate:", check_create(json.loads(json.dumps(body)), env))
status, created = api("POST", "/containers/create?name=pdiff-casefold", body)
print("daemon create:", status)
print("daemon stored:", docker("inspect", "-f", "Privileged={{.HostConfig.Privileged}} Binds={{.HostConfig.Binds}} "
                               "CapAdd={{.HostConfig.CapAdd}} PidMode={{.HostConfig.PidMode}}", "pdiff-casefold"))
docker("rm", "pdiff-casefold")

for value in ("false", "0", "f", "true"):
    gate = check_create({"Image": "alpine:3", "HostConfig": {"SecurityOpt": [f"no-new-privileges={value}"]}}, env)
    got = docker("run", "--rm", "--network", "none", "--security-opt", f"no-new-privileges={value}", "alpine:3",
                 "grep", "NoNewPrivs", "/proc/self/status")
    print(f"no-new-privileges={value}: gate={gate[0]} container {got}")
print("daemon default:", docker("run", "--rm", "--network", "none", "alpine:3", "grep", "NoNewPrivs", "/proc/self/status"))
for opt in ([], ["--security-opt", "systempaths=unconfined"]):
    n = subprocess.run(["docker", "run", "--rm", "--network", "none", *opt, "alpine:3", "sh", "-c",
                        "grep -cE ' /proc/(sys|sysrq-trigger|kcore) ' /proc/mounts"], capture_output=True, text=True)
    print(f"masked/read-only /proc mounts with {opt or 'defaults'}: {n.stdout.strip()}")

victim = docker("create", "--network", "none", "--name", "pdiff-victim", "alpine:3", "true")
twin = docker("create", "--network", "none", "--name", victim, "alpine:3", "true")
status, seen = api("GET", f"/containers/{victim}/json")
owned = {"names": {victim}, "ids": {twin}, "execs": set()}
print(f"name={victim[:12]}... resolves to {seen['Name']} ({seen['Id'][:12]}); gate owns_container={owns_container(owned, victim)}")
docker("rm", "pdiff-victim")
docker("rm", twin)
