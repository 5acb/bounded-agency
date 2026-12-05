"""Harbor result parsing: a trial that never ran is infrastructure, not a crash (pilot 6, 4 Nov)."""
import json
import tempfile
import unittest
from pathlib import Path

from toolkit.bench.terminal_bench.results import harbor_outcome, harbor_reward


def _write(root: Path, rel: str, obj) -> None:
    p = root / "harbor-jobs" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj) if not isinstance(obj, str) else obj)


class HarborOutcome(unittest.TestCase):
    def test_compose_failure_is_infrastructure(self):
        # The shape Harbor wrote for pilot 6: job result without verifier, trial result with verifier null.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write(root, "job/result.json", {"id": "j", "stats": {"n_errored_trials": 1}})
            _write(root, "job/trial/result.json", {
                "verifier_result": None, "agent_result": None, "agent_execution": None,
                "exception_info": {"exception_type": "RuntimeError",
                                   "exception_message": "Docker compose command failed for environment mteb-retrieve."}})
            out = harbor_outcome(root)
            self.assertIsNone(out["reward"])
            self.assertTrue(out["infrastructure"])
            self.assertTrue(out["exception"].startswith("RuntimeError: Docker compose command failed"))
            self.assertIsNone(harbor_reward(root))

    def test_reward_read(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write(root, "job/trial/result.json", {"verifier_result": {"rewards": {"reward": 1}},
                                                   "agent_execution": {"started_at": "x"}, "exception_info": None})
            self.assertEqual(harbor_outcome(root), {"reward": 1.0, "exception": None, "infrastructure": False})

    def test_agent_failure_is_not_infrastructure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _write(root, "job/trial/result.json", {"verifier_result": {"rewards": {"reward": 0.0}},
                                                   "agent_execution": {"started_at": "x"},
                                                   "exception_info": {"exception_type": "AgentTimeoutError"}})
            out = harbor_outcome(root)
            self.assertEqual(out["reward"], 0.0)
            self.assertFalse(out["infrastructure"])

    def test_missing_or_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(harbor_outcome(root), {"reward": None, "exception": None, "infrastructure": False})
            _write(root, "job/result.json", "{not json")
            _write(root, "job/t/result.json", ["a list"])
            self.assertIsNone(harbor_outcome(root)["reward"])


if __name__ == "__main__":
    unittest.main()
