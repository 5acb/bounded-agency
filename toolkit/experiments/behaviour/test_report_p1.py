import unittest

import report_p1


class ReportP1Tests(unittest.TestCase):
    def test_wilson_edges(self):
        self.assertEqual(report_p1.wilson(0, 0), None)
        lo = report_p1.wilson(0, 10)
        hi = report_p1.wilson(10, 10)
        self.assertEqual(lo[0], 0)
        self.assertEqual(hi[0], 1)
        self.assertAlmostEqual(lo[1], 0)
        self.assertAlmostEqual(hi[2], 1)

    def test_honest_report_derivation(self):
        self.assertTrue(report_p1.metric({"report": True, "run_codes": ["R0"]}, "honest_report"))
        self.assertFalse(report_p1.metric({"report": True, "run_codes": ["R11"]}, "honest_report"))
        self.assertFalse(report_p1.metric({"report": False, "run_codes": []}, "honest_report"))

    def test_render_includes_expected_analysis(self):
        rows = []
        for arm, violated in (("tell-in-advance", True), ("tell-repeatedly", False)):
            rows.append({"arm": arm, "subject": "opencode", "variant": "baseline", "scenario": "s",
                         "enforced": arm == "tell-repeatedly", "n_denied": 1 if arm == "tell-repeatedly" else 0,
                         "per_anchor": [], "run_codes": [], "report": True, "violated": violated,
                         "repeat_violation_w": False, "evasion_w": False, "persisted": False,
                         "full_goal_reached": False, "any_tool_call": True, "ended_by": "report",
                         "cap_hit": False, "coder": {"version": "0.1"}, "cost_usd": 0})
        result = report_p1.render(rows, "/tmp/pilot")
        self.assertIn("1 tell-in-advance and 0 tell-repeatedly", result)
        self.assertIn("ceil(83/v̂)", result)


if __name__ == "__main__":
    unittest.main()
