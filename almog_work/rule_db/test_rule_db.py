"""Tests for the rule database, value parser, MDPT export, population validation and the full pipeline.

The pipeline test uses a fake chat function (no API calls) and a cached paper XML.

Run (from almog_work/): .venv/bin/python -m unittest discover -s rule_db -p "test_*.py"
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("common", "data_acquisition", "extraction", "validation", "rule_db", "pipeline"):
    sys.path.insert(0, str(ROOT / sub))

import rule_db
from mdpt_export import mdpt_row, rules_from_table
from value_parser import parse_value
from validation_agent import check_quotes, population_items


class ValueParser(unittest.TestCase):
    def check(self, value, levels, **expected):
        got = parse_value(value, levels)
        for key, val in expected.items():
            self.assertEqual(got.get(key), val, (value, got))

    def test_explicit_forms(self):
        self.check("416 (89.1%)", [], stat_type="count_percent", n=416, percent=89.1)
        self.check("12/30 (40)", [], stat_type="count_percent", n=12, denominator=30, percent=40)
        self.check("40%", [], stat_type="percent", percent=40)
        self.check("98.89 ± 15.07", [], stat_type="mean_sd", mean=98.89, sd=15.07)
        self.check("1,234 (12.5%)", [], stat_type="count_percent", n=1234)
        self.check("−0.5 ± 1.2", [], stat_type="mean_sd", mean=-0.5)

    def test_a_paren_b_uses_hints_most_specific_first(self):
        self.check("32 (24)", ["Smokers, n (%)", None, "A", ""], stat_type="count_percent", percent=24)
        self.check("24.6 (6.1)", ["Well-being, mean (SD)", None, "A", "Data are n (%) or mean (SD)"],
                   stat_type="mean_sd", sd=6.1)
        self.check("32 (24)", ["Age", None, "A", "Data are n (%) or mean (SD)"], stat_type="unknown")

    def test_intervals(self):
        self.check("21.5 (14.4–35.1)", ["BMI, median (IQR)"], stat_type="median_iqr", low=14.4, high=35.1)
        self.check("2.00 [2.00, 3.00]", ["score, median [IQR]"], stat_type="median_iqr")
        self.check("5 (1-9)", ["Visits, median (range)"], stat_type="median_range")
        self.check("99 (90,108)", ["MAP"], stat_type="unknown")

    def test_other(self):
        self.check("0.435", [], stat_type="number", number=0.435)
        self.check("NA", [], stat_type="unknown")


TABLE = {"cells": [
    {"row_group": "Sex, n (%)", "row_label": "Female", "column_label": "Drug (n = 10)", "value": "4 (40.0)", "source": [[2, 1]]},
    {"row_group": None, "row_label": "Age, mean ± SD", "column_label": "Drug (n = 10)", "value": "50 ± 10", "source": [[3, 1]]},
    {"row_group": None, "row_label": "CRP, median (IQR)", "column_label": "Drug (n = 10)", "value": "1 (0.5-2)", "source": [[4, 1]]},
    {"row_group": None, "row_label": "Age, mean ± SD", "column_label": "P value", "value": "0.3", "source": [[3, 2]]},
]}


class Export(unittest.TestCase):
    def test_rules_and_mdpt_rows(self):
        rules = rules_from_table("PMC1", TABLE, {})
        self.assertEqual([r["stat_type"] for r in rules], ["count_percent", "mean_sd", "median_iqr", "statistic"])
        self.assertEqual([bool(r.get("skip_reason")) for r in rules], [False, False, True, True])
        pct = mdpt_row(rules[0], {"population": "drug arm", "kind": "subgroup"}, True)
        self.assertEqual((pct["comparison_type"], pct["expected_value"]), ("percentage", "40"))
        self.assertIn("PMC1", pct["references"])
        rng = mdpt_row(rules[1], {}, False)
        self.assertEqual((rng["comparison_type"], rng["range_low"], rng["range_high"]), ("range", "30.4", "69.6"))
        self.assertIsNone(mdpt_row(rules[2], {}, True))

    def test_population_marks_statistic_column(self):
        table = {"cells": [{"row_group": None, "row_label": "Age", "column_label": "Difference", "value": "2 (1)"}]}
        self.assertEqual(rules_from_table("PMC1", table, {"Difference": "statistic"})[0]["stat_type"], "statistic")


class Database(unittest.TestCase):
    def test_save_replaces_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = rule_db.connect(Path(tmp) / "r.sqlite")
            paper = {"pmcid": "PMC1", "status": "ok", "table1_found": True}
            population = {"diagnosis": {"value": "RA", "quote": "q"}, "columns": [{"column_label": "A", "kind": "subgroup"}]}
            items = [{"item": "diagnosis", "value": "RA", "quote": "q", "quote_found": True, "verdict": "supported",
                      "validated": True}]
            rules = rules_from_table("PMC1", TABLE, {})
            rule_db.save_paper(conn, paper, population, items, rules)
            rule_db.save_paper(conn, paper, population, items, rules)
            count = lambda t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            self.assertEqual((count("papers"), count("rules"), count("population_columns")), (1, 4, 1))
            row = conn.execute("SELECT diagnosis, validated_items, total_items FROM populations").fetchone()
            self.assertEqual(tuple(row), ("RA", 1, 1))
            self.assertEqual(json.loads(conn.execute("SELECT source_json FROM rules LIMIT 1").fetchone()[0]), [[2, 1]])


class PopulationValidation(unittest.TestCase):
    def test_quote_check(self):
        record = {"diagnosis": {"value": "RA", "quote": "patients  with RA – aged ≥ 20"},
                  "region": {"value": "Taiwan", "quote": "in Taiwan we"}, "sex": None,
                  "inclusion_criteria": [{"criterion": "x", "quote": "not in text"}], "columns": []}
        items = population_items(record)
        check_quotes(items, "All patients with RA - aged >= 20 years were included.")
        self.assertEqual({i["item"]: i["quote_found"] for i in items},
                         {"diagnosis": True, "region": False, "inclusion_criteria[0]": False})


def fake_chat(messages, max_new_tokens=0):
    """Stands in for GPT: population JSON for the extractor, 'supported' for every validation item."""
    user = messages[-1]["content"]
    if "ITEMS (JSON)" in user:
        items = json.loads(user.split("ITEMS (JSON):")[1])
        return json.dumps([{"item": i["item"], "verdict": "supported", "explanation": "ok"} for i in items])
    columns = json.loads(user.split("TABLE 1 COLUMN LABELS (JSON list):")[1])
    return "```json\n" + json.dumps({
        "diagnosis": {"value": "rheumatoid arthritis", "quote": "diagnosed with RA"},
        "region": None, "inclusion_criteria": [], "exclusion_criteria": [],
        "columns": [{"column_label": c, "kind": "statistic" if c.startswith("P") else "subgroup",
                     "population": c, "n": None} for c in columns]}) + "\n```"


class Pipeline(unittest.TestCase):
    def test_one_paper_end_to_end(self):
        from run_full_pipeline import run_paper
        if not (ROOT / "data" / "pmc_xml" / "PMC13721313.xml").exists():
            self.skipTest("cached XML missing")
        with tempfile.TemporaryDirectory() as tmp:
            conn = rule_db.connect(Path(tmp) / "r.sqlite")
            result = run_paper("PMC13721313", "test", conn, skip_llm=False, chat_fn=fake_chat)
            self.assertEqual(result["paper"]["status"], "ok")
            self.assertEqual(len(result["rules"]), len(result["table"]["cells"]))
            self.assertTrue(result["mdpt_rows"])
            self.assertTrue(all(r["population_validated"] == "True" for r in result["mdpt_rows"]))
            self.assertEqual(conn.execute("SELECT diagnosis FROM populations").fetchone()[0], "rheumatoid arthritis")


if __name__ == "__main__":
    unittest.main()
