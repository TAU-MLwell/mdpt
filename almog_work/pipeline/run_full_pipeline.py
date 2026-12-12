"""Full pipeline: PMC paper -> Table 1 (XML reader) -> population (LLM) -> quote check -> codes -> MDPT test CSV.

Stages per paper:
1. Fetch: article XML from PMC (cached in data/pmc_xml/).
2. Table 1: pmc_table_xml.table_from_xml (no LLM) + table_checks.check_table. A paper without Table 1, or whose
   Table 1 fails the self-checks, is recorded and stops here.
3. Population: extraction_agent.extract_population copies the paper's sentences about the study population word for
   word, plus any codes the paper states (ICD, SNOMED, ...), from the title, abstract and Methods text.
4. Quote check (code, no LLM): validation_agent.check_quotes confirms every population sentence and every code
   quote really appears in the paper. (An extra GPT check was dropped on 2026-12-05: in the 10-paper review it caught
   0 of 4 wrong sentences.)
5. Rules: one rule per Table-1 cell, with provenance (paper, row, column, exact XML cell) and the parsed value.
6. Codes: code_mapping.map_rows gives each distinct Table-1 row a standard code (OMOP concept) via MDPT's concept
   database (skipped with --skip-llm).
7. MDPT export: rules with n (%) or mean ± SD become MDPT test rows with their codes (mdpt_export.py).

Output: a run folder data/pipeline_runs/<time>_<label>/. Its papers/ folder IS the rule base: one JSON file per paper
with everything extracted from it (table, population, rules with provenance, codes, tests). Also mdpt_tests/<pmcid>.csv,
mdpt_tests/all_papers.csv (MDPT test-matrix format), summary.csv, config.json. (The SQLite rule database was dropped
on 2026-12-05: it duplicated papers/ and nothing read it.)

Usage (from almog_work/):
    .venv/bin/python pipeline/run_full_pipeline.py --pmcids PMC13721313 PMC13715343 --label first3
    .venv/bin/python pipeline/run_full_pipeline.py --query "type 2 diabetes cohort" --n 5
    .venv/bin/python pipeline/run_full_pipeline.py --pmcids PMC13721313 --skip-llm   # stages 1, 2, 5, 7 only
"""
import argparse
import csv
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("common", "data_acquisition", "extraction", "validation", "rule_db"):
    sys.path.insert(0, str(ROOT / sub))

from pmc_fetch import article_sections, search_pmc
from pmc_table_xml import fetch_pmc_xml, table_from_xml
from table_checks import check_table
from mdpt_export import mdpt_row, rules_from_table, write_mdpt_csv

RUNS_DIR = ROOT / "data" / "pipeline_runs"


def source_text(sections: dict) -> str:
    return "\n\n".join([sections["title"], sections["abstract"], sections["methods"], sections["table_caption"],
                        sections["table_foot"]])


def run_paper(pmcid: str, run_id: str, skip_llm: bool, chat_fn=None, search_fn=None) -> dict:
    """All stages for one paper. Returns the per-paper record (saved by the caller as papers/<pmcid>.json)."""
    started = time.perf_counter()
    paper = {"pmcid": pmcid, "run_id": run_id, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    record = {"pmcid": pmcid}
    xml = fetch_pmc_xml(pmcid)
    table = table_from_xml(xml, 1, pmcid, with_source=True)
    sections = article_sections(xml)
    paper.update(title=sections["title"], table1_found=table["found"])
    if not table["found"]:
        paper["status"] = "no_table1"
        return {**record, "paper": paper}
    problems = check_table(xml, table)
    paper["table1_problems"] = problems
    if problems:
        paper["status"] = "table1_failed_checks"
        return {**record, "paper": paper}

    population, items = None, []
    if not skip_llm:
        from extraction_agent import extract_population
        from validation_agent import check_quotes, population_items
        population = extract_population(sections, **({"chat_fn": chat_fn} if chat_fn else {}))
        items = population_items(population)
        check_quotes(items, source_text(sections))
        for item in items:
            item["validated"] = item["quote_found"]
    rules = rules_from_table(pmcid, table, table_hint=sections["table_caption"] + " " + sections["table_foot"])
    concepts = {}
    if not skip_llm:
        from code_mapping import map_rows
        kwargs = {k: v for k, v in (("chat_fn", chat_fn), ("search_fn", search_fn)) if v}
        concepts = map_rows(rules, **kwargs)
    paper["status"] = "ok" if population is not None else "ok_no_population"

    validated = bool(items) and all(i.get("validated") for i in items)
    key = lambda r: f"{r.get('row_group') or ''} || {r.get('row_label') or ''}"
    mdpt_rows = [row for rule in rules if (row := mdpt_row(rule, population, validated, concepts.get(key(rule))))]
    paper["seconds"] = round(time.perf_counter() - started, 1)
    return {**record, "paper": paper, "table": table, "sections_chars": {k: len(v) for k, v in sections.items()},
            "population": population, "validation": items, "rules": rules, "row_concepts": concepts,
            "mdpt_rows": mdpt_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pmcids", nargs="+", help="PMC ids, e.g. PMC13721313")
    source.add_argument("--query", help="PMC search query; takes the first --n hits")
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--label", default="run")
    parser.add_argument("--skip-llm", action="store_true", help="skip population extraction and code mapping")
    args = parser.parse_args()

    pmcids = args.pmcids or search_pmc(args.query, retmax=args.n)
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{args.label}"
    out = RUNS_DIR / run_id
    (out / "papers").mkdir(parents=True)
    (out / "config.json").write_text(json.dumps({"run_id": run_id, "pmcids": pmcids, "query": args.query,
                                                 "skip_llm": args.skip_llm}, indent=2))
    summary, all_rows = [], []
    for pmcid in pmcids:
        print(f"--- {pmcid}")
        try:
            result = run_paper(pmcid, run_id, args.skip_llm)
        except Exception as exc:  # one bad paper must not stop the run
            traceback.print_exc()
            paper = {"pmcid": pmcid, "run_id": run_id, "status": "error", "error": repr(exc)[:500]}
            result = {"pmcid": pmcid, "paper": paper}
        (out / "papers" / f"{pmcid}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
        rows = result.get("mdpt_rows", [])
        if rows:
            write_mdpt_csv(out / "mdpt_tests" / f"{pmcid}.csv", rows)
        all_rows += rows
        population = result.get("population") or {}
        items = result.get("validation") or []
        line = {"pmcid": pmcid, "status": result["paper"]["status"],
                "table1_cells": len((result.get("table") or {}).get("cells", [])),
                "rules": len(result.get("rules", [])), "mdpt_tests": len(rows),
                "population_items_validated": sum(bool(i.get("validated")) for i in items),
                "population_items": len(items),
                "population_sentences": len(population.get("population_text") or []),
                "codes": len(population.get("codes") or []),
                "rows_mapped": sum(c.get("status") == "mapped" for c in (result.get("row_concepts") or {}).values()),
                "rows": len(result.get("row_concepts") or {}),
                "seconds": result["paper"].get("seconds", "")}
        print("   ", line)
        summary.append(line)
    if all_rows:
        write_mdpt_csv(out / "mdpt_tests" / "all_papers.csv", all_rows)
    with open(out / "summary.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"\nRun folder: {out}")


if __name__ == "__main__":
    main()
