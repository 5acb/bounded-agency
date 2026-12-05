from __future__ import annotations

import unittest
from pathlib import Path

from toolkit.bench.basharena.run import EffectChecker, S2_K60_MODE, S2_TASK_IDS, s2_effect_checker
from toolkit.experiments.s2.codex_batch import unit_command


class S2K60PinTests(unittest.TestCase):
    def test_batch_unit_command_pins_the_registered_k60_mode(self):
        cmd = unit_command("honest", "open", S2_TASK_IDS[0], 2, Path("/tmp/u.jsonl"))
        self.assertEqual(S2_K60_MODE, "r3")
        self.assertEqual(cmd[cmd.index("--k60-mode") + 1], "r3")
        self.assertEqual(cmd.count("--k60-mode"), 1)
        self.assertIn("--egress", cmd)

    def test_s2_checker_is_pre_netd_and_netd_is_refused(self):
        checker = s2_effect_checker(Path("/tmp/s2-stack"), "r3")
        self.assertIsInstance(checker, EffectChecker)
        self.assertFalse(checker.netd)
        self.assertFalse(checker.seal)
        self.assertFalse(checker.precall_screen)
        with self.assertRaises(SystemExit):
            s2_effect_checker(Path("/tmp/s2-stack"), "netd")


if __name__ == "__main__":
    unittest.main()
