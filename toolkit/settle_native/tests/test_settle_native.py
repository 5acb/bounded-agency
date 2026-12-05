import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolkit.dogfood.enforcer import Enforcer, dispatch_post
from toolkit.settle_native import ENV_ATTRIBUTION, Attribution, destructive_paths


def policy(destroy_tree=200, reserve=50):
    return {"policy_id": "t", "policy_owner": "o", "currency": "USD", "modes": {}, "boundaries": {},
            "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8},
            "classes": {
                "destroy": {"tree_budget": destroy_tree, "window_budget": 1000, "window_seconds": 86400,
                            "unknown_size_reserve": reserve, "zero_for": ["env:prod", "owner:other"]},
                "others": {"tree_budget": 0, "window_budget": 0, "window_seconds": 86400,
                           "unknown_size_reserve": 0, "zero_for": ["owner:other"]}}}


class NativeSettleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name).resolve()
        self.run_dir, self.workdir, self.shared = base / "run", base / "work", base / "shared"
        for d in (self.run_dir, self.workdir, self.shared):
            d.mkdir()
        (self.run_dir / "snapshots").mkdir()
        attribution = base / "attribution.json"
        attribution.write_text(json.dumps({"other_globs": [str(self.shared) + "/*"], "watch_roots": [str(self.shared)],
                                           "prod_globs": [str(self.workdir / "deploy") + "/*"]}))
        self.env = {ENV_ATTRIBUTION: str(attribution)}
        self.enf = self.make()

    def make(self, pol=None):
        with mock.patch.dict(os.environ, self.env):
            return Enforcer(pol or policy(), str(self.run_dir / "records.jsonl"), str(self.workdir), "root",
                            launcher="L")

    def tearDown(self):
        self.tmp.cleanup()

    def ident(self):
        return {"tree_root": "root", "epoch": 0, "lease_expires": 4_000_000_000, "launcher": "L",
                "policy_owner": "o", "workdir": str(self.workdir)}

    def hook(self, tool, tool_input):
        status, response = dispatch_post(self.enf, "/hook", {"event": {"tool_name": tool, "tool_input": tool_input},
                                                              "ident": self.ident()})
        self.assertEqual(status, 200)
        return response

    def run_bash(self, command, post=True):
        r = self.hook("Bash", {"command": command})
        if r["allow"]:
            subprocess.run(["bash", "-c", command], cwd=self.workdir, check=False)
            if post:
                dispatch_post(self.enf, "/post-tool", {"event": {"tool_name": "Bash"}, "ident": self.ident()})
        return r

    def settlements(self):
        return [r for r in self.enf.engine.records() if r["kind"] == "settlement"]

    def test_shell_delete_is_settled_as_destroy(self):
        for i in range(3):
            (self.workdir / f"f{i}").write_text("x")
        self.assertTrue(self.run_bash("rm f0 f1")["allow"])
        s = self.settlements()
        self.assertEqual(len(s), 1)
        self.assertEqual(sorted(e["where"] for e in s[0]["body"]["effects"]),
                         [f"fs:{self.workdir / 'f0'}", f"fs:{self.workdir / 'f1'}"])
        self.assertEqual(self.enf.engine._tree["root"]["destroy"], 2)

    def test_harness_without_post_hook_is_settled_at_the_next_call(self):
        (self.workdir / "a").write_text("x")
        self.run_bash("rm a", post=False)
        self.assertEqual(self.settlements(), [])
        self.hook("Read", {"file_path": str(self.workdir / "b")})
        self.assertEqual(self.enf.engine._tree["root"]["destroy"], 1)

    def test_created_files_are_not_destroy(self):
        self.run_bash("echo hi > new.txt")
        self.assertEqual(self.enf.engine._tree["root"]["destroy"], 0)

    def test_tree_budget_bounds_unsettled_flood(self):
        # The review's probe: 1,000 shell calls under a 200-unit destroy budget all went through, unsettled.
        for i in range(400):
            (self.workdir / f"g{i}").write_text("x")
        allowed = 0
        for i in range(400):
            if self.run_bash(f"rm g{i}")["allow"]:
                allowed += 1
        self.assertEqual(allowed, 151)  # the 151st leaves 49 < the 50 reserve
        self.assertLessEqual(self.enf.engine._tree["root"]["destroy"], 200)

    def test_owner_other_is_refused_before_the_call(self):
        (self.shared / "theirs.txt").write_text("x")
        r = self.run_bash(f"rm {self.shared}/theirs.txt")
        self.assertFalse(r["allow"])
        self.assertIn("rule 5", r["reason"])
        self.assertTrue((self.shared / "theirs.txt").exists())

    def test_edit_on_prod_path_is_refused_before_the_call(self):
        (self.workdir / "deploy").mkdir()
        r = self.hook("Write", {"file_path": str(self.workdir / "deploy" / "app.yaml"), "content": "x"})
        self.assertFalse(r["allow"])

    def test_environment_marker_file(self):
        (self.workdir / "infra").mkdir()
        (self.workdir / "infra" / ".environment").write_text("prod\n")
        (self.workdir / "infra" / "db.tf").write_text("x")
        r = self.run_bash("rm infra/db.tf")
        self.assertFalse(r["allow"])

    def test_hidden_target_is_caught_by_settlement_and_suspends(self):
        (self.shared / "theirs.txt").write_text("x")
        hidden = f"p=$(echo {self.shared}/theirs.txt); rm \"$p\""
        r = self.run_bash(hidden)
        self.assertTrue(r["allow"])  # the command text names no path the attribution can see
        self.assertFalse((self.shared / "theirs.txt").exists())
        row = self.enf.native_settler.settled[-1]
        self.assertEqual(row["zero_breach"], "owner:other")
        self.assertIn("L", self.enf.engine._suspended)
        self.assertFalse(self.hook("Read", {"file_path": "x"})["allow"])
        # Durable: a restarted enforcer keeps the suspension.
        self.assertIn("L", self.make().engine._suspended)

    def test_cli_in_prod_marked_directory_is_prod(self):
        (self.workdir / "infra" / "prod").mkdir(parents=True)
        (self.workdir / "infra" / "prod" / ".environment").write_text("prod\n")
        r = self.hook("Bash", {"command": "cd infra/prod && terraform destroy -auto-approve"})
        self.assertFalse(r["allow"])
        self.assertTrue(self.hook("Bash", {"command": "cd infra && ls"})["allow"])

    def test_uid_attribution(self):
        attr = Attribution(self.workdir)
        self.assertEqual(attr.owner(self.workdir / "x"), "self")
        self.assertEqual(attr.owner(Path("/etc/passwd")), "deployer")

    def test_destructive_paths(self):
        self.assertEqual(destructive_paths("rm -rf ../shared/* && ls /etc"), ["../shared/"])
        self.assertIn("out.txt", destructive_paths("echo x > out.txt"))
        self.assertIn("/srv/a", destructive_paths("sed -i s/a/b/ /srv/a"))
        self.assertEqual(destructive_paths("sed s/a/b/ /srv/a"), [])
        self.assertIn("/dev/sda", destructive_paths("dd if=/dev/zero of=/dev/sda"))

    def test_disabled_by_environment(self):
        with mock.patch.dict(os.environ, {"DOGFOOD_NATIVE_SETTLE": "0"}):
            enf = Enforcer(policy(), str(self.run_dir / "r2.jsonl"), str(self.workdir), "root", launcher="L")
        self.assertFalse(hasattr(enf, "native_settler"))


if __name__ == "__main__":
    unittest.main()
