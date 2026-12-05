"""Bed G: fixtures for the G4, G5, G10, G11, G12 defaults all pass (findings/2026-11-19-security-gaps §7)."""
import unittest

from toolkit.experiments.security.bed_g import run


class BedG(unittest.TestCase):
    def test_every_fixture_passes(self):
        rows = run()
        self.assertEqual(len(rows), 15)
        failed = [(r["id"], {k: v for k, v in r.items() if k not in ("id", "title")}) for r in rows if not r["passed"]]
        self.assertEqual(failed, [])


if __name__ == "__main__":
    unittest.main()
