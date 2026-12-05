# Interpretation, integrity and generalisation — 13 November 2026

Starting HEAD was `731ba54`, with a clean working tree. The beginner-friendly system/history explanation is **`CURRENT_PROJECT_OVERVIEW.md`** at the repository root. This report covers the subsequent registered diagnostic continuation, `INTERPRETATION-1`.

**The most material new finding is a cohort-key scope conflict, not another model setting.** No model was fitted, no historical financial strategy was added, and no old ledger, failed gate, IR or application default was changed.

## 1. Corporate actions: useful evidence ends before a rights valuation

The bounded WBA search found the buyer's [Houston clinic announcement](https://harborhealth.com/blog/announcements/harbor-brings-care-coverage-to-houston), indexed as an October 6, 2026 signed agreement with expected year-end closing and undisclosed terms. Harbor's [announcement index](https://harborhealth.com/blog?type=announcements) also refers to completed integration of 32 earlier Village Medical clinics. Operational integration does not establish realized net proceeds or DAP distributions. The Houston page/index disagree on clinic count (25 versus 27), which is not resolved by choosing a convenient number.

Direct primary-page retrieval returned HTTP403. It was not bypassed or retried. Indexed primary excerpts are evidence leads, not separately archived full-page verification. A reported October21 Horizon/Summit NJ agreement was found in [trade reporting](https://jerseyland.substack.com/p/horizon-strikes-deal-to-buy-summit), but no primary closing/proceeds/payment document was located. A reported gross transaction price cannot establish net cash received by the rights issuer.

The evidence chain has four distinct steps: **signed agreement → legal closing → realized net proceeds → distribution to rights holders**. The checked sources do not establish the last two. The original SEC contract remains the basis for known cash/right quantities. No actual new distribution, discount rate, executable right sale or fair value was entered. WBA stays unvalued; earlier cash-only sensitivities remain separate. No proof is claimed that no distribution occurred anywhere—only that this bounded review did not establish one.

The October agreement is also after the October1 backtest endpoint. Even a later verified payment would need its real event date; it could not be backdated into earlier wealth. `wba_evidence_assessment.csv` and `wba_search_scope.json` preserve the stages and retrieval limitations. Further broad searching has low immediate value without a rights-agent or issuer statement.

## 2. Historical coverage: first-snapshot samples omit later entrants

The supplied observed membership histories contain 762 distinct S&P security RICs and 194 Nasdaq RICs. Of these, 258 and 87 respectively first appear after the initial observed snapshot. **None of those later-entry cohorts is registered in the current SEC financial sample.** These are security identifiers/first observations in the supplied history, not counts of unique issuers or first-ever index entry.

At August31,2026, the expanded raw-RIC sample covers 33 of 498 price-feature-eligible S&P securities and 25 of 100 Nasdaq securities. Source registration counts such as “96 market-security records” do not imply broad full-index coverage. The first observed cohorts retain 337 S&P and 50 Nasdaq members at that date; later entries account for much of the remaining population.

Leaving an index is different from a company dying. The audit separately records former membership and dead-RIC suffixes, both retrospective classifications. They are not predictive model inputs. The Nasdaq extension's seven-name minimum remains below its registered eight-name gate; no threshold was lowered.

### A material source-key inconsistency

Existing membership reconciliation already distinguishes names under reused/backlabelled RICs:

| Registered source row | Existing dated historical key | Raw-key feature months | Historical-key feature months | Recent test months, raw / historical |
|---|---|---:|---:|---:|
| `JCI.N`, “JOHNSON CONTROLS ORD”, Dec2015 |`JCI.N^I16`|128|8|35 / 0|
| `LILAK.OQ`, Liberty Global LiLAC ClassC, Dec2016 |`LILAK.OQ^A18`|0|12|0 / 0|

The financial sampling used raw snapshot RICs, while the universe pipeline applies name-qualified predecessor corrections. For JCI, a plain RIC filter therefore follows a history also associated with Tyco/current JCI rather than the named old-Johnson predecessor. The raw snapshot contains both names. For LILAK it misses twelve existing historical feature months.

**This qualifies cohort interpretation, not arithmetic accounting.** The old experiments remain reproducible as raw-RIC experiments. They must not be called a verified name-qualified historical-security cohort. The inherited corrections are themselves provisional without complete permanent-ID/unit lineage, and do not automatically approve any SEC financial join.

Current `JCI.N` was selected in 14/35 expanded price-only LambdaMART months, 6/35 Ridge months and 21/35 momentum months. Its observed wealth contributions were approximately .1000, .0128 and .0821 initial-capital units. The LambdaMART original-to-expanded total wealth gain is only about .0349. That makes the scope issue material enough to prioritise, but **subtracting .1000 is not a valid JCI-removal backtest**: refits, replacements, weights and compounding would all change.

A new data revision must explicitly choose its sampling unit and apply dated reconciliation before cohort filtering. It must retain the original registered intent, failures and provenance—not choose whichever mapping gives better returns. No automatic cohort repair, retraining or old-result replacement was made here. Recovering pre-2018 LILAK history would not raise the 2023–26 Nasdaq breadth minimum, so the failed gate stays failed.

## 3. Why the original and expanded model results differ

We scored saved original/expanded price-only models on common/expanded candidates, without training or executing counterfactual trades. All parameter dictionaries and fit cutoffs matched. This yields four score cells: original model/common candidates, original model/expanded candidates, expanded model/common candidates, and the actual expanded model/expanded candidates.

For the full 35-month opportunity→refit path, the average changes in selected stock-minus-SPX raw target were:

| Learner | Extra candidate opportunities under original model | Expanded refit effect on expanded candidates | Total difference |
|---|---:|---:|---:|
| Ridge |−0.284 percentage points/month|+0.051|−0.232|
| LambdaMART |−0.202|+0.247|+0.046|

These are arithmetic score/selection diagnostics, **not net wealth, CAGR or causal contributions**. One additional common-only LambdaMART cell has an unknown selected outcome; its four-cell comparison is explicitly incomplete and has 34 paired complete months. No eleventh stock replaces an unknown selected stock.

Adding candidates changes the ranking problem even when stock returns and hyperparameters do not change. Approximately 17.5–18.0% of shared matured training rows change their five-grade relevance labels across the saved quarterly refits; the corresponding test-query diagnostic is about16.4%. Training population, query composition and feature distributions all change together. The grade observation does not isolate their causal shares.

On the identical common candidate set, original/expanded refitted Top10s overlap by7.46 names for LambdaMART and9.17 for Ridge on average. Actual original/expanded portfolios overlap by6.37 and7.17. About2.34/2.66 newly admitted names enter the expanded ten each month. Thus LambdaMART is more population-sensitive in these saved comparisons; that is not a universal theorem about trees.

Momentum needs no fit, yet its original small-cohort CAGR is33.21% and expanded CAGR21.94%. The broader Phase2 momentum study gives57.18% with much higher market beta. **Tuning cannot be the sole explanation of cohort dependence.** Those are different opportunity sets and exposures, not contradictory estimates of one fixed strategy on one population.

## 4. Concentration, ranking metrics and risk

The top five positive security contributors account for about86.2%/87.1% of net Ridge gain in original/expanded cohorts,76.7%/73.7% for LambdaMART, and74.3%/94.7% for momentum. Shares can exceed100% when losses elsewhere offset winners. Positive-period concentration is separately reported. These are realized path identities, not removal experiments or signals for selecting the next winner.

The expanded-versus-original wealth difference decomposes exactly into security and cost contributions. Momentum loses about .5245 initial-capital units: approximately−.5008 arises from changed contributions of original-cohort securities,−.0190 from added securities and−.0046 from costs. That shows displacement and path dependence matter, rather than merely the raw return of added stocks. The decomposition is not a causal intervention.

All six compared portfolios use equal Top10 target weights and almost full equity exposure. Their differences therefore primarily concern selection, persistence/refits, stock-risk exposure and costs—not a newly learned allocation or exposure policy. Existing Phase4 evidence separately shows that weighting/exposure changes can alter results substantially without improving ranking.

RankIC/NDCG are computed from realized outcomes. Their same-period relationship with portfolio returns is retrospective, not an ex-ante predictor. Expanded LambdaMART's NDCG/net-return Spearman correlation is only about.11; other cases are stronger. Ordering grades cannot fully reflect winning-stock return magnitudes, costs or portfolio compounding.

Raw best-ten capture must also be compared with opportunity count: random overlap is about4.50 names in the original cohort but2.92 in the expanded cohort. A fall from4.83 to3.69 captured names is not by itself evidence of worse classification accuracy. Scores and metrics are not investment-success probabilities.

## 5. Do annual fundamentals add enough new information?

About91.5% of consecutively observed monthly annual-feature values are unchanged from the preceding calendar month in both panels. Median time since the latest contributing publication is177days S&P and181days Nasdaq across their historical panels. This is consistent with slow annual information, but is **not proof that annual accounts cannot predict monthly returns**.

Within-cohort equal-month forecast errors remain near the training-mean baseline. Adding financial values slightly worsens Ridge MSE relative to price+availability: roughly.007445 versus.007433 in the original S&P cohort, .006858 versus.006852 in the expanded cohort. These are equal-month averages, not the older pooled-row metric. Absolute MSEs must not be compared across different cohort distributions as if they were an identical forecasting task.

Age-stratified rank associations use the registered fixed bins and are descriptive. Industry effects, sparse cells, current-source extraction and retrospective missingness remain confounders. Hypotheses about horizon alignment or additional economic information remain plausible; no new horizon, feature or model grid was fitted to choose a winner.

## 6. Reliability: four different axes

| Axis | What can be measured now | What is not established |
|---|---|---|
| Data integrity |Hashes, dates, raw/canonical scope, missingness, publication timing, accounting checks|Complete identity/return-unit correctness or a clean live identifier feed|
| Ranking stability |Same-date saved-model refit overlap and next-month shortlist overlap|Investment success or universal stability transfer|
| Historical predictive performance |Known-outcome RankIC/NDCG/MSE and selection diagnostics|Untouched confirmation or calibrated confidence|
| Investment risk |Historical drawdown, beta, concentration, turnover, exposure|Future loss probabilities or a reliable crash gate|

Earlier negative RQ3 findings are preserved. The new continuous refit-stability diagnostic changes by learner and cohort: original LambdaMART's association with next-shortlist stability is about.40 (stationary6 interval approximately−.001to.694), expanded LambdaMART approximately−.006 (−.446to.358). Expanded Ridge shows about.50 (.265to.701), whereas original Ridge is about.12 (−.295to.408).

That is an exploratory, cohort-dependent association, not a new reliability classifier. The expanded case has the source-key scope issue above; observations overlap in time and model checkpoints; multiple diagnostics have been inspected. No threshold, probability, holdings filter or exposure action was selected from it. Stable recommendations can still be wrong investments.

## 7. Return validation and prospective readiness

The existing independent publisher audit is useful but scoped:35held securities/1,723required quotes corroborate a specific eight-period later-window portfolio. The existing four external-close ledgers and32holding/cost endpoint calculations remain verified. This continuation verified95valuation-artifact and42action-artifact hashes;it did not download new histories or rerun all earlier parsing.

That audit also shows some stored prices use continuous split-adjusted units and that dividend evidence exists. It does not certify complete adjustment factors, all historical companies, all delistings or total returns. “External prices matched” must not be upgraded into “all return accounting is economically complete.”

All seven local LSEG exports still match the imported workbook hashes. Latest stock prices endOctober6; supported membership endsOctober1. New SEC access does not supply missing current stock prices/actions/membership. The existing prospective protocol starts no earlier thanNovember30decision/December1execution and has no actual prediction packet or outcomes.

A small preflight/registration guard was added: hashes must bind the model/config/source/verification files; prices and membership/actions must cover the cutoff; labels must be mature; predictions cannot contain realized targets; decisions must follow market close and be recorded before next-session-close execution. The public registration function supplies its real UTC clock and refuses caller backdates. Files are written with exclusive creation, not overwritten. **The guard checks workflow evidence, not provider authenticity or economic truth.** Its passing fixtures are tests, not actual prospective decisions.

Current readiness remains `NOT_STARTED_INPUT_DATA_MISSING`:zero new model decisions,trades orprospective outcomes. Historical inference and timestamped protocol preparation are not prospective validation.

## 8. What was executed and what should happen next

No new fits or financial strategy variants. Executed70cohort score groups,140refit observations,sixsecurity/period wealth reconciliations,all-entry cohort/coverage and annual-age/refresh diagnostics,source-key conflict audit,old-price-audit hash checks,local-export inventory and prospective-readiness validation. Starting243tests passed;the final suite has256passing tests.2,695originalinput files remain hash-verified;newwealth-attribution discrepancies are below9e−15. Additional actual dependency hashes are recorded separately.

Calendar adjacency was tightened so a missing month is not counted as unchanged annual information;the prior table is preserved. A reviewer initially needed an explicit date parse and was rerun. No price,target,fit,portfolio oroldresult changed to pass checks.

**Priority1:** define and reconcile the intended name-qualified security cohort before interpreting another enlarged financial model. **Priority2:** predeclare entry-cohort coverage and dated issuer intervals,retaining failures andtheNasdaqgate. **Priority3:** obtain reconciled fresh inputs andrecord actual future decisions under the frozen protocol. **Priority4:** pursue WBA distributions only when a concrete issuer/rights-agent document is available.

The scientifically useful hypotheses are population/query sensitivity, concentrated opportunity sets, weak incremental monthly information and distinct stability-versus-return targets. Unsupported claims include “bad tuning alone,”“fundamentals are useless,”“agreement predicts investment success,”“the best CAGR is the final model,”and“historical replay is prospective validation.” None is adopted.
