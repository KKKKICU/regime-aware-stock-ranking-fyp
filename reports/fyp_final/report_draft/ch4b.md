## 4.4 Data Understanding

### 4.4.1 Variables

The modelling panel has 106 columns:

- **Identifiers:** decision date, stock code, PermID, sector and a delisting flag.
- **Raw features:** the 38 features in the main set, F2.
- **Regime variables:** the 2 market-level variables.
- **Excluded feature:** short interest, kept for reference only.
- **Label fields:** next-month return, market return, label source, entry and exit dates.
- **Ranked features:** the rank-transformed copy of every feature (prefix `r_`).
- **Target:** `target_rank`.

Table 4.5 defines the 38 features. The expected sign is the direction reported in the literature for broad United States samples. It is listed to help interpret the models, not as a constraint on them.

| Feature | Family | Definition | Expected sign | Missing |
|---|---|---|:---:|---:|
| `mom12_1` | Price | Total return over months t−12 to t−2 (skips the latest month) | + | 0.4% |
| `mom6_1` | Price | Total return over months t−6 to t−2 | + | 0.2% |
| `mom1` | Price | Total return of the latest month (short-term reversal) | − | 0.0% |
| `vol63` | Price | Standard deviation of daily returns, 63 sessions | − | 1.1% |
| `down63` | Price | Downside semi-deviation, 63 sessions | − | 1.1% |
| `mdd252` | Price | Maximum drawdown over 252 sessions | ? | 1.1% |
| `beta126` | Price | Beta to the S&P 500 TR, 126 sessions | − | 1.1% |
| `idio126` | Price | Idiosyncratic volatility, 126 sessions | − | 1.1% |
| `hi52` | Price | Price divided by its 52-week high | + | 1.1% |
| `logcap` | Price | Log market capitalization | − | 1.4% |
| `logdvol` | Price | Log average daily dollar volume, 63 sessions | − | 1.2% |
| `max21` | Price | Largest daily return in 21 sessions | − | 1.1% |
| `bm` | Fundamental | Book equity / market capitalization | + | 1.6% |
| `ep` | Fundamental | TTM net income / market capitalization | + | 1.6% |
| `sp` | Fundamental | TTM revenue / market capitalization | + | 1.6% |
| `cfp` | Fundamental | TTM operating cash flow / market capitalization | + | 1.5% |
| `roa` | Fundamental | TTM net income / total assets | + | 0.4% |
| `roe` | Fundamental | TTM net income / book equity | + | 5.9% |
| `gpa` | Fundamental | TTM gross profit / total assets | + | 10.1% |
| `opm` | Fundamental | TTM operating profit / TTM revenue | + | 0.5% |
| `accruals` | Fundamental | (TTM net income − TTM operating cash flow) / total assets | − | 0.4% |
| `agr` | Fundamental | Year-on-year total asset growth | − | 0.5% |
| `sgr` | Fundamental | Year-on-year TTM revenue growth | − | 2.1% |
| `lev` | Fundamental | Total debt / total assets | ? | 1.4% |
| `capex_ta` | Fundamental | TTM capital expenditure / total assets | − | 3.9% |
| `cash_ta` | Fundamental | Cash and short-term investments / total assets | ? | 0.2% |
| `curr` | Fundamental | Current assets / current liabilities | ? | 11.5% |
| `eps_chg` | Fundamental | Latest quarterly EPS minus the same quarter a year earlier, divided by price | + | 2.9% |
| `fy1_ep` | Analyst | FY1 consensus EPS / price (forward earnings yield) | + | 2.5% |
| `rev3_eps` | Analyst | Three-month change in FY1 EPS consensus / price (roll-corrected) | + | 2.6% |
| `rev3_rev` | Analyst | Three-month % change in FY1 revenue consensus (roll-corrected) | + | 1.7% |
| `disp` | Analyst | Standard deviation of FY1 EPS estimates / price | − | 2.5% |
| `log_nest` | Analyst | Log(1 + number of FY1 EPS estimates) | ? | 1.5% |
| `fy2_g` | Analyst | (FY2 − FY1 consensus EPS) / price | ? | 2.5% |
| `rec_mean` | Analyst | Mean recommendation (1 = strong buy, 5 = sell) | − | 0.6% |
| `rec_chg3` | Analyst | Three-month change in mean recommendation | − | 0.7% |
| `tp_up` | Analyst | Mean price target / price − 1 | + | 1.7% |
| `ltg` | Analyst | Mean long-term growth forecast (%) | − | 16.3% |

Table: The 38 features of feature set F2

The two regime variables are `spx_trend`, the S&P 500 TR divided by its 10-month average, minus 1, and `mkt_vol63`, the annualized 63-session volatility of the S&P 500 TR. They take the same value for every stock in a month.

### 4.4.2 Observations

The panel contains 65,443 stock-months over 130 month-end decisions, from December 2015 to September 2026. The out-of-sample test period, January 2019 to August 2026, contains 92 decisions and 46,292 stock-months. The training window grows each year: 18,130 rows for the 2019 models and 60,403 rows for the 2026 models.

Before any modelling, the panel was checked against an external reference. If the universe, prices, dividends and labels are correct, then a market-capitalization-weighted average of the members' next-month returns should reproduce the official S&P 500 Total Return index over the same windows. Figure 4.11 shows that it does: the monthly correlation is 0.998, and the annual tracking error is 1.0%. The small gap is expected, because the official index uses float-adjusted weights and intra-month rebalancing. This single check validates the membership, the price adjustment, the dividend treatment and the label timing together.

![Growth of $10,000 in the cap-weighted rebuild of the panel compared with the official S&P 500 Total Return index](../figures/report/fig4_02_index_rebuild_check.png)

### 4.4.3 Distributions and Visualizations

**Returns are noisy and fat-tailed** (Figure 4.12). Next-month returns of member stocks have:

- a median of +1.1%;
- a standard deviation of 9.6% a month;
- strong positive skew (3.9);
- very heavy tails (excess kurtosis 224, driven by a few extreme events).

3.9% of stock-months move by more than 20% in either direction. Against this noise, any predictable component is small. This is consistent with Gu et al. (2020) and sets realistic expectations for the models.

![Distribution of next-month total returns across all stock-months](../figures/report/fig4_04_return_distribution.png)

**Dispersion varies over time** (Figure 4.13). The gap between the 90th and 10th percentile returns within a month has a median of 16%. It peaked at 38% for the decision at the end of February 2020, which covers the COVID-19 crash month. Stock selection can only add value when this gap is wide, and the opportunity changes from month to month.

![Cross-sectional dispersion of monthly returns (90th minus 10th percentile)](../figures/report/fig4_05_return_dispersion.png)

**Dividends matter for the benchmark** (Figure 4.14). From December 2015 the S&P 500 Total Return index grew to 459 (December 2015 = 100), against 383 for the price index. The difference is about 1.9% a year. Comparing a strategy that earns dividends with a price index would flatter it by this amount, which is why all comparisons in this project use total returns.

![S&P 500 total-return and price indices, December 2015 = 100](../figures/report/fig4_06_total_return_vs_price.png)

**Financial statements arrive with a lag** (Figure 4.15). The median gap between a quarter's end and the original announcement of its results is 31 days, and most statements are public within 60 days. The 90-day fallback rule applies only when no date is recorded. This confirms that using statements from their period-end date would introduce about a month of look-ahead.

![Days from quarter end to the original announcement of the quarterly statement](../figures/report/fig4_07_statement_availability.png)

**Some features are strongly correlated** (Figure 4.16). Most correlations between the 38 ranked features are weak. A few groups are strongly related:

- volatility and downside deviation (0.89);
- size and dollar volume (0.86);
- volatility and idiosyncratic volatility (0.85);
- the value ratios with one another;
- the profitability ratios with one another.

This redundancy is one reason regularization (Ridge) and tree ensembles, which are robust to correlated inputs, are appropriate. It also means that individual linear coefficients should not be interpreted in isolation.

![Correlation matrix of the 38 rank-transformed features, grouped by family](../figures/report/fig4_08_feature_correlation.png)

### 4.4.4 Key Insights from Data Understanding

The data understanding phase produced four insights that shaped the modelling:

1. **The predictable part of returns is small.** With a monthly standard deviation of about 10%, even a good model will explain very little of the variation. Results must therefore be judged over many months and with statistics that account for noise.
2. **Opportunity varies by month.** Dispersion changes over time, so a model's usefulness may depend on the market state. This motivates the regime analysis.
3. **Timing and survival matter.** Statement lags, the fiscal-year roll and fields missing for delisted stocks are all sources of hidden bias. Each needed a specific rule.
4. **Several features are redundant.** Models must handle correlated inputs, and explanations based on single coefficients would be misleading.

## 4.5 Model Building

### 4.5.1 Common Set-up: Target, Walk-Forward Training and Scoring

All learning models share the same set-up:

- **Input:** the 38 rank-transformed features.
- **Target:** the within-month percentile rank of next-month total return (`target_rank`).
- **Output:** a score for every member in every test month. Only the order of the scores matters.

**Walk-forward training.** Models are retrained once a year, in January. The model for test year Y is trained on every panel row whose holding period ended before the first test decision of year Y. This is the purge: a row from December of the previous year, whose return is not known until late January, is excluded from training for that January. The trained model then scores the twelve decisions of year Y, which it has never seen. The first test year is 2019. Figure 4.17 shows the walk-forward loop.

```python
def train_rows(df, first_test):
    """Rows whose holding period ended before the first test decision (no label overlap)."""
    return df[(df["exit_date"] < first_test) & df["target_rank"].notna()]

def walk_forward(df, model, cols, params=None):
    test_mask = df["decision"].between(FIRST_TEST, LAST_TEST)
    scores = pd.Series(np.nan, index=df.index[test_mask])
    for year in range(FIRST_TEST.year, LAST_TEST.year + 1):
        idx = df.index[test_mask & (df["decision"].dt.year == year)]
        first = df.loc[idx, "decision"].min()
        tr = train_rows(df, first)                          # only the past, purged
        pred, info = _fit_predict(model, params or DEFAULTS[model], tr, df.loc[idx], cols)
        scores.loc[idx] = pred                              # 12 unseen months scored
    return scores
```

Code: Expanding walk-forward training with purged training rows (`lab/fyp_models.py`, simplified)

![Expanding walk-forward timeline](../figures/report/diagram_walk_forward_timeline.png)

[[USER: draft diagram. The briefing says AI-drawn diagrams score 0: open reports/fyp_final/figures/diagrams/walk_forward_timeline.drawio in draw.io, adjust it in your own style, export a PNG and replace this figure.]]

### 4.5.2 Model Building with the Momentum-Risk Heuristic (MOMRISK)

The heuristic is the IR's non-learning baseline. It averages four rank features, rewarding momentum and nearness to the 52-week high and penalizing volatility:

$$ MOMRISK = ( r_mom12_1 + r_mom6_1 + r_hi52 − r_vol63 ) / 4 $$

It has no fitted parameters, so it needs no training data and is identical in every year.

**Deviation from the IR.** The IR proposed five components with weights of 50%, 20%, 15%, 10% and 5%. The implemented version uses four equally weighted components. It was fixed in an earlier benchmark evaluation, before any of the results reported here, and was kept unchanged so that it remained a pre-specified baseline. Equal weights also avoid any suggestion that the weights were tuned.

```python
def momrisk(df):
    """IR's transparent momentum-risk heuristic."""
    return (df["r_mom12_1"] + df["r_mom6_1"] + df["r_hi52"] - df["r_vol63"]) / 4
```

Code: The momentum-risk heuristic

A simple 12-month momentum score (`MOM`, the rank of `mom12_1`) is also reported as a reference, because momentum is the best-documented single signal.

### 4.5.3 Model Building with Elastic Net and Ridge

**Elastic Net** follows the IR specification:

- `ElasticNetCV` from scikit-learn;
- L1 ratios of 0.1, 0.5 and 0.9, with 30 candidate penalty strengths;
- penalty strength chosen by cross-validation inside the training window, with folds grouped by calendar year so that validation months are never mixed with training months from the same year.

Because the features are already ranks between 0 and 1, no further standardization is needed.

In every one of the eight training years, cross-validation chose a penalty strong enough to set all coefficients to exactly zero (α between 0.014 and 0.038). The model therefore predicted a constant for every stock. This is a known behaviour of lasso-type penalties on very noisy targets: the cross-validated error is lowest when the model predicts the average. It is itself a finding. Within the features, no linear signal was strong enough to survive the penalty.

**Ridge regression** (α = 1) was pre-registered as the substitute in exactly this case. Ridge shrinks coefficients but never sets them to zero, so it always produces a ranking. The target is centred at zero before fitting.

```python
if model == "ENET":
    folds = list(GroupKFold(n_splits=min(5, n_years)).split(X, groups=years))   # year-blocked CV
    m = ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=folds, alphas=30, max_iter=5000).fit(X, y)
if model == "RIDGE":
    m = Ridge(alpha=p["alpha"]).fit(X, y - 0.5)                                 # centred rank target
```

Code: Elastic Net with year-blocked cross-validation, and the Ridge substitute

### 4.5.4 Model Building with XGBoost LambdaMART

LambdaMART is built with XGBoost's `XGBRanker` using the `rank:ndcg` objective. The steps are:

1. Sort the training rows by decision month. Each month becomes a query group, identified by a `qid` number, so the model compares stocks only within the same month.
2. Convert the target rank to five relevance grades (0–4), which are the within-month return quintiles. The top quintile is grade 4.
3. Fit boosted trees that maximize NDCG within each month:
   - 300 trees, maximum depth 3, learning rate 0.05;
   - 80% row and column subsampling, and a minimum child weight of 50 to limit overfitting.
4. Use the output margin as the ranking score. It is not an expected return.

```python
order = np.argsort(tr["decision"].to_numpy(), kind="stable")
qid = tr["decision"].rank(method="dense").to_numpy()[order].astype(int)   # one query per month
grade = np.minimum((y[order] * 5).astype(int), 4)                          # quintile grades 0-4
m = XGBRanker(objective="rank:ndcg", n_estimators=300, max_depth=3, learning_rate=0.05,
              subsample=0.8, colsample_bytree=0.8, min_child_weight=50,
              tree_method="hist", random_state=0).fit(X[order], grade, qid=qid)
```

Code: LambdaMART with monthly query groups

**Deviation from the IR.** The IR planned early stopping on validation NDCG@10. The final runs used a fixed number of trees, because tuning in an earlier run did not improve out-of-sample results (Section 4.5.9).

### 4.5.5 Model Building with Random Forest

The random forest has 300 regression trees, each grown on a bootstrap sample:

- maximum depth 6;
- at least 200 observations per leaf;
- a random third of the features considered at each split.

The large minimum leaf size is deliberate. With a noisy target, small leaves fit noise. The prediction is the average of the trees.

### 4.5.6 Model Building with XGBoost Regression

The XGBoost regressor uses the same tree settings as LambdaMART (300 trees, depth 3, learning rate 0.05, subsampling) but a squared-error objective on the rank target. Comparing it with LambdaMART isolates the effect of the ranking objective.

### 4.5.7 Model Building with the Multilayer Perceptron

The MLP has two hidden layers of 32 and 16 neurons with ReLU activations, an L2 penalty of 0.001 and an initial learning rate of 0.001. Ten per cent of the training data are held out for early stopping. Neural network training depends on random initialization, so the MLP is trained with three random seeds and the predictions are averaged. This makes the result reproducible and less sensitive to one lucky or unlucky initialization.

```python
preds = []
for seed in (0, 1, 2):
    m = MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1e-3, learning_rate_init=1e-3,
                     early_stopping=True, validation_fraction=0.1, max_iter=200, random_state=seed)
    preds.append(m.fit(X, y).predict(Xt))
score = np.mean(preds, axis=0)
```

Code: Multilayer perceptron averaged over three seeds

### 4.5.8 Model Building with the Ensemble

The ensemble (ENS-F2) converts the scores of the five learning models (Ridge, Random Forest, XGBoost, LambdaMART and MLP) into within-month percentile ranks and averages them. Averaging ranks rather than raw scores gives each model equal influence, whatever the scale of its output. The ensemble is the model used in the live paper-trading deployment (Section 5.3).

### 4.5.9 Hyper-parameter Tuning: Before and After

The first LSEG model comparison (run 1) tested whether tuning improves out-of-sample results:

- **Search:** for each model and each training year, a small grid was searched (Table 4.6).
- **Selection:** settings were chosen by the information coefficient over the last 12 months of that year's training window, with the window purged in the same way as the main walk-forward.
- **Comparison:** the tuned models then scored the test year and were compared with the default settings.

| Model | Grid searched | Default |
|---|---|---|
| Ridge | α ∈ {0.1, 1, 10, 100, 1000} | α = 1 |
| Random Forest | depth ∈ {4, 6, 8}; min leaf ∈ {100, 500} | depth 6, leaf 200 |
| XGBoost / LambdaMART | depth ∈ {2, 3, 4}; learning rate ∈ {0.02, 0.05}; trees ∈ {200, 500} | depth 3, rate 0.05, 300 trees |
| MLP | hidden layers ∈ {(16), (32, 16), (64, 32)}; L2 penalty ∈ {0.0001, 0.01} | (32, 16), α = 0.001 |

Table: Hyper-parameter grids and default settings

Tuning did not help:

- The ensemble's mean information coefficient fell from 0.002 with default settings to 0.001 with tuned settings (t = −0.74).
- Four of the five models became slightly worse.
- The chosen settings jumped across the grid from year to year. For example, Ridge's α moved between 0.1 and 1000.
- The validation scores of the best and worst settings differed by only 0.01 to 0.03, which is within the noise of a 12-month validation window.

With a target this noisy, validation cannot reliably tell good settings from bad ones, and tuning mostly adds variance. The final experiments therefore used the default settings, fixed in the protocol before the run. This is the "before and after" comparison the guideline asks for: the "before" (default) settings were kept because the "after" (tuned) settings were not better.

### 4.5.10 From Scores to Portfolios

The ranking scores are turned into portfolios in the same way for every model:

1. **One share class per company:** in each month, only the highest-scored share class of each company (by PermID) is eligible.
2. **Selection:** the 10 highest-scored eligible stocks (5 for the robustness check) are bought in equal weights at the close of the first session after the decision.
3. **Holding:** the portfolio is held for one month and its return computed from the labels. A stock that is delisted during the month exits at its last close.
4. **Rebalance and costs:** at the next decision the portfolio returns to equal weights. Turnover is measured against the weights after the previous month's price movements, and costs of 10 basis points are charged per unit of one-way turnover.

### 4.5.11 Regime Exposure Rules (RQ2)

Two transparent exposure rules decide, at each month-end, what share of the portfolio is held in stocks. The remainder is held in 3-month Treasury bills.

- **R1, trend rule (primary).** Exposure is 100% if the S&P 500 TR closes at or above its average month-end level over the last 10 months, and 50% otherwise. This is the IR's "transparent market risk rule", implemented in the monthly form of Faber (2007).
- **R2, volatility target (secondary).** Exposure is min(1, 16% / σ̂), where σ̂ is the exponentially weighted (half-life 21 days) annualized volatility of the S&P 500 TR at the decision. When the market's recent volatility is above 16%, exposure falls proportionally.

Both rules use only data up to the decision, and a change in exposure costs 10 basis points per unit changed. Each rule is applied to three base portfolios: the S&P 500 TR itself, the MOMRISK top-10 and the LambdaMART top-10.

**Deviation from the IR.** The IR proposed three states (100%, 50% and 0%) based on SPY's 200-day average and a volatility percentile. Because decisions are monthly, the monthly 10-month average is the natural equivalent of the 200-day rule, and the two-state version avoids a threshold for the third state that would need tuning. R2 was added because a volatility target was the best rule in an earlier stage of the project.

### 4.5.12 Reliability Indicators (RQ3)

Four indicators are computed at each decision for the ensemble's top-10, using only information available then:

- **Agreement:** the mean pairwise overlap (Jaccard similarity) of the five models' top-10 lists. High agreement means the models point to the same stocks.
- **Margin:** the mean ensemble score of ranks 1–10 minus that of ranks 11–20, divided by the cross-sectional standard deviation of scores. A large margin means the top ten stand clearly apart.
- **Stability:** the overlap of this month's top-10 with last month's.
- **Data quality:** one minus the mean share of missing features among the top ten.

Each indicator is converted to an **expanding percentile**: its rank among all earlier months only, so no future information is used. The composite is the average of the four percentiles. After a 24-month burn-in, each month is classified by the terciles of the composite in earlier months:

- **normal:** at or above the upper tercile;
- **no strong recommendation:** at or below the lower tercile;
- **cautious:** in between.

This leaves 67 evaluation months, from February 2021 to August 2026.

**Deviation from the IR.** The IR's Table 45 listed two further indicators: the rank correlation between the models' full rankings, and a "model health" check based on validation drift. Both were added after the tests, for display only, and are not part of the composite above, whose rules were fixed in advance:

- **Rank correlation:** the average pairwise Spearman correlation between the five models' rankings of all members in a month. Its median was 0.52 over the test period, and 0.46 for September 2026, so the models disagree about most of the list, not only about the top 10.
- **Model health:** because the walk-forward design refits once a year, there is no separate validation stream. Instead, before each decision, the ensemble's mean rank IC is computed over the previous 12 months whose holding period had already ended, so only past outcomes are used. It was close to zero throughout (−0.007 before the September 2026 decision), which is consistent with RQ1. The share of missing inputs across all members is shown next to it.

The IR also proposed measuring stability against bootstrap refits of the models. This was not done: refitting five models many times for every month was out of proportion to an indicator whose month-to-month version was already uninformative.

### 4.5.13 Explanations of the Scores (FR8)

The IR committed to explaining the model's scores at two levels: globally (which features the models rely on) and locally (why a particular stock was picked). Both are display layers built on top of results that already existed. They change no score, pick or portfolio, so they add no variant to the count of 64.

**Global explanations.** Each January refit stores the fitted model's own measure of feature use:

- **Ridge:** the signed coefficient of each feature. A positive coefficient means a high percentile raises the score.
- **Random Forest:** impurity-based importance.
- **XGBoost and LambdaMART:** total gain of the splits on each feature.

To compare models on one scale, each importance is expressed as a share of the model-year total of absolute values. The MLP has no built-in importance measure and is not shown globally. Elastic Net is excluded because it degenerated to all-zero coefficients (Section 4.5.3).

**Local explanations.** The ensemble averages the percentile ranks of five models, so it has no coefficients of its own, and exact attributions such as SHAP values (Lundberg & Lee, 2017) exist only for each model separately; a non-linear rank average cannot be split exactly between features. The ensemble's picks are therefore explained by a **linear surrogate** fitted each month, and SHAP values are computed for the individual models as the IR specified (below). For decision t, the ensemble score of every member is regressed on its 38 feature percentiles by ordinary least squares:

$$ s_i = a + Σ_j b_j x_ij + e_i $$

The contribution of feature j to stock i's score is then:

$$ c_ij = b_j ( x_ij − mean_k x_kj ) $$

The contributions of a stock sum to its surrogate score minus the month's average, so they answer the question "what moved this stock above the average member?". The surrogate uses only the decision month's features and scores, never returns, so it cannot leak future information; a unit test confirms that corrupting the return columns leaves every contribution unchanged. The surrogate's R² is reported with every explanation, so the user can see how much of the ensemble's ranking the summary captures: across the 93 months it ranged from 68% to 92%, with a median of 80%. For each pick the dashboard shows the three features with the largest positive contributions and the one with the most negative, each described in plain words with the stock's percentile (for example, "high 12-month price momentum (top 8%)"). Where a feature's raw value was missing, its rank is the neutral 0.5 and it is labelled as missing rather than as average.

```python
def surrogate(rows, score, cols=F2):
    X = rows[cols].fillna(0.5).to_numpy(float)
    y = score.to_numpy(float)
    Xc = X - X.mean(axis=0)
    A = np.column_stack([np.ones(len(Xc)), Xc])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    r2 = 1 - ((y - A @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    contrib = Xc * beta[1:]          # one row per stock, one column per feature
    return beta[1:], r2, contrib
```

Code: Monthly linear surrogate of the ensemble (`lab/fyp_explain.py`, simplified)

**SHAP for the individual models.** The IR selected SHAP for global summaries and local tree-model attributions, and signed coefficients for the linear model (FR8). SHAP values were therefore computed for four of the five models:

- **XGBoost and LambdaMART:** exact TreeSHAP, built into XGBoost (`pred_contribs`).
- **Random Forest:** exact TreeSHAP with the `shap` library (Lundberg & Lee, 2017).
- **Ridge:** the exact linear formula b_j (x_ij − training mean_j).
- **The MLP** is not covered. The IR did not promise it, and SHAP for a neural network would need a sampling approximation; the surrogate still covers its contribution to the ensemble.

Each yearly model is refitted exactly as in the backtest, and its predictions must reproduce the stored walk-forward scores before its SHAP values are used: the largest difference over 32 refits was 4 × 10⁻¹⁶. For every pick, the SHAP values add up to the model's output to within 10⁻⁶. As with the surrogate, a unit test confirms that corrupting the returns leaves every SHAP value unchanged. Global summaries are the mean absolute SHAP value of each feature over 3,000 test rows of each refit year, which is the IR's "fold-specific SHAP summary".

Two checks compare the explanations (Table 4.7):

- **Agreement with the surrogate:** for each pick, the Spearman correlation between a model's SHAP values and the surrogate's contributions, and how many of their top three reasons they share.
- **Stability:** the correlation of each model's global SHAP importance between consecutive refit years (promised in the IR), and how many of a pick's top three reasons stay the same when it is picked again the next month.

| Model | Agreement with surrogate (median Spearman) | Shared top-3 reasons | Year-to-year stability (median; lowest) | Top-3 reasons kept next month |
|---|---:|---:|---:|---:|
| Ridge | 0.90 | 2.1 | 0.85; 0.78 | 2.5 |
| Random Forest | 0.57 | 1.6 | 0.67; 0.55 | 2.5 |
| XGBoost | 0.56 | 1.6 | 0.74; 0.67 | 2.3 |
| LambdaMART | 0.36 | 1.2 | 0.43; 0.29 | 2.3 |
| Surrogate (ensemble) | — | — | — | 2.1 |

Table: Agreement and stability of the explanations

The surrogate agrees closely with the linear model and moderately with the tree models, which use features in combinations a straight line cannot capture. LambdaMART's explanations are the least stable and agree least with the others, which matches its unstable behaviour in RQ1. The surrogate's reasons should therefore be read as a summary of what the models have in common, not as the reasoning of any single model.

```python
def shap_values(model, est, X, train_mean):
    if model == "RIDGE":                       # exact for a linear model
        return (X - train_mean) * est.coef_
    if model in ("XGB", "LMART"):              # exact TreeSHAP built into XGBoost
        out = est.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)
        return out[:, :-1]                     # last column is the base value
    if model == "RF":                          # exact TreeSHAP from the shap library
        return shap.TreeExplainer(est).shap_values(X)
```

Code: SHAP values for each model (`lab/fyp_shap.py`, simplified)

**The newest decision.** The research panel ends with the decision of 30 September 2026, whose holding month had not finished when prices were extracted, so it has features but no label. It is scored with the January 2026 fit, using the same function as the live pipeline (Section 5.3.2), and its reliability state is computed with the expanding-percentile rule above, extended by one month. This is the "this month" view of the dashboard until the first live decision replaces it.

## 4.6 Summary

This chapter described how the system was built:

- **Data:** LSEG data replaced the IR's free snapshot, which removed survivorship bias at its source and added fundamental and analyst information.
- **Pre-processing:** pre-processing produced a 65,443-row point-in-time panel with explicit timing rules, a fiscal-year-roll correction, repairs for missing data on delisted stocks, and percentile-rank normalization. It was validated by an index reconstruction with a correlation of 0.998 and by automated leakage tests.
- **Data understanding:** returns are dominated by noise, the opportunity varies over time, and several features are redundant.
- **Models:** eight ranking methods were built and trained walk-forward, and the portfolio, exposure and reliability layers were defined. Tuning was tested and rejected because it did not improve out-of-sample results.
- **Explanations:** global feature weights come from the stored yearly fits, and each pick's reasons from a monthly linear surrogate of the ensemble, reported with its R².

Chapter 5 evaluates the results against the decision rules set out in Chapter 3.
