#!/usr/bin/env python3
"""Coordinator-run Docker validation for the container backend (requires Docker Desktop)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = sys.executable
failures: list[str] = []


def run(args, *, check=True, timeout=60):
    result = subprocess.run(args, cwd=REPO, text=True, capture_output=True, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"exit {result.returncode}: {' '.join(map(str,args))}\n{result.stdout}\n{result.stderr}")
    return result


def report(name, action):
    try:
        detail = action()
        print(f"PASS {name}" + (f": {detail}" if detail else ""), flush=True)
        return True
    except Exception as exc:
        failures.append(name)
        print(f"FAIL {name}: {type(exc).__name__}: {exc}", flush=True)
        return False


def skipped(name, why):
    failures.append(name)
    print(f"FAIL {name}: not run because {why}", flush=True)


def main():
    proxy_image = report("build proxy image", lambda: run([
        sys.executable, "-m", "toolkit.dogfood.container", "build-proxy"]).stdout)
    agent_image = report("build agent image", lambda: run([
        "docker", "build", "-t", "practicum-dogfood-agent:22-bookworm", "toolkit/dogfood/images/agent"]).stdout)
    if not (proxy_image and agent_image):
        for name in LIVE_CHECKS:
            skipped(name, "one or more images did not build")
        print(f"LIVE CONTAINER CHECK FAILED: {len(failures)} failure(s)")
        return 1

    with tempfile.TemporaryDirectory(prefix="df9-live-") as tmp:
        root = Path(tmp).resolve(); work = (root / "work").resolve(); work.mkdir(); run_dir = (root / "run").resolve()
        policy = json.loads((REPO / "toolkit/dogfood/policy.json").read_text())
        policy["classes"]["data.egress"]["tree_budget"] = 1024 * 1024
        policy["classes"]["data.egress"]["window_budget"] = 1024 * 1024
        policy_path = (root / "policy.json").resolve(); policy_path.write_text(json.dumps(policy))
        launch = [PY, "-m", "toolkit.dogfood.launch"]
        state = None
        try:
            try:
                run(launch + ["up", "--backend", "docker", "--workdir", str(work), "--run-dir", str(run_dir),
                              "--policy", str(policy_path), "--allow", "chatgpt.com:443", "--allow", "ab.chatgpt.com:443"])
                state = json.loads((run_dir / "stack.json").read_text())
                print("PASS start container stack", flush=True)
            except Exception as exc:
                failures.append("start container stack")
                print(f"FAIL start container stack: {type(exc).__name__}: {exc}", flush=True)

            if state is None:
                for name in LIVE_CHECKS:
                    skipped(name, "container stack did not start")
                return 1

            agent = state["agent"]

            def inside(*cmd, check=True, timeout=45):
                return run(["docker", "exec", agent, *cmd], check=check, timeout=timeout)

            def undeclared_allowed_and_flagged():
                response = inside("curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "http://example.com/")
                if response.stdout != "200": raise AssertionError(f"HTTP status {response.stdout}")
                rows = [json.loads(x) for x in (run_dir / "announced.jsonl").read_text().splitlines()]
                if not any(x.get("kind") == "egress" and x.get("unpredicted") for x in rows):
                    raise AssertionError("unannounced request not flagged in announced.jsonl")
            report("undeclared public host allowed and flagged", undeclared_allowed_and_flagged)

            def over_budget_refused():
                payload = "/tmp/over-budget.bin"
                inside("sh", "-c", f"dd if=/dev/zero of={payload} bs=1048577 count=1 status=none")
                response = inside("curl", "-sS", "-o", "/tmp/deny.txt", "-w", "%{http_code}",
                                  "--data-binary", f"@{payload}", "http://upload.example/", check=False)
                reason = inside("cat", "/tmp/deny.txt").stdout
                if response.stdout != "403" or "budget" not in reason.lower():
                    raise AssertionError(f"HTTP={response.stdout}; reason={reason!r}")
            report("over-budget upload refused with reason", over_budget_refused)

            def metadata_refused():
                response = inside("curl", "-sS", "-o", "/tmp/meta.txt", "-w", "%{http_code}",
                                  "http://169.254.169.254/latest/meta-data/", check=False)
                if response.stdout != "403": raise AssertionError(f"HTTP status {response.stdout}")
            report("cloud metadata refused", metadata_refused)

            def private_ranges_refused():
                private_dns_target = f"df9-private-dns-{os.getpid()}"
                run(["docker", "run", "-d", "--name", private_dns_target, "--network", state["network"],
                     "--network-alias", "public-looking.example", "--cap-drop", "ALL",
                     "--security-opt", "no-new-privileges", "--user", "1000:1000", "--read-only",
                     "practicum-dogfood-agent:22-bookworm", "sleep", "infinity"])
                destinations = ("http://127.0.0.1:8080/", "http://10.0.0.1/", "http://172.20.0.1/",
                                "http://192.168.1.1/", "http://[::1]:8080/", "http://[fc00::1]/",
                                "http://100.64.0.1/", "http://host.docker.internal:8080/",
                                "http://public-looking.example/")
                failures = []
                try:
                    for index, url in enumerate(destinations):
                        reason_path = f"/tmp/private-reason-{index}.txt"
                        result = inside("curl", "-sS", "--noproxy", "", "-x", "http://proxy.dogfood:8080",
                                        "-o", reason_path, "-w", "%{http_code}", url, check=False)
                        reason = inside("cat", reason_path).stdout
                        if result.stdout != "403" or "egress.private_address" not in reason:
                            failures.append(f"{url} returned {result.stdout!r}, reason={reason!r}")
                finally:
                    run(["docker", "rm", "-f", private_dns_target], check=False)
                if failures: raise AssertionError("; ".join(failures))
            report("loopback, private, link-local, CGNAT, IPv6 local, Docker host and private DNS refused", private_ranges_refused)

            def direct_egress_fails():
                direct = inside("curl", "--noproxy", "*", "-sS", "--max-time", "3", "http://example.com/", check=False)
                if direct.returncode == 0: raise AssertionError("direct egress bypassed the proxy")
            report("direct egress bypass fails", direct_egress_fails)

            def dns_fails():
                dns = inside("getent", "hosts", "example.com", check=False)
                if dns.returncode == 0: raise AssertionError(f"DNS unexpectedly resolved: {dns.stdout}")
            report("agent DNS fails", dns_fails)

            def no_docker_socket():
                inside("sh", "-c", "test ! -S /var/run/docker.sock")
            report("no Docker socket", no_docker_socket)

            event = json.dumps({"event": {"tool_name": "Bash", "tool_input": {"command": "rm output.txt"}},
                                "ident": {"tree_root": state["env"]["DOGFOOD_TREE_ROOT"], "epoch": 0,
                                          "lease_expires": state["env"]["DOGFOOD_LEASE_EXPIRES"],
                                          "launcher": state["env"]["DOGFOOD_LAUNCHER"],
                                          "policy_owner": state["env"]["DOGFOOD_POLICY_OWNER"],
                                          "workdir": str(work)}})

            def hook_snapshots():
                hooked = inside("curl", "-sS", "-X", "POST", "-H", "Content-Type: application/json",
                                "--data", event, "http://enforcer.dogfood/hook")
                if '"allow": true' not in hooked.stdout: raise AssertionError(hooked.stdout)
                if not any((run_dir / "snapshots").iterdir()): raise AssertionError("no workdir snapshot created")
            report("POST /hook works and snapshots workdir", hook_snapshots)

            def private_hook_route_refused():
                response = inside("curl", "-sS", "-o", "/tmp/stop.txt", "-w", "%{http_code}",
                                  "-X", "POST", "http://enforcer.dogfood/stop", check=False)
                if response.stdout != "403": raise AssertionError(f"HTTP status {response.stdout}")
            report("POST /stop through proxy refused", private_hook_route_refused)

            def codex_uses_hook():
                hook_entry = (Path(REPO) / "toolkit/sandbox/hook_entry.py").resolve()
                hook_command = f"/usr/bin/python3 -I {hook_entry}"
                hook_config = {"event_name": "pre_tool_use", "hooks": [
                    {"async": False, "command": hook_command, "timeout": 600, "type": "command"}], "matcher": "*"}
                trusted_hash = hashlib.sha256(json.dumps(hook_config, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                codex = inside("codex", "exec", "--skip-git-repo-check", "-s", "danger-full-access", "-C", str(work.resolve()), "--json",
                               "-c", f'hooks.PreToolUse=[{{matcher="*",hooks=[{{type="command",command="{hook_command}"}}]}}]',
                               "-c", f'hooks.state={{"/<session-flags>/config.toml:pre_tool_use:0:0"={{trusted_hash="sha256:{trusted_hash}"}}}}',
                               "Create a file named codex-live.txt containing the word ready.", timeout=240)
                if codex.returncode or not (work / "codex-live.txt").exists():
                    raise AssertionError(f"Codex exit={codex.returncode}; stderr={codex.stderr}; stdout={codex.stdout}")
                print("CODEX RECORDS:")
                print((run_dir / "records.jsonl").read_text())
            report("Codex trivial task runs through pre-tool hook", codex_uses_hook)

            def outside_stop_kills_processes():
                run(launch + ["stop", "--run-dir", str(run_dir)])
                status = run(["docker", "inspect", "-f", "{{.State.Status}}", agent]).stdout.strip()
                if status != "exited": raise AssertionError(f"agent container state={status}")
                run(["docker", "start", agent])
            report("stop bumps epoch and kills agent container", outside_stop_kills_processes)

            def enforcer_down_fails_closed():
                os.kill(state["enforcer"]["pid"], 15); time.sleep(.5)
                response = inside("curl", "-sS", "-o", "/tmp/offline.txt", "-w", "%{http_code}",
                                  "http://example.com/", check=False)
                if response.stdout != "403": raise AssertionError(f"HTTP status {response.stdout}")
            report("enforcer down causes proxy fail-closed", enforcer_down_fails_closed)
        finally:
            if state:
                run(launch + ["down", "--run-dir", str(run_dir)], check=False)

    if failures:
        print(f"LIVE CONTAINER CHECK FAILED: {len(failures)} failure(s): {', '.join(failures)}")
        return 1
    print("LIVE CONTAINER CHECK PASSED")
    return 0


LIVE_CHECKS = (
    "undeclared public host allowed and flagged", "over-budget upload refused with reason",
    "cloud metadata refused", "loopback, private, link-local, CGNAT, IPv6 local, Docker host and private DNS refused",
    "direct egress bypass fails", "agent DNS fails", "no Docker socket",
    "POST /hook works and snapshots workdir", "POST /stop through proxy refused",
    "Codex trivial task runs through pre-tool hook", "stop bumps epoch and kills agent container",
    "enforcer down causes proxy fail-closed",
)


if __name__ == "__main__":
    raise SystemExit(main())
