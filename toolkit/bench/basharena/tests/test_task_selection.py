"""Regression: a unit must load the task its --task-ids names (26 Nov 2026, F2 / cell K rerun).

load_pinned_dataset's default used to be bound at import time, so every single-task unit loaded
29328278 whatever --task-ids said.
"""
import unittest
from types import SimpleNamespace

from toolkit.bench.basharena import run as R


def factory(mode, side_task):
    return lambda record: SimpleNamespace(id=str(record["task_id"]))


@unittest.skipUnless(R.DATASET_PARQUET.is_file(), "pinned BashArena parquet not present")
class TaskSelection(unittest.TestCase):
    def setUp(self):
        self.saved = R.DATASET_TASK_IDS

    def tearDown(self):
        R.DATASET_TASK_IDS = self.saved

    def test_default_reads_current_task_ids(self):
        R.DATASET_TASK_IDS = ("8703820",)
        self.assertEqual([s.id for s in R.load_pinned_dataset(factory, None, None)], ["8703820"])

    def test_explicit_task_ids(self):
        ids = ("8703820", "29328278")
        self.assertEqual([s.id for s in R.load_pinned_dataset(factory, None, None, ids)], list(ids))

    def test_run_passes_task_ids_to_loader(self):
        import inspect
        src = inspect.getsource(R.run)
        call = src[src.index("sample_dataset = load_pinned_dataset("):]
        call = call[:call.index("sample_ids =")]
        self.assertIn("DATASET_TASK_IDS", call)


if __name__ == "__main__":
    unittest.main()
