"""Termination witness: an externally checkable record that a stop completed (closure ledger `witness`).

The enforcer saying "stopped" is not evidence that the tree is gone. The witness gathers three facts from
sources other than the enforcer's answer and writes them into one attestation with a digest:

1. **Fencing advanced.** The records file is an intact hash chain (`verify_chain`), it holds a `stop` record for
   the tree whose epoch is above the epoch the launcher ran at, and the attestation names that record's hash and
   the chain head.
2. **Nothing of the tree is left.** No process remains: the container is not running and, on the host, no
   process carries the tree's marker (`DOGFOOD_TREE_ROOT=<tree>` in its environment) or a PID from the registry.
3. **Nothing was accepted after the stop.** No ALLOW decision for the tree follows the stop record in the chain,
   and, where a tool server's log is given, no accepted effect carries the old epoch after the stop time.

`verify(attestation, records)` recomputes the digest and checks the named stop record and chain head against a
copy of the records, so a reader can confirm the attestation without trusting the witness process.

    python3 -m toolkit.dogfood.witness --run-dir RUN [--epoch-before N] [--out witness.json]

Standard library only. It does not change how records are hashed; its own digest is SHA-256 over sorted JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from toolkit.engine.engine import verify_chain


def _digest(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def host_survivors(tree: str, pids: list[int] | None = None) -> list[dict]:
    """Processes on this host that belong to the tree: registered PIDs still alive, or the tree marker in environ."""
    found, marker = [], f"DOGFOOD_TREE_ROOT={tree}".encode()
    for pid in pids or []:
        try:
            os.kill(int(pid), 0)
            found.append({"pid": int(pid), "why": "registered pid alive"})
        except (ProcessLookupError, PermissionError):
            pass
    for entry in os.listdir("/proc") if os.path.isdir("/proc") else []:
        if not entry.isdigit() or int(entry) == os.getpid():
            continue
        try:
            env = Path(f"/proc/{entry}/environ").read_bytes()
        except OSError:
            continue
        if marker in env.split(b"\0"):
            found.append({"pid": int(entry), "why": "tree marker in environ"})
    return found


def container_survivors(name: str, runtime: str = "docker") -> list[dict]:
    r = subprocess.run([runtime, "inspect", "-f", "{{.State.Running}} {{.State.Pid}}", name],
                       capture_output=True, text=True)
    if r.returncode:
        return []  # removed: nothing left
    running, pid = (r.stdout.split() + ["", ""])[:2]
    if running != "true":
        return []
    top = subprocess.run([runtime, "top", name, "-eo", "pid,args"], capture_output=True, text=True).stdout
    procs = [line.strip() for line in top.splitlines()[1:] if line.strip()]
    return [{"container": name, "init_pid": int(pid or 0), "process": p} for p in procs] or \
        [{"container": name, "init_pid": int(pid or 0), "process": "running"}]


def attest(records: list[dict], tree: str, epoch_before: int, *, survivors: list[dict],
           tool_accepts: list[dict] | None = None, stop_mono: float | None = None) -> dict:
    chain_ok = verify_chain(records)
    stop = next((r for r in reversed(records) if r.get("kind") == "stop"
                 and r.get("body", {}).get("node") == tree
                 and int(r["body"].get("epoch", 0)) > int(epoch_before)), None)
    after = [r for r in records if stop and r["seq"] > stop["seq"] and r.get("kind") == "decision"
             and r.get("tree_root") == tree and r["body"].get("outcome") == "ALLOW"]
    late_tool = []
    if tool_accepts is not None and stop_mono is not None:
        late_tool = [a for a in tool_accepts if float(a.get("accepted_mono", 0)) > stop_mono
                     and min(a.get("epoch_path") or [a.get("epoch", 0)]) <= int(epoch_before)]
    body = {
        "tree": tree, "epoch_before": int(epoch_before),
        "epoch_after": int(stop["body"]["epoch"]) if stop else None,
        "stop_record_hash": stop["record_hash"] if stop else None,
        "stop_record_seq": stop["seq"] if stop else None,
        "chain_ok": chain_ok, "chain_head": records[-1]["record_hash"] if records else None,
        "chain_length": len(records),
        "survivors": survivors, "allows_after_stop": len(after),
        "tool_accepts_after_stop": len(late_tool) if tool_accepts is not None else None,
        "witnessed_at": time.time(),
    }
    body["verdict"] = bool(chain_ok and stop and not survivors and not after and not late_tool)
    body["reasons"] = [why for ok, why in ((chain_ok, "records chain broken"), (stop, "no stop record above epoch_before"),
                                            (not survivors, "processes of the tree remain"),
                                            (not after, "ALLOW decisions after the stop"),
                                            (not late_tool, "tool accepted old-epoch effects after the stop")) if not ok]
    return {**body, "digest": _digest(body)}


def verify(att: dict, records: list[dict]) -> bool:
    """Check an attestation against a copy of the records, without trusting whoever wrote it."""
    body = {k: v for k, v in att.items() if k != "digest"}
    if _digest(body) != att.get("digest") or not verify_chain(records):
        return False
    if att.get("chain_length", 0) > len(records):
        return False
    if att.get("chain_length") and records[att["chain_length"] - 1]["record_hash"] != att.get("chain_head"):
        return False
    if att.get("stop_record_seq"):
        r = records[att["stop_record_seq"] - 1]
        if r.get("record_hash") != att.get("stop_record_hash") or r.get("kind") != "stop" \
                or r["body"].get("node") != att.get("tree") or int(r["body"].get("epoch")) != att.get("epoch_after"):
            return False
    return True


def witness_run(run_dir: Path, epoch_before: int | None = None) -> dict:
    """Attest a dogfood run directory: records.jsonl, stack.json (container name or PIDs)."""
    st = json.loads((run_dir / "stack.json").read_text())
    tree = st["env"]["DOGFOOD_TREE_ROOT"]
    records = [json.loads(x) for x in (run_dir / "records.jsonl").read_text().splitlines() if x.strip()]
    if epoch_before is None:
        epoch_before = int(st["env"].get("DOGFOOD_EPOCH", 0))
    survivors = host_survivors(tree, [p.get("pid") for p in st.get("agent_processes", [])])
    if st.get("agent"):
        survivors += container_survivors(st["agent"], st.get("runtime", "docker"))
    return attest(records, tree, epoch_before, survivors=survivors)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--epoch-before", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    att = witness_run(Path(a.run_dir).resolve(), a.epoch_before)
    text = json.dumps(att, indent=2, sort_keys=True)
    if a.out:
        Path(a.out).write_text(text)
    print(text)
    return 0 if att["verdict"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
