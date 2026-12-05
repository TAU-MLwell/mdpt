"""Map Table-1 rows to standard medical codes (OMOP concepts), using MDPT's concept database.

Steps for one paper (one GPT call each for steps 1 and 3; the row names are sent once per distinct row):
1. Classify: GPT turns each row name into a clean clinical name and a kind
   (condition / measurement / drug / procedure / demographic / other), e.g. "HT" -> condition "Hypertension",
   "SBP, mmHg" -> measurement "Systolic blood pressure", "14-day mortality" -> other.
2. Search: for condition / measurement / drug / procedure rows, semantic search in MDPT's OMOP concept database
   (Chroma, text-embedding-3-small; the method of MDPT's vector_query.get_concepts). The query is written in the
   same record format the database stores ({'concept_name': ..., 'domain_id': ..., 'vocabulary_id': ...,
   'standard_concept': 'S'}); a bare name gives poor matches. Only standard concepts of the right domain are kept.
3. Pick: GPT chooses the best candidate for each row, or none. It can only choose from the candidates, so it cannot
   invent a code.

Demographic rows (age, sex) need no code; "other" rows (outcomes, scores, lifestyle) are not mapped.

Environment: AZURE_OPENAI_EMBEDDING_DEPLOYMENT (default text-embedding-3-small), MDPT_CONCEPT_DB (default
~/data/micro-concepts/embeddings). Opening the database the first time after a reboot takes about 5 minutes.
"""
import ast
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "common"))
from openai_client import get_openai_client, run_gpt_chat  # noqa: E402

CONCEPT_DB = Path(os.getenv("MDPT_CONCEPT_DB", Path.home() / "data" / "micro-concepts" / "embeddings"))
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")

# kind -> (OMOP domain_id, preferred vocabulary)
KINDS = {"condition": ("Condition", "SNOMED"), "measurement": ("Measurement", "LOINC"),
         "drug": ("Drug", "RxNorm"), "procedure": ("Procedure", "SNOMED")}
SEARCH_RESULTS = 100
MAX_CANDIDATES = 15

CLASSIFY_PROMPT = """
Below are row names from Table 1 (baseline characteristics) of a medical paper, with their section.
For each row, give:
- "kind": one of condition (a disease or diagnosis), measurement (a lab test or vital sign, e.g. blood pressure,
  BMI, creatinine), drug (a medication or drug class), procedure, demographic (age, sex, race, ethnicity),
  other (outcomes, scores, lifestyle, hospital or study details, anything else).
- "name": the clean standard clinical name: expand abbreviations (HT -> Hypertension, DM -> Diabetes mellitus,
  SBP -> Systolic blood pressure), drop units and "n (%)". Use the section when the row alone is unclear.
Return JSON only: [{"key": <key>, "kind": "...", "name": "..."}, ...]

ROWS (JSON):
__ROWS__
"""

PICK_PROMPT = """
For each Table-1 row below, choose the ONE candidate concept that best means the same thing as the row name.
Prefer the general concept over a narrower one (e.g. "Diabetes mellitus" over "Type 1 diabetes mellitus") unless
the row name is specific. If no candidate means the same thing, answer null.
Return JSON only: [{"key": <key>, "concept_id": "<id or null>"}, ...]

ROWS WITH CANDIDATES (JSON):
__ROWS__
"""


def _json(text: str) -> Any:
    from json_repair import repair_json
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def row_key(rule: Dict[str, Any]) -> str:
    return f"{rule.get('row_group') or ''} || {rule.get('row_label') or ''}"


def classify_rows(keys: List[str], chat_fn=run_gpt_chat) -> Dict[str, Dict[str, str]]:
    rows = [{"key": i, "section": k.split(" || ")[0], "row": k.split(" || ")[1]} for i, k in enumerate(keys)]
    reply = chat_fn([{"role": "user", "content": CLASSIFY_PROMPT.replace("__ROWS__", json.dumps(rows))}],
                    max_new_tokens=6000)
    out = {}
    for item in _json(reply) or []:
        try:
            out[keys[int(item["key"])]] = {"kind": str(item.get("kind", "other")).lower(), "name": item.get("name") or ""}
        except (KeyError, ValueError, IndexError, TypeError, AttributeError):
            continue
    return out


def query_text(name: str, kind: str) -> str:
    domain, vocabulary = KINDS[kind]
    return str({"concept_name": name, "domain_id": domain, "vocabulary_id": vocabulary, "standard_concept": "S"})


def embed(texts: List[str]) -> List[List[float]]:
    response = get_openai_client().embeddings.create(model=EMBEDDING_DEPLOYMENT, input=texts)
    return [d.embedding for d in response.data]


_collection = None


def concept_collection():
    global _collection
    if _collection is None:
        import chromadb
        _collection = chromadb.PersistentClient(path=str(CONCEPT_DB)).get_collection("concept_embeddings")
    return _collection


def search_concepts(queries: List[Dict[str, str]]) -> List[List[Dict[str, Any]]]:
    """Semantic search for each query ({"name", "kind"}); standard concepts of the right domain, best first."""
    if not queries:
        return []
    vectors = embed([query_text(q["name"], q["kind"]) for q in queries])
    result = concept_collection().query(query_embeddings=vectors, n_results=SEARCH_RESULTS,
                                        include=["documents", "distances"])
    out = []
    for q, docs, dists in zip(queries, result["documents"], result["distances"]):
        domain, vocabulary = KINDS[q["kind"]]
        concepts = []
        for doc, dist in zip(docs, dists):
            c = ast.literal_eval(doc)
            if c.get("standard_concept") == "S" and c.get("domain_id") == domain:
                concepts.append({k: c.get(k) for k in ("concept_id", "concept_name", "vocabulary_id", "concept_code",
                                                         "domain_id", "concept_class_id")} | {"distance": round(dist, 4)})
        # preferred vocabulary first, then the rest (stable: keeps distance order inside each group)
        concepts.sort(key=lambda c: not c["vocabulary_id"].startswith(vocabulary))
        out.append(concepts[:MAX_CANDIDATES])
    return out


def pick_concepts(rows: List[Dict[str, Any]], chat_fn=run_gpt_chat) -> Dict[int, Optional[str]]:
    payload = [{"key": r["key"], "row": r["row"], "clean_name": r["name"],
                "candidates": [{"concept_id": c["concept_id"], "name": c["concept_name"],
                                "vocabulary": c["vocabulary_id"]} for c in r["candidates"]]} for r in rows]
    reply = chat_fn([{"role": "user", "content": PICK_PROMPT.replace("__ROWS__", json.dumps(payload))}],
                    max_new_tokens=4000)
    picks = {}
    for item in _json(reply) or []:
        try:
            cid = item.get("concept_id")
            picks[int(item["key"])] = str(cid) if cid not in (None, "", "null") else None
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    return picks


def map_rows(rules: List[Dict[str, Any]], chat_fn=run_gpt_chat,
             search_fn: Callable = search_concepts) -> Dict[str, Dict[str, Any]]:
    """Mapping for every distinct row of one paper: {row_key: {kind, name, status, concept fields...}}."""
    keys = list(dict.fromkeys(row_key(r) for r in rules if r.get("stat_type") != "statistic"))
    if not keys:
        return {}
    classes = classify_rows(keys, chat_fn)
    mapping = {k: {"kind": classes.get(k, {}).get("kind", "other"), "name": classes.get(k, {}).get("name", "")}
               for k in keys}
    to_search = [k for k in keys if mapping[k]["kind"] in KINDS and mapping[k]["name"]]
    for k in keys:
        if k not in to_search:
            mapping[k]["status"] = "demographic" if mapping[k]["kind"] == "demographic" else "not_mapped"
    candidates = search_fn([{"name": mapping[k]["name"], "kind": mapping[k]["kind"]} for k in to_search])
    rows = [{"key": i, "row": k.split(" || ")[1], "name": mapping[k]["name"], "candidates": c}
            for i, (k, c) in enumerate(zip(to_search, candidates)) if c]
    picks = pick_concepts(rows, chat_fn) if rows else {}
    for i, (k, c) in enumerate(zip(to_search, candidates)):
        chosen = next((x for x in c if str(x["concept_id"]) == picks.get(i)), None)
        mapping[k]["candidates"] = len(c)
        if chosen:
            mapping[k].update(status="mapped", **{f: chosen[f] for f in ("concept_id", "concept_name",
                                                                         "vocabulary_id", "concept_code", "domain_id")})
        else:
            mapping[k]["status"] = "no_match"
    return mapping
