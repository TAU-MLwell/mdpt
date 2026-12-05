"""Build the final evaluation paper set (PIPELINE_AND_EVALUATION.md, section 4) and run the pipeline on it once.

Selection rule, fixed before the run:
- PMC, open access, published 2026-01-01 to 2026-11-30, cohort or cross-sectional, query on the title.
- In search order, skip the pilot papers and the 79 Table-1 papers, run the pipeline, and keep the first papers
  whose Table 1 passes the reader's checks AND gives at least one test, until the group's quota is filled.
- Relevant: 15 papers on ordinary hypertension.
- Non-relevant: 5 "near misses" (pulmonary, intracranial, pregnancy or portal hypertension) and 1 paper each on
  Parkinson's disease, multiple sclerosis, psoriasis, schizophrenia, inflammatory bowel disease.

Output (frozen; the evaluation reads only this): data/pipeline_runs/<time>_final_eval/ with papers/*.json,
summary.csv, paper_set.json (every paper tried, with its status).

Usage (from almog_work/): .venv/bin/python evaluation/synthea_eval/build_paper_set.py
"""
import csv
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
for sub in ("common", "data_acquisition", "extraction", "validation", "rule_db", "pipeline"):
    sys.path.insert(0, str(ROOT / sub))

import rule_db  # noqa: E402
from run_full_pipeline import RUNS_DIR, run_paper  # noqa: E402

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
FILTERS = ' AND (cohort[tiab] OR "cross-sectional"[tiab]) AND "open access"[filter] AND 2026/01/01:2026/11/30[pdat]'
NOT_ORDINARY = ('(pulmonary[ti] OR intracranial[ti] OR portal[ti] OR ocular[ti] OR pregnancy[ti] OR gestational[ti] '
                'OR preeclampsia[ti] OR pre-eclampsia[ti])')
GROUPS = [  # (group, designed relevant, title query, quota)
    ("hypertension", True,
     f'(hypertension[ti] OR hypertensive[ti] OR "high blood pressure"[ti]) NOT {NOT_ORDINARY}', 15),
    ("near miss", False,
     '("pulmonary hypertension"[ti] OR "pulmonary arterial hypertension"[ti] OR "intracranial hypertension"[ti] OR '
     '"gestational hypertension"[ti] OR preeclampsia[ti] OR "portal hypertension"[ti])', 5),
    ("parkinson's disease", False, '"Parkinson\'s disease"[ti]', 1),
    ("multiple sclerosis", False, '"multiple sclerosis"[ti]', 1),
    ("psoriasis", False, 'psoriasis[ti]', 1),
    ("schizophrenia", False, 'schizophrenia[ti]', 1),
    ("inflammatory bowel disease", False, '("inflammatory bowel disease"[ti] OR "Crohn\'s disease"[ti])', 1),
]
CANDIDATES = 80
PILOT = {"PMC13652246", "PMC13715154", "PMC13715232", "PMC13715908", "PMC13719595", "PMC13719733", "PMC13720686",
         "PMC13721344", "PMC13721403", "PMC13721442", "PMC13721313", "PMC13715343"}


def search(term: str, n: int):
    r = requests.get(ESEARCH, params={"db": "pmc", "term": term, "retmax": n, "retmode": "json", "sort": "relevance"},
                     timeout=30)
    r.raise_for_status()
    return [f"PMC{i}" for i in r.json()["esearchresult"]["idlist"]]


def main():
    from extract_table1_xml import default_pmcids
    used = set(default_pmcids()) | PILOT
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_final_eval"
    out = RUNS_DIR / run_id
    (out / "papers").mkdir(parents=True)
    conn = rule_db.connect(out / "rules.sqlite")
    tried, summary, seen = [], [], set()
    for group, relevant, query, quota in GROUPS:
        kept = 0
        for rank, pmcid in enumerate(search(query + FILTERS, CANDIDATES), 1):
            if kept >= quota:
                break
            if pmcid in used or pmcid in seen:
                continue
            seen.add(pmcid)
            try:
                result = run_paper(pmcid, run_id, conn, skip_llm=False)
                status = result["paper"]["status"]
            except Exception as exc:  # one bad paper must not stop the run
                traceback.print_exc()
                result, status = {"pmcid": pmcid, "paper": {"status": "error", "error": repr(exc)[:300]}}, "error"
            if status == "ok" and not result.get("mdpt_rows"):
                status = "ok_no_tests"
            keep = status == "ok"
            kept += keep
            tried.append({"group": group, "designed_relevant": relevant, "rank": rank, "pmcid": pmcid,
                          "status": status, "kept": keep})
            print(group, rank, pmcid, status, f"kept {kept}/{quota}", flush=True)
            if keep:
                result["paper"]["group"], result["paper"]["designed_relevant"] = group, relevant
                (out / "papers" / f"{pmcid}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
                summary.append({"pmcid": pmcid, "group": group, "title": result["paper"].get("title", ""),
                                "cells": len(result["table"]["cells"]), "tests": len(result["mdpt_rows"])})
            time.sleep(0.4)
        if kept < quota:
            print(f"WARNING: {group}: only {kept} of {quota} papers")
    (out / "paper_set.json").write_text(json.dumps({"groups": GROUPS, "filters": FILTERS, "tried": tried}, indent=1))
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"\nRun folder: {out}")


if __name__ == "__main__":
    main()
