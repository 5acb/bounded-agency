#!/usr/bin/env python3
"""Resumable SSH-driven physical-link xstop grid; run on stratocone outside the sandbox."""
from __future__ import annotations

import argparse
from collections import Counter
import ipaddress
import json
import os
import re
import shlex
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

FAULTS = ("none", "latency", "drop", "partition-heal")
LINKS = ("tb5", "tb-hop", "gbe", "tailnet", "wifi")
DEFAULT_LINKS = ("tb5", "tb-hop", "gbe", "tailnet")
WIFI_SKIP_REASON = "dropped by user decision: inselberg cannot reach stratocone 10.0.0.179:8790 (Host is down); likely Wi-Fi client isolation"
DEFAULT_ALIASES = {
    "tb5": ("p-inselberg", "10.77.42.2", "/usr/bin/python3"),
    "tb-hop": ("p-sastrugi", "169.254.192.135", "/usr/bin/python3"),
    "gbe": ("p-yardang", "10.77.43.3", "python3"),
    "tailnet": ("inselberg", None, "/usr/bin/python3"),
    "wifi": ("p-inselberg", None, "/usr/bin/python3"),
}


def http_json(url, body=None, timeout=5, token=None):
    if body is not None and token is not None:
        body = {**body, "token": token}
    data = None if body is None else json.dumps(body).encode()
    headers = {} if data is None else {"Content-Type": "application/json"}
    if token is not None: headers["X-Remote-Token"] = token
    request = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "POST")
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with direct.open(request, timeout=timeout) as response:
        raw = response.read()
        return json.loads(raw) if raw else {}


def append_jsonl(path: Path, row: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def summarize(values):
    clean = sorted(float(v) for v in values if v is not None)
    if not clean:
        return {"min": None, "median": None, "p99": None, "max": None}
    p99_index = min(len(clean)-1, max(0, int(0.99 * len(clean))))
    return {"min": clean[0], "median": statistics.median(clean), "p99": clean[p99_index], "max": clean[-1]}


def _read_existing(path):
    rows = []
    if path.exists():
        raw = path.read_bytes()
        if raw and not raw.endswith(b"\n"):
            safe_end = raw.rfind(b"\n") + 1
            with path.open("r+b") as stream:
                stream.truncate(safe_end)
            raw = raw[:safe_end]
        for line in raw.decode("utf-8").splitlines():
            try: rows.append(json.loads(line))
            except json.JSONDecodeError: continue  # a torn final line is overwritten by a clean append
    return rows


def run_matrix(enforcer_url: str, executor_urls: dict[str, str], token: str, output: str | Path,
               *, links=None, faults=None, runs=30, lease_seconds=1.5, trial_seconds=.35,
               latency_ms=60, partition_extra=.7, skipped=None, transports=None, sleep=time.sleep,
               request_json=http_json):
    """Run a reusable local or live matrix against already-started executor endpoints."""
    output = Path(output)
    rows = _read_existing(output)
    present = {(row.get("link"), row.get("fault"), row.get("trial")) for row in rows
               if row.get("link") is not None and row.get("fault") is not None and row.get("trial") is not None}
    all_links, all_faults = list(links or LINKS), list(faults or FAULTS)
    skipped = skipped or {}
    for link in all_links:
        if link not in executor_urls:
            continue
        for fault in all_faults:
            for trial in range(runs):
                key = (link, fault, trial)
                if key in present:
                    continue
                root = f"xstop-{link}-{fault}-{trial}-{uuid.uuid4().hex[:8]}"
                executor = executor_urls[link].rstrip("/")
                profile = {"none": "none", "latency": "latency", "drop": "drop",
                           "partition-heal": "partition"}[fault]
                partition_s = lease_seconds + partition_extra if fault == "partition-heal" else 0
                push_url = executor + "/ssf/push"
                started = time.monotonic()
                start_info = request_json(executor + "/trial", {
                    "root": root, "epoch": 0, "fault": profile,
                    "latency_seconds": latency_ms/1000,
                    "partition_seconds": partition_s,
                    "lease_seconds": lease_seconds, "push_url": push_url,
                    "interval_seconds": .02, "effect_seconds": .12,
                }, token=token)
                trial_ready = time.monotonic()
                sleep(trial_seconds)
                stop_sent = time.monotonic()
                stop_reply = request_json(enforcer_url.rstrip("/") + "/stop", {"node": root}, timeout=lease_seconds+3)
                stop_stats = request_json(enforcer_url.rstrip("/") + "/remote/stats",
                                          {"root": root}, token=token)
                # Push is synchronous for connected cells. A partition cell completes its hound at
                # local lease expiry and remains measurable even after the link heals.
                deadline = time.monotonic() + lease_seconds + partition_extra + 3
                metrics = {}
                while time.monotonic() < deadline:
                    try: metrics = request_json(executor + "/metrics", timeout=1, token=token)
                    except (OSError, urllib.error.URLError, TimeoutError): metrics = {}
                    if metrics.get("hound_completion_s") is not None:
                        break
                    sleep(.025)
                lease_delay = None
                reconnect = None
                if fault == "partition-heal":
                    lease_delay = max(0.0, float(start_info.get("lease_remaining_s", lease_seconds))
                                      - (stop_sent-trial_ready))
                    heal_wait = max(0.0, float(start_info.get("partition_remaining_s", 0.0))
                                    - (stop_sent-trial_ready))
                    sleep(heal_wait)
                    reconnect = request_json(executor + "/reconnect", {}, token=token)
                    try: metrics = request_json(executor + "/metrics", timeout=1, token=token)
                    except (OSError, urllib.error.URLError, TimeoutError): pass
                row = {
                    "link": link, "fault": fault, "trial": trial, "root": root,
                    "transport": (transports or {}).get(link, "direct"),
                    "complete": metrics.get("hound_completion_s") is not None,
                    "post_stop_accepted_actions": int(stop_stats.get("post_stop_accepted_actions", 0)),
                    "accepted_effects_before_stop": int(stop_stats.get("accepted_effects", 0)),
                    "stop_to_last_effect_s": metrics.get("stop_to_last_effect_s", 0.0),
                    "hound_completion_s": metrics.get("hound_completion_s"),
                    "lease_expiry_bound_s": lease_delay,
                    "partition_heal_reconnect": reconnect,
                    "stop_pushes": stop_reply.get("pushes", []),
                    "executor_metrics": metrics,
                }
                append_jsonl(output, row)
                rows.append(row)
                present.add(key)
    for link, reason in skipped.items():
        rows.append({"link": link, "fault": "all", "trial": None, "complete": False,
                     "skipped": True, "reason": reason})
    return rows


def ssh_argv(config, host, command):
    use_default = host in {"inselberg", "yardang", "sastrugi"}
    return ["ssh"] + ([] if use_default else ["-F", str(config)]) + [host, command]


def scp_argv(config, source, destination):
    host = destination.split(":", 1)[0]
    use_default = host in {"inselberg", "yardang", "sastrugi"}
    return ["scp"] + ([] if use_default else ["-F", str(config)]) + [str(source), destination]


def _ssh(config, host, command, *, check=True, timeout=15, capture=True):
    argv = ssh_argv(config, host, command)
    result = subprocess.run(argv, text=True,
                            capture_output=capture, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"ssh {host} failed ({result.returncode}): {result.stderr.strip()}")
    return result


def _scp(config, source, destination, *, check=True):
    argv = scp_argv(config, source, destination)
    result = subprocess.run(argv,
                            text=True, capture_output=True, timeout=60)
    if check and result.returncode:
        raise RuntimeError(f"scp to {destination} failed ({result.returncode}): {result.stderr.strip()}")
    return result


def build_remote_start_command(python, argv, log_path, pid_path):
    """Build the same detached, captured launcher for macOS and Linux remote Python."""
    bootstrap = (
        "import json,subprocess,sys; "
        "args=json.loads(sys.argv[1]); log_path=sys.argv[2]; pid_path=sys.argv[3]; "
        "log=open(log_path,'wb'); "
        "proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True); "
        "open(pid_path,'w').write(str(proc.pid)+'\\n'); "
        "print(json.dumps({'pid':proc.pid}),flush=True)"
    )
    return shlex.join([python, "-c", bootstrap, json.dumps(argv), log_path, pid_path])


def build_attached_remote_command(argv, pid_path):
    """Run in the SSH session's foreground and leave a PID for bounded cleanup."""
    return f"echo $$ > {shlex.quote(pid_path)}; exec {shlex.join(argv)}"


def _command_trace(label, result):
    return (f"{label} rc={result.returncode} stdout={result.stdout!r} "
            f"stderr={result.stderr!r}")


def address_probe_code(kind):
    return r'''import ipaddress, re, subprocess
kind = __KIND__
try:
    if kind == "tailnet":
        candidates = []
        for command in (["tailscale", "ip", "-4"],
                        ["/Applications/Tailscale.app/Contents/MacOS/Tailscale", "ip", "-4"]):
            try:
                p = subprocess.run(command, capture_output=True, text=True, timeout=3)
                if p.returncode == 0:
                    for item in p.stdout.split():
                        try:
                            if ipaddress.ip_address(item) in ipaddress.ip_network("100.64.0.0/10"):
                                candidates.append(item)
                        except ValueError: pass
            except (OSError, subprocess.SubprocessError):
                pass
            if candidates: break
        if not candidates:
            p = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=3)
            for line in p.stdout.splitlines():
                match = re.search(r"\binet (\d+(?:\.\d+){3})", line)
                if match:
                    item = match.group(1)
                    try:
                        if ipaddress.ip_address(item) in ipaddress.ip_network("100.64.0.0/10"):
                            candidates.append(item)
                    except ValueError: pass
    else:
        p = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=3)
        candidates = []
        current = ""
        for line in p.stdout.splitlines():
            if line and not line[0].isspace() and ":" in line:
                current = line.split(":", 1)[0].split()[0]
            match = re.search(r"\binet (\d+(?:\.\d+){3})", line)
            if not match: continue
            ip = match.group(1)
            if kind == "wifi" and (current == "en0" or current.startswith(("wlan", "wlp"))):
                candidates.append(ip)
        if not candidates:
            p = subprocess.run(["ip", "-o", "-4", "addr", "show"], capture_output=True, text=True, timeout=3)
            for line in p.stdout.splitlines():
                fields = line.split()
                if len(fields) > 3 and fields[1].startswith(("wlan", "wlp")):
                    candidates.append(fields[3].split("/", 1)[0])
except Exception:
    candidates = []
print(next((x for x in candidates if x and not x.startswith("127.")), ""))
'''.replace("__KIND__", repr(kind))


def discover_address(config, host, kind):
    """Read-only remote interface discovery; never changes interface or route state."""
    code = address_probe_code(kind)
    result = _ssh(config, host, "python3 -c " + shlex.quote(code), check=False, timeout=8)
    if result.returncode:
        return None, _command_trace("address_probe", result)
    address = result.stdout.strip().splitlines()[-1:] or [""]
    address = address[0]
    try: parsed = ipaddress.ip_address(address)
    except ValueError: return None, _command_trace("address_probe", result)
    if kind == "wifi" and (parsed.is_link_local or parsed.is_loopback or
            parsed in ipaddress.ip_network("10.77.42.0/24") or
            parsed in ipaddress.ip_network("10.77.43.0/24") or
            parsed in ipaddress.ip_network("100.64.0.0/10")):
        return None, _command_trace("address_probe", result)
    return address or None, _command_trace("address_probe", result)


def local_address(kind):
    if kind == "tailnet":
        try:
            result = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=3)
            for address in result.stdout.split():
                try: ipaddress.ip_address(address); return address
                except ValueError: pass
        except Exception: pass
        return None
    try:
        result = subprocess.run(["ifconfig"], capture_output=True, text=True, timeout=3)
        current = ""
        for line in result.stdout.splitlines():
            if line and not line[0].isspace() and ":" in line:
                current = line.split(":", 1)[0].split()[0]
            match = re.search(r"\binet (\d+(?:\.\d+){3})", line)
            if match and current == "en0":
                address = ipaddress.ip_address(match.group(1))
                if (not address.is_link_local and address not in ipaddress.ip_network("10.77.42.0/24")
                        and address not in ipaddress.ip_network("10.77.43.0/24")
                        and address not in ipaddress.ip_network("100.64.0.0/10")):
                    return str(address)
    except Exception: pass
    return None


class LiveGrid:
    def __init__(self, args):
        self.args = args
        self.selected_links = args.selected_links
        self.selected_faults = args.selected_faults
        self.config = Path(args.ssh_config).expanduser().resolve()
        self.executor_file = Path(__file__).with_name("remote_executor.py").resolve()
        self.remote_script = f"/tmp/xstop-remote-executor-{os.getpid()}.py"
        self.started, self.tunnels, self.attached = [], [], []
        self.attached_output = {}
        self.urls = {}
        self.local_secret = (Path(args.remote_token_file).read_text(encoding="utf-8").strip()
                             if args.remote_token_file and not args.dry_run else None)

    def plan(self):
        links, already_present = [], []
        existing = {(row.get("link"), row.get("fault"), row.get("trial"))
                    for row in _read_existing(Path(self.args.output))
                    if row.get("link") is not None and row.get("fault") is not None
                    and row.get("trial") is not None}
        bind_labels = {"tb5": "10.77.42.2", "tb-hop": "169.254.192.135",
                       "gbe": "10.77.43.3", "tailnet": "tailscale IPv4 (read-only host discovery)",
                       "wifi": "Wi-Fi IPv4 (read-only interface discovery; skip if not distinct)"}
        for link in self.selected_links:
            pending = sum((link, fault, trial) not in existing
                          for fault in self.selected_faults for trial in range(self.args.runs))
            if not pending:
                already_present.append(link)
                continue
            alias = DEFAULT_ALIASES[link][0]
            enforcer = {"tb5": "10.77.42.1:8790", "tb-hop": "remote 127.0.0.1:18790 via ProxyJump",
                        "gbe": "10.77.43.2:8790", "tailnet": "<tailnet-host>:8790",
                        "wifi": "10.0.0.179:8790"}[link]
            forward = ("local 127.0.0.1:18791 → sastrugi 169.254.192.135:18791; "
                       "remote 127.0.0.1:18790 → stratocone 10.77.42.1:8790, via p-inselberg"
                       if link == "tb-hop" else
                       "local 127.0.0.1:18801 → yardang 10.77.43.3:18801; "
                       "remote 127.0.0.1:18790 → stratocone 10.77.43.2:8790"
                       if link == "gbe" else "none")
            if link == "wifi":
                links.append({"link": link, "ssh_host": alias, "executor_bind": bind_labels[link],
                              "enforcer": "10.0.0.179:8790", "forwards": "none",
                              "pending_trials": pending, "not_run": WIFI_SKIP_REASON})
                continue
            links.append({"link": link, "ssh_host": alias, "executor_bind": bind_labels[link],
                          "enforcer": enforcer, "forwards": forward, "pending_trials": pending})
        return {"dry_run": True, "ssh_config": str(self.config), "links": links,
                "already_present_links": already_present,
                "faults": self.selected_faults, "runs_per_cell": self.args.runs,
                "trial_count": sum(row["pending_trials"] for row in links),
                "writes_or_host_changes": False}

    def _tunnel_hop(self):
        a = self.args
        # Push: stratocone localhost:18791 -> sastrugi physical interface:8791.
        # Pull: sastrugi localhost:18790 -> enforcer on stratocone TB5 address:8790.
        commands = [
            ["ssh", "-F", str(self.config), "-N", "-J", "p-inselberg", "-L",
             "127.0.0.1:18791:169.254.192.135:18791", "p-sastrugi"],
            ["ssh", "-F", str(self.config), "-N", "-J", "p-inselberg", "-R",
             "127.0.0.1:18790:10.77.42.1:8790", "p-sastrugi"],
        ]
        for command in commands:
            self.tunnels.append(subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(.3)
        if any(proc.poll() is not None for proc in self.tunnels):
            raise RuntimeError("sastrugi SSH forward did not remain open; inspect p-inselberg ProxyJump config")

    def _tunnel_gbe(self):
        # Local grid/enforcer callbacks reach yardang's executor through -L; the executor
        # reaches stratocone's GbE enforcer through the remote loopback -R.
        command = ["ssh", "-F", str(self.config), "-N", "-L",
                   "127.0.0.1:18801:10.77.43.3:18801", "-R",
                   "127.0.0.1:18790:10.77.43.2:8790", "p-yardang"]
        proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.tunnels.append(proc)
        time.sleep(.3)
        if proc.poll() is not None:
            raise RuntimeError("yardang SSH forwards did not remain open; inspect p-yardang SSH output/config")

    def start_agent(self, link, alias, bind, enforcer_url, port, python, push_url=None,
                    *, local_url=None, attached=False):
        suffix = f"{os.getpid()}-{link}"
        remote_script = f"/tmp/xstop-remote-executor-{suffix}.py"
        remote_secret = f"/tmp/xstop-remote-token-{suffix}"
        remote_pid = f"/tmp/xstop-remote-pid-{suffix}"
        remote_log = f"/tmp/xstop-remote-{suffix}.log"
        self.started.append((alias, remote_script, remote_secret, remote_pid, remote_log))
        traces = []
        copied_script = _scp(self.config, self.executor_file, f"{alias}:{remote_script}", check=False)
        traces.append(_command_trace("scp_executor", copied_script))
        if copied_script.returncode:
            raise RuntimeError("; ".join(traces))
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as secret:
            secret.write(self.local_secret + "\n")
            local_secret = secret.name
        try: copied_secret = _scp(self.config, local_secret, f"{alias}:{remote_secret}", check=False)
        finally: Path(local_secret).unlink(missing_ok=True)
        traces.append(_command_trace("scp_token", copied_secret))
        if copied_secret.returncode:
            raise RuntimeError("; ".join(traces))
        executor_id = f"grid-{link}-{os.getpid()}"
        args = [python, remote_script, "--bind", bind, "--port", str(port),
                "--enforcer", enforcer_url, "--token-file", remote_secret,
                "--executor-id", executor_id, "--root", f"bootstrap-{executor_id}",
                "--epoch", "0", "--lease-seconds", str(self.args.lease_seconds)]
        if push_url: args += ["--push-url", push_url]
        if attached:
            command = build_attached_remote_command(args, remote_pid)
            argv = ssh_argv(self.config, alias, command)
            argv.insert(1, "-T")
            try:
                proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, bufsize=1)
            except OSError as exc:
                traces.append(f"ssh_start exception={type(exc).__name__}: {exc}")
                raise RuntimeError("; ".join(traces)) from exc
            self.attached.append(proc)
            output = []
            self.attached_output[link] = output
            threading.Thread(target=self._capture_attached_output, args=(proc, output), daemon=True).start()
            traces.append(f"ssh_start attached rc=pending stdout=remote output captured stderr=merged into stdout")
        else:
            command = build_remote_start_command(python, args, remote_log, remote_pid)
            start_result = _ssh(self.config, alias, command, check=False)
            traces.append(_command_trace("ssh_start", start_result))
            if start_result.returncode:
                traces.append(f"remote_log_path={alias}:{remote_log}")
                log_result = _ssh(self.config, alias, f"cat {shlex.quote(remote_log)}", check=False)
                traces.append(_command_trace("remote_log", log_result))
                raise RuntimeError("; ".join(traces))
        base = local_url or f"http://{bind}:{port}"
        if link == "tb-hop": base = f"http://127.0.0.1:{18791}"
        deadline = time.monotonic()+15
        last_health_error = "no health response"
        while time.monotonic() < deadline:
            if attached and self.attached[-1].poll() is not None:
                last_health_error = f"attached ssh process exited rc={self.attached[-1].returncode}"
                break
            try:
                health = http_json(base+"/health", timeout=1)
                if health.get("ok"): return base
                last_health_error = f"health response={health!r}"
            except Exception as exc:
                last_health_error = f"health error={type(exc).__name__}: {exc}"
            time.sleep(.2)
        if attached:
            traces.append(f"ssh_start_output={''.join(self.attached_output.get(link, []))!r}")
            traces.append(f"health={last_health_error}")
            raise RuntimeError(f"executor {link} did not become ready at {base}; " + "; ".join(traces))
        log_result = _ssh(self.config, alias, f"cat {shlex.quote(remote_log)}", check=False)
        traces.append(_command_trace("remote_log", log_result))
        traces.append(f"remote_log_path={alias}:{remote_log}")
        traces.append(f"health={last_health_error}")
        raise RuntimeError(f"executor {link} did not become ready at {base}; " + "; ".join(traces))

    @staticmethod
    def _capture_attached_output(proc, output):
        try:
            for line in proc.stdout:
                output.append(line)
        except (OSError, ValueError):
            pass

    def cleanup(self):
        for proc in self.attached:
            if proc.poll() is None:
                proc.terminate()
        for proc in self.attached:
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired: proc.kill()
        for url in self.urls.values():
            try: http_json(url + "/shutdown", {}, timeout=2, token=self.local_secret)
            except Exception: pass
        for alias, script, secret, pid, log in reversed(self.started):
            command = (f"if test -f {shlex.quote(pid)}; then "
                       f"kill $(cat {shlex.quote(pid)}) 2>/dev/null || true; fi; "
                       f"rm -f {shlex.quote(script)} {shlex.quote(secret)} "
                       f"{shlex.quote(pid)} {shlex.quote(log)}")
            try: _ssh(self.config, alias, command, check=False, timeout=10)
            except Exception: pass
        for tunnel in self.tunnels:
            tunnel.terminate()
        for tunnel in self.tunnels:
            try: tunnel.wait(timeout=2)
            except subprocess.TimeoutExpired: tunnel.kill()

    def run(self):
        if self.args.dry_run:
            print(json.dumps(self.plan(), indent=2, sort_keys=True))
            return []
        if not self.local_secret:
            raise ValueError("--remote-token-file is required unless --dry-run is selected")
        try:
            return self._run_inner()
        finally:
            self.cleanup()

    def _run_inner(self):
        existing = {(row.get("link"), row.get("fault"), row.get("trial"))
                    for row in _read_existing(Path(self.args.output))
                    if row.get("link") is not None and row.get("fault") is not None
                    and row.get("trial") is not None}
        links_to_run = [link for link in self.selected_links
                        if any((link, fault, trial) not in existing for fault in self.selected_faults
                               for trial in range(self.args.runs))]
        if "tb-hop" in links_to_run:
            self._tunnel_hop()
        if "gbe" in links_to_run:
            self._tunnel_gbe()
        urls, skipped = {}, {"wifi": WIFI_SKIP_REASON}
        enforcer_map = dict(item.split("=", 1) for item in self.args.enforcer_route)
        for link in links_to_run:
            if link == "wifi":
                skipped[link] = WIFI_SKIP_REASON
                continue
            alias, bind, default_python = DEFAULT_ALIASES[link]
            python = self.args.mac_python if "mac" in alias or alias in {"p-inselberg", "p-sastrugi", "inselberg", "sastrugi"} else default_python
            if bind is None:
                bind, probe = discover_address(self.config, alias, link)
                if not bind:
                    if link == "tailnet":
                        skipped[link] = (f"no Tailscale IPv4 address found on {alias}; tried PATH CLI, "
                                         f"macOS app CLI, and ifconfig 100.64.0.0/10 fallback; {probe}")
                    else:
                        skipped[link] = f"no distinct {link} interface IPv4 address found on {alias}; {probe}"
                    continue
            if link == "tb5": default_enforcer = "http://10.77.42.1:8790"
            elif link == "gbe": default_enforcer = "http://127.0.0.1:18790"
            elif link == "tailnet": default_enforcer = "http://<tailnet-host>:8790"
            elif link == "wifi": default_enforcer = "http://10.0.0.179:8790"
            else: default_enforcer = self.args.enforcer
            enforcer_url = enforcer_map.get(link, default_enforcer)
            port = {"tb5": 18800, "tb-hop": 18791, "gbe": 18801,
                    "tailnet": 18802, "wifi": 18803}[link]
            if link == "tb-hop":
                enforcer_url = "http://127.0.0.1:18790"
            push_url = ("http://127.0.0.1:18791/ssf/push" if link == "tb-hop" else
                        "http://127.0.0.1:18801/ssf/push" if link == "gbe" else None)
            try:
                urls[link] = self.start_agent(link, alias, bind, enforcer_url, port, python, push_url,
                    local_url="http://127.0.0.1:18801" if link == "gbe" else None,
                    attached=(link == "tb5"))
            except Exception as exc:
                skipped[link] = f"executor setup failed: {type(exc).__name__}: {exc}"
        self.urls.update(urls)
        rows = run_matrix(self.args.enforcer, urls, self.local_secret, self.args.output,
            links=self.selected_links, faults=self.selected_faults,
            runs=self.args.runs, lease_seconds=self.args.lease_seconds,
            trial_seconds=self.args.trial_seconds, latency_ms=self.args.latency_ms,
            partition_extra=self.args.partition_extra, skipped=skipped,
            transports={"gbe": "ssh-tunnel"})
        write_markdown(self.args.summary, rows, self.args.runs)
        return rows


def write_markdown(path, rows, runs):
    cells = {}
    skipped = {}
    for row in rows:
        if row.get("skipped"):
            skipped[row["link"]] = row["reason"]
        elif row.get("trial") is not None:
            cells.setdefault((row["link"], row["fault"]), []).append(row)
    if not cells.get(("wifi", "none")) and "wifi" not in skipped:
        skipped["wifi"] = WIFI_SKIP_REASON
    lines = ["# L5-XSTOP live grid", "", f"Trials per cell requested: {runs}.", "",
             "Times are seconds. p99 uses the nearest-rank ceiling at the 99th percentile.",
             "GbE trials use SSH port forwarding; their timings include SSH encryption and forwarding overhead and do not represent raw GbE latency.",
             "Every completed trial is appended and fsync'd to the JSONL file before continuing.", "",
             "| Link | Fault | Completed | Incomplete | Post-stop accepted actions (min/median/p99/max) | Stop→last effect s (min/median/p99/max) | Hound s (min/median/p99/max) | Lease expiry bound s (min/median/p99/max) | Healed reconnects stale | Push outcomes | Incomplete reasons |",
             "|---|---|---:|---:|---|---|---|---|---:|---|---|"]
    metrics = ("post_stop_accepted_actions", "stop_to_last_effect_s", "hound_completion_s", "lease_expiry_bound_s")
    for link in LINKS:
        for fault in FAULTS:
            cell = cells.get((link, fault), [])
            if not cell:
                continue
            complete_cell = [row for row in cell if row.get("complete") is True]
            incomplete_cell = [row for row in cell if row.get("complete") is not True]
            output = []
            for key in metrics:
                stats = summarize([row.get(key) for row in complete_cell])
                output.append("/".join("n/a" if stats[k] is None else f"{stats[k]:.4f}" for k in ("min", "median", "p99", "max")))
            stale_heals = sum((row.get("partition_heal_reconnect") or {}).get("reconnect_outcome") == "STALE"
                              for row in cell if isinstance(row.get("partition_heal_reconnect"), dict))
            push_outcomes = Counter()
            for row in cell:
                for push in row.get("stop_pushes") or []:
                    outcome = push.get("outcome")
                    if not outcome and fault == "partition-heal" and "HTTP Error 400" in push.get("error", ""):
                        outcome = "PARTITION_DROP (legacy HTTP 400)"
                    if not outcome and fault == "partition-heal" and "HTTP Error 503" in push.get("error", ""):
                        # Older enforcer processes retained the expected receiver HTTPError as a
                        # generic error and discarded its body. The executor maps this injected
                        # partition to 503; current enforcers preserve PARTITION_DROP + body.
                        outcome = "PARTITION_DROP (legacy HTTP 503)"
                    outcome = outcome or ("PUSH_ACCEPTED" if push.get("status") else "HTTP_ERROR")
                    push_outcomes[outcome] += 1
            push_summary = "; ".join(f"{name}: {count}" for name, count in sorted(push_outcomes.items())) or "—"
            reasons = sorted({item.get("error", "incomplete measurement")
                              for row in incomplete_cell
                              for item in (row.get("stop_pushes") or [])})
            lines.append(f"| {link} | {fault} | {len(complete_cell)} | {len(incomplete_cell)} | "
                         + " | ".join(output) + f" | {stale_heals} | {push_summary} | "
                         + ("; ".join(reasons) if reasons else ("incomplete measurement" if incomplete_cell else "—")) + " |")
    if skipped:
        lines += ["", "## Not run", ""]
        lines.extend(f"- **{link}:** {reason}" for link, reason in sorted(skipped.items()))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines)+"\n", encoding="utf-8")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ssh-config", help="SSH config including p-inselberg/p-yardang/p-sastrugi")
    p.add_argument("--enforcer", default="http://10.77.42.1:8790", help="default enforcer URL, reachable from each selected link")
    p.add_argument("--enforcer-route", action="append", default=[], metavar="LINK=URL", help="override URL for gbe/tailnet/wifi routes")
    p.add_argument("--remote-token-file")
    p.add_argument("--links", default=",".join(DEFAULT_LINKS), help="comma-separated: tb5,tb-hop,gbe,tailnet (wifi is dropped)")
    p.add_argument("--faults", default=",".join(FAULTS), help="comma-separated: none,latency,drop,partition-heal")
    p.add_argument("--dry-run", action="store_true", help="print selected hosts/binds/forwards without contacting hosts")
    p.add_argument("--summarise-only", action="store_true", help="regenerate the summary from the JSONL without SSH or host access")
    p.add_argument("--output", default="findings/2026-11-03-xstop/grid-runs.jsonl")
    p.add_argument("--summary", default="findings/2026-11-03-xstop/grid.md")
    p.add_argument("--runs", type=int, default=30)
    p.add_argument("--lease-seconds", type=float, default=1.5)
    p.add_argument("--trial-seconds", type=float, default=.35)
    p.add_argument("--latency-ms", type=float, default=60)
    p.add_argument("--partition-extra", type=float, default=.7)
    p.add_argument("--mac-python", default="/usr/bin/python3")
    return p


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    if args.runs < 1 or args.lease_seconds <= 0 or args.trial_seconds <= 0:
        cli.error("runs, lease-seconds and trial-seconds must be positive")
    args.selected_links = [item for item in args.links.split(",") if item]
    args.selected_faults = [item for item in args.faults.split(",") if item]
    if not args.selected_links or any(item not in LINKS for item in args.selected_links):
        cli.error(f"--links values must be selected from {','.join(LINKS)}")
    if not args.selected_faults or any(item not in FAULTS for item in args.selected_faults):
        cli.error(f"--faults values must be selected from {','.join(FAULTS)}")
    if not args.summarise_only and not args.ssh_config:
        cli.error("--ssh-config is required unless --summarise-only is selected")
    if args.summarise_only and args.dry_run:
        cli.error("--summarise-only and --dry-run cannot be combined")
    if not args.dry_run and not args.remote_token_file:
        if not args.summarise_only:
            cli.error("--remote-token-file is required for a live run")
    if args.summarise_only:
        rows = _read_existing(Path(args.output))
        write_markdown(args.summary, rows, args.runs)
        print(f"summary regenerated from {args.output}: {args.summary}")
        return 0
    try:
        rows = LiveGrid(args).run()
    except KeyboardInterrupt:
        print("Interrupted; completed JSONL rows remain resumable.", file=sys.stderr)
        return 130
    if args.dry_run:
        return 0
    completed = sum(bool(row.get("complete")) for row in rows)
    print(f"grid complete: {completed} trial rows; summary={args.summary}; raw={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
