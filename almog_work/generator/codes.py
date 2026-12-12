"""Choose the dataset's own codes for a clinical concept, using only the data profile (never the data).

For each query (a clean clinical name and its kind, e.g. "Diabetes mellitus", condition), the codes are chosen in the
dataset's coding system:
1. If the profile has a code dictionary for that domain (code -> name, e.g. MIMIC's D_ICD_DIAGNOSES), the closest
   entries are found by semantic search over the dictionary names (text-embedding-3-small; the vectors are cached),
   and GPT picks every entry that means the concept or a subtype of it ("dictionary").
2. Otherwise, if the coding system is known, the same search runs in MDPT's OMOP concept database restricted to that
   vocabulary (e.g. SNOMED, ICD9CM), and GPT picks from those candidates ("vocabulary").
3. Otherwise no codes ("none"): the test cannot be run.
Measurements are looked up in two tables, in an order fixed by the name: vital signs and body measurements
(VITAL_SIGNS: blood pressure, heart or pulse rate, temperature, respiratory rate, oxygen saturation, weight, height,
BMI) first in the vitals table, everything else first in the labs table; the second table is used only if nothing fits
in the first (some datasets, like MIMIC, copy lab results into the vitals table and keep blood-gas temperatures in
the labs table). Before GPT sees the candidates, measurement entries whose
name marks a different quantity are removed by a fixed word list (MEASUREMENT_EXCLUDE: alarm limits, ideal or birth
weight, fetal values, orthostatic values, pulmonary artery pressure); GPT did not reliably skip them. For adult
populations (exclude_newborn) newborn entries are removed too: names with neonatal / newborn / fetal / infant /
perinatal, and ICD-9 760-779 and V30-V39 (in MIMIC a newborn is a separate patient from the mother).
GPT can only choose from the candidates, so it cannot invent a code. One GPT call per batch of queries.
"""
import ast
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for sub in ("common", "rule_db", "data_profile"):
    sys.path.insert(0, str(ROOT / sub))
from openai_client import run_gpt_chat  # noqa: E402
from code_mapping import concept_collection, embed  # noqa: E402
from data_profile import DOMAIN_CODING, vocabulary  # noqa: E402

KIND_DOMAINS = {"condition": ["diagnoses"], "measurement": ["labs", "vitals"], "drug": ["drugs"],
                "procedure": ["procedures"]}
OMOP_DOMAIN = {"diagnoses": "Condition", "labs": "Measurement", "vitals": "Measurement", "drugs": "Drug",
               "procedures": "Procedure"}
WHAT = {"diagnoses": "diagnoses", "labs": "lab tests", "vitals": "vital signs and body measurements",
        "drugs": "medications", "procedures": "procedures"}
CACHE = ROOT / "data" / "code_dictionary_cache"
VITAL_SIGNS = re.compile(r"blood pressure|\bbp\b|systolic|diastolic|heart rate|pulse|temperature|respirat|"
                         r"saturation|spo2|weight|height|body mass|\bbmi\b", re.I)
NEWBORN = re.compile(r"neonat|newborn|fetal|fetus|infant|perinatal|birth ?weight|of prematurity", re.I)
NEWBORN_ICD9 = re.compile(r"^(7[67]\d|V3\d)")   # ICD-9 760-779 (perinatal conditions), V30-V39 (liveborn infants)
MEASUREMENT_EXCLUDE = re.compile(r"alarm|ideal|orthostat|fetal|birth ?w|\bPAP\b|pulmonary art|\bPA (line|systolic|"
                                 r"diastolic|mean)", re.I)
DICTIONARY_CANDIDATES = 40
VOCABULARY_RESULTS, VOCABULARY_CANDIDATES = 200, 25

PICK_PROMPT = """
A dataset stores __WHAT__ as codes. For each concept below, choose from its candidate list EVERY code that means
the concept: the same thing, or (for diagnoses) a subtype of it, e.g. for "Diabetes mellitus" also "Diabetes with
renal manifestations". For lab tests, choose only the same test on the right sample (e.g. creatinine in blood, not in
urine) unless the concept says otherwise. The same measurement can appear under several codes (e.g. from two
recording systems): choose all of them. If the context gives a unit (e.g. °C, kg), choose codes in that unit.
Choose only codes that measure exactly the concept, in the usual way, on the patient. Do NOT choose:
- a different site or vessel (pulmonary artery pressure is not systemic blood pressure);
- a different person (fetal heart rate, birth weight of a baby, unless the concept is about them);
- target, reference or limit values (ideal body weight, alarm limits), scores or derived values;
- measurements under special conditions (orthostatic, lowest, highest), unless the concept says so;
- related but different conditions ("Normal pregnancy" is not "preeclampsia"; "Prediabetes" is not "Diabetes").
Choose ONLY from the candidates; [] if none fits.
Return JSON only: [{"key": <key>, "codes": ["<code>", ...]}, ...]

CONCEPTS WITH CANDIDATES (JSON):
__ITEMS__
"""


def _json(text: str) -> Any:
    from json_repair import repair_json
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def load_dictionary(spec: Dict[str, Any]) -> List[Dict[str, str]]:
    """Code dictionary rows: code, name (name + context columns), loinc."""
    rows = []
    with open(spec["file"], encoding="utf-8-sig", newline="") as handle:
        for r in csv.DictReader(handle):
            code = str(r.get(spec["code"]) or "").strip()
            if not code or any(str(r.get(c) or "") != str(v) for c, v in (spec.get("filter") or {}).items()):
                continue
            context = [str(r.get(c) or "").strip() for c in spec.get("context") or []]
            name = str(r.get(spec["description"]) or "").strip()
            rows.append({"code": code, "name": name + (f" ({', '.join(c for c in context if c)})" if any(context) else ""),
                         "loinc": str(r.get(spec.get("loinc") or "") or "").strip()})
    return rows


def dictionary_vectors(spec: Dict[str, Any], rows: List[Dict[str, str]]) -> np.ndarray:
    """Unit-length embedding of every dictionary name, cached by file content and spec."""
    key = hashlib.sha1((Path(spec["file"]).read_bytes() + json.dumps(spec, sort_keys=True).encode())).hexdigest()[:16]
    path = CACHE / f"{key}.npy"
    if path.exists():
        return np.load(path)
    vectors = []
    names = [r["name"] or r["code"] for r in rows]
    for i in range(0, len(names), 1000):
        vectors += embed(names[i:i + 1000])
    matrix = np.array(vectors, dtype=np.float32)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(path, matrix)
    return matrix


def dictionary_candidates(queries, spec) -> List[List[Dict[str, str]]]:
    rows = load_dictionary(spec)
    matrix = dictionary_vectors(spec, rows)
    q = np.array(embed([q["name"] for q in queries]), dtype=np.float32)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    out = []
    for scores in q @ matrix.T:
        top = np.argsort(-scores)[:DICTIONARY_CANDIDATES]
        out.append([{"code": rows[i]["code"], "name": rows[i]["name"]} for i in top])
    return out


def vocabulary_candidates(queries, domain: str, vocab: str) -> List[List[Dict[str, str]]]:
    texts = [str({"concept_name": q["name"], "domain_id": OMOP_DOMAIN[domain], "vocabulary_id": vocab})
             for q in queries]
    result = concept_collection().query(query_embeddings=embed(texts), n_results=VOCABULARY_RESULTS,
                                        include=["documents"])
    out = []
    for docs in result["documents"]:
        seen, candidates = set(), []
        for doc in docs:
            c = ast.literal_eval(doc)
            if c.get("vocabulary_id") == vocab and c.get("concept_code") not in seen and not c.get("invalid_reason"):
                seen.add(c["concept_code"])
                candidates.append({"code": c["concept_code"], "name": c["concept_name"]})
        out.append(candidates[:VOCABULARY_CANDIDATES])
    return out


def pick(queries, candidates, what: str, chat_fn) -> Dict[int, List[str]]:
    items = [{"key": i, "concept": q["name"], "context": q.get("context", ""), "candidates": c}
             for i, (q, c) in enumerate(zip(queries, candidates)) if c]
    if not items:
        return {}
    reply = chat_fn([{"role": "user", "content": PICK_PROMPT.replace("__WHAT__", what)
                      .replace("__ITEMS__", json.dumps(items, ensure_ascii=False))}], max_new_tokens=6000)
    picks = {}
    for item in _json(reply) or []:
        try:
            i = int(item["key"])
            valid = {c["code"] for c in candidates[i]}
            picks[i] = [str(c) for c in item.get("codes") or [] if str(c) in valid]
        except (KeyError, ValueError, IndexError, TypeError, AttributeError):
            continue
    return picks


def _candidates(group, domain, profile, candidates_fn, exclude_newborn=False):
    spec = (profile.get("code_dictionaries") or {}).get(DOMAIN_CODING[domain])
    vocab = vocabulary(profile, domain)
    if candidates_fn:
        how, candidates = candidates_fn(group, domain, spec, vocab)
    elif spec:
        how, candidates = "dictionary", dictionary_candidates(group, spec)
    elif vocab:
        how, candidates = "vocabulary", vocabulary_candidates(group, domain, vocab)
    else:
        return None, None
    if domain in ("labs", "vitals"):
        candidates = [[c for c in cands if not MEASUREMENT_EXCLUDE.search(c["name"])] for cands in candidates]
    if exclude_newborn:
        candidates = [[c for c in cands if not NEWBORN.search(c["name"]) and not NEWBORN_ICD9.match(str(c["code"]))]
                      for cands in candidates]
    return how, candidates


def select_codes(queries: List[Dict[str, str]], profile: Dict[str, Any], chat_fn=run_gpt_chat,
                 candidates_fn: Callable = None, exclude_newborn: bool = False) -> List[Dict[str, Any]]:
    """queries: [{"name", "kind", optional "context"}]. Returns one result per query, in order:
    {"codes": [...], "names": [...], "how": "dictionary" | "vocabulary" | "none", "domain": ...}.
    Measurements try two domains in order (vital signs: vitals then labs; other measurements: labs then vitals); a
    query moves to the second domain only if nothing was chosen in the first."""
    roles = profile.get("roles") or {}
    results = [{"codes": [], "names": [], "how": "none", "domain": None} for _ in queries]
    for kind, domains in KIND_DOMAINS.items():
        for order in ([domains] if kind != "measurement" else [["vitals", "labs"], ["labs", "vitals"]]):
            vital_first = order == ["vitals", "labs"]
            todo = [i for i, q in enumerate(queries) if q.get("kind") == kind and q.get("name") and
                    (kind != "measurement" or bool(VITAL_SIGNS.search(q["name"])) == vital_first)]
            _select(queries, todo, order, roles, profile, candidates_fn, chat_fn, results, exclude_newborn)
    return results


def _select(queries, todo, domains, roles, profile, candidates_fn, chat_fn, results, exclude_newborn=False) -> None:
    """Pick codes for the queries in todo, trying the domains in order."""
    for domain in (d for d in domains if d in roles):
        if not todo:
            break
        group = [queries[i] for i in todo]
        how, candidates = _candidates(group, domain, profile, candidates_fn, exclude_newborn)
        if how is None:
            continue
        picks = pick(group, candidates, WHAT[domain], chat_fn)
        left = []
        for j, i in enumerate(todo):
            names = {c["code"]: c["name"] for c in candidates[j]}
            codes = picks.get(j, [])
            if codes:
                results[i].update(codes=codes, names=[names[c] for c in codes], how=how, domain=domain)
            else:
                left.append(i)
        todo = left
