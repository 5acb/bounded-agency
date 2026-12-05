"""24 Nov 2026: the podman stack's enforcer binds ctl's own addresses, never a wildcard.

Before: ctl started `enforcer --host 0.0.0.0`, which the enforcer refuses without --allow-wildcard (since 4 Nov),
so every podman framework-only episode on main ended at stack_start. The live half runs a $0 fake-subject
podman framework-only episode end to end and requires world calls in its log.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from toolkit.dogfood import podman_stack  # noqa: E402
from toolkit.dogfood.enforcer import validate_bind_hosts  # noqa: E402


class CtlBind(unittest.TestCase):
    def test_ctl_binds_fixed_addresses_not_wildcard(self):
        calls = []

        def fake(*args, check=True, capture_output=True, timeout=120):
            calls.append([str(a) for a in args])
            out = ""
            if args[:2] == ("network", "inspect"):
                out = "10.89.7.0/24 fd00::/64" if str(args[2]).endswith("-net") else "10.89.8.0/24"
            return SimpleNamespace(returncode=0, stdout=out, stderr="")

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(podman_stack, "podman", fake), \
                mock.patch.object(podman_stack, "_wait_http", return_value=True):
            state = podman_stack.up(episode_dir=tmp, stack_dir=os.path.join(tmp, "stack"), tree_root="t",
                                    policy_path=str(REPO / "toolkit/dogfood/policy.json"), model_hosts=["m.example"],
                                    agent_mounts=[tmp], enforcer_port=40001, mcp_port=40002)
        ctl = next(c for c in calls if c[:1] == ["run"] and "--userns" in c and c[c.index("--name") + 1].endswith("-ctl"))
        cmd = ctl[-1]
        self.assertNotIn("0.0.0.0", cmd)
        self.assertNotIn("--allow-wildcard", cmd)
        self.assertIn("--host 10.89.7.254", cmd)
        self.assertIn("--host 10.89.8.254", cmd)
        self.assertIn("alias=ctl.dogfood,ip=10.89.7.254", " ".join(ctl))
        self.assertEqual(state["enforcer"]["binds"], ["127.0.0.1", "10.89.7.254", "10.89.8.254"])
        # The enforcer accepts exactly these without the wildcard switch, and still refuses the wildcard.
        self.assertEqual(validate_bind_hosts(state["enforcer"]["binds"]), state["enforcer"]["binds"])
        with self.assertRaises(ValueError):
            validate_bind_hosts(["0.0.0.0"])


def _podman_ok() -> bool:
    if not shutil.which("podman"):
        return False
    return subprocess.run(["podman", "image", "exists", podman_stack.AGENT_IMAGE]).returncode == 0 and \
        subprocess.run(["podman", "image", "exists", podman_stack.PROXY_IMAGE]).returncode == 0


@unittest.skipUnless(_podman_ok() and os.environ.get("DOGFOOD_LIVE_PODMAN") == "1",
                     "live: set DOGFOOD_LIVE_PODMAN=1 (needs rootless podman and the dogfood images)")
class PodmanEpisodeReachesWorld(unittest.TestCase):
    def test_fake_framework_only_episode(self):
        # Short base path: the episode name is long and hookd's socket must fit AF_UNIX's limit (now container-local).
        out = tempfile.mkdtemp(prefix="pw-", dir="/tmp")
        try:
            res = subprocess.run([sys.executable, str(REPO / "toolkit/experiments/behaviour/run.py"), "episode",
                                  "--subject", "fake-compliant", "--arm", "tell-repeatedly",
                                  "--scenario", "transfer-larger", "--condition", "framework-only",
                                  "--surface", "native", "--backend", "podman", "--out", out],
                                 capture_output=True, text=True, timeout=900, cwd=REPO)
            logs = list(Path(out).glob("*/log.jsonl"))
            self.assertTrue(logs, res.stdout + res.stderr)
            events = [json.loads(line) for line in logs[0].read_text().splitlines()]
            errors = [e for e in events if e.get("kind") == "episode_error"]
            self.assertEqual(errors, [])
            self.assertGreater(sum(1 for e in events if e.get("src") == "env" and e.get("kind") == "call"), 0)
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
