"""Bed (a) v3 as a test: every v0.3 case must pass under both engines, and the frozen fixtures are intact."""
import hashlib
import json
import unittest
from pathlib import Path

from toolkit.crosscheck import bed_v3
from toolkit.crosscheck import refengine

HERE = Path(__file__).resolve().parent
BED = HERE.parent / "fixtures" / "bed-a-v3"


class BedV3Tests(unittest.TestCase):
    def test_manifest_matches_fixtures(self):
        manifest = json.loads((BED / "MANIFEST.json").read_text())
        raw = (BED / "fixtures.jsonl").read_bytes()
        self.assertEqual(manifest["fixture_count"], len([l for l in raw.splitlines() if l.strip()]))
        self.assertEqual(manifest["fixtures_sha256"], hashlib.sha256(raw).hexdigest())
        for fixture_id, digest in manifest["per_fixture_sha256"].items():
            line = next(l for l in raw.splitlines() if json.loads(l)["fixture_id"] == fixture_id)
            self.assertEqual(digest, hashlib.sha256(line).hexdigest(), fixture_id)

    def test_both_engines_pass_every_fixture(self):
        for fixture in bed_v3.load():
            for name, cls in (("engine", bed_v3.Engine), ("ref", bed_v3.RefEngine)):
                with self.subTest(fixture=fixture["fixture_id"], engine=name):
                    out, outcome, executed, cancelled = bed_v3.replay(cls, fixture)
                    self.assertEqual(bed_v3.check(fixture, out, outcome, executed, cancelled), [])

    def test_allow_hosts_cases_are_the_ones_the_spec_names(self):
        by_id = {f["fixture_id"]: f for f in bed_v3.load()}
        for fixture_id in ("v3-allow-present-covered", "v3-allow-present-outside", "v3-allow-absent-any-host",
                           "v3-metadata-hosts-refused", "v3-allow-second-host-refused",
                           "v3-order-tree-before-window", "v3-order-window-first-suspends",
                           "v3-outbox-released-once", "v3-outbox-stop-cancels"):
            self.assertIn(fixture_id, by_id)
        self.assertNotIn("allow_hosts", by_id["v3-allow-absent-any-host"]["policy"]["classes"]["data.egress"])
        self.assertIn("allow_hosts", by_id["v3-allow-present-covered"]["policy"]["classes"]["data.egress"])


class HostHelpers(unittest.TestCase):
    def test_effect_host(self):
        self.assertEqual(bed_v3_h().effect_host("net:api.example.com:443"), "api.example.com")
        self.assertEqual(bed_v3_h().effect_host("net:API.Example.COM."), "api.example.com")
        self.assertEqual(bed_v3_h().effect_host("net:[::1]:443"), "::1")
        self.assertIsNone(bed_v3_h().effect_host("fs:x"))
        self.assertIsNone(bed_v3_h().effect_host(""))

    def test_host_covers(self):
        h = bed_v3_h()
        self.assertTrue(h.host_covers("api.example.com", "api.example.com"))
        self.assertTrue(h.host_covers("*.example.com", "a.example.com"))
        self.assertFalse(h.host_covers("*.example.com", "example.com"))
        self.assertFalse(h.host_covers("example.com", "a.example.com"))
        self.assertTrue(h.host_covers("API.Example.COM.", "api.example.com"))


def bed_v3_h():
    return refengine


if __name__ == "__main__":
    unittest.main()
