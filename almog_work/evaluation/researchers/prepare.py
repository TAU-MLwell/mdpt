"""Prepare the simulated researchers' datasets for the evaluation (a data-owner step, NOT part of the system).

In real use a researcher brings a dataset that already is their population. Synthea and MIMIC are general datasets,
so for the evaluation we cut each researcher's population out of them, the way the researcher would. Each dataset is
a folder with links to the original CSV tables (no copies) and cohort.csv: one row per patient of the researcher's
population, with the index date (the date the patient entered the population). The runner reads only patients
listed in cohort.csv.

Researchers (chosen to match Irena's two MDPT runs, so the comparison with MDPT is on the same data):
- synthea_hypertension: Synthea part 1, adults with hypertension (SNOMED 38341003): a PREVALENT population observed on
  one date, 2017-05-30 (the end of the data). Patients alive on that date, 18 or older, with a hypertension record up to
  then; index date = 2017-05-30 for all, like a cross-sectional study. (Synthea's first-record dates do not mark the
  onset of the disease, so they are not used as index dates.)
- mimic_heart_failure: MIMIC-III 1.4, adults with heart failure (ICD-9 428.x on any admission). Index date = admission
  time of the first admission with a 428.x code; age 18 or older at that admission (ages over 89 are shifted in MIMIC
  and count as adults).

Usage (from almog_work/): .venv/bin/python evaluation/researchers/prepare.py [synthea_hypertension] [mimic_heart_failure]
Output: ~/data/researchers/<name>/ (outside the repository; MIMIC data must not be shared).
"""
import csv
import sys
from pathlib import Path

import pandas as pd

OUT = Path.home() / "data" / "researchers"
SYNTHEA = Path.home() / "data" / "synthea" / "output_1" / "csv"
MIMIC = Path("/mnt/mlwell-data1/datasets/mimicIII_1.4")
SYNTHEA_END = pd.Timestamp("2017-05-30")


def link_tables(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for f in source.glob("*.csv"):
        link = target / f.name
        if not link.exists():
            link.symlink_to(f)


def write_cohort(target: Path, cohort: pd.DataFrame) -> None:
    cohort[["pid", "index_date"]].to_csv(target / "cohort.csv", index=False)
    print(f"{target.name}: {len(cohort)} patients -> {target / 'cohort.csv'}")


def strict_csv(path: Path, columns):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        idx = [header.index(c) for c in columns]
        return pd.DataFrame([[r[i] for i in idx] for r in reader if len(r) == len(header)], columns=columns)


def synthea_hypertension() -> None:
    target = OUT / "synthea_hypertension"
    link_tables(SYNTHEA, target)
    patients = strict_csv(SYNTHEA / "patients.csv", ["ID", "BIRTHDATE", "DEATHDATE"]).set_index("ID")
    birth = pd.to_datetime(patients["BIRTHDATE"], errors="coerce")
    death = pd.to_datetime(patients["DEATHDATE"].replace("", None), errors="coerce")
    conditions = pd.read_csv(SYNTHEA / "conditions.csv", usecols=["PATIENT", "CODE", "START"], dtype=str)
    htn = conditions[conditions["CODE"] == "38341003"].copy()
    htn["START"] = pd.to_datetime(htn["START"], errors="coerce")
    ids = pd.Index(htn.loc[htn["START"] <= SYNTHEA_END, "PATIENT"].unique())
    alive = death.reindex(ids).isna() | (death.reindex(ids) > SYNTHEA_END)
    adult = (SYNTHEA_END - birth.reindex(ids)).dt.days / 365.25 >= 18
    keep = ids[alive.values & adult.values]
    write_cohort(target, pd.DataFrame({"pid": keep, "index_date": SYNTHEA_END.date()}))


def mimic_heart_failure() -> None:
    target = OUT / "mimic_heart_failure"
    link_tables(MIMIC, target)
    dx = pd.read_csv(MIMIC / "DIAGNOSES_ICD.csv", usecols=["SUBJECT_ID", "HADM_ID", "ICD9_CODE"], dtype=str)
    hf = dx[dx["ICD9_CODE"].fillna("").str.startswith("428")]
    adm = pd.read_csv(MIMIC / "ADMISSIONS.csv", usecols=["SUBJECT_ID", "HADM_ID", "ADMITTIME"], dtype=str)
    adm["ADMITTIME"] = pd.to_datetime(adm["ADMITTIME"], errors="coerce")
    hf_adm = adm[adm["HADM_ID"].isin(set(hf["HADM_ID"]))]
    first = hf_adm.groupby("SUBJECT_ID")["ADMITTIME"].min()
    patients = pd.read_csv(MIMIC / "PATIENTS.csv", usecols=["SUBJECT_ID", "DOB"], dtype=str)
    birth = pd.to_datetime(patients.set_index("SUBJECT_ID")["DOB"], errors="coerce")
    cohort = pd.DataFrame({"pid": first.index, "index_date": first.values})
    cohort["age"] = cohort.apply(lambda r: r["index_date"].year - birth[r["pid"]].year, axis=1)
    write_cohort(target, cohort[cohort["age"] >= 18])


if __name__ == "__main__":
    names = sys.argv[1:] or ["synthea_hypertension", "mimic_heart_failure"]
    for name in names:
        {"synthea_hypertension": synthea_hypertension, "mimic_heart_failure": mimic_heart_failure}[name]()
