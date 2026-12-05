"""Manual review of the population extraction (extraction_agent.extract_population). One row per paper.

The extraction returns one population block per paper: the paper's sentences about the study population, copied word
for word (from title, abstract, Methods, Table-1 caption and footnote), plus any codes the paper states. Code already
checks that every sentence is really in the paper. The reviewer reads the block against the paper and fills:
- verdict: good / partly / bad (is this the paper's population?)
- wrong_sentences: numbers of sentences in the block that are NOT about the population, e.g. "3, 5" (empty = none)
- repeated_sentences: numbers of sentences that only repeat information already given by an earlier sentence in the
  block, e.g. "2, 5" (empty = none)
- missing_info: basic population info that is in the paper but not in the block, e.g. "age; exclusion criteria"
  (empty = nothing missing). Basic info = condition, where/when or data source, age, sex, inclusion, exclusion,
  how many included.
- codes_ok: yes / no / "missing" (the paper states codes that were not extracted); empty if no codes either way.
The validator's per-sentence verdicts are NOT in the sheet (to avoid anchoring); they are kept in validator.json and
compared in the summary.

Usage (from almog_work/):
    .venv/bin/python evaluation/population_review/population_review.py sheet \
        --pipeline-run data/pipeline_runs/<run> --run evaluation/runs/population_review/<run>
    .venv/bin/python evaluation/population_review/population_review.py summary --run evaluation/runs/population_review/<run>
"""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

SHEET_COLUMNS = ["index", "pmcid", "pmc_link", "population_block", "codes",
                 "verdict", "wrong_sentences", "repeated_sentences", "missing_info", "codes_ok", "note"]


def row_for_paper(paper: dict) -> dict:
    pmcid = paper["pmcid"]
    population = paper.get("population") or {}
    sentences = population.get("population_text") or []
    codes = population.get("codes") or []
    block = "\n".join(f"[{i + 1}] {s}" for i, s in enumerate(sentences)) or "(nothing extracted)"
    code_text = "\n".join(f"{c.get('system')} {c.get('code')} = {c.get('meaning')}  (in: \"{c.get('quote')}\")"
                          for c in codes) or "(none)"
    return {"pmcid": pmcid, "pmc_link": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/",
            "population_block": block, "codes": code_text,
            "verdict": "", "wrong_sentences": "", "repeated_sentences": "", "missing_info": "", "codes_ok": "", "note": ""}


def sheet(args):
    pipeline_run, run = Path(args.pipeline_run), Path(args.run)
    config = json.loads((run / "config.json").read_text())
    path = run / "review_sheet.csv"
    if path.exists():
        raise SystemExit(f"{path} exists; not overwriting answers")
    rows, validator = [], {}
    for pmcid in config["pmcids"]:
        paper = json.loads((pipeline_run / "papers" / f"{pmcid}.json").read_text())
        row = row_for_paper(paper)
        row["index"] = len(rows)
        items = paper.get("validation") or []
        validator[pmcid] = {
            "sentences": len((paper.get("population") or {}).get("population_text") or []),
            "rejected_sentences": [int(i["item"].split()[1]) for i in items
                                   if i["item"].startswith("sentence") and not i.get("validated")],
            "rejected_codes": [i["item"] for i in items if i["item"].startswith("code") and not i.get("validated")],
            "items": items}
        rows.append(row)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    (run / "validator.json").write_text(json.dumps(validator, indent=1, ensure_ascii=False))
    config["pipeline_run"] = str(pipeline_run)
    (run / "config.json").write_text(json.dumps(config, indent=2))
    print(f"{len(rows)} rows -> {path}")


def numbers(text: str) -> set:
    return {int(n) for n in re.findall(r"\d+", text or "")}


def summary(args):
    run = Path(args.run)
    validator = json.loads((run / "validator.json").read_text())
    with open(run / (args.sheet or "review_sheet.csv"), encoding="utf-8-sig") as handle:
        rows = [r for r in csv.DictReader(handle) if r["verdict"].strip()]
    verdicts = Counter(r["verdict"].strip().lower() for r in rows)
    total_sentences = sum(validator[r["pmcid"]]["sentences"] for r in rows)
    wrong = sum(len(numbers(r["wrong_sentences"])) for r in rows)
    repeated = sum(len(numbers(r.get("repeated_sentences", ""))) for r in rows)
    missing = {r["pmcid"]: r["missing_info"].strip() for r in rows if r["missing_info"].strip()}
    agree = Counter()
    for r in rows:
        v = validator[r["pmcid"]]
        reviewer_wrong, validator_wrong = numbers(r["wrong_sentences"]), set(v["rejected_sentences"])
        for n in range(1, v["sentences"] + 1):
            agree[("validator ❌" if n in validator_wrong else "validator ✅") +
                  (" / reviewer wrong" if n in reviewer_wrong else " / reviewer correct")] += 1
    result = {"papers_reviewed": len(rows), "verdicts": dict(verdicts),
              "sentences": total_sentences, "wrong_sentences": wrong,
              "sentence_precision": round(1 - wrong / total_sentences, 4) if total_sentences else None,
              "repeated_sentences": repeated,
              "papers_with_repeats": sum(bool(numbers(r.get("repeated_sentences", ""))) for r in rows),
              "papers_with_missing_info": len(missing), "missing_info": missing,
              "codes_ok": dict(Counter(r["codes_ok"].strip().lower() for r in rows if r["codes_ok"].strip())),
              "validator_vs_reviewer_per_sentence": dict(agree)}
    (run / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(result, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sheet")
    p.add_argument("--pipeline-run", required=True)
    p.add_argument("--run", required=True)
    p = sub.add_parser("summary")
    p.add_argument("--run", required=True)
    p.add_argument("--sheet", help="sheet file name in the run folder (default review_sheet.csv)")
    args = parser.parse_args()
    {"sheet": sheet, "summary": summary}[args.command](args)


if __name__ == "__main__":
    main()
