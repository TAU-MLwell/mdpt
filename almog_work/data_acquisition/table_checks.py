"""Self-checks for a table read from PMC XML (pmc_table_xml.table_from_xml). They compare the output only with the
XML itself, never with gold tables.

check_table returns a list of problems (empty = passed):
- not_found: no Table N with a grid.
- duplicate_key: two cells share (row_group, row_label, column_label), so a reader cannot tell them apart.
- lost_text: a non-empty XML cell whose text appears nowhere in the output (not a value, label, group or header).
- invented_value: a value that is not an XML cell text or a join of neighbouring cell texts in one row.
- unknown_column: a cell whose column_label is not in "columns".
- header_as_value: a value equal to its own column label or row label (a header row read as data).
"""
import collections
import xml.etree.ElementTree as ET
from typing import List

from pmc_table_xml import _text, find_table_wrap


def _xml_rows(xml_text: str, table_number: int) -> List[List[str]]:
    wrap = find_table_wrap(ET.fromstring(xml_text), table_number)
    table = wrap.find(".//table") if wrap is not None else None
    if table is None:
        return []
    return [[_text(cell) for cell in tr if cell.tag in ("td", "th")] for tr in table.iter("tr")]


def check_table(xml_text: str, table: dict, table_number: int = 1) -> List[str]:
    if not table.get("found"):
        return ["not_found"]
    problems = []
    cells = table["cells"]

    keys = collections.Counter((c["row_group"], c["row_label"], c["column_label"]) for c in cells)
    problems += [f"duplicate_key: {k} x{n}" for k, n in keys.items() if n > 1]

    columns = set(table["columns"])
    problems += sorted({f"unknown_column: {c['column_label']!r}" for c in cells if c["column_label"] not in columns})

    problems += [f"header_as_value: {c['value']!r}" for c in cells
                 if c["value"] in (c["column_label"], c["row_label"])]

    rows = _xml_rows(xml_text, table_number)
    texts = {t for row in rows for t in row if t}
    row_joins = [" ".join(t for t in row if t) for row in rows]
    for c in cells:
        value = c["value"]
        if value not in texts and not any(value in joined for joined in row_joins):
            problems.append(f"invented_value: {value!r} (row {c['row_label']!r})")

    used = [c["value"] for c in cells] + [c["row_label"] or "" for c in cells] + [c["row_group"] or "" for c in cells]
    used += table["columns"]
    used_text = "\n".join(used)
    for text in sorted(texts):
        if text not in used_text:
            problems.append(f"lost_text: {text!r}")
    return problems
