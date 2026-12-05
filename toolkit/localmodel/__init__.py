"""Zero-cost local model provider: one llama.cpp server on yardang's GPU, shared by every bed.

`toolkit/localmodel/serve.sh start` runs llama-server (built from ~/ccr/llama.cpp into its own
`build-practicum/` directory) on 127.0.0.1 only, with an OpenAI-compatible API (/v1/chat/completions,
/v1/responses, /v1/models), tool calling through the model's own Jinja chat template, and parallel slots.
One server owns the GPU; other agents call it. See toolkit/README.md ("Local model provider").

Model names in the toolkit use the prefix `local/`, for example `local/qwen3.6-35b-a3b`. Such a model costs
$0 and never touches the DeepInfra ledger (~/.config/practicum/deepinfra-spend.json): callers check
`is_local(model)` before opening the ledger.

The server requires a bearer key (C2.4, as for DeepInfra): a sandboxed subject holds only the placeholder
and the host-side adapter (responses_shim.py) swaps in the real key, so an agent that reaches the server
through the egress proxy cannot use it directly. The key lives in ~/.config/practicum/local-llm.key (0600),
which the container backend never mounts.

Standard library only.
"""
from __future__ import annotations

import json
import os
import urllib.request

HOST = "127.0.0.1"
PORT = int(os.environ.get("PRACTICUM_LOCAL_LLM_PORT", "18080"))
BASE_URL = f"http://{HOST}:{PORT}/v1"
KEY_FILE = os.path.expanduser("~/.config/practicum/local-llm.key")
STATE_FILE = os.path.expanduser("~/.config/practicum/local-llm.json")  # written by serve.sh: model, slots, ctx
PREFIX = "local/"
MODELS_DIR = "~/ccr/models"
# alias -> GGUF file. The served alias is what clients pass as the model name (without the prefix).
MODELS = {
    "qwen3.6-35b-a3b": "Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf",
    "gemma-4-26b-a4b": "gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf",
    "qwen3.5-9b": "Qwen3.5-9B-UD-Q4_K_XL.gguf",
}
ZERO_COST = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
ZERO_PRICE = {"in": 0.0, "cached": 0.0, "out": 0.0}  # run.py's per-1M-token price shape


def is_local(model: str | None) -> bool:
    return bool(model) and model.startswith(PREFIX)


def alias(model: str) -> str:
    return model.removeprefix(PREFIX)


def api_key() -> str:
    with open(KEY_FILE, encoding="utf-8") as f:
        return f.read().strip()


def state() -> dict:
    """What serve.sh last started (alias, slots, per-slot context); {} if never started."""
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def served_model(timeout: float = 5.0) -> str | None:
    """The alias the running server reports on /v1/models, or None if it is down."""
    req = urllib.request.Request(BASE_URL + "/models", headers={"Authorization": f"Bearer {api_key()}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as r:
            data = json.loads(r.read())
    except OSError:
        return None
    ids = [m.get("id") for m in data.get("data", [])]
    return ids[0] if ids else None


def require_served(model: str) -> None:
    """Fail before an episode starts if the server is down or serves a different model."""
    got = served_model()
    if got != alias(model):
        raise SystemExit(f"local model server at {BASE_URL} serves {got!r}, not {alias(model)!r}; "
                         f"start it with toolkit/localmodel/serve.sh start {alias(model)}")
