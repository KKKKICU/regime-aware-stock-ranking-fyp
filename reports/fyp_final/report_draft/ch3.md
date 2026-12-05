# CHAPTER 3: METHODOLOGY

## 3.1 Introduction

This chapter describes the overall approach used to carry out the project and justifies it:

- **Section 3.2** compares data-mining methodologies, explains why CRISP-DM was chosen, and describes the activities in each CRISP-DM phase as applied here.
- **Section 3.3** lists the functional and non-functional requirements that the system must meet.
- **Section 3.4** sets out the evaluation design and the decision rules for each research question. These rules were fixed in writing before the experiments were run.
- **Section 3.5** summarizes the chapter.

As a CSDA project, the work does not use surveys or interviews: the evidence comes from historical market data. The methodology builds on the one in the IR, with the improvements made during development, chiefly the move to point-in-time data, the addition of an untouched confirmation sample and the formal pre-registration of every experiment.

## 3.2 Methodology

### 3.2.1 Introduction of Methodology

A data-analytics project needs a process model that organizes the work from understanding the problem to deploying a result. Three are widely used:

- **KDD (Knowledge Discovery in Databases).** Defines a sequence of selection, pre-processing, transformation, data mining and interpretation steps (Fayyad et al., 1996). It is rigorous about data handling but does not start from a business question and has no explicit deployment phase.
- **SEMMA (Sample, Explore, Modify, Model, Assess).** Developed by SAS around its own tools. It focuses on the technical modelling cycle and omits both business understanding and deployment.
- **CRISP-DM (Cross-Industry Standard Process for Data Mining).** Defines six phases: business understanding, data understanding, data preparation, modelling, evaluation and deployment. They are connected by feedback loops, so that, for example, a problem found during modelling can send the work back to data preparation (Wirth & Hipp, 2000).

### 3.2.2 Methodology Choice and Justification

CRISP-DM was chosen. Table 3.1 compares the three methodologies on the criteria that matter for this project.

| Criterion | KDD | SEMMA | CRISP-DM |
|---|---|---|---|
| Starts from a business or decision problem | Partly | No | Yes |
| Explicit data understanding phase | Partly | Explore step | Yes |
| Supports iteration between phases | Limited | Limited | Yes, by design |
| Explicit evaluation against the original objectives | Interpretation only | Assess (model accuracy) | Yes |
| Deployment phase | No | No | Yes |
| Tool-independent | Yes | No (SAS-oriented) | Yes |

Table: Comparison of data-mining methodologies

Four reasons support the choice:

1. **The decision problem comes first.** The project begins from a decision problem (which stocks to hold, how much to invest, and how far to trust the advice), not from a dataset. CRISP-DM's business-understanding phase makes this explicit.
2. **It is designed for iteration.** The project needed to loop back. Data understanding showed that the original survivor sample could not support credible evidence, which sent the work back to data collection. Early modelling exposed data problems, such as the analyst fiscal-year roll and market capitalization missing for delisted stocks, which sent it back to preparation.
3. **Evaluation is judged against the objectives.** CRISP-DM's evaluation phase asks whether the results meet the business objectives, not only whether a model is accurate. This matches the project's emphasis on portfolio results after costs, a fully invested control and multiple-testing adjustment rather than prediction error alone.
4. **It ends in deployment.** CRISP-DM ends with deployment, which here means a dashboard and a paper-trading pipeline.

The main weakness of CRISP-DM is that it does not itself guard against overfitting through repeated loops between modelling and evaluation. Each loop is a chance to tune on the test data. The project adds a control for this to every loop, described in Section 3.4:

- the success criteria for an experiment are written and committed to version control before it runs;
- the experiment is run once;
- every variant is counted.

Figure 3.1 shows the CRISP-DM cycle.

![The CRISP-DM reference model. Source: Jensen (2012), CC BY-SA 3.0 [[USER: insert IR Figure 11 image]]](USER)

### 3.2.3 Activities in Each Phase

#### Phase 1: Business understanding

This phase defined the decision problem, the user and the success criteria. Its activities were:

- reviewing how self-directed investors compare stocks and why existing screeners do not test their own filters (Chapter 1);
- reviewing the literature on stock selection, regimes, reliability and credible evaluation (Chapter 2);
- defining the aim, the four objectives and the three research questions (RQ1–RQ3);
- setting the scope:
  - S&P 500 members;
  - monthly decisions;
  - long-only;
  - research rather than advice.

**Output:** the Investigation Report, which fixed the project title, objectives and research questions.

#### Phase 2: Data understanding

This phase assessed whether available data could answer the research questions credibly.

- **IR stage:** a freely available snapshot of current S&P 500 companies was audited. It contained 2,937,390 daily records for 503 companies, from which 306 structurally eligible candidates were identified. The audit made its main weakness clear: every company in it had survived to the present.
- **Early in development (October 2026):** price, identity and corporate-action checks on this source confirmed that a credible universe could not be built from it.
- **November 2026:** access to LSEG Workspace opened a better option. The project:
  - rebuilt the historical membership of the S&P 500 from LSEG's index constituent records, month by month from December 2015;
  - tested which LSEG fields were available, and for which stocks, before designing the extraction;
  - explored the extracted data: the membership over time, the gap between price and total-return indices, return distributions, the timing of financial statements and the completeness of each field.

**Output:** the exploratory notebook `01_eda` and the data-understanding sections of Chapter 4.

#### Phase 3: Data preparation

This phase turned raw LSEG extracts into one modelling panel with one row per stock per month. The steps were:

1. Parse the extraction workbooks into tidy tables, with a hash of every source file.
2. Build the point-in-time universe of members at each month-end, and repair identity gaps using other codes of the same company.
3. Construct the label, the next-month total return, from a daily price-plus-dividend index with a one-day execution lag. Check that a market-cap-weighted average of the labels reproduces the official S&P 500 Total Return index.
4. Compute the 38 features using only data available at each decision date, with fundamentals from their original announcement dates.
5. Check quality: missing values, outliers, redundancy and leakage. A future-corruption test confirms that no feature changes when all data after the decision date are altered.
6. Transform each feature into a cross-sectional percentile rank, with missing values set to 0.5.

**Output:** a panel of 65,443 stock-months, a data dictionary and the unit tests in `tests/test_fyp_pipeline.py`. Chapter 4 describes each step in detail.

#### Phase 4: Modelling

This phase built the ranking models and the portfolios. The steps were:

- Implement the IR's three methods: the momentum-risk heuristic, Elastic Net and XGBoost LambdaMART.
- Add four extension models (Random Forest, XGBoost regression, an MLP and an ensemble), which are needed for the RQ3 agreement indicator.
- Fit every model with an **expanding walk-forward** scheme:
  - each January the model is refitted on all panel rows whose holding month ended before the first test decision of that year;
  - the refitted model then scores the twelve months of that year, which it has never seen.
- Use 2019 as the first test year, giving at least 36 months of training data.
- Select hyper-parameters with a small grid in an earlier run (notebook `04`). Tuning did not improve out-of-sample results, so fixed default settings were used for the main comparison.
- Translate scores into equal-weighted top-10 and top-5 portfolios with one share class per company, and apply the regime exposure rules.

**Output:** walk-forward scores for every model and month, and monthly portfolio returns.

#### Phase 5: Evaluation

This phase answered the research questions using the rules in Section 3.4:

- ranking metrics and paired tests (RQ1);
- portfolio comparisons with bootstrap intervals (RQ2);
- indicator–outcome tests (RQ3).

Further diagnostics explained the results:

- CAPM regressions separating market exposure from skill;
- volatility drag, the gap between average and compounded returns;
- the deflated Sharpe ratio.

A limited number of pre-registered explorations then tested whether the models' risk could be reduced. Finally, the procedure was confirmed once on an untouched earlier sample, 2006–2015 (Section 5.2.6).

**Output:** Chapter 5.

#### Phase 6: Deployment

This phase made the results usable:

- **Dashboard:** a Streamlit dashboard presents the results in plain language to the target user, from precomputed files. It performs no training and retrieves no data.
- **Paper-trading pipeline:** applies the same feature code and the January 2026 models to a new month-end LSEG extract, produces the ten picks, and sends the corresponding orders to a simulated (paper) broker account. It shows that the system works end to end on unseen data.

**Output:** the dashboard, the paper-trading pipeline and this report.

## 3.3 Requirements

The IR defined functional and non-functional requirements. Table 3.2 restates them with the evidence used to accept each one.

| ID | Functional requirement | Acceptance evidence | Status |
|---|---|---|---|
| FR1 | Ingest LSEG extracts and record a hash of every source file | Ingestion manifest with SHA-256 hashes | Met |
| FR2 | Validate membership, identity, prices and timing | Index reconstruction (correlation 0.998); unit tests | Met |
| FR3 | Generate monthly features and next-month total-return labels without look-ahead | Panel; future-corruption test passes | Met |
| FR4 | Train and compare the ranking methods chronologically | Walk-forward scores for 92 test months | Met |
| FR5 | Determine the market regime and the equity exposure | Stored exposure series for each rule | Met |
| FR6 | Construct top-10 and top-5 portfolios after costs | Monthly portfolio returns, turnover | Met |
| FR7 | Produce agreement, margin, stability, data quality and a reliability state | Indicators and states for every test month | Met |
| FR8 | Generate explanations of model scores | Ridge coefficients and tree importance for each refit year; SHAP for Ridge, RF, XGBoost and LambdaMART with year-to-year stability; each pick's main reasons from a monthly surrogate, with its R² | Met |
| FR9 | Display rankings, portfolios, validation and limitations | Dashboard, including the current month's ranked picks with reliability state, data date and model version | Met |
| FR10 | Export reproducible results | Scripts, notebooks, result files, version history | Met |

Table: Functional requirements and acceptance evidence

| Category | Requirement | How it is met |
|---|---|---|
| Reproducibility | The same inputs and code reproduce the same outputs | Seeds fixed; scripts run each experiment once; the live pipeline reproduces stored scores to 4 × 10⁻¹⁶ |
| Integrity | Data errors stop the pipeline visibly | Automated checks during parsing; problems listed in each run's log |
| Usability | Results understandable without code | Plain-language dashboard with eight sections |
| Transparency | Every output states its data date and limitations | Report and dashboard state the period, costs and number of variants |
| Performance | Full pipeline runs on a laptop | Panel build about 40 s; walk-forward about 3 min; dashboard loads in seconds |
| Maintainability | Modular, tested code | Python modules in `lab/` with 57 unit tests for the final pipeline |
| Security and licensing | No credentials or licensed raw data in the public repository | API keys in a local `.env` file excluded from version control; LSEG data kept local |
| Cost | Free software | All libraries open source; LSEG via university licence; paper trading free |

Table: Non-functional requirements

## 3.4 Evaluation Design and Pre-Registered Decision Rules

### 3.4.1 Pre-registration

The largest risk in a project of this kind is not a coding error. It is drawing conclusions from the best of many attempts. To control this, the project used a written protocol (`reports/fyp_final/PROTOCOL.md`), committed to version control before any of the experiments it describes were run. It specifies:

- the universe, label and features;
- every model and its settings;
- the portfolio and cost rules;
- the metrics;
- for each research question, the exact result that would count as success.

Any later change was added as a dated amendment, and the original results were always kept. Explorations beyond the research questions were limited to a fixed budget, declared in advance and counted.

### 3.4.2 Samples

The project uses two samples with different roles:

| Sample | Decisions | Role | Status |
|---|---|---|---|
| Development | December 2015 – September 2026 (test months January 2019 – August 2026, 92 months) | Answer RQ1–RQ3; explore | Already seen in earlier development runs |
| Confirmation | 2006 – 2015, using rebuilt membership | Confirm the main claims once | Untouched until its single run on 30 Nov 2026 |

Table: Development and confirmation samples

The confirmation sample tests whether the development results hold in a different period, which includes the 2008 financial crisis. Because only 33 of the 38 features could be extracted for that period, it tests the procedure rather than identical models.

### 3.4.3 Metrics

**Ranking quality** (RQ1):

- NDCG@5 and NDCG@10, with relevance grades given by the within-month return quintile (0–4);
- the rank information coefficient (IC);
- the top-10 hit rate: the share of picks that beat the S&P 500 Total Return over the same month.

**Portfolio quality** (RQ1 and RQ2), computed from monthly net returns after costs:

- compound annual growth rate (CAGR);
- annualized volatility;
- the Sharpe and Sortino ratios, in excess of 3-month Treasury bills;
- maximum drawdown;
- turnover.

**Benchmarks:** every portfolio is compared with two controls:

- the S&P 500 Total Return index (`.SPXTR`);
- an equal-weighted portfolio of all members.

### 3.4.4 Decision Rules

**RQ1 (ranking).** Model A is judged to rank better than model B only if the monthly paired differences in NDCG@10 and in rank IC are both positive with a Newey-West t-statistic of at least 2 (three lags). Otherwise the two are "not distinguishable". A model shows ranking skill only if its own rank IC has t ≥ 2. Requiring both metrics guards against the NDCG property described in Section 2.2.2.

**RQ2 (regime exposure).** Each exposure rule is compared with exactly the same portfolio fully invested:

- **"Improves":** the Sharpe ratio, the Sortino ratio and the maximum drawdown all improve, and the 90% circular block-bootstrap interval of the Sharpe difference excludes zero. The bootstrap uses 6-month blocks and 5,000 draws.
- **"Directional improvement":** the three point estimates agree, but the interval includes zero.
- **"No improvement":** any other result.

**RQ3 (reliability).** The reliability indicators are "informative" only if both hold:

- the composite indicator's Spearman correlation with the next month's excess return has a Newey-West t ≥ 2;
- the difference in mean excess return between "normal" months and all other months has a 90% bootstrap interval that excludes zero.

**Best-of-many claims.** Any claim that the best of several variants is genuinely better requires t ≥ 3 (Harvey et al., 2016). The deflated Sharpe ratio is reported for the best strategy (Bailey & López de Prado, 2014).

**Headline claim.** A claim that a strategy beats the benchmark requires a higher Sharpe ratio than the S&P 500 Total Return, and significant excess return, in both the development and the confirmation samples.

### 3.4.5 Variant Accounting

Every strategy variant evaluated in the project is counted, including those from earlier development runs:

| Stage | Variants added | Running total |
|---|---:|---:|
| Earlier development runs (price-only and benchmark evaluations) | 25 | 25 |
| First LSEG model comparison (run1) | 19 | 44 |
| RQ1 models on the corrected feature set | 7 | 51 |
| RQ2 exposure rules (2 rules × 3 bases) | 6 | 57 |
| RQ3 abstention policy | 1 | 58 |
| Risk explorations E7–E9 | 3 | 61 |
| Model-risk explorations E10, E11, E3 | 3 | 64 |

Table: Variant accounting

Robustness checks (top-5, alternative costs, delisting haircuts) and the confirmation run are not counted as new variants.

## 3.5 Summary

CRISP-DM was chosen because it starts from the decision problem, supports the iteration the project needed and ends in deployment. Each phase was applied as described above, with one addition to CRISP-DM's standard cycle: written pre-registration and variant counting at every loop between modelling and evaluation, to prevent the cycle from becoming a search for a lucky result. The requirements and decision rules defined here are used to judge the results in Chapter 5. Chapter 4 now describes the data collection, pre-processing, data understanding and model building in detail.
