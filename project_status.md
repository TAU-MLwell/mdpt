# Project status

# Literature-Derived Clinical Rule Base for MDPT Status

## Current Status

**Project phase:** Extraction agent finalized for Table 1 (XML reader); moving to rule database, MDPT connection and thesis writing.

**Overall health:** 🟡 At risk (rule database, MDPT connection, real-data run and draft are behind; final thesis moved to 2026-12-15)

**Last update:** 2026-11-07

**Since last update:**

- Local Granite vs GPT: Granite 8B/30B are far too weak for Table-1 extraction (F1 0.06 / 0.12); GPT-5.1 kept.
- Prompt refinement: an automatic prompt-rewriting loop never beat the one-sentence baseline prompt on unseen papers, with exact grading or with three LLM judges. Baseline prompt kept. Judge chosen: gpt-6-luna.
- Main finding: errors come from table structure lost in text flattening, not from the prompt. Reading Table 1 straight from PMC XML (no LLM) copies every value exactly.
- XML reader made the Table-1 extraction agent: passes self-checks on all 79 test papers (nothing lost or invented); 21 tests. Each value keeps a pointer to its XML cell (provenance for the rule database).
- Known limit: row-group nesting can be ambiguous in the XML (prior work reports ~81-94% table-level accuracy for this). Accuracy is being measured by a manual review of a random cell sample (tool ready, 50 cells).
- Details: `almog_work/evaluation/EXPERIMENT_REPORT.md`, `almog_work/HANDOVER.md`.

**Current blocker:** None technical; time. Remaining roadmap must fit in about 5 weeks.

**Plan to 2026-12-15 (proposed, to confirm with Rani):**

- By 2026-11-10: Close Table 1: finish the 50-cell review, report accuracy, cite related work (Milosevic et al. 2016; HiTab 2022).
- By 2026-11-16: Rule database: store Table-1 values as rules with paper and source cell.
- By 2026-11-21: Connect the rule database to MDPT and run an end-to-end test.
- By 2026-11-25: Run on one real dataset (Irina's or All of Us).
- By 2026-11-29: Sample and classify anomalies (extraction error, data-testing error, real data problem).
- From 2026-11-10, in parallel: write the thesis; the Table-1 experiments chapter can start now.
- By 2026-12-03: Draft to Rani. By 2026-12-15: final thesis.

## Milestones

| Milestone | Description | Owner | Target Date | Updated Target Date | Complete Date | Status |
|:---|:---|:---|:---|:---|:---|:---|
| Project kickoff | Define the project direction, initial POC, and connection to MDPT. | Almog Alfamon | 2026-07-20 |  | 2026-07-20 | 🟢 Complete |
| PubMed ingestion POC complete | Retrieve PubMed records for a selected date, save metadata, and optionally retrieve PMC full text. | Almog Alfamon | 2026-07-20 |  | 2026-07-20 | 🟢 Complete |
| Extraction agent POC complete | A working LLM-based extraction agent. | Almog Alfamon | 2026-08-09 |  | 2026-08-09 | 🟢 Complete |
| Validation agent POC complete | A working LLM-based validation agent. | Almog Alfamon | 2026-08-16 |  | 2026-08-16 | 🟢 Complete |
| Rule database | Store papers, candidate statements, validation results, evidence, and accepted statements. | Almog Alfamon | 2026-08-16 | 2026-11-16 |  | 🔴 Not started, overdue |
| Complete tool POC | Connect ingestion, extraction, and validation into a rerunnable end-to-end tool. | Almog Alfamon | 2026-09-05 |  | 2026-09-05 | 🟢 Complete |
| Local IBM model vs. GPT comparison | Run 10–15 papers through both the local Granite model and GPT with the same prompts, and compare statements, evidence, verdicts, and processing time. | Almog Alfamon | 2026-09-10 | 2026-09-22 | 2026-10-25 | 🟢 Complete (Table-1 extraction, 6 papers: Granite far too weak) |
| Refine prompts and agents | Fix errors/disagreements found in the comparison and settle on a model and prompt version. | Almog Alfamon | 2026-09-24 |  | 2026-11-05 | 🟢 Complete (baseline prompt kept; XML reader for Table 1) |
| Table-1 accuracy check | Manual review of a random sample of extracted cells; report accuracy with 95% CI. | Almog Alfamon |  | 2026-11-10 |  | 🟡 In progress (tool ready) |
| Small-paper evaluation | Run the pipeline on 5 papers using one of Irina's datasets and classify anomalies. | Almog Alfamon | 2026-09-24 | 2026-11-25 |  | ⚪ Not started (merged into the real-data run) |
| Connect tool to full MDPT pipeline | Connect validated statements to MDPT and confirm MDPT can run tests from them. | Almog Alfamon | 2026-10-01 | 2026-11-21 |  | 🔴 Not started, overdue |
| Test connected pipeline on real data | Run the connected pipeline on the All of Us dataset and Irena's datasets, recording anomalies per paper/dataset. | Almog Alfamon | 2026-10-01 | 2026-11-25 |  | 🔴 Not started, overdue |
| Sample and classify data anomalies | Manually review a sample of anomalies and classify each as an extraction error, data-testing error, or real data problem. | Almog Alfamon | 2026-10-09 | 2026-11-29 |  | 🔴 Not started, overdue |
| First thesis draft | Write methods, model comparison, prompt/agent iterations, MDPT integration, real-data evaluation, and limitations. | Almog Alfamon | 2026-10-22 | 2026-12-03 |  | 🔴 Not started, overdue |
| Draft submitted to Rani for review | Submit the draft and revise per feedback. | Almog Alfamon | 2026-10-30 | 2026-12-03 |  | ⚪ Not started |
| Final thesis | Complete the final MSc thesis. | Almog Alfamon | 2026-11-30 | 2026-12-15 |  | ⚪ Not started |

## Blockers and Dependencies

| Item | Type | Impact on Project | Owner | Target Resolution Date | Status |
|:---|:---|:---|:---|:---|:---|
| Access to a real dataset (Irina's or All of Us) | Dependency | Needed for the real-data run and anomaly classification | Almog Alfamon | 2026-11-16 | 🟡 Watching |

## Risks and Mitigations

| Risk | Impact | Likelihood | Mitigation | Owner | Trigger Date | Escalation Threshold |
|:---|:---|:---|:---|:---|:---|:---|
| 🔴 Not enough time for all remaining milestones | Thesis incomplete by 2026-12-15 | High | Stop further Table-1 work; keep the rule database minimal; one real dataset only; write in parallel | Almog Alfamon | 2026-11-16 | Rule database not working by 2026-11-16 |
| 🟡 XML reader covers only papers with PMC XML | Fewer papers usable | Medium | State as a limitation; use the LLM extractor as fallback | Almog Alfamon |  |  |

## Decisions to Be Made

| Decision Needed | Why It Matters | Decision Owner | Target Decision Date | Current Options |
|:---|:---|:---|:---|:---|
| Confirm the plan to 2026-12-15 | Sets what goes into the thesis | Rani / Almog | 2026-11-10 | Plan above; or narrow scope to Table-1 extraction plus rule database |
| Which dataset for the real-data run | Needed by 2026-11-21 | Almog | 2026-11-12 | Irina's datasets; All of Us |
<details>
<summary><strong>How to Fill This Status Update</strong></summary>

Use this document for recurring project updates. Keep entries short, current, and action-oriented. Replace bracketed placeholders, delete example text that does not apply, and keep dates in `YYYY-MM-DD` format.

For status marking in GitHub Markdown, use emoji markers instead of text color:

- `🟢` Good state: on track, no action needed, or complete.
- `🟡` Watch state: some risk or drift, but still recoverable without escalation.
- `🔴` Bad state: blocked, off track, or needs immediate intervention.

Recommended usage:

- `Overall health:` `🟢 On track`, `🟡 At risk`, or `🔴 Off track`
- Milestone `Status` column: `🟢 Complete`, `🟡 In progress`, `🟡 Needs decision`, `🔴 Blocked`, `⚪ Not started`
- Blockers and dependencies `Status` column: `🟢 Closed`, `🟡 Watching`, `🔴 Open`
- Risks and mitigations: put the emoji at the start of the `Risk` text or `Mitigation` text when you need a quick visual signal.

Example: `🟡 Waiting on dataset approval; analysis plan is ready once access is granted.`

</details>