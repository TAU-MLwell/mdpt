"""Does a paper's population fit a researcher's dataset? Decided from the data profile's description only.

The researcher's dataset IS their population (e.g. "adults with heart failure admitted to intensive care"). GPT
compares the paper's population sentences (copied word for word from the paper) with the profile's
population.description and returns:
- compatible: is the paper's study population the same kind of patients as the dataset's population, so that the
  paper's Table 1 values are a fair reference for the whole dataset? The defining disease or group, the care setting
  and the age group must match. A paper about a narrower group (an extra required disease or treatment) or a broader
  group (e.g. a general population for a disease dataset) is not compatible. Country or period differences alone do
  not make it incompatible; they are listed in not_checkable.
- conditions, age_min, age_max, sex, study_period: what defines the paper's population, recorded for the report.
Nothing here reads patient data.
"""
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "common"))
from openai_client import run_gpt_chat  # noqa: E402

PROMPT = """
A researcher's dataset contains these patients:
__DATASET__
The dataset records: __DOMAINS__.

A medical paper describes its study population with these sentences (copied from the paper):
__POPULATION__
Codes stated in the paper: __CODES__

Decide whether the paper's study population is the same kind of patients as the dataset's population, so that the
paper's Table 1 values are a fair reference for the WHOLE dataset. Judge who the patients are, not how the study was
done (design, follow-up, measurements and treatments do not matter). What must match:
- the defining disease or group (e.g. hypertension patients vs hypertension patients). A paper about a narrower group
  (patients who ALSO have another required disease, such as hypertension with dementia) or a broader group (e.g. a
  general population for a hypertension dataset) does NOT match;
- the care setting, when the dataset is restricted to one (e.g. intensive care vs outpatients or community);
- the age group (adults, children, neonates) and special populations (e.g. pregnant women).
A difference in country, hospital or study period alone does not make it incompatible (list it in not_checkable).
Inclusion criteria that describe how the study was run do NOT make the population narrower: a test or procedure the
study performed (e.g. "underwent echocardiography"), the recruiting hospital or referral level (e.g. tertiary
centres), consent or data completeness. Only an extra disease, treatment status or patient group does.

Return JSON only:
{"compatible": true | false,
 "reason": "<one sentence>",
 "main_condition": "<the disease or group that defines the paper's population, or 'general population'>",
 "conditions": ["<each DISEASE or diagnosis EVERY patient of the paper has, as a standard clinical name>"],
 "age_min": <number or null>, "age_max": <number or null>,
 "sex": "female" | "male" | null,
 "study_period": "<years the paper's data cover, e.g. '2011-2020', or null>",
 "not_checkable": ["<differences the dataset cannot check: country, hospital, a procedure, a lab threshold, ...>"]}
conditions holds diagnoses only (e.g. "Hypertension", "Stroke"). Age limits go in age_min/age_max; treatments,
procedures, hospital admission and lab thresholds go in not_checkable.
"""


def _json(text: str) -> Any:
    from json_repair import repair_json
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(repair_json(text))


def decide(population: Optional[Dict[str, Any]], profile: Dict[str, Any], chat_fn=run_gpt_chat) -> Dict[str, Any]:
    population = population or {}
    sentences = population.get("population_text") or []
    codes = "; ".join(f"{c.get('system')} {c.get('code')} ({c.get('meaning')})" for c in population.get("codes") or [])
    domains = ", ".join(d for d in ("patients (age, sex)", "diagnoses", "labs", "drugs", "procedures")
                        if d.split(" ")[0] in (profile.get("roles") or {}))
    prompt = (PROMPT.replace("__DATASET__", profile["population"]["description"]).replace("__DOMAINS__", domains)
              .replace("__POPULATION__", "\n".join(sentences) or "(none)").replace("__CODES__", codes or "(none)"))
    answer = _json(chat_fn([{"role": "user", "content": prompt}], max_new_tokens=2000)) or {}
    answer["compatible"] = bool(answer.get("compatible"))
    answer["conditions"] = [str(c) for c in answer.get("conditions") or [] if str(c).strip()]
    sex = str(answer.get("sex") or "").lower()
    answer["sex"] = sex if sex in ("female", "male") else None
    for key in ("age_min", "age_max"):
        try:
            answer[key] = float(answer[key]) if answer.get(key) is not None else None
        except (TypeError, ValueError):
            answer[key] = None
    return answer
