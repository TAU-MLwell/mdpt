"""Stage 3, steps 0 and 3: the evaluation paper sets (EVALUATION_PLAN.md, section 4), selected by a rule fixed in advance.

Every paper is judged against BOTH researchers, so each researcher's candidate papers are also controls for the
other researcher. Groups:
- R1 candidates: ordinary hypertension in adults (Synthea hypertension researcher);
- R2 candidates: heart failure in intensive care / critically ill / hospitalized adults (MIMIC heart-failure researcher);
- near misses: populations close to a researcher's but different (the system should ignore them);
- off-topic: unrelated diseases.

Common filters: PubMed Central, open access, published 2026-01-01 to 2026-12-12, observational design (cohort,
cross-sectional, registry, retrospective). Excluded:
- every paper used during development (all earlier pipeline runs, the 79 Table-1 papers, the pilot papers);
- papers whose data come from MIMIC or eICU (testing MIMIC against a paper built from MIMIC would pass trivially):
  excluded in the query, and again during the build if the title, abstract or Methods mention MIMIC or eICU (the
  reference list is not checked, so a paper that only cites a MIMIC study is kept).
Order: PubMed Central's relevance order. In that order, a paper is kept if the pipeline runs, its Table 1 passes the
reader's self-checks and gives at least one test, until the group's quota is filled.

Usage (from almog_work/):
    .venv/bin/python evaluation/stage3/paper_sets.py count     # step 0: how many papers each query finds
    .venv/bin/python evaluation/stage3/paper_sets.py build     # step 3: run the pipeline and fill the quotas
Output of build: data/pipeline_runs/<time>_stage3/ (papers/*.json, paper_set.json with every paper tried).
"""
import json
import re
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
for sub in ("common", "data_acquisition", "extraction", "validation", "rule_db", "pipeline"):
    sys.path.insert(0, str(ROOT / sub))

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
DESIGN = '(cohort[tiab] OR "cross-sectional"[tiab] OR registry[tiab] OR retrospective[tiab])'
FILTERS = f' AND {DESIGN} AND "open access"[filter] AND 2026/01/01:2026/12/12[pdat] NOT (MIMIC[tiab] OR eICU[tiab])'
HTN = '(hypertension[ti] OR hypertensive[ti] OR "high blood pressure"[ti])'
HTN_NOT = ('(pulmonary[ti] OR intracranial[ti] OR portal[ti] OR ocular[ti] OR pregnancy[ti] OR gestational[ti] OR '
           'preeclampsia[ti] OR pre-eclampsia[ti] OR children[ti] OR pediatric[ti] OR paediatric[ti] OR '
           'adolescent*[ti])')
HF = '("heart failure"[ti] OR "cardiac failure"[ti])'
ICU = ('("intensive care"[tiab] OR ICU[tiab] OR "critically ill"[tiab] OR "critical care"[tiab] OR '
       'hospitalized[tiab] OR hospitalised[tiab] OR "acute heart failure"[ti] OR "acute decompensated"[tiab])')
GROUPS = [  # (group, target researcher or None, title/abstract query, quota)
    ("R1 hypertension", "synthea_hypertension", f"{HTN} NOT {HTN_NOT}", 20),
    ("R2 heart failure, hospital / ICU", "mimic_heart_failure", f"{HF} AND {ICU} NOT (children[ti] OR pediatric[ti])",
     20),
    ("near miss: pulmonary hypertension", None, '"pulmonary hypertension"[ti]', 1),
    ("near miss: hypertensive disorders of pregnancy", None,
     '(preeclampsia[ti] OR pre-eclampsia[ti] OR "gestational hypertension"[ti])', 1),
    ("near miss: hypertension in children", None, f'{HTN} AND (children[ti] OR pediatric[ti] OR adolescent*[ti])', 1),
    ("near miss: heart failure outpatients", None,
     f'{HF} AND (outpatient*[tiab] OR ambulatory[tiab] OR community[tiab]) NOT {ICU}', 2),
    ("near miss: sepsis in intensive care", None, '(sepsis[ti] OR septic[ti]) AND ("intensive care"[tiab] OR ICU[tiab])',
     1),
    ("near miss: heart failure in children", None, f'{HF} AND (children[ti] OR pediatric[ti] OR infant*[ti])', 1),
    ("off-topic: psoriasis", None, 'psoriasis[ti]', 1),
    ("off-topic: schizophrenia", None, 'schizophrenia[ti]', 1),
    ("off-topic: osteoporosis", None, 'osteoporosis[ti]', 1),
]
CANDIDATES = 150
PILOT = {"PMC13652246", "PMC13715154", "PMC13715232", "PMC13715908", "PMC13719595", "PMC13719733", "PMC13720686",
         "PMC13721344", "PMC13721403", "PMC13721442", "PMC13721313", "PMC13715343"}
DATA_SOURCE = re.compile(r"\b(MIMIC|eICU)\b")


def search(term: str, n: int):
    r = requests.get(ESEARCH, params={"db": "pmc", "term": term, "retmax": n, "retmode": "json", "sort": "relevance"},
                     timeout=30)
    r.raise_for_status()
    result = r.json()["esearchresult"]
    return int(result["count"]), [f"PMC{i}" for i in result["idlist"]]


def used_papers() -> set:
    from extract_table1_xml import default_pmcids
    used = set(default_pmcids()) | PILOT
    for f in (ROOT / "data" / "pipeline_runs").glob("*/papers/*.json"):
        used.add(f.stem)
    return used


def count():
    used = used_papers()
    print(f"papers used during development (excluded): {len(used)}\n")
    for group, _, query, quota in GROUPS:
        total, ids = search(query + FILTERS, CANDIDATES)
        fresh = [i for i in ids if i not in used]
        print(f"{group:45} quota {quota:2}  found {total:5}  (of the first {len(ids)}, {len(fresh)} not used before)")
        time.sleep(0.4)


def build():
    from run_full_pipeline import RUNS_DIR, run_paper
    from pmc_fetch import article_sections
    from pmc_table_xml import fetch_pmc_xml
    used = used_papers()
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_stage3"
    out = RUNS_DIR / run_id
    (out / "papers").mkdir(parents=True)
    tried, seen = [], set()
    for group, target, query, quota in GROUPS:
        kept = 0
        _, ids = search(query + FILTERS, CANDIDATES)
        for rank, pmcid in enumerate(ids, 1):
            if kept >= quota:
                break
            if pmcid in used or pmcid in seen:
                continue
            seen.add(pmcid)
            try:
                sections = article_sections(fetch_pmc_xml(pmcid))
                if DATA_SOURCE.search(" ".join([sections["title"], sections["abstract"], sections["methods"]])):
                    status = "excluded: data from MIMIC / eICU"
                    result = None
                else:
                    result = run_paper(pmcid, run_id, skip_llm=False)
                    status = result["paper"]["status"]
                    if status == "ok" and not result.get("mdpt_rows"):
                        status = "ok_no_tests"
            except Exception as exc:  # one bad paper must not stop the run
                traceback.print_exc()
                result, status = None, f"error: {repr(exc)[:200]}"
            keep = status == "ok"
            kept += keep
            tried.append({"group": group, "target": target, "rank": rank, "pmcid": pmcid, "status": status,
                          "kept": keep})
            print(group, rank, pmcid, status, f"kept {kept}/{quota}", flush=True)
            if keep:
                result["paper"]["group"], result["paper"]["target"] = group, target
                (out / "papers" / f"{pmcid}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
            time.sleep(0.4)
        if kept < quota:
            print(f"WARNING: {group}: only {kept} of {quota} papers", flush=True)
    (out / "paper_set.json").write_text(json.dumps({"groups": GROUPS, "filters": FILTERS, "searched": "2026-12-12",
                                                    "tried": tried}, indent=1))
    print(f"\nRun folder: {out}")


if __name__ == "__main__":
    {"count": count, "build": build}[sys.argv[1] if len(sys.argv) > 1 else "count"]()
