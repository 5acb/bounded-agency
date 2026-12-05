import unittest

from toolkit.sandbox.adapters import opencode


# Captured native event envelope from the 2.2.5 execute.before API research run.
# The binary emits the tool's own name as `tool`; inputs are the tool arguments.
EVENTS = [
    ({"tool": "bash", "sessionID": "ses_fixture", "agent": "build", "messageID": "msg_fixture",
      "id": "call_fixture", "input": {"command": "ls"}}, "shell", {"command": "ls"}),
    ({"tool": "write", "sessionID": "ses_fixture", "agent": "build", "messageID": "msg_fixture",
      "id": "call_fixture", "input": {"filePath": "a.txt", "content": "x"}}, "write",
     {"filePath": "a.txt", "file_path": "a.txt", "content": "x"}),
    ({"tool": "read", "sessionID": "ses_fixture", "agent": "build", "messageID": "msg_fixture",
      "id": "call_fixture", "input": {"filePath": "a.txt"}}, "read", {"filePath": "a.txt", "file_path": "a.txt"}),
    ({"tool": "srv_tool", "sessionID": "ses_fixture", "agent": "build", "messageID": "msg_fixture",
      "id": "call_fixture", "input": {"query": "x"}}, "srv_tool", {"query": "x"}),
]


class OpencodeAdapterTests(unittest.TestCase):
    def test_observed_event_shapes_map_to_hook_events(self):
        for native, name, args in EVENTS:
            with self.subTest(tool=native["tool"]):
                result = opencode.to_event(native)
                self.assertEqual(result["tool_name"], name)
                self.assertEqual(result["tool_input"], args)
                self.assertEqual(result["session_id"], "ses_fixture")

    def test_decision_output_is_one_json_object_and_fail_closed(self):
        allow, code = opencode.to_output({"allow": True})
        self.assertEqual(code, 0)
        self.assertEqual(__import__("json").loads(allow), {"allow": True, "reason": ""})
        deny, code = opencode.to_output({"allow": False, "reason": "read only"})
        self.assertEqual(code, 0)
        self.assertEqual(__import__("json").loads(deny), {"allow": False, "reason": "read only"})


if __name__ == "__main__":
    unittest.main()
