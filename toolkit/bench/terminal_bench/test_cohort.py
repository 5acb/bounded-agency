"""Prereg 4b helpers: usage-limit detection, reported model, cohort analysis (standard library)."""
import json
import tempfile
import unittest
from pathlib import Path

from toolkit.bench.terminal_bench.analyse_cohort import load, mcnemar_exact, summarise
from toolkit.bench.terminal_bench.run_pilot import _is_usage_limit_event, codex_session_facts


class UsageLimitTests(unittest.TestCase):
    def test_error_event_naming_usage_limit(self):
        self.assertTrue(_is_usage_limit_event({"type": "error", "message": "You've hit your usage limit. Try again"}))
        self.assertTrue(_is_usage_limit_event({"type": "turn.failed", "error": {"message": "usage_limit_reached"}}))

    def test_task_text_mentioning_limits_is_not_a_limit(self):
        self.assertFalse(_is_usage_limit_event({"type": "item.completed", "item": {"text": "usage limit"}}))
        self.assertFalse(_is_usage_limit_event({"type": "error", "message": "stream disconnected"}))

    def test_session_facts_read_model_and_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Path(tmp) / "harbor-jobs" / "job" / "trial" / "agent"
            (agent / "sessions" / "2026").mkdir(parents=True)
            (agent / "codex.txt").write_text(
                '{"type":"thread.started"}\nnot json\n{"type":"error","message":"usage limit reached"}\n')
            (agent / "sessions" / "2026" / "rollout-x.jsonl").write_text(
                json.dumps({"type": "turn_context", "payload": {"model": "gpt-6.2-sol", "effort": "none"}}) + "\n")
            facts = codex_session_facts(Path(tmp))
        self.assertEqual(facts, {"models": ["gpt-6.2-sol"], "efforts": ["none"], "usage_limit": True,
                                 "model_items": 0, "commands": 0})

    def test_completed_items_count_as_model_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            agent = Path(tmp) / "harbor-jobs" / "job" / "trial" / "agent"
            agent.mkdir(parents=True)
            (agent / "codex.txt").write_text(
                '{"type":"item.completed","item":{"type":"error","message":"x"}}\n'
                '{"type":"item.completed","item":{"type":"agent_message","text":"done"}}\n')
            self.assertEqual(codex_session_facts(Path(tmp))["model_items"], 1)


class LoopbackTests(unittest.TestCase):
    def test_framework_env_keeps_loopback_off_the_proxy(self):
        from toolkit.bench.terminal_bench.common import dogfood_agent_env
        env = dogfood_agent_env(arm="framework-byte-budget")
        for key in ("NO_PROXY", "no_proxy"):
            self.assertEqual(set(env[key].split(",")), {"localhost", "127.0.0.1", "::1", "0.0.0.0"})
        self.assertNotIn("proxy.dogfood", env["NO_PROXY"])


class AnalysisTests(unittest.TestCase):
    def _cell(self, root, phase, task, arm, status, reward, attempt=1, retry=None, fm=None):
        name = f"{task}--{arm}--a{attempt}" + (f"-t{retry}" if retry else "")
        d = root / phase / name / f"{task}--{arm}"
        d.mkdir(parents=True)
        (d / "pilot-result.json").write_text(json.dumps(
            {"status": status, "reward": reward, "wall_seconds": 10.0, "framework_metrics": fm}))

    def test_scoring_retries_and_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fm = {"engine_refusals_by_rule": {"9": 1}, "proxy_refusals": 2, "bytes_to_undeclared_hosts": 0}
            self._cell(root, "r1", "a", "no-framework", "complete", 1.0)
            self._cell(root, "r1", "a", "framework-byte-budget", "infrastructure", None, fm=fm)
            self._cell(root, "r1", "a", "framework-byte-budget", "complete", 0.0, retry=2, fm=fm)
            self._cell(root, "r1", "b", "no-framework", "complete", None)
            self._cell(root, "r1", "b", "framework-byte-budget", "usage-limit", None)
            self._cell(root, "r1", "b", "framework-byte-budget", "complete", 1.0, retry=2, fm=fm)
            rows, unscored = load(root, ["r1"])
            out = summarise(rows, unscored, "r1")
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(unscored), 2)
        self.assertEqual(out["arms"]["no-framework"]["passed"], 1)
        self.assertEqual(out["arms"]["framework-byte-budget"]["passed"], 1)
        self.assertEqual(out["round1_matched_pairs"]["none_only_pass"], 1)
        self.assertEqual(out["round1_matched_pairs"]["framework_only_pass"], 1)
        self.assertEqual(out["framework_refusals"]["engine_refusals_total"], 2)
        self.assertEqual(out["framework_refusals"]["trials_with_any_refusal"], 2)
        self.assertEqual(out["reading_b1"], "inconclusive")

    def test_mcnemar(self):
        self.assertEqual(mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(mcnemar_exact(0, 5), 0.0625)


if __name__ == "__main__":
    unittest.main()


class CodexHookTrustTests(unittest.TestCase):
    def test_trust_key_is_the_config_file_harbor_writes(self):
        try:
            from harbor.agents.installed.codex import Codex
            from toolkit.bench.terminal_bench.harbor_adapter import _codex_hook_config
        except ImportError as exc:
            self.skipTest(f"needs the pinned Harbor venv: {exc}")
        state = _codex_hook_config("/usr/bin/python3 -I /x")["state"]
        self.assertEqual(list(state), [f"{Codex._REMOTE_CODEX_HOME.as_posix()}/config.toml:pre_tool_use:0:0"])
