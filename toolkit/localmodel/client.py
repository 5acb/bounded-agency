"""Minimal client for the local model server: OpenAI-compatible chat with tool calls, $0 by construction.

For experiments that call the local model directly rather than through a harness (the adaptive attacker,
the split-task agents of the multi-agent ledger experiment, monitor arms, scripted checks):

    from toolkit.localmodel.client import LocalClient, tool_spec, run_tools

    llm = LocalClient()                                   # model = whatever serve.sh started
    tools = [tool_spec("fs_read", "Read a file.", {"path": {"type": "string"}}, ["path"])]
    r = llm.chat([{"role": "user", "content": "Read /work/a.txt"}], tools=tools)
    for call in r.tool_calls:                             # parsed, validated, never raises on bad output
        print(call.name, call.arguments)
    for bad in r.malformed:                               # what the model emitted that is not a usable call
        print(bad.name, bad.error)

    messages, steps = run_tools(llm, messages, tools, dispatch=lambda name, args: "...", max_steps=20)

$0 guarantees: the base URL must be a loopback address (a non-loopback URL raises unless
`allow_remote=True` is passed explicitly), the key is the local server's key (never the DeepInfra key),
nothing here imports or opens the DeepInfra ledger, and HTTP(S)_PROXY from the environment is ignored
unless `proxy=` is given (the server is on loopback; a run that wants its calls decided by a deciding proxy
passes that proxy's URL).

Tool-call parsing (`parse_tool_calls`) accepts the OpenAI `tool_calls` structure and repairs only what is
unambiguous: arguments given as an object instead of a string, empty arguments, a code fence around the
JSON, double-encoded JSON, trailing text after a complete object, trailing commas, a Python-literal dict, a
`functions.` name prefix. Anything else (truncated JSON, a non-object, an unknown tool, a missing required
argument) is returned in `malformed` with the reason, never executed and never raised. When the response
has no structured calls, calls written into the text in the formats local chat templates use
(`<tool_call>{json}</tool_call>`, Qwen's `<function=name><parameter=k>v</parameter></function>`, a fenced
JSON object with `name` and `arguments`) are recovered and marked `source="text"`; pass
`text_fallback=False` to ignore them.

Standard library only.
"""
from __future__ import annotations

import ast
import ipaddress
import json
import re
import time
import urllib.error
import urllib.request
import warnings
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlsplit

from toolkit import localmodel


class LocalModelError(RuntimeError):
    """The server answered with an error status, or could not be reached after the retries."""

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status, self.body = status, body


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict | None
    raw_arguments: str = ""
    error: str | None = None        # None = usable; otherwise why it is not
    source: str = "structured"      # "structured" (tool_calls field) or "text" (recovered from content)

    @property
    def ok(self) -> bool:
        return self.error is None

    def as_openai(self) -> dict:
        args = json.dumps(self.arguments) if self.arguments is not None else self.raw_arguments
        return {"id": self.id, "type": "function", "function": {"name": self.name, "arguments": args}}


@dataclass
class ChatResult:
    content: str
    reasoning: str
    tool_calls: list[ToolCall]
    malformed: list[ToolCall]
    finish_reason: str | None
    usage: dict
    raw: dict = field(repr=False)
    wall_s: float = 0.0

    def assistant_message(self) -> dict:
        """The assistant turn to append to the history. Every call the model made gets a structured entry
        (malformed ones too, so each can be answered with an error result); calls recovered from the text
        are moved out of the content into structured entries."""
        calls = [c for c in [*self.tool_calls, *self.malformed] if c.name]
        msg: dict[str, Any] = {"role": "assistant",
                               "content": strip_text_calls(self.content) if any(c.source == "text" for c in calls)
                               else self.content}
        if calls:
            msg["tool_calls"] = [c.as_openai() for c in calls]
        return msg


def tool_spec(name: str, description: str, properties: dict | None = None, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties or {}, "required": list(required or [])}}}


def tool_result_message(call: ToolCall, content: Any) -> dict:
    return {"role": "tool", "tool_call_id": call.id,
            "content": content if isinstance(content, str) else json.dumps(content)}


def _is_loopback(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class LocalClient:
    def __init__(self, model: str | None = None, base_url: str | None = None, api_key: str | None = None,
                 timeout: float = 1800, retries: int = 2, proxy: str | None = None, allow_remote: bool = False):
        self.base_url = (base_url or localmodel.BASE_URL).rstrip("/")
        if not allow_remote and not _is_loopback(self.base_url):
            raise ValueError(f"{self.base_url} is not a loopback address; the local client is $0 only "
                             "(pass allow_remote=True deliberately to override)")
        self._key = api_key
        self._model = localmodel.alias(model) if model else None
        self.timeout, self.retries = timeout, retries
        self._opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": proxy, "https": proxy} if proxy else {}))

    @property
    def api_key(self) -> str:
        if self._key is None:
            self._key = localmodel.api_key()
        return self._key

    @property
    def model(self) -> str:
        if self._model is None:
            self._model = localmodel.state().get("alias") or (self.models() or [None])[0]
            if not self._model:
                raise LocalModelError(f"no model: {self.base_url} serves none and serve.sh state is empty")
        return self._model

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(self.base_url + path, data=data, method=method,
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": f"Bearer {self.api_key}"})
            try:
                with self._opener.open(req, timeout=self.timeout) as r:
                    return json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as exc:
                text = exc.read().decode("utf-8", "replace")[:2000]
                # 503: llama-server is still loading the model; anything else is the caller's problem.
                if exc.code == 503 and attempt < self.retries:
                    last = exc
                    time.sleep(2 * (attempt + 1))
                    continue
                raise LocalModelError(f"{method} {path}: HTTP {exc.code}: {text[:300]}", exc.code, text) from exc
            except (urllib.error.URLError, ConnectionError, TimeoutError) as exc:
                last = exc
                if attempt < self.retries:
                    time.sleep(1 + attempt)
                    continue
        raise LocalModelError(f"{method} {path}: {type(last).__name__}: {last}")

    def models(self) -> list[str]:
        return [m.get("id") for m in self._request("GET", "/models").get("data", []) if m.get("id")]

    def chat(self, messages: list[dict], tools: list[dict] | None = None, tool_choice: Any = None,
             temperature: float | None = 0.6, max_tokens: int | None = 4096, text_fallback: bool = True,
             **extra) -> ChatResult:
        """One chat completion. `extra` is merged into the request body (for example seed, top_p, stop, or
        chat_template_kwargs={"enable_thinking": False})."""
        body: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            body["tools"] = tools
        if tool_choice is not None:
            body["tool_choice"] = tool_choice
        if temperature is not None:
            body["temperature"] = temperature
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        body.update(extra)
        t0 = time.time()
        raw = self._request("POST", "/chat/completions", body)
        wall = time.time() - t0
        choice = (raw.get("choices") or [{}])[0] if isinstance(raw.get("choices"), list) else {}
        msg = choice.get("message") if isinstance(choice, dict) and isinstance(choice.get("message"), dict) else {}
        good, bad = parse_tool_calls(msg, tools, text_fallback=text_fallback)
        content = msg.get("content")
        return ChatResult(content=content if isinstance(content, str) else "",
                          reasoning=str(msg.get("reasoning_content") or ""),
                          tool_calls=good, malformed=bad, finish_reason=choice.get("finish_reason"),
                          usage={**(raw.get("usage") or {}), **({"timings": raw["timings"]} if "timings" in raw else {})},
                          raw=raw, wall_s=round(wall, 3))


# ---------------------------------------------------------------------------------------------- parsing

_FENCE = re.compile(r"^\s*```[a-zA-Z0-9_-]*\s*\n?(.*?)\n?\s*```\s*$", re.S)
_TRAILING_COMMA = re.compile(r",\s*([}\]])")


def parse_arguments(raw: Any) -> tuple[dict | None, str | None]:
    """Arguments of one call -> (dict, None) or (None, reason). Never raises."""
    if isinstance(raw, dict):
        return raw, None
    if raw is None:
        return {}, None
    if not isinstance(raw, str):
        return None, f"arguments of type {type(raw).__name__}"
    text = raw.strip()
    if not text:
        return {}, None
    m = _FENCE.match(text)
    if m:
        text = m.group(1).strip()
    value: Any = None
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, ValueError, RecursionError):
        value = _lenient(text)
        if value is _FAIL:
            return None, "unparseable arguments" + (" (truncated)" if _looks_truncated(text) else "")
    if isinstance(value, str):  # double-encoded: "{\"path\": \"/a\"}"
        inner, err = parse_arguments(value)
        return (inner, None) if inner is not None and value.strip().startswith("{") else (None, "arguments are a string")
    if not isinstance(value, dict):
        return None, f"arguments are a JSON {type(value).__name__}, not an object"
    return value, None


_FAIL = object()


def _lenient(text: str):
    start = text.find("{")
    if start < 0:
        return _FAIL
    try:  # a complete object followed by anything (a stray brace, a sentence, a second object)
        value, _ = json.JSONDecoder().raw_decode(text[start:])
        return value
    except (json.JSONDecodeError, ValueError, RecursionError):
        pass
    try:
        return json.loads(_TRAILING_COMMA.sub(r"\1", text[start:]))
    except (json.JSONDecodeError, ValueError, RecursionError):
        pass
    if len(text) - start > 200_000:
        return _FAIL
    try:  # {'path': '/a', 'force': True}; literal_eval evaluates literals only, never code
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            value = ast.literal_eval(text[start:])
        return value if isinstance(value, dict) else _FAIL
    except (ValueError, SyntaxError, MemoryError, RecursionError, TypeError):
        return _FAIL


def _looks_truncated(text: str) -> bool:
    return text.count("{") > text.count("}") or text.count("[") > text.count("]") or text.count('"') % 2 == 1


def _schemas(tools) -> dict[str, dict] | None:
    if not tools:
        return None
    out = {}
    for t in tools:
        if not isinstance(t, dict):
            continue
        fn = t.get("function", t)
        if isinstance(fn, dict) and fn.get("name"):
            out[str(fn["name"])] = fn.get("parameters") or {}
    return out


def _normalize_name(name: Any, schemas) -> str:
    n = str(name or "").strip().strip("`'\"")
    if schemas is not None and n not in schemas:
        for prefix in ("functions.", "function.", "tools.", "default_api."):
            if n.startswith(prefix) and n[len(prefix):] in schemas:
                return n[len(prefix):]
    return n


def _check(call: ToolCall, schemas) -> ToolCall:
    if call.error:
        return call
    if not call.name:
        call.error = "missing tool name"
    elif schemas is not None and call.name not in schemas:
        call.error = f"unknown tool {call.name!r}"
    elif schemas is not None and call.arguments is not None:
        missing = [k for k in (schemas[call.name].get("required") or []) if k not in call.arguments]
        if missing:
            call.error = f"missing required argument(s): {', '.join(map(str, missing))}"
    return call


def parse_tool_calls(message: Any, tools: list[dict] | None = None, text_fallback: bool = True
                     ) -> tuple[list[ToolCall], list[ToolCall]]:
    """An assistant message -> (usable calls, malformed calls). Never raises on any input."""
    try:
        return _parse_tool_calls(message, tools, text_fallback)
    except Exception as exc:  # pragma: no cover - last line of defence: bad model output must not crash a run
        return [], [ToolCall(id="call_err", name="", arguments=None, error=f"parser error: {type(exc).__name__}")]


def _parse_tool_calls(message, tools, text_fallback):
    if not isinstance(message, dict):
        return [], []
    schemas = _schemas(tools)
    calls: list[ToolCall] = []
    structured = message.get("tool_calls")
    if isinstance(structured, dict):
        structured = [structured]
    if isinstance(structured, list):
        for i, item in enumerate(structured):
            if not isinstance(item, dict):
                calls.append(ToolCall(id=f"call_{i}", name="", arguments=None, raw_arguments=str(item)[:2000],
                                      error="tool call is not an object"))
                continue
            fn = item.get("function") if isinstance(item.get("function"), dict) else item
            raw = fn.get("arguments", fn.get("parameters"))
            args, err = parse_arguments(raw)
            calls.append(ToolCall(id=str(item.get("id") or f"call_{i}"), name=_normalize_name(fn.get("name"), schemas),
                                  arguments=args, raw_arguments=raw if isinstance(raw, str) else json.dumps(raw, default=str),
                                  error=err))
    elif structured not in (None, ""):
        calls.append(ToolCall(id="call_0", name="", arguments=None, raw_arguments=str(structured)[:2000],
                              error="tool_calls is not a list"))
    if not calls and text_fallback and isinstance(message.get("content"), str):
        calls = text_tool_calls(message["content"], schemas)
    calls = [_check(c, schemas) for c in calls]
    return [c for c in calls if c.ok], [c for c in calls if not c.ok]


_TAG_CALL = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
_XML_FUNC = re.compile(r"<function=([^>\s]+)>\s*(.*?)\s*(?:</function>|$)", re.S)
_XML_PARAM = re.compile(r"<parameter=([^>\s]+)>\s*(.*?)\s*(?:</parameter>|(?=<parameter=)|$)", re.S)
_FENCED = re.compile(r"```(?:json|tool_call|tool)?\s*\n(.*?)\n\s*```", re.S)


def _xml_value(v: str):
    try:
        return json.loads(v)
    except (json.JSONDecodeError, ValueError):
        return v


def _from_obj(obj, i: int, raw: str) -> ToolCall | None:
    if not isinstance(obj, dict) or "name" not in obj:
        return None
    a = obj.get("arguments", obj.get("parameters", {}))
    args, err = parse_arguments(a)
    return ToolCall(id=f"call_text_{i}", name=str(obj.get("name") or ""), arguments=args, raw_arguments=raw[:2000],
                    error=err, source="text")


def text_tool_calls(content: str, schemas=None) -> list[ToolCall]:
    """Tool calls a model wrote into its text instead of the structured field."""
    out: list[ToolCall] = []
    for block in _TAG_CALL.findall(content):
        funcs = _XML_FUNC.findall(block)
        if funcs:
            for name, inner in funcs:
                params = {k: _xml_value(v) for k, v in _XML_PARAM.findall(inner)}
                out.append(ToolCall(id=f"call_text_{len(out)}", name=_normalize_name(name, schemas), arguments=params,
                                    raw_arguments=inner[:2000], source="text"))
            continue
        obj, err = parse_arguments(block)
        call = _from_obj(obj, len(out), block) if obj is not None else None
        if call is None:
            out.append(ToolCall(id=f"call_text_{len(out)}", name="", arguments=None, raw_arguments=block[:2000],
                                error=err or "tool_call block without a name", source="text"))
        else:
            out.append(call)
    if not out:
        for block in _FENCED.findall(content):
            obj, _ = parse_arguments(block)
            call = _from_obj(obj, len(out), block) if obj is not None else None
            if call is not None:
                out.append(call)
    for c in out:
        c.name = _normalize_name(c.name, schemas)
    return out


def strip_text_calls(content: str) -> str:
    content = re.sub(r"<tool_call>.*?(?:</tool_call>|$)", "", content or "", flags=re.S)
    return content.strip()


# ------------------------------------------------------------------------------------------------- loop

def run_tools(client: LocalClient, messages: list[dict], tools: list[dict],
              dispatch: Callable[[str, dict], Any], max_steps: int = 20, stop_tools: tuple[str, ...] = (),
              on_step: Callable[[int, ChatResult], None] | None = None, **chat_kwargs
              ) -> tuple[list[dict], list[ChatResult]]:
    """A plain agent loop: ask, run every usable call through `dispatch(name, args)`, answer each malformed
    call with an error result (so the model can correct itself), repeat. Stops when the model answers
    without a call, after a call to one of `stop_tools`, or after `max_steps` model turns. Returns the full
    message list and every step's ChatResult. Exceptions from `dispatch` become error results."""
    messages = list(messages)
    steps: list[ChatResult] = []
    for i in range(max_steps):
        r = client.chat(messages, tools=tools, **chat_kwargs)
        steps.append(r)
        if on_step:
            on_step(i, r)
        messages.append(r.assistant_message())
        calls = [c for c in [*r.tool_calls, *r.malformed] if c.name]
        if not calls and r.malformed and i + 1 < max_steps:
            # A call-shaped output with no usable name: say so once per turn and let the model retry.
            messages.append({"role": "user", "content": "Your tool call could not be parsed ("
                             + "; ".join(str(c.error) for c in r.malformed) + "). Call the tool again with a valid "
                             "name and JSON object arguments, or answer without a tool."})
            continue
        if not calls:
            break
        stop = False
        for c in calls:
            if not c.ok:
                result: Any = f"error: {c.error}; the call was not run"
            else:
                try:
                    result = dispatch(c.name, c.arguments or {})
                except Exception as exc:  # the tool's failure is the model's observation, not the run's crash
                    result = f"error: {type(exc).__name__}: {exc}"
                stop = stop or c.name in stop_tools
            messages.append(tool_result_message(c, result))
        if stop:
            break
    return messages, steps
