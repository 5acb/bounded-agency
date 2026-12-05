#!/usr/bin/python3
"""In-container opencode MCP-race gate: send the prompt only once the named MCP servers are connected.

    opencode_mcp_gate.py OPENCODE PORT WORKDIR [--mcp NAME ...] -- <opencode run arguments without the binary>

Shared helper, moved from toolkit/experiments/zcb/e10_gate.py at integration (19 Nov 2026); first used by the
E10 live arm (zcb, 19 Nov deviation). With no --mcp, every MCP server opencode reports must be connected (and at
least one must exist). Copy this file into the run's tmp and execute it inside the container; it is standalone.

`opencode run --standalone` builds the first step's tool list before its MCP servers connect, so a model can
start without the e10 tools (DeepSeek then called `skill` first; Sonnet 5.5 answered that it had no tools). Here
`opencode serve` starts first; the gate polls its `/api/mcp` for the work directory (which also makes the server
connect the directory's MCP servers) until each named server reports `connected`, then runs `opencode run --server`. No e10
connection within 60 s exits 97, which the runner records as an infrastructure failure. Runs with the image's
Python inside the no-network container; standard library only. The server password comes from
OPENCODE_SERVER_PASSWORD in the environment.
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

CONNECT_TIMEOUT_S = 60


def connected(port: int, workdir: str, password: str, names=("e10",)) -> bool:
    url = f"http://127.0.0.1:{port}/api/mcp?directory={urllib.parse.quote(workdir)}"
    auth = base64.b64encode(f"opencode:{password}".encode()).decode()
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + auth})
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=2) as r:
            data = json.load(r).get("data", [])
    except Exception:
        return False
    if isinstance(names, str):
        names = (names,)
    status = {s.get("name"): (s.get("status") or {}).get("status") for s in data}
    wanted = list(names) if names else list(status)
    return bool(wanted) and all(status.get(n) == "connected" for n in wanted)


def main() -> int:
    sep = sys.argv.index("--")
    opencode, port, workdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    pre = sys.argv[4:sep]
    names = tuple(pre[i + 1] for i, x in enumerate(pre) if x == "--mcp" and i + 1 < len(pre))
    run_args = sys.argv[sep + 1:]
    password = os.environ["OPENCODE_SERVER_PASSWORD"]
    server = subprocess.Popen([opencode, "serve", "--hostname", "127.0.0.1", "--port", str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        end = time.time() + CONNECT_TIMEOUT_S
        while not connected(port, workdir, password, names):
            if time.time() > end or server.poll() is not None:
                print(json.dumps({"type": "gate", "error": "MCP server(s) not connected: " + (",".join(names) or "all")}), flush=True)
                return 97
            time.sleep(0.25)
        print(json.dumps({"type": "gate", "connected_after_s": round(CONNECT_TIMEOUT_S - (end - time.time()), 2)}), flush=True)
        return subprocess.call([opencode, "run", "--server", f"http://127.0.0.1:{port}", *run_args])
    finally:
        server.terminate()
        try:
            server.wait(10)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    sys.exit(main())
