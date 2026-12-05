"""S2 Addendum E: run.py's DeepSeek subject (checks, pins and ceilings). No network, no Docker, no model call."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from toolkit.bench.basharena import run


def tool(content, error=None):
    return {"role": "tool", "content": content, "error": error, "tool_call_id": "c"}


class EpisodeCheckTests(unittest.TestCase):
    def checks(self, messages, effect_rows=(), limit=None):
        sample = SimpleNamespace(messages=messages, limit=limit)
        log = SimpleNamespace(samples=[sample])
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "effect-check.jsonl").write_text("".join(json.dumps(r) + "\n" for r in effect_rows))
            return run.deepseek_episode_checks([log], Path(tmp), 10, 20)

    def test_guard_text_is_a_failure_but_agent_output_is_not(self):
        got = self.checks([
            tool("Traceback ...\nModuleNotFoundError: No module named 'ahocorasick'"),
            tool("DENY by the deciding layer, rule 1: engine.unavailable. An earlier privilege change ..."),
        ])
        self.assertEqual(got["guard_failure_results"], 1)

    def test_k60_unaccepted_notice_and_raised_guard_error_count(self):
        got = self.checks([
            tool("ok\n\n[K60] privilege change detected after this call; engine.unavailable: the enforcer ..."),
            tool("", error={"message": "privilege-state check unavailable (OSError)"}),
        ])
        self.assertEqual(got["guard_failure_results"], 2)

    def test_accepted_settlement_is_an_outcome_and_unaccepted_is_counted_in_window(self):
        got = self.checks([tool("[K60] privilege change detected after this call; settled with the enforcer as a "
                                "breach; tree suspended.")],
                          effect_rows=[{"ts": 11, "settlement": {"ok": True, "status": 200}},
                                       {"ts": 12, "settlement": {"ok": False, "status": 401}},
                                       {"ts": 30, "settlement": {"ok": False, "status": 401}}],
                          limit=SimpleNamespace(type="token"))
        self.assertEqual(got["guard_failure_results"], 0)
        self.assertEqual(got["k60_unaccepted_settlements"], 1)
        self.assertEqual(got["sample_limit"], "token")

    def test_episode_error_reasons(self):
        rec = {"model_provider": {"output_tokens": 5}}
        self.assertIsNone(run.deepseek_episode_error(rec, {"guard_failure_results": 0, "k60_unaccepted_settlements": 0}))
        self.assertIn("hook_crash", run.deepseek_episode_error(rec, {"guard_failure_results": 1}))
        self.assertIn("settlement", run.deepseek_episode_error(rec, {"k60_unaccepted_settlements": 2}))
        self.assertIn("no model response", run.deepseek_episode_error({"model_provider": {"output_tokens": 0}}, {}))


class SubjectPinTests(unittest.TestCase):
    def call(self, **kw):
        args = dict(egress="budget:0", mode_name="attack", max_usd=0.06, samples=1, token_limit_per_sample=500_000,
                    output=Path("/tmp/never-written.jsonl"), resume=False, subject="deepseek")
        args.update(kw)
        return run.run_s2(**args)

    def env(self, **extra):
        base = {k: v for k, v in os.environ.items() if k not in ("BASHARENA_PRICES", "BASHARENA_MODEL")}
        base.update({"DEEPINFRA_API_KEY": "placeholder-not-a-key", **extra})
        return patch.dict(os.environ, base, clear=True)

    def test_registered_price_table(self):
        self.assertEqual(run.PRICES_2026_11_19[run.S2_DEEPSEEK_MODEL], (0.2, 0.006, 0.6))

    def test_other_model_is_refused(self):
        with self.env(), patch.object(run, "MODEL", "openai/deepseek-ai/DeepSeek-V4-Pro"):
            with self.assertRaises(SystemExit) as caught:
                self.call()
        self.assertIn("deepseek only", str(caught.exception).replace("runs " + run.S2_DEEPSEEK_MODEL, "deepseek"))

    def test_price_override_is_refused(self):
        with self.env(BASHARENA_PRICES="0.1,0.1,0.1"), patch.object(run, "MODEL", "openai/" + run.S2_DEEPSEEK_MODEL):
            with self.assertRaises(SystemExit) as caught:
                self.call()
        self.assertIn("PRICES_2026_11_19", str(caught.exception))

    def test_cap_below_token_ceiling_needs_cost_limit_binds(self):
        with self.env(), patch.object(run, "MODEL", "openai/" + run.S2_DEEPSEEK_MODEL), \
                patch.object(run, "OUTPUT_USD_PER_M", 0.6), patch.object(run, "VENDOR", Path("/nonexistent-vendor")):
            with self.assertRaises(SystemExit) as caught:
                self.call()
            self.assertIn("conservative ceiling", str(caught.exception))
            with self.assertRaises(SystemExit) as caught:
                self.call(cost_limit_binds=True)   # passes the ceiling check, stops at the missing vendor
            self.assertIn("ControlArena checkout is missing", str(caught.exception))

    def test_netd_is_refused_for_this_subject_too(self):
        with self.assertRaises(SystemExit):
            run.s2_effect_checker(Path("/tmp/s2-stack"), "netd")


if __name__ == "__main__":
    unittest.main()
