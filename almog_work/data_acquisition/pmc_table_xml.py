"""Read a table straight from a PMC article's XML into the gold-table JSON structure (no LLM).

pmc_fetch.py flattens each <table-wrap> to one cell per line so it looks like PDF text; this module
keeps the structure instead. The <table> grid is expanded (colspan/rowspan copied into every slot
they cover), then turned into cell records with the conventions of almog_work/data/gold_tables/:

- header rows: the <thead> rows (a later <thead> row with its own row label is data), or without
  <thead> the leading rows whose label column is empty.
- columns: the data columns left to right; a two-level header becomes "Group: Leaf" ("Group (n = 20)"
  when the lower line is just the sample size). Neighbouring physical columns under exactly the same
  header cells are one column, and their texts are joined into one value. The header of the first
  (label) column is listed first when it has text, as in the gold tables, but no cell uses it.
- row_label: the text of the first column.
- row_group: a body row with a label and no values (or one label spanning the whole row), or one that
  leaves the first data column empty and fills fewer than half of the columns (e.g. only a p-value,
  kept as its own cell), starts a group. If the table indents row labels, the indented rows after it
  get that group and the first row that is not indented ends it; otherwise the group lasts until the
  next such row.
- value: the cell text; blank cells get no record.

Usage:
    .venv/bin/python data_acquisition/pmc_table_xml.py --pmcid PMC13652315 [--table-number 1]
"""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pmc_fetch import PMC_EFETCH_URL

XML_DIR = Path(__file__).resolve().parent.parent / "data" / "pmc_xml"
# Leading characters PMC uses to indent a row label under its group (space, no-break, en/em/thin spaces).
INDENT_CHARS = "     "


def fetch_pmc_xml(pmcid: str, timeout: int = 30, cache_dir: Optional[Path] = XML_DIR) -> str:
    """Article XML from NCBI EFetch; saved under data/pmc_xml/ so later runs read the same file."""
    path = cache_dir / f"{pmcid}.xml" if cache_dir else None
    if path and path.exists():
        return path.read_text(encoding="utf-8")
    resp = requests.get(PMC_EFETCH_URL, params={"db": "pmc", "id": pmcid, "retmode": "xml"}, timeout=timeout)
    resp.raise_for_status()
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(resp.text, encoding="utf-8")
    return resp.text


def _text(cell: ET.Element) -> str:
    for line_break in cell.iter("break"):  # <break/> has no text; keep the words on both sides apart
        line_break.tail = " " + (line_break.tail or "")
    return " ".join("".join(cell.itertext()).split())


def _span(cell: ET.Element, name: str) -> int:
    try:
        return max(1, int(cell.get(name, 1)))
    except ValueError:
        return 1


def _grid(rows: List[ET.Element]) -> List[List[Optional[dict]]]:
    """Expand rows into a full grid; each slot is {"text", "origin"} where origin is the (row, col) of the real cell."""
    grid: List[List[Optional[dict]]] = []
    for r, row in enumerate(rows):
        while len(grid) <= r:
            grid.append([])
        c = 0
        for cell in row:
            if cell.tag not in ("td", "th"):
                continue
            while c < len(grid[r]) and grid[r][c] is not None:
                c += 1
            raw = "".join(cell.itertext())
            slot = {"text": _text(cell), "origin": (r, c), "indented": bool(raw) and raw[0] in INDENT_CHARS}
            for dr in range(_span(cell, "rowspan")):
                while len(grid) <= r + dr:
                    grid.append([])
                line = grid[r + dr]
                for dc in range(_span(cell, "colspan")):
                    while len(line) <= c + dc:
                        line.append(None)
                    line[c + dc] = slot
            c += _span(cell, "colspan")
    width = max((len(line) for line in grid), default=0)
    return [line + [None] * (width - len(line)) for line in grid]


def _header_count(grid: List[List[Optional[dict]]], thead_rows: int) -> int:
    """Number of header rows. Without <thead>, the leading rows whose label column is empty (or spanned from
    the first row) are the header. Inside <thead>, a later row with its own row label is data, when the first
    row names the label column (some publishers put the first data rows in <thead>)."""
    first = grid[0][0]

    def continues(line):
        slot = line[0]
        return slot is None or slot is first or not slot["text"]

    if thead_rows:
        count = 1
        while count < thead_rows and (continues(grid[count]) or not (first and first["text"])):
            count += 1
        return count
    count = 1
    while count < len(grid) and continues(grid[count]):
        count += 1
    return count


def _logical_columns(header: List[List[Optional[dict]]], width: int, start: int = 1) -> List[tuple]:
    """[(label, [physical columns])] for the data columns from `start` on: neighbouring columns under exactly
    the same header cells are one column (for example a count and a percent printed in two cells under one group
    header). Header lines from top to bottom are joined with ': ', or with a space when a line starts with '('
    such as '(n = 20)'."""
    columns = []
    for c in range(start, width):
        slots = tuple(id(line[c]) for line in header if line[c] and line[c]["text"])
        if columns and columns[-1][2] == slots and slots:
            columns[-1][1].append(c)
            continue
        label, seen = "", set()
        for line in header:
            slot = line[c]
            if slot and slot["text"] and id(slot) not in seen:
                seen.add(id(slot))
                label = slot["text"] if not label else label + (" " if slot["text"].startswith("(") else ": ") + slot["text"]
        columns.append((label, [c], slots))
    return [(label, cols) for label, cols, _ in columns]


def find_table_wrap(root: ET.Element, table_number: int) -> Optional[ET.Element]:
    for wrap in root.iter("table-wrap"):
        match = re.search(r"(\d+)", wrap.findtext("label") or "")
        if match and int(match.group(1)) == table_number:
            return wrap
    return None


def table_from_xml(xml_text: str, table_number: int = 1, paper_id: Optional[str] = None, notes: Optional[list] = None) -> dict:
    """The gold-table JSON for one table; found=False when the article has no such table with a grid.

    If `notes` is a list, short descriptions of the guesses a reviewer should check are appended to it.
    """
    notes = notes if notes is not None else []
    empty = {"paper_id": paper_id, "table_number": table_number, "found": False, "table_title": None,
             "columns": [], "cells": [], "raw_table_text": ""}
    wrap = find_table_wrap(ET.fromstring(xml_text), table_number)
    table = wrap.find(".//table") if wrap is not None else None
    if table is None:
        return empty
    head = [tr for section in table.findall("thead") for tr in section.findall("tr")]
    body = [tr for section in table.findall("tbody") for tr in section.findall("tr")]
    grid = _grid(head + body)
    width = len(grid[0]) if grid else 0
    if width < 2:
        return empty
    count = _header_count(grid, len(head))
    header, rows = grid[:count], grid[count:]
    # The label area is as wide as the first header cell; some journals use two label columns and put
    # sub-rows in the second one (an empty first cell), which is their way of indenting.
    label_width = 1
    while label_width < width and grid[0][0] is not None and grid[0][label_width] is grid[0][0]:
        label_width += 1
    columns = _logical_columns(header, width, label_width)
    first_label = grid[0][0]["text"] if grid[0][0] else ""
    if label_width > 1:
        notes.append(f"label area is {label_width} columns wide; a label in a later column counts as indented")
    if not head:
        notes.append(f"no <thead>: the first {count} row(s) were taken as the header")
    elif count < len(head):
        notes.append(f"{len(head) - count} row(s) inside <thead> were taken as data")
    if any(": " in label for label, _ in columns):
        notes.append("two-level header joined as 'Group: Leaf'")
    merged = [label for label, physical in columns if len(physical) > 1]
    if merged:
        notes.append(f"{len(merged)} column(s) printed in two or more cells were merged into one value: {merged[0]!r}")

    # A row with a label and no values starts a group; so does a row that leaves the first data column empty
    # and fills fewer than half of the columns (e.g. only a p-value), which keeps its own values.
    # When the table indents the rows under a group, a row that is not indented ends the group;
    # otherwise a group lasts until the next group row.
    def row_label(line):
        """(slot, indented) of the row label: the last label-area cell with text."""
        found = [(c, line[c]) for c in range(label_width) if line[c] and line[c]["text"]]
        if not found:
            return line[0], False
        c, slot = found[-1]
        return slot, slot["indented"] or c > 0

    indents = any(row_label(line)[1] for line in rows)
    cells, group = [], None
    for line in rows:
        label_slot, indented = row_label(line)
        label = label_slot["text"] if label_slot else ""
        values = []
        for column, physical in columns:
            parts = [line[c]["text"] for c in physical
                     if line[c] and line[c] is not label_slot and line[c]["text"]
                     and all(line[c] is not line[p] for p in physical if p < c)]
            if parts:
                values.append((column, " ".join(parts)))
        starts_group = label and (not values or (len(values) < len(columns) / 2 and values[0][0] != columns[0][0]))
        if indents and not indented:
            group = None
        for column, value in values:
            cells.append({"row_label": label or None, "row_group": group, "column_label": column, "value": value})
        if starts_group:
            group = label
    if not indents and any(c["row_group"] for c in cells):
        notes.append("row groups without indentation: check where each group ends")
    if any(c["row_label"] is None for c in cells):
        notes.append("some rows have no label")
    caption = wrap.find("caption")
    return {
        "paper_id": paper_id,
        "table_number": table_number,
        "found": True,
        "table_title": _text(caption) if caption is not None else (wrap.findtext("label") or "").strip(),
        "columns": ([first_label] if first_label else []) + [label for label, _ in columns],
        "cells": cells,
        "raw_table_text": ET.tostring(table, encoding="unicode"),
    }


def main():
    parser = argparse.ArgumentParser(description="Read one PMC table from the article XML into gold-table JSON.")
    parser.add_argument("--pmcid", required=True)
    parser.add_argument("--table-number", type=int, default=1)
    args = parser.parse_args()
    result = table_from_xml(fetch_pmc_xml(args.pmcid), args.table_number, args.pmcid)
    print(json.dumps({k: v for k, v in result.items() if k != "raw_table_text"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
