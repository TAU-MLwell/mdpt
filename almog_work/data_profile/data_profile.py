"""Data profile: the input that describes a dataset to the pipeline. The pipeline never sees patient data.

In a hospital the data sits in an isolated environment. Everything the test generator may know about the data is in
this profile: who the patients are, how the tables are built, and which coding systems they use. The tests it writes
are then run inside the data environment by the runner, which is the only part that reads patient data.

The profile is a superset of MDPT's input (its disease-definition JSON + data dictionary CSV), so the same profile can
also run MDPT (`to_mdpt_definition`).

Fields (JSON):

    name                      required  short id of the dataset, e.g. "mimic3"
    population                required
      description             required  who the patients are, in words, e.g. "Adult ICU patients, academic hospital
                                        in Boston, 2001-2012"
      diagnosis               optional  the dataset's main condition, if any (MDPT: population.diagnosis)
      region                  optional  where the patients are (MDPT: population.region)
    data_dictionary           required  path (or list of paths) to CSVs in MDPT's format: Table, Field Name,
                                        Description, possible values
    roles                     required  which table / column holds what; "patients" plus at least one other role:
      patients                  table, patient_id, sex; optional birth_date, death_date, sex_values
                                {"female": "F", "male": "M"}
      index                     optional: the date each patient entered the researcher's population (e.g. the
                                first diagnosis of the defining condition): table, patient_id, date. Baseline values
                                are taken around this date. A dataset with an index table contains exactly the
                                patients listed in it.
      age                       how to compute age: {"reference": "index"} (age on the index date; needs roles.index),
                                {"reference": "fixed_date", "date": "YYYY-MM-DD", "alive_only": true} or
                                {"reference": "first_event", "table", "patient_id", "date"}; optional "cap" (ages
                                above it are set to it, e.g. MIMIC hides ages over 89)
      diagnoses                 table, patient_id, code; optional date, or "encounter" (a column linking to the
                                encounters table, when the table has no date of its own, e.g. MIMIC HADM_ID)
      labs                      table, patient_id, code, value; optional unit, date
      vitals                    vital signs and body measurements kept apart from labs (e.g. MIMIC CHARTEVENTS):
                                same fields as labs
      drugs                     table, patient_id, code; optional date
      procedures                table, patient_id, code; optional date
    encounters                optional  {"table", "id", "date"}: dates for roles that only have an "encounter" column
    coding_systems            optional  per domain: diagnosis, lab, vital, drug, procedure. Values: ICD-9, ICD-10, SNOMED,
                                        LOINC, RxNorm, NDC, CPT, ICD-9-PROC, local. Missing -> inferred from the code
                                        column name (e.g. ICD9_CODE -> ICD-9) or left unknown. Required to run MDPT.
    code_dictionaries         optional  per domain, a list of the codes the dataset uses with their names (no patient
                                        data; MDPT's "possible values"): {"file", "code", "description"; optional
                                        "loinc", "context": [columns added to the name, e.g. FLUID], "filter":
                                        {column: value} to keep only some rows, e.g. {"LINKSTO": "chartevents"}}.
                                        Needed for local codes (e.g. MIMIC lab ITEMIDs).

Relative paths are resolved against the profile file's folder.

Usage (from almog_work/):
    .venv/bin/python data_profile/data_profile.py check data_profile/profiles/mimic3.json
    .venv/bin/python data_profile/data_profile.py mdpt data_profile/profiles/mimic3.json out.json
"""
import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

DOMAINS = ("diagnoses", "labs", "vitals", "drugs", "procedures")
DOMAIN_CODING = {"diagnoses": "diagnosis", "labs": "lab", "vitals": "vital", "drugs": "drug",
                 "procedures": "procedure"}
ROLE_FIELDS = {  # required, optional
    "patients": (["table", "patient_id", "sex"], ["birth_date", "death_date", "sex_values"]),
    "index": (["table", "patient_id", "date"], []),
    "diagnoses": (["table", "patient_id", "code"], ["date", "encounter"]),
    "labs": (["table", "patient_id", "code", "value"], ["unit", "date", "encounter"]),
    "vitals": (["table", "patient_id", "code", "value"], ["unit", "date", "encounter"]),
    "drugs": (["table", "patient_id", "code"], ["date", "encounter"]),
    "procedures": (["table", "patient_id", "code"], ["date", "encounter"]),
}
# coding-system name -> OMOP vocabulary_id in MDPT's concept database (None: local codes, not in the vocabularies)
VOCABULARIES = {"ICD-9": "ICD9CM", "ICD9CM": "ICD9CM", "ICD-10": "ICD10CM", "ICD10CM": "ICD10CM",
                "SNOMED": "SNOMED", "SNOMED-CT": "SNOMED", "SNOMED CT": "SNOMED", "LOINC": "LOINC",
                "RXNORM": "RxNorm", "NDC": "NDC", "CPT": "CPT4", "CPT4": "CPT4", "ICD-9-PROC": "ICD9Proc",
                "ICD9PROC": "ICD9Proc", "LOCAL": None}
INFER_FROM_COLUMN = [("icd9", "ICD-9"), ("icd10", "ICD-10"), ("loinc", "LOINC"), ("ndc", "NDC"), ("rxnorm", "RxNorm"),
                     ("snomed", "SNOMED"), ("cpt", "CPT")]


class ProfileError(ValueError):
    pass


def _dictionary(path: Path) -> Dict[str, set]:
    """Data dictionary CSV (MDPT format) -> {table (lower case): {column (lower case), ...}}."""
    tables: Dict[str, set] = {}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = [h.strip().lower() for h in next(reader)]
        if header[:2] != ["table", "field name"]:
            raise ProfileError(f"data dictionary {path}: first columns must be 'Table, Field Name' (got {header[:2]})")
        for row in reader:
            if len(row) >= 2 and row[0].strip():
                tables.setdefault(row[0].strip().lower(), set()).add(row[1].strip().lower())
    return tables


def _header(path: Path) -> List[str]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return [h.strip() for h in next(csv.reader(handle))]


def load_profile(path) -> Dict[str, Any]:
    """Read and validate a profile. Raises ProfileError listing every problem found."""
    path = Path(path)
    profile = json.loads(path.read_text())
    base = path.parent
    problems: List[str] = []

    if not str(profile.get("name") or "").strip():
        problems.append("name is required")
    population = profile.get("population") or {}
    if not str(population.get("description") or "").strip():
        problems.append("population.description is required")

    dictionary: Dict[str, set] = {}
    if not profile.get("data_dictionary"):
        problems.append("data_dictionary is required")
    else:
        files = profile["data_dictionary"] if isinstance(profile["data_dictionary"], list) else [profile["data_dictionary"]]
        profile["data_dictionary"] = [str((base / f).resolve()) for f in files]
        for f in profile["data_dictionary"]:
            try:
                for table, columns in _dictionary(Path(f)).items():
                    dictionary.setdefault(table, set()).update(columns)
            except (OSError, ProfileError, StopIteration) as exc:
                problems.append(f"data_dictionary: {exc}")

    roles = profile.get("roles") or {}
    if "patients" not in roles:
        problems.append("roles.patients is required")
    if not any(d in roles for d in DOMAINS):
        problems.append(f"roles needs at least one of {', '.join(DOMAINS)}")
    for role, spec in roles.items():
        if role == "age":
            continue
        if role not in ROLE_FIELDS:
            problems.append(f"roles.{role}: unknown role (known: {', '.join(ROLE_FIELDS)}, age)")
            continue
        required, optional = ROLE_FIELDS[role]
        for field in required:
            if not spec.get(field):
                problems.append(f"roles.{role}.{field} is required")
        table = str(spec.get("table") or "").lower()
        if dictionary and table and table not in dictionary:
            problems.append(f"roles.{role}.table '{spec.get('table')}' is not in the data dictionary")
        elif dictionary and table:
            for field in required + optional:
                column = spec.get(field)
                if isinstance(column, str) and field not in ("table", "sex_values") and \
                        column.lower() not in dictionary[table]:
                    problems.append(f"roles.{role}.{field} '{column}' is not a column of {spec['table']} in the "
                                    f"data dictionary")
    age = roles.get("age") or {}
    if age.get("reference") not in ("fixed_date", "first_event", "index"):
        problems.append("roles.age.reference must be 'index', 'fixed_date' or 'first_event'")
    elif age["reference"] == "index" and "index" not in roles:
        problems.append("roles.age.reference 'index' needs roles.index")
    elif age["reference"] == "fixed_date" and not age.get("date"):
        problems.append("roles.age.date is required for reference 'fixed_date'")
    elif age["reference"] == "first_event" and not all(age.get(k) for k in ("table", "patient_id", "date")):
        problems.append("roles.age needs table, patient_id and date for reference 'first_event'")

    encounters = profile.get("encounters")
    if encounters:
        if not all(encounters.get(k) for k in ("table", "id", "date")):
            problems.append("encounters needs table, id and date")
        elif dictionary and encounters["table"].lower() not in dictionary:
            problems.append(f"encounters.table '{encounters['table']}' is not in the data dictionary")
    for role, spec in roles.items():
        if isinstance(spec, dict) and spec.get("encounter") and not encounters:
            problems.append(f"roles.{role}.encounter needs a top-level 'encounters' entry")
    for domain, system in (profile.get("coding_systems") or {}).items():
        if domain not in DOMAIN_CODING.values():
            problems.append(f"coding_systems.{domain}: unknown domain (known: {', '.join(DOMAIN_CODING.values())})")
        if str(system).upper() not in VOCABULARIES:
            problems.append(f"coding_systems.{domain}: unknown coding system '{system}' "
                            f"(known: {', '.join(sorted(VOCABULARIES))})")

    for domain, spec in (profile.get("code_dictionaries") or {}).items():
        if domain not in DOMAIN_CODING.values():
            problems.append(f"code_dictionaries.{domain}: unknown domain")
            continue
        spec["file"] = str((base / spec.get("file", "")).resolve())
        try:
            columns = _header(Path(spec["file"]))
        except (OSError, StopIteration) as exc:
            problems.append(f"code_dictionaries.{domain}.file: {exc}")
            continue
        for field in ("code", "description", "loinc"):
            if spec.get(field) and spec[field] not in columns:
                problems.append(f"code_dictionaries.{domain}.{field} '{spec[field]}' is not a column of {spec['file']}")
        for column in list(spec.get("context") or []) + list((spec.get("filter") or {}).keys()):
            if column not in columns:
                problems.append(f"code_dictionaries.{domain}: column '{column}' is not a column of {spec['file']}")
        if not spec.get("code") or not spec.get("description"):
            problems.append(f"code_dictionaries.{domain} needs 'code' and 'description'")

    if problems:
        raise ProfileError(f"{path}: invalid data profile:\n- " + "\n- ".join(problems))
    return profile


def coding_system(profile: Dict[str, Any], domain: str) -> Optional[str]:
    """Coding system of a domain ("diagnoses", "labs", ...): stated in the profile, else inferred from the code column
    name, else None (unknown)."""
    stated = (profile.get("coding_systems") or {}).get(DOMAIN_CODING[domain])
    if stated:
        return stated
    column = str(((profile.get("roles") or {}).get(domain) or {}).get("code") or "").lower()
    return next((system for key, system in INFER_FROM_COLUMN if key in column), None)


def vocabulary(profile: Dict[str, Any], domain: str) -> Optional[str]:
    """OMOP vocabulary_id for a domain's codes, or None (local / unknown)."""
    system = coding_system(profile, domain)
    return VOCABULARIES.get(str(system).upper()) if system else None


def to_mdpt_definition(profile: Dict[str, Any]) -> Dict[str, Any]:
    """MDPT's disease-definition JSON, so MDPT can run on the same input."""
    population = profile["population"]
    missing = [f for f in ("diagnosis", "region") if not population.get(f)]
    systems = {d: coding_system(profile, r) for r, d in DOMAIN_CODING.items() if d != "vital"}
    missing += [f"coding_systems.{d}" for d, s in systems.items() if not s]
    if missing:
        raise ProfileError(f"to run MDPT the profile also needs: {', '.join(missing)}")
    return {"population": {"diagnosis": population["diagnosis"], "region": population["region"]},
            "data": {"coding": systems["diagnosis"], "drug": systems["drug"], "procedure": systems["procedure"],
                     "lab": systems["lab"], "data_structure": profile["data_dictionary"][0]}}


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "mdpt"):
        sys.exit(__doc__.split("Usage")[1])
    try:
        profile = load_profile(sys.argv[2])
    except ProfileError as exc:
        sys.exit(str(exc))
    if sys.argv[1] == "check":
        print(f"OK: {profile['name']}: {profile['population']['description']}")
        for domain in DOMAINS:
            if domain in profile["roles"]:
                print(f"  {domain}: table {profile['roles'][domain]['table']}, coding "
                      f"{coding_system(profile, domain) or 'unknown'}, vocabulary {vocabulary(profile, domain)}, "
                      f"code dictionary {'yes' if DOMAIN_CODING[domain] in (profile.get('code_dictionaries') or {}) else 'no'}")
    else:
        Path(sys.argv[3]).write_text(json.dumps(to_mdpt_definition(profile), indent=4))
        print(f"MDPT definition -> {sys.argv[3]}")


if __name__ == "__main__":
    main()
