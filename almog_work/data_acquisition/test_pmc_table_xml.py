"""Tests for the PMC XML table reader (pmc_table_xml.py) and its self-checks (table_checks.py).

Synthetic tests cover one layout rule each. The real-data test runs the self-checks on every cached article XML of
the Table-1 papers; it never opens gold tables.

Run (from almog_work/): .venv/bin/python -m unittest discover -s data_acquisition -p "test_*.py"
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pmc_table_xml import table_from_xml
from table_checks import check_table

DATA = Path(__file__).resolve().parents[1] / "data"


def article(table_html: str) -> str:
    return f"<article><body><table-wrap><label>Table 1</label><caption><p>Baseline</p></caption>" \
           f"<table>{table_html}</table></table-wrap></body></article>"


def cells(table_html: str) -> set:
    xml = article(table_html)
    table = table_from_xml(xml)
    assert check_table(xml, table) == [], check_table(xml, table)
    return {(c["row_group"], c["row_label"], c["column_label"], c["value"]) for c in table["cells"]}


HEAD = "<thead><tr><th>Variable</th><th>A (n = 10)</th><th>B (n = 12)</th></tr></thead>"


class LayoutRules(unittest.TestCase):
    def test_simple_table(self):
        got = cells(HEAD + "<tbody><tr><td>Age</td><td>40</td><td>42</td></tr></tbody>")
        self.assertEqual(got, {(None, "Age", "A (n = 10)", "40"), (None, "Age", "B (n = 12)", "42")})

    def test_blank_cells_give_no_record(self):
        got = cells(HEAD + "<tbody><tr><td>Age</td><td>40</td><td></td></tr></tbody>")
        self.assertEqual(got, {(None, "Age", "A (n = 10)", "40")})

    def test_two_level_header(self):
        got = cells("<thead><tr><th rowspan='2'>Variable</th><th colspan='2'>Arm</th></tr>"
                    "<tr><th>Drug</th><th>Placebo</th></tr></thead>"
                    "<tbody><tr><td>Age</td><td>40</td><td>42</td></tr></tbody>")
        self.assertEqual({c[2] for c in got}, {"Arm: Drug", "Arm: Placebo"})

    def test_sample_size_line_joins_with_space(self):
        got = cells("<thead><tr><th>Variable</th><th>Drug</th></tr><tr><th></th><th>(n = 20)</th></tr></thead>"
                    "<tbody><tr><td>Age</td><td>40</td></tr></tbody>")
        self.assertEqual({c[2] for c in got}, {"Drug (n = 20)"})

    def test_line_break_keeps_space(self):
        got = cells("<thead><tr><th>Variable</th><th>Age<break/>(years)</th></tr></thead>"
                    "<tbody><tr><td>Mean</td><td>40</td></tr></tbody>")
        self.assertEqual({c[2] for c in got}, {"Age (years)"})

    def test_superscript_and_subscript_digits_keep_meaning(self):
        got = cells("<thead><tr><th>Variable</th><th>A</th></tr></thead>"
                    "<tbody><tr><td>WBC (×10<sup>9</sup>/L)</td><td>6.1</td></tr>"
                    "<tr><td>BMI (kg/m<sup>2</sup>)<sup>a</sup></td><td>25</td></tr>"
                    "<tr><td>SpO<sub>2</sub></td><td>1.2×10<sup>−5</sup></td></tr></tbody>")
        self.assertEqual({c[1] for c in got}, {"WBC (×10⁹/L)", "BMI (kg/m²)a", "SpO₂"})
        self.assertIn("1.2×10⁻⁵", {c[3] for c in got})

    def test_count_and_percent_in_two_cells_are_one_value(self):
        got = cells("<thead><tr><th>Variable</th><th colspan='2'>Drug</th></tr></thead>"
                    "<tbody><tr><td>Female</td><td>12</td><td>(40%)</td></tr></tbody>")
        self.assertEqual(got, {(None, "Female", "Drug", "12 (40%)")})

    def test_group_row_without_values(self):
        got = cells(HEAD + "<tbody><tr><td>Sex</td><td></td><td></td></tr>"
                    "<tr><td>Male</td><td>4</td><td>5</td></tr><tr><td>Female</td><td>6</td><td>7</td></tr></tbody>")
        self.assertIn(("Sex", "Female", "B (n = 12)", "7"), got)

    def test_indented_group_ends_at_unindented_row(self):
        got = cells(HEAD + "<tbody><tr><td>Sex</td><td></td><td></td></tr>"
                    "<tr><td> Male</td><td>4</td><td>5</td></tr>"
                    "<tr><td>Age</td><td>40</td><td>42</td></tr></tbody>")
        self.assertIn(("Sex", "Male", "A (n = 10)", "4"), got)
        self.assertIn((None, "Age", "A (n = 10)", "40"), got)

    def test_group_row_with_only_p_value(self):
        got = cells("<thead><tr><th>Variable</th><th>A</th><th>B</th><th>C</th><th>P</th></tr></thead>"
                    "<tbody><tr><td>Sex</td><td></td><td></td><td></td><td>0.3</td></tr>"
                    "<tr><td> Male</td><td>1</td><td>2</td><td>3</td><td></td></tr></tbody>")
        self.assertIn((None, "Sex", "P", "0.3"), got)
        self.assertIn(("Sex", "Male", "A", "1"), got)

    def test_two_label_columns(self):
        got = cells("<thead><tr><th colspan='2'>Variable</th><th>A</th><th>B</th></tr></thead>"
                    "<tbody><tr><td>Sex</td><td>Male</td><td>4</td><td>5</td></tr>"
                    "<tr><td></td><td>Female</td><td>6</td><td>7</td></tr>"
                    "<tr><td colspan='2'>Age</td><td>40</td><td>42</td></tr></tbody>")
        self.assertIn(("Sex", "Male", "A", "4"), got)
        self.assertIn(("Sex", "Female", "B", "7"), got)
        self.assertIn((None, "Age", "A", "40"), got)

    def test_category_column_with_own_header(self):
        got = cells("<thead><tr><th>Variable</th><th>Level</th><th>A</th><th>B</th></tr></thead>"
                    "<tbody><tr><td>Sex</td><td>Male</td><td>4</td><td>5</td></tr>"
                    "<tr><td></td><td>Female</td><td>6</td><td>7</td></tr>"
                    "<tr><td>Smoker</td><td>Yes</td><td>1</td><td>2</td></tr>"
                    "<tr><td></td><td>No</td><td>9</td><td>10</td></tr></tbody>")
        self.assertIn(("Sex", "Female", "A", "6"), got)
        self.assertIn(("Smoker", "No", "B", "10"), got)

    def test_header_rowspan_does_not_shift_body(self):
        got = cells("<thead><tr><th rowspan='2'>Variable</th><th rowspan='2'>A</th><th rowspan='2'>B</th></tr></thead>"
                    "<tbody><tr><td>Age</td><td>40</td><td>42</td></tr></tbody>")
        self.assertEqual(got, {(None, "Age", "A", "40"), (None, "Age", "B", "42")})

    def test_title_row_above_header(self):
        got = cells("<thead><tr><th colspan='3'>a. Clinical</th><th rowspan='2'>P</th></tr>"
                    "<tr><th>Variable</th><th>Men</th><th>Women</th></tr></thead>"
                    "<tbody><tr><td>Age</td><td>58</td><td>57</td><td>0.9</td></tr></tbody>")
        self.assertIn((None, "Age", "a. Clinical: Men", "58"), got)
        self.assertIn((None, "Age", "P", "0.9"), got)

    def test_data_rows_inside_thead(self):
        got = cells("<thead><tr><th>Variable</th><th>A</th></tr><tr><th>Age</th><th>40</th></tr></thead>"
                    "<tbody><tr><td>BMI</td><td>25</td></tr></tbody>")
        self.assertEqual(got, {(None, "Age", "A", "40"), (None, "BMI", "A", "25")})

    def test_section_with_groups(self):
        got = cells(HEAD + "<tbody><tr><td colspan='3'>Demographics</td></tr>"
                    "<tr><td>Age</td><td>40</td><td>42</td></tr>"
                    "<tr><td>Sex</td><td></td><td></td></tr>"
                    "<tr><td> Male</td><td>4</td><td>5</td></tr>"
                    "<tr><td colspan='3'>Labs</td></tr>"
                    "<tr><td>LDL</td><td>3</td><td>3.1</td></tr></tbody>")
        self.assertIn(("Demographics", "Age", "A (n = 10)", "40"), got)
        self.assertIn(("Demographics: Sex", "Male", "A (n = 10)", "4"), got)
        self.assertIn(("Labs", "LDL", "B (n = 12)", "3.1"), got)

    def test_parent_row_with_values_over_deeper_rows(self):
        got = cells(HEAD + "<tbody><tr><td> Pregnancies</td><td>83</td><td>45</td></tr>"
                    "<tr><td>  Live births</td><td>71</td><td>39</td></tr>"
                    "<tr><td> Prospective</td><td>40</td><td>40</td></tr>"
                    "<tr><td>  Live births</td><td>35</td><td>35</td></tr></tbody>")
        self.assertIn(("Pregnancies", "Live births", "A (n = 10)", "71"), got)
        self.assertIn(("Prospective", "Live births", "A (n = 10)", "35"), got)
        self.assertIn((None, "Pregnancies", "A (n = 10)", "83"), got)

    def test_missing_table(self):
        self.assertFalse(table_from_xml("<article><body></body></article>")["found"])


class Checks(unittest.TestCase):
    XML = article(HEAD + "<tbody><tr><td>Age</td><td>40</td><td>42</td></tr></tbody>")

    def table(self, cell_list):
        return {"found": True, "columns": ["Variable", "A (n = 10)", "B (n = 12)"], "cells": cell_list}

    def cell(self, value, column="A (n = 10)", row="Age"):
        return {"row_group": None, "row_label": row, "column_label": column, "value": value}

    def test_detects_problems(self):
        problems = check_table(self.XML, self.table([self.cell("40"), self.cell("99"), self.cell("40", "C"),
                                                     self.cell("B (n = 12)", "B (n = 12)", "Variable")]))
        kinds = {p.split(":")[0] for p in problems}
        self.assertEqual(kinds, {"duplicate_key", "invented_value", "unknown_column", "lost_text", "header_as_value"})

    def test_passes_correct_table(self):
        self.assertEqual(check_table(self.XML, self.table([self.cell("40"), self.cell("42", "B (n = 12)")])), [])


class RealPapers(unittest.TestCase):
    """Every Table-1 paper with cached XML must pass the self-checks."""

    def test_all_cached_papers_pass(self):
        manifest = json.loads((DATA / "table1_eval_set" / "papers" / "manifest.json").read_text(encoding="utf-8"))
        pmcids = {p["pmcid"] for p in manifest}
        pmcids |= {p.name.split("_table_")[0] for p in (DATA / "gold_tables").glob("PMC*_table_1_gold.json")}
        failed = {}
        for pmcid in sorted(pmcids):
            path = DATA / "pmc_xml" / f"{pmcid}.xml"
            if not path.exists():
                continue
            xml = path.read_text(encoding="utf-8")
            problems = check_table(xml, table_from_xml(xml, 1, pmcid))
            if problems:
                failed[pmcid] = problems[:3]
        self.assertEqual(failed, {})


if __name__ == "__main__":
    unittest.main()
