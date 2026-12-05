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
        rules = rules_from_table("PMC1", TABLE)
        self.assertEqual([r["stat_type"] for r in rules], ["count_percent", "mean_sd", "median_iqr", "statistic"])
        self.assertEqual([bool(r.get("skip_reason")) for r in rules], [False, False, True, True])
        pct = mdpt_row(rules[0], {"population_text": ["Adults with RA."], "codes": [{"system": "ICD-10", "code": "M05",
                                                                              "meaning": "RA"}]}, True)
        self.assertEqual((pct["population_text"], pct["population_codes"]), ("Adults with RA.", "ICD-10 M05 (RA)"))
        self.assertEqual((pct["comparison_type"], pct["expected_value"]), ("percentage", "40"))
        self.assertIn("PMC1", pct["references"])
        rng = mdpt_row(rules[1], None, False)
        self.assertEqual((rng["comparison_type"], rng["range_low"], rng["range_high"]), ("range", "30.4", "69.6"))
        self.assertIsNone(mdpt_row(rules[2], {}, True))

    def test_statistic_column_by_label(self):
        table = {"cells": [{"row_group": None, "row_label": "Age", "column_label": "Arm: SMD", "value": "0.2"}]}
        self.assertEqual(rules_from_table("PMC1", table)[0]["stat_type"], "statistic")


class Database(unittest.TestCase):
    def test_save_replaces_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = rule_db.connect(Path(tmp) / "r.sqlite")
            paper = {"pmcid": "PMC1", "status": "ok", "table1_found": True}
            population = {"population_text": ["Adults with RA.", "Pregnant women were excluded."], "codes": []}
            items = [{"item": "sentence 1", "value": "Adults with RA.", "quote": "Adults with RA.", "quote_found": True,
                      "verdict": "supported", "validated": True}]
            rules = rules_from_table("PMC1", TABLE)
            rule_db.save_paper(conn, paper, population, items, rules)
            rule_db.save_paper(conn, paper, population, items, rules)
            count = lambda t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            self.assertEqual((count("papers"), count("rules"), count("population_items")), (1, 4, 1))
            row = conn.execute("SELECT population_text, validated_items, total_items FROM populations").fetchone()
            self.assertEqual(tuple(row), ("Adults with RA. Pregnant women were excluded.", 1, 1))
            self.assertEqual(json.loads(conn.execute("SELECT source_json FROM rules LIMIT 1").fetchone()[0]), [[2, 1]])


class PopulationValidation(unittest.TestCase):
    def test_quote_check(self):
        record = {"population_text": ["All patients with RA – aged ≥ 20 were included.", "Invented sentence."],
                  "codes": [{"system": "ICD-10", "code": "M05", "meaning": "RA", "quote": "coded as ICD-10 M05 or M06"},
                            {"system": "ICD-10", "code": "E11", "meaning": "T2D", "quote": "coded as ICD-10 M05 or M06"}]}
        items = population_items(record)
        check_quotes(items, "All patients with RA - aged >= 20 were included. RA was coded as ICD-10 M05 or M06.")
        self.assertEqual({i["item"]: i["quote_found"] for i in items},
                         {"sentence 1": True, "sentence 2": False, "code 1": True, "code 2": False})


def fake_chat(messages, max_new_tokens=0):
    """Stands in for GPT: population block, 'supported' validation, row classes and code picks."""
    user = messages[-1]["content"]
    if "ROWS (JSON):" in user:
        rows = json.loads(user.split("ROWS (JSON):")[1])
        return json.dumps([{"key": r["key"], "kind": "demographic" if "Age" in r["row"] else "condition",
                            "name": r["row"]} for r in rows])
    if "CANDIDATES (JSON):" in user:
        rows = json.loads(user.split("CANDIDATES (JSON):")[1])
        return json.dumps([{"key": r["key"], "concept_id": r["candidates"][0]["concept_id"]} for r in rows])
    if "ITEMS (JSON)" in user:
        items = json.loads(user.split("ITEMS (JSON):")[1])
        return json.dumps([{"item": i["item"], "verdict": "supported", "explanation": "ok"} for i in items])
    return "```json\n" + json.dumps({
        "population_text": ["The prospective cohort included patients aged 20 years or older"], "codes": []}) + "\n```"


def fake_search(queries):
    return [[{"concept_id": 320128, "concept_name": "Essential hypertension", "vocabulary_id": "SNOMED",
              "concept_code": "59621000", "domain_id": "Condition", "concept_class_id": "Clinical Finding",
              "distance": 0.1}] for _ in queries]


class CodeMapping(unittest.TestCase):
    def test_map_rows(self):
        from code_mapping import map_rows
        rules = rules_from_table("PMC1", TABLE)
        mapping = map_rows(rules, chat_fn=fake_chat, search_fn=fake_search)
        self.assertEqual(mapping[" || Age, mean ± SD"]["status"], "demographic")
        self.assertEqual(mapping["Sex, n (%) || Female"]["concept_code"], "59621000")
        row = mdpt_row(rules[0], None, False, mapping["Sex, n (%) || Female"])
        self.assertEqual((row["codes"], row["flag"], row["mapping_status"]), ("[59621000]", "diagnosis", "mapped"))


class Pipeline(unittest.TestCase):
    def test_one_paper_end_to_end(self):
        from run_full_pipeline import run_paper
        if not (ROOT / "data" / "pmc_xml" / "PMC13721313.xml").exists():
            self.skipTest("cached XML missing")
        with tempfile.TemporaryDirectory() as tmp:
            conn = rule_db.connect(Path(tmp) / "r.sqlite")
            result = run_paper("PMC13721313", "test", conn, skip_llm=False, chat_fn=fake_chat, search_fn=fake_search)
            self.assertEqual(result["paper"]["status"], "ok")
            self.assertEqual(len(result["rules"]), len(result["table"]["cells"]))
            self.assertTrue(result["mdpt_rows"])
            self.assertTrue(all(r["population_validated"] == "True" for r in result["mdpt_rows"]))
            self.assertIn("aged 20 years", conn.execute("SELECT population_text FROM populations").fetchone()[0])
            self.assertTrue(conn.execute("SELECT COUNT(*) FROM row_concepts").fetchone()[0])


if __name__ == "__main__":
    unittest.main()
