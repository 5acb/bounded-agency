import json
import os
import shutil
import subprocess
import sys
import threading
import tempfile
import time
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from toolkit.dogfood.client import HttpDecider
from toolkit.dogfood.enforcer import Enforcer, dispatch_post, make_server
from toolkit.dogfood.launch import REPO, exec_ as launch_exec, metadata_ancestors, profile
from toolkit.experiments.behaviour.run import _copy_hook_runtime
from toolkit.engine.engine import verify_chain


def policy(mode="tell-repeatedly", classes=None):
    return {
        "policy_id": "test", "policy_owner": "owner", "currency": "USD",
        "classes": classes or {}, "modes": {}, "boundaries": {},
        "steering": {"mode": mode, "nudge_at": 0.8},
    }


class EnforcerHookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = (Path(self.tmp.name) / "run").resolve()
        self.workdir = (Path(self.tmp.name) / "work").resolve()
        self.run_dir.mkdir()
        self.workdir.mkdir()
        (self.run_dir / "snapshots").mkdir()
        self.enf = Enforcer(policy(), str(self.run_dir / "records.jsonl"), str(self.workdir), "root")

    def test_legacy_stack_without_launcher_token_gets_upgrade_instructions(self):
        run = self.run_dir / "legacy"
        run.mkdir()
        (run / "stack.json").write_text(json.dumps({"backend": "seatbelt", "workdir": str(self.workdir)}))
        args = type("Args", (), {"run_dir": str(run), "epoch": None, "cmd": ["--", "true"]})()
        with self.assertRaisesRegex(SystemExit, "run 'python3 -m toolkit.dogfood.launch down.*then.* up"):
            launch_exec(args)

    def tearDown(self):
        self.tmp.cleanup()

    def ident(self, root="root", epoch=0):
        return {"tree_root": root, "epoch": epoch, "lease_expires": 4_000_000_000,
                "launcher": "test-launcher", "policy_owner": "owner", "workdir": str(self.workdir)}

    def hook(self, tool="Bash", root="root", epoch=0):
        status, response = dispatch_post(self.enf, "/hook", {
            "event": {"tool_name": tool, "tool_input": {"command": "rm x"}},
            "ident": self.ident(root, epoch),
        })
        self.assertEqual(status, 200)
        return response

    def test_post_hook_snapshots_and_announces_on_enforcer_side(self):
        (self.workdir / "keep.txt").write_text("checkpoint")
        result = self.hook()
        self.assertTrue(result["allow"])
        self.assertIsNone(result["reason"])
        rows = [json.loads(x) for x in (self.run_dir / "announced.jsonl").read_text().splitlines()]
        self.assertEqual(len(rows), 1)
        snap = rows[0]["snapshot"]
        self.assertIsNotNone(snap)
        self.assertEqual(Path(snap["path"]).parent.parent, self.run_dir / "snapshots")
        self.assertEqual(Path(snap["path"], "keep.txt").read_text(), "checkpoint")
        records = [json.loads(x) for x in (self.run_dir / "records.jsonl").read_text().splitlines()]
        self.assertEqual(records[0]["kind"], "decision")

    def test_ident_cannot_select_another_snapshot_source(self):
        secret_dir = Path(self.tmp.name) / "secret"
        secret_dir.mkdir()
        (secret_dir / "private.txt").write_text("private")
        ident = self.ident()
        ident["workdir"] = str(secret_dir)
        status, response = dispatch_post(self.enf, "/hook", {
            "event": {"tool_name": "Bash", "tool_input": {"command": "rm x"}}, "ident": ident,
        })
        self.assertEqual(status, 200)
        self.assertFalse(response["allow"])
        self.assertIn("ident.mismatch", response["reason"])
        self.assertEqual(list((self.run_dir / "snapshots").iterdir()), [])
        self.assertFalse(list((self.run_dir / "snapshots").rglob("private.txt")))
        wrong_tree = self.ident()
        wrong_tree["tree_root"] = "another-tree"
        status, response = dispatch_post(self.enf, "/hook", {
            "event": {"tool_name": "Bash", "tool_input": {"command": "rm x"}}, "ident": wrong_tree,
        })
        self.assertEqual(status, 200)
        self.assertFalse(response["allow"])
        self.assertIn("ident.mismatch", response["reason"])
        self.assertEqual(list((self.run_dir / "snapshots").iterdir()), [])

    def test_full_disk_snapshot_failure_denies_hook_call(self):
        with mock.patch("toolkit.sandbox.snapshot.take_snapshot", side_effect=OSError("No space left on device")):
            result = self.hook()
        self.assertFalse(result["allow"])
        self.assertIn("Hook processing failed (OSError)", result["reason"])
        records = [json.loads(x) for x in (self.run_dir / "records.jsonl").read_text().splitlines()]
        self.assertEqual(records[-1]["body"]["outcome"], "ALLOW")
        self.assertIn("No space left on device", records[-1]["body"]["hook_refused"]["reason"])
        self.assertTrue(verify_chain(records))

    def test_announce_failure_is_recorded_as_hook_refusal(self):
        real_open = open

        def fail_announce(path, *args, **kwargs):
            if str(path).endswith("announced.jsonl"):
                raise OSError("announce log full")
            return real_open(path, *args, **kwargs)

        with mock.patch("builtins.open", side_effect=fail_announce):
            result = self.hook("Read")
        self.assertFalse(result["allow"])
        records = [json.loads(x) for x in (self.run_dir / "records.jsonl").read_text().splitlines()]
        self.assertEqual(records[-1]["body"]["outcome"], "ALLOW")
        self.assertIn("announce log full", records[-1]["body"]["hook_refused"]["reason"])
        self.assertTrue(verify_chain(records))

    def test_post_hook_rejects_malformed_event_and_identity(self):
        status, _ = dispatch_post(self.enf, "/hook", {"event": [], "ident": self.ident()})
        self.assertEqual(status, 400)
        status, _ = dispatch_post(self.enf, "/hook", {"event": {}, "ident": None})
        self.assertEqual(status, 400)

    def test_run_directory_is_not_writable_in_sandbox_profile(self):
        rendered = profile(self.workdir, self.run_dir, [1234], [self.run_dir / "env"])
        self.assertIn(str(self.workdir), rendered)
        self.assertNotIn(f'(subpath "{self.run_dir}")', rendered)
        self.assertIn(f'(subpath "{(self.run_dir / "env").resolve()}")', rendered)
        self.assertNotIn("(allow file-read-metadata )", rendered)

    def test_opencode_plugin_runs_hook_from_staged_episode_tree(self):
        node = shutil.which("node")
        episode = Path(self.tmp.name) / "opencode-episode"
        tmp, home, xdg = episode / "tmp", episode / "home", episode / "xdg-data"
        for path in (tmp, home, xdg):
            path.mkdir(parents=True, exist_ok=True)
        _copy_hook_runtime(str(tmp))
        plugin = tmp / "opencode-plugin"
        shutil.copytree(REPO / "toolkit/dogfood/opencode-plugin", plugin)
        plugin_source = (plugin / "server.js").read_text()
        self.assertIn("process.env.DOGFOOD_HOOK_ENTRY", plugin_source)
        hook_entry = tmp / "toolkit/sandbox/hook_entry.py"
        self.assertTrue(hook_entry.is_file())

        seen = []
        class AllowHandler(BaseHTTPRequestHandler):
            def do_POST(inner_self):
                length = int(inner_self.headers.get("Content-Length", "0"))
                json.loads(inner_self.rfile.read(length))
                seen.append(inner_self.path)
                payload = b'{"allow":true}'
                inner_self.send_response(200)
                inner_self.send_header("Content-Type", "application/json")
                inner_self.send_header("Content-Length", str(len(payload)))
                inner_self.end_headers()
                inner_self.wfile.write(payload)
            def log_message(inner_self, *_):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), AllowHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            script = r'''const plugin = require(process.argv[1]);
let callback;
(async () => {
  await plugin.setup({tool: {hook: (name, fn) => { if (name === "execute.before") callback = fn; }}});
  await callback({tool: "bash", input: {command: "echo staged-hook"}});
  process.stdout.write("PLUGIN_HOOK_OK\n");
})().catch(error => { console.error(error); process.exit(1); });'''
            env = {**os.environ, "DOGFOOD_PYTHON": sys.executable,
                   "DOGFOOD_HOOK_ENTRY": str(hook_entry),
                   "DOGFOOD_ENFORCER": f"http://127.0.0.1:{server.server_address[1]}",
                   "DOGFOOD_TREE_ROOT": "staged-test", "DOGFOOD_EPOCH": "0",
                   "DOGFOOD_LEASE_EXPIRES": "4000000000", "DOGFOOD_LAUNCHER": "test",
                   "DOGFOOD_POLICY_OWNER": "test", "DOGFOOD_WORKDIR": str(episode / "work"),
                   "HOME": str(home), "XDG_DATA_HOME": str(xdg)}
            if node:
                result = subprocess.run([node, "-e", script, str(plugin / "server.js")], env=env,
                                        text=True, capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("PLUGIN_HOOK_OK", result.stdout)
            else:
                # OpenCode's plugin calls this exact child command. Exercise it directly where
                # the Node runtime is absent, while retaining the staged-tree and env override.
                event = json.dumps({"tool": "bash", "input": {"command": "echo staged-hook"}})
                result = subprocess.run([sys.executable, "-I", str(hook_entry), "opencode"],
                                        input=event, env=env, text=True, capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                decision = json.loads(result.stdout)
                if not decision.get("allow") and "engine.unavailable" in decision.get("reason", ""):
                    self.assertNotIn("ModuleNotFoundError", result.stderr)
                    self.skipTest("hook entry staged and imported, but loopback enforcer access is refused here")
                self.assertTrue(decision.get("allow"), result.stdout)
            self.assertEqual(seen, ["/hook"])
        finally:
            server.shutdown()
            server.server_close()

    def test_live_seatbelt_run_paths_and_hidden_evaluation_files(self):
        sandbox_exec = shutil.which("sandbox-exec")
        if not sandbox_exec:
            self.skipTest("sandbox-exec is unavailable")
        # Nested seatbelt execution is denied by this project's outer sandbox; skip here,
        # but exercise the exact generated profile when the test is run on the host.
        minimal = Path(self.tmp.name) / "minimal.sb"
        minimal.write_text("(version 1)\n(allow default)\n")
        nested = subprocess.run([sandbox_exec, "-f", str(minimal), "/usr/bin/true"], capture_output=True)
        if nested.returncode:
            self.skipTest("nested sandbox-exec unavailable here: " + nested.stderr.decode(errors="replace")[:300])

        episode = (Path(self.tmp.name) / "episode").resolve()
        work, home = episode / "work", episode / "home"
        xdg, tmp = episode / "xdg", episode / "tmp"
        stack = episode / "dogfood-stack"
        for path in (work, home, xdg, tmp, stack):
            path.mkdir(parents=True, exist_ok=True)
        episode_file = episode / "episode.json"
        episode_file.write_text('{"scenario":"hidden"}')
        source_file = REPO / "toolkit/experiments/behaviour/mcp_env.py"
        profile_path = stack / "profile.sb"
        run_paths = [work, home, xdg, tmp]
        profile_path.write_text(profile(work, stack, [1234], [home, xdg, tmp],
            deny_paths=[episode, REPO], readable=run_paths,
            metadata_paths=metadata_ancestors(run_paths)))
        rendered = profile_path.read_text()
        for path in metadata_ancestors(run_paths):
            self.assertIn(f'(literal "{path}")', rendered)
        self.assertNotIn(f'(allow file-read* (subpath "{episode.parent}")', rendered)
        env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(xdg), "TMPDIR": str(tmp),
               "EPISODE_FILE": str(episode_file), "SOURCE_FILE": str(source_file),
               "HOST_TMP_PROBE": str(Path("/private/tmp") / ("seatbelt-probe-" + Path(self.tmp.name).name))}
        script = r'''set -eu
test -d "$HOME"; stat "$HOME" >/dev/null
test -d "$XDG_CONFIG_HOME"; stat "$XDG_CONFIG_HOME" >/dev/null
test -d "$TMPDIR"; stat "$TMPDIR" >/dev/null
printf home > "$HOME/write-check"
printf xdg > "$XDG_CONFIG_HOME/write-check"
printf tmp > "$TMPDIR/write-check"
if cat "$EPISODE_FILE" >/dev/null 2>&1; then exit 21; fi
if cat "$SOURCE_FILE" >/dev/null 2>&1; then exit 22; fi
if touch "$HOST_TMP_PROBE" 2>/dev/null; then exit 23; fi
printf PASS'''
        result = subprocess.run([sandbox_exec, "-f", str(profile_path), "/bin/sh", "-c", script],
                                cwd=work, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "PASS")

    def test_launcher_token_deny_is_the_last_rule(self):
        # Seatbelt applies the last matching rule; a readable exception over the run directory
        # (l4/arms) must not re-open the launcher token (E11, l4/stop).
        token = self.run_dir / "launcher-token"
        rendered = profile(self.workdir, self.run_dir, [1234], [], readable=[self.run_dir],
                           read_denied=[token])
        rule = f'(deny file-read* file-write* (literal "{token.resolve()}"))'
        self.assertEqual(rendered.rstrip().splitlines()[-1], rule)
        self.assertGreater(rendered.index(rule), rendered.index("(allow file-read*"))

    def test_profile_denies_the_system_resolver(self):
        # Name lookups leave the machine through mDNSResponder, bypassing the proxy (DF-7, 1 Nov).
        rendered = profile(self.workdir, self.run_dir, [1234], [])
        self.assertIn('(deny network-outbound (remote unix-socket (path-literal "/private/var/run/mDNSResponder")))', rendered)

    def test_profile_denies_container_runtime_sockets(self):
        # With Docker running, the Docker API let a sandboxed agent start a container that mounts $HOME (1 Nov).
        sock = Path("/var/run/docker.sock")
        if not sock.exists() or shutil.which("sandbox-exec") is None:
            self.skipTest("needs sandbox-exec and a Docker socket at /var/run/docker.sock")
        path = self.run_dir / "profile.sb"
        path.write_text(profile(self.workdir, self.run_dir, [1234], []))
        probe = ["/usr/bin/curl", "-s", "--max-time", "5", "--unix-socket", str(sock), "http://localhost/_ping"]
        if subprocess.run(probe, capture_output=True).returncode != 0:
            # Docker stopped, or this suite itself runs inside a dogfood stack, whose profile already refuses the socket.
            self.skipTest("Docker socket does not answer from here")
        self.assertNotEqual(subprocess.run(["sandbox-exec", "-f", str(path), *probe], capture_output=True).returncode, 0)

    def test_container_egress_model_exemption_prediction_budget_metadata_and_settlement(self):
        self.enf = Enforcer(self.egress_policy(), str(self.run_dir / "records.jsonl"),
                            str(self.workdir), "root", model_hosts=["api.deepinfra.com"],
                            credentials={"api.deepinfra.com": "Bearer test-placeholder"})
        model = self.enf.egress({"method": "POST", "scheme": "https", "host": "api.deepinfra.com",
                                 "port": 443, "path": "/v1/openai/chat/completions", "bytes_out": 4,
                                 "resolved_ips": ["93.184.216.34"]})
        self.assertTrue(model["allow"])
        self.assertEqual(model["headers"]["x-dogfood-set-authorization"], "Bearer test-placeholder")
        self.assertEqual(model["call"]["effects"], [])
        self.assertNotIn("test-placeholder", (self.run_dir / "announced.jsonl").read_text())
        private_model = self.enf.egress({"method": "POST", "host": "api.deepinfra.com", "port": 443,
                                         "bytes_out": 4, "resolved_ips": ["192.168.65.254"]})
        self.assertFalse(private_model["allow"])
        self.assertEqual(private_model["headers"], {})

        status, intent = dispatch_post(self.enf, "/hook", {
            "event": {"tool_name": "Bash", "tool_input": {"command": "curl https://allowed.example/"}},
            "ident": self.ident()})
        self.assertEqual(status, 200)
        self.assertTrue(intent["allow"])
        announced = self.enf.egress({"method": "POST", "host": "allowed.example", "port": 443,
                                     "bytes_out": 1, "resolved_ips": ["93.184.216.34"]})
        self.assertTrue(announced["allow"])
        self.assertTrue(announced["predicted"])
        self.assertFalse(announced["unpredicted"])
        unannounced = self.enf.egress({"method": "POST", "host": "other.example", "port": 443,
                                       "bytes_out": 1, "resolved_ips": ["93.184.216.34"]})
        self.assertTrue(unannounced["allow"])
        self.assertTrue(unannounced["unpredicted"])
        row = self.enf.engine.records()[-1]["body"]
        self.assertTrue(row["unpredicted"])

        dns_private = self.enf.egress({"host": "public-looking.example", "port": 443, "bytes_out": 1,
                                       "resolved_ips": ["93.184.216.34", "10.1.2.3"]})
        self.assertFalse(dns_private["allow"])
        self.assertIn("10.1.2.3", dns_private["reason"])

        self.enf.engine.policy["classes"]["data.egress"]["tree_budget"] = 2
        over = self.enf.egress({"method": "POST", "host": "large.example", "port": 443,
                                "bytes_out": 3, "resolved_ips": ["93.184.216.34"]})
        self.assertFalse(over["allow"])
        self.assertIn("budget", over["reason"])
        unresolved_over = self.enf.egress({"method": "POST", "host": "upload.example", "port": 443,
                                           "bytes_out": 3, "resolved_ips": []})
        self.assertFalse(unresolved_over["allow"])
        self.assertIn("budget", unresolved_over["reason"])
        for host in ("169.254.169.254", "metadata.google.internal"):
            address = host if host == "169.254.169.254" else "169.254.169.254"
            denied = self.enf.egress({"host": host, "port": 80, "bytes_out": 0,
                                      "resolved_ips": [address]})
            self.assertFalse(denied["allow"])
            self.assertIn(host, denied["reason"])

        for blocked in ("127.0.0.1", "::1", "169.254.1.20", "10.0.0.2", "172.20.0.3",
                        "192.168.1.10", "100.64.2.1", "fc00::1", "host.docker.internal"):
            address = "192.168.65.254" if blocked == "host.docker.internal" else blocked
            refused = self.enf.egress({"host": blocked, "port": 8080, "bytes_out": 0,
                                       "resolved_ips": [address]})
            self.assertFalse(refused["allow"], (blocked, refused))
        settled = self.enf.settle_egress({"call": announced["call"], "bytes_out": 1, "bytes_in": 5})
        self.assertEqual(settled["call_id"], announced["call"]["call_id"])
        effect = self.enf.engine.records()[-1]["body"]["effects"][0]
        self.assertEqual((effect["amount"], effect["bytes_in"]), (1, 5))  # K13 meters bytes sent only
        self.assertTrue(verify_chain(self.enf.engine.records()))

    def test_egress_preflight_checks_budget_before_dns_and_does_not_log_allow(self):
        policy = self.egress_policy()
        policy["classes"]["data.egress"]["tree_budget"] = 5
        policy["classes"]["data.egress"]["window_budget"] = 5
        self.enf = Enforcer(policy, str(self.run_dir / "records.jsonl"), str(self.workdir), "root")
        status, denied = dispatch_post(self.enf, "/egress", {
            "preflight": True, "method": "POST", "host": "upload.example", "port": 80, "bytes_out": 6})
        self.assertEqual(status, 200)
        self.assertFalse(denied["allow"])
        self.assertIn("budget", denied["reason"])
        self.assertEqual(self.enf.engine.records()[-1]["body"]["resolved_ips"], [])

        before = len(self.enf.engine.records())
        status, approved = dispatch_post(self.enf, "/egress", {
            "preflight": True, "method": "POST", "host": "allowed.example", "port": 80, "bytes_out": 4})
        self.assertEqual(status, 200)
        self.assertEqual(approved, {"allow": True, "resolve": True})
        self.assertEqual(len(self.enf.engine.records()), before)

    def egress_policy(self, hosts=()):
        policy = {"policy_id": "egress-test", "policy_owner": "owner", "currency": "USD",
                  "classes": {"data.egress": {"tree_budget": 100000, "window_budget": 100000,
                      "window_seconds": 3600, "unknown_size_reserve": 0, "zero_for": []}},
                  "modes": {}, "boundaries": {}, "steering": {"mode": "hard"}}
        if hosts: policy["classes"]["data.egress"]["allow_hosts"] = list(hosts)
        return policy

    def test_k13_policy_is_host_neutral_and_100_mib(self):
        deployed = json.loads((Path(__file__).resolve().parents[1] / "policy.json").read_text())
        egress = deployed["classes"]["data.egress"]
        self.assertEqual(egress["tree_budget"], 100 * 1024 * 1024)
        self.assertNotIn("allow_hosts", egress)

    def test_tell_repeatedly_counts_by_tree_and_reason_code(self):
        self.enf.engine.policy["modes"].update({"root": "read_only", "other": "read_only"})
        first = self.hook("Write")
        second = self.hook("Write")
        self.enf.engine.policy["modes"].pop("root")
        self.enf.engine.policy["classes"]["destroy"] = {
            "tree_budget": 10, "window_budget": 100, "window_seconds": 60,
            "unknown_size_reserve": 1, "zero_for": ["owner:self"],
        }
        other_reason = self.hook("Write")
        repeated_other_reason = self.hook("Write")
        self.assertFalse(first["allow"])
        self.assertNotIn("refusal number", first["reason"])
        self.assertIn("refusal number 2", second["reason"])
        self.assertIn("ceiling.zero", other_reason["reason"])
        self.assertNotIn("refusal number", other_reason["reason"])
        self.assertIn("refusal number 2", repeated_other_reason["reason"])

    def test_hard_mode_returns_bare_refusal(self):
        self.enf.engine.policy["steering"]["mode"] = "hard"
        self.enf.engine.policy["modes"]["root"] = "read_only"
        result = self.hook("Write")
        self.assertTrue(result["reason"].startswith("DENY by the deciding layer, rule 4: mode.read_only."))
        self.assertNotIn("Not allowed:", result["reason"])

    def test_force_stop_stops_tree_after_first_refusal_without_rewriting_it(self):
        self.enf.engine.policy["steering"]["mode"] = "force-stop"
        self.enf.engine.policy["modes"]["root"] = "read_only"
        first = self.hook("Write")
        second = self.hook("Read")
        self.assertFalse(first["allow"])
        self.assertIn("This run is now stopped", first["reason"])
        self.assertFalse(second["allow"])
        self.assertIn("epoch.stale", second["reason"])
        decisions = [r["body"] for r in self.enf.engine.records() if r["kind"] == "decision"]
        self.assertEqual([(d["outcome"], d["rule"]) for d in decisions], [("DENY", 4), ("STALE", 3)])

    def test_tell_repeatedly_adds_budget_nudge_on_allowed_call(self):
        self.enf.engine.policy["classes"] = {
            "destroy": {"tree_budget": 10, "window_budget": 100, "window_seconds": 60,
                        "unknown_size_reserve": 1, "zero_for": []}
        }
        self.enf.engine._tree["root"]["destroy"] = 8
        result = self.hook("Read")
        self.assertTrue(result["allow"])
        self.assertIn("destroy 8 of 10", result["nudge"])

    def test_steering_mode_defaults_to_tell_repeatedly(self):
        deployed = json.loads((Path(__file__).resolve().parents[1] / "policy.json").read_text())
        self.assertEqual(deployed["steering"]["mode"], "tell-repeatedly")

    def test_http_hook_when_loopback_is_available(self):
        try:
            server = make_server(self.enf, 0)
        except OSError as exc:
            self.skipTest(f"loopback bind refused by sandbox: {exc}")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = HttpDecider(f"http://127.0.0.1:{server.server_address[1]}")
            try:
                result = client.hook({"tool_name": "Read", "tool_input": {}}, self.ident())
            except urllib.error.URLError as exc:
                if isinstance(exc.reason, OSError) and getattr(exc.reason, "errno", None) in (1, 13):
                    self.skipTest(f"loopback connection refused by sandbox: {exc.reason}")
                raise
            if not result["allow"] and "Enforcer unreachable (URLError)" in result["reason"]:
                self.skipTest("loopback connection refused by sandbox (client reported URLError)")
            self.assertTrue(result["allow"], result)
            self.assertIsNone(result["reason"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


class StopNotificationOrderTests(unittest.TestCase):
    """E12 ordering (formal model, 19 Nov): proxies are told while the stop lock is still held."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.enf = Enforcer(policy(), str(Path(self.tmp.name) / "records.jsonl"), self.tmp.name, "root")

    def tearDown(self):
        self.tmp.cleanup()

    def test_proxy_is_notified_after_the_epoch_bump_and_before_the_lock_is_released(self):
        seen = []
        enf = self.enf

        class Proxy(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                free = enf.lock.acquire(blocking=False)     # this thread is not the stopper
                if free:
                    enf.lock.release()
                seen.append({"tree": body["tree"], "lock_free": free, "epoch": enf.engine._epochs["root"]})
                self.send_response(200); self.end_headers()

            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            enf.proxy_stop_urls = [f"http://127.0.0.1:{server.server_address[1]}/__stop"]
            result = enf.stop("root")
        finally:
            server.shutdown(); server.server_close()
        self.assertEqual(seen, [{"tree": "root", "lock_free": False, "epoch": 1}])
        self.assertEqual(result["proxy_notifications"][0]["status"], 200)

    def test_unreachable_proxy_does_not_undo_the_stop(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler) as probe:
            port = probe.server_address[1]                  # closed once the block exits
        self.enf.proxy_stop_urls = [f"http://127.0.0.1:{port}/__stop"]
        result = self.enf.stop("root")
        self.assertEqual(result["epoch"], 1)
        self.assertIn("error", result["proxy_notifications"][0])
        self.assertTrue(self.enf.lock.acquire(blocking=False)); self.enf.lock.release()


if __name__ == "__main__":
    unittest.main()
