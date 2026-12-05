# Momentum versus frozen LambdaMART: forensic gap

Terminal wealth gap = **0.483547** initial-wealth units (1.611356−1.127810). Daily contributions are converted to additive wealth units before aggregation. Ending-session stock P&L belongs to the old holding period; starting rebalance costs to the new period; terminal liquidation costs to the final period. Both period-return products and contribution sums reconcile.

## Largest holding-period gaps

Dates below are decision dates, not calendar-return months. The December2025 decision holds through January2026.

| month | execution | label_end | side | return_gap | wealth_gap |
|---|---|---|---|---|---|
| 2025-12-31 | 2026-01-02 | 2026-02-02 | momentum advantage | 0.129391 | 0.183205 |
| 2025-04-30 | 2025-05-01 | 2025-06-02 | momentum advantage | 0.086238 | 0.102272 |
| 2024-12-31 | 2025-01-02 | 2025-02-03 | momentum advantage | 0.062188 | 0.081855 |
| 2024-07-31 | 2024-08-01 | 2024-09-03 | momentum advantage | 0.075196 | 0.074956 |
| 2025-11-28 | 2025-12-01 | 2026-01-02 | momentum advantage | 0.050645 | 0.072443 |
| 2024-06-28 | 2024-07-01 | 2024-08-01 | LambdaMART advantage | -0.08881 | -0.10669 |
| 2025-01-31 | 2025-02-03 | 2025-03-03 | LambdaMART advantage | -0.046532 | -0.099957 |
| 2025-10-31 | 2025-11-03 | 2025-12-01 | LambdaMART advantage | -0.034101 | -0.053297 |
| 2025-07-31 | 2025-08-01 | 2025-09-02 | LambdaMART advantage | -0.050964 | -0.046141 |
| 2024-02-29 | 2024-03-01 | 2024-04-01 | LambdaMART advantage | -0.02899 | -0.032209 |

Largest net percentage-return gaps (separate from wealth-unit ranking):

| month | side | return_gap | wealth_gap |
|---|---|---|---|
| 2025-12-31 | momentum advantage | 0.129391 | 0.183205 |
| 2025-04-30 | momentum advantage | 0.086238 | 0.102272 |
| 2024-07-31 | momentum advantage | 0.075196 | 0.074956 |
| 2024-04-30 | momentum advantage | 0.070793 | 0.070281 |
| 2024-12-31 | momentum advantage | 0.062188 | 0.081855 |
| 2024-06-28 | LambdaMART advantage | -0.08881 | -0.10669 |
| 2025-07-31 | LambdaMART advantage | -0.050964 | -0.046141 |
| 2025-01-31 | LambdaMART advantage | -0.046532 | -0.099957 |
| 2025-10-31 | LambdaMART advantage | -0.034101 | -0.053297 |
| 2025-08-29 | LambdaMART advantage | -0.033008 | 0.001751 |

Top5 positive periods contribute 0.514731 (106.45% of net gap); opposite periods offset gains. This is realized-path attribution, not the counterfactual return obtained by removing those periods. Momentum wins 15/24 net holding periods.

## Selection and economic returns

Average overlap1.46/10 (14.58%). Momentum-only stock-period mean economic return3.16%, versus1.33% for LambdaMART-only; these equal-stock-period means differ from compounded portfolio returns. Explicit Splunk event consideration is used for economic holding returns; original raw targets remain unchanged and can be missing. The CSV includes both gross selection returns and actual cost-inclusive ledger returns.

| strategy | cagr | annual_vol | max_drawdown | total_cost | sum_gross_turnover |
|---|---|---|---|---|---|
| lambdamart | 0.061853 | 0.288618 | -0.360705 | 0.03593 | 35.689299 |
| momentum_matched | 0.268772 | 0.36043 | -0.368389 | 0.015709 | 13.327053 |

Momentum retains7.61 names between adjacent rebalances; LambdaMART2.57. Selected mean beta1.87 versus1.30; volatility51.12% versus36.76%. Higher risk, persistent winners and lower turnover all characterize momentum’s path. These are not orthogonal causal selection/exposure effects. Undated sectors cannot support historical sector concentration.

## Contributor concentration

| strategy | top | contribution | positive_profit_share | net_gain_share | names |
|---|---|---|---|---|---|
| momentum | 1 | 0.096166 | 0.094817 | 0.1573 | AVGO.OQ |
| momentum | 5 | 0.419049 | 0.413172 | 0.685442 | AVGO.OQ;MU.OQ;PLTR.OQ;STX.OQ;APP.OQ |
| momentum | 10 | 0.716384 | 0.706336 | 1.171796 | AVGO.OQ;MU.OQ;PLTR.OQ;STX.OQ;APP.OQ;NVDA.OQ;WDC.OQ;NFLX.OQ;LRCX.OQ;SHOP.OQ |
| lambdamart | 1 | 0.081367 | 0.122605 | 0.636625 | WBD.OQ |
| lambdamart | 5 | 0.250246 | 0.377076 | 1.957958 | WBD.OQ;AMAT.OQ;PDD.OQ;META.OQ;AMZN.OQ |
| lambdamart | 10 | 0.369152 | 0.556247 | 2.888298 | WBD.OQ;AMAT.OQ;PDD.OQ;META.OQ;AMZN.OQ;AAPL.OQ;CRWD.OQ;ILMN.OQ;ORLY.OQ;CEG.OQ |

Momentum’s AVGO/MU/PLTR/STX/APP contribute0.41905 wealth units,68.54% of net momentum profit. LambdaMART’s positive gains are heavily offset by losers. Momentum is not dependent on a single stock, but its profit and relative advantage are concentrated.

## Rejected winners and accepted losers

| month | side | ticker | stock_return | lambdamart_rank | momentum_rank | risk_shap_sum |
|---|---|---|---|---|---|---|
| 2025-08-29 | lambdamart_only | WBD.OQ | 0.66523 | 3 | 11 | 0.04541 |
| 2025-12-31 | momentum_only | STX.OQ | 0.5057 | 22 | 2 | -0.18425 |
| 2024-08-30 | momentum_only | CEG.OQ | 0.49404 | 31 | 3 | -0.34642 |
| 2024-08-30 | lambdamart_only | PDD.OQ | 0.48992 | 2 | 21 | -0.2439 |
| 2025-08-29 | momentum_only | APP.OQ | 0.46159 | 55 | 2 | -0.18684 |
| 2025-12-31 | momentum_only | WDC.OQ | 0.43969 | 46 | 1 | -0.18644 |
| 2025-04-30 | momentum_only | APP.OQ | 0.43801 | 37 | 2 | -0.16402 |
| 2024-11-29 | momentum_only | AVGO.OQ | 0.39319 | 48 | 5 | -0.2449 |
| 2025-12-31 | momentum_only | MU.OQ | 0.38799 | 42 | 4 | -0.20739 |
| 2024-04-30 | momentum_only | NVDA.OQ | 0.38486 | 45 | 1 | -0.33022 |
| 2025-08-29 | lambdamart_only | AMAT.OQ | 0.38186 | 5 | 72 | 0.09271 |
| 2025-03-31 | momentum_only | PLTR.OQ | 0.37222 | 21 | 2 | -0.07581 |

Risk SHAP sums average−.237 for momentum-only names versus+.110 for LambdaMART-only names. This describes relative score contributions; it does not prove a causal risk penalty. WBD is an important reverse example: LambdaMART selected a large winner momentum omitted. Every selected-only stock, including losses and reverse cases, is retained in rejected_winners.csv.

## Major-period evidence

### Decision 2025-12-31

Holding 2026-01-02 to 2026-02-02. Wealth gap 0.183205.

Momentum: WDC.OQ;STX.OQ;INSM.OQ;MU.OQ;WBD.OQ;PLTR.OQ;LRCX.OQ;INTC.OQ;ALNY.OQ;APP.OQ

LambdaMART: ARM.OQ;AVGO.OQ;MSTR.OQ;DDOG.OQ;IDXX.OQ;GOOGL.OQ;GOOG.OQ;EA.OQ^H26;GEHC.OQ;AMZN.OQ

| period | security | contribution |
|---|---|---|
| 23 | GOOG.OQ | 0.010673 |
| 23 | GOOGL.OQ | 0.010303 |
| 23 | AMZN.OQ | 0.008268 |
| 23 | MSTR.OQ | -0.012691 |
| 23 | ARM.OQ | -0.007735 |
| 23 | AVGO.OQ | -0.005404 |
| 23 | STX.OQ | 0.072758 |
| 23 | WDC.OQ | 0.063261 |
| 23 | MU.OQ | 0.055822 |
| 23 | APP.OQ | -0.031487 |
| 23 | ALNY.OQ | -0.021953 |
| 23 | INSM.OQ | -0.018797 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2025-04-30

Holding 2025-05-01 to 2025-06-02. Wealth gap 0.102272.

Momentum: PLTR.OQ;APP.OQ;MSTR.OQ;GILD.OQ;AXON.OQ;NFLX.OQ;TMUS.OQ;TSLA.OQ;FTNT.OQ;CHTR.OQ

LambdaMART: PEP.OQ;AEP.OQ;EXC.OQ;TMUS.OQ;WBD.OQ;MDLZ.OQ;VRSK.OQ;TXN.OQ;KHC.N;GILD.OQ

| period | security | contribution |
|---|---|---|
| 15 | WBD.OQ | 0.01622 |
| 15 | TXN.OQ | 0.01428 |
| 15 | VRSK.OQ | 0.006648 |
| 15 | KHC.N | -0.005714 |
| 15 | EXC.OQ | -0.005252 |
| 15 | AEP.OQ | -0.003531 |
| 15 | APP.OQ | 0.048805 |
| 15 | TSLA.OQ | 0.024694 |
| 15 | AXON.OQ | 0.024662 |
| 15 | MSTR.OQ | -0.002724 |
| 15 | FTNT.OQ | -0.00186 |
| 15 | TMUS.OQ | -0.001777 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2024-12-31

Holding 2025-01-02 to 2025-02-03. Wealth gap 0.081855.

Momentum: APP.OQ;MSTR.OQ;PLTR.OQ;NVDA.OQ;AXON.OQ;CEG.OQ;DASH.OQ;NFLX.OQ;ARM.OQ;TTD.OQ

LambdaMART: ODFL.OQ;AAPL.OQ;ADP.OQ;MDB.OQ;MDLZ.OQ;EXC.OQ;VRSK.OQ;ADSK.OQ;COST.OQ;MSFT.OQ

| period | security | contribution |
|---|---|---|
| 11 | COST.OQ | 0.010732 |
| 11 | MDB.OQ | 0.010064 |
| 11 | EXC.OQ | 0.007857 |
| 11 | AAPL.OQ | -0.006605 |
| 11 | MDLZ.OQ | -0.003572 |
| 11 | MSFT.OQ | -0.001861 |
| 11 | CEG.OQ | 0.031683 |
| 11 | ARM.OQ | 0.025832 |
| 11 | MSTR.OQ | 0.018932 |
| 11 | NVDA.OQ | -0.018885 |
| 11 | COST | -0.000806 |
| 11 | TTD.OQ | 0.000215 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2024-07-31

Holding 2024-08-01 to 2024-09-03. Wealth gap 0.074956.

Momentum: NVDA.OQ;CRWD.OQ;CEG.OQ;MU.OQ;AVGO.OQ;KLAC.OQ;META.OQ;AMAT.OQ;COST.OQ;NFLX.OQ

LambdaMART: MCHP.OQ;SNPS.OQ;CDNS.OQ;INTC.OQ;NXPI.OQ;META.OQ;CRWD.OQ;MU.OQ;LRCX.OQ;QCOM.OQ

| period | security | contribution |
|---|---|---|
| 6 | CRWD.OQ | 0.018855 |
| 6 | META.OQ | 0.00281 |
| 6 | QCOM.OQ | -0.000462 |
| 6 | INTC.OQ | -0.030735 |
| 6 | MU.OQ | -0.012707 |
| 6 | SNPS.OQ | -0.010969 |
| 6 | CRWD.OQ | 0.018703 |
| 6 | NFLX.OQ | 0.007993 |
| 6 | COST.OQ | 0.007472 |
| 6 | MU.OQ | -0.012604 |
| 6 | AMAT.OQ | -0.006518 |
| 6 | KLAC.OQ | -0.001925 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2025-11-28

Holding 2025-12-01 to 2026-01-02. Wealth gap 0.072443.

Momentum: PLTR.OQ;AVGO.OQ;LRCX.OQ;MU.OQ;WBD.OQ;APP.OQ;KLAC.OQ;AMD.OQ;INTC.OQ;GOOGL.OQ

LambdaMART: MSTR.OQ;ARM.OQ;SNPS.OQ;DASH.OQ;CEG.OQ;PLTR.OQ;SHOP.OQ;MCHP.OQ;NVDA.OQ;PYPL.OQ

| period | security | contribution |
|---|---|---|
| 22 | MCHP.OQ | 0.02425 |
| 22 | SNPS.OQ | 0.010737 |
| 22 | DASH.OQ | 0.007721 |
| 22 | ARM.OQ | -0.016778 |
| 22 | MSTR.OQ | -0.009292 |
| 22 | PYPL.OQ | -0.007925 |
| 22 | MU.OQ | 0.041956 |
| 22 | LRCX.OQ | 0.026319 |
| 22 | WBD.OQ | 0.026162 |
| 22 | AVGO.OQ | -0.013407 |
| 22 | INTC.OQ | -0.002119 |
| 22 | APP.OQ | -0.001137 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2024-06-28

Holding 2024-07-01 to 2024-08-01. Wealth gap -0.10669.

Momentum: NVDA.OQ;CEG.OQ;CRWD.OQ;PDD.OQ;MU.OQ;QCOM.OQ;META.OQ;AVGO.OQ;KLAC.OQ;COST.OQ

LambdaMART: QCOM.OQ;MCHP.OQ;FANG.OQ;ADI.OQ;AZN.OQ^B26;CCEP.OQ;LIN.OQ;NXPI.OQ;TTD.OQ;KLAC.OQ

| period | security | contribution |
|---|---|---|
| 5 | LIN.OQ | 0.005965 |
| 5 | AZN.OQ^B26 | 0.004386 |
| 5 | CCEP.OQ | 0.001666 |
| 5 | QCOM.OQ | -0.018888 |
| 5 | TTD.OQ | -0.010939 |
| 5 | KLAC.OQ | -0.009076 |
| 5 | COST | -0.000744 |
| 5 | META.OQ | -0.001577 |
| 5 | COST.OQ | -0.003904 |
| 5 | CRWD.OQ | -0.049121 |
| 5 | MU.OQ | -0.026174 |
| 5 | QCOM.OQ | -0.020661 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2025-01-31

Holding 2025-02-03 to 2025-03-03. Wealth gap -0.099957.

Momentum: APP.OQ;MSTR.OQ;PLTR.OQ;AXON.OQ;NVDA.OQ;TSLA.OQ;AVGO.OQ;CEG.OQ;ARM.OQ;TTD.OQ

LambdaMART: ON.OQ;NVDA.OQ;MSTR.OQ;APP.OQ;ADP.OQ;TSLA.OQ;GOOG.OQ;ADSK.OQ;GOOGL.OQ;MRVL.OQ

| period | security | contribution |
|---|---|---|
| 12 | ADP.OQ | 0.003877 |
| 12 | COST | -0.001686 |
| 12 | NVDA.OQ | -0.002346 |
| 12 | MSTR.OQ | -0.029166 |
| 12 | TSLA.OQ | -0.027169 |
| 12 | MRVL.OQ | -0.025704 |
| 12 | PLTR.OQ | -0.000506 |
| 12 | COST | -0.000622 |
| 12 | NVDA.OQ | -0.002953 |
| 12 | TTD.OQ | -0.057034 |
| 12 | MSTR.OQ | -0.03671 |
| 12 | TSLA.OQ | -0.034197 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2025-10-31

Holding 2025-11-03 to 2025-12-01. Wealth gap -0.053297.

Momentum: PLTR.OQ;APP.OQ;WBD.OQ;AVGO.OQ;SHOP.OQ;LRCX.OQ;DASH.OQ;MU.OQ;TSLA.OQ;KLAC.OQ

LambdaMART: AAPL.OQ;MAR.OQ;MSTR.OQ;META.OQ;NXPI.OQ;SNPS.OQ;TTD.OQ;ORLY.OQ;ROST.OQ;TXN.OQ

| period | security | contribution |
|---|---|---|
| 21 | MAR.OQ | 0.017043 |
| 21 | ORLY.OQ | 0.011831 |
| 21 | ROST.OQ | 0.011499 |
| 21 | MSTR.OQ | -0.040065 |
| 21 | TTD.OQ | -0.022086 |
| 21 | NXPI.OQ | -0.005891 |
| 21 | WBD.OQ | 0.010053 |
| 21 | AVGO.OQ | 0.009205 |
| 21 | MU.OQ | 0.003481 |
| 21 | PLTR.OQ | -0.027171 |
| 21 | DASH.OQ | -0.02137 |
| 21 | SHOP.OQ | -0.019404 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2025-07-31

Holding 2025-08-01 to 2025-09-02. Wealth gap -0.046141.

Momentum: PLTR.OQ;APP.OQ;AXON.OQ;DASH.OQ;MSTR.OQ;NFLX.OQ;CRWD.OQ;SHOP.OQ;FTNT.OQ;CEG.OQ

LambdaMART: MU.OQ;ASML.OQ;ARM.OQ;ISRG.OQ;LULU.OQ;AAPL.OQ;TXN.OQ;CHTR.OQ;INTC.OQ;CRWD.OQ

| period | security | contribution |
|---|---|---|
| 18 | INTC.OQ | 0.023556 |
| 18 | AAPL.OQ | 0.01254 |
| 18 | MU.OQ | 0.012037 |
| 18 | CRWD.OQ | -0.006892 |
| 18 | ARM.OQ | -0.003536 |
| 18 | ISRG.OQ | -0.0027 |
| 18 | APP.OQ | 0.034156 |
| 18 | SHOP.OQ | 0.021763 |
| 18 | NFLX.OQ | 0.00605 |
| 18 | FTNT.OQ | -0.026504 |
| 18 | CEG.OQ | -0.012443 |
| 18 | CRWD.OQ | -0.009375 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.
### Decision 2024-02-29

Holding 2024-03-01 to 2024-04-01. Wealth gap -0.032209.

Momentum: NVDA.OQ;CRWD.OQ;META.OQ;AMD.OQ;AVGO.OQ;MDB.OQ;ADBE.OQ;DASH.OQ;ZS.OQ;PANW.OQ

LambdaMART: CHTR.OQ;INTU.OQ;TEAM.OQ;MSFT.OQ;SPLK.OQ^C24;AMZN.OQ;EA.OQ^H26;LRCX.OQ;MAR.OQ;ISRG.OQ

| period | security | contribution |
|---|---|---|
| 1 | MSFT.OQ | 0.002386 |
| 1 | AMZN.OQ | 0.001687 |
| 1 | SPLK.OQ^C24 | 0.000588 |
| 1 | TEAM.OQ | -0.008271 |
| 1 | EA.OQ^H26 | -0.005784 |
| 1 | INTU.OQ | -0.004375 |
| 1 | NVDA.OQ | 0.010852 |
| 1 | DASH.OQ | 0.009379 |
| 1 | CRWD.OQ | 0.001752 |
| 1 | MDB.OQ | -0.020418 |
| 1 | ZS.OQ | -0.013654 |
| 1 | ADBE.OQ | -0.013318 |

Selected-only feature/SHAP/return rows are in rejected_winners.csv for this date.