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
DRAFTS = ALMOG / "data" / "xml_tables"


def f1(score):
    total = score.gold_cells + score.pred_cells
    return round(2 * score.tp_exact / total, 4) if total else 0.0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--papers", nargs="*", help="Default: every gold table whose paper id starts with PMC")
    parser.add_argument("--judge", default="luna-6", help="LLM scorer judge (see llm_scorer.JUDGES), or 'none'")
    parser.add_argument("--examples", type=int, default=8)
    args = parser.parse_args()
    papers = args.papers or sorted(p.name.split("_table_")[0] for p in GOLD.glob("PMC*_table_1_gold.json"))

    judge = None
    if args.judge != "none":
        from almog_work.evaluation.llm_scorer.llm_scorer import azure_chat, matcher_for, score_paper
        chat, model, usage = azure_chat(args.judge)
        judge = lambda key, gold, draft: score_paper(key, gold, draft, chat, model, {}, matcher=matcher_for(args.judge))

    started = datetime.now(timezone.utc)
    out = ALMOG / "evaluation" / "runs" / "xml_vs_gold" / started.strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True)
    DRAFTS.mkdir(parents=True, exist_ok=True)
    rows, notes = [], []
    for key in papers:
        gold = json.loads((GOLD / f"{key}_table_1_gold.json").read_text(encoding="utf-8"))
        draft = table_from_xml(fetch_pmc_xml(key), 1, key)
        (DRAFTS / f"{key}_table_1_xml.json").write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
        strict, _ = compare_cells(key, gold["cells"], draft["cells"])
        row = {"paper": key, "found": draft["found"], "gold_cells": strict.gold_cells, "draft_cells": strict.pred_cells,
               "strict_exact": strict.tp_exact, "strict_f1": f1(strict),
               "strict_precision": round(strict.tp_exact / strict.pred_cells, 4) if strict.pred_cells else 0.0,
               "key_match_value_differs": strict.key_tp - strict.value_match_on_key_tp}
        if judge:
            meaning, _ = judge(key, gold["cells"], draft["cells"])
            row |= {"meaning_exact": meaning.tp_exact, "meaning_f1": f1(meaning)}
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
    total = {k: sum(r[k] for r in rows) for k in ("gold_cells", "draft_cells", "strict_exact")}
    summary = {"strict_f1": round(2 * total["strict_exact"] / (total["gold_cells"] + total["draft_cells"]), 4)}
    if judge:
        meaning = sum(r["meaning_exact"] for r in rows)
        summary["meaning_f1"] = round(2 * meaning / (total["gold_cells"] + total["draft_cells"]), 4)
    config = {"started_at": started.isoformat(), "completed_at": datetime.now(timezone.utc).isoformat(),
              "papers": papers, "judge": args.judge, "drafts": str(DRAFTS.relative_to(ALMOG)), **total, **summary}
    if judge:
        config["usage"] = dict(usage)
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"Overall: {summary}; results: {out}")


if __name__ == "__main__":
    main()
