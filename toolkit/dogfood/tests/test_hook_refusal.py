"""WP1 hook-log: refusals the hook makes on its own reach the run records (dogfood README:112)."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, make_server
from toolkit.engine.engine import verify_chain

REPO = Path(__file__).resolve().parents[3]
ENTRY = REPO / "toolkit" / "sandbox" / "hook_entry.py"
EVENT = {"tool_name": "Bash", "tool_input": {"command": "ls"}}


def policy():
    return {"policy_id": "test", "policy_owner": "owner", "currency": "USD", "classes": {},
            "modes": {}, "boundaries": {}, "steering": {"mode": "tell-repeatedly", "nudge_at": 0.8}}


def hook_refusals(records):
    return [r for r in records if r["kind"] == "decision" and r["body"].get("source") == "hook"]


class HookRefusalLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        (self.run / "work").mkdir(parents=True)
        self.spool = self.run / "hook-refusals.spool.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def enforcer(self):
        return Enforcer(policy(), str(self.run / "records.jsonl"), str(self.run / "work"), "root")

    def hook(self, stdin, *args, enforcer_url=""):
        env = {k: v for k, v in os.environ.items() if not k.startswith("DOGFOOD_")}
        env.update({"DOGFOOD_HOOK_SPOOL": str(self.spool), "DOGFOOD_TREE_ROOT": "root"})
        if enforcer_url:
            env["DOGFOOD_ENFORCER"] = enforcer_url
        return subprocess.run([sys.executable, "-I", str(ENTRY), *args], input=stdin, text=True,
                              capture_output=True, env=env, timeout=30)

    def spooled(self):
        return self.spool.read_text().splitlines() if self.spool.exists() else []

    def assert_deny(self, result):
        out = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")

    def test_unreachable_enforcer_refusal_is_spooled_then_chained_at_start(self):
        result = self.hook(json.dumps(EVENT), enforcer_url="http://127.0.0.1:9")
        self.assert_deny(result)
        self.assertEqual(len(self.spooled()), 1)
        enf = self.enforcer()
        self.assertEqual(enf.ingest_hook_spool(self.spool), 1)
        self.assertFalse(self.spool.exists())
        records = [json.loads(x) for x in (self.run / "records.jsonl").read_text().splitlines()]
        refusals = hook_refusals(records)
        self.assertEqual(len(refusals), 1)
        body = refusals[0]["body"]
        self.assertEqual((body["outcome"], body["rule"], body["spooled"], body["tool_name"]), ("DENY", 1, True, "Bash"))
        self.assertIn("engine.unavailable", body["message"]["reason"])
        self.assertTrue(verify_chain(records))
        self.assertEqual(self.enforcer().written, len(records))  # the chain restores with the new rows

    def test_unset_enforcer_refusal_is_spooled(self):
        result = self.hook(json.dumps(EVENT))
        self.assert_deny(result)
        rows = [json.loads(x) for x in self.spooled()]
        self.assertEqual(len(rows), 1)
        self.assertIn("hook.failure (RuntimeError)", rows[0]["reason"])

    def test_bad_event_refusal_reaches_a_live_enforcer(self):
        enf = self.enforcer()
        server = make_server(enf, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}"
            self.assert_deny(self.hook("not json", enforcer_url=url))
            self.assertEqual(self.hook("{}", "nosuchharness", enforcer_url=url).returncode, 1)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(self.spooled(), [])
        records = [json.loads(x) for x in (self.run / "records.jsonl").read_text().splitlines()]
        reasons = [r["body"]["message"]["reason"] for r in hook_refusals(records)]
        self.assertEqual(len(reasons), 2)
        self.assertTrue(any("JSONDecodeError" in r for r in reasons))
        self.assertTrue(any("hook.failure" in r for r in reasons))
        self.assertTrue(verify_chain(records))


class ContainerSpoolTests(unittest.TestCase):
    def test_agent_mounts_the_spool_and_down_chains_it(self):
        from toolkit.dogfood import container
        with tempfile.TemporaryDirectory() as d:
            run = Path(d)
            args = container.render_agent_run(name="agent", network="net", workdir=run, repo=REPO,
                                               codex_state=run, opencode_state=run, ca_path=run / "ca.pem",
                                               env={}, hook_spool_dir=run / "hook-spool")
            self.assertIn(f"{(run / 'hook-spool').resolve()}:/run/dogfood/hook-spool:rw", args)
            (run / "hook-spool").mkdir()
            (run / "work").mkdir()
            (run / "effective-policy.json").write_text(json.dumps(policy()))
            row = {"reason": "DENY by the deciding layer, rule 1: engine.unavailable.", "harness": "codex",
                   "tool_name": "Bash", "tree_root": "root", "ts": 1.0}
            (run / "hook-spool" / "hook-refusals.spool.jsonl").write_text(json.dumps(row) + "\n")
            dead = subprocess.Popen([sys.executable, "-c", "pass"])
            dead.wait()
            st = {"enforcer": {"pid": dead.pid}, "workdir": str(run / "work"), "env": {"DOGFOOD_TREE_ROOT": "root"}}
            self.assertEqual(container.ingest_hook_spool_offline(run, st), 1)
            records = [json.loads(x) for x in (run / "records.jsonl").read_text().splitlines()]
            self.assertEqual(len(hook_refusals(records)), 1)
            self.assertTrue(verify_chain(records))


if __name__ == "__main__":
    unittest.main()
