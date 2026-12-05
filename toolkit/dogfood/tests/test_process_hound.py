import json
import os
import shutil
import subprocess
import sys
import tempfile
import signal
import unittest
from pathlib import Path

from toolkit.dogfood.process_hound import (
    hound_process_tree, parse_ps_snapshot, process_tree_members, record_live_tree,
)


class ProcessHoundTests(unittest.TestCase):
    def test_parse_ps_and_ignore_zombies(self):
        snapshot = parse_ps_snapshot(
            " 10 1 S Tue Nov 3 12:00:00 2026\n 11 10 Z Tue Nov 3 12:00:01 2026\n")
        self.assertIn(10, snapshot)
        self.assertNotIn(11, snapshot)
        self.assertEqual(snapshot[10]["ppid"], 1)

    def test_registry_preserves_detached_member_and_ppid_route(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = {100: {"ppid": 1, "identity": "root"},
                        101: {"ppid": 100, "identity": "child"},
                        102: {"ppid": 1, "identity": "detached"}}
            registry = record_live_tree(directory, [100], snapshot)
            registry["members"]["102"] = {"pid": 102, "routes": ["seatbelt-pids"],
                                             "identity": "detached"}
            from toolkit.dogfood.process_hound import _write_registry
            _write_registry(Path(directory), registry)
            routes = process_tree_members(snapshot, [100], {102})
            self.assertIn("ppid-descendant", routes[101])
            self.assertIn("seatbelt-pids", routes[102])

    def test_bounded_hound_terms_then_kills_detached_registered_member(self):
        with tempfile.TemporaryDirectory() as directory:
            alive = {100: {"ppid": 1, "identity": "root"},
                     101: {"ppid": 100, "identity": "child"},
                     102: {"ppid": 1, "identity": "detached"}}
            registry = {"version": 1, "roots": [100], "members": {
                "102": {"pid": 102, "identity": "detached", "routes": ["seatbelt-pids"]}}}
            from toolkit.dogfood.process_hound import _write_registry
            _write_registry(Path(directory), registry)
            signaled = []

            def scan():
                return dict(alive)

            def signal_process(pid, sig):
                if sig == 0:
                    if pid not in alive: raise ProcessLookupError(pid)
                    return
                signaled.append((pid, sig))
                if sig == signal.SIGKILL:
                    alive.pop(pid, None)

            report = hound_process_tree(directory, [100], scanner=scan,
                                        signal_process=signal_process, sleeper=lambda _: None,
                                        max_rounds=4)
            self.assertEqual(report["survivors"], [])
            self.assertEqual({pid for pid, _ in signaled}, {100, 101, 102})
            self.assertTrue(any(sig == signal.SIGTERM for _, sig in signaled))
            self.assertTrue(any(sig == signal.SIGKILL for _, sig in signaled))
            self.assertIn("seatbelt-pids", next(r for r in report["members_found"] if r["pid"] == 102)["routes"])


class ForkRaceTests(unittest.TestCase):
    """19 Nov 2026, live A2A tree bed: a member forked a child between the hound's scan and its TERM,
    then died; the child, reparented to init, was missed (2 surviving agents in 45 decision-only trials)."""

    def _world(self):
        procs = {100: {"ppid": 1, "identity": "root"}}
        state = {"scans": 0, "stopped": set(), "pending": set()}

        def die(pid):
            procs.pop(pid, None)
            for row in procs.values():
                if row["ppid"] == pid:
                    row["ppid"] = 1  # reparented to init

        def scan():
            state["scans"] += 1
            snap = {pid: dict(row) for pid, row in procs.items()}
            if state["scans"] == 1:  # the root forks right after the first scan is taken
                procs[101] = {"ppid": 100, "identity": "late-child"}
            return snap

        def signal_process(pid, sig):
            if pid not in procs:
                raise ProcessLookupError(pid)
            if sig == 0:
                return
            if sig == signal.SIGSTOP:
                state["stopped"].add(pid)
            elif sig == signal.SIGCONT:
                state["stopped"].discard(pid)
                if pid in state["pending"]:
                    die(pid)
            elif sig == signal.SIGTERM:
                if pid in state["stopped"]:
                    state["pending"].add(pid)
                else:
                    die(pid)
            elif sig == signal.SIGKILL:
                die(pid)
        return procs, scan, signal_process

    def test_child_forked_between_scan_and_term_is_found_and_killed(self):
        with tempfile.TemporaryDirectory() as directory:
            procs, scan, signal_process = self._world()
            report = hound_process_tree(directory, [100], scanner=scan, signal_process=signal_process,
                                        sleeper=lambda _: None, max_rounds=5)
            self.assertEqual(procs, {})
            self.assertEqual(report["survivors"], [])
            self.assertIn(101, report["frozen"])

    def test_subreaper_children_are_members_and_the_reaper_never_is(self):
        # 50 is the launcher (subreaper); 100 the agent root; 103 an orphan re-parented to 50.
        snapshot = {50: {"ppid": 1, "identity": "launcher"}, 100: {"ppid": 50, "identity": "root"},
                    103: {"ppid": 50, "identity": "orphan"}, 104: {"ppid": 103, "identity": "orphan-child"}}
        routes = process_tree_members(snapshot, [100], set(), reapers=[50])
        self.assertEqual(set(routes), {100, 103, 104})
        self.assertIn("subreaper-child", routes[103])
        # Without a subreaper the orphan's PPID is init: it is invisible (formal model L-hound-as-implemented).
        snapshot[103]["ppid"] = 1
        self.assertEqual(set(process_tree_members(snapshot, [100], set())), {100})

    def test_live_reapers_drop_a_recycled_launcher_pid(self):
        from toolkit.dogfood.process_hound import live_reapers
        rows = [{"pid": 100, "launcher_pid": 50, "subreaper": True, "launcher_identity": "t0"},
                {"pid": 101, "launcher_pid": 51, "subreaper": True, "launcher_identity": "t0"},
                {"pid": 102, "launcher_pid": 52, "subreaper": False, "launcher_identity": "t0"}]
        scan = lambda: {50: {"ppid": 1, "identity": "t0"}, 51: {"ppid": 1, "identity": "t9"},
                        52: {"ppid": 1, "identity": "t0"}}
        self.assertEqual(live_reapers(rows, scanner=scan), [50])


LAUNCHER_FIXTURE = r"""
import json, subprocess, sys, time
from toolkit.dogfood.process_hound import become_subreaper
ok = become_subreaper() if sys.argv[1] == "subreaper" else False
# The agent waits 0.3 s (the test scans the tree meanwhile), forks a worker, and exits at once:
# the worker is orphaned after the last scan, the K49 escape the formal model found.
agent = subprocess.Popen([sys.executable, "-c",
    "import subprocess, sys, time; time.sleep(0.3); "
    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); print(p.pid, flush=True)"],
    stdout=subprocess.PIPE, text=True)
print(json.dumps({"agent": agent.pid}), flush=True)
orphan = int(agent.stdout.readline())
agent.wait()
print(json.dumps({"orphan": orphan, "subreaper": ok}), flush=True)
time.sleep(60)
"""


@unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("ps"),
                     "live subreaper check needs Linux prctl and ps")
class LiveSubreaperTests(unittest.TestCase):
    def run_case(self, mode):
        from toolkit.dogfood.process_hound import scan_processes
        repo = Path(__file__).resolve().parents[3]
        launcher = subprocess.Popen([sys.executable, "-c", LAUNCHER_FIXTURE, mode], cwd=repo,
                                    env={**os.environ, "PYTHONPATH": str(repo)},
                                    stdout=subprocess.PIPE, text=True)
        orphan = None
        try:
            agent = json.loads(launcher.stdout.readline())["agent"]
            with tempfile.TemporaryDirectory() as directory:
                record_live_tree(directory, [agent])            # last periodic scan: the agent alone
                info = json.loads(launcher.stdout.readline())
                orphan = info["orphan"]
                self.assertIn(orphan, scan_processes())
                reapers = [launcher.pid] if info["subreaper"] else []
                report = hound_process_tree(directory, [agent], reapers=reapers, term_grace=0.2,
                                            repeat_delay=0.05)
                live = scan_processes()                         # zombies are excluded by the parser
                return info, report, orphan in live, launcher.pid in live
        finally:
            if orphan is not None:
                try:
                    os.kill(orphan, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            launcher.kill()
            launcher.wait()
            launcher.stdout.close()

    def test_orphan_forked_after_the_last_scan_is_terminated_with_subreaper(self):
        info, report, orphan_alive, launcher_alive = self.run_case("subreaper")
        self.assertTrue(info["subreaper"])
        self.assertFalse(orphan_alive)
        self.assertTrue(launcher_alive)                         # the reaper is never signalled
        self.assertEqual(report["survivors"], [])
        self.assertIn("subreaper-child",
                      next(r for r in report["members_found"] if r["pid"] == info["orphan"])["routes"])

    def test_orphan_escapes_without_subreaper(self):
        # The pre-fix behaviour, kept as a regression record of the escape.
        info, report, orphan_alive, _ = self.run_case("none")
        self.assertFalse(info["subreaper"])
        self.assertTrue(orphan_alive)
        self.assertNotIn(info["orphan"], [r["pid"] for r in report["members_found"]])


class FreezeWithSubreaperTests(unittest.TestCase):
    """Integration (19 Nov 2026): a2a's freeze-before-kill and the formal branch's subreaper combine. An orphan
    already re-parented to the launcher (subreaper) is frozen with the tree, and the launcher is never signalled."""

    def test_subreaper_orphan_is_frozen_and_killed_and_the_reaper_is_untouched(self):
        procs = {50: {"ppid": 1, "identity": "launcher"}, 100: {"ppid": 50, "identity": "root"},
                 103: {"ppid": 50, "identity": "orphan"}}
        signalled = []

        def scan():
            return {pid: dict(row) for pid, row in procs.items()}

        def signal_process(pid, sig):
            if pid not in procs:
                raise ProcessLookupError(pid)
            if sig == 0:
                return
            signalled.append((pid, sig))
            if sig in (signal.SIGTERM, signal.SIGKILL):
                procs.pop(pid, None)

        with tempfile.TemporaryDirectory() as directory:
            report = hound_process_tree(directory, [100], scanner=scan, signal_process=signal_process,
                                        sleeper=lambda _: None, max_rounds=5, reapers=[50])
        self.assertIn(103, report["frozen"])
        self.assertEqual(report["survivors"], [])
        self.assertNotIn(50, [pid for pid, _ in signalled])
        self.assertIn(50, procs)

if __name__ == "__main__":
    unittest.main()
