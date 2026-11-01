#!/usr/bin/env python
"""Add more papers to a Table-1 evaluation set, keeping only tables whose size is in a cell range.

Same search and screening as fetch_table1_candidates.py, plus one more filter: Table 1 is read from the PMC
XML (pmc_table_xml.py) and the paper is kept only if the draft has between --min-cells and --max-cells cells.
Papers already in the set's manifest and the earlier gold papers (data/gold_tables/) are skipped.

For each kept paper: <set>/papers/<pmcid>.txt, an entry appended to <set>/papers/manifest.json (with
"added" and "cells"), and <set>/drafts/<pmcid>_table_1_draft.json. Nothing that exists is overwritten.
Afterwards run make_table1_drafts.py to refresh drafts/index.csv.

Usage:
    .venv/bin/python data_acquisition/add_table1_papers.py --n 30 --max-cells 60
"""
import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "extraction"))

from fetch_table1_candidates import DATA_DIR, DEFAULT_QUERY, looks_like_descriptive_table
from pmc_fetch import fetch_pmc_text, pmc_url_from_id, search_pmc
from pmc_table_xml import fetch_pmc_xml, table_from_xml
from table_extraction_agent import find_table_section

DEFAULT_SET = DATA_DIR / "table1_eval_set"


def main():
    parser = argparse.ArgumentParser(description="Add papers with a Table 1 in a given size range to an evaluation set.")
    parser.add_argument("--set", type=Path, default=DEFAULT_SET)
    parser.add_argument("--n", type=int, default=30, help="Number of papers to add")
    parser.add_argument("--min-cells", type=int, default=15)
    parser.add_argument("--max-cells", type=int, default=60)
    parser.add_argument("--query", default=DEFAULT_QUERY)
    parser.add_argument("--search-pool", type=int, default=3000, help="How many PMC search results to look through")
    parser.add_argument("--char-limit", type=int, default=200000)
    parser.add_argument("--delay", type=float, default=0.4, help="Seconds between NCBI requests")
    args = parser.parse_args()

    papers, drafts = args.set / "papers", args.set / "drafts"
    manifest_path = papers / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    skip = {e["pmcid"] for e in manifest} | {p.name.split("_table_")[0] for p in (DATA_DIR / "gold_tables").glob("PMC*")}

    print(f"Searching PMC: {args.query}")
    pmcids = [p for p in search_pmc(args.query, retmax=args.search_pool) if p not in skip]
    print(f"{len(pmcids)} new PMCIDs to screen; keeping Table 1 with {args.min_cells}-{args.max_cells} cells.\n")

    added = 0
    for pmcid in pmcids:
        if added >= args.n:
            break
        text = fetch_pmc_text(pmc_url_from_id(pmcid), char_limit=args.char_limit)
        time.sleep(args.delay)
        section = find_table_section(text, table_number=1) if text else None
        if not section or not looks_like_descriptive_table(section[0]):
            print(f"{pmcid}: skip, Table 1 missing or not descriptive", flush=True)
            continue
        notes = []
        draft = table_from_xml(fetch_pmc_xml(pmcid), 1, pmcid, notes)
        time.sleep(args.delay)
        cells = len(draft["cells"])
        if not draft["found"] or not args.min_cells <= cells <= args.max_cells:
            print(f"{pmcid}: skip, {cells} cells" + ("" if draft["found"] else " (no XML grid)"), flush=True)
            continue

        text_path = papers / f"{pmcid}.txt"
        draft_path = drafts / f"{pmcid}_table_1_draft.json"
        if not text_path.exists():
            text_path.write_text(text, encoding="utf-8")
        if not draft_path.exists():
            draft_path.write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
        manifest.append({"pmcid": pmcid, "pmc_url": pmc_url_from_id(pmcid), "file": str(text_path.relative_to(DATA_DIR)),
                         "table1_char_count": len(section[0]), "cells": cells, "added": date.today().isoformat()})
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")  # after each paper, so a stop keeps them
        added += 1
        print(f"{pmcid}: ADDED ({added}/{args.n}), {cells} cells", flush=True)

    print(f"\nAdded {added}/{args.n} papers to {args.set}")
    if added < args.n:
        print("Fewer than requested: try a larger --search-pool or a broader --query.")


if __name__ == "__main__":
    main()
