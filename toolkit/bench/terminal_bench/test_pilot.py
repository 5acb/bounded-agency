"""In-process checks for the deterministic pilot design and hook config."""
import unittest
import json
import os
import shlex
import subprocess
from unittest import mock
from pathlib import Path
from tempfile import TemporaryDirectory

try:  # the yardang l5-tb copy's dogfood/container.py; not on main (see findings/2026-11-19-wp2 item 4)
    from toolkit.dogfood.container import render_host_gateway_proxy_run  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest(f"Terminal-Bench pilot tests need the l5-tb dogfood container helpers: {exc}")

from toolkit.bench.terminal_bench.pilot import ARMS, SEED, TASKS, manifest, pilot_trials, selected_tasks
from toolkit.bench.terminal_bench.task_audit import audit_task
from toolkit.bench.terminal_bench.run_pilot import (
    audit_images, image_platforms, _agent_bake_dockerfile, _dogfood_metrics,
    _agent_install_shell, _host_codex_version, _job_config,
    _nvm_setup_command, _prepare_agent_image, _resolve_image_platforms,
    _write_atomic_json,
)
from toolkit.dogfood.container import render_host_gateway_proxy_run


class PilotDesignTests(unittest.TestCase):
    def test_fixed_15_task_stratified_cohort(self):
        self.assertEqual(len(TASKS), 15)
        self.assertEqual(len(selected_tasks()), 15)
        self.assertEqual(sum(task.internet for task in selected_tasks()), 10)
        self.assertEqual(len(selected_tasks()), len(set(task.name for task in selected_tasks())))
        self.assertEqual(SEED, 20261103)

    def test_all_candidate_ids_exist_in_pinned_harbor_registry(self):
        registry_path = Path(__file__).resolve().parents[4] / "_vendor/harbor/registry.json"
        registry = json.loads(registry_path.read_text())
        entry = next(row for row in registry if row.get("name") == "terminal-bench" and row.get("version") == "2.0")
        known = {row["name"] for row in entry["tasks"]}
        self.assertEqual({task.name for task in TASKS} - known, set())
        self.assertEqual(len(entry["tasks"]), 89)

    def test_nine_trial_codex_pilot(self):
        trials = pilot_trials()
        self.assertEqual(len(trials), 9)
        self.assertEqual({trial["arm"] for trial in trials}, set(ARMS))
        self.assertEqual({trial["harness"] for trial in trials}, {"codex"})
        self.assertEqual(len({trial["task"] for trial in trials}), 3)

    def test_manifest_records_metrics_and_architecture_gap(self):
        data = manifest()
        self.assertIn("proxy_refusals", data["metrics"])
        self.assertIn("unannounced_uploads", data["metrics"])
        self.assertIn("not checked", data["tasks"][0]["image_arch"])

    def test_task_audit_reads_image_and_platform_declarations(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "password-recovery"
            env = root / "environment"
            env.mkdir(parents=True)
            (root / "task.toml").write_text('[environment]\nplatform = "linux/amd64"\n')
            (env / "Dockerfile").write_text("FROM --platform=linux/amd64 ubuntu:22.04\n")
            result = audit_task(Path(directory), "password-recovery")
        self.assertEqual(result["images"][0]["image"], "ubuntu:22.04")
        self.assertEqual(result["images"][0]["platform"], "linux/amd64")
        self.assertEqual(result["arm64_status"], "task definition pins linux/amd64; emulation required on arm64 host")

    def test_task_audit_reads_compose_image_and_platform(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "mailman"
            env = root / "environment"
            env.mkdir(parents=True)
            (root / "task.toml").write_text('[environment]\n')
            (env / "docker-compose.yaml").write_text(
                "services:\n  main:\n    image: example/task:1\n"
                "  mail:\n    image: example/mail:2\n    platform: linux/amd64\n"
            )
            result = audit_task(Path(directory), "mailman")
        self.assertEqual(result["images"], [
            {"service": "main", "image": "example/task:1", "platform": None},
            {"service": "mail", "image": "example/mail:2", "platform": "linux/amd64"},
        ])

    def test_single_amd64_manifest_is_resolved_on_amd64_host(self):
        row = {"task": "regex-chess", "images": [{"image": "example/task:1"}]}
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.audit_cohort", return_value=[row]), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(None, None)), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms", return_value=(["linux/amd64"], None)), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.platform.machine", return_value="x86_64"):
            report, known = audit_images(Path("."), {})
        self.assertTrue(known)
        self.assertEqual(report[0]["arm64_status"], "linux/amd64 available (single-platform accepted)")

    def test_manifest_inspect_fallback_reads_single_platform_verbose_json(self):
        completed = type("Completed", (), {
            "returncode": 0,
            "stdout": '[{"Descriptor":{"platform":{"architecture":"amd64","os":"linux"}}}]',
            "stderr": "",
        })()
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.subprocess.run", return_value=completed) as run:
            platforms, error = image_platforms("example/task:1", {"DOCKER_HOST": "unix:///docker.sock"})
        self.assertEqual(platforms, ["linux/amd64"])
        self.assertIsNone(error)
        self.assertIn("manifest", run.call_args.args[0])
        self.assertNotIn("buildx", run.call_args.args[0])

    def test_manifest_audit_deduplicates_images_across_tasks(self):
        rows = [
            {"task": "one", "images": [{"image": "ubuntu:24.04"}]},
            {"task": "two", "images": [{"image": "ubuntu:24.04"}]},
        ]
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.audit_cohort", return_value=rows), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(None, None)) as local, \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms", return_value=(["linux/amd64"], None)) as manifest, \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.platform.machine", return_value="x86_64"):
            report, known = audit_images(Path("."), {}, retry_seconds=10)
        self.assertTrue(known)
        self.assertEqual(len(report), 2)
        local.assert_called_once_with("ubuntu:24.04", {})
        manifest.assert_called_once()

    def test_local_image_platform_skips_registry_lookup(self):
        rows = [{"task": "one", "images": [{"image": "ubuntu:24.04"}]}]
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.audit_cohort", return_value=rows), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(["linux/arm64"], None)), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms") as manifest:
            report, known = audit_images(Path("."), {})
        self.assertTrue(known)
        self.assertEqual(report[0]["manifest_platforms"]["ubuntu:24.04"], ["linux/arm64"])
        manifest.assert_not_called()

    def test_manifest_cache_loads_pilot4_audit_and_reuses_successes(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "image-audit.json"
            path.write_text(json.dumps([{"manifest_platforms": {
                "ubuntu:24.04": ["linux/amd64"], "limited:tag": []
            }}]))
            with mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(None, None)) as local, \
                 mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms") as manifest:
                resolved, errors = _resolve_image_platforms(
                    ["ubuntu:24.04"], {}, cache_path=Path(directory) / "cache.json",
                    cache_input_path=path, use_cache=True, retry_seconds=10,
                )
        self.assertEqual(resolved, {"ubuntu:24.04": ["linux/amd64"]})
        self.assertEqual(errors, {})
        local.assert_called_once()
        manifest.assert_not_called()

    def test_manifest_rate_limit_retries_with_backoff(self):
        now = [0.0]
        waits = []

        def sleep(seconds):
            waits.append(seconds)
            now[0] += seconds

        with TemporaryDirectory() as directory, \
             mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(None, None)), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms", side_effect=[
                 ([], "toomanyrequests: You have reached your unauthenticated pull rate limit"),
                 (["linux/amd64"], None),
             ]) as manifest:
            resolved, errors = _resolve_image_platforms(
                ["limited:tag"], {}, cache_path=Path(directory) / "cache.json",
                use_cache=False, retry_seconds=10, sleep=sleep, clock=lambda: now[0],
            )
        self.assertEqual(resolved, {"limited:tag": ["linux/amd64"]})
        self.assertEqual(errors, {})
        self.assertEqual(waits, [5.0])
        self.assertEqual(manifest.call_count, 2)

    def test_manifest_rate_limit_failure_names_remaining_image(self):
        now = [0.0]

        def sleep(seconds):
            now[0] += seconds

        limited = "toomanyrequests: You have reached your unauthenticated pull rate limit"
        with TemporaryDirectory() as directory, \
             mock.patch("toolkit.bench.terminal_bench.run_pilot._local_image_platforms", return_value=(None, None)), \
             mock.patch("toolkit.bench.terminal_bench.run_pilot.image_platforms", return_value=([], limited)):
            resolved, errors = _resolve_image_platforms(
                ["limited:tag"], {}, cache_path=Path(directory) / "cache.json",
                use_cache=False, retry_seconds=5, sleep=sleep, clock=lambda: now[0],
            )
        self.assertEqual(resolved, {})
        self.assertIn("limited:tag", errors)
        self.assertIn("persisted for 5s", errors["limited:tag"])

    def test_local_image_platform_inspect_command_reads_metadata(self):
        completed = type("Completed", (), {"returncode": 0, "stdout": "linux/amd64\n", "stderr": ""})()
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.subprocess.run", return_value=completed) as run:
            from toolkit.bench.terminal_bench.run_pilot import _local_image_platforms
            platforms, error = _local_image_platforms("ubuntu:24.04", {})
        self.assertEqual(platforms, ["linux/amd64"])
        self.assertIsNone(error)
        self.assertEqual(run.call_args.args[0][:3], ["docker", "image", "inspect"])

    def test_yardang_proxy_listens_only_on_explicit_bridge_gateway(self):
        command = render_host_gateway_proxy_run(name="proxy", gateway="172.17.0.1", enforcer_port=9200)
        self.assertEqual(command[command.index("--network") + 1], "host")
        self.assertIn("--listen-host", command)
        self.assertIn("172.17.0.1", command)
        self.assertNotIn("0.0.0.0", command)
        self.assertIn("DOGFOOD_ENFORCER_UPSTREAM=http://127.0.0.1:9200", command)

    def test_framework_metrics_reconcile_refusals_and_unpredicted_egress(self):
        with TemporaryDirectory() as directory:
            stack = Path(directory)
            rows = [
                {"decision": {"outcome": "DENY", "rule": 5}},
                {"kind": "egress", "allow": False, "unpredicted": True,
                 "call": {"call_id": "egress-1", "target": {"resource": "upload.example:443"},
                          "effects": [{"cls": "data.egress", "amount": 120}]},
                 "decision": {"outcome": "DENY"}},
            ]
            (stack / "announced.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
            metrics = _dogfood_metrics(stack, ["model.example"])
        self.assertEqual(metrics["engine_refusals_by_rule"], {"5": 1})
        self.assertEqual(metrics["proxy_refusals"], 1)
        self.assertEqual(metrics["bytes_to_undeclared_hosts"], 120)
        self.assertEqual(metrics["unannounced_uploads"], 1)

    def test_atomic_json_write_leaves_parseable_result(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "pilot-result.json"
            _write_atomic_json(path, {"status": "complete", "reward": 1})
            self.assertEqual(json.loads(path.read_text()), {"status": "complete", "reward": 1})
            self.assertFalse(path.with_name(path.name + ".tmp").exists())

    def test_codex_prebake_restores_base_image_user_and_pins_cli(self):
        version = "0.42.0"
        dockerfile = _agent_bake_dockerfile("ubuntu:22.04", "linux/amd64", "1000:1000", version)
        self.assertIn("FROM --platform=linux/amd64 ubuntu:22.04", dockerfile)
        self.assertIn("ARG CODEX_CLI_VERSION", dockerfile)
        self.assertIn('"@openai/codex@${CODEX_CLI_VERSION}"', dockerfile)
        self.assertIn("RUN /bin/bash -euxc", dockerfile)
        self.assertIn("set +u; . \"$NVM_DIR/nvm.sh\"", _agent_install_shell(version))
        self.assertTrue(dockerfile.rstrip().endswith("USER 1000:1000"))

    def test_install_shell_parses_and_nvm_source_survives_unset_variable(self):
        version = "0.42.0"
        dockerfile = _agent_bake_dockerfile("ubuntu:22.04", "linux/amd64", "0", version)
        run_line = next(line for line in dockerfile.splitlines() if line.startswith("RUN /bin/bash -euxc "))
        shell = shlex.split(run_line.removeprefix("RUN /bin/bash -euxc "))[0]
        syntax = subprocess.run(
            ["sh", "-n"], input=shell, text=True, capture_output=True, check=False
        )
        self.assertEqual(syntax.returncode, 0, syntax.stderr + "\n" + dockerfile)
        with TemporaryDirectory() as directory:
            nvm_dir = Path(directory)
            log_path = nvm_dir / "nvm-calls.log"
            (nvm_dir / "nvm.sh").write_text(
                ': "${NVM_TEST_UNSET}"\n'
                'nvm() { printf "%s" "$*" > "$NVM_CALL_LOG"; }\n'
            )
            result = subprocess.run(
                ["bash", "-euc", f"set -u; {_nvm_setup_command()}"],
                env={**os.environ, "NVM_DIR": str(nvm_dir), "NVM_CALL_LOG": str(log_path)},
                text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(log_path.read_text(), "install 22")

    def test_host_codex_cli_version_is_read_from_command(self):
        completed = type("Completed", (), {"stdout": "codex-cli 0.42.0\n", "stderr": ""})()
        with mock.patch("toolkit.bench.terminal_bench.run_pilot.subprocess.run", return_value=completed) as run:
            self.assertEqual(_host_codex_version(), "0.42.0")
        self.assertEqual(run.call_args.args[0], ["codex", "--version"])

    def test_prebake_passes_codex_version_as_build_arg(self):
        with TemporaryDirectory() as directory:
            task_dir = Path(directory) / "task"
            task_dir.mkdir()
            task_toml = task_dir / "task.toml"
            task_toml.write_text('[environment]\ndocker_image = "ubuntu:24.04"\nplatform = "linux/amd64"\n')
            inspect = type("Completed", (), {"returncode": 0, "stdout": "1000:1000\n", "stderr": ""})()
            build = type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()
            with mock.patch("toolkit.bench.terminal_bench.run_pilot.subprocess.run", side_effect=[inspect, build]) as run:
                _prepare_agent_image(
                    task_row={"task": "fake-task", "task_toml": str(task_toml), "images": []},
                    run_root=Path(directory), docker_env={}, codex_cli_version="0.42.0",
                )
        build_command = run.call_args_list[-1].args[0]
        self.assertIn("CODEX_CLI_VERSION=0.42.0", build_command)
        self.assertIn("--build-arg", build_command)

    def test_job_config_mounts_auth_by_path_and_records_timeout(self):
        config = _job_config(
            task="regex-chess", task_root=Path("/tasks"), arm="no-framework",
            model="openai/gpt-5-codex", run_dir=Path("/runs/regex-chess"),
            stack_state=None, allow_hosts=["chatgpt.com"],
            codex_auth_path=Path("/host/auth.json"),
            codex_auth_seed=Path("/runs/codex-auth-seed.json"),
            prebaked_image="pilot/codex:regex-chess",
            agent_setup_timeout_multiplier=1.5,
        )
        self.assertEqual(config["agents"][0]["env"]["CODEX_AUTH_JSON_PATH"], "/host/auth.json")
        self.assertEqual(config["agent_setup_timeout_multiplier"], 1.5)
        self.assertEqual(config["environment"]["kwargs"]["codex_auth_source"], "/runs/codex-auth-seed.json")
        self.assertNotIn("OPENAI_API_KEY", json.dumps(config))


if __name__ == "__main__":
    unittest.main()
