# HYBRID-RANK-1 — completed exploratory result (2026-10-27)

Registered design: `reports/hybrid/PLAN.md`. Executed run: `artifacts/hybrid_rank/20261027T051846389788Z`. Source data: frozen Nasdaq PIT monthly cross-sections and original LambdaMART scores in `artifacts/lseg_runs/20261008T045750866811Z`; reviewed exit terms from the October 14 replay. The original model, features, fit settings, predictions, portfolio rules, price panel and previous reports were not changed. The two score blends were fixed at 50/50 before their returns were computed.

## Outcome at 10 bps, matched February 2024–February 2026 period

| Strategy | CAGR | Terminal wealth (initial 1) | Annual volatility | Maximum drawdown | Beta | Gross turnover |
|---|---:|---:|---:|---:|---:|---:|
| Three-signal multi-momentum rule | 34.45% | 1.80993 | 30.46% | -32.52% | 1.16 | 23.87 |
| Simple 12–1 momentum rule | 26.88% | 1.61136 | 36.04% | -36.84% | 1.46 | 13.33 |
| Nasdaq-100 price benchmark | 21.71% | 1.48246 | 20.99% | -22.93% | 1.00 | 1.00 |
| Frozen LambdaMART + simple momentum rank | **11.81%** | **1.25079** | 32.87% | **-40.29%** | 1.36 | 30.06 |
| Frozen LambdaMART + three-signal momentum rank | **10.19%** | **1.21461** | 29.25% | **-35.67%** | 1.18 | 28.25 |
| Frozen original LambdaMART A | 6.19% | 1.12781 | 28.86% | -36.07% | 1.14 | 35.69 |

The hybrids improve the frozen LambdaMART's historical CAGR by 5.63 and 4.00 percentage points respectively, while **both remain below the benchmark and both transparent momentum controls**. The simple-momentum blend's maximum drawdown is worse than either constituent control. Lower turnover than original LambdaMART does not close the return gap. It would be misleading to call either hybrid a successful model improvement or select a blend by this final-period table.

## Selection and rank evidence

There are 24 saved monthly decisions with 2,411 eligible prediction rows per hybrid and exactly ten selected RICs at each. All 24 original LambdaMART, simple-momentum and three-signal-momentum top tens were reproduced from frozen decision-date scores before blending. Every selection is within reconstructed membership. No future target was used in a blend score or eligibility gate. The final schedule row is the common February 2026 mark-to-market endpoint, not a purchase.

| Diagnostic mean over monthly groups | Frozen A | A + simple momentum | A + three-signal momentum | Simple momentum | Three-signal momentum |
|---|---:|---:|---:|---:|---:|
| Rank IC | 0.0069 | 0.0255 | 0.0334 | 0.0244 | 0.0373 |
| NDCG@10 | 0.4709 | 0.4998 | 0.5029 | 0.5428 | 0.5554 |

The hybrids move ranking diagnostics toward the momentum controls, but do not match their top-ten ordering or economic results. A better rank metric on these raw price targets need not translate into higher compounded, cost-inclusive portfolio wealth. The simple-momentum blend overlaps 4.79/10 A names and 4.71/10 simple-momentum names on average. The three-signal blend overlaps 3.75/10 A and 4.08/10 three-signal names. A score average is therefore a genuinely different set of holdings, not a 50/50 capital split between two portfolios.

As an uncertainty description, six-period circular block resampling (2,000 draws, seed 42) of the 24 execution-close holding-period return differences gives the following **mean difference in percentage points per period**. Initial entry cost sits before the first measured period. These are descriptive intervals on an already inspected period, with multiple comparisons; they are not confirmation tests.

| Hybrid minus control | Mean difference | Descriptive 95% interval |
|---|---:|---:|
| A + simple momentum minus A | +0.55 | [-0.48, +1.56] |
| A + simple momentum minus simple momentum | -1.11 | [-1.79, -0.44] |
| A + simple momentum minus Nasdaq benchmark | -0.50 | [-1.87, +0.83] |
| A + three-signal momentum minus A | +0.39 | [-1.32, +2.04] |
| A + three-signal momentum minus three-signal momentum | -1.66 | [-2.59, -0.85] |
| A + three-signal momentum minus Nasdaq benchmark | -0.66 | [-2.41, +1.53] |

## Accounting, cost and concentration

All eight 0/5/10/25-bps hybrid ledgers completed and independently reconciled; maximum daily wealth difference is `3.33e-15`. The final full suite passed **117 tests**, including blend arithmetic, future-target isolation, all saved selection-control matches and artifact verification. There are no unpriced exits in these particular realized paths. The 22 registered frozen input files stayed unchanged. No securities were deleted, prices filled, event proceeds invented, or model refits performed.

| Hybrid | CAGR at 0 bps | 5 bps | 10 bps | 25 bps | Top five share of positive security profit |
|---|---:|---:|---:|---:|---:|
| A + simple momentum | 13.50% | 12.66% | 11.81% | 9.32% | 40.71% |
| A + three-signal momentum | 11.75% | 10.97% | 10.19% | 7.88% | 40.95% |

At 10 bps, top-five security profit contributions exceed each hybrid's total net gain (125.6% and 113.9%, respectively), because other holdings and trading costs offset gains. Measured from the first execution-close wealth (after its entry cost), the simple blend's first/last twelve holding periods return 18.67%/5.51%; the three-signal blend 6.58%/14.07%. These splits are descriptive, not a schedule selector or independent temporal validation. The full selected stock ranks, score components, daily ledger, trade ledger, exit journal, attribution, concentration and reconciliation are saved in the run.

## Interpretation and limits

The strong momentum result was concentrated in a set of persistent winners and periods, with market exposure and turnover differences. Frozen LambdaMART already used three momentum features, yet learned a different mapping and selected only 1.46/10 simple-momentum names on average. A 50/50 ranking blend partially shifts selections toward momentum, but the current test shows that doing so is **not enough** to reproduce momentum's historical result. The original ranking target, discrete top-ten selection, risk preferences and timing all remain possible contributors; this experiment does not isolate their causal shares.

This is a retrospective idea developed after inspecting the same 2024–2025 outcomes. It is not an untouched holdout and cannot establish forecast skill. LSEG `PriceClose` adjustment/share-unit conventions, imperfect membership/identity history, unresolved exits in other paths, and missing dividends remain. The S&P 500 frozen LambdaMART path is still blocked; no S&P hybrid return is claimed. No new weight, threshold or model parameter should be chosen from this final table. A fresh, precommitted future dataset with updated membership, prices and event evidence is required before considering a hybrid for deployment.

## Reproduction

From the repository root with the existing local snapshot and environment:

```bash
.venv/bin/python -m lab.hybrid_rank run
.venv/bin/python -m lab.hybrid_rank verify
.venv/bin/python -m unittest discover -s tests
```

`register` was run before observing hybrid returns and recorded the starting Git revision, plan hash and frozen input hashes. Its pointer is `data/processed/latest_hybrid_rank.json`. The first run halted on a zero-versus-floating-rounding benchmark equality assertion; the tight numerical equivalence check found maximum discrepancy `2.22e-16`. A second run then stopped on a duplicate `bps` serialization argument. Both were infrastructure-only repairs, retained in local failure logs, and the successful third run used the same registered blend rules. The final manifest records the executed source hash and output hashes.
