# Signal comparison — pre-registered protocol (written 2026-11-25, before any run)

**Question.** Is the LambdaMART ranker's shortfall against 12-1 momentum caused by its learning target
(raw return rank, no risk penalty)? And does a risk-aware signal, learned or simple, beat plain
momentum and the index?

**Motivation (post-hoc, stated openly).** `reports/benchmark_eval/ranker_diagnosis/DIAGNOSIS.md` found
that run1 LambdaMART picked stocks with about the same average return as momentum, but at 49% vs 31%
volatility, because its label is dominated by market direction. Both new signals below were designed
**after** seeing run1 results, so they are labelled post-hoc. This protocol fixes every choice before
they are run.

## 1. Signals (4)
Each signal is computed at decision close *t* from closes ≤ *t* only.

| ID | Signal | Status |
|---|---|---|
| MOM | 12-1 momentum, exactly as run1 (`mom12_1`) | reference, unchanged |
| LMART | run1 LambdaMART, unchanged: same 12 rank features, label = grade of raw next-month return rank, `rank:ndcg`, same hyper-parameters | reference, unchanged |
| RESMOM | **Residual momentum.** Regress daily stock returns on daily index returns over sessions *t*−251 … *t* (OLS with intercept). Score = sum of residuals over *t*−251 … *t*−21 ÷ standard deviation of residuals over the same span. Needs ≥ 200 valid returns. (Market-only version of Blitz, Huij & Martens 2011; the Fama-French factors are not used.) | new (post-hoc) |
| LMART2 | **LambdaMART with a risk-adjusted residual label.** Features: run1's 12 rank features + the RESMOM rank (13). Label: *z* = (ret − beta126 × index_ret) ÷ (vol63 × √21), where ret and index_ret are the next holding-period returns and beta126 and vol63 are known at *t*. Grade = min(4, ⌊5 × cross-sectional pct-rank of *z*⌋). Model, objective (`rank:ndcg`), hyper-parameters, seed and walk-forward schedule identical to LMART. **No tuning.** | new (post-hoc) |

The label uses future returns only as a training target. Walk-forward training uses only rows whose
exit date precedes the first decision of the test year (run1 purge rule).

## 2. Universes and windows
- **A. Nasdaq-100, point-in-time** (`market == "ndx"`, `observed_member & !membership_uncertain`,
  about 102 names/month, membership from 2017-01). Market series: `.NDX` Price Close.
  ML models are **trained on S&P 500 cross-sections** with the same walk-forward cut-offs (NDX history
  alone is too short), then score NDX members. Feature ranks are taken within each universe/month.
- **B. S&P 500, point-in-time**, as run1. Market series: `.SPX` Price Close.
- **Test decisions:** 2019-01-31 → 2026-08-31 for both (92 months).
- **Honesty about re-use.** Neither universe is a pristine hold-out. Run1 and the regime stages used the
  S&P 500 window. Earlier project phases evaluated fixed-survivor Nasdaq cohorts (including 2023–2026
  holdings), but **not** the full point-in-time Nasdaq-100 with these signals. The only unseen test is
  the forward paper record (§7). A conclusion therefore requires agreement across **both** universes.

## 3. Portfolio construction (identical for every signal)
- **Primary (P1):** select with a buffer, then capped inverse-volatility weights (`lab/sleeve.py`
  rules). S&P 500: hold 25, keep while rank ≤ 50, cap 8%. Nasdaq-100: hold 10, keep while rank ≤ 20,
  cap 15% (about the same share of a 100-name universe).
- **Secondary (P2):** run1's equal-weight top-k (k = 10 and 50 for S&P; 10 and 25 for NDX), kept for
  continuity with run1.
- Monthly rebalance. Holding-period returns run from the session after the decision to the session
  after the next decision (run1 dataset). Turnover is measured on drifted weights. Cost is 10 bps
  one-way × turnover (5 and 25 bps as sensitivity). Terminal exits use the last close (run1 rule).
  Long-only, fully invested; no regime or volatility overlay (studied separately in
  `reports/regime_strategy`).

## 4. Benchmarks and controls
SPX price return (headline "vs S&P 500"); the universe's own price index (`.NDX` for A); and
equal-weight all members of the universe. Stock returns are price-only, so all comparisons are
price-vs-price. The dividend gap is noted, not corrected.

## 5. Metrics
- **Signal level:** mean monthly Spearman rank IC (and t), top-decile and bottom-decile average excess
  over equal-weight members, and the correlation of each score with vol63, beta126 and mom12_1.
- **Portfolio level:** CAGR, arithmetic mean, vol, Sharpe, max drawdown, excess CAGR vs SPX,
  tracking error, information ratio, Newey-West t (3 lags) of monthly excess vs SPX, turnover,
  stationary-bootstrap one-sided p-value of the Sharpe difference vs SPX and vs MOM
  (`lab/perf.sharpe_diff_pvalue`, mean block 3 months, 5,000 draws, seed 0).
- **Robustness:** sub-periods 2019–2021 and 2022–2026; costs 5/25 bps; share of summed excess
  return from the top 5 stocks.

## 6. Decision rules (fixed now)
Evaluate on P1, 10 bps.
1. **Was the label the problem?** Yes if LMART2 has a higher Sharpe **and** a lower vol than LMART in
   **both** universes.
2. **Does ML earn its place?** Only if LMART2's Sharpe beats both MOM and RESMOM in both universes,
   with a bootstrap p < 0.10 vs MOM in at least one. Otherwise conclude that the simple signal is
   preferred.
3. **Is RESMOM a better simple signal?** If RESMOM's Sharpe ≥ MOM's in both universes, with drawdown
   no worse, it replaces MOM as the reference stock signal for further work.
4. **Beat the S&P 500?** Claimed only for a signal with positive excess CAGR vs SPX in both universes
   and a Newey-West t > 2 in at least one, reported alongside the variant count. Anything weaker is
   reported as "not distinguishable from the index".

The results are reported in full whatever they show, including failures.

## 7. Forward record
After this run, MOM, RESMOM and LMART2 (whatever the result) are frozen and scored monthly from the
2026-11-30 decision onward. These are paper portfolios only: the first genuinely out-of-sample
evidence.

## 8. Variant count
22 before this protocol + RESMOM + LMART2 = **24** signal or strategy variants. Running two universes
and two constructions is a pre-declared grid, reported in full, not chosen from.

## 9. Implementation plan
- `lab/signals.py`: `residual_momentum`, the LMART2 label, P1 monthly backtest (reusing
  `lab/sleeve.select` / `capped_inverse_vol`).
- `tools/run_signal_comparison.py <dir>`: builds the NDX dataset (`be.build_dataset(load_panel("ndx"))`
  plus RESMOM), adds RESMOM to the cached S&P dataset, and writes CSV outputs.
- Tests in `tests/test_signals.py`: no look-ahead for RESMOM (future-corruption test), label alignment,
  identical construction across signals, and LMART reproducing run1 exactly.
- Run once into `reports/signal_comparison/run1/`, then write `RESULTS.md`.
