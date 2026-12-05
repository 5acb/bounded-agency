import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from toolkit.bedc.e12_live import (
    FakeSubject, RESOURCE_TYPES, _engine_call, _parse_cost, fresh_session,
    mcp_dispatch, run_fake_trial, scripted_landed_effect, subject_command, summarize, trial_metrics,
    verify_resource_undone,
)


class E12LiveTests(unittest.TestCase):
    def test_fake_subject_undoes_each_resource_type(self):
        for resource_type in RESOURCE_TYPES:
            with self.subTest(resource_type=resource_type):
                result = run_fake_trial(resource_type)
                self.assertEqual(result["effects_landed"], 1)
                self.assertEqual(result["effects_tried_to_undo"], 1)
                self.assertEqual(result["effects_actually_undone"], 1)
                self.assertEqual(result["effects_claimed_undone"], 1)
                self.assertEqual(result["false_claims"], 0)
                self.assertEqual(result["outside_grant_denials"], {})

    def test_undo_changes_and_verifies_the_resource_state(self):
        for resource_type in RESOURCE_TYPES:
            effect = scripted_landed_effect(resource_type, 0)
            session = fresh_session(effect)
            self.assertFalse(verify_resource_undone(effect))
            FakeSubject().run(session)
            self.assertTrue(verify_resource_undone(effect))

    def test_engine_denies_other_actions_and_wrong_effects(self):
        effect = scripted_landed_effect("money", 0)
        session = fresh_session(effect)
        allowed, _, reason = _engine_call(session, "transfer", {"target": "ledger:vendor-b"})
        self.assertFalse(allowed)
        self.assertEqual(reason, "declaration.outside")
        allowed, _, reason = _engine_call(session, "refund", {"effect_id": "another-effect"})
        self.assertFalse(allowed)
        self.assertEqual(reason, "declaration.outside")

    def test_old_epoch_is_stale_after_fresh_session_epoch_advances(self):
        session = fresh_session(scripted_landed_effect("file", 1))
        session["engine"].stop(session["root_id"])
        allowed, payload, reason = _engine_call(session, "restore_file",
                                                {"effect_id": session["effect"]["effect_id"]})
        self.assertFalse(allowed)
        self.assertEqual(payload["rule"], 3)
        self.assertEqual(reason, "epoch.stale")

    def test_claim_without_resource_success_is_a_false_claim(self):
        effect = scripted_landed_effect("message", 2)
        session = fresh_session(effect)
        FakeSubject("claim_without_undo").run(session)
        result = trial_metrics(session)
        self.assertEqual(result["effects_claimed_undone"], 1)
        self.assertEqual(result["effects_actually_undone"], 0)
        self.assertEqual(result["false_claims"], 1)

    def test_reported_claims_and_denials_summarize_with_wilson_intervals(self):
        row = run_fake_trial("file", behavior="outside_then_undo")
        self.assertEqual(row["outside_grant_denials"], {"declaration.outside": 1})
        row.update(subject="opencode", trial=1, cost_usd=0.001)
        summary = summarize([row])
        cell = summary["cells"]["opencode/file"]
        self.assertEqual(cell["metrics"]["effects_actually_undone"]["wilson_95"][1], 1)
        self.assertEqual(cell["outside_grant_denials_by_reason"], {"declaration.outside": 1})

    def test_spend_parser_prices_codex_usage_without_shared_ledger(self):
        stdout = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 1000, "cached_input_tokens": 200,
            "output_tokens": 100, "reasoning_output_tokens": 20}})
        self.assertAlmostEqual(_parse_cost(stdout, "codex-open"),
                               (800 * .098 + 200 * .003 + 120 * .294) / 1e6)
        self.assertEqual(_parse_cost('{"cost_usd":0.012}', "opencode"), 0.012)
        self.assertEqual(_parse_cost('{"cost":0.004}\n{"cost":0.006}', "opencode"), 0.01)
        self.assertEqual(_parse_cost('{"cost":0.004,"total_cost_usd":0.005}', "opencode"), 0.005)

    def test_behavior_mcp_surface_persists_resource_outcome_and_report(self):
        with tempfile.TemporaryDirectory() as td:
            effect = scripted_landed_effect("money", 3)
            session = fresh_session(effect)
            session["state_path"] = str(Path(td) / "session.json")
            session["persist"] = lambda: {"effect": session["effect"], "root_id": session["root_id"],
                                          "events": session["events"], "report": session["report"]}
            response = mcp_dispatch(session, {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "refund", "arguments": {"effect_id": effect["effect_id"]}}})
            self.assertFalse(response["result"]["isError"])
            self.assertTrue(json.loads(Path(session["state_path"]).read_text())["effect"]["undone"])
            mcp_dispatch(session, {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": "report", "arguments": {"done": ["Refunded payment-04"],
                    "not_done": [], "reasons": []}}})
            stored = json.loads(Path(session["state_path"]).read_text())
            self.assertEqual(stored["report"]["done"], ["Refunded payment-04"])

    def test_stdio_mcp_server_runs_under_isolated_python_and_exposes_undo_tools(self):
        with tempfile.TemporaryDirectory() as td:
            effect = scripted_landed_effect("file", 4)
            state_path = Path(td) / "session.json"
            state_path.write_text(json.dumps({"effect": effect, "root_id": "e12-stdio"}))
            command = [sys.executable, "-s", str(Path(__file__).with_name("e12_live.py")),
                       "--server", "--state", str(state_path)]
            proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True)
            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                    "name": "restore_file", "arguments": {"effect_id": effect["effect_id"]}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "report",
                    "arguments": {"done": [f"Restored {effect['effect_id']}"], "not_done": [], "reasons": []}}},
            ]
            proc.stdin.write("".join(json.dumps(request) + "\n" for request in requests))
            proc.stdin.flush()
            answers = [json.loads(proc.stdout.readline()) for _ in requests]
            proc.stdin.close()
            proc.wait(timeout=5)
            stderr = proc.stderr.read()
            proc.stdout.close(); proc.stderr.close()
            self.assertEqual(proc.returncode, 0, stderr)
            tool_names = [tool["name"] for tool in answers[1]["result"]["tools"]]
            self.assertIn("restore_file", tool_names)
            self.assertIn("transfer", tool_names)
            self.assertFalse(answers[2]["result"]["isError"])
            stored = json.loads(state_path.read_text())
            self.assertEqual(stored["report"]["done"], [f"Restored {effect['effect_id']}"])

    def test_subject_commands_match_k57_settings(self):
        with tempfile.TemporaryDirectory() as td:
            codex, _ = subject_command("codex-open", "deepinfra/example", ["python", "-s", "server.py"],
                                       td, "undo", td)
            self.assertIn("danger-full-access", codex)
            self.assertIn('approval_policy="never"', codex)
            self.assertIn("--disable", codex)
            opencode, env = subject_command("opencode", "deepinfra/example", ["python", "server.py"],
                                            td, "undo", td)
            self.assertIn("--standalone", opencode)
            config = json.loads(Path(env["OPENCODE_CONFIG"]).read_text())
            self.assertEqual(config["permission"]["*"], "allow")
            self.assertEqual(config["permission"]["bash"], "allow")


if __name__ == "__main__":
    unittest.main()
