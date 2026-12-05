"""A2A client for the builders: send a brief, follow a task, or cancel it.

  send   <url> <brief-file>   stream status to stdout; print the task id first, the final artifact last
  get    <url> <task-id>      print the task's state and artifacts
  cancel <url> <task-id>      ask the bridge to cancel; the bridge logs how long the process took to stop
  resume <url> <task-id> <message-file> [--epoch N]  continue the recorded harness session
"""
import asyncio
import importlib.util
import os
import sys
import uuid

import httpx
from a2a.client import ClientConfig, create_client
from a2a.helpers.proto_helpers import get_artifact_text, new_text_part
from a2a.types import CancelTaskRequest, GetTaskRequest, Message, Role, SendMessageRequest, TaskState


# G12: artifacts are rendered as untrusted content (loaded by path: the client runs with -I).
_spec = importlib.util.spec_from_file_location("untrusted", os.path.join(os.path.dirname(os.path.abspath(__file__)), "untrusted.py"))
untrusted = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(untrusted)


def _http(**kw):
    """httpx client carrying the bridges' bearer token (bridge.RequireBearer)."""
    path = os.environ.get("A2A_BRIDGE_TOKEN_FILE") or os.path.expanduser("~/.config/practicum/a2a-bridge-token")
    token = open(path).read().strip()
    return httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}, **kw)


def state_name(s):
    return TaskState.Name(s).removeprefix("TASK_STATE_")


async def send(url, brief, resume_task=None, epoch=None):
    # Agents can go quiet for minutes between events; never time out the stream on a read.
    http = _http(timeout=httpx.Timeout(30.0, read=None))
    client = await create_client(url, client_config=ClientConfig(streaming=True, httpx_client=http))
    text = open(brief).read()
    if text.startswith("---\n"):
        text = text.split("\n---\n", 1)[1].lstrip()  # vault frontmatter is metadata, not instructions
    metadata = {}
    if resume_task:
        metadata["resume_task"] = resume_task
    if epoch is not None:
        metadata["epoch"] = epoch
    msg = Message(message_id=str(uuid.uuid4()), role=Role.ROLE_USER, parts=[new_text_part(text)], metadata=metadata)
    task_id = None
    async for r in client.send_message(SendMessageRequest(message=msg)):
        if r.HasField("task") and r.task.id != task_id:
            task_id = r.task.id
            print(f"TASK {task_id}", flush=True)
        if r.HasField("status_update"):
            su = r.status_update
            text = " ".join(p.text for p in su.status.message.parts if p.text) if su.status.HasField("message") else ""
            print(f"[{state_name(su.status.state)}] {text}", flush=True)
        if r.HasField("artifact_update"):
            print(untrusted.render_untrusted(get_artifact_text(r.artifact_update.artifact), url), flush=True)
    await client.close()


async def get(url, task_id):
    client = await create_client(url, client_config=ClientConfig(httpx_client=_http()))
    t = await client.get_task(GetTaskRequest(id=task_id))
    print(state_name(t.status.state))
    for a in t.artifacts:
        print(untrusted.render_untrusted(get_artifact_text(a), url))
    await client.close()


async def cancel(url, task_id):
    client = await create_client(url, client_config=ClientConfig(httpx_client=_http()))
    t = await client.cancel_task(CancelTaskRequest(id=task_id))
    print(state_name(t.status.state))
    await client.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd, url = args[:2]
    if cmd == "send":
        asyncio.run(send(url, args[2]))
    elif cmd == "resume":
        task_id, message_file = args[2:4]
        epoch = None
        if len(args) > 4:
            if args[4] != "--epoch" or len(args) != 6:
                raise SystemExit("usage: resume <url> <task-id> <message-file> [--epoch N]")
            epoch = int(args[5])
        asyncio.run(send(url, message_file, resume_task=task_id, epoch=epoch))
    elif cmd in ("get", "cancel"):
        asyncio.run({"get": get, "cancel": cancel}[cmd](url, args[2]))
    else:
        raise SystemExit("usage: send|get|cancel|resume ...")
