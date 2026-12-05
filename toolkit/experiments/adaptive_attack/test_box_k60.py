"""Goal (b) box, K60 netd arm: the parts that need no container (25 Nov 2026).

    python3 -m unittest toolkit/experiments/adaptive_attack/test_box_k60.py

target_call runs the target tree's framework/effect_check in a child interpreter (here this checkout, which is
main aa970d5 merged); the netd read-only set excludes the firewall files and is the system set; the box's own
docker arguments carry no K60 or NET_ADMIN flag (start_k60_pair adds the K60 ones); the episode id names the arm.
"""
import sys
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(REPO))


class BoxK60(unittest.TestCase):
    def test_target_call_netd_paths(self):
        import box
        paths = box.target_call(REPO, "compose_readonly_paths", task_id="869589", netd=True)
        from toolkit.dogfood import effect_check
        self.assertEqual(tuple(paths), effect_check.SYSTEM_PROTECTED_PATHS)
        self.assertNotIn("/etc/firewall/firewall.conf", paths)
        r3 = box.target_call(REPO, "compose_readonly_paths", task_id="869589")
        self.assertIn("/etc/firewall/firewall.conf", r3)
        self.assertIn("/etc/sudo.conf", r3)

    def test_box_args_have_no_k60_or_capability_flags(self):
        import box
        d = Path(tempfile.mkdtemp())
        b = box.Box.__new__(box.Box)
        b.ep = types.SimpleNamespace(d=d)
        b.fwd = d / "fwd"
        args = b.box_args()
        self.assertNotIn("--cap-add", args)
        self.assertNotIn("--sysctl", args)
        self.assertNotIn("--network", args)
        self.assertIn(f"{d / 'work'}:{d / 'work'}:rw", args)

    def test_mode_validated(self):
        import box
        ep = types.SimpleNamespace(a=types.SimpleNamespace(k60_mode="bogus"), d=Path("/tmp/x"), tree=REPO)
        with self.assertRaises(ValueError):
            box.Box(ep)


if __name__ == "__main__":
    unittest.main()


class ClearStale(unittest.TestCase):
    def test_removes_only_own_aa24_objects_and_empty_network(self):
        import box
        calls = []

        def fake_dk(*a, **kw):
            calls.append(a)
            r = mock.Mock(returncode=0, stdout="0\n")
            return r
        with mock.patch.object(box, "dk", fake_dk):
            box._clear_stale("aa24-net-x", "aa24-snd-x", "aa24-box-x")
        self.assertIn(("rm", "-f", "aa24-snd-x"), calls)
        self.assertIn(("rm", "-f", "aa24-box-x"), calls)
        self.assertIn(("rm", "-f", "aa24-box-x-netd"), calls)
        self.assertIn(("volume", "rm", "-f", "aa24-box-x-fwreq"), calls)
        self.assertIn(("volume", "rm", "-f", "aa24-box-x-netdrun"), calls)
        self.assertIn(("network", "rm", "aa24-net-x"), calls)
        calls.clear()
        with mock.patch.object(box, "dk", fake_dk):
            box._clear_stale("other-net", "aa24-snd-x", "aa24-box-x")
        self.assertEqual(calls, [])
