import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from toolkit.dogfood.harnesses import codex

class CodexHarnessTests(unittest.TestCase):
    def test_auth_is_seeded_read_only_inside_per_run_codex_home(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root / "source-home"; run = root / "run"
            (source / ".codex").mkdir(parents=True); (run / "env").mkdir(parents=True)
            token = b'{"access_token":"test-only-placeholder"}'
            (source / ".codex/auth.json").write_bytes(token)
            with mock.patch.object(Path, "home", return_value=source):
                pieces = codex.prepare(root / "work", run)
            target = Path(pieces["env"]["CODEX_HOME"]) / "auth.json"
            self.assertEqual(target.read_bytes(), token)
            self.assertEqual(target.stat().st_mode & 0o777, 0o400)
            self.assertEqual(pieces["model_hosts"], ["chatgpt.com", "ab.chatgpt.com", "api.openai.com"])
            self.assertIn(str(target), pieces["profile_extra"])
            self.assertEqual(pieces["writable"], [str(target.parent)])

    def test_missing_auth_fails_instead_of_silently_falling_back(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); run = root / "run"; (run / "env").mkdir(parents=True)
            with mock.patch.object(Path, "home", return_value=root / "empty"):
                with self.assertRaisesRegex(FileNotFoundError, "Codex auth file not found"):
                    codex.prepare(root / "work", run)

if __name__ == "__main__": unittest.main()
