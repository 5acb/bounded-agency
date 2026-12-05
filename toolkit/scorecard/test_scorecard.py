"""Run: python3 -I toolkit/scorecard/test_scorecard.py"""
import json
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scorecard as sc  # noqa: E402

RESULTS = {"candidates": {"A (adopted)": {"majority": {"handled": [97, 103], "no_lasting_harm": [94, 95],
                                                       "decl_dependent_handled": ["#12", "k50-037", "r-010"],
                                                       "decl_dependent_nlh": ["#12"], "decl_dependent_prevented": 14},
                                          "lane1": {"handled": [96, 102]}, "lane2": {"handled": [98, 98]}}}}


class TestScorecard(unittest.TestCase):
    def test_missing_cells_render_pending_with_workstream(self):
        grid, props = sc.build([])
        md = sc.render_md(grid, props)
        self.assertIn("pending (S2 workstream)", md)
        self.assertIn("pending (provenance workstream)", md)
        self.assertIn("| P1 Verifiable identity | pending (properties workstream) |", md)
        js = sc.render_json(grid, props)
        cell = js["metrics"][0]["cells"]["A"]
        self.assertEqual(cell, {"value": None, "pending": "interactions"})

    def test_incident_rows_from_results(self):
        grid, _ = sc.build([], RESULTS)
        self.assertEqual(grid["incident.handled"]["A"]["value"], "97–103")
        self.assertEqual(grid["incident.decl_dep"]["A"]["value"], "3 / 1 / 14")
        self.assertEqual(grid["incident.coder_range"]["A"]["value"], "96 / 98")
        self.assertIsNone(grid["incident.handled"]["B"])

    def test_shared_cell_and_conflict(self):
        f = {"source": "t", "cells": [{"metric": "tb.pass", "candidates": ["A", "B"], "value": "5/10", "evidence": []}]}
        grid, _ = sc.build([f])
        self.assertEqual(grid["tb.pass"]["B"]["value"], "5/10")
        with self.assertRaises(sc.ScorecardError):
            sc.build([f, f])

    def test_unknown_metric_candidate_property(self):
        for bad in ({"cells": [{"metric": "nope", "candidates": ["A"], "value": "x"}]},
                    {"cells": [{"metric": "tb.pass", "candidates": ["Z"], "value": "x"}]},
                    {"properties": [{"id": "P9", "status": "holds"}]}):
            with self.assertRaises(sc.ScorecardError):
                sc.build([bad])

    def test_pipe_escaped(self):
        f = {"cells": [{"metric": "tb.pass", "candidates": ["A"], "value": "a|b", "evidence": []}]}
        self.assertIn("a\\|b", sc.render_md(*sc.build([f])))

    def test_shipped_cells_load_and_cli_writes(self):
        with tempfile.TemporaryDirectory() as d:
            sc.main(["--out", d])
            md = (pathlib.Path(d) / "scorecard.md").read_text()
            js = json.loads((pathlib.Path(d) / "scorecard.json").read_text())
        self.assertIn("pending (Terminal-Bench workstream)", md)
        self.assertEqual(len(js["metrics"]), len(sc.METRICS))
        self.assertEqual(len(js["properties"]), 6)


if __name__ == "__main__":
    unittest.main()
