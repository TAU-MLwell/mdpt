# Improving the Table-1 Extractor: Experiment Report

Almog Alfamon · October 8 to November 1, 2026

## In one paragraph

The goal is a system that reads a medical paper and copies its Table 1 (the table that describes the study's participants) into a structured format with at least 90% of the extracted cells correct. I first tried to reach this by having an AI automatically rewrite the extraction instructions (the "prompt"). That did not work: on new papers, no rewritten prompt beat a one-sentence prompt. Investigating why showed that most mistakes do not come from the instructions. They come from the table's layout being lost before the AI ever reads it. Reading the table directly from the paper's original structured file (PMC XML), with no AI at all, reproduced the checked tables almost perfectly. The next step is to test the extractor on that structured input, using a larger and more reliable test set of 70 papers that is now being checked by hand.

## Background

**The task.** Table 1 of a medical paper lists characteristics of the study groups (age, sex, diseases, and so on). The extractor is an AI model (GPT-5.1) that receives the paper's text and returns every number in Table 1 as a *cell* with four parts:

| Part | Example |
| --- | --- |
| Row group | Sex |
| Row label | Female |
| Column label | Treatment group (n = 40) |
| Value | 22 (55%) |

**How it is graded.** For 10 papers, I checked the extracted tables by hand against the published tables and corrected them. These corrected tables are the *gold tables*, the correct answers. Each extraction is compared with the gold table cell by cell:

- **Precision:** of the cells the extractor produced, the share that are correct.
- **Recall:** of the cells in the gold table, the share the extractor found.
- **F1:** one score that combines precision and recall (0 = nothing right, 1 = perfect). This is the main score in this report.

A cell counts as correct only if all four parts match.

**Two groups of papers.** The 10 papers were split once, at random, before any experiment:

- **Development papers (6):** used while improving the extractor.
- **Test papers (4):** never looked at while improving; used only at the end to check whether an improvement holds on papers the system has not seen.

## Step 1: Can an AI automatically improve the instructions?

**What I did.** I built an automatic loop. The extractor runs on the 6 development papers with a set of written instructions and receives a score plus a few examples of its mistakes. A second AI then rewrites the instructions to fix those mistakes, and the loop repeats. The rewriting AI never sees the correct answers, only the score and the mistake examples. The starting instructions were one sentence: *"Extract the whole table faithfully, including every row and every reported value, exactly as written."* Every version of the instructions was saved.

At this stage, grading was **exact**: a cell was correct only if its text matched the gold table character for character (ignoring only spaces and dash types).

**What happened.** The first three runs of the loop stopped early or crashed (for example, the rewriting AI wrote instructions that were too long). I fixed these technical problems and made a final run with 10 rounds of rewriting.

**Results (final run, 6 development papers):**

| Version | F1 | Length of instructions (characters) |
| --- | --- | --- |
| Starting sentence | 0.31 | 101 |
| Round 1 | 0.65 | 3,602 |
| **Round 2 (best)** | **0.70** | 3,434 |
| Round 3 | 0.55 | 3,478 |
| Rounds 4 to 10 | 0.34 to 0.45 | 3,700 to 4,100 |

Then the best version was tested once on the 4 test papers:

| Test paper | Starting sentence | Best version |
| --- | --- | --- |
| Paper A (PMC13650419) | 0.61 | 0.91 |
| Paper B (PMC13652246) | 0.90 | 0.90 |
| Paper C (PMC13649618) | 0.16 | 0.14 |
| Paper D (PMC13649870) | 0.08 | 0.08 |
| **All 4** | **0.41** | **0.46** |

**What this means.** The improvement on the development papers (0.31 to 0.70) almost disappeared on new papers (0.41 to 0.46), and that small gain came from one paper only. The development gain was mostly an illusion. The starting sentence happened to score unusually low in that run: the *same* starting sentence scored 0.57, 0.33, 0.67 and 0.31 in four different runs. The extractor's results vary a lot from run to run, so a single run cannot show whether one prompt is better than another.

## Step 2: What kind of mistakes does the extractor make?

**What I did.** I sorted every cell of the gold tables (over all versions in Step 1) by what went wrong.

**Results (share of gold cells, development papers):**

| Paper | Correct | Wrong number | Wrong column name | Wrong or missing row | Number of gold cells |
| --- | --- | --- | --- | --- | --- |
| PMC13651901 | 100% | 0% | 0% | 0% | 30 |
| PMC13652250 | 93% | 1% | 0% | 0% | 44 |
| PMC13651293 | 48% | 8% | 45% | 0% | 130 |
| test_paper | 42% | 8% | 18% | 18% | 150 |
| PMC13652390 | 27% | 0% | 20% | 53% | 30 |
| PMC13652315 | 25% | 4% | 68% | 3% | 130 |

**What this means.** The numbers themselves are almost always right (at most 8% wrong). Most mistakes are in the *names* of rows and columns, and many of those are not real mistakes:

- **Formatting:** `20–30 years(n = 20)` versus `20-30 years (n = 20)`. Same meaning, but graded as wrong. (In Step 7 I found that the missing space was caused by my own text-cleaning code, not by the paper or the AI.)
- **Small additions or omissions:** `Internet hospital` versus `Internet hospital, n (%)`.
- **Two-level column headers:** when a header spans several columns (for example "SCHEDULE" above "Everolimus" and "Placebo"), the extractor sometimes writes the combined name differently. One whole paper then goes from 0.89 to 0.00.

Larger tables, tables with grouped rows, and tables with two-level headers scored lowest.

Exact grading therefore punishes correct answers that are written differently. I needed grading that judges *meaning*.

## Step 3: Grading by meaning, with an AI judge

**What I did.** I replaced exact text comparison with an AI "judge". For each gold cell, the judge decides which extracted cell is the same cell, accepting different wording of names (for example, with or without "(n = 20)") but requiring exactly the same numbers. All counting stays the same as before. To avoid running the extractor again, I re-graded the saved extractions from Step 1.

The judge's instructions needed four rounds of changes. Early versions were either too lenient (they accepted cells with different numbers) or too strict (they rejected `Total hospitals (N=158)` as a match for `Total hospitals`). The final version checks each of the four parts separately and includes examples of what counts as the same.

**Results (judge: GPT-5.1, 6 development papers):**

| Version | Exact grading | Graded by meaning (average of 3 judge runs) |
| --- | --- | --- |
| Starting sentence | 0.31 | 0.68 (runs gave 0.74, 0.53, 0.76) |
| Round 2 | 0.70 | 0.89 |
| Round 3 | 0.55 | 0.91 |
| Round 7 | 0.34 | 0.92 |

**What this means.**

- Graded by meaning, every version scores much higher, and the ranking of versions changes. The "best" version under exact grading was not the best under meaning grading.
- **Problem:** the GPT-5.1 judge gives different answers when asked the same question again. The starting sentence received 0.74, 0.53 and 0.76 for the *same* extraction.
- **Second problem:** the judge is the same AI model as the extractor, so it may favour its own way of writing.

## Step 4: The automatic loop again, now graded by meaning

**What I did.** I repeated Step 1 (5 rounds of rewriting) with the meaning judge guiding the loop. Before running it, I fixed a rule for success: the loop counts as useful only if its best version beats the starting sentence by at least 0.05 F1, improves at least 3 of the 4 test papers, and does not lower the exact-grading score.

**Results (6 development papers):**

| Version | F1 |
| --- | --- |
| **Starting sentence** | **0.90** |
| Round 1 | 0.61 |
| Round 2 | 0.88 |
| Round 3 | 0.56 |
| Round 4 | 0.89 |
| Round 5 | 0.60 |

**What this means.** No rewritten version beat the starting sentence, so the test-paper stage was not needed. The large drops (to about 0.6) all come from one paper, PMC13652315, which scores either 1.00 or 0.00 depending on how the extractor happens to write its two-level header. Again, the instructions are not the main problem.

## Step 5: Choosing a more reliable judge

**What I did.** I tried two other AI models as judges: **GPT-6-luna** and **Microsoft Decision-1**. The question was whether a different judge is more consistent than GPT-5.1, and whether it changes the conclusions.

- **Part A:** I repeated Step 4 with each new judge guiding the loop.
- **Part B:** each judge graded the *same* saved extractions from Step 1 (11 versions × 6 papers), so that only the judge differs. GPT-5.1 and GPT-6-luna graded everything 3 times each. Decision-1 graded once, because it is slow to call.

**Results, part A (the loop with each judge):**

| | Judge GPT-5.1 | Judge GPT-6-luna | Judge Decision-1 |
| --- | --- | --- | --- |
| Starting sentence | 0.90 | 0.89 | 0.82 |
| Best rewritten version | 0.89 | 0.89 | 0.86 |
| Gain from the loop | none | +0.0005 | +0.04 |

**Results, part B (same extractions, different judges; F1 with variation between repeated runs in brackets):**

| Version | Exact grading | GPT-5.1 | GPT-6-luna | Decision-1 (1 run) |
| --- | --- | --- | --- | --- |
| Starting sentence | 0.31 | 0.68 (±0.13) | 0.52 (±0.005) | 0.52 |
| Round 1 | 0.65 | 0.84 (±0.01) | 0.86 (±0.00) | 0.88 |
| Round 2 | 0.70 | 0.89 (±0.01) | 0.91 (±0.00) | 0.90 |
| Round 3 | 0.55 | 0.91 (±0.01) | 0.92 (±0.00) | 0.92 |
| Round 4 | 0.43 | 0.61 (±0.02) | 0.65 (±0.01) | 0.64 |
| Round 5 | 0.44 | 0.63 (±0.03) | 0.62 (±0.00) | 0.63 |
| Round 6 | 0.44 | 0.67 (±0.03) | 0.62 (±0.01) | 0.65 |
| Round 7 | 0.34 | 0.92 (±0.02) | 0.94 (±0.00) | 0.94 |
| Round 8 | 0.44 | 0.64 (±0.04) | 0.68 (±0.00) | 0.68 |
| Round 9 | 0.45 | 0.89 (±0.02) | 0.89 (±0.02) | 0.90 |
| Round 10 | 0.40 | 0.83 (±0.01) | 0.84 (±0.01) | 0.83 |

**What this means.**

- **GPT-6-luna is consistent:** repeated runs differ by at most 0.02, compared with up to 0.13 for GPT-5.1.
- **The two new judges agree with each other** on every version (within 0.03), even though they work in completely different ways. That makes their scores trustworthy.
- **GPT-5.1 was the outlier.** Its higher score for the starting sentence came from accepting real mistakes: cells in the wrong column, and cells with row group and row label swapped.
- **With every judge, the loop does not help** (best gain +0.04, below the 0.05 required).
- **Decision:** GPT-6-luna is the judge going forward. It is consistent, it agrees with an independent judge, and it is not the extractor's own model.

## Step 6: Can a smaller model that runs locally do the extraction?

**What I did.** I ran the starting sentence with two IBM Granite models (8 billion and 30 billion parameters) on our own GPU instead of GPT-5.1. Grading was exact, on the 6 development papers.

**Results:**

| Extractor | F1 | Precision | Recall |
| --- | --- | --- | --- |
| GPT-5.1 (Step 1 runs) | 0.31 to 0.67 | | |
| Granite 30B | 0.12 | 0.14 | 0.10 |
| Granite 8B | 0.06 | 0.10 | 0.05 |

**What this means.** Both local models are far too weak for this task. The 8B model sometimes swapped rows and columns entirely. I did not pursue them further.

## Step 7: Reading the table directly from the paper's structured file

**Why.** The papers come from PubMed Central (PMC), which provides each article as a structured file (XML). In that file, a table is stored with its exact rows, columns and merged header cells. My preprocessing turned the table into plain text, one cell per line, and the AI then had to *guess* the layout back. Steps 2 to 5 showed that most mistakes are exactly that guess: two-level headers, row groups and row names.

**What I did.** I wrote a program (no AI) that reads Table 1 straight from the XML and outputs it in the same four-part cell format. I compared its output with the 9 gold tables that have an XML file. I improved the program three times, using only the development papers. The test papers were only scored.

**Results (F1 against the gold tables):**

| Paper | Group | Exact grading | Graded by meaning |
| --- | --- | --- | --- |
| PMC13651293 | development | 0.92 | 1.00 |
| PMC13651901 | development | 1.00 | 1.00 |
| PMC13652250 | development | 0.88 | 0.88 |
| PMC13652315 | development | 0.00 | 1.00 |
| PMC13652390 | development | 0.27 | 1.00 |
| PMC13649618 | test | 0.16 | 0.96 |
| PMC13649870 | test | 0.96 | 0.96 |
| PMC13650419 | test | 0.63 | 0.63 |
| PMC13652246 | test | 0.90 | 0.99 |
| **All 9** | | **0.58** | **0.95** |

**What this means.**

- Reading the structure directly reproduces the checked tables almost perfectly (0.95 by meaning), with no AI. Structure is the key to accuracy.
- Some of the remaining differences are **mistakes in the gold tables**, not in the program. The gold tables were made by correcting AI output, so they inherited some of its habits. For example, one p-value printed once in the paper appears twice in the gold table, and one column name was taken from the table's title instead of its header.
- **A bug in my own preprocessing was found:** words on two lines of the same table cell were joined without a space (`years(n = 20)`). This bug alone caused almost half the "mistakes" on one development paper in Steps 1 to 5.

## Step 8: Building a larger and more reliable test set

**Why.** 10 papers are too few to claim reliably that the extractor reaches 90% precision. Also, the existing gold tables partly reflect the AI's own writing habits.

**What I did.**

- Found 40 new PMC papers with a classic Table 1 (screened from 400 search results).
- Then added 30 more with smaller tables (15 to 60 cells), because some of the first 40 are very large (up to 297 cells) and slow to check. The set keeps tables of all sizes so the results are not biased toward small tables.
- For each paper, the program from Step 7 created a draft of Table 1. I check each draft by hand against the published table and save the corrected version as the gold table.
- Rule for the new gold tables: **record exactly what the table prints.**

**Status:** 70 papers; 5 checked so far.

## Conclusions

1. **Automatically rewriting the instructions does not improve extraction.** Across every loop run, with exact grading and with three different judges, no rewritten version beat a one-sentence instruction on new papers by a meaningful margin.
2. **The extractor's results vary from run to run.** The same instructions scored between 0.31 and 0.67 in different runs, so comparing prompts requires several runs each.
3. **The numbers are almost always right; the mistakes are in table structure and names.** At most 8% of cells had a wrong number.
4. **Exact text grading is misleading; grading by meaning is needed.** GPT-6-luna is a consistent judge and agrees with an independent judge (Decision-1).
5. **The table's structure is the strongest lever found.** Reading it directly from the XML reaches 0.95 with no AI.
6. **The evaluation needed fixing too:** a preprocessing bug, gold tables biased toward the AI's habits, and too few papers.

## Next steps

1. Finish checking the 70 new gold tables by hand.
2. Fix the preprocessing bug (missing spaces at line breaks).
3. **Main experiment:** run the extractor on the plain-text table versus the structured table (same model, same one-sentence instruction), graded by GPT-6-luna and by exact grading on the new gold tables.
4. Report precision with a 95% confidence interval, and check it against the 90% target.
5. Check a sample of GPT-6-luna's judgments by hand.
