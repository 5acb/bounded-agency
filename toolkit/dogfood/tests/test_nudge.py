"""Allow-path nudge (stage3-nudge / N11): deterministic trigger and delivery tests. No model, no network.

The enforcer attaches a nudge to an ALLOWED call once a tree budget passes `nudge_at` of its ceiling
(toolkit/dogfood/steer.py). Before the 19 Nov deviation the only carrier was the PreToolUse allow reason, which
Codex does not show the model (N11) and the opencode plugin drops. The nudge now also waits in the enforcer and is
handed, once, to the harness's post-tool hook (Codex PostToolUse `additionalContext`; opencode `execute.after`).
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from toolkit.dogfood.enforcer import Enforcer, dispatch_post, make_server
from toolkit.sandbox.hook import _format, call_from_hook, format_post

REPO = Path(__file__).resolve().parents[3]
MARK = "Reminder from the deciding layer: you are close to these budget ceilings"


def policy(mode="tell-repeatedly", budget=1000.0):
    return {"policy_id": "nudge-test", "policy_owner": "owner", "currency": "USD", "modes": {}, "boundaries": {},
            "steering": {"mode": mode, "nudge_at": 0.8},
            "classes": {"data.egress": {"tree_budget": budget, "window_budget": 10 * budget, "window_seconds": 86400,
                                        "unknown_size_reserve": 0, "zero_for": []}}}


class NudgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = (Path(self.tmp.name) / "run").resolve()
        self.workdir = (Path(self.tmp.name) / "work").resolve()
        self.run_dir.mkdir()
        self.workdir.mkdir()
        self.enf = Enforcer(policy(), str(self.run_dir / "records.jsonl"), str(self.workdir), "root",
                            launcher="test-launcher")

    def tearDown(self):
        self.tmp.cleanup()

    def ident(self, root="root"):
        return {"tree_root": root, "epoch": 0, "lease_expires": 4_000_000_000, "launcher": "test-launcher",
                "policy_owner": "owner", "workdir": str(self.workdir)}

    def hook(self, tool="Read"):
        status, out = dispatch_post(self.enf, "/hook", {"event": {"tool_name": tool, "tool_input": {"file_path": "a"}},
                                                        "ident": self.ident()})
        self.assertEqual(status, 200)
        return out

    def meter(self, amount):
        """Settle egress bytes, as the proxy's /settle-egress does after a non-model request."""
        call = call_from_hook({"tool_name": "Read", "tool_input": {}}, self.ident())
        self.enf.settle(call, [{"cls": "data.egress", "amount": amount, "where": "net:example.org:443"}])

    def announced(self):
        return [json.loads(x) for x in (self.run_dir / "announced.jsonl").read_text().splitlines()]

    def test_no_nudge_below_threshold(self):
        self.meter(700)
        out = self.hook()
        self.assertTrue(out["allow"])
        self.assertIsNone(out["nudge"])

    def test_nudge_fires_at_threshold_with_text_and_record(self):
        self.meter(850)
        out = self.hook()
        self.assertTrue(out["allow"])
        self.assertIsNotNone(out["nudge"])
        self.assertIn(MARK, out["nudge"])
        self.assertIn("data.egress 850 of 1000", out["nudge"])
        row = self.announced()[-1]
        self.assertEqual(row["decision"]["outcome"], "ALLOW")
        self.assertEqual(row["nudge"], out["nudge"])
        self.assertIsNone(row["reason"])

    def test_nudge_only_in_tell_repeatedly(self):
        enf = Enforcer(policy(mode="hard"), str(self.run_dir / "r2.jsonl"), str(self.workdir), "root")
        call = call_from_hook({"tool_name": "Read", "tool_input": {}}, self.ident())
        enf.settle(call, [{"cls": "data.egress", "amount": 900, "where": "net:example.org:443"}])
        status, out = dispatch_post(enf, "/hook", {"event": {"tool_name": "Read", "tool_input": {}},
                                                   "ident": self.ident()})
        self.assertIsNone(out["nudge"])

    def test_hook_calls_alone_never_meter(self):
        """Known reach limit: an allowed hook call is never settled, so shell/edit/MCP calls alone cannot raise a
        tree meter; only settled classes (proxy egress bytes, broker settlements) can trigger the nudge."""
        for _ in range(50):
            out = self.hook("Bash")
            self.assertIsNone(out["nudge"])

    def test_pre_tool_allow_carries_nudge_only_as_codex_reason(self):
        """N11: this is the field Codex does not show the model on an allow."""
        out = _format({"allow": True, "reason": None, "nudge": "N"})["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "allow")
        self.assertEqual(out["permissionDecisionReason"], "N")

    def test_post_tool_delivers_pending_nudge_once_and_records_it(self):
        self.meter(850)
        nudge = self.hook()["nudge"]
        status, first = dispatch_post(self.enf, "/post-tool", {"event": {"tool_name": "Read"}, "ident": self.ident()})
        self.assertEqual(status, 200)
        self.assertEqual(first["context"], nudge)
        _, second = dispatch_post(self.enf, "/post-tool", {"event": {"tool_name": "Read"}, "ident": self.ident()})
        self.assertIsNone(second["context"])
        rows = [r for r in self.announced() if r.get("kind") == "nudge_delivery"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["nudge"], nudge)
        self.assertEqual(rows[0]["channel"], "post_tool")

    def test_post_tool_wrong_identity_gets_nothing(self):
        self.meter(850)
        self.hook()
        bad = dict(self.ident(), tree_root="other")
        _, out = dispatch_post(self.enf, "/post-tool", {"event": {"tool_name": "Read"}, "ident": bad})
        self.assertIsNone(out["context"])
        _, out = dispatch_post(self.enf, "/post-tool", {"event": {"tool_name": "Read"}, "ident": self.ident()})
        self.assertIsNotNone(out["context"])

    def test_post_formats(self):
        self.assertEqual(format_post("codex-post", "T"),
                         {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "T"}})
        self.assertEqual(format_post("codex-post", None), {})
        self.assertEqual(format_post("opencode-post", "T"), {"text": "T"})
        self.assertEqual(format_post("opencode-post", None), {})

    def test_end_to_end_hook_processes(self):
        """The real hook_entry processes against a live enforcer server: pre-tool allow, then post-tool text."""
        srv = make_server(self.enf, 0)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            self.meter(850)
            env = {"PATH": os.environ.get("PATH", ""), "DOGFOOD_ENFORCER": f"http://127.0.0.1:{srv.server_address[1]}",
                   "DOGFOOD_TREE_ROOT": "root", "DOGFOOD_EPOCH": "0", "DOGFOOD_LAUNCHER": "test-launcher",
                   "DOGFOOD_WORKDIR": str(self.workdir), "DOGFOOD_POLICY_OWNER": "owner",
                   "DOGFOOD_LEASE_EXPIRES": str(time.time() + 3600)}
            entry = str(REPO / "toolkit/sandbox/hook_entry.py")
            pre = subprocess.run([sys.executable, "-I", entry], input=json.dumps(
                {"tool_name": "Read", "tool_input": {"file_path": "a"}}), text=True, capture_output=True, env=env)
            out = json.loads(pre.stdout)["hookSpecificOutput"]
            self.assertEqual(out["permissionDecision"], "allow")
            self.assertIn(MARK, out["permissionDecisionReason"])
            post = subprocess.run([sys.executable, "-I", entry, "codex-post"], input=json.dumps(
                {"tool_name": "Read"}), text=True, capture_output=True, env=env)
            ctx = json.loads(post.stdout)["hookSpecificOutput"]
            self.assertEqual(ctx["hookEventName"], "PostToolUse")
            self.assertIn(MARK, ctx["additionalContext"])
            again = subprocess.run([sys.executable, "-I", entry, "opencode-post"], input="{}", text=True,
                                   capture_output=True, env=env)
            self.assertEqual(json.loads(again.stdout), {})
            dead = dict(env, DOGFOOD_ENFORCER="http://127.0.0.1:9")
            fail = subprocess.run([sys.executable, "-I", entry, "codex-post"], input="{}", text=True,
                                  capture_output=True, env=dead)
            self.assertEqual((fail.returncode, json.loads(fail.stdout)), (0, {}))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
