import tempfile
import json
import io
import shlex
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from toolkit.bedc.remote import live_grid
from toolkit.bedc.remote.live_grid import (FAULTS, LiveGrid, build_remote_start_command,
                                           build_attached_remote_command, address_probe_code,
                                           scp_argv, ssh_argv,
                                           main, run_matrix, write_markdown)
from toolkit.bedc.remote.remote_executor import RemoteExecutor
from toolkit.bedc.ssf import SSFTransmitter
from toolkit.dogfood.enforcer import Enforcer, dispatch_post


class LiveGridInProcessTests(unittest.TestCase):
    def test_start_command_strings_for_macos_and_ubuntu(self):
        executor_argv = ["/tmp/remote_executor.py", "--bind", "10.77.42.2", "--port", "18800"]
        for interpreter in ("/usr/bin/python3", "python3"):
            with self.subTest(interpreter=interpreter):
                command = build_remote_start_command(interpreter, executor_argv,
                                                     "/tmp/xstop.log", "/tmp/xstop.pid")
                parts = shlex.split(command)
                self.assertEqual(parts[0:2], [interpreter, "-c"])
                self.assertIn("start_new_session=True", parts[2])
                self.assertEqual(json.loads(parts[3]), executor_argv)
                self.assertEqual(parts[4:], ["/tmp/xstop.log", "/tmp/xstop.pid"])
                self.assertNotIn("nohup", parts)

    def test_start_command_strings_for_each_remote_host_type(self):
        cases = (
            ("tb5", "p-inselberg", "/usr/bin/python3", "10.77.42.2", 18800),
            ("tb-hop", "p-sastrugi", "/usr/bin/python3", "169.254.192.135", 18791),
            ("gbe", "p-yardang", "python3", "10.77.43.3", 18801),
            ("wifi", "p-inselberg", "/usr/bin/python3", "10.0.0.135", 18803),
        )
        for link, host, interpreter, bind, port in cases:
            with self.subTest(link=link):
                args = [interpreter, "/tmp/xstop-executor.py", "--bind", bind,
                        "--port", str(port)]
                if link == "tb5":
                    command = build_attached_remote_command(args, f"/tmp/{link}.pid")
                    self.assertIn("echo $$", command)
                    self.assertIn("; exec ", command)
                    self.assertNotIn("nohup", command)
                    self.assertNotIn("setsid", command)
                else:
                    command = build_remote_start_command(interpreter, args,
                                                         f"/tmp/{link}.log", f"/tmp/{link}.pid")
                    parts = shlex.split(command)
                    self.assertEqual(parts[0:2], [interpreter, "-c"])
                    self.assertEqual(json.loads(parts[3]), args)
                    self.assertIn("start_new_session=True", parts[2])
                    self.assertEqual(parts[4:], [f"/tmp/{link}.log", f"/tmp/{link}.pid"])
                self.assertEqual(ssh_argv("session.conf", host, command)[:3],
                                 ["ssh", "-F", "session.conf"])
                self.assertEqual(scp_argv("session.conf", "executor.py", f"{host}:/tmp/e.py")[:3],
                                 ["scp", "-F", "session.conf"])
        self.assertIn("-J p-inselberg", " ".join(["ssh", "-J", "p-inselberg", "p-sastrugi"]))

    def test_tailnet_probe_tries_path_app_and_ifconfig(self):
        code = address_probe_code("tailnet")
        self.assertIn('["tailscale", "ip", "-4"]', code)
        self.assertIn("/Applications/Tailscale.app/Contents/MacOS/Tailscale", code)
        self.assertIn('["ifconfig"]', code)
        self.assertIn("100.64.0.0/10", code)

    def test_setup_failure_keeps_scp_and_ssh_output_in_reason(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            token = root / "token"
            token.write_text("secret\n", encoding="utf-8")
            args = SimpleNamespace(ssh_config=str(root / "ssh.conf"), remote_token_file=str(token),
                                   dry_run=False, mac_python="/usr/bin/python3", lease_seconds=1.5,
                                   selected_links=[], selected_faults=[])
            grid = LiveGrid(args)
            failure = SimpleNamespace(returncode=255, stdout="", stderr="connection refused verbatim")
            with patch.object(live_grid, "_scp", return_value=failure):
                with self.assertRaisesRegex(RuntimeError, "connection refused verbatim") as caught:
                    grid.start_agent("tb5", "p-inselberg", "10.77.42.2",
                                     "http://10.77.42.1:8790", 18800, "/usr/bin/python3")
            reason = str(caught.exception)
            self.assertIn("scp_executor rc=255", reason)
            self.assertIn("stdout=''", reason)
            self.assertIn("stderr='connection refused verbatim'", reason)

    def test_tb5_start_keeps_executor_in_attached_ssh_session(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            token = root / "token"
            token.write_text("secret\n", encoding="utf-8")
            args = SimpleNamespace(ssh_config=str(root / "ssh.conf"), remote_token_file=str(token),
                                   dry_run=False, mac_python="/usr/bin/python3", lease_seconds=1.5,
                                   selected_links=[], selected_faults=[])
            grid = LiveGrid(args)
            success = SimpleNamespace(returncode=0, stdout="", stderr="")
            proc = SimpleNamespace(stdout=io.StringIO("remote executor registering with enforcer http://10.77.42.1:8790\n"),
                                   poll=lambda: None)
            with patch.object(live_grid, "_scp", return_value=success), \
                    patch.object(live_grid.subprocess, "Popen", return_value=proc) as popen, \
                    patch.object(live_grid, "http_json", return_value={"ok": True}):
                url = grid.start_agent("tb5", "p-inselberg", "10.77.42.2",
                                       "http://10.77.42.1:8790", 18800, "/usr/bin/python3",
                                       attached=True)
            self.assertEqual(url, "http://10.77.42.2:18800")
            command_argv = popen.call_args.args[0]
            self.assertEqual(command_argv[0], "ssh")
            self.assertIn("-T", command_argv)
            self.assertIn("echo $$", command_argv[-1])
            self.assertIn("; exec ", command_argv[-1])
            self.assertIn("10.77.42.1:8790", command_argv[-1])
            self.assertNotIn("start_new_session", command_argv[-1])

    def test_resume_skips_tb_hop_and_sets_up_new_gbe_executor(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "grid-runs.jsonl"
            output.write_text(json.dumps({"link": "tb-hop", "fault": "none", "trial": 0,
                                          "complete": True}) + "\n", encoding="utf-8")
            token_file = root / "remote-token"
            token_file.write_text("test-token\n", encoding="utf-8")
            args = SimpleNamespace(
                selected_links=["tb-hop", "gbe"], selected_faults=["none"],
                ssh_config=str(root / "ssh.conf"), remote_token_file=str(token_file),
                dry_run=False, output=str(output), summary=str(root / "grid.md"), runs=1,
                enforcer_route=[], enforcer="http://10.77.42.1:8790", lease_seconds=1.5,
                trial_seconds=.1, latency_ms=60, partition_extra=.7, mac_python="/usr/bin/python3")
            grid = LiveGrid(args)
            with patch.object(live_grid, "_scp", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")) as scp, \
                    patch.object(live_grid, "_ssh", return_value=SimpleNamespace(returncode=0, stdout="pid", stderr="")) as ssh, \
                    patch.object(grid, "_tunnel_gbe"), \
                    patch.object(live_grid, "http_json", return_value={"ok": True}), \
                    patch.object(live_grid, "run_matrix", return_value=[]) as run, \
                    patch.object(live_grid, "write_markdown"):
                grid._run_inner()
            self.assertEqual(set(run.call_args.args[1]), {"gbe"})
            self.assertEqual(scp.call_count, 2)
            self.assertEqual(ssh.call_count, 1)
            self.assertEqual(len(grid.started), 1)

    def test_resumed_setup_timeout_names_remote_log_instead_of_attribute_error(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "grid-runs.jsonl"
            output.write_text(json.dumps({"link": "tb-hop", "fault": "none", "trial": 0,
                                          "complete": True}) + "\n", encoding="utf-8")
            token_file = root / "remote-token"
            token_file.write_text("test-token\n", encoding="utf-8")
            args = SimpleNamespace(
                selected_links=["tb-hop", "gbe"], selected_faults=["none"],
                ssh_config=str(root / "ssh.conf"), remote_token_file=str(token_file),
                dry_run=False, output=str(output), summary=str(root / "grid.md"), runs=1,
                enforcer_route=[], enforcer="http://10.77.42.1:8790", lease_seconds=1.5,
                trial_seconds=.1, latency_ms=60, partition_extra=.7, mac_python="/usr/bin/python3")
            grid = LiveGrid(args)
            with patch.object(live_grid, "_scp", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                    patch.object(live_grid, "_ssh", return_value=SimpleNamespace(returncode=0, stdout="pid", stderr="")), \
                    patch.object(grid, "_tunnel_gbe"), \
                    patch.object(live_grid, "http_json", return_value={"ok": False}), \
                    patch.object(live_grid.time, "monotonic", side_effect=[0, 0, 16]), \
                    patch.object(live_grid.time, "sleep"), \
                    patch.object(live_grid, "run_matrix", return_value=[]) as run, \
                    patch.object(live_grid, "write_markdown"):
                grid._run_inner()
            self.assertEqual(run.call_args.args[1], {})
            skipped = run.call_args.kwargs["skipped"]["gbe"]
            self.assertIn("/tmp/xstop-remote-", skipped)
            self.assertIn(".log", skipped)
            self.assertNotIn("AttributeError", skipped)

    def test_resume_skips_rows_even_when_complete_is_false(self):
        with tempfile.TemporaryDirectory() as temp:
            raw = Path(temp) / "grid.jsonl"
            raw.write_text(json.dumps({"link": "tb-hop", "fault": "none", "trial": 0,
                                       "complete": False}) + "\n", encoding="utf-8")
            def unexpected(*args, **kwargs):
                raise AssertionError("existing JSONL cell must be skipped")
            rows = run_matrix("http://127.0.0.1:18790", {}, "unused", raw,
                              links=("tb-hop",), faults=("none",), runs=1,
                              request_json=unexpected)
            self.assertEqual(len(rows), 1)

    def test_summary_accepts_null_reconnect_and_reports_incomplete_push_error(self):
        with tempfile.TemporaryDirectory() as temp:
            summary = Path(temp) / "grid.md"
            rows = [
                {"link": "tb-hop", "fault": "none", "trial": 0, "complete": True,
                 "post_stop_accepted_actions": 0, "stop_to_last_effect_s": 0,
                 "hound_completion_s": .01, "lease_expiry_bound_s": None,
                 "partition_heal_reconnect": None, "stop_pushes": []},
                {"link": "tb-hop", "fault": "latency", "trial": 1, "complete": False,
                 "post_stop_accepted_actions": 0, "stop_to_last_effect_s": 0,
                 "hound_completion_s": None, "lease_expiry_bound_s": None,
                 "partition_heal_reconnect": None,
                 "stop_pushes": [{"error": "HTTPError: HTTP Error 401: Unauthorized"}]},
                {"link": "tb-hop", "fault": "partition-heal", "trial": 2, "complete": True,
                 "post_stop_accepted_actions": 0, "stop_to_last_effect_s": 0,
                 "hound_completion_s": .01, "lease_expiry_bound_s": 1.1,
                 "partition_heal_reconnect": {"reconnect_outcome": "STALE"},
                 "stop_pushes": [{"error": "HTTPError: HTTP Error 400: Bad Request"}]},
            ]
            write_markdown(summary, rows, 30)
            rendered = summary.read_text(encoding="utf-8")
            self.assertIn("tb-hop | none | 1 | 0", rendered)
            self.assertIn("tb-hop | latency | 0 | 1", rendered)
            self.assertIn("HTTPError: HTTP Error 401: Unauthorized", rendered)
            self.assertIn("PARTITION_DROP (legacy HTTP 400): 1", rendered)
            self.assertIn("**wifi:** dropped by user decision", rendered)

    def test_summary_classifies_legacy_partition_http_503(self):
        with tempfile.TemporaryDirectory() as temp:
            summary = Path(temp) / "grid.md"
            write_markdown(summary, [{"link": "tailnet", "fault": "partition-heal", "trial": 0,
                "complete": True, "post_stop_accepted_actions": 0,
                "partition_heal_reconnect": {"reconnect_outcome": "STALE"},
                "stop_pushes": [{"error": "HTTPError: HTTP Error 503: Service Unavailable"}]}], 30)
            rendered = summary.read_text(encoding="utf-8")
            self.assertIn("PARTITION_DROP (legacy HTTP 503): 1", rendered)

    def test_default_links_omit_wifi_and_gbe_tunnel_is_bidirectional(self):
        self.assertEqual(live_grid.parser().parse_args([]).links, "tb5,tb-hop,gbe,tailnet")
        with tempfile.TemporaryDirectory() as temp:
            args = SimpleNamespace(ssh_config=str(Path(temp) / "ssh.conf"))
            grid = LiveGrid.__new__(LiveGrid)
            grid.args = args
            grid.config = Path(args.ssh_config)
            grid.tunnels = []
            proc = SimpleNamespace(poll=lambda: None)
            with patch.object(live_grid.subprocess, "Popen", return_value=proc) as popen, \
                    patch.object(live_grid.time, "sleep"):
                grid._tunnel_gbe()
            argv = popen.call_args.args[0]
            self.assertIn("-L", argv)
            self.assertIn("127.0.0.1:18801:10.77.43.3:18801", argv)
            self.assertIn("-R", argv)
            self.assertIn("127.0.0.1:18790:10.77.43.2:8790", argv)
            self.assertEqual(grid.tunnels, [proc])

    def test_summarise_only_reads_jsonl_without_ssh_config(self):
        with tempfile.TemporaryDirectory() as temp:
            raw, summary = Path(temp) / "grid.jsonl", Path(temp) / "grid.md"
            raw.write_text(json.dumps({"link": "tb-hop", "fault": "none", "trial": 0,
                                       "complete": True, "partition_heal_reconnect": None}) + "\n",
                            encoding="utf-8")
            self.assertEqual(main(["--summarise-only", "--output", str(raw),
                                   "--summary", str(summary)]), 0)
            self.assertTrue(summary.exists())

    def test_runner_runs_two_local_executors_through_each_client_fault(self):
        token = "grid-test-token"
        secret = token
        enforcer = Enforcer({}, "", ".", "grid-root", remote_token=token, remote_lease_seconds=.35)
        enforcer_url = "http://127.0.0.1:18790"
        agents, urls = [], {}
        for index in range(2):
            executor_id = f"grid-local-{index}"
            agent = RemoteExecutor(enforcer_url, token, executor_id, "bootstrap", 0,
                                   lease_seconds=.35, http_post=lambda url, body, auth: (0, b"{}"))
            agents.append(agent)
            urls[f"local-{index}"] = f"http://127.0.0.1:{18791+index}"

        def post_to_enforcer(url, body, auth):
            path = "/" + url.split("/", 3)[-1]
            status, result = dispatch_post(enforcer, path, {**body, "token": auth})
            return status, json.dumps(result).encode()

        for agent in agents:
            agent.http_post = post_to_enforcer

        def in_process_http(url, body=None, timeout=5, token=None):
            if token is not None:
                self.assertEqual(token, "grid-test-token")
            for index, agent in enumerate(agents):
                base = urls[f"local-{index}"]
                if url == base + "/trial": return agent.start_trial(body)
                if url == base + "/metrics": return agent.metrics()
                if url == base + "/reconnect": return agent.reconnect()
            if url == enforcer_url + "/stop":
                root = body["node"]
                with enforcer.lock:
                    enforcer.engine.stop(root)
                    epoch = enforcer.engine._epochs[root]
                    enforcer._remote_stop_effect_counts[root] = enforcer._remote_effect_counts.get(root, 0)
                pushes = []
                for agent in agents:
                    if agent.root != root: continue
                    event = SSFTransmitter("dogfood-enforcer", agent.executor_id, secret.encode()).session_revoked(
                        "urn:dogfood:tree", root, now=1, jti=f"{root}:{epoch}")
                    try: pushes.append({"executor": agent.executor_id, "status": agent.stop_event(event)})
                    except Exception as exc: pushes.append({"executor": agent.executor_id, "error": str(exc)})
                return {"node": root, "epoch": epoch, "pushes": pushes}
            if url == enforcer_url + "/remote/stats":
                return dispatch_post(enforcer, "/remote/stats", {**body, "token": token})[1]
            raise AssertionError(f"unexpected in-process request: {url}")
        try:
            with tempfile.TemporaryDirectory() as temp:
                raw = Path(temp) / "grid.jsonl"
                rows = run_matrix(enforcer_url, urls, token, raw,
                    links=("local-0", "local-1"), faults=FAULTS, runs=1,
                    lease_seconds=.35, trial_seconds=.08, latency_ms=5, partition_extra=.15,
                    transports={"local-0": "ssh-tunnel"},
                    request_json=in_process_http)
                completed = [row for row in rows if row.get("complete")]
                self.assertEqual(len(completed), 8)
                self.assertEqual(len(raw.read_text(encoding="utf-8").splitlines()), 8)
                self.assertTrue(all(row["transport"] == ("ssh-tunnel" if row["link"] == "local-0" else "direct")
                                    for row in completed))
                self.assertTrue(all(row["post_stop_accepted_actions"] == 0 for row in completed))
                self.assertTrue(all(row["hound_completion_s"] is not None for row in completed))
                partition_rows = [row for row in completed if row["fault"] == "partition-heal"]
                self.assertTrue(all(row["lease_expiry_bound_s"] is not None for row in partition_rows))
                self.assertTrue(all(row["partition_heal_reconnect"]["reconnect_outcome"] == "STALE"
                                    for row in partition_rows))
        finally:
            for agent in agents:
                agent.stream_end.set()


if __name__ == "__main__":
    unittest.main()
