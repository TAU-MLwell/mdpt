# Trial / study population vs real-world (EHR) population: Table 1 comparison, eligibility effects, and subgroup columns as reference values

Verification legend used below:
- **[V]** = I read the full text (or a full-text extract) online in this session.
- **[A]** = verified only from abstract / bibliographic record / search snippet in this session.
- **[M]** = from my background knowledge, NOT verified online in this session; check before citing.

Arithmetic marked **(my calc)** is my own computation from numbers the source reports; the source does not report it.

---

## Q1. Generalizability indices computed from eligibility criteria and EHR data (GIST, mGIST, others)

### Takeaway
Weng's group quantifies "how far a trial population is from a real-world population" by applying the trial's eligibility criteria to an EHR/real-world target population and measuring the (weighted) fraction of that target population that would be eligible (GIST, then GIST 2.0 with single-trait sGIST and multi-trait mGIST, 0-1 scale). These are *a priori* indices about eligibility coverage, not row-by-row comparisons of Table 1 values; for Table-1 style comparison the same group later compared baseline characteristics of enrolled participants with "potentially eligible" EHR patients (Rogers et al. 2021). A 2020 review of 187 studies found fewer than 30% reported positive generalizability.

### Cited Findings
- **GIST (original, 2014)**: Weng C, Li Y, Ryan P, Zhang Y, Liu F, Gao J, Bigger JT, Hripcsak G. "A distribution-based method for assessing the differences between clinical trial target populations and patient populations in electronic health records." *Appl Clin Inform* 2014;5(2):463-479 (PubMed 25024761). GIST "quantifies the proportion of patients that would be potentially eligible across trials with the same clinical trait over the target population." **[A]** (description from search snippet; author list/title [M]) — [PubMed 25024761](https://pubmed.ncbi.nlm.nih.gov/25024761/); [PMC4081748](https://pmc.ncbi.nlm.nih.gov/articles/PMC4081748)
- **GIST 2.0**: Sen A, Chakrabarti S, Goldstein A, Wang S, Ryan PB, Weng C. "GIST 2.0: A scalable multi-trait metric for quantifying population representativeness of individual clinical studies." *J Biomed Inform* 2016;63:325-336. doi:10.1016/j.jbi.2016.09.003 (PMC5077682). **[A]**
  - "A study population (SP) is the set of all patients who satisfy the eligibility criteria of a particular trial"; GIST 2.0 estimates *a priori* generalizability by modelling dependencies among eligibility criteria. **[A]** — [PMC5077682](https://pmc.ncbi.nlm.nih.gov/articles/PMC5077682)
  - "GIST 2.0 has two components: the single GIST (sGIST) when considering individual criteria and the multi-GIST (mGIST) when considering all the criteria of a trial as well as their weights in a trial as a set. The sGIST and mGIST range from 0 to 1, where a higher score indicates a greater generalizability." **[A]** (quoted in a follow-up paper surfaced by search) — [PMC5266625](https://pmc.ncbi.nlm.nih.gov/articles/PMC5266625)
  - The paper includes a figure of GIST scores for 10 type 2 diabetes trials. **[A]** — [PMC5077682 Fig 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC5077682/figure/F4)
  - Code: WengLab GIST repository (GIST-2.0-JS, GIST-2.0-MATLAB, user manual for GIST 3.0). **[V]** — [GitHub](https://github.com/WengLab-InformaticsResearch/GIST)
  - Mechanism as I understand it **[M]**: the target population (e.g. all EHR patients with the condition) is profiled on the traits named in the criteria (e.g. HbA1c, BMI, age); sGIST for one trait = share of target patients whose value falls in the trial's allowed range, weighted to correct for EHR sampling; mGIST combines all quantitative criteria jointly (so correlation between traits is accounted for) with trait weights.
- **GIST 2.0 applied to 1,691 type 2 diabetes trials**: Sen A, Goldstein A, Chakrabarti S, Shang N, Kang T, Yaman A, Ryan PB, Weng C. "The representativeness of eligible patients in type 2 diabetes trials: a case study using GIST 2.0." *JAMIA* 2018;25(3):239-247. "869 of 1691 trials (51.4%) had representativeness below 5%." **[A]** — [researchr record](https://researchr.org/publication/SenGCSKYRW18); [VU record](https://research.vu.nl/en/publications/the-representativeness-of-eligible-patients-in-type-2-diabetes-tr/)
- **GIST 2.0 validity signal**: lower GIST 2.0 scores correlated with more adverse events across 16 sepsis trials' ClinicalTrials.gov results sections (weighted correlation 0.825 for total AEs, 0.709 for serious AEs, P<0.01). **[A]** — [IBM Research record](https://research.ibm.com/publications/correlating-eligibility-criteria-generalizability-and-adverse-events-using-big-data-for-patients-and-clinical-trials); [PMC5266625](https://pmc.ncbi.nlm.nih.gov/articles/PMC5266625)
- **Rogers et al. 2021 (Table-1-style comparison)**: Rogers JR, Hripcsak G, Cheung YK, Weng C. "Clinical comparison between trial participants and potentially eligible patients using electronic health record data: a generalizability assessment method." *J Biomed Inform* 2021;119:103822 (PubMed 34044156). Method: apply each trial's eligibility criteria to EHR, split into two mutually exclusive groups (actual trial participants per enrollment data vs remaining "potentially eligible" patients), compare baseline clinical characteristics while controlling for clinical setting and recruitment period. Results across 3 trials: in two, not all differences undermined generalizability and some potentially-eligible subsets resembled participants; in the third, a lack of generalizability appeared, possibly due to small sample size or site recruitment strategy. Limitations: scalability, EHR data quality, no patient perspective. **[A]** (abstract only; full text blocked by PMC captcha) — [PubMed 34044156](https://pubmed.ncbi.nlm.nih.gov/34044156/)
- **He et al. 2020 review**: He Z, Tang X, Yang X, Guo Y, George TJ, Charness N, Quan Hem KB, Hogan W, Bian J. "Clinical Trial Generalizability Assessment in the Big Data Era: A Review." *Clin Transl Sci* 2020;13(4):675-684. doi:10.1111/cts.12764 (PMC7359942). 187 articles reviewed; taxonomy by data availability, result outputs and populations of interest; "fewer than 30% of studies reported positive generalizability results"; fewer than 40% assessed *a priori* generalizability; informatics tools lacking -> open-source tool ctGATE. **[A]** — [PMC7359942](https://pmc.ncbi.nlm.nih.gov/articles/PMC7359942); [DOAJ](https://doaj.org/article/d73d168147b2477886255cb34342559f); [ctGATE](https://ctgate.cci.fsu.edu/about/)
- A JAMIA Open paper ("Quantifying representativeness in randomized clinical trials using machine learning fairness metrics") uses GIST 2.0 as a comparison point. **[A]** — [PMC8460438](https://pmc.ncbi.nlm.nih.gov/articles/PMC8460438)

### Inferences
- GIST/mGIST answer "what fraction of my real-world population would this paper's criteria admit?" This is directly reusable for the thesis as a **population-overlap score**: if the researcher's dataset can evaluate the paper's eligibility criteria (age range, required diagnosis, excluded conditions, required treatment), the share of dataset patients passing the criteria is an sGIST/mGIST-like number. A low value warns that the paper's Table 1 describes a small, selected corner of the dataset.
- But GIST only measures coverage on criterion traits; it says nothing about non-criterion rows (race, cholesterol). Rogers et al. 2021 is the closer methodological analogue to the thesis (compare baseline characteristics of a published population against EHR patients meeting the same criteria).

### Gaps
- Could not open GIST 2.0 full text (PMC captcha / Europe PMC 500 error), so exact formulas, weighting and per-trial mGIST values are not verified here.
- Did not find the specific numeric results (SMDs) of Rogers et al. 2021.

---

## Q2. Studies comparing trial baseline characteristics with real-world/EHR cohorts; which variables differ, by how much

### Takeaway
Shares of real-world patients eligible for landmark trials are typically 25-75% for heart failure (depending on literal vs pragmatic criteria and the denominator) and ~8% of US adults for SPRINT. Averitt et al. 2020 showed that even after applying trial criteria in an EHR, standardized differences vs the trial's Table 1 remained large (up to |0.9|), and the largest residual differences were often in rows *not* named in the criteria (race/ethnicity, cholesterol, concomitant drug use), reflecting the institution's case-mix and care setting.

### Cited Findings
**Averitt et al. 2020 (core source)** **[V]** — Averitt AJ, Weng C, Ryan P, Perotte A. "Translating evidence into practice: eligibility criteria fail to eliminate clinically significant differences between real-world and study populations." *npj Digit Med* 2020;3:67. doi:10.1038/s41746-020-0277-8 (PMC7214444) — [Europe PMC full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7214444/fullTextXML); [Crossref](https://api.crossref.org/works/10.1038%2FS41746-020-0277-8)
- 4 RCTs: sitagliptin vs glimepiride in elderly T2D (NCT01189890); PROVE-IT (atorvastatin vs pravastatin, acute coronary syndrome); RENAAL (losartan vs placebo, diabetic nephropathy); ACCOMPLISH (benazepril-amlodipine vs benazepril-HCTZ, systolic hypertension).
- EHR: Columbia University Irving Medical Center data warehouse in OHDSI/OMOP CDM; mostly emergency and inpatient visits plus some teaching-clinic outpatient visits.
- Two cohorts per trial: "Indication Only" and "Indication + Eligibility Criteria"; hard criteria operationalized as ATLAS concept sets with physician review; soft criteria largely avoided; no clinical notes.
- Metric: Δ_RCT = standardized difference in means for continuous variables, percentage-point difference for discrete variables. No explicit SMD threshold (0.1/0.2) stated; no aggregate count of differing variables reported.
- Cohort shrinkage on applying criteria: RENAAL 3,818 -> 72; ACCOMPLISH 36,854 -> 4,198; sitagliptin 5,942 -> 3,056.
- Effect of applying criteria, examples (Δ before -> after):
  - ACCOMPLISH: age >=65 improved (-0.451 -> -0.063) [age is a criterion variable]; White race worsened (-0.595 -> -0.729); Hispanic worsened (0.230 -> 0.310); >=3 prior antihypertensives overshot (-0.314 -> +0.397).
  - RENAAL: neuropathy worsened (-0.312 -> -0.399); Hispanic worsened (0.179 -> 0.234); diastolic BP improved modestly (-0.796 -> -0.741).
  - PROVE-IT: race nearly unchanged (0.611 -> 0.604); STEMI worsened (-0.028 -> 0.163).
  - Sitagliptin: HbA1c and BMI closer to trial [criterion-related variables]; years since diabetes diagnosis worsened (-0.549 -> -0.668).
- Largest residual differences in the restricted cohorts: RENAAL total cholesterol (-0.908), RENAAL antihypertensive drug use (-0.893), RENAAL LDL (-0.837), ACCOMPLISH White race (-0.729).
- Quotes: "eligibility criteria may be insufficient for identifying the applicable real-world population"; "Our results show fundamental differences between the RCT population and our observational cohorts"; "Indication + Eligibility Criteria patients differed significantly from the trial in regards to all baseline characteristics" (I could not confirm from the extract which trial this sentence refers to; treat as trial-specific). Sitagliptin and PROVE-IT showed least impact from criteria; ACCOMPLISH and RENAAL more variance, some features improving and others worsening.

**SPRINT vs NHANES** **[A]** — Bress AP, Tanner RM, Hess R, Colantonio LD, Shimbo D, Muntner P. "Generalizability of SPRINT Results to the U.S. Adult Population." *J Am Coll Cardiol* 2016;67(5):463-472 (published online Nov 2015; PubMed 26562046; PMC5237387). NHANES 2007-2012: ~7.6% of US adults (~16.8 million) met SPRINT eligibility; 16.7% (8.2 million) of adults with treated hypertension; 51.0% of eligible adults (~8.6 million) were not treated for hypertension. Eligibility applied by a multistep algorithm (age, BP, high CV risk; exclusions such as diabetes, prior stroke). (Author list [M].) — [PubMed 26562046](https://www.pubmed.gov/26562046/); [PMC5237387](https://pmc.ncbi.nlm.nih.gov/articles/PMC5237387); [Utah press release](https://healthcare.utah.edu/press-releases/2015/11/how-low-go-blood-pressure-lower-target-could-affect-millions-of-americans)
- A 2016 JAHA follow-up: 7.5% of US adults <50 with SBP >=130 met the other SPRINT criteria, and 25.4% of those with diabetes did. **[A]** (search snippet only) — [PMC5015392](https://pmc.ncbi.nlm.nih.gov/articles/PMC5015392)

**Heart failure: real-world eligibility for landmark HFrEF trials**
- Swedish HF Registry, sacubitril/valsartan (PARADIGM-HF criteria) **[V]** — Simpson J, Benson L, Jhund PS, Dahlström U, McMurray JJV, Lund LH. "'Real World' Eligibility for Sacubitril/Valsartan in Unselected Heart Failure Patients: Data from the Swedish Heart Failure Registry." *Cardiovasc Drugs Ther* 2019;33(3):315-322. doi:10.1007/s10557-019-06873-1 — [PMC6538576](https://pmc.ncbi.nlm.nih.gov/articles/PMC6538576/)
  - Abstract: "Between 34 and 76% of symptomatic patients with HF-REF in a 'real world' population are eligible." Scenario 1 (any ACEi/ARB dose, n=12,866): 74% eligible among complete-data patients; scenario 2 (>=10 mg enalapril-eq): 75.5% of complete-data, 58.9% of all; scenario 3 (>=20 mg): 77.4% of complete-data, 42.3% of all (imputed: 52.4% and 34.7%).
  - Reasons for ineligibility (scenario 2): low natriuretic peptide 14.9%, low SBP 7.9%, low eGFR 1.8%, high potassium 1.4%. "The most common reason for ineligibility was a low natriuretic peptide level."
  - Eligible vs non-eligible (scenario 2, n=2,340 vs 759): NT-proBNP median 2,290 vs 451 pg/ml; BNP 625 vs 93; SBP 126.4 vs 114.9 mmHg (these are criterion variables); but also non-criterion rows: age 69.8 vs 65.2; atrial fibrillation/flutter 50.0% vs 34.7%; hypertension 48.0% vs 38.7%; valvular disease 17.0% vs 10.6%; HF duration >=6 months 51.1% vs 61.9%; creatinine 97.0 vs 102.7 µmol/l; potassium 4.25 vs 4.31 mmol/l.
  - **(my calc)** SMDs for the binary non-criterion rows: AF ≈ 0.31; hypertension ≈ 0.19; valvular disease ≈ 0.19; HF duration ≈ -0.22. Potassium (a criterion variable with a cutoff at 5.2) barely differed — a cutoff only distorts a row if many patients sit beyond it.
- Swedish registry, across EF spectrum **[A]**: 81% had EF<50%; 63% eligible for sacubitril/valsartan by pragmatic criteria vs 32% by literal trial criteria. — [PMC7984286](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7984286/)
- Japanese WET-HF registry (1,295 HFrEF) **[A]**: ~62% met PARADIGM-HF/DAPA-HF criteria, ~35% met SHIFT criteria. — [PubMed 35421518](https://pubmed.ncbi.nlm.nih.gov/35421518)
- Medellín, Colombia clinic (446 HFrEF) **[A]**: 26.7% eligible for DAPA-HF, 25.1% for PARADIGM-HF. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0146280623006102)
- Sahlgrenska outpatient clinic (HFrEF n=2,165) **[A]**: 30% fully and 44% partially compatible with PARADIGM-HF criteria. — [J Cardiovasc Med](https://www.ovid.com/jnls/jcardiovascularmedicine/abstract/10.2459/jcm.0000000000000889~the-eligible-population-of-the-paradigm-hf-trial-in-a?redirectionsource=fulltextview)
- Umeå, Sweden **[A]**: 52% of HFrEF patients eligible for DAPA-HF, 39% for EMPEROR-Reduced; as a share of *all* HF patients this is roughly 11-14% (denominator effect). — [DiVA PDF](https://umu.diva-portal.org/smash/get/diva2:1630310/FULLTEXT01.pdf)
- CHAMP-HF registry vs PARADIGM-HF trial participants — paper exists comparing characteristics and treatment; not read. — [PMC6220559](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6220559/)

### Inferences
- **On the advisor/"key idea" hypothesis (criterion rows distorted more than unrelated rows):** partially supported, with an important caveat.
  - Supported: rows that are themselves criteria shift most and in the predictable direction — NT-proBNP (2,290 vs 451) and SBP in the Swedish data; age moved to near zero difference once ACCOMPLISH's age criterion was applied (Averitt). Exclusion criteria force rows to ~0% (by construction).
  - Caveat 1: variables *correlated* with the criterion also shift (AF, hypertension, valvular disease shifted with SMD ~0.2-0.3 when selecting on NT-proBNP/SBP). So "unrelated" must mean clinically unrelated, not merely "not named".
  - Caveat 2 (biggest): when comparing a paper with a *different institution/setting*, the largest residual differences were often on non-criterion rows (race/ethnicity Δ≈0.6-0.7, cholesterol/LDL Δ≈0.84-0.91, concomitant drug use Δ≈0.89 in Averitt). Those differences come from setting/case-mix, not selection, and applying criteria does not remove them (sometimes worsens them).
- For the thesis: rows tied to the paper's criteria should be *expected* to deviate and be either skipped, flagged as "criterion row", or re-tested after applying the same criterion to the dataset; residual deviations on other rows are the informative signal, but in a different setting may reflect genuine population differences rather than data-quality errors. The pass rule should not assume that applying criteria makes populations comparable.
- Denominators matter enormously: "52% of HFrEF" ≈ "11-14% of all HF". A paper restricted to HFrEF vs a dataset of all HF is a narrower population even though the "disease" is the same.

### Gaps
- No source here reported a formal "criterion rows vs non-criterion rows" SMD comparison; the hypothesis has not been tested directly in any paper I found.
- Did not retrieve per-variable SMDs for SPRINT-eligible NHANES vs SPRINT participants.

---

## Q3. Trial emulation / re-creating eligibility criteria in a database — does it remove differences?

### Takeaway
Re-creating a trial's inclusion/exclusion criteria in EHR data is standard (Averitt; Rogers; HF registry studies) but does not reliably make baseline characteristics match: criteria fix the rows they constrain, leave other rows unchanged or even worse, and dramatically shrink the cohort.

### Cited Findings
- Applying criteria "did not consistently move cohorts toward the trial. Some variables improved, others worsened, and some were overcorrected"; e.g., RENAAL cohort fell from 3,818 to 72 patients and residual Δ for total cholesterol was -0.908. **[V]** — [Averitt 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7214444/fullTextXML)
- Rogers et al. 2021 control for clinical setting and recruitment period in addition to criteria, and found some "potentially eligible" subsets resembled participants in 2 of 3 trials. **[A]** — [PubMed 34044156](https://pubmed.ncbi.nlm.nih.gov/34044156/)
- Literal vs pragmatic criteria change eligibility from 32% to 63% in the same registry. **[A]** — [PMC7984286](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7984286/)
- Target trial emulation (Hernán & Robins, "Using big data to emulate a target trial when a randomized trial is not available," *Am J Epidemiol* 2016;183(8):758-764) formalizes emulating eligibility, treatment strategies, time zero etc. in observational data. **[M]** (not verified this session)

### Inferences
- Operationalization choices (literal vs pragmatic, how "excluded prior stroke" is coded, look-back windows) change eligibility by a factor of two; the thesis should log which criteria could be evaluated in the dataset and treat non-evaluable criteria as a source of expected mismatch.
- Rogers' idea of additionally matching on setting (e.g. ICU vs ward, recruitment period) maps to the thesis case of "56% in ICU": setting is a quasi-criterion and should be treated like one.

### Gaps
- Did not retrieve quantitative target-trial-emulation benchmarking studies (e.g. RCT-DUPLICATE) comparing emulated cohort Table 1 to trial Table 1.

---

## Q4. Standardized mean difference conventions (Austin 2009; 0.1 vs 0.2) and use against a published Table 1

### Takeaway
SMD is the standard sample-size-independent measure for comparing baseline characteristics between two groups; |SMD|<0.1 is the common "negligible difference" convention in propensity-score balance (attributed to Normand et al. 2001 via Austin 2009); 0.2 is Cohen's "small effect"; 0.25 is Rubin's older rule. Averitt 2020 used exactly this metric to compare an EHR cohort with a published RCT Table 1. Hayes-Larson 2019 says significance tests are not a helpful way to compare source and target populations.

### Cited Findings
- Austin PC. "Balance diagnostics for comparing the distribution of baseline covariates between treatment groups in propensity-score matched samples." *Stat Med* 2009;28(25):3083-3107. doi:10.1002/sim.3697 (PMC3472075). **[A]** — [PMC3472075](https://pmc.ncbi.nlm.nih.gov/articles/PMC3472075)
- Formulas **[M]** (standard, as given in Austin 2009): continuous d = (x̄₁ − x̄₂) / sqrt((s₁² + s₂²)/2); binary d = (p₁ − p₂) / sqrt((p₁(1−p₁) + p₂(1−p₂))/2). Austin notes the SMD, unlike significance tests, is not influenced by sample size; and that "a standardized difference of less than 0.1" has been suggested to indicate negligible difference (citing Normand et al. 2001). **[M]** — the full text could not be fetched in this session.
- A later study states 0.1 is a suitable threshold for acceptable balance, citing Austin 2009; Rubin (2001) used |SMD|<0.25 and variance ratio 0.5-2. **[A]** — search snippets via [PMC3472075](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3472075/) and [arXiv 2212.09490](https://arxiv.org/pdf/2212.09490)
- Averitt 2020 compared EHR cohorts to *reported RCT summary statistics* using standardized differences for continuous variables and percentage-point differences for discrete ones — i.e. SMD against a published Table 1 is feasible from summary data (mean, SD, %). **[V]** — [Averitt 2020](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7214444/fullTextXML)
- Hayes-Larson 2019: statistical tests are "not a helpful way" to judge differences between source and target populations; "Confounder assessment should not be based on p-values." **[V]** — [PMC6773463](https://pmc.ncbi.nlm.nih.gov/articles/PMC6773463/)

### Inferences
- **Ratio vs SMD behave differently by prevalence (my calc)**: for a rare row, 2% vs 3% gives ratio 0.67 (fails 0.85-1.15) but SMD ≈ 0.06 (passes 0.2); for a common row, 50% vs 60% gives ratio 0.83 (fails narrowly) and SMD ≈ 0.20. The thesis rule (ratio 0.85-1.15 AND SMD<0.2) is therefore dominated by the ratio for low-prevalence rows. UK Biobank example (my calc from Fry 2017): women's self-reported CVD 2.4% vs 10.3% → ratio 0.23, SMD ≈ 0.33; smoking 11% vs 20% → ratio 0.55, SMD ≈ 0.25; obesity 23.0% vs 32.2% → ratio 0.71, SMD ≈ 0.21.
- Real between-population differences in the literature (Δ 0.2-0.9 in Averitt; ~0.2-0.3 between eligible and non-eligible HF patients) are much larger than the MDPT pass band, so a failed test against a non-matching population is uninformative about data quality.

### Gaps
- Could not verify Austin 2009 wording on the 0.1 threshold directly (PMC captcha; mirror unreachable).

---

## Q5. Subgroup columns in Table 1: guidance, outcome-defined columns, choosing/combining columns

### Takeaway
Reporting guidance (STROBE, Hayes-Larson 2019) treats Table 1 columns as exposure groups (cohort/RCT/cross-sectional), case/control (case-control), or target-population columns for external validity. Hayes-Larson does **not** contain a general prohibition on outcome-stratified columns in cohort studies (contrary to the framing in the brief); its outcome warning concerns case-control designs and selection on disease. No source found gives rules for picking or combining subgroup columns as reference values; that part is interpretation.

### Cited Findings
- **Hayes-Larson 2019** **[V]** — Hayes-Larson E, Kezios KL, Mooney SJ, Lovasi G. "Who is in this study, anyway? Guidelines for a useful Table 1." *J Clin Epidemiol* 2019;114:125-132. doi:10.1016/j.jclinepi.2019.06.011 (PMC6773463) — [PMC6773463](https://pmc.ncbi.nlm.nih.gov/articles/PMC6773463/)
  - Default columns = exposure groups for cohort, RCT and cross-sectional studies: "Stratifying by exposure allows assessment of potential confounding."
  - Case-control: stratify by case/control status; "a total column is no longer appropriate as the controls represent the source population."
  - Target-population columns "allow the reader to make a direct comparison between the study and target populations"; the total column "can be useful for assessing external validity."
  - Missing data: recommends showing whether the outcome is associated with selection, because "selection based on disease biases risk measures."
  - Weighting: unweighted proportions hinder judging confounding in the source population; show "unweighted N's and weighted proportions" plus weight distribution.
  - It does not directly address post-baseline variables; it recommends summarizing censoring reasons by exposure (informative censoring).
  - The fetch found no general warning against outcome-stratified columns in cohort studies. A secondary teaching source (MSU CSTAT zine, 2025) lists "don't stratify by an outcome variable" — not the paper's wording. — [CSTAT zine](https://cstat.msu.edu/sites/default/files/2025-07/CSTAT_Zine_Who_Is_In_This_Study.pdf) **[A]**
- **STROBE item 14a** **[A]**: "Give characteristics of study participants (eg demographic, clinical, social) and information on exposures and potential confounders"; readers need this to judge generalisability; for cohort studies a table with a column per exposure category; avoid significance tests and SE/CI in descriptive tables. — [EQUATOR STROBE 14a](https://resources.equator-network.org/reporting-guidelines/strobe/items/descriptive-data-participant-characteristics.html); Vandenbroucke JP et al. "STROBE: explanation and elaboration." *PLoS Med* 2007;4(10):e297 / *Epidemiology* 2007;18(6):805-835 — [PubMed 18049195](https://pubmed.ncbi.nlm.nih.gov/18049195/); [PMC2020496](https://pmc.ncbi.nlm.nih.gov/articles/PMC2020496)
- Simpson 2019 shows how big the gap between two columns of one registry can be when the split variable is selection-related (eligible vs non-eligible: NT-proBNP 2,290 vs 451; AF 50% vs 35%). **[V]** — [PMC6538576](https://pmc.ncbi.nlm.nih.gov/articles/PMC6538576/)

### Inferences (thesis; not stated by sources)
- **Total column first.** Per Hayes-Larson, the total column represents the study sample for external validity; it is the natural reference unless a subgroup column matches the researcher's population better.
- **Outcome-defined columns (survived/deceased, COVID +/-, readmitted):** each column alone is selected on the outcome, so it is not a population a dataset should reproduce (a survivors column under-represents sicker patients). If the paper gives n per column, the full-population value can be reconstructed as an n-weighted average (p_total = Σ nₖpₖ / Σ nₖ; for means likewise; the pooled SD needs the between-group term). Use the reconstructed total, not either column. A single outcome column would only be a valid reference if the researcher's dataset is selected the same way (e.g. a dataset of survivors only).
- **Exposure/setting columns (ICU vs ward, CKD vs no CKD, "core cohort without CKD/HF"):** choose the column whose definition matches the researcher's population (an ICU column for an ICU dataset). This is equivalent to applying the column's defining criterion; rows tied to that criterion (CKD row = 0% in "without CKD") are then criterion rows and should be skipped or tested after applying the same filter.
- **Clusters (data-driven subgroups):** columns are defined post hoc by the variables themselves, so each column is selected on the rows; only the reconstructed total is a population reference.
- **Train/test splits:** should be random splits of one population; both columns and the total are valid references, and differences between them are themselves a check of the paper.
- **Case-control papers:** per Hayes-Larson, controls (not the total) represent the source population.

### Gaps
- Found no peer-reviewed methodological source on choosing or pooling Table-1 subgroup columns as external reference values; the rules above are inference.
- Did not verify whether STROBE E&E text explicitly discourages outcome-stratified Table 1 in cohort studies.

---

## Q6. Healthy-volunteer and selection effects (UK Biobank vs general population)

### Takeaway
Even a population-based cohort of the "same" population can differ a lot: UK Biobank (5.45% participation) had about half the smoking, a quarter to a half of the self-reported CVD, and 46-56% lower mortality at ages 70-74 than the general UK population. Fry et al. argue prevalence/incidence do not generalize, while exposure-disease associations may.

### Cited Findings
**Fry et al. 2017** **[V]** — Fry A, Littlejohns TJ, Sudlow C, Doherty N, Adamska L, Sprosen T, Collins R, Allen NE. "Comparison of Sociodemographic and Health-Related Characteristics of UK Biobank Participants With Those of the General Population." *Am J Epidemiol* 2017;186(9):1026-1034. doi:10.1093/aje/kwx246 (PMC5860371) (author list/volume [M]) — [PMC5860371](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860371/); [PubMed 28641372](https://pubmed.ncbi.nlm.nih.gov/28641372/)
- 503,317 of 9,238,453 invited (5.45%) recruited 2006-2010; participation 6.4% women vs 5.1% men; 9% at ≥60 vs 3% at 40-44; 8.3% in least deprived vs 3.1% in most deprived areas.
- Age 45-54, UK Biobank vs general population: obesity men 25.6% vs 31.5%, women 23.0% vs 32.2%; current smoking men 15% vs 22%, women 11% vs 20%; daily alcohol men 21.2% vs 24%, women 14.5% vs 16%; self-reported CVD men 4.6% vs 10.9%, women 2.4% vs 10.3%.
- Age 70-74: all-cause mortality 46.2% lower (men) and 55.5% lower (women); total cancer incidence 11.8% lower (men) and 18.1% lower (women). These are age-specific, not age-standardized.
- "UK Biobank is not representative of the sampling population; there is evidence of a 'healthy volunteer' selection bias"; "valid assessment of exposure-disease relationships may be widely generalizable and does not require participants to be representative of the population at large."

### Inferences
- Selection-by-participation alone produces ratios of 0.23-0.71 on common Table-1 rows (my calc above), far outside 0.85-1.15. A synthetic general population (e.g. Synthea) versus a volunteer cohort should be expected to fail many rows for population reasons, not data-quality reasons.
- Fry's distinction supports a design choice for the thesis: Table-1 *prevalence* tests are only meaningful when populations match; if they do not, the system should either down-weight/skip the paper or prefer tests on relationships rather than marginal prevalences.

### Gaps
- Did not collect comparable "same disease, different setting" numbers (e.g. HF registry vs HF trial SMDs from CHAMP-HF vs PARADIGM-HF) beyond the sources above.
