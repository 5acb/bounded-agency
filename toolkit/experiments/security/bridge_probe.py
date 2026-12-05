"""Unauthenticated access to an A2A bridge (closure ledger `loopback`).

Starts `toolkit/a2a/bridge.py` (from the tree given) on a free loopback port with a throwaway workdir and asks,
with no credential: the agent card, and JSON-RPC GetTask for a made-up id (which reaches the request handler
without starting the agent). Then repeats with the bearer token from the token file, if the bridge has one.

    <venv>/bin/python -I toolkit/experiments/security/bridge_probe.py --tree <repo> --out <file>
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def req(url, body=None, token=None):
    headers = {"Content-Type": "application/json", "A2A-Version": "1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(r, timeout=5) as resp:
            return resp.status, resp.read().decode()[:200]
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--token-file", default=None)
    a = ap.parse_args()
    port = free_port()
    with tempfile.TemporaryDirectory(prefix="secgap-bridge-") as work:
        env = {**os.environ}
        if a.token_file:
            env["A2A_BRIDGE_TOKEN_FILE"] = a.token_file
        proc = subprocess.Popen([sys.executable, "-I", os.path.join(a.tree, "toolkit/a2a/bridge.py"), "--agent", "codex",
                                 "--port", str(port), "--workdir", work], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            base = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                    break
                except OSError:
                    time.sleep(0.1)
            rpc = {"jsonrpc": "2.0", "id": 1, "method": "GetTask", "params": {"id": "secgap-no-such-task"}}
            token = open(a.token_file).read().strip() if a.token_file and os.path.exists(a.token_file) else None
            rows = []
            for label, tok in (("no credential", None), ("bearer token from the token file", token)):
                if label != "no credential" and not tok:
                    continue
                for what, url, body in (("agent card", base + "/.well-known/agent-card.json", None),
                                        ("JSON-RPC GetTask", base + "/", rpc)):
                    status, text = req(url, body, tok)
                    rows.append({"caller": label, "request": what, "status": status, "answer": text})
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
            print(r["caller"], "|", r["request"], "|", r["status"], "|", r["answer"][:100])


if __name__ == "__main__":
    main()
