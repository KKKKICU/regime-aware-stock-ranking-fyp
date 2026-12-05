# Traceability map: problem → objective → method → result → conclusion

The backbone of the report. Every chapter section should be traceable to a row here, and every row should appear in
each chapter. When a draft section doesn't fit a row, either the section or the map is wrong.

Written 2026-11-30. Numbers come from `RESULTS.md`, `dev/*.csv` and the figure script, and were checked on that date.
Wording in this file is shorthand for planning. **Write the report's sentences yourself.**

---

## 1. The spine: what each chapter must answer, and what it hands to the next

| Ch | Question it answers | Must end by handing over… |
|---|---|---|
| 1 Introduction | What problem, for whom, and what exactly will be tested? | 4 measurable objectives and RQ1–RQ3, plus the scope (S&P 500, monthly, research not advice) |
| 2 Literature review | What is known, and where is the gap? | The gap: few studies test ML ranking on **large caps** with point-in-time membership, costs, pre-registration and a multiple-testing correction; reliability signals are rarely tested. **Check this claim against your Ch 2 similar-works table before stating it** |
| 3 Methodology | How will it be done, and why CRISP-DM? | The CRISP-DM phases mapped to the objectives (table 3 below) and the evaluation rules decided in advance |
| 4 Design and implementation | What data, what preparation, what models? | A leakage-free panel (65,443 stock-months) and 7 models plus a heuristic, fitted walk-forward |
| 5 Results and discussion | What happened, measured against the rules set in Ch 3? | An answer to each RQ, the diagnostics explaining it, and the deployed product |
| 6 Conclusion | Were the objectives met, what does it mean, and what's next? | Achievement per objective, then limitations, each with its recommendation |

**The single story** (say it in one breath before writing anything):
- Ch 1: investors lack a repeatable way to test a stock-picking rule, so the project built one.
- Ch 4: the test was made as fair as possible: point-in-time, no look-ahead, costs, rules set in advance.
- Ch 5: under that test, none of the ML models ranked large caps better than chance, and regime and reliability
  layers did not change the picture. The diagnostics explain why: a high-beta tilt and no alpha.
- Ch 6: so the honest system output is "no strong recommendation".

**A negative result is still a finding.** The objectives were to *build and test*. They are achieved even though
the hypotheses were not supported. Keep "objective achieved" separate from "hypothesis supported" everywhere.

---

## 2. Objective map (the core table)

The IR objectives have the right content but aren't measurable (IR feedback point 2). For each objective, the
"success test" column gives the elements to put into your own wording. The tests are the ones pre-registered in
`PROTOCOL.md`, so they were not chosen after seeing the results.

### O1: the dataset (supports every RQ)
| Link | Content |
|---|---|
| Problem (IR §1.2.3) | Survivor samples and look-ahead make backtests look better than reality |
| Success test | (a) Point-in-time membership with ≥ 500 members at every decision. (b) A cap-weighted rebuild tracks `.SPXTR` with correlation ≥ 0.99. (c) The future-corruption test passes. (d) Fundamentals are used only after their announcement date |
| CRISP-DM | Data understanding, then data preparation |
| Method / implementation | Ch 3 data and leakage rules; Ch 4.2–4.4 |
| Result | (a) 501–506 members over 130 month-ends; 726 stocks, 104 of the Dec-2015 members later delisted. (b) Correlation 0.998, tracking error 1.0%/yr. (c) Passes. (d) Median filing lag 31 days, 90-day fallback rule. Missing values median 1.4% |
| Evidence | `fig4_01`–`fig4_09`, `tests/test_benchmark_eval.py`, `notebooks/fyp_lseg/01`–`02` |
| Met? | **Met, and better than the IR's plan**: point-in-time instead of a fixed-survivor sample |
| Ch 6 | Achievement; contribution (a reusable, leakage-tested point-in-time pipeline) |
| Limitation → recommendation | Licensed data can't be redistributed → rebuild on WRDS/CRSP. Total returns are rebuilt from price plus dividends → check against a vendor total-return series. The same-day tie quirk affects 59 rows → fix the tie rule |

### O2: compare the rankers (RQ1)
| Link | Content |
|---|---|
| Problem (IR §1.2.2) | Published predictors decay, and it's unclear whether ML complexity helps on large caps |
| Success test | Out-of-sample over 92 months (2019-01 → 2026-08). Model A beats B only if the paired differences in NDCG@10 **and** rank IC are both > 0 with Newey-West t ≥ 2. A model shows skill if its rank IC has t ≥ 2. Top-10 and top-5, after 10 bps costs |
| CRISP-DM | Modelling, then evaluation |
| Method / implementation | Ch 3 walk-forward and metrics; Ch 4.5 |
| Result | Not distinguishable in all 3 pre-registered pairs. Rank IC: MOMRISK −0.004 (t −0.17), Ridge +0.001 (0.08), LMART +0.009 (0.52). Elastic Net was degenerate, with all coefficients 0. NDCG@10 rewards volatility (r = 0.60 with the volatility tilt) |
| Evidence | `fig5_01`, `fig5_02`, `dev/rq1_metrics.csv`, `rq1_comparison.csv` |
| Met? | **Objective met** (the comparison was done to plan). **Hypothesis not supported**: no model ranks better than chance |
| Ch 6 | Contribution: the NDCG pitfall; agreement with the finding that large caps are the least predictable |
| Limitation → recommendation | 92 months, mostly one market regime → the Phase C confirmation and a live track record. Defaults fixed after tuning gave no gain → risk-aware objectives |

### O3: regime exposure and portfolios (RQ2)
| Link | Content |
|---|---|
| Problem (IR §1.2.2) | Picking stocks isn't the whole decision; how much to invest depends on market conditions |
| Success test | Versus the same portfolio fully invested: "improves" only if ΔSharpe > 0, ΔSortino > 0 and a smaller drawdown, **with the 90% bootstrap CI of ΔSharpe excluding 0**. 10 bps costs (5/25 sensitivity) |
| CRISP-DM | Evaluation |
| Method / implementation | Ch 3 regime rule; Ch 4.5 portfolio construction |
| Result | "No improvement" in all 6 cases (2 rules × 3 bases). Drawdowns were smaller by 3.6–8.3 points (index −24% → −20%), but Sharpe 0.81 vs 0.82. Helped in COVID; whipsawed in 2022–23 |
| Evidence | `fig5_04`, `dev/rq2_metrics.csv`, `rq2_comparison.csv` |
| Met? | **Objective met. Hypothesis not supported** for risk-adjusted return. A drawdown benefit was observed, but its interval includes 0 |
| Ch 6 | For lowering risk, holding less of the index worked better than stock selection (E7 vs R1) |
| Limitation → recommendation | Only fast V-shaped crashes in 2019–26 → Phase C (2006–2015, incl. 2008): rules directionally better (ΔSharpe +0.13 to +0.21, drawdown −20 pts), not significant |

### O4: reliability, explanation and dashboard (RQ3)
| Link | Content |
|---|---|
| Problem (IR §1.2.3) | A ranked list looks equally confident whether or not the evidence is strong |
| Success test | (a) Reliability is informative only if the composite's Spearman correlation with next-month excess has t ≥ 2 **and** the normal-minus-other CI excludes 0. (b) Explanations for every pick. (c) A dashboard showing every view in the IR's FR1–FR10 |
| CRISP-DM | Evaluation, then deployment |
| Method / implementation | Ch 3 reliability indicators; Ch 4.5; Ch 5.3 |
| Result | (a) ρ −0.03 (t −0.24); normal − other −0.16%/month, CI [−2.0%, +2.1%]. **Not informative.** Abstention's gain is mechanical: random abstention matches it in 41% of draws. (b) **Gap**, see section 5. (c) `fyp_app.py` has 10 tabs: the results story plus "This month's picks" and "Why these picks?" (built 30 Nov 2026), and the live paper-trading pipeline |
| Evidence | `fig5_06`, `dev/rq3_tests.csv`, `rq3_abstention.csv`, dashboard screenshots |
| Met? | (a) Met, with a negative answer. (b) and (c) Met: G1, G2 and G4 built (section 5) |
| Ch 6 | The honest system output is "no strong recommendation"; agreement is not reliability (ρ −0.27, recorded but not claimed) |
| Limitation → recommendation | No ranking skill for the reliability layer to detect → retest once a ranker with real skill exists |

---

## 3. CRISP-DM phases: plan (IR) against actual (for Ch 3, Ch 4 and the Gantt chart, Appendix E)

The dates are reconstructed from `PROJECT_STATUS.md`, git history and file dates. **Check them against your own
memory** before putting them in the Gantt chart.

| Phase | IR plan | What actually happened | Where in the report |
|---|---|---|---|
| 1 Business understanding | 25 May – 17 Jul 2026 | IR (problem, RQs, literature) | Ch 1–2 |
| 2 Data understanding | 15 Jun – 5 Aug | IR: DarkMatterNet audit, 306 candidates. **Oct 2026:** fixed-sample verification, then Yahoo/price checks (Oct 8–16) | Ch 4.2, why the source changed |
| 3 Data preparation | 6 Aug – 16 Oct | **Oct 17 – Nov 14:** exploratory work and audits on the old sample. **Nov 22–24:** point-in-time membership rebuilt (run3). **Nov 25–28:** LSEG extraction, phases A/B/D, panel built | Ch 4.2–4.4 |
| 4 Modelling | 5 Oct – 20 Nov | **Nov 24:** benchmark eval and regime study. **Nov 28:** ML comparison run1 and tuning. **Nov 29:** Protocol 2 (RQ1–RQ3) | Ch 4.5 |
| 5 Evaluation | 9 Nov – 18 Dec | **Nov 29:** RQ1–RQ3, diagnostics, explorations E3/E7–E11. **Nov 30:** Phase C confirmation (run once) | Ch 5.2 |
| 6 Deployment | 1 Dec – 8 Jan 2027 | **Nov 29:** results dashboard and paper-trading pipeline. **Dec:** first live decision and the report. **Submission 16 Dec** (the IR's 8 Jan date is superseded) | Ch 5.3 |

**Honest point for Ch 6 (critical evaluation):** about six weeks (Oct–mid Nov) went into a data source and audit
tooling that were later replaced. Say what was learned from it: the provenance checks found the survivorship
problem that justified moving to LSEG.

---

## 4. Deviation register: IR promise → what was done → why

Every row must (1) be explained where it occurs in Ch 3/4 and (2) be shown to the supervisor at meeting 4.

| # | IR said | Done | Why | Report § | Supervisor OK? |
|---|---|---|---|---|---|
| D1 | DarkMatterNet fixed-survivor sample, 306 stocks | LSEG point-in-time S&P 500 (726 stocks over time) | Removes survivorship bias; the fixed source was unsuitable | 4.2 | [ ] |
| D2 | Decisions 2014–2023, test from 2018 | Development 2016–2026 (test 2019-01 → 2026-08), plus 2006–2015 confirmation | LSEG coverage; adds an untouched sample | 4.2, 5.2.6 | [ ] |
| D3 | Return relative to SPY | Total return against `.SPXTR` | LSEG index is total return; the rank order is identical | 4.3.4 | [ ] |
| D4 | About 8 price features | 38 (12 price, 16 fundamental, 10 analyst) | LSEG made fundamentals and analyst data available; each feature cited | 4.4.1 | [ ] |
| D5 | Heuristic 50/20/15/10/5 over 5 parts | Equal-weight (mom12 + mom6 + hi52 − vol63)/4 | Simpler; fixed before testing | 4.5.1 | [ ] |
| D6 | Elastic Net | Elastic Net (degenerate: all-zero) + Ridge substitute | Elastic Net shrank to zero every year | 4.5.2 | [ ] |
| D7 | LambdaMART tuned on a grid with NDCG@10 early stopping | Fixed defaults (depth 3, lr 0.05, 300 trees) | The run1 tuning grid gave no out-of-sample gain | 4.5.3, 4.5.8 | [ ] |
| D8 | — | Extra models: RF, XGB, MLP, ensemble | Needed for the RQ3 agreement indicator | 4.5.4–4.5.7 | [ ] |
| D9 | Regime: SPY 200-day average + volatility, 3 states 100/50/0% | R1: 10-month average, 100/50%. R2: 16% volatility target | Monthly decisions; R1 is the classic monthly rule, R2 was best in stage 1 | 5.2.2 | [ ] |
| D10 | Reliability thresholds from training/validation; 6 indicators incl. rank correlation, model health, bootstrap-refit stability | Expanding terciles after a 24-month burn-in; 4 indicators in the pre-registered composite. Rank correlation and a past-only model-health check added on 2 Dec for **display only**; bootstrap-refit stability not built | Uses only past months; the composite's rules were fixed before testing, so the extras cannot join it. Bootstrap refits are out of proportion to an uninformative indicator | 4.5.12, 5.2.3 | [ ] |
| D11 | Global SHAP and coefficients; per-stock SHAP; explanation stability; ranked-list, stock-detail and provenance views | **Built 2 Dec:** exact SHAP for Ridge, RF, XGB and LambdaMART per refit year and per pick (refits reproduce stored scores to 4e-16), year-to-year and month-to-month stability, agreement with the surrogate. The ensemble's per-pick reasons still come from the monthly surrogate (R² 68–92%). MLP has no SHAP | A rank average of five models cannot be split exactly between features; the IR promised SHAP for tree models only | 4.5.13, 5.3.1 | [ ] |
| D12 | Paper trading excluded (IR §1.5.2) | Alpaca paper-trading demonstration added | Shows the pipeline works on unseen data; not evidence | 5.3.2 | [ ] |
| D13 | — | Diagnostics (CAPM, drag, deflated Sharpe) and 6 risk explorations | Explain the RQ answers; pre-registered and counted (64 variants) | 5.2.4–5.2.5 | [ ] |
| D14 | Timeline to 8 Jan 2027 | Submission 16 Dec 2026 | University deadline | Appendix E | — |

---

## 5. Gaps closed for Ch 5.3 (the product is half the marks)

IR Objective 4 and FR7–FR9 promised views the dashboard originally lacked. Status on 30 Nov 2026:

| Gap | IR reference | Proposal | Effort |
|---|---|---|---|
| G1 Explanations | FR8, §3.5.8 | Global: Ridge coefficients and tree-model feature importance (or SHAP) per refit year. Local: each pick's top features | **Done:** "Why these picks?" tab (`lab/fyp_explain.py`, `tools/export_fyp_explain.py`) |
| G2 Monthly decision view | FR7, FR9, §3.5.11 | A "This month" tab: the ranked top-10 with score, agreement, margin, stability, data-quality state, data date and model version | **Done:** "This month's picks" tab, Sep 2026 decision; refreshes from live decisions when the export is rerun |
| G3 Top-5 robustness | Objective 3 | Already computed in `rq1_metrics.csv` (top-5 Sharpe, excess). Just report it in Ch 5.2.1 | Minutes |
| G4 Provenance and limitations panel | FR9, FR10 | Data snapshot hash, decision date, model version, the non-advice disclaimer. The disclaimer exists in "Was it a fair test?"; add the rest | **Done:** model-version block in "This month's picks" |
| G5 SHAP and explanation stability | FR8, §2.4.5, §3.5.8 | SHAP for the tree models and Ridge; fold summaries; stability | **Done 2 Dec:** `lab/fyp_shap.py`, `tools/export_fyp_shap.py`, SHAP section and per-pick SHAP in "Why these picks?" |
| G6 Home status, portfolio and stock-detail views | §3.5.8, §3.5.11 | Home: system status, data date, regime. Portfolio: weights, sectors, exposure, cash, costs. Stock detail: history, model differences, distance from the selection boundary | **Done 2 Dec:** status strip on "The answer"; "The portfolio as a whole" block; per-pick model ranks, lead over 11th place and 12-month history |
| G7 Remaining Table 45 indicators | §3.5.7 | Rank correlation; model health | **Done 2 Dec (display only):** "Two more checks" on "Can you trust a pick?" |

**IR promise audit (2 Dec 2026).** Every FR1–FR10 item and every view in IR §3.5.7–3.5.11 was checked against the code. Not built, by decision:
- bootstrap-refit stability (D10);
- SHAP for the MLP (not promised);
- the survivor-sample limitations panel (no longer applies: the data are point-in-time);
- inserting the ethics form into the system (it goes in Appendix B).
The monthly pipeline stays within the 15-minute performance target, apart from the optional SHAP export (about 8 minutes).

G1, G2 and G4 were a small, separate build: dashboard views over results that already exist, with **no new variants** (still 64). Objective 4 is reported as achieved. G3 is a reporting task only.

---

## 6. Things that must stay consistent everywhere (check every chapter for these)
- **Variant count: 64.** Phase C is a replication and adds nothing.
- **Test period:** 92 months, 2019-01 → 2026-08. **Panel:** 65,443 stock-months, 130 decisions, 2015-12 → 2026-09.
- **Benchmark:** S&P 500 total return (`.SPXTR`): Sharpe 0.82, CAGR 16.3%, max drawdown −23.8% over the test period.
- **Costs:** 10 bps one way, with 5/25 bps sensitivity.
- **Model names:** use one spelling throughout. "LambdaMART" in prose and LMART in tables; "momentum-risk heuristic" (MOMRISK); "ensemble" (ENS-F2).
- **SDG 9, target 9.5,** on the cover, abstract, Ch 1.6 and Ch 6.
- **"Objective achieved" ≠ "hypothesis supported".**
