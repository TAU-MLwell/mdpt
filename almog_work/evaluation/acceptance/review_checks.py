"""Acceptance check 3 (stage 2): the section-3.9 problems must not come back.

Reads a generator output folder and the matching runner output folder, and checks, for every test:
1. means are tested by SMD (every mean test that ran reports an SMD);
2. units: every lab / vital-sign test that ran says how its unit was handled (same unit, converted, or not stated),
   and no test compares two different known units without converting them;
3. no outcome, complication or follow-up row is tested;
4. one test per Table-1 row (columns are the total or combined, never tested one by one);
5. no percentage test has an expected value of 0%;
6. no newborn code was chosen for an adult population (adult = the paper's age_min >= 18);
7. every lab / vital-sign test reports its coverage (share of patients with a value).
Pass criterion, fixed in advance: no violation.

Usage (from almog_work/):
    .venv/bin/python evaluation/acceptance/review_checks.py --generated data/generated/<run> --results data/runner_results/<run>
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "generator"), str(ROOT / "data_profile"), str(ROOT / "common"), str(ROOT / "rule_db")]
from codes import NEWBORN, NEWBORN_ICD9  # noqa: E402
from generate import OUTCOME_ROW  # noqa: E402

MEASUREMENTS = ("labs", "vitals", "labs_category", "vitals_category")


def check(generated: Path, results: Path):
    violations, counts = [], Counter()
    for f in sorted((generated / "papers").glob("*.json")):
        paper = json.loads(f.read_text())
        res = {r["test_id"]: r for r in json.loads((results / "papers" / f.name).read_text())["tests"]}
        adult = (paper.get("relevance") or {}).get("age_min") is not None and paper["relevance"]["age_min"] >= 18
        rows = Counter(t["row"] for t in paper["tests"])
        for t in paper["tests"]:
            counts["tests"] += 1
            r = res.get(t["test_id"], {})
            where = f"{paper['pmcid']} | {t['row']}"
            if rows[t["row"]] > 1:
                violations.append(("4 one test per row", where))
            if t["status"] != "testable":
                continue
            counts["testable"] += 1
            if OUTCOME_ROW.search(t["row"]):
                violations.append(("3 outcome row tested", where))
            if t["comparison"] == "percentage" and t["expected"] == 0:
                violations.append(("5 expected 0%", where))
            if adult and any(NEWBORN.search(n) for n in t["code_names"]) or \
                    (adult and any(NEWBORN_ICD9.match(str(c)) for c in t["codes"]) and t["target"] == "diagnoses"):
                violations.append(("6 newborn code in adult population", where))
            ran = r.get("result") in ("passed", "failed")
            if ran and t["comparison"] == "mean" and r.get("smd") is None:
                violations.append(("1 mean without SMD", where))
            if t["target"] in MEASUREMENTS and r.get("result") != "not_testable":
                if "coverage" not in r:
                    violations.append(("7 no coverage reported", where))
                if ran and not r.get("unit_note"):
                    violations.append(("2 unit handling not reported", where))
                if ran and t.get("paper_unit") and r.get("data_unit") and t["paper_unit"] != r["data_unit"] \
                        and "converted" not in (r.get("unit_note") or ""):
                    violations.append(("2 different units compared without conversion", where))
    return violations, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--generated", action="append", required=True)
    parser.add_argument("--results", action="append", required=True)
    args = parser.parse_args()
    total = []
    for g, r in zip(args.generated, args.results):
        violations, counts = check(ROOT / g if not Path(g).is_absolute() else Path(g),
                                   ROOT / r if not Path(r).is_absolute() else Path(r))
        print(f"== {Path(g).name}: {counts['tests']} tests ({counts['testable']} testable), "
              f"{len(violations)} violations")
        for kind, where in violations:
            print(f"   {kind}: {where}")
        total += violations
    print("\nRESULT:", "NO VIOLATIONS" if not total else f"{len(total)} VIOLATIONS")


if __name__ == "__main__":
    main()
