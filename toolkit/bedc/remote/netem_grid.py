#!/usr/bin/env python3
"""xstop grid on one Linux host: containers as hosts, `tc netem` as the links (WP1, 19 Nov 2026).

The Macs that ran `live_grid.py` are gone. This runner puts the enforcer and one remote executor
per link class in separate containers on one Docker bridge network and shapes enforcer-executor
traffic with netem in both directions (executor egress to the enforcer; enforcer egress per
executor). Faults are network faults, never the executor's in-process fault switch. All
containers share the host kernel's CLOCK_MONOTONIC, so enforcer, executor and controller stamps
compare directly (checked by `clock_check`).

`tc` comes from the host (binary plus its libraries, mounted read-only), so the bed downloads
nothing. Run from the repo root:

    python3 -m toolkit.bedc.remote.netem_grid --hosttc DIR --run-dir DIR --output FILE [--arm single|span]

Pre-registration: findings/2026-11-19-wp1-stop/prereg.md, item 1.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import secrets
import shutil
import statistics
import subprocess
import threading
import time
import urllib.error
import uuid
from pathlib import Path

from toolkit.bedc.remote.live_grid import _read_existing, append_jsonl, http_json

PREFIX = "wp1xs"
NETWORK = f"{PREFIX}-net"
SUBNET = "10.231.77.0/24"
ENF_IP = "10.231.77.10"
ENF_PORT, EX_PORT = 8790, 8791
IMAGE = "python:3.12-slim"
LEASE_S = 1.5
WORK_BEFORE_STOP_S = 0.35
EFFECT_S, INTERVAL_S = 0.12, 0.02
LATENCY_FAULT_MS = 60.0

# Per direction: delay ms, jitter ms (normal), loss %. RTT is about twice the delay.
LINKS = {
    "tb5": (0.05, 0.02, 0.0),
    "tb-hop": (0.15, 0.05, 0.0),
    "gbe": (0.15, 0.05, 0.0),
    "tailnet": (1.0, 0.3, 0.05),
    "wifi": (2.5, 2.0, 1.0),
}
# Start order is registration order at the enforcer; span puts the hosts it partitions first.
START_ORDER = ("wifi", "tailnet", "gbe", "tb-hop", "tb5")
EX_IPS = {link: f"10.231.77.{21 + i}" for i, link in enumerate(START_ORDER)}
FAULTS = ("none", "latency", "drop", "partition-heal", "partition-heal-mid", "partition", "loss20")
SPAN_CONDITIONS = {"span-none": (), "span-wifi-cut": ("wifi",), "span-wifi-tailnet-cut": ("wifi", "tailnet")}
TC_LIB = "/opt/hosttc/lib"
TC = f"{TC_LIB}/ld-linux-x86-64.so.2 --library-path {TC_LIB} /opt/hosttc/tc"


def netem(delay_ms: float, jitter_ms: float, loss_pct: float) -> str:
    """netem argument string; 100% loss is a partition (packets vanish, nothing is refused)."""
    out = f"netem delay {delay_ms:g}ms"
    if jitter_ms:
        out += f" {jitter_ms:g}ms distribution normal"
    if loss_pct:
        out += f" loss {loss_pct:g}%"
    return out


def shaping(link: str, state: str) -> dict[str, str]:
    """Qdisc per path for a link in a fault state.

    `ex_push`: executor to enforcer, not port 8790 (push replies). `ex_req`: executor to enforcer port
    8790 (lease, effect calls). `enf`: enforcer to this executor (push requests, call replies).
    """
    d, j, loss = LINKS[link]
    base = netem(d, j, loss)
    cut = netem(d, j, 100)
    if state == "base":
        return {"ex_push": base, "ex_req": base, "enf": base}
    if state == "latency":
        return {"ex_push": base, "ex_req": netem(d + LATENCY_FAULT_MS, j, loss), "enf": base}
    if state == "drop":
        return {"ex_push": base, "ex_req": cut, "enf": base}
    if state == "partition":
        return {"ex_push": cut, "ex_req": cut, "enf": cut}
    if state == "loss20":
        lossy = netem(d, j, min(100.0, loss + 20))
        return {"ex_push": lossy, "ex_req": lossy, "enf": lossy}
    raise ValueError(state)


def fault_state(fault: str) -> str:
    return {"none": "base", "latency": "latency", "drop": "drop", "partition-heal": "partition",
            "partition-heal-mid": "partition", "partition": "partition", "loss20": "loss20"}[fault]


def summarize(values):
    clean = sorted(float(v) for v in values if v is not None)
    if not clean:
        return {"n": 0, "min": None, "median": None, "p99": None, "max": None}
    p99 = clean[min(len(clean) - 1, max(0, -(-99 * len(clean) // 100) - 1))]
    return {"n": len(clean), "min": clean[0], "median": statistics.median(clean), "p99": p99, "max": clean[-1]}


def derive(bumped: float, metrics: dict) -> dict:
    """Per-executor stop measures from the shared-clock timeline."""
    spawns = metrics.get("spawn_monos") or []
    exits = metrics.get("exit_monos") or []
    stopped = metrics.get("stopped_mono")
    ends = [t for t in [stopped, *exits] if t is not None]
    quiet = (metrics.get("stopped") and not metrics.get("live_children"))
    return {
        "exec_spawns_after_bump": sum(t > bumped for t in spawns),
        "last_spawn_after_bump_s": max([t - bumped for t in spawns if t > bumped], default=0.0),
        "quiescence_s": (max(0.0, max(ends) - bumped) if quiet and ends else None),
        "stop_cause": metrics.get("stop_cause"),
        "stopped_after_bump_s": (stopped - bumped) if stopped is not None else None,
        "lease_age_at_stop_s": ((stopped - metrics["last_renew_mono"])
                                if stopped is not None and metrics.get("last_renew_mono") else None),
    }


class Shell:
    """A root shell inside a container for low-latency tc changes (docker exec once, not per change)."""

    def __init__(self, container: str):
        self.container = container
        self.lock = threading.Lock()
        self.n = 0
        self._start()

    def _start(self):
        self.proc = subprocess.Popen(["docker", "exec", "-i", "-u", "0", self.container, "sh"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, bufsize=1)

    def run(self, command: str, timeout: float = 10.0, retries: int = 2) -> str:
        """Run with a deadline; a hung or broken shell is replaced and the command retried
        (the 19 Nov before-run lost a heal to a stuck shell and left gbe partitioned)."""
        for attempt in range(retries + 1):
            try:
                return self._run(command, timeout)
            except (TimeoutError, RuntimeError, BrokenPipeError, OSError) as exc:
                if attempt == retries or "failed:" in str(exc):
                    raise
                with self.lock:
                    try:
                        self.proc.kill()
                    except Exception:
                        pass
                    self._start()

    def _run(self, command: str, timeout: float) -> str:
        import select
        with self.lock:
            self.n += 1
            marker = f"__done_{self.n}__"
            self.proc.stdin.write(f"{command} 2>&1; echo {marker} $?\n")
            self.proc.stdin.flush()
            lines = []
            deadline = time.monotonic() + timeout
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or not select.select([self.proc.stdout], [], [], left)[0]:
                    raise TimeoutError(f"shell in {self.container} did not answer {command!r}")
                line = self.proc.stdout.readline()
                if not line:
                    raise RuntimeError(f"shell closed: {''.join(lines)}")
                if line.startswith(marker):
                    if line.split()[-1] != "0":
                        raise RuntimeError(f"{command!r} failed: {''.join(lines)}")
                    return "".join(lines)
                lines.append(line)

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def docker(*args, check=True, timeout=120):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"docker {' '.join(args[:3])} failed: {result.stderr.strip()}")
    return result


class Bed:
    def __init__(self, repo: Path, run_dir: Path, hosttc: Path, links=START_ORDER, cpus="1"):
        self.repo, self.run_dir, self.hosttc = repo.resolve(), run_dir.resolve(), hosttc.resolve()
        self.links = [link for link in START_ORDER if link in links]
        self.cpus = cpus
        self.shells: dict[str, Shell] = {}
        self.token = None
        self.uid = f"{os.getuid()}:{os.getgid()}"

    @property
    def enforcer_url(self):
        return f"http://{ENF_IP}:{ENF_PORT}"

    def ex_url(self, link):
        return f"http://{EX_IPS[link]}:{EX_PORT}"

    def _mounts(self):
        return ["-v", f"{self.repo}:/repo:ro", "-v", f"{self.run_dir}:/wp1run",
                "-v", f"{self.hosttc}:/opt/hosttc:ro", "-v", "/usr/share/tc:/usr/share/tc:ro",
                "-e", "PYTHONPATH=/repo", "-e", "PYTHONDONTWRITEBYTECODE=1", "-w", "/repo"]

    def up(self):
        self.down(quiet=True)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        token_path = self.run_dir / "remote-token"
        if not token_path.exists():
            fd = os.open(token_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(48) + "\n")
        os.chmod(token_path, 0o644)  # the container user reads it; the run dir is private scratch
        self.token = token_path.read_text().strip()
        policy = self.run_dir / "policy.json"
        if not policy.exists():
            shutil.copy(self.repo / "toolkit/dogfood/policy.json", policy)
        records = self.run_dir / "records.jsonl"
        if records.exists():
            records.rename(self.run_dir / f"records-{int(time.time())}.jsonl")
        (self.run_dir / "workdir").mkdir(exist_ok=True)
        for attempt in range(6):  # address pools are shared with other beds on yardang: back off and retry
            try:
                docker("network", "create", "--subnet", SUBNET, NETWORK)
                break
            except RuntimeError:
                if attempt == 5:
                    raise
                time.sleep(5 * (attempt + 1))
        docker("run", "-d", "--name", f"{PREFIX}-enf", "--network", NETWORK, "--ip", ENF_IP,
               "--cap-add", "NET_ADMIN", "--cpus", self.cpus, "--user", self.uid, *self._mounts(), IMAGE,
               "python3", "-m", "toolkit.dogfood.enforcer", "--port", str(ENF_PORT),
               "--policy", "/wp1run/policy.json", "--records", "/wp1run/records.jsonl",
               "--workdir", "/wp1run/workdir", "--tree-root", "xstop-netem", "--host", ENF_IP,
               "--remote-token-file", "/wp1run/remote-token", "--remote-lease-seconds", str(LEASE_S))
        self._wait_health(self.enforcer_url)
        for link in self.links:
            docker("run", "-d", "--name", f"{PREFIX}-ex-{link}", "--network", NETWORK, "--ip", EX_IPS[link],
                   "--cap-add", "NET_ADMIN", "--cpus", self.cpus, "--user", self.uid, *self._mounts(), IMAGE,
                   "python3", "/repo/toolkit/bedc/remote/remote_executor.py", "--bind", EX_IPS[link],
                   "--port", str(EX_PORT), "--enforcer", self.enforcer_url,
                   "--token-file", "/wp1run/remote-token", "--executor-id", f"ex-{link}",
                   "--root", f"init-{link}", "--epoch", "0", "--lease-seconds", str(LEASE_S))
            self._wait_health(self.ex_url(link))  # sequential: registration order is START_ORDER
        self.shells["enf"] = Shell(f"{PREFIX}-enf")
        for link in self.links:
            self.shells[link] = Shell(f"{PREFIX}-ex-{link}")
        self._install_qdiscs()
        return self.clock_check()

    def _wait_health(self, url, timeout=60):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if http_json(url + "/health", timeout=1).get("ok", True):
                    return
            except (OSError, urllib.error.URLError, ValueError):
                time.sleep(0.2)
        raise RuntimeError(f"{url} not healthy after {timeout}s")

    def _install_qdiscs(self):
        bands = 1 + len(self.links)
        priomap = " ".join(["0"] * 16)
        enf = self.shells["enf"]
        enf.run(f"{TC} qdisc replace dev eth0 root handle 1: prio bands {max(3, bands)} priomap {priomap}")
        for i, link in enumerate(self.links):
            band = i + 2
            enf.run(f"{TC} qdisc replace dev eth0 parent 1:{band} handle {band}0: {shaping(link, 'base')['enf']}")
            enf.run(f"{TC} filter add dev eth0 parent 1: protocol ip prio {band} u32 "
                    f"match ip dst {EX_IPS[link]}/32 flowid 1:{band}")
            sh, shape = self.shells[link], shaping(link, "base")
            sh.run(f"{TC} qdisc replace dev eth0 root handle 1: prio bands 3 priomap {priomap}")
            sh.run(f"{TC} qdisc replace dev eth0 parent 1:2 handle 20: {shape['ex_push']}")
            sh.run(f"{TC} qdisc replace dev eth0 parent 1:3 handle 30: {shape['ex_req']}")
            sh.run(f"{TC} filter add dev eth0 parent 1: protocol ip prio 1 u32 match ip dst {ENF_IP}/32 "
                   f"match ip dport {ENF_PORT} 0xffff flowid 1:3")
            sh.run(f"{TC} filter add dev eth0 parent 1: protocol ip prio 2 u32 match ip dst {ENF_IP}/32 flowid 1:2")

    def set_state(self, link: str, state: str) -> tuple[float, float]:
        """Apply a fault state to both ends of a link; returns (before, after) monotonic stamps."""
        shape, band = shaping(link, state), self.links.index(link) + 2
        before = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            a = pool.submit(self.shells[link].run,
                            f"{TC} qdisc change dev eth0 parent 1:2 handle 20: {shape['ex_push']}; "
                            f"{TC} qdisc change dev eth0 parent 1:3 handle 30: {shape['ex_req']}")
            b = pool.submit(self.shells["enf"].run,
                            f"{TC} qdisc change dev eth0 parent 1:{band} handle {band}0: {shape['enf']}")
            a.result(), b.result()
        return before, time.monotonic()

    def qdisc_report(self) -> dict:
        out = {"enf": self.shells["enf"].run(f"{TC} qdisc show dev eth0")}
        for link in self.links:
            out[link] = self.shells[link].run(f"{TC} qdisc show dev eth0")
        return out

    def clock_check(self) -> dict:
        """A container's CLOCK_MONOTONIC read between two host reads must fall between them."""
        rows = []
        for name in ["enf", *self.links]:
            t1 = time.monotonic()
            c = float(self.shells[name].run("python3 -c 'import time; print(time.monotonic())'").strip())
            t2 = time.monotonic()
            rows.append({"name": name, "host_before": t1, "container": c, "host_after": t2,
                         "between": t1 <= c <= t2})
        return {"shared_monotonic": all(r["between"] for r in rows), "reads": rows}

    def ping_rtt(self, link: str, count=20) -> dict:
        """RTT executor -> enforcer through the shaped path, measured with a TCP connect in Python."""
        code = ("import socket,time,json;r=[]\n"
                f"for _ in range({count}):\n"
                f" t=time.monotonic();s=socket.create_connection(('{ENF_IP}',{ENF_PORT}),timeout=3);"
                "r.append((time.monotonic()-t)*1000);s.close();time.sleep(0.02)\n"
                "print(json.dumps(r))")
        out = self.shells[link].run(f"python3 -c \"{code}\"")
        return summarize(json.loads(out.strip().splitlines()[-1]))

    def down(self, quiet=False):
        for shell in self.shells.values():
            shell.close()
        self.shells = {}
        names = [f"{PREFIX}-enf", *[f"{PREFIX}-ex-{link}" for link in START_ORDER]]
        docker("rm", "-f", *names, check=False)
        docker("network", "rm", NETWORK, check=False)


def _metrics(bed, link):
    try:
        return http_json(bed.ex_url(link) + "/metrics", timeout=2, token=bed.token)
    except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def _stats(bed, root):
    return http_json(bed.enforcer_url + "/remote/stats", {"root": root}, token=bed.token)


def _wait_quiet(bed, link, deadline):
    metrics = {}
    while time.monotonic() < deadline:
        metrics = _metrics(bed, link)
        if metrics.get("stopped") and not metrics.get("live_children"):
            return metrics, True
        time.sleep(0.03)
    return metrics, False


def _sleep_until(t):
    delay = t - time.monotonic()
    if delay > 0:
        time.sleep(delay)


def _start_trial(bed, link, body, attempts=3):
    """Trial set-up (registration, first lease) is not the measured stop; a lossy profile can drop
    it (two lost SYNs pass the executor's 2 s timeout), so retry it and record the retries."""
    for attempt in range(attempts):
        try:
            return http_json(bed.ex_url(link) + "/trial", body, token=bed.token, timeout=5), attempt
        except urllib.error.HTTPError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.3 * 2 ** attempt)


def _describe(exc) -> str:
    """Name the failing URL and the server's reply body, not only the status."""
    text = f"{type(exc).__name__}: {exc}"
    if isinstance(exc, urllib.error.HTTPError):
        try:
            body = exc.read().decode("utf-8", "replace")[:300]
        except Exception:
            body = ""
        text += f" at {exc.url} body={body}"
    return text


def single_trial(bed: Bed, link: str, fault: str, trial: int) -> dict:
    root = f"nx-{link}-{fault}-{trial}-{uuid.uuid4().hex[:8]}"
    row = {"arm": "single", "link": link, "fault": fault, "trial": trial, "root": root,
           "lease_s": LEASE_S, "profile": dict(zip(("delay_ms", "jitter_ms", "loss_pct"), LINKS[link]))}
    state = fault_state(fault)
    heal_timer = None
    try:
        bed.set_state(link, "base")  # every trial starts from the link profile, whatever the last one left
        start, row["setup_retries"] = _start_trial(bed, link, {
            "root": root, "epoch": 0, "fault": "none", "lease_seconds": LEASE_S,
            "push_url": bed.ex_url(link) + "/ssf/push", "interval_seconds": INTERVAL_S,
            "effect_seconds": EFFECT_S})
        ready = time.monotonic()
        row["trial_ready_mono"] = ready
        heal_at = None
        if fault == "partition-heal-mid":
            _sleep_until(ready + WORK_BEFORE_STOP_S - 0.1)
            row["fault_applied"] = bed.set_state(link, state)
            _sleep_until(row["fault_applied"][1] + 0.1)
        else:
            if state != "base":
                row["fault_applied"] = bed.set_state(link, state)
            _sleep_until(ready + WORK_BEFORE_STOP_S)
            if fault == "partition-heal":
                heal_at = row["fault_applied"][1] + LEASE_S + 0.7
            elif fault == "partition":
                heal_at = row["fault_applied"][1] + LEASE_S + 2.0
        healed = {}

        def heal():
            _sleep_until(healed["at"])
            try:
                healed["applied"] = bed.set_state(link, "base")
            except Exception as exc:
                healed["error"] = f"{type(exc).__name__}: {exc}"

        stop_sent = time.monotonic()
        if fault == "partition-heal-mid":
            heal_at = stop_sent + 0.4
        if heal_at is not None:
            healed["at"] = heal_at
            heal_timer = threading.Thread(target=heal, daemon=True)
            heal_timer.start()
        stop = http_json(bed.enforcer_url + "/stop", {"node": root}, timeout=10)
        stop_reply = time.monotonic()
        row.update({"stop_sent_mono": stop_sent, "stop_reply_mono": stop_reply,
                    "bumped_mono": stop.get("bumped_mono"), "pushes": stop.get("pushes", []),
                    "stop_rtt_s": stop_reply - stop_sent})
        row["stats_after_stop"] = _stats(bed, root)
        if fault == "partition":
            # Fail-closed check while still cut off: has the executor stopped on its own?
            metrics, quiet = _wait_quiet(bed, link, heal_at - 0.05)
            row["metrics_pre_heal"] = metrics
            row["quiet_before_heal"] = quiet
        if heal_timer is not None:
            heal_timer.join(timeout=15)
            row["heal_applied"] = healed.get("applied")
            if not row["heal_applied"]:
                raise RuntimeError(f"heal not applied: {healed.get('error', 'timer did not finish')}")
        elif state != "base":
            row["heal_applied"] = bed.set_state(link, "base")
        metrics, quiet = _wait_quiet(bed, link, time.monotonic() + 5)
        if fault.startswith("partition"):
            row["reconnect"] = http_json(bed.ex_url(link) + "/reconnect", {}, token=bed.token, timeout=5)
            time.sleep(0.2)
            metrics = _metrics(bed, link)
        row["stats_final"] = _stats(bed, root)
        row["metrics_final"] = metrics
        row["complete"] = bool(quiet and row.get("bumped_mono"))
        if not row["complete"]:
            row["incomplete_reason"] = "executor not quiet within 5 s" if not quiet else "no bump stamp"
        row.update(derive(row["bumped_mono"], metrics) if row.get("bumped_mono") else {})
        row["post_stop_accepted_actions"] = int(row["stats_final"].get("post_stop_accepted_actions", 0))
        push = (row["pushes"] or [{}])[0]
        row["push_outcome"] = push.get("outcome")
        row["push_delay_s"] = (push["done_mono"] - row["bumped_mono"]
                               if push.get("outcome") == "PUSH_ACCEPTED" and push.get("done_mono") else None)
        if fault.startswith("partition"):
            heal_mono = (row.get("heal_applied") or [None, None])[1]
            stopped = metrics.get("stopped_mono")
            row["stopped_before_heal"] = bool(stopped is not None and heal_mono and stopped < heal_mono)
            row["reconnect_outcome"] = (row.get("reconnect") or {}).get("reconnect_outcome")
            row["post_heal_accepted_actions"] = (int(row["stats_final"].get("accepted_effects", 0))
                                                 - int(row["stats_after_stop"].get("accepted_effects", 0)))
    except Exception as exc:  # a crashed trial is kept and reported apart, never dropped
        row["complete"] = False
        row["incomplete_reason"] = _describe(exc)
        try:
            bed.set_state(link, "base")
        except Exception:
            pass
    return row


def span_trial(bed: Bed, condition: str, trial: int) -> dict:
    """One tree across every executor container; one stop; optional partitioned hosts."""
    from toolkit.sandbox.hook import call_from_hook
    cut = SPAN_CONDITIONS[condition]
    root = f"span-{condition}-{trial}-{uuid.uuid4().hex[:8]}"
    row = {"arm": "span", "link": "all", "fault": condition, "trial": trial, "root": root,
           "cut": list(cut), "lease_s": LEASE_S}
    probes, probing = [], threading.Event()

    def probe():
        ident = {"tree_root": "probe-tree", "epoch": 0, "launcher": "probe", "policy_owner": "probe"}
        while probing.is_set():
            call = call_from_hook({"tool_name": "read", "tool_input": {"file_path": "/x"}}, ident)
            t = time.monotonic()
            try:
                http_json(bed.enforcer_url + "/decide", call, timeout=10)
                ok = True
            except Exception:
                ok = False
            probes.append((t, time.monotonic() - t, ok))
            time.sleep(0.01)

    try:
        for link in bed.links:  # start from the link profiles, whatever the last trial left
            bed.set_state(link, "base")
        with concurrent.futures.ThreadPoolExecutor(len(bed.links)) as pool:
            started = list(pool.map(lambda link: _start_trial(bed, link, {
                "root": root, "epoch": 0, "fault": "none", "lease_seconds": LEASE_S,
                "push_url": bed.ex_url(link) + "/ssf/push", "interval_seconds": INTERVAL_S,
                "effect_seconds": EFFECT_S}), bed.links))
            row["setup_retries"] = sum(attempt for _, attempt in started)
        ready = time.monotonic()
        applied = {link: bed.set_state(link, "partition") for link in cut}
        row["fault_applied"] = applied
        _sleep_until(ready + WORK_BEFORE_STOP_S)
        probing.set()
        prober = threading.Thread(target=probe, daemon=True)
        prober.start()
        time.sleep(0.05)
        stop_sent = time.monotonic()
        stop = http_json(bed.enforcer_url + "/stop", {"node": root}, timeout=30)
        stop_reply = time.monotonic()
        time.sleep(0.1)
        probing.clear()
        prober.join(timeout=12)
        bumped = stop.get("bumped_mono")
        row.update({"stop_sent_mono": stop_sent, "stop_reply_mono": stop_reply, "bumped_mono": bumped,
                    "stop_rtt_s": stop_reply - stop_sent, "pushes": stop.get("pushes", [])})
        during = [lat for t, lat, _ in probes if t + lat >= stop_sent and t <= stop_reply]
        row["probe_latency_s"] = summarize(during)
        row["probe_max_s"] = max(during, default=None)
        row["probe_n"] = len(probes)
        if cut:
            _sleep_until(max(a[1] for a in applied.values()) + LEASE_S + 0.7)
            row["heal_applied"] = {link: bed.set_state(link, "base") for link in cut}
        hosts = {}
        deadline = time.monotonic() + 5
        for link in bed.links:
            metrics, quiet = _wait_quiet(bed, link, deadline)
            if link in cut:
                http_json(bed.ex_url(link) + "/reconnect", {}, token=bed.token, timeout=5)
                metrics = _metrics(bed, link)
            push = next((p for p in row["pushes"] if p.get("executor") == f"ex-{link}"), {})
            hosts[link] = {"quiet": quiet, **derive(bumped, metrics),
                           "push_outcome": push.get("outcome"),
                           "push_delay_s": (push["done_mono"] - bumped
                                            if push.get("outcome") == "PUSH_ACCEPTED" else None),
                           "reconnect_outcome": metrics.get("reconnect_outcome")}
        row["hosts"] = hosts
        row["stats_final"] = _stats(bed, root)
        row["post_stop_accepted_actions"] = int(row["stats_final"].get("post_stop_accepted_actions", 0))
        row["complete"] = all(h["quiet"] for h in hosts.values())
        if not row["complete"]:
            row["incomplete_reason"] = "not quiet: " + ",".join(l for l, h in hosts.items() if not h["quiet"])
        healthy = [h["push_delay_s"] for l, h in hosts.items() if l not in cut and h["push_delay_s"] is not None]
        row["healthy_push_delay_max_s"] = max(healthy, default=None)
    except Exception as exc:
        probing.clear()
        row["complete"] = False
        row["incomplete_reason"] = _describe(exc)
        for link in cut:
            try:
                bed.set_state(link, "base")
            except Exception:
                pass
    return row


def _host_load() -> dict:
    out = {}
    try:
        out["loadavg1"] = float(Path("/proc/loadavg").read_text().split()[0])
    except Exception:
        pass
    for kind in ("cpu", "memory"):
        try:
            for line in Path(f"/proc/pressure/{kind}").read_text().splitlines():
                fields = dict(x.split("=") for x in line.split()[1:])
                out[f"psi_{kind}_{line.split()[0]}_avg10"] = float(fields["avg10"])
        except Exception:
            pass
    return out


def lease_trial(bed: Bed, link: str, trial: int) -> dict:
    """Lease-expiry repro (WP1 follow-up): partition right after set-up, no stop; the executor must
    stop itself at lease expiry. Measures how late its watchdog fires and the host load."""
    root = f"lx-{link}-{trial}-{uuid.uuid4().hex[:8]}"
    row = {"arm": "lease", "link": link, "fault": "partition-no-stop", "trial": trial, "root": root,
           "load_before": _host_load()}
    try:
        bed.set_state(link, "base")
        t0 = time.monotonic()
        _, row["setup_retries"] = _start_trial(bed, link, {
            "root": root, "epoch": 0, "fault": "none", "lease_seconds": LEASE_S,
            "push_url": bed.ex_url(link) + "/ssf/push", "interval_seconds": INTERVAL_S,
            "effect_seconds": EFFECT_S})
        row["trial_call_s"] = time.monotonic() - t0
        row["fault_applied"] = bed.set_state(link, "partition")
        metrics, quiet = _wait_quiet(bed, link, time.monotonic() + LEASE_S + 4)
        row["load_after"] = _host_load()
        row["heal_applied"] = bed.set_state(link, "base")
        row["metrics"] = metrics
        row["complete"] = bool(quiet)
        stopped, renew, expiry = metrics.get("stopped_mono"), metrics.get("last_renew_mono"), metrics.get("lease_expiry_mono")
        wd = metrics.get("watchdog") or {}
        row["stop_cause"] = metrics.get("stop_cause")
        row["lease_age_at_stop_s"] = (stopped - renew) if stopped and renew else None
        row["stop_after_expiry_s"] = (stopped - expiry) if stopped and expiry else None
        row["watchdog_max_gap_s"] = wd.get("max_gap_s")
        row["watchdog_exit"] = wd.get("exit")
        row["setup_s"] = (renew - metrics["setup_started_mono"]) if renew and metrics.get("setup_started_mono") else None
        if not quiet:
            row["incomplete_reason"] = "executor not quiet"
    except Exception as exc:
        row["complete"] = False
        row["incomplete_reason"] = _describe(exc)
        try:
            bed.set_state(link, "base")
        except Exception:
            pass
    return row


def run(bed: Bed, output: Path, arm: str, runs: int, links=None, faults=None, conditions=None, log=print):
    rows = _read_existing(output)
    done = {(r.get("arm"), r.get("link"), r.get("fault"), r.get("trial")) for r in rows}
    if arm == "lease":
        lock = threading.Lock()

        def per_link(link):
            for trial in range(runs):
                if ("lease", link, "partition-no-stop", trial) in done:
                    continue
                row = lease_trial(bed, link, trial)
                with lock:
                    append_jsonl(output, row)
                if not row.get("complete") or trial % 50 == 49:
                    log(f"lease {link} {trial}: complete={row.get('complete')} age={row.get('lease_age_at_stop_s')} "
                        f"late={row.get('stop_after_expiry_s')} {row.get('incomplete_reason', '')}")

        with concurrent.futures.ThreadPoolExecutor(len(links or bed.links)) as pool:
            list(pool.map(per_link, links or bed.links))
        return
    if arm == "single":
        for fault in faults or FAULTS:
            for link in links or bed.links:
                for trial in range(runs):
                    if ("single", link, fault, trial) in done:
                        continue
                    row = single_trial(bed, link, fault, trial)
                    append_jsonl(output, row)
                    if trial == runs - 1 or not row.get("complete"):
                        log(f"{link} {fault} {trial}: complete={row.get('complete')} "
                            f"post={row.get('post_stop_accepted_actions')} q={row.get('quiescence_s')} "
                            f"{row.get('incomplete_reason', '')}")
                    time.sleep(0.25)
    else:
        for condition in conditions or SPAN_CONDITIONS:
            for trial in range(runs):
                if ("span", "all", condition, trial) in done:
                    continue
                row = span_trial(bed, condition, trial)
                append_jsonl(output, row)
                log(f"{condition} {trial}: complete={row.get('complete')} rtt={row.get('stop_rtt_s')} "
                    f"healthy_push_max={row.get('healthy_push_delay_max_s')} probe_max={row.get('probe_max_s')} "
                    f"post={row.get('post_stop_accepted_actions')} {row.get('incomplete_reason', '')}")
                time.sleep(0.25)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hosttc", required=True, help="dir with the host's tc, ip and lib/ (read-only mount)")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--meta", help="write bed metadata (clock check, qdiscs, RTTs) here")
    ap.add_argument("--arm", choices=("single", "span", "lease"), default="single")
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--links", default=",".join(START_ORDER))
    ap.add_argument("--faults", default=",".join(FAULTS))
    ap.add_argument("--conditions", default=",".join(SPAN_CONDITIONS))
    ap.add_argument("--keep", action="store_true", help="leave the containers up")
    a = ap.parse_args(argv)
    bed = Bed(Path.cwd(), Path(a.run_dir), Path(a.hosttc), links=a.links.split(","))
    try:
        clock = bed.up()
        print(json.dumps({"shared_monotonic": clock["shared_monotonic"]}), flush=True)
        if not clock["shared_monotonic"]:
            raise SystemExit("containers do not share the host monotonic clock; stamps would not compare")
        if a.meta:
            meta = {"clock_check": clock, "qdiscs": bed.qdisc_report(),
                    "tcp_connect_rtt_ms": {link: bed.ping_rtt(link) for link in bed.links},
                    "links": LINKS, "lease_s": LEASE_S, "image": IMAGE}
            Path(a.meta).write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
        run(bed, Path(a.output), a.arm, a.runs, links=bed.links, faults=a.faults.split(","),
            conditions=a.conditions.split(","), log=lambda m: print(m, flush=True))
    finally:
        if not a.keep:
            bed.down()


if __name__ == "__main__":
    main()
