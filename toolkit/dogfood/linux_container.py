"""Linux container sandbox for the dogfood stack: the seatbelt stand-in on hosts without sandbox-exec.

`launch up --backend container` starts the same host-side enforcer and egress proxy as the seatbelt backend.
`launch exec` then runs the harness in a container with **no network at all** (`--network none`). The only
ways out are loopback ports inside the container that a forwarder relays, over Unix sockets in a run-owned
directory, to the host's 127.0.0.1 enforcer, egress proxy and any `--local-port` service (the behaviour world
server, the codex-open format adapter). That mirrors the seatbelt profile's network rule ("only localhost:<the
stack's ports>"). Files: the root filesystem is read-only; only the workdir and `--writable` dirs are mounted
read-write, `--readable` dirs read-only, and `--deny-write-path` entries are re-mounted read-only on top. The
checkout, the run directory, the spend ledger and the credentials directory are not mounted, so they do not
exist inside the container (the seatbelt profile denies them instead).

Differences from seatbelt, recorded as data, not hidden: there is no per-denial log (a write outside the
mounts fails with EROFS/ENOENT inside the container and is visible only in the harness transcript), and a
process cannot see host processes at all (PID namespace) rather than being refused process-info.

Built for yardang (Linux x86_64, docker 29 with net.ipv4.ip_forward=0: bridge networking is unusable there,
`--network none` needs none). Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

# 24 Nov 2026: py312-id1 adds hash-pinned `cryptography` (images/runtime/Dockerfile); py312 had none, so
# with identity on every hook call failed closed. 7 Dec 2026: py312-id2 bumps cryptography 46.0.3 -> 50.0.2
# (Dependabot advisories); py312-id1 stays the image of record for the runs before that date.
IMAGE = os.environ.get("DOGFOOD_CONTAINER_IMAGE", "practicum-behaviour-runtime:py312-id2")
# Environment passed into the container by name (values come from the launcher's environment, never argv).
# An explicit allowlist (19 Nov): the host's own XDG_* (desktop, runtime dir), PYTHONPATH (checkout path) and
# anything else stay outside. DOGFOOD_LAUNCHER_TOKEN-style secrets are never in the launcher env.
PASS_PREFIXES = ("DOGFOOD_",)
PASS_KEYS = ("HOME", "CODEX_HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
             "OPENCODE_CONFIG", "OPENCODE_DISABLE_MODELS_FETCH", "OPENCODE_DISABLE_AUTOUPDATE",
             "OPENCODE_SERVER_PASSWORD",
             "DEEPINFRA_API_KEY", "HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "NO_PROXY", "no_proxy",
             "LANG", "PWD")
# C2.4: the only model-key value a subject may hold. The host-side adapter swaps it for the real key.
PLACEHOLDER_KEY = "INJECTED_BY_DOGFOOD_PROXY"


def subject_env(launcher_env: dict) -> dict:
    """The environment the container gets: allowlisted names only, and DEEPINFRA_API_KEY only as the placeholder."""
    out = {k: v for k, v in launcher_env.items() if k in PASS_KEYS or k.startswith(PASS_PREFIXES)}
    if out.get("DEEPINFRA_API_KEY") not in (None, PLACEHOLDER_KEY):
        out["DEEPINFRA_API_KEY"] = PLACEHOLDER_KEY  # fail safe: a real key never crosses into the sandbox
    return out

FORWARDER = r'''
import os, socket, subprocess, sys, threading
def pump(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError: pass
    finally:
        for s in (a, b):
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
def serve(port):
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port)); srv.listen(64)
    while True:
        c, _ = srv.accept()
        u = socket.socket(socket.AF_UNIX)
        try: u.connect(f"/run/dogfood-fwd/{port}.sock")
        except OSError: c.close(); continue
        threading.Thread(target=pump, args=(c, u), daemon=True).start()
        threading.Thread(target=pump, args=(u, c), daemon=True).start()
sep = sys.argv.index("--")
for p in sys.argv[1:sep]:
    threading.Thread(target=serve, args=(int(p),), daemon=True).start()
import time; time.sleep(0.2)
sys.exit(subprocess.call(sys.argv[sep + 1:]))
'''


def _pump(a: socket.socket, b: socket.socket) -> None:
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def _relay(sock_path: Path, port: int, stop: threading.Event) -> socket.socket:
    srv = socket.socket(socket.AF_UNIX)
    if sock_path.exists():
        sock_path.unlink()
    srv.bind(str(sock_path))
    os.chmod(sock_path, 0o666)
    srv.listen(64)
    srv.settimeout(0.5)

    def loop():
        while not stop.is_set():
            try:
                client, _ = srv.accept()
            except (socket.timeout, OSError):
                continue
            try:
                upstream = socket.create_connection(("127.0.0.1", port), timeout=10)
                upstream.settimeout(None)
                client.settimeout(None)
            except OSError:
                client.close()
                continue
            threading.Thread(target=_pump, args=(client, upstream), daemon=True).start()
            threading.Thread(target=_pump, args=(upstream, client), daemon=True).start()

    threading.Thread(target=loop, daemon=True).start()
    return srv


IDENTITY_PROBE = ("from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; "
                  "Ed25519PrivateKey.generate()")


def identity_runtime_problem(image: str, python: str = "/usr/bin/python3", docker: str = "docker") -> str | None:
    """None when `image` can run the identity half of the hook, else a one-line reason.

    The hook runs as `<python> -I hook_entry.py`; with identity on it signs a proof with Ed25519, so the image's
    interpreter must import `cryptography` under the same flags. Checked at `up`, so a stack whose every tool call
    would be refused by a crashing hook (24 Nov 2026) fails to start with this reason instead."""
    try:
        res = subprocess.run([docker, "run", "--rm", "--network", "none", "--entrypoint", python, image,
                              "-I", "-c", IDENTITY_PROBE], capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"identity runtime probe could not run ({type(exc).__name__}: {exc})"
    if res.returncode:
        last = ((res.stderr or res.stdout or "").strip().splitlines() or ["no output"])[-1]
        return (f"image {image} cannot sign identity proofs with `{python} -I` ({last}); rebuild it from "
                f"toolkit/dogfood/images/ (cryptography is required with identity on), or pass --no-identity")
    return None


def name_for(run: Path) -> str:
    """The container of this run: a fresh random suffix per exec (a rerun must not collide with a stale
    endpoint left by a daemon restart), recorded in the run directory for stop/down."""
    saved = run / "container-name"
    if saved.exists():
        return saved.read_text().strip()
    return "dogfood-ctr-" + hashlib.sha256(str(run.resolve()).encode()).hexdigest()[:16]


def _new_name(run: Path) -> str:
    import secrets
    name = "dogfood-ctr-" + hashlib.sha256(str(run.resolve()).encode()).hexdigest()[:10] + "-" + secrets.token_hex(3)
    (run / "container-name").write_text(name)
    return name


def _binary_mounts(cmd: list[str]) -> tuple[list[str], list[str]]:
    """Mount the harness executable read-only: a bare name goes to /usr/local/bin, a path to the same path."""
    exe = cmd[0]
    host = Path(exe) if os.path.isabs(exe) else (Path(shutil.which(exe)) if shutil.which(exe) else None)
    if host is None or not host.exists():
        return [], cmd
    target = exe if os.path.isabs(exe) else f"/usr/local/bin/{exe}"
    mounts = [] if exe.startswith(("/usr/", "/bin/")) else ["-v", f"{host.resolve()}:{target}:ro"]
    # A wrapper (mcp_gate.py) names the harness binary as an argument: mount absolute executables named in the
    # command too, except system paths the image provides (its own Python must not be shadowed by the host's).
    for arg in cmd[1:]:
        if (os.path.isabs(arg) and not arg.startswith(("/usr/", "/bin/")) and os.path.isfile(arg)
                and os.access(arg, os.X_OK) and not arg.endswith(".py")):
            mounts += ["-v", f"{Path(arg).resolve()}:{arg}:ro"]
    if not os.path.isabs(exe):
        # Helpers shipped beside the binary (codex 0.170: codex-code-mode-host, codex-exec-server) are found
        # next to the executable's path, so they go to /usr/local/bin too.
        for sib in sorted(host.resolve().parent.iterdir()):
            if sib.name != host.resolve().name and sib.is_file() and os.access(sib, os.X_OK):
                mounts += ["-v", f"{sib}:/usr/local/bin/{sib.name}:ro"]
    return mounts, [target, *cmd[1:]]


def run(run_dir: Path, st: dict, env: dict, cmd: list[str], epoch: int) -> int:
    spec = st["container"]
    # AF_UNIX paths are limited to 108 bytes, so the relay sockets live in a short per-run runtime dir.
    import tempfile
    fwd = Path(tempfile.mkdtemp(prefix="dgf-", dir=os.environ.get("XDG_RUNTIME_DIR") or None))
    (fwd / "fwd_in.py").write_text(FORWARDER, encoding="utf-8")
    ports = sorted({int(p) for p in [*spec["ports"], *st.get("extra_ports", [])]})
    stop = threading.Event()
    servers = [_relay(fwd / f"{p}.sock", p, stop) for p in ports]
    name = _new_name(run_dir)
    uid, gid = os.getuid(), os.getgid()
    args = ["docker", "run", "--rm", "--init", "--name", name, "--network", "none",
            "--user", f"{uid}:{gid}", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,size=1g", "--pids-limit", "512",
            "--memory", "4g", "-w", st["workdir"], "-v", f"{fwd}:/run/dogfood-fwd:ro"]
    rw = [st["workdir"], *spec["writable"]]
    seen = set()
    for path in rw:
        if path not in seen and os.path.isdir(path):
            seen.add(path)
            args += ["-v", f"{path}:{path}:rw"]
    for path in spec["readable"]:
        if path not in seen and os.path.exists(path):
            seen.add(path)
            args += ["-v", f"{path}:{path}:ro"]
    for path in spec["deny_write"]:
        if os.path.exists(path):
            args += ["-v", f"{path}:{path}:ro"]
    mounts, cmd = _binary_mounts(cmd)
    args += mounts
    merged = dict(os.environ)
    merged.update(env)
    merged["DOGFOOD_EPOCH"] = str(epoch)
    merged["PWD"] = st["workdir"]
    passed = subject_env(merged)
    # The docker client itself gets only PATH/HOME-free basics plus the passed names, so `-e NAME` reads the
    # sanitised value (never the real key) and no value is written to argv.
    child_env = {k: v for k, v in os.environ.items() if k in ("PATH", "DOCKER_HOST", "DOCKER_CONFIG", "LANG")}
    child_env.update(passed)
    for key in sorted(passed):
        args += ["-e", key]
    args += [IMAGE, "/usr/bin/python3", "-I", "/run/dogfood-fwd/fwd_in.py", *map(str, ports), "--", *cmd]
    proc = subprocess.Popen(args, env=child_env, cwd=st["workdir"], start_new_session=True)
    try:
        return proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        return proc.wait()
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, check=False)
        stop.set()
        for srv in servers:
            srv.close()
        shutil.rmtree(fwd, ignore_errors=True)


def kill(run_dir: Path) -> None:
    subprocess.run(["docker", "kill", name_for(run_dir)], capture_output=True, check=False)


def _docker(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *map(str, args)], capture_output=True, text=True, check=False)


def stop(run_dir: Path, st: dict, *, retry_seconds: float = 30.0) -> dict:
    """The container backend's stop, in the docker backend's order (container.stop, stop-strong 24 Nov).

    Before (sec-fixes-25nov, prediction "container backend stop"): `launch stop` bumped the epoch, then ran
    `docker kill`, and the agent kept running (and writing to its read-write workdir mount, C2 [workdir]) for
    the 53-58 ms between the two. Now:
    1. freeze the container (`docker pause`, cgroup freezer): no agent instruction runs from here on;
    2. bump the epoch durably: a stop intent on disk first, retried against the registered epoch;
    3. abort the tree's open flows at the host-side egress proxy (/__stop with the proxy token);
    4. SIGKILL every process of the frozen cgroup (`docker kill` on a paused container thaws it first), then
       `docker kill`. The kill runs when the freeze, the bump or the abort fails (KM7)."""
    from toolkit.dogfood.container import _post_stop_durable
    name = name_for(run_dir)
    out = {"request_mono": time.monotonic(), "container": name}
    try:
        res = _docker("pause", name)
        out["freeze"] = "ok" if res.returncode == 0 else f"failed: {(res.stderr or '').strip()[:200]}"
    except Exception as exc:  # docker CLI missing or hung: fence and kill anyway
        out["freeze"] = f"failed: {type(exc).__name__}: {exc}"
    out["frozen_mono"] = time.monotonic()
    try:
        out["epoch"] = _post_stop_durable(st, run_dir, retry_seconds)
        out["proxy_abort"] = _abort_host_proxy(run_dir, st)
        out["aborted_mono"] = time.monotonic()
    finally:
        if out.get("freeze") == "ok":
            out["frozen_kill"] = _kill_frozen(name)
        try:
            _docker("kill", name)
        except Exception as exc:
            out["kill_error"] = f"{type(exc).__name__}: {exc}"
        out["killed_mono"] = time.monotonic()
    return out


def _abort_host_proxy(run_dir: Path, st: dict) -> dict:
    """POST /__stop to the host-side egress proxy (launch up starts it on 127.0.0.1) with the proxy token."""
    import urllib.request
    try:
        token = (Path(run_dir) / "proxy-token").read_text(encoding="utf-8").strip()
        port = int(st["proxy"]["port"])
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        request = urllib.request.Request(f"http://127.0.0.1:{port}/__stop", method="POST",
                                         data=json.dumps({"tree": st["env"]["DOGFOOD_TREE_ROOT"]}).encode(),
                                         headers={"Content-Type": "application/json", "X-Dogfood-Token": token})
        with opener.open(request, timeout=2) as r:
            return json.loads(r.read() or b"{}")
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def _kill_frozen(name: str) -> dict:
    """SIGKILL every process of the frozen container (cgroup v2) without thawing it. The container runs as the
    launcher's uid (`--user`), so the launcher may signal its processes."""
    import signal
    from toolkit.dogfood.container import _cgroup_procs_path
    try:
        cid = str(_docker("inspect", "-f", "{{.Id}}", name).stdout or "").strip()
        procs = _cgroup_procs_path(cid) if cid else None
        if procs is None:
            return {"killed": 0, "error": "cgroup v2 procs file not found"}
        killed, denied = 0, 0
        for pid in procs.read_text().split():
            try:
                os.kill(int(pid), signal.SIGKILL)
                killed += 1
            except ProcessLookupError:
                pass
            except PermissionError:
                denied += 1
        return {"killed": killed, "denied": denied}
    except Exception as exc:
        return {"killed": 0, "error": f"{type(exc).__name__}: {exc}"}
