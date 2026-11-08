"""Table-1 cells -> rules, and rules -> rows in MDPT's test-matrix CSV format.

MDPT format (read from the MDPT repo, not changed): example_results/*/validated/test_csvs/*.csv and
write_validated_tests.py. Columns: flag, column_name, codes, data_type, value_column_name, description,
expected_value, expected_value_max, expected_value_min, range_low, range_high, comparison_type, references,
fixed, remove. How MDPT tests them:
- comparison_type "percentage": % of patients with the codes vs expected_value (SMD < 0.2 and ratio 0.85-1.15).
- comparison_type "range" (lab/procedure): about 95% of measured values must fall in [range_low, range_high].

Mapping used here:
- n (%) or % -> percentage, expected_value = the percent.
- mean ± SD -> range, mean ± 1.96 SD (95% of a normal distribution), expected_value = the mean.
- median (IQR), median (range), number, unknown -> not exported (MDPT has no matching test); kept in the database.
OMOP `codes` are left empty: mapping row labels to OMOP concepts needs MDPT's OHDSI vector database.
Extra columns after MDPT's (pmcid, rule_id, column_label, population, population_kind, population_validated)
keep the provenance; MDPT reads columns by name, so extra columns do not change its behaviour.
"""
import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

from value_parser import STATISTIC_COLUMN, parse_value

MDPT_COLUMNS = ["flag", "column_name", "codes", "data_type", "value_column_name", "description", "expected_value",
                "expected_value_max", "expected_value_min", "range_low", "range_high", "comparison_type",
                "references", "fixed", "remove"]
EXTRA_COLUMNS = ["pmcid", "rule_id", "column_label", "population", "population_kind", "population_validated"]


def rules_from_table(pmcid: str, table: Dict[str, Any], column_kinds: Optional[Dict[str, str]] = None,
                     table_hint: str = "") -> List[Dict[str, Any]]:
    """One rule per Table-1 cell (table from pmc_table_xml.table_from_xml(..., with_source=True)).

    column_kinds: column_label -> kind from the population record ("whole_cohort", "subgroup", "statistic").
    A column is a statistic column when the population record says so or its label looks like one (P value...).
    """
    column_kinds = column_kinds or {}
    rules = []
    for i, cell in enumerate(table.get("cells") or []):
        column = cell.get("column_label") or ""
        rule = {"rule_id": f"{pmcid}:T1:{i}", "pmcid": pmcid, "row_group": cell.get("row_group"), "row_label": cell.get("row_label"),
                "column_label": column, "value": cell.get("value"), "source": cell.get("source")}
        leaf = column.split(":")[-1]
        if column_kinds.get(column) == "statistic" or STATISTIC_COLUMN.search(leaf):
            rule.update(stat_type="statistic", skip_reason="statistic column (P value, test statistic, ...)")
        else:
            parsed = parse_value(cell.get("value") or "",
                                 [cell.get("row_label"), cell.get("row_group"), column, table_hint])
            rule.update(parsed)
            if parsed["stat_type"] not in ("count_percent", "percent", "mean_sd"):
                rule["skip_reason"] = f"{parsed['stat_type']}: no matching MDPT test"
        rules.append(rule)
    return rules


def _fmt(x: Optional[float]) -> str:
    return "" if x is None else f"{round(x, 4):g}"


def mdpt_row(rule: Dict[str, Any], population: Dict[str, Any], validated: bool) -> Optional[Dict[str, str]]:
    """The MDPT test row for one rule, or None when the rule is not exportable."""
    if rule.get("skip_reason"):
        return None
    label = rule.get("row_label") or ""
    description = f"{rule['row_group']}: {label}" if rule.get("row_group") else label
    row = {c: "" for c in MDPT_COLUMNS + EXTRA_COLUMNS}
    row.update(description=description, codes="[]", fixed="False", remove="False",
               references=f"PMC article {rule['pmcid']}, Table 1, row '{label}', column '{rule['column_label']}'"
                          f" (XML cell {rule.get('source')})",
               pmcid=rule["pmcid"], rule_id=rule["rule_id"], column_label=rule["column_label"],
               population=population.get("population") or "", population_kind=population.get("kind") or "",
               population_validated=str(validated))
    if rule["stat_type"] in ("count_percent", "percent"):
        row.update(flag="diagnosis", column_name="condition_concept_id", data_type="integer",
                   expected_value=_fmt(rule["percent"]), comparison_type="percentage")
    else:  # mean_sd
        row.update(flag="lab", column_name="measurement_concept_id", data_type="float",
                   value_column_name="value_as_number", expected_value=_fmt(rule["mean"]),
                   range_low=_fmt(rule["mean"] - 1.96 * rule["sd"]), range_high=_fmt(rule["mean"] + 1.96 * rule["sd"]),
                   comparison_type="range")
    return row


def write_mdpt_csv(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MDPT_COLUMNS + EXTRA_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
