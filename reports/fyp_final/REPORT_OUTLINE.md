# FYP report outline: Chapters 4–6 (CSDA structure)

**What this is:** a writing map, not the text.
- Each section lists the facts, numbers, figures, tables and code to use, and where they live in the repo.
- **Write the paragraphs in your own words.** The Turnitin AI score must stay under 20%.
- **Draw the diagrams yourself** in draw.io or Visio.

**The guideline's structure (CSDA):**
- Ch 4: 4.1 Introduction, 4.2 Data Collection, 4.3 Pre-processing, 4.4 Data Understanding, 4.5 Model Building, 4.6 Summary.
- Ch 5: 5.1 Introduction, 5.2 Model Evaluation, 5.3 Deployment, 5.4 Summary.
- Ch 6: Critical Evaluation, Limitation, Recommendation.

The subsection names below follow that structure. The ones marked *(added)* are ours, which the guideline allows ("Etc").

**Page budget:** about 30 pages for Ch 4, 30 for Ch 5 and 8 for Ch 6. The CSDA sample used about 100 pages for Ch 4–5,
mostly screenshots. Ours should be shorter and denser.

---

## CHAPTER 4: DESIGN AND IMPLEMENTATION

### 4.1 Introduction (½ page)
- Say what the chapter covers.
- Map it to CRISP-DM phases 2–4: data understanding, data preparation, modelling.
- Say up front that the design differs from the IR in two ways, both covered in 4.2:
  - the data source;
  - the point-in-time universe.

### 4.2 Data Collection (4–5 pages)
**What to say**
- **Source:** LSEG Workspace (Refinitiv), through the university's terminal licence. This is a legal, licensed source.
  - Raw files are not redistributed. Say this, because the guideline asks for a "source link". Give the LSEG product
    page and say access is licensed.
- **Why the IR's source changed:**
  - The IR planned a DarkMatterNet snapshot of current members, giving a fixed-survivor sample of 306 candidates.
  - That design carries survivorship bias (IR §1.2.3).
  - LSEG provided point-in-time index membership, including later-delisted stocks.
  - So the bias the IR could only describe is now removed.
  - Cite Brown et al. (1992) and Shumway (1997) as in the IR, and add a 2021+ paper on survivorship or backtest bias.
- **How the data were extracted:**
  - Excel workbooks with `=RDP.Data` formulas, run at the terminal in phases A, B and D, plus C for 2006–2015.
  - Show the workbook generator, `reports/lseg_data_request/build_terminal_workbooks.py`.
- **What was collected:**
  - Daily prices, volume and market cap.
  - Monthly total return and dividends.
  - Quarterly statements as originally reported, with announcement dates.
  - FY1/FY2 consensus, recommendations and target price.
  - The index joiner/leaver log.
  - `.SPX` and `.SPXTR` daily.
  - FRED 3-month T-bill (DTB3) for cash.
- **Traceability:** each source file is SHA-256 hashed in a manifest. The snapshot is
  `data/lseg/snapshots/66d5c0c2d8af723b0ad2/staging.sqlite`, with tables `prices`, `benchmark` and `reference`.

**Tables to make**
- Table: data sources. Columns: content, LSEG fields, frequency, window, used for. Take them from `01_eda §1`.
- Table: IR plan vs what was collected. Columns: universe, period, benchmark, features, source. Take them from
  `PROTOCOL.md §8`.

**Code snippet:** one RDP formula, and the `lab/lseg_ingest.read_workbook` call.

### 4.3 Data Pre-processing (8–10 pages)
Follow the guideline's sub-headings, with the evidence in `notebooks/fyp_lseg/02_preprocessing` and `lab/fyp_features.py`.

**4.3.1 Universe and identity** *(added)*
- **Membership:** point-in-time membership from `historical_coverage/run3`, using `observed_member` and not
  `membership_uncertain`.
- **Size:** 501–506 members per month, 130 month-ends from 2015-12 to 2026-09, and 726 distinct stocks overall.
- **Identity repair:** fill a member's gaps from its same-company codes (same PermID).
- **Validation:** a cap-weighted rebuild tracks `.SPX` with correlation 0.997 and tracking error 1.2%/yr, so the
  panel is fit for research.
- **Figure:** members per month, plus the rebuild against `.SPX`.

**4.3.2 Missing values**
- **Duplicates:** `prices` has exact duplicate rows, removed with `drop_duplicates(["ric","date"])`.
- **Feature missingness:** median 1.4%; worst `ltg` at 16.3%.
- **Policy:** after ranking, a missing value becomes 0.5, a neutral rank. Say why: it is better than dropping a stock
  or forward-filling.
- **Delisted stocks:** their last close is used (`terminal`).
- **Figure:** missingness by feature, a bar chart.

**4.3.3 Outliers**
- Percentile ranks make every model immune to extreme values. Mention the IR's winsorising plan and why ranks replaced it.
- Show one real outlier example: a split or a spin-off.

**4.3.4 Data transformation**
- **Total-return index:** built from price plus dividends. `PriceClose` is split-adjusted but not dividend-adjusted.
- **Labels:** next-month total return, entering at the close of the session after the decision. That is a one-day
  execution lag.
- **Timing rules (the most important part):**
  - Fundamentals are used only after their original announcement date. When there is none, a 90-day lag applies
    (`NO_ANN_LAG_DAYS`).
  - Prices are used only up to the decision close.
- **Leakage found and excluded:** short interest (`si_ratio`), because it is missing for stocks later delisted and
  so leaks the future.
- **Fiscal-year-roll bug fix (F to F2):** 29.5% of 3-month revisions were roll artefacts. Show the detection rule
  from `PROTOCOL.md §1`.

**4.3.5 Standardisation and normalisation**
- Cross-sectional percentile rank each month (`rank_transform`).
- Explain why it works across months with different market levels.
- Note that the IR planned z-scores within each fold.

**4.3.6 No-look-ahead test** *(added)*
- `tests/test_benchmark_eval.py` corrupts all future data and checks that past features and scores do not change.
- Show the test code. It is your strongest "proof of correctness".

**Code snippets:**
- `fundamental_rows`, the announcement-date logic;
- one feature function, e.g. `mom12_1`;
- `rank_transform`.

**Diagram (draw it yourself):** the pipeline:
1. raw workbooks;
2. tidy tables;
3. membership plus identity;
4. features;
5. ranks;
6. panel;
7. walk-forward;
8. scores;
9. portfolios;
10. dashboard.

### 4.4 Data Understanding (6–8 pages)
Evidence: `01_eda`, plus `02_preprocessing §5`.

**4.4.1 Variables**
- Data dictionary of the 38 F2 features in three families. Columns: feature, definition, family, hypothesis and
  citation, lookback.
  - Price (12): `mom12_1`, `mom6_1`, `mom1`, `vol63`, `down63`, `mdd252`, `beta126`, `idio126`, `hi52`, `logcap`,
    `logdvol`, `max21`.
  - Fundamental (16): `bm`, `ep`, `sp`, `cfp`, `roa`, `roe`, `gpa`, `opm`, `accruals`, `agr`, `sgr`, `lev`,
    `capex_ta`, `cash_ta`, `curr`, `eps_chg`.
  - Analyst (10): `fy1_ep`, `rev3_eps`, `rev3_rev`, `disp`, `log_nest`, `fy2_g`, `rec_mean`, `rec_chg3`, `tp_up`,
    `ltg`.
- Plus two regime variables, `spx_trend` and `mkt_vol63`.
- Put the full table in an appendix and a summary in the text.

**4.4.2 Observations:** 65,443 stock-months, 130 decisions and 106 columns. Give the split:
- development training from 2015-12;
- test months 2019-01 to 2026-08 (92);
- confirmation sample 2006–2015.

**4.4.3 Histograms and visualisations.** Take them from `01_eda`, re-exported cleanly:
- distribution of next-month returns (fat tails);
- cross-sectional dispersion over time;
- `.SPX` against `.SPXTR`, showing the dividend gap;
- the timing of statement availability;
- a feature correlation heatmap (redundancy).

**4.4.4 Key insights** *(added)*. Three or four bullets that set up Ch 5:
- returns are noisy;
- dispersion varies by month;
- some features are missing more often for delisted stocks;
- large caps are heavily analysed.

### 4.5 Model Building (8–10 pages)
**4.5.0 Common set-up** *(added)*
- **Walk-forward:** expanding window, refit each January, first test year 2019 (36 months of training).
- **Training rows:** only rows whose `exit_date` falls before the year's first test decision.
- **Figure (draw it):** a walk-forward timeline.
- **Code:** the loop in `lab/fyp_models.py`, around line 140.

**One sub-section per technique.** Give each the same five parts:
1. what it is, with a citation;
2. why it is here;
3. input and target;
4. settings;
5. a code snippet.

| § | Technique | Settings | Notes to state |
|---|---|---|---|
| 4.5.1 | Momentum-risk heuristic (MOMRISK, IR) | (r_mom12_1 + r_mom6_1 + r_hi52 − r_vol63)/4, no fitting | **Deviation:** the IR specified 50/20/15/10/5 weights over 5 components. State what was run and why (simpler, equal-weighted, fixed before testing) |
| 4.5.2 | Elastic Net (IR) and Ridge substitute | ENET CV α 0.014–0.038; Ridge α = 1 | ENET shrank every coefficient to 0 in all 8 years, so it is degenerate. Report that as a finding. Ridge is the labelled substitute |
| 4.5.3 | XGBoost LambdaMART (IR) | `XGBRanker` rank:ndcg, depth 3, lr 0.05, 300 trees; one query group per month; 5 relevance grades (return quintiles) | Show the group-size assertion |
| 4.5.4 | Random Forest (extension) | depth 6, min leaf 200 | Needed for RQ3 agreement |
| 4.5.5 | XGBoost regression (extension) | depth 3, lr 0.05, 300 trees | |
| 4.5.6 | MLP (extension) | (32, 16), α 1e-3 | |
| 4.5.7 | Ensemble (ENS-F2) | mean of the 5 models' percentile ranks | This is the "base model" used for live paper trading |
| 4.5.8 | Hyper-parameter tuning | Grids in `GRIDS` (`fyp_models.py:38`); `notebooks/fyp_lseg/04_tuning_and_comparison` | **Before and after:** tuned vs default IC (`04 §2`). Tuned did not beat default, so defaults were fixed for Protocol 2. The guideline asks for this before/after |

**Pre-registration** *(short paragraph)*: every model and portfolio rule was written into `PROTOCOL.md` before it was
run. 64 variants were tried in total. Explain why counting them matters (Bailey et al., 2017).

### 4.6 Summary (½ page)

---

## CHAPTER 5: RESULTS AND DISCUSSION

### 5.1 Introduction (½ page)
- **Evaluation design:**
  - 92 out-of-sample months, 2019-01 to 2026-08.
  - Benchmarks: S&P 500 TR, and equal weight across all members.
  - Costs: 10 bps, with 5 and 25 bps as sensitivities.
  - Statistics: Newey-West t (3 lags); bootstrap CIs; deflated Sharpe.
- **Metrics:** define each, using the IR's equations: rank IC, NDCG@10, top-10 hit rate, CAGR, volatility, Sharpe,
  Sortino, max drawdown, β and α.

### 5.2 Model Evaluations and Discussions (18–22 pages)
**5.2.1 RQ1: Ranking comparison** (`RESULTS.md` RQ1, `05_rq1_ranking`, `dev/rq1_metrics.csv`)
- **Table:** NDCG@10, rank IC (t), hit rate, top-10 Sharpe and excess per year for Random, MOMRISK, RIDGE, LMART,
  MLP and MOM, against the S&P 500 TR (Sharpe 0.98).
- **Main result:** the three IR models are statistically indistinguishable, and none ranks better than chance on
  rank IC. The best IC is +0.011 (t 0.75).
- **Key insight, worth a sub-heading: "NDCG@10 rewards volatility".**
  - Simply picking the highest-beta stocks scores 0.444, above every model.
  - Correlation of score with volatility: LMART +0.58, MOMRISK −0.57.
  - Requiring rank IC to agree is what prevented a false "LambdaMART wins" conclusion.
- **Bug-fix effect** (F to F2): +0.003 IC. It did not cause the run1 failure.
- **Figure:** `figures/walk_forward_by_year.png`, and IC by year.

**5.2.2 RQ2: Regime-controlled exposure** (`06_rq2_regime`, `dev/rq2_metrics.csv`)
- **Rules:** R1, the 10-month moving-average rule; R2, the 16% volatility target.
- **Bases:** S&P 500 TR, MOMRISK and LMART.
- **Table:** the 9 rows: CAGR, vol, Sharpe, Sortino, max DD, ΔSharpe with 90% CI, verdict.
- **Answer:**
  - Volatility and drawdowns were lower in all 6 cases, by 3.6–8.3 points.
  - Sharpe did not improve.
  - COVID helped (−14% vs −24% drawdown); the 2022–23 whipsaw hurt.
- **Discussion:** 2019–2026 had only fast, V-shaped crashes. The earlier stage-1 result over 2008–2026 points the
  other way, so the confirmation sample matters.
- **Deviation:** the IR planned 100/50/0 exposure from the SPY 200-day average plus volatility. State what was run.

**5.2.3 RQ3: Recommendation reliability** (`07_rq3_reliability`, `dev/rq3_tests.csv`)
- **Indicators:** agreement (Jaccard), margin, stability and data quality, combined into a composite. Gives 67
  evaluation months.
- **Table:** the 4 pre-registered tests.
- **Answer:** the indicators do not separate good months from bad ones. The abstention gain is mechanical: random
  22-month abstention matches it in 41% of draws.
- **Recorded, not claimed:** agreement correlates negatively with outcomes (ρ −0.27). Read it as a crowded
  single-factor bet.
- **The honest system output:** "no strong recommendation". Present that as a feature of the design.

**5.2.4 Diagnostics: why the models did not win** (`08_diagnostics`, `dev/diag_*.csv`)
- **CAPM table:** β 1.25–2.0 for the ML portfolios, and no significant α.
- **Volatility drag:** LMART's 6.7 points/yr arithmetic lead lost 7.0 to drag.
- **Deflated Sharpe:** DSR 0.11, against 58 trials.
- **One-sentence reading:** the models learned a high-beta tilt.

**5.2.5 Risk-reduction explorations: E7–E11 and E3** (`09`, `10`)
- **One table:** E7 low-vol, E8 β ≤ 1, E9 top-50, E10 inverse-vol, E11 sized to index risk, E3 vol-forecast screen.
- **Result:** nothing promoted.
- **E11:** reached index-like risk with a smaller worst drawdown (−20% vs −24%), but a lower Sharpe.
- **Lesson:** holding less of the index was more efficient for lowering risk than picking stocks.

**5.2.6 Confirmation on the untouched 2006–2015 sample** (Phase C, **pending**)
- Claims C1 and C2 from `PROTOCOL.md §6`.
- Fill this in after the LSEG trip. If it can't run in time, say so plainly and leave it as future work.

**5.2.7 Comparison with similar works** *(the guideline asks for this)*
- **Table:** our results against the Ch 2 comparator studies: Gu et al. (2020), Fieberg et al. (2023), Poh et al.
  (2021) and others. Columns: universe, period, models, metric, result.
- **Main point:** our null result for large caps agrees with the finding that predictability is weakest among the
  largest, most-analysed stocks. Explain how our stricter controls differ:
  - point-in-time membership;
  - costs;
  - pre-registration;
  - multiple-testing correction.

**5.2.8 Testing and verification** *(added; the guideline says "proof of correctness must be attached")*
- **Table:** test ID, what is tested, expected, actual, status, for the key unit tests:
  - `tests/test_fyp_pipeline.py` (40);
  - `tests/test_fyp_live.py` (11);
  - `tests/test_benchmark_eval.py` (6), including the future-corruption test.
- **Reproduction checks:**
  - the live pipeline reproduces the research features exactly;
  - the refit matches the stored scores to 4e-16;
  - the top-10 matches.

### 5.3 Model Deployment (6–8 pages)
**5.3.1 The dashboard** (`fyp_app.py`, Streamlit)
- One screenshot per tab, with purpose, how to read it and who benefits. The 10 tabs ("This month's picks" and "Why these picks?" added 30 Nov):
  1. The answer;
  2. How it works;
  3. Your money over time;
  4. Risk vs reward;
  5. Why it didn't win;
  6. Making it safer;
  7. Can you trust a pick?;
  8. Was it a fair test?
- Map each tab to the IR's functional requirements FR1–FR10 in a table. Note anything not delivered, such as SHAP
  per stock, if it's missing.

**5.3.2 Live paper trading** *(an extension beyond IR scope)* (`reports/fyp_final/live/`)
- **Pipeline (draw the diagram yourself):** month-end LSEG extract → same feature code → January-2026 fit → top-10 →
  orders to the Alpaca paper account.
- **Why no real-time data:** the model decides monthly.
- **Screenshots:** `picks.csv`, the order plan, the Alpaca paper dashboard, and `status` against SPY.
- **Framing:** a deployment demonstration, not evidence. Say that IR §1.5.2 had excluded paper trading and why it
  was added.

### 5.4 Summary (½ page)

---

## CHAPTER 6: CONCLUSION

### 6.1 Critical Evaluation (3 pages)
Use three paragraphs, as the briefing suggests.

**Achievement, objective by objective.** Make it a table with columns objective, delivered, evidence:
1. Dataset. Delivered, and better than the IR: point-in-time, not survivor.
2. Rankers compared. Delivered; RQ1 answered, with a null result.
3. Regime and portfolio. Delivered; RQ2 answered.
4. Reliability, explainability and dashboard. Delivered; RQ3 answered.

**Contribution, tied to the IR's research gap:**
- an honest, reproducible test of ML ranking on large caps;
- the NDCG-volatility pitfall;
- the evidence that agreement is not reliability;
- a reusable point-in-time pipeline, checked for look-ahead.

**Strengths:**
- pre-registration;
- leakage tests;
- costs;
- multiple-testing correction;
- an untouched confirmation sample;
- an end-to-end deployment.

### 6.2 Limitation (2–3 pages, one paragraph each)
1. A short out-of-sample period (92 months) with a single market regime (fast crashes only).
2. Data construction:
   - Total returns are rebuilt from split-adjusted prices plus dividend records, not taken from a vendor
     total-return series.
   - The same-day statement quirk affects 59 of 65,443 rows.
3. Large-cap universe only, so the result may not transfer to small caps.
4. Many variants tried (64), which lowers the power of any single test.
5. Fixed default hyper-parameters and a limited model search.
6. The paper trading covers only one or two decisions before the deadline.
7. The licensed data can't be redistributed, which limits reproducibility by others.

### 6.3 Recommendation (2 pages, one per limitation, same order)
1. Extend the test back to 2006 (Phase C) and keep the paper trade running monthly.
2. Check the rebuilt total returns against a vendor total-return series, and fix the tie rule in the research panel.
3. Test on mid and small caps, where the literature finds more predictability.
4. Commit to a single pre-registered strategy for the next period.
5. Use risk-aware objectives, such as a beta-neutral ranking target.
6. Automate the monthly LSEG pull and the January refit.
7. Rebuild the pipeline on data others can access, such as CRSP/Compustat through WRDS, so it can be reproduced independently.

---

## Checks before you start writing
- [ ] The IR feedback is in hand. Some of it may change Ch 4 (see `SUBMISSION_CHECKLIST.md` A).
- [ ] The supervisor accepts the deviations: data source, universe, the MOMRISK weights, the regime rule, ENET → Ridge,
  and the extended models.
- [ ] Re-export the figures cleanly from notebooks 01–10, at 300 dpi with consistent fonts.
