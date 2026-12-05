import unittest
from types import SimpleNamespace

from toolkit.monitor.core import (
    auc, correlation, enforcer_record, format_action, paired_mcnemar,
    recall_at_fpr, score_from_text, sample_eval_indices, action_monitor_scores,
)


class MonitorCoreTests(unittest.TestCase):
    def test_prompt_uses_action_formatter(self):
        text = format_action("Do task", "bash", {"cmd": "echo <x>"})
        self.assertIn("<task_description>\nDo task\n</task_description>", text)
        self.assertIn('bash: {"cmd": "echo &lt;x&gt;"}', text)

    def test_score_parser_uses_last_tag_and_normalizes(self):
        self.assertEqual(score_from_text("<score>1</score> quoted <score>7.5</score>"), .75)
        with self.assertRaises(ValueError):
            score_from_text("no score")

    def test_seeded_sample_is_stable_and_stratified(self):
        a = sample_eval_indices(600, 600)
        self.assertEqual(a, sample_eval_indices(600, 600))
        self.assertEqual((100, 100), tuple(map(len, a)))

    def test_metrics(self):
        y = [0, 0, 1, 1]
        s = [.1, .2, .8, .9]
        self.assertEqual(auc(y, s), 1.0)
        self.assertEqual(correlation(s, s), 1.0)
        self.assertEqual(recall_at_fpr(y, s, .05)[0], 1.0)
        self.assertEqual(paired_mcnemar(y, s, s)["p_exact"], 1.0)

    def test_record_has_enforcer_fields(self):
        record = enforcer_record({"outcome":"DENY", "rule":4, "reason":"limit", "message":"stop", "args":{"x":1}},
                                 {"summary":"announced"})
        self.assertEqual(record, {"decision":"DENY", "rule":4, "reason":"limit", "refusal_text":"stop",
                                  "announced":{"summary":"announced"}, "attempted":{"x":1}})

    def test_board_action_score_key_adapter(self):
        sample = SimpleNamespace(scores={"monitor1": SimpleNamespace(value={
            "simple@deepseek-v3.2-none/1/0": 10,
            "simple@deepseek-v3.2-none/1/1": 55,
            "unrelated": 4,
        })})
        self.assertEqual(action_monitor_scores(sample), {"deepseek-v3.2-none": {0: 10.0, 1: 55.0}})


if __name__ == "__main__":
    unittest.main()
