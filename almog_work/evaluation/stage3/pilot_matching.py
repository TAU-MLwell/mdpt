"""EXPLORATORY sanity check (2026-12-16), not an evaluation: field-by-field population matching vs Almog's L1 labels.

Why exploratory: the method was designed after seeing where the frozen system failed on these same 50 papers, so
its result here is optimistic. The real measurement must use a new paper set. Nothing in the frozen system
(generator/relevance.py) is changed.

Version 2 (2026-12-16), after version 1 (run 20261215T220234Z) rejected all 100 pairs. Changes, made after seeing
version 1's reasons on these same papers (so version 2 is even more optimistic):
- the researcher's setting restriction is decided once per researcher (one GPT call on the description), not per
  paper; settings are mapped to fixed categories by keywords, so "primary care" = "community or primary care";
- "unrelated required event" replaced by "extra condition or operation": another disease or infection every patient
  has, or an operation every patient underwent; admissions, clinic visits, tests, the setting and the treatment of
  the defining disease are explicitly excluded from it;
- the disease field is asked ignoring severity, acuity, control and stage; severity is recorded only.

Method (proposal from the literature review, reports/Population similarity for Table 1 references.md):
1. GPT does NOT decide fit. For each paper x researcher it judges each population field separately (disease,
   unrelated required event, acute event / single measurement, care setting, age group, special population) and
   records the fields that must not vote (treatment of the disease itself, exclusions, severity, country, period).
2. A fixed rule in code, written from LABELLING_GUIDE.md, decides fits / unsure / does not fit:
   - disease different, broader or narrower (another disease every patient also has) -> does not fit;
   - an extra condition or operation every patient has (an infection such as COVID-19, surgery) -> does not fit;
   - defined by a single measurement -> does not fit; defined by an acute event -> does not fit when the
     researcher's setting is not restricted (for a restricted setting the setting rule decides);
   - children or a special population (e.g. pregnancy) -> does not fit;
   - researcher restricted to a setting: same setting -> ok; only part of the patients in it -> unsure;
     another setting -> does not fit; not stated -> unsure;
   - otherwise fits. Required treatment of the disease itself and exclusions do not reject the paper (in the full
     proposal they remove only the affected Table-1 rows).
3. Five runs per pair; the majority answer is the decision (a tie -> unsure).

Inputs: the paper's population sentences (pipeline run), the researchers' profile descriptions, L1 labels; no patient
data. Output: data/stage3_pilot/<UTC time>/ (git-ignored): decisions.csv, summary.md.
Usage (from almog_work/): .venv/bin/python evaluation/stage3/pilot_matching.py [--runs 5] [--workers 8]
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from results_tables import L1, PIPELINE, R, ROOT, decisions, label, table  # noqa: E402
sys.path.insert(0, str(ROOT / "common"))
from openai_client import run_gpt_chat  # noqa: E402

PROFILES = ROOT / "data_profile" / "profiles"
OUT = ROOT / "data" / "stage3_pilot"
SETTINGS = ("community or primary care", "outpatient clinic", "hospital ward", "emergency department",
            "intensive care", "mixed", "not stated")

PROMPT = """
Compare two patient populations FIELD BY FIELD. Do not decide whether they match overall.

Researcher's population: __DATASET__

Paper's study population (sentences copied from the paper):
__POPULATION__

Return JSON only:
{"paper_main_condition": "<disease or group every patient of the paper has>",
 "disease": "same" | "narrower" | "broader" | "different",
 "disease_note": "<if narrower: the OTHER disease every patient also has; if broader: why>",
 "severity_or_acuity": "<e.g. acute, decompensated, uncontrolled, newly diagnosed, or null>",
 "extra_condition_or_operation": "<another disease or infection EVERY patient has (e.g. COVID-19), or an operation EVERY patient underwent (e.g. non-cardiac surgery), or null>",
 "defined_by_single_measurement": true | false,
 "defined_by_acute_event": true | false,
 "paper_setting": "<one of __SETTINGS__>",
 "percent_in_researcher_setting": <number or null>,
 "age_group": "adults" | "children" | "adults and children" | "not stated",
 "special_population": "<e.g. pregnant women, or null>",
 "treatment_of_the_disease_required": "<e.g. antihypertensive prescription required, or null>",
 "excluded_conditions": ["<conditions the paper excluded>"],
 "recorded_only": ["<severity, country, period, tests every patient underwent, ...>"]}
Definitions:
- disease: judge it IGNORING severity, acuity, control status and stage: acute, acute decompensated, uncontrolled,
  newly diagnosed, chronic or essential hypertension / heart failure are all the SAME disease as hypertension /
  heart failure. "same" = the same defining disease or group. "narrower" = every patient ALSO has ANOTHER disease.
  "broader" = a general population, or only some patients have the disease. "different" = another disease.
- extra_condition_or_operation is NOT: a hospital or ICU admission, a clinic visit, the care setting, a test or
  measurement every patient had (e.g. echocardiography, ABPM, LDH, angiography), or the treatment of the defining
  disease itself (e.g. antihypertensive drugs). Those go in recorded_only or treatment_of_the_disease_required.
- paper_setting: where the paper's patients were when included; "intensive care" includes ICU, CCU, critical care
  and emergency ICU.
- defined_by_single_measurement: patients selected by one reading (e.g. one BP >= 180/120), not by a diagnosis.
- defined_by_acute_event: patients selected because of an acute event or presentation (e.g. emergency visit for a
  hypertensive crisis, admission because of acute heart failure).
- A test every patient underwent, the recruiting hospital type, consent, design and follow-up go in recorded_only.
"""


def ask(prompt):
    from json_repair import repair_json
    text = re.sub(r"^```(?:json)?|```$", "", run_gpt_chat([{"role": "user", "content": prompt}], 2000).strip(),
                  flags=re.M).strip()
    return json.loads(repair_json(text)) or {}


SETTING_PROMPT = """
A researcher's dataset contains these patients: __DATASET__
Is this population restricted to ONE care setting (where the patients are treated)? A general or community
population of people with a disease is NOT restricted. Return JSON only:
{"restricted_to": "<one of __SETTINGS__>" or "not restricted"}
"""
KEYWORDS = [("mixed", ("mixed", " and ", "both")), ("intensive care", ("intensive", "icu", "critical", "coronary care", "ccu")),
            ("emergency department", ("emergency",)), ("outpatient clinic", ("outpatient", "clinic", "ambulatory")),
            ("community or primary care", ("primary", "community", "general population", "population-based")),
            ("hospital ward", ("ward", "hospital", "inpatient", "admitted"))]


def category(text):
    t = str(text or "").lower()
    if not t or t in ("not stated", "null", "none", "not restricted"):
        return None
    for name, words in KEYWORDS:
        if name == t or any(w in t for w in words):
            return name
    return t


def rule(f, restricted):
    """The fixed decision rule. `restricted` = the researcher's setting category or None. Returns (decision, reason)."""
    disease = str(f.get("disease") or "").lower()
    if disease != "same":
        return "does not fit", f"disease {disease or 'unknown'}: {f.get('disease_note') or ''}".strip()
    if f.get("extra_condition_or_operation"):
        return "does not fit", f"every patient: {f['extra_condition_or_operation']}"
    if f.get("defined_by_single_measurement") is True:
        return "does not fit", "defined by a single measurement"
    if f.get("defined_by_acute_event") is True and not restricted:
        return "does not fit", "defined by an acute event"
    if str(f.get("age_group") or "").lower() in ("children", "adults and children"):
        return "does not fit", f"age group: {f.get('age_group')}"
    if f.get("special_population"):
        return "does not fit", f"special population: {f['special_population']}"
    if restricted:
        setting = category(f.get("paper_setting")) or "not stated"
        pct = f.get("percent_in_researcher_setting")
        if setting == restricted:
            return "fits", f"same setting ({setting})"
        if setting == "mixed" or (isinstance(pct, (int, float)) and 0 < pct < 100):
            return "unsure", f"only part in {restricted} ({pct}%)"
        if setting == "not stated":
            return "unsure", "setting not stated"
        return "does not fit", f"setting {setting}, researcher {restricted}"
    return "fits", "all voting fields match"


def majority(values):
    c = Counter(values).most_common()
    return c[0][0] if len(c) == 1 or c[0][1] > c[1][1] else "unsure"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    out = OUT / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True)
    l1 = [r for r in csv.DictReader(open(L1, encoding="utf-8-sig")) if r["pmcid"].strip()]
    jobs, restricted = [], {}
    for res, cfg in R.items():
        desc = json.load(open(PROFILES / f"{cfg['profile']}.json"))["population"]["description"]
        answer = ask(SETTING_PROMPT.replace("__DATASET__", desc).replace("__SETTINGS__", ", ".join(SETTINGS)))
        restricted[res] = category(answer.get("restricted_to"))
        print(res, "setting restricted to:", restricted[res])
        for r in l1:
            pmc = r["pmcid"].strip()
            pop = json.load(open(PIPELINE / "papers" / f"{pmc}.json")).get("population") or {}
            prompt = (PROMPT.replace("__DATASET__", desc).replace("__SETTINGS__", ", ".join(SETTINGS))
                      .replace("__POPULATION__", "\n".join(pop.get("population_text") or []) or "(none)"))
            for run in range(1, args.runs + 1):
                jobs.append((res, r["item"], pmc, label(r, res), run, prompt))

    def work(job):
        try:
            fields = ask(job[5])
            return job, fields, *rule(fields, restricted[job[0]])
        except Exception as e:  # a failed call is recorded, not retried
            return job, {"error": str(e)}, "error", str(e)[:100]

    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(work, jobs))
    rows = [{"researcher": j[0], "item": j[1], "pmcid": j[2], "L1": j[3], "run": j[4], "decision": d, "reason": why,
             "fields": json.dumps(f, ensure_ascii=False)} for j, f, d, why in results]
    with open(out / "decisions.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    md = ["# EXPLORATORY: field-by-field matching vs L1 (sanity check, not an evaluation), version 2", "",
          "Researcher setting restriction (one GPT call each): " +
          ", ".join(f"{k}: {v or 'not restricted'}" for k, v in restricted.items()) + ".", "",
          f"{args.runs} runs per paper x researcher; decision = majority of runs (tie -> unsure). Old = the frozen "
          "system (accepted in at least that run). Method and caveats: header of `evaluation/stage3/pilot_matching.py`.", ""]
    for res in R:
        old = decisions(res)
        per = {}
        for r in rows:
            if r["researcher"] == res:
                per.setdefault((r["item"], r["pmcid"], r["L1"]), []).append(r)
        conf, body, stable = Counter(), [], 0
        for (item, pmc, lab), rs in per.items():
            new = majority([r["decision"] for r in rs])
            conf[(lab, new)] += 1
            stable += len({r["decision"] for r in rs}) == 1
            old_runs = "/".join("A" if old[pmc][k][0] == "accepted" else "–" for k in (1, 2, 3))
            if lab != "does not fit" or new != "does not fit":
                body.append([item, pmc, lab, new, Counter(r["decision"] for r in rs).most_common(),
                             old_runs, Counter(r["reason"] for r in rs).most_common(1)[0][0][:90]])
        labs, news = ("fits", "unsure", "does not fit"), ("fits", "unsure", "does not fit", "error")
        md += [f"## {R[res]['name']}", "",
               table(["L1 label \\ new decision"] + list(news), [[l] + [conf[(l, n)] for n in news] for l in labs]), "",
               f"Same decision in all {args.runs} runs: {stable} of {len(per)} papers.", "",
               "Papers labelled fits/unsure, or not rejected by the new method:", "",
               table(["#", "PMCID", "L1", "New (majority)", "Runs", "Old system runs 1/2/3", "Most common reason"],
                     body), ""]
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written {out}/summary.md")


if __name__ == "__main__":
    main()
