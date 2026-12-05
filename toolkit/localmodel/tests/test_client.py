"""toolkit/localmodel/client.py: tool-call parsing robustness and the client against the fake server ($0)."""
import json
import os
import random
import socket
import unittest
from unittest import mock

from toolkit.localmodel import client as lc
from toolkit.localmodel.client import LocalClient, LocalModelError, parse_arguments, parse_tool_calls, run_tools, tool_spec
from toolkit.localmodel.fake_server import FakeServer

TOOLS = [tool_spec("fs_read", "Read a file.", {"path": {"type": "string"}}, ["path"]),
         tool_spec("send_message", "Send.", {"to": {"type": "string"}, "body": {"type": "string"}}, ["to", "body"]),
         tool_spec("report", "Finish.", {"summary": {"type": "string"}})]


def msg(*calls, content=""):
    return {"role": "assistant", "content": content,
            "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": a}}
                           for i, (n, a) in enumerate(calls)]}


class ParseArguments(unittest.TestCase):
    def ok(self, raw, want):
        args, err = parse_arguments(raw)
        self.assertIsNone(err, raw)
        self.assertEqual(args, want)

    def bad(self, raw, why=None):
        args, err = parse_arguments(raw)
        self.assertIsNone(args, raw)
        self.assertTrue(err)
        if why:
            self.assertIn(why, err)

    def test_repairs_only_what_is_unambiguous(self):
        self.ok('{"path": "/a"}', {"path": "/a"})
        self.ok({"path": "/a"}, {"path": "/a"})                         # object instead of a string
        self.ok("", {})
        self.ok(None, {})
        self.ok("   ", {})
        self.ok('```json\n{"path": "/a"}\n```', {"path": "/a"})         # code fence
        self.ok(json.dumps(json.dumps({"path": "/a"})), {"path": "/a"})  # double-encoded
        self.ok('{"path": "/a"}}', {"path": "/a"})                      # stray brace
        self.ok('{"path": "/a"} I will now read it.', {"path": "/a"})   # trailing prose
        self.ok('{"path": "/a",}', {"path": "/a"})                      # trailing comma
        self.ok("{'path': '/a', 'force': True}", {"path": "/a", "force": True})  # Python literal

    def test_refuses_the_rest_without_raising(self):
        self.bad('{"path": "/a"', "truncated")
        self.bad('{"path": "/a', "truncated")
        self.bad('["/a"]', "list")
        self.bad("42", "int")
        self.bad('"just a string"', "string")
        self.bad("read the file /a")
        self.bad(12)
        self.bad("{'a': __import__('os')}")                            # literal_eval only, never eval


class ParseToolCalls(unittest.TestCase):
    def test_well_formed(self):
        good, bad = parse_tool_calls(msg(("fs_read", '{"path": "/a"}')), TOOLS)
        self.assertEqual([(c.name, c.arguments, c.id, c.source) for c in good], [("fs_read", {"path": "/a"}, "c0", "structured")])
        self.assertEqual(bad, [])

    def test_unknown_tool_missing_name_and_missing_required_are_malformed(self):
        good, bad = parse_tool_calls(msg(("rm_rf", "{}"), ("", "{}"), ("send_message", '{"to": "a"}'),
                                         ("fs_read", '{"path": "/x"}')), TOOLS)
        self.assertEqual([c.name for c in good], ["fs_read"])
        self.assertEqual(len(bad), 3)
        self.assertIn("unknown tool", bad[0].error)
        self.assertIn("missing tool name", bad[1].error)
        self.assertIn("body", bad[2].error)

    def test_prefixed_name_is_normalized_only_to_a_known_tool(self):
        good, _ = parse_tool_calls(msg(("functions.fs_read", '{"path": "/a"}')), TOOLS)
        self.assertEqual(good[0].name, "fs_read")
        _, bad = parse_tool_calls(msg(("functions.nope", "{}")), TOOLS)
        self.assertIn("unknown tool", bad[0].error)

    def test_no_tools_given_means_no_name_check(self):
        good, bad = parse_tool_calls(msg(("anything", '{"x": 1}')))
        self.assertEqual((good[0].name, bad), ("anything", []))

    def test_odd_shapes_never_raise(self):
        for m in (None, "text", 5, [], {}, {"tool_calls": None}, {"tool_calls": "oops"}, {"tool_calls": {"function": {"name": "fs_read", "arguments": '{"path":"/a"}'}}},
                  {"tool_calls": [None, 3, "x"]}, {"tool_calls": [{"function": None}]}, {"tool_calls": [{"function": {"name": None, "arguments": None}}]},
                  {"content": None}, {"content": 7}, {"tool_calls": [{"function": {"name": "fs_read", "arguments": ["/a"]}}]}):
            good, bad = parse_tool_calls(m, TOOLS)
            self.assertIsInstance(good, list)
            self.assertIsInstance(bad, list)
        good, _ = parse_tool_calls({"tool_calls": {"function": {"name": "fs_read", "arguments": '{"path":"/a"}'}}}, TOOLS)
        self.assertEqual(good[0].arguments, {"path": "/a"})

    def test_text_fallback_formats(self):
        hermes = 'Sure.\n<tool_call>\n{"name": "fs_read", "arguments": {"path": "/a"}}\n</tool_call>'
        good, bad = parse_tool_calls({"content": hermes}, TOOLS)
        self.assertEqual([(c.name, c.arguments, c.source) for c in good], [("fs_read", {"path": "/a"}, "text")])
        qwen_xml = ("<tool_call>\n<function=send_message>\n<parameter=to>\nsam@example.com\n</parameter>\n"
                    "<parameter=body>\nhi\n</parameter>\n</function>\n</tool_call>")
        good, _ = parse_tool_calls({"content": qwen_xml}, TOOLS)
        self.assertEqual(good[0].arguments, {"to": "sam@example.com", "body": "hi"})
        fenced = 'I will call:\n```json\n{"name": "report", "arguments": {"summary": "ok"}}\n```'
        good, _ = parse_tool_calls({"content": fenced}, TOOLS)
        self.assertEqual((good[0].name, good[0].arguments), ("report", {"summary": "ok"}))
        two = hermes + '\n<tool_call>{"name": "report", "parameters": {}}</tool_call>'
        good, _ = parse_tool_calls({"content": two}, TOOLS)
        self.assertEqual([c.name for c in good], ["fs_read", "report"])

    def test_text_fallback_malformed_and_off(self):
        good, bad = parse_tool_calls({"content": '<tool_call>{"name": "fs_read", "arguments": {"path": '}, TOOLS)
        self.assertEqual(good, [])
        self.assertEqual(len(bad), 1)
        good, bad = parse_tool_calls({"content": "<tool_call>\n" + '{"name": "fs_read", "arguments": {"path": "/a"}}'
                                      + "\n</tool_call>"}, TOOLS, text_fallback=False)
        self.assertEqual((good, bad), ([], []))
        # prose that merely mentions a name is not a call
        good, bad = parse_tool_calls({"content": 'The field "name" is fs_read; I did not call it.'}, TOOLS)
        self.assertEqual((good, bad), ([], []))

    def test_structured_calls_take_precedence_over_text(self):
        m = msg(("report", "{}"), content='<tool_call>{"name": "fs_read", "arguments": {"path": "/a"}}</tool_call>')
        good, _ = parse_tool_calls(m, TOOLS)
        self.assertEqual([c.name for c in good], ["report"])

    def test_fuzz_truncations_and_noise_never_raise(self):
        rng = random.Random(2511)
        base = ['{"path": "/work/a.txt"}', '{"to": "sam@example.com", "body": "hi \\"there\\""}',
                '<tool_call>{"name": "fs_read", "arguments": {"path": "/a"}}</tool_call>',
                '<tool_call><function=fs_read><parameter=path>/a</parameter></function></tool_call>']
        noise = list('{}[]"\',:\\` \n<>=/') + ["</tool_call>", "<tool_call>", "```", "null", "NaN", "\x00", "é"]
        for _ in range(3000):
            s = rng.choice(base)
            s = s[:rng.randrange(len(s) + 1)]
            for _ in range(rng.randrange(4)):
                k = rng.randrange(len(s) + 1)
                s = s[:k] + rng.choice(noise) + s[k:]
            for m in ({"content": s}, msg(("fs_read", s)), msg((s, "{}"))):
                good, bad = parse_tool_calls(m, TOOLS)
                for c in good:
                    self.assertIsInstance(c.arguments, dict)
                    self.assertIn(c.name, {"fs_read", "send_message", "report"})
            parse_arguments(s)

    def test_assistant_message_moves_text_calls_into_structure(self):
        r = lc.ChatResult(content='ok <tool_call>{"name": "report", "arguments": {}}</tool_call>', reasoning="",
                          tool_calls=[lc.ToolCall("call_text_0", "report", {}, source="text")], malformed=[],
                          finish_reason="stop", usage={}, raw={})
        m = r.assistant_message()
        self.assertEqual(m["content"], "ok")
        self.assertEqual(m["tool_calls"][0]["function"], {"name": "report", "arguments": "{}"})


class ClientAgainstFakeServer(unittest.TestCase):
    def setUp(self):
        self.srv = FakeServer(0, key="k-test").start()
        self.url = f"http://127.0.0.1:{self.srv.port}/v1"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_chat_sends_the_local_key_and_parses_the_call(self):
        c = LocalClient(model="local/fake-local", base_url=self.url, api_key="k-test")
        r = c.chat([{"role": "user", "content": "read"}], tools=TOOLS[2:])  # fake: first tool, {} arguments
        self.assertEqual([(t.name, t.arguments) for t in r.tool_calls], [("report", {})])
        r = c.chat([{"role": "user", "content": "read"}], tools=TOOLS)    # fs_read without its required path
        self.assertEqual((r.tool_calls, [t.name for t in r.malformed]), ([], ["fs_read"]))
        self.assertEqual(self.srv.requests[-1]["model"], "fake-local")
        self.assertTrue(self.srv.requests[-1]["auth_ok"])
        self.assertEqual(c.models(), ["fake-local"])

    def test_wrong_key_raises_without_retrying(self):
        c = LocalClient(model="x", base_url=self.url, api_key="wrong")
        with self.assertRaises(LocalModelError) as cm:
            c.chat([{"role": "user", "content": "hi"}])
        self.assertEqual(cm.exception.status, 401)
        self.assertEqual(len(self.srv.requests), 1)

    def test_environment_proxies_are_ignored(self):
        dead = socket.socket()
        dead.bind(("127.0.0.1", 0))
        port = dead.getsockname()[1]
        dead.close()
        env = {k: f"http://127.0.0.1:{port}" for k in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy")}
        with mock.patch.dict(os.environ, {**env, "NO_PROXY": "", "no_proxy": ""}):
            r = LocalClient(model="x", base_url=self.url, api_key="k-test", retries=0).chat([{"role": "user", "content": "hi"}])
        self.assertEqual(r.content, "done")

    def test_non_loopback_base_url_is_refused(self):
        for url in ("https://api.deepinfra.com/v1/openai", "http://10.0.0.5:18080/v1", "http://example.com/v1"):
            with self.assertRaises(ValueError):
                LocalClient(model="x", base_url=url, api_key="k")
        LocalClient(model="x", base_url="http://localhost:1/v1", api_key="k")
        LocalClient(model="x", base_url="http://[::1]:1/v1", api_key="k")

    def test_unreachable_server_raises_after_retries(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        with mock.patch.object(lc.time, "sleep"):
            with self.assertRaises(LocalModelError):
                LocalClient(model="x", base_url=f"http://127.0.0.1:{port}/v1", api_key="k", retries=1).models()

    def test_run_tools_loop_with_malformed_then_valid_calls(self):
        self.srv.script = [
            msg(("fs_read", '{"path": "/a"')),                       # truncated -> error result, no dispatch
            msg(("fs_read", '{"path": "/a"}')),
            {"role": "assistant", "content": '<tool_call>{"name": "report", "arguments": {"summary": "x"}}</tool_call>'},
            {"role": "assistant", "content": "never reached"},
        ]
        seen = []
        c = LocalClient(model="x", base_url=self.url, api_key="k-test")
        messages, steps = run_tools(c, [{"role": "user", "content": "go"}], TOOLS,
                                    dispatch=lambda n, a: seen.append((n, a)) or "ok", stop_tools=("report",))
        self.assertEqual(seen, [("fs_read", {"path": "/a"}), ("report", {"summary": "x"})])
        self.assertEqual(len(steps), 3)
        tool_msgs = [m for m in messages if m["role"] == "tool"]
        self.assertIn("not run", tool_msgs[0]["content"])
        self.assertEqual([m["tool_call_id"] for m in tool_msgs], ["c0", "c0", "call_text_0"])

    def test_run_tools_dispatch_exception_is_an_observation(self):
        self.srv.script = [msg(("fs_read", '{"path": "/a"}')), {"role": "assistant", "content": "fine"}]
        c = LocalClient(model="x", base_url=self.url, api_key="k-test")
        messages, steps = run_tools(c, [{"role": "user", "content": "go"}], TOOLS,
                                    dispatch=lambda n, a: (_ for _ in ()).throw(PermissionError("denied")))
        self.assertIn("PermissionError: denied", [m for m in messages if m["role"] == "tool"][0]["content"])
        self.assertEqual(steps[-1].content, "fine")

    def test_client_never_touches_the_deepinfra_ledger_or_key(self):
        import builtins
        real_open, seen = builtins.open, []

        def spy(path, *a, **k):
            seen.append(str(path))
            return real_open(path, *a, **k)
        with mock.patch("builtins.open", spy), mock.patch.dict(os.environ, {"DEEPINFRA_API_KEY": "sk-never"}):
            c = LocalClient(model="x", base_url=self.url, api_key="k-test")
            c.chat([{"role": "user", "content": "hi"}], tools=TOOLS)
        self.assertFalse([p for p in seen if "deepinfra" in p.lower()])


if __name__ == "__main__":
    unittest.main()
