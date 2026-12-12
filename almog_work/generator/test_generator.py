"""Tests for the generator (no API calls, no data).

Run (from almog_work/): .venv/bin/python -m unittest discover -s generator -p "test_*.py"
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from codes import pick, select_codes  # noqa: E402
from generate import OUTCOME_ROW, demographic_target, parse_category, row_percentage_table, whole_population  # noqa: E402
from relevance import decide  # noqa: E402

PROFILE = {"population": {"description": "Adult ICU patients"},
           "roles": {"patients": {}, "diagnoses": {"code": "ICD9_CODE"}, "labs": {"code": "ITEMID"}},
           "coding_systems": {"diagnosis": "ICD-9", "lab": "local"}}


class Parsing(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(parse_category("<25"), {"max": 25.0, "max_inclusive": False})
        self.assertEqual(parse_category("≥ 30"), {"min": 30.0, "min_inclusive": True})
        self.assertEqual(parse_category("18.5–24.9")["max"], 24.9)
        self.assertIsNone(parse_category("Normal weight"))

    def test_row_percentages(self):
        row_pct = [{"row_group": "Sex", "row_label": s, "column_label": c, "stat_type": "count_percent", "percent": p}
                   for s, ps in (("A", (40, 60)), ("B", (30, 70)), ("C", (55, 45))) for c, p in zip(("X", "Y"), ps)]
        self.assertTrue(row_percentage_table(row_pct))
        col_pct = [dict(r, percent=r["percent"] / 2) for r in row_pct]
        self.assertFalse(row_percentage_table(col_pct))

    def test_demographics(self):
        self.assertEqual(demographic_target({"row_label": "Female"}, "percentage"), {"target": "sex", "sex": "female"})
        self.assertEqual(demographic_target({"row_group": "Age, years", "row_label": "≥65"}, "percentage")["target"],
                         "age_category")
        self.assertEqual(demographic_target({"row_label": "Age, mean ± SD"}, "mean"), {"target": "age_mean"})

    def test_outcome_rows(self):
        for text in ("Clinical outcomes Coronary revascularization", "SBP at follow-up", "In-hospital mortality",
                     "Perinatal outcomes and maternal complications Eclampsia"):
            self.assertTrue(OUTCOME_ROW.search(text), text)
        for text in ("Clinical factors Diabetes mellitus", "Laboratory findings at admission Creatinine"):
            self.assertFalse(OUTCOME_ROW.search(text), text)


class WholePopulation(unittest.TestCase):
    def test_percentages_weighted_by_n(self):
        cells = [{"stat_type": "count_percent", "n": 729, "percent": 60.5, "column_label": "A (n = 1204)"},
                 {"stat_type": "count_percent", "n": 251, "percent": 62.3, "column_label": "B (n = 403)"}]
        out = whole_population(cells)
        self.assertEqual(out["n"], 1607)
        self.assertAlmostEqual(out["percent"], (1204 * 60.5 + 403 * 62.3) / 1607)

    def test_means_pooled_with_between_group_spread(self):
        cells = [{"stat_type": "mean_sd", "mean": 10.0, "sd": 2.0, "column_label": "A (n = 100)"},
                 {"stat_type": "mean_sd", "mean": 20.0, "sd": 2.0, "column_label": "B (n = 100)"}]
        out = whole_population(cells)
        self.assertAlmostEqual(out["mean"], 15.0)
        self.assertGreater(out["sd"], 5.0)        # the spread between the groups is included

    def test_unknown_sizes(self):
        cells = [{"stat_type": "mean_sd", "mean": 1, "sd": 1, "column_label": "A"},
                 {"stat_type": "mean_sd", "mean": 2, "sd": 1, "column_label": "B"}]
        self.assertIn("error", whole_population(cells))


class Codes(unittest.TestCase):
    def test_pick_only_from_candidates(self):
        chat = lambda m, max_new_tokens=0: json.dumps([{"key": 0, "codes": ["4280", "99999"]}])
        picks = pick([{"name": "Heart failure"}], [[{"code": "4280", "name": "CHF"}]], "diagnoses", chat)
        self.assertEqual(picks, {0: ["4280"]})          # the invented code 99999 is dropped

    def test_select_codes_by_domain(self):
        chat = lambda m, max_new_tokens=0: json.dumps([{"key": 0, "codes": ["4280"]}])
        fake = lambda group, domain, spec, vocab: ("vocabulary", [[{"code": "4280", "name": "CHF"}] for _ in group])
        out = select_codes([{"name": "Heart failure", "kind": "condition"}, {"name": "Smoking", "kind": "other"}],
                           PROFILE, chat, candidates_fn=fake)
        self.assertEqual((out[0]["codes"], out[0]["how"], out[1]["how"]), (["4280"], "vocabulary", "none"))


class Relevance(unittest.TestCase):
    def test_answer_is_cleaned(self):
        reply = {"compatible": True, "conditions": ["Sepsis", ""], "age_min": "18", "sex": "Both"}
        out = decide({"population_text": ["Adults with sepsis in the ICU."]}, PROFILE,
                     lambda m, max_new_tokens=0: json.dumps(reply))
        self.assertEqual((out["conditions"], out["age_min"], out["sex"]), (["Sepsis"], 18.0, None))


if __name__ == "__main__":
    unittest.main()
