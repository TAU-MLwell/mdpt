"""Stage 3, steps 2 and 6: run MDPT's own generated tests, unchanged, on a dataset (EVALUATION_PLAN.md, section 9).

MDPT's tests are the generated functions in example_results/<disease>/output/pecking_order_<disease>.py (MDPT repository,
not changed: the file is read and executed here). Each function takes one table (data_df) and stores its result in
<function>.explanation. MDPT runs every function on three tables (its data_eval_<disease>.py, through the dftest
package): diagnoses + demography, measurements, drugs. A function that needs columns of another table ends in an
error on that table. Here every function is run on the three tables in the same way, without dftest; a test's result
is taken from the table on which it ran without error.

The three tables are built exactly as in Irena's notebooks (Irena_code_results/test_mimic.ipynb, test_synthea.ipynb):
- MIMIC: diagnoses = DIAGNOSES_ICD + PATIENTS + ADMISSIONS (merged on SUBJECT_ID), lower-case columns; measurements =
  LABEVENTS + PROCEDURES_ICD; drugs = PRESCRIPTIONS.
- Synthea: diagnoses = conditions + patients (on PATIENT), capitalised columns; measurements = observations; drugs =
  medications. (Irena loaded all 12 Synthea parts; only part 1 is available here.)
Scope "full" = the whole database (as in the MDPT paper); scope "researcher" = only the researcher's patients
(cohort.csv of ~/data/researchers/<name>), the same data our system is evaluated on.

Step 2 (reproduction): with --compare, each test's data value is compared with Irena's published results
(Irena_code_results/test_results_*.json).

Usage (from almog_work/):
    .venv/bin/python evaluation/stage3/run_mdpt_tests.py --disease heart_failure --scope full --compare
    .venv/bin/python evaluation/stage3/run_mdpt_tests.py --disease hypertension --scope researcher
Output: data/mdpt_runs/<time>_<disease>_<scope>/results.json (git-ignored: computed from the datasets).
"""
import argparse
import ast
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np  # noqa: F401  (used by MDPT's test functions)
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MDPT = ROOT.parent
OUT = ROOT / "data" / "mdpt_runs"
DISEASES = {
    "heart_failure": {"folder": "Congestive Heart Failure_Massachusetts", "data": "mimic",
                      "researcher": "mimic_heart_failure", "irena": "Congestive_Heart_Failure_Massachusetts"},
    "hypertension": {"folder": "Hypertension_Massachusetts", "data": "synthea",
                     "researcher": "synthea_hypertension", "irena": "Hypertension_Massachusetts"},
}
MIMIC = Path("/mnt/mlwell-data1/datasets/mimicIII_1.4")
SYNTHEA = Path.home() / "data" / "synthea" / "output_1" / "csv"
RESEARCHERS = Path.home() / "data" / "researchers"
VALUE_KEYS = ("data_per", "data_in_range", "data_mean", "mean_incidence", "data_val")


def load_tests(disease: str) -> dict:
    """MDPT's test functions, executed from its generated file (lines 'Filename: ...' are dftest file markers)."""
    folder = MDPT / "example_results" / DISEASES[disease]["folder"] / "output"
    path = next(folder.glob("pecking_order_*.py"))
    source = "\n".join(line for line in path.read_text().splitlines() if not line.startswith("Filename:"))
    namespace: dict = {}
    exec(compile(source, str(path), "exec"), namespace)
    return {name: f for name, f in namespace.items() if name.startswith("dftest_") and callable(f)}


def mimic_tables(patients=None, folder=MIMIC):
    def read(name, **kw):
        df = pd.read_csv(folder / name, low_memory=False, **kw)
        return df[df["SUBJECT_ID"].isin(patients)] if patients is not None else df
    data_df = read("DIAGNOSES_ICD.csv").merge(read("PATIENTS.csv"), how="left", on="SUBJECT_ID")
    data_df = data_df.merge(read("ADMISSIONS.csv"), how="left", on="SUBJECT_ID")
    measurement_df = pd.concat([read("LABEVENTS.csv"), read("PROCEDURES_ICD.csv")], axis=0)
    drug_df = read("PRESCRIPTIONS.csv")
    for df in (data_df, measurement_df, drug_df):
        df.columns = df.columns.str.lower()
    data_df["admittime"] = pd.to_datetime(data_df["admittime"])
    data_df["icd9_code"] = data_df["icd9_code"].astype(str)        # as MDPT's data_eval does
    return {"diagnoses_demography": data_df, "measurements": measurement_df, "drugs": drug_df}


def synthea_tables(patients=None, folder=SYNTHEA):
    def read(name, key="PATIENT", **kw):
        df = pd.read_csv(folder / name, low_memory=False, **kw)
        return df[df[key].isin(patients)] if patients is not None else df
    people = read("patients.csv", key="ID", sep=",", on_bad_lines="skip").rename(columns={"ID": "PATIENT"})
    data_df = read("conditions.csv").merge(people, how="left", on="PATIENT")
    data_df.columns = data_df.columns.str.capitalize()
    data_df = data_df.rename(columns={"Birthdate": "BirthDate"})
    for col in ("Start", "Stop", "BirthDate"):
        data_df[col] = pd.to_datetime(data_df[col], errors="coerce")
    measurement_df, drug_df = read("observations.csv"), read("medications.csv")
    measurement_df.columns = measurement_df.columns.str.capitalize()
    drug_df.columns = drug_df.columns.str.capitalize()
    return {"diagnoses_demography": data_df, "measurements": measurement_df, "drugs": drug_df}


NUMPY_REPR = re.compile(r"np\.(?:float|int)\d*\(([^()]*)\)|np\.(True|False)_")


def parse_explanation(text: str) -> dict:
    """A test's explanation dict. Newer numpy prints numbers as np.float64(43.8); they are turned back into plain
    literals before parsing (the values themselves are unchanged)."""
    if not text:
        return {}
    plain = NUMPY_REPR.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2), text)
    try:
        return ast.literal_eval(plain)
    except (ValueError, SyntaxError):
        return {"explanation": text, "test_flag": "unparsed"}


def run(tests: dict, tables: dict) -> list:
    rows = []
    for name, func in tests.items():
        runs = {}
        for table, df in tables.items():
            func.explanation = ""
            try:
                passed = bool(func(df.copy()))
            except Exception as exc:  # MDPT's functions catch their own errors; this is a safety net
                passed, func.explanation = False, str({"test_flag": "error", "explanation": repr(exc)})
            info = parse_explanation(func.explanation)
            runs[table] = {"passed": passed, "info": info}
        ok = {t: r for t, r in runs.items() if r["info"].get("test_flag") == "ok"}
        table, chosen = next(iter(ok.items())) if ok else (None, None)
        value = next((chosen["info"][k] for k in VALUE_KEYS if chosen and k in chosen["info"]), None)
        rows.append({"test": name, "table": table, "status": "ran" if chosen else "error",
                     "result": ("passed" if chosen["passed"] else "failed") if chosen else "error",
                     "data_value": None if value is None else float(value),
                     "info": {k: v for k, v in (chosen or next(iter(runs.values())))["info"].items()
                              if k != "explanation"},
                     "explanation": (chosen or next(iter(runs.values())))["info"].get("explanation", "")[:300]})
    return rows


def irena_values(disease: str) -> dict:
    """Test name -> data value in Irena's published results (first run without error)."""
    values = {}
    for f in (ROOT / "Irena_code_results").glob(f"test_results_*_{DISEASES[disease]['irena']}.json"):
        for col in json.loads(f.read_text()).values():
            if not isinstance(col, dict):
                continue
            for test in col.values():
                if not isinstance(test, dict) or "test_name" not in test:
                    continue
                info = parse_explanation(test["test_explanation"])
                value = next((info[k] for k in VALUE_KEYS if k in info), None)
                if value is not None and info.get("test_flag", "ok") == "ok":
                    values.setdefault(test["test_name"], {"value": float(value), "result": test.get("result")})
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--disease", choices=list(DISEASES), required=True)
    parser.add_argument("--scope", choices=["full", "researcher"], required=True)
    parser.add_argument("--data-dir", help="researcher folder (default ~/data/researchers/<researcher>)")
    parser.add_argument("--compare", action="store_true", help="compare with Irena's published results")
    args = parser.parse_args()
    d = DISEASES[args.disease]
    patients, folder = None, (MIMIC if d["data"] == "mimic" else SYNTHEA)
    if args.scope == "researcher":
        folder = Path(args.data_dir) if args.data_dir else RESEARCHERS / d["researcher"]
        cohort = pd.read_csv(folder / "cohort.csv", dtype=str)
        ids = set(cohort.iloc[:, 0])
        patients = {int(i) for i in ids} if d["data"] == "mimic" else ids
    tables = (mimic_tables if d["data"] == "mimic" else synthea_tables)(patients, folder)
    tests = load_tests(args.disease)
    rows = run(tests, tables)
    comparison = None
    if args.compare:
        irena = irena_values(args.disease)
        comparison = []
        for r in rows:
            if r["test"] in irena:
                ours, hers = r["data_value"], irena[r["test"]]["value"]
                comparison.append({"test": r["test"], "ours": ours, "irena": hers,
                                   "same": ours is not None and abs(ours - hers) < 1e-6,
                                   "our_result": r["result"], "irena_result": irena[r["test"]]["result"]})
    counts = {k: sum(r["result"] == k for r in rows) for k in ("passed", "failed", "error")}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    label = f"_{Path(args.data_dir).name}" if args.data_dir else ""
    out = OUT / f"{stamp}_{args.disease}_{args.scope}{label}"
    out.mkdir(parents=True)
    (out / "results.json").write_text(json.dumps({"disease": args.disease, "scope": args.scope,
                                                  "patients": None if patients is None else len(patients),
                                                  "tests": len(rows), "counts": counts, "results": rows,
                                                  "comparison_with_irena": comparison}, indent=1, default=str))
    print(f"{args.disease} / {args.scope}: {len(rows)} tests, {counts}")
    if comparison is not None:
        same = sum(c["same"] for c in comparison)
        print(f"compared with Irena's results: {same} of {len(comparison)} identical values")
        for c in comparison:
            if not c["same"]:
                print(f"  DIFF {c['test'][:60]:60} ours {c['ours']} irena {c['irena']}")
    print(f"Output: {out}")


if __name__ == "__main__":
    main()
