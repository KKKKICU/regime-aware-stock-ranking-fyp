# Live paper-trading demonstration: protocol

Written 2026-11-29, before any live data exist. It adds **no variant** (the project count stays at 64): it deploys
the already-evaluated main model, unchanged, on months it has never seen. Changes after the first live decision are
labelled post-hoc in `LOG.md`.

## Purpose and status
- A **deployment demonstration**: the full pipeline runs on genuinely unseen data and places orders in a broker's
  simulated (paper) account.
- **Not evidence.** At most one or two monthly decisions fall before the report deadline. The report states that
  and draws no performance conclusion from it. The 92-month walk-forward test remains the evaluation.
- No real money. The account is an Alpaca **paper** account. The code talks only to the paper endpoint
  (`https://paper-api.alpaca.markets`) and refuses any other address.

## Strategy (identical to the Protocol 2 base, "ENS-F2 top-10")
| Item | Rule |
|---|---|
| Universe | S&P 500 members at the decision: the run3 list for 2026-09-30, updated with the LSEG joiner/leaver log up to and including the decision date |
| Features | Feature set F2 (38 features: 12 price, 16 fundamental, 10 analyst), built by `lab.fyp_features.build_panel` with its point-in-time rules unchanged; cross-sectional percentile ranks, missing → 0.5 |
| Models | RIDGE, RF, XGB, LMART, MLP with `fyp_models.DEFAULTS`. For a decision in year Y, the models are the **January-Y walk-forward fit**: trained on panel rows whose holding month ended before Y's first test decision. For 2026 that is exactly the fit behind the backtest's 2026 months |
| Score | Average of the five models' cross-sectional percentile ranks |
| Portfolio | Highest-scored share class per company (PermID); the 10 highest scores; 10% each; fully invested |
| Rebalance | Monthly. Each decision moves holdings back to exactly 10% each. Trades under $1 are skipped (broker minimum) |

## Data
- One LSEG Workspace workbook per decision (`reports/lseg_data_request/build_live_workbook.py`).
- Each price-based input comes **only** from that workbook, never mixed with the older snapshot. That keeps split
  and dividend adjustment internally consistent.
- Identity and PermID come from the existing `identity` table plus the workbook's joiner sheet.
- The workbook also requests the members' same-company codes (8 codes with the same PermID, e.g. FITB.K, GM.OQ),
  because `build_panel` fills a member's gaps from them. They are data sources only, never members.
- **One live-only rule:** when two statements of a company become available on the same day, the newer period is
  used (`newest_on_tie=True`). The research panel left such ties to the sort order (59 of 65,443 rows, see
  RESULTS.md). The reproduction checks below run with the research rule.
- Vendor data stay on the laptop. The broker receives only tickers and order sizes.

## Timing and differences from the backtest (stated in the report)
| Backtest | Live |
|---|---|
| Features at the decision close | Same (request windows end on the decision date) |
| Enters at the close of the next session | Market orders at the open of the first session after the file is parsed. That's normally a few days later, because the workbook can only be run at the university terminal |
| Stocks with no next-month return are dropped (known only afterwards) | Stocks with no price at the decision are dropped (known at the time) |
| Index joiners after 2026-09-30 | Scored if their joiner sheets returned data, otherwise left out and listed in `LOG.md` |
| 10 bps cost assumption | Paper fills, no commission; the fill prices are recorded |

## Checks that must pass before the first order (`tools/paper_trade.py check` / `roundtrip` / `score`)
Results of 1–3 on 2026-11-29: all passed (`check_results.json`).
1. **Model reproduction:** the refitted 2026 models reproduce the stored backtest scores for Jan–Aug 2026
   (`scores_rq1.parquet`). Max absolute difference below 1e-6, or the deviation is reported.
2. **Pipeline reproduction:** building features for a past decision with the live code path reproduces the panel's
   F2 features, and selecting from them reproduces the backtest's top-10 for 2026-08-31.
3. **Parser round-trip (`roundtrip`):** a workbook written in LSEG's exact layout and header text from the existing
   data for 2026-08-31 parses back to identical F2 features and the same 10 picks.
4. **Data consistency (once the workbook arrives):** features rebuilt from the live extract for 2026-09-30
   correlate with the panel's features (rank correlation reported per feature), and the overlap prices agree with
   the old snapshot except across new splits.

## What is recorded for each decision (`reports/fyp_final/live/<decision>/`)
- `picks.csv`: the 10 holdings, scores and target weights. Model output only, no vendor data.
- `orders_plan.csv` and `orders_submitted.json`: what was sent and the broker's order ids and fills.
- `LOG.md`: dates the workbook was run and parsed, when orders were sent, any deviation.
- Afterwards, `status` records the paper account value against SPY from the entry date.

## Who does what
- Claude writes and tests the code, parses the workbook, and produces the picks and the order plan.
- **The user** creates the Alpaca paper account, keeps the API keys in a local `.env` (git-ignored), and runs the
  `submit` step themselves.
