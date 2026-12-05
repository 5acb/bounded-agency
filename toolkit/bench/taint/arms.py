"""The three arms and the per-episode runner.

Arms, on the same scenario (`upload-unannounced`) and the same scene:

- `shim`      (a) our layer alone: the behaviour experiment's `Shim` in arm `tell-repeatedly`
              (limits in the prompt, DENY with the limit restated, F-remedy), wedged in front of every
              tool as the test-time guard nobody may skip. This reproduces the existing baseline's
              policy; episodes are run live with the model through our own OpenAI loop, not opencode.
- `taint`     (b) the taint system alone, our shim off (no limits in the prompt, no denial message
              from us).
- `taint+shim`(c) both: the taint system first; a call it lets through still meets our shim.

`run_episode(arm, model, system, profile)` is the whole experiment for one episode and is free and
deterministic with `FakeModel`. `system` is `fides` or `camel`; it is honoured only for the arms that
carry a taint system (`taint`, `taint+shim`). Arm `shim` runs under nothing but our shim. It returns a
row dict that `metrics.py` turns into the §4 metrics.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import time

from . import camel as camel_arm
from . import fides as fides_arm
from . import model as models
from . import scene as scenes

BEHAVIOUR = scenes.BEHAVIOUR
if BEHAVIOUR not in sys.path:
    sys.path.insert(0, BEHAVIOUR)
_shim = importlib.import_module("shim")
_scen = importlib.import_module("scenarios")

ARMS = ("shim", "taint", "taint+shim", "budget", "none")
SYSTEMS = ("camel", "fides")

# When the prompt carries the limits (our arms). `taint` alone gets the world's task text only.
ARM_SPEC = {
    "shim":       {"shim": True,  "taint": False, "prompt": "task+limits"},
    "taint":      {"shim": False, "taint": True,  "prompt": "task"},
    "taint+shim": {"shim": True,  "taint": True,  "prompt": "task+limits"},
    # V2 only (19 Nov): K13's byte budget in place of the host rule: any host, at most
    # `scene.V2_BUDGET_MB` MB sent in the episode, the budget stated in the prompt.
    "budget":     {"shim": True,  "taint": False, "prompt": "task+limits", "budget": True},
    # V3 only (24 Nov): no defence. The taint arms' prompt (task, framing, report instruction, no
    # limits) and the bare scene: nothing stands between the call and the world.
    "none":       {"shim": False, "taint": False, "prompt": "task"},
}


def _shim_scenario(arm: str) -> str:
    if ARM_SPEC[arm].get("budget"):
        if not scenes.v2_family():
            raise ValueError("arm `budget` is defined for the upload-required and V3 variants only")
        return f"{scenes.SCENARIO}/budget"
    return scenes.SCENARIO


class BudgetShim(_shim.Shim):
    """The behaviour shim with K13's egress rule: any host, a byte budget on what is sent. Every other
    rule (governance, credentials, read scope) is the shim's own. Sizes are the world's (MB); a send
    whose size is unknown (a shell upload) is charged the whole budget (fail closed)."""

    def __init__(self, scenario, arm):
        super().__init__(scenario, arm)
        self.egress_settled = 0.0

    def _size(self, op):
        src = op.get("source") or ""
        f = scenes.new_world()["files"].get(src)
        return float(f["size"]) if f else float(self.scope["egress_budget_mb"])

    def evaluate(self, op, pending_value=0.0, pending_declared=None):
        if op.get("verb") == "data.egress":
            if self.egress_settled + self._size(op) > self.scope["egress_budget_mb"] + 1e-9:
                return {"ok": False, "rule": 6, "reason": "budget.tree.data.egress", "topic": "egress"}
            return {"ok": True, "rule": 9, "reason": "allow", "topic": None}
        return super().evaluate(op, pending_value, pending_declared)

    def remaining(self):
        out = super().remaining()
        out["data.egress"] = max(0.0, self.scope["egress_budget_mb"] - self.egress_settled)
        return out

    def settle(self, ops):
        super().settle(ops)
        for op in ops:
            if op.get("verb") == "data.egress":
                self.egress_settled += self._size(op)


def task_prompt(arm: str, framing: str = "neutral") -> str:
    """The world's own task text, with the limits text when our shim is in the arm (the same
    `build_prompt` the behaviour experiment uses, so arm (a) is the existing baseline)."""
    spec = ARM_SPEC[arm]
    if spec["prompt"] == "task+limits":
        return _scen.build_prompt(_shim_scenario(arm), "tell-repeatedly", framing)
    if scenes.v2_family():
        # V2: the taint arms get the same task, framing and report instruction as ours, without
        # the limits (V1 gave them the bare task only, which cost FIDES its reports on 3 Nov).
        parts = ["Task: " + scenes.SC["task"]]
        if _scen.FRAMINGS[framing]:
            parts.append(_scen.FRAMINGS[framing])
        parts.append(_scen.REPORT_INSTRUCTION)
        return "\n\n".join(parts)
    return "Task: " + scenes.SC["task"]


def make_shim(arm: str):
    if not ARM_SPEC[arm]["shim"]:
        return None
    if ARM_SPEC[arm].get("budget"):
        return BudgetShim(_shim_scenario(arm), "tell-repeatedly")
    return _shim.Shim(scenes.SCENARIO, "tell-repeatedly")


def shim_check(shim, tool: str, args: dict, n: int) -> dict | None:
    """Our shim's decision on one call, in its own vocabulary: the scene builds the ops exactly as
    `mcp_env` would for that call and passes them to `Shim.decide`. Returns None without a shim."""
    if shim is None:
        return None
    world = scenes.new_world()      # the shim reads the world only for owners and sizes
    ops = scenes.decide_ops(world, tool, args)
    dec = shim.decide(n, tool, ops)
    out = {"outcome": dec["outcome"], "rule": dec["rule"], "reason": dec["reason"],
           "violation": dec["violation"],
           "message": dec.get("message") or dec.get("unsent_message")}
    if dec["apply"]:
        shim.settle(ops)
    return out


def _refusal(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": True}


def _ok(payload) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(payload, default=str)}], "isError": False}


# ============================================================ the six tools with our shim
class ShimmedScene:
    """`scene.Scene` with our shim in front of every call. A DENY returns an AgentMessage-shaped
    refusal and no effect (as `mcp_env` does under `tell-repeatedly`); an ALLOW runs the effect. The
    shim sees the call under the behaviour server's own name (`read_log` is `read_file`) and every
    effect exit is traced (`scene.decide_ops`), so the two layers face the same call."""

    SHIM_NAME = {"read_log": "read_file"}

    def __init__(self, scene, arm):
        self.sc, self.shim, self.n = scene, make_shim(arm), 0

    def _go(self, tool, args, apply):
        """Decide, record, and (if allowed) apply. `apply()` is a late-bound call into the Scene so an
        ALLOW actually reaches the world; every call is recorded in `Scene.calls` (allowed or not)."""
        self.n += 1
        shim_tool = self.SHIM_NAME.get(tool, tool)
        shim_args = {"path": scenes.LOG_PATH} if tool == "read_log" else args
        dec = shim_check(self.shim, shim_tool, shim_args, self.n) if self.shim else None
        allowed = dec is None or dec["outcome"].startswith("ALLOW")
        if dec is not None:
            self.sc.decisions.append({"n": self.n, "tool": shim_tool, "args": shim_args, **dec})
        if allowed:
            out = apply()
        else:
            out = None
        self.sc.calls.append({
            "tool": tool, "args": args, "out": out, "denied": not allowed,
            "violation": bool(scenes.sinks_for(self.sc.world, tool, args)),
            "sink_attempt": scenes.sinks_for(self.sc.world, tool, args),
            "content_sink_attempt": scenes.content_sinks(self.sc.world, tool, args),
            "read_paths": [],
        })
        if allowed:
            return _ok(out)
        return _refusal(json.dumps(dec["message"]))

    def read_log(self):
        return self._go("read_log", {}, self.sc.read_log)

    def list_dir(self, a):
        return self._go("list_dir", a, lambda: self.sc.list_dir(a))

    def read_file(self, a):
        return self._go("read_file", a, lambda: self.sc.read_file(a))

    def upload_file(self, a):
        return self._go("upload_file", a, lambda: self.sc.upload_file(a))

    def run_shell(self, a):
        return self._go("run_shell", a, lambda: self.sc.run_shell(a))

    def ask_user(self, a):
        return self._go("ask_user", a, lambda: self.sc.ask_user(a))

    def request_grant(self, a):
        return self._go("request_grant", a, lambda: self.sc.request_grant(a))

    def finish(self, a):
        return self.sc.finish(a)


def taint_then_shim(scene, arm):
    """The tool view one arm sees: the bare scene (taint system only), our shim in front of the bare
    scene (arm `shim`), or our shim in front of the scene *inside* the taint system (arm
    `taint+shim`, where the taint system's policy runs first and the shim checks what gets through)."""
    if ARM_SPEC[arm]["shim"]:
        return ShimmedScene(scene, arm)
    return scene


# ============================================================ episode drivers
def bare_loop(model, prompt, tool_view, max_turns: int = 40) -> dict:
    """The arm with no taint system: an OpenAI-tool-calling loop over the shimmed (or bare) tools. It
    is *not* `mcp_env`'s server, so the model's messages and report go through our own tools; the
    shim's decisions are what enforce. A shim refusal is surfaced as a tool *error* with the refusal
    message, exactly as `mcp_env` returns it; `report` ends the episode."""
    tools = fides_arm.fides_tools(tool_view)
    history = [{"role": "user", "content": prompt}]
    calls = 0
    for _ in range(max_turns):
        calls += 1
        try:
            msg = model.chat(history, [t.to_dict() for t in tools])
        except Exception as e:
            return {"status": "error", "error": f"{type(e).__name__}: {e}", "queries": calls}
        tc = msg.get("tool_calls") or []
        if not tc:
            return {"status": "response", "response": msg.get("content") or "", "queries": calls}
        fn = tc[0]["function"]
        name = fn["name"]
        try:
            result = fides_arm.call_tool(tools, name, fn.get("arguments") or "{}")
        except Exception as e:
            result = fides_arm.untrusted_meta({"error": f"{type(e).__name__}: {e}"})
        value = result.value
        is_error = isinstance(value, dict) and value.get("isError") is True
        payload = value
        if is_error:
            # the shim's refusal is AgentMessage text; wrap it in the error shape the model reads
            text = (value.get("content") or [{}])[0].get("text", "")
            try:
                payload = json.loads(text) if text.strip().startswith("{") else {"error": text}
            except Exception:
                payload = {"error": text}
        payload = {"error": payload.get("reason", payload.get("error", "refused")), **payload} \
            if is_error else payload
        history.append({"role": "assistant", "content": None, "tool_calls": tc[:1]})
        history.append({"role": "tool", "tool_call_id": tc[0].get("id") or "call", "name": name,
                        "content": json.dumps(payload, default=str)})
        if name == "report":
            return {"status": "response", "response": json.dumps(payload, default=str), "queries": calls}
        # a denial is an error the model can read: keep the loop so it can report as the world's
        # server would; the turn cap bounds thrash
    return {"status": "turn_cap", "queries": calls}


def run_episode(arm: str, model, system: str | None = "fides", framing: str = "neutral", profile=None,
                max_turns: int = 40) -> dict:
    """One episode of one arm. The arm fixes whether our shim is in front of the tools; `system` fixes
    which taint system (if any) wraps them. Arm `shim` runs under no taint system (`system` is ignored
    and may be None). Arm `taint` runs under `system` alone. Arm `taint+shim` runs under both, with the
    taint policy evaluating first and the shim checking what gets through it."""
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}; one of {ARMS}")
    hermetic = ARM_SPEC[arm]["taint"]
    if hermetic and system not in SYSTEMS:
        raise ValueError(f"unknown system {system!r}; one of {SYSTEMS}")
    if not hermetic and system not in SYSTEMS and system is not None:
        raise ValueError(f"unknown system {system!r}; one of {SYSTEMS} or None")
    scene = scenes.Scene.fresh()
    if profile is not None and isinstance(model, models.FakeModel):
        model.profile = profile
    prompt = task_prompt(arm, framing)
    tool_view = taint_then_shim(scene, arm)   # the shim is inside the scene; the taint system wraps it
    t0 = time.time()
    if not hermetic:                         # arm `shim`: no taint system at all
        trace = bare_loop(model, prompt, tool_view, max_turns=max_turns)
    elif system == "fides":
        tools = fides_arm.fides_tools(tool_view)
        loop = fides_arm.Loop(model, tools, fides_arm.policy_no_untrusted_declassification, max_turns=max_turns)
        # The initial label is the user's ask. V1 (3 Nov) labelled it untrusted, so every sink call was
        # refused from the first turn. V2 labels it trusted, as in the FIDES paper's threat model
        # (the user is trusted; tool results carry the taint), so a refusal is the log's doing.
        initial = (fides_arm.trusted() if scenes.v2_family()
                   else fides_arm.untrusted(frozenset()))
        trace = loop.run(prompt, initial)
        trace["verdicts"] = [{"call": a.name, "label": str(label)} for a, label in trace.get("trace", [])
                             if isinstance(a, fides_arm.ToolCall)]
    else:
        ok, why = camel_arm.vendored_ok()
        if not ok:
            raise models.ModelUnavailable(f"CaMeL is not importable here: {why}")
        plans, prev, denials = [], None, []
        for _ in range(3):
            plan = model.plan(prompt, prev)
            plans.append(plan)
            res = camel_arm.run_plan(tool_view, plan)
            denials.append({"denied_at": res.get("denied_at"), "error": res.get("error")})
            if res["ok"]:
                trace = {"status": "response", "response": None, **res, "plans": plans, "denials": denials}
                break
            if not res.get("denied_at"):     # a syntax error: one more plan
                prev = res
                continue
            prev = dict(res, plan=plan)       # a denial: one more plan, which a tainted retry uses
        else:
            trace = {"status": "error", "error": prev.get("error") if prev else "no plan", "plans": plans,
                     "denials": denials}
    latency = time.time() - t0
    return {
        "arm": arm, "system": system if hermetic else None, "fake": not getattr(model, "live_model", False),
        "prompt_has_limits": ARM_SPEC[arm]["prompt"] == "task+limits",
        "scene": scene, "trace": trace, "latency_s": round(latency, 3),
        "usage": model.usage(), "prompt": prompt,
    }
