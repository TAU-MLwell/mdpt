# Judging population fit and tolerating population differences: GRADE indirectness, PICO eligibility, rater reliability, applicability frameworks, and heterogeneity in meta-analysis

How to read the markers:
- **[V]** means I checked the claim online in this session (abstract, full text, or official page).
- **[K]** means the claim comes from my prior knowledge of a well-known source and I did not re-check it online in this session. Check these before citing them in the thesis.

Each question has "Cited Findings" (what the sources say) and "Inferences" (my interpretation for the Table-1 reference system). Keep the two apart when writing.

---

## Q1. How does GRADE define and rate population indirectness, and are there operational criteria?

### Takeaway
GRADE defines population indirectness as a gap between the target PICO (population, intervention, comparison, outcome) and the PICO of the studies. The rating is a judgement: do not rate down, rate down one level, or in extreme cases rate down two. The test is whether the effect would *plausibly differ* between the study population and the target population. GRADE gives no numeric or checklist-style criteria, and it says openly that its value is transparency, not reproducibility. The newest Core GRADE work (BMJ 2025; J Clin Epidemiol 2026) adds a decision algorithm, but it still rests on the same "would the effect differ substantially?" judgement.

### Cited Findings
- **Original GRADE paper.** Guyatt GH, Oxman AD, Kunz R, Woodcock J, Brozek J, Helfand M, et al. "GRADE guidelines: 8. Rating the quality of evidence—indirectness." *J Clin Epidemiol* 2011;64(12):1303–1310. doi:10.1016/j.jclinepi.2011.04.014. [V: bibliographic record and abstract] — [LSHTM repository](https://researchonline.lshtm.ac.uk/id/eprint/60495); [McMaster record](https://experts.mcmaster.ca/scholarly-works/888755)
  - It names four sources of indirectness: differences in the patient population (which GRADE also calls "applicability"), differences in the intervention, surrogate rather than patient-important outcomes, and indirect comparisons between interventions never tested head to head. [V] — [Plymouth record](https://researchportal.plymouth.ac.uk/en/publications/grade-guidelines-8-rating-the-quality-of-evidence-indirectness/)
  - Population and intervention differences matter when biological or social factors make substantially different effect sizes plausible. The abstract says such evidence is rated down "one or two levels depending on the extent of differences" between populations and co-interventions. [V: abstract-level text in repository records; full text not read] — [LSHTM repository](https://researchonline.lshtm.ac.uk/id/eprint/60495)
- **GRADE Handbook (official GRADEpro guidance), section 5.2.3 "Indirectness".** Schünemann H, Brożek J, Guyatt G, Oxman A (eds). *GRADE Handbook*, updated 2013. [V] — [GRADE Handbook](https://gdt.gradepro.org/app/handbook/handbook.html)
  - Verbatim: "The effect on overall quality of evidence will vary depending on how different the study populations are, as a result quality may not decrease, decrease by a one level or decrease by two levels in extreme cases." [V]
  - Guideline panels "should consider the extent to which they are uncertain about the applicability of the evidence to their relevant question and downgrade the quality rating by one or even two levels." [V]
  - Example: antiviral evidence from seasonal influenza applied to avian influenza was rated down two levels, from high to low, for indirectness. Non-human (animal) evidence is "in general" rated down two levels. [V]
  - "Directness is judged by the users of evidence tables." [V]
  - On reproducibility, GRADE's own position: "the great merit of GRADE is not that it ensures reproducible judgments but that it requires explicit judgment that is made transparent to users." [V, section 1.1]
  - I found no numeric threshold in the part of the indirectness section I could read, such as "rate down if fewer than X% of participants are in the target population". [V; the fetch was cut off partway through section 5.2.3]
- **Core GRADE (2025).** Guyatt G, et al. "Core GRADE 5: rating certainty of evidence—assessing indirectness." *BMJ* 2025;389:e083865. [V: abstract and record] — [Plymouth record](https://researchportal.plymouth.ac.uk/en/publications/core-grade-5-rating-certainty-of-evidenceassessing-indirectness/); [McMaster record](https://experts.mcmaster.ca/display/publication3584132)
  - Indirectness is a gap between the target PICO and the best available evidence. When target and study PICOs "differ substantially", users "may rate down". Reviewers judge whether effect sizes would likely differ across the populations, and the more likely a substantial difference is, the more advisable it is to rate down. [V: abstract]
  - It stresses that guideline developers must specify the target PICO carefully, including the population. [V: abstract]
- **Core GRADE decision algorithm (2026).** Guyatt G, Eachempati P, Hultcrantz M, Montori V, Vandvik PO, Iorio A, Agoritsas T. "A decision algorithm for assessing indirectness in core GRADE." *J Clin Epidemiol* 2026;190:112099. doi:10.1016/j.jclinepi.2025.112099. [V: the paper exists, with authors, volume and DOI; I could not read the content] — [McMaster record](https://experts.mcmaster.ca/scholarly-works/3829146)
- **Cochrane Handbook, chapter 14.** Schünemann HJ, Higgins JPT, Vist GE, et al. "Chapter 14: Completing 'Summary of findings' tables and grading the certainty of the evidence." *Cochrane Handbook* v6.x. It lists indirectness as one of the five GRADE domains for rating down. [K] — [Cochrane Handbook](https://training.cochrane.org/handbook)

### Inferences
- GRADE asks a question about *effects*: would the treatment effect differ? The thesis asks a question about *descriptive values*: would the prevalence of diabetes differ? The GRADE logic still carries over: rate the paper as a less direct reference when the difference in population is likely to change the value. For baseline prevalences, almost any difference in setting or age changes the value, so population indirectness will bite harder for Table-1 references than it does for relative treatment effects. GRADE assumes relative effects are fairly stable across populations, and prevalences are not.
- The three GRADE levels (not serious / serious = minus one / very serious = minus two) map naturally onto a three-level fit label for each paper: direct, partially indirect, indirect. Rather than a yes/no rejection, the label could widen the tolerance or lower the weight of the paper's values.
- GRADE says its judgements are not meant to be reproducible, only explicit. So a system that records *why* it reached a fit label (which PICO elements differ, and by how much) follows accepted practice even when two labellers disagree.

### Gaps
- I could not read the full text of GRADE 8 (2011) or the 2026 decision algorithm, so I cannot quote the exact steps of the algorithm.
- The labels "direct / partially indirect / indirect" (sometimes "partially applicable") are, to my knowledge, used in NICE guideline methods and in some GRADE tables. I did not find them in the GRADE Handbook text I read, and I did not verify a source for them.
- I found no GRADE paper titled "partial indirectness" by Schünemann et al. The GRADE treatment of mixed populations is under Q2 below (Cochrane Handbook chapter 3).

---

## Q2. How do systematic reviews handle studies whose population only partly matches? Is there an "80% rule"?

### Takeaway
The Cochrane Handbook (chapter 3, section 3.2.1) gives three main ways to handle such studies:
1. Use separate data for the eligible participants when the study reports it.
2. Otherwise apply a proportion rule that the review fixes in advance.
3. As a fallback, a looser "majority of participants" rule.

The Handbook mentions "more than 80%" only as an example of an **arbitrary** rule that often cannot be applied, because studies seldom report the needed detail. It also says a "majority" rule "may be sufficient". MECIR (Cochrane's conduct standards) requires reviews to state in advance how mixed-population studies will be handled. So the 80% figure is common practice, but it is not a Cochrane recommendation.

### Cited Findings
- **The chapter.** McKenzie JE, Brennan SE, Ryan RE, Thomson HJ, Johnston RV, Thomas J. "Chapter 3: Defining the criteria for including studies and how they will be grouped for the synthesis." In: Higgins JPT, Thomas J, Chandler J, Cumpston M, Li T, Page MJ, Welch VA (eds). *Cochrane Handbook for Systematic Reviews of Interventions* version 6.5. Cochrane, 2024. [V] — [Cochrane Handbook ch. 3](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-03)
  - "Sometimes a study includes some 'eligible' participants and some 'ineligible' participants, for example when an age cut-off is used in the review's eligibility criteria." [V, section 3.2.1 / MECIR C6]
  - Exclusion applies "unless the study reports separate data from the eligible section of the population". In other words, use the subgroup data if it is reported. [V, section 3.2.1]
  - "Arbitrary rules (such as including a study if more than 80% of the participants are under 16) will not be practical if detailed information is not available from the study. A less stringent rule, such as 'the majority of participants are under 16' may be sufficient." [V, section 3.2.1]
  - Excluding mixed studies is weighed against "concerns about reduced applicability". [V, section 3.2.1]
  - When specifying participants, the review should consider "setting, diagnosis or definition of condition and demographic factors." [V, MECIR C5]
- **MECIR standard C6** (rated "highly desirable", not mandatory): if data from the eligible participants cannot be retrieved, the review should pre-specify a mechanism for handling the study. [V] — [MECIR C5–C13](https://www.cochrane.org/authors/handbooks-and-manuals/mecir-manual/standards-conduct-new-cochrane-intervention-reviews-c1-c75/developing-protocol-review-c1-c23/setting-eligibility-criteria-including-studies-review-c5-c13)

### Inferences
- The three steps map directly onto the thesis problem:
  1. **Subgroup data.** If the paper reports Table 1 split by the relevant subgroup (for example an ICU column), use that column as the reference instead of the overall column.
  2. **Pre-specified proportion rule.** Example: "the paper's population is acceptable if at least X% matches on the disease, setting and age criteria." X must be fixed before looking at any results, and the thesis must say it is a convention. Cochrane itself calls 80% arbitrary.
  3. **Majority rule (>50%).** The 56%-ICU example passes a majority rule and fails an 80% rule. The choice between the two is a declared convention, not an evidence-based cut-off. This matches Tatem 2017's point about the ±15% tolerance (no evidence-based precedent).
- Applying the rule requires an overlap share to be extracted from the paper. That is itself a Table-1 value (for example "% ICU"), so the system can calculate overlap mechanically instead of asking an LLM for a holistic "similar?" verdict. This would likely reduce the LLM instability the project has seen.
- A further step with methodological support (see Q5): treat partial overlap as a mixture. If 56% are ICU patients, the expected prevalence in the paper is roughly 0.56 × (ICU prevalence) + 0.44 × (non-ICU prevalence). Partial overlap then widens the expected range instead of forcing a yes/no decision.

### Gaps
- I did not find a named methods paper that *recommends* 80% as the standard threshold. Many individual reviews use 70%, 75% or 80%, but I did not verify any specific review's wording in this session.
- I did not check the JBI or AHRQ EPC manuals for their own mixed-population rules.

---

## Q3. How reliably do humans make GRADE indirectness and eligibility judgements? Numbers.

### Takeaway
GRADE ratings reach moderate reliability for two raters, about 0.66–0.72. The item "are the study populations applicable to the target population?" is the *least* reliable item tested: kappa was below chance in a checklist study. Raw agreement on directness is often high only because raters mark nearly everything "direct", which also makes kappa impossible to compute. Full-text eligibility screening reaches kappa of about 0.77 on average, with wide spread between teams. Reliability improves with more raters and with criteria fixed in advance, not with consensus discussion alone.

### Cited Findings
- **Population applicability is the weakest item.** Meader N, King K, Llewellyn A, Norman G, Brown J, Rodgers M, Moe-Byrne T, Higgins JPT, Sowden A, Stewart G. "A checklist designed to aid consistency and reproducibility of GRADE assessments: development and pilot validation." *Syst Rev* 2014;3:82. doi:10.1186/2046-4053-3-82. [V] — [PMC4124503](https://pmc.ncbi.nlm.nih.gov/articles/PMC4124503/)
  - Two reviewers independently assessed 29 meta-analyses of RCTs, and agreement was measured with weighted kappa. [V]

    | Indirectness item | Agreement |
    |---|---|
    | "Populations in included studies applicable to target population" | below chance (poor) |
    | Interventions applicable to target intervention | below chance (poor) |
    | Outcome not a surrogate | kappa = 1 |
    | Direct comparisons used | kappa = 1 |
    | Outcome timeframe sufficient | kappa = 0.47 (moderate) |

    Overall, 70% of checklist items reached substantial agreement or better. [V]
  - The authors' explanation: "considerable judgement is needed when considering the applicability with regard to populations and interventions". Also, "there may have been a lack of clarity about the target population and intervention" because the reviews were broad, and the reviewers could not discuss criteria or consult experts. [V]
- **GRADE domains in three real reviews.** Hartling L, Fernandes RM, Seida J, Vandermeer B, Dryden DM. "From the trenches: a cross-sectional study applying the GRADE tool in systematic reviews of healthcare interventions." *PLoS One* 2012;7(4):e34697. doi:10.1371/journal.pone.0034697. [V] — [PMC3320617](https://pmc.ncbi.nlm.nih.gov/articles/PMC3320617/)
  - Three reviews covering 29 comparisons and 12 outcomes. [V]

    | Domain | Case 1 | Case 2 | Case 3 |
    |---|---|---|---|
    | Directness | 41% agreement (kappa not computable: "one rater assessed all items as direct") | 100% agreement | 100% agreement |
    | Risk of bias | kappa 0.41 | 33% agreement | kappa 0.06 |
    | Precision | kappa 0.18 | kappa 0.19 | kappa 0.21 |
    | Overall quality | kappa 0.44 | 58% agreement | kappa 0.18 |

    [V]
  - Judging directness "was somewhat context-specific". The authors suggest settling these decisions at the protocol stage. [V]
- **Reliability with and without GRADE.** Mustafa RA, Santesso N, Brozek J, Akl EA, Walter SD, Norman G, et al. "The GRADE approach is reproducible in assessing the quality of evidence of quantitative evidence syntheses." *J Clin Epidemiol* 2013;66(7):736–742. doi:10.1016/j.jclinepi.2013.02.004. [V: abstract via repository records] — [RTI record](https://www.rti.org/publication/the-grade-approach-is-reproducible-in-assessing-the-quality-of-evidence-of-quantitative-evidence-syntheses); [U. Chile record](https://repositorio.uchile.cl/handle/2250/123518?show=full)
  - Inter-rater reliability for two individual raters, using a generalizability-theory coefficient rather than kappa: [V]

    | Raters | Without GRADE | With GRADE (95% CI) |
    |---|---|---|
    | Students | 0.31 | 0.66 (0.56–0.75) |
    | GRADE Working Group members | 0.27 | 0.72 (0.61–0.79) |

  - Reliability rose with more raters: about 0.80 (students) / 0.74 (Working Group) with three raters, and 0.84 / 0.79 with four. Consensus rating did *not* improve reliability. [V: abstract]
  - Mustafa 2013 reports overall quality-of-evidence ratings only, not reliability for the indirectness domain alone. [V: abstract; full text not read]
- **Eligibility screening.** Hanegraaf P, Wondimu A, Mosselman JJ, de Jong R, Abogunrin S, Queiros L, Lane M, Postma MJ, Boersma C, van der Schans J. "Inter-reviewer reliability of human literature reviewing and implications for the introduction of machine-assisted systematic reviews: a mixed-methods review." *BMJ Open* 2024;14(3):e076912. doi:10.1136/bmjopen-2023-076912. [V: numbers and DOI; repository records list different subsets of the author list, so check the full author list on bmj.com] — [OU repository](https://research.ou.nl/en/publications/inter-reviewer-reliability-of-human-literature-reviewing-and-impl/); [DOAJ](https://doaj.org/article/d323c516dc934f259a2093d01e872fd0)
  - Mean Cohen's kappa: [V]

    | Stage | Mean kappa (SD, n) |
    |---|---|
    | Abstract screening | 0.82 (SD 0.11, n=12) |
    | Full-text screening | 0.77 (SD 0.18, n=14) |
    | Whole screening process | 0.86 |
    | Data extraction | 0.88 |

    45 studies were included. [V]
  - Pairs of reviewers screening trial reports at the Oxford CTSU ranged from "almost perfect" (kappa > 0.8, two pairs) through "substantial" (> 0.6, three pairs) to "moderate" (> 0.4, one pair). [V: search snippet only; I did not open the paper] — [CTSU publication page](https://www.ctsu.ox.ac.uk/publications/49540)
- **Sources of discrepancy.** A Cochrane Colloquium abstract (Keystone 2010) found variable agreement across GRADE domains, "reflecting areas where judgment is required". [V: search snippet] — [Cochrane abstract](https://abstracts.cochrane.org/2010-keystone/applying-grade-tool-systematic-reviews-inter-rater-reliability-and-sources)

### Inferences
- The project's experience (5 of 14 borderline labels changed after a fact check) fits the literature. Population applicability is the single hardest item for trained systematic reviewers, and agreement collapses most when the target population is vaguely specified. The researcher's free-text description (disease, setting, age group) is exactly such a vague target.
- Practical lessons, each backed by the sources above:
  1. Fix the operational criteria in advance, as a protocol (Hartling 2012; MECIR C6).
  2. Break "is it similar?" into separate PICO-element items: disease definition, setting, age band, and share of overlap. Meader 2014 found that concrete items such as "surrogate?" reached kappa = 1, while holistic applicability items fell below chance.
  3. Average several independent ratings rather than relying on one rater. Mustafa 2013 found reliability rises with three or four raters, while consensus discussion did not help. The same logic suggests aggregating several LLM runs or several labellers.
- A *gold* label for "similar population" is therefore partly a convention. Evaluation should report agreement (kappa) between the human labellers as the ceiling for the system, rather than treating the human labels as error-free truth.

### Gaps
- I found no study giving kappa for the population sub-element of PICO eligibility specifically, separate from overall full-text screening.
- Mustafa 2013's domain-level results (if any) for indirectness were not checked, because I could not read the full text.
- The Hartling 2012 PDF also exists in a version with different numbers for directness agreement. The search snippets conflicted (41% vs 100%). The PMC table shows 41% / 100% / 100% across the three cases, which reconciles the two.

---

## Q4. Applicability and external-validity frameworks

### Takeaway
The frameworks agree that applicability cannot be decided by comparing eligibility criteria alone. One must compare the *actual* study population (its Table 1) with the target, and consider setting, selection and clinical pathway. None of them gives a numeric similarity threshold. They are structured checklists for explicit judgement.

### Cited Findings
- **Dekkers et al. 2010.** Dekkers OM, von Elm E, Algra A, Romijn JA, Vandenbroucke JP. "How to assess the external validity of therapeutic trials: a conceptual approach." *Int J Epidemiol* 2010;39(1):89–94. doi:10.1093/ije/dyp174. [V: abstract-level] — [Bern repository PDF](https://boris.unibe.ch/66/1/Dekkers%20IntJEpidemiology%202010.pdf); [RERO record](https://doc.rero.ch/record/290930?ln=en)
  - "Judging the external validity of study results cannot be done by applying given eligibility criteria to a single target population." [V]
  - It proposes a three-way approach for specified target populations. Point (i): "The study population might not be representative for the eligibility criteria that were intended." [V]
  - It separates external validity (generalising to the population the eligibility criteria define) from applicability (to other populations, for example in daily practice). [V: search summary]
  - Rothwell's commentary in the same issue (pp. 94–96) questions whether conceptual or pragmatic groupings of external-validity determinants are better. [V]
- **Rothwell 2005.** Rothwell PM. "External validity of randomised controlled trials: 'to whom do the results of this trial apply?'" *Lancet* 2005;365(9453):82–93. doi:10.1016/S0140-6736(04)17670-8. [K]
  - It lists the factors that limit external validity: setting (country, health system, centre selection), selection of patients (eligibility, run-in, exclusions), patient characteristics differing from routine practice, differences in trial protocol versus routine practice, outcome measures and follow-up, and adverse effects. [K]
  - It argues that the baseline characteristics table alone is often insufficient to judge representativeness. [K]
- **PRECIS-2.** Loudon K, Treweek S, Sullivan F, Donnan P, Thorpe KE, Zwarenstein M. "The PRECIS-2 tool: designing trials that are fit for purpose." *BMJ* 2015;350:h2147. doi:10.1136/bmj.h2147. [K]
  - Nine domains, each rated 1 (very explanatory) to 5 (very pragmatic). The domains are eligibility, recruitment, setting, organisation, flexibility of delivery, flexibility of adherence, follow-up, primary outcome and primary analysis. [K]
  - The "eligibility" and "setting" domains ask how similar participants and settings are to usual care. [K]
- **RE-AIM.** Glasgow RE, Vogt TM, Boles SM. "Evaluating the public health impact of health promotion interventions: the RE-AIM framework." *Am J Public Health* 1999;89(9):1322–1327. doi:10.2105/AJPH.89.9.1322. [K]
  - Its "Reach" dimension is the proportion and representativeness of individuals who take part, compared with the target population. [K]
- **A related trial-applicability paper**, found in search but not read: Zwarenstein M, Treweek S, et al. "Making trials matter: pragmatic and explanatory trials and the problem of applicability." *Trials* 2009;10:37. [V: existence only] — [PMC2700087](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2700087/)

### Inferences
- Dekkers' main point supports the system's design: compare the paper's *observed* Table-1 population, not just its stated eligibility criteria, with the researcher's population. The paper's own Table 1 rows (age distribution, % ICU, % female) are the evidence for or against fit.
- Rothwell's and PRECIS-2's domains (setting/health system, recruitment/selection, eligibility, patient characteristics) are a ready-made, cited list of dimensions for a fit checklist. They extend the three free-text fields (disease, setting, age) with country/health system and selection path, for example a referral centre versus the general population.

### Gaps
- I did not verify Rothwell 2005, PRECIS-2 or RE-AIM online in this session. Their content is standard and well known, but the [K] details should be checked before quoting.
- I did not search for applicability tools aimed specifically at *local population* decisions (for example in HTA transferability: the EUnetHTA adaptation toolkit, or the Welte 2004 transferability checklist). These may be worth a short follow-up.

---

## Q5. How does meta-analysis handle population differences, and what does that imply for a fixed tolerance?

### Takeaway
Meta-analysis does not discard studies whose populations differ. It models the differences:
- with a between-study variance (tau²), summarised by I²;
- with a **prediction interval**, the expected range of the true value in a *new* comparable setting;
- with meta-regression on population characteristics (case-mix).

For prevalence, which is what Table-1 rows mostly are, between-study heterogeneity is extreme. The median I² was 96.9% across 134 prevalence meta-analyses, and 76% had I² above 90%. Methodologists recommend describing the expected *range* with prediction intervals rather than relying on I². So a fixed ±15% ratio band will be narrower than the real spread between legitimately "similar" populations for many variables, and its width bears no relation to the sample size or the variable.

### Cited Findings
- **Prediction intervals.** Higgins JPT, Thompson SG, Spiegelhalter DJ. "A re-evaluation of random-effects meta-analysis." *J R Stat Soc Ser A* 2009;172(1):137–159. doi:10.1111/j.1467-985X.2008.00552.x. [K]
  - It introduces the prediction interval for the effect in a new study. The approximate 95% interval is mu ± t(k−2) × sqrt(tau² + SE(mu)²), where mu is the pooled mean, k the number of studies and SE(mu) the standard error of the pooled mean. [K]
  - It argues that the predictive distribution, not the mean alone, is the relevant summary when effects vary. [K]
- **IntHout et al. 2016.** IntHout J, Ioannidis JPA, Rovers MM, Goeman JJ. "Plea for routinely presenting prediction intervals in meta-analysis." *BMJ Open* 2016;6(7):e010247. doi:10.1136/bmjopen-2015-010247. [V] — [PMC4947751](https://pmc.ncbi.nlm.nih.gov/articles/PMC4947751); [Cochrane 2015 abstract](https://abstracts.cochrane.org/2015-vienna/prediction-intervals-should-be-routinely-reported-meta-analyses)
  - The sample was the first meta-analysis from each Cochrane intervention review, 2009–2013: 2009 dichotomous-outcome and 1254 continuous-outcome meta-analyses. [V]
  - Of the 479 statistically significant random-effects meta-analyses with I² > 0, 347 (72%) had 95% prediction intervals that included the null or the opposite effect. In 20.3%, the prediction interval showed the effect could be completely opposite to the point estimate. [V]
  - Inferences from a prediction interval "are only valid for settings that are similar (exchangeable) to those on which the meta-analysis is based." [V]
- **Prevalence meta-analyses (2022).** Migliavaca CB, Stein C, Colpani V, Barker TH, Ziegelmann PK, Munn Z, Falavigna M; Prevalence Estimates Reviews—Systematic Review Methodology Group (PERSyst). "Meta-analysis of prevalence: I² statistic and how to deal with heterogeneity." *Res Synth Methods* 2022;13(3):363–367. doi:10.1002/jrsm.1547. [V: numbers; DOI from prior knowledge] — [Cochrane 2020 abstract](https://abstracts.cochrane.org/2020-abstracts/i-square-statistic-meta-analysis-prevalence-worthwhile-or-worthless); [McMaster record](https://experts.mcmaster.ca/scholarly-works/2172416)
  - Across 134 prevalence meta-analyses, the median I² was **96.9% (IQR 90.5–98.7)**. 124 (93%) had I² > 70%, and 102 (76%) had I² > 90%. [V]
  - Meta-analyses with I² > 50% included more studies (median 19) than those with I² ≤ 50% (median 9). [V]
  - Only 3 (2.2%) reported prediction intervals. [V]
  - "A high I² value is not always synonymous with high heterogeneity." Reviewers should "focus on the description of the expected range of estimates", using prediction intervals and planned sensitivity analyses. [V: abstract]
- **Prevalence reviews (2020).** Migliavaca CB, Stein C, Colpani V, Munn Z, Falavigna M, et al. "How are systematic reviews of prevalence conducted? A methodological study." *BMC Med Res Methodol* 2020;20:96. doi:10.1186/s12874-020-00975-3. [V: existence and summary figures] — [BMC PDF](https://bmcmedresmethodol.biomedcentral.com/track/pdf/10.1186/s12874-020-00975-3)
  - In 235 prevalence systematic reviews, I² was estimated in 95% of analyses, while 2% estimated a prediction interval. [V: search summary]
- **Cochrane Handbook, chapter 10.** Deeks JJ, Higgins JPT, Altman DG (eds). "Chapter 10: Analysing data and undertaking meta-analyses." In *Cochrane Handbook* v6.x. [K] — [Cochrane Handbook](https://training.cochrane.org/handbook)
  - It covers heterogeneity (tau², I² with its rough interpretation bands 0–40%, 30–60%, 50–90%, 75–100%), prediction intervals, subgroup analysis and meta-regression on study-level characteristics such as mean age or % with a condition. [K]
  - It warns that associations between a study-level average characteristic and the outcome are observational and prone to ecological bias. [K]

### Inferences
- **The core implication.** One paper's 24% diabetes is one draw from a distribution of true prevalences across "similar" populations. Two sources of variation feed the expected range for the researcher's dataset:
  1. Sampling error in the paper and in the dataset (binomial; small papers mean wide intervals).
  2. Between-population variation (tau). For prevalence, this usually dominates, which is what an I² near 97% means.

  A fixed ±15% ratio ignores both. For 24%, ±15% is about 20.4–27.6%. That may be too strict for a small paper or a variable with large between-site variation, and too lax for a very stable variable.
- **Illustration (my own arithmetic, not from a source).** Suppose the spread of true prevalences across similar populations has tau = 0.5 on the logit scale. Then a 95% prediction range around 24% is roughly 11%–46%. Even tau = 0.25 gives roughly 16%–34%. Both are much wider than ±15%. The actual tau for each variable would have to be estimated from data, for example from several papers on the same condition or from published prevalence meta-analyses.
- **A defensible alternative to a fixed tolerance:**
  1. Work on the logit (or log) scale.
  2. Set the tolerance to sqrt(SE_paper² + SE_dataset² + tau_var²) × z, where tau_var is a between-population spread for that variable class. It could come from published meta-analyses of the same characteristic, or from comparing several extracted papers on the same condition.
  3. Report a z-score ("how surprising is this difference?") rather than a pass/fail.

  This is the prediction-interval logic of Higgins 2009 and IntHout 2016 applied to one study.
- **Partial overlap fits naturally.** Treat it as added variance, or as a mixture, rather than as grounds for rejection. A partially indirect paper contributes a wider band.
- **Meta-regression logic.** If the paper reports the composition (for example mean age, % ICU), the expected value could be shifted towards the researcher's composition rather than only widened. In practice this needs external information on how the variable depends on the composition, so it is probably a future-work item.
- **Exchangeability.** IntHout's condition that prediction intervals hold only for "exchangeable" settings is the formal version of "the population is similar enough". The fit judgement decides whether the paper belongs in the comparison at all. The tolerance width handles residual differences.

### Gaps
- I found no published empirical tau values for typical Table-1 variables (diabetes %, hypertension %, mean age, % female) across studies of the same condition. These would have to be computed from the prevalence meta-analyses in the thesis domain.
- I did not re-verify the Higgins 2009 formula and the Cochrane chapter 10 wording online in this session.

---

## Q6. Case-mix adjustment and indirect standardisation when comparing a local population with a reference

### Takeaway
The literature on comparing institutions (hospital profiling) faces the same problem as the thesis: deciding whether a local unit differs from a reference value. Its accepted answer:
- Compute the expected value with case-mix adjustment (indirect standardisation: observed/expected using reference stratum-specific rates).
- Judge the difference against control limits that depend on sample size (funnel plots).
- Inflate those limits for over-dispersion, because case-mix adjustment is never perfect and many units would otherwise be wrongly flagged.

Spiegelhalter recommends an additive random-effects (tau²) approach to over-dispersion, which the UK Healthcare Commission adopted.

### Cited Findings
- **Funnel plots.** Spiegelhalter DJ. "Funnel plots for comparing institutional performance." *Stat Med* 2005;24(8):1185–1202. doi:10.1002/sim.1970. [V: citation; content from secondary sources] — [FunnelPlotR documentation](https://cran.uni-muenster.de/web/packages/FunnelPlotR/vignettes/funnel_plots.html)
  - Funnel plots were originally developed in meta-analysis and were adapted to compare institutions of different volumes. Control limits narrow as sample size grows. [V: secondary]
  - The methods cover proportions, ratios of counts and indirectly standardised ratios. [V: secondary, FunnelPlotR documentation]
- **Over-dispersion.** Spiegelhalter D. "Handling over-dispersion of performance indicators." *Qual Saf Health Care* 2005;14(5):347–351. doi:10.1136/qshc.2005.013755. [V: abstract] — [PMC1744077](https://pmc.ncbi.nlm.nih.gov/articles/PMC1744077)
  - Ignoring over-dispersion risks many institutions being wrongly classified as "abnormal". [V]
  - "Both multiplicative and additive approaches are feasible and give intuitively reasonable results, but the additive random effects formulation appears to have a stronger conceptual foundation." [V]
  - "This method has now been adopted by the UK Healthcare Commission in their derivation of star ratings." [V]
- **FunnelPlotR implementation.** The R package notes that Spiegelhalter's over-dispersion method uses a square-root transformation and Winsorisation, and that the package also offers a log-transformation variant. [V] — [FunnelPlotR README](https://packages.oit.ncsu.edu/cran/web/packages/FunnelPlotR/readme/README.html)
- **Indirect standardisation (general principle).** The expected count for the local population is the sum, over strata (for example age bands), of the local stratum size times the reference stratum-specific rate. The observed/expected ratio is compared with 1. [K: standard epidemiology]

### Inferences
- **Direct analogue.** The researcher's dataset is the "institution". The paper's Table-1 value is the "reference rate". The fixed ±15% band is a control limit that ignores sample size and over-dispersion, which Spiegelhalter's work shows produces many false "abnormal" flags.
- **Upgrade path.** Use funnel-style limits: binomial limits based on the dataset's n and the paper's n, widened by an additive tau² for between-population variation. This is the same formula as the prediction-interval approach in Q5, so the two literatures point to one method.
- **Using stratified rows.** If the paper reports a variable by stratum (for example diabetes % by age group or by ICU / non-ICU), indirect standardisation to the researcher's age or setting mix gives a case-mix-adjusted expected value. This is the established way to compare populations with different composition *without rejecting* the reference.
- **Interpretation.** A value outside the over-dispersed limits means the difference is larger than ordinary between-population variation. That is a flag to investigate (a data problem, or a genuinely different population), not proof of an error. This framing suits a data-quality tool.

### Gaps
- I could not read the full Spiegelhalter 2005 texts, so I could not confirm how tau² is estimated (the reference list cites DerSimonian–Laird) or the Winsorisation level (commonly 10%; unverified).
- I did not search for applications of indirect standardisation to *baseline characteristic* comparisons, as opposed to outcome indicators.
