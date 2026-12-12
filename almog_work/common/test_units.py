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
        self.assertAlmostEqual(conversion("umol/l", "mg/dl", "Creatinine")[0], 113.12 / 10000)   # PubChem weight
        self.assertEqual(conversion("c", "f", "Temperature"), (1.8, 32.0))
        self.assertEqual(conversion("g/l", "g/dl", "Hemoglobin"), (0.1, 0.0))
        self.assertIsNone(conversion("mmol/l", "mg/dl", "Hemoglobin"))   # no analyte factor known

    def test_every_factor_against_published_table(self):
        """Each factor (computed in units.py from PubChem molecular weights) must agree within 0.5% with the MSD
        Manuals SI conversion table (EBMcalc, cites Young 1987), read 2026-12-12. The table gives
        conventional x factor = SI, e.g. creatinine mg/dL x 88.4 = umol/L."""
        msd = [("Creatinine", "mg/dl", "umol/l", 88.4), ("Glucose", "mg/dl", "mmol/l", 0.05551),
               ("Cholesterol", "mg/dl", "mmol/l", 0.02586), ("LDL cholesterol", "mg/dl", "mmol/l", 0.02586),
               ("HDL cholesterol", "mg/dl", "mmol/l", 0.02586), ("Triglycerides", "mg/dl", "mmol/l", 0.0113),
               ("Uric acid", "mg/dl", "umol/l", 59.5), ("Bilirubin", "mg/dl", "umol/l", 17.104),
               ("Calcium", "mg/dl", "mmol/l", 0.25), ("Magnesium", "mg/dl", "mmol/l", 0.411),
               ("Phosphate", "mg/dl", "mmol/l", 0.323), ("Blood urea nitrogen", "mg/dl", "mmol/l", 0.357),
               ("Sodium", "meq/l", "mmol/l", 1.0), ("Potassium", "meq/l", "mmol/l", 1.0),
               ("Chloride", "meq/l", "mmol/l", 1.0), ("Bicarbonate", "meq/l", "mmol/l", 1.0),
               ("Albumin", "g/dl", "g/l", 10.0)]
        for analyte, conventional, si, factor in msd:
            slope, intercept = conversion(conventional, si, analyte)
            self.assertEqual(intercept, 0.0, analyte)
            self.assertLess(abs(slope / factor - 1), 0.005, f"{analyte}: {slope} vs published {factor}")
            back, _ = conversion(si, conventional, analyte)
            self.assertAlmostEqual(back * slope, 1.0, places=9, msg=analyte)

    def test_hba1c_master_equation(self):
        """NGSP (%) = 0.09148 x IFCC (mmol/mol) + 2.152 (ngsp.org/ifccngsp.asp); 48 mmol/mol is about 6.5%."""
        slope, intercept = conversion("mmol/mol", "%", "HbA1c")
        self.assertAlmostEqual(slope * 48 + intercept, 6.543, places=3)
        back, b0 = conversion("%", "mmol/mol", "HbA1c")
        self.assertAlmostEqual(back * (slope * 48 + intercept) + b0, 48.0, places=9)

    def test_generic_factors(self):
        """Arithmetic: 1 L = 10 dL; 1 lb = 0.45359237 kg; 1 mg/L = 1 ug/mL = 1000 ng/mL; deg C -> deg F."""
        cases = [("g/l", "g/dl", 0.1), ("mg/l", "mg/dl", 0.1), ("g/l", "mg/dl", 100.0), ("mg/dl", "g/dl", 0.001),
                 ("mg/l", "ng/ml", 1000.0), ("ug/ml", "ng/ml", 1000.0), ("mg/l", "ug/ml", 1.0),
                 ("kg", "lb", 1 / 0.45359237), ("m", "cm", 100.0), ("g/24h", "mg/24h", 1000.0)]
        for a, b, factor in cases:
            slope, _ = conversion(a, b, "Fibrinogen" if a == "g/l" and b == "mg/dl" else "")
            self.assertLess(abs(slope / factor - 1), 1e-5, f"{a} -> {b}")
        self.assertEqual(conversion("c", "f", "Temperature"), (1.8, 32.0))
        slope, intercept = conversion("f", "c", "Temperature")
        self.assertAlmostEqual(slope * 98.6 + intercept, 37.0, places=9)


if __name__ == "__main__":
    unittest.main()
