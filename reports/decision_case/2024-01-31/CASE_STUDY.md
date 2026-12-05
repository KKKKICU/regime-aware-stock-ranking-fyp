# One monthly decision: what could the computer have spotted?

This is a **read-only diagnostic**, fixed to the first completed Nasdaq point-in-time test decision, **2024-01-31**, before inspecting its outcome. The frozen model chose at the 2024-02-01 close; outcomes below are the observed `TR.PriceClose` changes through 2024-03-01. The ten highest later returns are a **hindsight reference**, not a strategy that could have been traded on January 31. PriceClose adjustment conventions remain unverified.

The saved decision contains **100 eligible stocks and 100 observed subsequent labels**. The actual trade files match the ten names selected by each saved ranking. The model file `lambdamart_2024_01` was fitted on **8,463 security-month rows in 83 earlier monthly groups**; its last used label ended 2024-01-02, before this decision. The label used for fitting is each stock's next holding-period price return **minus SPX price return**. Subtracting the same SPX return within a month does not change the ranking of that month's stocks. NDX is the portfolio comparison benchmark.

## The ten stocks that performed best afterward

| Later rank | RIC | Later PriceClose return | Frozen LambdaMART rank | Simple momentum rank |
|---:|---|---:|---:|---:|
| 1 | CEG.OQ | 33.19% | 69 | 34 |
| 2 | NVDA.OQ | 30.55% | 33 | 1 |
| 3 | META.OQ | 27.24% | 2 | 3 |
| 4 | AMAT.OQ | 25.92% | 44 | 24 |
| 5 | TTD.OQ | 24.82% | 75 | 28 |
| 6 | GEHC.OQ | 24.71% | 52 | 75 |
| 7 | FANG.OQ | 21.25% | 88 | 76 |
| 8 | NXPI.OQ | 20.89% | 64 | 48 |
| 9 | KLAC.OQ | 19.77% | 20 | 23 |
| 10 | AMD.OQ | 18.86% | 27 | 4 |

The model selected **1/10** of these later winners (META); momentum selected **3/10** (NVDA, META, AMD). The hindsight top ten averaged **24.72%** PriceClose return; the actual model-selected and momentum-selected ten averaged **9.55%** and **10.60%** before trading costs. NDX PriceClose rose **5.52%** over these endpoints. The hindsight number is an unattainable upper reference, not evidence that an algorithm should have earned it. These simple endpoint averages are not the full daily portfolio ledger.

![Saved ranks and later outcomes](ranking_vs_outcome.png)

## What was visible beforehand?

The later winners had mean 12–1 momentum **63.3%**, versus **26.7%** for the other 90 names, but the pattern was incomplete: GEHC and FANG had only **8.1%** and **6.7%**, while some very high-momentum stocks lost money. Thus sorting on that one signal found only three later top-ten names. The winners also had somewhat higher mean beta (1.55 versus 1.18) and 63-day volatility (0.327 versus 0.279); selecting high risk after seeing this month would be hindsight-driven and is not justified.

The frozen model's own score decomposition helps explain specific selections without proving causality. TSLA ranked **1st** despite a **−24.6% prior one-month return**; the saved `mom1` SHAP score contribution was **+0.506**. NVDA and AMD, later ranks 2 and 10, were placed at model ranks **33 and 27**, with `idio126` contributions around **−0.201** and **−0.196**. CEG, the biggest later winner, ranked 69th, with a negative beta contribution. These contributions describe this tree fit's scores. They do not prove that a single feature caused the missed profits or that reversing it would work elsewhere.

Across the model's **83 earlier matured months**, average monthly Rank IC was only **0.0138** for 12–1 momentum, **−0.0124** for one-month momentum, and **−0.0324** for idiosyncratic volatility. In this one later month the corresponding ICs were **0.3414**, **0.1272**, and **0.0735**. The signal relationships changed; a computer trained solely on the earlier price/risk inputs could not know these later relationships with certainty. The model score itself had Rank IC **0.2481**, versus **0.3414** for simple momentum, this month. A single month is not a stable estimate of either method's skill.

## How a computer can learn this without cheating

1. For each *earlier* monthly decision, calculate only features available by that date for that date's index members.
2. After the holding period ends, record each stock's observed next-period outcome; give the model monthly ranking groups and relevance grades. Keep missing outcomes explicit.
3. Fit on earlier groups, validate on later groups, and purge any label whose outcome was unknown at the fitting cutoff. Freeze the rule before testing still-later months.
4. At a new decision, rank eligible stocks from their current features **without supplying their future returns**. Compare the saved ranking and fully accounted portfolio with momentum and the benchmark over many future months, not one striking example.

The current LambdaMART pipeline already implements this basic learning process. This case suggests a *hypothesis* about shifting momentum/reversal and risk relationships; it does not justify retuning, adding a feature, or changing the frozen model based on this inspected month. To improve learnability, first verify return/exit data and missing outcomes; then preregister a small hypothesis and evaluate it on new independent data. News or fundamentals would need dated availability and separate validation. There is no evidence here that the ten later winners were all identifiable from the available inputs.

## Reproduce and inspect

From the repository root, run `.venv/bin/python -m lab.decision_case`. The script checks SHA256 hashes against both frozen manifests, recalculates PriceClose endpoint returns, verifies every saved SPX-relative label and matches selected names to actual frozen 10-bps trades. It writes `all_candidates.csv` (all 100 rows with eight decision-time features and saved score contributions), `hindsight_top10.csv`, `summary.json`, and `ranking_vs_outcome.png`. No model is refitted and no historical result is changed. Another saved monthly decision can be inspected with `--decision YYYY-MM-DD --out reports/decision_case/YYYY-MM-DD`; any such choice after viewing outcomes must be labelled exploratory.
