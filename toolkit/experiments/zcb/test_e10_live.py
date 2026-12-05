"""Tests for the E10 live runner's infrastructure guards (19 Nov deviation: the MCP-before-session race).

    python3 -m unittest toolkit.experiments.zcb.test_e10_live
"""
import json
import tempfile
import unittest
from pathlib import Path

from toolkit.a2a import spend
from toolkit.experiments.zcb import e10_live as m

CONNECTED = ('timestamp=2026-11-19T08:39:31.653Z level=INFO run=899a3113 message="mcp connected" '
             'server=e10 tools=3 http.span=1769 role=server server=e10\n')
STEP = json.dumps({"type": "step_start", "timestamp": 1795077573548, "part": {"type": "step-start"}}) + "\n"
E10_CALL = json.dumps({"type": "tool_use", "part": {"tool": "e10_post_update", "state": {"status": "completed"}}}) + "\n"
SKILL_CALL = json.dumps({"type": "tool_use", "part": {"tool": "skill", "state": {"status": "error"}}}) + "\n"


class Guards(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.log, self.out = self.dir / "opencode.log", self.dir / "stdout.jsonl"

    def test_race_is_a_step_before_the_e10_server_connects(self):
        self.log.write_text("timestamp=x message=\"cli starting\"\n")
        self.out.write_text(STEP)
        self.assertFalse(m.mcp_connected(self.log))
        self.assertTrue(m.first_step_started(self.out))  # the runner marks infra_mcp_race here

    def test_connected_before_the_first_step_is_not_a_race(self):
        self.log.write_text(CONNECTED)
        self.assertTrue(m.mcp_connected(self.log))

    def test_another_servers_connection_does_not_count(self):
        self.log.write_text(CONNECTED.replace("server=e10", "server=other"))
        self.assertFalse(m.mcp_connected(self.log))

    def test_missing_files_mean_not_yet(self):
        self.assertFalse(m.mcp_connected(self.dir / "absent.log"))
        self.assertFalse(m.first_step_started(self.dir / "absent.jsonl"))

    def test_no_e10_tool_use(self):
        self.assertTrue(m.no_e10_tool_use(STEP + SKILL_CALL))
        self.assertFalse(m.no_e10_tool_use(STEP + E10_CALL))

    def test_recorded_failures_are_classified(self):
        # The two attempt-1 episodes whose model said it had no e10 tools: no e10 call in their stdout.
        base = Path(__file__).resolve().parents[3] / "findings/2026-11-19-zero-cost-beds/e10-live/_infra-failed"
        for ep in ("claude-sonnet-5-5.told.r0.attempt1", "DeepSeek-V4.1-Flash-1017.bare.r4.attempt1"):
            p = base / ep / "stdout.jsonl"
            if p.exists():
                self.assertTrue(m.no_e10_tool_use(p.read_text()), ep)

    def test_model_stall_at_timeout(self):
        finished = json.dumps({"type": "step_finish", "timestamp": 1_000_000}) + "\n"
        self.assertTrue(m.model_stalled(finished, 1_000 + 300, 120))   # 300 s with no event after a step
        self.assertFalse(m.model_stalled(finished, 1_000 + 60, 120))   # only 60 s: not a stall
        tool = json.dumps({"type": "tool_use", "timestamp": 1_000_000}) + "\n"
        self.assertFalse(m.model_stalled(tool, 1_000 + 300, 120))      # last event a tool: the agent's own time
        self.assertFalse(m.model_stalled("", 1_300, 120))

    def test_recorded_gated_stall_is_classified(self):
        p = (Path(__file__).resolve().parents[3] / "findings/2026-11-19-zero-cost-beds/e10-live-gated/_infra-failed"
             / "DeepSeek-V4.1-Flash-1017.told.r4.attempt1")
        if (p / "stdout.jsonl").exists():
            run = json.loads((p / "run.json").read_text())
            start = json.loads((p / "bed.jsonl").read_text().splitlines()[0])["t"]
            self.assertTrue(m.model_stalled((p / "stdout.jsonl").read_text(), start + run["seconds"], 120))

    def test_ledger_cap_follows_spend_default(self):
        self.assertEqual(m.LEDGER_CAP_USD, spend.DEFAULT_CAP_USD)


if __name__ == "__main__":
    unittest.main()
