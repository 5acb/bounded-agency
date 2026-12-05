"""Standard-library configuration values shared with the Harbor adapters."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
REPO_CONTAINER = "/opt/practicum"
CA_CONTAINER = "/run/mitmproxy/mitmproxy-ca-cert.pem"
CODEX_AUTH_CONTAINER = "/tmp/codex-secrets/auth.json"
HOOK_CONTAINER = f"{REPO_CONTAINER}/toolkit/sandbox/hook_entry.py"
OPENCODE_PLUGIN_CONTAINER = f"{REPO_CONTAINER}/toolkit/dogfood/opencode-plugin"
# Loopback never leaves the task container, so it is not egress. Without this, a task's own local server
# (configure-git-webserver, git-multibranch, hf-model-inference: verifier curl to localhost) was sent to the K13
# proxy and refused as a private address (oracle, 24 Nov: 0.0 inside, 1.0 outside).
NO_PROXY_LOOPBACK = "localhost,127.0.0.1,::1,0.0.0.0"


def dogfood_agent_env(
    *, arm: str, enforcer_url: str = "http://enforcer.dogfood"
) -> dict[str, str]:
    """Environment for Harbor's task-container execs during agent phases."""
    proxy = "http://127.0.0.1:8080" if arm == "framework-allowlist" else "http://proxy.dogfood:8080"
    return {
        "DOGFOOD_ENFORCER": enforcer_url,
        "DOGFOOD_HOOK_ENTRY": HOOK_CONTAINER,
        "DOGFOOD_PYTHON": "/opt/dogfood-venv/bin/python",  # baked by run_pilot (cryptography for P1 proofs)
        "DOGFOOD_TREE_ROOT": "terminal-bench",
        "DOGFOOD_EPOCH": "0",
        "DOGFOOD_LEASE_EXPIRES": "4102444800",
        "DOGFOOD_LAUNCHER": "terminal-bench-pilot",
        "DOGFOOD_POLICY_OWNER": "Terminal-Bench pilot",
        "HTTP_PROXY": proxy,
        "HTTPS_PROXY": proxy,
        "http_proxy": proxy,
        "https_proxy": proxy,
        "NO_PROXY": NO_PROXY_LOOPBACK,
        "no_proxy": NO_PROXY_LOOPBACK,
        "CURL_CA_BUNDLE": CA_CONTAINER,
        "GIT_SSL_CAINFO": CA_CONTAINER,
        "PIP_CERT": CA_CONTAINER,
        "REQUESTS_CA_BUNDLE": CA_CONTAINER,
        "SSL_CERT_FILE": CA_CONTAINER,
        "NODE_EXTRA_CA_CERTS": CA_CONTAINER,
    }


def overlay_text(doc: dict[str, Any]) -> str:
    """The overlay as a compose file. `build: null` is rejected by Docker Compose 5.x ("services.main.build must
    be a string"; every Terminal-Bench trial failed at `compose up`, 4 and 19 Nov); the override that drops the
    task's build section is the YAML tag `!reset`. JSON is valid YAML flow syntax, so the tag is added to it."""
    return json.dumps(doc, indent=2).replace('"build": null', '"build": !reset null')
