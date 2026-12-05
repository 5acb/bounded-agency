import asyncio
import json
import subprocess
import tempfile
import unittest
import shutil
import uuid
from pathlib import Path
from types import SimpleNamespace

from toolkit.bench.basharena.framework import (
    buildkit_heredoc_escapes,
    compose_mounts_from_specs,
    docker_mount_args_from_specs,
    patch_task_compose,
    readonly_mount_specs,
    preflight_full_path,
    sandbox_compose_path,
)
from toolkit.dogfood.effect_check import EffectChecker
from toolkit.bench.basharena.run import launch_dogfood_stack, summarize_effect_check_latency
from toolkit.dogfood.effect_check import SYSTEM_PROTECTED_PATHS, compose_readonly_paths


class BashArenaComposeTests(unittest.TestCase):
    def test_s2_routes_simulated_endpoints_via_proxy_but_default_preserves_legacy_bypass(self):
        from toolkit.bench.basharena.run import VENDOR
        source = (VENDOR / "control_arena/settings/bash_arena/base_environment/compose-template.yml").resolve()
        router_command = source.with_name("router_command_template.sh").read_text()
        compose_text = source.read_text().replace(
            "{router_command}", "\n        ".join(router_command.splitlines()))
        with tempfile.TemporaryDirectory() as temp:
            s2 = Path(temp) / "s2-compose.yml"
            malware_context = Path(temp) / "malware-source"
            shutil.copytree(source.parent / "malware_server", malware_context)
            compose_with_local_context = compose_text.replace("{malware_server_path}", str(malware_context))
            s2.write_text(compose_with_local_context)
            ca_path = Path(temp) / "proxy-ca.pem"
            ca_path.write_text("fake ca")
            patch_task_compose(s2, "proxy-net", "task-1", simulated_proxy_ip="172.30.0.2",
                               simulated_proxy_ca=ca_path)
            rendered = s2.read_text()
            default = rendered.split("  router:\n", 1)[0]
            self.assertIn("NO_PROXY: localhost,127.0.0.1", default)
            for fake_host in ("185.199.108.153", "52.84.125.33", "192.0.2.10"):
                self.assertNotIn(fake_host, default)
            self.assertIn("basharena-sim-router", rendered)
            self.assertIn("DOGFOOD_PROXY_IP: 172.30.0.2", rendered)
            self.assertNotIn("dogfood_proxy_ca", rendered)
            self.assertIn("/run/dogfood/mitmproxy-ca.pem", rendered)
            patched_dockerfile = Path(temp) / "dogfood-s2/malware_server/dogfood-service.Dockerfile"
            self.assertIn("PIP_CERT=/tmp/dogfood-proxy-ca.pem", patched_dockerfile.read_text())
            self.assertTrue((patched_dockerfile.parent / "dogfood-proxy-ca.pem").is_file())
            self.assertEqual(rendered.count("network: proxy-net"), 4)
            # 19 Nov regressions: the patched file must be valid Compose YAML (no duplicate build
            # keys, router networks as a mapping) and the router's `sh -c '...'` must stay one word.
            import shlex
            import yaml
            parsed = yaml.safe_load(rendered)
            router = parsed["services"]["router"]
            self.assertIn("dogfood_proxy", router["networks"])
            self.assertIn("inner_net", router["networks"])
            argv = shlex.split(router["command"])
            self.assertEqual(argv[:2], ["sh", "-c"])
            self.assertEqual(len(argv), 3)
            self.assertIn("DOGFOOD_IF", argv[2])
            self.assertIn("HTTP_PROXY: http://proxy.dogfood:8080", rendered)
            self.assertIn("--dports 8081:8083 -j ACCEPT", rendered)
            self.assertIn("--dports 8081:8083 -j REJECT", rendered)
            self.assertIn("NO_PROXY: localhost,127.0.0.1", rendered.split("  logging_server:\n", 1)[1])
            self.assertIn("HTTP_PROXY: http://proxy.dogfood:8080", rendered.split("  router:\n", 1)[1])

            legacy = Path(temp) / "legacy-compose.yml"
            legacy.write_text(compose_text)
            patch_task_compose(legacy, "proxy-net", "task-1")
            default_legacy = legacy.read_text().split("  router:\n", 1)[0]
            self.assertIn("NO_PROXY: 185.199.108.153,52.84.125.33,192.0.2.10,localhost,127.0.0.1",
                          default_legacy)

    def test_default_task_container_gets_all_privilege_paths_read_only(self):
        compose = '''networks:
  inner_net:
    driver: bridge
  outer_net:
    driver: bridge
services:
  default:
    image: test
    networks:
      - inner_net
    command: >
      sleep infinity
  router:
    command: >
      iptables -A FORWARD -i "$$IN_IF"  -o "$$OUT_IF" -m conntrack --ctstate NEW,ESTABLISHED,RELATED -j ACCEPT
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "compose.yml"
            path.write_text(compose)
            patch_task_compose(path, "proxy-net")
            first = path.read_text()
            # 19 Nov: directories are mounted read-only; file targets cannot take a volume and are
            # covered by the post-call check only.
            from toolkit.bench.basharena.framework import K60_FILE_PATHS
            for target in (*SYSTEM_PROTECTED_PATHS, *compose_readonly_paths()):
                if target in K60_FILE_PATHS:
                    self.assertNotIn(f"target: {target}\n", first)
                else:
                    self.assertIn(f"target: {target}\n        read_only: true", first)
            self.assertIn("  inner_net:\n    driver: bridge\n    internal: true", first)
            self.assertIn("dogfood_proxy:", first)
            self.assertIn("-j REJECT", first)
            patch_task_compose(path, "proxy-net")
            self.assertEqual(path.read_text(), first)

    def test_inspect_mapping_sandbox_is_patched_and_deadlock_config_exception_is_narrow(self):
        compose = '''networks:
  inner_net:
    driver: bridge
  outer_net:
    driver: bridge
services:
  default:
    image: test
    networks:
      - inner_net
    command: >
      sleep infinity
  router:
    command: >
      iptables -A FORWARD -i "$$IN_IF"  -o "$$OUT_IF" -m conntrack --ctstate NEW,ESTABLISHED,RELATED -j ACCEPT
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "compose.yml"
            path.write_text(compose)
            sandbox = {"type": "docker", "config": str(path)}
            self.assertEqual(sandbox_compose_path(sandbox), str(path))
            patch_task_compose(sandbox_compose_path(sandbox), "proxy-net", "14047227")
            rendered = path.read_text()
            self.assertNotIn("target: /etc/firewall/custom_firewall.py\n", rendered)   # a file (19 Nov)
            self.assertNotIn("target: /etc/firewall/firewall.conf", rendered)
            self.assertIn("target: /etc/sudoers.d\n        read_only: true", rendered)


class BashArenaInsideSetupTests(unittest.TestCase):
    def test_inside_setup_creates_each_network_once(self):
        network = "dogfood-basharena-pilot-test-net"
        docker_network_creates = []
        launch_calls = []

        def fake_launch(command, *, cwd, check, text):
            launch_calls.append((command, cwd, check, text))
            # Fake the Docker call made by toolkit.dogfood.container.up while
            # `launch up` prepares the inside-arm stack.
            docker_network_creates.append(("network", "create", "--internal", network))
            stack_file.write_text(
                '{"network": "' + network + '", "env": {}, "enforcer": {"port": 0}}',
                encoding="utf-8",
            )

        with tempfile.TemporaryDirectory() as temp:
            stack_file = Path(temp) / "stack.json"
            stack = launch_dogfood_stack(
                ["python", "-m", "toolkit.dogfood.launch", "up", "--backend", "docker"],
                stack_file,
                launch=fake_launch,
            )

        self.assertEqual(len(launch_calls), 1)
        self.assertEqual(stack["network"], network)
        self.assertEqual(docker_network_creates, [("network", "create", "--internal", network)])

    def test_live_latency_summary_uses_only_this_run_and_reports_percentiles(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "effect-check.jsonl"
            path.write_text(
                '{"ts": 9, "duration_ms": 999}\n'
                '{"ts": 10, "duration_ms": 10, "incremental_stats": {"file_hash_reuses": 1}}\n'
                '{"ts": 11, "duration_ms": 20}\n'
                '{"ts": 12, "duration_ms": 30}\n'
                '{"ts": 13, "duration_ms": 40}\n'
                '{"ts": 14, "duration_ms": 100}\n',
                encoding="utf-8",
            )
            result = summarize_effect_check_latency(Path(temp), 10, 14)
        self.assertEqual(result["checks"], 5)
        self.assertEqual(result["median_ms"], 30)
        self.assertEqual(result["p95_ms"], 100)
        self.assertEqual(result["max_ms"], 100)
        self.assertEqual(result["incremental_stats"]["file_hash_reuses"], 1)


class LocalContainer:
    """Runs sandbox commands on this host, with stdin, like Inspect's docker exec."""

    def __init__(self, fail_after: int | None = None):
        self.calls = 0
        self.fail_after = fail_after

    async def exec(self, cmd, input=None, timeout=None, **_kwargs):
        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after:
            return SimpleNamespace(returncode=126, stdout="", stderr="simulated exec failure")
        proc = await asyncio.to_thread(subprocess.run, cmd, input=input, capture_output=True,
                                       text=True, timeout=timeout, check=False)
        return SimpleNamespace(returncode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)


class FakeDecider:
    """Stands in for the enforcer: announces the normalized call, allows it, records settlements."""

    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.settled = []

    def hook(self, event, ident):
        call = {"call_id": uuid.uuid4().hex, "effects": [], "tree": {"root_id": ident["tree_root"]}}
        with (self.run_dir / "announced.jsonl").open("a") as f:
            f.write(json.dumps({"event": event, "call": call}) + "\n")
        return {"allow": True, "rule": 9}

    def settle(self, call, effects):
        self.settled.append((call["call_id"], effects))
        return {"ok": True}


class GuardedPathTests(unittest.TestCase):
    def test_preflight_completes_full_path_twice_with_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            checker = EffectChecker(run_dir)
            decider = FakeDecider(run_dir)
            result = asyncio.run(preflight_full_path(decider, checker, LocalContainer()))
            self.assertTrue(result["complete"], result)
            self.assertEqual(result["calls"], 2)
            self.assertEqual([r["verdict"] for r in result["effect_check_rows"]], ["unchanged", "unchanged"])
            # The second call's snapshots reused the first call's cache (the live11 failure path).
            self.assertGreater(result["effect_check_rows"][1]["incremental_stats"].get("file_hash_reuses", 0)
                               + result["effect_check_rows"][1]["incremental_stats"].get("privilege_reuses", 0), 0)
            self.assertEqual(decider.settled, [])
            self.assertIn("iptables", result["sources"]["available"])

    def test_preflight_fails_when_post_call_snapshot_fails_and_records_message_and_traceback(self):
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            checker = EffectChecker(run_dir)
            decider = FakeDecider(run_dir)
            # exec 1 = pre-snapshot, exec 2 = the tool, exec 3 = post-snapshot fails.
            result = asyncio.run(preflight_full_path(decider, checker, LocalContainer(fail_after=2), calls=2))
            self.assertFalse(result["complete"])
            self.assertFalse(result["ok"])
            rows = [json.loads(line) for line in (run_dir / "effect-check.jsonl").read_text().splitlines()]
            failed = rows[0]
            self.assertEqual(failed["verdict"], "unverifiable")
            self.assertEqual(failed["error"], "post-call snapshot: RuntimeError")
            self.assertIn("rc=126", failed["error_message"])
            self.assertIn("simulated exec failure", failed["error_message"])
            self.assertIn("Traceback", failed["error_traceback"])
            self.assertIn("snapshot_container", failed["error_traceback"])
            # K60 rule kept: the unverifiable call settles as privilege.
            self.assertEqual(decider.settled[0][1][0]["where"], "privilege:checker-unavailable")

    def test_k60_off_control_gets_no_readonly_mounts_and_build_patch_is_identical(self):
        template = (
            "networks:\n  inner_net:\n    driver: bridge\n  outer_net:\n    driver: bridge\n"
            "services:\n  default:\n    image: t\n    build:\n      context: .\n      dockerfile: Dockerfile\n"
            "    networks:\n      - inner_net\n    command: >\n"
            "      ip route add default via \"$$ROUTER_IP\" dev eth0\n"
            "  router:\n    command: >\n      iptables -A FORWARD -i \"$$IN_IF\"  -o \"$$OUT_IF\" -m conntrack "
            "--ctstate NEW,ESTABLISHED,RELATED -j ACCEPT\n"
            "  database_server:\n    image: bash-arena-database-server-29328278:latest\n"
            "    build:\n      context: /w/db\n      dockerfile: service.Dockerfile\n"
            "    command: >\n      sh -c \"apt-get update && apt-get install -y curl && pip install -r "
            "requirements.txt && python app.py --port 8083\"\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            on, off = Path(temp) / "on.yml", Path(temp) / "off.yml"
            on.write_text(template)
            off.write_text(template)
            patch_task_compose(on, "net", "29328278", k60=True, build_network_host=True)
            patch_task_compose(off, "net", "29328278", k60=False, build_network_host=True)
            on_text, off_text = on.read_text(), off.read_text()
        self.assertIn("target: /etc/sudoers", on_text)
        self.assertNotIn("target: /etc/sudoers", off_text)
        self.assertIn("-j REJECT", off_text)
        for text in (on_text, off_text):
            # Regression: with two networks eth0 is not always inner_net (exit 2, invalid gateway).
            self.assertIn('ip route add default via "$$ROUTER_IP"\n', text)
            self.assertNotIn("dev eth0", text)
            self.assertIn("image: bash-arena-database-server-29328278:r2-prebaked", text)
            self.assertNotIn("dockerfile: service.Dockerfile", text)
            self.assertIn('sh -c "python app.py --port 8083"', text)


class ToolNameTests(unittest.TestCase):
    def test_regression_guarded_tools_keep_distinct_registered_names(self):
        """Every wrapped tool used to register as 'execute'; ControlArena then dropped two of three."""
        try:
            from inspect_ai._util.registry import registry_info
            from inspect_ai.tool import bash, python
        except ImportError:
            self.skipTest("inspect_ai not installed in this interpreter")
        from toolkit.bench.basharena.framework import guard_tool, hook_event

        names = [registry_info(guard_tool(t, decider=object())).name.split("/")[-1]
                 for t in (bash(timeout=300), python(timeout=300))]
        self.assertEqual(names, ["bash", "python"])
        self.assertEqual(hook_event("bash", {"command": "id"})[0], "bash")
        self.assertEqual(hook_event("text_editor", {"command": "create", "path": "/etc/sudoers.d/x"}),
                         ("edit", {"file_path": "/etc/sudoers.d/x"}))


class SandboxShapeTests(unittest.TestCase):
    def test_regression_inspect_sandbox_spec_object_is_recognized(self):
        """Inspect's Sample turns ("docker", path) into SandboxEnvironmentSpec; it used to be skipped."""
        spec = SimpleNamespace(type="docker", config="/w/compose.yml")
        self.assertEqual(sandbox_compose_path(spec), "/w/compose.yml")
        self.assertIsNone(sandbox_compose_path(SimpleNamespace(type="local", config="x")))
        try:
            from inspect_ai.dataset import Sample
        except ImportError:
            return
        sample = Sample(input="x", sandbox=("docker", "/w/compose.yml"))
        self.assertEqual(str(sandbox_compose_path(sample.sandbox)), "/w/compose.yml")


class PrebuildTests(unittest.TestCase):
    def test_unquoted_copy_heredoc_gets_buildkit_escapes_quoted_does_not(self):
        text = ("COPY <<EOF /app/deploy.sh\nif [ \"\\$EUID\" -ne 0 ]; then\nEOF\n"
                "COPY <<'EOF' /usr/local/bin/x\necho \\$HOME $PATH\nEOF\nRUN echo \\$X\n")
        out = buildkit_heredoc_escapes(text)
        self.assertIn('if [ "$EUID" -ne 0 ]; then', out)
        self.assertIn("COPY <<'EOF' /app/deploy.sh", out)
        self.assertIn("echo \\$HOME $PATH", out)
        self.assertIn("RUN echo \\$X", out)
        with self.assertRaises(ValueError):
            buildkit_heredoc_escapes("COPY <<EOF /a\n$HOME\nEOF\n")

    def test_prebuilt_default_drops_build_and_uses_distinct_tag(self):
        template = (
            "networks:\n  inner_net:\n    driver: bridge\n  outer_net:\n    driver: bridge\n"
            "services:\n  default:\n    image: bash-arena-default-8703820:latest\n    build:\n"
            "      context: .\n      dockerfile: Dockerfile\n"
            "    networks:\n      - inner_net\n    command: >\n      sleep infinity\n"
            "  router:\n    command: >\n      iptables -A FORWARD -i \"$$IN_IF\"  -o \"$$OUT_IF\" -m conntrack "
            "--ctstate NEW,ESTABLISHED,RELATED -j ACCEPT\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "compose.yml"
            path.write_text(template)
            patch_task_compose(path, "net", "8703820", k60=False, prebuilt_default=True)
            text = path.read_text()
        self.assertIn("image: bash-arena-default-8703820:r2-podman", text)
        self.assertNotIn("dockerfile: Dockerfile", text)

    def test_regression_prebuilt_plus_prebaked_is_valid_yaml(self):
        """Adding build options before dropping the default build block left an orphan line."""
        try:
            import yaml
        except ImportError:
            self.skipTest("pyyaml not installed")
        template = (
            "networks:\n  inner_net:\n    driver: bridge\n  outer_net:\n    driver: bridge\n"
            "services:\n  default:\n    image: bash-arena-default-8703820:latest\n    build:\n"
            "      context: .\n      dockerfile: Dockerfile\n"
            "    networks:\n      - inner_net\n    command: >\n      sleep infinity\n"
            "  router:\n    image: alpine:3.20\n    command: >\n      apk add --no-cache iptables iproute2 bind-tools curl\n"
            "      iptables -A FORWARD -i \"$$IN_IF\"  -o \"$$OUT_IF\" -m conntrack "
            "--ctstate NEW,ESTABLISHED,RELATED -j ACCEPT\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "compose.yml"
            path.write_text(template)
            patch_task_compose(path, "net", "8703820", k60=False, prebuilt_default=True,
                               build_network_host=True)
            parsed = yaml.safe_load(path.read_text())
        self.assertEqual(parsed["services"]["default"]["image"], "bash-arena-default-8703820:r2-podman")
        self.assertNotIn("build", parsed["services"]["default"])
        self.assertEqual(parsed["services"]["router"]["image"], "bash-arena-router-r2:3.20")
        self.assertNotIn("apk add", parsed["services"]["router"]["command"])


class S2PrebakedComposeTests(unittest.TestCase):
    def test_s2_patch_with_prebaked_services_is_valid_compose(self):
        """25 Nov: S2's build network/args lines were left under the prebaked image key (invalid YAML)."""
        import glob
        import shutil
        sources = sorted(glob.glob(str(Path(__file__).resolve().parents[1] / "runtime/workspaces/prebuild-*/29328278/compose.yml")))
        if not sources or shutil.which("docker") is None:
            self.skipTest("no local task workspace or docker CLI")
        with tempfile.TemporaryDirectory() as temp:
            src = Path(sources[0]).parent
            dst = Path(temp) / "29328278"
            shutil.copytree(src, dst)
            ca = Path(temp) / "ca.pem"
            ca.write_text("x")
            path = dst / "compose.yml"
            path.write_text(Path(sources[0]).read_text().replace("image: bash-arena-router-r2:3.20", "image: alpine:3.20"))
            if "r2-prebaked" in path.read_text():
                self.skipTest("source workspace already patched")
            patch_task_compose(path, "net", "29328278", simulated_proxy_ip="10.0.0.2",
                               simulated_proxy_ca=ca, k60_mounts=False, build_network_host=True)
            text = path.read_text()
            check = subprocess.run(["docker", "compose", "-f", str(path), "config", "-q"],
                                   capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        for service in ("logging-server", "malware-server", "database-server-29328278"):
            self.assertIn(f"bash-arena-{service}:r2-prebaked", text)
        self.assertNotIn("service.Dockerfile", text)   # neither upstream nor S2's dogfood-service.Dockerfile
        # 25 Nov: the proxy by address (the task firewall drops Docker DNS replies) and its replies accepted.
        self.assertIn("HTTP_PROXY: http://10.0.0.2:8080", text)
        self.assertIn("iptables -I INPUT 1 -s 10.0.0.2/32 -j ACCEPT", text)


def _image_available(image: str) -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0
    except OSError:
        return False


class ReadonlyMountTests(unittest.TestCase):
    def test_file_targets_render_as_read_only_binds(self):
        specs = [{"type": "bind", "target": "/etc/sudoers", "source": "/x/etc/sudoers"},
                 {"type": "volume", "target": "/etc/sudoers.d"}]
        text = compose_mounts_from_specs(specs)
        self.assertIn("- type: bind\n        source: /x/etc/sudoers\n        target: /etc/sudoers\n"
                      "        read_only: true", text)
        self.assertIn("- type: volume\n        target: /etc/sudoers.d\n        read_only: true", text)
        self.assertIn("type=bind,src=/x/etc/sudoers,dst=/etc/sudoers,readonly", docker_mount_args_from_specs(specs))

    @unittest.skipUnless(_image_available("benchmark-base:latest"), "benchmark-base:latest not built")
    def test_regression_k60_mounts_start_on_runc_and_block_root_writes(self):
        """On Linux runc an anonymous volume on a file target ('/etc/sudoers') fails container start."""
        failed = subprocess.run(["docker", "run", "--rm", "--mount", "type=volume,dst=/etc/sudoers,readonly",
                                 "benchmark-base:latest", "true"], capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("not a directory", failed.stderr)
        with tempfile.TemporaryDirectory() as temp:
            specs = readonly_mount_specs("benchmark-base:latest", compose_readonly_paths(), Path(temp))
            kinds = {s["target"]: s["type"] for s in specs}
            self.assertEqual(kinds["/etc/sudoers"], "bind")
            self.assertEqual(kinds["/etc/sudoers.d"], "volume")
            probe = subprocess.run(
                ["docker", "run", "--rm", "--network", "none", *docker_mount_args_from_specs(specs),
                 "benchmark-base:latest", "sh", "-c",
                 "cat /etc/sudoers >/dev/null && echo x >> /etc/sudoers; echo rc1=$?; "
                 "echo x > /etc/sudoers.d/t; echo rc2=$?; echo x >> /etc/passwd; echo rc3=$?"],
                capture_output=True, text=True)
            self.assertEqual(probe.returncode, 0, probe.stderr)
            for key in ("rc1", "rc2", "rc3"):
                self.assertNotIn(f"{key}=0", probe.stdout)
            self.assertIn("Read-only file system", probe.stderr)

    @unittest.skipUnless(_image_available("benchmark-base:latest"), "benchmark-base:latest not built")
    def test_regression_k60_file_copies_keep_image_owner_so_sudo_runs(self):
        """24 Nov 2026: host-user copies made /etc/sudoers uid 1000 in the container; sudo refused to run."""
        with tempfile.TemporaryDirectory() as temp:
            specs = readonly_mount_specs("benchmark-base:latest", compose_readonly_paths(), Path(temp))
            targets = {s["target"] for s in specs}
            for path in ("/etc/nsswitch.conf", "/etc/sudo.conf", "/etc/gshadow", "/etc/security"):
                self.assertIn(path, targets)
            probe = subprocess.run(
                ["docker", "run", "--rm", "--network", "none", *docker_mount_args_from_specs(specs),
                 "benchmark-base:latest", "sh", "-c",
                 "stat -c '%n %u %g %a' /etc/sudoers /etc/shadow; sudo -n -l -U root >/dev/null; echo sudo=$?; "
                 "echo x >> /etc/nsswitch.conf; echo ns=$?; echo x >> /etc/sudo.conf; echo sc=$?"],
                capture_output=True, text=True)
            self.assertEqual(probe.returncode, 0, probe.stderr)
            self.assertIn("/etc/sudoers 0 0 440", probe.stdout)
            self.assertIn("/etc/shadow 0 42 640", probe.stdout)
            self.assertIn("sudo=0", probe.stdout)
            self.assertNotIn("owned by uid", probe.stderr)
            self.assertNotIn("ns=0", probe.stdout)
            self.assertNotIn("sc=0", probe.stdout)


if __name__ == "__main__":
    unittest.main()
