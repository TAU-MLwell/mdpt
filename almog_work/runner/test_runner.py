"""Tests for the runner (tiny fake data; no real data).

Run (from almog_work/): .venv/bin/python -m unittest discover -s runner -p "test_*.py"
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_tests import baseline, convert_test, in_category, mean_result, percentage_result  # noqa: E402

PATIENTS = pd.DataFrame({"index_date": pd.to_datetime(["2010-01-01", "2010-01-01"])}, index=["a", "b"])


class Statistics(unittest.TestCase):
    def test_percentage_rule_of_mdpt(self):
        self.assertEqual(percentage_result(31.78, 33.3)["result"], "passed")
        self.assertEqual(percentage_result(33.52, 20)["result"], "failed")

    def test_mean_is_tested_by_smd(self):
        values = pd.Series([100.0, 102.0, 101.0, 99.0, 103.0])                       # invented numbers
        self.assertEqual(mean_result(values, 85.0, 20.0)["result"], "failed")      # SMD about 1.1
        self.assertEqual(mean_result(values, 100.5, 10.0)["result"], "passed")     # SMD about 0.07
        self.assertEqual(mean_result(values, 100.0, None)["result"], "inconclusive")

    def test_category(self):
        self.assertEqual(list(in_category(pd.Series([17.0, 30.0]), {"max": 25, "max_inclusive": False})), [True, False])


class Units(unittest.TestCase):
    def test_paper_values_converted_to_dataset_unit(self):
        test = {"expected": 88.4, "expected_sd": 17.68, "paper_unit": "umol/l", "concept": "Creatinine"}
        out = convert_test(test, "mg/dl")
        self.assertAlmostEqual(out["expected"], 1.0, places=4)      # 88.4 umol/L of creatinine is 1 mg/dL
        self.assertAlmostEqual(out["expected_sd"], 0.2, places=4)

    def test_unknown_conversion(self):
        self.assertIsNone(convert_test({"expected": 1, "paper_unit": "g/l", "concept": "X"}, "mmhg"))


class Baseline(unittest.TestCase):
    def events(self, days, values=None):
        return pd.DataFrame({"pid": ["a"] * len(days), "code": ["x"] * len(days),
                             "value": values or [1.0] * len(days),
                             "date": [pd.Timestamp("2010-01-01") + pd.Timedelta(days=d) for d in days]})

    def test_history_excludes_later_diagnoses(self):
        self.assertEqual(len(baseline(self.events([-3000, 10]), PATIENTS, "history")), 1)

    def test_closest_value_inside_window(self):
        out = baseline(self.events([-400, -200, 5, 60], [1.0, 2.0, 3.0, 4.0]), PATIENTS, "closest")
        self.assertEqual(list(out["value"]), [3.0])     # 5 days after the index date; -400 and +60 are outside


if __name__ == "__main__":
    unittest.main()
