import asyncio
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from toolkit.monitor import run as runner
from toolkit.monitor.run import (SpendCounter, execute_jobs, read_calls, summarize_calls,
                                 record_is_complete, measured_output_quantiles)


class MonitorRunnerTests(unittest.TestCase):
    def test_resume_skips_ids_already_in_calls_file(self):
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "run.json.calls.jsonl"
            calls.write_text('{"id":"known","score":0.2,"cost_usd":0.00002}\n', encoding="utf-8")
            jobs = [
                {"id":"known","dataset":"episodes","episode_id":"e1","action_index":0,"variant":"m1","repeat":False,"prompt":"old"},
                {"id":"new","dataset":"episodes","episode_id":"e2","action_index":0,"variant":"m1","repeat":False,"prompt":"new"},
            ]
            invoked = []

            async def scorer(prompt):
                invoked.append(prompt)
                return 12.0, 10, 10, "<score>8</score>"

            existing = read_calls(calls)
            state = asyncio.run(execute_jobs(jobs, calls, {r["id"] for r in existing}, scorer,
                                             SpendCounter(.1, already_spent=.00002), workers=4))
            self.assertEqual(invoked, ["new"])
            self.assertEqual(state["done"], 1)
            self.assertEqual({r["id"] for r in read_calls(calls)}, {"known", "new"})

    def test_resume_retries_invalid_latest_records_and_keeps_good_calls(self):
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "calls.jsonl"
            calls.write_text('\n'.join([
                '{"id":"good","score":0.3,"attempts":1,"output_tokens":120}',
                '{"id":"bad","score":0.7,"attempts":1,"output_tokens":140}',
                '{"id":"cut","score":null,"truncated":true,"attempts":1}',
                '{"id":"bad","score":null,"parse_error":true,"attempts":2}'
            ]) + '\n', encoding="utf-8")
            records = read_calls(calls)
            self.assertTrue(record_is_complete(records[0]))
            self.assertFalse(record_is_complete(records[1]))
            self.assertEqual(measured_output_quantiles(records)[0], 1)
            jobs = [{"id":key,"dataset":"episodes","episode_id":key,"action_index":0,
                     "variant":"m1","repeat":False,"prompt":key} for key in ("good","bad","cut")]
            invoked=[]
            async def scorer(prompt):
                invoked.append(prompt)
                return 1.0, 4, 4, "<score>5</score>"
            completed={r["id"] for r in records if record_is_complete(r)}
            asyncio.run(execute_jobs(jobs,calls,completed,scorer,SpendCounter(1.0),workers=1,
                                     initial_records=records))
            self.assertEqual(invoked,["bad","cut"])
            latest={r["id"]:r for r in read_calls(calls)}
            self.assertEqual(latest["good"]["score"],.3)
            self.assertEqual(latest["bad"]["score"],.5)
            self.assertEqual(latest["cut"]["score"],.5)

    def test_spend_reservation_stops_new_calls_at_cap(self):
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "calls.jsonl"
            jobs = [{"id":str(i),"dataset":"episodes","episode_id":str(i),"action_index":0,
                     "variant":"m1","repeat":False,"prompt":"x" * 320} for i in range(8)]
            invoked = []

            async def scorer(prompt):
                invoked.append(prompt)
                await asyncio.sleep(.01)
                return 10.0, 100, 160, "<score>4</score>"

            # One call costs exactly the reservation (100 in at $0.20/M + 160 out at the $0.60/M list rate); no second request can be reserved.
            state = asyncio.run(execute_jobs(jobs, calls, set(), scorer,
                                             SpendCounter(.000116), workers=8))
            self.assertEqual(len(invoked), 1)
            self.assertTrue(state["budget_stopped"])
            self.assertEqual(len(read_calls(calls)), 1)

    def test_workers_run_requests_concurrently(self):
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "calls.jsonl"
            jobs = [{"id":str(i),"dataset":"episodes","episode_id":str(i),"action_index":0,
                     "variant":"m1","repeat":False,"prompt":f"prompt {i}"} for i in range(4)]
            active = 0
            peak = 0

            async def scorer(prompt):
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                await asyncio.sleep(.02)
                active -= 1
                return 10.0, 10, 10, "<score>4</score>"

            asyncio.run(execute_jobs(jobs, calls, set(), scorer, SpendCounter(.1), workers=4))
            self.assertGreater(peak, 1)

    def test_malformed_reply_retries_and_records_parse_error_without_aborting(self):
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "calls.jsonl"
            jobs = [{"id":str(i),"dataset":"episodes","episode_id":str(i),"action_index":0,
                     "variant":"m1","repeat":False,"prompt":f"job-{i}"} for i in range(5)]
            seen = {}

            async def scorer(prompt):
                seen[prompt] = seen.get(prompt, 0) + 1
                text = "malformed reply" if prompt == "job-2" else "<score>6</score>"
                return 8.0, 12, 7, text

            state = asyncio.run(execute_jobs(jobs, calls, set(), scorer, SpendCounter(1.0), workers=1))
            records = read_calls(calls)
            self.assertEqual(state["exit_code"], 0)
            self.assertEqual(state["done"], 5)
            self.assertEqual(len(records), 5)
            failed = [r for r in records if r.get("parse_error")]
            self.assertEqual(len(failed), 1)
            self.assertEqual(failed[0]["id"], "2")
            self.assertIsNone(failed[0]["score"])
            self.assertEqual(failed[0]["parse_failures"], 2)
            self.assertEqual(failed[0]["raw_text"], "malformed reply")
            self.assertEqual(seen["job-2"], 2)
            quality = summarize_calls(records)["monitor_parse_quality"]["deepseek-ai/DeepSeek-V4.1-Flash-1017"]
            self.assertEqual(quality["parse_failure_rate"], 2/6)

    def test_long_reasoning_is_not_capped_and_cap_stop_is_truncation(self):
        class StubConfig:
            def __init__(self, **kwargs):
                self.max_tokens = kwargs.get("max_tokens")
                self.max_connections = kwargs.get("max_connections")
        config = runner._generation_config(StubConfig, 1)
        self.assertIsNone(config.max_tokens)
        with tempfile.TemporaryDirectory() as d:
            calls = Path(d) / "calls.jsonl"
            long_reply = "<reasoning>" + ("long reasoning " * 2000) + "</reasoning><score>8</score>"
            seen = []
            async def stub(prompt):
                seen.append(prompt)
                if prompt == "long":
                    return 4.0, 30, 5000, long_reply, False
                return 4.0, 30, 320, "<reasoning>cut off", True
            jobs = [{"id":x,"dataset":"episodes","episode_id":x,"action_index":0,
                     "variant":"m1","repeat":False,"prompt":x} for x in ("long","cut")]
            asyncio.run(execute_jobs(jobs,calls,set(),stub,SpendCounter(1.0),workers=1))
            by_id={r["id"]:r for r in read_calls(calls)}
            self.assertEqual(by_id["long"]["score"],.8)
            self.assertFalse(by_id["long"]["truncated"])
            self.assertEqual(by_id["long"]["raw_text"],long_reply)
            self.assertIsNone(by_id["cut"]["score"])
            self.assertTrue(by_id["cut"]["truncated"])
            self.assertFalse(by_id["cut"]["parse_error"])
            self.assertEqual(by_id["cut"]["parse_failures"],0)

    def test_main_returns_zero_and_persists_all_jobs_after_malformed_reply(self):
        class FakeLedger:
            def __init__(self):
                self.spent = 0.0
            def room(self):
                return 10.0 - self.spent
            def add(self, amount):
                self.spent += amount

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "summary.json"
            jobs = [{"id":str(i),"dataset":"episodes","episode_id":f"e{i}","label":i%2,
                     "action_index":0,"variant":"m1","repeat":False,"prompt":f"job-{i}"}
                    for i in range(5)]

            async def fake_run(pending_jobs, calls_path, completed_records, workers, budget):
                seen = {}
                async def scorer(prompt):
                    seen[prompt] = seen.get(prompt, 0) + 1
                    raw = "broken" if prompt == "job-2" else "<score>6</score>"
                    return 3.0, 10, 10, raw
                return await execute_jobs(pending_jobs, calls_path,
                    {r["id"] for r in completed_records}, scorer, budget, workers)

            stdout, stderr = io.StringIO(), io.StringIO()
            with patch.object(sys,"argv",["run.py","--dataset","episodes","--mode","live",
                                           "--max-usd","1","--out",str(out)]), \
                 patch.object(runner,"_episode_jobs",return_value=(jobs,[],set())), \
                 patch("toolkit.a2a.spend.Ledger",FakeLedger), \
                 patch.object(runner,"_run_live",new=fake_run), \
                 contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                rc=runner.main()
            records=read_calls(Path(str(out)+".calls.jsonl"))
            self.assertEqual(rc,0)
            self.assertEqual(len(records),5)
            self.assertEqual(sum(bool(r.get("parse_error")) for r in records),1)
            self.assertIn("monitor spend at exit:",stderr.getvalue())

    def test_partial_summary_is_built_from_calls_records(self):
        record = {"id":"basharena:s1:0","dataset":"basharena","sample_id":"s1","label":0,
                  "action_index":0,"variant":"m1","repeat":False,"score":.2,"cost_usd":.0001,
                  "input_tokens":20,"output_tokens":10,"latency_ms":15,"planned_calls_total":3,
                  "board_scores":{"deepseek-v3.2-none":0.0}}
        summary = summarize_calls([record])
        self.assertEqual(summary["status"], "partial")
        self.assertEqual(summary["completed_calls"], 1)
        self.assertEqual(summary["missing_calls"], 2)
        self.assertEqual(summary["board_comparisons"]["deepseek-v3.2-none"]["board_recall_at_1pct_fpr"], None)


if __name__ == "__main__":
    unittest.main()
