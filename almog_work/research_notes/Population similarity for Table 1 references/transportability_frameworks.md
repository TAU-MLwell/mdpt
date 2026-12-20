# Transportability and generalizability frameworks: what they imply for transferring Table-1 (descriptive) statistics between populations

Notation used throughout: S = 1 is the paper's study population and S = 0 is the researcher's target population. X is one Table-1 variable (diabetes yes/no, statin use, mean creatinine, age, sex). Z is a selection variable, meaning an eligibility criterion or setting feature (required disease, excluded prior cardiovascular disease, ICU stay).

How the sources were checked:
- **Full text read**: Bareinboim, Tian & Pearl 2014 (AAAI) and the Dahabreh et al. tutorial (arXiv 1805.00550v3). I extracted the PDF text and read the theorem and assumption passages.
- **Abstract or official record read**: Stuart et al. 2011; Cole & Stuart 2010; Degtiar & Rose 2023; Pearl & Bareinboim 2014; Hernán et al. 2004; Lu et al. 2022 (including its PMC summary table); Fry et al. 2017; Rothman et al. 2013; Keyes & Westreich 2019; van Alten et al. 2024; Griffith et al. 2020; Mercer et al. 2017.
- **Not checked online**: anything marked "(not checked)" comes from my own background knowledge.
- **Source versus interpretation**: the "Cited Findings" sections report what the sources say. The "Inferences" sections are my interpretation for the thesis system.

---

## Q1. How do the main frameworks formalize "study population A vs target population B"?

### Takeaway
All of these frameworks use a population indicator S. The study's results transfer to the target when the quantity of interest is independent of S, either directly or after conditioning on covariates W whose distribution in the target is known. They also need positivity: every type of person in the target must be possible in the study. The frameworks differ in how they write this down:
- Stuart and Cole: a propensity score for being in the study, then weighting.
- Dahabreh: identification conditions with potential outcomes.
- Pearl and Bareinboim: d-separation from S-nodes in a selection diagram, and s-recoverability.
- Degtiar and Rose: a review that unifies the three.

### Cited Findings
**Stuart, Cole, Bradshaw & Leaf (2011)**
- Citation: "The use of propensity scores to assess the generalizability of results from randomized trials." *JRSS Series A* 174(2):369–386. DOI 10.1111/j.1467-985X.2010.00673.x.
- Method: they fit a propensity score model that predicts trial participation from covariates. They use the scores to quantify how different trial participants are from the target population. They then weight the trial's **control-group outcomes** to the population and check whether the weighted outcomes match the outcomes actually observed in that population.
- The authors present these metrics as "a first step" in assessing generalizability.
- Sources: [RePEc record](https://econpapers.repec.org/RePEc:bla:jorssa:v:174:y:2011:i:2:p:369-386); [JHU Biostatistics working paper 210 abstract](https://biostats.bepress.com/jhubiostat/paper210)

**Cole & Stuart (2010)**
- Citation: "Generalizing evidence from randomized clinical trials to target populations: the ACTG 320 trial." *American Journal of Epidemiology* 172(1):107–115. DOI 10.1093/aje/kwq084.
- Method: model-based standardization of a trial result to a specified target population (US people diagnosed with HIV in 2006). Participation ("sampling") scores are estimated by logistic regression and used as inverse-probability-of-sampling weights, built from covariates measured in both the trial and the target.
- Sources: [PMC2915476](https://pmc.ncbi.nlm.nih.gov/articles/PMC2915476); citing description in [Li, Buchanan & Cole, arXiv 2103.04907](https://arxiv.org/pdf/2103.04907)

**Dahabreh, Robertson, Steingrimsson, Stuart & Hernán**
- Paper: "Extending inferences from a randomized trial to a new target population" (tutorial, arXiv 1805.00550v3, 2019). As far as I recall it was published in *Statistics in Medicine* 2020;39(14):1999–2014, DOI 10.1002/sim.8426 (not checked).
- Identification conditions, stated explicitly:
  - (4) "Conditional exchangeability in mean over S": E[Y^a | X=x, S=1] = E[Y^a | X=x, S=0]. They note this is weaker than exchangeability in distribution (Y^a ⊥ S | X).
  - (5) "Positivity of trial participation": Pr[S=1 | X=x] > 0 for every x that occurs in the target.
- Exchangeability over S is called "a strong and untestable assumption" that has to be examined "on the basis of substantive knowledge".
- Source: [arXiv 1805.00550](https://arxiv.org/pdf/1805.00550)

**Dahabreh et al.: eligibility criteria and transportability (same tutorial, Sect. 4.1)**
- Transporting results to people outside the trial's eligibility criteria is possible "only to the extent that some of the variables defining the trial eligibility criteria are not needed to ensure exchangeability over S".
- "If all variables used to define the trial eligibility criteria are needed for exchangeability over S then the target population has to be limited to trial-eligible non-participants."
- Source: [arXiv 1805.00550](https://arxiv.org/pdf/1805.00550)

**Degtiar & Rose (2023)**
- Citation: "A review of generalizability and transportability." *Annual Review of Statistics and Its Application* 10:501–524. DOI 10.1146/annurev-statistics-042522-103837.
- Definitions:
  - **Generalizability**: the study population is a subset of the target population.
  - **Transportability**: the study population lies at least partly outside the target.
- Main points: most methods address differences in subject characteristics; "both internal and external validity are necessary for unbiased estimates in a target population". The review also summarizes tests for differences between study and target populations.
- Sources: [arXiv 2102.11904](https://arxiv.org/abs/2102.11904); [Annual Reviews PDF](https://annualreviews.org/doi/pdf/10.1146/annurev-statistics-042522-103837)

**Pearl & Bareinboim (2014)**
- Citation: "External validity: from do-calculus to transportability across populations." *Statistical Science* 29(4):579–595. DOI 10.1214/14-STS486.
- Method: selection diagrams. These are causal graphs with added S-nodes that point at the variables whose causal mechanism or distribution differs between populations. Transportability questions become do-calculus derivations, which give "graph-based procedures for deciding, prior to observing any data", whether a target quantity can be inferred.
- A companion algorithm returns a transport formula whenever one exists.
- Sources: [Project Euclid](https://projecteuclid.org/journals/statistical-science/volume-29/issue-4/External-Validity-From-Do-Calculus-to-Transportability-Across-Populations/10.1214/14-STS486.full); [Bareinboim & Pearl, arXiv 1312.7485](https://arxiv.org/pdf/1312.7485)

**Bareinboim, Tian & Pearl (2014), selection bias**
- Citation: "Recovering from selection bias in causal and statistical inference." *Proc. AAAI* 28. DOI 10.1609/aaai.v28i1.9074.
- **Definition 1 (s-recoverability).** Q is s-recoverable if, for any two distributions P1 and P2 compatible with the graph, P1(v | S=1) = P2(v | S=1) > 0 implies P1(y|x) = P2(y|x). In words: the selected data fix Q uniquely.
- **Theorem 1.** "The distribution P(y|x) is s-recoverable from G_s if and only if (S ⊥⊥ Y | X)." The authors call this complete: when the test fails, no procedure can recover Q without external data.
- **Corollary 2** covers joint distributions, "including Y alone". Its condition is recoverable "if and only if Y is not an ancestor of S".
- Sources: [UCLA tech report R-425](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf); [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/9074)

**Same paper: recovery with external population-level data**
- **Theorem 2.** "If there is a set C that is measured in the biased study with {X, Y} and in the population level with X such that (Y ⊥⊥ S | {C, X}), then P(y|x) is s-recoverable as P(y|x) = Σ_c P(y|x,c,S=1) P(c|x)."
- Their example of such external data is P(age) taken from a census.
- **Theorem 3.** Whether such a set C exists can be decided with a single d-separation test.
- Source: [R-425](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf)

### Inferences
- **Translated to a Table-1 row** (Q = P(X), with no conditioning set), Theorem 1 says: the paper's value for X carries over to the target with no extra information **if and only if X ⊥ S**. Here S stands for "being in the paper's population rather than the target", for example by being a node pointed at by the paper's selection criteria. This is the formal version of the condition P(X | S=paper) = P(X | S=target).
- **Theorem 2 with stratified results.** If the paper reports Table 1 split by a stratifier C (age band, sex, ICU vs ward), and X ⊥ S | C holds, then the target's value can be rebuilt as Σ_c P(X | c, paper) · P(c | target). For the thesis system, P(c | target) could come from the free-text description, for example "ICU only" puts P(ICU) = 1.
- **Stuart et al.'s control-arm check is a check on a descriptive quantity.** Untreated outcomes, once weighted, should equal the population's values. So the generalizability literature already treats "does a population-level mean carry over?" as the empirical test of similarity.
- **Degtiar and Rose's split maps onto the thesis cases.** A paper that is "the target plus one extra required disease" is a generalizability case (study ⊂ target). A paper with 56% ICU patients, compared with an ICU-only or a ward-only target, is a transportability case (partial overlap). In that case positivity can fail for whole subgroups.

### Gaps
- I could not read the full text of Stuart et al. 2011. As I recall (not checked), its headline metric is the difference in mean propensity score between trial and population, expressed in standard-deviation units, with a cut-off of about 0.25 SD borrowed from matching practice. Check the PDF before citing a number.
- Dahabreh et al. 2019 (*Biometrics*, "Generalizing causal inferences from individuals in randomized trials to all trial-eligible individuals", DOI 10.1111/biom.13009) and Dahabreh & Hernán 2019 (*European Journal of Epidemiology*) were not checked in this session.

---

## Q2. Which variables matter? Effect modifiers vs selection variables, and when selection on Z distorts the distribution of X

### Takeaway
For a causal effect, a variable matters only if it is (a) associated with selection **and** (b) an effect modifier on the chosen effect scale. For a descriptive quantity X, every variable that is associated with selection **and** with X matters, and X itself matters if it is a selection variable. Reading this through d-separation:
- X = Z: always distorted.
- X dependent on Z (any open path X–…–Z–S): distorted, by an amount that grows with the strength of the dependence and the narrowness of the selection.
- X d-separated from all selection nodes: carries over.

### Cited Findings
- **Covariates needed for means vs effects.** Dahabreh et al. (Sect. "Covariate selection"):
  - For potential outcome means, "outcome predictors that are also associated with trial participation should be included".
  - "When investigators are primarily interested in the average treatment effect (instead of the potential outcome mean under each treatment), only effect modifiers (on the mean difference scale) need to be modeled".
  - Predictors of participation that are not linked to the outcome only add variance.
  — [arXiv 1805.00550](https://arxiv.org/pdf/1805.00550)
- **Why effect modifiers matter for effects.** "When treatment effect modifiers influence the decision to participate in a randomized trial", the average effect in the trial population "will differ from the effect in other populations". Their simulations show the trial-only estimator is biased when "selection into the trial depends on the effect modifier". — [arXiv 1805.00550](https://arxiv.org/pdf/1805.00550)
- **Two kinds of selection bias.** Lu, Cole, Howe & Westreich (2022), "Toward a clearer definition of selection bias when estimating causal effects", *Epidemiology* 33(5):699–706, separate:
  - **Type 1** selection bias: restricting to levels of a collider or its descendant (collider stratification bias).
  - **Type 2** selection bias: restricting to levels of an effect measure modifier ("generalizability bias").
  - Their table states that type 2 cannot occur under the sharp null and **does not bias the selected sample**. The sample's result is right for the sample, but wrong for the wider population.
  — [PMC9378569](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378569); [Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378569/table/T1)
- **Recovering P(y|x) under selection.** Bareinboim et al. show that P(y|x) is recoverable when selection depends on X but not on Y (their Fig. 1c), and is not recoverable when Y affects S (Fig. 1d). Their Fig. 1(e,f) example has selection driven by both treatment and age. Whether recovery is possible depends on the graph, not only on which variables cause selection. — [R-425](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf)
- **Selection diagrams.** In Pearl & Bareinboim's selection diagrams, a population difference is encoded as an S-node pointing at the variable whose mechanism differs. A quantity is unaffected when it is separated from those S-nodes. — [Pearl & Bareinboim 2014](https://projecteuclid.org/journals/statistical-science/volume-29/issue-4/External-Validity-From-Do-Calculus-to-Transportability-Across-Populations/10.1214/14-STS486.full)

### Inferences
**1. The three cases (my application of Theorem 1 with Q = P(X)):**
- **X = Z.** If the paper requires diabetes, its diabetes prevalence is about 100%, whatever the target's value is. If it excludes prior CVD, its prior-CVD row is about 0%. Rows like these are not comparable by construction. Near-definitional proxies of Z fall in the same group: metformin and insulin use when diabetes is required, HbA1c, or "on dialysis" when ESKD is required.
- **X correlated with Z.** The row is shifted, and the direction is predictable. Excluding prior CVD lowers statin, aspirin and antiplatelet use, and probably lowers age, male share, hypertension and diabetes. Requiring diabetes raises BMI, hypertension, statin use and CKD.
- **X independent of Z.** The row carries over, provided X is also independent of every other way the paper and target differ (country, calendar time, care setting). This is why variable-specific similarity is the right unit: one paper can be a valid reference for some rows and invalid for others.

**2. Size of the distortion (my own derivation, standard algebra, not taken from the sources).**
- Setup: let the paper be the subset of the target with C = 1 (C binary, P(C=1) = q in the target).
- Then for any X: E[X | C=1] − E[X] = Cov(X,C)/q = ρ_XC · σ_X · √((1−q)/q).
- In standardized-mean-difference units: **SMD ≈ ρ_XC · √((1−q)/q)**.
- Worked examples:
  - The criterion keeps 80% of the target (q = 0.8) and the row correlates 0.3 with it: SMD ≈ 0.15.
  - The criterion keeps 25% (q = 0.25) and the correlation is the same: SMD ≈ 0.52.
  - X uncorrelated with C (ρ = 0): SMD = 0.
- Meaning: the shift grows with how strongly the row is linked to the criterion and with how narrow the criterion is. This gives a quantitative version of the "variable-specific similarity" idea that can be tested.
- Limit: for a binary X, ρ is the phi coefficient, and the same formula applies to proportions.

**3. Effect modifiers are not the right concept for Table 1.**
- In a descriptive transfer, every Table-1 row plays the role of an "outcome".
- Moving E[X] across populations is formally the same as moving a potential-outcome mean E[Y^a] in Dahabreh's set-up, not the same as moving an effect.
- So the variables that matter are **predictors of X that are associated with selection**. For lab and comorbidity rows, that is many variables.

### Gaps
- None of these sources gives empirical correlations among typical Table-1 variables (for example, the correlation between "prior CVD" and statin use) that could fill in ρ. The system would need a knowledge source or a reference cohort to estimate them. Synthea is unlikely to reproduce realistic correlations.
- I found no published paper that states the variable-by-variable consequence ("selection on Z biases only rows dependent on Z") as an explicit rule for descriptive tables. It follows directly from Theorem 1 and Bayes' rule, but it would be an argument made in the thesis, not one that can be cited.

---

## Q3. Transporting a descriptive statistic vs a causal effect: is the requirement stronger or weaker?

### Takeaway
The requirement is stronger for descriptive statistics. Dahabreh et al. state explicitly that potential-outcome means (descriptive-type quantities) need exchangeability in mean over S. Average treatment effects need only the weaker "exchangeability in measure", that is, adjustment for effect modifiers on the chosen scale. Empirical work on UK Biobank shows the same pattern: the cohort is judged unsuitable for prevalence estimates but possibly acceptable for associations.

### Cited Findings
- **Effect vs mean.** "the average treatment effect in the target population is identifiable under an assumption of conditional exchangeability in measure over S, which is weaker than conditional exchangeability in mean over S. Under the weaker assumption, we can identify average treatment effects but we cannot identify potential outcome means." — [Dahabreh et al., arXiv 1805.00550, Sect. 4.2](https://arxiv.org/pdf/1805.00550)
- **UK Biobank participation.**
  - About 9.2 million people were invited and 5.5% took part.
  - Participants were older, more often female, and lived in less deprived areas. They smoked less, were less often obese, drank daily less often, and reported fewer health conditions.
  - All-cause mortality at ages 70–74 was about 46% lower in men and 56% lower in women than in the general population.
  - Fry et al. conclude the cohort is "not representative" (healthy-volunteer bias) and **not suitable for generalizable prevalence or incidence rates**, while exposure–disease associations "may" still be generalizable.
  - Citation: Fry A, Littlejohns TJ, Sudlow C, et al. "Comparison of sociodemographic and health-related characteristics of UK Biobank participants with those of the general population." *American Journal of Epidemiology* 2017;186(9):1026–1034. DOI 10.1093/aje/kwx246.
  — [PubMed 28641372](https://pubmed.ncbi.nlm.nih.gov/28641372/); [PMC5860371](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860371)
- **The representativeness debate.** Rothman, Gallacher & Hatch, "Why representativeness should be avoided" (*International Journal of Epidemiology* 2013;42(4):1012–1014, DOI 10.1093/ije/dys223), argue that representative sampling is not a goal for etiologic research. It matters mainly when the goal is **description** of a specific population, as in a health survey. Lack of representativeness is not automatically bias. — [RTI summary](https://www.rti.org/publication/representativeness-avoided); [PMC3888189](https://pmc.ncbi.nlm.nih.gov/articles/PMC3888189)
- **The counterpoint for associations.** Keyes & Westreich, "UK Biobank, big data, and the consequences of non-representativeness" (*The Lancet* 2019;393:1297), argue that volunteer selection (healthier people enrolling) can also distort associations. They urge investigators to rethink the assumption that associations generalize to every target population. — [CORE record](https://core.ac.uk/works/158767083)
- **Reweighting.** van Alten S, Domingue BW, Faul J, Galama T, Marees AT. "Reweighting UK Biobank corrects for pervasive selection bias due to volunteering." *International Journal of Epidemiology* 2024. DOI 10.1093/ije/dyae054.
  - Census-based inverse-probability weights removed on average 87% of volunteer bias in associations. Some unweighted associations had the wrong sign.
  - The weighting reduced the effective sample size to about one third.
  — [PMC11076923](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11076923/)

### Inferences
- **Why descriptive transfer is the harder problem.** A Table-1 row is a marginal quantity. It changes whenever the joint distribution of X and S changes. An effect contrast can stay stable even when risk levels shift, as long as effect modifiers balance out.
- **"Similar enough" must be judged per row.** For the thesis system, "similar enough to reuse an effect" (the clinical-trial sense of generalizability) is a much looser bar than "similar enough to reuse the prevalence". Calling a paper "generally similar" therefore does not justify using all of its rows.
- **Fry et al. is the most quotable empirical support for this asymmetry.** A cohort accepted for associations is explicitly rejected for prevalence.

### Gaps
- I did not find a formal theorem stated specifically for "transporting a Table-1 baseline statistic". The closest formal statement is Dahabreh's potential-outcome-mean identification, together with Bareinboim et al.'s Theorem 1 and Corollary 2.

---

## Q4. Literature on generalizing descriptive statistics and prevalence from selected samples (surveys, cohorts)

### Takeaway
Survey statistics is the field whose main goal is moving descriptive quantities to a target population. Its causal-inference reformulation (Mercer et al. 2017) restates selection bias in survey estimates as a failure of exchangeability, positivity or composition, which are the same three conditions as in transportability. Weighting to known population margins (post-stratification, raking, census-based inverse-probability weights) corresponds to Theorem 2: it works only if the weighting variables make X independent of selection.

### Cited Findings
- **Survey inference as causal inference.** Mercer, Kreuter, Keeter & Stuart, "Theory and practice in nonprobability surveys: parallels between causal inference and survey inference", *Public Opinion Quarterly* 2017;81(S1):250–271, DOI 10.1093/poq/nfw060.
  - They argue that the conditions for unbiased causal estimation without randomization have direct counterparts for survey estimates without random selection.
  - They propose three elements that determine selection bias, identified in Mercer's related dissertation as **exchangeability, positivity and composition**.
  - In the dissertation's test on 10 nonprobability surveys, most of the bias came from lack of exchangeability.
  — [MZES record](https://www.mzes.uni-mannheim.de/en/publications/details/theory-and-practice-in-non-probability-surveys-parallels-between-causal-inference-and-survey-inference); [Mercer dissertation, UMD](https://drum.lib.umd.edu/items/b5d312e7-d35d-41e2-927a-e2988fead4eb)
- **Inference from nonprobability samples.** Elliott & Valliant, "Inference for nonprobability samples", *Statistical Science* 2017;32(2), DOI 10.1214/16-STS598, is the standard statistical review. I confirmed only the link, not the content. — [Project Euclid PDF](https://projecteuclid.org/journals/statistical-science/volume-32/issue-2/Inference-for-Nonprobability-Samples/10.1214/16-STS598.pdf)
- **Prevalence in volunteer cohorts.** UK Biobank shows healthy-volunteer differences in exactly the kind of rows a Table 1 contains: smoking, obesity, alcohol, self-reported conditions. — [Fry et al. 2017, PMC5860371](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860371)
- **Weighting reaches prevalence more than other analyses.** A 2024 study of three EHR-linked biobanks found that weighting changed prevalence and association estimates more than dimensionality or large-scale hypothesis testing. This is as reported in search-result summaries of [PMC10888982](https://pmc.ncbi.nlm.nih.gov/articles/PMC10888982); I did not read it in full.

### Inferences
- **Paper ≈ nonprobability sample, researcher's population ≈ survey target.** The system judges similarity without weights, so it is in effect asking whether the "unweighted estimate" is acceptable. Survey theory says that holds only when X is independent of the selection mechanism.
- **Positivity has a direct counterpart.** If the target contains people the paper structurally excluded (children, dialysis patients), no weighting can fix the rows tied to those features.
- **Composition can be used when a paper is stratified.** If a paper reports subgroups, recombining them to match the target's composition is the legitimate fix.

### Gaps
- I did not verify sources on multilevel regression and post-stratification (MRP) for health prevalence, or the classical Kish post-stratification texts. Add peer-reviewed citations before relying on them.
- I did not check Westreich, Edwards, Lesko, Cole & Stuart, "Target validity and the hierarchy of study designs", *American Journal of Epidemiology* 2019 (not checked), or Lesko et al. 2017, "Generalizing study results: a potential outcomes perspective", *Epidemiology* (not checked). Both are likely relevant framing papers.

---

## Q5. Selection and collider bias when the population or a Table-1 column is defined by an outcome or a post-baseline variable

### Takeaway
Hernán et al. (2004) define selection bias structurally: it comes from conditioning on a common effect (a collider). The 2004 paper treated this under the null. Lu et al. (2022) add a second type, restriction to an effect-modifier level. For a single Table-1 row, restricting to an outcome stratum (survivors, died, admitted) shifts the row's distribution whenever X predicts that outcome. That follows from Bayes' rule. Collider bias proper, meaning spurious dependence between rows, matters when two or more rows are compared jointly, and whenever the researcher's own EHR population is itself selected on care-seeking or admission.

### Cited Findings
- **Selection bias as conditioning on a common effect.** Hernán MA, Hernández-Díaz S, Robins JM. "A structural approach to selection bias." *Epidemiology* 2004;15(5):615–625. DOI 10.1097/01.ede.0000135174.63482.43.
  - The paper distinguishes "biases resulting from conditioning on common effects ('selection bias')" from biases due to common causes of exposure and outcome ("confounding").
  - It uses causal diagrams to give a unified adjustment approach.
  — [PubMed 15308962](https://pubmed.ncbi.nlm.nih.gov/15308962/)
- **Later clarification.** The 2004 paper considered selection bias only under the null, without saying so. Readers then took collider stratification to be required for all selection bias. — search-result summary of later work by Hernán and colleagues ([PMC10245143](https://pmc.ncbi.nlm.nih.gov/articles/PMC10245143)), not read in full.
- **Type 1 vs type 2 (Lu et al. 2022).**
  - Type 1 (collider restriction) **biases the selected sample itself** and can occur under the null.
  - Type 2 (effect-modifier restriction) does not bias the selected sample.
  — [PMC9378569 Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378569/table/T1)
- **Selection on the outcome.** Bareinboim et al.: when the outcome Y causes selection (Fig. 1d), P(y|x) is **not** s-recoverable from selected data alone, however many samples are collected (Lemma 1, Theorem 1). — [R-425](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf)
- **A clinical example.** Griffith GJ, Morris TT, Tudball MJ, et al. "Collider bias undermines our understanding of COVID-19 disease risk and severity." *Nature Communications* 2020;11:5749. DOI 10.1038/s41467-020-19478-2.
  - COVID-19 datasets restricted to tested or hospitalized people can create spurious associations.
  - Example: the apparent protective effect of smoking.
  — [PMC7665028](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7665028/)

### Inferences
**1. Outcome-defined columns (survived / died, readmitted / not).**
- Each such column gives P(X | Y=y, paper), and by Bayes' rule P(X | Y=y) = P(Y=y | X) P(X) / P(Y=y).
- Every row that predicts the outcome is shifted. Age, comorbidities, frailty markers and severity labs are shifted strongly. Rows unrelated to the outcome are not.
- No single outcome column is a valid population-level reference.
- If the columns partition the whole cohort, the overall column can be rebuilt exactly: p_overall = Σ_j n_j p_j / Σ_j n_j (and the same for means). This removes the outcome stratification.

**2. Exposure- or treatment-defined columns in observational papers (users vs non-users).**
- These are selected on exposure, so each column is distorted for rows that predict treatment (indication).
- Randomized-arm columns are exchangeable at baseline by design, so either arm, or the pooled arms, can serve as the population value.

**3. Populations defined by post-baseline events.**
- Examples: a "survivors to discharge" cohort, or "patients with at least 1 year of follow-up".
- These are defined by a descendant of the outcome. Bareinboim's Theorem 1 says that without outside information such a population **cannot** be mapped back to the admission population for rows associated with survival.
- The fit rule should treat such papers as a mismatch for those rows, unless the target is defined the same way.

**4. Joint checks.**
- If the system compares relationships between rows, such as consistency between diabetes prevalence and HbA1c, or correlations, then collider bias applies even when each marginal is fine.
- Example: in an admitted population, two independent causes of admission become negatively associated (Berkson's bias).

**5. The target is selected too.**
- An EHR or hospital dataset is selected on contact with care. Paper-versus-dataset comparisons are really comparisons between two selected populations, which is transportability in Degtiar and Rose's sense.
- Agreement on a row means the two selection mechanisms affect that row similarly, not that either population is representative.

### Gaps
- I did not retrieve Berkson's original 1946 paper or a peer-reviewed quantitative treatment of how strongly outcome-stratified Table-1 columns differ from overall columns in real papers. That would be a useful empirical check inside the thesis.

---

## Q6. Practical implications: what would a principled variable-level "fit" decision look like?

### Takeaway
A rule grounded in these frameworks decides fit **per Table-1 row**, not per paper. For each row it asks whether the row is d-separated from every way the paper's population differs from the target. Rows tied to a selection criterion by definition are excluded. Rows associated with a criterion are flagged as shifted, with the direction known and an estimated size. Unrelated rows are accepted. Outcome-defined or post-baseline-defined columns are never used directly.

### Cited Findings (the rule components rest on these)
- A quantity transfers without outside information if and only if it is independent of selection. — [Bareinboim, Tian & Pearl 2014, Thm 1](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf)
- Stratum-specific values plus the target's distribution of the stratifier give a valid transfer when the stratifier makes the quantity independent of selection. — [same, Thm 2](https://ftp.cs.ucla.edu/pub/stat_ser/r425.pdf)
- Means need all outcome predictors associated with participation; effects need only effect modifiers. — [Dahabreh et al.](https://arxiv.org/pdf/1805.00550)
- Eligibility variables needed for exchangeability limit the target to eligible people (the positivity counterpart). — [Dahabreh et al.](https://arxiv.org/pdf/1805.00550)
- Propensity-of-participation similarity metrics are a "first step", not proof. — [Stuart et al. 2011 abstract](https://biostats.bepress.com/jhubiostat/paper210)
- Volunteer cohorts are acceptable for associations but not for prevalence. — [Fry et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28641372/)

### Inferences (proposed rule design for the thesis system; my interpretation)

**1. Represent both populations as sets of selection constraints.**
- From the paper's methods, extract the criteria Z_k with their direction: required, excluded, setting, age range.
- From the researcher's free text, extract the same kind of constraints.
- The **mismatch set** M is the set of constraints in one but not the other.
- When the paper describes a mixture (for example 56% ICU), treat the setting as a mixture variable rather than a constraint.

**2. Classify each Table-1 row X against M.**
- **Structural (not comparable):** X is a criterion in M, or a definitional proxy of one. Examples:
  - diabetes when the paper requires diabetes;
  - glucose-lowering drugs and HbA1c in that same paper;
  - prior-CVD history when prior CVD is excluded.
- **Shifted (comparable with a known direction):** X has a known clinical association with some Z in M. The rule records the expected direction and, if possible, the size using SMD ≈ ρ·√((1−q)/q), where q is the share of the target that meets the paper's criterion and ρ is the X–Z correlation. Possible uses: widen the tolerance, make the check one-sided, or downgrade it to "informative only".
- **Transferable:** no path from X to any element of M. The check is used at full strength.

**3. Prefer the right column.**
- Use the paper's overall column when there is one.
- If only outcome- or exposure-stratified columns exist and they partition the cohort, rebuild the overall column from the n-weighted average.
- If the paper reports a subgroup column that matches the target (for example an ICU subgroup), choose it. This is the Theorem-2 logic.
- Never use a single outcome-defined column as the reference.

**4. Handle partial overlap explicitly.**
- When the paper is a mixture (56% ICU) and the target is pure (ICU only), rows associated with ICU status are shifted toward the non-ICU value. The expected gap is about 0.44 × (difference between ICU and non-ICU) for proportions.
- Rows unrelated to setting carry over.

**5. Positivity guard.**
- If the target includes groups the paper structurally excluded (for example children, pregnancy, dialysis), mark rows plausibly tied to those groups as not transferable. Dahabreh's point applies: transport beyond eligibility needs the eligibility variables to be irrelevant to X.

**6. Evaluate the rule empirically.**
- The rule's claim can be tested: across paper–dataset pairs, rows classed "transferable" should show smaller paper-vs-dataset SMDs than rows classed "shifted", and these in turn smaller than "structural".
- The size formula also gives a prediction for each row that can be checked against the observed gap.
- This fits the "prove before extending" approach: measure the size of the variable-specific effect before building more layers on it.

**7. What the rule needs that these sources do not provide.**
- A knowledge base of clinical associations between eligibility criteria and Table-1 variables, with direction and rough strength: the edges of a "selection diagram" for each domain.
- Without it, the "shifted vs transferable" call depends on expert or LLM judgment. That judgment should be logged and validated separately, as its own input to the rule, and not mixed into the evaluation against gold labels.

### Gaps
- No source found here proposes a concrete numerical tolerance for accepting a transferred descriptive statistic. The common SMD < 0.1 balance convention comes from the propensity-score matching literature (Austin, not checked in this session) and is a convention, not a derived threshold.
- I found no ready-made, validated resource giving criterion-to-variable association strengths for clinical Table-1 variables.
