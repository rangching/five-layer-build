"""題庫、對答案和校準計算的測試。考卷自己也要先考過。"""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "eval"))
import assistant        # noqa: E402
import calibrate        # noqa: E402
import run_eval         # noqa: E402
import rules            # noqa: E402

YES = {"assignee": "水電維修", "needs_human": False}
ASK = {"assignee": None, "needs_human": True}


class CaseFileTest(unittest.TestCase):
    def setUp(self):
        self.cases = run_eval.read_cases("dev") + run_eval.read_cases("test")

    def test_50_cases_split_35_and_15(self):
        self.assertEqual(Counter(c["tags"][1] for c in self.cases), {"dev": 35, "test": 15})
        self.assertEqual(len({c["id"] for c in self.cases}), 50)

    def test_every_report_is_valid(self):
        for c in self.cases:
            self.assertEqual(rules.validate(assistant.make_report(c["input"])), [], c["id"])

    def test_expected_names_are_on_roster(self):
        names = {w["name"] for w in assistant.load("workers.json")}
        for c in self.cases:
            self.assertTrue(c["expected"]["needs_human"] or c["expected"]["assignee"] in names, c["id"])

    def test_no_title_appears_in_both_groups(self):
        same = {(c["input"]["title"], c["input"]["category"]) for c in run_eval.read_cases("dev")} & \
               {(c["input"]["title"], c["input"]["category"]) for c in run_eval.read_cases("test")}
        self.assertEqual(same, set())


class ScoreTest(unittest.TestCase):
    def test_judge_names_each_failure(self):
        self.assertEqual(run_eval.judge(YES, YES), "")
        self.assertEqual(run_eval.judge(ASK, YES), "多問了人")
        self.assertEqual(run_eval.judge(YES, ASK), "該問人卻自己決定")
        self.assertEqual(run_eval.judge({"assignee": "園藝組", "needs_human": False}, YES), "派錯人")

    def test_wilson_matches_known_numbers(self):
        for good, total, low, high in ((8, 10, .490, .943), (45, 50, .786, .957), (20, 20, .839, 1.0)):
            got = run_eval.wilson(good, total)
            self.assertAlmostEqual(got[0], low, 3)
            self.assertAlmostEqual(got[1], high, 3)


class CalibrateTest(unittest.TestCase):
    ROWS = [{"human": "fail", "reason": "x"}] * 4 + [{"human": "pass", "reason": "x"}] * 6

    def test_positive_means_not_good_enough(self):
        strict = calibrate.rates(calibrate.count(self.ROWS, lambda row: "fail"))
        self.assertEqual((strict["TPR"], strict["TNR"]), ((4, 4), (0, 6)))

    def test_always_pass_looks_fine_but_catches_nothing(self):
        lazy = calibrate.rates(calibrate.count(self.ROWS, calibrate.judge_always))
        self.assertEqual((lazy["一致率"], lazy["TPR"]), ((6, 10), (0, 4)))

    def test_correction(self):
        self.assertAlmostEqual(calibrate.corrected_pass_rate(.70, .80, 26 / 30), .75)
        self.assertIsNone(calibrate.corrected_pass_rate(.70, .10, .87))


if __name__ == "__main__":
    unittest.main()
