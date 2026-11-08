"""Compare tables read straight from PMC XML (data_acquisition/pmc_table_xml.py, no LLM) with the validated gold tables.

For every gold table of a PMC paper: fetch the article XML (cached in data/pmc_xml/), read Table 1, save the draft as
data/xml_tables/<paper>_table_1_xml.json, and compare it with the gold cells:
- strict: the regular scorer (exact text after its normalization);
- meaning: the LLM scorer with --judge (default luna-6; 'none' skips it);
- columns: gold and draft column labels side by side, and up to --examples cells only in gold and only in the draft.
Nothing in gold_tables/ is changed. Writes evaluation/runs/xml_vs_gold/<time>/{per_paper.csv, differences.md, config.json}.

Usage (from /home/almogalfamon/mdpt):
    PYTHONPATH=. almog_work/.venv/bin/python almog_work/evaluation/analysis/xml_vs_gold.py [--judge none] [--papers PMC...]
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data_acquisition"))

from almog_work.evaluation.scorer.score_table_extraction import cell_tuple, compare_cells
from pmc_table_xml import fetch_pmc_xml, table_from_xml

ALMOG = Path(__file__).resolve().parents[2]
GOLD = ALMOG / "data" / "gold_tables"
EVAL_SET = ALMOG / "data" / "table1_eval_set"
GOLD_DIRS = {"original_10": [GOLD], "eval_set_70": [EVAL_SET / "drafts", EVAL_SET / "gold"]}
DRAFTS = ALMOG / "data" / "xml_tables"


def f1(score):
    total = score.gold_cells + score.pred_cells
    return round(2 * score.tp_exact / total, 4) if total else 0.0


# How trustworthy each comparison is (the XML reader never reads gold; gold is only used for scoring):
# - holdout_clean: original holdout papers, never used while building the reader.
# - dev_tuned: original dev papers; the reader was improved while looking at their gold.
# - new_gold_from_xml_draft: new eval-set gold, hand-corrected from drafts made by this same reader, so agreement is
#   biased upward (circular). Not evidence for the reader's accuracy.
SPLITS = json.loads((ALMOG / "evaluation" / "prompt_loop" / "config.json").read_text(encoding="utf-8"))["splits"]


def check_type(key, source):
    if source == "eval_set_70":
        return "new_gold_from_xml_draft"
    return "holdout_clean" if key in SPLITS["holdout"]["papers"] else "dev_tuned"


def gold_files():
    """Map paper id -> (source set, gold path) over every gold directory (read only)."""
    found = {}
    for source, dirs in GOLD_DIRS.items():
        for folder in dirs:
            for path in sorted(folder.glob("PMC*_table_1_gold.json")) if folder.exists() else []:
                found.setdefault(path.name.split("_table_")[0], (source, path))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--papers", nargs="*", help="Default: every gold table whose paper id starts with PMC")
    parser.add_argument("--judge", default="luna-6", help="LLM scorer judge (see llm_scorer.JUDGES), or 'none'")
    parser.add_argument("--examples", type=int, default=8)
    parser.add_argument("--sets", nargs="*", default=["original_10"], choices=list(GOLD_DIRS),
                        help="Which gold sets to use when --papers is not given")
    parser.add_argument("--label", default="", help="Suffix for the run folder name")
    args = parser.parse_args()
    golds = gold_files()
    papers = args.papers or [k for k, (src, _) in golds.items() if src in args.sets]

    judge = None
    if args.judge != "none":
        from almog_work.evaluation.llm_scorer.llm_scorer import azure_chat, matcher_for, score_paper
        chat, model, usage = azure_chat(args.judge)
        judge = lambda key, gold, draft: score_paper(key, gold, draft, chat, model, {}, matcher=matcher_for(args.judge))

    started = datetime.now(timezone.utc)
    out = ALMOG / "evaluation" / "runs" / "xml_vs_gold" / (started.strftime("%Y%m%dT%H%M%SZ") + (f"_{args.label}" if args.label else ""))
    out.mkdir(parents=True)
    DRAFTS.mkdir(parents=True, exist_ok=True)
    rows, notes = [], []
    for key in papers:
        source, gold_path = golds[key]
        gold = json.loads(gold_path.read_text(encoding="utf-8"))
        draft = table_from_xml(fetch_pmc_xml(key), 1, key)
        (DRAFTS / f"{key}_table_1_xml.json").write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
        strict, _ = compare_cells(key, gold["cells"], draft["cells"])
        row = {"paper": key, "gold_set": source, "check": check_type(key, source), "found": draft["found"], "gold_cells": strict.gold_cells, "draft_cells": strict.pred_cells,
               "strict_exact": strict.tp_exact, "strict_f1": f1(strict),
               "strict_precision": round(strict.tp_exact / strict.pred_cells, 4) if strict.pred_cells else 0.0,
               "key_match_value_differs": strict.key_tp - strict.value_match_on_key_tp}
        if judge:
            meaning, _ = judge(key, gold["cells"], draft["cells"])
            row |= {"meaning_exact": meaning.tp_exact, "meaning_f1": f1(meaning),
                    "meaning_precision": round(meaning.tp_exact / meaning.pred_cells, 4) if meaning.pred_cells else 0.0,
                    "meaning_recall": round(meaning.tp_exact / meaning.gold_cells, 4) if meaning.gold_cells else 0.0}
        rows.append(row)
        print(f"{key}: gold {row['gold_cells']}, draft {row['draft_cells']}, strict F1 {row['strict_f1']}"
              + (f", meaning F1 {row['meaning_f1']}" if judge else ""), flush=True)

        gold_set = {cell_tuple(c) for c in gold["cells"]}
        draft_set = {cell_tuple(c) for c in draft["cells"]}
        notes += [f"## {key}", "", f"Strict F1 {row['strict_f1']}" + (f", meaning F1 {row['meaning_f1']}" if judge else ""), "",
                  "| gold columns | draft columns |", "|---|---|"]
        g_cols, d_cols = gold["columns"], draft["columns"]
        for i in range(max(len(g_cols), len(d_cols))):
            notes.append(f"| {g_cols[i] if i < len(g_cols) else ''} | {d_cols[i] if i < len(d_cols) else ''} |")
        for title, cells in (("Only in gold", gold_set - draft_set), ("Only in draft", draft_set - gold_set)):
            cells = sorted(cells, key=lambda c: (c.row_group, c.row_label, c.column_label, c.value))
            notes += ["", f"{title}: {len(cells)} cells" + (f" (first {args.examples})" if len(cells) > args.examples else "")]
            notes += [f"- group={c.row_group or '(none)'} | row={c.row_label} | column={c.column_label} | value={c.value}"
                      for c in cells[:args.examples]]
        notes.append("")

    with open(out / "per_paper.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "differences.md").write_text("\n".join(notes), encoding="utf-8")
    def pooled(subset):
        t = {k: sum(r[k] for r in subset) for k in ("gold_cells", "draft_cells", "strict_exact")}
        out_ = {"papers": len(subset), **t,
                "strict_f1": round(2 * t["strict_exact"] / (t["gold_cells"] + t["draft_cells"]), 4),
                "strict_precision": round(t["strict_exact"] / t["draft_cells"], 4)}
        if judge:
            m = sum(r["meaning_exact"] for r in subset)
            out_ |= {"meaning_f1": round(2 * m / (t["gold_cells"] + t["draft_cells"]), 4),
                     "meaning_precision": round(m / t["draft_cells"], 4),
                     "meaning_recall": round(m / t["gold_cells"], 4)}
        return out_

    total = {}
    summary = {"all": pooled(rows)}
    for check in ("holdout_clean", "dev_tuned", "new_gold_from_xml_draft"):
        if any(r["check"] == check for r in rows):
            summary[check] = pooled([r for r in rows if r["check"] == check])
    config = {"started_at": started.isoformat(), "completed_at": datetime.now(timezone.utc).isoformat(),
              "papers": papers, "judge": args.judge, "drafts": str(DRAFTS.relative_to(ALMOG)),
              "gold_files": {k: str(golds[k][1].relative_to(ALMOG)) for k in papers}, "summary": summary}
    if judge:
        config["usage"] = dict(usage)
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Results: {out}")


if __name__ == "__main__":
    main()
