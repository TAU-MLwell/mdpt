"""Runner: execute a generated test file on a researcher's dataset, inside the data environment.

This is the only part of the system that reads patient data, and it returns only aggregate numbers (shares, means,
counts, the most common unit), never patient rows. It is generic: table and column names come from the data
profile's roles, and --data-dir holds one CSV file per table.

The dataset IS the researcher's population. Every patient has an index date: the date they entered that population
(roles.index, e.g. the first diagnosis of the defining condition), or a fixed date / first event for profiles without
an index table. Baseline values are taken around it, because Table 1 describes patients at the start of a study:
- age: on the index date (capped at roles.age.cap);
- conditions and procedures: recorded up to one day after the index date (history at baseline);
- drugs: prescribed from 365 days before to 30 days after the index date;
- labs and vital signs: the value closest in time to the index date, from 365 days before to 30 days after (several
  values at exactly that time are averaged).
Events without any date (no date column and no encounter date) are used as they are, and the result says so.

Pass/fail (MDPT's thresholds):
- percentages (diagnoses, drugs, procedures, sex, age or measurement categories), MDPT's rule:
  SMD = (p_data - p_exp) / sqrt((p_data (100 - p_data) + p_exp (100 - p_exp)) / 2);
  passed if |SMD| < 0.2 and 0.85 <= p_data / p_exp <= 1.15;
- means (labs, vital signs, age): SMD = (mean_data - mean_paper) / sqrt((sd_data^2 + sd_paper^2) / 2);
  passed if |SMD| < 0.2 (MDPT's SMD threshold; MDPT's paper compares continuous variables by SMD / Welch's t-test).
  The share of patients inside mean ± 1.96 SD is reported too, as information.
Units: the paper's unit (from the Table-1 row) is converted to the dataset's most common unit (common/units.py). If
no conversion is known, the test is "inconclusive: unit mismatch". If the paper prints no unit, values are compared
as they are and the result says so; if the means then differ more than 5x, the test is "inconclusive: possible unit
mismatch".
Measurement tests need at least MIN_TESTED patients with a value; a dataset smaller than MIN_PATIENTS gives only
inconclusive results.

Usage (from almog_work/):
    .venv/bin/python runner/run_tests.py --generated data/generated/<run> \
        --profile data_profile/profiles/mimic_heart_failure.json --data-dir ~/data/researchers/mimic_heart_failure \
        --label test
"""
import argparse
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
for sub in ("data_profile", "common"):
    sys.path.insert(0, str(ROOT / sub))
from data_profile import load_profile  # noqa: E402
from units import canonical, conversion  # noqa: E402

OUT_DIR = ROOT / "data" / "runner_results"
MIN_PATIENTS, MIN_TESTED = 50, 10
MAX_UNSTATED_RATIO = 5.0   # paper prints no unit and the means differ more than 5x -> possible unit mismatch
STRICT_PARSE_MAX_BYTES = 200_000_000
HISTORY_AFTER = pd.Timedelta(days=1)
WINDOW_BEFORE, WINDOW_AFTER = pd.Timedelta(days=365), pd.Timedelta(days=30)


# ---------- reading tables ----------

def table_path(data_dir: Path, table: str) -> Path:
    exact = data_dir / f"{table}.csv"
    if exact.exists():
        return exact
    for p in data_dir.glob("*.csv"):
        if p.stem.lower() == table.lower():
            return p
    raise FileNotFoundError(f"no CSV for table '{table}' in {data_dir}")


def read_table(path: Path, columns: List[str], keep: Optional[Dict[str, set]] = None) -> pd.DataFrame:
    """Read the needed columns as text. Small files are parsed strictly (rows with the wrong number of fields are
    skipped: pandas misreads Synthea's patients file); large files are read in chunks, keeping only rows whose
    column value is in keep[column]."""
    columns = list(dict.fromkeys(c for c in columns if c))
    if path.stat().st_size <= STRICT_PARSE_MAX_BYTES:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            index = {h: i for i, h in enumerate(header)}
            idx = [index[c] for c in columns]
            rows = [[r[i] for i in idx] for r in reader if len(r) == len(header)]
        df = pd.DataFrame(rows, columns=columns)
    else:
        parts = []
        for chunk in pd.read_csv(path, usecols=columns, dtype=str, chunksize=2_000_000, on_bad_lines="skip"):
            for column, values in (keep or {}).items():
                chunk = chunk[chunk[column].isin(values)]
            parts.append(chunk)
        df = pd.concat(parts) if parts else pd.DataFrame(columns=columns)
    df = df.fillna("")
    for column, values in (keep or {}).items():
        df = df[df[column].isin(values)]
    return df


def to_date(series: pd.Series) -> pd.Series:
    """Full timestamps (date and, where the data has it, time of day)."""
    return pd.to_datetime(series.astype(str).replace({"": None, "nan": None}), errors="coerce", format="mixed")


# ---------- the dataset ----------

class Dataset:
    def __init__(self, profile: Dict[str, Any], data_dir: Path):
        self.profile, self.data_dir, self.roles = profile, Path(data_dir), profile["roles"]
        self.patients = self._patients()          # index: pid; columns: sex, age, index_date
        self._events: Dict[str, pd.DataFrame] = {}
        self._encounter_dates: Optional[pd.Series] = None

    def _patients(self) -> pd.DataFrame:
        r, age = self.roles["patients"], self.roles["age"]
        df = read_table(table_path(self.data_dir, r["table"]),
                        [r["patient_id"], r["sex"], r.get("birth_date"), r.get("death_date")])
        df = df.rename(columns={r["patient_id"]: "pid", r["sex"]: "sex"})
        values = r.get("sex_values") or {"female": "F", "male": "M"}
        df["sex"] = df["sex"].map({values["female"]: "female", values["male"]: "male"})
        df["birth"] = to_date(df[r["birth_date"]]) if r.get("birth_date") else pd.NaT
        if "index" in self.roles:
            ix = self.roles["index"]
            idx = read_table(table_path(self.data_dir, ix["table"]), [ix["patient_id"], ix["date"]])
            first = to_date(idx[ix["date"]]).groupby(idx[ix["patient_id"]]).min()
            df = df[df["pid"].isin(first.index)]
            df["index_date"] = df["pid"].map(first)
        elif age["reference"] == "fixed_date":
            df["index_date"] = pd.Timestamp(age["date"])
            if age.get("alive_only") and r.get("death_date"):
                death = to_date(df[r["death_date"]])
                df = df[death.isna() | (death > df["index_date"])]
        else:
            events = read_table(table_path(self.data_dir, age["table"]), [age["patient_id"], age["date"]])
            first = to_date(events[age["date"]]).groupby(events[age["patient_id"]]).min()
            df["index_date"] = df["pid"].map(first)
        df = df[df["index_date"].notna() & df["birth"].notna() & (df["birth"] <= df["index_date"])]
        df["age"] = (df["index_date"] - df["birth"]).dt.days / 365.25
        if age.get("cap") is not None:
            df.loc[df["age"] > float(age["cap"]), "age"] = float(age["cap"])
        return df.set_index("pid")[["sex", "age", "index_date"]]

    def load(self, needed: Dict[str, set]) -> None:
        """Read each domain table ONCE, keeping only rows with the needed codes (large tables are read in chunks)."""
        for domain, codes in needed.items():
            if domain in self.roles and codes:
                self._events[domain] = self._read_events(domain, codes)

    def events(self, domain: str, codes: Iterable[str]) -> pd.DataFrame:
        """Rows of a domain table with one of the codes: pid, code, (value, unit), date (NaT if unknown)."""
        codes = {str(c) for c in codes}
        df = self._events[domain] if domain in self._events else self._read_events(domain, codes)
        return df[df["code"].isin(codes)]

    def _encounter_date(self) -> pd.Series:
        if self._encounter_dates is None:
            e = self.profile["encounters"]
            df = read_table(table_path(self.data_dir, e["table"]), [e["id"], e["date"]])
            self._encounter_dates = to_date(df[e["date"]]).groupby(df[e["id"]]).min()
        return self._encounter_dates

    def _read_events(self, domain: str, codes: Iterable[str]) -> pd.DataFrame:
        r = self.roles[domain]
        cols = [r["patient_id"], r["code"], r.get("value"), r.get("unit"), r.get("date"), r.get("encounter")]
        df = read_table(table_path(self.data_dir, r["table"]), cols, keep={r["code"]: {str(c) for c in codes}})
        df = df[df[r["patient_id"]].isin(self.patients.index)]
        out = pd.DataFrame({"pid": df[r["patient_id"]], "code": df[r["code"]]})
        if r.get("value"):
            out["value"] = pd.to_numeric(df[r["value"]], errors="coerce")
        if r.get("unit"):
            out["unit"] = df[r["unit"]]
        if r.get("date"):
            out["date"] = to_date(df[r["date"]])
        elif r.get("encounter") and self.profile.get("encounters"):
            out["date"] = df[r["encounter"]].map(self._encounter_date())
        else:
            out["date"] = pd.NaT
        return out


# ---------- baseline windows ----------

def baseline(events: pd.DataFrame, patients: pd.DataFrame, kind: str) -> pd.DataFrame:
    """Events at baseline, relative to each patient's index date. kind: history | window | closest."""
    events = events[events["pid"].isin(patients.index)].copy()
    if events.empty or events["date"].isna().all():
        return events                                     # no dates: used as they are
    events["offset"] = events["date"] - events["pid"].map(patients["index_date"])
    if kind == "history":
        return events[events["offset"] <= HISTORY_AFTER]
    events = events[(events["offset"] >= -WINDOW_BEFORE) & (events["offset"] <= WINDOW_AFTER)]
    if kind == "window":
        return events
    # closest: each patient's value(s) at the smallest distance from the index date; several values at exactly that
    # time are averaged, so the result does not depend on row order
    events = events[events["value"].notna()].assign(distance=lambda d: d["offset"].abs())
    events = events[events["distance"] == events.groupby("pid")["distance"].transform("min")]
    agg = {"value": ("value", "mean"), "date": ("date", "first")}
    if "unit" in events:
        agg["unit"] = ("unit", "first")
    return events.groupby("pid", as_index=False).agg(**agg)


# ---------- statistics ----------

def percentage_result(p_data: float, p_exp: float) -> Dict[str, Any]:
    denom = math.sqrt((p_data * (100 - p_data) + p_exp * (100 - p_exp)) / 2)
    smd = (p_data - p_exp) / denom if denom else 0.0
    ratio = p_data / p_exp if p_exp else None
    passed = abs(smd) < 0.2 and ratio is not None and 0.85 <= ratio <= 1.15
    return {"data_value": round(p_data, 2), "smd": round(smd, 3), "ratio": round(ratio, 3) if ratio else None,
            "result": "passed" if passed else "failed"}


def mean_result(values: pd.Series, mean: float, sd: Optional[float]) -> Dict[str, Any]:
    data_mean, data_sd = float(values.mean()), float(values.std(ddof=1)) if len(values) > 1 else 0.0
    out = {"data_value": round(data_mean, 3), "data_sd": round(data_sd, 3)}
    if sd is None:
        return {**out, "result": "inconclusive", "reason": "the paper gives no SD"}
    pooled = math.sqrt((data_sd ** 2 + sd ** 2) / 2)
    smd = (data_mean - mean) / pooled if pooled else 0.0
    out.update(smd=round(smd, 3), share_in_range=round(100 * float(values.between(mean - 1.96 * sd,
                                                                                    mean + 1.96 * sd).mean()), 2))
    return {**out, "result": "passed" if abs(smd) < 0.2 else "failed"}


def in_category(values: pd.Series, c: Dict[str, Any]) -> pd.Series:
    ok = pd.Series(True, index=values.index)
    if "min" in c:
        ok &= values >= c["min"] if c.get("min_inclusive", True) else values > c["min"]
    if "max" in c:
        ok &= values <= c["max"] if c.get("max_inclusive", True) else values < c["max"]
    return ok


def convert_test(test: Dict[str, Any], data_unit: Optional[str]) -> Optional[Dict[str, Any]]:
    """The paper's expected mean / SD / category limits in the dataset's unit, or None if they cannot be converted."""
    paper_unit = test.get("paper_unit")
    if not paper_unit or not data_unit or paper_unit == data_unit:
        note = ("same unit" if paper_unit and paper_unit == data_unit else
                "the paper prints no unit" if not paper_unit else "the dataset gives no unit")
        return {"expected": test["expected"], "expected_sd": test.get("expected_sd"),
                "category": test.get("category"), "unit_note": note}
    factor = conversion(paper_unit, data_unit, test.get("concept") or test.get("row") or "")
    if factor is None:
        return None
    slope, intercept = factor
    category = None
    if test.get("category"):
        category = dict(test["category"])
        for key in ("min", "max"):
            if key in category:
                category[key] = slope * category[key] + intercept
    sd = test.get("expected_sd")
    return {"expected": slope * test["expected"] + intercept if test["expected"] is not None else None,
            "expected_sd": abs(slope) * sd if sd is not None else None, "category": category,
            "unit_note": f"converted {paper_unit} -> {data_unit}"}


# ---------- running ----------

def run_test(ds: Dataset, test: Dict[str, Any], patients: pd.DataFrame) -> Dict[str, Any]:
    out = {k: test.get(k) for k in ("test_id", "row", "column", "kind", "target", "comparison", "expected",
                                    "expected_sd", "expected_n", "paper_unit", "codes_how")}
    out["n_patients"] = len(patients)
    if test["status"] != "testable":
        return {**out, "result": "not_testable", "reason": test["reason"]}
    target = test["target"]
    if target in ("diagnoses", "drugs", "procedures"):
        if target not in ds.roles:
            return {**out, "result": "inconclusive", "reason": f"dataset has no {target} table"}
        events = baseline(ds.events(target, test["codes"]), patients, "window" if target == "drugs" else "history")
        out["dates"] = ("no matching events" if events.empty else
                        "unknown" if events["date"].isna().all() else "baseline window")
        share = 100 * events["pid"].nunique() / len(patients)
        return {**out, **percentage_result(share, test["expected"])}
    if target == "sex":
        return {**out, **percentage_result(100 * (patients["sex"] == test["sex"]).mean(), test["expected"])}
    if target == "age_mean":
        return {**out, **mean_result(patients["age"], test["expected"], test.get("expected_sd"))}
    if target == "age_category":
        return {**out, **percentage_result(100 * in_category(patients["age"], test["category"]).mean(),
                                           test["expected"])}
    if target in ("labs", "labs_category", "vitals", "vitals_category"):
        domain = target.replace("_category", "")
        if domain not in ds.roles:
            return {**out, "result": "inconclusive", "reason": f"dataset has no {domain} table"}
        events = baseline(ds.events(domain, test["codes"]), patients, "closest")
        events = events[events["value"].notna()]
        data_unit = canonical(events["unit"].mode().iat[0]) if "unit" in events and len(events) else None
        out.update(n_tested=int(events["pid"].nunique()),
                   coverage=round(100 * events["pid"].nunique() / len(patients), 1), data_unit=data_unit)
        if out["n_tested"] < MIN_TESTED:
            return {**out, "result": "inconclusive", "reason": f"fewer than {MIN_TESTED} patients with a value"}
        expected = convert_test(test, data_unit)
        if expected is None:
            return {**out, "result": "inconclusive",
                    "reason": f"unit mismatch: paper {test.get('paper_unit')} vs dataset {data_unit}"}
        out.update(unit_note=expected["unit_note"], expected_in_data_unit=expected["expected"])
        values = events.set_index("pid")["value"]
        if not test.get("paper_unit") and expected["expected"] and values.mean() and not target.endswith("_category"):
            ratio = abs(float(values.mean()) / expected["expected"])
            if ratio > MAX_UNSTATED_RATIO or ratio < 1 / MAX_UNSTATED_RATIO:
                return {**out, "result": "inconclusive",
                        "reason": f"possible unit mismatch: the paper prints no unit and the means differ {ratio:.1f}x"}
        if target.endswith("_category"):
            return {**out, **percentage_result(100 * in_category(values, expected["category"]).mean(),
                                               test["expected"])}
        return {**out, **mean_result(values, expected["expected"], expected["expected_sd"])}
    return {**out, "result": "inconclusive", "reason": f"unknown target {target}"}


def run_paper(ds: Dataset, paper: Dict[str, Any]) -> Dict[str, Any]:
    out = {"pmcid": paper["pmcid"], "generator_status": paper["status"], "status": "", "tests": []}
    if paper["status"] != "compatible":
        return {**out, "status": "not_used", "reason": paper.get("reason", "")}
    patients = ds.patients
    if len(patients) < MIN_PATIENTS:
        out.update(status="too_few_patients", reason=f"{len(patients)} patients in the dataset (< {MIN_PATIENTS})")
        out["tests"] = [{"test_id": t["test_id"], "result": "inconclusive" if t["status"] == "testable"
                         else "not_testable", "reason": "too few patients"} for t in paper["tests"]]
        return out
    out["status"] = "tested"
    out["tests"] = [run_test(ds, t, patients) for t in paper["tests"]]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--generated", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--label", default="run")
    args = parser.parse_args()
    profile = load_profile(args.profile)
    ds = Dataset(profile, Path(args.data_dir).expanduser())
    out = OUT_DIR / f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{profile['name']}_{args.label}"
    (out / "papers").mkdir(parents=True)
    (out / "config.json").write_text(json.dumps({
        "generated": args.generated, "profile": args.profile, "data_dir": args.data_dir,
        "min_patients": MIN_PATIENTS, "min_tested": MIN_TESTED, "patients_in_dataset": len(ds.patients),
        "windows": {"history_after_days": 1, "before_days": 365, "after_days": 30}}, indent=2))
    papers = [json.loads(f.read_text()) for f in sorted(Path(args.generated, "papers").glob("*.json"))]
    needed: Dict[str, set] = {}
    for paper in papers:
        for test in paper.get("tests") or []:
            if test["status"] == "testable" and test["codes"]:
                needed.setdefault(test["target"].replace("_category", ""), set()).update(test["codes"])
    ds.load(needed)
    summary = []
    for paper in papers:
        result = run_paper(ds, paper)
        (out / "papers" / f"{paper['pmcid']}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False,
                                                                         default=str))
        counts = {k: sum(t["result"] == k for t in result["tests"])
                  for k in ("passed", "failed", "inconclusive", "not_testable")}
        line = {"pmcid": result["pmcid"], "status": result["status"], "n_patients": len(ds.patients), **counts}
        print(line, flush=True)
        summary.append(line)
    if summary:
        with open(out / "summary.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
            writer.writeheader()
            writer.writerows(summary)
    print(f"\nOutput: {out}")


if __name__ == "__main__":
    main()
