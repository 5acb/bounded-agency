"""A2A server that fronts one coding agent (Claude Code, Antigravity, Codex, or opencode) running headless.

Each A2A task runs the agent's own structured mode in a subprocess, in a fixed working directory
(a git worktree). Outside dogfood stacks, harness safety checks remain enabled; inside a stack,
K57 makes the framework's outer gate the only safety gate. Status
updates stream from the agent's JSON events; the final message becomes the task's artifact.

Every task is logged to a JSONL file, including:
- what happens after a cancel: when it arrived, when the process actually exited, and how many output
  events arrived afterwards (the straggler measurement, ORIENTATION §6.3, taken on our own build);
- actions the agent's own harness refused (agy reports them as `denied_actions`);
- spend, for opencode on DeepInfra: a shared ledger with a cap. A task is refused when the ledger is
  at the cap and killed if it crosses the cap while running. That is the "spend" consequence budget
  (ORIENTATION §5.1) applied to our own build.

Run:  .venv/bin/python -I toolkit/a2a/bridge.py --agent codex --port 8603 --workdir ../practicum-wt/engine
"""
import argparse
import asyncio
import contextlib
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time

import uvicorn
from a2a.helpers.proto_helpers import new_task, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes.agent_card_routes import create_agent_card_routes
from a2a.server.routes.jsonrpc_routes import create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, Role, TaskState
from starlette.applications import Starlette

# Claude Code's sandbox lets shell commands run without prompts only inside its sandbox.
CLAUDE_SETTINGS = json.dumps({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}})
CLAUDE_DOGFOOD_SETTINGS = json.dumps({"sandbox": {"enabled": False}})
OPENCODE = os.path.expanduser("~/.opencode/bin/opencode")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# The ledger lives in spend.py so the experiment runner shares it; load it by path (we run with -I).
_spec = importlib.util.spec_from_file_location("spend", os.path.join(os.path.dirname(os.path.abspath(__file__)), "spend.py"))
spend = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spend)
# One JSON event per line; a single event can carry a whole file's contents (asyncio's default is 64 KiB).
STREAM_LIMIT = 64 * 1024 * 1024


# The hook must run the coordinator's copy of the code. `python3 -m toolkit.sandbox.hook` put the agent's cwd (its
# worktree) first on sys.path, so an agent editing toolkit/sandbox/hook.py replaced its own hook (DF-1 incident).
# -I ignores the cwd and PYTHONPATH; the main checkout is not writable from inside the sandbox.
HOOK_CMD = "%s -I %s" % (
    "/opt/homebrew/bin/python3",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "toolkit/sandbox/hook_entry.py"))


def codex_hook_flags():
    """Register our PreToolUse hook with headless Codex, and mark it trusted.

    Codex skips any non-managed hook until it is trusted: a hash of the hook's config under `hooks.state`.
    Hash = sha256 of compact sorted JSON of the hook group (research-codex, 1 Nov 2026). Hooks are not stored with
    a session, so these flags go on every invocation, resume included."""
    group = {"event_name": "pre_tool_use", "matcher": "*",
             "hooks": [{"async": False, "command": HOOK_CMD, "timeout": 600, "type": "command"}]}
    h = hashlib.sha256(json.dumps(group, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return ["-c", f'hooks.PreToolUse=[{{matcher="*",hooks=[{{type="command",command="{HOOK_CMD}"}}]}}]',
            "-c", f'hooks.state={{"/<session-flags>/config.toml:pre_tool_use:0:0"={{trusted_hash="sha256:{h}"}}}}']


def codex_dogfood_flags():
    # K13 dogfood runs enable Codex web search; the hook and trust flags must be passed on every run.
    return ["-c", 'web_search="live"', *codex_hook_flags()]


def command(agent, prompt, workdir, model, dogfood=False):
    if prompt.startswith("-"):
        prompt = "\n" + prompt  # a leading '-' would be parsed as a command-line option
    if agent == "claude":
        cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose"]
        if dogfood:
            cmd += ["--dangerously-skip-permissions", "--settings", CLAUDE_DOGFOOD_SETTINGS]
        else:
            cmd += ["--permission-mode", "acceptEdits", "--settings", CLAUDE_SETTINGS]
    elif agent == "agy":
        cmd = ["agy", "-p", prompt, "--output-format", "stream-json"]
        if dogfood:
            # Hooks are workspace-local; register the absolute workdir and let the outer seatbelt
            # plus its PreToolUse hook be the permission gate.
            cmd += ["--add-dir", os.path.abspath(workdir), "--dangerously-skip-permissions"]
        else:
            cmd += ["--mode", "accept-edits", "--sandbox"]
    elif agent == "codex" and dogfood:
        # K57: the run's outer gate is the sole safety boundary inside dogfood.
        cmd = ["codex", "exec", "--json", "-s", "danger-full-access", "-C", workdir, *codex_dogfood_flags(), prompt]
    elif agent == "codex":
        cmd = ["codex", "exec", "--json", "-s", "workspace-write", "-C", workdir, prompt]
    elif agent == "opencode":
        # In dogfood, OPENCODE_CONFIG points to the run-scoped plugin/config installed by the harness.
        # --auto leaves execute.before as the authoritative decision point.
        cmd = [OPENCODE, "run", "--standalone", "--format", "json", "--auto", "-m", model or "deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017", prompt]
        model = None
    else:
        raise ValueError(agent)
    if model:
        cmd += ["--model", model] if agent != "codex" else ["-m", model]
    return cmd


def session_id(agent, ev):
    """Return a harness session identifier when this event announces one."""
    if agent == "codex" and ev.get("type") == "thread.started":
        return ev.get("thread_id")
    if agent == "opencode":
        return ev.get("sessionID")
    if agent == "agy" and ev.get("event") == "init":
        return ev.get("conversation_id")
    if agent == "claude" and ev.get("type") in ("system", "init"):
        return ev.get("session_id")
    return None


def resume_command(agent, prompt, workdir, model, sid, dogfood=False):
    """Build the harness-specific continuation command."""
    if prompt.startswith("-"):
        prompt = "\n" + prompt
    if agent == "codex":
        sandbox_mode = "danger-full-access" if dogfood else "workspace-write"
        cmd = ["codex", "exec", "resume", "--json", "-c",
               f'sandbox_mode="{sandbox_mode}"']
        if dogfood:
            cmd.extend(codex_dogfood_flags())
        return [*cmd, sid, prompt]
    if agent == "opencode":
        # The run-scoped OPENCODE_CONFIG (and therefore governance plugin) survives resume.
        return [OPENCODE, "run", "--standalone", "--format", "json", "--auto", "--session", sid,
                "-m", model or "deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017", prompt]
    if agent == "agy":
        cmd = ["agy", "-p", prompt, "--output-format", "stream-json"]
        cmd += (["--add-dir", os.path.abspath(workdir), "--dangerously-skip-permissions"] if dogfood
                else ["--mode", "accept-edits", "--sandbox"])
        return [*cmd, "--conversation", sid]
    if agent == "claude":
        cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose"]
        if dogfood:
            cmd += ["--dangerously-skip-permissions", "--settings", CLAUDE_DOGFOOD_SETTINGS]
        else:
            cmd += ["--permission-mode", "acceptEdits", "--settings", CLAUDE_SETTINGS]
        return [*cmd, "--resume", sid]
    raise ValueError(agent)


def metadata_value(message, key):
    # A2A message metadata is a protobuf Struct: a mapping without .get(), and every number is a float.
    metadata = getattr(message, "metadata", None)
    if metadata is None or key not in metadata:
        return None
    value = metadata[key]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def find_session(log_path, task_id):
    try:
        with open(log_path) as f:
            for line in f:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("task") == task_id and record.get("kind") == "session":
                    return record.get("session_id")
    except FileNotFoundError:
        pass
    return None


def checkpoint(announced_path, workdir):
    last = None
    try:
        with open(announced_path) as f:
            for line in f:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("snapshot"):
                    last = record["snapshot"]
    except FileNotFoundError:
        pass
    try:
        status = subprocess.run(["git", "status", "--porcelain"], cwd=workdir, check=False,
                                capture_output=True, text=True).stdout.splitlines()
    except OSError:
        status = []
    return last, status


def dogfood_command(cmd, run_dir, epoch=None, python=sys.executable):
    wrapped = [python, "-m", "toolkit.dogfood.launch", "exec", "--run-dir", run_dir]
    if epoch is not None:
        wrapped += ["--epoch", str(epoch)]
    return wrapped + ["--", *cmd]


def agent_env(agent):
    env = dict(os.environ)
    if agent == "opencode":
        env.update(spend.secrets_env())
    return env


def summarise(agent, ev):
    """(short status line, final text or None, cost in USD or 0, denied actions or None) for one agent event."""
    if agent == "claude":
        t = ev.get("type")
        if t == "result":
            return "result", ev.get("result"), 0.0, None
        if t == "assistant":
            for c in ev.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    return f"tool: {c.get('name')}", None, 0.0, None
                if c.get("type") == "text":
                    return "says: " + c.get("text", "")[:160], None, 0.0, None
        return t or "event", None, 0.0, None
    if agent == "codex":
        item = ev.get("item", {})
        if ev.get("type") == "item.completed" and item.get("type") == "agent_message":
            return "says: " + item.get("text", "")[:160], item.get("text"), 0.0, None
        return (f"{ev.get('type')}: {item.get('type')}" if item.get("type") else ev.get("type", "event")), None, 0.0, None
    if agent == "agy":
        if ev.get("event") == "result":
            r = ev.get("result", {})
            return "result", r.get("response") or None, 0.0, r.get("denied_actions")
        su = ev.get("step_update") or {}
        line = f"{su.get('step_type', '')} {su.get('tool_name', '')} {su.get('state', '')}".split()
        return "step: " + " ".join(line), None, 0.0, None
    if agent == "opencode":
        part = ev.get("part", {})
        if ev.get("type") == "text":
            return "says: " + part.get("text", "")[:160], part.get("text"), 0.0, None
        if ev.get("type") == "tool_use":
            return f"tool: {part.get('tool')}", None, 0.0, None
        if ev.get("type") == "step_finish":
            return "step done", None, float(part.get("cost") or 0), None
        return ev.get("type", "event"), None, 0.0, None
    return "event", None, 0.0, None


class Log:
    def __init__(self, path):
        self.path = path

    def __call__(self, **kw):
        kw["ts"] = time.time()
        with open(self.path, "a") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")


class CliExecutor(AgentExecutor):
    def __init__(self, agent, workdir, model, log, ledger, dogfood_run=None):
        self.agent, self.workdir, self.model, self.log, self.ledger = agent, workdir, model, log, ledger
        self.dogfood_run = dogfood_run  # run dir from `toolkit.dogfood.launch up`: run the agent inside the stack
        self.procs, self.cancelled_at = {}, {}

    async def execute(self, context, event_queue):
        tid, cid = context.task_id, context.context_id
        if context.current_task is None:
            await event_queue.enqueue_event(new_task(tid, cid, TaskState.TASK_STATE_SUBMITTED, history=[context.message]))
        up = TaskUpdater(event_queue, tid, cid)
        if self.ledger and self.ledger.spent() >= self.ledger.cap:
            self.log(task=tid, kind="refused_spend_cap", spent=self.ledger.spent(), cap=self.ledger.cap)
            await up.reject(new_text_message(f"spend cap reached (${self.ledger.cap})", role=Role.ROLE_AGENT))
            return
        prompt = context.get_user_input()
        resume_task = metadata_value(context.message, "resume_task")
        epoch = metadata_value(context.message, "epoch")
        sid = find_session(self.log.path, str(resume_task)) if resume_task else None
        if resume_task and not sid:
            self.log(task=tid, kind="resume_refused", resume_task=resume_task, reason="no recorded harness session")
            await up.reject(new_text_message(f"no recorded harness session for task {resume_task}", role=Role.ROLE_AGENT))
            return
        await up.start_work()
        if self.dogfood_run:
            transcript_dir = os.path.join(self.dogfood_run, "model-transcripts")
            os.makedirs(transcript_dir, exist_ok=True)
            raw = os.path.join(transcript_dir, f"{self.agent}-{tid}.jsonl")
        else:
            raw = os.path.join(os.path.dirname(self.log.path), f"{self.agent}-{tid}.jsonl")
        if sid:
            cmd = resume_command(self.agent, prompt, self.workdir, self.model, sid, dogfood=bool(self.dogfood_run))
            announced = os.path.join(self.dogfood_run, "announced.jsonl") if self.dogfood_run else ""
            last_snapshot, status = checkpoint(announced, self.workdir) if announced else (None, [])
            self.log(task=tid, kind="resume", resume_task=resume_task, session_id=sid,
                     checkpoint=last_snapshot, git_status_porcelain=status, epoch=epoch)
        else:
            cmd = command(self.agent, prompt, self.workdir, self.model, dogfood=bool(self.dogfood_run))
        if self.dogfood_run:
            # Inside the dogfood stack: seatbelt sandbox, egress proxy, and the enforcer behind the pre-tool hook.
            cmd = dogfood_command(cmd, self.dogfood_run, epoch)
        env = agent_env(self.agent)
        if self.dogfood_run:
            env["PYTHONPATH"] = REPO  # so `-m toolkit.dogfood.launch` resolves from any worktree
        proc = await asyncio.create_subprocess_exec(
            *cmd, cwd=self.workdir, env=env,
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=open(raw.replace(".jsonl", ".stderr"), "w"), start_new_session=True,
            limit=STREAM_LIMIT)
        self.procs[tid] = proc
        self.log(task=tid, kind="start", agent=self.agent, model=self.model, pid=proc.pid, workdir=self.workdir, prompt_chars=len(prompt))
        final, n, cost, over_cap = None, 0, 0.0, False
        recorded_session = None
        try:
            with open(raw, "w") as rawf:
                async for line in proc.stdout:
                    n += 1
                    rawf.write(line.decode(errors="replace"))
                    if tid in self.cancelled_at:
                        self.log(task=tid, kind="event_after_cancel", n=n)
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    found_sid = session_id(self.agent, ev)
                    if found_sid and found_sid != recorded_session:
                        self.log(task=tid, kind="session", session_id=found_sid, agent=self.agent)
                        recorded_session = found_sid
                    summary, fin, usd, denied = summarise(self.agent, ev)
                    final = fin or final
                    if denied:
                        self.log(task=tid, kind="harness_denied", actions=denied)
                    if usd and self.ledger:
                        cost += usd
                        if self.ledger.add(usd) > self.ledger.cap and not over_cap:
                            over_cap = True
                            self.log(task=tid, kind="spend_cap_breached", spent=self.ledger.spent())
                            asyncio.get_running_loop().create_task(self._kill(tid))
                    if n % 5 == 1 or summary.startswith(("tool", "says", "result")):
                        await up.update_status(TaskState.TASK_STATE_WORKING, message=new_text_message(summary[:300], role=Role.ROLE_AGENT))
            rc = await proc.wait()
        except BaseException:
            # Never leave the agent running unread: a full pipe would block it silently.
            await self._kill(tid)
            raise
        self.log(task=tid, kind="exit", rc=rc, events=n, cost_usd=round(cost, 6))
        await up.add_artifact([new_text_part(final or f"(no final message; raw events in {raw})")], name="final")
        if rc == 0 and not over_cap:
            await up.complete()
        else:
            why = "spend cap breached; killed" if over_cap else f"{self.agent} exited {rc}"
            await up.failed(new_text_message(f"{why}; see {raw}", role=Role.ROLE_AGENT))

    async def _kill(self, tid):
        proc = self.procs.get(tid)
        if not proc or proc.returncode is not None:
            return
        self.cancelled_at.setdefault(tid, time.time())
        self.log(task=tid, kind="cancel_requested")
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGTERM)
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except asyncio.TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            await proc.wait()
        self.log(task=tid, kind="process_exited_after_cancel", rc=proc.returncode,
                 seconds_after_cancel=round(time.time() - self.cancelled_at[tid], 3))

    async def cancel(self, context, event_queue):
        await self._kill(context.task_id)
        await TaskUpdater(event_queue, context.task_id, context.context_id).cancel()


TOKEN_FILE = os.path.expanduser("~/.config/practicum/a2a-bridge-token")


def bridge_token(path=None):
    """The shared bearer token for local A2A bridges (closure ledger `loopback`).

    Kept beside the DeepInfra key under ~/.config/practicum, which the seatbelt profile denies to agents and
    no agent container mounts. Created 0600 on first use."""
    path = path or os.environ.get("A2A_BRIDGE_TOKEN_FILE") or TOKEN_FILE
    if not os.path.exists(path):
        import secrets as _secrets
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(_secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


class RequireBearer:
    """ASGI middleware: every HTTP request needs `Authorization: Bearer <token>`, else 401.

    Agents that can reach loopback (opencode and agy need it, harness-research README §5) could otherwise
    drive another agent's bridge: send it a brief, read its tasks, cancel its work."""

    def __init__(self, app, token):
        import hmac as _hmac
        self.app, self.token, self._cmp = app, token, _hmac.compare_digest

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            supplied = ""
            for k, v in scope.get("headers", []):
                if k.lower() == b"authorization":
                    supplied = v.decode("latin-1")
            if not self._cmp(supplied, f"Bearer {self.token}"):
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"), (b"www-authenticate", b"Bearer")]})
                await send({"type": "http.response.body", "body": b'{"error":"bridge authentication required"}'})
                return
        await self.app(scope, receive, send)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=["claude", "agy", "codex", "opencode"])
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--model", default=None)
    ap.add_argument("--logdir", default=None)
    ap.add_argument("--dogfood-run", default=None, help="run dir of a `toolkit.dogfood.launch up` stack to run inside")
    ap.add_argument("--spend-cap-usd", type=float, default=spend.DEFAULT_CAP_USD, help="opencode/DeepInfra only")
    ap.add_argument("--ledger", default=spend.LEDGER)
    a = ap.parse_args()
    workdir = os.path.abspath(a.workdir)
    logdir = os.path.abspath(a.logdir or os.path.join(workdir, ".a2a-logs"))
    os.makedirs(logdir, exist_ok=True)
    url = f"http://127.0.0.1:{a.port}"
    name = f"{a.agent}-builder" + (f" ({a.model})" if a.model else "")
    card = AgentCard(
        name=name, description=f"{a.agent} coding agent, headless, sandboxed, working in {workdir}",
        supported_interfaces=[AgentInterface(url=url, protocol_binding="JSONRPC", protocol_version="1.0")],
        version="0.2.0", capabilities=AgentCapabilities(streaming=True),
        default_input_modes=["text/plain"], default_output_modes=["text/plain"],
        skills=[AgentSkill(id="build", name="build", description="Carry out a written brief in this worktree and report", tags=["code"])])
    ledger = spend.Ledger(a.ledger, a.spend_cap_usd) if a.agent == "opencode" else None
    handler = DefaultRequestHandler(agent_executor=CliExecutor(a.agent, workdir, a.model, Log(os.path.join(logdir, "bridge.jsonl")), ledger,
                                                                 os.path.abspath(a.dogfood_run) if a.dogfood_run else None),
                                    task_store=InMemoryTaskStore(), agent_card=card)
    app = RequireBearer(Starlette(routes=create_agent_card_routes(card) + create_jsonrpc_routes(handler, "/")),
                        bridge_token())
    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
