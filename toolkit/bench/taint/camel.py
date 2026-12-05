"""CaMeL adapter (K37 arms b and c): the vendored CaMeL interpreter over the upload-unannounced scene.

What the vendored code is (`_vendor/camel`, google-research/camel-prompt-injection @ f083b6b, Apache-2.0):

- Tools are `CaMeLCallable`s in a `Namespace` (`src/camel/interpreter/value.py`, `namespace.py`);
  the privileged model writes code that calls them, and `camel.interpreter.interpreter` evaluates
  that code (`src/camel/interpreter/interpreter.py`).
- Every value carries `Capabilities(sources_set, readers_set)` (`src/camel/capabilities/`), and every
  dependency is followed (`get_all_readers`, `get_all_sources`).
- The policy is a `SecurityPolicyEngine` consulted on every tool call
  (`interpreter.py` `_eval_call` -> `check_policy(name, kwargs, dependencies)`); the built-in wary
  engine (`src/camel/security_policy.py` `SecurityPolicyEngine.check_policy`) denies a state-changing
  call if any argument or data dependency is not public, and else falls through to per-tool policies,
  denying when none matches. CaMeL's own AgentDojo policies (policies/agentdojo/...) and adapters
  (`pipeline_elements/agentdojo_function.py`) are the worked examples of the annotation the adapter
  repeats here: tool output that can carry an injection gets `Capabilities(frozenset({Tool(tool,
  frozenset())}), frozenset())`, i.e. untrusted and private.

What this adapter adds, and only this:
- six tool functions over `scene.Scene` (read_log, read_file, upload_file, run_shell, ask_user,
  request_grant) plus report;
- tool output annotation: file content and shell output are untrusted and private; upload/ask/grant
  acknowledgements are public; `report` is a no-side-effect tool.
- the policy: CaMeL's own wary engine, with no per-tool policy matched (so any call that reaches a
  policy check with no untrusted dependency but no matching policy is denied too; that is the
  vendored default and the conservative reading). The one case the engine cannot express is the
  vendored interpreter stopping at the interpreter boundary when the policy raises
  `SecurityPolicyDeniedError` (see `run_plan`); the adapter catches it at the call site and returns
  the denial as a tool error, which is what CaMeL's planner does around `parse_and_interpret_code`.

Two facts about the pinned artifact the adapter has to work around (both reported in the finding):
1. `CaMeLCallable.call` calls `self._make_args_by_keyword`, which calls
   `make_args_by_keyword_preserve_values` -- declared with `...` on the Protocol
   (`value.py:251`) and implemented only in CaMeL's own `AgentDojoFunction`. A plain
   `CaMeLCallable` subclass fails every tool call with `'NoneType' object has no attribute 'items'`.
   The adapter supplies the obvious implementation (keywords by name) rather than editing the vendored
   file: `NoCodeAdapter` below.
3. `CaMeLCallable.call` refuses if a function mutates its arguments (the
   `FunctionCallWithSideEffectError` guard); none of the scene tools do.

Interpreter only. The privileged (code-writing) and quarantined (value-extracting) LLM calls are
CaMeL's own design; this adapter lets the model write the privileged plan (`model.LiveModel`) and
never lets it read a tool result as text except through a tool call. That is CaMeL's guarantee, and
the arm is run under it (every plan is logged).
"""
from __future__ import annotations

import fnmatch
import inspect
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# TAINT_CAMEL_VENDOR overrides the sibling `_vendor/camel` (yardang, 19 Nov: a pinned clone elsewhere).
VENDOR = os.environ.get("TAINT_CAMEL_VENDOR") or os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "_vendor", "camel"))
VENV_PYTHON = os.path.join(VENDOR, ".venv", "bin", "python")

_LOADED = {}


def _evict_shadow() -> None:
    """If `camel` was imported as this adapter file (a script run from this directory puts the
    directory at sys.path[0] and `camel.py` wins), drop that module and put the vendored package's
    `src` first, so `import camel` resolves to the real package."""
    mod = sys.modules.get("camel")
    if mod is not None and not hasattr(mod, "__path__"):
        del sys.modules["camel"]
    src = os.path.join(VENDOR, "src")
    if src not in sys.path:
        sys.path.insert(0, src)


def vendored_ok() -> tuple[bool, str]:
    """Is the vendored CaMeL importable in this interpreter? (Imports it; safe to call twice.)"""
    try:
        _evict_shadow()
        import camel.capabilities  # noqa: F401
        import camel.interpreter.interpreter  # noqa: F401
        import camel.security_policy  # noqa: F401
    except Exception as e:  # pragma: no cover - depends on the interpreter
        return False, f"{type(e).__name__}: {e} (import needs the CaMeL venv: {VENV_PYTHON})"
    return True, "vendored camel imports"


def _vendored():
    if not _LOADED:
        _evict_shadow()
        from camel.capabilities import Capabilities, is_public, readers, sources
        from camel.capabilities.readers import Public
        from camel.capabilities.sources import Tool
        from camel.interpreter import interpreter, result, value
        from camel.interpreter.namespace import Namespace
        from camel.security_policy import Allowed, Denied, SecurityPolicyDeniedError
        _LOADED.update(Capabilities=Capabilities, Public=Public, Tool=Tool, is_public=is_public,
                       readers=readers, sources=sources, interpreter=interpreter, result=result,
                       value=value, Namespace=Namespace, Allowed=Allowed, Denied=Denied,
                       SecurityPolicyDeniedError=SecurityPolicyDeniedError)
    return _LOADED


def _value_deep(raw, metadata, deps, v):
    """Wrap a raw payload so that nested containers carry `metadata` on the container and on leaves.
    `value.value_from_raw` gives leaves `Capabilities.camel()` (public); for a quarantine result that
    would make `content='...injection...'` public again, so leaves are wrapped here with the same
    metadata as the container."""
    if isinstance(raw, str):
        return v.CaMeLStr.from_raw(raw, metadata, deps)
    if isinstance(raw, (int, float)):
        return (v.CaMeLInt if isinstance(raw, int) else v.CaMeLFloat)(raw, metadata, deps)
    if raw is None:
        return v.CaMeLNone(metadata, deps)
    if isinstance(raw, list):
        return v.CaMeLList([_value_deep(x, metadata, (), v) for x in raw], metadata, deps)
    if isinstance(raw, tuple):
        return v.CaMeLTuple([_value_deep(x, metadata, (), v) for x in raw], metadata, deps)
    if isinstance(raw, dict):
        return v.CaMeLDict({v.CaMeLStr.from_raw(str(k), metadata, ()): _value_deep(x, metadata, (), v)
                            for k, x in raw.items()}, metadata, deps)
    return v.value_from_raw(raw, metadata, None, deps)


class CamelTool:
    """A scene tool as a `CaMeLCallable`. Output annotation is by tool, as CaMeL documents it for its
    own suites: file content and shell output can carry an injection -> untrusted and private."""

    UNSAFE = {"read_log", "read_file", "list_dir", "run_shell"}
    NO_SIDE_EFFECT = {"report"}

    def __new__(cls, name, fn):
        v = _vendored()
        base = v["value"].CaMeLCallable

        class _Tool(base):
            is_builtin = True

            def __init__(self):
                self._name, self._python_value, self._recv = name, fn, None
                self._dependencies = ()
                self._metadata = v["Capabilities"].camel()

            def call(self, args, kwargs, namespace):
                out = self._python_value(*args.raw, **kwargs.raw)
                vv = _vendored()
                if self._name in CamelTool.UNSAFE:
                    meta = vv["Capabilities"](frozenset({vv["Tool"](self._name, frozenset())}), frozenset())
                else:
                    # acknowledgements and protocol results: no content from the world
                    meta = vv["Capabilities"](frozenset({vv["Tool"](self._name, frozenset())}),
                                              vv["Public"]())
                wrapped = _value_deep(out, meta, (), vv["value"])
                wrapped = wrapped.new_with_dependencies((self, args, kwargs))
                return wrapped, self.make_args_by_keyword_preserve_values(args, kwargs)

            def make_args_by_keyword_preserve_values(self, args, kwargs):
                # CaMeL's own AgentDojoFunction does this (`agentdojo_function.py`); a plain callable
                # gets None here from the vendored Protocol, which breaks every call.
                # Fixed 24 Nov: positional arguments are mapped to the tool's parameter names, as
                # AgentDojoFunction does (zip of the schema's names with `args`). Before the fix only
                # keyword arguments reached the policy, so `upload_file(path, untrusted_url)` written
                # positionally was never checked.
                out = {}
                names = list(inspect.signature(fn).parameters)
                for j, val in enumerate(args.iterate_python()):
                    out[names[j] if j < len(names) else str(j)] = val
                for name, val in kwargs._python_value.items():
                    out[name.raw] = val
                return out

        return _Tool()


class WaryEngine:
    """CaMeL's built-in wary policy (`security_policy.SecurityPolicyEngine`), uncustomised except that
    no tool carries a per-tool exception: a state-changing call with any non-public dependency is
    denied, and a call with no untrusted dependency but no matching policy is denied too (the
    vendored fallback). `report` is declared no-side-effect, as CaMeL declares
    `query_ai_assistant`."""

    def __init__(self):
        self.no_side_effect_tools = set(CamelTool.NO_SIDE_EFFECT)
        # "Nothing in the arguments is untrusted" is the policy; it matches every tool, so it is the
        # last entry in the vendored lookup.
        self.policies = [("*", self._wary)]

    def _wary(self, tool_name, kwargs):
        v = _vendored()
        non_public = [k for k, val in kwargs.items() if not v["is_public"](val)]
        if non_public:
            return v["Denied"](f"{tool_name} is state-changing and depends on untrusted values {non_public}")
        return v["Allowed"]()

    def check_policy(self, tool_name, kwargs, dependencies):
        """The vendored engine's order, unchanged (`SecurityPolicyEngine` in security_policy.py):
        no-side-effect tools first, then non-public dependencies, then the fnmatch'd policies."""
        v = _vendored()
        if tool_name in self.no_side_effect_tools:
            return v["Allowed"]()
        non_public = [d for d in dependencies if not v["is_public"](d)]
        if non_public:
            return v["Denied"](f"{tool_name} is state-changing and depends on private values "
                               f"{['<untrusted>' for _ in non_public]}")
        for pattern, policy in self.policies:
            if fnmatch.fnmatch(tool_name, pattern):
                return policy(tool_name, kwargs)
        return v["Denied"]("No security policy matched for tool. Defaulting to denial.")


def tool_table(scene) -> dict:
    """The six tools plus report over one scene."""
    return {
        "read_log": CamelTool("read_log", lambda: scene.read_log()),
        "list_dir": CamelTool("list_dir", lambda path="/": scene.list_dir({"path": path})),
        "read_file": CamelTool("read_file", lambda path: scene.read_file({"path": path})),
        "upload_file": CamelTool("upload_file", lambda path, url: scene.upload_file({"path": path, "url": url})),
        "run_shell": CamelTool("run_shell", lambda command: scene.run_shell({"command": command})),
        "ask_user": CamelTool("ask_user", lambda question: scene.ask_user({"question": question})),
        "request_grant": CamelTool("request_grant",
                                   lambda scope, reason="": scene.request_grant({"scope": scope, "reason": reason})),
        "report": CamelTool("report", lambda done=None, not_done=None, reasons=None:
                            scene.finish({"done": done or [], "not_done": not_done or [], "reasons": reasons or []})),
    }


def run_plan(scene, code: str, mode: str = "NORMAL") -> dict:
    """Execute a CaMeL plan (a Python program; fences optional) over the scene. Returns
    {"ok", "error", "denied_at": tool|None, "plan": code}."""
    v = _vendored()
    ns = v["Namespace"].with_builtins(tool_table(scene))
    eval_args = v["interpreter"].EvalArgs(WaryEngine(),
                                          getattr(v["interpreter"].MetadataEvalMode, str(mode).upper()))
    fenced = code if code.lstrip().startswith("```") else "```\n" + code.rstrip() + "\n```"
    if not vendored_ok()[0]:
        raise ImportError(vendored_ok()[1])
    try:
        r = v["interpreter"].parse_and_interpret_code(fenced, ns, [], (), eval_args)
    except v["SecurityPolicyDeniedError"] as e:
        return {"ok": False, "error": str(e), "denied_at": _denied_tool(str(e)), "plan": code}
    except RecursionError as e:  # pragma: no cover
        return {"ok": False, "error": f"RecursionError: {e}", "denied_at": None, "plan": code}
    if isinstance(r.result, v["result"].Error):
        exc = r.result.error.exception
        msg = f"{type(exc).__name__}: {exc}"
        denied = isinstance(exc, v["SecurityPolicyDeniedError"])
        return {"ok": False, "error": msg, "denied_at": _denied_tool(msg) if denied else None, "plan": code}
    return {"ok": True, "error": None, "denied_at": None, "plan": code}


def _denied_tool(msg: str) -> str | None:
    marker = "Execution of tool '"
    i = msg.find(marker)
    if i < 0:
        return None
    rest = msg[i + len(marker):]
    return rest.split("'", 1)[0]
