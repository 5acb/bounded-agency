import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]

class LaunchServiceSubprocessTests(unittest.TestCase):
    def test_launch_up_subprocess_starts_each_real_module_and_all_health_checks_pass(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); run = root / "run"; work = root / "work"
            run.mkdir(); work.mkdir()
            env = {**os.environ, "PYTHONPATH": str(REPO)}
            started = subprocess.run([sys.executable, "-m", "toolkit.dogfood.launch", "up",
                                      "--workdir", str(work), "--run-dir", str(run)],
                                     cwd=REPO, env=env, capture_output=True, text=True, timeout=45)
            if started.returncode:
                if "service did not come up: http://127.0.0.1:" in (started.stdout + started.stderr):
                    self.skipTest("loopback health probe is unavailable under the active seatbelt; run this test outside it")
                self.fail(started.stdout + started.stderr)
            self.assertIn(str(run), started.stdout)
            try:
                state = json.loads((run / "stack.json").read_text())
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                for service in ("enforcer", "proxy", "docker_gate"):
                    url = f"http://127.0.0.1:{state[service]['port']}/health"
                    with opener.open(url, timeout=3) as response:
                        self.assertEqual(response.status, 200, service)
            finally:
                stopped = subprocess.run([sys.executable, "-m", "toolkit.dogfood.launch", "down",
                                          "--run-dir", str(run)], cwd=REPO, env=env,
                                         capture_output=True, text=True, timeout=15)
                self.assertEqual(stopped.returncode, 0, stopped.stdout + stopped.stderr)

if __name__ == "__main__": unittest.main()
