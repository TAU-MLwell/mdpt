# Handover, git-safe copy (START HERE): state on 2026-12-20

This is the copy of the handover that is kept in git. The repository is **public**, so this file contains **no number
or value computed from any dataset** (Synthea, MIMIC). The full handover, with those numbers and a dated log, is
`HANDOVER.md` (local, git-ignored). If the local copy is lost, start here, then rebuild outputs from the scripts.

## The project in one paragraph
Almog Alfamon's MSc thesis (TAU, advisor Ran Gilad-Bachrach): "Literature-Derived Clinical Rule Base for MDPT".
MDPT (Girshovitz et al., arXiv 2507.02628) makes data-quality tests for a medical dataset from web statistics. This
work instead takes Table 1 (baseline characteristics) of new PubMed Central papers about the *same kind of patients*
and turns each row into a test (e.g. "24% have diabetes": does the researcher's dataset show about the same?). Three
parts, all in `almog_work/`: **pipeline** (papers -> rule base), **generator** (rule base + the dataset's data
profile -> tests; never sees data; GPT decides relevance and codes), **runner** (inside the hospital, rule-based, no
LLM, returns aggregate results only).

## Hard rules (Almog's words, keep them)
- Hospital setting: "the system will never see the data". It receives only parameters: which columns exist, the
  population type, the schema and the coding system. No hospital name.
- Nothing from any dataset goes to git, "not even the smallest piece". Before every commit: scan for keys, UUIDs,
  dates, counts or values computed from data. Outputs, labels sheets L2-L4, `old` folders and Irena's folder stay out.
- Almog runs git herself (`git add .`, then "Sync Changes" in VS Code); Claude prepares and checks.
- Never change anything in MDPT outside `almog_work/`; never touch `*_gold.json`; never print or commit `.env` keys.
- MIMIC row-level data is never shared or copied off the server.
- Every outside source used by code goes into `REFERENCES.md` (local file).
- Evaluation integrity: labels before results; nothing tuned on the 50 evaluation papers; deviations written down.

## How to talk to Almog
Hebrew in chat; **short answers by default**, long only when she asks for depth. Explain as if she has no background
(plain words, an example, bottom line first, no unexplained jargon). For the advisor: attach the actual numbers.
Be critical and honest. Advisor documents: English, readable by an outsider. The labels are hers: Claude may answer
factual questions about a paper, never decide a label.

## Status
- **Stage 1** (correctness fixes) and **stage 2** (acceptance proof): done (code commit `ccb80ac`).
- **Stage 3** (evaluation vs MDPT with the advisor's four metrics: relevant tests found, non-relevant tests created,
  relevant tests missed, tests that found something meaningful). Plan: `EVALUATION_PLAN.md` (local).
  - Done: paper set of 50 new papers (`evaluation/stage3/paper_sets.py`), MDPT reproduction, L1 labels + fact check
    (`evaluation/stage3/L1_paper_fit.csv`, final labels in `R1_final` / `R2_final`), frozen run x3, runner on both
    simulated researchers (Synthea hypertension, MIMIC-III heart failure in ICU) and on planted-error copies, MDPT's
    tests on the same datasets, L2-L4 label sheets (`evaluation/stage3/make_label_sheets.py`).
  - Main finding about paper fit (paper decisions vs Almog's labels, no dataset values): the system never accepted a
    non-fitting paper (0 of 89) but accepted only 2 of 4 fitting decisions in run 1 (3 of 12 over 3 runs), and its
    decisions vary between runs; its reasons use criteria the guide says do not matter. Not fixed on these papers.
  - Metrics script written before any L2-L4 label: `evaluation/stage3/metrics.py` (definitions in its header;
    refuses to run until all labels are filled).

## Population matching (advisor request, 2026-12-15)
- The advisor asked to think deeply about how we decide that two populations (a paper's and the researcher's) are
  similar, taking Table-1 subpopulations (subgroup columns) into account.
- Where matching lives: prompt `generator/relevance.py` (frozen system); human rules
  `evaluation/stage3/LABELLING_GUIDE.md` (they differ, e.g. on a required treatment); researcher descriptions
  `data_profile/profiles/*.json`; the paper's population sentences come from `extraction/extraction_agent.py`.
- Literature review: `reports/Population similarity for Table 1 references.md` (notes in `research_notes/`).
  Findings: no accepted numeric threshold (GRADE, Cochrane); humans agree worst on population fit (Meader 2014);
  a Table-1 value transfers only if it is unrelated to how the two populations were selected (Bareinboim, Tian &
  Pearl 2014), so fit should be decided per row, not per paper; subgroup columns: use a matching column, never an
  outcome-defined column alone (our own rule); a fixed ±15% tolerance is narrower than real between-population spread.
- Chosen: field-by-field questions + a fixed rule in code + majority of 5 runs; row-level fit; column rules; a
  three-level answer; a second labeller. Rejected: one holistic yes/no; an 80% rule; GIST indices and criteria
  emulation (they need the data). Later: a variance-based tolerance.
- Exploratory pilot (`evaluation/stage3/pilot_matching.py`, not an evaluation): same input (paper population
  sentences + researcher description); GPT fills a form, code decides. Version 1 rejected every paper (bugs).
  Version 2: fitting papers accepted 4 of 4 (old system run 1: 2 of 4), non-fitting 0 of 89, 99 of 100 identical
  over 5 runs. Optimistic, because it was fixed on the same papers. Row-level and column parts not built yet.

## Next steps
1. Almog approves the L2-L4 rules in `LABELLING_GUIDE.md`, then labels the L2, L3 and L4 sheets in
   `data/stage3_labels/` (local; do not open `*_KEY.csv` before labelling ends).
2. Run `evaluation/stage3/metrics.py`, then error analysis and the report.
3. Decide the matching rules with the advisor (partial fit; is "treated hypertension" the same population; per-row
   decisions; a structured researcher description; an age restriction within adults), then build the new relevance
   step and evaluate it on a NEW paper set.
4. After the evaluation: delete the planted-error copies of the datasets; tell Irena about two MDPT issues found on
   Synthea (sex/race read from a malformed file; the "obesity" test uses diabetes codes).

## If the local work is lost
Code and documents in git can be restored from GitHub. Outputs are rebuilt by the scripts (pipeline:
`pipeline/run_full_pipeline.py`; researcher datasets: `evaluation/researchers/prepare.py`; stage 3: the scripts in
`evaluation/stage3/`). A local backup of all git-ignored work was made on 2026-12-20 in `~/backups/` on the lab server.
