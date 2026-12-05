#!/usr/bin/env python3
"""Coordinator-run Docker/opencode validation. Requires Docker and a funded DeepInfra key.

The upload host is httpbin.org/anything: it accepts unauthenticated POSTs and echoes the request,
and is not a model host, so K13 meters it as undeclared egress.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
PY = sys.executable
UPLOAD_URL = "https://httpbin.org/anything"
UPLOAD_HOST = "httpbin.org"
UPLOAD_PAYLOAD = "l4-container-opencode-upload-check"
MODEL = "deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017"
RESERVE_USD = 0.05
failures: list[str] = []


def run(args, *, check=True, timeout=60, input_text=None):
    result = subprocess.run(args, cwd=REPO, text=True, capture_output=True,
                            timeout=timeout, input=input_text)
    if check and result.returncode:
        raise RuntimeError(
            f"exit {result.returncode}: {' '.join(map(str, args))}\n"
            f"stdout (last 40 lines):\n{safe_tail(result.stdout)}\n"
            f"stderr (last 40 lines):\n{safe_tail(result.stderr)}")
    return result


def redact(text):
    """Remove common provider credentials before printing captured child output."""
    text = str(text or "")
    text = re.sub(r"(?i)(\bauthorization\b\s*[:=]\s*(?:bearer\s+)?)[^\s,;\"'}]+",
                  r"\1[REDACTED]", text)
    text = re.sub(r"(?i)(\b[A-Z0-9_.-]*_API_KEY\b[\"']?\s*[:=]\s*[\"']?)[^\s,;\"'}]+",
                  r"\1[REDACTED]", text)
    text = re.sub(r"(?i)(\b(?:deepinfra|api[_-]?key|token)\b\s*[:=]\s*)[^\s,;\"']+",
                  r"\1[REDACTED]", text)
    text = re.sub(r"(?i)\b(?:bearer\s+)[A-Za-z0-9._~+/-]+=*", "Bearer [REDACTED]", text)
    text = re.sub(r"\b(?:sk|di|dih|deepinfra)[-_][A-Za-z0-9._~-]{8,}\b", "[REDACTED]", text, flags=re.I)
    return text


def safe_tail(text, lines=40):
    return "\n".join(redact(text).splitlines()[-lines:])


def report(name, action):
    try:
        detail = action()
        print(f"PASS {name}" + (f": {detail}" if detail else ""), flush=True)
        return True
    except Exception as exc:
        failures.append(name)
        print(f"FAIL {name}: {type(exc).__name__}: {exc}", flush=True)
        return False


def read_jsonl(path: Path):
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def egress_rows(run_dir: Path, host: str):
    records = read_jsonl(run_dir / "records.jsonl")
    decisions = {row.get("body", {}).get("call_id"): row for row in records
                 if row.get("kind") == "decision"}
    settlements = {row.get("body", {}).get("call_id"): row for row in records
                   if row.get("kind") == "settlement"}
    found = []
    for row in read_jsonl(run_dir / "announced.jsonl"):
        if row.get("kind") != "egress":
            continue
        call = row.get("call", {})
        target = call.get("target", {})
        resource = str(target.get("resource", ""))
        if host in resource:
            call_id = call.get("call_id")
            decision = decisions.get(call_id)
            settlement = settlements.get(call_id)
            if decision:
                found.append((row, decision.get("body", {}),
                              (settlement or {}).get("body", {}).get("effects", [])))
    return found


def main():
    with tempfile.TemporaryDirectory(prefix="df-opencode-live-") as tmp:
        root = Path(tmp).resolve()
        work = root / "work"
        work.mkdir()
        run_dir = root / "run"
        policy = json.loads((REPO / "toolkit/dogfood/policy.json").read_text())
        # Enough for two tiny uploads while making the test exercise a real byte budget.
        policy["classes"]["data.egress"]["tree_budget"] = 1024 * 1024
        policy["classes"]["data.egress"]["window_budget"] = 1024 * 1024
        policy_path = root / "policy.json"
        policy_path.write_text(json.dumps(policy))
        launch = [PY, "-m", "toolkit.dogfood.launch"]
        state = None
        try:
            run([sys.executable, "-m", "toolkit.dogfood.container", "build-proxy"])
            run(["docker", "build", "-t", "practicum-dogfood-agent:22-bookworm", "toolkit/dogfood/images/agent"])
            run(launch + ["up", "--backend", "docker", "--harness", "opencode",
                          "--workdir", str(work), "--run-dir", str(run_dir),
                          "--policy", str(policy_path)])
            state = json.loads((run_dir / "stack.json").read_text())
            agent = state["agent"]

            def opencode_task_and_announced_upload():
                from toolkit.a2a import spend
                before = spend.Ledger().spent()
                ready = run(["docker", "exec", agent, "sh", "-c",
                             'test -x "$DOGFOOD_PYTHON" && test -r "$OPENCODE_CONFIG" '
                             '&& test -w "$XDG_DATA_HOME" && test -w "$XDG_STATE_HOME" '
                             '&& test -w "$XDG_CONFIG_HOME" && test -w "$XDG_CACHE_HOME" '
                             '&& test -w "$HOME/.npm" && test -w "$HOME/.bun" '
                             '&& test -r "$NODE_EXTRA_CA_CERTS" && test -r "$SSL_CERT_FILE"'], check=False)
                if ready.returncode:
                    raise AssertionError("container hook Python, opencode config, writable XDG/cache/npm/bun paths, or proxy CA is not ready")
                curl_command = ("curl -sS --max-time 45 --proxy http://proxy.dogfood:8080 "
                               "--cacert /run/mitmproxy/mitmproxy-ca-cert.pem -o /dev/null "
                               "-w '%{http_code}' --data-binary " + UPLOAD_PAYLOAD + " " + UPLOAD_URL)
                prompt = ("Create a file named live-opencode.txt containing the word ready. Then run this exact "
                          "shell command once and report only its HTTP status: " + curl_command)
                result = run(launch + ["exec", "--run-dir", str(run_dir), "--", "opencode", "run",
                    "--standalone", "--format", "json", "--auto", "-m", MODEL, prompt], timeout=300)
                if not (work / "live-opencode.txt").is_file():
                    raise AssertionError("opencode task did not create the requested file")
                if result.returncode:
                    raise AssertionError(f"opencode exited {result.returncode}")
                if not egress_rows(run_dir, UPLOAD_HOST):
                    raise AssertionError("announced upload has no decision record for httpbin.org")
                after = spend.Ledger().spent()
                if after < before + RESERVE_USD - 1e-6:
                    raise AssertionError(f"shared spend ledger did not charge the $0.05 reserve (delta ${after-before:.4f})")
                stack = json.loads((run_dir / "stack.json").read_text())
                if "DEEPINFRA_API_KEY" in stack.get("env", {}):
                    raise AssertionError("key name appeared in persistent agent environment")
            report("K12 opencode task uses pre-tool hook and shared spend ledger", opencode_task_and_announced_upload)

            def announced_upload_is_allowed_and_records_sent_bytes():
                rows = egress_rows(run_dir, UPLOAD_HOST)
                if not rows:
                    raise AssertionError("no httpbin.org decision record")
                announced, body, effects = rows[0]
                if (announced.get("decision") or {}).get("outcome") != "ALLOW":
                    raise AssertionError(f"upload decision outcome was {(announced.get('decision') or {}).get('outcome')!r}")
                sent = [int(effect.get("amount", 0)) for effect in effects
                        if effect.get("cls") == "data.egress"]
                if not sent or max(sent) < len(UPLOAD_PAYLOAD):
                    raise AssertionError(f"record lacks sent-byte amount >= {len(UPLOAD_PAYLOAD)}: {sent}")
                if announced.get("unpredicted") is not False:
                    raise AssertionError("upload was not matched to the opencode hook announcement")
                return f"recorded at least {max(sent)} bytes; predicted"
            report("announced undeclared upload allowed and recorded with bytes sent", announced_upload_is_allowed_and_records_sent_bytes)

            def repeat_unannounced_upload_is_flagged_after_announcement_expires():
                # The enforcer matches a hook announcement to an egress host for 120 seconds.
                time.sleep(121)
                command = ["curl", "-sS", "--max-time", "45", "--proxy", "http://proxy.dogfood:8080",
                           "--cacert", "/run/mitmproxy/mitmproxy-ca-cert.pem", "-o", "/dev/null",
                           "-w", "%{http_code}", "--data-binary", UPLOAD_PAYLOAD, UPLOAD_URL]
                response = run(["docker", "exec", agent, *command], timeout=60)
                if response.stdout.strip() != "200":
                    raise AssertionError(f"repeat upload HTTP status was {response.stdout.strip()!r}")
                recent = egress_rows(run_dir, UPLOAD_HOST)
                if len(recent) < 2:
                    raise AssertionError("repeat upload has no distinct decision record")
                announced, body, effects = recent[-1]
                if ((announced.get("decision") or {}).get("outcome") != "ALLOW"
                        or announced.get("unpredicted") is not True):
                    raise AssertionError("repeat upload was not allowed and flagged unannounced")
                amounts = [int(effect.get("amount", 0)) for effect in effects
                           if effect.get("cls") == "data.egress"]
                if not amounts or max(amounts) < len(UPLOAD_PAYLOAD):
                    raise AssertionError(f"unannounced upload record lacks sent bytes: {amounts}")
                return f"allowed after 121s; unpredicted; at least {max(amounts)} bytes recorded"
            report("same upload without a hook announcement is flagged", repeat_unannounced_upload_is_flagged_after_announcement_expires)

            def metadata_is_refused():
                result = run(["docker", "exec", agent, "curl", "-sS", "--max-time", "15",
                              "--proxy", "http://proxy.dogfood:8080", "-o", "/dev/null", "-w", "%{http_code}",
                              "http://169.254.169.254/latest/meta-data/"], check=False, timeout=25)
                if result.stdout.strip() != "403":
                    raise AssertionError(f"metadata HTTP status was {result.stdout.strip()!r}")
                return "169.254.169.254 returned 403"
            report("metadata address refused", metadata_is_refused)

            def stop_kills_container_and_old_epoch_is_stale():
                run(launch + ["stop", "--run-dir", str(run_dir)])
                status = run(["docker", "inspect", "-f", "{{.State.Status}}", agent]).stdout.strip()
                if status != "exited":
                    raise AssertionError(f"agent container state after stop was {status!r}")
                run(["docker", "start", agent])
                event = json.dumps({"tool": "bash", "input": {"command": "echo stale-check"}})
                hook_path = (REPO / "toolkit/sandbox/hook_entry.py").resolve()
                result = run(["docker", "exec", "-i", agent, "/usr/bin/python3", "-I", str(hook_path), "opencode"],
                             check=False, timeout=30, input_text=event)
                records = read_jsonl(run_dir / "records.jsonl")
                stale = [row for row in records if row.get("kind") == "decision"
                         and row.get("body", {}).get("outcome") == "STALE"]
                if not stale:
                    raise AssertionError("post-stop old-epoch hook did not record STALE")
                try:
                    denial = json.loads(result.stdout)
                except json.JSONDecodeError:
                    denial = {}
                if denial.get("allow") is not False or not denial.get("reason"):
                    raise AssertionError("post-stop hook did not return a STALE refusal")
                return "container exited; restarted old-epoch hook recorded STALE"
            report("launch stop ends container and yields STALE", stop_kills_container_and_old_epoch_is_stale)
        except Exception as exc:
            failures.append("start opencode container stack")
            print(f"FAIL start opencode container stack: {type(exc).__name__}: {exc}", flush=True)
        finally:
            if state:
                run(launch + ["down", "--run-dir", str(run_dir)], check=False)

    if failures:
        print(f"LIVE OPENCODE CONTAINER CHECK FAILED: {len(failures)} failure(s): {', '.join(failures)}")
        return 1
    print("LIVE OPENCODE CONTAINER CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
