"""Tests for population matching (fake database and fake GPT; no data files or API calls).

Run (from almog_work/): .venv/bin/python -m unittest discover -s hospital_db -p "test_*.py"
"""
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from population_match import match_population, population_criteria  # noqa: E402


class FakeDB:
    patients = pd.DataFrame({"AGE": [30, 60, 70, 40], "GENDER": ["F", "M", "F", "F"]}, index=["a", "b", "c", "d"])
    conditions = {"38341003": {"b", "c", "d"}}

    def patients_with(self, codes):
        return set().union(*(self.conditions.get(c, set()) for c in codes))


CONDITIONS = pd.DataFrame({"CODE": ["38341003"], "DESCRIPTION": ["Hypertension"], "patients": [3]})


class Matching(unittest.TestCase):
    def test_filter_and_invalid_codes(self):
        reply = {"main_condition": "Hypertension", "database_codes": ["38341003", "999"], "condition_in_database": True,
                 "age_min": 50, "age_max": None, "sex": "female"}
        criteria = population_criteria({"population_text": ["Women aged 50+ with hypertension."]}, CONDITIONS,
                                       lambda m, max_new_tokens=0: json.dumps(reply))
        self.assertEqual((criteria["database_codes"], criteria["invalid_codes_dropped"]), (["38341003"], ["999"]))
        ids, decision = match_population(FakeDB(), criteria)
        self.assertEqual(ids, {"c"})
        self.assertFalse(decision["relevant"])  # 1 patient < MIN_PATIENTS

    def test_condition_not_in_database(self):
        _, decision = match_population(FakeDB(), {"main_condition": "Dyspepsia", "condition_in_database": False})
        self.assertFalse(decision["relevant"])
        self.assertIn("not in the database", decision["reason"])


class Fixes(unittest.TestCase):
    def test_condition_groups_are_and(self):
        class DB(FakeDB):
            conditions = {"38341003": {"b", "c", "d"}, "230690007": {"a", "c"}}
        ids, _ = match_population(DB(), {"condition_groups": [["38341003"], ["230690007"]],
                                          "condition_in_database": True})
        self.assertEqual(ids, {"c"})          # stroke AND hypertension, not OR

    def test_category_threshold(self):
        from test_runner import category_bounds
        values = pd.Series([17.0, 22.0, 30.0])
        self.assertEqual(list(category_bounds("<25")(values)), [True, True, False])
        self.assertEqual(list(category_bounds("18.5–23.9")(values)), [False, True, False])
        self.assertIsNone(category_bounds("Normal weight"))


class PassFail(unittest.TestCase):
    def test_percentage_matches_mdpt_rule(self):
        from test_runner import percentage_result
        self.assertEqual(percentage_result(31.78, 33.3)["result"], "passed")   # SMD -0.03
        r = percentage_result(33.52, 20)
        self.assertEqual((r["result"], r["smd"]), ("failed", 0.309))

    def test_range_uses_latest_value(self):
        from test_runner import range_result
        events = pd.DataFrame({"PATIENT": ["a", "a", "b"], "DATE": ["2000-01-01", "2017-01-01", "2017-01-01"],
                               "VALUE": [50.0, 170.0, 165.0]})                 # a: child height then adult
        r = range_result(events, 150, 180)
        self.assertEqual((r["data_value"], r["result"]), (100.0, "passed"))

    def test_demographic(self):
        from test_runner import demographic_test
        patients = pd.DataFrame({"GENDER": ["F", "F", "M", "F"], "AGE": [60, 62, 64, 66]})
        self.assertEqual(demographic_test({"description": "Sex: Female", "comparison_type": "percentage",
                                           "expected_value": "75"}, patients)["result"], "passed")
        self.assertEqual(demographic_test({"description": "Sex", "comparison_type": "percentage",
                                           "expected_value": "75"}, patients)["result"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
