"""Acceptance check 1 (stage 2): a "paper" whose Table-1 values are computed from the dataset itself.

The expected values are computed by the independent implementation (independent.py), written as a generated test file
(the generator's output format, with fixed codes), and run by the real runner. Pass criterion, fixed in advance:
EVERY test passes, and the runner's number equals the independent number up to the runner's rounding (2 decimals for
shares, 3 for means).

Covers every test type: sex share, age mean, age category, diagnoses, procedures, drugs, lab mean, lab category and
(for MIMIC) vital-sign mean.

Unit rows (end-to-end unit conversion): a few lab means are written into the paper in ANOTHER unit than the dataset's,
converted with PUBLISHED factors, not with common/units.py (MSD Manuals SI table: cholesterol mg/dL x 0.02586 = mmol/L,
creatinine mg/dL x 88.4 = umol/L; NGSP: IFCC mmol/mol = 10.93 x NGSP % - 23.50). The runner must detect the dataset's
unit, convert the paper's mean and SD back with its own factors, and pass. Extra criteria for these rows: the runner
reports a conversion, and its converted expected mean is within 0.5% of the independent mean (the published factors
are rounded).

Usage (from almog_work/): .venv/bin/python evaluation/acceptance/known_answer.py [synthea_hypertension] [mimic_heart_failure]
Output: data/acceptance/<time>_known_answer_<researcher>/report.json (git-ignored: like every result computed from
the datasets, it stays out of the repository).
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from independent import Independent, mean_sd  # noqa: E402

OUT = ROOT / "data" / "acceptance"
PROFILES = {"synthea_hypertension": ROOT / "data_profile" / "profiles" / "synthea_hypertension.json",
            "mimic_heart_failure": ROOT / "data_profile" / "profiles" / "mimic_heart_failure.json"}


def most_common_code(ind: Independent, table: str, pid: str, code: str, date: str = None) -> str:
    """The code recorded for the most patients; with a date column, only records inside the drug window (365 days
    before to 30 days after the index date), so the expected share is not 0%."""
    counts = pd.Series(dtype=int)
    columns = [pid, code] + ([date] if date else [])
    for chunk in pd.read_csv(ind.folder / table, usecols=columns, dtype=str, chunksize=3_000_000):
        chunk = chunk[chunk[pid].isin(ind.people.index) & chunk[code].notna() & (chunk[code] != "0")]
        if date:
            offset = pd.to_datetime(chunk[date], errors="coerce", format="mixed") - chunk[pid].map(ind.people["index_date"])
            chunk = chunk[(offset >= -pd.Timedelta(days=365)) & (offset <= pd.Timedelta(days=30))]
        counts = counts.add(chunk.drop_duplicates([pid, code])[code].value_counts(), fill_value=0)
    return str(counts.idxmax())


def specs(name: str, ind: Independent):
    """(row name, target, codes, extra) for every test of the known-answer paper."""
    if name == "synthea_hypertension":
        return [
            ("Diabetes", "diagnoses", ["44054006"], {}),
            ("Coronary heart disease", "diagnoses", ["53741008"], {}),
            ("Most common procedure", "procedures", [most_common_code(ind, "procedures.csv", "PATIENT", "CODE")], {}),
            ("Most common drug", "drugs", [most_common_code(ind, "medications.csv", "PATIENT", "CODE", "START")], {}),
            ("Body mass index", "labs", ["39156-5"], {}),
            ("Systolic blood pressure", "labs", ["8480-6"], {}),
            ("HbA1c", "labs", ["4548-4"], {}),
            ("Total cholesterol", "labs", ["2093-3"], {}),
            ("Body mass index >= 30", "labs_category", ["39156-5"], {"category": {"min": 30.0, "min_inclusive": True}}),
        ]
    dx = pd.read_csv(ind.folder / "D_ICD_DIAGNOSES.csv", usecols=["ICD9_CODE"], dtype=str)["ICD9_CODE"]
    return [
        ("Diabetes mellitus", "diagnoses", sorted(dx[dx.str.startswith("250")]), {}),
        ("Atrial fibrillation", "diagnoses", ["42731"], {}),
        ("Most common procedure", "procedures",
         [most_common_code(ind, "PROCEDURES_ICD.csv", "SUBJECT_ID", "ICD9_CODE")], {}),
        ("Most common drug", "drugs", [most_common_code(ind, "PRESCRIPTIONS.csv", "SUBJECT_ID", "NDC", "STARTDATE")], {}),
        ("Creatinine", "labs", ["50912"], {}),
        ("Hemoglobin", "labs", ["51222"], {}),
        ("Creatinine > 1.5", "labs_category", ["50912"], {"category": {"min": 1.5, "min_inclusive": False}}),
        ("Heart rate", "vitals", ["211", "220045"], {}),
        ("Systolic blood pressure", "vitals", ["51", "442", "455", "6701", "220050", "220179", "225309"], {}),
    ]


# (row, target, codes, dataset unit, paper unit, published conversion dataset unit -> paper unit as (slope, intercept))
UNIT_ROWS = {
    "synthea_hypertension": [("Total cholesterol", "labs", ["2093-3"], "mg/dl", "mmol/l", (0.02586, 0.0)),
                             ("HbA1c", "labs", ["4548-4"], "%", "mmol/mol", (10.93, -23.50))],
    "mimic_heart_failure": [("Creatinine", "labs", ["50912"], "mg/dl", "umol/l", (88.4, 0.0))],
}


def build(name: str):
    ind = Independent(name)
    tests, expected = [], {}

    def add(row, target, comparison, value, codes=(), paper_unit=None, data_mean=None, **extra):
        test_id = f"KNOWN:{len(tests)}"
        tests.append({"test_id": test_id, "pmcid": "KNOWN", "row": row, "kind": "known", "concept": row,
                      "column": "computed from the dataset", "columns_used": [], "comparison": comparison,
                      "expected": value["mean"] if comparison == "mean" else value,
                      "expected_sd": value.get("sd") if comparison == "mean" else None,
                      "expected_n": value.get("n") if comparison == "mean" else None,
                      "category": extra.get("category"), "paper_unit": paper_unit, "value_text": "", "source": [],
                      "codes": list(codes), "code_names": [], "codes_how": "fixed", "target": target,
                      "sex": extra.get("sex"), "status": "testable", "reason": ""})
        expected[test_id] = data_mean if data_mean is not None else value["mean"] if comparison == "mean" else value

    add("Female", "sex", "percentage", ind.share_female(), sex="female")
    add("Age", "age_mean", "mean", mean_sd(ind.ages()))
    add("Age >= 65", "age_category", "percentage", 100.0 * (ind.ages() >= 65).mean(),
        category={"min": 65.0, "min_inclusive": True})
    for row, target, codes, extra in specs(name, ind):
        if target in ("diagnoses", "procedures", "drugs"):
            add(row, target, "percentage", ind.share_with_codes(target, codes), codes)
        elif target.endswith("_category"):
            values = ind.closest_values(target.replace("_category", ""), codes)
            lo = extra["category"]["min"]
            share = 100.0 * ((values > lo) if not extra["category"]["min_inclusive"] else (values >= lo)).mean()
            add(row, target, "percentage", share, codes, category=extra["category"])
        else:
            add(row, target, "mean", mean_sd(ind.closest_values(target, codes)), codes)
    for row, target, codes, _, paper_unit, (slope, intercept) in UNIT_ROWS[name]:
        data = mean_sd(ind.closest_values(target, codes))
        in_paper_unit = {"mean": slope * data["mean"] + intercept, "sd": abs(slope) * data["sd"], "n": data["n"]}
        add(f"{row} ({paper_unit})", target, "mean", in_paper_unit, codes, paper_unit=paper_unit,
            data_mean=data["mean"])
    return ind, tests, expected


def main():
    names = sys.argv[1:] or list(PROFILES)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for name in names:
        ind, tests, expected = build(name)
        out = OUT / f"{stamp}_known_answer_{name}"
        (out / "generated" / "papers").mkdir(parents=True)
        (out / "generated" / "papers" / "KNOWN.json").write_text(json.dumps(
            {"pmcid": "KNOWN", "title": "known-answer paper", "status": "compatible", "reason": "acceptance check",
             "relevance": {}, "tests": tests}, indent=1, default=str))
        run = subprocess.run([sys.executable, str(ROOT / "runner" / "run_tests.py"), "--generated",
                              str(out / "generated"), "--profile", str(PROFILES[name]), "--data-dir",
                              str(ind.folder), "--label", f"known_answer_{name}"],
                             capture_output=True, text=True, cwd=ROOT)
        result_dir = Path(re.search(r"Output: (\S+)", run.stdout).group(1))
        results = json.loads((result_dir / "papers" / "KNOWN.json").read_text())["tests"]
        rows, ok = [], True
        for r in results:
            exp = expected[r["test_id"]]
            got = r.get("data_value")
            diff = abs(float(got) - exp) if got is not None else None
            tolerance = 0.0051 if r["comparison"] == "percentage" else 0.00051   # runner rounds to 2 / 3 decimals
            good = r["result"] == "passed" and diff is not None and diff <= tolerance
            row = {"test": r["row"], "target": r["target"], "independent": round(exp, 6), "runner": got,
                   "difference": diff, "smd": r.get("smd"), "result": r["result"]}
            if r.get("paper_unit"):          # unit row: the runner must convert, and land within 0.5% of the truth
                back = r.get("expected_in_data_unit")
                row.update(unit_note=r.get("unit_note"), converted_expected=back,
                           conversion_error=abs(back / exp - 1) if back else None)
                good &= str(r.get("unit_note") or "").startswith("converted") and back is not None \
                    and abs(back / exp - 1) < 0.005
            ok &= good
            rows.append({**row, "check": "OK" if good else "FAIL"})
        report = {"researcher": name, "patients": len(ind.people), "all_passed": ok, "tests": rows,
                  "runner_output": str(result_dir)}
        (out / "report.json").write_text(json.dumps(report, indent=1, default=str))
        print(f"\n== {name}: {len(ind.people)} patients, {'ALL PASSED' if ok else 'FAILURES'}")
        for r in rows:
            print(f"  {r['check']:4} {r['result']:8} {r['test'][:28]:28} independent {r['independent']:>12} "
                  f"runner {r['runner']!s:>12} smd {r['smd']}"
                  + (f"  [{r['unit_note']}; expected back in data unit {r['converted_expected']:.4f}, "
                     f"error {100 * r['conversion_error']:.3f}%]" if r.get("unit_note") else ""))


if __name__ == "__main__":
    main()
