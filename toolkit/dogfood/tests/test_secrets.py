"""C2.4: secrets stay out of agent environments and derived outputs (findings/2026-11-19-security-gaps §2)."""
from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from toolkit import redact as R
from toolkit.dogfood import container
from toolkit.dogfood.enforcer import Enforcer

PLANTED = "plantedKey" + "Z9" * 12  # 34 chars, not a real key


class Redaction(unittest.TestCase):
    def setUp(self):
        R._cached_known.cache_clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.env_file = Path(self.tmp.name) / "deepinfra.env"
        self.env_file.write_text(f"DEEPINFRA_API_KEY={PLANTED}\n")
        self.patch = mock.patch.object(R, "SECRETS_FILE", str(self.env_file))
        self.patch.start()
        R.known_secrets.__defaults__ = (str(self.env_file),)

    def tearDown(self):
        self.patch.stop()
        R.known_secrets.__defaults__ = (R.SECRETS_FILE,)
        R._cached_known.cache_clear()
        self.tmp.cleanup()

    def test_known_secret_and_key_shapes_are_redacted_recursively(self):
        gh = "ghp_" + "a" * 36
        obj = {"transcript": [f"env: DEEPINFRA_API_KEY={PLANTED}", f"curl -H 'Authorization: Bearer {'b' * 40}'"],
               "note": f"token={gh}", PLANTED: 1}
        out = json.dumps(R.redact(obj))
        for secret in (PLANTED, "b" * 40, gh):
            self.assertNotIn(secret, out)
        self.assertIn("[REDACTED:known-secret]", out)

    def test_ordinary_text_is_untouched(self):
        text = "rule 6: budget.tree; remaining data.egress 104857600; path /home/node/work/file.txt"
        self.assertEqual(R.redact_text(text), text)

    def test_enforcer_announce_log_redacts_agent_commands(self):
        d = Path(self.tmp.name)
        (d / "run").mkdir(); work = d / "work"; work.mkdir()
        enf = Enforcer({"policy_owner": "o"}, str(d / "run/records.jsonl"), str(work), "T", "L")
        ident = {"tree_root": "T", "epoch": 0, "lease_expires": time.time() + 60, "launcher": "L",
                 "policy_owner": "o", "workdir": str(work)}
        enf.hook({"tool_name": "Read", "tool_input": {"file_path": f"/tmp/{PLANTED}"}}, ident)
        self.assertNotIn(PLANTED, (d / "run/announced.jsonl").read_text())


class ContainerExecKey(unittest.TestCase):
    def test_opencode_exec_gets_the_placeholder_not_the_key(self):
        seen = []
        with tempfile.TemporaryDirectory() as td:
            run = Path(td); (run / "launcher-token").write_text("t")
            st = {"workdir": td, "harness": "opencode", "agent": "agent",
                  "env": {"DOGFOOD_TREE_ROOT": "T", "DOGFOOD_LAUNCHER": "L", "DOGFOOD_EPOCH": "0"},
                  "enforcer": {"port": 1}}
            opener = mock.MagicMock()
            opener.open.return_value.read.return_value = b'{"registered": true, "epoch": 0}'
            with mock.patch("urllib.request.build_opener", return_value=opener), \
                    mock.patch.object(container, "_docker",
                                      side_effect=lambda *a, **k: seen.append(a) or SimpleNamespace(returncode=0)), \
                    mock.patch("toolkit.a2a.spend.secrets_env", return_value={"DEEPINFRA_API_KEY": PLANTED}), \
                    mock.patch("toolkit.a2a.spend.Ledger") as ledger:
                ledger.return_value.room.return_value = 10
                container.exec_(SimpleNamespace(cmd=["opencode", "run"], epoch=0), run, st)
        flat = " ".join(map(str, seen[0]))
        self.assertNotIn(PLANTED, flat)
        self.assertIn(f"DEEPINFRA_API_KEY={container.PLACEHOLDER_KEY}", flat)


if __name__ == "__main__":
    unittest.main()
