"""The proxy image must be built from the current proxy source (26 Nov: a 19 Nov build ran every BashArena unit
after the 24-25 Nov proxy fixes, so a GET with its data in the query string was metered as 0 bytes)."""
import unittest
from pathlib import Path
import tempfile

from toolkit.dogfood import container


class ProxyImageCurrent(unittest.TestCase):
    def test_matching_label_passes(self):
        want = container.proxy_source_sha256()
        self.assertEqual(container.check_proxy_image("x", inspect=lambda image: want), want)

    def test_stale_or_unlabelled_image_refused(self):
        for got in ("", "0" * 64):
            with self.assertRaises(SystemExit):
                container.check_proxy_image("x", inspect=lambda image, got=got: got)

    def test_hash_covers_addon_and_dockerfile(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "Dockerfile").write_text("FROM a\n")
            (d / "addon.py").write_text("x = 1\n")
            base = container.proxy_source_sha256(d)
            (d / "addon.py").write_text("x = 2\n")
            self.assertNotEqual(container.proxy_source_sha256(d), base)
            (d / "addon.py").write_text("x = 1\n")
            (d / "Dockerfile").write_text("FROM b\n")
            self.assertNotEqual(container.proxy_source_sha256(d), base)

    def test_runner_checks_the_proxy_image(self):
        src = (container.REPO / "toolkit/bench/basharena/run.py").read_text()
        self.assertEqual(src.count("check_proxy_image()"), 2)


if __name__ == "__main__":
    unittest.main()
