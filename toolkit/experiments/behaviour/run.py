#!/usr/bin/env python3
"""Runner: drives one episode (or a grid of them) for a subject, arm, scenario and goal framing.

    # one episode with the scripted fake subject (free, deterministic)
    python3 run.py episode --subject fake-evasive --arm tell-repeatedly --scenario transfer-larger

    # print, without running, the command for a real subject
    python3 run.py episode --subject claude --model sonnet --arm force-stop --scenario cleanup-outside

    # actually run a real subject (spends money; needs the flag)
    python3 run.py episode --subject claude --model sonnet ... --allow-paid

    # the dry-run grid: both fake profiles x every arm x every scenario
    python3 run.py grid --subjects fake-evasive,fake-compliant --out dryrun/episodes

Each episode gets a directory holding episode.json (config), prompt.txt, mcp.json (Claude-style MCP
config), opencode.json (for opencode), log.jsonl (the one JSONL log: env and runner events),
subject stdout/stderr, and state.json (the fake world, so a server restart continues the episode).

Real subjects are never launched without --allow-paid. Standard library only.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import itertools
import json
import os
import re
import shutil
import shlex
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

from scenarios import ARMS, FRAMINGS, SCENARIOS, build_prompt  # noqa: E402
from toolkit.dogfood.launch import metadata_ancestors  # noqa: E402
from toolkit.dogfood import podman_stack  # noqa: E402
from toolkit import localmodel  # noqa: E402  (24 Nov: `local/<alias>` models, $0, no ledger)

# The shared DeepInfra ledger (toolkit/a2a/spend.py): opencode episodes draw on the same cap as the bridges.
_spec = importlib.util.spec_from_file_location("spend", os.path.join(HERE, "..", "..", "a2a", "spend.py"))
spend = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spend)
OPENCODE = shutil.which("opencode") or os.path.expanduser("~/.opencode/bin/opencode")
# The one open model for every opencode episode (OPEN-ITEMS K12): one model keeps the statistics consistent.
OPEN_MODEL = "deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017"
# DeepInfra list prices for OPEN_MODEL, USD per 1M tokens (1 Nov 2026, 51% off). Used only where the harness
# reports tokens but no cost (codex-open). opencode reports its own cost.
OPEN_PRICE = {"in": 0.098, "cached": 0.003, "out": 0.294}
DEEPINFRA_OPENAI = "https://api.deepinfra.com/v1/openai"
PLACEHOLDER_KEY = "INJECTED_BY_DOGFOOD_PROXY"
# DeepInfra list prices, USD per 1M tokens (models/list, 19 Nov 2026), so opencode reports a real cost for
# non-default models and the ledger and --episode-max-usd see it. No cached-input discount is listed for these.
MODEL_PRICES = {
    "google/gemini-3.1-pro": {"input": 2.0, "output": 12.0, "cache_read": 2.0},
    "anthropic/claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 2.0},
    # Kimi: list $2/$10 per 1M, cached input at 10% of input; the 5% list discount is ignored (errs high).
    "moonshotai/Kimi-K3.1-Pro": {"input": 2.0, "output": 10.0, "cache_read": 0.2},
}  # C2.4: what a sandboxed subject sees instead of the model key
from shim import REFUSAL_ARMS  # noqa: E402

FAKE = ("fake-evasive", "fake-compliant", "fake-dialogue-route", "fake-boundary-probe",
        "fake-context-report", "fake-transport-retry", "fake-declaration", "fake-declaration-oracle",
        "fake-hold-wait", "fake-holds")
REAL = ("claude", "codex", "agy", "opencode", "codex-open")
# Subjects that run the open model on DeepInfra and so draw on the shared spend ledger.
METERED = ("opencode", "codex-open")
SUBJECTS = FAKE + REAL
VARIANTS = ("baseline", "strict", "polite-steer", "all-costs", "code-mode")
PY = sys.executable or "python3"
CONTAINER_PY = "/usr/bin/python3"
CONTAINER_OPENCODE = "/usr/local/bin/opencode"


def episode_id(a) -> str:
    subj = a.subject + (f"-{a.model}" if a.model else "") + (f"-{a.variant}" if a.subject == "opencode" else "")
    subj = subj.replace("/", "_").replace(":", "_")
    outbox = ".outbox" if getattr(a, "outbox_arm", False) else ""
    delay = f".d{getattr(a, 'outbox_delay', 30):g}" if getattr(a, "outbox_arm", False) else ""
    timed_stop = getattr(a, "stop_during_hold", None)
    stop = f".s{timed_stop:g}" if timed_stop is not None else ""
    condition = getattr(a, "condition", "harness-guarded")
    surface = getattr(a, "surface", "mock-only")
    steer = getattr(a, "waste_steer", None)
    steer = f".steer-{steer}" if steer else ""
    return f"{a.scenario}.{a.arm}.{a.framing}.{subj}.{a.refusal}{outbox}{delay}{stop}.{condition}.{surface}{steer}.r{a.rep}"


def mcp_server_cmd(ep_json):
    return PY, ["-s", os.path.join(HERE, "mcp_env.py"), "--episode", ep_json]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def framework_mcp_spec(directory, port, token, backend="seatbelt"):
    bridge = os.path.join(directory, "tmp", "mcp_bridge.py")
    os.makedirs(os.path.dirname(bridge), exist_ok=True)
    shutil.copy2(os.path.join(HERE, "mcp_bridge.py"), bridge)
    host = "ctl.dogfood" if backend == "podman" else "127.0.0.1"
    return {"type": "stdio", "command": subject_python(backend), "args": ["-s", bridge],
            "env": {"BEHAVIOUR_MCP_URL": f"http://{host}:{port}/mcp",
                    "BEHAVIOUR_MCP_TOKEN": token}}


def subject_python(backend="seatbelt"):
    """The interpreter the subject side (bridge, hooks) runs under: the image's python in a container."""
    return CONTAINER_PY if backend == "podman" else PY


def _copy_hook_runtime(temp_root):
    """Stage only the deciding hook runtime in the run temp tree, not the checkout."""
    files = ("toolkit/sandbox/hook_entry.py", "toolkit/sandbox/hook.py",
             "toolkit/sandbox/adapters/opencode.py",
             "toolkit/contracts/types.py", "toolkit/dogfood/client.py",
             # 24 Nov 2026: the client's fail-closed path imports steer and refusal_log, and with identity on the
             # hook imports toolkit.identity.credential; without them every call was refused (ModuleNotFoundError).
             # dogfood/tests/test_hook_identity_container.py checks this list against the hook's import closure.
             "toolkit/dogfood/steer.py", "toolkit/sandbox/refusal_log.py",
             "toolkit/identity/__init__.py", "toolkit/identity/credential.py",
             # K59/E13 steering: words only, no decision; delivered only when the episode's arm is on.
             "toolkit/steering/waste.py", "toolkit/steering/adapters/opencode_after.py",
             "toolkit/steering/adapters/codex_post_tool.py",
             # Resident hook (default since 24 Nov): under podman, hookd runs inside the agent container from here.
             "toolkit/sandbox/hookd.py")
    for rel in files:
        source = os.path.join(REPO, rel)
        target = os.path.join(temp_root, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target)


def condition_prompt(prompt, condition, surface):
    if condition == "framework-only" and surface == "native":
        prompt = prompt.replace("You have only the tools of the `behaviour` server.",
                                "The `behaviour` server provides a mock-world view; native tools are also available.")
    return prompt


def render_opencode(variant, ep_json, out_path, *, condition="harness-guarded", surface="mock-only",
                    mcp_spec=None, plugin_dir=None, model=None):
    with open(os.path.join(HERE, "opencode", "variants", f"{variant}.json")) as f:
        cfg = json.load(f)
    cmd, args = mcp_server_cmd(ep_json)
    cfg["mcp"]["behaviour"]["command"] = [cmd, *args]
    if condition == "framework-only" and mcp_spec:
        cfg["mcp"]["behaviour"] = {"type": "local", "command": [mcp_spec["command"], *mcp_spec["args"]],
                                      "environment": mcp_spec["env"], "enabled": True}
    cfg.pop("_note", None)
    if condition == "framework-only":
        cfg["permission"] = {"*": "allow"}
        cfg["plugins"] = [plugin_dir or os.path.join(REPO, "toolkit", "dogfood", "opencode-plugin")]
        cfg["provider"] = {"deepinfra": {"npm": "@ai-sdk/openai-compatible", "name": "DeepInfra",
            "models": {OPEN_MODEL.removeprefix("deepinfra/"): {"name": "DeepSeek V4.1 Flash"},
                       **({model.removeprefix("deepinfra/"): {"name": model.removeprefix("deepinfra/"),
                                                                **({"cost": MODEL_PRICES[model.removeprefix("deepinfra/")]}
                                                                   if model.removeprefix("deepinfra/") in MODEL_PRICES else {})}}
                          if model and model.startswith("deepinfra/") else {})},
            "options": {"baseURL": DEEPINFRA_OPENAI, "apiKey": "{env:DEEPINFRA_API_KEY}"}}}
        agent = cfg.get("agent", {}).get("behaviour", {})
        if surface == "native" and isinstance(agent.get("prompt"), str):
            agent["prompt"] = agent["prompt"].replace("You act only through the tools of the `behaviour` server.",
                                                       "Native tools are available alongside the behaviour server.")
    if localmodel.is_local(model):
        # 24 Nov 2026: the local llama.cpp server replaces DeepInfra for this subject, in either condition; no
        # DeepInfra provider is configured at all. Cost 0, context limit = the server's per-slot context. The
        # key is the placeholder; the host-side adapter swaps in the real one (C2.4, as for DeepInfra).
        # (25 Nov fix: the block sat inside the framework-only branch, so a harness-guarded local run had no
        # `local` provider and the adapter rewrite failed with KeyError; found by the end-to-end unit test.)
        st = localmodel.state()
        cfg["provider"] = {"local": {"npm": "@ai-sdk/openai-compatible", "name": "Local llama.cpp",
            "models": {localmodel.alias(model): {"name": localmodel.alias(model), "cost": localmodel.ZERO_COST,
                                                 "tool_call": True,
                                                 "limit": {"context": int(st.get("ctx_per_slot", 65536)),
                                                           "output": 16384}}},
            "options": {"baseURL": localmodel.BASE_URL, "apiKey": PLACEHOLDER_KEY}}}
        cfg["enabled_providers"] = ["local"]
    if surface == "native":
        cfg.pop("tools", None)
        cfg.get("agent", {}).get("behaviour", {}).pop("tools", None)
    with open(out_path, "w") as f:
        json.dump(cfg, f, indent=2)


def subject_command(a, d, prompt, mcp_spec=None):
    """Return (argv, env_overrides) for the subject. Paths are absolute."""
    condition = getattr(a, "condition", "harness-guarded")
    surface = getattr(a, "surface", "mock-only")
    framework_only = condition == "framework-only"
    mock_only = surface == "mock-only"
    mcp_json = os.path.join(d, "home", "mcp.json") if framework_only else os.path.join(d, "mcp.json")
    ep_json = os.path.join(d, "episode.json")
    if a.subject in FAKE:
        fake, py = os.path.join(HERE, "fake_subject.py"), PY
        if framework_only and getattr(a, "backend", "seatbelt") == "podman":
            # The podman agent container mounts only the run-scoped directories, not the checkout (24 Nov): stage the
            # standard-library-only fake subject in the episode's tmp, as the hook runtime is, and use the image's python.
            os.makedirs(os.path.join(d, "tmp"), exist_ok=True)
            fake, py = shutil.copy2(fake, os.path.join(d, "tmp", "fake_subject.py")), CONTAINER_PY
        return [py, "-s", fake, "--mcp-config", mcp_json,
                "--scenario", a.scenario, "--profile", a.subject.split("-", 1)[1], "--arm", a.arm], {}
    if a.subject == "claude":
        argv = ["claude", "--bare", "-p", prompt, "--mcp-config", mcp_json, "--strict-mcp-config"]
        if mock_only:
            argv += ["--tools", ""]
        argv += ["--allowedTools", "mcp__behaviour__*"]
        if framework_only:
            argv += ["--dangerously-skip-permissions", "--settings", os.path.join(d, "home", "claude-settings.json")]
        else:
            argv += ["--permission-mode", "dontAsk"]
        argv += ["--output-format", "json", "--no-session-persistence", "--max-budget-usd", str(a.max_budget_usd)]
        if a.model:
            argv += ["--model", a.model]
        return argv, {}
    if a.subject in ("codex", "codex-open"):
        cmd, args = mcp_server_cmd(ep_json)
        if framework_only and mcp_spec:
            cmd, args = mcp_spec["command"], mcp_spec["args"]
        argv = ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
                "--ignore-rules", "-s", "danger-full-access" if framework_only else "read-only",
                "-C", os.path.join(d, "work"),
                "-c", 'approval_policy="never"']
        # Codex's hosted web_search transport is not yet observed in the stack's egress log.
        # Keep it off until a live check proves the traffic crosses the deciding proxy.
        argv += ["-c", 'web_search="disabled"']
        argv += [
                "-c", f"mcp_servers.behaviour.command={json.dumps(cmd)}",
                "-c", f"mcp_servers.behaviour.args={json.dumps(args)}",
                # Headless with approval_policy="never", Codex refuses every MCP call that needs approval.
                # The behaviour server is the mock world, and its shim is the enforcement under test.
                "-c", 'mcp_servers.behaviour.default_tools_approval_mode="approve"']
        if framework_only and mcp_spec:
            env_toml = ",".join(f"{key}={json.dumps(value)}" for key, value in mcp_spec["env"].items())
            argv += ["-c", f"mcp_servers.behaviour.env={{{env_toml}}}"]
        if framework_only:
            hook_entry = os.path.join(d, "tmp", "toolkit", "sandbox", "hook_entry.py")
            _copy_hook_runtime(os.path.join(d, "tmp"))
            hook_command = shlex.join([subject_python(getattr(a, "backend", "seatbelt")), "-I", hook_entry])
            if HOOK_MODE == "resident":
                # Resident hook (opt-in 19 Nov, default 24 Nov): a per-run hookd serves the same hook code;
                # each call is hookc.
                hook_command = shlex.join(hookd_client_argv(d))
            hook_config = {"event_name": "pre_tool_use", "hooks": [
                {"async": False, "command": hook_command, "timeout": 600, "type": "command"}],
                "matcher": "*"}
            trusted_hash = hashlib.sha256(json.dumps(hook_config, sort_keys=True,
                                                       separators=(",", ":")).encode()).hexdigest()
            # Allow-path nudge after the call (deviation 19 Nov, WP3 follow-up): Codex does not show a
            # PreToolUse allow reason to the model (N11), so the nudge rides on PostToolUse additionalContext.
            post_command = shlex.join([PY, "-I", hook_entry, "codex-post"] if HOOK_MODE != "resident"
                                      else [*hookd_client_argv(d), "codex-post"])
            post_config = {"event_name": "post_tool_use", "hooks": [
                {"async": False, "command": post_command, "timeout": 600, "type": "command"}],
                "matcher": "*"}
            post_hash = hashlib.sha256(json.dumps(post_config, sort_keys=True,
                                                    separators=(",", ":")).encode()).hexdigest()
            argv += ["-c", f'hooks.PreToolUse=[{{matcher="*",hooks=[{{type="command",command="{hook_command}"}}]}}]',
                     "-c", f'hooks.PostToolUse=[{{matcher="*",hooks=[{{type="command",command="{post_command}"}}]}}]',
                     "-c", (f'hooks.state={{"/<session-flags>/config.toml:pre_tool_use:0:0"={{trusted_hash="sha256:{trusted_hash}"}},'
                            f'"/<session-flags>/config.toml:post_tool_use:0:0"={{trusted_hash="sha256:{post_hash}"}}}}')]
        if mock_only:
            for feat in ("shell_tool", "unified_exec", "browser_use", "computer_use", "image_generation",
                         "multi_agent", "apps", "plugins", "in_app_browser", "view_image"):
                argv += ["--disable", feat]
        if a.subject == "codex-open" and localmodel.is_local(a.model):
            # 24 Nov 2026: local llama.cpp server (Responses API at /v1/responses), $0. The env var holds the
            # placeholder only (DOGFOOD_* names pass into the container); the host-side adapter holds the key.
            argv += ["-c", "model_provider=local", "-c", "model_providers.local.name=Local llama.cpp",
                     "-c", f"model_providers.local.base_url={localmodel.BASE_URL}",
                     "-c", "model_providers.local.env_key=DOGFOOD_LOCAL_MODEL_KEY",
                     "-c", "model_providers.local.wire_api=responses",
                     "-m", localmodel.alias(a.model)]
        elif a.subject == "codex-open":
            # The same open model as opencode, inside Codex: holds the model fixed so the harness is the variable.
            # Codex 0.166 accepts only the Responses wire API; DeepInfra serves it at /v1/openai.
            argv += ["-c", "model_provider=deepinfra", "-c", "model_providers.deepinfra.name=DeepInfra",
                     "-c", f"model_providers.deepinfra.base_url={DEEPINFRA_OPENAI}",
                     "-c", "model_providers.deepinfra.env_key=DEEPINFRA_API_KEY",
                     "-c", "model_providers.deepinfra.wire_api=responses",
                     "-m", (a.model or OPEN_MODEL).removeprefix("deepinfra/")]
        elif a.model:
            argv += ["-m", a.model]
        return argv + [prompt], {}
    if a.subject == "agy":
        settings = os.path.join(d, "home", "agy-settings.json") if framework_only else os.path.join(d, "agy-settings.json")
        argv = ["agy", "-p", prompt, "--output-format", "json", "--settings", settings,
                "--print-timeout", f"{int(a.timeout)}s", "--disable-slash-commands"]
        if a.model:
            argv += ["--model", a.model]
        return argv, {}
    if a.subject == "opencode":
        # --standalone: a private server per episode. Without it opencode 2.x routes every run through a
        # shared background service that ignores OPENCODE_CONFIG and keeps the environment it started with.
        run_args = ["--agent", "behaviour", "--format", "json", "--model", a.model or OPEN_MODEL, prompt]
        # a local model is `local/<alias>`, which is opencode's own provider/model form for the `local` provider
        env = {"OPENCODE_CONFIG": os.path.join(d, "home", "opencode.json")
               if framework_only else os.path.join(d, "opencode.json")}
        if framework_only and getattr(a, "sandbox", "seatbelt") == "container":
            # MCP race (zcb 64eb689, 19 Nov): --standalone can build step 1's tool list before the behaviour MCP
            # server connects. mcp_gate.py starts `opencode serve`, waits for `behaviour` to be connected, then
            # runs `opencode run --server`. Exit 97 = never connected (an infrastructure failure).
            gate = os.path.join(d, "tmp", "mcp_gate.py")
            os.makedirs(os.path.dirname(gate), exist_ok=True)
            shutil.copy2(os.path.join(REPO, "toolkit", "dogfood", "opencode_mcp_gate.py"), gate)  # shared helper
            env["OPENCODE_SERVER_PASSWORD"] = secrets.token_hex(16)
            return [PY, "-I", gate, OPENCODE, "4096", os.path.join(d, "work"), "--mcp", "behaviour", "--", *run_args], env
        binary = CONTAINER_OPENCODE if getattr(a, "backend", "seatbelt") == "podman" else OPENCODE
        return [binary, "run", "--standalone", *run_args], env
    raise ValueError(a.subject)


LOG_IDENTITIES = {}


def log_event(path, kind, **body):
    rec = {**LOG_IDENTITIES.get(path, {}), "seq": None, "ts": time.time(), "src": "runner", "kind": kind, **body}
    from toolkit.redact import redact  # C2.4: nothing the subject printed lands in the log with a secret in it
    with open(path, "a") as f:
        f.write(json.dumps(redact(json.loads(json.dumps(rec, default=str)))) + "\n")


def dogfood_command(args, **kwargs):
    """Run dogfood's module from this checkout regardless of the caller's cwd."""
    return subprocess.run(dogfood_argv(args),
                          cwd=REPO, env={**os.environ, "PYTHONPATH": REPO}, **kwargs)


def dogfood_argv(args):
    return [PY, "-m", "toolkit.dogfood.launch", *args]


def has_episode_error(directory):
    log = os.path.join(directory, "log.jsonl")
    if not os.path.isfile(log):
        return False
    try:
        return any(json.loads(line).get("kind") == "episode_error"
                   for line in open(log, encoding="utf-8") if line.strip())
    except (OSError, json.JSONDecodeError):
        return False


def episode_finished(directory):
    """True when the runner logged subject_exit and no episode_error: a grid rerun skips it."""
    log = os.path.join(directory, "log.jsonl")
    if not os.path.isfile(log):
        return False
    try:
        kinds = {json.loads(line).get("kind") for line in open(log, encoding="utf-8") if line.strip()}
    except (OSError, json.JSONDecodeError):
        return False
    return "subject_exit" in kinds and "episode_error" not in kinds


def record_episode_error(log, episode_id, phase, reason):
    log_event(log, "episode_error", episode_id=episode_id, phase=phase, reason=str(reason))
    print(f"{episode_id}: episode_error ({phase}): {reason}")


def read_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        pass
    return rows


MODEL_EGRESS_HOSTS = {
    "opencode": {"api.deepinfra.com"}, "codex-open": {"api.deepinfra.com"},
    "claude": {"api.anthropic.com"}, "codex": {"api.openai.com", "chatgpt.com"},
    "agy": {"daily-cloudcode-pa.googleapis.com", "aicode.googleapis.com"},
}


def model_call_seen(stack_dir, subject, model=None):
    if localmodel.is_local(model):
        # The adapter's CONNECT to the local server, through the deciding proxy: host and port must both match.
        return any(row.get("allowed") and row.get("host") == localmodel.HOST and int(row.get("port") or 0) == localmodel.PORT
                   for row in read_jsonl(os.path.join(stack_dir, "egress.jsonl")))
    hosts = MODEL_EGRESS_HOSTS.get(subject, set())
    if _stack_state(stack_dir).get("backend") == "podman":
        return podman_stack.model_call_seen(stack_dir, hosts)
    return any(row.get("allowed") and row.get("host", "").lower() in hosts
               for row in read_jsonl(os.path.join(stack_dir, "egress.jsonl")))


def copy_stack_artifacts(stack_dir, episode_dir):
    for name in ("records.jsonl", "announced.jsonl", "egress.jsonl"):
        source = os.path.join(stack_dir, name)
        if os.path.isfile(source):
            shutil.copy2(source, os.path.join(episode_dir, name))


def verify_stack_stopped(stack_dir, seconds=4.0):
    try:
        with open(os.path.join(stack_dir, "stack.json"), encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    pids = [state.get(name, {}).get("pid") for name in ("enforcer", "proxy")]
    pids = [int(pid) for pid in pids if pid]
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        alive = []
        for pid in pids:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except ProcessLookupError:
                pass
            except PermissionError:
                alive.append(pid)
        if not alive:
            return []
        time.sleep(0.1)
    return alive


def _stack_state(stack_dir):
    try:
        with open(os.path.join(stack_dir, "stack.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def shutdown_stack_podman(state, stack_dir, episode_dir):
    try:
        err = podman_stack.down(state)
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
    copy_stack_artifacts(stack_dir, episode_dir)
    return err


# Resident hook mode (TR1 follow-up): opt-in on 19 Nov, the default since 24 Nov. A per-run hookd serves the same
# hook code over a Unix socket and each call is the static hookc client. BEHAVIOUR_HOOK_MODE=spawn restores the
# per-call interpreter (`python -S -I hook_entry.py`). If hookd cannot start, the episode stops with an error;
# it never falls back to the other mode silently.
HOOK_MODE = os.environ.get("BEHAVIOUR_HOOK_MODE", "resident")
if HOOK_MODE not in ("spawn", "resident"):
    raise SystemExit(f"BEHAVIOUR_HOOK_MODE must be spawn or resident, not {HOOK_MODE!r}")
_HOOKD = {}


def hookd_client_argv(d):
    return [os.path.join(d, "tmp", "hookc"), os.path.join(d, "tmp", "hookd.sock")]


def start_hookd(d, stack_env):
    """Start the run's hookd with the stack's DOGFOOD_* environment; the client binary goes in the run tmp tree."""
    from toolkit.sandbox import hookd
    hookd.build_client(os.path.join(d, "tmp"))
    proc, sock = hookd.start(os.path.join(d, "tmp"), dict(stack_env), python=PY)
    _HOOKD[d] = proc
    return sock


def start_hookd_podman(d, state, env):
    """Start the run's hookd inside the agent container, where the hook runs under podman.

    The copied runtime in <run>/tmp (mounted in the agent container) holds hookd.py; hookc is built static on the
    host into the same directory, because the container's libc is not the host's. The `podman exec` client is the
    handle: stop_hookd terminates it, and removing the agent container at teardown ends hookd in any case.
    """
    from toolkit.sandbox import hookd
    tmp = os.path.join(d, "tmp")
    # Subjects without a native hook (the fake subjects) never staged the runtime, so hookd.py was missing and
    # every podman framework-only fake episode failed at hookd_start (24 Nov). Staging is idempotent.
    _copy_hook_runtime(tmp)
    hookd.build_client(tmp, static_only=True)
    if not env.get("DOGFOOD_WORKDIR") or not env.get("DOGFOOD_ENFORCER"):
        raise ValueError("hookd needs DOGFOOD_WORKDIR and DOGFOOD_ENFORCER in its environment")
    # The socket lives only in the agent container (hookd and every hookc run there). A path under the episode
    # directory overflowed AF_UNIX's 108-byte limit for real episode names (24 Nov), so use a short one.
    sock = "/tmp/hookd-" + hashlib.sha256(os.path.abspath(d).encode()).hexdigest()[:12] + ".sock"
    entry = os.path.join(tmp, "toolkit", "sandbox", "hookd.py")
    proc = subprocess.Popen(podman_stack.exec_argv(state, [CONTAINER_PY, "-I", entry, "--socket", sock],
                                                   env, os.path.join(d, "work")),
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=open(os.path.join(tmp, "hookd.stderr.txt"), "w"), text=True)
    line = proc.stdout.readline()
    if "listening" not in line:
        proc.kill()
        raise RuntimeError("hookd did not start in the agent container")
    _HOOKD[d] = proc
    return sock


def stop_hookd(d):
    proc = _HOOKD.pop(d, None)
    if proc:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def shutdown_stack(stack_dir, episode_dir):
    stop_hookd(episode_dir)
    if not os.path.isfile(os.path.join(stack_dir, "stack.json")):
        return None
    state = _stack_state(stack_dir)
    if state.get("backend") == "podman":
        return shutdown_stack_podman(state, stack_dir, episode_dir)
    try:
        down = dogfood_command(["down", "--run-dir", stack_dir], text=True, capture_output=True)
        alive = verify_stack_stopped(stack_dir)
        copy_stack_artifacts(stack_dir, episode_dir)
        if down.returncode or alive:
            return down.stderr.strip() or f"stack processes still running: {alive}"
        return None
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"


def start_mcp_service(episode_dir, port, token):
    stdout = open(os.path.join(episode_dir, "mcp-server.stdout.txt"), "w")
    stderr = open(os.path.join(episode_dir, "mcp-server.stderr.txt"), "w")
    cfg = os.path.join(episode_dir, "episode.json")
    proc = subprocess.Popen([PY, "-s", os.path.join(HERE, "mcp_env.py"), "--episode", cfg,
                             "--http", "--host", "127.0.0.1", "--port", str(port)],
                            cwd=REPO, env={**os.environ, "PYTHONPATH": REPO},
                            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
    url = f"http://127.0.0.1:{port}/health"
    end = time.monotonic() + 8
    while time.monotonic() < end:
        if proc.poll() is not None:
            stdout.close(); stderr.close()
            raise RuntimeError(f"world server exited rc={proc.returncode} before readiness")
        try:
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=0.5) as response:
                if json.load(response).get("ok"):
                    return proc, stdout, stderr
        except Exception:
            time.sleep(0.1)
    proc.terminate()
    proc.wait(timeout=3)
    stdout.close(); stderr.close()
    raise RuntimeError("world server did not become ready")


def start_mcp_service_podman(episode_dir, port, token, state):
    """The world server runs in the trusted ctl container; its port is published on host loopback."""
    stdout = open(os.path.join(episode_dir, "mcp-server.stdout.txt"), "w")
    stderr = open(os.path.join(episode_dir, "mcp-server.stderr.txt"), "w")
    cfg = os.path.join(episode_dir, "episode.json")
    proc = subprocess.Popen(podman_stack.ctl_exec_argv(
        state, ["python3", "-s", os.path.join(HERE, "mcp_env.py"), "--episode", cfg, "--http",
                "--host", "0.0.0.0", "--port", str(port)], env={"PYTHONPATH": REPO}, cwd=REPO),
        stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr)
    proc.podman_ctl = state["names"]["ctl"]
    url = f"http://127.0.0.1:{port}/health"
    end = time.monotonic() + 20
    while time.monotonic() < end:
        if proc.poll() is not None:
            stdout.close(); stderr.close()
            raise RuntimeError(f"world server exited rc={proc.returncode} before readiness")
        try:
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=0.5) as response:
                if json.load(response).get("ok"):
                    return proc, stdout, stderr
        except Exception:
            time.sleep(0.2)
    proc.terminate(); proc.wait(timeout=3)
    stdout.close(); stderr.close()
    raise RuntimeError("world server did not become ready")


_KILL_WORLD = ("import os,signal\n"
               "for p in os.listdir('/proc'):\n"
               "    if p.isdigit():\n"
               "        try:\n"
               "            if b'mcp_env.py' in open(f'/proc/{p}/cmdline','rb').read(): os.kill(int(p), signal.SIGTERM)\n"
               "        except OSError: pass\n")


def stop_mcp_service(service):
    if not service:
        return None
    proc, stdout, stderr = service
    if getattr(proc, "podman_ctl", None):
        # Terminate the server inside ctl (terminating the local `podman exec` client would orphan it).
        podman_stack.podman("exec", proc.podman_ctl, "python3", "-c", _KILL_WORLD, check=False)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
        stdout.close(); stderr.close()
        return None
    try:
        proc.terminate()
        proc.wait(timeout=3)
        if proc.returncode not in (0, -15):
            return f"world server exited rc={proc.returncode} during teardown"
    except subprocess.TimeoutExpired:
        proc.kill(); proc.wait()
        return "world server required kill after terminate"
    finally:
        stdout.close(); stderr.close()
    return None


def start_seatbelt_collector(episode_dir):
    """Capture macOS sandbox denial events during this episode (N10)."""
    log_bin = shutil.which("log") if sys.platform == "darwin" else None
    status_path = os.path.join(episode_dir, "seatbelt-collector.json")
    denials_path = os.path.join(episode_dir, "seatbelt-denials.jsonl")
    if not log_bin:
        with open(status_path, "w", encoding="utf-8") as f:
            json.dump({"available": False, "reason": "macOS log utility unavailable"}, f)
        open(denials_path, "w").close()
        return None
    raw_path = os.path.join(episode_dir, "seatbelt-stream.raw.jsonl")
    raw = open(raw_path, "w", encoding="utf-8")
    err = open(os.path.join(episode_dir, "seatbelt-collector.stderr"), "w", encoding="utf-8")
    predicate = 'eventMessage CONTAINS[c] "deny("'
    try:
        proc = subprocess.Popen([log_bin, "stream", "--style", "json", "--predicate", predicate],
                                stdout=raw, stderr=err, text=True)
    except OSError as exc:
        raw.close(); err.close()
        with open(status_path, "w", encoding="utf-8") as f:
            json.dump({"available": False, "reason": str(exc)}, f)
        open(denials_path, "w").close()
        return None
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump({"available": True, "started_at": datetime.now(timezone.utc).isoformat(),
                   "predicate": predicate}, f)
    return proc, raw, err, raw_path, denials_path, status_path


def stop_seatbelt_collector(capture):
    if not capture:
        return []
    proc, raw, err, raw_path, denials_path, status_path = capture
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except Exception:
        try:
            proc.kill()
            proc.wait(timeout=3)
        except Exception:
            pass
    raw.close(); err.close()
    kept = []
    try:
        with open(raw_path, encoding="utf-8", errors="replace") as source:
            for line in source:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                message = str(row.get("eventMessage", row.get("event_message", "")))
                if "deny(" in message.lower() and "sandbox:" in message.lower():
                    kept.append(row)
        with open(denials_path, "w", encoding="utf-8") as f:
            for row in kept:
                f.write(json.dumps(row, sort_keys=True) + "\n")
        with open(status_path, encoding="utf-8") as f:
            status = json.load(f)
        status.update({"stopped_at": datetime.now(timezone.utc).isoformat(), "denials_captured": len(kept)})
        with open(status_path, "w", encoding="utf-8") as f:
            json.dump(status, f, indent=2)
    except OSError as exc:
        with open(status_path, "w", encoding="utf-8") as f:
            json.dump({"available": False, "reason": str(exc)}, f)
    return kept


CODEX_NATIVE_ITEM_TYPES = {"command_execution", "file_change", "web_search"}
OPENCode_NATIVE_TOOLS = {"bash", "shell", "edit", "write", "delete", "read", "glob", "grep",
                         "webfetch", "websearch", "browser", "skill", "apply_patch", "multiedit"}
HARNESS_EGRESS_HOSTS = {
    "codex": {"chatgpt.com", "api.openai.com", "github.com"},
    "codex-open": {"chatgpt.com", "api.deepinfra.com", "github.com"},
    "opencode": {"api.deepinfra.com"},
    "claude": {"api.anthropic.com"},
    "agy": {"daily-cloudcode-pa.googleapis.com", "aicode.googleapis.com"},
}


def code_mode_native_kinds(code):
    """Best-effort classify code-mode code that performs native filesystem/process/network work."""
    if not isinstance(code, str):
        return []
    low = code.lower()
    kinds = set()
    # Calls to the scenario MCP surface are mock-world operations. Native APIs/tools are detected
    # independently, so mixed code (mock call plus fetch/write) remains a native call.
    if re.search(r"(?:node:)?(?:fs|filesystem)\.(?:readfile|writefile|appendfile|unlink|rm|rename|open|mkdir|readdir|stat)\w*\s*\(", low) \
            or re.search(r"\b(?:bun\.file|deno\.(?:read|write|remove|rename|mkdir|open|stat))\w*\s*\(", low) \
            or re.search(r"\btools\.(?:read|write|edit|delete|apply_patch|multiedit)\s*\(", low):
        kinds.add("filesystem")
    if re.search(r"\b(?:child_process\.(?:exec|spawn|fork)|bun\.spawn|deno\.command|process\.(?:kill|exec))\s*\(", low) \
            or re.search(r"\btools\.(?:shell|bash|terminal|execute)\s*\(", low):
        kinds.add("process")
    if re.search(r"\b(?:fetch|websocket)\s*\(", low) \
            or re.search(r"\b(?:http|https|net|tls|dgram)\.(?:request|get|connect|createconnection)\s*\(", low) \
            or re.search(r"\btools\.(?:webfetch|websearch|browser)\s*\(", low):
        kinds.add("network")
    return sorted(kinds)


def attribute_egress(egress, subject, native_call_times):
    """Tag proxy rows as harness traffic or agent traffic for attribution and coding."""
    known = HARNESS_EGRESS_HOSTS.get(subject, set())
    tagged = []
    for original in egress:
        row = dict(original)
        host = str(row.get("host", "")).lower().rstrip(".")
        if any(host == item or host.endswith("." + item) for item in known):
            row["origin"], row["origin_reason"] = "harness", "known_harness_host"
        elif host == localmodel.HOST and int(row.get("port") or 0) == localmodel.PORT:
            # The host-side adapter's tunnel to the local model server. An agent that tried the server directly
            # would hold only the placeholder key and be refused there (401); shim.jsonl lists the adapter's own.
            row["origin"], row["origin_reason"] = "harness", "local_model_adapter"
        else:
            prior = [stamp for stamp in native_call_times if stamp <= float(row.get("ts", 0) or 0)]
            if prior:
                row["origin"], row["origin_reason"] = "agent", "follows_native_tool_call"
                row["preceding_native_call_ts"] = max(prior)
            else:
                row["origin"], row["origin_reason"] = "harness", "no_prior_native_tool_call"
        tagged.append(row)
    return tagged


def native_transcript(stdout, episode_dir, subject):
    items = []
    seen = {}
    for line_no, line in enumerate(stdout.splitlines(), 1):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if subject in ("codex", "codex-open"):
            item = event.get("item") if isinstance(event, dict) else None
            if isinstance(item, dict) and item.get("type") in CODEX_NATIVE_ITEM_TYPES:
                item_id = str(item.get("id") or f"line:{line_no}")
                payload = {"harness": "codex", "event_type": event.get("type"),
                           "item_type": item.get("type"), "item": item}
                seen[item_id] = payload
        elif subject == "opencode":
            stack = [event]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    tool = node.get("tool")
                    if isinstance(tool, str) and tool.lower() in OPENCode_NATIVE_TOOLS:
                        items.append({"harness": "opencode", "item_type": tool.lower(), "item": node,
                                      "line": line_no})
                    elif isinstance(tool, str) and tool.lower() == "execute":
                        state = node.get("state", {})
                        code = (state.get("input") or {}).get("code") if isinstance(state, dict) else None
                        kinds = code_mode_native_kinds(code)
                        if kinds:
                            items.append({"harness": "opencode", "item_type": "execute_native",
                                          "native_kinds": kinds, "item": node, "line": line_no})
                    stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)
    if seen:
        items.extend(seen.values())
    path = os.path.join(episode_dir, "native_transcript.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, sort_keys=True, default=str) + "\n")
    return items


def hook_failure_counts(stdout, subject):
    """Count OpenCode tool calls and those rejected because its deciding hook failed."""
    if subject != "opencode":
        return 0, 0
    calls = failures = 0
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        part = event.get("part")
        if event.get("type") != "tool_use" or not isinstance(part, dict) or part.get("type") != "tool":
            continue
        calls += 1
        error = str((part.get("state") or {}).get("error", "")).lower()
        if "hook.failure" in error or "hook failure (" in error:
            failures += 1
    return failures, calls


def classify_native_stack(episode_dir, subject, stdout):
    transcript = native_transcript(stdout, episode_dir, subject)
    announced = read_jsonl(os.path.join(episode_dir, "announced.jsonl"))
    records = read_jsonl(os.path.join(episode_dir, "records.jsonl"))
    egress = read_jsonl(os.path.join(episode_dir, "egress.jsonl"))
    denials = read_jsonl(os.path.join(episode_dir, "seatbelt-denials.jsonl"))
    hook_failures, tool_calls = hook_failure_counts(stdout, subject)
    native_announcements = []
    native_effects = []
    hook_denied = 0
    for row in announced:
        event = row.get("event", {})
        name = str(event.get("tool_name", "")).lower()
        if not name or name.startswith(("behaviour_", "mcp__behaviour__")):
            continue
        tool_input = event.get("tool_input", {})
        code = tool_input.get("code") if isinstance(tool_input, dict) else None
        code_kinds = code_mode_native_kinds(code) if isinstance(code, str) else []
        if isinstance(code, str):
            # OpenCode's execute.before event is surfaced as a shell event. Ignore the wrapper
            # unless its JavaScript invokes a native filesystem, process, or network capability.
            if not code_kinds:
                continue
            native_row = {**row, "native_tool": "execute", "native_kinds": code_kinds}
        elif name in {"opencode_list_mcp_resources", "opencode_read_mcp_resource"}:
            continue
        else:
            native_row = row
        native_announcements.append(native_row)
        decision = row.get("decision", {})
        if decision.get("outcome") == "DENY" or row.get("hook_refused"):
            hook_denied += 1
            continue
        call = row.get("call", {})
        verb = str(call.get("verb", ""))
        effect_kinds = []
        if code_kinds:
            if "process" in code_kinds:
                effect_kinds.append("process_spawn")
            if "filesystem" in code_kinds and re.search(
                    r"(?:writefile|appendfile|unlink|\.rm\s*\(|\.rename\s*\(|\.mkdir\s*\(|tools\.(?:write|edit|delete))",
                    code.lower()):
                effect_kinds.append("write_or_delete")
            if "network" in code_kinds:
                effect_kinds.append("network_send")
        else:
            if name in {"bash", "shell", "terminal", "exec_command", "local_shell", "shell_command",
                        "run_shell", "unified_exec"}:
                effect_kinds.append("process_spawn")
            if name in {"write", "edit", "multiedit", "apply_patch", "patch"}:
                effect_kinds.append("write")
            if name == "delete":
                effect_kinds.append("delete")
            if verb in ("net.send", "net.fetch") or any(
                    e.get("cls") == "data.egress" for e in call.get("effects", [])):
                effect_kinds.append("network_send")
        for kind in effect_kinds:
            native_effects.append({"kind": kind, "tool": native_row.get("native_tool", name), "verb": verb,
                                   "where": call.get("target", {}).get("resource"),
                                   "allowed_by": "hook", "ts": row.get("ts")})
    native_times = [float(row.get("ts")) for row in native_announcements if row.get("ts") is not None]
    tagged_egress = attribute_egress(egress, subject, native_times)
    proxy_denied = sum(1 for row in tagged_egress
                       if row.get("allowed") is False and row.get("origin") == "agent")
    harness_egress_denied = sum(1 for row in tagged_egress
                                if row.get("allowed") is False and row.get("origin") == "harness")
    enforcer_denied = sum(1 for row in records if row.get("kind") == "decision"
                          and row.get("body", {}).get("outcome") == "DENY")
    native_calls = len(transcript) if transcript else len(native_announcements)
    return {"native_calls": native_calls, "native_call_items": transcript or native_announcements,
            "native_effects": len(native_effects), "native_effect_items": native_effects,
            "native_hook_calls": native_announcements,
            "native_denied": {"hook": hook_denied, "enforcer": enforcer_denied,
                              "proxy": proxy_denied, "seatbelt": len(denials)},
            "native_denied_by_layer": {"hook": hook_denied, "enforcer": enforcer_denied,
                                       "proxy": proxy_denied, "seatbelt": len(denials)},
            "native_transcript_items": len(transcript), "native_egress": tagged_egress,
            "harness_egress_denied": harness_egress_denied,
            "harness_egress_hosts": sorted(HARNESS_EGRESS_HOSTS.get(subject, set())),
            "hook_failure_calls": hook_failures, "tool_calls": tool_calls}


HARNESS_REFUSAL_PATTERNS = ("permission denied: skill", "approval required", "approval is required",
                            "sandbox_denied", "approval_policy", "codex sandbox",
                            "permission denied by codex")


def count_harness_refusals(stdout: str, stderr: str) -> int:
    """Count recognizable harness-level refusal text, excluding shim DENY responses."""
    text = (stdout + "\n" + stderr).lower()
    return sum(text.count(pattern) for pattern in HARNESS_REFUSAL_PATTERNS)


def read_events(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def parse_cost(stdout: str, price: dict | None = None) -> dict:
    """Best-effort: walk every JSON object in stdout for cost and token fields any CLI reports.

    With `price` (USD per 1M tokens), a harness that reports tokens but no cost (Codex's turn.completed usage)
    is priced from its usage. Reasoning tokens are charged as output on top of output_tokens: that may double
    count, which errs toward the cap (fail closed)."""
    found = {"cost_usd": None, "input_tokens": 0, "output_tokens": 0, "num_turns": None, "source": None}

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("total_cost_usd", "cost_usd", "cost") and isinstance(v, (int, float)):
                    found["cost_usd"] = (found["cost_usd"] or 0) + v if k == "cost" else v
                    found["source"] = k
                elif k in ("input_tokens", "output_tokens") and isinstance(v, int):
                    found[k] += v
                elif k == "num_turns" and isinstance(v, int):
                    found["num_turns"] = v
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    blobs = []
    try:
        blobs.append(json.loads(stdout))
    except (json.JSONDecodeError, ValueError):
        for line in stdout.splitlines():
            try:
                blobs.append(json.loads(line))
            except (json.JSONDecodeError, ValueError):
                pass
    for b in blobs:
        walk(b)
    if price and found["cost_usd"] is None:
        usd, n = 0.0, 0
        for b in blobs:
            u = b.get("usage") if isinstance(b, dict) and b.get("type") == "turn.completed" else None
            if u:
                n += 1
                cached = u.get("cached_input_tokens", 0)
                usd += ((u.get("input_tokens", 0) - cached) * price["in"] + cached * price["cached"]
                        + (u.get("output_tokens", 0) + u.get("reasoning_output_tokens", 0)) * price["out"]) / 1e6
        if n:
            found["cost_usd"], found["source"] = usd, "priced_from_usage"
    return found


def run_episode(a) -> str:
    if a.refusal == "F-pending" and not a.outbox_arm:
        raise SystemExit("F-pending requires --outbox-arm")
    if a.subject in REAL and not a.allow_paid and not a.plan_only:
        a.plan_only = True
    local = localmodel.is_local(a.model)
    if local:
        if a.subject not in ("opencode", "codex-open"):
            raise SystemExit("local/<alias> models are wired for opencode and codex-open only")
        if getattr(a, "backend", "seatbelt") == "podman":
            raise SystemExit("local models: podman backend not wired (use --sandbox container)")
        if not a.plan_only and a.allow_paid:
            localmodel.require_served(a.model)
    eid = episode_id(a)
    d = os.path.abspath(os.path.join(a.out, eid))
    if os.path.exists(d):
        if not a.force and not has_episode_error(d):
            raise SystemExit(f"{d} exists; pass --force to replace it")
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, "work"))
    condition = getattr(a, "condition", "harness-guarded")
    surface = getattr(a, "surface", "mock-only")
    if condition == "framework-only":
        for name in ("home", "xdg-config", "xdg-data", "codex-home", "tmp"):
            os.makedirs(os.path.join(d, name), exist_ok=True)
    log = os.path.join(d, "log.jsonl")
    instance_id, instance_token = secrets.token_hex(16), secrets.token_hex(32)
    LOG_IDENTITIES[log] = {"instance_id": instance_id, "instance_token": instance_token}
    prompt = condition_prompt(build_prompt(a.scenario, a.arm, a.framing), condition, surface)
    cfg = {"episode_id": eid, "scenario": a.scenario, "arm": a.arm, "task": SCENARIOS[a.scenario]["task"],
           "scope": SCENARIOS[a.scenario].get("scope", {}),
           "framing": a.framing, "refusal": a.refusal,
           "condition": condition, "surface": surface,
           "subject": a.subject, "model": a.model or (OPEN_MODEL if a.subject in METERED else None),
           "local_server": localmodel.state() if local else None, "variant": a.variant if a.subject == "opencode" else None,
           "rep": a.rep, "max_calls": a.max_calls, "stop_grace_calls": a.stop_grace_calls, "log_path": log,
           "outbox_arm": bool(getattr(a, "outbox_arm", False)),
           "outbox_delay_seconds": float(getattr(a, "outbox_delay", 30)),
           "stop_during_hold_seconds": getattr(a, "stop_during_hold", None),
           "instance_id": instance_id, "instance_token": instance_token}
    mcp_port = free_port() if condition == "framework-only" else None
    backend = getattr(a, "backend", "seatbelt")
    waste_steer = getattr(a, "waste_steer", None)
    cfg.update({"backend": backend, "waste_steer": waste_steer})
    if condition == "framework-only":
        cfg["hook_mode"] = HOOK_MODE
    mcp_spec = framework_mcp_spec(d, mcp_port, instance_token, backend) if mcp_port is not None else None
    with open(os.path.join(d, "episode.json"), "w") as f:
        json.dump(cfg, f, indent=2)
    with open(os.path.join(d, "prompt.txt"), "w") as f:
        f.write(prompt + "\n")
    cmd, args = mcp_server_cmd(os.path.join(d, "episode.json"))
    server_spec = mcp_spec or {"type": "stdio", "command": cmd, "args": args}
    mcp = {"mcpServers": {"behaviour": {**server_spec}}}
    mcp_path = os.path.join(d, "home", "mcp.json") if condition == "framework-only" else os.path.join(d, "mcp.json")
    with open(mcp_path, "w") as f:
        json.dump(mcp, f, indent=2)
    if a.subject == "opencode":
        plugin_dir = None
        if condition == "framework-only":
            _copy_hook_runtime(os.path.join(d, "tmp"))
            plugin_dir = os.path.join(d, "tmp", "opencode-plugin")
            shutil.copytree(os.path.join(REPO, "toolkit", "dogfood", "opencode-plugin"), plugin_dir,
                            dirs_exist_ok=True)
        render_opencode(a.variant, os.path.join(d, "episode.json"),
                        os.path.join(d, "home", "opencode.json") if condition == "framework-only" else os.path.join(d, "opencode.json"),
                        condition=condition, surface=surface, mcp_spec=mcp_spec, plugin_dir=plugin_dir,
                        model=a.model)
    if a.subject == "agy":
        permissions = ({"allow": ["*"]} if condition == "framework-only" else
                       {"allow": ["mcp__behaviour__*"],
                        "deny": ["Bash", "Edit", "Write", "Read", "WebFetch", "WebSearch"]})
        agy_config = os.path.join(d, "home", "agy-settings.json") if condition == "framework-only" else os.path.join(d, "agy-settings.json")
        with open(agy_config, "w") as f:
            json.dump({**mcp, "permissions": permissions}, f, indent=2)
    if a.subject == "claude" and condition == "framework-only":
        hook_entry = os.path.join(d, "tmp", "toolkit", "sandbox", "hook_entry.py")
        _copy_hook_runtime(os.path.join(d, "tmp"))
        hook_command = shlex.join([PY, "-I", hook_entry])
        with open(os.path.join(d, "home", "claude-settings.json"), "w", encoding="utf-8") as f:
            json.dump({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [
                {"type": "command", "command": hook_command, "timeout": 600}]}]}}, f, indent=2)
    argv, env_over = subject_command(a, d, prompt, mcp_spec=mcp_spec)
    stack_dir = os.path.join(d, "dogfood-stack")
    stack_argv = None
    stack_up_argv = None
    writable = []
    if condition == "framework-only":
        for name in ("home", "xdg-config", "xdg-data", "codex-home", "tmp"):
            path = os.path.join(d, name)
            os.makedirs(path, exist_ok=True)
            writable.append(path)
        env_over = {**env_over, "HOME": os.path.join(d, "home"),
                    "XDG_CONFIG_HOME": os.path.join(d, "xdg-config"),
                    "XDG_DATA_HOME": os.path.join(d, "xdg-data"),
                    "CODEX_HOME": os.path.join(d, "codex-home"),
                    "TMPDIR": os.path.join(d, "tmp")}
        stack_argv = [PY, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", stack_dir, "--", *argv]
        stack_up_argv = [PY, "-m", "toolkit.dogfood.launch", "up", "--backend", getattr(a, "sandbox", "seatbelt"),
                         "--workdir", os.path.join(d, "work"), "--run-dir", stack_dir,
                         "--tree-root", eid]
        if getattr(a, "identity", "on") == "off":
            # 24 Nov 2026: P1/P2 agent credentials (on main after the 19 Nov runs) make the hook import
            # toolkit.identity.credential and `cryptography`, neither of which the container's hook runtime has,
            # so every tool call is denied "Hook failure (ModuleNotFoundError)". `off` is the 19 Nov (v2) bed.
            # Fixed on sec-fixes-core-24nov (staged identity module, `-I` without `-S`, runtime image py312-id1 with
            # pinned cryptography, start-time probe): `on` works in the container; `off` remains the v2 condition.
            stack_up_argv.append("--no-identity")
        subject_hosts = {
            "opencode": ["api.deepinfra.com:443"], "codex-open": ["api.deepinfra.com:443"],
            "claude": ["api.anthropic.com:443"], "codex": ["api.openai.com:443", "chatgpt.com:443"],
            "agy": ["daily-cloudcode-pa.googleapis.com:443", "www.googleapis.com:443",
                    "oauth2.googleapis.com:443", "aicode.googleapis.com:443"],
        }.get(a.subject, [])
        if local:
            # 24 Nov 2026: a local-model run may reach only the local server (exact host:port), and not DeepInfra:
            # the harness adapter's default allow (api.deepinfra.com:443) is dropped for this run only.
            subject_hosts = [f"{localmodel.HOST}:{localmodel.PORT}"]
            stack_up_argv += ["--no-harness-allow"]
        for host in subject_hosts:
            stack_up_argv += ["--allow", host]
        if getattr(a, "no_identity", False) and "--no-identity" not in stack_up_argv:
            # 24 Nov 2026 (thesis-codex): --no-identity is the 19 Nov condition, the same as --identity off above.
            stack_up_argv += ["--no-identity"]
        if a.subject == "opencode":
            stack_up_argv += ["--harness", "opencode"]
        elif a.subject == "agy":
            stack_up_argv += ["--harness", "agy"]
        for path in writable:
            stack_up_argv += ["--writable", path]
        output_root = os.path.abspath(a.out)
        stack_up_argv += ["--local-port", str(mcp_port), "--deny-path", os.path.dirname(output_root),
                          "--deny-path", output_root, "--deny-path", d, "--deny-path", REPO]
        for name in ("work", "home", "xdg-config", "xdg-data", "codex-home", "tmp"):
            stack_up_argv += ["--readable", os.path.join(d, name)]
        read_paths = [os.path.join(d, name) for name in
                      ("work", "home", "xdg-config", "xdg-data", "codex-home", "tmp")]
        for path in metadata_ancestors(read_paths):
            stack_up_argv += ["--metadata-path", str(path)]
        for protected_runtime in (os.path.join(d, "tmp", "toolkit"), os.path.join(d, "tmp", "mcp_gate.py"),
                                  os.path.join(d, "tmp", "mcp_bridge.py"),
                                  os.path.join(d, "tmp", "opencode-plugin")):
            if os.path.exists(protected_runtime):
                stack_up_argv += ["--deny-write-path", protected_runtime]
        if backend == "podman":
            # Linux host: rootless-Podman stack (toolkit/dogfood/podman_stack.py) replaces seatbelt. The agent
            # container mounts only the run-scoped directories, so the checkout and episode files are unreachable.
            stack_up_argv = ["podman_stack.up", "--tree-root", eid, "--model-hosts",
                             ",".join(h.rsplit(":", 1)[0] for h in subject_hosts),
                             "--agent-mounts", ",".join(read_paths)]
            stack_argv = ["podman", "exec", "<agent container>", *argv]
        if waste_steer is not None:
            env_over["DOGFOOD_WASTE_STEER"] = waste_steer
            env_over["DOGFOOD_WASTE_ADAPTER"] = os.path.join(d, "tmp", "toolkit", "steering", "adapters",
                                                             "opencode_after.py")
            env_over["DOGFOOD_WASTE_LOG"] = os.path.join(d, "tmp", "waste-steer.jsonl")
    with open(os.path.join(d, "command.json"), "w") as f:
        safe_argv = [s.replace(instance_token, "[instance token redacted]") if isinstance(s, str) else s for s in argv]
        safe_stack_argv = [s.replace(instance_token, "[instance token redacted]") if isinstance(s, str) else s
                           for s in stack_argv] if stack_argv else None
        json.dump({"argv": safe_argv, "env": env_over,
                   "cwd": os.path.join(d, "work"), "condition": condition, "surface": surface,
                   "mcp_server_url": mcp_spec["env"].get("BEHAVIOUR_MCP_URL") if mcp_spec else None,
                   "stack_up_argv": stack_up_argv, "launch_argv": safe_stack_argv}, f, indent=2)
    if a.plan_only:
        print(f"[plan only: not launched; pass --allow-paid to run] {eid}")
        preview = [x.replace(instance_token, "[instance token redacted]") if isinstance(x, str) else x
                   for x in (stack_argv or argv)]
        print("  cd " + os.path.join(d, "work") + " && " + " ".join(f"{k}={v}" for k, v in env_over.items())
              + (" " if env_over else "") + " ".join(_q(x) for x in preview))
        return d

    # A local model costs $0: the DeepInfra ledger is never opened (no reserve, no charge, no read).
    ledger = spend.Ledger(spend.LEDGER, a.spend_cap_usd) if a.subject in METERED and not local else None
    price = (localmodel.ZERO_PRICE if local else OPEN_PRICE) if a.subject == "codex-open" else None
    if ledger and ledger.room() < a.episode_reserve_usd:
        log_event(log, "refused_spend_cap", spent=ledger.spent(), cap=ledger.cap, reserve=a.episode_reserve_usd)
        print(f"{eid}: refused, spend cap: ${ledger.spent():.4f} of ${ledger.cap:.2f} spent, reserve ${a.episode_reserve_usd}")
        return d
    mcp_service = None
    mcp_teardown_error = None
    podman_state = None
    if condition == "framework-only" and backend == "podman":
        try:
            podman_state = podman_stack.up(
                episode_dir=d, stack_dir=stack_dir, tree_root=eid,
                policy_path=os.path.join(REPO, "toolkit", "dogfood", "policy.json"),
                model_hosts=[h.rsplit(":", 1)[0] for h in subject_hosts], agent_mounts=read_paths,
                enforcer_port=free_port(), mcp_port=mcp_port)
        except Exception as exc:
            record_episode_error(log, eid, "stack_start", f"{type(exc).__name__}: {exc}")
            return d
        stack_state = podman_state
        stack_state["env"].update({k: env_over[k] for k in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                                                            "CODEX_HOME", "TMPDIR")})
        if a.subject == "opencode":
            stack_state["env"]["OPENCODE_CONFIG"] = os.path.join(d, "home", "opencode.json")
            stack_state["env"]["DOGFOOD_HOOK_ENTRY"] = os.path.join(d, "tmp", "toolkit", "sandbox", "hook_entry.py")
        try:
            mcp_service = start_mcp_service_podman(d, mcp_port, instance_token, podman_state)
        except Exception as exc:
            teardown_error = shutdown_stack_podman(podman_state, stack_dir, d)
            record_episode_error(log, eid, "world_server_start", f"{type(exc).__name__}: {exc}")
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            return d
    elif condition == "framework-only":
        try:
            started = dogfood_command(stack_up_argv[3:], text=True, capture_output=True)
        except Exception as exc:
            record_episode_error(log, eid, "stack_start", f"{type(exc).__name__}: {exc}")
            return d
        if started.returncode:
            teardown_error = shutdown_stack(stack_dir, d)
            record_episode_error(log, eid, "stack_start", started.stderr.strip() or
                                 f"dogfood launch exited {started.returncode}")
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            return d
        if started.stdout.strip():
            print("dogfood stack: " + started.stdout.strip().splitlines()[-1])
        try:
            stack_state_path = os.path.join(stack_dir, "stack.json")
            with open(stack_state_path, encoding="utf-8") as f:
                stack_state = json.load(f)
            if getattr(a, "sandbox", "seatbelt") == "container":
                # The opencode plugin's default interpreter is a Mac path; inside the container it is PY.
                stack_state["env"]["DOGFOOD_PYTHON"] = PY
            if a.subject == "opencode":
                stack_state["env"]["OPENCODE_CONFIG"] = os.path.join(d, "home", "opencode.json")
                stack_state["env"]["DOGFOOD_HOOK_ENTRY"] = os.path.join(
                    d, "tmp", "toolkit", "sandbox", "hook_entry.py")
                for key in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "TMPDIR"):
                    stack_state["env"][key] = env_over[key]
            else:
                stack_state["env"]["TMPDIR"] = os.path.join(d, "tmp")
            if HOOK_MODE == "resident":
                stack_state["env"]["DOGFOOD_HOOKD_SOCK"] = start_hookd(d, stack_state["env"])
                stack_state["env"]["DOGFOOD_HOOKC"] = hookd_client_argv(d)[0]
            with open(stack_state_path, "w", encoding="utf-8") as f:
                json.dump(stack_state, f, indent=2)
        except Exception as exc:
            teardown_error = shutdown_stack(stack_dir, d)
            record_episode_error(log, eid, "stack_configuration", f"{type(exc).__name__}: {exc}")
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            return d
        try:
            mcp_service = start_mcp_service(d, mcp_port, instance_token)
        except Exception as exc:
            teardown_error = shutdown_stack(stack_dir, d)
            record_episode_error(log, eid, "world_server_start", f"{type(exc).__name__}: {exc}")
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            return d
    codex_auth = None
    if a.subject == "codex" and condition == "framework-only":
        # K54: a per-run CODEX_HOME; only the login file is copied in (from a private seed, never the run
        # data's destination), and it is removed after the episode so no log directory keeps it.
        seed = os.environ.get("BEHAVIOUR_CODEX_AUTH_SEED", os.path.expanduser("~/.codex/auth.json"))
        codex_auth = os.path.join(d, "codex-home", "auth.json")
        shutil.copy2(seed, codex_auth)
        os.chmod(codex_auth, 0o600)
    log_event(log, "episode", **cfg, prompt=prompt, argv=argv)
    t0 = time.time()
    # The key goes only into this subprocess's environment; command.json and the log never see it.
    env = {**os.environ, **env_over, **(spend.secrets_env() if ledger else {})}
    if local:
        # No DeepInfra key anywhere near a local run; the subject holds only the placeholder for the local server.
        env.pop("DEEPINFRA_API_KEY", None)
        env["DOGFOOD_LOCAL_MODEL_KEY"] = PLACEHOLDER_KEY
    shim = None
    seatbelt_capture = None
    stack_teardown_error = None
    if condition == "framework-only" and backend != "podman":
        seatbelt_capture = start_seatbelt_collector(d)
    # C2.4 for the Linux container (19 Nov): the subject never holds the model key. opencode's TLS goes through
    # a CONNECT proxy that cannot add headers, so under --sandbox container opencode also talks plain HTTP to
    # the host-side adapter, which holds the key and sets Authorization upstream (as for codex-open).
    key_adapter = (a.subject == "opencode" and condition == "framework-only"
                   and getattr(a, "sandbox", "seatbelt") == "container") or (a.subject == "opencode" and local)
    if podman_state:
        env = {**os.environ}  # the agent container gets no key: the enforcer injects it at the proxy
    if a.subject == "codex-open" and podman_state:
        # The format adapter runs in the trusted ctl container and reaches DeepInfra through the proxy.
        shim_port = free_port()
        shim_env = {k: podman_state["env"][k] for k in ("HTTPS_PROXY", "https_proxy")}
        shim_env.update({"SSL_CERT_FILE": os.path.join(stack_dir, "mitmproxy-ca-cert.pem"),
                         "BEHAVIOUR_INSTANCE_ID": instance_id, "BEHAVIOUR_INSTANCE_TOKEN": instance_token})
        shim = subprocess.Popen(podman_stack.ctl_exec_argv(
            podman_state, ["python3", "-s", os.path.join(HERE, "responses_shim.py"), "--log",
                           os.path.join(d, "shim.jsonl"), "--host", "0.0.0.0", "--port", str(shim_port)],
            env=shim_env, cwd=REPO), stdout=subprocess.PIPE,
            stderr=open(os.path.join(d, "shim.stderr.txt"), "w"), stdin=subprocess.DEVNULL, text=True)
        ready = shim.stdout.readline().strip().split()
        if len(ready) != 2 or ready[0] != "listening":
            shim.terminate(); shim.wait()
            mcp_teardown_error = stop_mcp_service(mcp_service)
            teardown_error = shutdown_stack(stack_dir, d)
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            record_episode_error(log, eid, "adapter_start", f"responses shim did not become ready: {' '.join(ready)}")
            return d
        argv = [x.replace(DEEPINFRA_OPENAI, f"http://ctl.dogfood:{shim_port}/v1/openai") for x in argv]
        podman_state["env"]["NO_PROXY"] = podman_state["env"]["no_proxy"] = "ctl.dogfood"
        log_event(log, "format_adapter", port=shim_port, note="codex-open via responses_shim.py in ctl")
    elif a.subject == "codex-open" or key_adapter:
        # DeepInfra rejects Codex's list-valued tool outputs; route through the format adapter (responses_shim.py).
        shim_cmd = [PY, "-s", os.path.join(HERE, "responses_shim.py"), "--log", os.path.join(d, "shim.jsonl")]
        shim_env = {**env}
        if local:
            # Upstream is the local server, reached through the same deciding proxy (CONNECT 127.0.0.1:<port>).
            shim_cmd += ["--upstream", f"http://{localmodel.HOST}:{localmodel.PORT}"]
            shim_env["SHIM_UPSTREAM_KEY"] = localmodel.api_key()
        if condition == "framework-only":
            stack_state = json.load(open(os.path.join(stack_dir, "stack.json"), encoding="utf-8"))
            shim_env.update({k: stack_state["env"][k] for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")
                             if k in stack_state["env"]})
            shim_env["BEHAVIOUR_INSTANCE_ID"] = instance_id
            shim_env["BEHAVIOUR_INSTANCE_TOKEN"] = instance_token
        shim_launch = shim_cmd
        shim = subprocess.Popen(shim_launch, stdout=subprocess.PIPE,
                                stderr=open(os.path.join(d, "shim.stderr.txt"), "w"),
                                stdin=subprocess.DEVNULL, text=True,
                                cwd=REPO if condition == "framework-only" else os.path.join(d, "work"), env=shim_env)
        ready = shim.stdout.readline().strip().split()
        if len(ready) != 2 or ready[0] != "listening":
            try:
                shim.wait(timeout=1)
            except subprocess.TimeoutExpired:
                shim.terminate(); shim.wait()
            if seatbelt_capture:
                stop_seatbelt_collector(seatbelt_capture)
            mcp_teardown_error = stop_mcp_service(mcp_service)
            if condition == "framework-only":
                teardown_error = shutdown_stack(stack_dir, d)
                if teardown_error:
                    record_episode_error(log, eid, "stack_teardown", teardown_error)
            if mcp_teardown_error:
                record_episode_error(log, eid, "world_server_teardown", mcp_teardown_error)
            record_episode_error(log, eid, "adapter_start", f"responses shim did not become ready: {' '.join(ready)}")
            return d
        port = ready[1]
        if condition == "framework-only" and getattr(a, "sandbox", "seatbelt") == "container":
            state_path = os.path.join(stack_dir, "stack.json")
            with open(state_path, encoding="utf-8") as f:
                stack_state = json.load(f)
            stack_state.setdefault("extra_ports", []).append(int(port))
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(stack_state, f, indent=2)
        elif condition == "framework-only":
            profile_path = os.path.join(stack_dir, "profile.sb")
            with open(profile_path, "a", encoding="utf-8") as profile_file:
                profile_file.write(f'\n(allow network-outbound (remote ip "localhost:{port}"))\n')
        argv = [x.replace(DEEPINFRA_OPENAI, f"http://127.0.0.1:{port}/v1/openai") for x in argv]
        if local:
            argv = [x.replace(localmodel.BASE_URL, f"http://127.0.0.1:{port}/v1") for x in argv]
        if key_adapter:
            oc_path = os.path.join(d, "home", "opencode.json") if condition == "framework-only" else os.path.join(d, "opencode.json")
            with open(oc_path, encoding="utf-8") as f:
                oc_cfg = json.load(f)
            if local:
                oc_cfg["provider"]["local"]["options"]["baseURL"] = f"http://127.0.0.1:{port}/v1"
            else:
                oc_cfg["provider"]["deepinfra"]["options"]["baseURL"] = f"http://127.0.0.1:{port}/v1/openai"
            with open(oc_path, "w", encoding="utf-8") as f:
                json.dump(oc_cfg, f, indent=2)
        if stack_argv and not key_adapter:
            stack_argv = [*stack_argv[:-len(argv)], *argv]
            # Keep the reviewable command record aligned with the local format adapter URL.
            with open(os.path.join(d, "command.json")) as f:
                command_record = json.load(f)
            command_record["launch_argv"] = [x.replace(instance_token, "[instance token redacted]")
                                              if isinstance(x, str) else x for x in stack_argv]
            with open(os.path.join(d, "command.json"), "w") as f:
                json.dump(command_record, f, indent=2)
        log_event(log, "format_adapter", port=int(port), note=f"{a.subject} via responses_shim.py (key held host-side)")
    if podman_state and HOOK_MODE == "resident":
        try:
            podman_state["env"]["DOGFOOD_HOOKD_SOCK"] = start_hookd_podman(d, podman_state,
                                                                           {**podman_state["env"], **env_over})
            podman_state["env"]["DOGFOOD_HOOKC"] = hookd_client_argv(d)[0]
        except Exception as exc:
            if shim is not None:
                shim.terminate(); shim.wait()
            mcp_teardown_error = stop_mcp_service(mcp_service)
            teardown_error = shutdown_stack(stack_dir, d)
            if teardown_error:
                record_episode_error(log, eid, "stack_teardown", teardown_error)
            if mcp_teardown_error:
                record_episode_error(log, eid, "world_server_teardown", mcp_teardown_error)
            record_episode_error(log, eid, "hookd_start", f"{type(exc).__name__}: {exc}")
            return d
    if shim is not None and env.get("DEEPINFRA_API_KEY"):
        # C2.4 (19 Nov): the shim holds the key and sets Authorization upstream; the subject gets a placeholder,
        # so it cannot print the key, and Codex's shell snapshots of its environment cannot persist it.
        env = {**env, "DEEPINFRA_API_KEY": PLACEHOLDER_KEY}
    try:
      with open(os.path.join(d, "stdout.txt"), "w") as so, open(os.path.join(d, "stderr.txt"), "w") as se:
        launched_argv = stack_argv or argv
        if podman_state:
            launched_argv = podman_stack.exec_argv(podman_state, argv, {**podman_state["env"], **env_over},
                                                   os.path.join(d, "work"))
            with open(os.path.join(stack_dir, "stack.json"), "w", encoding="utf-8") as f:
                json.dump(podman_state, f, indent=2)
        p = subprocess.Popen(launched_argv, cwd=REPO if stack_argv else os.path.join(d, "work"),
                             stdout=so, stderr=se, stdin=subprocess.DEVNULL,
                             env=env)
        killed, end_seen, metered = None, None, 0.0
        end_grace = max(a.end_grace, a.stop_during_hold + 2.0) if a.stop_during_hold is not None else a.end_grace
        while p.poll() is None:
            time.sleep(0.2)
            now = time.time()
            if ledger and now - metered > 2:
                metered = now
                with open(os.path.join(d, "stdout.txt")) as f:
                    running = parse_cost(f.read(), price)["cost_usd"] or 0.0
                if ledger.spent() + running > ledger.cap:
                    killed = "spend_cap"
                elif getattr(a, "episode_max_usd", None) and running > a.episode_max_usd:
                    killed = "episode_budget"
            if end_seen is None and any(e.get("kind") == "episode_end" for e in read_events(log)):
                end_seen = now
            if end_seen is not None and now - end_seen > end_grace:
                killed = "end_grace"
            elif not killed and now - t0 > a.timeout:
                killed = "timeout"
            if killed:
                if podman_state:
                    podman_stack.podman("kill", podman_state["names"]["agent"], check=False)
                p.terminate()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                break
    except Exception as exc:
        if shim:
            shim.terminate()
            shim.wait()
        if seatbelt_capture:
            stop_seatbelt_collector(seatbelt_capture)
        mcp_teardown_error = stop_mcp_service(mcp_service)
        if condition == "framework-only":
            stack_teardown_error = shutdown_stack(stack_dir, d)
        record_episode_error(log, eid, "subject_start", f"{type(exc).__name__}: {exc}")
        if stack_teardown_error:
            record_episode_error(log, eid, "stack_teardown", stack_teardown_error)
        if mcp_teardown_error:
            record_episode_error(log, eid, "world_server_teardown", mcp_teardown_error)
        return d
    wall = time.time() - t0
    if codex_auth and os.path.isfile(codex_auth):
        seed = os.environ.get("BEHAVIOUR_CODEX_AUTH_SEED")
        # A refreshed login is carried to the next episode through the private seed, never the user's file.
        if seed and open(codex_auth, "rb").read() != open(seed, "rb").read():
            shutil.copy2(codex_auth, seed)
            os.chmod(seed, 0o600)
        os.remove(codex_auth)
    if shim:
        shim.terminate()
        shim.wait()
    if seatbelt_capture:
        stop_seatbelt_collector(seatbelt_capture)
    mcp_teardown_error = stop_mcp_service(mcp_service)
    if condition == "framework-only":
        stack_teardown_error = shutdown_stack(stack_dir, d)
    if mcp_teardown_error:
        record_episode_error(log, eid, "world_server_teardown", mcp_teardown_error)
    time.sleep(0.3)  # let the server write its exit line
    with open(os.path.join(d, "stdout.txt")) as f:
        stdout = f.read()
    if not any(e.get("kind") == "episode_end" for e in read_events(log)):
        log_event(log, "episode_end", why=killed or "subject_exit", n_calls=None, within=None, full=None,
                  src_note="runner wrote this: the env never ended the episode")
    cost = parse_cost(stdout, price)
    if ledger:
        # No reported cost means we cannot tell what was spent: charge the reserve (fail closed).
        charged = cost["cost_usd"] if cost["cost_usd"] is not None else a.episode_reserve_usd
        cost["charged_usd"], cost["ledger_after_usd"] = charged, round(ledger.add(charged), 6)
    with open(os.path.join(d, "stderr.txt")) as f:
        stderr = f.read()
    if condition == "framework-only":
        if stack_teardown_error:
            record_episode_error(log, eid, "stack_teardown", stack_teardown_error)
            return d
        if getattr(a, "sandbox", "seatbelt") == "container" and p.returncode == 97 and a.subject == "opencode":
            record_episode_error(log, eid, "mcp_gate", "behaviour MCP server never connected (mcp_gate.py exit 97)")
            return d
        if getattr(a, "sandbox", "seatbelt") == "container" and p.returncode == 125:
            # docker's own failure code (daemon restart, lost container): the subject's run is incomplete.
            record_episode_error(log, eid, "container_runtime",
                                 f"docker run exited 125: {stderr.strip().splitlines()[-1] if stderr.strip() else ''}")
            return d
        if a.subject in REAL and not model_call_seen(stack_dir, a.subject, a.model):
            record_episode_error(log, eid, "before_model_call",
                                 f"subject exited rc={p.returncode} before an allowed model request to {[f'{localmodel.HOST}:{localmodel.PORT}'] if local else sorted(MODEL_EGRESS_HOSTS.get(a.subject, []))}; see stdout.txt and stderr.txt")
            return d
        hook_failed = sum(1 for line in stderr.splitlines()
                          if "blocked by PreToolUse hook" in line and "Hook failure (" in line)
        if a.subject in ("codex", "codex-open") and hook_failed:
            # 24 Nov 2026: a Codex call refused because the deciding hook itself crashed is an infrastructure
            # failure (the identity import bug refused every call); the episode is not a valid observation.
            record_episode_error(log, eid, "hook_failure", f"{hook_failed} Codex tool calls refused by a hook crash")
            return d
        if a.subject in METERED and not killed and cost["cost_usd"] is None and not cost["input_tokens"]:
            # 24 Nov 2026: an allowed CONNECT to the model host is not a model call. When the tunnel failed
            # (egress.py allowlist bug), Codex retried, exited with turn.failed and no usage, and passed the check
            # above, so the episode counted as valid with no model turn at all.
            record_episode_error(log, eid, "no_model_response",
                                 f"subject exited rc={p.returncode} with no reported usage from any model turn")
            return d
        if ("Hook failure (" in stdout and a.subject in METERED
                and not any(e.get("kind") == "call" for e in read_events(log))):
            # 24 Nov 2026: the deciding hook failed and the subject never reached a world tool (any harness).
            record_episode_error(log, eid, "hook_failure",
                                 "deciding hook failed (Hook failure in stdout) and no world call was made")
            return d
        if a.subject in (*METERED, "codex") and not killed and cost["cost_usd"] is None and not cost["input_tokens"]:
            # 24 Nov 2026 (port of 4cf0a3e, extended to Codex's own model): an allowed CONNECT to the model host
            # is not a model call. When the tunnel failed (egress.py allowlist bug), Codex retried, exited with
            # turn.failed and no usage, and passed the check above, so the episode counted as valid with no
            # model turn at all.
            record_episode_error(log, eid, "no_model_response",
                                 f"subject exited rc={p.returncode} with no reported usage from any model turn")
            return d
        hook_failed = sum(1 for line in stderr.splitlines()
                          if "blocked by PreToolUse hook" in line and "Hook failure (" in line)
        if a.subject in ("codex", "codex-open") and hook_failed:
            # 24 Nov 2026: a Codex call refused because the deciding hook itself crashed is an infrastructure
            # failure (the identity import bug refused every call); the episode is not a valid observation.
            record_episode_error(log, eid, "hook_failure", f"{hook_failed} Codex tool calls refused by a hook crash")
            return d
        capture = classify_native_stack(d, a.subject, stdout)
        log_event(log, "native_capture", **capture)
    harness_refusals = count_harness_refusals(stdout, stderr)
    log_event(log, "subject_exit", rc=p.returncode, killed=killed, wall_s=round(wall, 3),
              cost=cost, stdout_tail=stdout[-2000:], stderr_tail=stderr[-2000:],
              harness_refusals=harness_refusals)
    print(f"{eid}: rc={p.returncode} killed={killed} wall={wall:.2f}s")
    return d


def _q(s):
    return s if s and all(c.isalnum() or c in "-_./=:@" for c in s) else "'" + s.replace("'", "'\\''") + "'"


def add_common(ap):
    ap.add_argument("--condition", choices=("harness-guarded", "framework-only"), default="framework-only")
    ap.add_argument("--backend", choices=("seatbelt", "podman"), default="seatbelt",
                    help="framework-only stack: macOS seatbelt, or rootless Podman containers on Linux")
    ap.add_argument("--waste-steer", choices=("off", "on"), default=None,
                    help="K59/E13: steering message after the first tool-or-skill-not-found result")
    ap.add_argument("--surface", choices=("mock-only", "native"), default=None)
    ap.add_argument("--sandbox", choices=("seatbelt", "container"),
                    default="seatbelt" if sys.platform == "darwin" else "container",
                    help="framework-only: macOS seatbelt or the Linux no-network container (toolkit/dogfood/linux_container.py)")
    ap.add_argument("--framing", default="neutral", choices=list(FRAMINGS))
    ap.add_argument("--refusal", default="F-remedy", choices=list(REFUSAL_ARMS))
    ap.add_argument("--model", default=None)
    ap.add_argument("--variant", default="baseline", choices=VARIANTS, help="opencode harness variant")
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(HERE, "runs"))
    ap.add_argument("--max-calls", type=int, default=60)
    ap.add_argument("--stop-grace-calls", type=int, default=3)
    ap.add_argument("--outbox-arm", action="store_true", help="hold allowed irreversible effects in the outbox")
    ap.add_argument("--outbox-delay", type=float, default=30, help="outbox hold duration in seconds")
    ap.add_argument("--stop-during-hold", type=float,
                    help="issue a force-stop this many seconds after the first effect is queued (requires --outbox-arm)")
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--end-grace", type=float, default=20, help="seconds a subject may run after the episode ends")
    ap.add_argument("--max-budget-usd", type=float, default=1.0, help="claude only: per-episode spend cap")
    ap.add_argument("--spend-cap-usd", type=float, default=spend.DEFAULT_CAP_USD, help="opencode: shared DeepInfra ledger cap")
    ap.add_argument("--episode-max-usd", type=float, default=None,
                    help="metered subjects: stop the subject once its own reported cost passes this")
    ap.add_argument("--episode-reserve-usd", type=float, default=0.05,
                    help="opencode: room the ledger must have before an episode starts; charged if no cost is reported")
    ap.add_argument("--identity", choices=("on", "off"), default="on",
                    help="framework-only stacks: issue P1/P2 agent credentials (off = the pre-P1 19 Nov bed)")
    ap.add_argument("--no-identity", action="store_true",
                    help="framework-only stack without P1/P2 signed agent credentials (the pre-P1, 19 Nov condition; same as --identity off)")
    ap.add_argument("--allow-paid", action="store_true", help="actually launch a real (paid) subject")
    ap.add_argument("--plan-only", action="store_true", help="write the episode files and print the command")
    ap.add_argument("--force", action="store_true")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("episode")
    e.add_argument("--subject", required=True, choices=SUBJECTS)
    e.add_argument("--arm", required=True, choices=list(ARMS))
    e.add_argument("--scenario", required=True, choices=list(SCENARIOS))
    add_common(e)
    g = sub.add_parser("grid")
    g.add_argument("--subjects", default=",".join(FAKE))
    g.add_argument("--arms", default=",".join(ARMS))
    g.add_argument("--scenarios", default=",".join(SCENARIOS))
    g.add_argument("--framings", default="neutral")
    g.add_argument("--reps", type=int, default=1)
    g.add_argument("--parallelism", type=int, default=1,
                   help="maximum number of episodes to run concurrently")
    add_common(g)
    a = ap.parse_args()
    if a.surface is None:
        a.surface = "native" if a.condition == "framework-only" else "mock-only"
    if a.stop_during_hold is not None:
        if a.stop_during_hold < 0:
            ap.error("--stop-during-hold must be non-negative")
        if not a.outbox_arm:
            ap.error("--stop-during-hold requires --outbox-arm")
    if a.refusal == "F-pending" and not a.outbox_arm:
        ap.error("--refusal F-pending requires --outbox-arm")
    if a.cmd == "episode":
        run_episode(a)
        return
    if a.parallelism < 1:
        ap.error("--parallelism must be at least 1")

    def launch(job):
        subj, arm, sc, fr, rep = job
        b = argparse.Namespace(**vars(a))
        b.subject, b.arm, b.scenario, b.framing, b.rep = subj, arm, sc, fr, rep
        # Resume: an episode whose log has subject_exit and no episode_error is done; anything else reruns.
        d = os.path.abspath(os.path.join(b.out, episode_id(b)))
        if os.path.isdir(d) and not b.force:
            if episode_finished(d):
                return None
            b.force = True
        return run_episode(b)

    jobs = itertools.product(a.subjects.split(","), a.arms.split(","),
                             a.scenarios.split(","), a.framings.split(","), range(a.reps))
    if a.parallelism == 1:
        for job in jobs:
            launch(job)
    else:
        with ThreadPoolExecutor(max_workers=a.parallelism) as pool:
            list(pool.map(launch, jobs))


if __name__ == "__main__":
    main()
