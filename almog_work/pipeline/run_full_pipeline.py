"""Full pipeline: PMC paper -> Table 1 (XML reader) -> population (LLM) -> validation -> rule DB -> MDPT test CSV.

Stages per paper:
1. Fetch: article XML from PMC (cached in data/pmc_xml/).
2. Table 1: pmc_table_xml.table_from_xml (no LLM) + table_checks.check_table. A paper without Table 1, or whose
   Table 1 fails the self-checks, is recorded and stops here.
3. Population: extraction_agent.extract_population on the title, abstract, Methods text and Table-1 headers.
4. Validation: validation_agent.validate_population (code: quotes are in the paper; LLM: quotes support values).
5. Rule DB: rule_db.save_paper stores the paper, population, validation and one rule per Table-1 cell.
6. MDPT export: rules with n (%) or mean ± SD become MDPT test rows (mdpt_export.py).

Outputs: the database (default data/rule_db/rules.sqlite) and a run folder data/pipeline_runs/<time>_<label>/ with
papers/<pmcid>.json (everything for one paper), mdpt_tests/<pmcid>.csv, mdpt_tests/all_papers.csv, summary.csv,
config.json.

Usage (from almog_work/):
    .venv/bin/python pipeline/run_full_pipeline.py --pmcids PMC13721313 PMC13715343 --label first3
    .venv/bin/python pipeline/run_full_pipeline.py --query "type 2 diabetes cohort" --n 5
    .venv/bin/python pipeline/run_full_pipeline.py --pmcids PMC13721313 --skip-llm   # stages 1, 2, 5, 6 only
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
import rule_db
from mdpt_export import mdpt_row, rules_from_table, write_mdpt_csv

RUNS_DIR = ROOT / "data" / "pipeline_runs"


def data_columns(table: dict) -> list:
    """Table-1 column labels that hold values, in table order (the row-label header is left out)."""
    used = {c["column_label"] for c in table["cells"]}
    return [c for c in table["columns"] if c in used]


def source_text(sections: dict, columns: list) -> str:
    return "\n\n".join([sections["title"], sections["abstract"], sections["methods"], sections["table_caption"],
                        sections["table_foot"], "Table 1 columns: " + " | ".join(columns)])


def column_validated(items: list) -> dict:
    """column_label -> True when the column item and the diagnosis item are both validated."""
    by_item = {i["item"]: i.get("validated", False) for i in items}
    diagnosis_ok = by_item.get("diagnosis", False)
    return {item[len("column: "):]: ok and diagnosis_ok for item, ok in by_item.items() if item.startswith("column: ")}


def run_paper(pmcid: str, run_id: str, conn, skip_llm: bool, chat_fn=None) -> dict:
    """All stages for one paper. Returns the per-paper record (also saved to the database)."""
    started = time.perf_counter()
    paper = {"pmcid": pmcid, "run_id": run_id, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    record = {"pmcid": pmcid}
    xml = fetch_pmc_xml(pmcid)
    table = table_from_xml(xml, 1, pmcid, with_source=True)
    sections = article_sections(xml)
    paper.update(title=sections["title"], table1_found=table["found"])
    if not table["found"]:
        paper["status"] = "no_table1"
        rule_db.save_paper(conn, paper)
        return {**record, "paper": paper}
    problems = check_table(xml, table)
    paper["table1_problems"] = problems
    if problems:
        paper["status"] = "table1_failed_checks"
        rule_db.save_paper(conn, paper)
        return {**record, "paper": paper}

    columns = data_columns(table)
    population, items = None, []
    if not skip_llm:
        from extraction_agent import extract_population
        from validation_agent import validate_population
        kwargs = {"chat_fn": chat_fn} if chat_fn else {}
        population = extract_population(sections, columns, **kwargs)
        items = validate_population(population, source_text(sections, columns), **kwargs)
    kinds = {c.get("column_label"): c.get("kind") for c in (population or {}).get("columns", []) if isinstance(c, dict)}
    rules = rules_from_table(pmcid, table, kinds, table_hint=sections["table_caption"] + " " + sections["table_foot"])
    paper["status"] = "ok" if population is not None else "ok_no_population"
    rule_db.save_paper(conn, paper, population, items, rules)

    column_info = {c.get("column_label"): c for c in (population or {}).get("columns", []) if isinstance(c, dict)}
    validated = column_validated(items)
    mdpt_rows = [row for rule in rules
                 if (row := mdpt_row(rule, column_info.get(rule["column_label"], {}),
                                     validated.get(rule["column_label"], False)))]
    paper["seconds"] = round(time.perf_counter() - started, 1)
    return {**record, "paper": paper, "table": table, "sections_chars": {k: len(v) for k, v in sections.items()},
            "population": population, "validation": items, "rules": rules, "mdpt_rows": mdpt_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pmcids", nargs="+", help="PMC ids, e.g. PMC13721313")
    source.add_argument("--query", help="PMC search query; takes the first --n hits")
    parser.add_argument("--n", type=int, default=5)
    parser.add_argument("--label", default="run")
    parser.add_argument("--db", default=str(rule_db.DEFAULT_DB), help="SQLite file (default data/rule_db/rules.sqlite)")
    parser.add_argument("--skip-llm", action="store_true", help="skip population extraction and validation")
    args = parser.parse_args()

    pmcids = args.pmcids or search_pmc(args.query, retmax=args.n)
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{args.label}"
    out = RUNS_DIR / run_id
    (out / "papers").mkdir(parents=True)
    (out / "config.json").write_text(json.dumps({"run_id": run_id, "pmcids": pmcids, "query": args.query,
                                                 "db": args.db, "skip_llm": args.skip_llm}, indent=2))
    conn = rule_db.connect(Path(args.db))
    summary, all_rows = [], []
    for pmcid in pmcids:
        print(f"--- {pmcid}")
        try:
            result = run_paper(pmcid, run_id, conn, args.skip_llm)
        except Exception as exc:  # one bad paper must not stop the run
            traceback.print_exc()
            paper = {"pmcid": pmcid, "run_id": run_id, "status": "error", "error": repr(exc)[:500]}
            rule_db.save_paper(conn, paper)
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
                "diagnosis": (population.get("diagnosis") or {}).get("value") if isinstance(population.get("diagnosis"), dict) else "",
                "region": (population.get("region") or {}).get("value") if isinstance(population.get("region"), dict) else "",
                "seconds": result["paper"].get("seconds", "")}
        print("   ", line)
        summary.append(line)
    if all_rows:
        write_mdpt_csv(out / "mdpt_tests" / "all_papers.csv", all_rows)
    with open(out / "summary.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"\nRun folder: {out}\nDatabase: {args.db}")


if __name__ == "__main__":
    main()
