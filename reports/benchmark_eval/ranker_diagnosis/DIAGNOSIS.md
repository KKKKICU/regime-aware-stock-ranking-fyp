# Why LambdaMART trails momentum (run1, 2019-01 → 2026-08) — diagnosis

Descriptive analysis of the existing run1 results; no new strategy was selected or tuned.
Script: `tools/diagnose_ranker.py` (re-creates run1 scores exactly; random_state=0). Tables in this folder.

## Headline finding
**The ranker did not pick worse stocks on average. It picked much riskier ones, and the extra risk
destroyed the compounding.**

| Portfolio | Average return /yr (arithmetic) | Vol | Compound return /yr (CAGR) |
|---|---:|---:|---:|
| MOM top 10 | 25.6% | 31% | 22.9% |
| LMART top 10 | 25.4% | 49% | 13.5% |
| MOM top 50 | 17.1% | 21% | 16.1% |
| LMART top 50 | **19.0%** | 34% | 13.7% |
| SPX | 15.1% | 17% | 14.5% |

Compound return ≈ average return − ½ × variance. At 49% vol that drag is about 12%/yr; at 31% it is
about 5%. The ranker's top decile also had the **highest** average next-month excess return over
equal-weight members (+0.70%/month, against +0.53% for momentum's top decile;
`decile_excess_pct_per_month.csv`). The gap between the two strategies is risk, not ranking skill.

## Diagnosis by component

**1. Learning objective and label (main cause).** The label is the raw next-month return rank, and
`rank:ndcg` rewards getting the top of that ranking right. In any month the raw ranking is dominated
by market direction:

| Feature | IC in up months (60) | IC in down months (32) | Mean IC |
|---|---:|---:|---:|
| beta126 | +0.16 | −0.21 | +0.03 |
| vol63 | +0.12 | −0.18 | +0.02 |
| mom12_1 | −0.03 | +0.09 | +0.01 |

Up months outnumber down months, so "own high-beta, high-volatility stocks" is the pattern that most
often puts names at the top of the label. The model learned that pattern. Its score correlates
+0.65 with vol63, +0.67 with downside vol, +0.44 with beta, −0.56 with max drawdown and **−0.20 with
12-1 momentum** (`lmart_score_vs_features.csv`). Its top 50 sits at the 91st volatility percentile
and the 41st momentum percentile. In effect it is a leveraged market bet on beaten-down volatile
stocks, not a stock-selection model. Nothing in the objective penalises risk, and the portfolio is
equal-weighted, so nothing downstream penalises it either.

**2. Data and training sample.** The 2019 model was trained on 36 monthly cross-sections (2016–2018),
when momentum's IC was **negative** (−0.019). The ranker therefore never saw momentum work. 17,840
rows sounds like a lot, but the true sample is 36 noisy cross-sections. Point-in-time membership
starts in 2015-12, so more history is not available from this snapshot.

**3. Features.** All 12 are price- or volume-based. None has a reliable IC: every test-period
|t| < 1.1, and signs flip between 2019–21 and 2022–26 (`feature_ic_by_period.csv`). With no stable
signal in the inputs, a flexible model fits noise and whatever market-direction structure is in the
label. The academic ML gains (Gu, Kelly & Xiu) depend on fundamental and analyst features, small
caps and long-short portfolios. None of those is present here.

**4. Portfolio construction.** Equal-weight top-k with no volatility control converts the ranker's
risk tilt directly into portfolio volatility (49%), producing a −67% drawdown.

**5. Evaluation.** The test was fair to both models (same window, costs, lag and construction).
But it reported only rank IC (about 0 for both) and compound returns. Decile and arithmetic-return
views like those above are needed to see why the two portfolios differ.

## Momentum is not as strong as its CAGR suggests
- Mean IC was 0.009 (t 0.41). Its decile pattern is flat except the top decile (+0.53%/month), so the
  signal sits only in the extreme tail.
- Of MOM top 10's summed excess return over SPX, **82% came from 5 of the 183 stocks ever held**
  (MU, STX, PLTR, SNDK, AMD), mostly in 2023–2026. In 2019–2021 it lagged SPX by 13.5%/yr.

So momentum is the stronger approach in this evidence: higher CAGR, lower vol and a published
long-run track record. But it is neither statistically significant nor broad-based.

## What this implies
The ranker's failure has a specific, fixable cause: it was asked to predict the wrong thing (the
market-driven raw rank) with no penalty for risk. That justifies **one** principled re-specification.
It does not justify adding model complexity. The expected gain is modest, and momentum stays the
reference to beat.
