"""Review sheets for the final evaluation (PIPELINE_AND_EVALUATION.md, section 4), and the results table.

build: from the frozen pipeline run and database run, writes to evaluation/runs/final_eval/<time>/:
- papers.csv: 25 papers. Almog fills `relevant` (yes/no): can patients like the paper's population be found in
  Synthea? (Fill this first: it does not show the tool's decisions.)
- rows.csv: a random sample (seed 0) of 100 Table-1 rows that the tool did NOT test on Synthea. Almog fills
  `testable` (yes/no): does Synthea record this variable? Missed = testable yes, in a paper marked relevant.
  (Rows the tool did test are covered by failed_tests.csv.)
- failed_tests.csv: a random sample (seed 0) of 100 of the tool's failed tests mixed with MDPT's 16 tests that failed
  with a real value; the source is hidden (key.json). Almog fills `finding`: data / population / tool error.
- synthea_codes.csv: every code in Synthea part 1 (diagnoses, labs, drugs, procedures) to look things up.
- key.json: tool decisions and test sources (not for the reviewer).
summary: reads the filled sheets and writes results.md.

Usage (from almog_work/):
    .venv/bin/python evaluation/synthea_eval/review_sheets.py build
    .venv/bin/python evaluation/synthea_eval/review_sheets.py summary --run evaluation/runs/final_eval/<time>
"""
import argparse
import ast
import csv
import json
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hospital_db"))

PIPELINE_RUN = ROOT / "data" / "pipeline_runs" / "20261128T130939Z_final_eval"
DATABASE_RUN = ROOT / "data" / "database_runs" / "20261128T132157Z_final_eval"
MDPT_RESULTS = ROOT / "Irena_code_results"
OUT_DIR = ROOT / "evaluation" / "runs" / "final_eval"
SAMPLE_SIZE, SEED = 100, 0
GENERIC = {"dftest_check_data_types", "dftest_calculate_age_distribution", "dftest_check_incidence"}


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with open(path, encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def mdpt_tests():
    """Irena's 81 hypertension tests on Synthea, classified: passed / zero (could not run) / failed / generic."""
    tests = {}
    for f in sorted(MDPT_RESULTS.glob("test_results_*_Hypertension_Massachusetts.json")):
        for column in json.loads(f.read_text()).values():
            if not isinstance(column, dict):
                continue
            for t in column.values():
                if not (isinstance(t, dict) and "test_name" in t):
                    continue
                try:
                    e = ast.literal_eval(t["test_explanation"])
                except (ValueError, SyntaxError):
                    e = {}
                value = e.get("data_per", e.get("data_in_range"))
                old = tests.get(t["test_name"])
                if old is None or (old["value"] in (None, 0, 0.0) and value not in (None, 0, 0.0)):
                    tests[t["test_name"]] = {"name": t["test_name"], "passed": bool(t["result"]), "value": value,
                                             "expected": e.get("expected_value", e.get("range_low")),
                                             "explanation": e.get("explanation", "")}
    for t in tests.values():
        t["class"] = ("generic" if t["name"] in GENERIC else "passed" if t["passed"]
                      else "zero" if t["value"] in (None, 0, 0.0) else "failed")
    return list(tests.values())


def build(args):
    from synthea_db import SyntheaDB
    out = OUT_DIR / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True)
    db = SyntheaDB()
    descriptions = {}
    code_rows = []
    for kind in ("condition", "measurement", "drug", "procedure"):
        for r in db.code_list(kind).itertuples(index=False):
            descriptions[str(r.CODE)] = r.DESCRIPTION
            code_rows.append({"kind": kind, "code": r.CODE, "description": r.DESCRIPTION,
                              "units": getattr(r, "UNITS", ""), "patients": r.patients})
    write_csv(out / "synthea_codes.csv", code_rows, ["kind", "code", "description", "units", "patients"])

    papers, rows, ours, key = [], [], [], {"papers": {}, "tests": {}}
    for f in sorted((PIPELINE_RUN / "papers").glob("*.json")):
        paper = json.loads(f.read_text())
        decision = json.loads((DATABASE_RUN / "papers" / f.name).read_text())
        pmcid = paper["pmcid"]
        link = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"
        sentences = (paper.get("population") or {}).get("population_text") or []
        papers.append({"index": len(papers), "pmcid": pmcid, "link": link, "title": paper["paper"].get("title", ""),
                       "population": "\n".join(f"[{i + 1}] {s}" for i, s in enumerate(sentences)),
                       "relevant": "", "note": ""})
        key["papers"][pmcid] = {"tool_relevant": decision["relevant"], "n_patients": decision["n_patients"],
                                "reason": decision["reason"], "group": paper["paper"].get("group")}
        ran = {t["row"] for t in decision["tests"] if t["result"] in ("passed", "failed")}
        for row_key in dict.fromkeys(f"{r.get('row_group') or ''} || {r.get('row_label') or ''}"
                                     for r in paper["rules"] if r.get("stat_type") != "statistic"):
            group, label = row_key.split(" || ")
            rows.append({"index": len(rows), "pmcid": pmcid, "row": f"{group}: {label}" if group else label,
                         "tool_tested": "yes" if row_key in ran else "no", "testable": "", "note": ""})
        for t in decision["tests"]:
            if t["result"] == "failed":
                ours.append({**t, "pmcid": pmcid})
    write_csv(out / "papers.csv", papers, ["index", "pmcid", "link", "title", "population", "relevant", "note"])
    untested = [r for r in rows if r["tool_tested"] == "no"]
    key["rows"] = {"total": len(rows), "tested": len(rows) - len(untested), "untested": len(untested)}
    random.Random(SEED).shuffle(untested)
    row_sample = [{**r, "index": i} for i, r in enumerate(untested[:SAMPLE_SIZE])]
    write_csv(out / "rows.csv", row_sample, ["index", "pmcid", "row", "testable", "note"])

    random.Random(SEED).shuffle(ours)
    sample = ours[:SAMPLE_SIZE]
    mdpt = mdpt_tests()
    items = [("ours", t) for t in sample] + [("mdpt", t) for t in mdpt if t["class"] == "failed"]
    random.Random(SEED + 1).shuffle(items)
    failed_rows = []
    for i, (source, t) in enumerate(items):
        if source == "ours":
            expected = f"{t['range'][0]} to {t['range'][1]}" if t.get("range") else f"{t['expected']}%"
            value = f"{t.get('data_value')}% in range (mean {t.get('data_mean_latest')})" if t.get("range") \
                else f"{t.get('data_value')}%"
            codes = "; ".join(f"{c} = {descriptions.get(str(c), '?')}" for c in t.get("db_codes") or []) or \
                ("sex / age from the patients table" if t["kind"] == "demographic" else "")
            failed_rows.append({"index": i, "pmcid": t["pmcid"], "link": f"https://pmc.ncbi.nlm.nih.gov/articles/{t['pmcid']}/",
                                "test": f"{t['row'].replace(' || ', ': ').strip(': ')} [column: {t['column']}]",
                                "paper_value": expected, "synthea_value": value, "synthea_codes": codes,
                                "patients": t.get("n_tested", t.get("n_patients")), "finding": "", "note": ""})
        else:
            failed_rows.append({"index": i, "pmcid": "", "link": "", "test": t["name"].replace("dftest_", "").replace("_", " "),
                                "paper_value": f"{t['expected']}", "synthea_value": f"{t['value']}",
                                "synthea_codes": "(MDPT's own codes)", "patients": "", "finding": "", "note": ""})
        key["tests"][i] = {"source": source, "rule_id": t.get("rule_id"), "name": t.get("name")}
    write_csv(out / "failed_tests.csv", failed_rows,
              ["index", "pmcid", "link", "test", "paper_value", "synthea_value", "synthea_codes", "patients",
               "finding", "note"])
    key["mdpt_classes"] = dict(Counter(t["class"] for t in mdpt))
    key["our_results"] = {"failed_total": len(ours), "sample": len(sample)}
    (out / "key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False))
    (out / "config.json").write_text(json.dumps({"pipeline_run": str(PIPELINE_RUN), "database_run": str(DATABASE_RUN),
                                                 "mdpt_results": str(MDPT_RESULTS), "sample_size": SAMPLE_SIZE,
                                                 "seed": SEED}, indent=2))
    print(f"papers {len(papers)}, rows {len(row_sample)} of {len(untested)} untested, failed tests {len(failed_rows)} -> {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    p = sub.add_parser("summary")
    p.add_argument("--run", required=True)
    args = parser.parse_args()
    {"build": build}.get(args.command, lambda a: sys.exit("summary: written after the review"))(args)


if __name__ == "__main__":
    main()
