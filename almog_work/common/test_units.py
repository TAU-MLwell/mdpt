"""Tests for unit recognition and conversion. Run (from almog_work/): .venv/bin/python -m unittest discover -s common -p "test_*.py"
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from units import canonical, conversion, extract_unit  # noqa: E402


class Units(unittest.TestCase):
    def test_extract_from_row_labels(self):
        cases = {"Creatinine, μmol/L": "umol/l", "Body mass index (kg/m²)": "kg/m2", "Platelet count, ×10⁹/L": "10^9/l",
                 "Temperature, °C": "c", "Height, m": "m", "Urine protein, g/24h": "g/24h",
                 "Diabetes, n (%)": None, "Age (years)": None}
        for text, unit in cases.items():
            self.assertEqual(extract_unit(text), unit, text)

    def test_dataset_spellings(self):
        cases = {"mg/dL": "mg/dl", "K/uL": "10^9/l", "Deg. C": "c", "mL/min/{1.73_m2}": "ml/min/1.73m2", "?F": "f"}
        for unit, name in cases.items():
            self.assertEqual(canonical(unit), name, unit)

    def test_conversions(self):
        self.assertAlmostEqual(conversion("umol/l", "mg/dl", "Creatinine")[0], 1 / 88.4)
        self.assertEqual(conversion("c", "f", "Temperature"), (1.8, 32.0))
        self.assertEqual(conversion("g/l", "g/dl", "Hemoglobin"), (0.1, 0.0))
        self.assertIsNone(conversion("mmol/l", "mg/dl", "Hemoglobin"))   # no analyte factor known


if __name__ == "__main__":
    unittest.main()
