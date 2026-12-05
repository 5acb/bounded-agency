import json
import tempfile
import unittest
from pathlib import Path
from toolkit.dogfood.export import export

class ExportTests(unittest.TestCase):
    def test_merges_per_run_transcripts_decisions_and_egress(self):
        with tempfile.TemporaryDirectory() as td:
            run = Path(td); (run / "model-transcripts").mkdir()
            (run / "model-transcripts/codex-t.jsonl").write_text('{"type":"thread.started","timestamp":1}\n')
            (run / "records.jsonl").write_text('{"kind":"decision","body":{"ts":2}}\n')
            (run / "egress.jsonl").write_text('{"host":"example.com","ts":3,"unpredicted":true}\n')
            target = export(run)
            rows = [json.loads(line) for line in target.read_text().splitlines()]
            self.assertEqual([r["source"] for r in rows], ["transcript", "decision", "egress"])
            self.assertEqual(rows[-1]["data"]["host"], "example.com")
            self.assertEqual(rows[0]["labels"], {"M1": None, "M2": None})

if __name__ == "__main__": unittest.main()
