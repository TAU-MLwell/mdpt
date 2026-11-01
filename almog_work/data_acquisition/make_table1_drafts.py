#!/usr/bin/env python
"""Make Table-1 drafts for validation from the PMC XML (no LLM), for every paper in a manifest.

For each paper in <set>/papers/manifest.json (written by fetch_table1_candidates.py), read Table 1 from the
article XML with pmc_table_xml.py and save <set>/drafts/<pmcid>_table_1_draft.json in the gold-table structure.
<set>/drafts/index.csv lists every paper with its size and what to check while validating. Papers whose
Table 1 has no XML grid (for example a table published only as an image) are listed with found=False.
Existing drafts are never overwritten, and no draft is made for a paper that already has a validated
<pmcid>_table_1_gold.json (in drafts/ or gold/); its index row then describes the gold file.

Usage:
    .venv/bin/python data_acquisition/make_table1_drafts.py [--set ../data/table1_eval_set]
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pmc_table_xml import fetch_pmc_xml, table_from_xml

DEFAULT_SET = Path(__file__).resolve().parent.parent / "data" / "table1_eval_set"


def main():
    parser = argparse.ArgumentParser(description="Make Table-1 drafts from PMC XML for validation.")
    parser.add_argument("--set", type=Path, default=DEFAULT_SET, help="Evaluation-set folder (with papers/manifest.json)")
    parser.add_argument("--delay", type=float, default=0.4, help="Seconds between NCBI requests")
    args = parser.parse_args()
    manifest = json.loads((args.set / "papers" / "manifest.json").read_text(encoding="utf-8"))
    drafts = args.set / "drafts"
    drafts.mkdir(parents=True, exist_ok=True)
    (args.set / "gold").mkdir(exist_ok=True)

    rows = []
    for entry in manifest:
        pmcid = entry["pmcid"]
        path = drafts / f"{pmcid}_table_1_draft.json"
        notes = []
        golds = [p for p in (drafts / f"{pmcid}_table_1_gold.json", args.set / "gold" / f"{pmcid}_table_1_gold.json") if p.exists()]
        if golds:  # validated: never make a new draft next to it
            draft = json.loads(golds[0].read_text(encoding="utf-8"))
            notes.append("validated")
        elif path.exists():
            draft = json.loads(path.read_text(encoding="utf-8"))
            notes.append("existing draft kept")
        else:
            cached = (Path(__file__).resolve().parent.parent / "data" / "pmc_xml" / f"{pmcid}.xml").exists()
            draft = table_from_xml(fetch_pmc_xml(pmcid), 1, pmcid, notes)
            if draft["found"]:
                path.write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
            if not cached:
                time.sleep(args.delay)
        rows.append({"pmcid": pmcid, "found": draft["found"], "columns": len(draft["columns"]),
                     "cells": len(draft["cells"]), "row_groups": len({c["row_group"] for c in draft["cells"] if c["row_group"]}),
                     "check": "; ".join(notes) if draft["found"] else "Table 1 has no XML grid (image?); not drafted",
                     "validated": bool(golds)})
        print(f"{pmcid}: {'draft' if draft['found'] else 'NOT FOUND'}, {rows[-1]['cells']} cells; {rows[-1]['check']}", flush=True)

    with open(drafts / "index.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    found = sum(r["found"] for r in rows)
    print(f"\n{found}/{len(rows)} drafts in {drafts}; index: {drafts / 'index.csv'}")


if __name__ == "__main__":
    main()
