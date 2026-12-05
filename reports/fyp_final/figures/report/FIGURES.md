# Report figures (Chapters 4–5)

Made by `tools/export_report_figures.py` (about 10 s) from stored data and results.

**Format:**
- 300 dpi PNG, 6.3 in wide, which fits A4 with 2.5 cm margins.
- In Word, insert each at 100% width (Insert → Pictures). Don't stretch them.

**Checks:**
- The script checks itself against the stored results before drawing: RQ1 rank IC, and the index's Sharpe and CAGR.
- The charts show aggregates only, so no licensed LSEG rows appear in them.

**Captions:**
- Each image carries a one-line headline and a grey source note.
- Write the Word caption ("Figure N: …") in your own words, listed in the List of Figures.

**To rebuild:**

```bash
.venv/bin/python tools/export_report_figures.py
```

| File | Outline § | What it shows | Data |
|---|---|---|---|
| `fig4_01_universe_members` | 4.3.1 | 501–506 members per month across 130 month-ends. Orange marks those later delisted, merged or renamed: 104 of 504 in Dec 2015. A survivor-only sample would drop them | modelling panel |
| `fig4_02_index_rebuild_check` | 4.3.1 | Cap-weighted rebuild of members' next-month returns against `.SPXTR`. Correlation 0.998, tracking error 1.0%/yr. The earlier daily check gave 0.997 and 1.2%; quote whichever one you show | panel, `index_tr` |
| `fig4_03_missing_by_feature` | 4.3.2 | Missing share for each of the 38 features. Median 1.4%; the worst is `ltg` at 16.3% | panel |
| `fig4_04_return_distribution` | 4.4.3 | Next-month returns: sd 9.6%; fat tails; 3.9% of returns move more than ±20% | panel |
| `fig4_05_return_dispersion` | 4.4.3 | 90th–10th percentile gap each month. Median 16%; peak 38% in the COVID month | panel |
| `fig4_06_total_return_vs_price` | 4.2 / 4.3.4 | `.SPXTR` against `.SPX`. Dividends add about 1.9% a year, which is why the benchmark is total return | `index_tr`, staging `benchmark` |
| `fig4_07_statement_availability` | 4.3.4 | Days from quarter end to announcement (median 31), with the 90-day fallback rule marked | `fund_q` |
| `fig4_08_feature_correlation` | 4.4.3 | Correlation heatmap of the 38 rank features, by family. Strongest pair: `vol63`–`down63` at 0.89 | panel |
| `fig4_09_rank_transform_before_after` | 4.3.3 / 4.3.5 | Book-to-market before (skewed, with outliers) and after the monthly percentile rank. The before/after the briefing asks for | panel |
| `fig5_01_rq1_rank_ic_by_year` | 5.2.1 | Rank IC by year for MOMRISK, Ridge and LambdaMART: no consistent sign | `dev/scores_rq1.parquet`, panel |
| `fig5_02_rq1_ndcg_rewards_volatility` | 5.2.1 | NDCG@10 rises with a model's volatility tilt (r = 0.60); rank IC does not | scores, `dev/rq1_metrics.csv` |
| `fig5_03_growth_and_drawdown` | 5.2.1 / 5.2.4 | Growth of $10,000 and drawdowns, 2019–2026, after costs: the ensemble, LambdaMART and MOMRISK against the index | `dashboard/monthly.csv` |
| `fig5_04_rq2_regime_exposure` | 5.2.2 | Drawdown of the index with and without R1 (−24% vs −20%), and R1's equity exposure each month | `monthly.csv` |
| `fig5_05_risk_reward_map` | 5.2.5 | Volatility against Sharpe for every strategy. None is above the index's Sharpe line | `monthly.csv` |
| `fig5_06_rq3_reliability_states` | 5.2.3 | Next-month excess return by reliability state (normal, cautious, no strong recommendation). The means are all about −0.1% to −0.4% | `monthly.csv` |
| `fig5_07_beta_vs_alpha` | 5.2.4 | CAPM beta against alpha, with 90% CIs. The ML portfolios have β 1.25–2.0, and no alpha distinguishable from zero | `dev/diag_capm.csv` |

## Not made here, on purpose
- **Draw these yourself in draw.io:** the pipeline/architecture diagram, the walk-forward timeline, and the
  paper-trading flow. AI-generated diagrams score 0.
- **Screenshots** for §5.3, the dashboard (`fyp_app.py`, 8 tabs) and the Alpaca paper account: take them yourself
  once the paper trade has run.
- **Phase C confirmation (§5.2.6):** add it after the LSEG trip.
- The older `../walk_forward_*.png` files come from an earlier run (top-50). Use the ones listed here instead.
