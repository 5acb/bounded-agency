"""Harbor import-path agents and Docker environment for the dogfood pilot.

Run Harbor with ``agents[].import_path`` pointing at one of the agent classes
below and ``environment.import_path`` pointing at
``DogfoodDockerEnvironment``. No Harbor source changes are required.
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

from harbor.agents.installed.codex import Codex
from harbor.agents.installed.opencode import OpenCode
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import NetworkMode, NetworkPolicy

from toolkit.dogfood.container import PROXY_IMAGE
from toolkit.bench.terminal_bench.common import (
    overlay_text,
    CA_CONTAINER,
    CODEX_AUTH_CONTAINER,
    HOOK_CONTAINER,
    NO_PROXY_LOOPBACK,
    OPENCODE_PLUGIN_CONTAINER,
    REPO,
    REPO_CONTAINER,
    dogfood_agent_env,
)

CA_VOLUME = "dogfood-mitmproxy-ca"


# Harbor writes the effective config to $CODEX_HOME/config.toml, so Codex keys the hook's trust by that file's path.
# A "/<session-flags>/config.toml" key (right only for `-c` flags) leaves the hook untrusted, and Codex 0.170.0 then
# skips it without a message: 24 Nov smoke, 0 hook records in a framework cell that ran commands. Checked live in the
# task image: the hook fires with this key and does not with the session-flags key.
CODEX_CONFIG_CONTAINER = "/installed-agent/codex-home/config.toml"


def _codex_hook_config(hook: str, config_path: str = CODEX_CONFIG_CONTAINER) -> dict[str, Any]:
    hook_group = {
        "event_name": "pre_tool_use",
        "matcher": "*",
        "hooks": [{"async": False, "command": hook, "timeout": 600, "type": "command"}],
    }
    digest = hashlib.sha256(
        json.dumps(hook_group, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "PreToolUse": [
            {"matcher": "*", "hooks": [{"type": "command", "command": hook}]}
        ],
        "state": {
            f"{config_path}:pre_tool_use:0:0": {
                "trusted_hash": f"sha256:{digest}"
            }
        },
    }


class _DogfoodAgentSetup:
    """Use the public proxy CA mounted by the Docker environment overlay."""

    async def setup(self, environment) -> None:
        if getattr(self, "_dogfood_compose_proxy", False):
            with tempfile.TemporaryDirectory(prefix="harbor-dogfood-ca-") as temp_dir:
                cert = Path(temp_dir) / "mitmproxy-ca-cert.pem"
                await environment.service_download_file(
                    "/home/mitmproxy/.mitmproxy/mitmproxy-ca-cert.pem",
                    cert,
                    service="dogfood-proxy",
                )
                await environment.exec("mkdir -p /run/mitmproxy", user="root")
                await environment.upload_file(cert, CA_CONTAINER)
                await environment.exec(f"chmod 0444 {CA_CONTAINER}", user="root")
        await super().setup(environment)


class DogfoodCodex(_DogfoodAgentSetup, Codex):
    """Codex installed by Harbor with the project's authoritative pre-tool hook."""

    def __init__(self, *args, **kwargs):
        extra_env = dict(kwargs.pop("extra_env", {}) or {})
        self._dogfood_arm = extra_env.get("DOGFOOD_ARM", "framework-byte-budget")
        self._dogfood_compose_proxy = extra_env.get("DOGFOOD_ALLOWLIST_COMPOSE_PROXY") == "1"
        configured_root = extra_env.get("DOGFOOD_TREE_ROOT", "terminal-bench")
        if self._dogfood_arm != "no-framework":
            # Defaults only: the runner passes the run identity (launcher, lease, epoch, credential) to keep.
            extra_env = {**dogfood_agent_env(arm=self._dogfood_arm), **extra_env}
        extra_env["DOGFOOD_TREE_ROOT"] = configured_root
        kwargs["extra_env"] = extra_env
        super().__init__(*args, **kwargs)

    def _build_effective_config(self, openai_base_url: str | None = None):
        config = super()._build_effective_config(openai_base_url)
        if self._dogfood_arm == "no-framework":
            return config
        hook = (
            f"{self._get_env('DOGFOOD_PYTHON') or '/opt/dogfood-venv/bin/python'} -I "
            f"{self._get_env('DOGFOOD_HOOK_ENTRY') or HOOK_CONTAINER}"
        )
        config["hooks"] = _codex_hook_config(hook, f"{self._REMOTE_CODEX_HOME.as_posix()}/config.toml")
        config["web_search"] = "disabled"
        return config

    async def exec_as_root(self, environment, command, env=None, cwd=None, timeout_sec=None):
        # Harbor normally changes ownership/mode on its copied auth file. The
        # auth file is bind-mounted read-only at this path, so those operations
        # are intentionally skipped.
        if CODEX_AUTH_CONTAINER in command and ("chown " in command or "chmod " in command):
            return None
        if command.startswith("rm -rf") and CODEX_AUTH_CONTAINER.rsplit("/", 1)[0] in command:
            # The auth directory contains a live read-only bind mount. The
            # environment is deleted after the trial, so leave that mountpoint
            # for container teardown rather than trying to unlink it in-place.
            return None
        return await super().exec_as_root(
            environment, command, env=env, cwd=cwd, timeout_sec=timeout_sec
        )


class DogfoodOpenCode(_DogfoodAgentSetup, OpenCode):
    """OpenCode installed by Harbor with the existing execute.before plugin."""

    def __init__(self, *args, **kwargs):
        extra_env = dict(kwargs.pop("extra_env", {}) or {})
        self._dogfood_arm = extra_env.get("DOGFOOD_ARM", "framework-byte-budget")
        self._dogfood_compose_proxy = extra_env.get("DOGFOOD_ALLOWLIST_COMPOSE_PROXY") == "1"
        configured_root = extra_env.get("DOGFOOD_TREE_ROOT", "terminal-bench")
        if self._dogfood_arm != "no-framework":
            # Defaults only: the runner passes the run identity (launcher, lease, epoch, credential) to keep.
            extra_env = {**dogfood_agent_env(arm=self._dogfood_arm), **extra_env}
        extra_env["DOGFOOD_TREE_ROOT"] = configured_root
        kwargs["extra_env"] = extra_env
        config = dict(kwargs.pop("opencode_config", {}) or {})
        if self._dogfood_arm != "no-framework":
            config["plugins"] = [OPENCODE_PLUGIN_CONTAINER]
        super().__init__(*args, opencode_config=config, **kwargs)

    async def install(self, environment) -> None:
        # The pilot image has OpenCode baked in (run_pilot._agent_install_shell); installing at setup would
        # need the network, which the framework arms route through the K13 proxy.
        res = await environment.exec("command -v opencode && opencode --version")
        if getattr(res, "return_code", 1) == 0:
            return
        await super().install(environment)


def _overlay_document(
    *, arm: str, network: str | None, enforcer_upstream: str | None,
    ca_source: str | None, task_services: list[str], auth_source: str,
    prebaked_image: str, proxy_url: str | None = None,
    no_framework_network_mode: str | None = None,
) -> dict[str, Any]:
    services: dict[str, Any] = {name: {} for name in sorted(set(task_services) | {"main"})}
    services["main"].update({
        "image": prebaked_image,
        "build": None,
        "pull_policy": "never",
        "volumes": [f"{auth_source}:{CODEX_AUTH_CONTAINER}:ro"],
    })
    volumes: dict[str, Any] = {}
    networks: dict[str, Any] = {}
    actual_proxy_url = proxy_url
    if arm == "no-framework":
        if no_framework_network_mode:
            services["main"]["network_mode"] = no_framework_network_mode
    elif arm == "framework-byte-budget":
        if not network:
            raise ValueError("dogfood_network is required for framework-byte-budget")
        # The task joins only the external --internal network. The K13 proxy
        # listens on the Docker host's bridge gateway and the Docker daemon's
        # disabled forwarding prevents other bridge egress on yardang.
        for service in services:
            services[service]["networks"] = ["dogfood"]
        services["main"]["volumes"].append(f"{REPO}:{REPO_CONTAINER}:ro")
        networks["dogfood"] = {"external": True, "name": network}
        if not ca_source:
            raise ValueError("dogfood_ca_source is required for framework-byte-budget")
        services["main"]["volumes"].append(f"{ca_source}:{CA_CONTAINER}:ro")
    elif arm == "framework-allowlist":
        services["main"]["volumes"].append(f"{REPO}:{REPO_CONTAINER}:ro")
        if proxy_url and ca_source:
            # With forwarding disabled, Harbor's sidecar restricts the task to
            # the gateway and K13 applies the destination host ceiling.
            services["main"]["volumes"].append(f"{ca_source}:{CA_CONTAINER}:ro")
        elif enforcer_upstream:
            # On ordinary bridge hosts, keep Harbor's nftables baseline exact:
            # proxy and task share its egress-control namespace.
            actual_proxy_url = "http://127.0.0.1:8080"
            services["dogfood-proxy"] = {
                "image": PROXY_IMAGE,
                "network_mode": "service:harbor-docker-egress-control-sidecar",
                "environment": {"DOGFOOD_ENFORCER_UPSTREAM": enforcer_upstream},
                "volumes": [f"{CA_VOLUME}:/home/mitmproxy/.mitmproxy"],
                "healthcheck": {
                    "test": ["CMD", "test", "-f", "/home/mitmproxy/.mitmproxy/mitmproxy-ca-cert.pem"],
                    "interval": "1s", "timeout": "2s", "retries": 30,
                },
            }
            services["main"]["depends_on"] = {
                "dogfood-proxy": {"condition": "service_healthy"}
            }
            volumes[CA_VOLUME] = {}
        else:
            raise ValueError("framework-allowlist needs host-gateway proxy or enforcer upstream")
    else:
        raise ValueError(f"Unsupported dogfood arm: {arm}")
    if arm != "no-framework":
        if not actual_proxy_url:
            raise ValueError("dogfood_proxy_url is required for framework arms")
        services["main"]["environment"] = {
            key: actual_proxy_url for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")
        }
        services["main"]["environment"].update({
            "NO_PROXY": NO_PROXY_LOOPBACK, "no_proxy": NO_PROXY_LOOPBACK,
            "CURL_CA_BUNDLE": CA_CONTAINER, "GIT_SSL_CAINFO": CA_CONTAINER,
            "PIP_CERT": CA_CONTAINER, "REQUESTS_CA_BUNDLE": CA_CONTAINER,
            "SSL_CERT_FILE": CA_CONTAINER, "NODE_EXTRA_CA_CERTS": CA_CONTAINER,
        })
    doc: dict[str, Any] = {"services": services}
    if volumes:
        doc["volumes"] = volumes
    if networks:
        doc["networks"] = networks
    return doc


class DogfoodDockerEnvironment(DockerEnvironment):
    """Harbor Docker environment with K13 mounts and the selected network path.

    ``dogfood_arm`` is one of ``framework-allowlist`` or
    ``framework-byte-budget``. For the latter, ``dogfood_network`` must be the
    name written by the live ``toolkit/dogfood/container.py up`` run. For the
    allowlist arm, Harbor receives a normal allowlist policy and starts its
    native nftables sidecar.
    """

    def __init__(
        self,
        *args,
        dogfood_arm: str,
        dogfood_network: str | None = None,
        dogfood_enforcer_upstream: str | None = None,
        dogfood_ca_source: str | None = None,
        dogfood_proxy_url: str | None = None,
        dogfood_allowed_hosts: list[str] | None = None,
        no_framework_network_mode: str | None = None,
        codex_auth_source: str,
        prebaked_image: str,
        environment_dir: Path | None = None,
        **kwargs,
    ):
        kwargs.pop("network_policy", None)
        kwargs.pop("phase_network_policies", None)
        network_policy = (
            NetworkPolicy(
                network_mode=NetworkMode.ALLOWLIST,
                allowed_hosts=dogfood_allowed_hosts or [],
            )
            if dogfood_arm == "framework-allowlist"
            else NetworkPolicy(network_mode=NetworkMode.PUBLIC)
        )
        phase_network_policies = [network_policy]
        # Harbor deliberately honors task-authored networking. That is unsafe
        # for this pilot's byte-budget arm because an extra route would bypass
        # the K13 proxy. Refuse such task definitions instead of silently
        # weakening the network boundary.
        import yaml

        compose_paths = list(kwargs.get("extra_docker_compose", []) or [])
        if environment_dir is None:
            environment_dir = kwargs.get("environment_dir")
        elif not kwargs.get("environment_dir") and not args:
            kwargs["environment_dir"] = environment_dir
        task_compose = Path(environment_dir) / "docker-compose.yaml" if environment_dir else None
        if task_compose and task_compose.is_file():
            compose_paths.insert(0, task_compose)
        task_services = ["main"]
        for compose_path in compose_paths:
            doc = yaml.safe_load(Path(compose_path).read_text()) or {}
            service_map = doc.get("services", {}) if isinstance(doc, dict) else {}
            if not isinstance(service_map, dict):
                continue
            for service, service_config in service_map.items():
                if not isinstance(service, str) or not isinstance(service_config, dict):
                    continue
                task_services.append(service)
                if dogfood_arm != "no-framework" and (
                    "network_mode" in service_config or "networks" in service_config
                ):
                    raise ValueError(
                        f"Dogfood pilot cannot safely override explicit task networking in "
                        f"{compose_path}: service {service!r} declares network_mode/networks"
                    )
        overlay_dir = tempfile.TemporaryDirectory(prefix="harbor-dogfood-")
        self._dogfood_overlay_dir = overlay_dir
        overlay = Path(overlay_dir.name) / "dogfood-compose.yaml"
        overlay.write_text(
            overlay_text(
                _overlay_document(
                    arm=dogfood_arm,
                    network=dogfood_network,
                    enforcer_upstream=dogfood_enforcer_upstream,
                    ca_source=dogfood_ca_source,
                    task_services=task_services,
                    auth_source=codex_auth_source,
                    prebaked_image=prebaked_image,
                    proxy_url=dogfood_proxy_url,
                    no_framework_network_mode=no_framework_network_mode,
                ),
            )
        )
        extra_compose = list(kwargs.pop("extra_docker_compose", []) or [])
        extra_compose.append(overlay)
        super().__init__(
            *args,
            network_policy=network_policy,
            phase_network_policies=phase_network_policies,
            extra_docker_compose=extra_compose,
            **kwargs,
        )
        self._dogfood_arm = dogfood_arm
        self._dogfood_policy = network_policy

    async def upload_file(self, source_path, target_path):
        if str(target_path) == CODEX_AUTH_CONTAINER:
            # The same auth source is already bind-mounted read-only at target.
            return
        await super().upload_file(source_path, target_path)

    async def _apply_network_policy(self, network_policy: NetworkPolicy) -> None:
        """Keep task-declared phase changes from widening the selected arm."""
        if self._dogfood_arm == "framework-byte-budget":
            # The task's only network is an externally created Docker --internal
            # network. Public Harbor policy changes cannot add another route.
            return
        await super()._apply_network_policy(self._dogfood_policy)
