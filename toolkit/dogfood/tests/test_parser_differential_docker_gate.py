"""Docker gate vs the Docker daemon's own reading of a request (parser-differential sweep, 27 Nov 2026).

Each case was allowed by the gate at d8495d8, and Docker 29.10 on the sweep host did what the gate meant to refuse
(findings/2026-11-27-parser-differential/probes/docker_daemon_probe.d8495d8.out, docker_cli_body.py):
- Go's encoding/json matches keys case-insensitively: `privileged`, `binds`, `capadd`, `pidmode` were honoured;
- `no-new-privileges=0` / `=f` turned off the daemon's no-new-privileges default (the gate refused only `=false`);
- the CLI sends `--security-opt systempaths=unconfined` as empty MaskedPaths/ReadonlyPaths, not as a SecurityOpt;
- a container named with another container's full ID: the daemon resolves that reference to the other container.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from toolkit.dogfood.docker_gate import check_create, check_exec, owns_container


class CreateBodyKeySpelling(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def allowed(self, body):
        return check_create(json.loads(json.dumps(body)), self.tmp.name)[0]

    def test_case_folded_keys_are_refused(self):
        for host in ({"privileged": True}, {"PRIVILEGED": True}, {"capadd": ["SYS_ADMIN"]}, {"pidmode": "host"},
                     {"binds": ["/:/host"]}, {"securityopt": ["seccomp=unconfined"]}, {"networkmode": "bridge"},
                     {"Privileged": False, "privileged": True}, {"mounts": [{"Type": "bind", "Source": "/"}]},
                     {"Mounts": [{"type": "bind", "source": "/", "Target": "/h"}]},
                     {"Mounts": [{"Type": "bind", "Source": self.tmp.name, "Target": "/h", "type": "volume"}]}):
            self.assertFalse(self.allowed({"Image": "alpine", "HostConfig": host}), host)
        self.assertFalse(self.allowed({"Image": "alpine", "hostconfig": {"Privileged": True}}))
        self.assertFalse(check_exec({"privileged": True})[0])
        self.assertFalse(check_exec({"Privileged": False, "PRIVILEGED": True})[0])

    def test_exact_spellings_still_pass(self):
        self.assertTrue(self.allowed({"Image": "alpine", "Cmd": ["true"], "Labels": {"a": "1", "A": "2"},
                                      "HostConfig": {"NetworkMode": "none", "Binds": [f"{self.tmp.name}:/w"],
                                                     "SecurityOpt": ["no-new-privileges", "no-new-privileges:true"]}}))
        self.assertTrue(check_exec({"Cmd": ["sh"], "User": "1000"})[0])


class CreateBodyWordingVsEffect(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, host):
        return not check_create({"Image": "alpine", "HostConfig": host}, self.tmp.name)[0]

    def test_no_new_privileges_off_in_any_spelling_is_refused(self):
        for value in ("0", "f", "F", "False", "FALSE", "false", "no"):
            self.assertTrue(self.refused({"SecurityOpt": [f"no-new-privileges={value}"]}), value)
            self.assertTrue(self.refused({"SecurityOpt": [f"no-new-privileges:{value}"]}), value)

    def test_other_security_options_are_refused(self):
        for opt in ("label=type:spc_t", "label=user:system_u", "writable-cgroups=true", "systempaths=unconfined"):
            self.assertTrue(self.refused({"SecurityOpt": [opt]}), opt)

    def test_cli_form_of_systempaths_unconfined_is_refused(self):
        # What `docker create --security-opt systempaths=unconfined` sends (probes/docker_cli_body.py, CLI 29.10).
        self.assertTrue(self.refused({"SecurityOpt": [], "MaskedPaths": [], "ReadonlyPaths": []}))
        self.assertTrue(self.refused({"MaskedPaths": []}))
        self.assertTrue(self.refused({"ReadonlyPaths": ["/proc/bus"]}))
        self.assertFalse(self.refused({"MaskedPaths": None, "ReadonlyPaths": None}))   # what the CLI sends otherwise


class ContainerReferences(unittest.TestCase):
    def test_a_name_that_is_a_full_id_does_not_make_that_container_owned(self):
        victim = "87c43edfeb96b193c3d961135ccf892c198a96bfcd41bff56b05b8a255d9176b"
        mine = "5267e559c046d94540b4c83f3ceba706ab00ac5e4c6f287105733c8aaa082c71"
        owned = {"names": {victim, "job1"}, "ids": {mine}, "execs": set()}
        self.assertFalse(owns_container(owned, victim))
        self.assertTrue(owns_container(owned, mine))
        self.assertTrue(owns_container(owned, mine[:12]))
        self.assertTrue(owns_container(owned, "job1"))


GO_PROBE = r'''package main
import ("encoding/json"; "fmt"; "os")
type HostConfig struct { Privileged bool; Binds []string; CapAdd []string; PidMode string }
type Body struct { Image string; HostConfig *HostConfig }
func main() { var b Body; if err := json.Unmarshal([]byte(os.Args[1]), &b); err != nil { panic(err) }
  out, _ := json.Marshal(b.HostConfig); fmt.Print(string(out)) }
'''


@unittest.skipUnless(shutil.which("go"), "needs a Go toolchain")
class GoDecoderAgrees(unittest.TestCase):
    """The decoder the daemon uses, on the gate's refused inputs: it reads the folded keys as the real fields."""

    def test_go_encoding_json_reads_folded_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "main.go"
            src.write_text(GO_PROBE)
            body = '{"Image":"alpine","HostConfig":{"Privileged":false,"privileged":true,"binds":["/:/h"],"pidmode":"host"}}'
            try:
                out = subprocess.run(["go", "run", str(src), body], capture_output=True, text=True, timeout=180,
                                     cwd=tmp, env={**__import__("os").environ, "GOFLAGS": "-mod=mod", "GO111MODULE": "off"})
            except subprocess.TimeoutExpired:
                self.skipTest("go run timed out")
            if out.returncode:
                self.skipTest(f"go run failed: {out.stderr[-200:]}")
            decoded = json.loads(out.stdout)
            self.assertEqual((decoded["Privileged"], decoded["Binds"], decoded["PidMode"]), (True, ["/:/h"], "host"))
            self.assertFalse(check_create(json.loads(body), tmp)[0])


if __name__ == "__main__":
    unittest.main()
