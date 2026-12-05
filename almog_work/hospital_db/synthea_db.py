"""The 'hospital database' used for the evaluation: Synthea synthetic patients (CSV export).

Data: Irena's SyntheticMass copy, part 1 of 12 (old lab server:
/mnt/drive2/datasets/Synthea/synthea_1m_fhir_3_0_May_24/output_1/csv), copied to ~/data/synthea/output_1/csv.
About 132,600 patients from Massachusetts. Codes: conditions SNOMED CT, observations LOINC, medications RxNorm.

Choices:
- patients.csv has about 150 malformed rows (wrong number of fields); they are skipped and counted. pandas misreads
  this file, so it is read with the csv module.
- Reference date = the last date in the data (2017-05-30). Only patients alive on that date are used; age is age on
  that date.
- A patient "has" a condition if it was ever recorded before the reference date.
"""
import csv
import os
from datetime import date
from functools import cached_property
from pathlib import Path
from typing import Dict, Iterable, Set

import pandas as pd

SYNTHEA_DIR = Path(os.getenv("SYNTHEA_DIR", Path.home() / "data" / "synthea" / "output_1" / "csv"))


class SyntheaDB:
    def __init__(self, folder: Path = SYNTHEA_DIR):
        self.folder = Path(folder)
        self.skipped_patient_rows = 0

    @cached_property
    def patients(self) -> pd.DataFrame:
        with open(self.folder / "patients.csv", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            rows = []
            for r in reader:
                if len(r) == len(header):
                    rows.append(r)
                elif r:
                    self.skipped_patient_rows += 1
        df = pd.DataFrame(rows, columns=header)[["ID", "BIRTHDATE", "DEATHDATE", "GENDER", "RACE", "ETHNICITY"]]
        df["BIRTHDATE"] = pd.to_datetime(df["BIRTHDATE"], errors="coerce")
        df["DEATHDATE"] = pd.to_datetime(df["DEATHDATE"].replace("", None), errors="coerce")
        ref = pd.Timestamp(self.reference_date)
        df = df[df["BIRTHDATE"].notna() & df["DEATHDATE"].isna() & (df["BIRTHDATE"] <= ref)].copy()
        df["AGE"] = ((ref - df["BIRTHDATE"]).dt.days / 365.25).astype(int)
        return df.set_index("ID")

    @cached_property
    def reference_date(self) -> date:
        return date(2017, 5, 30)

    @cached_property
    def conditions(self) -> pd.DataFrame:
        df = pd.read_csv(self.folder / "conditions.csv", dtype={"CODE": str})
        return df[pd.to_datetime(df["START"], errors="coerce") <= pd.Timestamp(self.reference_date)]

    def _events(self, name: str, value: bool = False) -> pd.DataFrame:
        cols = ["PATIENT", "CODE", "DESCRIPTION"] + (["VALUE", "UNITS"] if value else [])
        date_col = "START" if name == "medications" else "DATE"
        df = pd.read_csv(self.folder / f"{name}.csv", usecols=cols + [date_col], dtype={"CODE": str})
        df = df[(pd.to_datetime(df[date_col], errors="coerce") <= pd.Timestamp(self.reference_date))
                & df["PATIENT"].isin(self.patients.index)]
        if value:
            df["VALUE"] = pd.to_numeric(df["VALUE"], errors="coerce")
            df = df[df["VALUE"].notna()]
        return df

    @cached_property
    def observations(self) -> pd.DataFrame:
        return self._events("observations", value=True)

    @cached_property
    def medications(self) -> pd.DataFrame:
        return self._events("medications")

    @cached_property
    def procedures(self) -> pd.DataFrame:
        return self._events("procedures")

    def table(self, kind: str) -> pd.DataFrame:
        """Event table for a row kind: condition, measurement, drug, procedure."""
        return {"condition": lambda: self.conditions, "measurement": lambda: self.observations,
                "drug": lambda: self.medications, "procedure": lambda: self.procedures}[kind]()

    def code_list(self, kind: str) -> pd.DataFrame:
        """Codes of one event table with description (and units for measurements) and number of patients."""
        df = self.table(kind)
        df = df[df["PATIENT"].isin(self.patients.index)]
        keys = ["CODE", "DESCRIPTION"] + (["UNITS"] if kind == "measurement" else [])
        return (df.groupby(keys)["PATIENT"].nunique().rename("patients").reset_index()
                .sort_values("patients", ascending=False))

    def condition_list(self) -> pd.DataFrame:
        """Every condition code in the database with its description and number of (living) patients."""
        alive = self.conditions[self.conditions["PATIENT"].isin(self.patients.index)]
        return (alive.groupby(["CODE", "DESCRIPTION"])["PATIENT"].nunique().rename("patients")
                .reset_index().sort_values("patients", ascending=False))

    def patients_with(self, codes: Iterable[str]) -> Set[str]:
        codes = {str(c) for c in codes}
        return set(self.conditions.loc[self.conditions["CODE"].isin(codes), "PATIENT"]) & set(self.patients.index)

    def summary(self) -> Dict[str, object]:
        return {"folder": str(self.folder), "reference_date": str(self.reference_date),
                "living_patients": len(self.patients), "skipped_patient_rows": self.skipped_patient_rows,
                "condition_codes": int(self.conditions["CODE"].nunique())}
