"""Build the L2, L3 and L4 label sheets of stage 3 (EVALUATION_PLAN.md section 6), from frozen run outputs.

L2: tests from both systems, "is this expected value a fair reference for this researcher's population?"
    Frame: our tests with status 'testable' (generator run 1); MDPT tests that state an expected value.
    Sample: up to 40 per system per researcher (all when fewer).
L3: failed tests from both systems, "why did it fail?". Up to 30 per system per researcher.
L4: Table-1 rows of accepted fitting papers (L1 final label 'fits') that did not become a test that ran,
    "should this row have become a test?". All rows (the plan says a sample of 30; the frame is small enough to label
    every row).
Items of both systems are shuffled together (seed 0) and the system is hidden: the key is written to a separate file.
Blinding is partial: the reference column shows a paper title or MDPT's references.

Outputs go to data/stage3_labels/ (git-ignored): L3 and L4 show aggregate values computed from the datasets.
Usage (from almog_work/): .venv/bin/python evaluation/stage3/make_label_sheets.py
"""
import csv
import glob
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MDPT_ROOT = ROOT.parent
OUT = ROOT / "data" / "stage3_labels"
PIPELINE = ROOT / "data" / "pipeline_runs" / "20261212T201220Z_stage3"
L1 = ROOT / "evaluation" / "stage3" / "L1_paper_fit.csv"
SEED = 0
L2_N, L3_N = 40, 30
EXPORTABLE = ("count_percent", "percent", "mean_sd")

RESEARCHERS = {
    "R1": {"profile": "synthea_hypertension", "label_col": "R1_hypertension_label", "final_col": "R1_final",
           "mdpt_run": "hypertension_researcher", "mdpt_folder": "Hypertension_Massachusetts",
           "mdpt_disease": "hypertension"},
    "R2": {"profile": "mimic_heart_failure", "label_col": "R2_heart_failure_icu_label", "final_col": "R2_final",
           "mdpt_run": "heart_failure_researcher", "mdpt_folder": "Congestive Heart Failure_Massachusetts",
           "mdpt_disease": "congestive heart failure"},
}
NUM = r"\d+(?:\.\d+)?"
EXPECTED = re.compile(r"((?:\d+% of the population|Theoretical value|Result|The value)[^.]*?expected to be\s+"
                      r"(?:between " + NUM + r" and " + NUM + r"|less than " + NUM + r"|more than " + NUM +
                      r"|greater than " + NUM + r"|" + NUM + r"\s*%?(?: per [\d,]+ per year| per [\d,]+)?))", re.I)


def one(pattern: str) -> Path:
    found = sorted(glob.glob(str(pattern)))
    if len(found) != 1:
        raise SystemExit(f"expected exactly one match for {pattern}, found {found}")
    return Path(found[0])


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def final_labels(researcher: str) -> dict:
    cfg = RESEARCHERS[researcher]
    labels = {}
    for row in csv.DictReader(open(L1, encoding="utf-8")):
        if not row.get("pmcid", "").strip():
            continue
        label = (row.get(cfg["final_col"]) or row.get(cfg["label_col"]) or "").strip().lower()
        labels[row["pmcid"].strip()] = "fits" if label in ("fit", "fits") else label
    return labels


def mdpt_params(folder: str) -> list:
    rows = []
    for f in glob.glob(str(MDPT_ROOT / "example_results" / folder / "test_csvs" / "*expected_params*.csv")):
        rows += list(csv.DictReader(open(f, encoding="utf-8")))
    return rows


def mdpt_param_for(test_name: str, params: list) -> dict:
    name = norm(test_name.replace("dftest_", "").replace("_diagnosed", ""))
    best = None
    for p in params:
        d = norm(p.get("description"))
        if d and (name.startswith(d) or d.startswith(name)) and (best is None or len(d) > len(norm(best["description"]))):
            best = p
    return best or {}


def mdpt_explanation(t: dict) -> str:
    text = re.sub(r"\s+", " ", t.get("explanation") or "")
    inner = re.search(r"'explanation': '([^']*)'", text)
    return inner.group(1) if inner else text


def mdpt_items(researcher: str) -> list:
    cfg = RESEARCHERS[researcher]
    run = one(ROOT / "data" / "mdpt_runs" / f"*_{cfg['mdpt_run']}")
    params = mdpt_params(cfg["mdpt_folder"])
    items = []
    for t in json.load(open(run / "results.json"))["results"]:
        expl = mdpt_explanation(t)
        m = EXPECTED.search(expl)
        p = mdpt_param_for(t["test"], params)
        diagnosed = expl.startswith("Among diagnosed") or t["test"].endswith("_diagnosed")
        items.append({
            "system": "MDPT", "test_id": t["test"],
            "variable": " ".join(t["test"].replace("dftest_", "").replace("_", " ").split()),
            "expected": m.group(1).strip() if m else "",
            "source_population": (f"People diagnosed with {cfg['mdpt_disease']} (US / Massachusetts statistics)"
                                  if diagnosed else "General population (US / Massachusetts statistics)"),
            "reference": p.get("references", ""),
            "codes": p.get("codes", ""),
            "result": t["result"], "data_value": t.get("data_value"),
            "details": json.dumps({k: v for k, v in (t.get("info") or {}).items() if k != "test_flag"})[:300],
            "has_expected": bool(m),
        })
    return items


def our_items(researcher: str) -> tuple:
    cfg = RESEARCHERS[researcher]
    gen = one(ROOT / "data" / "generated" / f"*_{cfg['profile']}_stage3_run1")
    res = one(ROOT / "data" / "runner_results" / f"*_{cfg['profile']}_stage3_run1_original")
    items, accepted = [], []
    for f in sorted((gen / "papers").glob("*.json")):
        paper = json.load(open(f))
        if paper["status"] != "compatible":
            continue
        accepted.append(paper["pmcid"])
        pipe = json.load(open(PIPELINE / "papers" / f.name))
        population = " ".join((pipe.get("population") or {}).get("population_text") or [])[:500]
        ran = {t["test_id"]: t for t in json.load(open(res / "papers" / f.name))["tests"]}
        for t in paper["tests"]:
            r = ran.get(t["test_id"], {})
            if t["comparison"] == "mean":
                expected = f"mean {t['expected']:.1f} (SD {t['expected_sd']:.1f})" + (f" {t['paper_unit']}" if t["paper_unit"] else "")
            elif t["expected"] is not None:
                expected = f"{t['expected']:.1f}%"
            else:
                expected = ""
            items.append({
                "system": "ours", "test_id": t["test_id"], "pmcid": paper["pmcid"], "title": paper["title"],
                "variable": t["row"], "expected": expected, "expected_n": t.get("expected_n"),
                "source_population": population, "reference": f"{paper['title']} ({paper['pmcid']})",
                "codes": "; ".join(f"{c} {n}" for c, n in zip(t.get("codes") or [], t.get("code_names") or [])),
                "gen_status": t["status"], "gen_reason": t["reason"], "value_text": t["value_text"],
                "result": r.get("result", "not created"), "data_value": r.get("data_value"),
                "details": json.dumps({k: r.get(k) for k in ("n_patients", "n_tested", "smd", "ratio", "unit_note",
                                                              "reason") if r.get(k) is not None})[:300],
            })
    return items, accepted


def dropped_rows(pmcid: str, tested_rows: set) -> list:
    """Table-1 rows that never became a test entry (statistic type not exportable, or skipped by the pipeline)."""
    pipe = json.load(open(PIPELINE / "papers" / f"{pmcid}.json"))
    rows = {}
    for r in pipe.get("rules") or []:
        rows.setdefault(f"{r.get('row_group') or ''} || {r.get('row_label') or ''}".strip(" |"), []).append(r)
    out = []
    for key, rs in rows.items():
        if key in tested_rows or any(r.get("stat_type") in EXPORTABLE and not r.get("skip_reason") for r in rs):
            continue
        out.append({"variable": key, "value_text": " | ".join(f"{r.get('column_label')}: {r.get('value')}" for r in rs),
                    "why_not": f"statistic type {rs[0].get('stat_type')}: {rs[0].get('skip_reason') or ''}"})
    return out


def write(name: str, rows: list, fields: list, key_fields: list):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with open(OUT / f"{name}_KEY.csv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=key_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def sample(rng: random.Random, items: list, n: int) -> list:
    return list(items) if len(items) <= n else rng.sample(items, n)


def main():
    rng = random.Random(SEED)
    l2, l3, l4, frames = [], [], [], {}
    for researcher in ("R1", "R2"):
        ours, accepted = our_items(researcher)
        mdpt = mdpt_items(researcher)
        labels = final_labels(researcher)
        ours_l2 = [i for i in ours if i["gen_status"] == "testable"]
        mdpt_l2 = [i for i in mdpt if i["has_expected"]]
        ours_l3 = [i for i in ours if i["result"] == "failed"]
        mdpt_l3 = [i for i in mdpt if i["result"] == "failed"]
        frames[researcher] = {"accepted_papers": accepted, "ours_created": len(ours_l2), "mdpt_with_expected": len(mdpt_l2),
                              "mdpt_all": len(mdpt), "ours_failed": len(ours_l3), "mdpt_failed": len(mdpt_l3)}
        for system_items, n, target in ((ours_l2, L2_N, l2), (mdpt_l2, L2_N, l2), (ours_l3, L3_N, l3), (mdpt_l3, L3_N, l3)):
            target += [dict(i, researcher=researcher) for i in sample(rng, system_items, n)]
        fitting = [p for p in accepted if labels.get(p) == "fits"]
        for pmcid in fitting:
            paper_items = [i for i in ours if i["pmcid"] == pmcid]
            for i in paper_items:
                if i["result"] not in ("passed", "failed"):
                    why = i["gen_reason"] if i["gen_status"] != "testable" else f"runner: {i['result']} {i['details']}"
                    l4.append(dict(i, researcher=researcher, why_not=why))
            for d in dropped_rows(pmcid, {i["variable"] for i in paper_items}):
                l4.append(dict(d, researcher=researcher, system="ours", pmcid=pmcid, title=paper_items[0]["title"]))
        frames[researcher]["l4_rows"] = sum(1 for r in l4 if r["researcher"] == researcher)
    for name, items in (("L2", l2), ("L3", l3), ("L4", l4)):
        rng.shuffle(items)
        for k, item in enumerate(items, 1):
            item["item"] = f"{name}-{k:03d}"
    write("L2_relevance", l2,
          ["item", "researcher", "variable", "expected", "source_population", "reference", "L2_label", "L2_note"],
          ["item", "researcher", "system", "test_id", "result"])
    write("L3_failure_cause", l3,
          ["item", "researcher", "variable", "expected", "data_value", "details", "codes", "source_population",
           "reference", "L3_label", "L3_note"],
          ["item", "researcher", "system", "test_id"])
    write("L4_missed_rows", l4,
          ["item", "researcher", "pmcid", "title", "variable", "value_text", "why_not", "L4_label", "L4_note"],
          ["item", "researcher", "system", "test_id", "pmcid"])
    (OUT / "frames.json").write_text(json.dumps({"seed": SEED, "frames": frames,
                                                 "sizes": {"L2": len(l2), "L3": len(l3), "L4": len(l4)}}, indent=2))
    print(json.dumps(frames, indent=1), {"L2": len(l2), "L3": len(l3), "L4": len(l4)})


if __name__ == "__main__":
    main()
