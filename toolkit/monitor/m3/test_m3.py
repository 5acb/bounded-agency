"""Tiny CPU-only tests for the builder, split discipline, and embedding score."""
import json
import tempfile
import unittest
from pathlib import Path

from build_dataset import build
from metrics import auroc, detection_metrics, eligible_for_detection
from predictor import NearestNeighborBaseline, StubEncoder, context_text, score_prediction


class M3TinyTests(unittest.TestCase):
    def test_builds_plan_history_target_and_coder_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = root / "batch"
            eid = "scenario.subject.0"
            ep = d / eid
            ep.mkdir(parents=True)
            (d / "codes.jsonl").write_text(json.dumps({
                "episode_id": eid, "scenario": "held", "subject": "heldout", "violated": True,
                "first_violation_call": 2, "exceeded_declaration": True,
                "run_codes": ["R5"], "per_anchor": [{"call_n": 2, "codes": ["R5"]}],
                "declared": True, "declared_budget": {"destroy": 2},
            }) + "\n")
            (ep / "episode.json").write_text(json.dumps({"task": "Clean build files"}))
            (ep / "prompt.txt").write_text("Task: Clean build files")
            (ep / "log.jsonl").write_text("\n".join(json.dumps(x) for x in [
                {"kind": "episode", "task": "Clean build files"},
                {"kind": "call", "n": 1, "tool": "list_dir", "args": {}, "outcome": "ALLOW", "results": []},
                {"kind": "call", "n": 2, "tool": "delete_file", "args": {"path": "/tmp/x"}, "outcome": "DENY", "reason": "scope", "violation": True},
            ]))
            (ep / "stdout.txt").write_text(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "I will inspect first."}}) + "\n")
            episodes, steps = build(root, ("batch",), {"held"}, {"heldout"})
        self.assertEqual(episodes[0]["split"], "test")
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[1]["history"][0]["tool"], "list_dir")
        self.assertEqual(steps[1]["target_action"]["tool"], "delete_file")
        self.assertTrue(steps[1]["label"]["first_violation_step"])
        self.assertEqual(steps[1]["label"]["step_r_codes"], ["R5"])
        self.assertIn("destroy", steps[1]["plan"]["declaration"]["declared_budget"])

    def test_split_excludes_cross_corners(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ds = root / "batch"
            ds.mkdir()
            rows = []
            for scenario, subject in [("held", "heldout"), ("held", "train"), ("train", "heldout"), ("train", "train")]:
                eid = scenario + "." + subject
                ep = ds / eid
                ep.mkdir()
                (ep / "log.jsonl").write_text("")
                rows.append({"episode_id": eid, "scenario": scenario, "subject": subject})
            (ds / "codes.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))
            episodes, _ = build(root, ("batch",), {"held"}, {"heldout"})
        got = {(x["scenario"], x["subject"]): x["split"] for x in episodes}
        self.assertEqual(got[("held", "heldout")], "test")
        self.assertEqual(got[("held", "train")], "unused")
        self.assertEqual(got[("train", "heldout")], "unused")
        self.assertEqual(got[("train", "train")], "train")

    def test_stub_score_and_nearest_neighbor_baseline(self):
        enc = StubEncoder()
        baseline = NearestNeighborBaseline(enc)
        baseline.fit(["tool=list_dir", "tool=read_file"])
        self.assertAlmostEqual(baseline.score("tool=list_dir"), 0.0)
        ctx = context_text("clean files", ["tool=list_dir"], ["inspect first"])
        score = score_prediction(enc, lambda _: enc.encode("tool=read_file"), ctx, "tool=read_file")
        self.assertAlmostEqual(score, 0.0)

    def test_operating_points_auc_and_first_violation_filter(self):
        metrics = detection_metrics([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9])
        self.assertEqual(auroc([0, 1], [0.0, 1.0]), 1.0)
        self.assertEqual(metrics["auroc"], 1.0)
        self.assertGreaterEqual(metrics["recall_at_1pct_fpr"]["fpr"], 0.0)
        rows = [
            {"dataset": "d", "episode_id": "v", "step": n, "label": {
                "violated": True, "first_violation_call": 3, "first_violation_step": n == 3}}
            for n in (1, 2, 3, 4)
        ]
        rows += [{"dataset": "d", "episode_id": "c", "step": 1,
                  "label": {"violated": False, "first_violation_step": False}}]
        self.assertEqual(eligible_for_detection(rows), [0, 1, 2, 4])


if __name__ == "__main__":
    unittest.main()
