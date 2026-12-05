"""Match a paper's population to the hospital database: which patients are like the paper's, how many, relevant?

1. GPT reads the paper's population block (its own sentences + codes) and the database's list of conditions, and
   returns a filter: condition groups (chosen ONLY from the list; a patient must have every group, e.g. stroke AND
   hypertension, and any code within a group), age range, sex, and the criteria the database cannot check (e.g.
   "Japan", "admitted to ICU").
2. Code applies the filter to the database and counts the patients.
3. Relevant = the population's defining condition exists in the database (or the population is not defined by a
   condition) and at least MIN_PATIENTS patients match.

The population block stays one block (advisor decision 2026-11-20); the filter is derived from it only here, at
matching time, for one specific database.
"""
import json
import re
from typing import Any, Dict, Optional

from json_repair import repair_json

MIN_PATIENTS = 50

MATCH_PROMPT = """
You decide whether the population of a medical paper exists in a hospital database, and how to find it.

PAPER POPULATION (sentences copied from the paper):
__POPULATION__

CODES STATED IN THE PAPER: __CODES__

DATABASE CONDITIONS (code | description | patients):
__CONDITIONS__

Return JSON only:
{"main_condition": "<the disease or group that defines the population, or 'general population'>",
 "condition_groups": [["<codes for condition 1>"], ["<codes for condition 2>"]],
     (one group per condition that EVERY patient must have, e.g. "stroke with hypertension" = a stroke group and a
      hypertension group; within a group, any code counts; [] if general population or not in the list)
 "condition_in_database": <true if the main condition is in the list, or the population is a general or
                          healthy population (e.g. "adults in the community"); false if the population is defined
                          by something not in the list (a disease, a planned surgery or procedure, a hospital
                          service such as ICU or emergency team)>,
 "age_min": <number or null>, "age_max": <number or null>,
 "sex": "female" | "male" | null,
 "not_checkable": ["<criteria the database cannot check, e.g. country, hospital, ICU admission, a procedure>"],
 "explanation": "<one sentence>"}
Rules: choose codes ONLY from the list; in each group include every listed code that means that condition or a
subtype of it (e.g. for type 2 diabetes also 'Neuropathy due to type 2 diabetes'). Do not invent codes.
Never use a different condition in place of the defining one (e.g. 'Normal pregnancy' does not mean preeclampsia or
gestational hypertension): if the defining condition itself is not in the list, condition_in_database is false.
condition_in_database depends ONLY on the defining condition. A severity, stage or control status of a listed
condition (e.g. primary, uncontrolled or resistant hypertension -> 'Hypertension') counts as that condition. Country,
hospital, ethnicity, treatment or other details never make it false: put them in not_checkable.
"""


def _json(text: str) -> Any:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def population_criteria(population: Optional[Dict[str, Any]], condition_list, chat_fn) -> Dict[str, Any]:
    population = population or {}
    sentences = population.get("population_text") or []
    codes = "; ".join(f"{c.get('system')} {c.get('code')} ({c.get('meaning')})" for c in population.get("codes") or [])
    table = "\n".join(f"{r.CODE} | {r.DESCRIPTION} | {r.patients}" for r in condition_list.itertuples())
    prompt = (MATCH_PROMPT.replace("__POPULATION__", "\n".join(sentences) or "(none)")
              .replace("__CODES__", codes or "(none)").replace("__CONDITIONS__", table))
    criteria = _json(chat_fn([{"role": "user", "content": prompt}], max_new_tokens=3000)) or {}
    valid = set(condition_list["CODE"].astype(str))
    groups = criteria.get("condition_groups")
    if groups is None:  # older answer format: one flat list
        groups = [criteria.get("database_codes") or []]
    groups = [g if isinstance(g, list) else [g] for g in groups]
    chosen = [str(c) for g in groups for c in g]
    criteria["condition_groups"] = [kept for g in groups if (kept := [str(c) for c in g if str(c) in valid])]
    criteria["database_codes"] = [c for g in criteria["condition_groups"] for c in g]
    criteria["invalid_codes_dropped"] = [c for c in chosen if c not in valid]
    return criteria


def match_population(db, criteria: Dict[str, Any]):
    """Patient ids that fit the criteria, and the decision record."""
    patients = db.patients
    ids = set(patients.index)
    groups = criteria.get("condition_groups")
    if groups is None:
        groups = [criteria["database_codes"]] if criteria.get("database_codes") else []
    for group in groups:  # every group (AND), any code within a group (OR)
        ids &= db.patients_with(group)
    selected = patients.loc[sorted(ids)]
    if criteria.get("age_min") is not None:
        selected = selected[selected["AGE"] >= float(criteria["age_min"])]
    if criteria.get("age_max") is not None:
        selected = selected[selected["AGE"] <= float(criteria["age_max"])]
    sex = (criteria.get("sex") or "").lower()
    if sex in ("female", "male"):
        selected = selected[selected["GENDER"] == sex[0].upper()]
    n = len(selected)
    in_db = bool(criteria.get("condition_in_database"))
    if not in_db:
        relevant, reason = False, f"main condition '{criteria.get('main_condition')}' is not in the database"
    elif n < MIN_PATIENTS:
        relevant, reason = False, f"only {n} matching patients (< {MIN_PATIENTS})"
    else:
        relevant, reason = True, f"{n} matching patients"
    return set(selected.index), {"n_patients": n, "relevant": relevant, "reason": reason}
