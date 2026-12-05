"""Run a pipeline run's papers against the hospital database (Synthea).

For each paper of a pipeline run (data/pipeline_runs/<run>/papers/*.json):
1. population_match: GPT turns the population block into a filter on the database; count the matching patients;
   decide if the paper is relevant.
2. test_runner: for relevant papers (all papers with --test-all), run each Table-1 test on the matched patients:
   passed / failed / inconclusive, with MDPT's pass/fail rules.

Output: data/database_runs/<time>_<label>/ with papers/<pmcid>.json, summary.csv, config.json.

Usage (from almog_work/):
    .venv/bin/python hospital_db/run_on_database.py --pipeline-run data/pipeline_runs/<run> --label <name>
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("common", "hospital_db"):
    sys.path.insert(0, str(ROOT / sub))

from openai_client import run_gpt_chat  # noqa: E402
from population_match import MIN_PATIENTS, match_population, population_criteria  # noqa: E402
from synthea_db import SyntheaDB  # noqa: E402
from test_runner import run_tests  # noqa: E402

RUNS_DIR = ROOT / "data" / "database_runs"


def run_paper(paper: dict, db, condition_list, chat_fn=run_gpt_chat, test_all: bool = False) -> dict:
    criteria = population_criteria(paper.get("population"), condition_list, chat_fn)
    patient_ids, decision = match_population(db, criteria)
    tests = (run_tests(paper, patient_ids, db, chat_fn, criteria.get("main_condition") or "")
             if (decision["relevant"] or test_all) else [])
    return {"pmcid": paper["pmcid"], "title": paper.get("paper", {}).get("title"), "criteria": criteria,
            **decision, "tests": tests}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pipeline-run", required=True)
    parser.add_argument("--label", default="run")
    parser.add_argument("--pmcids", nargs="*", help="only these papers (default: all in the run)")
    parser.add_argument("--test-all", action="store_true", help="also run the tests of non-relevant papers")
    args = parser.parse_args()

    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{args.label}"
    out = RUNS_DIR / run_id
    (out / "papers").mkdir(parents=True)
    db = SyntheaDB()
    condition_list = db.condition_list()
    (out / "config.json").write_text(json.dumps({"run_id": run_id, "pipeline_run": args.pipeline_run,
                                                 "database": db.summary(), "min_patients": MIN_PATIENTS}, indent=2))
    files = sorted(Path(args.pipeline_run, "papers").glob("*.json"))
    summary = []
    for f in files:
        paper = json.loads(f.read_text())
        if args.pmcids and paper["pmcid"] not in args.pmcids or paper.get("paper", {}).get("status") != "ok":
            continue
        result = run_paper(paper, db, condition_list, test_all=args.test_all)
        (out / "papers" / f.name).write_text(json.dumps(result, indent=1, ensure_ascii=False))
        line = {"pmcid": result["pmcid"], "relevant": result["relevant"], "n_patients": result["n_patients"],
                "main_condition": result["criteria"].get("main_condition"),
                "database_codes": " ".join(result["criteria"].get("database_codes") or []),
                "age": f"{result['criteria'].get('age_min')}-{result['criteria'].get('age_max')}",
                "sex": result["criteria"].get("sex"), "reason": result["reason"],
                **{k: sum(t["result"] == k for t in result["tests"]) for k in ("passed", "failed", "inconclusive", "not_tested")}}
        print(line)
        summary.append(line)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"\nRun folder: {out}")


if __name__ == "__main__":
    main()
