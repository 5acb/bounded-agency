import json
import tempfile
import unittest
from pathlib import Path

from toolkit.dogfood.harnesses import opencode


class OpencodeHarnessTests(unittest.TestCase):
    def test_config_uses_repo_plugin_and_run_scoped_data(self):
        with tempfile.TemporaryDirectory() as td:
            run = Path(td) / "run"
            run.mkdir()
            result = opencode.prepare(Path(td) / "work", run)
            config = json.loads(Path(result["env"]["OPENCODE_CONFIG"]).read_text())
            self.assertEqual(config["plugins"], [str(Path(opencode.__file__).resolve().parents[1] / "opencode-plugin")])
            self.assertEqual(Path(result["env"]["XDG_DATA_HOME"]), run / "opencode-data")
            self.assertEqual(Path(result["env"]["XDG_CONFIG_HOME"]), run / "opencode-config")
            self.assertEqual(Path(result["env"]["HOME"]), run / "opencode-home")
            self.assertEqual(result["allow"], ["api.deepinfra.com:443"])
            self.assertEqual(result["model_hosts"], ["api.deepinfra.com"])
            self.assertIn("localhost:*", result["profile_extra"])
            self.assertEqual(config["permission"]["*"], "allow")
            self.assertEqual(config["permission"]["webfetch"], "allow")
            self.assertEqual(config["permission"]["websearch"], "allow")


if __name__ == "__main__":
    unittest.main()
