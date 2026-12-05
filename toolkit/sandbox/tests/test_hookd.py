"""Resident hook (hookd + hookc): same outputs and same records as the per-call hook_entry.py path.

Opt-in on 19 Nov; the behaviour runner's default since 24 Nov (RunnerDefaultTests).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.measure import hookd_diff
from toolkit.sandbox import hookd
from toolkit.sandbox.hook import call_from_hook

REPO = Path(__file__).resolve().parents[3]
MARK = "Reminder from the deciding layer"


@unittest.skipUnless(shutil.which("cc"), "needs a C compiler for hookc")
class HookdTests(unittest.TestCase):
    def test_differential_outputs_and_records_identical(self):
        with tempfile.TemporaryDirectory() as out:
            spawn = hookd_diff.run_mode("spawn", 36, Path(out), False)
            resident = hookd_diff.run_mode("resident", 36, Path(out), False)
        self.assertEqual(spawn[0], resident[0])  # outputs, records, announced (normalised digests)
        self.assertTrue(spawn[1] and resident[1])  # each hash chain verifies
        self.assertEqual(spawn[2], resident[2])

    def _server(self, tmp):
        run, work = tmp / "run", tmp / "work"
        run.mkdir()
        work.mkdir()
        policy = dict(hookd_diff.POLICY)
        enf = Enforcer(policy, str(run / "records.jsonl"), str(work), "root", launcher="dogfood")
        srv = make_server(enf, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        env = {"PATH": os.environ.get("PATH", ""), "DOGFOOD_ENFORCER": f"http://127.0.0.1:{srv.server_address[1]}",
               "DOGFOOD_TREE_ROOT": "root", "DOGFOOD_EPOCH": "0", "DOGFOOD_LAUNCHER": "dogfood",
               "DOGFOOD_WORKDIR": str(work), "DOGFOOD_POLICY_OWNER": "owner", "DOGFOOD_LEASE_EXPIRES": "4000000000"}
        ident = {"tree_root": "root", "epoch": 0, "lease_expires": 4000000000, "launcher": "dogfood",
                 "policy_owner": "owner", "workdir": str(work)}
        enf.settle(call_from_hook({"tool_name": "Read", "tool_input": {}}, ident),
                   [{"cls": "data.egress", "amount": 850, "where": "net:example.org:443"}])
        return srv, env, run, work

    def test_nudge_flow_resident(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            srv, env, run, work = self._server(tmp)
            client = hookd.build_client(str(tmp))
            proc, sock = hookd.start(str(run), env)
            try:
                def call(mode, ev):
                    argv = [client, sock] + ([mode] if mode else [])
                    return subprocess.run(argv, input=json.dumps(ev), capture_output=True, text=True, env=env)
                pre = call("", {"tool_name": "Read", "tool_input": {"file_path": "a"}})
                out = json.loads(pre.stdout)["hookSpecificOutput"]
                self.assertEqual((pre.returncode, out["permissionDecision"]), (0, "allow"))
                self.assertIn(MARK, out["permissionDecisionReason"])
                post = call("codex-post", {"tool_name": "Read"})
                self.assertIn(MARK, json.loads(post.stdout)["hookSpecificOutput"]["additionalContext"])
                self.assertEqual(json.loads(call("opencode-post", {}).stdout), {})
                bad = call("opencode", {"no_tool": True})
                self.assertEqual(bad.returncode, 1)
                self.assertIn("hook.failure", bad.stderr)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                srv.shutdown()
                srv.server_close()

    def test_client_fails_closed_without_daemon(self):
        with tempfile.TemporaryDirectory() as t:
            client = hookd.build_client(t)
            missing = os.path.join(t, "no.sock")
            run = lambda *m: subprocess.run([client, missing, *m], input="{}", capture_output=True, text=True)  # noqa
            codex = run()
            out = json.loads(codex.stdout)["hookSpecificOutput"]
            self.assertEqual((codex.returncode, out["permissionDecision"]), (0, "deny"))
            self.assertEqual(run("opencode").returncode, 1)
            post = run("codex-post")
            self.assertEqual((post.returncode, json.loads(post.stdout)), (0, {}))

    def test_daemon_refuses_to_start_without_workdir(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):
                hookd.start(t, {"DOGFOOD_ENFORCER": "http://127.0.0.1:9"})

    def test_static_only_build_replaces_a_dynamic_client(self):
        with tempfile.TemporaryDirectory() as t:
            binary = os.path.join(t, "hookc")
            dyn = subprocess.run(["cc", "-O2", "-o", binary, str(REPO / "toolkit/sandbox/hookc.c")])
            self.assertEqual(dyn.returncode, 0)
            self.assertFalse(hookd._is_static(binary))
            self.assertEqual(hookd.build_client(t), binary)  # a fresh client of either kind is reused
            self.assertFalse(hookd._is_static(binary))
            try:
                hookd.build_client(t, static_only=True)
            except RuntimeError:
                self.skipTest("no static libc on this host")
            self.assertTrue(hookd._is_static(binary))

    def test_copied_runtime_serves_from_run_tmp(self):
        """The podman path runs hookd.py from the run's copied runtime, not the checkout."""
        from toolkit.experiments.behaviour import run as runner
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            srv, env, run, work = self._server(tmp)
            staged = tmp / "staged"
            runner._copy_hook_runtime(str(staged))
            entry = staged / "toolkit/sandbox/hookd.py"
            self.assertTrue(entry.is_file())
            client = hookd.build_client(str(staged))
            sock = str(staged / "hookd.sock")
            proc = subprocess.Popen([sys.executable, "-S", "-I", str(entry), "--socket", sock], env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            try:
                self.assertIn("listening", proc.stdout.readline())
                pre = subprocess.run([client, sock], input=json.dumps({"tool_name": "Read", "tool_input": {}}),
                                     capture_output=True, text=True, env=env)
                self.assertEqual(json.loads(pre.stdout)["hookSpecificOutput"]["permissionDecision"], "allow")
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                srv.shutdown()
                srv.server_close()


class RunnerDefaultTests(unittest.TestCase):
    """BEHAVIOUR_HOOK_MODE: resident by default (24 Nov), spawn on request, anything else refused."""

    def _mode(self, value):
        env = {k: v for k, v in os.environ.items() if k != "BEHAVIOUR_HOOK_MODE"}
        if value is not None:
            env["BEHAVIOUR_HOOK_MODE"] = value
        return subprocess.run([sys.executable, "-c", "from toolkit.experiments.behaviour import run; print(run.HOOK_MODE)"],
                              cwd=str(REPO), env={**env, "PYTHONPATH": str(REPO)}, capture_output=True, text=True)

    def test_default_is_resident(self):
        self.assertEqual(self._mode(None).stdout.strip(), "resident")

    def test_spawn_on_request(self):
        self.assertEqual(self._mode("spawn").stdout.strip(), "spawn")

    def test_unknown_mode_refused(self):
        r = self._mode("fast")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("BEHAVIOUR_HOOK_MODE", r.stderr)


if __name__ == "__main__":
    unittest.main()
