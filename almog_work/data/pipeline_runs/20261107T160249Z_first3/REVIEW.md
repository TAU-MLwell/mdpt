# Pipeline review: first 3 papers

For each paper: the population record (with the quote it came from), the validation verdict, and what each Table-1 column holds. The MDPT test rows are in `mdpt_tests/<PMCID>.csv`.

## PMC13721313: Integrative proteomic and machine learning strategies identify key biomarkers associated with response to JAK inhibitor in rheumatoid arthritis
PMC page: https://pmc.ncbi.nlm.nih.gov/articles/PMC13721313/

Table 1: 42 cells → 12 MDPT tests

| Item | Value | Validated | Verdict / reason | Quote |
|---|---|---|---|---|
| diagnosis | rheumatoid arthritis | ✅ | supported: The text states patients were diagnosed with RA according to ACR/EULAR criteria. | patients aged 20 years or older who were diagnosed with RA according to the 2010 American College of Rheumatology (ACR) / European League Against Rheumatism (EULAR) classification criteria |
| region | Taiwan | ❌ | unsupported: Only the hospital name and IRB are given; the country or region is not explicitly stated. | The study was approved by the Institutional Review Board of Taichung Veterans General Hospital (No. CF21176A) |
| setting | single hospital | ❌ | partially_supported: The IRB is from Taichung Veterans General Hospital, implying a single-center study, but this is not explicitly stated. | The study was approved by the Institutional Review Board of Taichung Veterans General Hospital (No. CF21176A) |
| study_design | prospective cohort | ✅ | supported: The study is described as a prospective study involving 42 RA patients, which matches a prospective cohort design. | We conducted a prospective study involving 42 RA patients treated with tofacitinib, baricitinib, or upadacitinib. |
| study_years | June 2021 - June 2022 | ✅ | supported: Eligibility required initiation of JAKi therapy between June 2021 and June 2022. | initiated JAKi therapy between June 2021 and June 2022. |
| age | aged 20 years or older | ✅ | supported: The cohort included patients aged 20 years or older. | The prospective cohort included patients aged 20 years or older |
| sex | both | ❌ | unsupported: The text does not mention the sex of participants or that both sexes were included. | We conducted a prospective study involving 42 RA patients treated with tofacitinib, baricitinib, or upadacitinib. |
| inclusion_criteria[0] | diagnosed with rheumatoid arthritis by 2010 ACR/EULAR criteria | ✅ | supported: Patients were diagnosed with RA according to the 2010 ACR/EULAR classification criteria. | patients aged 20 years or older who were diagnosed with RA according to the 2010 American College of Rheumatology (ACR) / European League Against Rheumatism (EULAR) classification criteria |
| inclusion_criteria[1] | aged 20 years or older | ✅ | supported: Being aged 20 years or older is explicitly listed as part of the prospective cohort inclusion. | The prospective cohort included patients aged 20 years or older |
| inclusion_criteria[2] | active disease despite prior treatment with csDMARDs | ✅ | supported: Eligible participants had active disease despite prior csDMARD treatment. | Eligible participants demonstrated active disease despite prior treatment with csDMARDs |
| inclusion_criteria[3] | initiated JAK inhibitor therapy between June 2021 and June 2022 | ✅ | supported: Eligibility required initiation of JAKi therapy between June 2021 and June 2022. | initiated JAKi therapy between June 2021 and June 2022. |
| exclusion_criteria[0] | prior JAK inhibitor treatment | ✅ | supported: Patients with prior JAKi treatment were explicitly excluded. | Patients were excluded if they had prior JAKi treatment |
| exclusion_criteria[1] | ongoing infections | ✅ | supported: Ongoing infections are listed among the exclusion criteria. | Patients were excluded if they had prior JAKi treatment, ongoing infections, pregnancy, recent major surgery within the past eight weeks, or severe comorbid conditions. |
| exclusion_criteria[2] | pregnancy | ✅ | supported: Pregnancy is explicitly named as an exclusion criterion. | Patients were excluded if they had prior JAKi treatment, ongoing infections, pregnancy, recent major surgery within the past eight weeks, or severe comorbid conditions. |
| exclusion_criteria[3] | recent major surgery within the past eight weeks | ✅ | supported: Recent major surgery within the past eight weeks is explicitly listed as an exclusion criterion. | Patients were excluded if they had prior JAKi treatment, ongoing infections, pregnancy, recent major surgery within the past eight weeks, or severe comorbid conditions. |
| exclusion_criteria[4] | severe comorbid conditions | ✅ | supported: Severe comorbid conditions are explicitly listed as an exclusion criterion. | Patients were excluded if they had prior JAKi treatment, ongoing infections, pregnancy, recent major surgery within the past eight weeks, or severe comorbid conditions. |
| column: Responders (n = 23) | subgroup: RA patients treated with JAK inhibitors who had good or moderate response by EULAR criteria (n=23) | ✅ | supported: The text defines responders as patients with good or moderate EULAR response, and Table 1 lists Responders (n = 23). | Responders (n = 23) |
| column: Non-responders (n = 19) | subgroup: RA patients treated with JAK inhibitors who had poor response by EULAR criteria (n=19) | ✅ | supported: Non-responders are defined as poor EULAR response, and Table 1 lists Non-responders (n = 19). | Non-responders (n = 19) |
| column: P value | statistic: P value for comparison between responders and non-responders (n=None) | ✅ | supported: The P value column in Table 1 is for statistical comparison between responders and non-responders. | P value |

Value types: median_iqr 16, statistic 14, count_percent 12

## PMC13715343: Clinical characteristics and prognosis of IgA nephropathy with predominant light chain deposition
PMC page: https://pmc.ncbi.nlm.nih.gov/articles/PMC13715343/

Table 1: 93 cells → 64 MDPT tests

| Item | Value | Validated | Verdict / reason | Quote |
|---|---|---|---|---|
| diagnosis | primary IgA nephropathy | ✅ | supported: The cohort explicitly consists of patients with biopsy-proven primary IgA nephropathy. | we identified patients with biopsy-proven primary IgA nephropathy (IgAN) who underwent their first native-kidney biopsy |
| region | China | ❌ | partially_supported: The hospital is named but the country China is not explicitly stated, though it is strongly implied by the hospital name. | at Hangzhou Traditional Chinese Medicine Hospital |
| setting | single hospital | ✅ | supported: The study is described as a retrospective single-centre cohort at one named hospital. | In this retrospective, single-centre cohort study, we identified patients with biopsy-proven primary IgA nephropathy (IgAN) who underwent their first native-kidney biopsy at Hangzhou Traditional Chinese Medicine Hospital |
| study_design | retrospective single-centre cohort study | ✅ | supported: The text calls it a retrospective, single-centre cohort study including 105 patients. | This retrospective, single-centre cohort study included 105 patients with primary IgAN who underwent their first native-kidney biopsy. |
| study_years | May 2021-August 2024 | ✅ | supported: Patients underwent biopsy between May 2021 and August 2024 as stated. | who underwent their first native-kidney biopsy at Hangzhou Traditional Chinese Medicine Hospital between May 2021 and August 2024. |
| age | ≥ 18 years | ✅ | supported: Individuals under 18 years at renal biopsy were excluded, so included patients are 18 or older. | Our exclusion criteria were: (1) renal biopsy in individuals under the age of 18 years; |
| sex | both | ❌ | partially_supported: Sex is used as a matching covariate, but the text does not explicitly state that both males and females are included. | Propensity score matching was performed using age, sex, 24-h urinary protein excretion, and baseline serum creatinine as matching covariates. |
| inclusion_criteria[0] | biopsy-proven primary IgA nephropathy | ✅ | supported: Patients were identified as having biopsy-proven primary IgA nephropathy. | we identified patients with biopsy-proven primary IgA nephropathy (IgAN) who underwent their first native-kidney biopsy |
| inclusion_criteria[1] | first native-kidney biopsy at cohort entry | ✅ | supported: The text states that all patients underwent their first native-kidney biopsy at cohort entry. | All patients underwent their first native-kidney biopsy at cohort entry. |
| exclusion_criteria[0] | age under 18 years at renal biopsy | ✅ | supported: Renal biopsy in individuals under 18 years is explicitly listed as an exclusion criterion. | Our exclusion criteria were: (1) renal biopsy in individuals under the age of 18 years; |
| exclusion_criteria[1] | secondary IgA nephropathy due to systemic diseases | ✅ | supported: Secondary IgAN caused by systemic diseases is explicitly listed as an exclusion criterion. | (2) secondary IgAN caused by systemic diseases, such as hepatitis B virus-associated glomerulonephritis, lupus nephritis, and allergic purpura nephritis; |
| exclusion_criteria[2] | κ and λ immunofluorescence data not available | ✅ | supported: Lack of immunofluorescence data for κ and λ light chains is explicitly an exclusion criterion. | (3) immunofluorescence (IF) data of the κ and λ light chains not available; |
| exclusion_criteria[3] | concomitant malignancy | ✅ | supported: Concomitant malignancy is explicitly listed among the exclusion criteria. | (4) concomitant malignancy; |
| exclusion_criteria[4] | plasma-cell neoplasm | ✅ | supported: Plasma-cell neoplasm is explicitly listed as an exclusion criterion. | (5) plasma-cell neoplasm; |
| exclusion_criteria[5] | incomplete key clinical or pathological data | ✅ | supported: Incomplete key clinical or pathological data required for the study is explicitly an exclusion criterion. | (6) incomplete key clinical or pathological data required for study eligibility, propensity-score matching, or primary outcome analyses; |
| exclusion_criteria[6] | evidence of monoclonal gammopathy or monoclonal gammopathy of renal significance including PGNMID | ✅ | supported: Evidence of monoclonal gammopathy or MGRS including PGNMID is explicitly described as an exclusion criterion. | (7) evidence of monoclonal gammopathy or monoclonal gammopathy of renal significance, including PGNMID, based on serum and urine immunofixation electrophoresis, serum free light-chain testing, and renal pathological findings. |
| column: κ-dominant(n = 21) | subgroup: patients with κ-dominant light-chain deposition in IgA nephropathy (n=21) | ✅ | supported: The κ-dominant group includes 21 patients classified by κ-dominant light-chain deposition. | κ-dominant(n = 21) |
| column: κ-λ co-deposition(n = 42) | subgroup: patients with κ–λ co-deposition light-chain pattern in IgA nephropathy (n=42) | ✅ | supported: The κ–λ co-deposition group is defined as such and contains 42 matched patients. | κ-λ co-deposition(n = 42) |
| column: λ-dominant(n = 42) | subgroup: patients with λ-dominant light-chain deposition in IgA nephropathy (n=42) | ✅ | supported: The λ-dominant group is defined as λ-dominant light-chain deposition and contains 42 matched patients. | λ-dominant(n = 42) |
| column: Overall(n = 105) | whole_cohort: all matched patients with primary IgA nephropathy in the study (n=105) | ✅ | supported: The overall column includes all 105 patients in the matched cohort with primary IgAN. | Overall(n = 105) |
| column: P value | statistic: P values for comparison between groups (n=None) | ✅ | supported: The P value column is described as representing comparisons between groups. | P value |

Value types: count_percent 56, statistic 13, median_iqr 13, mean_sd 8, unknown 3

## PMC13714660: School Phone Bans and Adolescent Mental Health in Iceland
PMC page: https://pmc.ncbi.nlm.nih.gov/articles/PMC13714660/

Table 1: 297 cells → 146 MDPT tests

| Item | Value | Validated | Verdict / reason | Quote |
|---|---|---|---|---|
| diagnosis | general population | ✅ | supported: The survey is described as a nationwide school-based survey of adolescents, implying a general adolescent population rather than a specific diagnosis group. | Study data were obtained from the Youth in Iceland surveys, an established repeated nationwide school-based survey of adolescents. |
| region | Iceland | ✅ | supported: The text explicitly states that the study is among adolescents in Iceland. | This cross-sectional study uses population-based survey data to examine whether schoolwide phone bans were associated with changes in adolescent mental health and associated social and behavioral outcomes among adolescents aged 13 to 15 years in Iceland. |
| setting | nationwide school-based survey in 70 schools | ✅ | supported: The study is described as using data from 70 schools in a nationwide school survey, matching the setting description. | This repeated cross-sectional study used difference-in-differences analyses of data from 70 schools across 3 waves of the nationwide Youth in Iceland school survey. |
| study_design | repeated cross-sectional study | ✅ | supported: The text repeatedly labels the design as a repeated cross-sectional study. | In this repeated cross-sectional study using a difference-in-differences analysis of 23 938 adolescent observations from 70 schools |
| study_years | 2016, 2018, 2023 | ✅ | supported: The three survey administration years listed match the item value. | The surveys were administered to adolescents aged 13 to 15 years in February 2016, February 2018, and November 2023. |
| age | 13 to 15 years | ✅ | supported: The age range 13 to 15 years is explicitly stated for surveyed adolescents. | The surveys were administered to adolescents aged 13 to 15 years in February 2016, February 2018, and November 2023. |
| sex | both | ✅ | supported: Reporting the number of boys implies inclusion of both boys and girls in the sample. | Among 23 938 adolescent observations across the 3 study years, 11 964 (50.0%) were boys |
| inclusion_criteria[0] | Students aged 13 to 15 years in participating schools | ✅ | supported: The analysis is clearly restricted to students aged 13 to 15 years in the 70 participating schools. | We analyzed 3 Youth in Iceland survey waves administered during regular class time in February 2016, February 2018, and November 2023 to students aged 13 to 15 years in 70 schools. |
| inclusion_criteria[1] | Schools participating in all 3 survey waves | ✅ | supported: The text explicitly states that only schools in all three waves were included in the analytic sample. | In this study, the analytic sample was restricted to schools participating in all 3 survey waves. |
| inclusion_criteria[2] | Students who voluntarily completed the survey | ✅ | supported: Participation required voluntary completion, which functions as an inclusion criterion. | Students provided consent by voluntarily completing the survey. |
| column: Survey year: 2016 (n = 7600): No phone ban (n = 5344) | subgroup: 2016 survey participants in schools without a phone ban (n=5344) | ✅ | supported: The column clearly refers to 2016 participants from schools without a phone ban with n=5344. | Survey year: 2016 (n = 7600): No phone ban (n = 5344) |
| column: Survey year: 2016 (n = 7600): Phone ban (n = 2256) | subgroup: 2016 survey participants in schools with a phone ban (n=2256) | ✅ | supported: The column label indicates 2016 survey participants in schools with a phone ban with n=2256. | Survey year: 2016 (n = 7600): Phone ban (n = 2256) |
| column: Survey year: 2016 (n = 7600): P value | statistic: P value comparing 2016 participants in schools with vs without a phone ban (n=None) | ✅ | supported: The P value column for 2016 necessarily compares the phone ban vs no phone ban groups in that year. | Survey year: 2016 (n = 7600): P value |
| column: Survey year: 2018 (n = 7487): No phone ban (n = 5335) | subgroup: 2018 survey participants in schools without a phone ban (n=5335) | ✅ | supported: The column is explicitly labeled as 2018 participants in schools without a phone ban with n=5335. | Survey year: 2018 (n = 7487): No phone ban (n = 5335) |
| column: Survey year: 2018 (n = 7487): Phone ban (n = 2152) | subgroup: 2018 survey participants in schools with a phone ban (n=2152) | ✅ | supported: The label indicates 2018 participants in schools with a phone ban with n=2152. | Survey year: 2018 (n = 7487): Phone ban (n = 2152) |
| column: Survey year: 2018 (n = 7487): P value | statistic: P value comparing 2018 participants in schools with vs without a phone ban (n=None) | ✅ | supported: The 2018 P value column is for comparisons between the phone ban and no phone ban groups in that year. | Survey year: 2018 (n = 7487): P value |
| column: Survey year: 2023 (n = 8851): No phone ban (n = 6498) | subgroup: 2023 survey participants in schools without a phone ban (n=6498) | ✅ | supported: The column clearly describes 2023 participants from schools without a phone ban with n=6498. | Survey year: 2023 (n = 8851): No phone ban (n = 6498) |
| column: Survey year: 2023 (n = 8851): Phone ban (n = 2353) | subgroup: 2023 survey participants in schools with a phone ban (n=2353) | ✅ | supported: The column label unambiguously refers to 2023 participants in schools with a phone ban with n=2353. | Survey year: 2023 (n = 8851): Phone ban (n = 2353) |
| column: Survey year: 2023 (n = 8851): P value | statistic: P value comparing 2023 participants in schools with vs without a phone ban (n=None) | ✅ | supported: The P value column for 2023 pertains to comparisons between phone ban and no phone ban groups in that survey year. | Survey year: 2023 (n = 8851): P value |

Value types: count_percent 140, statistic 99, median_iqr 48, mean_sd 6, unknown 4
