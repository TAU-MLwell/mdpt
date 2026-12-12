"""Tests for the data profile (no data files needed besides the profile's own dictionary).

Run (from almog_work/): .venv/bin/python -m unittest discover -s data_profile -p "test_*.py"
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from data_profile import ProfileError, coding_system, load_profile, to_mdpt_definition, vocabulary  # noqa: E402

SYNTHEA = HERE / "profiles" / "synthea_part1.json"


def write(profile: dict) -> Path:
    folder = Path(tempfile.mkdtemp(dir=HERE / "profiles"))
    path = folder / "p.json"
    profile["data_dictionary"] = str((HERE / "dictionaries" / "synthea_2017_columns.csv").resolve())
    path.write_text(json.dumps(profile))
    return path


class Profile(unittest.TestCase):
    def setUp(self):
        self.base = json.loads(SYNTHEA.read_text())

    def check_error(self, profile, text):
        path = write(profile)
        try:
            with self.assertRaises(ProfileError) as ctx:
                load_profile(path)
            self.assertIn(text, str(ctx.exception))
        finally:
            path.unlink()
            path.parent.rmdir()

    def test_valid_profile(self):
        profile = load_profile(SYNTHEA)
        self.assertEqual(vocabulary(profile, "diagnoses"), "SNOMED")
        self.assertEqual(to_mdpt_definition(profile)["data"]["coding"], "SNOMED")

    def test_missing_description(self):
        self.base["population"]["description"] = ""
        self.check_error(self.base, "population.description is required")

    def test_column_not_in_dictionary(self):
        self.base["roles"]["labs"]["value"] = "RESULT"
        self.check_error(self.base, "roles.labs.value 'RESULT' is not a column of observations")

    def test_unknown_coding_system(self):
        self.base["coding_systems"]["drug"] = "ATC5"
        self.check_error(self.base, "unknown coding system 'ATC5'")

    def test_coding_inferred_from_column_name(self):
        profile = {"coding_systems": {}, "roles": {"diagnoses": {"code": "ICD9_CODE"}}}
        self.assertEqual((coding_system(profile, "diagnoses"), vocabulary(profile, "diagnoses")), ("ICD-9", "ICD9CM"))

    def test_mdpt_needs_diagnosis(self):
        profile = load_profile(SYNTHEA)
        del profile["population"]["diagnosis"]
        with self.assertRaises(ProfileError):
            to_mdpt_definition(profile)


if __name__ == "__main__":
    unittest.main()
