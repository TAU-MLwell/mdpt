"""SQLite rule database: papers, their population record and its validation, and one rule per Table-1 cell.

Every rule keeps its provenance: the paper (PMCID), the Table-1 row/column labels, the exact cell text, and the
[tr, cell] positions in the PMC XML it was read from. Re-running a paper replaces its rows.

Tables:
- papers(pmcid, title, run_id, created_at, table1_found, table1_problems, status, error)
- populations(pmcid, diagnosis, region, ..., record_json, validated_items, total_items)
- population_items(pmcid, item, value, quote, quote_found, verdict, explanation, validated)
- population_columns(pmcid, column_label, kind, population, n)
- rules(rule_id, pmcid, row_group, row_label, column_label, value, source_json, stat_type, numbers..., skip_reason)
"""
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "rule_db" / "rules.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    pmcid TEXT PRIMARY KEY, title TEXT, run_id TEXT, created_at TEXT,
    table1_found INTEGER, table1_problems TEXT, status TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS populations (
    pmcid TEXT PRIMARY KEY REFERENCES papers(pmcid),
    diagnosis TEXT, region TEXT, setting TEXT, study_design TEXT, study_years TEXT, age TEXT, sex TEXT,
    record_json TEXT, validated_items INTEGER, total_items INTEGER
);
CREATE TABLE IF NOT EXISTS population_items (
    pmcid TEXT REFERENCES papers(pmcid), item TEXT, value TEXT, quote TEXT,
    quote_found INTEGER, verdict TEXT, explanation TEXT, validated INTEGER
);
CREATE TABLE IF NOT EXISTS population_columns (
    pmcid TEXT REFERENCES papers(pmcid), column_label TEXT, kind TEXT, population TEXT, n INTEGER
);
CREATE TABLE IF NOT EXISTS rules (
    rule_id TEXT PRIMARY KEY, pmcid TEXT REFERENCES papers(pmcid),
    row_group TEXT, row_label TEXT, column_label TEXT, value TEXT, source_json TEXT,
    stat_type TEXT, n REAL, denominator REAL, percent REAL, mean REAL, sd REAL,
    center REAL, low REAL, high REAL, number REAL, skip_reason TEXT
);
"""

NUMBER_FIELDS = ["n", "denominator", "percent", "mean", "sd", "center", "low", "high", "number"]
POPULATION_FIELDS = ["diagnosis", "region", "setting", "study_design", "study_years", "age", "sex"]


def connect(path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(path or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _field_value(record: Dict[str, Any], field: str) -> Optional[str]:
    entry = record.get(field)
    if isinstance(entry, dict):
        entry = entry.get("value")
    return None if entry is None else str(entry)


def save_paper(conn: sqlite3.Connection, paper: Dict[str, Any], population: Optional[Dict[str, Any]] = None,
               items: Optional[List[Dict[str, Any]]] = None, rules: Optional[List[Dict[str, Any]]] = None) -> None:
    """Replace everything stored for paper["pmcid"] with the given paper row, population, items and rules."""
    pmcid = paper["pmcid"]
    with conn:
        for table in ("rules", "population_columns", "population_items", "populations", "papers"):
            conn.execute(f"DELETE FROM {table} WHERE pmcid = ?", (pmcid,))
        conn.execute("INSERT INTO papers VALUES (?,?,?,?,?,?,?,?)",
                     (pmcid, paper.get("title"), paper.get("run_id"), paper.get("created_at"),
                      int(bool(paper.get("table1_found"))), json.dumps(paper.get("table1_problems") or []),
                      paper.get("status"), paper.get("error")))
        if population is not None:
            items = items or []
            conn.execute("INSERT INTO populations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (pmcid, *[_field_value(population, f) for f in POPULATION_FIELDS],
                          json.dumps(population, ensure_ascii=False),
                          sum(bool(i.get("validated")) for i in items), len(items)))
            conn.executemany("INSERT INTO population_items VALUES (?,?,?,?,?,?,?,?)",
                             [(pmcid, i["item"], json.dumps(i.get("value"), ensure_ascii=False), i.get("quote"),
                               int(bool(i.get("quote_found"))), i.get("verdict"), i.get("explanation"),
                               int(bool(i.get("validated")))) for i in items])
            conn.executemany("INSERT INTO population_columns VALUES (?,?,?,?,?)",
                             [(pmcid, c.get("column_label"), c.get("kind"), c.get("population"), c.get("n"))
                              for c in population.get("columns") or [] if isinstance(c, dict)])
        conn.executemany(
            f"INSERT INTO rules VALUES ({','.join('?' * (8 + len(NUMBER_FIELDS) + 1))})",
            [(r["rule_id"], pmcid, r.get("row_group"), r.get("row_label"), r.get("column_label"), r.get("value"),
              json.dumps(r.get("source")), r.get("stat_type"), *[r.get(f) for f in NUMBER_FIELDS],
              r.get("skip_reason")) for r in rules or []])
