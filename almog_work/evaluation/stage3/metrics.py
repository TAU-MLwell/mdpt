"""Stage-3 metrics from the L2, L3 and L4 labels (EVALUATION_PLAN.md section 7). Writes STAGE3_METRICS.md.

Written on 2026-12-15, before any L2-L4 label was made (plan section 10, rule 3). The definitions below are fixed
here; any later change is a deviation and must be written down in the plan.

Inputs: the label sheets and their keys in data/stage3_labels/ (built by make_label_sheets.py), frames.json (frame
sizes), the L1 file, the frozen run outputs (generator runs 1-3, runner run 1, MDPT run). The output shows aggregate
values computed from the datasets, so it is git-ignored.

Definitions (per researcher, our system and MDPT side by side):
- Labels are normalised: L2 relevant / not relevant / unsure; L3 data problem / population difference / wrong
  expected value / system error / unsure; L4 yes, missed / no, correctly skipped / unsure. The script stops if a
  label is empty or not one of these, unless --allow-incomplete is given (the output is then marked as not
  reportable).
- Shares: count / number labelled, with "unsure" kept in the denominator (main result). A second share with unsure
  left out is also given (sensitivity). 95% Wilson interval for every share.
- Sampled frames (MDPT in L2 and L3; ours is labelled in full): estimated count in the frame = share x frame size,
  with the interval scaled the same way. No finite-population correction (the interval is slightly too wide).
- Ours vs MDPT: difference of the two shares with the Newcombe hybrid score interval (method 10 of Newcombe 1998),
  for the share of relevant tests (L2) and for the shares of "data problem" and "system error" among failed tests
  (L3).
- Metric 1, relevant tests found: L2 'relevant'. For ours a test also counts only if its paper is not labelled
  'does not fit' in L1. Also reported: relevant AND the test ran (passed or failed).
- Metric 2, non-relevant tests created: L2 'not relevant', plus (ours) tests from papers labelled 'does not fit' in
  L1 (counted once). MDPT tests that state no expected value are not in the L2 frame: they are counted separately.
- Metric 3, relevant tests missed (ours only; MDPT has no list of the tests it could have made):
  (a) per run: Table-1 rows of papers labelled 'fits' that the system rejected; all rows, and the rows with a
      statistic the system can compare (count/percent, percent, mean with SD). Not labelled, so an upper bound.
      Cause: the relevance decision.
  (b) L4 'yes, missed' (all rows of the accepted fitting papers that did not become a test that ran), split by the
      system's reason (cause), mapped to the plan's causes.
  Within-paper recall: of the rows of accepted fitting papers that should have become a running test, the share
  that did = (L2 relevant AND ran, from those papers) / (that + L4 'yes, missed').
- Metric 4, tests that found something meaningful: L3 'data problem', as a share of failed tests (sampled for MDPT)
  and of all tests that ran (estimated count / tests that ran). Planted errors: STAGE3_RESULTS.md section 7.
- Error-analysis examples: up to 10 random items (seed 0) per error type, per researcher and system.

Usage (from almog_work/): .venv/bin/python evaluation/stage3/metrics.py [--labels DIR] [--allow-incomplete]
"""
import argparse
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from results_tables import L1, PIPELINE, R, ROOT, decisions, label, mdpt_tests, our_tests, table  # noqa: E402

OUT = ROOT / "STAGE3_METRICS.md"
LABELS = ROOT / "data" / "stage3_labels"
EXPORTABLE = ("count_percent", "percent", "mean_sd")
SYSTEMS = ("ours", "MDPT")
SEED = 0
Z = 1.96

L2_VALUES = ("relevant", "not relevant", "unsure")
L3_VALUES = ("data problem", "population difference", "wrong expected value", "system error", "unsure")
L4_VALUES = ("yes, missed", "no, correctly skipped", "unsure")
# The system's reason for not making a running test (L4 'why_not') -> (detailed cause, the plan's cause).
L4_CAUSES = [("statistic type median_iqr", "median / IQR not supported", "row type"),
             ("statistic type", "other statistic type (P value, range, ...)", "row type"),
             ("row kind 'other'", "row kind not tested (outcome, score, other)", "row type"),
             ("no code", "no code found in the dataset's coding system", "no code found"),
             ("measurement category", "category of a measurement without a threshold", "row type"),
             ("cannot combine the group columns", "group columns cannot be combined", "row type"),
             ("runner:", "runner could not decide (unit, too few values)", "unit / too few patients")]


# ---------- statistics ----------

def wilson(k, n):
    if n == 0:
        return None
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def newcombe(k1, n1, k2, n2):
    """Difference p1 - p2 with the Newcombe hybrid score interval (method 10)."""
    a, b = wilson(k1, n1), wilson(k2, n2)
    if a is None or b is None:
        return None
    (p1, l1, u1), (p2, l2, u2) = a, b
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def share(k, n):
    w = wilson(k, n)
    return "n/a" if w is None else f"{k}/{n} = {100 * w[0]:.0f}% ({100 * w[1]:.0f}–{100 * w[2]:.0f}%)"


def scaled(k, n, frame):
    """Estimated count in a frame of size `frame` from k of n labelled; exact when the frame was labelled in full."""
    w = wilson(k, n)
    if w is None:
        return "n/a"
    if n == frame:
        return f"{k} of {frame} (all labelled)"
    return f"≈{w[0] * frame:.0f} of {frame} ({w[1] * frame:.0f}–{w[2] * frame:.0f})"


def diff(k1, n1, k2, n2):
    d = newcombe(k1, n1, k2, n2)
    return "n/a" if d is None else f"{100 * d[0]:+.0f} points ({100 * d[1]:+.0f} to {100 * d[2]:+.0f})"


# ---------- labels ----------

def normalise(value, allowed):
    v = " ".join((value or "").strip().lower().replace("_", " ").split())
    if v in allowed:
        return v
    if allowed is L4_VALUES and v:
        return {"y": "yes, missed", "n": "no, correctly skipped"}.get(v[0], v if v != "unsure" else "unsure")
    if allowed is L2_VALUES and v in ("not-relevant", "irrelevant"):
        return "not relevant"
    return v


def load(labels_dir, name, column, allowed):
    sheet = list(csv.DictReader(open(labels_dir / f"{name}.csv", encoding="utf-8-sig")))
    key = {r["item"]: r for r in csv.DictReader(open(labels_dir / f"{name}_KEY.csv", encoding="utf-8-sig"))}
    rows, problems = [], []
    for r in sheet:
        v = normalise(r.get(column), allowed)
        if v not in allowed:
            problems.append(f"{r['item']}: {'empty' if not v else repr(r.get(column))}")
        rows.append(dict(r, **key[r["item"]], label=v))
    if len(key) != len(sheet):
        problems.append(f"{name}: {len(sheet)} rows in the sheet but {len(key)} in the key")
    return rows, problems


# ---------- frames from the frozen runs ----------

def l1_labels(res):
    return {r["pmcid"].strip(): label(r, res)
            for r in csv.DictReader(open(L1, encoding="utf-8-sig")) if r["pmcid"].strip()}


def rejected_fitting_rows(res, l1):
    out = []
    dec = decisions(res)
    for run in (1, 2, 3):
        papers = [p for p, lab in l1.items() if lab == "fits" and dec[p][run][0] == "rejected"]
        rows, comparable = 0, 0
        for p in papers:
            rules = json.load(open(PIPELINE / "papers" / f"{p}.json")).get("rules") or []
            keys = {}
            for r in rules:
                keys.setdefault((r.get("row_group") or "", r.get("row_label") or ""), []).append(r)
            rows += len(keys)
            comparable += sum(any(r.get("stat_type") in EXPORTABLE and not r.get("skip_reason") for r in rs)
                              for rs in keys.values())
        out.append((run, len(papers), ", ".join(papers) or "none", rows, comparable))
    return out


def l4_cause(why):
    for prefix, detail, plan in L4_CAUSES:
        if why.startswith(prefix):
            return detail, plan
    return "other", "other"


def ran_counts(res):
    ours = [t for t in our_tests(res) if t.get("result") in ("passed", "failed")]
    mdpt = [t for t in mdpt_tests(res) if t["status"] == "ran"]
    return {"ours": len(ours), "MDPT": len(mdpt)}


# ---------- report ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", type=Path, default=LABELS)
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    l2, p2 = load(args.labels, "L2_relevance", "L2_label", L2_VALUES)
    l3, p3 = load(args.labels, "L3_failure_cause", "L3_label", L3_VALUES)
    l4, p4 = load(args.labels, "L4_missed_rows", "L4_label", L4_VALUES)
    problems = p2 + p3 + p4
    if problems and not args.allow_incomplete:
        raise SystemExit(f"{len(problems)} labels are empty or not allowed, e.g. {problems[:10]}.\n"
                         "Finish the labels, or run with --allow-incomplete (output not reportable).")
    frames = json.load(open(args.labels / "frames.json"))["frames"]
    rng = random.Random(SEED)

    md = ["# Stage 3 metrics: our system vs MDPT (the advisor's four metrics)", "",
          "Generated by `evaluation/stage3/metrics.py` (written before any L2–L4 label was made) from Almog's labels "
          "L1–L4 and the frozen run outputs. Definitions: the script's header and `EVALUATION_PLAN.md` section 7.", "",
          "**How to read a share.** `5/14 = 36% (13–65%)` means 5 of the 14 labelled items, and the range is the 95% "
          "confidence interval: with this few items the true share could reasonably lie anywhere in it. *Unsure* "
          "labels are counted in the denominator. Where only a random sample of MDPT's tests was labelled, the count "
          "for all of MDPT's tests is estimated from the sample (marked ≈).", ""]
    if problems:
        md += [f"> **NOT REPORTABLE: {len(problems)} labels are missing or invalid** (run with --allow-incomplete).", ""]

    summary = []
    sections = {"m1": [], "m3": [], "m4": [], "ex": []}
    for res in R:
        l1 = l1_labels(res)
        ran = ran_counts(res)
        fr = frames[res]
        l2_frame = {"ours": fr["ours_created"], "MDPT": fr["mdpt_with_expected"]}
        l3_frame = {"ours": fr["ours_failed"], "MDPT": fr["mdpt_failed"]}
        k2, k3 = {}, {}

        # Metrics 1 and 2: relevance (L2)
        body = []
        for s in SYSTEMS:
            items = [i for i in l2 if i["researcher"] == res and i["system"] == s]
            n = len(items)
            nofit_paper = [i for i in items if s == "ours" and l1.get(i["test_id"].split(":")[0]) == "does not fit"]
            rel = [i for i in items if i["label"] == "relevant" and i not in nofit_paper]
            notrel = [i for i in items if i["label"] == "not relevant" or i in nofit_paper]
            uns = [i for i in items if i["label"] == "unsure" and i not in nofit_paper]
            rel_ran = [i for i in rel if i["result"] in ("passed", "failed")]
            k2[s] = (len(rel), n, len(notrel))
            body.append([s, l2_frame[s], n, len(rel), len(notrel), len(uns), share(len(rel), n),
                         share(len(rel), len(rel) + len(notrel)), scaled(len(rel), n, l2_frame[s]),
                         scaled(len(notrel), n, l2_frame[s]), share(len(rel_ran), n)])
        no_expected = fr["mdpt_all"] - fr["mdpt_with_expected"]
        sections["m1"] += [f"### {R[res]['name']}", "",
                           table(["System", "Tests in frame", "Labelled", "Relevant", "Not relevant", "Unsure",
                                  "Share relevant", "Share relevant (unsure left out)", "Relevant tests (frame)",
                                  "Non-relevant tests (frame)", "Relevant and ran"], body), "",
                           f"Ours − MDPT, share relevant: {diff(k2['ours'][0], k2['ours'][1], k2['MDPT'][0], k2['MDPT'][1])}. "
                           f"MDPT tests with no expected value (not a reference, outside the frame): {no_expected}. "
                           f"Our tests from papers labelled *does not fit*: "
                           f"{sum(1 for i in l2 if i['researcher'] == res and i['system'] == 'ours' and l1.get(i['test_id'].split(':')[0]) == 'does not fit')}.", ""]

        # Metric 3: missed (ours)
        rej = rejected_fitting_rows(res, l1)
        items4 = [i for i in l4 if i["researcher"] == res]
        yes = [i for i in items4 if i["label"] == "yes, missed"]
        causes = Counter()
        for i in items4:
            causes[(l4_cause(i["why_not"]), i["label"])] += 1
        cause_rows = [[d, p, causes[((d, p), "yes, missed")], causes[((d, p), "no, correctly skipped")],
                       causes[((d, p), "unsure")]] for d, p in sorted({c for c, _ in causes})]
        accepted_fit = {p for p in fr["accepted_papers"] if l1.get(p) == "fits"}
        found = [i for i in l2 if i["researcher"] == res and i["system"] == "ours" and i["label"] == "relevant"
                 and i["result"] in ("passed", "failed") and i["test_id"].split(":")[0] in accepted_fit]
        sections["m3"] += [f"### {R[res]['name']}", "",
                           "(a) Rows of fitting papers that the system rejected (cause: the relevance decision; not "
                           "labelled, so an upper bound):", "",
                           table(["Run", "Fitting papers rejected", "Papers", "Table-1 rows", "Rows with a comparable statistic"],
                                 [list(r) for r in rej]), "",
                           f"(b) Rows of the accepted fitting papers that did not become a running test (L4): "
                           f"{len(items4)} rows; yes, missed: {share(len(yes), len(items4))}.", "",
                           table(["System's reason", "Plan's cause", "Yes, missed", "No, correctly skipped", "Unsure"],
                                 cause_rows) if cause_rows else "No L4 rows.", "",
                           f"Within-paper recall (accepted fitting papers): relevant tests that ran / (those + missed) = "
                           f"{share(len(found), len(found) + len(yes))}.", ""]

        # Metric 4: meaningful (L3)
        body = []
        for s in SYSTEMS:
            items = [i for i in l3 if i["researcher"] == res and i["system"] == s]
            n = len(items)
            c = Counter(i["label"] for i in items)
            k3[s] = (c["data problem"], c["system error"], n)
            w = wilson(c["data problem"], n)
            of_ran = ("n/a" if w is None or not ran[s] else
                      f"≈{100 * w[0] * l3_frame[s] / ran[s]:.0f}% of {ran[s]} ({100 * w[1] * l3_frame[s] / ran[s]:.0f}–"
                      f"{100 * w[2] * l3_frame[s] / ran[s]:.0f}%)")
            if n == l3_frame[s] and ran[s]:
                of_ran = share(c["data problem"], ran[s])
            body.append([s, l3_frame[s], n] + [c[v] for v in L3_VALUES] +
                        [share(c["data problem"], n), scaled(c["data problem"], n, l3_frame[s]), of_ran,
                         share(c["system error"], n)])
        sections["m4"] += [f"### {R[res]['name']}", "",
                           table(["System", "Failed tests", "Labelled"] + [v.capitalize() for v in L3_VALUES] +
                                 ["Share data problem (of failed)", "Data-problem tests (all failed)",
                                  "Data problem, of tests that ran", "Share system error (of failed)"], body), "",
                           f"Ours − MDPT: data problem {diff(k3['ours'][0], k3['ours'][2], k3['MDPT'][0], k3['MDPT'][2])}; "
                           f"system error {diff(k3['ours'][1], k3['ours'][2], k3['MDPT'][1], k3['MDPT'][2])}.", ""]

        # Summary row per system
        for s in SYSTEMS:
            summary.append([res, s, scaled(k2[s][0], k2[s][1], l2_frame[s]), scaled(k2[s][2], k2[s][1], l2_frame[s]),
                            (f"(a) run 1: {rej[0][4]} rows; (b) {len(yes)} rows" if s == "ours" else "not measurable"),
                            scaled(k3[s][0], k3[s][2], l3_frame[s])])

        # Error-analysis examples
        groups = []
        for s in SYSTEMS:
            groups.append((f"{s}: L2 not relevant", [i for i in l2 if i["researcher"] == res and i["system"] == s
                                                    and i["label"] == "not relevant"], "variable", "L2_note"))
            for v in L3_VALUES:
                groups.append((f"{s}: L3 {v}", [i for i in l3 if i["researcher"] == res and i["system"] == s
                                               and i["label"] == v], "variable", "L3_note"))
        groups.append(("ours: L4 yes, missed", yes, "variable", "L4_note"))
        for title, items, field, note in groups:
            if not items:
                continue
            pick = items if len(items) <= 10 else rng.sample(items, 10)
            sections["ex"] += [f"**{R[res]['name'].split(':')[0]}, {title}** ({len(items)} items)", "",
                               table(["Item", "Variable", "Expected", "Data", "Why not / codes", "Note"],
                                     [[i["item"], (i.get(field) or "")[:70].replace("|", "/"),
                                       (i.get("expected") or i.get("value_text") or "")[:50].replace("|", "/"),
                                       (i.get("data_value") or "")[:12],
                                       (i.get("why_not") or i.get("codes") or "")[:70].replace("|", "/"),
                                       (i.get(note) or "")[:120].replace("|", "/")] for i in pick]), ""]

    md += ["## Summary: the four metrics", "",
           table(["Researcher", "System", "1. Relevant tests found", "2. Non-relevant tests created",
                  "3. Relevant tests missed", "4. Tests that found a data problem (of failed tests)"], summary), "",
           "Metric 4 also includes the planted errors (`STAGE3_RESULTS.md` section 7).", "",
           "## 1–2. Relevant and non-relevant tests (L2)", ""] + sections["m1"] + \
          ["## 3. Relevant tests missed (our system only)", ""] + sections["m3"] + \
          ["## 4. Why tests failed (L3): tests that found something meaningful", ""] + sections["m4"] + \
          ["## Examples for the error analysis (up to 10 random items per type)", ""] + sections["ex"]
    args.out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written {args.out}" + (f" (NOT REPORTABLE: {len(problems)} labels missing or invalid)" if problems else ""))


if __name__ == "__main__":
    main()
