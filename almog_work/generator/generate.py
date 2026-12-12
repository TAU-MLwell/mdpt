"""Generator: turn the papers of a pipeline run into tests for one researcher's dataset, using only its data profile.

The researcher's dataset IS their population. For each paper (pipeline run papers/*.json):
1. Relevance (relevance.py): is the paper's study population the same kind of patients as the dataset's?
   Papers that are not compatible give no tests.
2. Whole-population values: only the paper's whole study population is compared with the dataset.
   - If Table 1 has a total column (Total / Overall / All), that column is used.
   - Otherwise the population columns are combined, weighted by their n: percentages as sum(n_i p_i) / N; means and
     SDs as the pooled mean and SD. A single population column is used as it is.
   - Columns describing people outside the population (e.g. healthy controls; GPT column roles) are left out.
   - Row-percentage tables (shares add up to 100% across a row) use only a total column.
3. Rows that are not baseline characteristics are not tested: outcome, complication and follow-up rows (OUTCOME_ROW),
   and rows whose expected share is 0% (MDPT's ratio test divides by it).
4. Tests:
   - condition / drug / procedure, n (%): share of the dataset's patients with any of the codes at baseline;
   - measurement, mean ± SD: the dataset's mean compared with the paper's by the standardized mean difference;
   - measurement category, n (%) (e.g. "BMI >= 30"): share of patients whose baseline value is in the category;
   - sex n (%); age mean ± SD or age category.
   The unit printed in the row (e.g. µmol/L) is recorded; the runner converts it to the dataset's unit.
5. Codes (codes.py) in the dataset's coding system; newborn codes are excluded for adult populations.
Nothing here reads patient data. Output: data/generated/<time>_<profile>_<label>/ with papers/<pmcid>.json,
tests.csv (MDPT test-matrix columns + extra columns), summary.csv, config.json.

Usage (from almog_work/):
    .venv/bin/python generator/generate.py --pipeline-run data/pipeline_runs/<run> \
        --profile data_profile/profiles/mimic_heart_failure.json --label test
"""
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
for sub in ("common", "rule_db", "data_profile", "generator"):
    sys.path.insert(0, str(ROOT / sub))
from openai_client import run_gpt_chat  # noqa: E402
from units import extract_unit  # noqa: E402
from data_profile import load_profile  # noqa: E402
from mdpt_export import MDPT_COLUMNS  # noqa: E402
from codes import KIND_DOMAINS, select_codes  # noqa: E402
from relevance import decide  # noqa: E402

OUT_DIR = ROOT / "data" / "generated"
TOTAL_COLUMN = re.compile(r"\b(total|overall|all patients|all|whole|entire)\b", re.I)
OUTCOME_ROW = re.compile(r"\b(outcomes?|complications?|follow[- ]?up|during (the )?(study|follow|hospital|admission|stay)|"
                         r"after (surgery|treatment|delivery|discharge)|post[- ]?(operative|treatment|discharge)|"
                         r"in[- ]hospital|incident|events?|mortality|death|died|readmission|recurrence)\b", re.I)
EXPORTABLE = ("count_percent", "percent", "mean_sd")
NUM = r"(-?\d+(?:\.\d+)?)"
COLUMNS_PROMPT = """
A paper's study population is: __POPULATION__
Below are the column labels of its Table 1. For each column, answer "population" if the column describes the study
population or a part of it (all patients, a treatment arm, cases, a subgroup of the patients), or "other" if it
describes people outside that population (healthy controls, people without the disease, a different disease group).
Return JSON only: [{"key": <key>, "role": "population" | "other"}, ...]

COLUMNS (JSON):
__COLUMNS__
"""


def _json(text: str) -> Any:
    from json_repair import repair_json
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def row_key(rule: Dict[str, Any]) -> str:
    return f"{rule.get('row_group') or ''} || {rule.get('row_label') or ''}"


def parse_category(label: str) -> Optional[Dict[str, float]]:
    """A category row of a measurement ("<25", "18.5–23.9", "≥ 24.0", "65+") -> {"min", "max", inclusive flags}."""
    text = (label or "").replace("≥", ">=").replace("≤", "<=").replace("–", "-").replace("—", "-")
    m = re.search(r"(>=|<=|<|>)\s*" + NUM, text)
    if m:
        op, x = m.group(1), float(m.group(2))
        return {"min": x, "min_inclusive": op == ">="} if op in (">", ">=") else {"max": x, "max_inclusive": op == "<="}
    m = re.search(NUM + r"\s*(?:-|to)\s*" + NUM, text)
    if m:
        return {"min": float(m.group(1)), "min_inclusive": True, "max": float(m.group(2)), "max_inclusive": True}
    m = re.search(NUM + r"\s*(?:\+|or more|and above|or older)", text)
    if m:
        return {"min": float(m.group(1)), "min_inclusive": True}
    return None


def column_n(label: str) -> Optional[int]:
    m = re.search(r"\bn\s*=\s*([\d,]+)", label or "", re.I)
    return int(m.group(1).replace(",", "")) if m else None


def column_roles(columns: List[str], main_condition: str, chat_fn) -> Dict[str, str]:
    if not columns:
        return {}
    payload = [{"key": i, "column": c} for i, c in enumerate(columns)]
    reply = chat_fn([{"role": "user", "content": COLUMNS_PROMPT.replace("__POPULATION__", main_condition or "unknown")
                      .replace("__COLUMNS__", json.dumps(payload, ensure_ascii=False))}], max_new_tokens=1500)
    roles = {}
    for item in _json(reply) or []:
        try:
            roles[columns[int(item["key"])]] = "other" if item.get("role") == "other" else "population"
        except (KeyError, ValueError, IndexError, TypeError, AttributeError):
            continue
    return {c: roles.get(c, "population") for c in columns}


def row_percentage_table(rules: List[Dict[str, Any]]) -> bool:
    """True if most rows' percentages add up to ~100% across the (non-total) columns: a row-percentage table."""
    by_row: Dict[str, List[float]] = {}
    for r in rules:
        if r.get("stat_type") in ("count_percent", "percent") and r.get("percent") is not None \
                and not TOTAL_COLUMN.search(r.get("column_label") or ""):
            by_row.setdefault(row_key(r), []).append(float(r["percent"]))
    rows = [v for v in by_row.values() if len(v) >= 2]
    if len(rows) < 3:
        return False
    return sum(abs(sum(v) - 100) <= 1.5 for v in rows) / len(rows) >= 0.6


def demographic_target(rule: Dict[str, Any], comparison: str) -> Optional[Dict[str, Any]]:
    text = f"{rule.get('row_group') or ''} {rule.get('row_label') or ''}".lower()
    if comparison == "percentage":
        female = re.search(r"\b(female|women|woman|girls?)\b", text)
        male = re.search(r"\b(male|men|man|boys?)\b", text)
        if bool(female) != bool(male):
            return {"target": "sex", "sex": "female" if female else "male"}
        if re.search(r"\bage\b|years", text) and (category := parse_category(rule.get("row_label") or "")):
            return {"target": "age_category", "category": category}
        return None
    if re.search(r"\bage\b", text):
        return {"target": "age_mean"}
    return None


def cell_n(rule: Dict[str, Any]) -> Optional[float]:
    """Number of patients behind a cell: the column's n, or count / percent for n (%) cells."""
    n = column_n(rule.get("column_label") or "")
    if n:
        return float(n)
    if rule.get("denominator"):
        return float(rule["denominator"])
    if rule.get("stat_type") == "count_percent" and rule.get("n") and rule.get("percent"):
        return float(rule["n"]) * 100 / float(rule["percent"])
    return None


def whole_population(cells: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine one row's cells (one per population column) into the whole population's value, weighted by n."""
    kinds = {c["stat_type"] if c["stat_type"] != "percent" else "count_percent" for c in cells}
    if len(kinds) != 1:
        return {"error": "the row mixes value types across columns"}
    if len(cells) == 1:
        c = cells[0]
        return {"stat": c["stat_type"], "percent": c.get("percent"), "mean": c.get("mean"), "sd": c.get("sd"),
                "n": cell_n(c)}
    ns = [cell_n(c) for c in cells]
    if any(n is None for n in ns):
        return {"error": "cannot combine the group columns: their sizes are unknown"}
    total = sum(ns)
    if kinds == {"count_percent"}:
        return {"stat": "count_percent", "percent": sum(n * c["percent"] for n, c in zip(ns, cells)) / total, "n": total}
    mean = sum(n * c["mean"] for n, c in zip(ns, cells)) / total
    var = (sum((n - 1) * c["sd"] ** 2 for n, c in zip(ns, cells)) +
           sum(n * (c["mean"] - mean) ** 2 for n, c in zip(ns, cells))) / (total - 1)
    return {"stat": "mean_sd", "mean": mean, "sd": var ** 0.5, "n": total}


def build_tests(paper: Dict[str, Any], profile: Dict[str, Any], main_condition: str, chat_fn,
                adult: bool = False) -> List[Dict[str, Any]]:
    rules = [r for r in paper.get("rules") or [] if r.get("stat_type") in EXPORTABLE and not r.get("skip_reason")]
    concepts = paper.get("row_concepts") or {}
    columns = list(dict.fromkeys(r["column_label"] for r in rules))
    roles = column_roles(columns, main_condition, chat_fn)
    population_columns = [c for c in columns if roles.get(c, "population") == "population"]
    total_column = next((c for c in population_columns if TOTAL_COLUMN.search(c)), None)
    group_columns = [c for c in population_columns if c != total_column]
    row_pct = row_percentage_table(rules)
    by_row: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for r in rules:
        by_row.setdefault(row_key(r), {})[r["column_label"]] = r
    tests, to_code = [], {}
    for i, (key, cells) in enumerate(by_row.items()):
        first = next(iter(cells.values()))
        concept = concepts.get(key, {})
        kind = concept.get("kind", "other")
        test = {"test_id": f"{paper['pmcid']}:row{i}", "pmcid": paper["pmcid"], "row": key.strip(" |"), "kind": kind,
                "concept": concept.get("name"), "column": "", "columns_used": [], "comparison": "", "expected": None,
                "expected_sd": None, "expected_n": None, "category": None, "paper_unit": None,
                "value_text": " | ".join(f"{c}: {r.get('value')}" for c, r in cells.items()),
                "source": [r.get("source") for r in cells.values()], "codes": [], "code_names": [], "codes_how": "",
                "target": None, "status": "testable", "reason": ""}
        tests.append(test)
        if total_column and total_column in cells:
            used = [total_column]
        elif row_pct and first.get("stat_type") != "mean_sd":
            test.update(status="not_testable", reason="row percentages and no total column")
            continue
        else:
            used = [c for c in group_columns if c in cells]
            if not used or len(used) < len(group_columns):
                test.update(status="not_testable", reason="the row is missing in some population columns")
                continue
        value = whole_population([cells[c] for c in used])
        test.update(column=used[0] if len(used) == 1 else f"combined: {' + '.join(used)}", columns_used=used)
        if "error" in value:
            test.update(status="not_testable", reason=value["error"])
            continue
        test.update(comparison="percentage" if value["stat"] == "count_percent" else "mean",
                    expected=round(value["percent"] if value["stat"] == "count_percent" else value["mean"], 4),
                    expected_sd=round(value["sd"], 4) if value.get("sd") is not None else None,
                    expected_n=round(value["n"]) if value.get("n") else None,
                    paper_unit=extract_unit(first.get("row_label") or "") or extract_unit(first.get("row_group") or ""))
        if OUTCOME_ROW.search(f"{first.get('row_group') or ''} {first.get('row_label') or ''}"):
            test.update(status="not_testable", reason="outcome, complication or follow-up row (not a baseline value)")
        elif test["comparison"] == "percentage" and test["expected"] == 0:
            test.update(status="not_testable", reason="expected share is 0% (the ratio test divides by it)")
        elif kind == "demographic":
            target = demographic_target(first, test["comparison"])
            if target:
                test.update(**target)
            else:
                test.update(status="not_testable", reason="demographic row other than sex or age, or unclear")
        elif kind in KIND_DOMAINS:
            if kind == "measurement" and test["comparison"] == "percentage":
                category = parse_category(first.get("row_label") or "")
                if category is None:
                    test.update(status="not_testable", reason="measurement category without a clear threshold")
                else:
                    test["category"] = category
            if test["status"] == "testable":
                context = f"{first.get('row_group') or ''} {first.get('row_label') or ''}".strip()
                to_code.setdefault((kind, concept.get("name") or "", context), []).append(test)
        else:
            test.update(status="not_testable", reason=f"row kind '{kind}' is not tested (outcome, score, other)")
    queries = [{"name": name, "kind": kind, "context": context} for kind, name, context in to_code]
    for tests_for, result in zip(to_code.values(), select_codes(queries, profile, chat_fn, exclude_newborn=adult)):
        for t in tests_for:
            t.update(codes=result["codes"], code_names=result["names"], codes_how=result["how"])
            if not result["codes"]:
                t.update(status="not_testable", reason="no code for this row in the dataset's coding system")
            else:  # labs or vitals for measurements; "_category" for a category row such as "BMI >= 30"
                t["target"] = result["domain"] + ("_category" if t["category"] else "")
    return tests


def run_paper(paper: Dict[str, Any], profile: Dict[str, Any], chat_fn=run_gpt_chat,
              force_compatible: bool = False) -> Dict[str, Any]:
    relevance = decide(paper.get("population"), profile, chat_fn)
    if force_compatible and not relevance["compatible"]:   # development / acceptance checks only
        relevance.update(compatible=True, forced=True)
    out = {"pmcid": paper["pmcid"], "title": (paper.get("paper") or {}).get("title"), "relevance": relevance,
           "tests": [], "status": "not_compatible", "reason": relevance.get("reason", "")}
    if not relevance["compatible"]:
        return out
    adult = relevance.get("age_min") is not None and relevance["age_min"] >= 18
    out["tests"] = build_tests(paper, profile, relevance.get("main_condition") or "", chat_fn, adult=adult)
    out.update(status="compatible", reason=relevance.get("reason", ""))
    return out


def mdpt_csv_row(test: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, str]:
    role = profile["roles"].get((test["target"] or "").replace("_category", ""), {})
    mean = test["comparison"] == "mean" and test["expected_sd"] is not None
    row = {c: "" for c in MDPT_COLUMNS}
    row.update(flag=test["kind"], column_name=role.get("code", ""), codes=json.dumps(test["codes"]),
               value_column_name=role.get("value", ""), description=f"{test['row']} [{test['column']}]",
               expected_value="" if test["expected"] is None else str(test["expected"]),
               comparison_type=test["comparison"],
               range_low=str(round(test["expected"] - 1.96 * test["expected_sd"], 4)) if mean else "",
               range_high=str(round(test["expected"] + 1.96 * test["expected_sd"], 4)) if mean else "",
               references=f"PMC article {test['pmcid']}, Table 1, XML cells {test['source']}", fixed="False",
               remove="False")
    row.update(pmcid=test["pmcid"], test_id=test["test_id"], target=test["target"] or "", status=test["status"],
               reason=test["reason"], codes_how=test["codes_how"], expected_sd=test["expected_sd"] or "",
               expected_n=test["expected_n"] or "", paper_unit=test["paper_unit"] or "")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pipeline-run", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--label", default="run")
    parser.add_argument("--pmcids", nargs="*")
    parser.add_argument("--force-compatible", action="store_true",
                        help="DEVELOPMENT ONLY: make tests even for papers judged not compatible (to check mechanics)")
    args = parser.parse_args()
    profile = load_profile(args.profile)
    out = OUT_DIR / f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{profile['name']}_{args.label}"
    (out / "papers").mkdir(parents=True)
    (out / "config.json").write_text(json.dumps({"pipeline_run": args.pipeline_run, "profile": args.profile,
                                                 "force_compatible": args.force_compatible,
                                                 "profile_content": profile}, indent=2))
    summary, csv_rows = [], []
    for f in sorted(Path(args.pipeline_run, "papers").glob("*.json")):
        paper = json.loads(f.read_text())
        if (paper.get("paper") or {}).get("status") != "ok" or (args.pmcids and paper["pmcid"] not in args.pmcids):
            continue
        result = run_paper(paper, profile, force_compatible=args.force_compatible)
        (out / "papers" / f.name).write_text(json.dumps(result, indent=1, ensure_ascii=False))
        csv_rows += [mdpt_csv_row(t, profile) for t in result["tests"]]
        line = {"pmcid": result["pmcid"], "status": result["status"],
                "main_condition": result["relevance"].get("main_condition"),
                "conditions": "; ".join(result["relevance"]["conditions"]),
                "study_period": result["relevance"].get("study_period"),
                "tests": len(result["tests"]), "testable": sum(t["status"] == "testable" for t in result["tests"]),
                "reason": result["reason"]}
        print(line, flush=True)
        summary.append(line)
    extra = ["pmcid", "test_id", "target", "status", "reason", "codes_how", "expected_sd", "expected_n", "paper_unit"]
    for name, rows, fields in (("tests.csv", csv_rows, MDPT_COLUMNS + extra), ("summary.csv", summary, None)):
        if rows:
            with open(out / name, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields or list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    print(f"\nOutput: {out}")


if __name__ == "__main__":
    main()
