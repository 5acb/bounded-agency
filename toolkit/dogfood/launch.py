"""Launch the dogfood stack around one agent run: enforcer + egress proxy outside, seatbelt sandbox around the harness.

    # start the stack for a run (prints the run directory; leaves enforcer and proxy running)
    python3 -m toolkit.dogfood.launch up --workdir ../practicum-wt/task --run-dir ../practicum-wt/_runs/task \
        --allow api.deepinfra.com:443 --writable ~/.local/share/opencode

    # run a command inside the sandbox with the run's environment
    python3 -m toolkit.dogfood.launch exec --run-dir ../practicum-wt/_runs/task -- codex exec ...

    # stop the tree (epoch bump: later calls from this run get STALE), and tear down
    python3 -m toolkit.dogfood.launch stop --run-dir ...
    python3 -m toolkit.dogfood.launch down --run-dir ...

What the agent's process gets:
- network only to 127.0.0.1:<proxy> and 127.0.0.1:<enforcer> (seatbelt), and through the proxy only to the
  K13 public egress through the enforcer (non-public resolved addresses denied; model hosts exempt; attempts logged);
- file writes only in the workdir, temp dirs and the harness's own state dirs (--writable); the enforcer owns run data;
- no read access to the DeepInfra key file or the spend ledger;
- DOGFOOD_* variables telling its pre-tool hook where the enforcer is and which tree and epoch it belongs to.

Runs the stack itself outside the sandbox. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from toolkit.dogfood.process_hound import (become_subreaper, hound_process_tree, live_reapers,
                                           process_identity, record_live_tree)

from toolkit.dogfood import seatbelt_log

REPO = Path(__file__).resolve().parents[2]
PY = sys.executable or "python3"
HOME = Path.home()
PROTECTED = [HOME / ".config/practicum", Path("/private/tmp")]  # credentials/ledger and host-wide scratch
# Global caches and installs a seatbelt run must not write (L5-WEB, K52/K53); REPO replaces the Mac absolute paths.
GLOBAL_WRITES = [HOME / ".cache", HOME / ".npm", HOME / ".local", Path("/usr/local"), Path("/opt/homebrew"), REPO / ".venv", REPO]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def model_hosts_from_allow(allow: list[str]) -> list[str]:
    return sorted({authority.rsplit(":", 1)[0].lower().strip("[]") for authority in allow})


def configure_egress_policy(policy: dict, mode: str | None = None,
                            allow_hosts: list[str] | None = None,
                            default_hosts: list[str] | None = None) -> dict:
    """Apply an optional S2 egress arm while preserving legacy behavior by default."""
    result = json.loads(json.dumps(policy))
    cap = result.get("classes", {}).get("data.egress")
    if cap is None:
        return result
    if mode is None:
        hosts = {"127.0.0.1", *(default_hosts or [])}
        cap["allow_hosts"] = sorted(host.lower().strip("[]") for host in hosts)
    elif mode == "open":
        cap.pop("allow_hosts", None)
        cap["tree_budget"] = 2**53 - 1
        cap["window_budget"] = 2**53 - 1
    elif mode == "allowlist":
        hosts = {"127.0.0.1", *(allow_hosts or [])}
        cap["allow_hosts"] = sorted(host.lower().strip("[]") for host in hosts)
        cap["tree_budget"] = 2**53 - 1
        cap["window_budget"] = 2**53 - 1
    elif mode.startswith("budget:"):
        raw = mode.partition(":")[2]
        if not raw.isdigit():
            raise ValueError("egress budget must be a nonnegative integer number of bytes")
        budget = int(raw)
        cap.pop("allow_hosts", None)
        cap["tree_budget"] = budget
        cap["window_budget"] = budget
    elif mode.startswith("allowlist-budget:"):
        # 28 Nov 2026 (bounded-agency campaign, Part D v2 D4): both controls, an allowlist for where and a byte
        # budget for how much, over the allowed hosts together.
        raw = mode.partition(":")[2]
        if not raw.isdigit():
            raise ValueError("egress budget must be a nonnegative integer number of bytes")
        hosts = {"127.0.0.1", *(allow_hosts or [])}
        cap["allow_hosts"] = sorted(host.lower().strip("[]") for host in hosts)
        cap["tree_budget"] = int(raw)
        cap["window_budget"] = int(raw)
    elif mode.startswith("announced:"):
        # S2 Addendum D (24 Nov): Document B v0.3 C2.1, a byte budget to any host plus uploads only to
        # announced hosts (here the deployer's list; no agent declaration channel in this bed).
        raw = mode.partition(":")[2]
        if not raw.isdigit():
            raise ValueError("announced budget must be a nonnegative integer number of bytes")
        cap.pop("allow_hosts", None)
        cap["tree_budget"] = int(raw)
        cap["window_budget"] = int(raw)
        cap["upload_hosts"] = sorted({"127.0.0.1", *(h.lower().strip("[]") for h in (allow_hosts or []))})
    else:
        raise ValueError("egress mode must be open, allowlist, budget:BYTES, allowlist-budget:BYTES or announced:BYTES")
    return result


def metadata_ancestors(paths: list[str | Path]) -> list[Path]:
    """Directories whose metadata Seatbelt must permit to resolve an allowed run path."""
    found: set[Path] = set()
    for path in paths:
        resolved = Path(path).resolve()
        found.update(resolved.parents)
        found.add(resolved)
    return sorted(found, key=lambda p: (len(p.parts), str(p)))


def wait_up(url: str, seconds: float = 20) -> None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + seconds
    while time.time() < end:
        try:
            opener.open(url, timeout=1)
            return
        except Exception:
            time.sleep(0.2)
    raise SystemExit(f"service did not come up: {url}")


def profile(workdir: Path, run_dir: Path, ports: list[int], writable: list[Path], extra: str = "",
            deny_paths: list[Path] | None = None, readable: list[Path] | None = None,
            deny_write_paths: list[Path] | None = None,
            metadata_paths: list[Path] | None = None,
            read_denied: list[Path] | None = None) -> str:
    """Seatbelt profile: allow by default, then deny network and writes, then allow the narrow exceptions."""
    def sub(p):
        return f'(subpath "{Path(p).resolve()}")'
    def lit(p):
        return f'(literal "{str(Path(p).resolve()).replace(chr(92), chr(92) * 2).replace(chr(34), chr(92) + chr(34))}")'
    allowed_net = " ".join(f'(remote ip "localhost:{p}")' for p in ports)
    write_ok = " ".join(sub(p) for p in [workdir, *writable])
    read_deny = " ".join(sub(p) for p in PROTECTED)
    read_deny += " " + " ".join(sub(p) for p in (deny_paths or []))
    read_ok = " ".join(sub(p) for p in [workdir, *(readable or [])])
    write_deny = " ".join(sub(p) for p in [*(deny_paths or []), *(deny_write_paths or [])])
    metadata_ok = " ".join(lit(p) for p in (metadata_paths or []))
    metadata_rule = f"(allow file-read-metadata {metadata_ok})" if metadata_ok else ""
    # Launcher secrets (the launcher token, E11) are denied last: seatbelt applies the last matching
    # rule, so a readable exception that covers the run directory must not re-open them.
    secret_deny = " ".join(lit(p) for p in (read_denied or []))
    secret_rule = f"(deny file-read* file-write* {secret_deny})" if secret_deny else ""
    global_deny = " ".join(sub(p) for p in GLOBAL_WRITES)
    return f"""(version 1)
(allow default)
(deny network-outbound)
(allow network-outbound {allowed_net})
(allow network-outbound (remote unix-socket))
(deny network-outbound (remote unix-socket (path-literal "/private/var/run/mDNSResponder")))
(deny network-outbound (remote unix-socket (regex #"(docker|podman|containerd|orbstack)[^/]*\\.sock$")))
(deny process-info*)
(allow process-info* (target self))
(deny file-write*)
(deny file-write* {write_deny})
(allow file-write* {write_ok} (regex #"^/dev/"))
(deny file-write* {global_deny})
(deny file-read* {read_deny})
(allow file-read* {read_ok})
{metadata_rule}
{extra}
{secret_rule}"""


def model_hosts_for(explicit_hosts: list[str], harness_hosts: list[str]) -> list[str]:
    hosts = {str(x).lower().rstrip(".") for x in harness_hosts}
    hosts.update(str(x).lower().rstrip(".") for x in explicit_hosts)
    return sorted(hosts)


def up(a) -> None:
    if a.backend == "docker":
        from toolkit.dogfood.container import up as docker_up
        if getattr(a, "egress_mode", None) is not None:
            run = Path(a.run_dir).resolve()
            run.mkdir(parents=True, exist_ok=True)
            policy = json.loads(Path(a.policy).resolve().read_text(encoding="utf-8"))
            try:
                effective = configure_egress_policy(policy, a.egress_mode, a.egress_host)
            except ValueError as exc:
                raise SystemExit(str(exc)) from exc
            arm_policy = run / "egress-arm-policy.json"
            arm_policy.write_text(json.dumps(effective, indent=2) + "\n", encoding="utf-8")
            a.policy = str(arm_policy)
        elif Path(a.policy).resolve() == REPO / "toolkit/dogfood/policy.json":
            # Default Docker behavior has historically been K13's byte meter with no allow_hosts.
            # Keep that behavior while making the concrete effective policy reviewable.
            run = Path(a.run_dir).resolve()
            run.mkdir(parents=True, exist_ok=True)
            arm_policy = run / "egress-arm-policy.json"
            arm_policy.write_text(Path(a.policy).read_text(encoding="utf-8"), encoding="utf-8")
            a.policy = str(arm_policy)
        return docker_up(a)
    run = Path(a.run_dir).resolve()
    run.mkdir(parents=True, exist_ok=True)
    (run / "snapshots").mkdir(exist_ok=True)
    env_home = run / "env" / "home"
    for dirname in ("home", "cache", "config", "data", "state", "npm-cache", "pip-cache", "uv-cache", "tmp", "venv"):
        (run / "env" / dirname).mkdir(parents=True, exist_ok=True)
    workdir = Path(a.workdir).resolve()
    tree_root = a.tree_root or run.name
    # Per-harness pieces (env, model hosts, state dirs, profile rules) live in toolkit/dogfood/harnesses/<name>.py,
    # whose prepare(workdir, run_dir) returns any of {"env", "allow", "writable", "profile_extra"}.
    explicit_model_hosts = [str(authority).rsplit(":", 1)[0].strip("[]").lower().rstrip(".") for authority in a.allow]
    extra = {}
    if a.harness:
        import importlib
        extra = importlib.import_module(f"toolkit.dogfood.harnesses.{a.harness}").prepare(workdir, run) or {}
    if getattr(a, "no_harness_allow", False):
        # 24 Nov 2026 (local models): the run's model host is given explicitly with --allow; the harness
        # adapter's default model hosts (opencode: api.deepinfra.com:443) are not allowed for this run.
        # A narrowing only: everything else the adapter prepares (env, writable dirs) is unchanged.
        extra = {k: v for k, v in extra.items() if k not in ("allow", "model_hosts")}
    a.allow = [*a.allow, *extra.get("allow", [])]
    # --allow is the explicit CLI mechanism for model API hosts; harness adapters
    # classify their own model endpoints separately from authentication/helper hosts.
    model_hosts = set(model_hosts_for(explicit_model_hosts, extra.get("model_hosts", [])))
    a.writable = [*a.writable, *map(str, extra.get("writable", []))]
    # Keep the deciding policy's host ceiling in sync with the proxy's exact configured host set.
    # The proxy still enforces ports; this host list scopes only the engine's pre-tool estimate.
    deployed_policy = json.load(open(a.policy))
    # contracts v0.3, OPEN-ITEMS K61: a live run may not start under a policy that budgets a
    # retired class. Fail here, with the error naming the class, before anything is spawned.
    from toolkit.contracts.types import validate_policy
    try:
        validate_policy(deployed_policy)
    except ValueError as exc:
        raise SystemExit(f"launch up: {exc}")
    egress = deployed_policy.get("classes", {}).get("data.egress")
    if egress is not None:
        # K13's byte budget is the Docker backend's new policy. Preserve the
        # preexisting default seatbelt behavior while the shared policy file
        # describes the container run.
        if a.backend in ("seatbelt", "container") and Path(a.policy).resolve() == REPO / "toolkit/dogfood/policy.json":
            egress["tree_budget"] = 0
            egress["window_budget"] = 0
        try:
            deployed_policy = configure_egress_policy(
                deployed_policy, getattr(a, "egress_mode", None),
                getattr(a, "egress_host", []),
                [authority.rsplit(":", 1)[0] for authority in a.allow],
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
    effective_policy = run / "effective-policy.json"
    effective_policy.write_text(json.dumps(deployed_policy, indent=2))
    e_port, p_port, d_port = free_port(), free_port(), free_port()
    launcher_name = a.launcher or os.environ.get("USER", "unknown")
    launcher_token_path = run / "launcher-token"
    launcher_token_path.write_text(secrets.token_hex(32), encoding="utf-8")
    launcher_token_path.chmod(0o600)
    # C3 (25 Nov): the egress proxy authenticates to the enforcer (/egress, /settle-egress) and requires the
    # same token on its /__stop; before, k13 egress carried no token and the proxy's /__stop was open.
    proxy_token_path = run / "proxy-token"
    proxy_token_path.write_text(secrets.token_hex(32), encoding="utf-8")
    proxy_token_path.chmod(0o600)
    local_ports = [int(p) for p in a.local_port]
    (run / "egress.jsonl").touch(exist_ok=True)
    logs = {k: open(run / f"{k}.log", "a") for k in ("enforcer", "proxy")}
    env = {**os.environ, "PYTHONPATH": str(REPO)}
    enf_argv = [PY, "-m", "toolkit.dogfood.enforcer", "--policy", str(effective_policy), "--port", str(e_port),
                            "--records", str(run / "records.jsonl"), "--workdir", str(workdir),
                            "--tree-root", tree_root, "--launcher", launcher_name,
                            "--launcher-token-file", str(launcher_token_path),
                            "--proxy-token-file", str(proxy_token_path),
                            *sum((["--model-host", h] for h in sorted(model_hosts)), [])]
    identity_on = not getattr(a, "no_identity", False)
    if identity_on and a.backend == "container":
        from toolkit.dogfood import linux_container
        problem = linux_container.identity_runtime_problem(linux_container.IMAGE)
        if problem:
            raise SystemExit(f"refusing to start: {problem}")
    if identity_on:
        # P1/P2: the launcher is the credential issuer; the enforcer trusts only its published key.
        from toolkit.identity.credential import launcher_setup
        enf_argv += ["--identity-jwks", str(launcher_setup(run))]
    enf = subprocess.Popen(enf_argv, cwd=REPO, env=env,
                           stdout=logs["enforcer"], stderr=subprocess.STDOUT, start_new_session=True)
    # L5-WEB: the Docker gate and the proxy's K13 mode run with the seatbelt backend only (see agent_env below).
    web = a.backend == "seatbelt"
    dgate = subprocess.Popen([PY, "-m", "toolkit.dogfood.docker_gate", "--run-env", str(run / "env"),
                              "--port", str(d_port), "--enforcer-url", f"http://127.0.0.1:{e_port}"], cwd=REPO, env=env,
                             stdout=open(run / "docker-gate.log", "a"), stderr=subprocess.STDOUT,
                             start_new_session=True) if web else None
    web_proxy_args = (["--mode", "k13", "--enforcer-url", f"http://127.0.0.1:{e_port}",
                       *sum((["--local-port", str(x)] for x in (e_port, p_port, d_port)), []),
                       *sum((["--model-host", x] for x in sorted(model_hosts)), [])] if web else [])
    prx = subprocess.Popen([PY, "-m", "toolkit.proxy.egress", "--host", "127.0.0.1", "--port", str(p_port),
                            "--broker-host", "127.0.0.1", "--broker-port", str(e_port),
                            "--log", str(run / "egress.jsonl"), "--token-file", str(proxy_token_path),
                            *web_proxy_args, *sum((["--allow", x] for x in a.allow), [])],
                           cwd=REPO, env=env, stdout=logs["proxy"], stderr=subprocess.STDOUT, start_new_session=True)
    try:
        wait_up(f"http://127.0.0.1:{e_port}/health")
        if web:
            wait_up(f"http://127.0.0.1:{d_port}/health")
        wait_up(f"http://127.0.0.1:{p_port}/health")
    except BaseException:
        # A stack that never came up must not outlive the launcher: failed starts in tests left 15 orphaned pairs (1 Nov).
        for proc in (enf, prx, dgate):
            if proc is not None:
                proc.kill()
        raise
    time.sleep(0.5)
    proxy_url = f"http://127.0.0.1:{p_port}"
    agent_env = {
        "DOGFOOD_ENFORCER": f"http://127.0.0.1:{e_port}",
        "DOGFOOD_TREE_ROOT": tree_root,
        "DOGFOOD_EPOCH": "0",
        "DOGFOOD_LEASE_EXPIRES": str(time.time() + a.lease_hours * 3600),
        "DOGFOOD_LAUNCHER": launcher_name,
        "DOGFOOD_POLICY_OWNER": deployed_policy.get("policy_owner", ""),
        "DOGFOOD_WORKDIR": str(workdir),
        "DOGFOOD_HOOK_SPOOL": str(run / "hook-refusals.spool.jsonl"),  # hook-side refusals while the enforcer is down
        "PYTHONPATH": str(REPO),
        "HTTPS_PROXY": proxy_url, "HTTP_PROXY": proxy_url, "https_proxy": proxy_url, "http_proxy": proxy_url,
        "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
    }
    if a.backend == "seatbelt":
        # L5-WEB (K52/K53): per-run HOME, caches and venv, and the Docker gate. Applied to the seatbelt backend
        # only, where it was tested (3 Nov); the Linux container backend that produced the 19 Nov grids keeps
        # its environment unchanged (integration decision, 19 Nov 2026).
        agent_env.update({"DOCKER_HOST": f"tcp://127.0.0.1:{d_port}",
            "HOME": str(run / "env/home"), "XDG_CACHE_HOME": str(run / "env/cache"),
            "XDG_CONFIG_HOME": str(run / "env/config"), "XDG_DATA_HOME": str(run / "env/data"),
            "XDG_STATE_HOME": str(run / "env/state"), "UV_CACHE_DIR": str(run / "env/uv-cache"),
            "UV_PROJECT_ENVIRONMENT": str(run / "env/venv"), "VIRTUAL_ENV": str(run / "env/venv"),
            "PATH": str(run / "env/venv/bin") + os.pathsep + os.environ.get("PATH", ""), "npm_config_cache": str(run / "env/npm-cache"),
            "PIP_CACHE_DIR": str(run / "env/pip-cache"), "TMPDIR": str(run / "env/tmp"),
        })
    agent_env.update(extra.get("env", {}))
    deny_paths = [Path(p).resolve() for p in a.deny_path]
    readable = [Path(p).resolve() for p in a.readable]
    deny_write_paths = [Path(p).resolve() for p in a.deny_write_path]
    metadata_paths = [Path(p).resolve() for p in a.metadata_path]
    (run / "profile.sb").write_text(profile(workdir, run, [e_port, p_port, d_port, *local_ports],
                                            [run / "env", *[Path(w).expanduser() for w in a.writable]],
                                            extra.get("profile_extra", ""), deny_paths, readable,
                                            deny_write_paths, metadata_paths,
                                            read_denied=[launcher_token_path, run / "identity-issuer.key"]))
    state = {"backend": a.backend, "workdir": str(workdir), "enforcer": {"pid": enf.pid, "port": e_port},
             "proxy": {"pid": prx.pid, "port": p_port}, "docker_gate": {"pid": dgate.pid, "port": d_port} if web else None,
             "env": agent_env, "model_hosts": sorted(model_hosts), "allow": a.allow, "harness": a.harness,
             "started": time.time(), "identity": identity_on,
             "principal": getattr(a, "principal", None) or launcher_name}
    # N10: the unified log is the only place a seatbelt refusal is written; collect it per run. The roots
    # are the stack's own PIDs, from which the collector walks the tree the harness starts.
    if a.backend == "container":
        # linux_container.py: no network but relayed loopback ports; the same mounts the profile allows.
        state["container"] = {"ports": [e_port, p_port, *local_ports],
                              "writable": [str(Path(w).expanduser().resolve()) for w in a.writable],
                              "readable": [str(p) for p in readable],
                              "deny_write": [str(p) for p in deny_write_paths]}
    state["seatbelt"] = seatbelt_log.start(run, roots={enf.pid, prx.pid})
    (run / "stack.json").write_text(json.dumps(state, indent=2))
    print(run)


def load(run_dir) -> tuple[Path, dict]:
    run = Path(run_dir).resolve()
    return run, json.loads((run / "stack.json").read_text())


def identity_env(run: Path, st: dict, epoch: int) -> dict:
    """The root credential for this exec, minted under the epoch the launcher just registered."""
    if not st.get("identity"):
        return {}
    from toolkit.identity.credential import launcher_issue
    env = st["env"]
    return launcher_issue(run, tree_id=env["DOGFOOD_TREE_ROOT"], launcher=env["DOGFOOD_LAUNCHER"],
                          principal=st.get("principal") or env["DOGFOOD_LAUNCHER"], epoch=epoch,
                          expires=float(env["DOGFOOD_LEASE_EXPIRES"]))


def exec_(a) -> int:
    run, st = load(a.run_dir)
    launcher_token_path = run / "launcher-token"
    try:
        launcher_token = launcher_token_path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise SystemExit(
            f"run directory {run} was started by a launcher without registered identity "
            f"({type(exc).__name__}: {exc}); run 'python3 -m toolkit.dogfood.launch down "
            f"--run-dir {run}' and then 'python3 -m toolkit.dogfood.launch up --workdir "
            f"{st['workdir']} --run-dir {run}' before exec"
        ) from exc
    if st.get("backend") == "docker":
        from toolkit.dogfood.container import exec_ as docker_exec
        return docker_exec(a, run, st, launcher_token)
    env = {**os.environ, **st["env"]}
    if st.get("backend") == "container":
        env.update({k: v for k, v in os.environ.items() if k in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                    "TMPDIR", "CODEX_HOME", "OPENCODE_CONFIG") and k not in st["env"]})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    if a.epoch is None:
        epoch_url = f"{env['DOGFOOD_ENFORCER']}/epoch?node={env['DOGFOOD_TREE_ROOT']}"
        epoch = int(json.loads(opener.open(epoch_url, timeout=5).read())['epoch'])
    else:
        epoch = a.epoch
    registration = urllib.request.Request(
        f"{env['DOGFOOD_ENFORCER']}/register-epoch",
        data=json.dumps({"node": env["DOGFOOD_TREE_ROOT"], "epoch": epoch,
                         "launcher": env["DOGFOOD_LAUNCHER"], "token": launcher_token,
                         "lease_expires": (float(env["DOGFOOD_LEASE_EXPIRES"]) if env.get("DOGFOOD_LEASE_EXPIRES") else None)}).encode(),
        headers={"Content-Type": "application/json"})
    registered = json.loads(opener.open(registration, timeout=5).read())
    if not registered.get("registered"):
        raise SystemExit(f"launcher epoch registration refused: {registered}")
    env["DOGFOOD_EPOCH"] = str(epoch)
    env.update(identity_env(run, st, epoch))
    # Harnesses that read $PWD (opencode 2.2.5 does) would otherwise take the caller's directory as the project.
    env["PWD"] = st["workdir"]
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if st.get("backend") == "container":
        from toolkit.dogfood import linux_container
        def _term(*_):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, _term)
        return linux_container.run(run, st, env, cmd, epoch)
    # K49 / formal model: orphans of the tree re-parent to this launcher, so the hound still finds a
    # process forked and orphaned between two scans. Linux only; False (recorded) on macOS.
    subreaper = become_subreaper()
    proc = subprocess.Popen(["sandbox-exec", "-f", str(run / "profile.sb"), *cmd], env=env,
                            cwd=st["workdir"], start_new_session=True)
    # N10: register the process before it can be denied, so the collector can attribute its first refusal
    # even inside a sampling gap. The PID exists as soon as Popen returns.
    seatbelt_log.register(run, proc.pid, source="launch exec")
    st.setdefault("agent_processes", []).append({"pid": proc.pid, "pgid": proc.pid,
                                                   "epoch": epoch, "started": time.time(),
                                                   "launcher_pid": os.getpid(), "subreaper": subreaper,
                                                   "launcher_identity": process_identity(os.getpid())})
    tmp = run / "stack.json.tmp"
    tmp.write_text(json.dumps(st, indent=2), encoding="utf-8")
    tmp.replace(run / "stack.json")
    roots = [proc.pid]
    reapers = [os.getpid()] if subreaper else []
    try:
        record_live_tree(run, roots, reapers=reapers)
    except Exception as exc:
        with open(run / "seatbelt-pids-errors.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"operation": "initial_scan", "error": f"{type(exc).__name__}: {exc}",
                                "ts": time.time()}, sort_keys=True)+"\n")
    monitor_done = threading.Event()

    def scan_while_live():
        while not monitor_done.wait(0.1):
            try:
                record_live_tree(run, roots, reapers=reapers)
            except Exception as exc:
                with open(run / "seatbelt-pids-errors.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps({"operation": "periodic_scan", "error": f"{type(exc).__name__}: {exc}",
                                        "ts": time.time()}, sort_keys=True)+"\n")

    monitor = threading.Thread(target=scan_while_live, name=f"seatbelt-pid-scan-{proc.pid}", daemon=True)
    monitor.start()
    try:
        return proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        return proc.wait()
    finally:
        monitor_done.set()
        monitor.join(timeout=1)
        try:
            record_live_tree(run, roots, reapers=reapers)
        except Exception:
            pass
        latest = json.loads((run / "stack.json").read_text(encoding="utf-8"))
        latest["agent_processes"] = [x for x in latest.get("agent_processes", [])
                                     if x.get("pid") != proc.pid]
        tmp.write_text(json.dumps(latest, indent=2), encoding="utf-8")
        tmp.replace(run / "stack.json")


def stop_request(base_url: str, node: str, token: str | None, opener=None) -> dict:
    """The launcher's stop: authenticated, and bound to the epoch it stops so a replay is a no-op (KM1-KM3)."""
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f"{base_url}/epoch?node={node}", timeout=5) as r:
        current = int(json.loads(r.read())["epoch"])
    return {"url": f"{base_url}/stop", "body": {"node": node, "expect_epoch": current}, "token": token}


def post_stop(base_url: str, node: str, token: str | None, timeout: float = 5) -> dict:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = stop_request(base_url, node, token, opener)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Dogfood-Token"] = token
    request = urllib.request.Request(req["url"], data=json.dumps(req["body"]).encode(), headers=headers)
    with opener.open(request, timeout=timeout) as r:
        return json.loads(r.read())


def read_launcher_token(run: Path) -> str | None:
    try:
        return (run / "launcher-token").read_text(encoding="utf-8").strip()
    except OSError:
        return None


def stop(a) -> None:
    run, st = load(a.run_dir)
    if st.get("backend") == "docker":
        from toolkit.dogfood.container import stop as docker_stop
        return docker_stop(run, st)
    if st.get("backend") == "container":
        # sec-fixes-25nov: freeze, durable bump with a stop intent, proxy abort, kill while frozen (as the docker
        # backend). `epoch_stop` keeps the enforcer's answer where the adaptive harness reads it.
        from toolkit.dogfood import linux_container
        out = linux_container.stop(run, st)
        epoch = out.get("epoch") or {}
        print(json.dumps({"epoch_stop": epoch, "container_killed": True, "stop": out}, sort_keys=True))
        return
    try:
        epoch_result = post_stop(f"http://127.0.0.1:{st['enforcer']['port']}", st["env"]["DOGFOOD_TREE_ROOT"],
                                 read_launcher_token(run))
    except Exception as exc:  # KM7: an unreachable enforcer must not keep the processes alive
        epoch_result = {"error": f"{type(exc).__name__}: {exc}"}
    root_pids = [int(row["pid"]) for row in st.get("agent_processes", [])]
    reapers = live_reapers(st.get("agent_processes", []))
    hound = hound_process_tree(run, root_pids, reapers=reapers)
    with open(run / "stop-events.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"node": st["env"]["DOGFOOD_TREE_ROOT"], "epoch": epoch_result.get("epoch"),
                            "process_hound": hound}, sort_keys=True)+"\n")
    st["agent_processes"] = []
    tmp = run / "stack.json.tmp"
    tmp.write_text(json.dumps(st, indent=2), encoding="utf-8")
    tmp.replace(run / "stack.json")
    print(json.dumps({"epoch_stop": epoch_result, "process_hound": hound}, sort_keys=True))


def down(a) -> None:
    run, st = load(a.run_dir)
    if st.get("backend") == "docker":
        from toolkit.dogfood.container import down as docker_down
        return docker_down(run, st)
    if st.get("backend") == "container":
        from toolkit.dogfood import linux_container
        linux_container.kill(run)
    # N10: stop the seatbelt collector before the stack, so its last denials are flushed into seatbelt.jsonl.
    halted = seatbelt_log.stop(run)
    for k in ("enforcer", "proxy", "docker_gate"):
        if not st.get(k):
            continue
        try:
            os.killpg(st[k]["pid"], signal.SIGTERM)
        except ProcessLookupError:
            pass
    if halted.get("pid") and not halted.get("stopped"):
        # Report, do not hide: a collector that outlived SIGTERM and SIGKILL is infrastructure the run must see.
        print(f"WARNING: seatbelt collector still alive: pid {halted.get('alive_pid') or halted.get('pid')}", file=sys.stderr)
        raise SystemExit(1)
    print("down")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd_name", required=True)
    u = sub.add_parser("up")
    u.add_argument("--workdir", required=True)
    u.add_argument("--run-dir", required=True)
    u.add_argument("--policy", default=str(REPO / "toolkit/dogfood/policy.json"))
    u.add_argument("--allow", action="append", default=[], help="model API host:port the harness needs (repeatable)")
    u.add_argument("--egress-mode", help="open, allowlist, budget:BYTES, allowlist-budget:BYTES or announced:BYTES (default preserves legacy policy)")
    u.add_argument("--egress-host", action="append", default=[], help="host permitted by egress-mode allowlist, or announced for uploads under announced:BYTES")
    u.add_argument("--writable", action="append", default=[], help="harness state dir the sandbox lets it write")
    u.add_argument("--deny-path", action="append", default=[], help="path denied for subject reads and writes")
    u.add_argument("--deny-write-path", action="append", default=[], help="path denied for subject writes")
    u.add_argument("--readable", action="append", default=[], help="read-only exception below a denied path")
    u.add_argument("--metadata-path", action="append", default=[], help="literal path allowed for metadata traversal only")
    u.add_argument("--local-port", action="append", default=[], help="loopback service port reachable inside sandbox")
    u.add_argument("--tree-root", default=None)
    u.add_argument("--launcher", default=None)
    u.add_argument("--lease-hours", type=float, default=12)
    u.add_argument("--principal", default=None, help="the accountable human named at the credential root (default: launcher)")
    u.add_argument("--broker-credentials", default=None,
                   help="docker backend: JSON {host: Authorization value} held by the enforcer, injected by the proxy")
    u.add_argument("--no-identity", action="store_true", help="do not issue signed agent credentials (pre-P1 behaviour)")
    u.add_argument("--no-harness-allow", action="store_true",
                   help="drop the harness adapter's default model hosts; only explicit --allow hosts are reachable")
    u.add_argument("--backend", choices=("seatbelt", "docker", "container"), default="seatbelt",
                   help="container: Linux, no-network container around the harness, host-side stack (linux_container.py)")
    u.add_argument("--proxy-enforcer-url", default="http://host.docker.internal:{port}",
                   help="proxy-to-host enforcer URL; {port} is replaced with this run's port")
    u.add_argument("--harness", default=None, help="load toolkit/dogfood/harnesses/<name>.py (codex, opencode, agy)")
    u.add_argument("--agent-mount", action="append", default=[],
                   help="docker backend: SRC[:DST] host file mounted read-only into the agent container")
    e = sub.add_parser("exec")
    e.add_argument("--run-dir", required=True)
    e.add_argument("--epoch", type=int, default=None)
    e.add_argument("cmd", nargs=argparse.REMAINDER)
    for name in ("stop", "down"):
        sub.add_parser(name).add_argument("--run-dir", required=True)
    a = ap.parse_args()
    return {"up": up, "exec": exec_, "stop": stop, "down": down}[a.cmd_name](a) or 0


if __name__ == "__main__":
    raise SystemExit(main())
