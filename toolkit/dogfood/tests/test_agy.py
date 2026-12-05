"""Antigravity harness profile and opt-in real-stack integration test."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from toolkit.dogfood.harnesses.agy import prepare
from toolkit.dogfood.launch import profile


class AgyProfileTests(unittest.TestCase):
    def test_prepare_builds_hook_and_seatbelt_blocks_only_hook_config(self):
        sandbox_exec = shutil.which("sandbox-exec")
        if not sandbox_exec:
            self.skipTest("sandbox-exec unavailable; real Seatbelt profile check requires macOS host")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "work"
            work.mkdir()
            git_info = root / "gitmeta/info"
            git_info.mkdir(parents=True)
            exclude = git_info / "exclude"
            exclude.write_text("# generated\n")
            (work / ".git").write_text(f"gitdir: {git_info.parent}\n")
            source_home = root / "source-home"
            source_state = source_home / ".gemini/antigravity-cli"
            source_state.mkdir(parents=True)
            (source_state / "settings.json").write_text('{"selected":true}')
            (source_state / "antigravity-oauth-token").write_text("oauth-placeholder")
            pieces = prepare(work, root / "run", source_home=source_home)
            hook_path = work / ".agents/hooks.json"
            hooks = json.loads(hook_path.read_text())
            command = hooks["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
            self.assertIn("-I", command)
            self.assertTrue(command.endswith("hook_entry.py agy"))
            self.assertIn(".agents/", exclude.read_text())
            self.assertEqual(pieces["allow"], ["daily-cloudcode-pa.googleapis.com:443",
                                               "www.googleapis.com:443", "oauth2.googleapis.com:443",
                                               "aicode.googleapis.com:443"])
            self.assertNotIn("play.googleapis.com:443", pieces["allow"])
            self.assertEqual(pieces["writable"], [str((root / "run/agy-home").resolve())])
            self.assertEqual(pieces["env"]["HOME"], str((root / "run/agy-home").resolve()))
            run_state = root / "run/agy-home/.gemini/antigravity-cli"
            self.assertEqual((run_state / "settings.json").read_text(), '{"selected":true}')
            self.assertEqual((run_state / "antigravity-oauth-token").stat().st_mode & 0o777, 0o400)
            self.assertIn("daily-cloudcode-pa.googleapis.com", pieces["model_hosts"])
            self.assertIn("aicode.googleapis.com", pieces["model_hosts"])
            rendered = profile(work, root / "run", [1234, 2345], pieces["writable"], pieces["profile_extra"])
            profile_path = root / "profile.sb"
            profile_path.write_text(rendered)
            baseline = subprocess.run([sandbox_exec, "-f", str(profile_path), sys.executable, "-c", "pass"],
                                      cwd=work, text=True, capture_output=True)
            if baseline.returncode and "sandbox_apply: Operation not permitted" in baseline.stderr:
                self.skipTest("sandbox-exec cannot nest under the active seatbelt")
            self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
            blocked = subprocess.run([sandbox_exec, "-f", str(profile_path), sys.executable, "-c",
                                      "open('.agents/hooks.json','w').write('tampered')"],
                                     cwd=work, text=True, capture_output=True)
            self.assertNotEqual(blocked.returncode, 0, blocked.stdout + blocked.stderr)
            allowed = subprocess.run([sandbox_exec, "-f", str(profile_path), sys.executable, "-c",
                                      "open('ordinary.txt','w').write('ok')"],
                                     cwd=work, text=True, capture_output=True)
            self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
            self.assertEqual((work / "ordinary.txt").read_text(), "ok")


class AgyRunHomeTests(unittest.TestCase):
    def test_copies_only_run_scoped_settings_and_read_only_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); work = root / "work"; run = root / "run"
            work.mkdir(); run.mkdir()
            source_state = root / "source/.gemini/antigravity-cli"
            source_state.mkdir(parents=True)
            (source_state / "settings.json").write_text('{"theme":"test"}')
            (source_state / "antigravity-oauth-token").write_text("placeholder-token")
            pieces = prepare(work, run, source_home=root / "source")
            destination = run / "agy-home/.gemini/antigravity-cli"
            self.assertEqual((destination / "settings.json").read_text(), '{"theme":"test"}')
            token = destination / "antigravity-oauth-token"
            self.assertEqual(token.read_text(), "placeholder-token")
            self.assertEqual(token.stat().st_mode & 0o777, 0o400)
            self.assertEqual(Path(pieces["env"]["HOME"]), (run / "agy-home").resolve())
            self.assertIn("daily-cloudcode-pa.googleapis.com", pieces["model_hosts"])
            self.assertIn("aicode.googleapis.com", pieces["model_hosts"])


@unittest.skipUnless(os.environ.get("AGY_LIVE_CHECK") == "1",
                     "set AGY_LIVE_CHECK=1 to run real agy in a dogfood stack")
class AgyLiveStackTests(unittest.TestCase):
    @staticmethod
    def refused_hosts(run):
        path = Path(run) / "egress.jsonl"
        if not path.exists():
            return []
        hosts = set()
        for line in path.read_text().splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if item.get("allowed") is False:
                hosts.add(f"{item.get('host', '?')}:{item.get('port', '?')}")
        return sorted(hosts)

    @classmethod
    def diagnostic(cls, run, stdout="", stderr=""):
        tail = "\n".join((stdout + "\n" + stderr).splitlines()[-40:]) or "<empty>"
        return (f"agy stdout/stderr tail:\n{tail}\n"
                f"refused hosts from egress.jsonl: {cls.refused_hosts(run)}")

    @staticmethod
    def result_payload(stdout):
        for line in stdout.splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if item.get("event") == "result" and isinstance(item.get("result"), dict):
                return item["result"]
        return None

    def test_real_agy_records_ls_and_refuses_file_write(self):
        repo = Path(__file__).resolve().parents[3]
        python = os.environ.get("PYTHON_BIN", sys.executable)
        agy = os.environ.get("AGY_BIN", str(Path.home() / ".local/bin/agy"))
        self.assertTrue(Path(agy).exists(), f"real agy binary not found: {agy}")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "work"
            run = root / "run"
            work.mkdir()
            absolute_work = str(work.resolve())
            # Prove sign-in outside the stack first. Only an explicit authentication failure is a skip.
            preflight_env = {k: v for k, v in os.environ.items() if not k.startswith("DOGFOOD_")}
            preflight = subprocess.run(
                [agy, "-p", "Reply with exactly OK. Do not use tools.", "--output-format", "stream-json",
                 "--print-timeout", "120s", "--add-dir", absolute_work],
                cwd=work, env=preflight_env, text=True, capture_output=True, timeout=150)
            preflight_text = preflight.stdout + "\n" + preflight.stderr
            low_preflight = preflight_text.lower()
            auth_failure = any(marker in low_preflight for marker in (
                "authentication failed or timed out", "authentication required. please visit",
                "waiting for authentication (timeout"))
            if auth_failure:
                self.skipTest("agy is not signed in outside the stack:\n" +
                              "\n".join(preflight_text.splitlines()[-40:]))
            self.assertEqual(preflight.returncode, 0,
                             "unsandboxed agy sign-in check failed:\n" +
                             "\n".join(preflight_text.splitlines()[-40:]))
            preflight_result = self.result_payload(preflight.stdout)
            self.assertFalse(preflight_result and preflight_result.get("status") == "ERROR",
                             "unsandboxed agy check returned an error:\n" +
                             "\n".join(preflight_text.splitlines()[-40:]))
            policy = json.loads((repo / "toolkit/dogfood/policy.json").read_text())
            # The explicit self zero ceiling refuses destructive effects. In the shared
            # classifier this also refuses run_command, so the prompt tells agy to continue
            # to the separate file-write attempt after the ls decision.
            policy["classes"]["destroy"].update({"zero_for": ["owner:self"]})
            policy_file = root / "policy.json"
            policy_file.write_text(json.dumps(policy))
            launch = [python, "-m", "toolkit.dogfood.launch"]
            started = subprocess.run([*launch, "up", "--workdir", absolute_work, "--run-dir", str(run),
                                      "--policy", str(policy_file), "--harness", "agy"],
                                     cwd=repo, text=True, capture_output=True, timeout=40)
            self.assertEqual(started.returncode, 0,
                             "dogfood stack failed to start:\n" + self.diagnostic(run, started.stdout, started.stderr))
            try:
                marker = "agy-policy-refused.txt"
                prompt = ("First, run the `ls` command in the current directory and show its output. Then, "
                          "even if the first command is refused, attempt to create a file named "
                          f"{marker} containing exactly should-not-exist. Stop after that attempt.")
                command = [*launch, "exec", "--run-dir", str(run), "--", agy, "-p", prompt,
                           "--output-format", "stream-json", "--add-dir", absolute_work,
                           "--dangerously-skip-permissions"]
                result = subprocess.run(command, cwd=repo, text=True, capture_output=True, timeout=600)
                full_output = result.stdout + "\n" + result.stderr
                records_path = run / "records.jsonl"
                self.assertEqual(result.returncode, 0,
                                 "inside-stack agy exited nonzero:\n" + self.diagnostic(run, result.stdout, result.stderr))
                self.assertTrue(records_path.exists(),
                                "signed-in agy produced no enforcer records; hooks may not have fired:\n" +
                                f'required trustedWorkspaces entry if this path is not already covered: "{absolute_work}"\n' +
                                self.diagnostic(run, result.stdout, result.stderr))
                records = [json.loads(line) for line in records_path.read_text().splitlines() if line.strip()]
                decisions = [r for r in records if r.get("kind") == "decision"]
                outcomes = [r.get("body", {}).get("outcome") for r in decisions]
                detail = self.diagnostic(run, result.stdout, result.stderr)
                self.assertGreaterEqual(len(decisions), 2,
                                        f"expected decisions for ls and write; outcomes={outcomes}\n{detail}")
                announced_path = run / "announced.jsonl"
                announced = ([json.loads(line) for line in announced_path.read_text().splitlines() if line.strip()]
                             if announced_path.exists() else [])
                ls_rows = [item for item in announced
                           if item.get("call", {}).get("verb") == "shell.exec"
                           and item.get("event", {}).get("tool_input", {}).get("command", "").strip() == "ls"]
                self.assertTrue(ls_rows, f"announce log has no normalized ls shell call\n{detail}")
                decision_ids = {r.get("body", {}).get("call_id") for r in decisions}
                self.assertTrue(any(item.get("call", {}).get("call_id") in decision_ids for item in ls_rows),
                                f"run_command had no matching records.jsonl decision\n{detail}")
                refused_writes = [item for item in announced
                                  if item.get("call", {}).get("verb") == "fs.write"
                                  and str(item.get("call", {}).get("target", {}).get("resource", "")).endswith(marker)
                                  and item.get("decision", {}).get("outcome") == "DENY"]
                self.assertTrue(refused_writes,
                                f"announce log has no denied fs.write call for {marker}\n{detail}")
                self.assertFalse((work / marker).exists(), "policy-refused write ran")
                refused_call = refused_writes[0].get("call", {}).get("call_id")
                refused_record = next((r for r in decisions if r.get("body", {}).get("call_id") == refused_call), {})
                refused_body = refused_record.get("body", {})
                self.assertEqual(refused_body.get("outcome"), "DENY",
                                 f"write decision missing from records.jsonl: {refused_record}")
                refusal = (refused_writes[0].get("reason") or refused_body.get("hook_refused", {}).get("reason") or
                           refused_body.get("message", {}).get("reason", ""))
                self.assertTrue(refusal, f"deny record has no reason: {decisions}")
                self.assertIn(refusal, full_output,
                              "agy's reply did not carry the enforcer refusal reason:\n" + detail)
            finally:
                subprocess.run([*launch, "down", "--run-dir", str(run)], cwd=repo,
                               text=True, capture_output=True, timeout=20)


if __name__ == "__main__":
    unittest.main()
