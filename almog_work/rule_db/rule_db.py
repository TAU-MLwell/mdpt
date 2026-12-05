"""SQLite rule database: papers, their population record and its validation, and one rule per Table-1 cell.

Every rule keeps its provenance: the paper (PMCID), the Table-1 row/column labels, the exact cell text, and the
[tr, cell] positions in the PMC XML it was read from. Re-running a paper replaces its rows.

Tables:
- papers(pmcid, title, run_id, created_at, table1_found, table1_problems, status, error)
- populations(pmcid, population_text, codes_json, validated_items, total_items): the paper's own sentences about the
  study population (word for word, joined) and the codes the paper states
- population_items(pmcid, item, value, quote, quote_found, verdict, explanation, validated): one per sentence / code
- rules(rule_id, pmcid, row_group, row_label, column_label, value, source_json, stat_type, numbers..., skip_reason)
- row_concepts(pmcid, row_key, kind, name, status, concept_id, concept_name, vocabulary_id, concept_code, domain_id,
  candidates): the standard code of each distinct Table-1 row (code_mapping.py); row_key = "row_group || row_label"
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
    population_text TEXT, codes_json TEXT, validated_items INTEGER, total_items INTEGER
);
CREATE TABLE IF NOT EXISTS population_items (
    pmcid TEXT REFERENCES papers(pmcid), item TEXT, value TEXT, quote TEXT,
    quote_found INTEGER, verdict TEXT, explanation TEXT, validated INTEGER
);
CREATE TABLE IF NOT EXISTS rules (
    rule_id TEXT PRIMARY KEY, pmcid TEXT REFERENCES papers(pmcid),
    row_group TEXT, row_label TEXT, column_label TEXT, value TEXT, source_json TEXT,
    stat_type TEXT, n REAL, denominator REAL, percent REAL, mean REAL, sd REAL,
    center REAL, low REAL, high REAL, number REAL, skip_reason TEXT
);
CREATE TABLE IF NOT EXISTS row_concepts (
    pmcid TEXT REFERENCES papers(pmcid), row_key TEXT, kind TEXT, name TEXT, status TEXT,
    concept_id TEXT, concept_name TEXT, vocabulary_id TEXT, concept_code TEXT, domain_id TEXT, candidates INTEGER
);
"""

NUMBER_FIELDS = ["n", "denominator", "percent", "mean", "sd", "center", "low", "high", "number"]


def connect(path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(path or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def save_paper(conn: sqlite3.Connection, paper: Dict[str, Any], population: Optional[Dict[str, Any]] = None,
               items: Optional[List[Dict[str, Any]]] = None, rules: Optional[List[Dict[str, Any]]] = None,
               concepts: Optional[Dict[str, Dict[str, Any]]] = None) -> None:
    """Replace everything stored for paper["pmcid"] with the given paper row, population, items, rules and row codes."""
    pmcid = paper["pmcid"]
    with conn:
        for table in ("row_concepts", "rules", "population_items", "populations", "papers"):
            conn.execute(f"DELETE FROM {table} WHERE pmcid = ?", (pmcid,))
        conn.execute("INSERT INTO papers VALUES (?,?,?,?,?,?,?,?)",
                     (pmcid, paper.get("title"), paper.get("run_id"), paper.get("created_at"),
                      int(bool(paper.get("table1_found"))), json.dumps(paper.get("table1_problems") or []),
                      paper.get("status"), paper.get("error")))
        if population is not None:
            items = items or []
            conn.execute("INSERT INTO populations VALUES (?,?,?,?,?)",
                         (pmcid, " ".join(population.get("population_text") or []),
                          json.dumps(population.get("codes") or [], ensure_ascii=False),
                          sum(bool(i.get("validated")) for i in items), len(items)))
            conn.executemany("INSERT INTO population_items VALUES (?,?,?,?,?,?,?,?)",
                             [(pmcid, i["item"], json.dumps(i.get("value"), ensure_ascii=False), i.get("quote"),
                               int(bool(i.get("quote_found"))), i.get("verdict"), i.get("explanation"),
                               int(bool(i.get("validated")))) for i in items])
        conn.executemany(
            f"INSERT INTO rules VALUES ({','.join('?' * (8 + len(NUMBER_FIELDS) + 1))})",
            [(r["rule_id"], pmcid, r.get("row_group"), r.get("row_label"), r.get("column_label"), r.get("value"),
              json.dumps(r.get("source")), r.get("stat_type"), *[r.get(f) for f in NUMBER_FIELDS],
              r.get("skip_reason")) for r in rules or []])
        conn.executemany("INSERT INTO row_concepts VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         [(pmcid, key, c.get("kind"), c.get("name"), c.get("status"),
                           None if c.get("concept_id") is None else str(c.get("concept_id")), c.get("concept_name"),
                           c.get("vocabulary_id"), c.get("concept_code"), c.get("domain_id"), c.get("candidates"))
                          for key, c in (concepts or {}).items()])
