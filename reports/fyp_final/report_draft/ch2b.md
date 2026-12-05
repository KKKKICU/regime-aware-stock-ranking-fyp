### 2.2.5 Market Regimes and Portfolio Translation

#### Market regimes

Financial markets alternate between calmer rising periods and turbulent falling ones, and the same strategy can behave very differently in each.

- **Hamilton (1989)** introduced regime-switching models in which an unobserved state governs the behaviour of a time series.
- **Ang and Bekaert (2002)** showed that regime information can change optimal international asset allocation.
- **Shu et al. (2024)** found that a statistical jump model identified bull and bear regimes better than hidden Markov models. A strategy that moved to cash in predicted bear markets reduced volatility and drawdowns and improved Sharpe ratios across United States, German and Japanese indices from 1990 to 2023, after costs and trading delays.

Latent-state models are flexible, but their states are estimated and can be revised as new data arrive, which complicates honest backtesting. The IR therefore chose a transparent, observable rule. Two families of observable rules are well established:

- **Trend rules** hold equities when the index is above a long moving average and reduce exposure below it. Faber (2007) popularized a monthly rule using the 10-month average, which avoided much of the 2000–2002 and 2008 declines while keeping most of the long-run return.
- **Volatility targeting** scales exposure inversely to recent volatility, so that the portfolio holds less equity when markets are turbulent.
  - Moreira and Muir (2017) found that volatility-managed factor portfolios earned higher Sharpe ratios.
  - Harvey et al. (2018) found that volatility targeting improves the Sharpe ratio of equity and credit portfolios and reduces extreme returns.
  - Barroso and Detzel (2021) found that after transaction costs, volatility management of most factors earns no abnormal return, while the benefit for the market portfolio itself survives costs.

These rules are usually evaluated over long samples that include slow, prolonged bear markets such as 2000–2002 and 2008, where they help most. In fast V-shaped crashes they can sell near the bottom and miss the recovery. This dependence on the type of crisis is central to interpreting the RQ2 results in Chapter 5.

#### Portfolio translation

A ranking becomes useful only when it is turned into holdings. The design choices in this project are deliberately simple:

- **Equal weights.** Equal weighting of the top-ranked stocks avoids treating model scores as precise expected returns, and the 1/N rule is a strong benchmark against optimized portfolios (DeMiguel et al., 2009).
- **Ten stocks.** A top-10 portfolio matches the IR and the user's shortlist. The top-5 portfolio tests concentration.
- **One share class per company.** Some companies have two listed share classes, such as Alphabet. Holding both would double the exposure to one company.
- **Costs.** Monthly rebalancing generates turnover, and costs matter even for large, liquid stocks (Novy-Marx & Velikov, 2016; Frazzini et al., 2018). The project applies 10 basis points per unit of one-way turnover, with 5 and 25 basis points as sensitivity cases.
- **Exposure.** The regime rule changes only the share of capital held in stocks, with the rest in Treasury bills. It does not change the ranking. This separation allows RQ2 to compare each regime-controlled portfolio with exactly the same portfolio fully invested, so that any difference is due to exposure alone.

### 2.2.6 Recommendation Reliability and Explainability

#### Reliability and abstention

A model score is not a probability. Guo et al. (2017) showed that modern neural networks are often over-confident. Estimated uncertainty is also hardest to trust when the data distribution shifts, which is the normal condition in financial markets. Two lines of research offer more honest alternatives:

- **Selective prediction** allows a model to abstain when its confidence is low, trading coverage (how often it makes a prediction) for accuracy on the predictions it does make (El-Yaniv & Wiener, 2010).
- **Conformal prediction** produces prediction sets with guaranteed coverage under weak assumptions (Angelopoulos & Bates, 2023).

For a monthly ranking, simpler indicators of fragility are available:

- whether different models agree on the top ten;
- how far the tenth stock's score is from the eleventh;
- how much the shortlist changed since last month;
- how complete the data are.

The IR proposed combining these into three states (normal, cautious and abstain) and testing whether performance improves when the system acts only in the higher-confidence states. This is a test of whether the indicators carry information, not an assumption that they do. Chapter 5 reports that they did not.

#### Explainability

Explainable artificial intelligence (XAI) aims to make model outputs understandable to users.

- **SHAP** values allocate a prediction among the features using Shapley values from game theory (Lundberg & Lee, 2017).
- **Model-agnostic methods** such as permutation importance and partial-dependence plots describe how each feature affects predictions overall (Molnar, 2022).

Recent reviews show that XAI is widely applied in finance, especially in credit scoring and fraud detection, but less in investment decisions, and that explanations are rarely evaluated with users (Weber et al., 2024; Černevičienė & Kabašinskas, 2024).

Explanations also carry a risk. A technically correct explanation can make users trust a model more than the evidence warrants. The NIST AI Risk Management Framework stresses that transparency should support appropriate trust rather than more trust (Tabassi, 2023). The project therefore pairs explanations with the evidence of out-of-sample performance and an explicit reliability state.

### 2.2.7 Data Bias and Credible Evaluation

The literature identifies several ways in which a backtest can overstate what an investor could have achieved. Each one maps to a specific control in this project.

**Survivorship bias.** A sample of companies that exist today excludes those that failed or were acquired.

- Brown et al. (1992) showed how survivorship distorts performance studies.
- Davis (1996) showed that including delisted firms changes estimated return relationships.
- Shumway (1997) showed that omitted delisting returns bias results upwards.

The control is a point-in-time universe that contains every stock that was a member at each date, with the final returns of stocks that left.

**Look-ahead bias.** Using information before it was public, such as financial statements before their announcement, restated rather than originally reported figures, or a forecast dated after the decision, inflates results. The control is to timestamp every input by when it became available and to test this automatically.

**Leakage across time.** Training on data that overlap the test period, or tuning on test results, also inflates performance. López de Prado (2018) recommends walk-forward evaluation with purging, which removes training observations whose outcome windows overlap the test period. The control is an expanding window refitted every January, using only rows whose holding period ended before the first test decision of the year.

**Multiple testing and backtest overfitting.** If many variants are tried and the best is reported, its performance is biased upwards.

- Bailey et al. (2017) estimate the probability of backtest overfitting.
- Bailey and López de Prado (2014) propose the deflated Sharpe ratio, which adjusts the best observed Sharpe ratio for the number of trials and for non-normal returns.
- Harvey et al. (2016) and Harvey and Liu (2021) argue for higher significance thresholds.

The controls are to pre-register each experiment's success criteria, to count every variant, to require t ≥ 3 for a best-of-many claim and to report the deflated Sharpe ratio.

**Statistical inference with dependent data.** Monthly strategy returns are autocorrelated and heteroskedastic. Newey and West (1987) standard errors correct t-statistics for this. Block bootstrap methods resample blocks of consecutive months to preserve dependence (Politis & Romano, 1994). Lo (2002) shows that Sharpe ratios themselves have substantial sampling error: with fewer than ten years of monthly data, the standard error of an annual Sharpe ratio is around 0.3 to 0.4.

**Replication.** Chen and Zimmermann (2022) and Jensen et al. (2023) show the value of open, reproducible code. The project keeps all code in version control and runs each pre-registered experiment once from a script.

| Risk | Effect if ignored | Control in this project |
|---|---|---|
| Survivorship | Overstated returns | Point-in-time S&P 500 membership, including delisted stocks and their final returns |
| Look-ahead | Overstated returns | Announcement-date timing, as-reported fundamentals, automated future-corruption test |
| Temporal leakage | Overstated returns | Expanding walk-forward refit with purged training rows |
| Multiple testing | False discovery | Pre-registration, variant count (64), t ≥ 3 for best-of-many, deflated Sharpe ratio |
| Dependent data | Overstated significance | Newey-West t-statistics, block bootstrap intervals |
| Costs ignored | Overstated returns | 10 basis points per unit of turnover, with 5 and 25 basis point sensitivity |

Table: Bias controls in the project design

### 2.2.8 Domain Synthesis

The domain research leads to four conclusions that shape the design:

1. Machine learning can predict stock returns in broad universes, but the evidence is weakest for the largest, most-analysed stocks after costs. Testing it on S&P 500 members is therefore a genuine open question.
2. Ranking matches the shortlist decision, but ranking metrics such as NDCG can reward risk rather than skill, so they must be read alongside rank correlation and portfolio results.
3. Regime rules are well supported over long samples that include slow bear markets, so their value in a given period depends on the type of crises it contains.
4. Credible evidence requires point-in-time data, walk-forward testing, costs, pre-registration and multiple-testing adjustment. Each of these has a specific implementation in this project.

## 2.3 Similar Systems and Related Works

### 2.3.1 Direct Comparator Studies

Table 2.5 compares published studies that are closest to this project in task and design. They differ in market, universe, period and evaluation, so their headline results cannot be compared directly. The table highlights the dimensions that matter for interpreting this project's results.

| Study | Market and universe | Period | Models | Target and evaluation | Main finding | Relevance to this project |
|---|---|---|---|---|---|---|
| Gu et al. (2020) | United States, about 30,000 stocks | 1957–2016 | Linear, Elastic Net, trees, neural networks | Monthly return, out-of-sample R², long-short portfolios | Neural networks and trees best; R² well below 1% but economically meaningful | Benchmark study; universe dominated by small stocks |
| Krauss et al. (2017) | S&P 500 constituents (point-in-time) | 1992–2015 | Deep networks, gradient boosting, random forests, ensemble | Daily outperformance, long-short | Strong returns before costs that declined in later years | Same index; daily horizon, short selling |
| Poh et al. (2021) | United States equities | Monthly | RankNet, LambdaMART, ListNet and others | Cross-sectional momentum ranking | Learning to rank improved sorting performance | Same ranking formulation |
| Avramov et al. (2023) | United States | Long sample | Several machine-learning models | Profitability under economic restrictions | Gains shrink sharply excluding microcaps and distressed stocks, and with costs | Directly relevant to large caps |
| Drobetz & Otto (2021) | Europe | Long sample | Linear, trees, neural networks | Monthly return | Machine learning beats linear models | Different market |
| Fieberg et al. (2023) | Europe | Long sample | Several machine-learning techniques | Cross-sectional prediction, portfolios | Machine-learning portfolios outperformed; performance shifted in stress periods | Shows period sensitivity |
| Leippold et al. (2022) | China A-shares | Long sample | Several machine-learning models, 1,160 signals | Monthly return | Profitable after costs; liquidity and fundamentals dominate | Shows market dependence of signals |
| Cakici et al. (2023) | International markets | Long sample | Several machine-learning models | Cross-sectional return | Predictability across many markets | Breadth of evidence |
| Murray et al. (2024) | United States | Long sample | Machine learning on price histories | Monthly return | Predictive, and strong among the largest 500 stocks | Supports price features for large caps |
| Blitz et al. (2023) | Large equity universe | Recent decades, 2004–2021 highlighted | Machine-learning models at several horizons | Net returns by horizon | Longer horizons work better net of costs | Supports a longer horizon as future work |

Table: Direct comparator studies

Four gaps emerge from the comparison:

1. Few studies evaluate machine-learning ranking specifically on point-in-time large-cap members, long-only, after costs.
2. Few studies separate the ranking decision from a regime-based exposure decision and test each with a fully invested control.
3. Fewer still test whether reliability indicators identify fragile months.
4. Most studies report many models and periods without a formal count of the variants tried or a deflated Sharpe ratio.

This project's contribution lies in combining these controls rather than in a new algorithm.

### 2.3.2 Practical and Commercial Systems

Practical systems fall into three groups:

- **Screeners.** Retail screeners such as Finviz (2026) and TradingView (2026) offer fast filtering and charting but no historical out-of-sample evaluation of the filter.
- **Backtesting platforms.** QuantConnect's LEAN engine provides an open-source framework for backtesting and live trading (QuantConnect, 2026).
- **Research platforms and benchmarks.** Microsoft's Qlib (Yang et al., 2020) and the QuantBench benchmark (Wang et al., 2025) provide infrastructure for machine-learning research in quantitative investment. These are powerful but aimed at technical users, and they leave universe construction, leakage control and multiple-testing discipline to the user.

| System | Type | Strengths | Weaknesses relative to this project |
|---|---|---|---|
| Finviz, TradingView | Retail screener | Fast, visual, widely used | No out-of-sample test of the screen; no reliability information |
| QuantConnect LEAN | Backtesting and live trading engine | Realistic execution, many data sources | General-purpose; the user must design all controls |
| Qlib | Machine-learning research platform | Many models, data pipelines | Data mostly for Chinese markets; technical audience |
| QuantBench | Benchmark | Standardized comparison of methods | Benchmark, not a decision tool |

Table: Practical systems compared

### 2.3.3 Similar Work Synthesis

The published evidence and practical systems show that the components of this project exist separately: ranking models, regime rules, reliability methods and backtesting tools. What is missing for the target user is an integrated, honest test that answers three questions on the stocks they actually consider, under conditions they could actually have traded:

- does machine-learning ranking help?
- does a regime rule help?
- can the system tell when its own advice is weak?

## 2.4 Technical Research

### 2.4.1 Programming Language and Development Environment

The project uses **Python** (version 3.14). It is the standard language for data science and quantitative finance research, with mature libraries for every step, and it is used in most of the comparator studies. R was considered: it is strong for statistics, but weaker for machine-learning deployment and dashboards. Development used Visual Studio Code and Jupyter notebooks for exploratory analysis. The reusable logic lives in tested Python modules, which the notebooks import.

### 2.4.2 Data Source and Storage

**LSEG Workspace**, accessed through the university terminal, was used for the data:

- historical index membership;
- daily prices;
- dividends;
- quarterly fundamentals with original announcement dates;
- monthly analyst consensus.

Data were extracted using Excel workbooks with LSEG data formulas. The project generated these workbooks programmatically so that every request is reproducible. The 3-month Treasury bill rate came from FRED (Federal Reserve Bank of St. Louis, 2026).

The extracted data are stored locally. SQLite holds the raw staging tables, and Apache Parquet holds the processed tables (Apache Arrow developers, 2026). Parquet is columnar and compressed, and it preserves data types, which makes it suitable for a panel of 65,443 rows and over 100 columns. A database server was unnecessary at this scale.

Two free sources used during the IR were replaced:

- **Yahoo Finance via yfinance** (Aroussi, 2026): it has no point-in-time membership or fundamentals with announcement dates.
- **The Kaggle DarkMatterNet snapshot** (DarkMatterNet, 2026): it contains current constituents only.

### 2.4.3 Libraries

| Purpose | Library chosen | Alternatives considered | Reason for choice |
|---|---|---|---|
| Data manipulation | pandas | Polars, DuckDB | Mature, widely documented, sufficient at this data size (pandas development team, 2026) |
| Numerical computing | NumPy | — | Standard array library (Harris et al., 2020) |
| Linear models, random forest, MLP | scikit-learn | statsmodels, PyTorch | Consistent API, Elastic Net and Ridge cross-validation, small MLP sufficient (Pedregosa et al., 2011) |
| Gradient boosting and ranking | XGBoost | LightGBM, CatBoost | Supports both regression and the LambdaMART ranking objective with query groups (Chen & Guestrin, 2016) |
| Charts | Matplotlib, Plotly | Seaborn | Matplotlib for report figures, Plotly for interactive dashboard charts |
| Dashboard | Streamlit | Dash, Flask | Fast to build a data dashboard in pure Python (Streamlit Inc., 2026) |
| Paper trading | Alpaca paper-trading API | Interactive Brokers paper account | Free simulated account with a simple REST interface (Alpaca, 2026) |
| Testing | Python `unittest` | pytest | In the standard library; no extra dependency |
| Version control | Git | — | Records every change and pre-registration commit (Git Project, 2026) |

Table: Technical alternatives and selections

Deep-learning frameworks such as PyTorch and TensorFlow were not needed, because the scikit-learn MLP is sufficient for a small network on this data size.

### 2.4.4 Hardware and Operating System

All work ran on a personal Apple laptop under macOS. A full walk-forward run of the five models over eight test years takes about three minutes, and the dashboard loads precomputed results in a few seconds, so no cloud computing was required. The LSEG terminal runs on university Windows machines. Its only role was data extraction.

### 2.4.5 Mathematical and Evaluation Foundations

This section defines the quantities used in Chapters 4 and 5. Here r denotes a return, t a month, i a stock and N the number of stocks.

The **simple return** of stock i over a holding period is

$$ r_i = (P_i,end + D_i) / P_i,start − 1 $$

where P is the split-adjusted price and D the dividends paid during the period. The project builds a daily total-return index from prices and dividends, so returns include dividends.

**Momentum** over L months, skipping the most recent month, is

$$ mom_i(L,1) = P_i,t−1 / P_i,t−L − 1 $$

**Annualized realized volatility** from daily returns over 63 trading days is

$$ σ_i = sqrt(252) × sd(r_i,d) $$

**Downside deviation** uses only negative daily returns:

$$ σ_i,down = sqrt(252) × sqrt( mean( min(r_i,d, 0)² ) ) $$

**Beta** is the slope of a stock's daily returns on the market's daily returns over 126 days:

$$ β_i = cov(r_i, r_m) / var(r_m) $$

**Maximum drawdown** is the largest fall from a running peak:

$$ MDD = min_t ( W_t / max_{s≤t} W_s − 1 ) $$

where W is cumulative wealth.

The **Elastic Net** estimate minimizes squared error plus a combined penalty:

$$ min_β (1/2n) Σ (y − Xβ)² + α [ ρ ‖β‖₁ + (1 − ρ)/2 ‖β‖₂² ] $$

Ridge is the special case ρ = 0.

The **rank information coefficient** in month t is the Spearman correlation between the model scores s and the realized returns r across the N stocks:

$$ IC_t = corr( rank(s_t), rank(r_t) ) $$

The reported IC is the mean over all test months.

**Normalized discounted cumulative gain** at position k uses relevance grades g (within-month return quintiles 0–4):

$$ DCG@k = Σ_{j=1..k} (2^{g_j} − 1) / log₂(j + 1),   NDCG@k = DCG@k / IDCG@k $$

where IDCG is the DCG of the ideal ordering.

The **Sharpe ratio** of monthly returns r_p in excess of the Treasury-bill return r_f is annualized as

$$ SR = sqrt(12) × mean(r_p − r_f) / sd(r_p − r_f) $$

The **Sortino ratio** replaces the standard deviation with the downside deviation of excess returns.

**One-way turnover** at a rebalance is

$$ TO_t = ½ Σ_i | w_i,t − w_i,t− | $$

where w_i,t− is the weight after the previous month's price movements. Transaction costs are TO_t × c, with c = 10 basis points.

The **Newey-West t-statistic** divides the mean of a monthly series by a standard error that corrects for autocorrelation up to a chosen lag (three months in this project) (Newey & West, 1987).

The **deflated Sharpe ratio** is the probability that the true Sharpe ratio exceeds the best Sharpe ratio expected from N skill-less trials, given the sample length, skewness and kurtosis (Bailey & López de Prado, 2014).

The **CAPM regression** separates market exposure from skill:

$$ r_p − r_f = α + β (r_m − r_f) + ε $$

A positive and significant α would indicate return not explained by market exposure.

## 2.5 Summary

This chapter reviewed the development of quantitative investing, the formulation of stock selection as a ranking problem, the financial signals used as features, the model families, market regimes and portfolio rules, reliability and explainability, and the conditions for credible evaluation. It compared the closest published studies and practical systems and selected the technologies.

The research gap is not the absence of an algorithm. It is the absence of an integrated, honest test, on point-in-time large-cap stocks and after costs, of whether machine-learning ranking, regime exposure and reliability indicators each add value. Chapter 3 describes the methodology used to carry out that test.
