# Historical-universe price-return study

Run: `artifacts/lseg_runs/20261008T045750866811Z`. Dataset: `66d5c0c2d8af723b0ad2`.

## Interpretation first
The supplied historical universe materially weakens the completed linear-model results. A full-period LambdaMART return is unavailable: its selected portfolios encounter missing exit prices. Training and predictions executed, but these failed ledgers cannot establish that the old advantage survives.
This is an explicitly authorized price-return study. Dividends are omitted; split/corporate-action conventions are unverified. The original study uses adjusted total-return prices and a different opportunity set and training history. The comparison is descriptive, not a universe-only causal estimate.

## S&P 500 and Nasdaq-100 results
10 bps per traded stock dollar, initial wealth 1, final mark-to-market without liquidation. Model comparison windows: S&P 2023-02-01–2026-02-02; Nasdaq 2024-02-01–2026-02-02. The later starts preserve the 60 purged training + 12 validation month requirement.

| Market | Strategy | Terminal wealth | CAGR | Volatility | Drawdown |
|---|---|---:|---:|---:|---:|
| sp500 | spy_10bps | 1.691943 | 19.14% | 14.89% | -18.90% |
| sp500 | universe_10bps | INCOMPLETE | — | — | — |
| sp500 | momentum_10bps | 2.238743 | 30.78% | 31.30% | -33.05% |
| sp500 | heuristic_10bps | 1.277525 | 8.50% | 14.92% | -13.72% |
| sp500 | fixed_10bps | 1.031625 | 1.04% | 20.76% | -29.43% |
| sp500 | adaptive_10bps | 1.061785 | 2.02% | 21.09% | -27.09% |
| sp500 | lambdamart_10bps | INCOMPLETE | — | — | — |
| sp500 | allocation_minimum_variance_10bps | 1.043900 | 1.44% | 18.36% | -19.52% |
| sp500 | exposure_target15_10bps | 1.063224 | 2.06% | 15.20% | -23.23% |
| ndx | spy_10bps | 1.420546 | 19.14% | 15.93% | -18.90% |
| ndx | universe_10bps | INCOMPLETE | — | — | — |
| ndx | momentum_10bps | 1.611356 | 26.88% | 36.04% | -36.84% |
| ndx | heuristic_10bps | INCOMPLETE | — | — | — |
| ndx | fixed_10bps | 1.186380 | 8.90% | 25.39% | -23.70% |
| ndx | adaptive_10bps | 1.175637 | 8.41% | 26.34% | -22.19% |
| ndx | lambdamart_10bps | INCOMPLETE | — | — | — |
| ndx | allocation_minimum_variance_10bps | 0.977917 | -1.11% | 22.15% | -20.99% |
| ndx | exposure_target15_10bps | 1.084738 | 4.14% | 17.33% | -19.40% |

Native Nasdaq-100 price-index comparator: wealth 1.482464, CAGR 21.71%, volatility 20.99%, drawdown -22.93%. The common SPX proxy is retained for features and excess-return targets; .NDX is an additional evaluation comparator. Index comparators assume the same entry cost, and are not literal investable ETF total returns.

## Matched-period old results
Old saved wealth paths are rebased over matching calendars, retaining their previously incurred trades; no new initial entry cost is invented. Old models retain their larger pre-2015 training history.

| Matched window | Old strategy | Wealth | CAGR |
|---|---|---:|---:|
| sp500 | fixed_10bps | 1.961748 | 25.15% |
| sp500 | spy_10bps | 1.779748 | 21.16% |
| sp500 | universe_10bps | 1.810564 | 21.85% |
| sp500 | adaptive_10bps | 1.981019 | 25.56% |
| sp500 | heuristic_10bps | 1.596871 | 16.86% |
| sp500 | momentum_10bps | 2.246038 | 30.92% |
| sp500 | lambdamart_10bps | 3.436508 | 50.84% |
| ndx | fixed_10bps | 1.691779 | 30.00% |
| ndx | spy_10bps | 1.475732 | 21.43% |
| ndx | universe_10bps | 1.515941 | 23.07% |
| ndx | adaptive_10bps | 1.713500 | 30.83% |
| ndx | heuristic_10bps | 1.308076 | 14.34% |
| ndx | momentum_10bps | 1.774148 | 33.12% |
| ndx | lambdamart_10bps | 2.181722 | 47.59% |

## Incomplete portfolios and LambdaMART investigation
- sp500/baselines_full/universe: 2016-02-01 missing held/execution price: ['BRCM.OQ^B16', 'PCP.N^B16']. No price fill or hypothetical recovery applied.
- sp500/baselines_full/momentum: 2016-04-04 missing held/execution price: ['CAM.N^D16']. No price fill or hypothetical recovery applied.
- sp500/baselines_full/heuristic: 2016-05-18 missing held/execution price: ['TWC.N^E16']. No price fill or hypothetical recovery applied.
- sp500/baselines_matched/universe: 2023-03-10 missing held/execution price: ['SIVB.OQ^C23']. No price fill or hypothetical recovery applied.
- sp500/elastic/universe: 2023-03-10 missing held/execution price: ['SIVB.OQ^C23']. No price fill or hypothetical recovery applied.
- sp500/lambdamart/lambdamart: 2023-03-13 missing held/execution price: ['SBNY.OQ^C23']. No price fill or hypothetical recovery applied.
- sp500 LambdaMART average Rank IC 0.0242, NDCG@10 0.4764. Diagnostics omit unobserved outcomes and do not replace a complete portfolio ledger.
- ndx/baselines_full/universe: 2018-01-02 missing held/execution price: ['LILAK.OQ^A18']. No price fill or hypothetical recovery applied.
- ndx/baselines_full/momentum: 2018-12-21 missing held/execution price: ['ESRX.OQ^L18']. No price fill or hypothetical recovery applied.
- ndx/baselines_full/heuristic: 2018-11-05 missing held/execution price: ['CA.OQ^K18']. No price fill or hypothetical recovery applied.
- ndx/baselines_matched/universe: 2024-03-18 missing held/execution price: ['SPLK.OQ^C24']. No price fill or hypothetical recovery applied.
- ndx/baselines_matched/heuristic: 2026-02-02 missing held/execution price: ['AZN.OQ^B26']. No price fill or hypothetical recovery applied.
- ndx/elastic/universe: 2024-03-18 missing held/execution price: ['SPLK.OQ^C24']. No price fill or hypothetical recovery applied.
- ndx/elastic/heuristic: 2026-02-02 missing held/execution price: ['AZN.OQ^B26']. No price fill or hypothetical recovery applied.
- ndx/lambdamart/lambdamart: 2024-03-18 missing held/execution price: ['SPLK.OQ^C24']. No price fill or hypothetical recovery applied.
- ndx LambdaMART average Rank IC 0.0069, NDCG@10 0.4709. Diagnostics omit unobserved outcomes and do not replace a complete portfolio ledger.
S&P LambdaMART selected SBNY.OQ^C23 at rank 4 on 2023-02-28; Nasdaq selected SPLK.OQ^C24 at rank 5 on 2024-02-29. Supplied action records provide no usable settlement for these failures. No conclusion that LambdaMART remains strong is justified.

## Is performance concentrated?
Original 2018–2026 fixed-sample LambdaMART: 32 positive and 8 negative contributors. Top stock contributes 12.98% and top five 51.14% of positive additive wealth profit.
Attribution includes costs and reconciles to terminal wealth minus one. This is contribution concentration along the realized path, not a rerun that excludes the winners.
- sp500 adaptive: 30 positive contributors; top one 11.49%, top five 39.44% of positive profit. See per-stock attribution CSVs.
- sp500 momentum: 48 positive contributors; top one 12.10%, top five 35.23% of positive profit. See per-stock attribution CSVs.
- ndx adaptive: 33 positive contributors; top one 15.09%, top five 54.05% of positive profit. See per-stock attribution CSVs.
- ndx momentum: 28 positive contributors; top one 9.48%, top five 41.32% of positive profit. See per-stock attribution CSVs.

## Data reconstruction and limitations
- Seven raw workbooks are copied and content hashed. Normalized staging retains file/sheet/row/block provenance. Actual formula SDate/EDate defines extraction range; sheet-year labels are not trusted.
- Membership begins at 2015-12-31 for S&P and 2016-12-31 for Nasdaq. The Nasdaq 2015 export is NULL. Intervals are [join, leave); checkpoint updates apply on the observation date only. Every predecessor correction and checkpoint change is logged. Missing events between checkpoints remain uncertain.
- Strict raw reconstruction found 21 S&P and 10 Nasdaq issues. Several snapshot RICs refer to successors or exchange aliases. Corrected observed-history membership is provisional, not certified complete. Permanent IDs and effective-dated identities remain unavailable.
- S&P reference export covers only 380 identities, despite 764 membership RICs. Nasdaq contains 212 identities. S&P sector data is absent; Nasdaq sector labels lack observation dates and are not used as PIT features or constraints.
- Stock price rows: 2,133,910 S&P and 577,218 Nasdaq. Out-of-query-range observations: 215,441 and 55,700, mostly repeated stale dates; they are excluded rather than assigned fabricated contemporary dates. Same-key duplicates collapse only when close values agree; invalid keys are quarantined.
- All 5,877 requested benchmark total-return values are NULL. Only price-index levels are used. Liquidity remains omitted. No dividends, spin-off distributions, merger proceeds or delisting recoveries were invented.
- Monthly model panels have 59,529 S&P rows (103 missing targets) and 10,988 Nasdaq rows (17 missing targets). Missing outcomes are not used to screen future predictions, but their absence can bias supervised fitting and reported ranking diagnostics.
- Price availability, membership, feature completeness, ranking eligibility and observed execution availability are separate saved columns. A valid close alone cannot certify an executable trade, suspension state or market capacity.
- Price return extremes are retained and inventoried. The original 2018 model start cannot be reproduced with these 2015-onward prices and later membership anchors. Historical research was already inspected; there is no untouched prospective holdout.

## Verification
128 stage portfolio ledgers independently reconciled here (plus four native Nasdaq cost scenarios in the run verification); maximum wealth error 4.44e-16. 32 cost-monotonicity cases passed; 40 fitted models have saved reproduction checks. Eighteen independent feature samples reproduce the original formulas. No candidate appears before its reported first join (unless present in the anchor) or after a reported leave without re-entry.
These checks establish internal consistency relative to supplied records, not completeness of events that the export omits.

## Next justified action
Resolve the missing exit valuations and absent membership/identity transitions before claiming full-universe performance or comparing LambdaMART wealth. Keep the completed price-return results and failed runs; do not retune models because results weakened.

## Reproduction
From the repository root:
```sh
.venv/bin/python research.py lseg-price --source /Users/shihongwong/Downloads/data
.venv/bin/python research.py lseg-report --run artifacts/lseg_runs/<new_run_id>
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m streamlit run app.py
```
