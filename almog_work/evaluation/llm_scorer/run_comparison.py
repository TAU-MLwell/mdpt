"""Re-score a finished loop's saved dev predictions with the LLM scorer; nothing is extracted again and scores.json is not touched."""
import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from almog_work.evaluation.llm_scorer.llm_scorer import (
    PAIR_JUDGES, PAIR_PROMPT_VERSION, PROMPT_VERSION, azure_chat, matcher_for, score_paper)
from almog_work.evaluation.scorer.score_table_extraction import aggregate_scores, compare_cells

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent
ALMOG = EVAL.parent
DEFAULT_LOOP = EVAL / "runs" / "loops" / "loop_20261018T115610Z_3e75ae0c"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop-dir", type=Path, default=DEFAULT_LOOP)
    parser.add_argument("--versions", nargs="*")
    parser.add_argument("--papers", nargs="*")
    parser.add_argument("--split", choices=("dev", "holdout"), default="dev")
    parser.add_argument("--final", action="store_true", help="Required for the holdout split")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--judge", default="gpt-5.1", help="Judge model (see JUDGES in llm_scorer.py)")
    parser.add_argument("--fresh", action="store_true",
                        help="Independent run: start from an empty cache and keep the judgments in the run folder only")
    args = parser.parse_args()
    if args.split == "holdout" and not args.final:
        parser.error("The holdout split requires --final")

    dev = json.loads((EVAL / "prompt_loop" / "config.json").read_text(encoding="utf-8"))["splits"][args.split]["papers"]
    papers = args.papers or dev
    if set(papers) - set(dev):
        parser.error("Papers must belong to the chosen split")
    gold = {k: json.loads((ALMOG / "data" / "gold_tables" / f"{k}_table_1_gold.json").read_text(encoding="utf-8"))["cells"] for k in papers}
    runs = args.loop_dir / "runs"
    versions = args.versions or sorted(p.name for p in runs.iterdir() if p.is_dir())

    chat, model, usage = azure_chat(args.judge)
    started = datetime.now(timezone.utc)
    out = EVAL / "runs" / "llm_scorer" / (
        started.strftime("%Y%m%dT%H%M%SZ") + f"_cells_{model}__{args.loop_dir.resolve().name}" + ("_fresh" if args.fresh else ""))
    out.mkdir(parents=True)
    cache_path = out / "judgments.json" if args.fresh else HERE / "cache" / f"cells_{model}.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    config = {"started_at": started.isoformat(), "judge": args.judge, "deployment": model,
              "prompt_version": PAIR_PROMPT_VERSION if args.judge in PAIR_JUDGES else PROMPT_VERSION, "loop_dir": str(args.loop_dir.resolve().relative_to(ALMOG)),
              "split": args.split, "versions": versions, "papers": papers, "fresh_cache": args.fresh,
              "cache": str(cache_path.relative_to(ALMOG))}
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    def work(item):
        version, key = item
        run_dir = runs / version
        entry = {p["key"]: p for p in json.loads((run_dir / "run.json").read_text(encoding="utf-8"))["papers"]}[key]
        pred = json.loads((run_dir / entry["prediction"]).read_text(encoding="utf-8"))["cells"] if entry.get("prediction") else []
        strict, _ = compare_cells(key, gold[key], pred)
        llm, _ = score_paper(key, gold[key], pred, chat, model, cache, matcher=matcher_for(args.judge))
        print(f"  {version} {key} done", flush=True)
        return version, key, strict, llm

    try:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            results = list(pool.map(work, [(v, k) for v in versions for k in papers]))
    finally:
        cache_path.parent.mkdir(exist_ok=True)
        cache_path.write_text(json.dumps(cache), encoding="utf-8")

    f1 = lambda s: round(2 * s.tp_exact / (s.gold_cells + s.pred_cells), 4) if s.gold_cells + s.pred_cells else 0.0
    per_paper = [{"version": v, "paper": k, "f1_strict": f1(s), "f1_llm": f1(l)} for v, k, s, l in results]
    per_version = [{"version": v, "f1_strict": aggregate_scores([s for w, _, s, _ in results if w == v])["cells"]["f1"],
                    "f1_llm": aggregate_scores([l for w, _, _, l in results if w == v])["cells"]["f1"]} for v in versions]
    for name, rows in (("per_paper.csv", per_paper), ("per_version.csv", per_version)):
        with open(out / name, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    config.update(completed_at=datetime.now(timezone.utc).isoformat(),
                  usage=dict(usage))
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    for r in per_version:
        print(f"{r['version']:5} strict {r['f1_strict']:.3f}  llm {r['f1_llm']:.3f}")
    print(f"tokens: input {usage['input']}, output {usage['output']}; results: {out}")


if __name__ == "__main__":
    main()
