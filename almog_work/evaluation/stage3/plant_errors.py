"""Stage 3, step 7: planted errors (EVALUATION_PLAN.md, section 8). A data-owner step: it reads and copies patient data.

For each researcher dataset, one copy per planted error. Each copy differs from the original in ONE way, so any test
whose result changes on the copy changed because of that error. The errors were fixed on 2026-12-12, before the
evaluation run and without looking at the tests of either system:

| id | error | what it imitates |
| E1 | delete every diabetes diagnosis of a random 50% of the patients who have one | diagnoses not recorded |
| E2 | for a random 30% of the patients, store one lab in another unit without changing the unit label (MIMIC
       creatinine mg/dL x 88.4, i.e. the umol/L number; Synthea total cholesterol mg/dL / 38.67, i.e. the mmol/L
       number) | a unit error in one lab system |
| E3 | delete every record of the drug (code) given to the most patients in the baseline drug window | a broken drug feed |
| E4 | swap the sex of a random 20% of the patients | a demographic coding error |
| E5 | shift every date of the labs table by +365 days | a date error in one table |

Diabetes: MIMIC ICD-9 250.x; Synthea SNOMED 44054006. Random choices use seed 0.

Detection (computed later, by the evaluation script): an error is detected by a system if at least one of its tests
passed on the original dataset and fails on the copy. Also reported: how many tests changed result, in either
direction.

Copies: ~/data/researchers_planted/<researcher>/<error>/ (only the changed table is a real file, restricted to the
researcher's patients; every other table is a link to the original). The folder is readable only by its owner; it
stays on this server and is deleted after the evaluation. Nothing is put into git.

Usage (from almog_work/): .venv/bin/python evaluation/stage3/plant_errors.py [synthea_hypertension] [mimic_heart_failure]
"""
import csv
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acceptance"))
from independent import Independent  # noqa: E402
from known_answer import most_common_code  # noqa: E402

RESEARCHERS = Path.home() / "data" / "researchers"
OUT = Path.home() / "data" / "researchers_planted"
SEED = 0
SPEC = {
    "mimic_heart_failure": {
        "patients": ("PATIENTS.csv", "SUBJECT_ID", "GENDER"),
        "diagnoses": ("DIAGNOSES_ICD.csv", "SUBJECT_ID", "ICD9_CODE", lambda c: c.astype(str).str.startswith("250")),
        "lab": ("LABEVENTS.csv", "SUBJECT_ID", "ITEMID", "50912", ["VALUENUM", "VALUE"], 88.4, "CHARTTIME"),
        "drugs": ("PRESCRIPTIONS.csv", "SUBJECT_ID", "NDC", "STARTDATE"),
    },
    "synthea_hypertension": {
        "patients": ("patients.csv", "ID", "GENDER"),
        "diagnoses": ("conditions.csv", "PATIENT", "CODE", lambda c: c.astype(str) == "44054006"),
        "lab": ("observations.csv", "PATIENT", "CODE", "2093-3", ["VALUE"], 1 / 38.67, "DATE"),
        "drugs": ("medications.csv", "PATIENT", "CODE", "START"),
    },
}


def copy_folder(name: str, error: str) -> Path:
    target = OUT / name / error
    target.mkdir(parents=True, exist_ok=True)
    for f in (RESEARCHERS / name).iterdir():
        link = target / f.name
        if not link.exists():
            link.symlink_to(f.resolve() if f.is_symlink() else f)
    return target


def write_table(target: Path, table: str, df: pd.DataFrame) -> None:
    path = target / table
    if path.is_symlink() or path.exists():
        path.unlink()
    df.to_csv(path, index=False)


def read_cohort_rows(name: str, table: str, pid: str, cohort: set) -> pd.DataFrame:
    parts = []
    for chunk in pd.read_csv(RESEARCHERS / name / table, dtype=str, chunksize=3_000_000, keep_default_na=False):
        parts.append(chunk[chunk[pid].isin(cohort)])
    return pd.concat(parts, ignore_index=True)


def swap_sex(source: Path, target: Path, pid: str, sex: str, cohort: set, rng) -> int:
    """Line by line, so rows the csv parser cannot read (Synthea's patients file has some) are copied unchanged."""
    lines = source.read_text(encoding="utf-8-sig").splitlines(keepends=True)
    header = next(csv.reader([lines[0]]))
    i_pid, i_sex = header.index(pid), header.index(sex)
    parsed = [next(csv.reader([line])) for line in lines[1:]]
    ids = sorted({r[i_pid] for r in parsed if len(r) == len(header) and r[i_pid] in cohort})
    swap = set(rng.choice(ids, size=int(0.2 * len(ids)), replace=False))
    if target.is_symlink() or target.exists():
        target.unlink()
    with open(target, "w", encoding="utf-8", newline="") as out:
        out.write(lines[0])
        for line, row in zip(lines[1:], parsed):
            if len(row) == len(header) and row[i_pid] in swap and row[i_sex] in ("F", "M"):
                row[i_sex] = {"F": "M", "M": "F"}[row[i_sex]]
                buffer = io.StringIO()
                csv.writer(buffer, lineterminator=line[len(line.rstrip("\r\n")):] or "\n").writerow(row)
                line = buffer.getvalue()
            out.write(line)
    return len(swap)


def plant(name: str) -> dict:
    spec, rng = SPEC[name], np.random.default_rng(SEED)
    cohort = set(pd.read_csv(RESEARCHERS / name / "cohort.csv", dtype=str).iloc[:, 0])
    log = {}

    table, pid, code, is_diabetes = spec["diagnoses"]                          # E1
    df = read_cohort_rows(name, table, pid, cohort)
    with_dm = sorted(df.loc[is_diabetes(df[code]), pid].unique())
    drop = set(rng.choice(with_dm, size=len(with_dm) // 2, replace=False))
    out = df[~(df[pid].isin(drop) & is_diabetes(df[code]))]
    write_table(copy_folder(name, "E1_diabetes_missing"), table, out)
    log["E1_diabetes_missing"] = {"patients_with_diabetes": len(with_dm), "patients_changed": len(drop)}

    table, pid, code, lab, value_cols, factor, date = spec["lab"]                # E2
    df = read_cohort_rows(name, table, pid, cohort)
    with_lab = sorted(df.loc[df[code] == lab, pid].unique())
    changed = set(rng.choice(with_lab, size=int(0.3 * len(with_lab)), replace=False))
    rows = (df[code] == lab) & df[pid].isin(changed)
    for col in value_cols:
        numbers = pd.to_numeric(df.loc[rows, col], errors="coerce")
        df.loc[rows & numbers.reindex(df.index).notna(), col] = (numbers.dropna() * factor).round(4).astype(str)
    write_table(copy_folder(name, "E2_lab_unit_error"), table, df)
    log["E2_lab_unit_error"] = {"lab_code": lab, "factor": factor, "patients_with_lab": len(with_lab),
                                "patients_changed": len(changed)}

    table, pid, code, date = spec["drugs"]                                      # E3
    drug = most_common_code(Independent(name), table, pid, code, date)
    df = read_cohort_rows(name, table, pid, cohort)
    out = df[df[code] != drug]
    write_table(copy_folder(name, "E3_drug_missing"), table, out)
    log["E3_drug_missing"] = {"drug_code": drug, "rows_deleted": int(len(df) - len(out)),
                              "patients_affected": int(df.loc[df[code] == drug, pid].nunique())}

    table, pid, sex = spec["patients"]                                          # E4
    target = copy_folder(name, "E4_sex_swapped")
    swapped = swap_sex(RESEARCHERS / name / table, target / table, pid, sex, cohort, rng)
    log["E4_sex_swapped"] = {"patients_changed": swapped}

    table, pid, _, _, _, _, date = spec["lab"]                                   # E5
    df = read_cohort_rows(name, table, pid, cohort)
    shifted = pd.to_datetime(df[date], errors="coerce", format="mixed") + pd.Timedelta(days=365)
    df[date] = shifted.dt.strftime("%Y-%m-%d %H:%M:%S").where(shifted.notna(), df[date])
    if name == "synthea_hypertension":
        df[date] = shifted.dt.strftime("%Y-%m-%d").where(shifted.notna(), df[date])
    write_table(copy_folder(name, "E5_lab_dates_shifted"), table, df)
    log["E5_lab_dates_shifted"] = {"table": table, "days": 365}
    return log


def main():
    os.umask(0o077)                     # copies readable only by their owner
    OUT.mkdir(parents=True, exist_ok=True)
    OUT.chmod(0o700)
    for name in sys.argv[1:] or list(SPEC):
        log = plant(name)
        (OUT / name / "planted.json").write_text(json.dumps(log, indent=1))
        print(name, json.dumps(log))


if __name__ == "__main__":
    main()
