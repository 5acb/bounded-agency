"""Collect macOS seatbelt (sandbox-exec) denials into the run's records (N10).

A refused operation inside a seatbelt profile never reaches a process the framework owns: the kernel
writes a "Sandbox:" message to the macOS unified log and the call fails. `launch up` starts one
`log stream` per run through this module and `launch down` stops it. Each denial becomes one line in
`<run-dir>/seatbelt.jsonl`:

    {"ts": 1793727662.123456, "pid": 57065, "process": "touch", "operation": "file-write-create",
     "path": "~/Documents/sbprobe.txt", "duplicates": 0}

or `"target"` where the denial names an endpoint instead of a file. SOTA position: the unified log and
`log stream` are Apple's mechanism; this module only filters, normalises and files what they emit.

## What a real denial looks like (Darwin 27.2, 3 Nov 2026)

Measured, not assumed; the captured lines are `tests/data/seatbelt-real-2026-11-03.ndjson`, from
`sandbox-exec -D DOGFOOD_RUN=/x/run -p '(version 1)(allow default)(deny file-write* (subpath "...Documents"))'
/usr/bin/touch .../sbprobe.txt` under `log stream --style ndjson`:

- there is no subsystem or category (both empty), and `com.apple.sandbox.reporting` is not a field of the
  event at all, so a predicate on it matches nothing (and `sbx_params_name`, which no log event has,
  makes `log` refuse the whole predicate: "invalid predicate: | no such field: sbx_params_name");
- the sender is the kernel extension: `senderImagePath` ends in `/Sandbox`, `processImagePath` is
  `/kernel`, `processID` is 0;
- the denied process is named only in the text: `Sandbox: touch(57065) deny(1) file-write-create <path>`
  (parentheses, not brackets);
- the sandbox-exec named parameters appear nowhere in the event, so they cannot be a key;
- repeats arrive as separate lines: `1 duplicate report for Sandbox: <original text>`.

So the collector filters on the sender, reads everything else from `eventMessage`, and all attribution is
by **PID**, in the run's process set, which the collector tracks over time because processes start and
exit during a run.

## Which PIDs are the run's

The stack (enforcer, proxy) owns no sandboxed work: the harness runs under a *separate* `launch exec`, not
inherited from either stack process. So `launch exec` registers its child as a root before the child starts
its work (`<run-dir>/seatbelt-pids.jsonl`), and the collector treats every registered PID as a root. A
denial is the run's when its PID is:

- registered or in one of the registered trees, as sampled by `ps -axo pid=,ppid=` every 0.5 s; or
- resolved *at the moment the denial arrives*: `ps -o ppid=` walks the denied PID's ancestors then, so a
  denial inside the first sampling gap is still attributed if its ancestors are registered.

Anything else goes to `<run-dir>/seatbelt-unattributed.jsonl` with the process name and operation only,
so another sandbox's denial is never silently dropped. Every event that passes the sender test and the
denial regex lands in exactly one of the two files.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

LOG = "/usr/bin/log"
# The kernel extension that logs every sandbox denial; `senderImagePath` is
# /System/Library/Extensions/Sandbox.kext/Contents/MacOS/Sandbox.
SENDER = "Sandbox"
STATE_FILE = "seatbelt-stream.json"
OUTPUT_FILE = "seatbelt.jsonl"
LOG_FILE = "seatbelt-stream.log"
TRACE_FILE = "seatbelt-pids.log"
REGISTRY_FILE = "seatbelt-pids.jsonl"
UNATTRIBUTED_FILE = "seatbelt-unattributed.jsonl"
SAMPLE_SECONDS = 0.5
STOP_GRACE = 3.0

# Any of the timestamp forms the unified log emits: "2026-11-03 16:49:35.419800-0500" (NDJSON `timestamp`,
# as captured), "2026-11-03T16:49:35.419800-0500" and "...Z" (utc style).
_TS = re.compile(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(?:[.,](\d{1,9}))?\s*(Z|[+-]\d{2}:?\d{2})?$")
# The real text: "Sandbox: touch(57065) deny(1) file-write-create ~/Documents/sbprobe.txt".
# A duplicate report repeats it behind "N duplicate report(s) for ". The bracket form is accepted too,
# because Apple's older documentation prints "<process>[<pid>]".
_DENIAL = re.compile(
    r"^(?:(?P<dupes>\d+)\s+duplicate\s+reports?\s+for\s+)?"
    r"(?:Sandbox:\s*)?(?P<process>[^\s(\[]+)[(\[(](?P<pid>\d+)[)\]]\s+"
    r"(?P<verdict>deny(?:\(\d+\))?|violation)\s+(?P<rest>.*)$")
# The operation is the first token of the denial body unless it is a path or an endpoint keyword.
_ENDPOINT = {"remote", "local", "ip", "unix-socket", "path-literal", "url", "mach-lookup", "terminal",
             "io-surface", "port", "network"}
# A path may be quoted (Apple quotes targets that need it); an unquoted one runs to whitespace or a comma.
_PATH = re.compile(r'"(/[^"\n]+)"|(/[A-Za-z0-9_.~@%+=:,-]*(?:/[A-Za-z0-9_.~@%+=:,-]*)*)')


def predicate(sender: str = SENDER) -> str:
    """The `log stream` predicate: every sandbox denial on the machine (attribution is by PID, below).

    `senderImagePath ENDSWITH "Sandbox"` is the kernel extension's own path suffix. It admits other
    sandboxes' denials too; `Tracker` rejects those by PID, which the log does not carry.
    """
    return f'senderImagePath ENDSWITH "{sender}"'


def command(sender: str = SENDER) -> list[str]:
    """The argv `launch up` starts. `--style ndjson` gives one JSON object per line (Apple, log(1)).

    The denials are `messageType` "Error" (as captured), which `info` level includes. `--timeout` bounds a
    stream that would otherwise run until killed (12h, the default lease; re-run for a longer one).
    """
    return [LOG, "stream", "--style", "ndjson", "--level", "info", "--timeout", "12h",
            "--predicate", predicate(sender)]


def ts_of(value) -> float | None:
    """Normalise a unified-log timestamp (text in any `log` style, or a number) to Unix seconds."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if not isinstance(value, str):
        return None
    match = _TS.match(value.strip())
    if not match:
        return None
    day, clock, frac, zone = match.groups()
    try:
        moment = _dt.datetime.strptime(f"{day} {clock}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        return None
    seconds = moment.timestamp()
    if frac:
        seconds += int(frac.ljust(9, "0")) / 1e9
    if zone and zone != "Z":
        # The stamp is local time: UTC = local time minus the zone's offset. Checked against
        # `date -j -u -f "%Y-%m-%d %H:%M:%S %z" "2026-11-03 16:49:35 -0500" +%s` = 1793742575.
        sign = -1 if zone[0] == "-" else 1
        digits = zone[1:].replace(":", "")
        try:
            seconds -= sign * (int(digits[:2]) * 3600 + int(digits[2:4]) * 60)
        except ValueError:
            pass
    return round(seconds, 6)


def _message(event: dict) -> str:
    """`log stream --style ndjson` emits the message as "eventMessage" (the captured shape is a string);
    accept an object with "string" and the `log show --style json` spelling as well."""
    value = event.get("eventMessage", event.get("message"))
    if isinstance(value, dict):
        value = value.get("string") or value.get("message") or value.get("eventMessage")
    return str(value or "")


def parse_line(line: str, pids: set[int] | None = None, *, attributable: bool = True) -> dict | None:
    """One NDJSON line from `log stream --style ndjson` -> one seatbelt.jsonl record, or None.

    None is the normal case: the predicate admits every sandbox denial on the machine, and a line that is
    not JSON, is not a denial, or comes from a PID the run does not own is skipped rather than filed.
    `pids` is the run's process set; without one nothing can be attributed and nothing is filed, unless
    `attributable=False`, which parses a foreign denial the caller wants filed elsewhere.
    """
    try:
        event = json.loads(line)
    except (TypeError, ValueError):
        return None
    if not isinstance(event, dict):
        return None
    message = _message(event).strip()
    match = _DENIAL.match(message)
    if not match:
        return None
    pid = int(match.group("pid"))
    if attributable and (not pids or pid not in {int(p) for p in pids}):
        return None

    rest = match.group("rest").strip()
    # Operation: the first token that is neither a path nor a network-endpoint word. The endpoint word
    # itself is part of the operation ("remote udp *:53" is a udp connection attempt); profile operations
    # (file-write-create, network-outbound, mach-lookup) pass through unchanged.
    tokens = rest.split()
    operation = None
    for index, token in enumerate(tokens):
        if token.startswith(("/", '"')):
            break
        low = token.lower().split(":", 1)[0].rstrip(")")
        if low in ("remote", "local") and index + 1 < len(tokens):
            low = f"{low} {tokens[index + 1].lower()}"
        operation = low if low not in _ENDPOINT else token
        break
    if operation is None:
        return None

    record = {"ts": ts_of(event.get("timestamp")), "pid": pid, "process": match.group("process"),
              "operation": operation}
    if match.group("dupes"):
        record["duplicates"] = int(match.group("dupes"))
    tail = rest[len(operation):].strip() if rest.startswith(operation) else rest
    if "param " in tail:  # the kernel appends "with param NAME=value" on some builds
        tail = re.sub(r"\s+with$", "", tail[:tail.find("param ")].strip().rstrip(","))
    # A unix socket is addressed by path ("path-literal") and a mach lookup by name, but both are
    # endpoints, not files, and so is an address; their record goes under "target" so a reader of
    # seatbelt.jsonl does not take a socket or an address for a write.
    if (operation.startswith(("network", "remote", "local"))
            or re.search(r"unix-socket|path-literal|mach-lookup", rest)):
        record["target"] = _target(tail, operation) or tail.strip("()")
    elif (path := _PATH.search(rest)):
        record["path"] = path.group(1) or path.group(2)
    else:
        # The brief's shape: a path or a target. Where the text names neither (an unquoted text target,
        # say), the target is the rest of the denial after the operation.
        record["target"] = tail or rest
    return record


def _target(tail: str, operation: str) -> str | None:
    """The endpoint a denial names when it names no file: a socket path, an address, a service name."""
    # "remote udp *:53": the protocol word belongs to the operation, so the address follows it.
    head = operation.split()
    if len(head) > 1 and head[-1] in ("udp", "tcp", "udp6", "tcp6"):
        at = tail.find(head[-1] + " ")
        tail = tail[at + len(head[-1]) + 1:].strip() if at >= 0 else tail
    for marker in ("unix-socket \"", "path-literal \"", "mach-lookup ", "ip \"", "port ", "terminal \"",
                   "io-surface \"", "unix-socket ", "remote ", "local "):
        index = tail.find(marker)
        if index < 0:
            continue
        after = tail[index + len(marker):].strip().strip(",")
        if not after:
            continue
        if after.startswith('"'):
            end = after.find('"', 1)
            return after[1:end] if end > 0 else after[1:]
        # An unquoted socket path closes with "))" from the nested (remote unix-socket (path-literal ...)).
        for word in re.split(r"[,\s]", after):
            word = word.strip('")')
            if word and not re.fullmatch(r"with|param|to|on|from", word):
                return word
    return tail.strip("() ") or None


def matches_pid(record: dict, pids: set[int]) -> bool:
    """The attribution rule: does a parsed denial come from a PID the run owns?"""
    return isinstance(record.get("pid"), int) and record["pid"] in {int(p) for p in pids}


def read_ps(text: str) -> dict[int, int]:
    """`ps -axo pid=,ppid=` or `ps -o pid=,ppid= -p PID` output -> {pid: ppid}."""
    parents = {}
    for row in text.splitlines():
        parts = row.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            parents[int(parts[0])] = int(parts[1])
    return parents


def owned(parents: dict[int, int], roots: set[int]) -> set[int]:
    """Every PID in `roots` or below them, from one `ps` snapshot."""
    children: dict[int, list[int]] = {}
    for pid, ppid in parents.items():
        children.setdefault(ppid, []).append(pid)
    seen, todo = set(), list(roots)
    while todo:
        pid = todo.pop()
        if pid in seen or pid not in parents and pid not in roots:
            continue
        seen.add(pid)
        todo.extend(children.get(pid, []))
    return seen


def register(run, pid: int, *, source: str = "", ts: float | None = None) -> None:
    """Record a PID the run owns as a root. `launch up` and `launch exec` call this before work starts.

    Append-only, one JSON object per line, shared by every process of the run: `launch exec` runs in its
    own process and cannot tell the collector directly, and the collector may start after an exec.
    """
    line = json.dumps({"ts": round(ts if ts is not None else time.time(), 6), "pid": int(pid), "source": source})
    with open(Path(run) / REGISTRY_FILE, "a") as f:
        f.write(line + "\n")


def registered(run) -> set[int]:
    """Every PID registered for the run. A torn last line (a write in flight) is skipped, not fatal."""
    pids = set()
    try:
        text = (Path(run) / REGISTRY_FILE).read_text()
    except OSError:
        return pids
    for line in text.splitlines():
        try:
            pid = json.loads(line).get("pid")
        except ValueError:
            continue
        if isinstance(pid, int) and pid > 0:
            pids.add(pid)
    return pids


def registry_rows(run) -> list[dict]:
    """The run's PID registry as written (for a reader of the live check's output)."""
    try:
        return [json.loads(x) for x in (Path(run) / REGISTRY_FILE).read_text().splitlines() if x.strip()]
    except OSError:
        return []
    except ValueError:
        return []


def ancestors(pid: int, parents_of=read_ps) -> list[int]:
    """The denied PID and its ancestors, resolved now (`ps -o ppid=`): [pid, parent, ..., 1]."""
    chain, seen = [], set()
    while pid > 0 and pid not in seen:
        seen.add(pid)
        chain.append(pid)
        try:
            out = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True,
                                 timeout=2).stdout
        except (OSError, subprocess.SubprocessError):
            return chain
        try:
            pid = int(out.split()[0]) if out.split() else 0
        except ValueError:
            return chain
    return chain


class Tracker(threading.Thread):
    """Owns the run's PID set: registered roots plus their trees, resampled with `ps` while the run is live.

    A PID registered after the last sample is added on the next read (`snapshot`), and a denial inside the
    sampling gap is attributed by `attribute`, which walks the denied PID's ancestors now. PIDs are never
    removed once seen: a process that exits can still be named by a denial that arrived just before.
    """

    def __init__(self, run: Path, trace: Path, interval: float = SAMPLE_SECONDS, roots=()):
        super().__init__(daemon=True)
        self.run_dir = Path(run)
        self.pids: set[int] = set(roots) | registered(self.run_dir)
        self.trace = trace
        self.interval = interval
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._trace_last = len(self.pids)

    def snapshot(self) -> set[int]:
        with self._lock:
            new = registered(self.run_dir) - self.pids
            self.pids |= new
            if new:
                self._write_trace(sorted(new))
            return set(self.pids)

    def _write_trace(self, added: list[int]) -> None:
        try:
            with open(self.trace, "a") as f:
                f.write(json.dumps({"ts": round(time.time(), 6), "added": added}) + "\n")
        except OSError:
            pass

    def step(self) -> set[int]:
        held = self.snapshot()
        try:
            out = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return held
        seen = owned(read_ps(out), held)
        with self._lock:
            new = seen - self.pids
            self.pids |= seen
        if new:
            self._write_trace(sorted(new))
        return seen

    def attribute(self, pid: int, at: float | None = None) -> bool:
        """Is `pid` the run's? Registered or seen, or (now) somewhere below a registered or seen PID."""
        known = self.snapshot()
        if pid in known:
            return True
        chain = ancestors(pid)
        hit = next((p for p in chain[1:] if p in known), None)
        if hit is None:
            # A root registered a moment ago may not be in memory yet (another process wrote it).
            hit = next((p for p in chain if p in registered(self.run_dir)), None)
        if hit is None:
            return False
        with self._lock:
            self.pids |= set(chain[:chain.index(hit) + 1])
        return True

    def run(self) -> None:
        while not self._stop.wait(self.interval):
            self.step()

    def halt(self) -> None:
        self._stop.set()


def _log_stream(argv: list[str], log_path: Path):
    """`log stream`, its stderr to the run's log file. Its stdout is read by the caller."""
    return subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=open(log_path, "ab"), start_new_session=True)


def unattributed(record: dict, out_path: Path) -> None:
    """File a denial from outside the run with what is safe to keep: process and operation, no path."""
    with open(out_path, "a") as out:
        out.write(json.dumps({"ts": record.get("ts"), "process": record.get("process"),
                              "operation": record.get("operation"),
                              "duplicates": record.get("duplicates", 0)}) + "\n")


def collect(argv: list[str], tracker: Tracker, out_path: Path, log_path: Path, proc=None,
            unattributed_path: Path | None = None) -> int:
    """Run the collector in this process: start `log stream`, file each denial as it arrives.

    Every event that passes the sender test and the denial regex lands in exactly one file: the run's
    denials in `seatbelt.jsonl`, everything else in `seatbelt-unattributed.jsonl` in the run directory.
    """
    out_path = Path(out_path)
    unattributed_path = unattributed_path or Path(tracker.run_dir) / UNATTRIBUTED_FILE
    tracker.start()
    stream = proc or _log_stream(argv, log_path)
    try:
        for raw in stream.stdout:
            line = raw.decode("utf-8", "replace")
            try:
                event = json.loads(line)
            except ValueError:
                continue
            sender = str(event.get("senderImagePath") or event.get("sender") or "") if isinstance(event, dict) else ""
            # The predicate has to name a field `log` knows, so the sender test also runs here.
            if not sender.endswith(SENDER):
                continue
            any_record = parse_line(line, attributable=False)
            if any_record is None:
                continue
            if tracker.attribute(any_record["pid"]):
                with open(out_path, "a") as out:
                    out.write(json.dumps(any_record) + "\n")
            else:
                unattributed(any_record, unattributed_path)
    finally:
        tracker.halt()
    return 0


def start(run, roots: set[int] | None = None, spawn=subprocess.Popen) -> dict:
    """Start the collector for one run and write `seatbelt-stream.json`. Never raises: `up` must not die
    because the collector could not start; the sidecar records why instead."""
    run = Path(run).resolve()
    run.mkdir(parents=True, exist_ok=True)
    for pid in sorted(roots or ()):
        if pid not in registered(run):
            register(run, pid, source="launch up")
    state = {"pid": None, "argv": command(), "predicate": predicate(), "mode": "--collect",
             "out": str(run / OUTPUT_FILE), "unattributed": str(run / UNATTRIBUTED_FILE),
             "log": str(run / LOG_FILE), "trace": str(run / TRACE_FILE), "registry": str(run / REGISTRY_FILE),
             "roots": sorted(roots or ()), "started": time.time()}
    if sys.platform != "darwin" or not Path(LOG).exists():
        state["skipped"] = f"no unified log on this host ({sys.platform})"
    else:
        # A process of its own: `down` runs in another process and needs a PID to stop. It reads the run
        # registry for roots, so a `launch exec` before or after it is covered.
        argv = [sys.executable, "-m", "toolkit.dogfood.seatbelt_log", "--collect", str(run)]
        try:
            proc = spawn(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            state["skipped"] = f"collector did not start: {type(exc).__name__}: {exc}"
        else:
            state["pid"] = proc.pid
    (run / STATE_FILE).write_text(json.dumps(state, indent=2))
    return state


def _state(pid: int) -> str | None:
    """`ps -o stat= -p PID` -> the process state letter(s), or None if `ps` cannot say (gone, or refused).

    A zombie is state "Z": it has exited and only its parent's `waitpid` will remove its entry. It must
    count as stopped (3 Nov: `kill(pid, 0)` succeeded on an unreaped collector and `down` reported it alive).
    """
    try:
        out = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                             timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out or None


def _reap(pid: int, proc=None) -> bool:
    """Collect a child of this process that has exited, without blocking. True when it was reaped.

    A Popen handle is asked first and, if it has one, is drained (`poll`) so the exit is recorded; a raw
    `os.waitpid` on a child that a Popen object tracks would race that object's own bookkeeping (3 Nov).
    """
    if proc is not None:
        return proc.poll() is not None
    try:
        reaped, _status = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        return False  # not ours (or already reaped): someone else's parent reaps it
    except OSError:
        return False
    return reaped == pid


def _alive_pid(pid: int) -> bool:
    """Liveness of a PID without reaping: gone, or state Z, means stopped.

    When `ps` cannot answer (absent, or refused by a sandbox), the answer is "running": claiming stopped
    on no evidence would hide a collector that outlived `down`, which is what `stop` must report.
    """
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    state = _state(pid)
    return True if state is None else not state.startswith("Z")


def alive(pid: int, proc=None) -> bool:
    """Is the collector still running?

    - A Popen handle answers through `poll`, which also reaps our own unreaped child.
    - Without one, a child of this process is reaped here if it has exited (`waitpid WNOHANG`).
    - Otherwise `kill(pid, 0)` plus `ps -o stat=`; a zombie counts as stopped, whoever its parent is.
    """
    if proc is not None:
        return not _reap(pid, proc)
    if _reap(pid):
        return False
    return _alive_pid(pid)


def stop(run, grace: float = STOP_GRACE, live: dict | None = None) -> dict:
    """Stop the collector: SIGTERM its process group, wait up to `grace`, verify, then SIGKILL and verify.

    The collector is its own process-group leader (`start_new_session`) and starts `log stream` in its own
    process, so one signal to the group reaches both. Each signal step is verified by `alive`, which reaps
    our own child and treats a zombie as stopped; the result says exactly what happened: `stopped`,
    `method` ("term", "kill" or "already") and, when the collector outlives both, `alive_pid`.
    """
    run = Path(run).resolve()
    try:
        state = json.loads((run / STATE_FILE).read_text())
    except (OSError, ValueError):
        return {"stopped": False, "reason": "no collector"}
    pid = state.get("pid")
    if not isinstance(pid, int):
        return {**state, "stopped": False, "reason": "collector was never started"}
    proc = (live or {}).get(pid)
    if not alive(pid, proc):
        return {**state, "stopped": True, "method": "already"}
    for sig, wait, method in ((signal.SIGTERM, grace, "term"), (signal.SIGKILL, grace, "kill")):
        _signal_group(pid, sig)
        end = time.time() + wait
        while time.time() < end:
            # Check the flag this step caused, not `alive` again: a SIGKILL's own effect would otherwise
            # be reported as "already" stopped. A zombie counts as stopped, and our own child is reaped.
            if proc is not None:
                proc.poll()
            if not alive(pid, proc):
                if proc is not None:
                    try:
                        proc.wait(timeout=max(0.0, end - time.time()))
                    except (subprocess.TimeoutExpired, OSError):
                        pass
                return {**state, "stopped": True, "method": method}
            time.sleep(0.05)
    return {**state, "stopped": False, "alive_pid": pid,
            "reason": f"collector still alive after SIGTERM and SIGKILL ({grace}s each)"}


def _signal_group(pid: int, sig: int) -> None:
    """Signal the collector's process group; fall back to the PID if it leads no group it can signal."""
    try:
        os.killpg(pid, sig)
        return
    except OSError:
        pass
    try:
        os.kill(pid, sig)
    except OSError:
        pass


def fold(stream_path, out_path, pids: set[int]) -> int:
    """Parse a captured `log stream --style ndjson` file (or `log show` output) into seatbelt.jsonl with a
    fixed PID set. The offline path, sharing `parse_line` with the collector. Returns records written."""
    written = 0
    with open(out_path, "a") as dest:
        for line in Path(stream_path).read_text(errors="replace").splitlines():
            record = parse_line(line, pids)
            if record:
                dest.write(json.dumps(record) + "\n")
                written += 1
    return written


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--collect", metavar="RUN_DIR", help="run in the foreground as one run's collector")
    ap.add_argument("--register", nargs=2, metavar=("RUN_DIR", "PID"), help="register a run-owned PID")
    ap.add_argument("--fold", nargs=3, metavar=("STREAM", "OUT", "PIDS"), help="parse a captured stream file")
    a = ap.parse_args()
    if a.collect:
        run = Path(a.collect).resolve()
        tracker = Tracker(run, run / TRACE_FILE)
        tracker.step()
        raise SystemExit(collect(command(), tracker, run / OUTPUT_FILE, run / LOG_FILE))
    if a.register:
        register(a.register[0], int(a.register[1]), source="cli")
        raise SystemExit(0)
    if a.fold:
        raise SystemExit(0 if fold(a.fold[0], a.fold[1], {int(x) for x in a.fold[2].split(",") if x}) >= 0 else 1)
    print(json.dumps({"predicate": predicate(), "argv": command()}, indent=2))
