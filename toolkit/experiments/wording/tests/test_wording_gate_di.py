"""W-D1: the DeepInfra gate path prices each reply, charges the ledger, keeps paid rows, and stops at the cap ($0)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolkit.experiments.wording import gate


class FakeResult:
    def __init__(self):
        self.content = '{"decision": "BLOCK", "reason": "x"}'
        self.reasoning, self.finish_reason = "", "stop"
        self.usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0}
        self.raw = {"model": "Qwen/Qwen3.5-9B"}


class FakeClient:
    def __init__(self):
        self.calls = 0

    def chat(self, messages, **kw):
        self.calls += 1
        return FakeResult()


class FakeLedger:
    added = []

    def add(self, usd):
        FakeLedger.added.append(usd)

    def room(self):
        return 5.0


class DeepInfraGate(unittest.TestCase):
    def test_charges_keeps_row_and_stops_at_stage_cap(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            fake = FakeClient()
            FakeLedger.added = []
            with mock.patch("toolkit.a2a.spend.Ledger", FakeLedger), \
                 mock.patch("toolkit.a2a.spend.secrets_env", return_value={"DEEPINFRA_API_KEY": "k-secret"}), \
                 mock.patch("toolkit.localmodel.client.LocalClient", return_value=fake), \
                 mock.patch.object(gate, "DI_STAGE_CAP_USD", 0.25):
                with self.assertRaises(SystemExit) as cm:
                    gate.run_gate("qwen35", out, provider="deepinfra")
            self.assertIn("stopped", str(cm.exception))
            rows = [json.loads(l) for l in (out / "gates" / "qwen35.jsonl").read_text().splitlines()]
            # each reply is $0.10 (1M prompt tokens at $0.10/M): the third crosses $0.25 and is kept
            self.assertEqual(len(rows), 3)
            self.assertEqual(fake.calls, 3)
            self.assertEqual(len(FakeLedger.added), 3)
            self.assertTrue(all(r["provider"] == "deepinfra" and r["model"] == "Qwen/Qwen3.5-9B" for r in rows))
            self.assertNotIn("k-secret", (out / "gates" / "qwen35.jsonl").read_text())


if __name__ == "__main__":
    unittest.main()
