# CHAPTER 1: INTRODUCTION

## 1.1 Introduction

A self-directed investor choosing shares from the largest United States companies does not lack information. Every month there are price charts, brokerage research, analyst ratings, financial news and social media opinion on all 500 members of the Standard and Poor's 500 (S&P 500). What the investor lacks is a disciplined way to compare these companies and to check, before committing money, whether a selection rule would have worked in the past under realistic conditions. The 2024 National Financial Capability Study shows how widely United States investors differ in investment knowledge, information sources and willingness to take risk (FINRA Investor Education Foundation, 2025). Academic research does not close the gap on its own. McLean and Pontiff (2016) show that many published return predictors weaken once they are published, and Jensen et al. (2023) show that even replicable factors behave differently across markets and periods. A careful reader of the literature still cannot tell which signals work today, for which stocks, and after costs.

This project addresses one bounded version of that problem. Each month it ranks the stocks that are members of the S&P 500 at that time, builds a ten-stock shortlist and portfolio from the ranking, decides how much of the portfolio to hold in shares rather than cash using a transparent market rule, and reports whether the evidence behind the month's ranking is strong or weak. The user always makes the final decision. The system is a research and decision-support tool. It is not investment advice.

The project is also an evaluation study. A ranking system is only useful if its claims survive a fair test. The project therefore puts as much effort into the test as into the models:

- **No survivorship:** the stock universe changes over time exactly as the index did, including companies that were later removed.
- **No look-ahead:** each feature uses only information that was public on the decision date.
- **Unseen months:** models are refitted once a year and then judged on months they have never seen.
- **Costs:** results are reported after transaction costs.
- **Rules first:** the success criteria were written down before each experiment was run.

The rest of this chapter explains the problem background, states the aim, objectives and research questions, defines the scope and benefits, and outlines the project plan and the structure of this report.

## 1.2 Problem Background

Until about two decades ago, a private investor who wanted to know how a stock-selection rule would have performed historically had few practical options. The data, computing power and statistical software needed for such a test were expensive and mostly held by institutions. Three things have changed this:

- electronic market records and licensed data terminals;
- cheap computation;
- open-source data-science libraries.

Together they make it possible to build and test a monthly ranking system at the scale of a student project (Gu et al., 2020; Kelly & Xiu, 2023). The ability to run such tests easily has created its own problem: it is now easy to try many rules and report only the best one (Harvey & Liu, 2021). The problem background therefore has three parts: the investor's comparison problem, the modelling problem of ranking and exposure, and the evidence problem of testing honestly.

### 1.2.1 Investor Decision and Comparison Problem

The intended user may follow hundreds of large companies but can study only a handful in depth each month. Commercial stock screeners such as Finviz (2026) and TradingView (2026) help narrow the list with filters, for example price above a moving average or valuation below a threshold. A screener shows what passes the filter today. It does not show whether the same filter, applied every month in the past, would have chosen stocks that beat the market after costs. A filter that looks sensible may in fact select volatile, illiquid or persistently weak stocks.

The comparison problem is therefore not a shortage of opinions. The user needs to see how a monthly shortlist would have performed historically, with the limits of that evidence stated clearly. This project provides that: a monthly ranking together with its historical out-of-sample record, measured the same way for every method.

### 1.2.2 Ranking, Exposure and Recommendation Reliability

The central prediction task is relative rather than absolute. The question is not "what will Apple's share price be next month?" but "which of this month's S&P 500 members are likely to do better than the others?" The efficient market hypothesis predicts that publicly available information should already be reflected in prices, which makes such predictions difficult (Fama, 1970). The literature also records exceptions:

- **Momentum:** stocks with strong returns over the previous three to twelve months have tended to keep outperforming over the following months (Jegadeesh & Titman, 1993).
- **Machine learning:** recent studies report that flexible models can combine many company characteristics into useful forecasts (Gu et al., 2020; Leippold et al., 2022; Kelly et al., 2024).

The same studies warn that most of the gains come from small and illiquid stocks and shrink sharply among the largest, most heavily analysed companies once costs are counted (Avramov et al., 2023). Whether machine learning adds value for S&P 500 members, after costs, is therefore an open and practical question.

A ranking is also not a full investment decision. The same shortlist carries different risk in a calm rising market than in a falling one. Ang and Bekaert (2002) show that information about the market state can change optimal allocations, and volatility-managed and trend-following rules are widely used to reduce exposure in turbulent periods (Harvey et al., 2018; Shu et al., 2024). The project therefore separates two decisions: which stocks to hold (the ranking) and how much to hold in stocks at all (the regime-based exposure).

Finally, a ranked list looks equally confident in every month, even when the models disagree, when the scores of the tenth and eleventh stocks are almost equal, or when data are missing. A useful system should say when its evidence is weak. The project tests whether simple reliability indicators can identify such months, rather than presenting model scores as probabilities they are not (Guo et al., 2017).

### 1.2.3 Data Integrity and Evidence Boundary

How credible a backtest is depends on its data. Two problems matter most for stock-selection research:

- **Survivorship bias:** if the test universe contains only companies that are still listed today, every company that failed, was acquired or was removed from the index is missing. The historical results then look better than any investor could have achieved (Brown et al., 1992; Shumway, 1997).
- **Look-ahead bias:** if a feature uses information that was published after the decision date, such as a quarterly report released weeks after the quarter ended, the test is contaminated by the future.

The Investigation Report (IR) identified survivorship as the largest risk of its planned design. That design used a freely available snapshot of current S&P 500 companies, which could only support a fixed-survivor sample of 306 candidates. During development the project gained access to LSEG Workspace through the university. This made it possible to rebuild the true monthly membership of the S&P 500 from December 2015 onwards, including 104 companies that were members at the start but later delisted, merged or renamed. It also provided the dates on which each company's financial statements became public. The data boundary of this report is therefore stronger than the IR anticipated: the universe is point-in-time rather than survivor-only. Chapter 4 explains the change, which also responds to the IR feedback on the data gate.

### 1.2.4 Problem Statement

Taken together, these three strands define the problem this project addresses:

- **No repeatable test:** individual investors lack a repeatable way to check whether a monthly stock-selection rule would have worked for large United States companies after costs.
- **More than one decision:** published evidence that machine learning improves stock selection is weakest for exactly these companies, and a complete decision also needs an exposure rule and an honest statement of how reliable each month's ranking is.
- **Credibility:** any answer is credible only if the test avoids survivorship and look-ahead bias and limits the number of variants tried.

The project therefore asks whether a set of declared ranking methods can produce useful monthly orderings of point-in-time S&P 500 members, whether a separate regime-based exposure rule improves the resulting portfolio, and whether reliability indicators can distinguish stronger from weaker recommendations.

## 1.3 Project Aim

To develop and evaluate a regime-aware machine learning system that ranks large-capitalization United States stocks each month, controls portfolio exposure with a transparent market rule, and communicates the reliability of its recommendations, using point-in-time data and pre-registered tests.

## 1.4 Objectives

The objectives below keep the content of the IR objectives. In response to the IR feedback, each now states a measurable success criterion that was fixed before the corresponding experiment was run (Chapter 3, Section 3.4).

1. To construct a point-in-time monthly dataset of S&P 500 members from December 2015 to September 2026 using licensed LSEG data, with at least 500 members at every decision date, a market-capitalization-weighted reconstruction that tracks the S&P 500 Total Return index with a correlation of at least 0.99, and an automated test showing that no future information enters any feature.
2. To build and compare a transparent momentum-risk heuristic, Elastic Net and XGBoost LambdaMART over 92 out-of-sample months with yearly walk-forward refits. One method is judged better than another only if the paired differences in NDCG@10 and in rank information coefficient are both positive with a Newey-West t-statistic of at least 2.
3. To evaluate whether rule-based regime exposure improves an otherwise identical fully invested, equal-weighted top-10 portfolio after 10 basis points of transaction costs. An improvement is claimed only if the Sharpe ratio, the Sortino ratio and the maximum drawdown all improve, with a 90% block-bootstrap interval of the Sharpe difference that excludes zero.
4. To develop reliability indicators of model agreement, rank margin, ranking stability and data quality, and to test whether they separate stronger from weaker months (Newey-West t of at least 2 and a bootstrap interval excluding zero). The results are delivered through a precomputed dashboard and a paper-trading deployment that uses only unseen data.

### Research Questions

- **RQ1.** How do the transparent momentum-risk heuristic, Elastic Net and XGBoost LambdaMART differ in out-of-sample monthly ranking performance on point-in-time S&P 500 members?
- **RQ2.** Does regime-dependent equity exposure improve risk-adjusted returns and drawdowns compared with an otherwise identical fully invested portfolio?
- **RQ3.** Do model agreement, rank margin, ranking stability and data quality identify months in which the top-ranked recommendations are more or less reliable?

Table 1.1 links each research question to its objective and to the evidence that answers it.

| Research question | Objective | Main evidence | Chapter |
|---|---|---|---|
| (all) | 1. Point-in-time dataset | Membership counts, index reconstruction, leakage test | 4 |
| RQ1 | 2. Ranking comparison | NDCG@10, rank IC, paired Newey-West tests, top-10 portfolios | 5.2.1 |
| RQ2 | 3. Regime exposure | Sharpe, Sortino and drawdown differences with bootstrap intervals | 5.2.2 |
| RQ3 | 4. Reliability and delivery | Indicator–outcome tests, abstention test, dashboard, paper trading | 5.2.3, 5.3 |

Table: Research questions, objectives and evidence

## 1.5 Scope

Table 1.2 summarises what the project covers and where its boundaries lie.

| Area | In scope | Boundary |
|---|---|---|
| Market and universe | S&P 500 members at each month-end (point-in-time), including later-delisted companies | United States large capitalization only. No small caps, other countries or other asset classes |
| Period | Development sample: decisions December 2015 to September 2026 (test months January 2019 to August 2026). Confirmation sample: 2006 to 2015 | The confirmation sample was used once only (30 Nov 2026) |
| Decision frequency | One decision per month at the month-end close; trades at the next session | No intraday, daily or high-frequency trading |
| Target | Next-month total return of each stock, ranked within the month | Not a price forecast or a probability |
| Features | 38 features: 12 price, 16 fundamental, 10 analyst | No news sentiment, alternative data or text |
| Models | Momentum-risk heuristic, Elastic Net (Ridge substitute), LambdaMART. Extensions: Random Forest, XGBoost, multilayer perceptron, ensemble | No deep sequence models or reinforcement learning |
| Exposure | Two transparent rules: a 10-month trend rule and a volatility target | Not a market-crash predictor |
| Portfolio | Equal-weighted top-10 (top-5 robustness), one share class per company, monthly rebalance, 10 basis point costs (5 and 25 basis point sensitivity) | Long-only. No short selling, leverage or optimizer |
| Reliability | Agreement, margin, stability and data quality, mapped to normal, cautious or no strong recommendation | Not calibrated probabilities |
| Delivery | Precomputed Streamlit dashboard; Alpaca paper-trading demonstration | No real money. No training inside the dashboard |

Table: Project scope and boundaries

### 1.5.1 Tasks to be Executed

The project carries out six tasks, in the order of the CRISP-DM phases described in Chapter 3:

1. Build and validate the point-in-time universe and the monthly feature and label panel from LSEG data.
2. Fit and compare the ranking methods chronologically.
3. Evaluate regime-controlled exposure on the index and on the model portfolios.
4. Compute and test the reliability indicators.
5. Diagnose the results: why the models did or did not add value.
6. Deploy the results in a dashboard and a paper-trading pipeline.

Any experiment beyond the pre-registered plan is labelled as an exploration and counted. Sixty-four strategy variants were tried in total.

### 1.5.2 Constraints and Boundaries

The project does not include:

- news or social-media sentiment;
- reinforcement learning;
- intraday or high-frequency prediction;
- automated trading with real money;
- large neural architecture searches;
- an investment chatbot.

These exclusions keep the research questions measurable and limit the number of hypotheses tested (Bailey et al., 2017). The IR also excluded paper trading. A paper-trading demonstration was added late in the project, for reasons given in Chapter 5. It uses a simulated broker account only, and it is reported as a demonstration of deployment, not as evidence of performance.

The main remaining constraints are these:

- **Data licence:** LSEG data are licensed through the university terminal and cannot be redistributed. Only aggregated results appear in this report and the dashboard.
- **Short test period:** the development test period is 92 months long, and it contains mostly fast market recoveries rather than long bear markets.
- **One-month horizon:** returns over one month are very noisy, which limits the statistical power of any test (Chapter 5).

### 1.5.3 Target User

The design target is a financially literate, self-directed retail investor who:

- reviews United States large-capitalization stocks about once a month;
- understands that a model's output is uncertain;
- wants evidence rather than tips.

This is a bounded user profile, not every retail investor. The system supports comparison and portfolio review but does not assess personal suitability, risk tolerance or tax position. The final decision always remains with the user. A secondary audience is students and researchers who want a worked example of an honest backtesting framework.

## 1.6 Potential Benefits

### 1.6.1 Tangible Benefits

The project delivers six tangible outputs:

- **A dataset:** a reproducible point-in-time monthly panel of S&P 500 members, with documented timing rules and automated leakage tests.
- **An evaluation:** an out-of-sample comparison of eight ranking methods, with portfolio results after costs.
- **Exposure results:** results for two exposure rules on three base portfolios.
- **A reliability test:** a tested reliability classification for every month.
- **A dashboard:** a plain-language dashboard that shows the results to a non-specialist.
- **A paper-trading pipeline:** turns a new month-end data extract into ranked picks and broker orders in a simulated account.

### 1.6.2 Intangible Benefits

The intangible benefits are transparency and better judgement:

- **Clearer judgement:** the user sees how data quality, market conditions and model disagreement affect a recommendation, and learns to treat any backtest with appropriate scepticism.
- **For researchers:** the project shows how a negative result can be established carefully, by fixing the rules in advance, by counting variants and by explaining the result with diagnostics.

### 1.6.3 Relationship to Sustainable Development Goal 9

The project relates to Sustainable Development Goal 9 (industry, innovation and infrastructure), specifically Target 9.5, which calls for enhanced scientific research and technological capabilities (United Nations, 2026). It contributes in three ways:

- an open, reproducible research method;
- tested data-quality and model controls that others can reuse;
- a working deployment that shows the method running on new data.

Impact would be demonstrated by others reproducing or extending the framework, and by the live paper-trading record over time. The project does not claim to raise investor wealth or financial inclusion directly.

## 1.7 Overview of the FYP Documentation

The report follows the CRISP-DM process and is organized in six chapters:

- **Chapter 2** reviews the literature: the development of quantitative investing, stock-selection formulations, financial signals, machine-learning models, market regimes, reliability, explainability and credible evaluation. It then compares the most similar published studies and systems and the technical tools.
- **Chapter 3** explains the choice of CRISP-DM and describes each phase as applied in this project, including the evaluation rules fixed before testing.
- **Chapter 4** covers data collection from LSEG, data pre-processing, data understanding and model building.
- **Chapter 5** reports the model evaluations for each research question, the diagnostics, the risk-reduction explorations, the comparison with similar works, testing evidence and the deployed dashboard and paper-trading system.
- **Chapter 6** critically evaluates the project against its objectives, discusses its limitations and recommends future work.

The appendices contain the project proposal form, ethics form, supervisor log sheets, poster, Gantt chart, sample code and similarity report.

## 1.8 Project Plan

The project plan follows the six phases of CRISP-DM (Wirth & Hipp, 2000). Table 1.3 compares the plan in the IR with what actually happened. The main change came during data preparation. The original data source could not support a credible universe, so the project moved to LSEG data in November 2026 and rebuilt the pipeline around it.

| CRISP-DM phase | IR plan | Actual | Main output |
|---|---|---|---|
| 1. Business understanding | 25 May – 17 Jul 2026 | As planned (IR) | Problem, aim, research questions, literature |
| 2. Data understanding | 15 Jun – 5 Aug 2026 | IR data audit; Oct 2026 verification of the original source | Evidence that the survivor sample was inadequate |
| 3. Data preparation | 6 Aug – 16 Oct 2026 | Oct – mid Nov 2026 on the original data; 22–28 Nov 2026 point-in-time membership and LSEG extraction | Point-in-time panel of 65,443 stock-months |
| 4. Modelling | 5 Oct – 20 Nov 2026 | 24–29 Nov 2026 | Walk-forward scores for eight methods |
| 5. Evaluation | 9 Nov – 18 Dec 2026 | 29 Nov 2026 onwards; confirmation run once on 30 Nov 2026 | Answers to RQ1–RQ3, diagnostics |
| 6. Deployment | 1 Dec 2026 – 8 Jan 2027 | 29 Nov – 15 Dec 2026 | Dashboard, paper trading, this report |

Table: CRISP-DM project plan, planned against actual

[[USER: Check the "Actual" dates against your own records, and update the Gantt chart in Appendix E to match.]]

The submission deadline of 16 December 2026 replaces the IR's planned completion date of 8 January 2027. The presentation follows in January 2027.

## 1.9 Chapter Summary

This chapter introduced the problem of testing monthly stock-selection rules for large United States companies, explained why ranking, exposure and reliability are treated as separate decisions, and described how the project moved from the IR's fixed-survivor design to a point-in-time universe. It stated the aim, four measurable objectives and three research questions, defined the scope and the target user, and set out the CRISP-DM project plan. Chapter 2 reviews the literature on which these decisions rest.
