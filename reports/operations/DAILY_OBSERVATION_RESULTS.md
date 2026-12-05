# Daily observation and separate portfolio clocks — 2026-10-27

**Registration:** `reports/operations/PLAN.md`, made before executing this extension. **Run:** `artifacts/operational_research/20261027T043105271005Z`. All outputs are exploratory saved-file research. The frozen price study, reviewed exit A study, and 80-entry laboratory are unchanged. `manifest.json` hashes the executed artifacts and source version; `registration.json` records the initial Git state and plan. The manifest repair log records the correlation-array bug, the explicit membership check added to simulation, and the alert-context rerun. The model was not retrained.

## What now runs

Every supplied exchange close with supported historical membership can produce a point-in-time member/price coverage row and an alert candidate. An alert requires **stock price-close return <= -5% and return relative to the S&P 500 price index <= -3 percentage points**. Both the decision close and immediately preceding close must be observed and positive. The candidate includes preceding 21/63-session price context and volatility where complete. Membership, price availability, feature history and tradeability stay separate; tradeability is unverified. An alert creates a review record, never a trade.

The new research view uses the existing seven-destination app navigation. It shows the historical as-of date, observed coverage, unresolved alerts, reviewed source evidence, trajectory patterns, and schedule comparisons. It cannot be mistaken for a live quote: the imported price panel ends **2026-10-06**, but validated membership ends **2026-10-01**, so monitoring stops at **2026-10-01**. New imports are required to resume after that date. A live feed would not solve the missing membership or corporate-action verification by itself and is deferred.

## Execution and data checks

The last 63 supported exchange sessions yielded **832 market-alert rows, 633 unique RIC/date moves, on 60 dates**. A stock appearing in both indexes produces two market rows. This threshold generates many candidates and is a triage queue, not 832 investigated news events. At the latest supported close, S&P membership is 504 with 501 valid adjacent closes; Nasdaq membership is 97 with 97 valid adjacent closes. The S&P gap is displayed rather than filled.

The six largest unique drops were inspected in `investigated_alerts.csv`. Raw LSEG close rows for these dates are present; MRNA and HONA exact closes agree in the S&P and Nasdaq exports. The top two moves have dated same-day primary disclosures:

- **ALNY, 2026-07-30, -28.31%:** Alnylam's [08:06 ET Form 8-K and Q2 release](https://www.sec.gov/Archives/edgar/data/1178670/000117867026000060/0001178670-26-000060-index.htm) lowered its full-year TTR revenue guidance from $4.4–4.7B to $4.2–4.5B. This is a contemporaneous company fact, not proof of market causality.
- **IBM, 2026-07-14, -25.21%:** IBM's [07:01 ET Form 8-K and preliminary Q2 disclosure](https://www.sec.gov/Archives/edgar/data/51143/000005114326000070/0000051143-26-000070-index.htm) discussed a Software/Infrastructure shortfall. This is an associated same-day disclosure, not a causal attribution.
- **FICO, 2026-09-29, -26.52%:** no contemporaneous primary disclosure was verified. A later FHFA policy update cannot be used to explain the previous day's close. MRNA, HONA and EIX also remain without verified dated explanations. No alert should be labelled company-news-driven until a source and publication time are checked.

These source reviews were conducted *after* the historical period; they are not historical trading inputs. Historical action and identity tables lack complete effective dates and adjustment certification. The CSV makes unresolved cases explicit. A daily monitor using actual current information would need automated input refresh, reliable publication timestamps and review capacity; those are absent here.

## Monthly selection, separate rebalance schedule

The existing monthly saved rankings are reused, without model refits, new features, new portfolio size or changed costs. The original monthly schedule is reproduced as a control. A separate quarterly schedule takes only January 2024's registered initial decision followed by March/June/September/December saved decisions and the same February 2026 mark-to-market endpoint. The final schedule row is an endpoint sentinel, not a trade. All selections were checked against dated Nasdaq membership; no violations. Trades still execute at the next supplied close. 0/10/25 bps are the registered cost scenarios.

| 10 bps, Nasdaq price-return study | CAGR | Maximum drawdown | Gross turnover | Total cost |
|---|---:|---:|---:|---:|
| Nasdaq-100 price benchmark, frozen comparator | 21.71% | -22.93% | — | — |
| Momentum, monthly | 26.88% | -36.84% | 13.33 | 0.0157 |
| Momentum, quarterly | 21.75% | -34.29% | 9.08 | 0.0109 |
| Frozen LambdaMART A, monthly | 6.19% | -36.07% | 35.69 | 0.0359 |
| Frozen LambdaMART A rankings, quarterly **exploratory schedule** | 23.81% | -23.31% | 15.01 | 0.0184 |

All four strategy/schedule paths at three cost assumptions completed; **12 of 12 independent cash/share reconciliations** passed with maximum wealth discrepancy `2.66e-15`. All six monthly daily-equity vectors reproduce their frozen A/momentum controls **exactly (zero difference)**. No frozen source file changed (1,171 verified). The quarterly LambdaMART return is materially above its monthly execution, near the index benchmark, and below monthly momentum. Its reduced turnover and different holding periods are observable mechanisms; this short, repeatedly inspected historical interval cannot validate quarterly execution as a general improvement. No schedule is selected for deployment from these results. The monthly result remains the registered A answer to the original model comparison.

The completed full test suite passed **114 tests**. The additional tests cover pre-entry and post-exit alert exclusion, as-of price isolation, schedule boundaries, descriptive grouping, saved control equivalence, and app presentation of the historical monitoring date.

## Trajectories and relationships

Complete 253-close histories permit descriptive trajectories for **497 S&P** and **95 Nasdaq** current members. The registered price-momentum-slowing flag is true for **27 S&P / 12 Nasdaq**; near-flat 126-session price flag for **122 S&P / 12 Nasdaq**. The underlying 21/63/126/252-session price returns, two nonoverlapping 63-session returns, volatility, and drawdown are saved. These describe *price*, not revenue or earnings growth; a price ceiling cannot be inferred.

Fixed eight-group clustering uses 126-session market-residual daily-return correlations and currently eligible, fully observed histories. Agreement of the earlier/recent partitions (adjusted Rand index) is **0.18 S&P / 0.61 Nasdaq**. This says the S&P grouping was less stable in these windows; group labels are arbitrary, and no causal, industry, diversification, or predictive claim follows. Raw and residual nearest-neighbour correlations are saved separately. Neither grouping nor trajectory flag enters the frozen model.

## Model suitability and priority

The approved point-in-time model and evaluation remain intact. Frozen A LambdaMART's 6.19% Nasdaq CAGR lagged matched momentum (26.88%) and the benchmark (21.71%) at 10 bps. Earlier bounded LambdaMART tuning and feature subsets did not establish superiority; its validation-selected C3 achieved 4.61% on the inspected test period. The distinct multi-momentum composite achieved 34.45% but is exploratory and unconfirmed; higher-beta variants had materially higher risk. Quarterly execution shows *schedule sensitivity*, not that LambdaMART's predictive ranking is now validated. The next research priority is a fresh, precommitted evaluation after data and exit/identity gaps are repaired, comparing economic results, rank diagnostics, risk, turnover and concentration. Unsupervised groups and trajectory flags merit display and stability tests before any predictive use.

## Unresolved validity

`TR.PriceClose` remains a price-close series. Dividend and split adjustments, spin-offs, historical identity changes, tradeability, some membership transitions, missing closes, and company-news publication-time coverage are not fully verified. S&P historical LambdaMART remains blocked by unresolved security exits; this extension does not repair it. The Nasdaq original uses reviewed event terms and remains provisional. All results use an inspected period, not an untouched holdout. No automatic exceptional rebalance was introduced; review-only is the current policy because unsourced alerts and unverified execution conditions cannot support one.

## Reproduce

From the repository root after installing the existing requirements:

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m lab.operational_research run
.venv/bin/python -m lab.operational_research verify
.venv/bin/python -m streamlit run app.py
```

The registered `run` command re-executes the saved configuration into the same active study directory and checks frozen file hashes. To create a genuinely new study, register a new plan/configuration and run ID; do not overwrite this study or use the inspected outcomes to alter the threshold or model.
