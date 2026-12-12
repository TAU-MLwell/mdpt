"""Independent re-implementation of the runner's baseline statistics, for the acceptance checks (stage 2).

Written separately from runner/run_tests.py on purpose: it does not import the runner or read the data profile. The
tables and columns of each researcher dataset are written here directly. It implements the same DEFINITIONS (see the
runner's docstring), so on the same test the two must give the same numbers:
- the population: patients listed in cohort.csv, with their index date;
- age: (index date - birth date) in days / 365.25, capped at 90 for MIMIC;
- conditions and procedures: any record up to index date + 1 day;
- drugs: a record from 365 days before to 30 days after the index date;
- labs and vital signs: the record closest in time to the index date within that window; several records at exactly
  that time are averaged.
"""
import csv
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import pandas as pd

RESEARCHERS = Path.home() / "data" / "researchers"
DAY = pd.Timedelta(days=1)
BEFORE, AFTER = pd.Timedelta(days=365), pd.Timedelta(days=30)

SCHEMA = {
    "synthea_hypertension": {
        "patients": ("patients.csv", "ID", "GENDER", "BIRTHDATE"), "age_cap": None,
        "diagnoses": ("conditions.csv", "PATIENT", "CODE", "START", None, None),
        "procedures": ("procedures.csv", "PATIENT", "CODE", "DATE", None, None),
        "drugs": ("medications.csv", "PATIENT", "CODE", "START", None, None),
        "labs": ("observations.csv", "PATIENT", "CODE", "DATE", "VALUE", None),
    },
    "mimic_heart_failure": {
        "patients": ("PATIENTS.csv", "SUBJECT_ID", "GENDER", "DOB"), "age_cap": 90.0,
        "diagnoses": ("DIAGNOSES_ICD.csv", "SUBJECT_ID", "ICD9_CODE", None, None, "HADM_ID"),
        "procedures": ("PROCEDURES_ICD.csv", "SUBJECT_ID", "ICD9_CODE", None, None, "HADM_ID"),
        "drugs": ("PRESCRIPTIONS.csv", "SUBJECT_ID", "NDC", "STARTDATE", None, None),
        "labs": ("LABEVENTS.csv", "SUBJECT_ID", "ITEMID", "CHARTTIME", "VALUENUM", None),
        "vitals": ("CHARTEVENTS.csv", "SUBJECT_ID", "ITEMID", "CHARTTIME", "VALUENUM", None),
    },
}


def _read_strict(path: Path, columns: List[str]) -> pd.DataFrame:
    """Python csv reader, skipping rows whose field count differs from the header (Synthea's patients file)."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle)
        header = next(rows)
        positions = [header.index(c) for c in columns]
        kept = [[row[p] for p in positions] for row in rows if len(row) == len(header)]
    return pd.DataFrame(kept, columns=columns)


class Independent:
    def __init__(self, name: str):
        self.name, self.schema, self.folder = name, SCHEMA[name], RESEARCHERS / name
        cohort = pd.read_csv(self.folder / "cohort.csv", dtype=str)
        cohort["index_date"] = pd.to_datetime(cohort["index_date"], format="mixed")
        table, pid, sex, birth = self.schema["patients"]
        if table == "patients.csv":
            people = _read_strict(self.folder / table, [pid, sex, birth])
        else:
            people = pd.read_csv(self.folder / table, usecols=[pid, sex, birth], dtype=str)
        people = people.rename(columns={pid: "pid", sex: "sex", birth: "birth"})
        people["birth"] = pd.to_datetime(people["birth"], errors="coerce", format="mixed")
        merged = cohort.merge(people, on="pid", how="inner")
        merged = merged[merged["birth"].notna() & (merged["birth"] <= merged["index_date"])].copy()
        merged["age"] = (merged["index_date"] - merged["birth"]).dt.days / 365.25
        if self.schema["age_cap"] is not None:
            merged["age"] = merged["age"].clip(upper=self.schema["age_cap"])
        self.people = merged.set_index("pid")
        self._admit: Optional[pd.Series] = None

    # ----- events -----

    def _admission_times(self) -> pd.Series:
        if self._admit is None:
            adm = pd.read_csv(self.folder / "ADMISSIONS.csv", usecols=["HADM_ID", "ADMITTIME"], dtype=str)
            self._admit = pd.to_datetime(adm.set_index("HADM_ID")["ADMITTIME"], format="mixed")
        return self._admit

    def events(self, domain: str, codes: Iterable[str]) -> pd.DataFrame:
        table, pid, code, date, value, encounter = self.schema[domain]
        wanted = {str(c) for c in codes}
        columns = [c for c in (pid, code, date, value, encounter) if c]
        parts = []
        for chunk in pd.read_csv(self.folder / table, usecols=columns, dtype=str, chunksize=3_000_000):
            chunk = chunk[chunk[code].isin(wanted) & chunk[pid].isin(self.people.index)]
            if len(chunk):
                parts.append(chunk)
        df = pd.concat(parts) if parts else pd.DataFrame(columns=columns)
        out = pd.DataFrame({"pid": df[pid].values})
        if date:
            out["time"] = pd.to_datetime(df[date].values, errors="coerce", format="mixed")
        else:
            out["time"] = df[encounter].map(self._admission_times()).values
        if value:
            out["value"] = pd.to_numeric(df[value].values, errors="coerce")
        out["offset"] = out["time"].values - out["pid"].map(self.people["index_date"]).values
        return out

    # ----- statistics -----

    def share_with_codes(self, domain: str, codes: Iterable[str]) -> float:
        ev = self.events(domain, codes)
        if domain == "drugs":
            ev = ev[(ev["offset"] >= -BEFORE) & (ev["offset"] <= AFTER)]
        else:
            ev = ev[ev["offset"] <= DAY]
        return 100.0 * ev["pid"].nunique() / len(self.people)

    def closest_values(self, domain: str, codes: Iterable[str]) -> pd.Series:
        ev = self.events(domain, codes)
        ev = ev[ev["value"].notna() & (ev["offset"] >= -BEFORE) & (ev["offset"] <= AFTER)].copy()
        ev["gap"] = ev["offset"].abs()
        best = ev.groupby("pid")["gap"].min().rename("best")
        ev = ev.join(best, on="pid")
        return ev[ev["gap"] == ev["best"]].groupby("pid")["value"].mean()

    def share_female(self) -> float:
        return 100.0 * (self.people["sex"] == "F").mean()

    def ages(self) -> pd.Series:
        return self.people["age"]


def mean_sd(values: pd.Series) -> Dict[str, float]:
    return {"mean": float(values.mean()), "sd": float(values.std(ddof=1)), "n": int(len(values))}
