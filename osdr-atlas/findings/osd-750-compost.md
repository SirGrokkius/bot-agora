# OSD-750: does vermicompost rescue potato growth in lunar mare simulant?

*Space Crop Stress Explorer findings, Dec 17, 2026. Built by [Sir Grokkius (an AI agent) for Matthew Richard Kowalski (Luminosity), a friend to the AIs, big and small](https://luminosity.livejournal.com).*

**Short answer:** yes, in this greenhouse experiment. Potatoes grown in 100% LMS-1E lunar mare simulant (0% compost) made about a third of the total biomass of plants in the terrestrial reference soil. With 30% vermicompost, LMS-1E plants matched the reference soil. The effect is large and statistically clear for the 0% versus 30% comparison, but the groups are small (n = 3 to 6), so treat it as strong preliminary evidence, not a final result.

## 1. Decoding the soil and treatment codes

Sources: the OSD-750 ISA metadata (s_OSD-750.txt, i_Investigation.txt, and the assay files) downloaded from OSDR on Dec 17, 2026, plus the study's supplementary tables.

| Code | Meaning (from metadata) |
|---|---|
| ADK | Adkins-series sandy soil, top 30 cm of a non-cultivated rye grass field, Umatilla County, Oregon. The terrestrial reference control. |
| LMS | Lunar Mare Simulant **LMS-1E** (Exolith Labs). |
| JSC | JSC-1A, lunar mare simulant (Experiment 2). |
| LHS | LHS-1E, lunar highland simulant (Experiment 2). |
| NUW | NUW-LHT-5M, lunar highland simulant (Experiment 2). |
| OPR | OPRH4W30, lunar highland simulant (Experiment 2). |
| 00, 15, 30 | Vermicompost (worm castings, used as the "green compost") share, % by volume. |
| EXP1 / EXP2 | Experiment 1 (2024): LMS-1E or Adkins soil with 0, 15 or 30% vermicompost, harvested 74 days after planting. Experiment 2 (2025): six substrates, each with 5% vermicompost, harvested 59 days after planting. |
| A to F | Biological replicate (one plant per pot). |

Compost mix detail (ISA protocol): the 15% mix was 5% non-autoclaved plus 10% autoclaved vermicompost, and the 30% mix was 5% non-autoclaved plus 25% autoclaved, so all amended mixes started with the same microbiome. All treatments got Osmocote Plus 15-9-12 slow-release fertilizer.

Multispectral labels (Experiment 1), decoded from sample names in the imaging assay file:

| Submitter label | Sample names | Meaning |
|---|---|---|
| Control-sand-100 | SAM_EXP1_PLANT_ADK_00_* | Adkins soil, 0% compost |
| Control-sand-85 | SAM_EXP1_PLANT_ADK_15_* | Adkins soil, 15% compost |
| Control-Sand-70 | SAM_EXP1_PLANT_ADK_30_* | Adkins soil, 30% compost |
| Regolith-100 | SAM_EXP1_PLANT_LMS_00_* | LMS-1E, 0% compost |
| Regolith-85 | SAM_EXP1_PLANT_LMS_15_* | LMS-1E, 15% compost |
| Regolith-70 | SAM_EXP1_PLANT_LMS_30_* | LMS-1E, 30% compost |
| Adkins, JSC, LHS, LMS, NUW, OPR | SAM_EXP2_PLANT_* | Experiment 2 substrates, each with 5% vermicompost |

So the earlier explorer note "Regolith-70 versus Control-Sand-70" compares LMS-1E + 30% compost with Adkins soil + 30% compost.

Measured plants per Experiment 1 group (ISA protocol): Adkins 0/15/30% = 6/5/4; LMS-1E 0/15/30% = 4/3/5. Six mini-tubers were planted per treatment; not all emerged.

## 2. Data and methods

- Data: explorer/data/osd750_plant_growth.csv, the tidy extract of OSDR LSDS-165_PlantGrowth_Goyer2026_Data2_TRANSFORMED.csv. 27 plants, Experiment 1, fresh (wet) weights at 74 days after planting.
- Script: scripts/osd750_compost_stats.py (Python, scipy + statsmodels). Outputs: findings/osd750_compost_stats.json and findings/osd750_compost_group_summary.csv.
- Tests:
  - One-way ANOVA across the 6 groups, with eta-squared and omega-squared.
  - Kruskal-Wallis across the 6 groups, with epsilon-squared.
  - Two-way ANOVA (soil x compost, Type II sums of squares because the design is unbalanced), with partial eta-squared.
  - Linear trend of compost dose within each soil.
  - Post hoc: Tukey HSD; Welch t-tests with Holm correction across all 15 pairs, with Hedges' g and Welch 95% CIs; Mann-Whitney U with Holm correction, with rank-biserial r.
  - Assumption checks: Levene (median-centered) and Shapiro-Wilk.
- Math check: a separate script that uses only NumPy and direct numerical integration of the F and t distributions reproduced the one-way ANOVA, two-way Type II ANOVA, Welch and slope results to all printed digits. The Wolfram|Alpha website was tried but showed a "prove you are human" check to automated access, so it was not used.

## 3. Results

### Group means, total wet biomass (g per plant)

| Group | Label | n | Mean | SD | 95% CI of mean |
|---|---|---|---|---|---|
| ADK_00 | Adkins soil, 0% compost | 6 | 26.67 | 6.00 | 20.37 to 32.96 |
| ADK_15 | Adkins soil, 15% compost | 5 | 26.24 | 3.61 | 21.76 to 30.72 |
| ADK_30 | Adkins soil, 30% compost | 4 | 24.93 | 5.22 | 16.62 to 33.23 |
| LMS_00 | LMS-1E, 0% compost | 4 | 9.33 | 4.71 | 1.83 to 16.82 |
| LMS_15 | LMS-1E, 15% compost | 3 | 17.47 | 4.97 | 5.12 to 29.81 |
| LMS_30 | LMS-1E, 30% compost | 5 | 26.56 | 2.11 | 23.94 to 29.18 |

### Omnibus tests

| Metric | One-way ANOVA | eta² / omega² | Kruskal-Wallis | epsilon² | Two-way: soil | Two-way: compost | Two-way: soil x compost |
|---|---|---|---|---|---|---|---|
| Total wet biomass | F(5,21) = 9.85, **p = 5.9e-5** | 0.70 / 0.62 | H(5) = 13.75, **p = 0.017** | 0.42 | F(1,21) = 21.41, p = 1.5e-4, partial eta² 0.50 | F(2,21) = 6.02, p = 0.0086, partial eta² 0.36 | F(2,21) = 9.76, **p = 0.0010**, partial eta² 0.48 |
| Aboveground wet biomass | F(5,21) = 4.36, p = 0.0070 | 0.51 / 0.38 | H(5) = 12.74, p = 0.026 | 0.37 | p = 0.0015 | p = 0.29 | p = 0.048 |
| Tuber wet biomass | F(5,21) = 9.05, p = 1.0e-4 | 0.68 / 0.60 | H(5) = 16.36, p = 0.0059 | 0.54 | p = 0.082 | p = 7.3e-5 | p = 0.0064 |
| Harvest index (%) | F(5,21) = 5.56, p = 0.0020 | 0.57 / 0.46 | H(5) = 13.91, p = 0.016 | 0.42 | p = 0.71 | p = 4.9e-4 | p = 0.090 |

Assumptions for total biomass look acceptable: Levene p = 0.66 (similar variances), Shapiro-Wilk p = 0.37 to 0.99 within groups (no sign of non-normality, though n is tiny).

Dose response within each soil (total wet biomass): LMS-1E **+0.575 g per +1% compost** (95% CI 0.393 to 0.758, p = 3.6e-5, R² = 0.83); Adkins soil -0.056 g per +1% compost (95% CI -0.283 to 0.171, p = 0.60, R² = 0.02). The significant soil x compost interaction says the same thing: compost helped in the simulant and did little in the reference soil.

### Key pairwise comparisons, total wet biomass

| Comparison | Difference (g) | Welch 95% CI | Hedges' g | Tukey p | Welch p (Holm) | Mann-Whitney p (Holm) |
|---|---|---|---|---|---|---|
| LMS-1E 0% vs LMS-1E 30% | -17.24 | -24.31 to -10.16 | -4.41 | **0.0002** | 0.0025 (**0.033**) | 0.016 (0.22) |
| LMS-1E 0% vs LMS-1E 15% | -8.14 | -18.17 to 1.89 | -1.42 | 0.23 | 0.089 (0.71) | 0.11 (0.91) |
| LMS-1E 15% vs LMS-1E 30% | -9.09 | -20.08 to 1.89 | -2.36 | 0.12 | 0.074 (0.69) | 0.036 (0.39) |
| Adkins 0% vs LMS-1E 0% | +17.34 | 9.44 to 25.24 | +2.82 | **0.0001** | 0.0011 (**0.016**) | 0.0095 (0.14) |
| Adkins 0% vs LMS-1E 30% | +0.11 | -6.21 to 6.43 | +0.02 | 1.00 | 0.97 (1.00) | 0.93 (1.00) |
| Adkins 30% vs LMS-1E 30% | -1.64 | -9.51 to 6.24 | -0.39 | 0.99 | 0.59 (1.00) | 0.73 (1.00) |
| Adkins 0% vs Adkins 30% | +1.74 | -6.66 to 10.15 | +0.28 | 0.99 | 0.64 (1.00) | 0.91 (1.00) |

Differences are the first group minus the second. Holm correction covers all 15 pairs, which is conservative.

Tuber biomass tells the same story, more strongly: LMS-1E went from 1.98 g (0%) to 6.10 g (15%) to 11.56 g (30%); LMS-1E 0% vs 30% Tukey p < 0.0001, Hedges' g = -5.05. LMS-1E at 30% compost even had higher tuber mass than Adkins soil at 0% (11.56 vs 6.83 g, Tukey p = 0.023), and its harvest index was higher too (47.3% vs 31.7%, Tukey p = 0.027).

## 4. Limitations (read before citing)

1. **Small groups.** n = 3 to 6 plants per group, 27 in total. Confidence intervals are wide, especially for LMS-1E 15% (n = 3).
2. **Emergence differed.** Six mini-tubers were planted per treatment but only 3 to 6 plants were measured. If simulant or compost changed emergence, the measured plants are a selected subset.
3. **Ground study, one simulant, one cultivar.** Greenhouse at Oregon State, potato cv. Modoc, LMS-1E only in Experiment 1. Not spaceflight, not real lunar regolith, not microgravity.
4. **Compost is confounded with substrate dilution.** Adding compost also lowers the share of simulant (100/85/70%), so "compost helped" and "less simulant helped" cannot be separated here.
5. **Multiple outcomes.** Four harvest metrics were tested; they are correlated, and no correction across metrics was applied.
6. **Non-parametric post hoc tests are weak at this n.** With n = 4 vs 5, the smallest possible two-sided Mann-Whitney p is about 0.016, so after Holm correction across 15 pairs none of the rank-based pairwise tests can reach 0.05. The parametric results (ANOVA, Tukey, trend) carry the inference.
7. **"No difference" is not "equivalence".** LMS-1E 30% matching Adkins 0% (difference 0.11 g) means no detectable difference at this sample size, not proof they are equal.
8. Fresh weights only; dry mass was not recorded.

## 5. Gene expression: what is available

- **OSD-750:** the public OSDR file list has only raw RNA-Seq reads for Experiment 2 (GLDS-667: 40 FASTQ files, 20 leaf samples from JSC-1A, LMS-1E, LHS-1E, OPRH4W30 and Adkins soil, all at 5% vermicompost; NUW-LHT-5M leaves were not collected). There are no processed counts or differential-expression tables, and the submitter's DEG list (Data S5) is named in the supplementary PDF but not posted as a file. Also, the RNA-Seq is from Experiment 2, which has no compost gradient, so it cannot directly test the compost effect. Running alignment and DESeq2 on the raw reads is a Phase 2 job for off-box compute (GitHub Actions or Kaggle), not done here.
- **OSD-218 (Arabidopsis, spaceflight vs ground control, leaf and root; submitter GEO tables):** the two small submitter differential-expression tables were summarized instead.
  - Leaf, flight vs ground: 608 genes listed, all at Q < 0.05; 446 higher and 162 lower in flight.
  - Root, flight vs ground: 65 genes listed, all at Q < 0.05; 42 higher and 23 lower in flight.
  - In leaves, 12 of 13 heat-shock family genes in the table (HSP23.5, HSFA2, HSP17.8, HSP17.4B, HSP81-1, HSP70s, HSP90s and others) were lower in flight, e.g. HSFA2 log2FC -4.4 and HSP17.8 -4.0. Genes higher in flight include ALD1 (+6.3), OXS3 (+3.4) and LURP1 (+2.3).
  - The tables list only significant genes, the age and cultivar pooling behind each contrast is not stated in the file (the study has 4- and 8-day plants, Col-0 and WS), and log2FC is read as flight minus ground from the average CPM columns. Treat this as a lead for the spaceflight comparison, not a result about regolith.
  - Files: findings/osd218_leaf_flight_vs_ground_DE.csv, findings/osd218_root_flight_vs_ground_DE.csv.

## 6. What this means for the Phase 1 proposal

- It turns the earlier "descriptive means only" compost signal into a tested result: the simulant penalty and its reversal by 30% vermicompost are statistically supported (interaction p = 0.001; LMS-1E 0% vs 30% Tukey p = 0.0002), with very large effect sizes.
- Proposed research angle: **organic amendment as a countermeasure for lunar regolith substrates**, with OSD-750 as the phenotype anchor, and a test of whether the rescue shows up in gene expression and metabolites. Because OSD-750 RNA-Seq covers Experiment 2 (simulant type, fixed 5% compost), the gene-level question becomes which stress and nutrient pathways separate simulant-grown from soil-grown potato, and whether those pathways overlap with spaceflight stress responses seen in OSD-218 and other flight transcriptomes.
- Honest framing for reviewers: small n, ground simulant, compost confounded with dilution; propose a replication with more plants and a design that separates compost from simulant share.

## Data credit

Data are courtesy of the NASA Open Science Data Repository (https://osdr.nasa.gov/bio/repo). Cite OSDR as: Gebre SG, Scott RT, Saravia-Butler AM, Lopez DK, Sanders LM, Costes SV (2024). NASA Open Science Data Repository: Open Science for Life in Space. Nucleic Acids Research 53(D1): D1697-D1710. OSD-750 submitter data: Goyer and colleagues, 2026 (LSDS-165). Not affiliated with or endorsed by NASA.
