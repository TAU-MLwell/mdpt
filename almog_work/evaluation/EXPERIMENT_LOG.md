# Table 1 prompt-optimization experiment: log

Single place for the whole history of this work: how it started, what was built, what was run, what came out, and what it means. Add new events to section 0 (newest at the bottom), new results to section 6, and update sections 7 and 8; do not rewrite earlier results.

Last updated: 2026-10-25

---

## Start here: where this fits in the project

**The project** (`project_description.md`): a literature-derived clinical rule base for MDPT. Pipeline stages: PubMed ingestion, rule extraction agent, validation agent, rule database, connection to MDPT.

**This folder** is a sub-step that supports the extraction agent: how to measure its quality against hand-made gold tables and improve its prompt from the scores. It belongs to roadmap task 7, "Refine the prompts and agents", and started from the advisor meeting of 10-08. It is not a pipeline stage.

**Folder map**

| Folder (under `almog_work/`) | What it holds | Part of |
|---|---|---|
| `data_acquisition/`, `extraction/`, `validation/` (agent only), `pipeline/`, `common/` | the pipeline stages and the Azure client | the project pipeline (unchanged) |
| `data/gold_tables/`, `data/table1_papers/` | hand-made gold tables and the paper texts | shared with the original curation scripts, so they stay in `data/` |
| `evaluation/scorer/` | strict scorer, scoring service, their tests | this sub-step |
| `evaluation/prompt_loop/` | the prompt-improvement loop: extractor, runner, optimizer, scorer client, config, baseline prompt, tests | this sub-step |
| `evaluation/llm_scorer/` | the LLM scorer (3 files) and its judgment cache | this sub-step |
| `evaluation/analysis/` | two read-only analysis scripts for finished loops | this sub-step |
| `evaluation/runs/loops/`, `runs/holdout/`, `runs/llm_scorer/` | outputs of the loops, the holdout runs and the LLM scorer | this sub-step |
| `evaluation/EXPERIMENT_LOG.md` | this log | this sub-step |

**Old to new paths** (sections 0 and 6 are history and use the old names; moved on 2026-10-25): `validation/score_table_extraction.py` and `validation/scoring_service.py` now `evaluation/scorer/`; `table1_experiment/` now `evaluation/prompt_loop/`, except `analyze_dev_runs.py` and `rescore_normalized.py` now `evaluation/analysis/`; `scorer_comparison/` now `evaluation/llm_scorer/`; `data/table1_experiments/loop_*` now `evaluation/runs/loops/`, `holdout_*` now `evaluation/runs/holdout/`; `scorer_comparison/results/` now `evaluation/runs/llm_scorer/`; this log was `table1_experiment/EXPERIMENT_LOG.md`.

**What to read first:** section 7 (conclusions) and section 6.7 (the current LLM scorer). Section 6.6 and loops 1 to 3 are superseded history.

---

## 0. Timeline of the whole project

Dates are 2026. Details after 2026-10-11 come from the chat session record; the first days of data collection (before the first entry below) are known only from the files they left (`almog_work/data_acquisition/`, `almog_work/data/`).

| Date | What happened |
|---|---|
| before 10-08 | PubMed day snapshot of 2026-09-01 and PMC full-text fetching (`data_acquisition/`). Earlier Granite/GPU extraction work was removed in favor of GPT-4o via Azure (git history). `test_paper` already existed from this work. |
| 10-08 | Advisor meeting. Agreed: work on Table extraction only; use a fixed set of 10 manually checked papers as a validation set; build a scoring tool that returns a score plus a few mistake examples (not all, to avoid overfitting); give that tool to an AI framework so it can improve prompts like gradient descent; version every prompt with its score; plot a learning curve; later measure generalization on unseen papers. Open question: one git branch per run. |
| 10-10 | Repository review (`almog_work`) to prepare a plan. |
| 10-11 | Paper pool for the validation set: `test_paper` plus 9 PMC papers with a Table 1 of baseline characteristics. Issues found and fixed while checking the extracted tables: papers fetched with no Table 1; nested column headers (leaf columns became the columns, group name goes into the label); `row_group` null instead of the section name (for example Demographics, Medication); missing first-column header (for example `Clinical parameters`); blank cells in grouped rows. |
| 10-11 | All 10 gold tables manually reviewed and validated (9 files at first, the 10th, `PMC13651901`, added shortly after) in `almog_work/data/gold_tables/` using one schema: `paper_id, table_number, found, table_title, columns, cells, raw_table_text`; a blank cell has no record, a zero is a record. |
| 10-11 | Built the deterministic scorer `validation/score_table_extraction.py` (no LLM). Requirement: the pipeline's models must never see gold. Intended loop: extractor -> JSON in gold format -> scorer -> score plus a few mistakes -> prompt adjusted (possibly by a separate prompt-engineer agent). Discussed the advisor's per-run git branch idea against this repo being part of the larger `mdpt` project; no per-run branches were created; the loop writes versioned run folders under `data/table1_experiments/` instead. Committed and pushed (commit `43d007b`, gold tables, extraction updates, scorer), after asking that no API key be exposed. |
| 10-13 | Built a separate Table-1 extractor (`table1_experiment/`) with a configurable prompt; the original extractor and runner stay unchanged. Matches the gold schema. Single-run pipeline: paper text -> extract -> save -> score -> log. 63 synthetic tests passed. No real model run yet. |
| 10-15 | Status review: one extraction-and-scoring run existed; no optimizer, no dev/holdout split, no real baseline. Discussed isolation of gold files and git history from the agents (enforcement not yet built). Considered Langfuse (visualization only) and OpenEvolve (optional, would replace the planned loop); neither adopted. Experiment folder consolidated from 7 code files to 4 (39 experiment tests, 24 scorer tests). Plan agreed: split dev/holdout, scoring service with budgets, baseline run, `optimizer.py` loop, then a holdout evaluation. |
| 10-15 | Added the dev/holdout split (`config.json`, seed 42), a service budget per run, and the optimizer loop. Rule from you: the loop must run by itself, with no manual prompt editing. |
| 10-18 morning | Loops run from the terminal. Failed loops (deleted at your request, output not kept): `...082302`, `...083545` and `...091748` (optimizer guidance rejected), `...082713` (scorer token missing in the shell; fixed by reading it from `.env`), `...084634` (a paper's invalid model output aborted the baseline; fixed by retry, then scored as empty). Fixes listed in section 4. |
| 10-18 | Loops 1 to 4 and the two holdout runs (section 6). Analysis and re-scoring of loop 4 (sections 6.4 and 6.5). |
| 10-23 | This log created; every new test and analysis is to be added here. Everything up to the log was committed and pushed (`6d4a338`, 234 files, mostly run outputs). |
| 10-23 | Advisor request: compare the deterministic scorer with LLM scorers, because labels with the same meaning but different text score 0. Decisions: the LLM decides every label and value comparison on meaning (no exact-match shortcut); lenient meaning; planned backends `gpt-6-luna` (OpenAI Decisions API or an Azure deployment) and `Microsoft-Decision-1` (needs a Foundry deployment, about $0.042 per million input tokens). No Azure access at first, so the scorer was built and tested offline. |
| 10-23 | Experiment 2 (section 6.6): LLM scorer built in `almog_work/scorer_comparison/` and run with the existing `gpt-5.1` deployment on all 66 saved dev runs. `gpt-6-luna` and Decision-1 backends not built yet. |
| 10-24 | LLM scorer rewritten as cell-to-cell matching with a per-field check (section 6.7), judge prompts v2 to v5; two independent runs of the final prompt showed that the judge's answers are noisy (section 6.7). Older result folders and the review sample were deleted. |
| 10-25 | Folders reorganized: the evaluation work now lives under `almog_work/evaluation/` (see "Start here"). All three test suites pass (68, 25 and 4 tests) and the strict F1 of all 66 saved dev runs is reproduced from the moved code. |

---

## 1. Goal and design

- **Task:** extract "Table 1" of a biomedical paper into cells `(row_group, row_label, column_label, value)`.
- **Question:** can an automatic loop improve the extraction prompt without ever showing the extractor the gold tables?
- **Loop:** extractor model reads paper text -> predictions saved as JSON -> private scorer returns metrics plus a few bounded mistake examples -> optimizer model rewrites only the `guidance` text of the prompt -> repeat.
- **Models:** Azure OpenAI deployment `almog-gpt-5.1` for both extractor and optimizer (`almog_work/common/openai_client.py`).
- **Fixed vs editable prompt:** `prompts/baseline.json` holds a fixed `system` and `user` template (output-format rules) and an editable `guidance`. The baseline guidance is one sentence (101 characters): "Extract the whole table faithfully, including every row and every reported value, exactly as written."
- **Optimizer sees:** the fixed template, all earlier guidance texts, aggregate scores per paper, how many papers were invalid or had repeated cells, and the scorer's bounded mistake examples. It never sees gold tables, article text or file paths.

## 2. Data and split

10 papers with gold tables. Split fixed before any run, from file names only, `split_seed = 42` (a seed fixes the shuffle order; it is not a count). Defined in `config.json`.

| Role | Papers |
|---|---|
| Dev (6), used by the loop | `test_paper`, `PMC13651293`, `PMC13652250`, `PMC13652315`, `PMC13651901`, `PMC13652390` |
| Holdout (4), final test only | `PMC13650419`, `PMC13652246`, `PMC13649618`, `PMC13649870` |

`test_paper` is dev because it was used earlier while building the extractor. Paper texts are in `almog_work/data/table1_papers/`, gold in `almog_work/data/gold_tables/`.

## 3. Metric and scorer

- **Cell F1 (main):** micro precision, recall and F1 over exact `(row_group, row_label, column_label, value)` cells. A cell is right only if all four fields match after normalization (`evaluation/scorer/score_table_extraction.py`: non-breaking and thin spaces, dash variants, `>=`/`<=` symbols, spacing after `<`/`>`). A blank cell has no record; zero, N/A and dashes are kept as strings.
- **Also reported:** key-only metrics and value accuracy on matched keys.
- **Service:** `evaluation/scorer/scoring_service.py`, loopback HTTP `POST /score`, bearer token `TABLE_SCORER_TOKEN` (64 random characters in `almog_work/.env`, loaded by the loop and the service; unrelated to the Azure key). Budgets are per process and reset on restart. `--keys` limits a service to one split.
- **Dev scorer:** port 18765. Final loop: 20 evaluations, 66 feedback examples, 6 examples per evaluation.
- **Holdout scorer:** port 18766, 1 evaluation, 0 feedback, 0 examples, restarted once between the two holdout runs.

## 4. Pipeline code (all under `almog_work/evaluation/prompt_loop/`)

| File | Role |
|---|---|
| `extractor.py` | prompt rendering, JSON parsing, validation, `extract_table_one` |
| `run_experiment.py` | one run over a split, retries, writes `run.json`, `scores.json`; CLI `--split dev|holdout --final` |
| `optimizer.py` | the loop (`run_loop`), guidance proposal, stop rules; writes `results.csv`, `best_prompt.json`, `loop.json` |
| `scorer_client.py` | token loading, scorer calls, report validation |
| `config.json` | split, scorer URLs, loop settings (`max_iterations 10`, `min_improvement 0.005`, `patience null` = no early stop) |
| `analyze_dev_runs.py` | read-only: failure categories and paper features for a finished loop (now in `evaluation/analysis/`) |
| `rescore_normalized.py` | read-only: re-scores saved dev predictions with spacing/footnote normalization (now in `evaluation/analysis/`) |

Unchanged originals: `extraction/table_extraction_agent.py`, `pipeline/run_table_extraction.py`, `extraction_agent.py`, `export_model_csvs.py`. Tests: `python3 -m unittest discover -s almog_work/evaluation/prompt_loop -p 'test_*.py' -t .` from `/home/almogalfamon/mdpt` (68 passing at last run).

### Behaviour changes made during the work (in order)

1. Guidance length cap raised to 8000 characters, with a reason-aware retry; optimizer token cap raised to 8000 so replies are not cut off.
2. Scorer token read from `.env` when the environment variable is unset.
3. Blank-value cells are dropped before validation (a whole table was being rejected for one blank cell).
4. Invalid model output is retried up to 3 times; after that the paper is scored as an empty prediction and reported to the optimizer by key only. Real faults still abort.
5. Repeated cells (same row group, row label, column label) are no longer a table-level rejection: the first copy is kept, the rest dropped and counted (`duplicates_dropped` in `run.json`, shown to the optimizer as counts only).
6. Optimizer prompt now states the 8000-character limit as hard, asks for about 3000, and tells it to merge and delete rules instead of extending them (the previous version made the optimizer write 11-12k characters and abort a run).
7. Early stopping (`patience`) can be disabled with `null`; default config now runs all iterations.

## 5. Folder index (`almog_work/evaluation/runs/`; loops in `loops/`, holdout runs in `holdout/`)

| Folder | What |
|---|---|
| `loop_20261018T093513Z_59566af0` | loop 1 (kept for reference) |
| `loop_20261018T095907Z_5638a483` | loop 2, failed at iteration 2 |
| `loop_20261018T101412Z_62eff73c` | loop 3 |
| `loop_20261018T115610Z_3e75ae0c` | loop 4, the final 10-iteration loop; has `analysis/` |
| `holdout_baseline` | baseline prompt on the 4 holdout papers |
| `holdout_best_v02` | loop-4 `v02` on the 4 holdout papers |

Each loop folder: `prompts/vNN.json`, `runs/vNN/{prompt.json,run.json,scores.json,predictions/}`, `results.csv`, `loop.json`, `best_prompt.json`.

## 6. Results

### 6.1 Loops 1 to 3 (preliminary, shorter loops)

| Loop | Settings | Outcome | Cell F1 by version |
|---|---|---|---|
| 1 (`...093513`) | 4 iterations, patience 2 | stopped: no improvement, baseline best | baseline 0.573, v01 0.498, v02 0.304 |
| 2 (`...095907`) | 4 iterations, patience 2 | failed at iteration 2: optimizer wrote 11-12k-character guidance three times (limit 8000) | baseline 0.334, v01 0.459 |
| 3 (`...101412`) | 4 iterations, patience 2 | stopped: no improvement, baseline best | baseline 0.672, v01 0.435, v02 0.425 |

Code changed between these loops (see section 4), so the baseline numbers are not from identical conditions. Even so, the same 101-character baseline scored 0.573, 0.334, 0.672 and 0.310 across the four loops (range 0.31 to 0.67).

### 6.2 Loop 4, the final loop (baseline plus 10 iterations, no early stop, 6 examples per evaluation)

Dev cell F1 (strict scorer):

| Version | Cell F1 | Guidance chars |
|---|---|---|
| baseline | 0.310 | 101 |
| v01 | 0.649 | 3602 |
| **v02 (best)** | **0.698** | 3434 |
| v03 | 0.554 | 3478 |
| v04 | 0.430 | 3861 |
| v05 | 0.437 | 3912 |
| v06 | 0.442 | 4031 |
| v07 | 0.343 | 4114 |
| v08 | 0.439 | 4000 |
| v09 | 0.448 | 3717 |
| v10 | 0.397 | 4006 |

Stop reason `max_iterations`; best version `v02` (`best_prompt.json`). Feedback budget was fully used (0 left).

Per dev paper, baseline versus `v02`:

| Paper | baseline | v02 | later versions |
|---|---|---|---|
| `test_paper` | 0.08 | 0.68 | 0.17 to 0.59 |
| `PMC13651293` | 0.48 | 0.48 | 0.48 |
| `PMC13652250` | 0.88 | 0.92 | 0.95 to 0.99 |
| `PMC13652315` | 0.03 | 0.89 | 0.00 from v04 on (v03 0.89) |
| `PMC13651901` | 1.00 | 1.00 | 1.00 |
| `PMC13652390` | 0.27 | 0.27 | 0.25 to 0.27 |

### 6.3 Holdout test (one run per prompt, 4 unseen papers)

| Paper | baseline | v02 |
|---|---|---|
| `PMC13650419` | 0.61 | 0.91 |
| `PMC13652246` | 0.90 | 0.90 |
| `PMC13649618` | 0.16 | 0.14 |
| `PMC13649870` | 0.08 | 0.08 |
| **Overall cell F1** | **0.414** | **0.455** |

Gain +0.04, all from `PMC13650419`. The holdout scorer was spent after one evaluation per prompt, so these cannot be repeated without invalidating the test.

### 6.4 Analysis of loop-4 dev results (read-only; `analysis/` inside the loop folder)

Every gold cell is put in one category (summed over all 11 versions, percent of gold cells):

| Paper | Mean F1 (sd) | Exact | Value differs | Column label wrong | Row missing or wrong | Gold cells |
|---|---|---|---|---|---|---|
| `PMC13651901` | 1.00 (0.00) | 100 | 0 | 0 | 0 | 30 |
| `PMC13652250` | 0.95 (0.03) | 93 | 1 | 0 | 0 | 44 |
| `PMC13651293` | 0.48 (0.00) | 48 | 8 | 45 | 0 | 130 |
| `test_paper` | 0.44 (0.19) | 42 | 8 | 18 | 18 | 150 |
| `PMC13652390` | 0.27 (0.01) | 27 | 0 | 20 | 53 | 30 |
| `PMC13652315` | 0.25 (0.39) | 25 | 4 | 68 | 3 | 130 |

Findings:

- Value errors are small (at most 8% of gold cells). Most loss is label mismatch, which makes a whole cell fail even when the value is right.
- **Spacing only:** `PMC13651293` loses 45% of cells because the model copies `20–30 years(n = 20)` (no space before the parenthesis, as in the source) while the gold has `20-30 years (n = 20)`. Identical in every version.
- **Text added or cut:** `PMC13652390`. Gold `Internet hospital, n (%)`, predicted `Internet hospital`; gold `Total hospitals (N=158)`, predicted `Total hospitals`; footnote letters appended (`...(IQR)c`).
- **Different structure:** `PMC13652315` has a two-level header. The model alternates between `SCHEDULE: Everolimus (n = 38)` (matches) and `SCHEDULE (n = 83) a: Everolimus (n = 38)` (does not). This is why its score swings between 0.89 and 0.00 and depends on guidance wording.
- `test_paper` mixes column mismatches, missing rows, ungenerated cells and wrong row groups, and is the least stable paper.
- Paper features versus mean F1 (Spearman, 6 papers, descriptive only): table text length -0.66, share of rows with a row group -0.66, share of nested column headers -0.65, number of columns -0.53, share of columns with `n =` -0.50. Larger, grouped, nested tables score lower. Not statistically meaningful with n = 6.

### 6.5 Re-scoring with normalized label matching (read-only, dev only)

Spacing rule: labels compared case-insensitively with all whitespace removed (values unchanged). Footnote rule: spacing plus trailing footnote markers removed from labels. The script reproduces the official strict F1 exactly (max difference 0.0000).

| Version | Strict | Spacing | Spacing + footnote |
|---|---|---|---|
| baseline | 0.310 | 0.427 | 0.435 |
| v01 | 0.649 | 0.763 | 0.771 |
| v02 | 0.698 | 0.813 | 0.821 |
| v03 | 0.554 | 0.669 | 0.676 |
| v10 | 0.397 | 0.510 | 0.518 |

Per paper (mean over versions, strict / spacing / spacing + footnote): `PMC13651293` 0.48 / 0.92 / 0.92; `PMC13652390` 0.27 / 0.27 / 0.40; `PMC13652315`, `test_paper`, `PMC13652250`, `PMC13651901` unchanged.

- Spacing alone lifts every version by about 0.11; footnote markers add under 0.01.
- Version ranking and the gain over baseline are the same under all three rules (+0.388 strict, +0.386 spacing). The formatting problem is a constant offset, not the reason the loop plateaued.
- The scorer service and saved results were not changed. Holdout was not re-scored.

### 6.6 Experiment 2: LLM scorer (gpt-5.1 judge), dev only

**Version 1 (staged matching, described below).** On 2026-10-24 its code in `scorer_comparison/` was replaced by version 2 (section 6.7) and was never committed, so its result folders were deleted on 2026-10-24 and only the tables in this log remain; the file table below describes the deleted code. The result folders of the cell-to-cell prompt versions v2 and v3 and of the offline exact check were deleted at the same time (section 6.7 keeps their tables); only the two prompt v5 runs remain in `results/`.

**Question (advisor):** labels with the same meaning but different text (for example `20-30 years (n = 20)` versus `20–30 years(n = 20)`) get 0 from the strict scorer. How do scores change if a model decides whether labels and values mean the same?

**Design.** `almog_work/scorer_comparison/`:

| File | Role |
|---|---|
| `llm_scorer.py` | per paper: the judge maps every gold column and every gold row to the predicted one that means the same (or none), one-to-one; matched predicted labels are renamed to the gold label; for cells whose row and column matched, the judge compares gold and predicted values; then `validation/score_table_extraction.compare_cells` counts exactly as the strict scorer. Judges: `ExactJudge` (offline), `ChatJudge` (any chat model). |
| `run_comparison.py` | re-scores the saved predictions of a loop (no extraction is run) and writes `results/<time>_<judge>_<model>/` with `per_paper.csv`, `per_version.csv`, `mappings.jsonl` (what the judge matched and rejected), `config.json` |
| `test_llm_scorer.py` | tests with scripted fake models (10 tests) |
| `build_review_sample.py` | writes `review_sample.csv` (28 judge decisions to check by hand) into a results folder |
| `cache/` | judgment cache keyed by model, prompt version and request; git-ignored; a rerun makes no calls |

Rules given to the judge (prompt version `v1`): labels mean the same despite spacing, punctuation, case, symbols, abbreviations, word order, footnote markers, or added or dropped annotations such as `(n = ...)`, units, `n (%)`; nested headers `Group: Leaf` match the leaf under that group. Values are the same when the numbers and meaning agree, whatever the formatting; a different, missing or wrong number is different. An unmatched predicted label is renamed with a marker so it can never collide with a gold label.

Change to existing code: `validation/score_table_extraction.py` got `compare_cells(paper, gold_cells, pred_cells)`, split out of `compare_paper`; behaviour unchanged (25 scorer tests pass).

**Checks.** (1) `--judge exact` reproduces the official strict F1 of all 66 saved dev runs (maximum difference 0.0000). (2) A smoke test on `v02` for three papers (folder deleted on 2026-10-24; its results are included in the full runs). (3) Full run: `20261023T161630Z_chat_almog-gpt-5.1`. Judge model: deployment `almog-gpt-5.1` (the `gpt-5.1` deployment that is also the extractor and optimizer model); `SCORER_OPENAI_DEPLOYMENT` in `.env` would override it.

**Results: dev cell F1, strict versus LLM scorer (loop 4, same predictions)**

| Version | Strict | LLM (gpt-5.1) |
|---|---|---|
| baseline | 0.310 | 0.650 |
| v01 | 0.649 | 0.905 |
| v02 | 0.698 | 0.906 |
| v03 | 0.554 | 0.925 |
| v04 | 0.430 | 0.727 |
| v05 | 0.437 | 0.711 |
| v06 | 0.442 | 0.671 |
| v07 | 0.343 | **0.941** |
| v08 | 0.439 | 0.686 |
| v09 | 0.448 | 0.923 |
| v10 | 0.397 | 0.857 |

Per paper, mean over the 11 versions (strict / LLM): `test_paper` 0.44 / 0.69; `PMC13651293` 0.48 / 1.00; `PMC13652250` 0.95 / 0.95; `PMC13652315` 0.25 / 0.62; `PMC13651901` 1.00 / 1.00; `PMC13652390` 0.27 / 0.99.

Findings (preliminary, judge not validated by a person):

- `PMC13651293` and `PMC13652390` go to about 1.00 in every version: their strict losses were spacing and added or cut label text (`Total hospitals (N=158)` accepted for `Total hospitals`, `Internet hospital, n (%)` for `Internet hospital`, as the lenient policy intends).
- `PMC13652315` is 0.98 for v01, v02, v03, v07, v09, v10 under the LLM scorer (strict gave 0.00 for v07, v09, v10) but stays at 0.05 to 0.26 for v04, v05, v06, v08. Why those four differ was not investigated.
- The picture of the loop changes: every version scores above the baseline (lowest v06 0.671 against 0.650), the later versions are not worse than v02, and v07 is best (0.941) instead of v02 (0.906). The baseline-to-best gain is +0.26 (v02) or +0.29 (v07), against +0.39 under the strict scorer, which was inflated by the low strict baseline.
- Judge mistakes seen: 16 of the 511 rejected value pairs differ only in spacing or dash type (`9.3 ± 1.4` versus `9.3 ±1.4`, `38,780 (10.67)` versus `38,780(10.67)`), against the value rule; 5 identical-text pairs were rejected, all in `v05` on `test_paper`.
- Group/label swaps accepted: in the final results 25 accepted row matches (all `test_paper`) are rows where the model put the group text in the label and the label text in the group (gold `Ethnicitya, n (%) | Jewish`, predicted `Jewish | Ethnicitya, n (%)`). The judge calls these the same row; the strict scorer counts them as errors. Whether the metric should accept this is a policy decision for you and your advisor. A further 161 reworded row matches are not swaps.
- Reproducibility: the first full run and a cached rerun differed slightly for v01 (0.903 versus 0.905), because two workers asked the same question at once and the cache kept the later answer. The cache now keeps the first answer, and the table above is the cached rerun (`20261023T162312Z_chat_almog-gpt-5.1`, 0 judge calls), which is stable from now on. The model itself does not always repeat its answers.
- Hand-review sample: `review_sample.csv` was created (28 decisions) and then deleted on 2026-10-24 at your request; `build_review_sample.py` can regenerate it (seed 42). The spacing-only pool has just 2 distinct pairs.
- Cost: 54 judge calls in the full run (13 in the smoke test); 4269 cached answers reused.

Caveats: the judge is the same model that did the extraction, so it may favour its own labeling style; no hand-labeled check of the judgments yet; one run (the cache makes reruns identical). `gpt-6-luna` and `Microsoft-Decision-1` backends are not built or run. Holdout not scored with the LLM scorer.

### 6.7 Experiment 2, version 2: cell-to-cell LLM scorer (gpt-5.1), dev only

**Why rewritten (your request).** The scorer must be the regular scorer with a model deciding sameness, so version 1 (columns, then rows, then values) was replaced. Now one call per paper gives the model all gold cells and all predicted cells (four fields each); it returns, for each gold cell, the predicted cell that is the same cell, or none. Matched predicted cells take the gold cell's fields, then `validation/score_table_extraction.compare_cells` counts unchanged. A predicted cell the model did not match still counts if its text is identical to a gold cell (the model can only add leniency).

Files: `llm_scorer.py` (about 100 lines), `run_comparison.py` (writes `per_paper.csv` and `per_version.csv`, prints strict and LLM F1 and the token totals), `test_llm_scorer.py` (3 tests, pass). Deleted: the staged logic, the offline exact judge, the review-sample script, the extra details files. Cache: `cache/cells_almog-gpt-5.1.json`.

**Prompt v2 result (folder `20261024T092658Z_cells_almog-gpt-5.1`):** all 11 versions score 0.944 to 0.970 (baseline 0.951; strict 0.310 to 0.698). Tokens for the whole run: input 391,412, output 39,688 (about 6,000 input tokens per paper and version).

**Prompt v2 problem, so these numbers are not trustworthy.** For `PMC13652315` in the baseline all 130 gold cells were matched, although the predicted columns are wrong (gold `SCHEDULE: Everolimus (n = 38)` matched to predicted `SCHEDULE: SCHEDULE (n = 83) a`; gold `SCHEDULE: Cyclosporine (n = 45)` matched to `NOCTET: Everolimus (n = 38)`), and two matched pairs have different numbers (`53 ± 12` with `55 ± 10`). The model matched cells mostly by row and position and ignored the column and value rules in the prompt. Version 1 gave this paper 0.05 for the baseline; version 2 gives 1.00. No fix has been made yet.

**Prompt v3 (your request: stricter wording and a per-field check).** The prompt now says a different column, row, group or number is a different cell, and the model must return true or false for each of the four fields of every pair; a pair counts only when all four are true. A candidate cell claimed by two gold cells keeps the first and the later gold cell counts as unmatched (the model did this twice and the first strict check aborted the run). Tests: 4, pass. Result folder `20261024T093807Z_cells_almog-gpt-5.1`.

| Version | Strict | LLM v3 |
|---|---|---|
| baseline | 0.310 | 0.500 |
| v01 | 0.649 | 0.826 |
| v02 | 0.698 | 0.866 |
| v03 | 0.554 | **0.895** |
| v04 | 0.430 | 0.629 |
| v05 | 0.437 | 0.602 |
| v06 | 0.442 | 0.745 |
| v07 | 0.343 | 0.748 |
| v08 | 0.439 | 0.747 |
| v09 | 0.448 | 0.847 |
| v10 | 0.397 | 0.826 |

Per paper the pattern matches the earlier analysis: `PMC13651293` 1.00 in every version; `PMC13652315` 0.03 for the baseline (wrong columns, as the strict scorer found), 1.00 for v01, v02, v03, v07, v09, v10 and 0.00 to 0.49 for v04, v05, v06, v08; `PMC13651901` 1.00. The baseline-to-best gain is +0.39 (0.500 to 0.895), the same as under the strict scorer.

Remaining problem: v3 is now too strict on the case the lenient policy was meant to accept. For `PMC13652390` (v02) only 12 of 30 gold cells match, because the model treats `Total hospitals (N=158)` versus `Total hospitals` and `Internet hospital, n (%)` versus `Internet hospital` as different, although the prompt says such annotations may differ (staged version 1 accepted them: 0.99 for this paper, v3: 0.43). Token totals of the run are not meaningful because most answers were cached from the aborted runs.

**Prompt v5 (adds three invented examples of the lenient rule: `Group A (n = 20)` = `Group A`, `Age, n (%)` = `Age`, `9.3 ±1.4` = `9.3 ± 1.4`), two independent runs from an empty cache.** Folders `20261024T094418Z_...` (run 1) and `20261024T095300Z_...` (run 2). A third run with the v3 wording, made by mistake because a prompt edit failed to apply, was deleted.

| Version | Strict | v5 run 1 | v5 run 2 |
|---|---|---|---|
| baseline | 0.310 | 0.743 | 0.528 |
| v01 | 0.649 | 0.838 | 0.856 |
| v02 | 0.698 | 0.880 | 0.902 |
| v03 | 0.554 | 0.905 | 0.925 |
| v04 | 0.430 | 0.589 | 0.631 |
| v05 | 0.437 | 0.616 | 0.657 |
| v06 | 0.442 | 0.708 | 0.648 |
| v07 | 0.343 | 0.923 | **0.943** |
| v08 | 0.439 | 0.623 | 0.692 |
| v09 | 0.448 | 0.870 | 0.915 |
| v10 | 0.397 | 0.830 | 0.832 |

**Noise between the two identical runs.** Mean difference per paper and version 0.077; maximum 0.45 (`PMC13652315`, baseline); 14 of 66 paper-versions differ by more than 0.1. `PMC13651293`, `PMC13651901` and `PMC13652250` are identical in both runs (1.00, 1.00, 0.95). Paper means over the 11 versions (run 1 / run 2): `PMC13652315` 0.61 / 0.59, `PMC13652390` 0.67 / 0.97, `test_paper` 0.64 / 0.60. The overall baseline swings from 0.743 to 0.528. The top four versions are the same set in both runs (v07, v03, v02, v09; v07 best both times) and v04, v05 and v08 are low both times, but the exact order and any difference under about 0.1 per paper (0.2 overall) is not reliable from one run. Earlier v3-wording results (above) came from a single run.

## 7. Conclusions so far

1. Dev gain (0.31 to 0.70) is inflated: best of 10 versions chosen on the same 6 papers, plus an unusually low baseline run.
2. On unseen papers the best prompt gains only +0.04 (0.414 to 0.455), from one paper, one run each. This is within the observed noise.
3. The extractor model is noisy: the same prompt scored 0.31 to 0.67 across loops. One validation failure or one flipped header format can move a paper's score a lot.
4. The weak papers fail mostly on label conventions (spacing, added or cut text, header combination), not extraction. The loop saw few such examples because the dev set is small, so guidance fixed dev-specific cases and did not generalize.
5. The loop never recovered `PMC13652315` after v03; the header-combination rule is unstable.
6. (Experiment 2, preliminary) Under an LLM scorer that judges meaning, the dev scores rise a lot (versions now score 0.65 to 0.94), every version beats the baseline, and the late versions look much better than under the strict scorer. Most of the strict scorer's penalty was label formatting and header combination. This needs a check of the judge itself before it replaces the strict metric.

## 8. Open items and ideas (not started)

- Add more and more varied dev papers; keep the holdout unchanged. Most direct protection against overfitting.
- Score each prompt on 2 to 3 extraction passes and average; require the best version to beat baseline by a margin.
- Put the gold's label conventions in the fixed prompt template (needs your advisor to state them, not read from holdout gold).
- Decide whether the scorer should normalize spacing (and footnote markers). A normalization-only change is low risk; fuzzy or partial matching is higher risk. Keep strict and normalized scores side by side. Ask which matters downstream.
- Ask about re-scoring the holdout runs with the normalized rules (would use holdout gold for a metric check only).
- Experiment 2 follow-ups: check a sample of the judge's decisions by hand (especially rejected values that differ only in spacing, and lenient label matches); build the `gpt-6-luna` and `Microsoft-Decision-1` backends and compare them with the gpt-5.1 judge; use a judge that is not the extractor model; investigate why `PMC13652315` stays low in v04, v05, v06, v08.

## 9. Integrity notes

- Gold tables were never given to the extractor or the optimizer. The optimizer received only scores and the scorer's bounded examples.
- Holdout papers were never used by the loop. The two saved holdout runs were scored once each.
- After the holdout runs, the assistant inspected the predictions and source texts of `PMC13649618` and `PMC13649870` (not their gold tables) to look for causes of the low scores. The holdout gold was not read for any analysis. No prompts or code were changed as a result.
- Scorer token and Azure key live only in `almog_work/.env`; neither is printed or logged.
- Nothing has been committed or pushed after commit `6d4a338` (the experiment, scorer and run outputs up to the Experiment 2 design). The LLM scorer, the 2026-10-25 folder move and the log updates are uncommitted.
- The LLM scorer sends gold labels and values (dev papers only) to the Azure OpenAI deployment; it runs on the scorer side and is not part of the extractor or optimizer loop.

## 10. How to reproduce

From `/home/almogalfamon/mdpt`:

```
# dev scorer (fresh budget)
cd almog_work/evaluation/scorer && nohup env -u TABLE_SCORER_TOKEN python3 scoring_service.py --gold-dir ../../data/gold_tables --port 18765 --max-evaluations 20 --feedback-budget 66 --max-examples 6 --keys test_paper,PMC13651293,PMC13652250,PMC13652315,PMC13651901,PMC13652390 > /tmp/scorer18765.log 2>&1 &

# loop (new baseline, config.json settings)
PYTHONPATH=. almog_work/.venv/bin/python -m almog_work.evaluation.prompt_loop.optimizer --timeout 120

# read-only analyses on a finished loop
PYTHONPATH=. almog_work/.venv/bin/python almog_work/evaluation/analysis/analyze_dev_runs.py <loop_dir>
PYTHONPATH=. almog_work/.venv/bin/python almog_work/evaluation/analysis/rescore_normalized.py <loop_dir>

# LLM scorer: offline check against the official strict scores, then the live judge
PYTHONPATH=. almog_work/.venv/bin/python almog_work/evaluation/llm_scorer/run_comparison.py --workers 6 [--versions v02] [--papers PMC13651293]
python3 -m unittest discover -s almog_work/evaluation/llm_scorer -p 'test_*.py' -t .
python3 -m unittest discover -s almog_work/evaluation/scorer -p 'test_*.py'   # run from the scorer folder's own top level
```

Holdout (once per prompt, restart the holdout scorer between prompts): scorer on port 18766 with `--max-evaluations 1 --feedback-budget 0 --max-examples 0 --keys PMC13650419,PMC13652246,PMC13649618,PMC13649870`, then `run_experiment --split holdout --final --run-dir <new dir> [--prompt-config <best_prompt.json>]`.
