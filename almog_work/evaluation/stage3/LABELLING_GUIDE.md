# Labelling Guide (stage 3)

Fixed on 2026-12-12, before the system's decisions were made. Do not change it after labelling starts. If a case is
not covered, label it "unsure" and write a note.

## The two researchers

| Researcher | Population (as written in the data profile) |
|---|---|
| **R1** | Adults (18 or older) with hypertension, from a synthetic general population of Massachusetts, USA (Synthea, SyntheticMass); lifetime records up to May 2017. |
| **R2** | Adults (18 or older) with heart failure admitted to the intensive care units (medical, surgical, cardiac, trauma) of a tertiary academic hospital in Boston, Massachusetts, USA, 2001–2012. |

## L1: does the paper fit the researcher?

**Question:** "Is this paper's study population the same kind of patients as the researcher's population, so that
the paper's Table 1 is a fair description of the researcher's patients?"

**How:** open the paper (the link in the sheet). Read the title, the abstract and the part of Methods that says who
was included and excluded. You may look at Table 1. **Do not** look at the system's output. Label each paper twice:
once for R1 and once for R2.

**Answers:** `fits` / `does not fit` / `unsure`, plus a short note when the answer is not obvious.

### What must match

1. **The defining disease or group.**
   - R1: people with hypertension. R2: people with heart failure.
   - **Narrower** does not fit: every patient must also have another disease or a treatment. Examples: "hypertension
     with dementia", "heart failure patients on dialysis", "heart failure after cardiac surgery".
   - **Broader** does not fit: a general population, or a population in which only some patients have the disease.
     Example: "all adults in a community cohort, 30% with hypertension".
   - **Defined by an acute event, or by a single measurement, does not fit** (added 2026-12-12, before labelling
     started). A population defined by an acute event or an acute presentation (e.g. "adults who came to the
     emergency department with a hypertensive crisis", "patients admitted because of X") is narrower than a
     population of people who have the disease. A population defined by one high reading rather than by a diagnosis
     (e.g. "BP ≥ 180/120 at the first emergency-department measurement", where some patients have no hypertension
     diagnosis) is not a population of people with the disease. Neither fits R1. (For R2, the intensive-care
     admission is part of the definition, so an admission with heart failure to intensive care does fit.)
2. **The care setting**, when the researcher's population is restricted to one.
   - R1 is not restricted: community, outpatient or hospital populations of adults with hypertension all fit.
   - R2 is intensive care. Patients hospitalized in a regular ward, in an emergency department, or treated as
     outpatients do **not** fit. Patients admitted to intensive care / critical care / coronary care units fit. A
     population where only some patients were in intensive care: `unsure`, with a note.
3. **The age group and special populations.** Adults only. Children, pregnant women and similar special groups do
   not fit.

### What does not matter

- **Country, hospital and study period.** A Korean or Chinese population of adults with hypertension fits R1.
  (These differences are analysed separately.)
- **How the study was run:** the design (cohort, cross-sectional, registry), the follow-up, a test every patient
  underwent (e.g. echocardiography), the type of recruiting hospital, consent, data completeness.
- **Severity or control** of the same disease: "uncontrolled hypertension" or "acute decompensated heart failure"
  still count as the disease. Exception: R2 still requires intensive care.

### Examples

| Paper population | R1 | R2 |
|---|---|---|
| Adults with hypertension in primary care, Japan | fits | does not fit |
| Hypertensive patients with type 2 diabetes | does not fit (narrower) | does not fit |
| Adults hospitalized with acute heart failure, general wards | does not fit | does not fit (not intensive care) |
| Critically ill adults with heart failure in a cardiac ICU, China | does not fit | fits |
| Pregnant women with preeclampsia | does not fit | does not fit |
| Septic patients in intensive care, 25% with heart failure | does not fit | does not fit (broader) |
| Children with hypertension | does not fit | does not fit |

---

## L2, L3, L4 (added 2026-12-13, after the system run and before any L2–L4 label was made)

The sheets are in `data/stage3_labels/` (git-ignored: L3 and L4 show aggregate values from the datasets). Each sheet
has one row per item, mixed from both systems in random order; which system made an item is not shown (it is in the
`_KEY.csv` file: **do not open the key files until all labels are done**). Some items still reveal their source
(a paper title or a web reference); label them on their content anyway.

## L2: is this expected value a fair reference?

**Question:** "If this researcher's dataset were correct, should their patients be close to this expected value?"

**Answers:** `relevant` / `not relevant` / `unsure`, plus a short note for `not relevant` and `unsure`.

- `relevant`: the value describes the same kind of patients as the researcher's population (the L1 rules: same
  disease, same setting where the researcher is restricted to one, adults), and the variable makes sense in that
  population.
- `not relevant`, with the reason in the note:
  - the value describes a different population: the general population, healthy people, another disease, a
    narrower or broader group (the L1 rules);
  - the variable cannot apply to the researcher's population (e.g. "share of people with hypertension" in a
    population where everyone has hypertension by definition);
  - the value is a normal range for one healthy person's measurement, while the researcher's patients are known to
    differ from healthy people on it (e.g. a normal BNP range for patients with heart failure).
- `unsure`: you cannot tell from what is shown.
- **What does not matter** (as in L1): the country and the study period; the exact number (do not judge whether the
  number itself is correct; that is L3's question); whether the test passed (not shown).

## L3: why did this test fail?

The sheet shows the expected value, the value found in the dataset, and the codes used.

**Answers** (one), plus a one-line note:
- `data problem`: the dataset itself is wrong or incomplete for this variable (e.g. a common diagnosis is almost
  never recorded; values recorded in two different units).
- `population difference`: the dataset is fine and the test was done right, but the researcher's patients truly
  differ from the reference population (other country, era, care setting, severity, or a general-population value).
- `wrong expected value`: the expected value itself is wrong (misread from the paper, the wrong column, an incorrect
  number from a web source).
- `system error`: the test measured the wrong thing in the dataset: codes from a coding system the dataset does not
  use, wrong or missing codes, a wrong unit, a wrong row or time window. A value of 0% for something common is often
  this (the codes match nothing).
- `unsure`.

Only `data problem` counts as "the test found something meaningful". If a failure has two causes, choose the one
that explains most of the gap and mention the other in the note.

## L4: should this row have become a test?

The sheet shows Table-1 rows of fitting papers that did not become a test that ran, with the reason the system gave.

**Answers:** `yes, missed` / `no, correctly skipped` / `unsure`, plus a short note.
- `yes, missed`: the row is a baseline characteristic of the patients (a diagnosis, a drug, a procedure, a lab or
  vital value, age, sex) that a dataset of this kind can record, and the paper gives a number that could be compared
  (a share, a mean, or a median). Judge what *should* be tested, not what the system's current test types allow: a
  median of a lab value counts as `yes, missed`.
- `no, correctly skipped`: an outcome or an event during follow-up; a score computed by the study (e.g. APACHE); a
  value the dataset cannot record (e.g. a questionnaire); a row of a subgroup only; a P value or test statistic.
