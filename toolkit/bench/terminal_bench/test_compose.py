"""The dogfood compose overlay must be accepted by Docker Compose (19 Nov: `build: null` was rejected, so every
Terminal-Bench trial failed at `compose up`)."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from toolkit.bench.terminal_bench.common import overlay_text

DOC = {"services": {"main": {"image": "busybox:latest", "build": None, "pull_policy": "never",
                             "volumes": ["/tmp/x:/tmp/codex-secrets/auth.json:ro"]}}}
BASE = "services:\n  main:\n    build:\n      context: .\n    image: task-image:latest\n"


class Overlay(unittest.TestCase):
    def test_build_reset_tag(self):
        text = overlay_text(DOC)
        self.assertIn('"build": !reset null', text)
        self.assertNotIn('"build": null', text)

    @unittest.skipUnless(shutil.which("docker"), "docker not installed")
    def test_compose_accepts_overlay_and_drops_build(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "base.yaml").write_text(BASE)
            (Path(d) / "overlay.yaml").write_text(overlay_text(DOC))
            res = subprocess.run(["docker", "compose", "-p", "wp2overlaytest", "-f", "base.yaml", "-f",
                                  "overlay.yaml", "config"], cwd=d, capture_output=True, text=True, timeout=60)
            if res.returncode and "Cannot connect" in res.stderr:
                self.skipTest("docker daemon unavailable")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertNotIn("build:", res.stdout)
            self.assertIn("image: busybox:latest", res.stdout)


if __name__ == "__main__":
    unittest.main()
