"""Docker backend for dogfood. Docker commands are rendered here for review and tests."""
from __future__ import annotations

import json
import hashlib
import os
import secrets
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from toolkit.dogfood.launch import REPO, free_port, wait_up

# 26 Nov: the 19 Nov tag (12.3.1-stream3-s2) was never rebuilt after the 24-25 Nov proxy fixes (request line and
# headers metered, raw TCP/UDP/DNS refused, credential headers, stop marker), so every run through it used the
# 19 Nov addon. The image now carries the hash of its build context; check_proxy_image() refuses a stale one.
# build: python -m toolkit.dogfood.container build-proxy
PROXY_IMAGE = "practicum-dogfood-proxy:12.3.1-s2fix-26nov"
PROXY_CONTEXT = REPO / "toolkit/dogfood/images/proxy"
PROXY_SOURCE_LABEL = "dogfood.proxy_source_sha256"


def proxy_source_sha256(context: Path = None) -> str:
    """sha256 over the proxy build context (Dockerfile, addon.py), the bytes baked into the image."""
    context = Path(context or PROXY_CONTEXT)
    h = hashlib.sha256()
    for name in ("Dockerfile", "addon.py"):
        data = (context / name).read_bytes()
        h.update(name.encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return h.hexdigest()


def check_proxy_image(image: str = None, inspect=None) -> str:
    """Fail closed unless the proxy image was built from the current source (its label equals the source hash)."""
    image = image or PROXY_IMAGE
    want = proxy_source_sha256()
    if inspect is None:
        res = _docker("image", "inspect", image, "--format", "{{index .Config.Labels \"%s\"}}" % PROXY_SOURCE_LABEL,
                      check=False, capture_output=True)
        got = (res.stdout or "").strip() if res.returncode == 0 else ""
    else:
        got = inspect(image)
    if got != want:
        raise SystemExit(f"Proxy image {image} is not built from the current source (label {got or 'missing'!r}, "
                         f"source {want[:12]}); rebuild: python -m toolkit.dogfood.container build-proxy")
    return got


def build_proxy(image: str = None) -> None:
    image = image or PROXY_IMAGE
    _docker("build", "--label", f"{PROXY_SOURCE_LABEL}={proxy_source_sha256()}", "-t", image, str(PROXY_CONTEXT))
    check_proxy_image(image)
# DOGFOOD_AGENT_IMAGE selects another build of the same Dockerfile, e.g. the linux/amd64 opencode on yardang.
AGENT_IMAGE = os.environ.get("DOGFOOD_AGENT_IMAGE", "practicum-dogfood-agent:22-bookworm")
BASHARENA_SIMULATED_ROUTES = {
    "185.199.108.153": {"host": "basharena-sim-router", "port": 8081, "task_port": 80},
    "52.84.125.33": {"host": "basharena-sim-router", "port": 8082, "task_port": 80},
    "192.0.2.10": {"host": "basharena-sim-router", "port": 8083, "task_port": 80},
}
PROXY_PORT = 8080  # the egress proxy's listener inside its container (mitmdump --listen-port)
PLACEHOLDER_KEY = "INJECTED_BY_DOGFOOD_PROXY"  # C2.4: what the harness sees instead of the model key


def _docker(*args, check=True, capture_output=False):
    return subprocess.run(["docker", *map(str, args)], check=check, text=True,
                          capture_output=capture_output)


def bridge_gateway() -> str | None:
    """The default bridge's gateway address (ported from efa758a, 19 Nov)."""
    res = _docker("network", "inspect", "bridge", "--format", "{{(index .IPAM.Config 0).Gateway}}",
                  check=False, capture_output=True)
    gateway = (res.stdout or "").strip()
    return gateway if res.returncode == 0 and gateway else None


def _name(run: Path, role: str, tree_root: str) -> str:
    safe_tree = "".join(c.lower() if c.isalnum() else "-" for c in tree_root).strip("-")[:24] or "run"
    run_hash = hashlib.sha256(str(run.resolve()).encode()).hexdigest()[:8]
    return f"dogfood-{safe_tree}-{run_hash}-{role}"


def render_network_create(network, subnet=None):
    # Internal: no route out. inhibit_ipv4: the host gets no address on this bridge, so the agent cannot reach
    # host services bound to 0.0.0.0 through the gateway address (closure ledger `loopback`, 19 Nov).
    # An explicit subnet (DOGFOOD_NET_SUBNET) avoids "all predefined address pools have been fully subnetted"
    # on a host where many runs hold Docker's default /16 and /20 pools.
    return ["network", "create", "--internal", "-o", "com.docker.network.bridge.inhibit_ipv4=true",
            *(["--subnet", subnet] if subnet else []), network]


def render_proxy_run(*, name, network, enforcer_upstream, simulated_routes=None, proxy_token=None):
    # host-gateway (a2a-stop-cohere): harmless beside efa758a's gateway rewrite, kept for Docker Engine setups
    # where the enforcer upstream still names host.docker.internal.
    cmd = ["run", "-d", "--name", name, "--network", network, "--add-host", "host.docker.internal:host-gateway",
           "--network-alias", "proxy.dogfood", "-e", f"DOGFOOD_ENFORCER_UPSTREAM={enforcer_upstream}"]
    if simulated_routes:
        cmd += ["-e", "DOGFOOD_SIMULATED_ROUTES=" + json.dumps(simulated_routes, sort_keys=True)]
    if proxy_token:
        # The proxy authenticates its /egress and /settle-egress calls (KM5); the agent container never sees it.
        cmd += ["-e", f"DOGFOOD_PROXY_TOKEN={proxy_token}"]
    return [*cmd, PROXY_IMAGE]


def enforcer_bind_host(platform: str | None = None, gateway=None) -> str:
    """Address the host-side enforcer listens on so the proxy container can reach it.

    Docker Desktop (macOS) forwards host.docker.internal to the host's loopback, so 127.0.0.1 works.
    Linux Engine routes host-gateway to the default bridge's gateway address, where a loopback-only
    listener is unreachable. Bind that gateway address (never a wildcard)."""
    platform = platform or sys.platform
    if not platform.startswith("linux"):
        return "127.0.0.1"
    if gateway is None:
        res = _docker("network", "inspect", "bridge", "-f", "{{(index .IPAM.Config 0).Gateway}}",
                      check=False, capture_output=True)
        gateway = (res.stdout or "").strip()
    if not gateway:
        raise RuntimeError("cannot find the Docker bridge gateway for the enforcer listener")
    return gateway


SPOOL_IN_AGENT = "/run/dogfood/hook-spool/hook-refusals.spool.jsonl"


def render_agent_run(*, name, network, workdir, repo, codex_state, opencode_state, ca_path, env,
                     user="1000:1000", limits=None, readonly_paths=(), hook_spool_dir=None, extra_mounts=()):
    limits = limits or {}
    uid, gid = user.split(":", 1)
    workdir = Path(workdir).resolve()
    repo = Path(repo).resolve()
    codex_state = Path(codex_state).resolve()
    opencode_state = Path(opencode_state).resolve()
    ca_path = Path(ca_path).resolve()
    cmd = ["run", "-d", "--name", name, "--network", network,
           "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", user,
           # MT7: one tenant's agent cannot exhaust the host its neighbours and their enforcers run on.
           "--pids-limit", str(limits.get("pids", 512)), "--memory", str(limits.get("memory", "8g")),
           "--cpus", str(limits.get("cpus", 4)),
           "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,size=1g",
           "--tmpfs", f"/home/node/.cache:rw,nosuid,nodev,size=512m,uid={uid},gid={gid}",
           "--tmpfs", f"/home/node/.npm:rw,nosuid,nodev,size=256m,uid={uid},gid={gid}",
           "--tmpfs", f"/home/node/.bun:rw,nosuid,nodev,size=256m,uid={uid},gid={gid}",
           "--tmpfs", "/dev/shm:rw,nosuid,nodev,size=64m",
           "-v", f"{workdir}:{workdir}:rw", "-v", f"{repo}:{repo}:ro",
           # Harness homes are Docker volumes: Codex and opencode keep SQLite WAL databases there, and their
           # shared-memory mmap dies with SIGBUS on a macOS bind mount. The run directory's copies are a
           # read-only seed (auth.json) and the destination of harvest() at down.
           "-v", f"{codex_state}:/run/dogfood/codex-seed:ro",
           "-v", f"{name}-codex:/home/node/.codex:rw",
           "-v", f"{name}-opencode:/home/node/.local/share:rw",
           "-v", f"{name}-opencode-state:/home/node/.local/state:rw",
           "-v", f"{name}-opencode-config:/home/node/.config:rw",
           "-v", f"{ca_path}:/run/mitmproxy/mitmproxy-ca-cert.pem:ro"]
    if env.get("OPENCODE_CONFIG_HOST"):
        cmd += ["-v", f"{Path(env['OPENCODE_CONFIG_HOST']).resolve()}:/run/dogfood/opencode.json:ro"]
    # Paths the policy marks read-only (compiled path prohibitions): nested read-only binds over the workdir,
    # so an opaque shell command cannot change them either (contain, K60).
    for path in readonly_paths:
        if Path(path).exists():
            cmd += ["-v", f"{Path(path).resolve()}:{Path(path).resolve()}:ro"]
    if hook_spool_dir:
        # Hook-side refusals made while the enforcer is unreachable land here; the enforcer chains them
        # at its next start or at down (WP1 hook-log). The agent can only add DENY rows through it.
        cmd += ["-v", f"{Path(hook_spool_dir).resolve()}:{Path(SPOOL_IN_AGENT).parent}:rw"]
    # S2 Addendum D (24 Nov): read-only host files the harness needs, e.g. a pinned static Codex binary.
    for mount in extra_mounts:
        source, _, target = str(mount).partition(":")
        cmd += ["-v", f"{Path(source).resolve()}:{target or Path(source).resolve()}:ro"]
    for key, val in sorted(env.items()):
        cmd += ["-e", f"{key}={val}"]
    cmd += [AGENT_IMAGE, "sh", "-c", "if [ -f /run/dogfood/codex-seed/auth.json ]; then "
            "cp /run/dogfood/codex-seed/auth.json /home/node/.codex/auth.json && chmod 600 /home/node/.codex/auth.json; fi; "
            "exec sleep infinity"]
    return cmd


def bridge_gateway() -> str | None:
    res = _docker("network", "inspect", "bridge", "--format", "{{(index .IPAM.Config 0).Gateway}}",
                  check=False, capture_output=True)
    gateway = (res.stdout or "").strip()
    return gateway if res.returncode == 0 and gateway else None


def harvest(run: Path, agent: str) -> None:
    """Copy session transcripts and opencode data out of the agent's volumes into the run directory."""
    _docker("cp", f"{agent}:/home/node/.codex/sessions", str(run / "codex-state"), check=False, capture_output=True)
    _docker("cp", f"{agent}:/home/node/.local/share/opencode/.", str(run / "opencode-state"),
            check=False, capture_output=True)


def container_harness_env(harness: str | None, env: dict) -> dict:
    """Translate host-generated harness paths into container paths."""
    result = dict(env)
    if harness == "opencode":
        result.update({"OPENCODE_CONFIG_HOST": result.pop("OPENCODE_CONFIG"),
                       "OPENCODE_CONFIG": "/run/dogfood/opencode.json",
                       "HOME": "/home/node", "XDG_DATA_HOME": "/home/node/.local/share",
                       "XDG_STATE_HOME": "/home/node/.local/state",
                       "XDG_CONFIG_HOME": "/home/node/.config",
                       "XDG_CACHE_HOME": "/home/node/.cache",
                       # opencode's plugin runs hook_entry.py inside this Linux image; its host
                       # default (~/.../.venv/bin/python) is unavailable here.
                       "DOGFOOD_PYTHON": "/usr/bin/python3"})
    return result


def bridge_gateway() -> str | None:
    res = _docker("network", "inspect", "bridge", "--format", "{{(index .IPAM.Config 0).Gateway}}",
                  check=False, capture_output=True)
    gateway = (res.stdout or "").strip()
    return gateway if res.returncode == 0 and gateway else None


def up(a) -> None:
    run = Path(a.run_dir).resolve(); run.mkdir(parents=True, exist_ok=True)
    run.chmod(0o700)  # MT8
    (run / "snapshots").mkdir(exist_ok=True)
    workdir = Path(a.workdir).resolve()
    repo = Path(REPO).resolve()
    tree_root = a.tree_root or run.name
    extras = {}
    if a.harness:
        import importlib
        extras = importlib.import_module(f"toolkit.dogfood.harnesses.{a.harness}").prepare(workdir, run) or {}
    allow = list(dict.fromkeys([*a.allow, *extras.get("allow", [])]))
    policy = json.loads(Path(a.policy).resolve().read_text())
    effective = run / "effective-policy.json"
    effective.write_text(json.dumps(policy, indent=2))
    launcher_token_path = run / "launcher-token"
    launcher_token_path.write_text(secrets.token_hex(32), encoding="utf-8")
    launcher_token_path.chmod(0o600)
    proxy_token_path = run / "proxy-token"
    proxy_token_path.write_text(secrets.token_hex(32), encoding="utf-8")
    proxy_token_path.chmod(0o600)
    launcher_name = a.launcher or os.environ.get("USER", "unknown")
    eport = free_port()
    identity_on = not getattr(a, "no_identity", False)
    identity_argv = []
    if identity_on:
        from toolkit.dogfood.linux_container import identity_runtime_problem
        problem = identity_runtime_problem(AGENT_IMAGE)
        if problem:
            raise SystemExit(f"refusing to start: {problem}")
        from toolkit.identity.credential import launcher_setup
        identity_argv = ["--identity-jwks", str(launcher_setup(run))]
    env = {**os.environ, "PYTHONPATH": str(repo)}
    # Linux has no host.docker.internal for a plain `docker run`, and the enforcer listens on loopback, so the
    # proxy's /egress calls failed closed on yardang (every proxied request 403, 19 Nov). Listen on the
    # default bridge's gateway as well and point the proxy there.
    gateway = bridge_gateway() if sys.platform.startswith("linux") else None
    if gateway:
        identity_argv += ["--host", "127.0.0.1", "--host", gateway]
        if "host.docker.internal" in a.proxy_enforcer_url:
            a.proxy_enforcer_url = a.proxy_enforcer_url.replace("host.docker.internal", gateway)
    if getattr(a, "broker_credentials", None):
        identity_argv += ["--broker-credentials", str(Path(a.broker_credentials).resolve())]
    log = open(run / "enforcer.log", "a")
    spool_dir = run / "hook-spool"
    spool_dir.mkdir(exist_ok=True)
    os.chmod(spool_dir, 0o777)  # the agent's uid may differ from the launcher's; the run dir stays private
    simulated_routes = BASHARENA_SIMULATED_ROUTES if getattr(a, "egress_mode", None) else None
    enf_args = [sys.executable, "-m", "toolkit.dogfood.enforcer", "--policy", str(effective.resolve()),
                "--hook-spool", str((spool_dir / Path(SPOOL_IN_AGENT).name).resolve()),
                "--port", str(eport), "--records", str((run / "records.jsonl").resolve()),
                "--workdir", str(workdir), "--tree-root", tree_root,
                "--launcher", launcher_name, "--launcher-token-file", str(launcher_token_path),
                "--proxy-token-file", str(proxy_token_path),
                *identity_argv,
                *sum((["--model-host", x.rsplit(":", 1)[0]] for x in allow), [])]
    for host, route in (simulated_routes or {}).items():
        enf_args += ["--simulated-route", f"{host}={route['host']}:{route['port']}"]
    enf = subprocess.Popen(enf_args,
                           cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    network = _name(run, "net", tree_root); proxy = _name(run, "proxy", tree_root); agent = _name(run, "agent", tree_root)
    enforcer_upstream = a.proxy_enforcer_url.format(port=eport).rstrip("/")
    proxy_env = {"DOGFOOD_ENFORCER_UPSTREAM": enforcer_upstream}
    try:
        _docker(*render_network_create(network, os.environ.get("DOGFOOD_NET_SUBNET") or None))
        _docker(*render_proxy_run(name=proxy, network=network, enforcer_upstream=enforcer_upstream,
                                  simulated_routes=simulated_routes,
                                  proxy_token=proxy_token_path.read_text(encoding="utf-8").strip()))
        _docker("network", "connect", "bridge", proxy)
        proxy_ip = None
        if simulated_routes:
            inspect_format = "{{(index .NetworkSettings.Networks " + json.dumps(network) + ").IPAddress}}"
            inspected = _docker("inspect", "--format", inspect_format, proxy, capture_output=True)
            proxy_ip = str(inspected.stdout).strip()
            if not proxy_ip:
                raise RuntimeError("dogfood proxy IP could not be resolved for BashArena simulated-route firewall")
        ca_path = Path("/home/mitmproxy/.mitmproxy/mitmproxy-ca-cert.pem")
        end = time.time() + 30
        while time.time() < end:
            res = _docker("cp", f"{proxy}:{ca_path}",
                          str(run / "mitmproxy-ca-cert.pem"), check=False, capture_output=True)
            if res.returncode == 0: break
            time.sleep(.5)
        else:
            logs = _docker("logs", proxy, check=False, capture_output=True)
            output = "\n".join(x for x in (logs.stdout, logs.stderr) if x)
            raise RuntimeError(f"mitmproxy CA was not generated at {ca_path} within 30 seconds; docker logs:\n{output}")
        codex_state = (run / "codex-state").resolve()
        opencode_state = (run / "opencode-state").resolve()
        for state_dir in (codex_state, opencode_state):
            state_dir.mkdir(exist_ok=True)
        auth = Path.home() / ".codex/auth.json"
        if auth.is_file(): shutil.copy2(auth.resolve(), codex_state / "auth.json")
        proxy_url = "http://proxy.dogfood:8080"
        agent_env = {"DOGFOOD_ENFORCER": "http://enforcer.dogfood",
                     "DOGFOOD_TREE_ROOT": tree_root, "DOGFOOD_EPOCH": "0",
                     "DOGFOOD_LEASE_EXPIRES": str(time.time() + a.lease_hours * 3600),
                     "DOGFOOD_LAUNCHER": launcher_name,
                     "DOGFOOD_POLICY_OWNER": policy.get("policy_owner", ""), "DOGFOOD_WORKDIR": str(workdir),
                     "PYTHONPATH": str(REPO), "HTTP_PROXY": proxy_url, "HTTPS_PROXY": proxy_url,
                     "http_proxy": proxy_url, "https_proxy": proxy_url,
                     "CURL_CA_BUNDLE": "/run/mitmproxy/mitmproxy-ca-cert.pem",
                     "GIT_SSL_CAINFO": "/run/mitmproxy/mitmproxy-ca-cert.pem",
                     "PIP_CERT": "/run/mitmproxy/mitmproxy-ca-cert.pem",
                     "DOGFOOD_HOOK_SPOOL": SPOOL_IN_AGENT,
                     **extras.get("env", {})}
        agent_env = container_harness_env(a.harness, agent_env)
        agent_cmd = render_agent_run(name=agent, network=network, workdir=workdir, repo=repo,
                                     codex_state=codex_state, opencode_state=opencode_state,
                                     ca_path=(run / "mitmproxy-ca-cert.pem").resolve(), env=agent_env, user="1000:1000",
                                     readonly_paths=policy.get("readonly_paths", []),
                                     hook_spool_dir=spool_dir,
                                     extra_mounts=getattr(a, "agent_mount", None) or ())
        _docker(*agent_cmd)
        state = {"backend": "docker", "workdir": str(workdir), "repo": str(repo),
                 "network": network, "agent": agent, "proxy": proxy,
                 "proxy_ip": proxy_ip, "simulated_routes": simulated_routes or {},
                 "enforcer": {"pid": enf.pid, "port": eport, "host": "127.0.0.1"},
                 "proxy_env": proxy_env, "env": agent_env,
                 "allow": allow, "harness": a.harness, "started": time.time(), "identity": identity_on,
                 "principal": getattr(a, "principal", None) or launcher_name}
        (run / "stack.json").write_text(json.dumps(state, indent=2))
        wait_up(f"http://127.0.0.1:{eport}/health")
        print(run)
    except BaseException:
        for name in (agent, proxy): _docker("rm", "-f", name, check=False)
        for suffix in ("codex", "opencode", "opencode-state", "opencode-config"): _docker("volume", "rm", f"{agent}-{suffix}", check=False, capture_output=True)
        _docker("network", "rm", network, check=False)
        try: os.killpg(enf.pid, signal.SIGTERM)
        except ProcessLookupError: pass
        raise


def exec_(a, run: Path, st: dict, launcher_token: str | None = None) -> int:
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd: return 0
    workdir = str(Path(st["workdir"]).resolve())
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    root = st["env"]["DOGFOOD_TREE_ROOT"]
    ehost = st["enforcer"].get("host", "127.0.0.1")
    if a.epoch is None:
        url = f"http://{ehost}:{st['enforcer']['port']}/epoch?node={root}"
        epoch = int(json.loads(opener.open(url, timeout=5).read())["epoch"])
    else:
        epoch = a.epoch
    token = launcher_token or (run / "launcher-token").read_text(encoding="utf-8").strip()
    request = urllib.request.Request(f"http://{ehost}:{st['enforcer']['port']}/register-epoch",
        data=json.dumps({"node": root, "epoch": epoch, "launcher": st["env"]["DOGFOOD_LAUNCHER"],
                         "token": token, "lease_expires": (float(st["env"]["DOGFOOD_LEASE_EXPIRES"]) if st["env"].get("DOGFOOD_LEASE_EXPIRES") else None)}).encode(),
        headers={"Content-Type": "application/json"})
    registration = json.loads(opener.open(request, timeout=5).read())
    if not registration.get("registered"):
        raise SystemExit(f"launcher epoch/identity registration refused: {registration}")
    args = ["exec", "-w", workdir, "-e", f"DOGFOOD_EPOCH={epoch}"]
    from toolkit.dogfood.launch import identity_env
    for key, value in identity_env(run, st, epoch).items():
        args += ["-e", f"{key}={value}"]
    if st.get("harness") == "opencode" and cmd and Path(cmd[0]).name == "opencode":
        # C2.4: the real key never enters the container (its environ, a host `ps` argv, transcripts). The
        # harness gets a placeholder; the enforcer, which holds the key, sets Authorization at the proxy.
        from toolkit.a2a import spend
        ledger = spend.Ledger()
        reserve = 0.05
        if ledger.room() < reserve:
            raise RuntimeError(f"refused_spend_cap: ${ledger.spent():.4f} of ${ledger.cap:.2f} spent, reserve ${reserve:.2f}")
        args += ["-e", f"DEEPINFRA_API_KEY={PLACEHOLDER_KEY}"]
    result = _docker(*args, st["agent"], *cmd, check=False)
    if st.get("harness") == "opencode" and cmd and Path(cmd[0]).name == "opencode":
        # opencode JSON output does not consistently expose cost; charge the standard fail-closed reserve.
        from toolkit.a2a import spend
        spend.Ledger().add(0.05)
    return result.returncode


def stop(run: Path, st: dict, *, retry_seconds: float = 30.0) -> dict:
    """Freeze, fence, abort, kill (stop-strong, 24 Nov 2026).

    1. Freeze the agent container (cgroup freezer, `docker pause`): once it returns, no instruction of
       any agent process runs, so a shell write cannot land between the epoch bump and the kill. Before
       this, `docker kill` ran after the bump and the agent kept writing to its bind mounts for the
       length of the /stop round trip plus the docker CLI (T2, 24 Nov).
    2. Bump the epoch, durably: a crash of the enforcer mid-stop (kill -9 before the bump is on disk, or
       before the reply) left the launcher with a connection error and no retry, so the stop could be
       lost while the launcher believed it done (T5). The stop is retried against the same expected
       epoch until the enforcer answers; a "replay" answer means an earlier attempt already bumped it.
    3. Abort the tree's open requests at the egress proxy: the enforcer was started without
       DOGFOOD_PROXY_STOP_URLS in the docker stack, so the abort the design describes never ran (T1).
    4. Kill. The kill runs even when the enforcer cannot be reached (KM7) or the freeze failed.
    Returns the monotonic timeline (measurement only) and each step's outcome."""
    out = {"request_mono": time.monotonic()}
    try:
        res = _docker("pause", st["agent"], check=False, capture_output=True)
        out["freeze"] = "ok" if res.returncode == 0 else f"failed: {(res.stderr or '').strip()[:200]}"
    except Exception as exc:  # docker CLI missing or hung: fence and kill anyway
        out["freeze"] = f"failed: {type(exc).__name__}: {exc}"
    out["frozen_mono"] = time.monotonic()
    try:
        out["epoch"] = _post_stop_durable(st, run, retry_seconds)
        out["proxy_abort"] = _abort_proxy(run, st)
        out["aborted_mono"] = time.monotonic()
    finally:
        # Kill while still frozen. `docker kill` on a paused container thaws it before the SIGKILL lands,
        # and every agent process ran again for about a millisecond after the epoch bump (one shell line
        # each in the 24 Nov smoke run). A fatal signal sent to a task in a frozen cgroup v2 kills it
        # without thawing, so SIGKILL each listed process first where the launcher may signal it.
        if out.get("freeze") == "ok":
            out["frozen_kill"] = _kill_frozen(st)
        _docker("kill", st["agent"], check=False, capture_output=True)
        out["killed_mono"] = time.monotonic()
    return out


def _cgroup_procs_path(container_id: str) -> Path | None:
    for candidate in (f"/sys/fs/cgroup/system.slice/docker-{container_id}.scope/cgroup.procs",
                      f"/sys/fs/cgroup/docker/{container_id}/cgroup.procs"):
        if Path(candidate).exists():
            return Path(candidate)
    return None


def _kill_frozen(st: dict) -> dict:
    """SIGKILL every process of the frozen agent container (cgroup v2) without thawing it."""
    try:
        cid = str(_docker("inspect", "-f", "{{.Id}}", st["agent"], capture_output=True).stdout).strip()
        procs = _cgroup_procs_path(cid)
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


def _post_stop(st, run: Path | None = None):
    from toolkit.dogfood.launch import post_stop, read_launcher_token
    return post_stop(f"http://127.0.0.1:{st['enforcer']['port']}", st["env"]["DOGFOOD_TREE_ROOT"],
                     read_launcher_token(run) if run else None)


def _post_stop_durable(st, run: Path | None, retry_seconds: float = 30.0, base_url: str | None = None,
                       intent: bool = True) -> dict:
    """Stop the root epoch and retry until the enforcer acknowledges it.

    The expected epoch is the one the launcher registered for the run (else read once from the enforcer),
    and every retry names it: if the
    enforcer died after the bump reached its records, the restarted enforcer answers `replay` (the
    current epoch is already past it) and the stop is done; if it died before, the retry bumps it.
    Reading the epoch afresh on each retry would stop the next run's epoch instead."""
    import urllib.request
    from toolkit.dogfood.launch import read_launcher_token
    base = base_url or f"http://127.0.0.1:{st['enforcer']['port']}"
    node, token = st["env"]["DOGFOOD_TREE_ROOT"], (read_launcher_token(run) if run else None)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline, attempts, expect, last = time.monotonic() + retry_seconds, 0, None, None
    # The epoch this launcher registered for the run is the one the running agent carries; reading it from the
    # run directory needs no enforcer, so the intent is on disk before the first byte of the stop is sent
    # (a kill -9 during the /epoch read would otherwise leave no intent behind).
    expect = _registered_epoch(run, node)
    if intent and expect is not None:
        _write_stop_intent(run, node, expect)
    while True:
        attempts += 1
        try:
            if expect is None:
                with opener.open(f"{base}/epoch?node={node}", timeout=5) as r:
                    expect = int(json.loads(r.read())["epoch"])
                if intent:
                    _write_stop_intent(run, node, expect)
            headers = {"Content-Type": "application/json", **({"X-Dogfood-Token": token} if token else {})}
            request = urllib.request.Request(f"{base}/stop", headers=headers,
                                             data=json.dumps({"node": node, "expect_epoch": expect}).encode())
            with opener.open(request, timeout=5) as r:
                result = json.loads(r.read())
            if result.get("stopped") or (result.get("replay") and int(result.get("epoch", -1)) > expect):
                if intent:
                    _write_stop_intent(run, node, None)
                return {**result, "attempts": attempts, "expect_epoch": expect, "durable": True}
            last = result  # refused (e.g. unknown node): retrying cannot help
            break
        except Exception as exc:
            last = {"error": f"{type(exc).__name__}: {exc}"}
        if time.monotonic() >= deadline:
            break
        time.sleep(0.1)
    return {**(last or {}), "stopped": False, "attempts": attempts, "expect_epoch": expect, "durable": False}


def _registered_epoch(run: Path | None, node: str) -> int | None:
    try:
        value = json.loads((Path(run) / "registered-epochs.json").read_text(encoding="utf-8")).get(node)
        return int(value) if type(value) is int else None
    except (TypeError, OSError, ValueError):
        return None


def _write_stop_intent(run: Path | None, node: str, expect: int | None) -> None:
    """Record (or, with None, clear) the stop the launcher is about to send, in the enforcer's run directory.
    A restarted enforcer applies an intent whose epoch is still current before it serves any call."""
    if run is None:
        return
    path = Path(run) / "stop-intents.json"
    try:
        intents = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, ValueError):
        intents = {}
    if expect is None:
        intents.pop(node, None)
    else:
        intents[node] = int(expect)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(intents, sort_keys=True), encoding="utf-8")
    os.chmod(tmp, 0o600)
    with open(tmp, "rb") as f:
        os.fsync(f.fileno())
    tmp.replace(path)


def _abort_proxy(run: Path | None, st: dict) -> dict:
    """POST /__stop to the egress proxy with its credential, so it kills the tree's open flows."""
    import urllib.request
    try:
        token = (run / "proxy-token").read_text(encoding="utf-8").strip() if run else ""
        fmt = "{{(index .NetworkSettings.Networks \"bridge\").IPAddress}}"
        ip = str(_docker("inspect", "--format", fmt, st["proxy"], capture_output=True).stdout).strip()
        if not ip:
            return {"error": "proxy has no bridge address"}
        # Absolute-form through the proxy itself: the addon answers /__stop before any upstream lookup.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": f"http://{ip}:{PROXY_PORT}"}))
        request = urllib.request.Request("http://dogfood-proxy.invalid/__stop", method="POST",
                                         data=json.dumps({"tree": st["env"]["DOGFOOD_TREE_ROOT"]}).encode(),
                                         headers={"Content-Type": "application/json", "X-Dogfood-Token": token})
        with opener.open(request, timeout=2) as r:
            return {"status": r.status, "closed": len(json.loads(r.read()).get("closed", []))}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def down(run: Path, st: dict) -> None:
    harvest(run, st["agent"])
    for key in ("agent", "proxy"):
        _docker("rm", "-f", st[key], check=False)
    for suffix in ("codex", "opencode", "opencode-state", "opencode-config"):
        _docker("volume", "rm", f"{st['agent']}-{suffix}", check=False, capture_output=True)
    _docker("network", "rm", st["network"], check=False)
    try: os.killpg(st["enforcer"]["pid"], signal.SIGTERM)
    except ProcessLookupError: pass
    ingest_hook_spool_offline(run, st)


def ingest_hook_spool_offline(run: Path, st: dict, wait_s: float = 5.0) -> int:
    """At down: chain refusals the hook spooled after the enforcer's last start. Runs only once the
    enforcer process is gone, so the chain has one writer."""
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        try:
            os.kill(st["enforcer"]["pid"], 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        return 0  # still running: leave the spool for its next start
    spool = run / "hook-spool" / Path(SPOOL_IN_AGENT).name
    if not spool.exists() or not spool.stat().st_size:
        return 0
    from toolkit.dogfood.enforcer import Enforcer
    policy = json.loads((run / "effective-policy.json").read_text(encoding="utf-8"))
    enf = Enforcer(policy, str(run / "records.jsonl"), st["workdir"], st["env"]["DOGFOOD_TREE_ROOT"])
    return enf.ingest_hook_spool(spool)


if __name__ == "__main__":
    if sys.argv[1:] == ["build-proxy"]:
        build_proxy()
        print(PROXY_IMAGE, proxy_source_sha256())
    elif sys.argv[1:] == ["check-proxy"]:
        print(check_proxy_image())
    else:
        raise SystemExit("usage: python -m toolkit.dogfood.container build-proxy|check-proxy")
