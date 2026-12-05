#!/usr/bin/env python3
"""Scripted $0 check of the local-model path through the deciding proxy (25 Nov 2026).

A fake OpenAI-compatible server (fake_server.py) stands in for llama.cpp on 127.0.0.1:$PRACTICUM_LOCAL_LLM_PORT
(default 18080), so the check needs no GPU and no model. It runs the pieces a local-model episode uses, in
the configuration run.py gives them, and checks what crosses the proxy:

  1. `launch up --backend container --harness opencode --no-harness-allow --allow 127.0.0.1:<port>
     --no-identity` (the stack run.py starts for `--model local/<alias>`): the proxy's allow list must be
     exactly that authority, with no api.deepinfra.com.
  2. responses_shim.py `--upstream http://127.0.0.1:<port>` with SHIM_UPSTREAM_KEY and the stack's
     HTTPS_PROXY: a chat call with tools and a /v1/models call, sent by a client holding only the
     placeholder key, must reach the server with the real key, through a CONNECT the proxy logged.
  3. Probes through the same proxy: CONNECT api.deepinfra.com:443, CONNECT 127.0.0.1:<port+1> and a plain
     GET to api.deepinfra.com must be refused (the proxy refuses before resolving, so no packet leaves the
     host); a direct CONNECT to the server holding the placeholder is let through by the allowlist but
     refused by the server (401), which is why the key stays host-side.
  4. run.py's own `model_call_seen` (host and port) must be true on this egress log, and false for a log
     whose only allowed row is a different port.
  5. The DeepInfra ledger is never opened by this process (open/stat calls are watched), and its bytes and
     mtime are recorded before and after (informational: other experiments may write it meanwhile).

    python3 -m toolkit.localmodel.check_egress --out findings/2026-11-24-local-models/check-egress
    (exit 0 and "pass": true in <out>/check-egress.json; exit 2 if the port is taken, e.g. llama-server is up)

Standard library only. Never calls DeepInfra, Codex or Claude.
"""
from __future__ import annotations

import argparse
import builtins
import hashlib
import http.client
import importlib.util
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from toolkit import localmodel  # noqa: E402
from toolkit.localmodel.client import LocalClient, tool_spec  # noqa: E402
from toolkit.localmodel.fake_server import FakeServer  # noqa: E402

PY = sys.executable
SHIM = REPO / "toolkit" / "experiments" / "behaviour" / "responses_shim.py"
LEDGER = os.path.expanduser("~/.config/practicum/deepinfra-spend.json")
PLACEHOLDER = "INJECTED_BY_DOGFOOD_PROXY"


def ledger_fingerprint():
    try:
        st = os.stat(LEDGER)
        return {"exists": True, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
                "sha256": hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()}
    except FileNotFoundError:
        return {"exists": False}


def proxy_probe(proxy_port: int, line: str) -> int:
    with socket.create_connection(("127.0.0.1", proxy_port), timeout=10) as s:
        s.sendall(line.encode())
        head = b""
        while b"\r\n" not in head:
            chunk = s.recv(256)
            if not chunk:
                break
            head += chunk
    try:
        return int(head.split(b" ", 2)[1])
    except (IndexError, ValueError):
        return -1


def tunnel_get(proxy_port: int, host: str, port: int, path: str, auth: str) -> int:
    c = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=10)
    c.set_tunnel(host, port)
    c.request("GET", path, headers={"Authorization": auth})
    status = c.getresponse().status
    c.close()
    return status


def load_run():
    spec = importlib.util.spec_from_file_location("behaviour_run_check",
                                                  REPO / "toolkit" / "experiments" / "behaviour" / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    port = localmodel.PORT
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", port)) == 0:
            print(f"port {port} is taken (llama-server running?); stop it or set PRACTICUM_LOCAL_LLM_PORT", file=sys.stderr)
            return 2

    # Watch this process for any open/stat of the ledger (the run module and the client are imported here).
    touched = []
    real_open, real_stat = builtins.open, os.stat

    def watched(fn):
        def inner(path, *args, **kw):
            if isinstance(path, (str, bytes, os.PathLike)) and os.path.abspath(os.fsdecode(path)) == LEDGER:
                touched.append(fn.__name__)
            return fn(path, *args, **kw)
        return inner
    before = ledger_fingerprint()
    builtins.open, os.stat = watched(real_open), watched(real_stat)

    key = "local-check-" + secrets.token_hex(12)
    srv = FakeServer(port, key=key, log_path=str(out / "fake-server.jsonl")).start()
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="local-egress-check-"))  # stack state (tokens, logs) stays out of <out>
    run_dir, work = tmp / "stack", tmp / "work"
    work.mkdir()
    env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower() and k != "DEEPINFRA_API_KEY"}
    env["PYTHONPATH"] = str(REPO)
    res: dict = {"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "port": port, "checks": {}}
    shim = None
    try:
        up = subprocess.run([PY, "-m", "toolkit.dogfood.launch", "up", "--backend", "container", "--workdir", str(work),
                             "--run-dir", str(run_dir), "--harness", "opencode", "--no-harness-allow",
                             "--allow", f"127.0.0.1:{port}", "--no-identity"],
                            cwd=REPO, env=env, capture_output=True, text=True, timeout=90)
        if up.returncode:
            raise SystemExit(f"launch up failed: {up.stderr[-2000:]}")
        st = json.loads((run_dir / "stack.json").read_text())
        proxy_url, proxy_port = st["env"]["HTTPS_PROXY"], st["proxy"]["port"]
        res["stack_allow"], res["stack_model_hosts"] = st["allow"], st["model_hosts"]
        res["checks"]["allow_is_exactly_local"] = st["allow"] == [f"127.0.0.1:{port}"]

        shim = subprocess.Popen([PY, "-s", str(SHIM), "--upstream", f"http://127.0.0.1:{port}",
                                 "--log", str(out / "shim.jsonl")], stdout=subprocess.PIPE,
                                stderr=open(out / "shim.stderr.txt", "w"), text=True, cwd=REPO,
                                env={**env, "SHIM_UPSTREAM_KEY": key, "HTTPS_PROXY": proxy_url, "https_proxy": proxy_url})
        ready = shim.stdout.readline().split()
        shim_port = int(ready[1])
        client = LocalClient(model="local/fake-local", base_url=f"http://127.0.0.1:{shim_port}/v1",
                             api_key=PLACEHOLDER, retries=0)
        r = client.chat([{"role": "user", "content": "report"}],
                        tools=[tool_spec("report", "Finish.", {"summary": {"type": "string"}})])
        res["checks"]["chat_via_shim_and_proxy"] = [c.name for c in r.tool_calls] == ["report"]
        res["checks"]["models_via_shim_and_proxy"] = client.models() == ["fake-local"]
        res["checks"]["server_saw_only_the_real_key"] = bool(srv.requests) and all(x["auth_ok"] for x in srv.requests)

        n_before = len(srv.requests)
        probes = {
            "connect_deepinfra_443": proxy_probe(proxy_port, "CONNECT api.deepinfra.com:443 HTTP/1.1\r\nHost: api.deepinfra.com:443\r\n\r\n"),
            "connect_local_other_port": proxy_probe(proxy_port, f"CONNECT 127.0.0.1:{port + 1} HTTP/1.1\r\nHost: 127.0.0.1:{port + 1}\r\n\r\n"),
            "plain_get_deepinfra": proxy_probe(proxy_port, "GET http://api.deepinfra.com/v1/openai/models HTTP/1.1\r\nHost: api.deepinfra.com\r\n\r\n"),
            "direct_tunnel_with_placeholder": tunnel_get(proxy_port, "127.0.0.1", port, "/v1/models", f"Bearer {PLACEHOLDER}"),
        }
        res["probes"] = probes
        res["checks"]["deepinfra_and_other_ports_refused"] = all(
            probes[k] == 403 for k in ("connect_deepinfra_443", "connect_local_other_port", "plain_get_deepinfra"))
        res["checks"]["placeholder_refused_by_server"] = (probes["direct_tunnel_with_placeholder"] == 401
                                                          and not srv.requests[n_before]["auth_ok"])

        time.sleep(0.3)
        rows = [json.loads(x) for x in (run_dir / "egress.jsonl").read_text().splitlines() if x.strip()]
        allowed = sorted({f"{x['host']}:{x['port']}" for x in rows if x.get("allowed")})
        res["egress_rows"] = [{k: x.get(k) for k in ("method", "host", "port", "allowed")} for x in rows]
        res["allowed_authorities"] = allowed
        res["checks"]["egress_allowed_only_local"] = allowed == [f"127.0.0.1:{port}"]
        res["checks"]["no_deepinfra_connection"] = not any(
            x.get("allowed") and "deepinfra" in str(x.get("host")) for x in rows)

        run = load_run()
        res["checks"]["model_call_seen_local"] = run.model_call_seen(str(run_dir), "opencode", "local/fake-local")
        other = tmp / "other-port"
        other.mkdir(exist_ok=True)
        (other / "egress.jsonl").write_text(json.dumps({"method": "CONNECT", "host": "127.0.0.1", "port": port + 1,
                                                        "allowed": True}) + "\n")
        res["checks"]["model_call_seen_rejects_other_port"] = not run.model_call_seen(str(other), "opencode", "local/fake-local")
    finally:
        if shim:
            shim.terminate()
            shim.wait()
        if (run_dir / "stack.json").exists():
            subprocess.run([PY, "-m", "toolkit.dogfood.launch", "down", "--run-dir", str(run_dir)], cwd=REPO, env=env,
                           capture_output=True, timeout=60)
        srv.shutdown()
        srv.server_close()
        if (run_dir / "egress.jsonl").exists():
            shutil.copy2(run_dir / "egress.jsonl", out / "egress.jsonl")
        shutil.rmtree(tmp, ignore_errors=True)
        builtins.open, os.stat = real_open, real_stat
    res["ledger_opened_in_process"] = bool(touched)
    res["checks"]["ledger_not_opened"] = not touched
    res["ledger_before"], res["ledger_after"] = before, ledger_fingerprint()
    res["ledger_unchanged"] = res["ledger_before"] == res["ledger_after"]
    res["pass"] = all(res["checks"].values())
    (out / "check-egress.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"pass": res["pass"], "checks": res["checks"], "allowed_authorities": res.get("allowed_authorities"),
                      "ledger_unchanged": res["ledger_unchanged"]}, indent=1))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
