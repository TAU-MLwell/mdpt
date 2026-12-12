"""Acceptance check 2 (stage 2): recompute 30 random test results independently.

Takes the runner's results of a real run (both researchers), draws 30 tests that ran (passed or failed) at random
(seed 0), and recomputes each test's data value with the independent implementation (independent.py). Pass
criterion, fixed in advance: all 30 are identical up to the runner's rounding (2 decimals for shares, 3 for means).
Category tests whose limits were converted to another unit use the same conversion (common/units.py, which has its
own unit tests).

Usage (from almog_work/):
    .venv/bin/python evaluation/acceptance/recompute.py \
        --run synthea_hypertension=data/runner_results/<run> --run mimic_heart_failure=data/runner_results/<run>
Output: data/acceptance/<time>_recompute/report.json (git-ignored).
"""
import argparse
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "common")]
from independent import Independent  # noqa: E402
from units import conversion  # noqa: E402

SAMPLE, SEED = 30, 0


def generated_test(run_dir: Path, pmcid: str, test_id: str) -> dict:
    generated = Path(json.loads((run_dir / "config.json").read_text())["generated"])
    if not generated.is_absolute():
        generated = ROOT / generated
    tests = json.loads((generated / "papers" / f"{pmcid}.json").read_text())["tests"]
    return next(t for t in tests if t["test_id"] == test_id)


def recompute(ind: Independent, test: dict, result: dict) -> float:
    target = test["target"]
    if target in ("diagnoses", "procedures", "drugs"):
        return ind.share_with_codes(target, test["codes"])
    if target == "sex":
        share = ind.share_female()
        return share if test["sex"] == "female" else 100.0 - share
    ages = ind.ages()
    if target == "age_mean":
        return float(ages.mean())
    if target == "age_category":
        return 100.0 * in_category(ages, test["category"]).mean()
    values = ind.closest_values(target.replace("_category", ""), test["codes"])
    if not target.endswith("_category"):
        return float(values.mean())
    category = dict(test["category"])
    if test.get("paper_unit") and result.get("data_unit") and test["paper_unit"] != result["data_unit"]:
        slope, intercept = conversion(test["paper_unit"], result["data_unit"], test.get("concept") or test["row"])
        for key in ("min", "max"):
            if key in category:
                category[key] = slope * category[key] + intercept
    return 100.0 * in_category(values, category).mean()


def in_category(values, c):
    ok = values == values
    if "min" in c:
        ok &= (values >= c["min"]) if c.get("min_inclusive", True) else (values > c["min"])
    if "max" in c:
        ok &= (values <= c["max"]) if c.get("max_inclusive", True) else (values < c["max"])
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--run", action="append", required=True, help="researcher=runner_results folder")
    args = parser.parse_args()
    pool = []
    for item in args.run:
        name, folder = item.split("=", 1)
        run_dir = Path(folder) if Path(folder).is_absolute() else ROOT / folder
        for f in sorted((run_dir / "papers").glob("*.json")):
            for r in json.loads(f.read_text())["tests"]:
                if r.get("result") in ("passed", "failed") and r.get("data_value") is not None:
                    pool.append((name, run_dir, f.stem, r))
    sample = random.Random(SEED).sample(pool, min(SAMPLE, len(pool)))
    cache, rows, ok = {}, [], True
    for name, run_dir, pmcid, result in sample:
        ind = cache.setdefault(name, Independent(name))
        test = generated_test(run_dir, pmcid, result["test_id"])
        value = recompute(ind, test, result)
        tolerance = 0.0051 if test["comparison"] == "percentage" else 0.00051
        diff = abs(value - float(result["data_value"]))
        good = bool(diff <= tolerance)
        ok &= good
        rows.append({"researcher": name, "paper": pmcid, "test": result["row"], "target": test["target"],
                     "runner": result["data_value"], "independent": round(value, 6), "difference": round(diff, 6),
                     "check": "OK" if good else "DIFFERENT"})
        print(f"  {'OK' if good else 'DIFF'}  {name[:8]:8} {test['target']:15} {result['row'][-38:]:38} runner "
              f"{result['data_value']!s:>10} independent {value:>12.4f}", flush=True)
    out = ROOT / "data" / "acceptance" / f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_recompute"
    out.mkdir(parents=True)
    (out / "report.json").write_text(json.dumps({"all_identical": ok, "sample": len(rows), "pool": len(pool),
                                                 "rows": rows}, indent=1))
    print(f"\n{len(rows)} of {len(pool)} results recomputed: {'ALL IDENTICAL' if ok else 'DIFFERENCES'} -> {out}")


if __name__ == "__main__":
    main()
