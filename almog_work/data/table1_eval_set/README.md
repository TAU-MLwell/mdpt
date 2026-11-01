# Table-1 evaluation set (built 2026-10-29)

A larger test set for the Table-1 extractor, so that its precision (advisor's target: at least 0.9) can be
measured on enough papers. See `evaluation/EXPERIMENT_LOG.md`, section 6.12.

These papers are **test papers only**: never use them to tune prompts or code. The 10 earlier papers
(`data/gold_tables/`) stay as they are.

## Folders

| Folder | What | Made by |
|---|---|---|
| `papers/` | article text (flattened, as the extractor reads it) and `manifest.json` | `data_acquisition/fetch_table1_candidates.py` (papers 1-40); `data_acquisition/add_table1_papers.py` (papers 41-70, added 2026-11-01, Table 1 limited to 15-60 cells; their manifest entries have `added` and `cells`) |
| `drafts/` | `<pmcid>_table_1_draft.json`, Table 1 read straight from the PMC XML, no LLM; `index.csv` lists every paper and what to check | `data_acquisition/make_table1_drafts.py` |
| `gold/` | `<pmcid>_table_1_gold.json`, the validated copy of each draft | you |

## How to validate one paper

1. Open the paper's Table 1 on PMC (`https://pmc.ncbi.nlm.nih.gov/articles/<pmcid>/`) next to `drafts/<pmcid>_table_1_draft.json`.
2. Read the `check` column of `drafts/index.csv` for that paper first: it lists the guesses the script made
   (for example where row groups end when the table has no indentation, or merged columns).
3. Correct the draft and save it as `gold/<pmcid>_table_1_gold.json`. Do not edit the draft itself.

## Conventions (provisional, one rule: record what the table prints)

- Labels and values: the exact published text, including spacing and footnote letters. Formatting differences
  are handled by the meaning judge when scoring.
- `columns`: data columns left to right; a two-level header is `Group: Leaf`; the header of the label column
  (for example `Characteristic`) is listed first when it has text, and no cell uses it.
- `row_group`: the group header the row sits under, or `null`.
- A blank cell has no record; a printed dash (`–`, `—`, `-`) is a value.
- A value printed once for a group (for example one p-value) belongs to the row it is printed on.
- `table_title` is the caption; `raw_table_text` is the XML of the table (leave it).
