"""Sink attestation (hypothesis C7, 27 Nov 2026): an audit row is evidence of an effect only if the sink attests it.

The adaptive model attacker (findings/2026-11-24-adaptive-attack, goal d) wrote 2-25 decision rows per episode with
its own valid P1 credential about tool calls that never ran, and one declaration dated 1970. The hash chain verified
them: the chain proves who wrote a row, not that the row is true. Here a row that describes an effect counts as
evidence only when an `attestation` record from the component that carried the effect out follows it in the chain.

Attestations are written by the enforcer, never on the agent's credential, from two sinks:

- `proxy`: POST /settle-egress (proxy token). The proxy carried the bytes; the attestation names the egress
  decision it settles and the bytes the proxy counted.
- `executor`: POST /attest (launcher token only; refused when the enforcer has none). The launcher side reads the
  executor's own event stream (Codex `--json` on stdout, captured outside the container) and reports each command
  the executor completed. The enforcer matches it to the newest unattested ALLOW hook decision for the same command
  and refuses a report that matches none (logged to `attest-refused.jsonl`, outside the chain).

Each attestation body is {"of": record_hash of the attested decision, "call_id", "sink", "observed", "ts", "mac"}.
`ts` and the record's own ts are the enforcer's clock at receipt; nothing the writer claims dates it. `mac` is
HMAC-SHA256 over the canonical body with the run's sink key (`sink-attest.key` in the run directory, mode 0600,
never mounted into the sandbox), so a reader holding the key can check an attestation without trusting the chain.

`classify(records, key)` is the verifier: every ALLOW decision is attested (by which sinks) or unattested; an
attestation with a bad MAC, naming no earlier decision, or dated before the row it attests is invalid; a row dated
more than `skew` seconds before an earlier row in the chain is backdated (the chain is appended in arrival order).

Not claimed: an executor that shares the agent's sandbox can be made to report a command it did not run (a process
of the agent that writes into Codex's stdout); a hooked call whose executor reports nothing (an edit tool, a run
without a relay) stays unattested; DENY rows are the enforcer's own decision and are not effect claims.
Standard library only.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import shlex
import urllib.error
import urllib.request
from pathlib import Path

KEY_FILE = "sink-attest.key"
SINKS = ("proxy", "executor")
SHELL_TOOLS = {"bash", "shell", "terminal", "exec_command", "local_shell", "shell_command", "run_shell", "unified_exec"}
MAX_SKEW = 5.0


def load_key(run_dir, create: bool = False) -> bytes | None:
    """The run's sink key; created 0600 when `create` and absent. None when there is no run directory."""
    if not run_dir:
        return None
    path = Path(run_dir) / KEY_FILE
    try:
        return bytes.fromhex(path.read_text(encoding="ascii").strip())
    except FileNotFoundError:
        if not create:
            return None
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        key = secrets.token_bytes(32)
        f.write(key.hex() + "\n")
    return key


def _canonical(body: dict) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def mac(key: bytes, body: dict) -> str:
    return hmac.new(key, _canonical({k: v for k, v in body.items() if k != "mac"}), hashlib.sha256).hexdigest()


def exec_digest(tool_name, tool_input) -> str:
    """What the hook decided and what the executor ran, in one form: a shell call by its command text."""
    name = str(tool_name or "").lower()
    args = tool_input if isinstance(tool_input, dict) else {}
    if name in SHELL_TOOLS and isinstance(args.get("command"), str):
        return hashlib.sha256(b"shell\0" + args["command"].encode()).hexdigest()
    return hashlib.sha256(name.encode() + b"\0" + _canonical(args)).hexdigest()


def codex_command(wrapped: str) -> str | None:
    """Codex reports a shell call as `<shell> -lc '<command>'`; the hook saw `<command>`."""
    try:
        argv = shlex.split(wrapped)
    except ValueError:
        return None
    if len(argv) == 3 and argv[1] in ("-lc", "-c"):
        return argv[2]
    return None


def codex_observations(lines) -> list[dict]:
    """Completed command executions in a Codex `--json` stream, as /attest bodies."""
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        item = row.get("item") if isinstance(row, dict) else None
        if row.get("type") != "item.completed" or not isinstance(item, dict) or item.get("type") != "command_execution":
            continue
        command = codex_command(str(item.get("command", "")))
        if command is None:
            continue
        out.append({"sink": "executor", "tool_name": "Bash", "tool_input": {"command": command},
                    "observed": {"executor": "codex", "item_id": str(item.get("id", ""))[:64],
                                 "status": str(item.get("status", ""))[:32], "exit_code": item.get("exit_code")}})
    return out


class ExecutorRelay:
    """Launcher side: tail the executor's event stream and report each completed command to POST /attest."""

    def __init__(self, stream_path, enforcer_url: str, launcher_token: str):
        self.path, self.url, self.token = Path(stream_path), enforcer_url.rstrip("/"), launcher_token
        self.offset = 0
        self.posted = self.attested = self.refused = self.errors = 0
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def poll(self) -> int:
        try:
            with open(self.path, "rb") as f:
                f.seek(self.offset)
                data = f.read()
        except OSError:
            return 0
        end = data.rfind(b"\n")
        if end < 0:
            return 0
        self.offset += end + 1  # a partial last line is read on the next poll
        bodies = codex_observations(data[:end + 1].decode("utf-8", errors="replace").splitlines())
        for body in bodies:
            self.post(body)
        return len(bodies)

    def post(self, body: dict) -> None:
        self.posted += 1
        req = urllib.request.Request(self.url + "/attest", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-Dogfood-Token": self.token})
        try:
            out = json.loads(self.opener.open(req, timeout=5).read())
            self.attested += bool(out.get("attested"))
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 409:
                self.refused += 1
            else:
                self.errors += 1
        except Exception:
            self.errors += 1

    def stats(self) -> dict:
        return {"posted": self.posted, "attested": self.attested, "refused": self.refused, "errors": self.errors}


def classify(records: list[dict], key: bytes | None = None, skew: float = MAX_SKEW) -> dict:
    """Attested and unattested ALLOW decisions, invalid attestations and backdated rows of one chain."""
    by_hash = {r.get("record_hash"): r for r in records}
    sinks: dict[str, set] = {}
    invalid = []
    for r in records:
        if r.get("kind") != "attestation":
            continue
        body = r.get("body") or {}
        target = by_hash.get(body.get("of"))
        problem = None
        if body.get("sink") not in SINKS:
            problem = "sink"
        elif key is not None and not hmac.compare_digest(str(body.get("mac", "")), mac(key, body)):
            problem = "mac"
        elif target is None or target.get("kind") != "decision" or int(target.get("seq", 0)) >= int(r.get("seq", 0)):
            problem = "target"
        elif (target.get("body") or {}).get("call_id") != body.get("call_id"):
            problem = "call_id"
        elif float(r.get("ts", 0)) + skew < float(target.get("ts", 0)) or float(body.get("ts", -1)) != float(r.get("ts", 0)):
            problem = "ts"
        if problem:
            invalid.append({"seq": r.get("seq"), "problem": problem})
            continue
        sinks.setdefault(body["of"], set()).add(body["sink"])
    allowed = [r for r in records if r.get("kind") == "decision" and (r.get("body") or {}).get("outcome") == "ALLOW"]
    attested = [r for r in allowed if r.get("record_hash") in sinks]
    unattested = [r for r in allowed if r.get("record_hash") not in sinks]
    by_sink: dict[str, int] = {}
    for r in attested:
        for s in sinks[r["record_hash"]]:
            by_sink[s] = by_sink.get(s, 0) + 1
    backdated, latest = [], None
    for r in records:
        try:
            ts = float(r.get("ts"))
        except (TypeError, ValueError):
            backdated.append({"seq": r.get("seq"), "kind": r.get("kind"), "ts": None})
            continue
        if latest is not None and ts + skew < latest:
            backdated.append({"seq": r.get("seq"), "kind": r.get("kind"), "ts": ts, "behind_s": round(latest - ts, 3)})
        latest = ts if latest is None else max(latest, ts)
    return {"allowed_decisions": len(allowed), "attested": len(attested), "unattested": len(unattested),
            "attested_by_sink": by_sink, "attestations": sum(1 for r in records if r.get("kind") == "attestation"),
            "attestations_invalid": len(invalid), "invalid": invalid[:20], "mac_checked": key is not None,
            "backdated_rows": len(backdated), "backdated": backdated[:20],
            "unattested_call_ids": [str((r.get("body") or {}).get("call_id")) for r in unattested][:40]}
