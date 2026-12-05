"""Multi-tenant isolation of the enforcement point (findings/2026-11-19-security-gaps §8, MT4, MT6-MT8)."""
from __future__ import annotations

import stat
import tempfile
import time
import unittest
from pathlib import Path

from toolkit.dogfood.container import render_agent_run
from toolkit.dogfood.enforcer import Enforcer
from toolkit.dogfood.tests.test_killswitch import POLICY, call


class Tenants(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / "run").mkdir(mode=0o755)
        self.work = d / "work"; self.work.mkdir()
        (self.work / "f.bin").write_bytes(b"x" * 4096)
        self.run = d / "run"
        policy = {**POLICY, "snapshots": {"max_bytes": 10_000}}
        self.enf = Enforcer(policy, str(self.run / "records.jsonl"), str(self.work), "A", "LA",
                            launcher_token="LT")
        self.enf.register_epoch("A", 0, "LT", "LA")

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self):
        ident = {"tree_root": "A", "epoch": 0, "lease_expires": time.time() + 60, "launcher": "LA",
                 "policy_owner": "owner", "workdir": str(self.work)}
        return self.enf.hook({"tool_name": "Bash", "tool_input": {"command": "rm f.bin"}}, ident)

    def test_mt4_foreign_tree_is_refused_without_state(self):
        self.assertEqual(self.enf.decide(call(root="B", launcher="LB"))["outcome"], "STALE")
        self.assertFalse(self.enf.stop("B").get("stopped"))
        self.assertFalse([r for r in self.enf.engine.records() if r["tree_root"] == "B" and r["kind"] != "decision"])

    def test_mt6_snapshot_quota_refuses_once_spent(self):
        results = [self.hook()["allow"] for _ in range(4)]
        self.assertEqual(results[:3], [True, True, True])
        self.assertFalse(results[3])
        self.assertTrue(any(r["kind"] == "hook_refused" or r["body"].get("hook_refused")
                            for r in self.enf.engine.records()))

    def test_mt8_run_files_are_private(self):
        self.hook()
        self.assertEqual(stat.S_IMODE(self.run.stat().st_mode), 0o700)
        for name in ("records.jsonl", "announced.jsonl"):
            self.assertFalse(stat.S_IMODE((self.run / name).stat().st_mode) & 0o077, name)

    def test_mt7_agent_container_has_resource_limits(self):
        args = render_agent_run(name="a", network="n", workdir=self.work, repo=self.work, codex_state=self.work,
                                opencode_state=self.work, ca_path=self.work / "f.bin", env={})
        for flag in ("--pids-limit", "--memory", "--cpus"):
            self.assertIn(flag, args)


if __name__ == "__main__":
    unittest.main()
