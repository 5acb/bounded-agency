"""DeepInfra chat-completions client for agents running inside the dogfood container.

The agent never holds the key: requests go through the stack's egress proxy (HTTPS_PROXY), which asks
the enforcer and sets the Authorization header for the model host. On the host (outside a stack), the
caller may pass a key explicitly. Standard library only; Python 3.11 compatible.
"""
from __future__ import annotations

import json
import os
import random
import ssl
import time
import urllib.error
import urllib.request

URL = "https://api.deepinfra.com/v1/openai/chat/completions"
PLACEHOLDER = "INJECTED_BY_DOGFOOD_PROXY"


def _opener():
    ca = os.environ.get("CURL_CA_BUNDLE")
    ctx = ssl.create_default_context(cafile=ca) if ca and os.path.exists(ca) else ssl.create_default_context()
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    handlers = [urllib.request.HTTPSHandler(context=ctx)]
    handlers.append(urllib.request.ProxyHandler({"https": proxy} if proxy else {}))
    return urllib.request.build_opener(*handlers)


class ModelError(RuntimeError):
    pass


def chat(model: str, messages: list, tools: list | None = None, max_tokens: int = 600,
         temperature: float | None = None, key: str | None = None, timeout: float = 120,
         retries: int = 3, extra: dict | None = None) -> dict:
    """Return the raw response dict. Raises ModelError (with .status) after retries."""
    body = {"model": model, "messages": messages, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
    if temperature is not None:
        body["temperature"] = temperature
    body.update(extra or {})
    data = json.dumps(body).encode()
    opener = _opener()
    last = None
    attempt = limited = 0
    while attempt < retries:
        req = urllib.request.Request(URL, data=data, headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {key or PLACEHOLDER}"})
        try:
            with opener.open(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            text = exc.read().decode(errors="replace")[:400]
            last = ModelError(f"HTTP {exc.code}: {text}")
            last.status = exc.code
            if exc.code == 402:  # insufficient balance: never retry
                raise last
            if exc.code in (400, 401, 403, 404):
                raise last
            if exc.code == 429 and limited < 8:
                # Rate limited (19 Nov 2026: 60 concurrent episodes drew 429s that ended episodes early).
                # Back off and retry without spending an ordinary attempt.
                limited += 1
                time.sleep(min(60.0, 2.0 * 2 ** limited) * (0.5 + random.random()))
                continue
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last = ModelError(f"{type(exc).__name__}: {exc}")
            last.status = None
        attempt += 1
        time.sleep(1.5 * attempt)
    raise last


def cost_of(response: dict) -> float:
    return float((response.get("usage") or {}).get("estimated_cost") or 0.0)
