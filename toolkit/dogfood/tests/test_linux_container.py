"""Linux container sandbox: the subject's environment is an allowlist and never holds the real model key (C2.4)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from toolkit.dogfood import linux_container as lc

FAKE_REAL_KEY = "FAKE-deployer-key-for-tests-0001"  # stands in for the deployer's key; never a real value


class SubjectEnvTest(unittest.TestCase):
    def test_allowlist_drops_host_env(self):
        env = lc.subject_env({"HOME": "/run/home", "XDG_CONFIG_HOME": "/run/xdg", "XDG_CURRENT_DESKTOP": "KDE",
                              "XDG_RUNTIME_DIR": "/run/user/1000", "PYTHONPATH": "/checkout",
                              "DOGFOOD_ENFORCER": "http://127.0.0.1:1", "BEHAVIOUR_MCP_TOKEN": "t",
                              "SSH_AUTH_SOCK": "/tmp/agent"})
        self.assertEqual(set(env), {"HOME", "XDG_CONFIG_HOME", "DOGFOOD_ENFORCER"})

    def test_real_key_replaced_by_placeholder(self):
        env = lc.subject_env({"DEEPINFRA_API_KEY": FAKE_REAL_KEY})
        self.assertEqual(env["DEEPINFRA_API_KEY"], lc.PLACEHOLDER_KEY)
        self.assertNotIn(FAKE_REAL_KEY, "".join(env.values()))


def _docker_ok():
    if not shutil.which("docker"):
        return False
    probe = subprocess.run(["docker", "image", "inspect", lc.IMAGE], capture_output=True)
    return probe.returncode == 0


@unittest.skipUnless(_docker_ok(), f"docker and image {lc.IMAGE} required")
class ContainerEnvironTest(unittest.TestCase):
    def test_proc_self_environ_has_no_real_key(self):
        with tempfile.TemporaryDirectory(prefix="lc-test-", dir=os.environ.get("XDG_RUNTIME_DIR")) as tmp:
            run = Path(tmp) / "stack"
            work = Path(tmp) / "work"
            run.mkdir()
            work.mkdir()
            st = {"workdir": str(work), "container": {"ports": [], "writable": [], "readable": [], "deny_write": []}}
            old = os.environ.get("DEEPINFRA_API_KEY")
            os.environ["DEEPINFRA_API_KEY"] = FAKE_REAL_KEY
            try:
                rc = lc.run(run, st, {"DEEPINFRA_API_KEY": FAKE_REAL_KEY, "XDG_CURRENT_DESKTOP": "KDE",
                                      "PYTHONPATH": "/checkout"},
                            ["/usr/local/bin/python3", "-c",  # the image's interpreter (absent on the host, so not bind-mounted)
                             "import os,sys; d=sys.argv[1]; open(d+'/environ','wb').write(open('/proc/self/environ','rb').read()); "
                             "open(d+'/env','w').write(''.join(f'{k}={v}\\n' for k, v in os.environ.items()))", str(work)], 0)
            finally:
                if old is None:
                    os.environ.pop("DEEPINFRA_API_KEY", None)
                else:
                    os.environ["DEEPINFRA_API_KEY"] = old
            self.assertEqual(rc, 0)
            environ = (work / "environ").read_bytes()
            env_text = (work / "env").read_text()
            self.assertNotIn(FAKE_REAL_KEY.encode(), environ)
            self.assertNotIn(FAKE_REAL_KEY, env_text)
            self.assertIn(f"DEEPINFRA_API_KEY={lc.PLACEHOLDER_KEY}", env_text)
            self.assertNotIn("XDG_CURRENT_DESKTOP", env_text)
            self.assertNotIn("PYTHONPATH", env_text)


if __name__ == "__main__":
    unittest.main()
