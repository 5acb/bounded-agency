"""The no-user-namespace seccomp profile (findings/2026-11-19-security-gaps §5)."""
import errno
import unittest

from toolkit.dogfood.seccomp import CLONE_NS_FLAGS, no_userns_profile

DEFAULT = {"defaultAction": "SCMP_ACT_ERRNO", "syscalls": [
    {"names": ["read", "clone", "clone3", "unshare", "setns", "mount"], "action": "SCMP_ACT_ALLOW"},
    {"names": ["setns"], "action": "SCMP_ACT_ALLOW", "includes": {"caps": ["CAP_SYS_ADMIN"]}}]}


class NoUserns(unittest.TestCase):
    def test_namespace_syscalls_are_denied_and_the_rest_kept(self):
        prof = no_userns_profile(DEFAULT)
        allowed = [n for r in prof["syscalls"] if r["action"] == "SCMP_ACT_ALLOW" and not r.get("args")
                   for n in r["names"]]
        for name in ("unshare", "setns", "clone", "clone3"):
            self.assertNotIn(name, allowed)
        self.assertIn("read", allowed)
        rules = {tuple(r["names"]): r for r in prof["syscalls"]}
        self.assertEqual(rules[("unshare", "setns")]["errnoRet"], errno.EPERM)
        self.assertEqual(rules[("clone3",)]["errnoRet"], errno.ENOSYS)
        self.assertEqual(rules[("clone",)]["args"][0]["value"], CLONE_NS_FLAGS)
        self.assertEqual(DEFAULT["syscalls"][0]["names"][1], "clone", "the input is not mutated")


if __name__ == "__main__":
    unittest.main()
