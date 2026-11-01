"""Read-only: compare LLM-scorer judges on the same saved predictions (Experiment 5 part B, EXPERIMENT_LOG 6.11).

Reads the re-scoring folders in runs/llm_scorer/ that scored one loop, groups them by judge deployment, and
writes per-version and per-paper means and sample standard deviations over each judge's independent runs. Folders
without config.json (the three gpt-5.1 runs of section 6.8) scored loop 4 and are read from their folder name.
Nothing is scored again and no model is called.

Usage (from /home/almogalfamon/mdpt):
    almog_work/.venv/bin/python almog_work/evaluation/analysis/compare_judges.py [--loop loop_20261018T115610Z_3e75ae0c]
Writes runs/judge_comparison/<loop>/{runs.csv, per_version.csv, per_paper.csv}.
"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

EVAL = Path(__file__).resolve().parents[1]
RUNS = EVAL / "runs" / "llm_scorer"
LEGACY_LOOP = "loop_20261018T115610Z_3e75ae0c"  # the gpt-5.1 runs of section 6.8 have no config.json
NAME = re.compile(r"^(?P<time>\d{8}T\d{6}Z)_cells_(?P<deployment>.+?)(?:__(?P<loop>loop_[^_].*?))?(?P<fresh>_fresh)?$")


def runs_for(loop):
    """[(folder, deployment)] of complete re-scoring runs of `loop`, oldest first."""
    found = []
    for folder in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        match = NAME.match(folder.name)
        if not match or not (folder / "per_paper.csv").exists():
            continue
        config = folder / "config.json"
        if config.exists():
            config = json.loads(config.read_text(encoding="utf-8"))
            if "completed_at" not in config or Path(config["loop_dir"]).name != loop:
                continue
            found.append((folder, config["deployment"]))
        elif loop == LEGACY_LOOP and not match["loop"]:
            found.append((folder, match["deployment"]))
    return found


def _sd(scores):
    """Sample SD, or empty when a judge has a single run."""
    return round(stdev(scores), 4) if len(scores) > 1 else ""


def _fmt(sd):
    return "  -  " if sd == "" else f"{sd:.3f}"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--loop", default=LEGACY_LOOP, help="Loop folder name whose saved predictions were re-scored")
    args = parser.parse_args()
    runs = runs_for(args.loop)
    if not runs:
        parser.error(f"No complete re-scoring runs of {args.loop}")

    version_scores, paper_scores, strict = defaultdict(list), defaultdict(list), {}
    for folder, judge in runs:
        for row in read_csv(folder / "per_version.csv"):
            version_scores[judge, row["version"]].append(float(row["f1_llm"]))
            strict[row["version"]] = float(row["f1_strict"])
        for row in read_csv(folder / "per_paper.csv"):
            paper_scores[judge, row["version"], row["paper"]].append(float(row["f1_llm"]))
            strict[row["version"], row["paper"]] = float(row["f1_strict"])
    judges = list(dict.fromkeys(judge for _, judge in runs))
    versions = sorted({v for _, v in version_scores})
    papers = list(dict.fromkeys(p for _, _, p in paper_scores))

    out = EVAL / "runs" / "judge_comparison" / args.loop
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "runs.csv", [{"judge": judge, "run": folder.name} for folder, judge in runs])
    per_version = []
    for v in versions:
        row = {"version": v, "f1_strict": strict[v]}
        for judge in judges:
            scores = version_scores[judge, v]
            row |= {f"{judge}_runs": len(scores), f"{judge}_mean": round(mean(scores), 4),
                    f"{judge}_sd": _sd(scores)}
        per_version.append(row)
    write_csv(out / "per_version.csv", per_version)
    per_paper = []
    for p in papers:
        row = {"paper": p, "f1_strict_mean": round(mean(strict[v, p] for v in versions), 4)}
        for judge in judges:
            row |= {f"{judge}_mean": round(mean(mean(paper_scores[judge, v, p]) for v in versions), 4),
                    f"{judge}_run_sd": "" if len(paper_scores[judge, versions[0], p]) < 2 else
                    round(mean(stdev(paper_scores[judge, v, p]) for v in versions), 4)}
        per_paper.append(row)
    write_csv(out / "per_paper.csv", per_paper)

    print(f"Loop {args.loop}; runs per judge: " + ", ".join(
        f"{j} {sum(1 for _, k in runs if k == j)}" for j in judges))
    print("version strict " + " ".join(f"{j[:16]:>22}" for j in judges))
    for row in per_version:
        print(f"{row['version']:8} {row['f1_strict']:.3f} " + " ".join(
            f"{row[j + '_mean']:15.3f} ±{_fmt(row[j + '_sd'])}" for j in judges))
    print("paper (mean over versions; mean SD between runs; '-' = one run)")
    for row in per_paper:
        print(f"{row['paper']:12} strict {row['f1_strict_mean']:.2f} " + " ".join(
            f"{j[:16]:>16} {row[j + '_mean']:.2f} (sd {_fmt(row[j + '_run_sd'])})" for j in judges))
    print(f"Written: {out}")


if __name__ == "__main__":
    main()
