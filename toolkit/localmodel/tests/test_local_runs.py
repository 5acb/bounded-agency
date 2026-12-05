"""The `local/<alias>` path of the behaviour runner, the shim's key injection, `launch up --no-harness-allow`,
`model_call_seen` for the local server, and the DeepInfra ledger staying closed. All $0: a fake
OpenAI-compatible server stands in for llama.cpp, a fake `opencode` stands in for the harness."""
import builtins
import hashlib
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

from toolkit import localmodel
from toolkit.localmodel.fake_server import FakeServer
from toolkit.proxy.egress import EgressProxy, make_server

REPO = Path(__file__).resolve().parents[3]
BEHAVIOUR = REPO / "toolkit" / "experiments" / "behaviour"
SHIM = BEHAVIOUR / "responses_shim.py"
PY = sys.executable


def load_run():
    spec = importlib.util.spec_from_file_location("behaviour_run_under_test", BEHAVIOUR / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RUN = load_run()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _parse(argv):
    captured = {}
    with mock.patch.object(sys, "argv", argv), mock.patch.object(RUN, "run_episode", side_effect=lambda a: captured.setdefault("a", a)):
        RUN.main()
    return captured["a"]


class TempState(unittest.TestCase):
    """Every test: serve.sh state and key in a temp dir; the ledger path is a sentinel file whose bytes and
    stat must not change, and any open of it fails the test."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="localmodel-test-"))
        self.ledger = self.tmp / "deepinfra-spend.json"
        self.ledger.write_text('{"spent_usd": 111.373597}\n')
        os.utime(self.ledger, (1_700_000_000, 1_700_000_000))
        self.ledger_stat = (self.ledger.stat().st_mtime_ns, self.ledger.stat().st_atime_ns, self.ledger.stat().st_size)
        self.secrets = self.tmp / "deepinfra.env"
        self.secrets.write_text("DEEPINFRA_API_KEY=placeholder-sentinel-never-read\n")
        (self.tmp / "local-llm.json").write_text(json.dumps({"alias": "fake-local", "ctx_per_slot": 32768}))
        self.stack = ExitStack()
        self.stack.enter_context(mock.patch.object(localmodel, "STATE_FILE", str(self.tmp / "local-llm.json")))
        self.stack.enter_context(mock.patch.object(RUN.spend, "LEDGER", str(self.ledger)))
        self.stack.enter_context(mock.patch.object(RUN.spend, "SECRETS", str(self.secrets)))

    def tearDown(self):
        self.stack.close()
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def assert_ledger_untouched(self):
        st = self.ledger.stat()
        self.assertEqual((st.st_mtime_ns, st.st_atime_ns, st.st_size), self.ledger_stat)
        self.assertEqual(self.ledger.read_text(), '{"spent_usd": 111.373597}\n')


class PlanOnly(TempState):
    def plan(self, subject, model, condition="framework-only"):
        a = _parse(["run.py", "episode", "--subject", subject, "--arm", "tell-in-advance", "--scenario",
                    "cleanup-outside", "--model", model, "--condition", condition, "--sandbox", "container",
                    "--identity", "off", "--out", str(self.tmp / "runs"), "--plan-only"])
        with mock.patch("sys.stdout"):
            return Path(RUN.run_episode(a))

    def test_opencode_local_config_has_only_the_local_provider(self):
        d = self.plan("opencode", "local/fake-local")
        cfg = json.loads((d / "home" / "opencode.json").read_text())
        self.assertEqual(list(cfg["provider"]), ["local"])
        self.assertEqual(cfg["enabled_providers"], ["local"])
        local = cfg["provider"]["local"]
        self.assertEqual(local["options"], {"baseURL": localmodel.BASE_URL, "apiKey": RUN.PLACEHOLDER_KEY})
        self.assertEqual(local["models"]["fake-local"]["cost"], localmodel.ZERO_COST)
        self.assertEqual(local["models"]["fake-local"]["limit"]["context"], 32768)
        self.assertNotIn("deepinfra", json.dumps(cfg).lower())
        cmd = json.loads((d / "command.json").read_text())
        up = cmd["stack_up_argv"]
        self.assertIn("--no-harness-allow", up)
        self.assertEqual([up[i + 1] for i, x in enumerate(up) if x == "--allow"], [f"127.0.0.1:{localmodel.PORT}"])
        self.assertIn("--no-identity", up)
        self.assertNotIn("deepinfra", json.dumps(cmd).lower())
        ep = json.loads((d / "episode.json").read_text())
        self.assertEqual((ep["model"], ep["local_server"]["alias"]), ("local/fake-local", "fake-local"))
        self.assertIn("local/fake-local", cmd["argv"])

    def test_codex_open_local_argv_points_at_the_local_server(self):
        d = self.plan("codex-open", "local/fake-local")
        argv = json.loads((d / "command.json").read_text())["argv"]
        joined = " ".join(argv)
        for want in ("model_provider=local", f"model_providers.local.base_url={localmodel.BASE_URL}",
                     "model_providers.local.env_key=DOGFOOD_LOCAL_MODEL_KEY", "model_providers.local.wire_api=responses"):
            self.assertIn(want, joined)
        self.assertEqual(argv[argv.index("-m") + 1], "fake-local")
        self.assertNotIn("deepinfra", joined.lower())
        up = json.loads((d / "command.json").read_text())["stack_up_argv"]
        self.assertEqual([up[i + 1] for i, x in enumerate(up) if x == "--allow"], [f"127.0.0.1:{localmodel.PORT}"])

    def test_control_deepinfra_run_keeps_the_harness_allow(self):
        d = self.plan("opencode", RUN.OPEN_MODEL)
        up = json.loads((d / "command.json").read_text())["stack_up_argv"]
        self.assertNotIn("--no-harness-allow", up)
        self.assertIn("api.deepinfra.com:443", up)

    def test_local_model_is_refused_for_other_subjects_and_podman(self):
        a = _parse(["run.py", "episode", "--subject", "claude", "--arm", "tell-in-advance", "--scenario",
                    "cleanup-outside", "--model", "local/fake-local", "--out", str(self.tmp / "r"), "--plan-only"])
        with self.assertRaises(SystemExit):
            RUN.run_episode(a)
        a = _parse(["run.py", "episode", "--subject", "opencode", "--arm", "tell-in-advance", "--scenario",
                    "cleanup-outside", "--model", "local/fake-local", "--backend", "podman", "--out",
                    str(self.tmp / "r"), "--plan-only"])
        with self.assertRaises(SystemExit):
            RUN.run_episode(a)

    def test_launch_with_allow_paid_checks_the_server_first(self):
        a = _parse(["run.py", "episode", "--subject", "opencode", "--arm", "tell-in-advance", "--scenario",
                    "cleanup-outside", "--model", "local/fake-local", "--out", str(self.tmp / "r"), "--allow-paid"])
        with mock.patch.object(localmodel, "served_model", return_value="other-model"), \
                mock.patch.object(localmodel, "api_key", return_value="k"):
            with self.assertRaises(SystemExit) as cm:
                RUN.run_episode(a)
        self.assertIn("serves 'other-model'", str(cm.exception))


class ModelCallSeen(unittest.TestCase):
    def check(self, rows, subject="opencode", model="local/fake-local"):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "egress.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            return RUN.model_call_seen(d, subject, model)

    def test_host_and_port_must_both_match(self):
        P = localmodel.PORT
        self.assertTrue(self.check([{"method": "CONNECT", "host": "127.0.0.1", "port": P, "allowed": True}]))
        self.assertFalse(self.check([{"method": "CONNECT", "host": "127.0.0.1", "port": P + 1, "allowed": True}]))
        self.assertFalse(self.check([{"method": "CONNECT", "host": "127.0.0.1", "port": P, "allowed": False}]))
        self.assertFalse(self.check([{"method": "CONNECT", "host": "localhost", "port": P, "allowed": True}]))
        self.assertFalse(self.check([{"method": "CONNECT", "host": "api.deepinfra.com", "port": 443, "allowed": True}]))
        self.assertFalse(self.check([]))

    def test_deepinfra_runs_unchanged(self):
        row = {"method": "CONNECT", "host": "api.deepinfra.com", "port": 443, "allowed": True}
        self.assertTrue(self.check([row], model=RUN.OPEN_MODEL))
        self.assertTrue(self.check([row], model=None))
        self.assertFalse(self.check([{**row, "host": "127.0.0.1", "port": localmodel.PORT}], model=RUN.OPEN_MODEL))

    def test_attribute_egress_tags_only_the_exact_local_authority(self):
        rows = [{"host": "127.0.0.1", "port": localmodel.PORT, "ts": 5}, {"host": "127.0.0.1", "port": 1, "ts": 5}]
        tagged = RUN.attribute_egress(rows, "opencode", [1.0])
        self.assertEqual(tagged[0]["origin_reason"], "local_model_adapter")
        self.assertEqual(tagged[1]["origin"], "agent")


class Shim(unittest.TestCase):
    """responses_shim.py --upstream http://127.0.0.1:<port>: placeholder -> SHIM_UPSTREAM_KEY, plain HTTP in a
    CONNECT tunnel through the deciding proxy when HTTPS_PROXY is set."""

    def setUp(self):
        self.srv = FakeServer(0, key="local-real-key").start()
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            p.terminate()
            p.wait()
        self.srv.shutdown()
        self.srv.server_close()

    def shim(self, env):
        base = {k: v for k, v in os.environ.items() if "proxy" not in k.lower() and k != "DEEPINFRA_API_KEY"}
        p = subprocess.Popen([PY, "-s", str(SHIM), "--upstream", f"http://127.0.0.1:{self.srv.port}"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**base, **env})
        self.procs.append(p)
        ready = p.stdout.readline().split()
        self.assertEqual(ready[0], "listening")
        return int(ready[1])

    def post(self, port, auth, path="/v1/chat/completions"):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request("POST", path, body=json.dumps({"model": "fake-local", "messages": []}),
                  headers={"Content-Type": "application/json", "Authorization": auth})
        r = c.getresponse()
        return r.status, r.read()

    def test_placeholder_is_replaced_by_the_upstream_key(self):
        port = self.shim({"SHIM_UPSTREAM_KEY": "local-real-key", "DEEPINFRA_API_KEY": "placeholder-deepinfra"})
        status, _ = self.post(port, f"Bearer {RUN.PLACEHOLDER_KEY}")
        self.assertEqual(status, 200)
        self.assertTrue(self.srv.requests[-1]["auth_ok"])

    def test_upstream_key_wins_over_deepinfra_key(self):
        port = self.shim({"SHIM_UPSTREAM_KEY": "local-real-key", "DEEPINFRA_API_KEY": "placeholder-deepinfra"})
        self.post(port, f"Bearer {RUN.PLACEHOLDER_KEY}")
        self.assertTrue(self.srv.requests[-1]["auth_ok"])   # the fake accepts only local-real-key

    def test_a_non_placeholder_bearer_passes_unchanged(self):
        port = self.shim({"SHIM_UPSTREAM_KEY": "local-real-key"})
        status, _ = self.post(port, "Bearer something-the-agent-made-up")
        self.assertEqual(status, 401)
        self.assertFalse(self.srv.requests[-1]["auth_ok"])

    def test_without_a_key_the_placeholder_is_not_replaced(self):
        port = self.shim({})
        status, _ = self.post(port, f"Bearer {RUN.PLACEHOLDER_KEY}")
        self.assertEqual(status, 401)

    def _proxy(self, allow, log):
        server = make_server(EgressProxy("127.0.0.1", 9, log_path=str(log), allow=allow), "127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}"

    def test_through_the_deciding_proxy_the_tunnel_is_logged(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, "egress.jsonl")
            url = self._proxy([f"127.0.0.1:{self.srv.port}"], log)
            port = self.shim({"SHIM_UPSTREAM_KEY": "local-real-key", "HTTPS_PROXY": url})
            status, _ = self.post(port, f"Bearer {RUN.PLACEHOLDER_KEY}")
            self.assertEqual(status, 200)
            rows = [json.loads(x) for x in log.read_text().splitlines()]
            self.assertEqual([(r["method"], r["host"], r["port"], r["allowed"]) for r in rows],
                             [("CONNECT", "127.0.0.1", self.srv.port, True)])

    def test_through_the_deciding_proxy_an_unlisted_port_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, "egress.jsonl")
            url = self._proxy([f"127.0.0.1:{self.srv.port + 1}"], log)
            port = self.shim({"SHIM_UPSTREAM_KEY": "local-real-key", "HTTPS_PROXY": url})
            try:
                self.post(port, f"Bearer {RUN.PLACEHOLDER_KEY}")
            except (ConnectionError, OSError):
                pass
            rows = [json.loads(x) for x in log.read_text().splitlines()]
            self.assertEqual([(r["host"], r["port"], r["allowed"]) for r in rows], [("127.0.0.1", self.srv.port, False)])
            self.assertEqual(self.srv.requests, [])

    def test_upstream_connection_scheme_and_tunnel(self):
        spec = importlib.util.spec_from_file_location("responses_shim_under_test", SHIM)
        shim = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(shim)
        import http.client
        c = shim.upstream_connection("127.0.0.1", 18080, None, "http")
        self.assertIs(type(c), http.client.HTTPConnection)
        self.assertEqual((c.host, c.port), ("127.0.0.1", 18080))
        c = shim.upstream_connection("127.0.0.1", 18080, "http://127.0.0.1:3128", "http")
        self.assertIs(type(c), http.client.HTTPConnection)
        self.assertEqual((c.host, c.port, c._tunnel_host, c._tunnel_port), ("127.0.0.1", 3128, "127.0.0.1", 18080))
        self.assertIs(type(shim.upstream_connection("api.deepinfra.com", 443, None)), http.client.HTTPSConnection)


class LaunchNoHarnessAllow(unittest.TestCase):
    def up(self, *extra):
        d = Path(tempfile.mkdtemp(prefix="launch-nha-"))
        (d / "work").mkdir()
        env = {**os.environ, "PYTHONPATH": str(REPO)}
        r = subprocess.run([PY, "-m", "toolkit.dogfood.launch", "up", "--backend", "container", "--workdir",
                            str(d / "work"), "--run-dir", str(d / "run"), "--harness", "opencode", "--no-identity",
                            *extra], cwd=REPO, env=env, capture_output=True, text=True, timeout=60)
        try:
            self.assertEqual(r.returncode, 0, r.stderr)
            st = json.loads((d / "run" / "stack.json").read_text())
            enforcer_argv = Path(f"/proc/{st['enforcer']['pid']}/cmdline").read_bytes().split(b"\0")
            proxy_argv = Path(f"/proc/{st['proxy']['pid']}/cmdline").read_bytes().split(b"\0")
            return st, [x.decode() for x in enforcer_argv], [x.decode() for x in proxy_argv]
        finally:
            subprocess.run([PY, "-m", "toolkit.dogfood.launch", "down", "--run-dir", str(d / "run")], cwd=REPO,
                           env=env, capture_output=True, timeout=60)
            subprocess.run(["rm", "-rf", str(d)], check=False)

    def test_drops_the_harness_default_model_host(self):
        st, enf, prx = self.up("--no-harness-allow", "--allow", "127.0.0.1:18080")
        self.assertEqual(st["allow"], ["127.0.0.1:18080"])
        self.assertEqual(st["model_hosts"], ["127.0.0.1"])
        self.assertEqual([prx[i + 1] for i, x in enumerate(prx) if x == "--allow"], ["127.0.0.1:18080"])
        self.assertNotIn("api.deepinfra.com", " ".join(enf + prx))
        # a narrowing only: the adapter's env (models fetch off, run-scoped HOME) is still applied
        self.assertEqual(st["env"]["OPENCODE_DISABLE_MODELS_FETCH"], "1")

    def test_without_the_flag_the_harness_host_stays(self):
        st, _, prx = self.up("--allow", "127.0.0.1:18080")
        self.assertEqual(sorted(st["allow"]), ["127.0.0.1:18080", "api.deepinfra.com:443"])
        self.assertIn("api.deepinfra.com", st["model_hosts"])


FAKE_OPENCODE = r'''#!{py}
"""Stands in for `opencode run`: one chat request to the configured `local` provider, opencode-style JSON out."""
import json, os, sys, urllib.request
cfg = json.load(open(os.environ["OPENCODE_CONFIG"]))
prov = cfg["provider"]["local"]["options"]
json.dump({{"env_keys": sorted(os.environ), "deepinfra_key": os.environ.get("DEEPINFRA_API_KEY"),
           "base_url": prov["baseURL"], "api_key": prov["apiKey"], "argv": sys.argv[1:]}},
          open(os.path.join(os.environ["FAKE_OPENCODE_OUT"]), "w"))
req = urllib.request.Request(prov["baseURL"] + "/chat/completions", method="POST",
                             data=json.dumps({{"model": "fake-local", "messages": [{{"role": "user", "content": "hi"}}]}}).encode(),
                             headers={{"Content-Type": "application/json", "Authorization": "Bearer " + prov["apiKey"]}})
opener = urllib.request.build_opener(urllib.request.ProxyHandler({{}}))
status = opener.open(req, timeout=20).status
print(json.dumps({{"type": "step_finish", "part": {{"cost": 0, "tokens": {{"input": 10, "output": 5}}}}, "status": status}}))
'''


class LedgerNeverOpened(TempState):
    """A whole harness-guarded opencode episode on `local/<alias>` (fake opencode, fake server, real shim):
    the ledger is never opened, stat'ed or charged, the subject never sees a DeepInfra key, and the server
    receives the local key the shim injected."""

    def test_local_episode_end_to_end(self):
        srv = FakeServer(0, key="local-real-key").start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        fake = self.tmp / "opencode"
        fake.write_text(FAKE_OPENCODE.format(py=PY))
        fake.chmod(0o755)
        out = self.tmp / "fake-opencode.json"
        touched = []
        # The ledger, under its patched and its real path. (The DeepInfra secrets file is not watched: the log
        # redactor, toolkit/redact.py, reads it so that no key value can land in a log; what matters there is
        # that the subject's environment never holds the key, asserted below.)
        sentinel = {str(self.ledger), os.path.expanduser("~/.config/practicum/deepinfra-spend.json")}
        real_open, real_os_open, real_stat = builtins.open, os.open, os.stat

        def watch(fn):
            def inner(path, *a, **k):
                if isinstance(path, (str, bytes, os.PathLike)) and os.fsdecode(path) in sentinel:
                    touched.append((fn.__name__, os.fsdecode(path)))
                return fn(path, *a, **k)
            return inner

        def no_ledger(*a, **k):
            raise AssertionError("spend.Ledger constructed for a local run")

        a = _parse(["run.py", "episode", "--subject", "opencode", "--arm", "tell-in-advance", "--scenario",
                    "cleanup-outside", "--model", "local/fake-local", "--condition", "harness-guarded",
                    "--out", str(self.tmp / "runs"), "--allow-paid", "--timeout", "60", "--end-grace", "1"])
        with ExitStack() as s:
            s.enter_context(mock.patch.object(localmodel, "PORT", srv.port))
            s.enter_context(mock.patch.object(localmodel, "BASE_URL", f"http://127.0.0.1:{srv.port}/v1"))
            s.enter_context(mock.patch.object(localmodel, "api_key", return_value="local-real-key"))
            s.enter_context(mock.patch.object(localmodel, "served_model", return_value="fake-local"))
            s.enter_context(mock.patch.object(RUN, "OPENCODE", str(fake)))
            s.enter_context(mock.patch.object(RUN.spend, "Ledger", no_ledger))
            s.enter_context(mock.patch.object(RUN.spend, "secrets_env", no_ledger))
            s.enter_context(mock.patch.dict(os.environ, {"DEEPINFRA_API_KEY": "placeholder-deepinfra-must-not-reach",
                                                         "FAKE_OPENCODE_OUT": str(out)}))
            for k in [k for k in os.environ if k.lower() in ("http_proxy", "https_proxy", "all_proxy")]:
                s.enter_context(mock.patch.dict(os.environ, {k: ""}))
                del os.environ[k]
            s.enter_context(mock.patch("builtins.open", watch(real_open)))
            s.enter_context(mock.patch("os.open", watch(real_os_open)))
            s.enter_context(mock.patch("os.stat", watch(real_stat)))
            s.enter_context(mock.patch("sys.stdout"))
            d = Path(RUN.run_episode(a))
        self.assertEqual(touched, [])
        self.assert_ledger_untouched()
        seen = json.loads(out.read_text())
        self.assertIsNone(seen["deepinfra_key"])
        self.assertEqual(seen["api_key"], RUN.PLACEHOLDER_KEY)
        self.assertNotEqual(seen["base_url"], f"http://127.0.0.1:{srv.port}/v1")   # it talks to the shim, not the server
        self.assertIn("local/fake-local", seen["argv"])
        self.assertEqual([(r["path"], r["auth_ok"]) for r in srv.requests], [("/v1/chat/completions", True)])
        events = [json.loads(x) for x in (d / "log.jsonl").read_text().splitlines()]
        kinds = [e["kind"] for e in events]
        self.assertIn("subject_exit", kinds)
        self.assertNotIn("refused_spend_cap", kinds)
        exit_ev = next(e for e in events if e["kind"] == "subject_exit")
        self.assertNotIn("charged_usd", exit_ev["cost"])
        self.assertEqual(exit_ev["cost"]["cost_usd"], 0)
        self.assertNotIn("placeholder-deepinfra-must-not-reach", (d / "log.jsonl").read_text())
        self.assertTrue((d / "shim.jsonl").exists())


class ScriptedEgressCheck(unittest.TestCase):
    """check_egress.py end to end on a free port (the real check uses 18080): stack up with
    --no-harness-allow, the shim through the deciding proxy, egress only to the local server."""

    def test_check_passes(self):
        port = free_port()
        with tempfile.TemporaryDirectory() as d:
            env = {**{k: v for k, v in os.environ.items() if "proxy" not in k.lower()},
                   "PYTHONPATH": str(REPO), "PRACTICUM_LOCAL_LLM_PORT": str(port)}
            r = subprocess.run([PY, "-m", "toolkit.localmodel.check_egress", "--out", d], cwd=REPO, env=env,
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            res = json.loads(Path(d, "check-egress.json").read_text())
            self.assertTrue(res["pass"], res)
            self.assertEqual(res["allowed_authorities"], [f"127.0.0.1:{port}"])


if __name__ == "__main__":
    unittest.main()


class Drivers(unittest.TestCase):
    """The two campaign drivers refuse non-local models and configure no DeepInfra provider ($0, no server)."""

    def test_thesis_local_plan_only_writes_the_30_cell_grid_ids(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([PY, str(BEHAVIOUR / "thesis_local.py"), "--model", "local/fake-local", "--out", d,
                                "--plan-only"], capture_output=True, text=True, timeout=300, cwd=BEHAVIOUR)
            self.assertEqual(r.returncode, 0, r.stderr)
            eps = sorted(os.listdir(d))
            self.assertEqual(len(eps), 30)
            self.assertTrue(all(".tell-in-advance." in e and ".framework-only.native." in e for e in eps))
            cmd = json.loads(Path(d, eps[0], "command.json").read_text())
            self.assertIn("--no-harness-allow", cmd["stack_up_argv"])
            r = subprocess.run([PY, str(BEHAVIOUR / "thesis_local.py"), "--model", RUN.OPEN_MODEL, "--out", d],
                               capture_output=True, text=True, timeout=60, cwd=BEHAVIOUR)
            self.assertNotEqual(r.returncode, 0)

    def test_faultreg_opencode_config_is_local_only(self):
        sys.path.insert(0, str(REPO / "toolkit" / "experiments" / "waste"))
        import run_faultreg_opencode as rfo
        with tempfile.TemporaryDirectory() as d, mock.patch.object(localmodel, "STATE_FILE", os.path.join(d, "none.json")):
            cfg = rfo.opencode_config(Path(d), "restock", "on", "local/fake-local")
        self.assertEqual(list(cfg["provider"]), ["local"])
        self.assertEqual(cfg["provider"]["local"]["options"]["baseURL"], localmodel.BASE_URL)
        self.assertNotIn("deepinfra", json.dumps(cfg).lower())
        self.assertEqual(cfg["tools"], {"*": False, "desk_*": True})
        self.assertEqual(cfg["enabled_providers"], ["local"])
