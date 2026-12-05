"""Run one paper's Table-1 tests on the patients of the hospital database that match the paper's population.

Input: the paper record from the pipeline (rules, row_concepts, mdpt_rows) and the matched patient ids
(population_match.py). Output: one result per test: passed / failed / inconclusive, with the numbers.

Which data each test uses:
- condition / drug / procedure rows (% tests): share of the matched patients with the code ever recorded.
- measurement rows (range tests): the matched patients' values of that code.
- measurement category rows (% tests such as "BMI <25"): % of tested patients whose latest value is in the
  category (threshold read from the row label); no clear threshold -> inconclusive.
- demographic rows: sex (% female or male) and age (mean ± SD), from the patients table.
Codes: the row's standard code (code_mapping.py) when the database uses it; otherwise GPT picks the database's own
codes for the row from the database's code list (one call per paper), or none.

Pass/fail rules copied from MDPT (write_validated_tests.py, not changed), so results are comparable with MDPT's tests:
- percentage: SMD = (p_data - p_exp) / sqrt((p_data (100 - p_data) + p_exp (100 - p_exp)) / 2);
  passed if |SMD| < 0.2 and 0.85 <= p_data / p_exp <= 1.15.
- range: share of tested patients whose value is in [range_low, range_high]; passed if 0.9 <= share / 0.95 <= 1.1.
  One change from MDPT: each patient's LATEST value is used. MDPT counts a patient if ANY value is in the range;
  Synthea records height, weight and BMI from childhood on, so "any value" mixes in childhood values. MDPT's own tests
  (the baseline) run through this same runner, so the comparison stays fair.
Inconclusive: no database code for the row, no matched patient has a value, or an unclear demographic row.

Columns: Table 1 often has several columns. GPT labels each column (one call per paper): "population" (the whole
population or a group of it, e.g. treatment arms, cases) or "other" (healthy controls, a different disease). Only
"population" columns are tested; the matched patients stand for the paper's population, not its control group.
"""
import json
import math
import re
from typing import Any, Dict, List, Optional, Set

from json_repair import repair_json

TESTED_KINDS = ("condition", "drug", "procedure", "measurement")

DB_CODES_PROMPT = """
Below are Table-1 rows of a medical paper and, for each kind, the codes that exist in a hospital database.
For each row, choose the database codes that mean the same thing as the row (several if they are subtypes, e.g. all
"type 2 diabetes ..." codes for "Diabetes"), or [] if none does. Choose ONLY codes from the lists.
For measurements, also check the unit: if the paper's unit differs from the database unit, still choose the code
and set "unit_note".
Return JSON only: [{"key": <key>, "codes": ["<code>", ...], "unit_note": "<or empty>"}, ...]

ROWS (JSON):
__ROWS__

DATABASE CODES:
__CODES__
"""


COLUMNS_PROMPT = """
A paper's study population is: __POPULATION__
Below are the column labels of its Table 1. For each column, answer "population" if the column describes the study
population or a part of it (all patients, a treatment arm, cases, a subgroup of the patients), or "other" if it
describes people outside that population (healthy controls, people without the disease, a different disease group).
Return JSON only: [{"key": <key>, "role": "population" | "other"}, ...]

COLUMNS (JSON):
__COLUMNS__
"""


def column_roles(columns: List[str], main_condition: str, chat_fn) -> Dict[str, str]:
    if not columns:
        return {}
    payload = [{"key": i, "column": c} for i, c in enumerate(columns)]
    reply = chat_fn([{"role": "user", "content": COLUMNS_PROMPT.replace("__POPULATION__", main_condition or "unknown")
                      .replace("__COLUMNS__", json.dumps(payload))}], max_new_tokens=1500)
    roles = {}
    for item in _json(reply) or []:
        try:
            roles[columns[int(item["key"])]] = "other" if item.get("role") == "other" else "population"
        except (KeyError, ValueError, IndexError, TypeError):
            continue
    return {c: roles.get(c, "population") for c in columns}


def _json(text: str) -> Any:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def row_key(rule: Dict[str, Any]) -> str:
    return f"{rule.get('row_group') or ''} || {rule.get('row_label') or ''}"


def database_codes(rows: Dict[str, Dict[str, Any]], db, chat_fn) -> Dict[str, Dict[str, Any]]:
    """{row_key: {"codes": [...], "how": "exact" | "gpt" | "none", "unit_note": ...}} for the tested kinds."""
    out, ask = {}, []
    lists = {kind: db.code_list(kind) for kind in {c["kind"] for c in rows.values() if c.get("kind") in TESTED_KINDS}}
    for key, c in rows.items():
        if c.get("kind") not in TESTED_KINDS:
            continue
        valid = set(lists[c["kind"]]["CODE"].astype(str))
        if c.get("concept_code") and str(c["concept_code"]) in valid:
            out[key] = {"codes": [str(c["concept_code"])], "how": "exact", "unit_note": ""}
        else:
            ask.append(key)
    if ask:
        rows_json = [{"key": i, "kind": rows[k]["kind"], "row": k.split(" || ")[1], "section": k.split(" || ")[0],
                      "clean_name": rows[k].get("name")} for i, k in enumerate(ask)]
        code_text = "\n\n".join(
            f"[{kind}]\n" + "\n".join(" | ".join(str(v) for v in r) for r in lst.drop(columns="patients").itertuples(index=False))
            for kind, lst in lists.items())
        reply = chat_fn([{"role": "user", "content": DB_CODES_PROMPT.replace("__ROWS__", json.dumps(rows_json))
                          .replace("__CODES__", code_text)}], max_new_tokens=4000)
        for item in _json(reply) or []:
            try:
                key = ask[int(item["key"])]
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            valid = set(lists[rows[key]["kind"]]["CODE"].astype(str))
            codes = [str(x) for x in item.get("codes") or [] if str(x) in valid]
            out[key] = {"codes": codes, "how": "gpt" if codes else "none", "unit_note": item.get("unit_note") or ""}
    for key in ask:
        out.setdefault(key, {"codes": [], "how": "none", "unit_note": ""})
    return out


def percentage_result(p_data: float, p_exp: float) -> Dict[str, Any]:
    denom = math.sqrt((p_data * (100 - p_data) + p_exp * (100 - p_exp)) / 2)
    smd = (p_data - p_exp) / denom if denom else 0.0
    ratio = p_data / p_exp if p_exp else math.inf
    passed = abs(smd) < 0.2 and 0.85 <= ratio <= 1.15
    return {"data_value": round(p_data, 2), "smd": round(smd, 3), "ratio": round(ratio, 3) if ratio != math.inf else None,
            "result": "passed" if passed else "failed"}


def range_result(events, low: float, high: float) -> Dict[str, Any]:
    """events: one row per measurement (PATIENT, DATE, VALUE); each patient's latest value is tested."""
    latest = events.sort_values("DATE").groupby("PATIENT")["VALUE"].last()
    share = latest.between(low, high).mean()
    passed = 0.9 <= share / 0.95 <= 1.1
    return {"data_value": round(100 * float(share), 2), "data_mean_latest": round(float(latest.mean()), 2),
            "result": "passed" if passed else "failed"}


_NUM = r"(-?\d+(?:\.\d+)?)"


def category_bounds(label: str):
    """A Table-1 category row of a measurement ("<25", "18.5–23.9", "≥ 24.0", "65+") -> a test on a value, or None."""
    text = (label or "").replace("≥", ">=").replace("≤", "<=").replace("–", "-").replace("—", "-")
    m = re.search(r"(>=|<=|<|>)\s*" + _NUM, text)
    if m:
        op, x = m.group(1), float(m.group(2))
        return {">=": lambda v: v >= x, "<=": lambda v: v <= x, "<": lambda v: v < x, ">": lambda v: v > x}[op]
    m = re.search(_NUM + r"\s*(?:-|to)\s*" + _NUM, text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return lambda v: (v >= lo) & (v <= hi)
    m = re.search(_NUM + r"\s*(?:\+|or more|and above|or older)", text)
    if m:
        x = float(m.group(1))
        return lambda v: v >= x
    return None


def demographic_test(row: Dict[str, str], patients, label: str = "") -> Dict[str, Any]:
    label = f"{row.get('description', '')}".lower()
    bounds = category_bounds(label)
    if row["comparison_type"] == "percentage" and bounds and re.search(r"\bage\b|years", row.get("description", "").lower()):
        share = 100 * bounds(patients["AGE"].astype(float)).mean()
        return percentage_result(share, float(row["expected_value"]))
    if row["comparison_type"] == "percentage":
        female = re.search(r"\b(female|women|woman|girls?)\b", label)
        male = re.search(r"\b(male|men|man|boys?)\b", label)
        if bool(female) == bool(male):
            return {"result": "inconclusive", "reason": "demographic row is not clearly female or male"}
        share = 100 * (patients["GENDER"] == ("F" if female else "M")).mean()
        return percentage_result(share, float(row["expected_value"]))
    if re.search(r"\bage\b", label):
        ages = patients["AGE"].astype(float)
        share = ages.between(float(row["range_low"]), float(row["range_high"])).mean()
        return {"data_value": round(100 * share, 2), "data_mean_latest": round(float(ages.mean()), 2),
                "result": "passed" if 0.9 <= share / 0.95 <= 1.1 else "failed"}
    return {"result": "inconclusive", "reason": "demographic row other than sex or age"}


def run_tests(paper: Dict[str, Any], patient_ids: Set[str], db, chat_fn, main_condition: str = "") -> List[Dict[str, Any]]:
    rows = paper.get("row_concepts") or {}
    roles = column_roles(list(dict.fromkeys(r["column_label"] for r in paper.get("mdpt_rows") or [])),
                         main_condition, chat_fn)
    rules = {r["rule_id"]: r for r in paper.get("rules") or []}
    codes = database_codes(rows, db, chat_fn)
    patients = db.patients.loc[sorted(patient_ids)]
    results = []
    for row in paper.get("mdpt_rows") or []:
        rule = rules[row["rule_id"]]
        key = row_key(rule)
        concept = rows.get(key, {})
        kind = concept.get("kind", "other")
        base = {"rule_id": row["rule_id"], "row": key, "column": row["column_label"],
                "column_role": roles.get(row["column_label"], "population"),
                "kind": kind, "test": row["comparison_type"], "expected": row["expected_value"],
                "range": [row["range_low"], row["range_high"]] if row["comparison_type"] == "range" else None,
                "n_patients": len(patients)}
        if base["column_role"] == "other":
            results.append({**base, "result": "not_tested", "reason": "column is not the paper's population"})
            continue
        if kind == "demographic":
            results.append({**base, **demographic_test(row, patients, rule.get("row_label") or "")})
            continue
        if kind not in TESTED_KINDS:
            results.append({**base, "result": "inconclusive", "reason": f"row kind '{kind}' is not tested"})
            continue
        found = codes.get(key, {"codes": [], "how": "none"})
        base.update(db_codes=found["codes"], code_match=found["how"], unit_note=found.get("unit_note", ""))
        if not found["codes"]:
            results.append({**base, "result": "inconclusive", "reason": "no database code for this row"})
            continue
        events = db.table(kind)
        events = events[events["CODE"].isin(found["codes"]) & events["PATIENT"].isin(patient_ids)]
        if row["comparison_type"] == "percentage" and kind == "measurement":
            # a category of a measurement (e.g. "BMI <25"): % of tested patients whose latest value is in the category
            bounds = category_bounds(rule.get("row_label") or "")
            if bounds is None or events.empty:
                results.append({**base, "result": "inconclusive",
                                "reason": "measurement category without a clear threshold" if bounds is None
                                else "no values for this code in the matched patients"})
                continue
            latest = events.sort_values("DATE").groupby("PATIENT")["VALUE"].last()
            share = 100 * bounds(latest).mean()
            results.append({**base, "n_tested": int(len(latest)), **percentage_result(share, float(row["expected_value"]))})
            continue
        if row["comparison_type"] == "percentage":
            if not len(patients):
                results.append({**base, "result": "inconclusive", "reason": "no matched patients"})
                continue
            share = 100 * events["PATIENT"].nunique() / len(patients)
            results.append({**base, **percentage_result(share, float(row["expected_value"]))})
        else:
            if kind != "measurement" or events.empty:
                results.append({**base, "result": "inconclusive", "reason": "no values for this code in the matched patients"})
                continue
            res = range_result(events, float(row["range_low"]), float(row["range_high"]))
            results.append({**base, "n_tested": int(events["PATIENT"].nunique()), **res})
    return results
