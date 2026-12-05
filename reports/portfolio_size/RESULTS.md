# PORTFOLIO-SIZE-1 — frozen-ranking concentration sensitivity

Executed 2026-10-29 from the registered `PLAN.md`. Final run: `artifacts/portfolio_size/20261029T055920535135Z`. Earlier successful runs `20261029T055548330888Z` and `20261029T055705158257Z` are retained; the final rerun adds observed-outcome ranking diagnostics and reproduces every portfolio result. Source is the frozen LSEG PIT run `artifacts/lseg_runs/20261008T045750866811Z`, with reviewed exit terms. This is an **exploratory, already-inspected evaluation period**, not a new validation set. Prices are supplied LSEG PriceClose changes with explicitly reviewed events; the source has no certified stock total-return convention.

## Size relative to the eligible universe

| Market | Decisions | Eligible candidates per decision | Tested holdings | Approximate selected fraction |
|---|---:|---:|---:|---:|
| Nasdaq-100 | 24 | 99–101, median 101 | 10; 20 | about 10%; about 20% |
| S&P 500 | 36 | 493–500, median 496.5 | 10; 20; 50 | about 2%; 4%; 10% |

The saved model scores **every eligible candidate**, then the portfolio takes a prefix of the ordering. Top 50 is a plausible S&P decile analogue; it would represent about half the Nasdaq candidate set and was not registered for Nasdaq. More holdings do not change frozen rankings or Rank IC. The model was not refitted.

## Complete 10-bps price-return ledgers

| Market | Ranking | Holdings | CAGR | Annual volatility | Max drawdown | Gross turnover sum | Status |
|---|---|---:|---:|---:|---:|---:|---|
| Nasdaq-100 | Frozen LambdaMART A | 10 | 6.19% | 28.86% | -36.07% | 35.69 | COMPLETE; exact frozen control |
| Nasdaq-100 | Frozen LambdaMART A | 20 | **6.11%** | 25.52% | -30.32% | 27.53 | COMPLETE |
| Nasdaq-100 | Simple 12–1 momentum | 10 | 26.88% | 36.04% | -36.84% | 13.33 | COMPLETE; exact frozen control |
| Nasdaq-100 | Simple 12–1 momentum | 20 | 18.02% | 28.48% | -29.78% | 13.11 | COMPLETE |
| S&P 500 | Simple 12–1 momentum | 10 | 30.78% | 31.30% | -33.05% | 25.96 | COMPLETE; exact frozen control |

Native Nasdaq price-index comparator on the matched dates: **21.71% CAGR**. S&P price-index comparator: **19.14% CAGR**. Both are price indexes, not investable ETF total returns. Nasdaq Top-20 LambdaMART has lower observed volatility and drawdown, but virtually unchanged CAGR and still trails the benchmark and both complete momentum portfolios. Nasdaq momentum's Top-20 return falls below its Top-10 return. These are realized-path observations, not proof that Top 10 is generally optimal or that Top 20 is a validated risk rule.

## S&P portfolios that cannot complete

| Ranking | Holdings | First missing required close | Security | Completed decision periods before failure | Intended periods affected from failure |
|---|---:|---|---|---:|---:|
| LambdaMART A | 10 | 2023-03-13 | Signature Bank (`SBNY.OQ^C23`) | 1 | 35/36 |
| LambdaMART A | 20 | 2023-03-13 | Signature Bank (`SBNY.OQ^C23`) | 1 | 35/36 |
| LambdaMART A | 50 | 2023-03-10 | SVB Financial (`SIVB.OQ^C23`) | 1 | 35/36 |
| Momentum | 20 | 2023-06-09 | Biogen (`BIIB.OQ`) | 4 | 32/36 |
| Momentum | 50 | 2023-06-09 | Biogen (`BIIB.OQ`) | 4 | 32/36 |

The S&P Top-50 test **was executed but has no defensible full-period return**. SVB is an unresolved terminal-price case in the existing exit register; Top 50 exposes it before the frozen Top-10 Signature Bank failure. Biogen's supplied close is temporarily absent and later resumes, so treating it as a terminal zero or a last-close cash exit would be wrong. The first stop also means later issues may remain hidden. No price, proceeds, or holding substitution was fabricated.

## Ranking quality at the wider cutoffs

| Market | Ranking | NDCG@10 | NDCG@20 | NDCG@50 | Mean Rank IC |
|---|---|---:|---:|---:|---:|
| Nasdaq-100 | LambdaMART A | 0.4709 | 0.4705 | — | 0.0069 |
| Nasdaq-100 | Momentum | 0.5428 | 0.5320 | — | 0.0244 |
| S&P 500 | LambdaMART A | 0.4764 | 0.4817 | 0.4943 | 0.0242 |
| S&P 500 | Momentum | 0.5656 | 0.5482 | 0.5342 | 0.0398 |

These are **descriptive observed-outcome diagnostics**, not complete economic portfolios. They omit missing matured targets (three stock-month rows in the Nasdaq test and seventeen in S&P), so missing-outcome bias remains. Changing `k` changes the metric's emphasis, while the saved ranking and Rank IC remain fixed. The LambdaMART–momentum gap persists at the wider tested cutoffs. NDCG scores at different `k` should not be compared as a return series.

## Validation and interpretation

- All ten registered strategy/size combinations have a saved outcome: five complete and five explicitly blocked. Five complete daily ledgers independently reconcile wealth, event units and transaction costs; maximum wealth difference **5.78e-15**. The two Nasdaq Top-10 and S&P momentum Top-10 equity curves reproduce the frozen controls within **1e-10**. Both benchmark paths reproduce their frozen controls.
- All saved selected names are in their decision-date eligible set. Every enlarged portfolio retains the exact frozen Top-10 prefix. There are 24 Nasdaq and 36 S&P decision groups; no model fit or new score was generated.
- The full automated suite passed **119/119 tests**, including saved-ranking prefix, eligibility and frozen Nasdaq NDCG@10 regression checks. Test log: `reports/portfolio_size/tests.log`.
- The Nasdaq result directly rejects **portfolio size alone** as a sufficient explanation of LambdaMART's weak return in this period: doubling from ten to twenty names changes its CAGR by only **-0.07 percentage points**. It can reduce risk and turnover. It does not repair the underlying rank signal.
- Because these dates and rules have been inspected repeatedly, this is descriptive sensitivity only. A larger size cannot be chosen as the new default from this table. A fresh evaluation would be required after the source/exit data gate.

## Reproduce

```sh
cd "/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab"
.venv/bin/python -m lab.portfolio_size_sensitivity
.venv/bin/python -m unittest discover -s tests -v
```

The command creates a new timestamped run; source run files and frozen models remain untouched. Machine-readable metrics, failures, daily/trade/event ledgers, candidate coverage, ranking diagnostics, reconciliation and hashed input/output manifest are in the final run directory.
