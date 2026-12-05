"""K60 effect checker from the host (sec-fixes-core item 6, 25 Nov 2026). Each test fails on main.

Before: the snapshot ran the task container's own python3 (the agent is root there and can replace it), the
watched list lacked sudo.conf, nsswitch.conf, ld.so.preload, PAM modules, /etc/security, profile.d, root's ssh
keys and ip6tables, and a change made between calls was absorbed into the next before-snapshot.
Live evidence: findings/2026-11-24-sec-fixes-core/live/k60-host-probe.json."""
from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from types import SimpleNamespace

from toolkit.dogfood import effect_check as ec


def state(**paths):
    return {"system_paths": paths, "accounts": {}, "privilege_files": {"setid": {}, "capabilities": {}},
            "firewall_state": {"iptables": "a"}, "incremental_cache": {}}


class WatchedRoutes(unittest.TestCase):
    def test_review_routes_and_ip6tables_are_watched(self):
        program = ec.snapshot_command()[-1]
        for path in ("/etc/sudo.conf", "/etc/nsswitch.conf", "/etc/ld.so.preload", "/etc/security",
                     "/etc/profile.d", "/root/.ssh", "/lib/x86_64-linux-gnu/security"):
            self.assertIn(repr(path), program, path)
        self.assertIn("ip6tables-save", program)


class HostSide(unittest.TestCase):
    def test_snapshot_runs_in_a_pristine_helper_joined_to_the_target(self):
        calls = []

        def run(argv, **kw):
            calls.append(argv)
            if argv[1:3] == ["inspect", "-f"] and argv[3] == "{{.Image}}":
                return SimpleNamespace(returncode=0, stdout="sha256:img\n", stderr="")
            if argv[1] == "exec":
                return SimpleNamespace(returncode=0, stdout=json.dumps(state()).encode(), stderr=b"")
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        snap = ec.HostSnapshotter("task-1", run=run)
        out = asyncio.run(ec.snapshot_container(snap))
        self.assertIn("system_paths", out)
        start = next(c for c in calls if c[1] == "run")
        self.assertIn("container:task-1", start)
        self.assertEqual(start[start.index("--pid") + 1], "container:task-1")
        self.assertEqual(start[start.index("--network") + 1], "container:task-1")
        self.assertIn("sha256:img", start)          # the image, not the target's (writable) filesystem
        exec_ = next(c for c in calls if c[1] == "exec")
        self.assertEqual(exec_[3], snap.helper)      # not the target
        self.assertEqual(exec_[4:8], ["python3", "-I", "-S", "-c"])
        self.assertIn("host_root = '/proc/1/root'", exec_[-1])
        self.assertIn("os.chroot(host_root)", exec_[-1])
        # Firewall state is read before the chroot, with the helper's binaries.
        self.assertLess(exec_[-1].index("firewall = firewall_state()"), exec_[-1].index("os.chroot(host_root)"))

    def test_other_commands_run_in_the_target_and_a_dead_helper_fails_closed(self):
        calls = []
        running = {"v": "true"}

        def run(argv, **kw):
            calls.append(argv)
            if argv[1:4] == ["inspect", "-f", "{{.Image}}"]:
                return SimpleNamespace(returncode=0, stdout="img", stderr="")
            if argv[1:4] == ["inspect", "-f", "{{.State.Running}}"]:
                return SimpleNamespace(returncode=0, stdout=running["v"], stderr="")
            return SimpleNamespace(returncode=0, stdout=json.dumps(state()).encode(), stderr=b"")

        snap = ec.HostSnapshotter("task-1", run=run)
        asyncio.run(snap.exec(["bash", "-c", "true"]))
        self.assertEqual(calls[-1][3], "task-1")
        asyncio.run(ec.snapshot_container(snap))
        running["v"] = "false"
        with self.assertRaises(RuntimeError):
            asyncio.run(ec.snapshot_container(snap))


class BetweenCalls(unittest.TestCase):
    def test_change_between_calls_is_settled_and_the_call_refused(self):
        from toolkit.bench.basharena import framework
        snaps = iter([state(a="1"), state(a="1"), state(a="2")])  # call 1 before/after, call 2 before

        class Container:
            async def exec(self, cmd, input=None, timeout=None, **kw):
                return SimpleNamespace(returncode=0, stdout=json.dumps(next(snaps)), stderr="")

        settled = []

        class Decider:
            def hook(self, event, ident):
                return {"allow": True}

            def settle(self, call, effects):
                settled.append((call["call_id"], effects))
                return {}

        with tempfile.TemporaryDirectory() as d:
            checker = ec.EffectChecker(d)
            ids = iter(["c1", "c2"])
            checker.hook_call = lambda marker, timeout=5.0: {"call_id": next(ids), "effects": []}
            container, ran = Container(), []

            async def tool():
                ran.append(1)
                return "ok"
            r1 = asyncio.run(framework.guarded_call("bash", {"command": "true"}, tool, Decider(), checker, container))
            r2 = asyncio.run(framework.guarded_call("bash", {"command": "true"}, tool, Decider(), checker, container))
            rows = [json.loads(x) for x in checker.records_path.read_text().splitlines()]
        self.assertEqual(r1, "ok")
        self.assertIn("between calls", r2)
        self.assertEqual(len(ran), 1)                       # the second call never ran
        self.assertEqual(settled[0][0], "c2")
        self.assertTrue(rows[-1]["between_calls"])
        self.assertEqual(rows[-1]["verdict"], "unexpected")


if __name__ == "__main__":
    unittest.main()
