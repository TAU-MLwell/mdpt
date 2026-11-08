"""Extract Table 1 from PMC XML (no LLM, no gold) for a set of papers and self-check each table.

Papers: the 70-paper eval set (data/table1_eval_set/papers/manifest.json) plus the 9 original PMC papers
(data/gold_tables file names; the gold files are not opened), or --pmcids.
Output: data/xml_extractions/<time>[_label]/ with tables/<pmcid>_table_1_xml.json, summary.csv (one line per paper:
cells, notes, check problems) and config.json.

Usage (from almog_work/):
    .venv/bin/python data_acquisition/extract_table1_xml.py [--pmcids PMC...] [--label name]
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pmc_table_xml import fetch_pmc_xml, table_from_xml
from table_checks import check_table

ALMOG = Path(__file__).resolve().parents[1]
DATA = ALMOG / "data"


def default_pmcids():
    manifest = json.loads((DATA / "table1_eval_set" / "papers" / "manifest.json").read_text(encoding="utf-8"))
    original = [p.name.split("_table_")[0] for p in (DATA / "gold_tables").glob("PMC*_table_1_gold.json")]
    return sorted(set(original) | {p["pmcid"] for p in manifest})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pmcids", nargs="*")
    parser.add_argument("--label", default="")
    args = parser.parse_args()
    pmcids = args.pmcids or default_pmcids()

    started = datetime.now(timezone.utc)
    out = DATA / "xml_extractions" / (started.strftime("%Y%m%dT%H%M%SZ") + (f"_{args.label}" if args.label else ""))
    (out / "tables").mkdir(parents=True)
    rows = []
    for pmcid in pmcids:
        xml = fetch_pmc_xml(pmcid)
        notes = []
        table = table_from_xml(xml, 1, pmcid, notes)
        problems = check_table(xml, table)
        (out / "tables" / f"{pmcid}_table_1_xml.json").write_text(
            json.dumps(table, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append({"pmcid": pmcid, "found": table["found"], "cells": len(table["cells"]),
                     "columns": len(table["columns"]), "passed": not problems, "problems": len(problems),
                     "problem_list": " || ".join(problems), "notes": " || ".join(notes)})
        print(f"{pmcid}: {len(table['cells'])} cells, {'OK' if not problems else f'{len(problems)} problems'}")

    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    passed = sum(r["passed"] for r in rows)
    config = {"started_at": started.isoformat(), "pmcids": pmcids, "papers": len(rows), "passed_checks": passed,
              "extractor": "data_acquisition/pmc_table_xml.py", "checks": "data_acquisition/table_checks.py"}
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"{passed}/{len(rows)} papers passed all checks; results: {out}")


if __name__ == "__main__":
    main()
