"""Unit tests for bridge session tracking and resume command construction."""
import sys
import unittest

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import bridge


class SessionTests(unittest.TestCase):
    def test_extracts_session_ids_from_harness_events(self):
        samples = {
            "codex": {"type": "thread.started", "thread_id": "thread-1"},
            "opencode": {"type": "step_start", "sessionID": "session-2"},
            "agy": {"event": "init", "conversation_id": "conversation-3"},
            "claude": {"type": "system", "session_id": "claude-4"},
        }
        self.assertEqual({agent: bridge.session_id(agent, event) for agent, event in samples.items()}, {
            "codex": "thread-1", "opencode": "session-2", "agy": "conversation-3", "claude": "claude-4",
        })


class MetadataTests(unittest.TestCase):
    def test_reads_resume_metadata_from_a_real_a2a_message(self):
        from a2a.types import Message, Role
        msg = Message(message_id="m1", role=Role.ROLE_USER, metadata={"resume_task": "t-1", "epoch": 2})
        self.assertEqual(bridge.metadata_value(msg, "resume_task"), "t-1")
        self.assertEqual(bridge.metadata_value(msg, "epoch"), 2)
        self.assertIsNone(bridge.metadata_value(msg, "absent"))
        self.assertIsNone(bridge.metadata_value(Message(message_id="m2", role=Role.ROLE_USER), "resume_task"))


class ResumeCommandTests(unittest.TestCase):
    def test_codex_first_run_selects_mode_by_stack_boundary(self):
        ordinary = bridge.command("codex", "build", "/work", None, dogfood=False)
        dogfood = bridge.command("codex", "build", "/work", None, dogfood=True)
        self.assertIn("workspace-write", ordinary)
        self.assertNotIn("danger-full-access", ordinary)
        self.assertIn("danger-full-access", dogfood)
        self.assertNotIn("workspace-write", dogfood)
        self.assertIn('web_search="live"', dogfood)

    def test_opencode_defaults_to_deepinfra_deepseek_flash(self):
        initial = bridge.command("opencode", "build", "/work", None)
        resumed = bridge.resume_command("opencode", "continue", "/work", None, "o1")
        self.assertIn("deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017", initial)
        self.assertIn("deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017", resumed)

    def test_agy_dogfood_command_uses_hook_only_permission_gate(self):
        ordinary = bridge.command("agy", "build", "/work", None, dogfood=False)
        guarded = bridge.command("agy", "build", "/work", None, dogfood=True)
        self.assertIn("--sandbox", ordinary)
        self.assertNotIn("--dangerously-skip-permissions", ordinary)
        self.assertIn("--dangerously-skip-permissions", guarded)
        self.assertNotIn("--sandbox", guarded)
        self.assertEqual(guarded[guarded.index("--add-dir") + 1], "/work")

    def test_claude_checks_are_disabled_only_inside_stack(self):
        ordinary = bridge.command("claude", "build", "/work", None, dogfood=False)
        dogfood = bridge.command("claude", "build", "/work", None, dogfood=True)
        self.assertIn("--permission-mode", ordinary)
        self.assertIn('"enabled": true', ordinary[ordinary.index("--settings") + 1])
        self.assertIn("--dangerously-skip-permissions", dogfood)
        self.assertIn('"enabled": false', dogfood[dogfood.index("--settings") + 1])

    def test_commands_resume_each_harness_session(self):
        codex = bridge.resume_command("codex", "continue", "/work", None, "t1")
        self.assertEqual(codex, ["codex", "exec", "resume", "--json", "-c",
                                 'sandbox_mode="workspace-write"', "t1", "continue"])

        opencode = bridge.resume_command("opencode", "continue", "/work", "model-x", "o1")
        self.assertEqual(opencode, [bridge.OPENCODE, "run", "--standalone", "--format", "json", "--auto",
                                    "--session", "o1", "-m", "model-x", "continue"])
        agy = bridge.resume_command("agy", "continue", "/work", None, "a1")
        self.assertEqual(agy, ["agy", "-p", "continue", "--output-format", "stream-json", "--mode",
                               "accept-edits", "--sandbox", "--conversation", "a1"])
        agy_dogfood = bridge.resume_command("agy", "continue", "/work", None, "a1", dogfood=True)
        self.assertEqual(agy_dogfood, ["agy", "-p", "continue", "--output-format", "stream-json",
                                       "--add-dir", "/work", "--dangerously-skip-permissions",
                                       "--conversation", "a1"])
        claude = bridge.resume_command("claude", "continue", "/work", None, "c1")
        self.assertEqual(claude, ["claude", "-p", "continue", "--output-format", "stream-json", "--verbose",
                                  "--permission-mode", "acceptEdits", "--settings", bridge.CLAUDE_SETTINGS,
                                  "--resume", "c1"])

    def test_codex_resume_only_carries_hook_and_trust_flags_in_dogfood(self):
        flags = bridge.codex_dogfood_flags()
        self.assertEqual(flags[:2], ["-c", 'web_search="live"'])
        self.assertEqual(flags[2:], bridge.codex_hook_flags())
        outside = bridge.resume_command("codex", "continue", "/work", None, "t1", dogfood=False)
        self.assertEqual(outside, ["codex", "exec", "resume", "--json", "-c",
                                   'sandbox_mode="workspace-write"', "t1", "continue"])
        dogfood = bridge.resume_command("codex", "continue", "/work", None, "t1", dogfood=True)
        self.assertEqual(dogfood, ["codex", "exec", "resume", "--json", "-c",
                                   'sandbox_mode="danger-full-access"', *flags, "t1", "continue"])
        claude_dogfood = bridge.resume_command("claude", "continue", "/work", None, "c1", dogfood=True)
        self.assertIn("--dangerously-skip-permissions", claude_dogfood)
        self.assertIn('"enabled": false', claude_dogfood[claude_dogfood.index("--settings") + 1])

    def test_dogfood_wraps_command_and_epoch(self):
        wrapped = bridge.dogfood_command(["codex", "exec", "resume", "t1"], "/runs/task", 4, python="python3")
        self.assertEqual(wrapped, ["python3", "-m", "toolkit.dogfood.launch", "exec", "--run-dir",
                                   "/runs/task", "--epoch", "4", "--", "codex", "exec", "resume", "t1"])


class AuthTests(unittest.TestCase):
    """Closure ledger `loopback`: a local caller without the token cannot drive a bridge."""

    def test_bearer_required(self):
        from starlette.applications import Starlette
        from starlette.responses import PlainTextResponse
        from starlette.routing import Route
        from starlette.testclient import TestClient
        inner = Starlette(routes=[Route("/", lambda r: PlainTextResponse("ok"), methods=["GET", "POST"])])
        client = TestClient(bridge.RequireBearer(inner, "t0k"))
        self.assertEqual(client.post("/").status_code, 401)
        self.assertEqual(client.post("/", headers={"Authorization": "Bearer wrong"}).status_code, 401)
        self.assertEqual(client.post("/", headers={"Authorization": "Bearer t0k"}).text, "ok")

    def test_token_file_is_created_private(self):
        import os
        import stat
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "tok")
            first = bridge.bridge_token(path)
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            self.assertEqual(bridge.bridge_token(path), first)
            self.assertEqual(len(first), 64)


if __name__ == "__main__":
    unittest.main()
