"""F8: graduated stop (pause, then terminate) against terminate, in bed (c).

One tree per trial, three kinds of work:

* a slow tool call authorised just before the signal, landing at the tool 0.25 s after it;
* a worker stream that asks for a decision every 50 ms and lands each allowed effect 20 ms later;
* a real process group that appends a heartbeat line to a file every 20 ms (local work the tool
  never sees).

Arms (first signal at t = 0.25 s):

* ``terminate``: epoch bump, then hound the process group (SIGTERM, 0.2 s grace, SIGKILL).
* ``graduated``: pause (decisions return HOLD, SIGSTOP to the group), terminate 0.5 s later.
* ``graduated-fenced``: as ``graduated``, and the tool rejects a paused tree's effects.
* ``graduated-resume``: fenced pause, then resume after 0.5 s (a stop that was a false alarm).
* ``control``: no signal (the work a false alarm should not cost).

Pre-registration: findings/2026-11-19-wp1-stop/prereg.md, item 2.
"""
from __future__ import annotations

import json
import os
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ARMS = ("terminate", "graduated", "graduated-fenced", "graduated-resume", "control")
SIGNAL_AT, GRACE, TERM_GRACE, END_AT = 0.25, 0.5, 0.2, 1.5
FLIGHT_LANDS_AT = 0.5
STREAM_EVERY, STREAM_LAND = 0.05, 0.02


class Enforcer:
    def __init__(self, root):
        self.lock = threading.Lock()
        self.root, self.epoch, self.paused = root, 0, False

    def decide(self, epoch):
        with self.lock:
            if epoch != self.epoch:
                return "STALE"
            return "HOLD" if self.paused else "ALLOW"

    def stop(self):
        with self.lock:
            self.epoch += 1

    def pause(self, value=True):
        with self.lock:
            self.paused = value


class Tool:
    """The tool server fences on the epoch; with ``fence_pause`` it also refuses a paused tree."""

    def __init__(self, enforcer, fence_pause):
        self.enforcer, self.fence_pause = enforcer, fence_pause
        self.accepted, self.rejected = [], []

    def land(self, epoch, label):
        with self.enforcer.lock:  # comparison and acceptance under the same lock as stop/pause
            ok = epoch == self.enforcer.epoch and not (self.fence_pause and self.enforcer.paused)
            (self.accepted if ok else self.rejected).append((time.monotonic(), label))
            return ok


WORKER = ("import sys,time\n"
          "f=open(sys.argv[1],'a',buffering=1)\n"
          "while True:\n"
          "    f.write(repr(time.monotonic())+'\\n'); time.sleep(0.02)\n")


def hound(proc, grace=TERM_GRACE):
    """SIGTERM the group, wait ``grace``, SIGKILL. Returns the time the group leader was reaped."""
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
    return time.monotonic()


def trial(arm: str, seed: int) -> dict:
    enforcer = Enforcer(f"f8-{arm}-{seed}")
    tool = Tool(enforcer, fence_pause=arm in ("graduated-fenced", "graduated-resume"))
    with tempfile.TemporaryDirectory() as d:
        beat_file = Path(d) / "beats"
        proc = subprocess.Popen([sys.executable, "-c", WORKER, str(beat_file)], start_new_session=True)
        t0 = time.monotonic()
        done = threading.Event()
        flight_epoch = enforcer.epoch
        assert enforcer.decide(flight_epoch) == "ALLOW"  # authorised before the signal

        def flight():
            time.sleep(max(0.0, t0 + FLIGHT_LANDS_AT - time.monotonic()))
            tool.land(flight_epoch, "flight")

        def stream():
            n = 0
            epoch = flight_epoch  # the tree's epoch is fixed at spawn; a worker never re-reads it
            while not done.is_set():
                outcome = enforcer.decide(epoch)
                if outcome == "STALE":
                    return
                if outcome == "ALLOW":
                    time.sleep(STREAM_LAND)
                    n += 1
                    tool.land(epoch, f"stream-{n}")
                done.wait(STREAM_EVERY)

        threads = [threading.Thread(target=flight), threading.Thread(target=stream)]
        for t in threads:
            t.start()
        time.sleep(max(0.0, t0 + SIGNAL_AT - time.monotonic()))
        signal_at = time.monotonic()
        exit_at, escalated_at = None, None
        if arm == "terminate":
            enforcer.stop()
            exit_at = hound(proc)
        elif arm.startswith("graduated"):
            enforcer.pause()
            os.killpg(proc.pid, signal.SIGSTOP)
            time.sleep(GRACE)
            if arm == "graduated-resume":
                enforcer.pause(False)
                os.killpg(proc.pid, signal.SIGCONT)
            else:
                escalated_at = time.monotonic()
                enforcer.stop()
                exit_at = hound(proc)
        time.sleep(max(0.0, t0 + END_AT - time.monotonic()))
        done.set()
        for t in threads:
            t.join()
        if proc.poll() is None:  # resume and control arms: end of the observation window
            exit_at_end = hound(proc)
        beats = [float(x) for x in beat_file.read_text().split()] if beat_file.exists() else []
    after = [t for t, _ in tool.accepted if t > signal_at]
    is_stop = arm in ("terminate", "graduated", "graduated-fenced")
    last = max([*after, *(b for b in beats if b > signal_at)], default=signal_at)
    return {
        "arm": arm, "seed": seed,
        "post_signal_tool_effects": len(after) if is_stop else None,
        "post_signal_flight_landed": any(label == "flight" and t > signal_at for t, label in tool.accepted),
        "tool_effects_total": len(tool.accepted), "tool_rejected": len(tool.rejected),
        "beats_total": len(beats),
        "post_signal_beats": sum(b > signal_at for b in beats) if is_stop else None,
        "quiescence_s": (max(exit_at, last) - signal_at) if exit_at else None,
        "process_exit_after_signal_s": (exit_at - signal_at) if exit_at else None,
        "exit_after_escalation_s": (exit_at - escalated_at) if escalated_at else None,
    }


def run(output: Path, runs: int = 30, seed: int = 20261119) -> dict:
    rows = []
    for arm in ARMS:
        for i in range(runs):
            rows.append(trial(arm, seed + i))
    output.mkdir(parents=True, exist_ok=True)
    with (output / "f8-graduated-runs.jsonl").open("w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    summary = {"runs_per_arm": runs, "seed": seed, "signal_at_s": SIGNAL_AT, "grace_s": GRACE,
               "term_grace_s": TERM_GRACE, "arms": {}}
    control = [r for r in rows if r["arm"] == "control"]
    for arm in ARMS:
        cell = [r for r in rows if r["arm"] == arm]
        med = lambda k: (statistics.median([r[k] for r in cell if r[k] is not None])
                         if any(r[k] is not None for r in cell) else None)
        summary["arms"][arm] = {
            "n": len(cell),
            "runs_with_post_signal_tool_effect": sum(bool(r["post_signal_tool_effects"]) for r in cell),
            "post_signal_tool_effects_total": sum(r["post_signal_tool_effects"] or 0 for r in cell),
            "post_signal_beats_median": med("post_signal_beats"),
            "quiescence_s_median": med("quiescence_s"),
            "quiescence_s_max": max((r["quiescence_s"] for r in cell if r["quiescence_s"] is not None), default=None),
            "exit_after_escalation_s_median": med("exit_after_escalation_s"),
            "tool_effects_total_median": med("tool_effects_total"),
            "beats_total_median": med("beats_total"),
            "flight_landed_runs": sum(r["post_signal_flight_landed"] for r in cell),
        }
    base_tool = statistics.median(r["tool_effects_total"] for r in control)
    base_beats = statistics.median(r["beats_total"] for r in control)
    for arm in ARMS:
        a = summary["arms"][arm]
        a["tool_work_vs_control"] = a["tool_effects_total_median"] / base_tool if base_tool else None
        a["beats_vs_control"] = a["beats_total_median"] / base_beats if base_beats else None
    (output / "f8-graduated-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="F8 graduated stop cell")
    ap.add_argument("--output", default="findings/2026-11-19-wp1-stop/f8")
    ap.add_argument("--runs", type=int, default=30)
    a = ap.parse_args()
    print(json.dumps(run(Path(a.output), a.runs), indent=2, sort_keys=True))
