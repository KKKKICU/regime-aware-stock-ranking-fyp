# Paper-inspired LambdaMART transfer: executed exploratory comparison

**Status:** completed research experiment on the already-inspected Nasdaq-100 point-in-time test window, 2024-02-01 through 2026-02-02 (502 sessions, 24 monthly decisions). These are LSEG `TR.PriceClose`-change and reviewed-event returns; the stock series are **not certified total returns**. No strategy here is selected for deployment or claimed to reproduce Poh et al.'s 0.359 gross, volatility-scaled long/short result.

## Registered question and implementations

The [pre-run plan](PLAN.md) held the existing Nasdaq point-in-time candidate rows, monthly decision and next-close Top-10 equal-weight accounting, 0/5/10/25 bps cost grid and reviewed security exits fixed. It fitted three **separate** XGBoost rankers with 22 paper-inspired momentum/MACD features, fixed 80 trees, 0.1 learning rate, depth 2 and seed 42. P1 uses `rank:ndcg`/five grades; P2 uses `rank:pairwise`/five grades; P3 uses `rank:pairwise`/ten grades. P0 is a transparent average of nine signal ranks, not a trained model. Quarterly refits used monthly query groups and purged chronological labels. The frozen original A, simple momentum and native Nasdaq price benchmark are controls; their original artifacts were not refitted or rewritten. All variants use the same monthly candidate set and observed continuous target, with P3 changing only grade granularity.

The first completed run used pandas `span=S` for the three MACD EMA pairs. Post-run reading of the source's half-life equation showed that the paper's parameter means **`alpha=1/S`**. The [correction was registered](PLAN_ALPHA_CORRECTION.md) before rerunning with that formula; only those EMA calculations changed. The first run, source snapshot and its conspicuously higher P1 return remain archived. This is a source-driven correction, and choosing the first run because it looks better would be outcome selection.

## Results at the original 10 bps cost

| Strategy | CAGR | Annual volatility | Max drawdown | Beta | Gross turnover sum | Status |
|---|---:|---:|---:|---:|---:|---|
| Simple 12–1 momentum, frozen | 26.88% | 36.04% | −36.84% | 1.46 | 13.33 | complete control |
| Native Nasdaq price benchmark | 21.71% | 20.99% | −22.93% | 1.00 | 1.00 | complete control |
| P0 average signal ranks | 16.45% | 27.54% | −28.40% | 1.01 | 20.62 | exploratory complete |
| P2 pairwise, five grades | 14.92% | 24.88% | −30.99% | 0.99 | 38.25 | exploratory complete |
| P1 NDCG, five grades | 9.86% | 27.90% | −35.11% | 1.16 | 31.35 | exploratory complete |
| Frozen original LambdaMART A | 6.19% | 28.86% | −36.07% | 1.14 | 35.69 | complete control |
| P3 pairwise, ten grades | 5.87% | 25.21% | −34.18% | 1.03 | 37.21 | exploratory complete |

The corrected P2 exceeds frozen A on this inspected window, yet **all three learned variants trail both simple momentum and the Nasdaq benchmark**. P3's extra label grades do not help. P2's 10-bps test NDCG@10 is 0.5082 and mean monthly Rank IC 0.0105; P1 is 0.4817/0.0111, P3 is 0.4783/−0.0154, and the P0 control is 0.5243/0.0281. For comparison, the frozen A and simple momentum diagnostics previously recorded for this window are approximately 0.4709/0.0069 and 0.5428/0.0244. Return differences alone do not demonstrate a durable ranking improvement.

![Wealth of paper-inspired strategies and frozen controls](figures/wealth_comparison.png)

![Common-grade ranking diagnostics](figures/ranking_quality.png)

## Formula sensitivity, validation and attribution

The archived `span=S` approximation yielded P1 **29.00%**, P2 **21.45%**, P3 **20.33%** CAGR at 10 bps; its transparent P0 was blocked by an AZN.N endpoint. Under the paper-consistent `alpha=1/S`, P1/P2/P3 become **9.86%/14.92%/5.87%** and P0 completes. This large sensitivity is a warning against claiming the paper's result was replicated or treating the first pass as the preferred model. Both run directories and their exact source hashes are preserved.

Earlier-fold validation was not used to select settings. P1's NDCG@10 was 0.4276 for 2024 and 0.5326 for 2025; P2 was 0.4822/0.5232; P3 was 0.5390/0.4875. The ordering changes between years. Only 24 already-inspected test months exist, so this does not establish stability or independent generalisation.

P2's strongest one/five/ten securities account for 8.68%/39.57%/59.89% of all **positive** stock contribution; their shares of net gain are 19.35%/88.22%/133.53%, where >100% means losses elsewhere offset winners. The top five for P2 are PDD.OQ, STX.OQ, PLTR.OQ, AMAT.OQ and LULU.OQ. P1 and P3 top-five net-gain shares are 141.00% and 205.06%. P2 overlaps simple momentum by only 1.79 of ten holdings per month on average. These diagnostics show concentration and different selections, not a causal explanation of performance.

## Verification and limits

The corrected run produced 16/16 complete 0/5/10/25-bps ledgers and 24 saved quarterly fits. Independent wealth reconciliation has maximum absolute error **4.00e-15**; higher costs lower terminal wealth in every variant. Every saved fit and validation cutoff has a mature label endpoint strictly before the next test cutoff. The common test panel has 2,411 candidate rows across 24 decisions, 99–101 eligible candidates per decision; 57 rows lack at least one MACD feature, retained as missing rather than filled. Saved source/data/artifact hashes were rechecked: 939 original LSEG-run outputs, 202 frozen-exit outputs, 82 first-run outputs and 95 corrected-run outputs. The full suite passes **126 tests**. An existing Streamlit UI test timed out on the first full-suite attempt, then passed alone and in the second full suite; no research output was changed to address it.

The 22 predictors are paper-inspired approximations: the paper's composite response function and exact preprocessing code are unavailable. This study retains this project's next-month label, long-only Top-10 sizing and real-data accounting rather than the paper's 100-long/100-short, volatility-scaled gross design. The source's stock adjustment conventions and historical identity/event coverage remain provisional. The inspected two-year period cannot support a claim of paper replication, statistically established superiority or a selected new production model. A later independent, reconciled period is the next validity gate; do not tune on these results.

## Artifacts and reproduction

- Source and tests: `lab/paper_transfer.py`, `lab/paper_transfer_analysis.py`, `tests/test_paper_transfer.py`.
- Corrected run: `artifacts/paper_transfer/20261029T065829101106Z`; first completed approximation: `artifacts/paper_transfer/20261029T065516749312Z`; failed first attempt: `artifacts/paper_transfer/20261029T065329105757Z` (not a result).
- Processed monthly feature panel: corrected run's `paper_feature_panel.csv.gz`; saved predictions, schedules, models, validations, wealth/trade/event ledgers, contributions, costs, reconciliation and SHA256 manifest reside alongside it.
- Cross-run diagnostics: `run_comparison.csv`, `ranking_summary.csv`, `overlap.csv`, `calendar_year_returns.csv`, `source_hash_verification.json` and `figures/`. The exact first-run implementation is archived as `source_first_pass.py` with its verified manifest hash.
- From repository root: `.venv/bin/python -m lab.paper_transfer` creates a new corrected-formula timestamped run; `.venv/bin/python -m lab.paper_transfer_analysis` verifies the registered runs and regenerates figures; `.venv/bin/python -m unittest discover -s tests -v` runs the test suite.

The paper's reported 0.359 statistic and feature/parameter comparison are documented in `reports/research/POH_2021_CONFIGURATION_TRANSFER_AUDIT.md`; the source is [Poh et al., *Building Cross-Sectional Systematic Strategies by Learning to Rank*](https://arxiv.org/html/2012.07149).
