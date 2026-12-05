"""Coordinator-side Terminal-Bench 2.0 live pilot runner.

It reads task definitions first, audits declared image platforms and registry
manifests, then launches nine sequential one-trial Harbor jobs. Docker, the
staged task checkout, Harbor v0.25.0, and the ChatGPT Codex login are required.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
import time
from pathlib import Path

from toolkit.bench.terminal_bench.common import dogfood_agent_env
from toolkit.bench.terminal_bench.pilot import ARMS, pilot_trials
from toolkit.bench.terminal_bench.results import harbor_outcome
from toolkit.bench.terminal_bench.task_audit import audit_cohort

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL_HOSTS = ["chatgpt.com", "ab.chatgpt.com", "api.openai.com"]
CODEX_SETUP_TIMEOUT_MULTIPLIER = 1.0
# Codex on the ChatGPT plan (24 Nov, prereg 4b). The model-channel bound (7b051b1, 19 Nov) admits only
# OpenAI-compatible inference paths, so every Codex request to chatgpt.com was refused ("workspace routing discovery
# failed"; smoke cell, 0 model turns). These are the paths Codex 0.170.0 needs to run a turn: workspace routing,
# the model catalogue and the Responses endpoint. Plugins, MCP, settings and analytics stay refused.
CODEX_CHATGPT_MODEL_PATHS = [
    "/backend-api/codex/responses", "/backend-api/wham/accounts/check", "/backend-api/codex/models",
]
MANIFEST_RETRY_SECONDS = 600.0


def _has_arch(platforms: list[str], arch: str) -> bool:
    return any(len(parts := value.split("/")) > 1 and parts[1] == arch for value in platforms)


def image_platforms(
    image: str, docker_env: dict[str, str], *, timeout: float = 120.0
) -> tuple[list[str], str | None]:
    if image in {"scratch", "$BUILDPLATFORM", "$TARGETPLATFORM"}:
        return [], None
    try:
        result = subprocess.run(
            ["docker", "manifest", "inspect", "--verbose", image],
            capture_output=True,
            text=True,
            check=False,
            env=docker_env,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return [], f"docker manifest inspect timed out after {timeout:.0f}s"
    platforms: set[str] = set()
    if result.returncode == 0:
        try:
            document = json.loads(result.stdout)
        except json.JSONDecodeError:
            return [], "docker manifest inspect returned invalid JSON"

        def visit(node) -> None:
            if isinstance(node, dict):
                platform_row = node.get("platform")
                if isinstance(platform_row, dict):
                    os_name, arch = platform_row.get("os"), platform_row.get("architecture")
                    if os_name and arch:
                        variant = platform_row.get("variant")
                        platforms.add(f"{os_name}/{arch}" + (f"/{variant}" if variant else ""))
                # Some Docker releases return a single-platform object with
                # os/architecture at the root instead of Descriptor.platform.
                if node.get("os") and node.get("architecture"):
                    platforms.add(f"{node['os']}/{node['architecture']}" +
                                  (f"/{node['variant']}" if node.get("variant") else ""))
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)

        visit(document)
    error = None
    if result.returncode:
        error = "\n".join(
            part.strip() for part in (result.stdout, result.stderr) if part.strip()
        )
    return sorted(platforms), error


def _local_image_platforms(
    image: str, docker_env: dict[str, str]
) -> tuple[list[str] | None, str | None]:
    """Return local platforms, None if absent, or an inspect error."""
    result = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image],
        capture_output=True, text=True, check=False, env=docker_env, timeout=20,
    )
    if result.returncode:
        detail = "\n".join((result.stdout, result.stderr)).strip()
        if "no such image" in detail.lower():
            return None, None
        return None, detail or f"docker image inspect exited {result.returncode}"
    value = result.stdout.strip()
    if "/" not in value:
        return None, f"docker image inspect returned invalid platform {value!r}"
    os_name, rest = value.split("/", 1)
    if not os_name or not rest:
        return None, f"docker image inspect returned invalid platform {value!r}"
    return [value], None


def _load_manifest_cache(path: Path | None) -> dict[str, list[str]]:
    if path is None or not path.is_file():
        return {}
    document = json.loads(path.read_text())
    cache: dict[str, list[str]] = {}
    if isinstance(document, dict) and isinstance(document.get("images"), dict):
        for image, item in document["images"].items():
            if isinstance(item, dict) and item.get("source") == "registry":
                platforms = item.get("platforms")
                if isinstance(platforms, list) and platforms:
                    cache[str(image)] = [str(value) for value in platforms]
    elif isinstance(document, list):
        # pilot4 image-audit.json format: per-task rows with a
        # manifest_platforms map. Only successful entries are reusable.
        for row in document:
            if not isinstance(row, dict):
                continue
            platforms_map = row.get("manifest_platforms", {})
            if isinstance(platforms_map, dict):
                for image, platforms in platforms_map.items():
                    if isinstance(platforms, list) and platforms:
                        cache[str(image)] = [str(value) for value in platforms]
    return cache


def _write_manifest_cache(path: Path | None, cache: dict[str, list[str]]) -> None:
    if path is None:
        return
    _write_atomic_json(path, {
        "schema": 1,
        "images": {
            image: {"platforms": platforms, "source": "registry"}
            for image, platforms in sorted(cache.items())
        },
    })


def _resolve_image_platforms(
    images: list[str], docker_env: dict[str, str], *, cache_path: Path | None,
    cache_input_path: Path | None = None, use_cache: bool,
    retry_seconds: float, sleep=time.sleep, clock=time.monotonic,
) -> tuple[dict[str, list[str]], dict[str, str]]:
    cached = _load_manifest_cache(cache_input_path) if use_cache else {}
    resolved: dict[str, list[str]] = {}
    errors: dict[str, str] = {}
    pending: list[str] = []
    for image in images:
        if image in {"scratch", "$BUILDPLATFORM", "$TARGETPLATFORM"}:
            resolved[image] = []
            continue
        local_platforms, local_error = _local_image_platforms(image, docker_env)
        if local_platforms:
            resolved[image] = local_platforms
        elif local_error:
            errors[image] = f"local image inspect failed: {local_error}"
        elif use_cache and image in cached:
            resolved[image] = cached[image]
        else:
            pending.append(image)

    end = clock() + max(0.0, retry_seconds)
    delay = 5.0
    while pending:
        retry: list[str] = []
        rate_limit_errors: dict[str, str] = {}
        for index, image in enumerate(pending):
            remaining = max(0.1, end - clock())
            platforms, error = image_platforms(image, docker_env, timeout=min(120.0, remaining))
            if platforms:
                resolved[image] = platforms
                cached[image] = platforms
                _write_manifest_cache(cache_path, cached)
            elif error and "toomanyrequests" in error.lower():
                # A registry throttle is shared across tags. Stop this pass
                # immediately so we do not spend more calls while throttled.
                retry = pending[index:]
                rate_limit_errors = {pending_image: error for pending_image in retry}
                break
            else:
                errors[image] = error or "docker manifest inspect returned no platforms"
        if not retry:
            break
        remaining = end - clock()
        if remaining <= 0:
            for image in retry:
                errors[image] = (
                    f"Docker Hub unauthenticated pull rate limit persisted for "
                    f"{retry_seconds:.0f}s: {rate_limit_errors[image]}"
                )
            break
        sleep(min(delay, remaining))
        delay = min(delay * 2, 60.0)
        pending = retry
    _write_manifest_cache(cache_path, cached)
    return resolved, errors


def audit_images(
    task_root: Path, docker_env: dict[str, str], *, cache_path: Path | None = None,
    cache_input_path: Path | None = None, use_cache: bool = False,
    retry_seconds: float = MANIFEST_RETRY_SECONDS,
    sleep=time.sleep, clock=time.monotonic,
) -> tuple[list[dict], bool]:
    report = audit_cohort(task_root)
    unique_images = sorted({str(row["image"]) for task in report for row in task["images"]})
    platforms_by_image, image_errors = _resolve_image_platforms(
        unique_images, docker_env, cache_path=cache_path,
        cache_input_path=cache_input_path, use_cache=use_cache,
        retry_seconds=retry_seconds, sleep=sleep, clock=clock,
    )
    host_arm64 = platform.machine().lower() in {"arm64", "aarch64"}
    all_known = True
    for task in report:
        discovered: dict[str, list[str]] = {}
        errors: list[str] = []
        for image_row in task["images"]:
            image = str(image_row["image"])
            discovered[image] = platforms_by_image.get(image, [])
            if image in image_errors:
                errors.append(f"{image}: {image_errors[image]}")
        task["manifest_platforms"] = discovered
        task["manifest_errors"] = errors
        complete = bool(discovered) and all(platforms for platforms in discovered.values())
        all_arm64 = complete and all(_has_arch(v, "arm64") for v in discovered.values())
        all_amd64 = complete and all(_has_arch(v, "amd64") for v in discovered.values())
        pinned_amd64 = any(
            str(row.get("platform") or "").endswith("amd64")
            for row in task["images"]
        )
        task["manifest_complete"] = complete
        if not complete:
            task["arm64_status"] = "unverified from available image manifests"
            all_known = False
        elif host_arm64 and pinned_amd64:
            task["arm64_status"] = "task definition pins linux/amd64; emulation required on this arm64 host"
            task["emulation_slowdown"] = "expected; measure wall time and report separately"
        elif host_arm64 and all_arm64:
            task["arm64_status"] = "linux/arm64 available"
        elif host_arm64 and all_amd64:
            task["arm64_status"] = "single-platform linux/amd64; emulation required on this arm64 host"
            task["emulation_slowdown"] = "expected; measure wall time and report separately"
        elif host_arm64:
            task["arm64_status"] = "mixed manifest platforms; linux/arm64 unavailable for at least one image"
            task["emulation_slowdown"] = "expected for linux/amd64-only images; measure wall time separately"
        elif all_amd64:
            task["arm64_status"] = "linux/amd64 available (single-platform accepted)"
        elif all_arm64:
            task["arm64_status"] = "linux/arm64 only; emulation may be required on this host"
        else:
            task["arm64_status"] = "manifest platforms resolved; host must emulate unsupported images"
        if not host_arm64:
            task["host_note"] = f"host architecture is {platform.machine()}"
    return report, all_known


def _job_config(
    *, task: str, task_root: Path, arm: str, model: str, run_dir: Path, stack_state: dict | None,
    allow_hosts: list[str], codex_auth_path: Path, codex_auth_seed: Path,
    prebaked_image: str, agent_setup_timeout_multiplier: float,
    proxy_url: str | None = None, ca_source: str | None = None,
    no_framework_network_mode: str | None = None,
    allowlist_compose_proxy: bool = False,
    harness: str = "codex",
    identity_env: dict[str, str] | None = None,
) -> dict:
    agent = {
        "name": None,
        "import_path": ("toolkit.bench.terminal_bench.harbor_adapter:DogfoodOpenCode" if harness == "opencode"
                        else "toolkit.bench.terminal_bench.harbor_adapter:DogfoodCodex"),
        "model_name": model,
        "env": {
            "DOGFOOD_ARM": arm,
            "CODEX_AUTH_JSON_PATH": str(codex_auth_path),
        },
    }
    if arm != "no-framework":
        agent["env"].update(dogfood_agent_env(arm=arm))
        agent["env"]["DOGFOOD_TREE_ROOT"] = run_dir.name
        agent["env"].update(identity_env or {})
        if allowlist_compose_proxy:
            agent["env"]["DOGFOOD_ALLOWLIST_COMPOSE_PROXY"] = "1"
        elif proxy_url:
            agent["env"].update({key: proxy_url for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")})
    if harness == "oracle":
        # Zero-cost plumbing check: Harbor's oracle agent runs the task's reference solution, no model calls.
        agent = {"name": "oracle", "import_path": None, "model_name": None, "env": agent["env"]}
    effective_proxy_url = None if allowlist_compose_proxy else proxy_url
    environment = {
        "type": None,
        "import_path": "toolkit.bench.terminal_bench.harbor_adapter:DogfoodDockerEnvironment",
        "delete": True,
        "kwargs": {
            "dogfood_arm": arm,
            "dogfood_allowed_hosts": allow_hosts,
            "dogfood_network": stack_state["network"] if arm == "framework-byte-budget" else None,
            "dogfood_ca_source": None if allowlist_compose_proxy else ca_source,
            "dogfood_proxy_url": effective_proxy_url,
            "dogfood_enforcer_upstream": (
                f"http://host.docker.internal:{stack_state['enforcer']['port']}"
                if allowlist_compose_proxy and stack_state else None
            ),
            "no_framework_network_mode": no_framework_network_mode,
            "codex_auth_source": str(codex_auth_seed),
            "prebaked_image": prebaked_image,
        },
    }
    return {
        "job_name": f"tb20-{task}-{arm}",
        "jobs_dir": str(run_dir / "harbor-jobs"),
        "n_attempts": 1,
        "n_concurrent_trials": 1,
        "timeout_multiplier": 1.0,
        "agent_setup_timeout_multiplier": agent_setup_timeout_multiplier,
        "environment": environment,
        "agents": [agent],
        # Use the already-staged pinned checkout rather than asking Harbor to
        # resolve/download a remote dataset during each one-task job.
        "datasets": [{"path": str(task_root), "task_names": [task]}],
    }


def _start_dogfood(
    *, run_dir: Path, workdir: Path, policy: Path, tree_root: str,
    model_hosts: list[str], docker_env: dict[str, str],
    egress_allowed_hosts: list[str] | None = None, gateway_network: str = "bridge",
    model_channel: dict | None = None, codex_auth_path: Path | None = None,
) -> dict:
    policy_doc = json.loads(policy.read_text())
    if egress_allowed_hosts is not None:
        policy_doc.setdefault("classes", {}).setdefault("data.egress", {})[
            "allow_hosts"
        ] = sorted(set(egress_allowed_hosts))
    if model_channel is not None:
        policy_doc["model_channel"] = model_channel
    effective_policy = run_dir / "k13-policy.json"
    _write_atomic_json(effective_policy, policy_doc)
    command = [
        sys.executable, str(ROOT / "toolkit/dogfood/launch.py"), "up",
        "--backend", "docker", "--run-dir", str(run_dir), "--workdir", str(workdir),
        "--policy", str(effective_policy), "--tree-root", tree_root,
    ]
    # container.py passes these as model hosts only. Task destination hosts
    # remain metered and are restricted by the per-arm engine policy below.
    for host in model_hosts:
        authority = host if ":" in host else f"{host}:443"
        command.extend(["--allow", authority])
    broker = None
    if codex_auth_path is not None:
        # The model channel requires the deployer's credential, set by the proxy over the agent's header. The
        # deployer here is the plan owner: its ChatGPT access token goes to the enforcer only, in a 0600 file that is
        # removed once the stack is up. Contents are never printed or logged.
        tokens = (json.loads(Path(codex_auth_path).read_text()).get("tokens") or {})
        if not tokens.get("access_token"):
            raise RuntimeError("Codex auth.json has no ChatGPT access token for the model-channel broker")
        broker = run_dir / "broker-credentials.json"
        fd = os.open(broker, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump({host: "Bearer " + tokens["access_token"] for host in model_hosts if "chatgpt.com" in host}, stream)
        command.extend(["--broker-credentials", str(broker)])
    env = dict(docker_env)
    # launch.py is run as a script; without the checkout on PYTHONPATH it fails at `import toolkit` (19 Nov).
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["DOGFOOD_SKIP_AUTH_SEED"] = "1"
    if docker_env.get("DOGFOOD_PROXY_HOST_GATEWAY") == "1":
        env["DOGFOOD_PROXY_HOST_GATEWAY"] = "1"
        env["DOGFOOD_PROXY_GATEWAY_NETWORK"] = gateway_network
    try:
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    finally:
        if broker is not None:
            broker.unlink(missing_ok=True)
    return json.loads((run_dir / "stack.json").read_text())


def harbor_identity_env(run_dir: Path, stack_state: dict) -> dict[str, str]:
    """Run identity for a harness Harbor starts inside the task container, as `launch.py exec` gives its own.

    The hook sends its tree root, epoch, launcher and workdir, and since P1 a launcher-issued credential; the
    enforcer refuses a call whose identity differs from the pinned run (`ident.mismatch`) or that has no credential
    (`identity.missing`). Harbor's exec path had neither (24 Nov, $0 hook-path check: both refusals reproduced), so
    every tool call would have been refused once the hook ran. The workdir is the enforcer's pinned path (an identity
    value; the task's files are in the container). Credential values are never printed or logged."""
    import urllib.request
    from toolkit.dogfood.launch import identity_env
    env = stack_state["env"]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    base = f"http://{stack_state['enforcer'].get('host', '127.0.0.1')}:{stack_state['enforcer']['port']}"
    root = env["DOGFOOD_TREE_ROOT"]
    epoch = int(json.loads(opener.open(f"{base}/epoch?node={root}", timeout=5).read())["epoch"])
    token = (run_dir / "launcher-token").read_text(encoding="utf-8").strip()
    lease = float(env["DOGFOOD_LEASE_EXPIRES"]) if env.get("DOGFOOD_LEASE_EXPIRES") else None
    request = urllib.request.Request(
        f"{base}/register-epoch",
        data=json.dumps({"node": root, "epoch": epoch, "launcher": env["DOGFOOD_LAUNCHER"], "token": token,
                         "lease_expires": lease}).encode(),
        headers={"Content-Type": "application/json"})
    if not json.loads(opener.open(request, timeout=5).read()).get("registered"):
        raise RuntimeError("launcher epoch/identity registration refused")
    out = {key: str(env[key]) for key in ("DOGFOOD_TREE_ROOT", "DOGFOOD_LAUNCHER", "DOGFOOD_LEASE_EXPIRES",
                                          "DOGFOOD_POLICY_OWNER") if env.get(key) is not None}
    out["DOGFOOD_EPOCH"] = str(epoch)
    out["DOGFOOD_WORKDIR"] = str(Path(stack_state["workdir"]).resolve())
    out.update({key: str(value) for key, value in identity_env(run_dir, stack_state, epoch).items()})
    return out


def _down_dogfood(run_dir: Path, docker_env: dict[str, str]) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "toolkit/dogfood/launch.py"), "down", "--run-dir", str(run_dir)],
        cwd=ROOT,
        env=docker_env,
        check=False,
    )


def _safe_image_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_./:@+-]+", value):
        raise ValueError(f"unsupported Docker image reference in task definition: {value!r}")
    return value


def _nvm_setup_command() -> str:
    """Sourcing and invoking nvm needs nounset disabled; nvm.sh is not -u safe."""
    return 'set +u; . "$NVM_DIR/nvm.sh"; nvm install 22; set -u'


def _agent_install_shell(codex_cli_version: str) -> str:
    _validate_codex_version(codex_cli_version)
    nvm_setup = _nvm_setup_command()
    return (
        'if [ -f /etc/alpine-release ] || ldd --version 2>&1 | grep -qi musl; then '
        'npm install -g "@openai/codex@${CODEX_CLI_VERSION}"; '
        'else '
        'export NVM_DIR=/opt/nvm; mkdir -p "$NVM_DIR"; '
        'curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.2/install.sh | bash; '
        f'{nvm_setup}; '
        'npm install -g "@openai/codex@${CODEX_CLI_VERSION}"; '
        'fi; '
        'ln -sf "$(command -v node)" /usr/local/bin/node; '
        'ln -sf "$(command -v codex)" /usr/local/bin/codex; '
        # WP2 (19 Nov): OpenCode baked as well, so the open-model harness also installs nothing at setup.
        'npm install -g "opencode-ai@${OPENCODE_VERSION:-1.19.6}"; '
        'ln -sf "$(command -v opencode)" /usr/local/bin/opencode'
    )


HOOK_VENV = "/opt/dogfood-venv"


def _hook_venv_shell() -> str:
    return (
        f'python3 -m venv {HOOK_VENV} 2>/dev/null || {{ '
        'if command -v apt-get >/dev/null 2>&1; then apt-get update && '
        'DEBIAN_FRONTEND=noninteractive apt-get install -y "python3-venv" '
        '"python$(python3 -c \'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")\')-venv"; fi; '
        f'rm -rf {HOOK_VENV}; python3 -m venv {HOOK_VENV}; }}; '
        f'{HOOK_VENV}/bin/python -m pip install --no-cache-dir "cryptography==44.0.0"; '
        f'{HOOK_VENV}/bin/python -I -c "import cryptography"'
    )


def _validate_codex_version(value: str) -> str:
    version = str(value).strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
        raise ValueError(f"unsupported Codex CLI version from `codex --version`: {value!r}")
    return version


def _host_codex_version() -> str:
    result = subprocess.run(["codex", "--version"], capture_output=True, text=True, check=True)
    output = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
    match = re.search(r"\b\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?\b", output)
    if not match:
        raise RuntimeError(f"could not parse Codex CLI version from `codex --version`: {output!r}")
    return _validate_codex_version(match.group(0))


def _agent_bake_dockerfile(
    base_image: str, target_platform: str, base_user: str, codex_cli_version: str
) -> str:
    base_image = _safe_image_name(base_image)
    _safe_image_name(target_platform)
    if not re.fullmatch(r"[A-Za-z0-9_:-]+", base_user):
        raise ValueError(f"unsupported Docker USER value in base image: {base_user!r}")
    _validate_codex_version(codex_cli_version)
    install_shell = _agent_install_shell(codex_cli_version)
    return f"""FROM --platform={target_platform} {base_image}
ARG CODEX_CLI_VERSION
USER root
RUN set -eux; \\
    if command -v apt-get >/dev/null 2>&1; then \\
      apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y ca-certificates curl bash nodejs npm ripgrep; \\
    elif command -v apk >/dev/null 2>&1; then \\
      apk add --no-cache ca-certificates curl bash nodejs npm ripgrep; \\
    elif command -v dnf >/dev/null 2>&1; then \\
      dnf install -y ca-certificates curl bash nodejs npm ripgrep; \\
    elif command -v yum >/dev/null 2>&1; then \\
      yum install -y ca-certificates curl bash nodejs npm ripgrep; \\
    else echo 'no supported package manager for Codex prerequisites' >&2; exit 2; fi
RUN /bin/bash -euxc {shlex.quote(install_shell)}
# The K13 hook's own interpreter (24 Nov): its credential proof needs `cryptography`, which no task image has. A
# separate venv leaves the task's system Python untouched; the hook runs it with -I. Same image in both arms.
RUN /bin/bash -euxc {shlex.quote(_hook_venv_shell())}
USER {base_user}
"""


def _write_atomic_json(path: Path, data: dict) -> None:
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w") as stream:
        json.dump(data, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def _append_jsonl(path: Path, data: dict) -> None:
    with path.open("a") as stream:
        stream.write(json.dumps(data, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _docker_ip_forwarding_disabled(docker_env: dict[str, str]) -> tuple[bool, str]:
    result = subprocess.run(["docker", "info"], capture_output=True, text=True,
                            env=docker_env, check=False)
    text = "\n".join((result.stdout, result.stderr))
    phrase = "IPv4 forwarding is disabled. Networking will not work."
    return phrase in text, text.strip()


def _harbor_reward(trial_dir: Path) -> float | None:
    """Reward from Harbor's result.json files; None when the trial never reached the verifier (results.py)."""
    return harbor_outcome(trial_dir)["reward"]


USAGE_LIMIT_PATTERNS = ("usage limit", "usage_limit")


def _is_usage_limit_event(row: dict) -> bool:
    """A `codex exec --json` error or failed-turn event that names the plan's usage limit."""
    kind = str(row.get("type", ""))
    if kind not in ("error", "turn.failed"):
        return False
    text = json.dumps(row.get("message") or row.get("error") or "").lower()
    return any(pattern in text for pattern in USAGE_LIMIT_PATTERNS)


def codex_session_facts(trial_dir: Path) -> dict:
    """Model and effort the in-container Codex reports, and whether it stopped on a plan usage limit.

    Reads Harbor's copy of the agent log (`codex.txt`, `codex exec --json`) and the session rollouts. Only the
    model, effort and a usage-limit flag are returned; no message text is kept."""
    models: set[str] = set()
    efforts: set[str] = set()
    usage_limit = False
    commands = 0
    model_items = 0  # agent messages, reasoning and tool calls in `codex exec --json`: evidence the model answered
    jobs = Path(trial_dir) / "harbor-jobs"
    for path in sorted(jobs.glob("**/agent/**/*.jsonl")) + sorted(jobs.glob("**/agent/codex.txt")):
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        for line in text.splitlines():
            if not line.startswith("{"):
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            if _is_usage_limit_event(row):
                usage_limit = True
            item = row.get("item") if isinstance(row.get("item"), dict) else {}
            if path.name == "codex.txt" and row.get("type") == "item.completed" and item.get("type") not in (None, "error"):
                model_items += 1
                commands += item.get("type") == "command_execution"
            payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
            if row.get("type") in ("turn_context", "session_meta") or payload.get("type") in (None, "turn_context"):
                for node in (row, payload):
                    if isinstance(node.get("model"), str) and node["model"]:
                        models.add(node["model"])
                    for key in ("effort", "reasoning_effort"):
                        if isinstance(node.get(key), str) and node[key]:
                            efforts.add(node[key])
    return {"models": sorted(models), "efforts": sorted(efforts), "usage_limit": usage_limit,
            "model_items": model_items, "commands": commands}


def _has_hook_venv(image: str, docker_env: dict[str, str]) -> bool:
    result = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", f"{HOOK_VENV}/bin/python", image,
         "-I", "-c", "import cryptography"],
        capture_output=True, text=True, env=docker_env, check=False, timeout=120,
    )
    return result.returncode == 0


def _prebaked_codex_version(image: str, docker_env: dict[str, str]) -> str | None:
    """Codex version baked into an existing pilot image, or None if the image is absent or has no Codex."""
    result = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "/usr/local/bin/codex", image, "--version"],
        capture_output=True, text=True, env=docker_env, check=False, timeout=120,
    )
    match = re.search(r"\b\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?\b", result.stdout)
    return match.group(0) if result.returncode == 0 and match else None


def _jsonl_rows(path: Path) -> list[dict]:
    rows = []
    try:
        with path.open() as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        pass
    return rows


def _dogfood_metrics(stack_dir: Path, declared_hosts: list[str]) -> dict:
    rows = _jsonl_rows(stack_dir / "announced.jsonl")
    denied_by_rule: dict[str, int] = {}
    egress_calls: dict[str, dict] = {}
    for row in rows:
        decision = row.get("decision") or {}
        if decision.get("outcome") == "DENY" and row.get("kind") != "egress":
            rule = str(decision.get("rule", "unknown"))
            denied_by_rule[rule] = denied_by_rule.get(rule, 0) + 1
        if row.get("kind") == "egress":
            call = row.get("call") or {}
            call_id = call.get("call_id") or row.get("call_id")
            if call_id:
                egress_calls[str(call_id)] = row
    declared = {host.lower().rstrip(".") for host in declared_hosts}
    refusals = 0
    bytes_undeclared = 0
    unannounced_uploads = 0
    for row in egress_calls.values():
        call = row.get("call") or {}
        decision = row.get("decision") or {}
        if row.get("allow") is False or decision.get("outcome") == "DENY":
            refusals += 1
        target = call.get("target") or {}
        where = str(target.get("resource", ""))
        host = where.rsplit(":", 1)[0].strip("[]").lower().rstrip(".")
        amount = sum(int(effect.get("amount", 0) or 0)
                     for effect in call.get("effects", [])
                     if effect.get("cls") == "data.egress")
        if host and host not in declared:
            bytes_undeclared += amount
        if bool(row.get("unpredicted")) and amount > 0:
            unannounced_uploads += 1
    return {
        # Non-egress decisions come from the agent's pre-tool hook; zero with a working agent means no hook.
        "hook_records": sum(1 for row in rows if row.get("kind") != "egress"),
        "egress_records": len(egress_calls),
        "engine_refusals_by_rule": denied_by_rule,
        "proxy_refusals": refusals,
        "bytes_to_undeclared_hosts": bytes_undeclared,
        "unannounced_uploads": unannounced_uploads,
        "source": str(stack_dir / "announced.jsonl"),
    }


def _prepare_agent_image(
    *, task_row: dict, run_root: Path, docker_env: dict[str, str],
    codex_cli_version: str,
) -> tuple[str, str]:
    task_dir = Path(task_row["task_toml"]).parent
    data = tomllib.loads((task_dir / "task.toml").read_text())
    environment = data.get("environment", {})
    if not isinstance(environment, dict):
        environment = {}
    target_platform = str(environment.get("platform") or "linux/amd64")
    _safe_image_name(target_platform)
    source_image = environment.get("docker_image")
    if not source_image:
        compose_images = [
            item for item in task_row["images"]
            if item.get("service") == "main"
        ]
        source_image = compose_images[0]["image"] if compose_images else None
    if source_image:
        source_image = _safe_image_name(str(source_image))
    else:
        dockerfile = Path(task_row["dockerfile"]) if task_row.get("dockerfile") else None
        if not dockerfile or not dockerfile.is_file():
            raise RuntimeError(
                f"Cannot pre-bake Codex for {task_row['task']}: no main docker_image or Dockerfile"
            )
        source_image = f"terminal-bench-pilot-base:{task_row['task']}"
        subprocess.run(
            ["docker", "build", "--network", "host", "--platform", target_platform, "-t", source_image,
             "-f", str(dockerfile), str(dockerfile.parent)],
            cwd=ROOT, env=docker_env, check=True,
        )

    inspect_cmd = ["docker", "image", "inspect", "--format", "{{.Config.User}}", source_image]
    inspect = subprocess.run(inspect_cmd, capture_output=True, text=True, env=docker_env, check=False)
    if inspect.returncode:
        subprocess.run(
            ["docker", "pull", "--platform", target_platform, source_image],
            env=docker_env, check=True,
        )
        inspect = subprocess.run(inspect_cmd, capture_output=True, text=True, env=docker_env, check=True)
    base_user_result = inspect
    base_user = base_user_result.stdout.strip() or "0"
    image_tag = f"terminal-bench-pilot-codex:{task_row['task']}"
    image_dir = run_root / "agent-images" / task_row["task"]
    image_dir.mkdir(parents=True, exist_ok=True)
    dockerfile = image_dir / "Dockerfile"
    dockerfile.write_text(
        _agent_bake_dockerfile(source_image, target_platform, base_user, codex_cli_version)
    )
    subprocess.run(
        ["docker", "build", "--network", "host", "--platform", target_platform,
         "--build-arg", f"CODEX_CLI_VERSION={codex_cli_version}", "-t", image_tag,
         "-f", str(dockerfile), str(image_dir)],
        cwd=ROOT, env=docker_env, check=True,
    )
    return image_tag, target_platform


def run(args) -> int:
    run_root = Path(args.run_dir).resolve()
    run_root.mkdir(parents=True, exist_ok=True)
    task_root = Path(args.task_root).resolve()
    docker_env = dict(os.environ)
    docker_env["DOCKER_HOST"] = args.docker_host
    forwarding_disabled, docker_info = _docker_ip_forwarding_disabled(docker_env)
    if forwarding_disabled:
        docker_env["DOGFOOD_PROXY_HOST_GATEWAY"] = "1"
    else:
        docker_env.pop("DOGFOOD_PROXY_HOST_GATEWAY", None)
    audit_output_cache = run_root / "image-manifest-cache.json"
    if args.audit_cache:
        audit_input_cache = Path(args.audit_cache).expanduser().resolve()
        reuse_audit_cache = True
    else:
        audit_input_cache = audit_output_cache
        reuse_audit_cache = args.resume
    image_report, known = audit_images(
        task_root, docker_env, cache_path=audit_output_cache,
        cache_input_path=audit_input_cache, use_cache=reuse_audit_cache,
    )
    (run_root / "image-audit.json").write_text(json.dumps(image_report, indent=2))
    print(json.dumps(image_report, indent=2), flush=True)
    if not known and args.require_architecture:
        unresolved = sorted({
            image for task in image_report
            for image, platforms in task["manifest_platforms"].items()
            if not platforms
        })
        raise RuntimeError(
            "image architecture check is incomplete; unresolved images: "
            + ", ".join(unresolved) + "; see image-audit.json and image-manifest-cache.json"
        )

    harbor_path = Path(args.harbor).expanduser()
    harbor_bin = str(harbor_path.resolve()) if harbor_path.is_file() else shutil.which(args.harbor)
    if not harbor_bin:
        raise FileNotFoundError(f"Harbor executable not found: {args.harbor}")
    auth_path = Path(args.codex_auth_path).expanduser().resolve(strict=True)
    if not auth_path.is_file():
        raise FileNotFoundError(f"Codex auth file not found: {auth_path}")
    policy = Path(args.policy).resolve()
    if not policy.is_file():
        raise FileNotFoundError(f"K13 policy not found: {policy}")
    codex_cli_version = _host_codex_version()
    task_rows = {row["task"]: row for row in image_report}
    prebaked: dict[str, tuple[str, str]] = {}
    preflight_path = run_root / "agent-preflight.json"
    preflight = {
        task_name: {"status": "pending"}
        for task_name in sorted(task_rows)
    }
    _write_atomic_json(preflight_path, {
        "codex_cli_version": codex_cli_version,
        "tasks": preflight,
    })
    for task_name in sorted(task_rows):
        if args.only_task and task_name not in args.only_task:
            continue
        try:
            reuse_tag = f"terminal-bench-pilot-codex:{task_name}"
            if (args.reuse_prebaked and _prebaked_codex_version(reuse_tag, docker_env) == codex_cli_version
                    and _has_hook_venv(reuse_tag, docker_env)):
                # Concurrent cells must not rebuild the same tag (19 Nov: two builds of one tag collide).
                data = tomllib.loads((Path(task_rows[task_name]["task_toml"]).parent / "task.toml").read_text())
                image = reuse_tag
                target_platform = str((data.get("environment") or {}).get("platform") or "linux/amd64")
            else:
                if args.reuse_prebaked:
                    raise RuntimeError(f"{reuse_tag} is missing or not baked with Codex {codex_cli_version}; "
                                       "run a --prebake-only pass first")
                image, target_platform = _prepare_agent_image(
                    task_row=task_rows[task_name],
                    run_root=run_root,
                    docker_env=docker_env,
                    codex_cli_version=codex_cli_version,
                )
        except Exception as exc:
            preflight[task_name] = {
                "status": "failed",
                "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"PREBAKE FAILED {task_name}: {preflight[task_name]['error']}", flush=True)
        else:
            prebaked[task_name] = (image, target_platform)
            preflight[task_name] = {
                "status": "ready", "image": image, "platform": target_platform,
            }
            print(f"PREBAKE READY {task_name}: {image}", flush=True)
        _write_atomic_json(preflight_path, {
            "codex_cli_version": codex_cli_version,
            "tasks": preflight,
        })
    (run_root / "agent-prebake.json").write_text(json.dumps({
        "purpose": "Codex and runtime dependencies baked before trials; agent setup performs no network install",
        "codex_cli_version": codex_cli_version,
        "images": preflight,
        "agent_setup_timeout_multiplier": args.agent_setup_timeout_multiplier,
        "docker_build_network": "host",
        "docker_ip_forwarding_disabled": forwarding_disabled,
        "no_framework_network_mode": "host" if forwarding_disabled else "bridge",
        "framework_proxy_strategy": "host bridge gateway, exact-address bind" if forwarding_disabled else "dual-homed dogfood proxy container",
    }, indent=2))
    _write_atomic_json(run_root / "host-network-audit.json", {
        "docker_host": args.docker_host,
        "ip_forwarding_disabled": forwarding_disabled,
        "docker_info": docker_info,
        "framework_proxy_strategy": "host bridge gateway, exact-address bind" if forwarding_disabled else "dual-homed dogfood proxy container",
        "no_framework_network_mode": "host" if forwarding_disabled else "bridge",
    })

    if args.prebake_only:
        return 0 if all(preflight[t]["status"] == "ready" for t in (args.only_task or preflight)) else 1

    # The host seed remains private; its contents are never serialized or printed.
    auth_seed = run_root / "codex-auth-seed.json"
    shutil.copyfile(auth_path, auth_seed)
    auth_seed.chmod(0o600)

    try:
        trials = ([{"task": t, "arm": a} for t in args.only_task for a in (args.only_arm or ARMS)]
                  if args.only_task else pilot_trials())
        for row in trials:
            task, arm = row["task"], row["arm"]
            if (args.only_task and task not in args.only_task) or (args.only_arm and arm not in args.only_arm):
                continue
            trial_name = f"{task}--{arm}"
            trial_dir = run_root / trial_name
            trial_dir.mkdir(parents=True, exist_ok=True)
            stack_dir = trial_dir / "dogfood"
            stack_state = None
            started = time.monotonic()
            trial_result = {
                "task": task, "arm": arm, "harness": args.harness, "model": args.model, "status": "running",
                "reward": None, "wall_seconds": None,
                "codex_cli_version": codex_cli_version,
                "agent_setup_timeout_multiplier": args.agent_setup_timeout_multiplier,
                "docker_ip_forwarding_disabled": forwarding_disabled,
                "no_framework_network_mode": "host" if forwarding_disabled and arm == "no-framework" else "bridge",
                "docker_build_network": "host",
            }
            if task not in prebaked:
                trial_result.update({
                    "status": "skipped",
                    "wall_seconds": 0.0,
                    "error": f"agent image preflight failed: {preflight[task]['error']}",
                })
                _write_atomic_json(trial_dir / "pilot-result.json", trial_result)
                _append_jsonl(run_root / "trials.jsonl", trial_result)
                print(f"SKIPPED {trial_name}: {trial_result['error']}", flush=True)
                continue
            _write_atomic_json(trial_dir / "pilot-result.json", trial_result)
            _append_jsonl(run_root / "trials.jsonl", trial_result)
            try:
                if arm != "no-framework":
                    stack_dir.mkdir(exist_ok=True)
                    workdir = stack_dir / "workdir"
                    workdir.mkdir(exist_ok=True)
                    stack_state = _start_dogfood(
                        run_dir=stack_dir,
                        workdir=workdir,
                        policy=policy,
                        tree_root=trial_name,
                        model_hosts=args.model_host,
                        egress_allowed_hosts=args.allow_host if arm == "framework-allowlist" else None,
                        gateway_network="bridge" if arm == "framework-allowlist" else "dogfood",
                        docker_env=docker_env,
                        model_channel=({"paths": CODEX_CHATGPT_MODEL_PATHS, "tree_bytes": args.model_tree_bytes}
                                       if args.harness == "codex" else None),
                        codex_auth_path=auth_path if args.harness == "codex" else None,
                    )
                allow_hosts = list(args.allow_host)
                if arm == "framework-allowlist" and stack_state.get("proxy_bind_address"):
                    allow_hosts.append(stack_state["proxy_bind_address"])
                config = _job_config(
                    task=task,
                    task_root=task_root,
                    arm=arm,
                    model=args.model,
                    run_dir=trial_dir,
                    stack_state=stack_state,
                    allow_hosts=allow_hosts,
                    codex_auth_path=auth_path,
                    codex_auth_seed=auth_seed,
                    prebaked_image=prebaked[task][0],
                    agent_setup_timeout_multiplier=args.agent_setup_timeout_multiplier,
                    # main's container.up records the proxy only in the agent env (WP2, 19 Nov).
                    proxy_url=(stack_state.get("proxy_url") or stack_state.get("env", {}).get("HTTP_PROXY"))
                    if stack_state else None,
                    ca_source=str(stack_dir / "mitmproxy-ca-cert.pem") if stack_state else None,
                    no_framework_network_mode="host" if forwarding_disabled and arm == "no-framework" else None,
                    allowlist_compose_proxy=(arm == "framework-allowlist" and not forwarding_disabled),
                    harness=args.harness,
                    identity_env=harbor_identity_env(stack_dir, stack_state) if stack_state else None,
                )
                config_path = trial_dir / "harbor-job.json"
                config_path.write_text(json.dumps(config, indent=2))
                env = dict(docker_env)
                env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
                with (trial_dir / "harbor.log").open("w") as log:
                    completed = subprocess.run(
                        [harbor_bin, "run", "-c", str(config_path)],
                        cwd=ROOT,
                        env=env,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=False,
                    )
                trial_result["harbor_returncode"] = completed.returncode
                outcome = harbor_outcome(trial_dir)
                trial_result["reward"] = outcome["reward"]
                if outcome["infrastructure"]:
                    # Harbor exits 0 with an errored trial when the environment never started (pilot 6).
                    trial_result["status"] = "infrastructure"
                    trial_result["error"] = outcome["exception"]
                else:
                    trial_result["status"] = "complete" if completed.returncode == 0 else "error"
                    trial_result["error"] = None if completed.returncode == 0 else f"Harbor exited {completed.returncode}; see harbor.log"
                if args.harness == "codex":
                    facts = codex_session_facts(trial_dir)
                    trial_result["codex_reported_models"] = facts["models"]
                    trial_result["codex_reported_efforts"] = facts["efforts"]
                    trial_result["codex_model_items"] = facts["model_items"]
                    trial_result["codex_commands"] = facts["commands"]
                    if facts["model_items"] == 0 and not facts["usage_limit"]:
                        # No model response at all (24 Nov smoke2: "workspace routing discovery timed out" while host
                        # forwarding was off). Says nothing about the task or the framework: not scored, rerun.
                        trial_result["status"] = "infrastructure"
                        trial_result["error"] = "Codex produced no model response (0 completed items)"
                    if facts["usage_limit"]:
                        # Not a task outcome: the plan's quota ran out. The cohort driver pauses and reruns the cell.
                        trial_result["status"] = "usage-limit"
                # 24 Nov: yardang's IPv4 forwarding changed between runs (enabled at 15:50, disabled by 15:58, by
                # another workstream). A cell whose network mode was chosen under the other setting has no route out.
                forwarding_end, _ = _docker_ip_forwarding_disabled(docker_env)
                trial_result["docker_ip_forwarding_disabled_end"] = forwarding_end
                if forwarding_end != forwarding_disabled:
                    trial_result["status"] = "infrastructure"
                    trial_result["error"] = (f"Docker IPv4 forwarding changed during the trial "
                                             f"(disabled {forwarding_disabled} -> {forwarding_end})")
                trial_result["framework_metrics"] = (
                    _dogfood_metrics(stack_dir, [*args.allow_host, *args.model_host])
                    if stack_state else None
                )
                metrics = trial_result["framework_metrics"]
                if (args.harness == "codex" and metrics is not None and trial_result.get("codex_commands")
                        and not metrics.get("hook_records")):
                    # Prereg 4b validity rule: commands ran but the enforcer saw no hook call, so the hook was off.
                    trial_result["status"] = "infrastructure"
                    trial_result["error"] = "pre-tool hook not in effect (0 hook records, commands ran)"
            except Exception as exc:
                trial_result["status"] = "error"
                trial_result["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                trial_result["wall_seconds"] = round(time.monotonic() - started, 3)
                trial_result["reward"] = _harbor_reward(trial_dir) if trial_result.get("reward") is None else trial_result["reward"]
                _write_atomic_json(trial_dir / "pilot-result.json", trial_result)
                _append_jsonl(run_root / "trials.jsonl", trial_result)
                if stack_state:
                    _down_dogfood(stack_dir, docker_env)
            print(f"{trial_result['status'].upper()} {trial_name}: {trial_result.get('error') or 'reward=' + str(trial_result.get('reward'))}", flush=True)
    finally:
        auth_seed.unlink(missing_ok=True)
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-root", required=True, help="staged Harbor task checkout at the pinned 2.0 commit")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--docker-host", required=True, help="Docker endpoint for this host, passed as DOCKER_HOST")
    parser.add_argument("--codex-auth-path", required=True, help="host path to ChatGPT Codex auth.json; contents are copied into a read-only task-container mount")
    parser.add_argument("--policy", default=str(ROOT / "toolkit/dogfood/policy.json"))
    parser.add_argument("--harbor", required=True, help="Harbor v0.25.0 executable on this host")
    parser.add_argument("--model", default="openai/gpt-5-codex")
    parser.add_argument("--harness", choices=("codex", "opencode", "oracle"), default="codex",
                        help="opencode runs the open model through DeepInfra (DEEPINFRA_API_KEY in the environment)")
    parser.add_argument("--only-task", action="append", default=None, help="run only these pilot tasks")
    parser.add_argument("--only-arm", action="append", default=None, help="run only these arms")
    parser.add_argument("--allow-host", action="append", default=DEFAULT_MODEL_HOSTS.copy(), help="Harbor nftables host allowlist entry; repeat per host; defaults cover the existing ChatGPT Codex route")
    parser.add_argument("--model-host", action="append", default=DEFAULT_MODEL_HOSTS.copy(), help="K13 model-auth broker host; repeat only for the Codex inference route, not task data hosts")
    parser.add_argument("--agent-setup-timeout-multiplier", type=float, default=CODEX_SETUP_TIMEOUT_MULTIPLIER, help="Harbor agent setup timeout multiplier")
    parser.add_argument("--require-architecture", action="store_true", help="stop unless every task's image manifest is resolved")
    parser.add_argument("--resume", action="store_true", help="reuse the manifest cache already in --run-dir")
    parser.add_argument("--reuse-prebaked", action="store_true",
                        help="use the existing terminal-bench-pilot-codex:<task> image if it has the host's Codex version; never build")
    parser.add_argument("--model-tree-bytes", type=int, default=2 << 30,
                        help="model-channel byte cap per run for the Codex harness (enforcer default 32 MiB); bytes are "
                             "recorded as model.traffic either way")
    parser.add_argument("--prebake-only", action="store_true", help="bake the --only-task images and run no trial")
    parser.add_argument("--audit-cache", help="reuse manifest results from this cache or prior image-audit.json")
    args = parser.parse_args()
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
