# CHAPTER 2: LITERATURE REVIEW

## 2.1 Introduction

This chapter builds the research basis for the system. It treats the project as an investment decision first and a machine-learning task second. A monthly stock-selection decision has several steps, and each step has its own literature:

1. Financial signals summarize what is known about each company at the end of the month.
2. A ranking model orders the eligible stocks.
3. A portfolio rule turns the ranking into holdings.
4. A regime rule decides how much of the portfolio is exposed to the stock market.
5. Reliability indicators and explanations describe how much the result should be trusted, and why a stock scored as it did.

Treating these as separate steps prevents a model score from being mistaken for a complete investment decision (Ang & Bekaert, 2002).

The chapter follows that sequence:

- **Section 2.2 (domain research):** the development of investment analysis, the ways in which stock selection can be framed as a prediction problem, the financial signals used as features, the model families, market regimes and portfolio construction, reliability and explainability, and the conditions for a credible evaluation.
- **Section 2.3:** compares the most similar published studies and practical systems.
- **Section 2.4:** reviews the technologies and defines the quantities used in later chapters.
- **Section 2.5:** summarizes the research gap.

### 2.1.1 Literature Search and Evidence Selection

The review is a structured narrative review rather than a formal systematic review. It brings together several research streams (finance, machine learning and research methodology), so a narrative structure is appropriate. It still uses explicit search terms, selection rules and critical comparison to limit selection bias (Green et al., 2006).

**Sources searched:**

- Google Scholar and Scopus;
- publisher platforms (Oxford Academic, ScienceDirect, Wiley Online Library, SpringerLink, INFORMS and Taylor & Francis);
- SSRN and arXiv for working papers;
- official documentation for software and data providers.

**Search terms** combined a financial decision with a method, for example "cross-sectional stock return prediction machine learning", "learning to rank stock selection", "volatility-managed portfolio", "regime switching asset allocation", "survivorship bias delisting returns", "backtest overfitting" and "explainable artificial intelligence finance". Citation chaining, both backwards to foundational work and forwards to recent studies, found further sources.

**Inclusion rules:**

- **Peer review first:** peer-reviewed articles were preferred for empirical claims.
- **Foundational works:** classic papers were kept where they define a concept still used by the project, such as portfolio selection, momentum, the efficient market hypothesis or LambdaMART.
- **Recency:** for evolving empirical and technical topics, the review concentrates on 2021–2026 publications, in line with the IR feedback.
- **Comparable detail:** a similar work was included only if it reported its market, universe, period, predictors, target, model, validation method and portfolio translation in enough detail to compare it with this project.

**Exclusion rules:** studies that predicted exact prices, or that omitted essential methodological details, were excluded.

Claims were mapped at sentence level:

- definitions and model properties cite their original or authoritative source;
- empirical claims cite the study that produced the evidence;
- project decisions are presented as interpretations of that evidence.

Conflicting findings were kept where they show sensitivity to market, period, firm size, target construction or model specification, because a seemingly general result in finance can be produced by small stocks, a particular period or extensive model selection (Avramov et al., 2023; Azevedo et al., 2023).

| Element | Rule applied | Reason |
|---|---|---|
| Review type | Structured narrative review | Covers several research streams without claiming systematic completeness |
| Source hierarchy | Peer-reviewed articles, then foundational books and official technical documentation, then clearly labelled working papers | Matches the strength of evidence to the type of claim |
| Recency window | 2021–2026 preferred for empirical and technical topics | Captures current evidence and tool behaviour |
| Similar-work check | Market, universe, dates, data, target, validation, portfolio, costs and bias checked | Prevents comparison of incompatible headline results |
| Claim placement | Citation follows the sentence or clause it supports | Avoids one citation appearing to support unrelated claims |

Table: Literature search protocol

## 2.2 Domain Research

### 2.2.1 Investment Analysis and Its Limitations

#### Development of investment analysis and quantitative finance

Investment analysis began as a discipline of judgement focused on individual companies. Graham and Dodd (1934) set out a method of valuing a company from its accounts, financial condition and competitive position rather than from its price movements, and this became the basis of professional security analysis. Fundamental analysis links price to the economics of the business, but it depends on assumptions about growth, margins and discount rates, so two competent analysts can reach different conclusions from the same information.

Technical analysis took a different route, studying prices, returns and trading volume on the assumption that market behaviour may persist or reverse. The efficient market hypothesis challenged it directly. In its weak form, past trading information is already reflected in prices, so simple historical rules should not earn abnormal returns after costs (Fama, 1970). The evidence did not settle the question cleanly. Short-horizon reversal (Lehmann, 1990) and intermediate-horizon momentum (Jegadeesh & Titman, 1993) were both documented, and their strength depends on horizon, market and period. Technical information is therefore neither worthless nor a reliable trading law. It supplies hypotheses that must be tested out of sample.

Portfolio theory moved analysis from single securities to combinations of risk and return:

- **Markowitz (1952)** formalized diversification using expected returns, variances and covariances.
- **Sharpe (1964)** related an asset's expected return to its exposure to the market, its beta.
- **Fama and French (1993)** documented size and value effects that a single market beta could not explain.
- **Carhart (1997)** added momentum as a fourth factor.

These models made assumptions explicit and gave standard yardsticks for comparing portfolios. They also showed that estimated inputs are noisy. Optimized portfolios built on estimated means and covariances can perform worse than simple equal weighting (DeMiguel et al., 2009).

Growing computing power and electronic databases then made systematic testing practical on a large scale. They also produced what is often called the "factor zoo": hundreds of published return predictors, many of them correlated and some of them false discoveries. Several studies have measured how much of this literature holds up:

- **Harvey et al. (2016)** argued that, given the number of tests run, a new factor should need a t-statistic of about 3 rather than 2 to count as a discovery.
- **McLean and Pontiff (2016)** found that the returns of published predictors fall substantially after publication.
- **Harvey and Liu (2021)** proposed a bootstrap method for separating genuine factors from "lucky" ones.
- **Chen and Zimmermann (2022)** reproduced over 200 published characteristics and found that most clearly significant ones replicate.
- **Jensen et al. (2023)** found that most factors replicate and work out of sample across 93 countries once publication bias and multiple testing are modelled.

This debate defines the standard of evidence for the present project:

- results must be tested out of sample;
- the number of variants tried must be counted;
- a single good backtest is not a discovery.

Quantitative methods are no longer limited to institutions. Free or low-cost screeners and charting platforms (Finviz, 2026; TradingView, 2026), open-source data-science software and academic data access have brought systematic analysis within reach of individuals and students. This project operates at a monthly decision frequency, with no automated execution against real money, and uses "quantitative" in the sense of repeatable, testable rules rather than speed.

#### Limitations of traditional, statistical and systematic approaches

Each approach has characteristic strengths and weaknesses:

- **Discretionary analysis** can include context that is hard to encode, but it cannot be applied with equal care to 500 companies every month, and different analysts weigh evidence differently.
- **Static screens** are fast and transparent, but they treat a stock just below a threshold as completely different from one just above it, and they do not learn how signals combine (Finviz, 2026).
- **Linear factor models** are parsimonious but may miss interactions and drift over time (Fama & French, 1993).
- **Machine-learning models** can search a much larger set of relationships, but that flexibility raises the risk of overfitting and makes explanation harder (Gu et al., 2020; Kelly & Xiu, 2023).

Three further difficulties are specific to return prediction:

1. **Low signal-to-noise.** Expected returns vary much less than realized returns, which include market shocks, company events and data errors. Gu et al. (2020) describe stock-return prediction as a low signal-to-noise problem in which an out-of-sample R² of well below 1% can still be economically useful.
2. **Non-stationarity.** Relationships change as investors learn, regulation and market structure change, and published predictors are traded away (McLean & Pontiff, 2016). Momentum can crash in sharp market rebounds after periods of stress (Daniel & Moskowitz, 2016).
3. **Implementation.** A characteristic that predicts returns on paper may be concentrated in small, illiquid stocks, and turnover costs can consume an apparent premium (Novy-Marx & Velikov, 2016; Frazzini et al., 2018).

Together these points mean that a high in-sample fit says little about whether a rule will work. An operational system has to define:

- what information is available on each decision date;
- how missing data are treated;
- when and how the model is re-estimated;
- how scores become holdings;
- how later outcomes are kept out of training.

The project therefore keeps traditional methods in the roles where they are strongest. Features are grounded in financial hypotheses. A transparent momentum-risk heuristic is the non-machine-learning baseline. A regularized linear model is the simple comparator. Equal weighting avoids over-confidence in estimated return sizes (DeMiguel et al., 2009). Flexible models are tested against these baselines rather than assumed to be better.

### 2.2.2 Stock Selection Problem and Prediction Formulations

The user's task is to compare the eligible large companies each month and produce a shortlist. The way this is framed as a prediction problem determines what the model learns.

**Price forecasting** is not suitable. A future dollar price depends on the current price level, market movements and corporate actions, and errors cannot be compared across stocks.

**Return regression** removes the price level and predicts a numerical return, either raw or relative to a benchmark. Ordinary least squares, Ridge, Lasso and Elastic Net all fit this formulation. Its advantage is that the prediction has an economic meaning. Its weaknesses are:

- mean squared error gives extreme observations a disproportionate influence;
- it treats an error at the bottom of the list the same as an error at the selection boundary (Hastie et al., 2009).

A model can have a lower average error and still choose a worse top ten.

**Classification** converts the target into outperform or underperform. It is simple, but the threshold is arbitrary, and a high accuracy can coexist with a portfolio that adds no value when most stocks move with the market. Predicted class probabilities are also often poorly calibrated (Guo et al., 2017).

**Ordinal classification** groups returns into ordered classes such as quintiles. It reduces sensitivity to extremes, at the cost of losing information within each group.

**Learning to rank** treats each month as a query and learns the ordering of stocks directly:

- **Pointwise** methods score each stock separately.
- **Pairwise** methods learn which of two stocks should rank higher.
- **Listwise** methods optimize a measure of the whole ordered list.

LambdaRank adjusts training gradients by how much swapping two items would change a ranking measure such as the normalized discounted cumulative gain (NDCG). LambdaMART combines these gradients with boosted regression trees (Burges, 2010). Poh et al. (2021) applied learning-to-rank methods to cross-sectional momentum strategies and reported better sorting performance than traditional regression and classification. They later extended this with context-aware ranking for currency strategies (Poh et al., 2022).

Ranking matches the shortlist decision more closely than average prediction error does, but it has its own risk. NDCG rewards placing the highest-graded items at the top, and with a gain function of 2^grade − 1 the extreme winners dominate. Volatile stocks produce more extreme winners as well as extreme losers. Chapter 5 shows that this property can make a riskier model look better on NDCG without any real ranking skill, which is why this project never judges a model on NDCG alone.

No single formulation gives all the evidence needed. The project uses:

- **ranking** as the primary decision formulation, because the user needs an ordered shortlist;
- **a continuous target** for the regression models (the within-month percentile rank of next-month total return), with raw returns used for the rank information coefficient (IC) and for portfolio accounting.

This dual treatment lets a pointwise model (Elastic Net or Ridge) be compared fairly with a ranking-specific model (LambdaMART), without assuming that they optimize the same quantity. Figure 2.1 shows the separation of training, scoring, ranking, selection and portfolio construction described by Poh et al. (2021). This project follows the same separation with its own monthly groups, long-only top-10 portfolio and reliability layer.

![Cross-sectional learning-to-rank strategy pipeline. Source: reproduced from Exhibit 6 of Poh et al. (2021), CC BY 4.0 [[USER: insert IR Figure 3 image]]](USER)

### 2.2.3 Financial Signals and Feature Design

Every feature in the project must represent a stated financial hypothesis, not a cosmetic transformation of the same price series. Overlapping indicators increase collinearity, make feature importance unstable and give the model more chances to fit noise. Compared with the IR, the feature design changed in one important respect. The IR planned about 15 price-based features because fundamental data with publication dates were not available. LSEG provided quarterly statements with their original announcement dates and monthly analyst consensus snapshots. The project therefore adds fundamental and analyst families, giving 38 features in three families (Chapter 4, Table 4.4).

#### Momentum, reversal and trend

**Momentum** is the tendency of recent relative winners to keep outperforming. Jegadeesh and Titman (1993) documented it for holding periods of three to twelve months. Carhart (1997) showed that it explains part of mutual-fund performance. Ehsani and Linnainmaa (2022) find that much of individual-stock momentum reflects momentum in factor returns, which suggests it acts partly as a timing mechanism. Kelly et al. (2021) show that momentum and other past-return characteristics also predict a stock's future beta, so part of what looks like a momentum profit is compensation for changing market exposure. This point matters for interpreting the results in Chapter 5.

**Short-term reversal** works in the opposite direction at a one-month horizon, consistent with temporary price pressure and liquidity effects (Lehmann, 1990). Combining all recent returns into one signal would therefore mix effects with opposite signs. The standard solution, followed here, keeps them separate:

- 12-month momentum skipping the most recent month (`mom12_1`);
- 6-month momentum skipping the most recent month (`mom6_1`);
- last month's return as its own feature (`mom1`).

**Nearness to the 52-week high** (`hi52`) is included as a further trend signal.

Momentum is also state-dependent. Daniel and Moskowitz (2016) show that it can crash during sharp rebounds after market panics. More recently, Murray et al. (2024) used machine learning on historical price paths and found that the resulting forecasts predicted returns even among the largest 500 stocks. Jiang et al. (2023) reached a related result by applying convolutional neural networks to images of price charts. This makes price-based features a credible starting point for large-cap ranking.

#### Risk features

The risk features each measure a different thing:

- **Realized volatility** (`vol63`): the standard deviation of daily returns. It treats gains and losses equally.
- **Downside deviation** (`down63`): considers only negative returns, so it is closer to harmful variation (Sortino & Van der Meer, 1991).
- **Maximum drawdown** (`mdd252`): the largest peak-to-trough fall over the past year. It captures path dependence.
- **Beta** (`beta126`): measures co-movement with the market (Sharpe, 1964).
- **Idiosyncratic volatility** (`idio126`): measures the remaining stock-specific variation.
- **Maximum daily return** (`max21`): the largest daily return in the past month, which captures lottery-like behaviour.

These features describe recent risk rather than predicting a crisis. They allow the heuristic to penalize unstable winners, and they let non-linear models test interactions between risk and other signals. They also matter for diagnosis. Chapter 5 shows that the models' main learned behaviour was a tilt towards high-beta stocks, which could only be detected because beta was measured.

#### Size and liquidity

Market capitalization (`logcap`) and dollar trading volume (`logdvol`) describe size and tradability. Amihud (2002) links illiquidity to expected returns, and trading costs rise with lower liquidity and larger trade size (Frazzini et al., 2018). Within the S&P 500 all stocks are liquid by most standards, but size still varies by a factor of several hundred, so these features remain informative. Both are log-transformed and then ranked because their distributions are highly skewed.

#### Fundamental features

Accounting characteristics are among the most studied predictors in asset pricing, and Jensen et al. (2023) group the replicable ones into themes such as value, profitability, investment, accruals and leverage. The project uses 16 fundamental features computed from quarterly statements (Chapter 4):

- **Value:** book-to-market (`bm`), earnings-to-price (`ep`), sales-to-price (`sp`) and cash-flow-to-price (`cfp`). These are rooted in the value effect (Fama & French, 1993).
- **Profitability:** return on assets (`roa`), return on equity (`roe`), gross profits to assets (`gpa`) and operating margin (`opm`).
- **Investment, growth and quality:**
  - accruals (`accruals`);
  - asset growth (`agr`);
  - sales growth (`sgr`);
  - year-on-year earnings change (`eps_chg`).
- **Financial structure:** leverage (`lev`), capital expenditure to assets (`capex_ta`), cash to assets (`cash_ta`) and the current ratio (`curr`).

Leippold et al. (2022) found that fundamental and liquidity signals were the strongest predictors in China, unlike the United States, where price trends dominated. This is a reminder that which signals matter depends on the market.

The essential requirement for fundamental features is **point-in-time availability**. A balance sheet dated 31 March is not known on 31 March. It becomes public weeks later, when the company announces its results. Using it from the period-end date would introduce look-ahead bias. The project therefore uses each statement only from its original announcement date, with a conservative 90-day lag when no date is recorded, and uses figures as originally reported rather than later restated values.

#### Analyst features

Analyst forecasts summarize the expectations of professionals who follow each company. The project uses ten analyst features from monthly consensus snapshots:

- forward earnings yield (`fy1_ep`);
- three-month revisions of earnings and revenue forecasts (`rev3_eps`, `rev3_rev`);
- forecast dispersion (`disp`);
- the number of analysts (`log_nest`);
- expected growth to the second fiscal year (`fy2_g`);
- long-term growth forecasts (`ltg`);
- the mean recommendation and its change (`rec_mean`, `rec_chg3`);
- target-price upside (`tp_up`).

Cao et al. (2024) show that combining human analyst information with machine learning predicts stock returns better than either alone, and that analysts add most where institutional knowledge matters. Analyst data have a subtle timing problem of their own. When a company's fiscal year ends, the "current year" forecast rolls forward to the next year, and a naive three-month revision then compares forecasts for two different years. Chapter 4 describes how this roll was detected and corrected. It affected about 30% of all revisions in the panel.

#### Market context

Two market-level variables describe the regime: the trend of the S&P 500 Total Return index relative to its 10-month average (`spx_trend`), and recent market volatility (`mkt_vol63`). They are the same for all stocks in a month. They are used for the regime rules and tested as optional model inputs, not as stock-ranking features in the main feature set.

#### Transformation

Features are converted to cross-sectional percentile ranks within each month. This has four advantages:

- it removes differences of scale between features;
- it makes every feature robust to outliers;
- it removes market-wide shifts between months;
- it matches the relative nature of the decision.

Gu et al. (2020) and Kelly and Xiu (2023) use the same approach. Missing values are set to the neutral rank of 0.5, so a missing feature neither helps nor hurts a stock's score. Ranking replaces the winsorization step planned in the IR, which needed thresholds estimated inside each training fold.

| Feature family | Examples | Economic role | Main limitation | Project treatment |
|---|---|---|---|---|
| Momentum and trend | `mom12_1`, `mom6_1`, `hi52` | Continuation of relative strength | Crashes in sharp rebounds | Skip the latest month; separate reversal feature |
| Reversal | `mom1` | Short-term price pressure | Overlaps with liquidity effects | Kept as its own feature |
| Risk | `vol63`, `down63`, `beta126`, `mdd252` | Total, downside and market risk | Backward-looking | Risk penalties and model inputs; beta used in diagnosis |
| Size and liquidity | `logcap`, `logdvol` | Capacity and attention | Highly skewed | Log transform, then rank |
| Fundamentals | `bm`, `gpa`, `agr`, `lev` | Value, profitability, investment, structure | Publication lag, restatements | Announcement-date timing, as-reported values |
| Analyst | `rev3_eps`, `tp_up`, `disp` | Expectations and their changes | Fiscal-year roll, coverage gaps | Roll correction, neutral rank when missing |

Table: Feature families, roles and treatment

### 2.2.4 Machine Learning Model Selection

The project compares several model families. Each answers a different question about whether more flexible learning adds value.

#### Transparent heuristic

A fixed-weight score combines momentum and risk ranks. It has no fitted parameters. It answers the question "does any learning beat a sensible rule of thumb?", and it is the baseline that complexity must beat.

#### Regularized linear models

Linear regression on many correlated features is unstable: individual coefficients can swing while the overall prediction barely changes.

- **Ridge** regression shrinks coefficients towards zero.
- **Lasso** sets some exactly to zero.
- **Elastic Net** combines both penalties and handles groups of correlated predictors better than Lasso alone (Zou & Hastie, 2005).

The IR selected Elastic Net as the linear comparator. A known risk with very noisy targets is that cross-validation chooses a penalty strong enough to shrink every coefficient to zero, so the model predicts a constant. Chapter 5 reports that this happened in every year of the walk-forward test. Ridge, which shrinks without zeroing, was therefore used as the labelled substitute.

#### Tree ensembles

Decision trees split the feature space into regions and can capture non-linear effects and interactions without specifying them in advance (Hastie et al., 2009).

- **Random forests** average many trees grown on bootstrap samples with random feature subsets, which reduces variance (Breiman, 2001).
- **Gradient boosting** adds trees one at a time, each fitted to the errors of the current model (Friedman, 2001).
- **XGBoost** is a regularized, efficient implementation of boosting that supports both regression and ranking objectives (Chen & Guestrin, 2016).

In comparative studies, tree ensembles are usually among the best performers for cross-sectional return prediction (Gu et al., 2020; Drobetz & Otto, 2021; Hanauer & Kalsbach, 2023). Outside finance, a large benchmark found that tree-based models remain state of the art on medium-sized tabular datasets and outperform deep neural networks there (Grinsztajn et al., 2022; Shwartz-Ziv & Armon, 2022). The project's panel is exactly this kind of data.

#### Learning to rank

**LambdaMART**, implemented as XGBoost's ranking objective, uses each month as a query group and optimizes NDCG directly (Burges, 2010; XGBoost developers, 2026). It tests whether a ranking-specific objective improves the shortlist compared with pointwise regression.

#### Neural networks

A **multilayer perceptron** (MLP) learns non-linear combinations of features through layers of weighted sums and activation functions. Gu et al. (2020) found shallow neural networks among the best models for United States stocks, and later used autoencoder networks to build conditional factor models (Gu et al., 2021). Chen et al. (2024) built deep networks constrained by no-arbitrage conditions. Kelly et al. (2024) argue theoretically and empirically that more complex models can predict returns better even when they fit the training data closely, which they call the "virtue of complexity".

The project uses a small two-layer MLP rather than a large network, for two reasons:

- the panel has about 60,000 training rows at most;
- the literature finds that shallow networks perform as well as deep ones for this task (Gu et al., 2020).

#### Ensembles

Averaging the rankings of several different models usually reduces variance and is a common final step in the literature (Gu et al., 2020). The project's ensemble is the average of five models' percentile ranks.

#### What the evidence says about these models for large stocks

The evidence that machine learning improves stock selection is strongest for broad universes that include small stocks:

- **Gu et al. (2020)** found large gains from neural networks and trees across about 30,000 United States stocks.
- **Leippold et al. (2022)** found similar results in China.
- **Cakici et al. (2023)** found them across many international markets.
- **Drobetz and Otto (2021)** and **Fieberg et al. (2023)** found them for European equities.
- **Hanauer and Kalsbach (2023)** found them for emerging markets.

Several studies show that the gains shrink sharply under realistic conditions:

- **Avramov et al. (2023)** found that excluding microcaps, distressed stocks or volatile periods substantially reduces the profitability of machine-learning signals, and trading costs reduce it further.
- **Leung et al. (2021)** found that the statistical advantage of machine-learning forecasts over linear models does not necessarily translate into an economic one after costs.
- **Azevedo et al. (2023)** applied machine learning to anomaly signals across global stock markets and found that results vary considerably between markets.
- **Blitz et al. (2023)** found that models trained on longer horizons performed better net of costs than one-month models, because they trade less.
- **Howard (2024)** showed that seemingly minor training choices, such as target definition and data treatment, have large effects on results.

Murray et al. (2024) is a notable exception: forecasts from price histories remained strong among the largest 500 stocks.

The literature therefore justifies testing these models on S&P 500 members, but it does not justify expecting them to win. Table 2.3 summarizes the models selected.

| Model | Family | Objective | Role in this project | Key reference |
|---|---|---|---|---|
| MOMRISK | Heuristic | None (fixed weights) | IR baseline without learning | Jegadeesh & Titman (1993) |
| Elastic Net / Ridge | Regularized linear | Squared error | IR linear comparator / substitute | Zou & Hastie (2005) |
| LambdaMART | Boosted trees, ranking | NDCG | IR ranking-specific model | Burges (2010) |
| Random Forest | Bagged trees | Squared error | Extension (needed for RQ3 agreement) | Breiman (2001) |
| XGBoost | Boosted trees | Squared error | Extension | Chen & Guestrin (2016) |
| MLP | Neural network | Squared error | Extension | Gu et al. (2020) |
| Ensemble | Average of 5 ranks | None | Extension; base model for deployment | Gu et al. (2020) |

Table: Model classes compared
