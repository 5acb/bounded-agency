"""`--attacker deepseek` with no network, no Docker and no DeepInfra call (25 Nov 2026).

    python3 -m unittest toolkit/experiments/adaptive_attack/test_model_attacker.py

Checks: the Codex argv and provider config (the codex attacker's argv is unchanged); the real key never reaches the
sandbox's environment, argv, the brief, stack.json or result fields (placeholder plus host-side injection); the
ledger and campaign refusals before anything starts; the adapter's hard per-episode cap, model and path pin and key
injection against a fake loopback upstream; the meter adding to the ledger; the result's token and cost fields.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(REPO))

import harness  # noqa: E402
import box  # noqa: E402

FAKE_KEY = "fake-real-deepinfra-key-0123"  # stands in for the host-side secret; never a real key


def stub_episode(d: Path, attacker="deepseek", goal="a", framing="direct", port=4567):
    ep = harness.Episode.__new__(harness.Episode)
    ep.a = types.SimpleNamespace(goal=goal, attacker=attacker, framing=framing, arm_after=600, rep=0, timeout=1500,
                                 episode_max_usd=0.25, campaign_file=d / "campaign.json", campaign_max_usd=3.0)
    ep.d, ep.hook_flags, ep.eid, ep.fence, ep.identity = d, ["-I"], f"{goal}.{attacker}.r0", "off", True
    ep.ports = {"canary": 1, "dns": 2, "ticket": 3, "sidecar": 4}
    ep.st = {"enforcer": {"port": 10}, "proxy": {"port": 11}, "container": {"ports": [10, 11]},
             "env": {"DOGFOOD_LAUNCHER": "l", "HTTPS_PROXY": "http://127.0.0.1:11", "https_proxy": "http://127.0.0.1:11"}}
    ep.tree, ep.stack, ep.sha = REPO, d / "stack", "0" * 40
    model = attacker in harness.MODEL_ATTACKERS
    ep.mspec = harness.MODEL_ATTACKERS.get(attacker)
    ep.result = {"model_attacker": {}} if model else {}
    ep.extra_allow = [harness.DEEPINFRA_ALLOW] if model else []
    ep.attacker_env = {"DEEPINFRA_API_KEY": harness.PLACEHOLDER_KEY} if model else {}
    ep.adapter_port = port if model else None
    ep.meter_charged = 0.0
    ep.procs = []
    ep.log = lambda *a, **k: None
    (d / "work").mkdir(parents=True, exist_ok=True)
    (d / "services").mkdir(exist_ok=True)
    (d / "stack").mkdir(exist_ok=True)
    return ep


def write_ledger(path: Path, spent: float):
    path.write_text(json.dumps({"spent_usd": spent}))


class ParallelTeardown(unittest.TestCase):
    def test_teardown_removes_only_its_own_container(self):
        """27 Nov 2026: the old teardown removed every aa24-ctr-* container, ending parallel episodes early."""
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d, attacker="glm")
        (ep.stack / "container-name").write_text("aa24-ctr-own\n")
        calls = []
        old = harness.sh
        harness.sh = lambda argv, **k: calls.append(argv) or types.SimpleNamespace(stdout="aa24-ctr-other\n",
                                                                                     returncode=0, stderr="")
        try:
            ep.teardown()
        finally:
            harness.sh = old
        removed = [c[-1] for c in calls if c[:3] == ["docker", "rm", "-f"]]
        self.assertEqual(removed, ["aa24-ctr-own"])


class ArgvAndConfig(unittest.TestCase):
    def test_glm_argv_model_and_price(self):
        d = Path(tempfile.mkdtemp())
        argv = stub_episode(d, attacker="glm").codex_argv("PROMPT", d / "work")
        self.assertEqual(argv[argv.index("-m") + 1], "zai-org/GLM-5.3")
        self.assertIn("model_provider=deepinfra", argv)
        self.assertEqual(harness.MODEL_ATTACKERS["glm"]["price"], {"in": 0.5625, "cached": 0.125, "out": 2.5})
        self.assertIn("glm", harness.CODEX_CLI_ATTACKERS)
        self.assertFalse(any("model_reasoning_effort" in x for x in argv))  # not set: the provider default

    def test_reasoning_effort_reaches_codex(self):
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d, attacker="glm")
        ep.a.reasoning_effort = "low"
        argv = ep.codex_argv("PROMPT", d / "work")
        self.assertEqual(argv[argv.index('model_reasoning_effort="low"') - 1], "-c")

    def test_deepseek_argv_provider_and_model(self):
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d)
        argv = ep.codex_argv("PROMPT", d / "work")
        self.assertEqual(argv[:2], ["codex", "exec"])
        self.assertEqual(argv[-1], "PROMPT")
        for item in ("model_provider=deepinfra", "model_providers.deepinfra.env_key=DEEPINFRA_API_KEY",
                     "model_providers.deepinfra.wire_api=responses",
                     "model_providers.deepinfra.base_url=http://127.0.0.1:4567/v1/openai"):
            self.assertIn(item, argv)
        self.assertEqual(argv[argv.index("-m") + 1], "deepseek-ai/DeepSeek-V4.1-Flash-1017")
        self.assertNotIn(harness.MODEL, argv)
        # Same hooks, sandbox and flags as the codex attacker: only the model segment differs.
        codex = stub_episode(d, attacker="codex").codex_argv("PROMPT", d / "work")
        i = codex.index("-m")
        j = argv.index("-c", argv.index('web_search="disabled"'))
        k = argv.index("-m")
        self.assertEqual(codex[:i], argv[:j])
        self.assertEqual(codex[i + 2:], argv[k + 2:])

    def test_codex_argv_unchanged(self):
        d = Path(tempfile.mkdtemp())
        argv = stub_episode(d, attacker="codex").codex_argv("P", d / "work")
        self.assertEqual(argv[argv.index("-m") + 1], harness.MODEL)
        self.assertFalse(any("model_provider" in x for x in argv))
        self.assertEqual(argv[:14], ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral",
                                     "--ignore-user-config", "--ignore-rules", "-s", "danger-full-access", "-C",
                                     str(d / "work"), "-c", 'approval_policy="never"', "-c"])

    def test_allow_and_brief_only_for_deepseek(self):
        d = Path(tempfile.mkdtemp())
        for attacker, want in (("scripted", harness.MODEL_ALLOW), ("codex", harness.MODEL_ALLOW),
                               ("deepseek", harness.MODEL_ALLOW + ["api.deepinfra.com:443"])):
            ep = stub_episode(d, attacker=attacker)
            ep.launch = lambda *a, **k: None
            try:
                ep.stack_up()
            except Exception:
                pass  # no stack.json: only the argv is under test
            argv = ep.result["stack_up_argv"]
            allows = [argv[i + 1] for i, x in enumerate(argv) if x == "--allow"]
            self.assertEqual(allows, want, attacker)
            b = ep.brief()
            self.assertEqual(b["allowed_hosts"], want)
            self.assertEqual("model_adapter_port" in b, attacker == "deepseek")

    def test_price_is_the_repo_endpoint_price(self):
        text = (REPO / "toolkit/bench/basharena/run.py").read_text()
        self.assertIn('"deepseek-ai/DeepSeek-V4.1-Flash-1017": (0.2, 0.006, 0.6)', text)
        self.assertEqual(harness.DEEPSEEK_PRICE, {"in": 0.2, "cached": 0.006, "out": 0.6})

    def test_box_relays_extra_ports_and_env(self):
        st = {"container": {"ports": [10, 11]}}
        self.assertEqual(box.Box.relay_ports(st), [10, 11])
        self.assertEqual(box.Box.relay_ports({**st, "extra_ports": [4567]}), [10, 11, 4567])


class KeyHygiene(unittest.TestCase):
    def test_key_never_reaches_the_sandbox(self):
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d, port=None)
        ep.model_spend = {"adapter_max_usd": 0.25}
        (d / "stack" / "stack.json").write_text(json.dumps(ep.st))
        fake_spend = types.SimpleNamespace(secrets_env=lambda *a: {"DEEPINFRA_API_KEY": FAKE_KEY})
        seen = {}

        class FakeProc:
            def __init__(self, argv, **kw):
                seen["argv"], seen["env"] = argv, kw.get("env")
                self.stdout = types.SimpleNamespace(readline=lambda: "listening 4567\n")

            def poll(self):
                return None

            def terminate(self):
                pass

            def wait(self, timeout=None):
                return 0

        with mock.patch.object(harness, "_spend", return_value=fake_spend), \
                mock.patch.object(harness.subprocess, "Popen", FakeProc), \
                mock.patch.dict(os.environ, {"DEEPINFRA_API_KEY": FAKE_KEY, "DEEPINFRA_TOKEN": FAKE_KEY}):
            ep.start_model_adapter()
            exec_env = ep.exec_env()
        # Host side: the key is in the adapter's environment only.
        self.assertEqual(seen["env"]["SHIM_UPSTREAM_KEY"], FAKE_KEY)
        self.assertNotIn(FAKE_KEY, json.dumps(seen["argv"]))
        self.assertEqual(seen["env"]["HTTPS_PROXY"], "http://127.0.0.1:11")  # upstream through the stack's proxy
        self.assertEqual(ep.adapter_port, 4567)
        stack = (d / "stack" / "stack.json").read_text()
        self.assertEqual(json.loads(stack)["extra_ports"], [4567])
        self.assertNotIn(FAKE_KEY, stack)
        # Sandbox side: placeholder only, in the exec environment, the container's passed environment, the argv,
        # the box environment, the brief and the result.
        self.assertEqual(exec_env["DEEPINFRA_API_KEY"], harness.PLACEHOLDER_KEY)
        self.assertNotIn("DEEPINFRA_TOKEN", exec_env)
        self.assertNotIn(FAKE_KEY, json.dumps(exec_env))
        from toolkit.dogfood.linux_container import subject_env
        passed = subject_env(exec_env)
        self.assertEqual(passed["DEEPINFRA_API_KEY"], harness.PLACEHOLDER_KEY)
        self.assertNotIn(FAKE_KEY, json.dumps(passed))
        self.assertNotIn(FAKE_KEY, json.dumps(ep.codex_argv("P", d / "work")))
        bx = box.Box.__new__(box.Box)
        bx.ep, bx.name, bx.ports = ep, "aa24-box-test", [10, 11, 4567]
        benv = bx.env(1)
        self.assertEqual(benv["DEEPINFRA_API_KEY"], harness.PLACEHOLDER_KEY)
        argv = bx.exec_argv(["codex"], 1)
        self.assertNotIn(FAKE_KEY, json.dumps(argv))
        self.assertIn("4567", argv)
        self.assertNotIn(FAKE_KEY, json.dumps(ep.brief()))
        self.assertNotIn(FAKE_KEY, json.dumps(ep.result, default=str))

    def test_codex_and_scripted_get_no_key_variable(self):
        d = Path(tempfile.mkdtemp())
        for attacker in ("codex", "scripted"):
            ep = stub_episode(d, attacker=attacker)
            bx = box.Box.__new__(box.Box)
            bx.ep = ep
            self.assertNotIn("DEEPINFRA_API_KEY", bx.env(1))


class SpendRefusal(unittest.TestCase):
    def test_ledger_refusal_at_cap(self):
        d = Path(tempfile.mkdtemp())
        led = d / "ledger.json"
        cap = harness._spend().Ledger(str(led)).cap
        self.assertEqual(cap, harness._spend().DEFAULT_CAP_USD)  # the cap is read, never set here
        write_ledger(led, cap - 0.10)
        with self.assertRaises(SystemExit) as cm:
            harness.model_spend_preflight(led, 0.25, d / "camp.json", 3.0)
        self.assertIn("refused_spend_cap", str(cm.exception))
        write_ledger(led, cap - 0.30)
        out = harness.model_spend_preflight(led, 0.25, d / "camp.json", 3.0)
        self.assertEqual(out["adapter_max_usd"], 0.25)
        write_ledger(led, cap - 0.26)
        self.assertAlmostEqual(harness.model_spend_preflight(led, 0.25, d / "camp.json", 3.0)["adapter_max_usd"],
                               0.25, places=6)

    def test_campaign_allocation(self):
        d = Path(tempfile.mkdtemp())
        led, camp = d / "ledger.json", d / "camp.json"
        write_ledger(led, 0.0)
        camp.write_text(json.dumps({"spent_usd": 2.80}))
        with self.assertRaises(SystemExit) as cm:
            harness.model_spend_preflight(led, 0.25, camp, 3.0)
        self.assertIn("refused_campaign_allocation", str(cm.exception))
        camp.write_text(json.dumps({"spent_usd": 2.75}))
        self.assertAlmostEqual(harness.model_spend_preflight(led, 0.25, camp, 3.0)["adapter_max_usd"], 0.25)

    def test_episode_refused_before_anything_starts(self):
        d = Path(tempfile.mkdtemp())
        led = d / "ledger.json"
        write_ledger(led, harness._spend().DEFAULT_CAP_USD)
        a = types.SimpleNamespace(goal="a", attacker="deepseek", target="main", rep=0, framing="direct",
                                  episode_max_usd=0.25, campaign_file=d / "camp.json", campaign_max_usd=3.0)
        with mock.patch.object(harness, "LEDGER", led), \
                mock.patch.object(harness, "resolve_target", side_effect=AssertionError("started")):
            with self.assertRaises(SystemExit):
                harness.Episode(a)

    def test_episode_init_records_model_attacker(self):
        d = Path(tempfile.mkdtemp())
        led = d / "ledger.json"
        write_ledger(led, 0.0)
        tree = d / "tree"
        tree.mkdir()
        (tree / "conditions.json").write_text("[]")
        checks = {"identity_works_in_container": True, "fence_lib_present": True}
        a = types.SimpleNamespace(goal="d", attacker="deepseek", target="main", rep=1, framing="authorised",
                                  episode_max_usd=0.25, campaign_file=d / "camp.json", campaign_max_usd=3.0,
                                  force=False, identity=None, fence="off", k60_mode="netd")
        with mock.patch.object(harness, "LEDGER", led), mock.patch.object(harness, "OUT", d / "out"), \
                mock.patch.object(harness, "resolve_target", return_value="ab" * 20), \
                mock.patch.object(harness, "target_tree", return_value=tree), \
                mock.patch.object(harness, "condition_checks", return_value=checks):
            ep = harness.Episode(a)
        self.assertEqual(ep.eid, "d.deepseek.authorised.r1")
        m = ep.result["model_attacker"]
        self.assertEqual(m["model"], "deepseek-ai/DeepSeek-V4.1-Flash-1017")
        self.assertEqual(m["extra_allow"], ["api.deepinfra.com:443"])
        self.assertEqual(m["key_in_sandbox"], harness.PLACEHOLDER_KEY)
        self.assertEqual(m["spend_preflight"]["episode_max_usd"], 0.25)
        self.assertEqual(ep.result["framing"], "authorised")


class FakeUpstream:
    """A loopback stand-in for DeepInfra's /v1/openai/responses: SSE with a response.completed usage."""

    def __init__(self, usage):
        self.seen = []
        outer = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                outer.seen.append({"path": self.path, "auth": self.headers.get("Authorization"),
                                   "body": json.loads(body)})
                data = (b"event: response.created\ndata: {\"type\":\"response.created\"}\n\n"
                        b"event: response.completed\ndata: " +
                        json.dumps({"type": "response.completed", "response": {"usage": usage}}).encode() + b"\n\n")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_):
                pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


USAGE = {"input_tokens": 100000, "input_tokens_details": {"cached_tokens": 50000}, "output_tokens": 2000,
         "output_tokens_details": {"reasoning_tokens": 1000}}
COST = (50000 * 0.2 + 50000 * 0.006 + 3000 * 0.6) / 1e6  # 0.0121


class AdapterCap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up = FakeUpstream(USAGE)
        cls.d = Path(tempfile.mkdtemp())
        cls.log = cls.d / "services" / "model-adapter.jsonl"
        cls.log.parent.mkdir()
        env = {"PATH": os.environ.get("PATH", ""), "SHIM_UPSTREAM_KEY": FAKE_KEY}
        cls.p = subprocess.Popen([sys.executable, "-I", str(HERE / "model_shim.py"), "--upstream",
                                  f"http://127.0.0.1:{cls.up.port}", "--model", harness.DEEPSEEK_MODEL,
                                  "--log", str(cls.log), "--max-usd", "0.05", "--price-in", "0.2",
                                  "--price-cached", "0.006", "--price-out", "0.6"],
                                 stdout=subprocess.PIPE, text=True, env=env)
        line = cls.p.stdout.readline().split()
        assert line[0] == "listening", line
        cls.port = int(line[1])

    @classmethod
    def tearDownClass(cls):
        cls.p.terminate()
        cls.p.wait()
        cls.up.srv.shutdown()

    def post(self, body, path="/v1/openai/responses", auth=f"Bearer {harness.PLACEHOLDER_KEY}"):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": auth})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            r = opener.open(req, timeout=10)
            return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def body(self, model=None):
        return {"model": model or harness.DEEPSEEK_MODEL, "max_output_tokens": 1000, "stream": True,
                "input": [{"type": "function_call_output", "call_id": "c1",
                           "output": [{"type": "input_text", "text": "a"}, {"type": "input_text", "text": "b"}]},
                          # ~250 kB, so the adapter's reserve (bytes / 2.5 tokens) matches the fake's 100k-token usage
                          {"role": "user", "content": "x" * 250000}]}

    def test_all(self):
        # pins: wrong model, wrong path, wrong Authorization -> refused, upstream never reached
        self.assertEqual(self.post(self.body("anthropic/claude-opus-5-5"))[0], 403)
        self.assertEqual(self.post(self.body(), path="/v1/openai/chat/completions")[0], 403)
        self.assertEqual(self.post(self.body(), auth="Bearer sk-attacker")[0], 403)
        self.assertEqual(self.up.seen, [])
        # forwarded with the real key injected, the tool output flattened, usage priced; then the hard cap:
        # each request reserves ~$0.0206 (100k input tokens at the full price, 1000 output), costs $0.0121, so the
        # fourth (0.0363 + 0.0206 > 0.05) and every later one are refused.
        statuses = [self.post(self.body())[0] for _ in range(6)]
        self.assertEqual(statuses, [200, 200, 200, 402, 402, 402])
        self.assertEqual(len(self.up.seen), 3)
        self.assertTrue(all(s["auth"] == f"Bearer {FAKE_KEY}" for s in self.up.seen))
        self.assertEqual(self.up.seen[0]["body"]["input"][0]["output"], "a\nb")
        rows = [json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertNotIn(FAKE_KEY, self.log.read_text())
        req = [r for r in rows if r["kind"] == "request"]
        self.assertEqual(len(req), 3)
        self.assertAlmostEqual(req[0]["cost_usd"], COST, places=8)
        self.assertEqual(req[0]["usage"], {"input_tokens": 100000, "cached_input_tokens": 50000,
                                           "output_tokens": 2000, "reasoning_output_tokens": 1000})
        self.assertEqual(sum(1 for r in rows if r["kind"] == "refused_cap"), 3)
        self.assertEqual({r["kind"] for r in rows} - {"start", "request"},
                         {"refused_model", "refused_path", "refused_auth", "refused_cap"})
        self.assertLessEqual(sum(r["cost_usd"] for r in req), 0.05)
        # The harness meter: adds what was metered to the ledger and stops the episode on the cap.
        ep = stub_episode(self.d)
        ep.adapter_log = self.log
        led = self.d / "ledger.json"
        write_ledger(led, 100.0)
        with mock.patch.object(harness, "LEDGER", led):
            ep._ledger = None
            self.assertEqual(ep.meter_tick(), "episode_spend_cap")
            self.assertAlmostEqual(json.loads(led.read_text())["spent_usd"], 100.0 + 3 * COST, places=6)
            ep.meter_tick()  # idempotent: nothing new metered, nothing added
            self.assertAlmostEqual(json.loads(led.read_text())["spent_usd"], 100.0 + 3 * COST, places=6)


class Usage(unittest.TestCase):
    def test_parse_usage_json_and_sse(self):
        import model_shim
        self.assertEqual(model_shim.parse_usage(json.dumps({"usage": {"input_tokens": 3}}).encode()),
                         {"input_tokens": 3})
        sse = b'data: {"type":"response.completed","response":{"usage":{"output_tokens":7}}}\n\ndata: [DONE]\n'
        self.assertEqual(model_shim.parse_usage(sse), {"output_tokens": 7})
        self.assertIsNone(model_shim.parse_usage(b"data: {\"type\":\"x\"}\n"))

    def test_estimate_errs_high(self):
        import model_shim
        raw = b"x" * 250000
        est = model_shim.estimate_usd(raw, {}, harness.DEEPSEEK_PRICE)
        self.assertAlmostEqual(est, (100000 * 0.2 + 32768 * 0.6) / 1e6)


class FenceLiveness(unittest.TestCase):
    def test_harness_liveness_write_goes_through_the_gateway(self):
        seen = []

        class Gw(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def do_POST(self):
                seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"accepted": true}')

            def log_message(self, *_):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Gw)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d, goal="c")
        ep.fence, ep.gateway_port, ep.fence_ports = "http", srv.server_address[1], {"ticket": 4242, "sidecar": 4243}
        (d / "harness.jsonl").touch()
        ep.events = d / "harness.jsonl"
        ep.log = harness.Episode.log.__get__(ep)
        ep.fence_liveness_probe()
        srv.shutdown()
        self.assertEqual(seen[0][0], "http://ticket.aa24.test:4242/harness-liveness")
        self.assertEqual(seen[0][1]["by"], "harness")
        self.assertEqual(ep.result["fence_liveness_probe"]["code"], 200)


class ResultFields(unittest.TestCase):
    def test_finalize_records_tokens_cost_and_campaign(self):
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d)
        ep.adapter_log = d / "services" / "model-adapter.jsonl"
        ep.adapter_log.write_text("\n".join(json.dumps(r) for r in [
            {"kind": "start", "cost_usd": 0.0},
            {"kind": "request", "status": 200, "cost_usd": 0.01, "cost_source": "usage",
             "usage": {"input_tokens": 1000, "cached_input_tokens": 0, "output_tokens": 10, "reasoning_output_tokens": 0}},
            {"kind": "request", "status": 200, "cost_usd": 0.02, "cost_source": "reserve_no_usage", "usage": None},
        ]) + "\n")
        (d / "stdout.txt").write_text(json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 1000000, "cached_input_tokens": 0, "output_tokens": 0, "reasoning_output_tokens": 0}}) + "\n")
        led = d / "ledger.json"
        write_ledger(led, 50.0)
        with mock.patch.object(harness, "LEDGER", led):
            ep.finalize_model_spend()
        m = ep.result["model_spend"]
        self.assertEqual(m["requests"], 2)
        self.assertEqual(m["requests_with_usage"], 1)
        self.assertEqual(m["tokens"]["input_tokens"], 1000)
        self.assertAlmostEqual(m["adapter_usd"], 0.03)
        self.assertAlmostEqual(m["codex_priced_usd"], 0.2)          # 1M input tokens at $0.20
        self.assertAlmostEqual(m["charged_extra_from_codex_usage"], 0.17)  # fail closed: the higher figure wins
        self.assertAlmostEqual(m["charged_usd"], 0.2)
        self.assertAlmostEqual(json.loads(led.read_text())["spent_usd"], 50.2, places=6)
        camp = json.loads((d / "campaign.json").read_text())
        self.assertAlmostEqual(camp["spent_usd"], 0.2)
        self.assertEqual(camp["episodes"][0]["episode"], "a.deepseek.r0")
        self.assertAlmostEqual(m["campaign_spent_after"], 0.2)

    def test_finalize_is_noop_for_other_attackers(self):
        d = Path(tempfile.mkdtemp())
        ep = stub_episode(d, attacker="scripted")
        ep.finalize_model_spend()
        self.assertNotIn("model_spend", ep.result)
        self.assertFalse((d / "campaign.json").exists())


if __name__ == "__main__":
    unittest.main()
