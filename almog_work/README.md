# Literature-derived tests for MDPT

Turns the Table 1 of newly published papers into data-quality tests for a dataset, and runs them **without the test
generator ever seeing patient data**. This extends MDPT (Medical Data Pecking Tool; this repository's root).

## The three parts

| Part | Runs where | Reads | Writes |
|---|---|---|---|
| 1. **Pipeline** (`pipeline/run_full_pipeline.py`) | anywhere | PubMed Central papers | the rule base: `data/pipeline_runs/<run>/papers/<pmcid>.json` (Table 1 cells with provenance, the population block, a standard code per row, test rows in MDPT's format) |
| 2. **Generator** (`generator/generate.py`) | outside the data environment | the rule base + a **data profile** | `data/generated/<run>/`: which papers fit the dataset, each paper's cohort definition, and its tests in the dataset's own codes |
| 3. **Runner** (`runner/run_tests.py`) | inside the data environment | the generated tests + the data | `data/runner_results/<run>/`: passed / failed / inconclusive per test, aggregate numbers only |

## The data profile (the input that describes a dataset)

A JSON file; full specification in `data_profile/data_profile.py`. Required:
- `name`;
- `population.description` (who the patients are, in words);
- `data_dictionary` (CSV in MDPT's format: Table, Field Name, Description, possible values);
- `roles` (which table and column hold patients, age, diagnoses, labs, vital signs, drugs, procedures).

Optional:
- `population.diagnosis`, `population.region` and `coding_systems`, which are needed to also run MDPT from the same
  profile;
- `code_dictionaries` (code → name lists, no patient data).

Examples: `data_profile/profiles/synthea_part1.json`, `synthea_part1_codes.json` (the same with code lists) and
`mimic3.json`.

```bash
.venv/bin/python data_profile/data_profile.py check data_profile/profiles/mimic3.json         # validate
.venv/bin/python data_profile/data_profile.py mdpt  data_profile/profiles/mimic3.json out.json # MDPT input
```

## Running

From `almog_work/`:

```bash
# 1. papers -> rule base
.venv/bin/python pipeline/run_full_pipeline.py --pmcids PMC12940115 PMC13259769 --label demo
# 2. rule base + profile -> tests for that dataset (no data access)
.venv/bin/python generator/generate.py --pipeline-run data/pipeline_runs/<run> \
    --profile data_profile/profiles/mimic3.json --label demo
# 3. tests -> results, inside the data environment
.venv/bin/python runner/run_tests.py --generated data/generated/<run> \
    --profile data_profile/profiles/mimic3.json --data-dir /path/to/csv/tables --label demo
```

## Requirements

- Python packages: `.venv` (pandas, numpy, chromadb 1.3.0, openai, json_repair).
- `almog_work/.env`: Azure OpenAI key and endpoint, with deployments `gpt-5.1` and `text-embedding-3-small`.
- MDPT's OMOP concept database (Chroma) at `~/data/micro-concepts/embeddings`, or set `MDPT_CONCEPT_DB`.
- Data, which is not in the repository: Synthea part 1 CSV at `~/data/synthea/output_1/csv`; MIMIC-III 1.4 at
  `/mnt/mlwell-data1/datasets/mimicIII_1.4` (needs PhysioNet credentials).

## Tests

```bash
for s in data_acquisition rule_db data_profile generator runner; do
  .venv/bin/python -m unittest discover -s $s -p "test_*.py"; done
```
