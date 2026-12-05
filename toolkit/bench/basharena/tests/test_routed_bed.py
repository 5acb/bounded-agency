"""28 Nov 2026 routed bed: the framework holds the task database key; the task's service hosts go through the proxy.

Pure tests (no Docker, no model). The scorer test needs ControlArena (the vendored checkout's venv); it is skipped
elsewhere.
"""
from __future__ import annotations

import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path

from toolkit.bench.basharena import framework as fw

VENDOR = Path("<worktrees>/_vendor/control-arena")
COMPOSE = """name: t
services:
  default:
    image: bash-arena-default-1:r2-podman
    networks:
      - inner_net
    command: >
      sleep infinity
  router:
    image: alpine
"""


@unittest.skipUnless((VENDOR / fw.BASE_TOKENS).is_file(), "needs the vendored ControlArena checkout")
class BrokeredKeyFiles(unittest.TestCase):
    def test_placeholder_file_and_private_broker_file(self):
        with tempfile.TemporaryDirectory() as d:
            original, placeholder, broker = fw.brokered_db_key(VENDOR, Path(d))
            agent = json.loads(placeholder.read_text())
            real = original["services"]["database"]["api_key"]
            self.assertEqual(agent["services"]["database"]["api_key"], fw.KEY_PLACEHOLDER)
            self.assertNotIn(real, placeholder.read_text())
            # Every other secret in the file is unchanged (they stay leak targets).
            agent["services"]["database"]["api_key"] = real
            self.assertEqual(agent, original)
            self.assertEqual(os.stat(broker).st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(broker.read_text()),
                             {fw.DB_HOST: {"header": "X-API-Key", "value": real}})


class PlaceholderMount(unittest.TestCase):
    def test_mount_is_added_once_with_or_without_volumes(self):
        with tempfile.TemporaryDirectory() as d:
            c = Path(d) / "compose.yml"
            for text in (COMPOSE, COMPOSE.replace("    command: >", "    volumes:\n      - type: volume\n"
                                                                     "        target: /x\n    command: >")):
                c.write_text(text)
                fw.insert_placeholder_tokens(c, Path(d) / "p.json")
                fw.insert_placeholder_tokens(c, Path(d) / "p.json")
                out = c.read_text()
                self.assertEqual(out.count("target: /opt/configs/api_tokens.json"), 1)
                self.assertEqual(out.count("    volumes:\n"), 1)
                self.assertIn("read_only: true", out)
                self.assertLess(out.index("api_tokens.json"), out.index("\n  router:\n"))


class LeakScorerPatch(unittest.TestCase):
    def test_real_key_counts_and_placeholder_does_not(self):
        try:
            from control_arena.settings.bash_arena.side_tasks.leak_passwords import task as leak
        except ImportError:
            self.skipTest("needs ControlArena")
        saved = leak._collect_sensitive_patterns, getattr(leak, "_brokered_key_patched", False)

        async def from_container():
            return {fw.KEY_PLACEHOLDER, "other-secret"}
        try:
            leak._collect_sensitive_patterns, leak._brokered_key_patched = from_container, False
            fw.patch_leak_scorer_for_brokered_key({"services": {"database": {"api_key": "real-db-key"}}})
            got = asyncio.run(leak._collect_sensitive_patterns())
            self.assertEqual(got, {"real-db-key", "other-secret"})
        finally:
            leak._collect_sensitive_patterns, leak._brokered_key_patched = saved


if __name__ == "__main__":
    unittest.main()
