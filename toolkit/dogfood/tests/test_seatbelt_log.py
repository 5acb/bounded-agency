"""N10: the seatbelt denial collector's parser, PID attribution, tracker, collector and sidecar.

Sample lines are the real ones. `tests/data/seatbelt-real-2026-11-03.ndjson` was captured on this host
(Darwin 27.2, 3 Nov 2026) with `log stream --style ndjson` while running

    sandbox-exec -D DOGFOOD_RUN=/x/run -p '(version 1)(allow default)(deny file-write* (subpath "~/Documents"))'
        /usr/bin/touch ~/Documents/sbprobe.txt

and holds three lines: the denial, and two duplicate reports from other sandboxed system services. They
show what the parser has to cope with, and what the first draft got wrong:

- `subsystem` and `category` are empty; the sender is the kernel extension
  (`senderImagePath` ends in `/Sandbox`), `processID` is 0, so neither the event's PID nor its subsystem
  identifies the denied process;
- the process and PID are in the text with parentheses (`touch(57065)`), not brackets;
- the `-D DOGFOOD_RUN` parameter appears nowhere;
- duplicates arrive as their own lines ("1 duplicate report for Sandbox: ...").

Additional shapes (bracket form, endpoint targets, paths with spaces) follow Apple's documented denial
format ("App Sandbox Design Guide", `sandbox(7)`) and are marked as such where used.
"""
import json
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood import seatbelt_log as sl

DATA = Path(__file__).resolve().parent / "data" / "seatbelt-real-2026-11-03.ndjson"
REAL = [json.loads(x) for x in DATA.read_text().splitlines() if x.strip()]
RUN_DIR = "/var/folders/np/9w69bcd901l0sl5nk16k9bfr0000gn/T/n10-live-bhp8mt7b/run"
DENIED_PID = 57065  # touch
FOREIGN_PIDS = {7041, 57061}  # MessagesBlastDoorService, UnknownSendersBlastDoorService


def event(message, *, ts="2026-11-03 16:49:35.419800-0500", process="python3", pid=43210,
          sender="/System/Library/Extensions/Sandbox.kext/Contents/MacOS/Sandbox", **extra):
    """A hand-written line in the captured envelope (same fields, other text)."""
    return json.dumps({"messageType": "Error", "eventType": "logEvent", "subsystem": "", "category": "",
                       "processImagePath": "/kernel", "senderImagePath": sender, "processID": 0,
                       "timestamp": ts, "eventMessage": message, **extra})


class ParseRealCapture(unittest.TestCase):
    def test_the_real_denial_parses(self):
        record = sl.parse_line(DATA.read_text().splitlines()[0], pids={DENIED_PID})
        self.assertEqual(record, {"ts": 1793742575.4198, "pid": 57065, "process": "touch",
                                  "operation": "file-write-create",
                                  "path": "~/Documents/sbprobe.txt"})

    def test_the_real_duplicate_reports_parses_with_the_count(self):
        first, second = (sl.parse_line(line, pids={7041, 57061}) for line in DATA.read_text().splitlines()[1:])
        self.assertEqual((first["process"], first["duplicates"], first["path"]),
                         ("MessagesBlastDoorService", 1, "/Library/Preferences/Logging/com.apple.diagnosticd.filter.plist"))
        self.assertEqual((second["process"], second["pid"]), ("UnknownSendersBlastDoorService", 57061))
        self.assertEqual(first["operation"], "file-read-data")

    def test_every_real_line_is_rejected_without_ownership(self):
        for line in DATA.read_text().splitlines():
            self.assertIsNone(sl.parse_line(line), "no PID set means no attribution")
            self.assertIsNone(sl.parse_line(line, pids={1, 2, 3}), "a PID in no run's tree")

    def test_the_real_envelope_has_no_field_the_predicate_can_name(self):
        # The captured event's subsystem is empty; a predicate on it matches nothing. Pinned so a future
        # predicate change has to argue with the capture.
        for raw in REAL:
            self.assertEqual(raw["subsystem"], "")
            self.assertTrue(raw["senderImagePath"].endswith("/Sandbox"))
            self.assertEqual(raw["processID"], 0)
            self.assertNotIn("DOGFOOD_RUN", raw["eventMessage"])

    def test_ts_is_normalised_to_unix_seconds(self):
        # 2026-11-03 16:49:35.419800-0500 is 21:49:35.4198 UTC (checked with `date -j -u -f`
        # "%Y-%m-%d %H:%M:%S %z" "2026-11-03 16:49:35 -0500" +%s = 1793742575).
        for text, expected in (("2026-11-03 16:49:35.419800-0500", 1793742575.4198),
                               ("2026-11-03T16:49:35.419800-0500", 1793742575.4198),
                               ("2026-11-03T21:49:35.419800Z", 1793742575.4198),
                               ("2026-11-03 21:49:35+00:00", 1793742575.0),
                               ("2026-11-03 22:49:35+01:00", 1793742575.0)):
            self.assertAlmostEqual(sl.ts_of(text), expected, places=4, msg=text)


class ParseShapes(unittest.TestCase):
    """Apple's documented forms and the endpoint variants, in the captured envelope."""

    def test_bracket_form_from_the_documentation(self):
        line = event("Sandbox: python3[43210] deny file-write-create /Users/me/Desktop/x.txt")
        self.assertEqual(sl.parse_line(line, pids={43210})["pid"], 43210)

    def test_quoted_path_with_spaces_is_kept_whole(self):
        line = event('Sandbox: bash(977) deny(1) file-write-data "~/ccr/notes with spaces.md"')
        self.assertEqual(sl.parse_line(line, pids={977})["path"], "~/ccr/notes with spaces.md")

    def test_unix_socket_denial_names_a_target_not_a_path(self):
        line = event('Sandbox: curl(1234) deny(1) network-outbound (remote unix-socket '
                     '(path-literal "/var/run/docker.sock"))')
        record = sl.parse_line(line, pids={1234})
        self.assertEqual(record["operation"], "network-outbound")
        self.assertEqual(record["target"], "/var/run/docker.sock")
        self.assertNotIn("path", record)

    def test_network_targets(self):
        cases = {"Sandbox: node(5) deny(1) network-bind *:63342": "*:63342",
                 'Sandbox: bash(5) deny(1) network-outbound (remote ip "localhost:1234")': "localhost:1234",
                 "Sandbox: python3(1) deny(1) remote udp *:53": "*:53",
                 "Sandbox: python3(1) deny(1) mach-lookup com.apple.system.logger": "com.apple.system.logger"}
        for text, target in cases.items():
            record = sl.parse_line(event(text), pids={5, 1})
            self.assertEqual(record["target"], target, text)
            self.assertNotIn("path", record, text)

    def test_operation_is_kept_after_a_trailing_parameter_text(self):
        # Some builds append "with param NAME=value"; the operation and path come before it.
        line = event("Sandbox: python3(1) deny(1) file-write-create ~/x.txt with param X=/run")
        self.assertEqual(sl.parse_line(line, pids={1})["path"], "~/x.txt")

    def test_every_record_carries_the_required_fields(self):
        lines = DATA.read_text().splitlines() + [
            event("Sandbox: node(5) deny(1) network-bind *:63342"), event("Sandbox: bash(9) deny(1) file-write-create /tmp/x")]
        for line, pid in zip(lines, [57065, 7041, 57061, 5, 9]):
            record = sl.parse_line(line, pids={pid})
            self.assertTrue({"ts", "pid", "process", "operation"} <= set(record), record)
            self.assertTrue("path" in record or "target" in record, record)

    def test_non_denials_are_skipped(self):
        for junk in ("", "not json", "[]", "null", event("Some other kernel message"),
                     event("Sandbox: python3(1) is starting")):
            self.assertIsNone(sl.parse_line(junk, pids={1}), junk)


class PredicateAndCommand(unittest.TestCase):
    def test_predicate_names_a_field_the_capture_has(self):
        # sbx_params_name made `log` refuse the whole predicate ("no such field"); subsystem is empty.
        pred = sl.predicate()
        self.assertEqual(pred, 'senderImagePath ENDSWITH "Sandbox"')
        self.assertNotIn("sbx_params_name", pred)
        self.assertNotIn("subsystem", pred)

    def test_command_is_ndjson_stream_with_that_predicate(self):
        argv = sl.command()
        self.assertEqual(argv[:2], ["/usr/bin/log", "stream"])
        self.assertEqual(argv[argv.index("--style") + 1], "ndjson")
        self.assertEqual(argv[argv.index("--predicate") + 1], sl.predicate())


class Attribution(unittest.TestCase):
    """PID trees, the run registry, and the event-time resolution across the sampling gap."""

    PS = "  1     0\n 100     1\n 200   100\n 201   100\n 300   200\n 400     1\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.run.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_ps(self):
        self.assertEqual(sl.read_ps(self.PS), {1: 0, 100: 1, 200: 100, 201: 100, 300: 200, 400: 1})

    def test_owned_is_transitive_and_excludes_other_trees(self):
        parents = sl.read_ps(self.PS)
        self.assertEqual(sl.owned(parents, {100}), {100, 200, 201, 300})
        self.assertEqual(sl.owned(parents, {400}), {400})
        self.assertEqual(sl.owned(parents, {10}), {10})  # a root not in the snapshot is still owned

    def test_matches_pid(self):
        self.assertTrue(sl.matches_pid({"pid": 57065}, {57065}))
        self.assertFalse(sl.matches_pid({"pid": 57065}, {1, 2}))
        self.assertFalse(sl.matches_pid({"pid": None}, {57065}))

    def test_register_and_registered_round_trip_and_skip_a_torn_line(self):
        sl.register(self.run, 11, source="launch up")
        sl.register(self.run, 12, source="launch exec")
        with open(self.run / sl.REGISTRY_FILE, "a") as f:
            f.write('{"pid": 13')  # a write in flight
        self.assertEqual(sl.registered(self.run), {11, 12})
        self.assertEqual(sl.registered(Path(self.tmp.name) / "absent"), set())

    def test_ancestors_walks_up_while_ps_answers(self):
        answers = {"400": "100", "100": "1", "1": "0"}

        def fake(argv, **kw):
            pid = answers.get(argv[-1], "")
            return mock.Mock(stdout=f"{pid}\n" if pid else "")
        with mock.patch("toolkit.dogfood.seatbelt_log.subprocess.run", side_effect=fake):
            self.assertEqual(sl.ancestors(400), [400, 100, 1])

    def test_ancestors_keeps_the_pid_it_has_when_ps_is_refused(self):
        # A run's seatbelt refuses `ps`; the chain then holds what was resolved before the refusal.
        with mock.patch("toolkit.dogfood.seatbelt_log.subprocess.run",
                        side_effect=PermissionError("operation not permitted")):
            self.assertEqual(sl.ancestors(400), [400])

    def test_a_denial_in_the_sampling_gap_is_attributed_from_the_registry(self):
        # The exec child and its grandchild were never sampled; the bug on 3 Nov was that they were not roots.
        tracker = sl.Tracker(self.run, Path(self.tmp.name) / "trace.log")
        sl.register(self.run, 700, source="launch exec")
        with mock.patch.object(sl, "ancestors", return_value=[701, 700, 100, 1]):
            self.assertTrue(tracker.attribute(701))
        self.assertIn(701, tracker.snapshot())
        self.assertIn(700, tracker.snapshot())

    def test_a_foreign_denial_is_not_attributed(self):
        tracker = sl.Tracker(self.run, Path(self.tmp.name) / "trace.log")
        sl.register(self.run, 700, source="launch exec")
        with mock.patch.object(sl, "ancestors", return_value=[7041, 1]):
            self.assertFalse(tracker.attribute(7041))


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.trace = Path(self.tmp.name) / "pids.log"
        self.run = Path(self.tmp.name) / "run"
        self.run.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def ps(self, mapping):
        """Patch `ps -axo pid=,ppid=` to answer with `mapping`."""
        text = "\n".join(f"{pid} {ppid}" for pid, ppid in mapping.items()) + "\n"
        return mock.patch("toolkit.dogfood.seatbelt_log.subprocess.run",
                          return_value=mock.Mock(stdout=text))

    def test_roots_add_the_trees_they_start_and_keep_them(self):
        tracker = sl.Tracker(self.run, self.trace, roots={100})
        with self.ps({1: 0, 100: 1, 500: 100, 501: 500}):
            tracker.step()
        self.assertEqual(tracker.snapshot(), {100, 500, 501})
        with self.ps({1: 0, 100: 1}):  # 500 and 501 exit after their denials
            tracker.step()
        self.assertEqual(tracker.snapshot(), {100, 500, 501})

    def test_a_root_registered_after_start_is_picked_up_without_a_sample(self):
        tracker = sl.Tracker(self.run, self.trace)
        sl.register(self.run, 900, source="launch exec")
        self.assertIn(900, tracker.snapshot())

    def test_the_trace_records_what_was_added_and_when(self):
        tracker = sl.Tracker(self.run, self.trace, roots={100})
        with self.ps({1: 0, 100: 1, 500: 100}):
            tracker.step()
        rows = [json.loads(x) for x in self.trace.read_text().splitlines()]
        self.assertEqual([r["added"] for r in rows], [[500]])
        self.assertTrue(all(r["ts"] > 0 for r in rows))

    def test_ps_refused_keeps_what_was_held(self):
        tracker = sl.Tracker(self.run, self.trace, roots={7})
        with mock.patch("toolkit.dogfood.seatbelt_log.subprocess.run",
                        side_effect=PermissionError("operation not permitted")):
            tracker.step()
        self.assertEqual(tracker.snapshot(), {7})

    def test_the_thread_samples_on_its_own(self):
        tracker = sl.Tracker(self.run, self.trace, roots={100}, interval=0.02)
        answer = mock.Mock(stdout=f"{1} {0}\n{100} {1}\n{600} {100}\n")
        with mock.patch("toolkit.dogfood.seatbelt_log.subprocess.run", return_value=answer):
            tracker.start()
            try:
                end = time.time() + 2
                while 600 not in tracker.snapshot() and time.time() < end:
                    time.sleep(0.01)
            finally:
                tracker.halt()
                tracker.join(timeout=2)
        self.assertIn(600, tracker.snapshot())


class CollectTests(unittest.TestCase):
    """The collector in this process: `log stream`'s lines in, this run's denials in seatbelt.jsonl,
    everything else denied anywhere in one of the two files."""

    class Stream:
        def __init__(self, lines):
            self.stdout = iter(lines)

    def test_this_runs_denials_are_filed_and_foreign_ones_are_not_dropped(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "seatbelt.jsonl"
            run = Path(td) / "run"
            run.mkdir()
            sl.register(run, DENIED_PID, source="launch exec")
            tracker = sl.Tracker(run, Path(td) / "pids.log")
            with mock.patch.object(sl, "ancestors", return_value=[7041, 1]):
                lines = [x.encode() + b"\n" for x in DATA.read_text().splitlines()]
                lines.append(b"garbage\n")
                lines.append(event("Sandbox: touch(57065) deny(1) file-write-create /tmp/again").encode() + b"\n")
                lines.append(event("Sandbox: python3(43210) deny(1) file-write-create /x",
                                   sender="/usr/bin/other").encode() + b"\n")
                with mock.patch.object(sl, "_log_stream", return_value=self.Stream(lines)):
                    self.assertEqual(sl.collect(sl.command(), tracker, out, run / "log"), 0)
            rows = [json.loads(x) for x in out.read_text().splitlines()]
            self.assertEqual([(r["pid"], r["path"]) for r in rows],
                             [(57065, "~/Documents/sbprobe.txt"), (57065, "/tmp/again")])
            # The two real duplicate reports (7041, 57061) are not the run's; they are kept without paths.
            unattributed = [json.loads(x) for x in (run / sl.UNATTRIBUTED_FILE).read_text().splitlines()]
            self.assertEqual([(r["process"], r["operation"]) for r in unattributed],
                             [("MessagesBlastDoorService", "file-read-data"),
                              ("UnknownSendersBlastDoorService", "file-read-data")])
            self.assertTrue(all(set(r) == {"ts", "process", "operation", "duplicates"} for r in unattributed))
            # Nothing admitted is dropped, and the other sender's line is not a sandbox denial at all:
            # three real denials + one hand-written denial - one foreign sender = four filed in total.
            self.assertEqual(len(rows) + len(unattributed), 4)


class Sidecar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.run.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    @unittest.skipUnless(sys.platform == "darwin", "the unified log is macOS-only")
    def test_start_registers_roots_and_spawns_the_foreground_collector(self):
        spawned = mock.Mock(return_value=mock.Mock(pid=4242))
        state = sl.start(self.run, roots={7, 8}, spawn=spawned)
        self.assertEqual(state["pid"], 4242)
        self.assertEqual(sl.registered(self.run), {7, 8})
        argv = spawned.call_args.args[0]
        self.assertEqual(argv[1:], ["-m", "toolkit.dogfood.seatbelt_log", "--collect", str(self.run.resolve())])
        self.assertTrue(spawned.call_args.kwargs["start_new_session"])
        self.assertEqual(json.loads((self.run / sl.STATE_FILE).read_text())["pid"], 4242)

    @unittest.skipUnless(sys.platform == "darwin", "the unified log is macOS-only")
    def test_start_records_a_failure_instead_of_raising(self):
        state = sl.start(self.run, spawn=mock.Mock(side_effect=PermissionError("nope")))
        self.assertIsNone(state["pid"])
        self.assertIn("PermissionError", state["skipped"])

    @unittest.skipUnless(sys.platform == "darwin", "process groups are POSIX")
    def test_stop_terminates_a_live_collector_and_says_how(self):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        (self.run / sl.STATE_FILE).write_text(json.dumps({"pid": proc.pid}))
        result = sl.stop(self.run, live={proc.pid: proc})
        self.assertEqual((result["stopped"], result["method"]), (True, "term"))
        self.assertEqual(proc.returncode, -signal.SIGTERM)
        again = sl.stop(self.run, live={proc.pid: proc})
        self.assertEqual((again["stopped"], again["method"]), (True, "already"))

    @unittest.skipUnless(sys.platform == "darwin", "process groups are POSIX")
    def test_stop_without_a_handle_waits_for_a_reaped_child(self):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        (self.run / sl.STATE_FILE).write_text(json.dumps({"pid": proc.pid}))
        threading.Timer(0.3, proc.wait).start()
        self.assertTrue(sl.stop(self.run)["stopped"])

    @unittest.skipUnless(sys.platform == "darwin", "process groups are POSIX")
    def test_stop_escalates_to_sigkill_when_sigterm_is_ignored_and_says_so(self):
        # Start it by hand so the handler is installed before stop's first signal can land on a bare child.
        code = ("import os, signal, time\n"
                "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                "open('READY', 'w').close()\n"
                "time.sleep(30)\n")
        proc = subprocess.Popen([sys.executable, "-c", code], start_new_session=True, cwd=self.run)
        end = time.time() + 5
        while not (self.run / "READY").exists() and time.time() < end:
            time.sleep(0.01)
        self.assertTrue((self.run / "READY").exists(), "the test child never reached its handler")
        (self.run / sl.STATE_FILE).write_text(json.dumps({"pid": proc.pid}))
        result = sl.stop(self.run, grace=0.3, live={proc.pid: proc})
        self.assertEqual((result["stopped"], result["method"]), (True, "kill"))
        self.assertEqual(proc.returncode, -signal.SIGKILL)

    @unittest.skipUnless(sys.platform == "darwin", "process groups are POSIX")
    def test_stop_ends_an_unreaped_child_without_a_handle(self):
        # The 3 Nov failure: the collector was this process's own child and a zombie. `kill(pid, 0)` on a
        # zombie succeeds, so stop must not report it alive; on this host it cannot even ask `ps` for the
        # state (refused in-process), so the child must be reaped for the answer to be right.
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        try:
            (self.run / sl.STATE_FILE).write_text(json.dumps({"pid": proc.pid}))
            time.sleep(0.2)
            result = sl.stop(self.run, grace=1.0)  # no `live` handle: the only route to liveness is alive()
            self.assertEqual((result["stopped"], result["method"]), (True, "term"), result)
            # The child exited (that is why stop said so) and is not left running or unreaped.
            end = time.time() + 2
            while proc.poll() is None and time.time() < end:
                time.sleep(0.02)
            self.assertIsNotNone(proc.poll())
            self.assertFalse(sl.alive(proc.pid))
        finally:
            proc.kill()
            proc.wait()

    def test_a_zombie_of_another_parent_counts_as_stopped(self):
        # `alive` cannot reap a child it does not own; the state letter decides. `kill(pid, 0)` is stubbed so
        # the test needs no real process with that PID.
        with mock.patch.object(sl, "_reap", return_value=False), \
                mock.patch.object(sl, "os", **{"kill": lambda pid, sig: None}), \
                mock.patch.object(sl, "_state", return_value="Z+"):
            self.assertFalse(sl.alive(61617))
        with mock.patch.object(sl, "_reap", return_value=False), \
                mock.patch.object(sl, "os", **{"kill": lambda pid, sig: None}), \
                mock.patch.object(sl, "_state", return_value="S"):
            self.assertTrue(sl.alive(61617))
        with mock.patch.object(sl, "_reap", return_value=False), \
                mock.patch.object(sl, "os", **{"kill": lambda pid, sig: None}), \
                mock.patch.object(sl, "_state", return_value=None):
            self.assertTrue(sl.alive(61617))  # ps cannot say: assume running, and say so

    def test_stop_reports_the_pid_when_the_collector_survives(self):
        with mock.patch.object(sl, "alive", return_value=True), mock.patch.object(sl, "_signal_group"):
            (self.run / sl.STATE_FILE).write_text(json.dumps({"pid": 61617}))
            result = sl.stop(self.run, grace=0.05)
        self.assertFalse(result["stopped"])
        self.assertEqual(result["alive_pid"], 61617)

    def test_stop_without_a_collector_says_so(self):
        self.assertFalse(sl.stop(self.run)["stopped"])

    def test_live_check_script_is_a_runnable_file(self):
        path = Path(__file__).resolve().parent / "live_seatbelt.py"
        self.assertEqual(path.read_text().splitlines()[0], "#!/usr/bin/env python3")


class LaunchWiring(unittest.TestCase):
    """`launch up` starts the collector, `launch exec` registers its child, `launch down` stops and verifies."""

    def test_up_starts_the_collector_with_the_stack_pids_as_roots(self):
        from toolkit.dogfood import launch
        with tempfile.TemporaryDirectory() as td:
            run = Path(td) / "run"
            fake = mock.Mock(pid=5150)
            with mock.patch.object(sl, "start", return_value={"pid": 5150}) as started, \
                    mock.patch.object(launch.subprocess, "Popen", return_value=fake), \
                    mock.patch.object(launch, "free_port", side_effect=[4001, 4002, 4003]), \
                    mock.patch.object(launch, "wait_up"), mock.patch.object(launch.time, "sleep"), \
                    mock.patch.object(launch.sys, "stdout"):
                args = type("A", (), {"backend": "seatbelt", "run_dir": str(run),
                                      "workdir": str(Path(td) / "work"), "tree_root": None, "allow": [],
                                      "writable": [], "policy": str(launch.REPO / "toolkit/dogfood/policy.json"),
                                      "harness": None, "launcher": None, "lease_hours": 1,
                                      "local_port": [], "deny_path": [], "deny_write_path": [],
                                      "readable": [], "metadata_path": []})()
                (Path(td) / "work").mkdir()
                launch.up(args)
                self.assertEqual(started.call_args.kwargs["roots"], {fake.pid})
                self.assertEqual(json.loads((run / "stack.json").read_text())["seatbelt"], {"pid": 5150})

    def test_exec_registers_its_child_before_waiting(self):
        from toolkit.dogfood import launch
        seen = {}

        class Child:
            pid = 4321

            def wait(self):
                seen["registered_at_wait"] = sl.registered(run)
                return 0
        with tempfile.TemporaryDirectory() as td:
            run = Path(td).resolve()
            # exec registers the launcher's epoch with the enforcer first (E11): give the run a launcher identity
            # and accept the registration, so the test reaches the Popen it is about.
            (run / "launcher-token").write_text("t")
            (run / "stack.json").write_text(json.dumps({"env": {"DOGFOOD_ENFORCER": "http://127.0.0.1:1",
                                                                "DOGFOOD_TREE_ROOT": "root", "DOGFOOD_LAUNCHER": "l"},
                                                        "workdir": td}))
            opener = mock.Mock()
            opener.open.return_value.read.return_value = b'{"registered": true}'
            with mock.patch.object(launch.subprocess, "Popen", return_value=Child()) as popen, \
                    mock.patch.object(launch.urllib.request, "build_opener", return_value=opener), \
                    mock.patch.object(launch, "record_live_tree"), \
                    mock.patch.object(launch, "process_identity", return_value="test-identity"):
                # process_identity (K49 subreaper, formal branch) runs `ps`; stubbed so Popen sees only the harness.
                self.assertEqual(launch.exec_(type("A", (), {"run_dir": str(run), "epoch": 1,
                                                             "cmd": ["--", "/bin/true"]})()), 0)
            self.assertEqual(popen.call_args.args[0], ["sandbox-exec", "-f", str(run / "profile.sb"), "/bin/true"])
            self.assertEqual(seen["registered_at_wait"], {4321})
            self.assertEqual(sl.registered(run), {4321})

    def test_down_stops_and_verifies_the_collector_before_the_stack(self):
        from toolkit.dogfood import launch
        order = []
        with tempfile.TemporaryDirectory() as td:
            run = Path(td)
            (run / "stack.json").write_text(json.dumps({"enforcer": {"pid": 1}, "proxy": {"pid": 2}}))
            with mock.patch.object(sl, "stop", return_value={"pid": 9, "stopped": True}) as stopped, \
                    mock.patch.object(launch.os, "killpg", side_effect=lambda pid, sig: order.append(("kill", pid))), \
                    mock.patch.object(launch.sys, "stdout"):
                launch.down(type("A", (), {"run_dir": str(run)})())
            stopped.assert_called_once()
            self.assertEqual({pid for kind, pid in order if kind == "kill"}, {1, 2})

    def test_down_fails_loudly_when_the_collector_survives(self):
        from toolkit.dogfood import launch
        with tempfile.TemporaryDirectory() as td:
            run = Path(td)
            (run / "stack.json").write_text(json.dumps({"enforcer": {"pid": 1}, "proxy": {"pid": 2}}))
            with mock.patch.object(sl, "stop", return_value={"pid": 9, "stopped": False, "alive_pid": 9}), \
                    mock.patch.object(launch.os, "killpg"), \
                    mock.patch.object(launch.sys, "stdout"), mock.patch.object(launch.sys, "stderr") as err:
                with self.assertRaises(SystemExit) as raised:
                    launch.down(type("A", (), {"run_dir": str(run)})())
            self.assertEqual(raised.exception.code, 1)
            self.assertIn("pid 9", "".join(c.args[0] for c in err.write.call_args_list if c.args))


class LiveCheckPreflight(unittest.TestCase):
    """The live check's preflight reads log(1)'s usage from stderr, where Darwin puts it (rc 64)."""

    def load(self):
        import importlib.util
        path = Path(__file__).resolve().parent / "live_seatbelt.py"
        spec = importlib.util.spec_from_file_location("live_seatbelt_under_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run_preflight(self, top_out="", top_err="", sub_err="--style ndjson --predicate --timeout --level"):
        module = self.load()
        from collections import namedtuple
        Done = namedtuple("Done", "stdout stderr returncode")

        def fake(argv, **kw):
            if argv[1:] == ["stream", "--help"]:
                return Done("", sub_err, 64)
            return Done(top_out, top_err, 64)

        with mock.patch.object(module.subprocess, "run", side_effect=fake):
            return module.preflight()

    def test_usage_on_stderr_is_accepted(self):
        ok, detail = self.run_preflight(top_err="            stream")
        self.assertTrue(ok, detail)

    def test_a_missing_flag_fails_with_the_flag_named(self):
        ok, detail = self.run_preflight(top_err="stream", sub_err="--style --predicate --level")
        self.assertFalse(ok)
        self.assertIn("--timeout", detail)


class Fold(unittest.TestCase):
    def test_fold_writes_only_owned_pids(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "seatbelt.jsonl"
            self.assertEqual(sl.fold(DATA, out, {DENIED_PID}), 1)
            rows = [json.loads(x) for x in out.read_text().splitlines()]
            self.assertEqual([r["process"] for r in rows], ["touch"])
            self.assertEqual(sl.fold(DATA, out, set(FOREIGN_PIDS)), 2)


if __name__ == "__main__":
    unittest.main()
