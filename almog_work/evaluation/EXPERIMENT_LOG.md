# Table 1 prompt-optimization experiment: log

Single place for the whole history of this work: how it started, what was built, what was run, what came out, and what it means. Add new events to section 0 (newest at the bottom), new results to section 6, and update sections 7 and 8; do not rewrite earlier results.

Last updated: 2026-10-29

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
| `evaluation/analysis/` | three read-only analysis scripts: two for finished loops, `compare_judges.py` for the judge comparison | this sub-step |
| `evaluation/runs/loops/`, `runs/holdout/`, `runs/llm_scorer/`, `runs/granite/`, `runs/judge_comparison/` | outputs of the loops, the holdout runs, the LLM scorer re-scoring, the Granite runs and the judge comparison summaries | this sub-step |
| `data_acquisition/pmc_table_xml.py`, `data/pmc_xml/`, `data/xml_tables/` | Table 1 read straight from PMC XML (section 6.12): the reader, cached article XML, the drafts | this sub-step |
| `evaluation/runs/xml_vs_gold/` | drafts compared with the gold, one folder per converter version | this sub-step |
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
| 10-25 | Third independent run of the LLM scorer with the final judge prompt, and averages over the three runs (section 6.8). |
| 10-29 | Experiment 5 (section 6.11): two more judges for the LLM scorer, `gpt-6-luna` and `Microsoft-Decision-1`; the Experiment 4 loop rerun with each, and re-scoring of loop 4's saved predictions (3 runs with `gpt-6-luna`, 1 with Decision-1 because of its rate limit). |
| 10-29 | Advisor target: extractor precision at least 0.9, on more than 10 papers. Experiment 6 (section 6.12): Table 1 read straight from the PMC XML without an LLM, compared with the validated gold (0.95 by meaning on 9 papers), as the source of drafts for a larger gold set. |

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
| `loop_llm-scorer_5iter` | Experiment 4 loop, LLM scorer, judge `gpt-5.1` (section 6.10) |
| `loop_llm-scorer_5iter_luna-6` | Experiment 5 part A, same loop, judge `gpt-6-luna` (section 6.11) |
| `loop_llm-scorer_5iter_decision-1` | Experiment 5 part A, same loop, judge `Microsoft-Decision-1` (section 6.11) |
| `granite/` | Experiment 3, Granite extractor runs (section 6.9) |
| `llm_scorer/` | LLM scorer re-scoring runs: `<time>_cells_almog-gpt-5.1` (section 6.8, loop 4), `<time>_cells_<deployment>__<loop>_fresh` (section 6.11 part B; each has `config.json`) |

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

### 6.8 Experiment 2: average of three independent runs (judge prompt v5, gpt-5.1, dev only)

Runs: `20261024T094418Z_...`, `20261024T095300Z_...`, `20261025T111427Z_...` in `evaluation/runs/llm_scorer/`. The third run started from an empty cache. Averages are the plain mean of each run's `per_version.csv` and `per_paper.csv`; no script was added.

| Version | Strict | Run 1 | Run 2 | Run 3 | Mean | SD |
|---|---|---|---|---|---|---|
| baseline | 0.310 | 0.743 | 0.528 | 0.755 | 0.675 | 0.128 |
| v01 | 0.649 | 0.838 | 0.856 | 0.828 | 0.841 | 0.014 |
| v02 | 0.698 | 0.880 | 0.902 | 0.876 | 0.886 | 0.014 |
| v03 | 0.554 | 0.905 | 0.925 | 0.899 | 0.910 | 0.013 |
| v04 | 0.430 | 0.589 | 0.631 | 0.621 | 0.614 | 0.022 |
| v05 | 0.437 | 0.616 | 0.657 | 0.602 | 0.625 | 0.028 |
| v06 | 0.442 | 0.708 | 0.648 | 0.654 | 0.670 | 0.033 |
| v07 | 0.343 | 0.923 | 0.943 | 0.905 | **0.924** | 0.019 |
| v08 | 0.439 | 0.623 | 0.692 | 0.615 | 0.643 | 0.042 |
| v09 | 0.448 | 0.870 | 0.915 | 0.880 | 0.888 | 0.024 |
| v10 | 0.397 | 0.830 | 0.832 | 0.822 | 0.828 | 0.005 |

Ranking by mean: v07, v03, v09, v02, v01, v10, baseline, v06, v08, v05, v04.

Findings:

- The version averages are stable: SD 0.005 to 0.042 for the ten loop versions. Only the baseline varies a lot (0.528 to 0.755, SD 0.128); run 2 was the low outlier.
- The noise sits in three papers. Mean SD of a paper's score across the three runs: `PMC13652390` 0.229 (paper mean 0.67, 0.97, 0.53 per run), `PMC13652315` 0.055, `test_paper` 0.049. `PMC13651293`, `PMC13651901` and `PMC13652250` are identical in all runs (1.00, 1.00, 0.95). Mean SD over all 66 paper-versions: 0.055.
- Baseline to best on the averages: 0.675 to 0.924 (v07), +0.25; to v03 +0.24; to v02 +0.21. Strict scorer: +0.39 (v02).
- Versions v04, v05, v06 and v08 do not beat the baseline on the averages (0.614 to 0.670 against 0.675). Under the strict scorer all of them scored above the baseline.
- Still open: the judge's decisions are not checked by a person, the judge is the same model as the extractor, and the holdout is not scored with the LLM scorer.

### 6.9 Experiment 3: Granite as the Table-1 extractor (baseline prompt only; 8B and 30B run)

**Question:** which local Granite model can replace the Azure `gpt-5.1` as the Table-1 extractor, with the same baseline prompt on the 6 dev papers, scored by the strict scorer (reference: `gpt-5.1` baseline, 0.31 to 0.67 across runs).

**Candidate models** (sizes from the Hugging Face file listing; no Granite model is built for text-table-to-cells, so the choice is the largest general text model that fits):

| Model | Format | Size | Cached locally | Fits in free GPU memory (6.8 GB and 9.3 GB free on 2 shared GPUs) | Status |
|---|---|---|---|---|---|
| `ibm-granite/granite-4.2-30b-nvfp4` | 4-bit | 17.7 GB | no | no | not tried |
| `ibm-granite/granite-4.2-8b` | bf16 | 17.6 GB | no | no | not tried |
| `ibm-granite/granite-4.2-8b-fp8` | fp8 | 9.6 GB | no | no | not tried |
| `ibm-granite/granite-4.2-8b-nvfp4` | 4-bit | 6.1 GB | yes (downloaded 2026-10-25) | expected yes | **failed: out of memory at load** |
| `ibm-granite/granite-4.2-3b` | bf16 | 7.3 GB | no | barely | not tried |
| `ibm-granite/granite-4.1-8b` | bf16 | 17 GB | yes | no | not tried |
| `ibm-granite/granite-4.1-3b` | bf16 | 6.4 GB | yes | barely | not tried |

**Changes made:** `compressed-tensors` 0.19.0 installed in the venv; `common/local_granite_client.py` restored from commit `1fb7a2d^` and now calls the chat template with `enable_thinking=False` (the 4.2 models think by default); `prompt_loop/run_experiment.py` has a new option `--model azure|granite` (default azure); the local model is chosen with `MDPT_LOCAL_MODEL` and the GPU with `MDPT_DEVICE`, for example `cuda:1`.

**What happened:** loading `granite-4.2-8b-nvfp4` on GPU 1 ran out of memory (about 9 GB used by this process, GPU full). With `transformers` and `compressed-tensors` the 4-bit weights are decompressed to bf16 while loading, so the 4-bit file does not save GPU memory here; the quantized checkpoints would need a serving library that runs 4-bit weights directly (for example vLLM, not installed). The two GPUs are mostly used by other jobs. No model output was produced.

**Update, 2026-10-25 (GPUs freed):** two runs with `--model granite`, baseline prompt, 6 dev papers, strict scorer. Folders `evaluation/runs/granite/granite-4.2-8b__baseline__dev` and `evaluation/runs/granite/granite-4.2-30b__baseline__dev`. Reference: `gpt-5.1` with the same prompt scored 0.31 to 0.67 across runs (strict).

| Model | Cell F1 | Precision | Recall | `test_paper` | `PMC13651293` | `PMC13652250` | `PMC13652315` | `PMC13651901` | `PMC13652390` | Invalid papers |
|---|---|---|---|---|---|---|---|---|---|---|
| `granite-4.2-8b` (bf16) | 0.063 | 0.098 | 0.047 | 0.00 | 0.20 | 0.00 | 0.00 | 0.00 | 0.00 | `PMC13652250` (3 attempts) |
| `granite-4.2-30b` (bf16) | 0.116 | 0.139 | 0.099 | 0.00 | 0.00 | 0.95 | 0.00 | 0.33 | 0.00 | `test_paper` (3 attempts) |

The 8B run took about 20 minutes (8 of them downloading the model) and the 30B run about 49 minutes. On `PMC13651901` and `PMC13652390` the 8B put the table's row labels in as column labels and the study groups in as row labels, so almost no cell matched although many values were right; why the 30B scores 0 on `PMC13651293` (144 cells extracted) and `PMC13652315` (130 cells) was not examined. Only the baseline prompt was tried, with no tuning for Granite. Both models are far below `gpt-5.1`.

### 6.10 Experiment 4: does the prompt-improvement loop help? (baseline prompt versus a loop scored by the LLM scorer)

**Question:** starting from the baseline prompt (the one-sentence guidance), does running the loop with the LLM scorer improve extraction on papers the loop never saw, by enough to justify the loop?

**Design (fixed before running):**

1. Loop on the 6 dev papers, starting from the baseline, extractor and optimizer `gpt-5.1`, scored by the LLM scorer (judge `gpt-5.1`, judge prompt v5), at most 5 iterations, no early stop. The optimizer sees only the 6 bounded mistake examples per evaluation, as before; the score and examples come from the LLM scorer in the loop process instead of the scoring service.
2. Freeze the best prompt of that loop.
3. Extract the 4 holdout papers 3 times with the baseline prompt and 3 times with the frozen prompt.
4. Score every extraction with the strict scorer and with the LLM scorer.
5. Compare per paper (mean of 3 runs) and overall, with the spread.

**Decision rule:** the loop helps if the frozen prompt beats the baseline by at least 0.05 F1 under the LLM scorer, improves at least 3 of the 4 holdout papers, and the strict score does not drop. Otherwise the loop is overkill for this task.

**Known limits:** only 4 holdout papers (two scored near 0 with both prompts earlier), so the result is suggestive; the holdout was scored once before (baseline and `v02`, strict) and nothing was changed because of it; the LLM judge is the same model as the extractor and can be exploited by the optimizer, which is why the strict score is also reported; the judge's answers vary between runs (section 6.8), so the dev scores inside the loop are noisy.

**Loop result (step 1, folder `evaluation/runs/loops/loop_llm-scorer_5iter`):** baseline plus 5 iterations, extractor and optimizer `gpt-5.1`, LLM scorer from `evaluation/llm_scorer/` run in the loop process (new option `--scorer llm`; also `--max-iterations`). Dev cell F1 by the LLM scorer:

| Version | Overall | `test_paper` | `PMC13651293` | `PMC13652250` | `PMC13652315` | `PMC13651901` | `PMC13652390` |
|---|---|---|---|---|---|---|---|
| baseline | **0.896** | 0.76 | 1.00 | 0.95 | 1.00 | 1.00 | 0.50 |
| v01 | 0.614 | 0.66 | 1.00 | 0.95 | 0.00 | 1.00 | 0.50 |
| v02 | 0.876 | 0.69 | 1.00 | 0.95 | 1.00 | 1.00 | 0.50 |
| v03 | 0.561 | 0.46 | 1.00 | 0.99 | 0.00 | 1.00 | 0.50 |
| v04 | 0.888 | 0.71 | 1.00 | 0.99 | 1.00 | 1.00 | 0.50 |
| v05 | 0.598 | 0.61 | 1.00 | 0.95 | 0.00 | 1.00 | 0.50 |

Stop reason `max_iterations`; best version: the baseline (no version beat 0.896). Per the decision rule above, the loop found no improvement over the baseline on the dev papers. What separates the versions: `PMC13652315` is 1.00 for baseline, v02 and v04 and 0.00 for v01, v03 and v05 (the two-level header, the same all-or-nothing behaviour seen in earlier loops), and `test_paper` varies from 0.46 to 0.76. The baseline's 0.896 here is a different extraction from the baseline scored 0.53 to 0.76 by the same scorer earlier (section 6.8), so one extraction run per version is noisy and the baseline may have had a good draw. Steps 2 to 5 (frozen prompt on the holdout, 3 runs each) are not run yet because the frozen prompt would be the baseline itself.

### 6.11 Experiment 5: other judge models for the LLM scorer (gpt-6-luna, Microsoft-Decision-1)

**Question:** do other judge models make the LLM scorer better than the `gpt-5.1` judge, and does the prompt loop of Experiment 4 (section 6.10) give a different result when scored by them?

**Judges** (all on the same Azure resource as `gpt-5.1`, same key; endpoints and deployments in `almog_work/.env`):

| Judge name (`--judge`) | Deployment | API | How it scores |
|---|---|---|---|
| `gpt-5.1` (reference) | `almog-gpt-5.1` | Azure chat | one call per paper: matches every gold cell to a predicted cell, four true/false fields per pair (judge prompt v5) |
| `luna-6` | `gpt-6-luna` | OpenAI v1 chat (`SCORER_LUNA6_*`) | same as `gpt-5.1`: same prompt v5, same parsing |
| `decision-1` | `Almog-Decision-1` | TypeSafe `system_one` (`SCORER_DECISION1_*`, package `typesafe-sdk` 0.7.5 in the venv) | yes/no probabilities, cannot search; see below (pair prompt `p1`) |

**Decision-1 design (chosen by you, 2026-10-29).** Decision-1 answers named yes/no questions about a given input with a probability and never writes text, so it cannot return the cell matching that the chat judges return. Instead each gold cell is paired only with the predicted cells whose value has exactly the same numbers (thousands separators removed, signs ignored; values without numbers compared as text), which the value rule of prompt v5 requires anyway. For every such pair Decision-1 gets both cells and four questions (same row group, same row label, same column label, same numbers) with the same leniency rules and examples as prompt v5. A pair counts when all four probabilities are above 0.5; pairs are assigned one-to-one, highest joint probability first; then `compare_cells` counts as usual. About 170 pairs (calls) per paper and version. Code: `match_cells_by_pairs` in `llm_scorer.py`.

**Code changes** (`evaluation/` only): `llm_scorer.py` has `JUDGES`, `PAIR_JUDGES`, `matcher_for`, the pair matcher, and a `judge` argument for `azure_chat` and `llm_score_fn_for`; `optimizer.py` and `run_experiment.py` have `--judge` (needs `--scorer llm`), and the loop writes `"scorer"` into `loop.json`; `run_comparison.py` has `--judge` and `--fresh` (empty cache, judgments kept in the run folder as `judgments.json`, so repeated runs are independent), names its folder `<time>_cells_<deployment>__<loop folder>[_fresh]` and writes `config.json` (judge, prompt version, loop, versions, papers, cache, usage). Defaults are unchanged, so earlier commands give the same results. Tests: 7 (LLM scorer), 68 (loop), 25 (strict scorer), all pass.

**Two parts:**

- **Part A, loops (your request):** exactly the Experiment 4 loop (baseline plus 5 iterations, no early stop, extractor and optimizer `gpt-5.1`, 6 mistake examples per evaluation), only the judge changed. Folders `runs/loops/loop_llm-scorer_5iter_luna-6/` and `runs/loops/loop_llm-scorer_5iter_decision-1/`; reference `runs/loops/loop_llm-scorer_5iter/` (`gpt-5.1`, section 6.10). The extraction is rerun in every loop, so differences between the loops mix judge and extraction noise.
- **Part B, same predictions (controlled):** each new judge re-scores the saved predictions of loop 4 (11 versions x 6 dev papers, no extraction), 3 independent runs each (`--fresh`), to compare with the three `gpt-5.1` runs of section 6.8 on identical input. Folders `runs/llm_scorer/<time>_cells_gpt-6-luna__loop_20261018T115610Z_3e75ae0c_fresh/` and `..._cells_Almog-Decision-1__..._fresh/`.

**Checks before the runs** (throwaway scripts, nothing saved): `luna-6` on the loop-4 baseline gave `PMC13652390` 1.00 (strict 0.27, lenient label matches accepted) and `PMC13651901` 1.00. `decision-1` gave `PMC13652390` 1.00 and `PMC13652315` 0.06 (strict 0.03; the wrong columns stay rejected).

**Decision-1 rate limit (2026-10-29).** The first Decision-1 runs (up to 48 calls at once) got `429 ... exceeded request rate limit` after about 830 calls in 2.3 minutes (about 360 a minute), and the SDK's own retries gave up; a second try with at most 4 calls at once also failed, because the server's suggested waits were too short. Now every process spaces its Decision-1 calls to at most 200 a minute (`PAIR_MAX_PER_MINUTE`), runs at most 4 at once, and on 429 waits at least 2, 4, 8 ... 60 seconds (12 tries); the Decision-1 loop and its three re-scoring runs run one after another so they do not share the limit. The failed attempts (one stopped loop, four re-scoring folders without results) were deleted. Each re-scoring run records `calls` and `rate_limited` in its `config.json`.

**Analysis script:** `evaluation/analysis/compare_judges.py` (read-only, no model calls) groups the complete re-scoring runs of one loop by judge and writes `runs/judge_comparison/<loop>/{runs.csv, per_version.csv, per_paper.csv}` (means and sample SDs over each judge's runs). It reproduces the section 6.8 numbers of `gpt-5.1` exactly.

#### Part A results: the Experiment 4 loop with each judge (one extraction per version, each loop its own extraction)

| Version | judge `gpt-5.1` (6.10) | judge `luna-6` | judge `decision-1` |
|---|---|---|---|
| baseline | **0.896** | 0.885 | 0.822 |
| v01 | 0.614 | **0.886** | 0.595 |
| v02 | 0.876 | 0.624 | **0.859** |
| v03 | 0.561 | 0.885 | 0.668 |
| v04 | 0.888 | 0.850 | 0.638 |
| v05 | 0.598 | 0.653 | 0.857 |
| best | baseline | v01 (+0.0005 over baseline) | v02 (+0.037 over baseline) |

`luna-6` loop per paper (`test_paper`, `PMC13651293`, `PMC13652250`, `PMC13652315`, `PMC13651901`, `PMC13652390`): baseline 0.64, 1.00, 0.82, 1.00, 1.00, 1.00; v01 0.62, 1.00, 0.95, 1.00, 1.00, 1.00; v02 0.59, 1.00, 0.95, 0.00, 1.00, 1.00; v03 0.61, 1.00, 0.95, 1.00, 1.00, 1.00; v04 0.50, 1.00, 0.95, 1.00, 1.00, 0.98; v05 0.69, 1.00, 0.95, 0.00, 1.00, 1.00. Repeated cells dropped in `test_paper`: 5 (baseline), 13 (v03), 5 (v04), 14 (v05); no invalid papers. Started 13:24, finished 13:43 UTC; console output saved as `console.log` in the loop folder.

`decision-1` loop per paper (same order): baseline 0.45, 1.00, 0.81, 0.96, 1.00, 1.00; v01 0.65, 1.00, 0.95, 0.02, 1.00, 0.17; v02 0.52, 1.00, 0.95, 1.00, 1.00, 1.00; v03 0.73, 1.00, 0.95, 0.02, 1.00, 1.00; v04 0.62, 1.00, 0.95, 0.02, 1.00, 1.00; v05 0.54, 1.00, 0.95, 1.00, 1.00, 0.81. Repeated cells dropped in `test_paper`: 34 (v01), 4 (v02), 11 (v05); no invalid papers. Started 13:43, finished 14:04 UTC (21 minutes, no rate-limit waits); `console.log` in the loop folder. Best version `v02` (0.859), +0.037 over the baseline, below the 0.05 of the decision rule, and v05 (0.857) is as good; the drops (v01, v03, v04) are again `PMC13652315` going to 0.02. `PMC13652390` at 0.17 in v01 was not examined.

As with `gpt-5.1`, the `luna-6` loop found no real improvement: the best version beats the baseline by 0.0005, far below the 0.05 of the decision rule (section 6.10). The big drops (v02, v05) are again `PMC13652315` going from 1.00 to 0.00 (the two-level header), an extractor effect seen under every scorer. `PMC13652390` is 0.98 to 1.00 in every `luna-6` version against 0.50 in every `gpt-5.1` version, but the extractions differ, so part B is the fair comparison.

#### Part B results: the same saved predictions of loop 4, 3 independent runs per judge

Runs: `gpt-5.1` = the three runs of section 6.8; `luna-6` = `20261029T133401Z_...`, `20261029T134216Z_...`, `20261029T134523Z_...` (`_cells_gpt-6-luna__loop_20261018T115610Z_3e75ae0c_fresh`); `decision-1` = **one run only** (your decision, to save about two hours of rate-limited calls), `20261029T140426Z_cells_Almog-Decision-1__loop_20261018T115610Z_3e75ae0c_fresh` (3,827 calls, 0 rate-limited, 19 minutes; a second run was stopped as it started and left no folder). Output of `compare_judges.py`: `runs/judge_comparison/loop_20261018T115610Z_3e75ae0c/`. Mean (sample SD) over 3 runs; `decision-1` is a single run, so it has no SD:

| Version | Strict | `gpt-5.1` | `luna-6` | `decision-1` |
|---|---|---|---|---|
| baseline | 0.310 | 0.675 (0.128) | 0.517 (0.005) | 0.520 |
| v01 | 0.649 | 0.841 (0.014) | 0.856 (0.000) | 0.878 |
| v02 | 0.698 | 0.886 (0.014) | 0.905 (0.004) | 0.904 |
| v03 | 0.554 | 0.910 (0.013) | 0.920 (0.005) | 0.921 |
| v04 | 0.430 | 0.614 (0.022) | 0.645 (0.009) | 0.639 |
| v05 | 0.437 | 0.625 (0.028) | 0.622 (0.004) | 0.630 |
| v06 | 0.442 | 0.670 (0.033) | 0.623 (0.005) | 0.648 |
| v07 | 0.343 | **0.924** (0.019) | **0.935** (0.000) | **0.935** |
| v08 | 0.439 | 0.643 (0.042) | 0.682 (0.001) | 0.682 |
| v09 | 0.448 | 0.888 (0.024) | 0.889 (0.017) | 0.901 |
| v10 | 0.397 | 0.828 (0.005) | 0.835 (0.012) | 0.834 |

Per paper, mean over the 11 versions (mean SD between runs): `test_paper` strict 0.44, `gpt-5.1` 0.64 (0.049), `luna-6` 0.57 (0.013); `PMC13651293` 0.48, 1.00, 1.00; `PMC13652250` 0.95, 0.95, 0.95; `PMC13652315` 0.25, 0.60 (0.055), 0.58 (0.006); `PMC13651901` 1.00, 1.00, 1.00; `PMC13652390` 0.27, 0.72 (0.229), 0.99 (0.000). `decision-1` (one run), same order: 0.59, 1.00, 0.95, 0.58, 1.00, 0.99. Tokens per `luna-6` run: about 255k input, 110k to 124k output (66 calls). `decision-1`: about 460 input tokens per call (measured on one call; output tokens are free), so about 1.8M input tokens for the run.

Findings (`luna-6` against `gpt-5.1`):

- **Much more stable.** SD between runs is 0.000 to 0.017 per version (`gpt-5.1` 0.005 to 0.128), and per paper at most 0.013 (`gpt-5.1` up to 0.229 on `PMC13652390`). The three runs agree almost exactly.
- **Same ranking of the loop versions:** v07, v03, v02, v09 best; v04, v05, v06, v08 low. The prompt-loop conclusions of section 6.8 do not depend on the judge.
- **`PMC13652390`** (lenient labels such as `Total hospitals (N=158)` = `Total hospitals`): 0.99 in every version and run, as the lenient policy intends; `gpt-5.1` swung between 0.5 and 1.0.
- **Lower baseline (0.517 against 0.675), from two papers.** `PMC13652315` baseline: `luna-6` 0.03 to 0.06 in all runs, which matches the known wrong columns of that extraction (sections 6.6 and 6.7: strict 0.03, staged v1 judge 0.05); `gpt-5.1` gave 0.49, 0.05, 0.50, so it accepted wrong columns in two of three runs. `test_paper` baseline: `luna-6` 0.16 in all runs, `gpt-5.1` 0.65, 0.21, 0.73. That prediction has 11 exact cells and 23 cells with row group and row label swapped (section 6.6); 0.16 means about 21 matches, so `luna-6` rejects the swaps, while `gpt-5.1` matched roughly 85 to 95 cells. Whether swaps should count is still the open policy question of section 6.6.
- Caveat: no judgment has been checked by a person yet; `luna-6` is a different model from the extractor (`gpt-5.1`), which removes the self-preference concern of section 6.6.

Findings (`decision-1`, one run):

- **Agrees with `luna-6` almost exactly**, although it works in a completely different way (one yes/no question per field of each same-number pair, instead of matching all cells in one reply): per version within 0.025 of the `luna-6` mean (baseline 0.520 against 0.517, v07 0.935 against 0.935), and per paper within 0.02. It also scores `PMC13652390` 0.99 and the `PMC13652315` and `test_paper` baselines low, as `luna-6` does.
- Two independent judges that agree with each other and disagree with `gpt-5.1` on the same cases make `gpt-5.1` the outlier: its higher baseline (0.675) comes from accepting wrong columns and group/label swaps in some runs.
- One run only, so its run-to-run noise is not measured. Its same-number pairing is a hard rule, so it can never match a cell whose numbers differ, which the value rule rejects anyway.

### 6.12 Experiment 6: reading Table 1 straight from the PMC XML (no LLM), compared with the validated gold

**Why (2026-10-29).** The advisor's target is extractor precision of at least 0.9, and 10 gold tables are too few to show that. The gold tables were made by validating LLM extractions, which is slow and lets the gold inherit the extractor's habits. PMC delivers every table as structured XML (rows, columns, merged header cells), but `data_acquisition/pmc_fetch.py` flattens it on purpose to one cell per line, and the LLM then has to guess the structure back; most extraction errors (two-level headers, labels, row groups) come from that guess. Plan: (1) read the XML table directly into the gold JSON structure, so drafts for validation come from the real structure and not from the model being tested, which makes about 50 gold tables feasible; (2) then compare the extractor on flattened text (current) with the extractor on the structured table. This section is step (1) on the existing gold.

**Code.** `data_acquisition/pmc_table_xml.py` (`fetch_pmc_xml`, `table_from_xml`; article XML cached in `data/pmc_xml/`) expands colspan/rowspan into a grid and writes the gold JSON fields; its rules are in its docstring (header rows, `Group: Leaf` column labels, neighbouring cells under one header merged into one value, row groups from rows without values or with only a few values, indentation ends a group). `evaluation/analysis/xml_vs_gold.py` writes the drafts to `data/xml_tables/<paper>_table_1_xml.json` and compares them with the gold (strict, meaning with the `luna-6` judge, and a per-paper `differences.md`). `test_paper` is not a PMC article (Karger website), so 9 papers.

**Results** (`evaluation/runs/xml_vs_gold/`; draft vs gold, F1):

| Paper | Split | v1 strict | v1 meaning | v2 strict | v2 meaning | v3 strict | v3 meaning |
|---|---|---|---|---|---|---|---|
| `PMC13651293` | dev | 0.48 | 1.00 | 0.48 | 1.00 | 0.92 | 1.00 |
| `PMC13651901` | dev | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `PMC13652250` | dev | 0.88 | 0.88 | 0.88 | 0.88 | 0.88 | 0.88 |
| `PMC13652315` | dev | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 |
| `PMC13652390` | dev | 0.27 | 0.83 | 0.27 | 1.00 | 0.27 | 1.00 |
| `PMC13649618` | holdout | 0.08 | 0.10 | 0.16 | 0.96 | 0.16 | 0.96 |
| `PMC13649870` | holdout | 0.09 | 0.57 | 0.09 | 0.96 | 0.96 | 0.96 |
| `PMC13650419` | holdout | 0.00 | 0.38 | 0.63 | 0.63 | 0.63 | 0.63 |
| `PMC13652246` | holdout | 0.90 | 0.99 | 0.90 | 0.99 | 0.90 | 0.99 |
| **All 9** | | **0.32** | **0.70** | **0.40** | **0.95** | **0.58** | **0.95** |

v1 (`20261029T150446Z_converter-v1`): first version. v3 (`20261029T152330Z_converter-v3`): a line break inside a cell (`<break/>`) becomes a space (v1 and v2 joined the words, e.g. `20–30 years(n = 20)`), and a label area wider than one column (sub-rows in the second label column, found in the new evaluation set) is read as indentation. v2 (`20261029T150909Z_converter-v2`): row groups end at the first non-indented row when the table indents, header rows found inside the body and data rows found inside `<thead>`, neighbouring cells under one header merged, rows with only a p-value start a group.

**What the differences are (dev papers only; see integrity note).** Strict scores are lower than meaning scores because the drafts copy the published text exactly: dash type (`20–30 years (n = 20)`, gold `20-30 years (n = 20)`; in v1 and v2 also a missing space that was a converter bug, fixed in v3), footnote letters (`(IQR)c`), `SCHEDULE (n = 83) a: Everolimus (n = 38)` (gold `SCHEDULE: Everolimus (n = 38)`); the judge counts these as the same. Some differences are habits the gold inherited from the LLM drafts: in `PMC13652250` the Sex p-value `0.90` is printed once (on `Male`) but the gold has it on `Male` and `Female` (same for two other groups); in `PMC13652390` the gold column `Total hospitals (N=158)` takes `(N=158)` from the caption, the table header is `Total hospitals`. Genuinely ambiguous: `PMC13652250` `Years of residence` has no indentation, so whether it belongs to `Employment status` cannot be read from the table; a cell printed as `–` is a record in the draft and absent from the gold.

**Preprocessing bug found (not fixed).** `data_acquisition/pmc_fetch.py` (`_cell_text`) has the same line-break bug as converter v1 and v2: words on both sides of a `<break/>` in a table cell are joined without a space. So the flattened text the extractor reads already has `20–30 years(n = 20)`; section 6.4 attributed the missing space to the source paper, but it comes from our preprocessing, and it cost `PMC13651293` 45% of its cells under the strict scorer. Fixing it changes the extractor's input, so it is left for the next experiment (flattened text vs structured table) and must be fixed before that experiment, for both conditions.

**New evaluation set (2026-10-29).** `data/table1_eval_set/` (see its `README.md`): 40 new PMC papers with a descriptive Table 1, found by `fetch_table1_candidates.py --n 40 --search-pool 400` (the 9 PMC papers above excluded; the script's relative-path bug when saving was fixed), and a draft of each Table 1 from the XML (`data_acquisition/make_table1_drafts.py`, converter v3) in `drafts/`, with `drafts/index.csv` listing what to check per paper (17 papers nothing; most common: row groups without indentation, 11 papers). Validated copies go to `gold/` (empty so far). These papers are test papers only. Provisional gold convention, chosen because the decision was left to me: record what the table prints (exact published text; a printed dash is a value; a value printed once belongs to its own row). Selection caveat: the finder keeps only tables that pass a text heuristic (captions with "characteristic", "comparison" or "demographic", at least two `(n = ...)`, a p-value or SMD column), so the set leans toward classic baseline tables.

**Integrity note.** Four of the nine papers are holdout papers. Their drafts were compared with their gold only for the numbers in the table above; the converter changes of v2 were made from the XML of those papers and from the dev differences, without reading the holdout gold-versus-draft differences. `PMC13650419` (0.63) was not examined further for that reason. Earlier in this session (before this experiment) the first cell of each gold table was printed once, holdout included, to learn the gold conventions.

**Open decisions (you and your advisor):** the label conventions for the gold (exact published text, or normalized spacing and no footnote letters; whether `(n = ...)` of a group header stays), whether a dash is a value, and whether a p-value printed once for a group belongs to its first row only.

## 7. Conclusions so far

1. Dev gain (0.31 to 0.70) is inflated: best of 10 versions chosen on the same 6 papers, plus an unusually low baseline run.
2. On unseen papers the best prompt gains only +0.04 (0.414 to 0.455), from one paper, one run each. This is within the observed noise.
3. The extractor model is noisy: the same prompt scored 0.31 to 0.67 across loops. One validation failure or one flipped header format can move a paper's score a lot.
4. The weak papers fail mostly on label conventions (spacing, added or cut text, header combination), not extraction. The loop saw few such examples because the dev set is small, so guidance fixed dev-specific cases and did not generalize.
5. The loop never recovered `PMC13652315` after v03; the header-combination rule is unstable.
6. (Experiment 2, preliminary) Under an LLM scorer that judges meaning, the dev scores rise a lot (versions now score 0.65 to 0.94), every version beats the baseline, and the late versions look much better than under the strict scorer. Most of the strict scorer's penalty was label formatting and header combination. This needs a check of the judge itself before it replaces the strict metric.
7. (Experiment 2, three runs averaged, section 6.8) The version averages of the LLM scorer are stable to about 0.03; the instability is in three papers (`PMC13652390`, `PMC13652315`, `test_paper`). On the averages v07, v03, v09 and v02 are the best versions (0.89 to 0.92 against a baseline of 0.68), and v04, v05, v06 and v08 are not better than the baseline.
8. (Experiment 5, section 6.11) `gpt-6-luna` is a better judge than `gpt-5.1` on the evidence so far: almost no noise between runs (SD at most 0.017 against up to 0.128), the lenient label rule applied consistently, and wrong columns rejected where `gpt-5.1` sometimes accepted them; it is also not the extractor model. `Microsoft-Decision-1`, built in a completely different way, gives almost the same scores (one run). With the better judges the baseline is 0.52 instead of 0.68, so the loop versions v07, v03, v02, v09 gain about +0.39 to +0.42 over it on dev, but this is still the best of 10 versions picked on the same 6 papers.
9. (Experiment 5, loops) Rerunning the Experiment 4 loop with `gpt-6-luna` or `Decision-1` as the scorer gives the same answer as with `gpt-5.1`: no version beats the baseline by the 0.05 of the decision rule (+0.0005 and +0.037). The swings inside each loop come from the extractor (`PMC13652315` flipping between about 1.00 and 0.00), not from the judge. Still open: whether swapped row group and row label should count (section 6.6), and a hand check of a sample of judgments.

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

# Experiment 5 (section 6.11): other judges (--judge gpt-5.1 | luna-6 | decision-1)
PYTHONPATH=. almog_work/.venv/bin/python -m almog_work.evaluation.prompt_loop.optimizer --scorer llm --judge luna-6 --max-iterations 5 --timeout 120 --loop-dir almog_work/evaluation/runs/loops/loop_llm-scorer_5iter_luna-6
PYTHONPATH=. almog_work/.venv/bin/python almog_work/evaluation/llm_scorer/run_comparison.py --judge luna-6 --fresh --workers 6 --loop-dir almog_work/evaluation/runs/loops/loop_20261018T115610Z_3e75ae0c   # run 3 times
almog_work/.venv/bin/python almog_work/evaluation/analysis/compare_judges.py   # summary of all judges' re-scoring runs of loop 4
python3 -m unittest discover -s almog_work/evaluation/scorer -p 'test_*.py'   # run from the scorer folder's own top level
```

Holdout (once per prompt, restart the holdout scorer between prompts): scorer on port 18766 with `--max-evaluations 1 --feedback-budget 0 --max-examples 0 --keys PMC13650419,PMC13652246,PMC13649618,PMC13649870`, then `run_experiment --split holdout --final --run-dir <new dir> [--prompt-config <best_prompt.json>]`.
