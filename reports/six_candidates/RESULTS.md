# Six controlled candidates: executed comparison

**All six registered configurations were implemented, trained where required, backtested on the supplied real point-in-time Nasdaq data and independently reconciled. None beats momentum over the full matched period.** No candidate improves on the frozen ten-grade/stopping LambdaMART's full-period return; C6 equals it because every downside gate remains inactive.

Run: `artifacts/six_candidates/20261102T082222695054Z`. Plan: `PLAN.md`. Period: **2023-11-01–2026-10-01,35 complete monthly holding periods**. PriceClose plus reviewed exits,not certified total return. All earlier models/data/results and application defaults remain frozen. This is exploratory research on already-inspected history,not a new untouched holdout.

## Matched results at 10 bps

| Candidate/control | Cumulative return | CAGR | Max drawdown | Annualized volatility |
|---|---:|---:|---:|---:|
|C1 robust boosted return regression|0.91%|0.31%|−48.98%|31.72%|
|C2 Extra Trees return regression|99.86%|26.81%|−46.84%|42.83%|
|C3 regularized LambdaMART|161.85%|39.11%|−36.11%|41.30%|
|C4 recency-weighted LambdaMART|96.90%|26.16%|−33.33%|38.27%|
|C5 conditional complementary blend|167.49%|40.14%|−40.78%|41.07%|
|C6 conditional downside blend|168.89%|40.39%|−40.78%|40.97%|
|Frozen ten-grade/stopping LambdaMART|168.89%|40.39%|−40.78%|40.97%|
|Simple momentum|256.90%|54.70%|−39.17%|43.45%|
|NDX price benchmark|107.78%|28.51%|−22.93%|20.55%|

C3 is the nearest standalone challenger: CAGR is 1.27 percentage points belowL 0 while its observed maximum drawdown is 4.67 points smaller. Its volatility and beta are slightly higher thanL 0 (41.30%/1.71 versus 40.97%/1.65),so this is not a uniform reduction in risk. C4 has lower observed volatility/drawdown with a substantial return sacrifice. No method is promoted based on these inspected results.

![Return and drawdown for all six candidates and frozen controls](figures/risk_return.png)

## Exact candidates and preserved components

All use the same eight raw economic inputs,point-in-time candidates,existing continuous stock-minus-SPX next-execution-close target,monthly equalTop 10,quarterly refits,next-session-close execution,reviewed events and 0/5/10/25 bps costs. The original prices and missing-label policy are unchanged. All current eligible stocks are scored;there is no future-coverage screen. Each annual fit has strictly matured labels and the same earlier 12-month validation block;ranker stopping uses a further six-month block inside earlier training with at least 60 purged fitting groups. Nothing is selected from outer returns.

* C1: XGBRegressor,Pseudo-Huber loss,slope 0.10,base score 0,100 trees,depth 3,rate 0.05,seed 42;continuous relative-return target;equal total learning weight per month. Fixed 100 trees,no extra sweep.
* C2: ExtraTreesRegressor,300 trees,depth 5,minleaf 50,all 8 features at each split,bootstrapFalse,seed 42,equal-month row weights. Ordered per-tree averaging gives reproducible predictions and matches sklearn's parallel mean numerically.
* C3: L0's ten-grade/exponential LambdaMART with `reg_lambda`1→5 applied to both stopping selector and deployed refit;everything else remains the registered procedure.
* C4: L0 with fixed 24-calendar-month half-life in monthly QUERY training weights,normalized mean 1. The stopping block remains unweighted. There is no search over half-lives or shorter history.
* C5: fixed 50/50 contemporaneous percentile blend ofL 0 and an earlier-validation-selected C1/C2 partner. Annual complementarity/ranking conditions decide blend versus exactL 0 fallback.
* C6: trained StandardScaler→L2 logistic downside head on the same 8 features,matured stock price returns below−10%,equal-month weights;fixed 75/25 percentile blend ofL 0 and safety scores,conditional on earlier AUC and ranking-quality gates. Missing stock outcomes never become negative-class labels. It remains fully invested;this is not exposure adaptation or calibrated recommendation reliability.

For C1/C2 this is a learner comparison,not an objective-only causal ablation against a stopped ranker. The SPX-relative numerical target is inherited from the project;the economic evaluation benchmark isNDX. Benchmark subtraction leaves within-month target order unchanged,but can matter for pooled continuous regression. No target was changed after observing these results.

## What happened in each test

**C1: weak stock ordering,not a missing-price or serialization failure.** All 16 validation/quarterly models reload and reproduce. Outer mean RankIC−0.0440,common exponentialNDCG 10 .3125,and observed later-best 10 capture 0.94 names/month. Predictions vary across stocks and are not hard-coded constants;annual cross-sectional ranges extend from approximately−0.0635 to+0.1404. The 2024 calendar return is−23.63%,2025+0.51%,2026 partial+8.46%. ARM,DXCM,TEAM andMRNA are leading losses. At zero costs CAGR is only 2.04%;at 25 bps it is−2.22%. High turnover adds drag (49.73 times capital in cumulative gross-traded/pre-equity ratios at 10 bps),but costs alone do not explain the poor ranking. Robust regression in this one specification is rejected as a replacement;this does not establish that every regression method fails or identify a single causal hyperparameter.

**C2: different predictions without superior returns.** Actual saved forests have 300 trees,depth≤5 andminleaf 50;native sklearn andordered-tree predictions agree. Outer mean RankIC−0.0021,NDCG 10 .3729,capture 1.80 names/month. Calendar 2024 loses 27.66%;2025 gains 32.56%;2026 partial gains 62.71%. Full return is below bothL 0 andNDXprice,and drawdown is materially worse. Its earlier validation is stronger thanC 1 in all four annual comparisons,but earlier ranking quality does not guarantee later economic performance.

**C3: a drawdown tradeoff.** Earlier-data stopping chooses 11/182/1/4 trees for 2023/24/25/26. The 182-tree model is retained because its earlier stopping curve chose it,not because an outer-year result looked good. Calendar 2024 loses 17.07%,2025 gains 34.36%,2026 partial gains 88.02%;full performance is uneven despite nearL 0 CAGR. Mean outerRankIC .0304,NDCG 10 .4157,capture 1.91. Stronger regularization does not produce a clear return improvement. Retain as a comparator with a smaller observed drawdown;no claim of uniformly better generalization.

**C4: recency emphasis does not improve this return objective.** Selected trees 60/16/11/3;query weights are per-month,not per-stock,and have mean 1. Calendar 2024−16.96%,2025+37.14%,2026 partial+41.14%. Mean outerRankIC .0089,NDCG 10 .3835,capture 1.66. It trades some return for lower observed volatility/drawdown;the evidence does not support adopting this weighting as the default. No alternative half-life was tried.

## Hybrids: active learning versus fallback

| Decision year | C5 selected partner | C5 blend active? | C6 downside blend active? |
|---|---|---|---|
|2023 initialOct block|C2 Extra Trees|Yes:3 decisions|No|
|2024|C2 Extra Trees|No|No|
|2025|C2 Extra Trees|No|No|
|2026|C2 Extra Trees|No|No|

C5 uses a blend for 3/35 decisions;the other 32 use exactL 0 scores. In 2024/26 the blend fails earlierNDCG improvement;in 2025 additional IC conditions fail. Its full CAGR 40.14% is slightly below 40.39%L0. Gates refer to decision years: theDec 2023 decision holds intoJan 2024,so its effect can appear in calendar 2024 even when the 2024-decision gate is off. Do not attribute an all-fallback year to learned blending or silently retune blend weights.

C6's downside head has mean earlier monthlyAUCs .7421/.7232/.7342/.6085,with 12/10/12/12 two-class validation groups. Those numbers show some earlier loss discrimination,but the candidate rank blend fails the registered common ranking/IC conditions. In 2023 NDCG improves butIC declines;inlater yearsNDCG andIC conditions fail. **All 35 effective decisions areL 0 fallback.** Every cost curve matches the frozen control numerically. Its 40.39%CAGR is not an improvement contributed by the downside learner. No standalone ungated outer portfolio was added to inflate the configuration budget.

These gates are tests of validation-selected policies,not proof that inactive counterfactual portfolios would lose. No gate was loosened after outer results. Native validation replays reproduce all 8 annual decisions,including failed conditions.

## Consistency,concentration and costs

The machine-readable annual/continuous-segment tables retain all six results.2023 Nov–Dec and 2026 throughOct 1 are partial calendar years,not annualized returns. The original 24 andlater 8 segments are extracted from continuous period-attributed P&L,without capital resets;they differ slightly from separately initialized studies at boundary costs.

At 10 bps,C3's original 24-segment cumulative return 20.59% is below its recent 8-segment 71.19%;C4's corresponding returns 27.16%/34.94%;C1−18.87%/+2.40%;C2+5.31%/+51.58%. Neither a favorable year nor a single later segment is hidden or used to select a replacement model.

Profit concentration remains substantial. Top 5 positive securities explain 78.95% ofC 3 net gain,71.77%ofC 4,93.59%ofC 2,and 64.93%ofC 5. C3's names areAMD,MU,MRVL,AMAT,SNDK. ForC 1,top 5 contributions are 29.32 times its tiny net gain because losing positions offset almost all profits;its positive-profit share 28.17% is the more interpretable concentration denominator. Full top 1/5/10 quantities and names are retained. No model result establishes broad,uniform stock-selection skill.

![All complete candidate and control wealth curves](figures/wealth.png)

All 24 candidate/cost ledgers complete,with monotonic cost sensitivity and no unresolved exits in these selections. Zero-cost curves remain diagnostic;there is no price filling or alteration of the frozen event register. Previous longer-history ESRX baseline andS&P exit blockers remain separate unresolved issues,not silently repaired by this experiment.

## Verification and repair record

Baseline 153 tests passed before changes. **159 tests pass** after the extension. New regression tests cover query-versus-row weight units/normalization,missing downside labels,actual saved-model reload/inference isolation,applied regularization,unweighted stopping evaluation,cohort identity,exact fallback andmatured-only partner selection.

Independent review verifies 305 run artifacts and 1,983 frozen upstream files;replays all 80 fitted predictors and their 80 actual training fingerprints;checks 8 inner selectors,8 native earlier-validation gate decisions,840 actualTop 10/membership/equal-weight trades,and 840 holding-period/cost return reconstructions. All 24 ledgers independently reconcile,maxwealth error 7.55 e-15. There are 88 saved model files:80 validation/outer predictors plus 8 selectors. No cost/window repeat is presented as an independent model trial.

Two additional verification refits reproduce representativeC 3/C4 real model hashes exactly. These confirm the registered `reg_lambda`5/1 andquery-weight paths using the original data/settings. Such checks matter because XGBoost's model reload does not restore all booster training hyperparameters;native objective/trees remain persisted,but one should not infer historical training lambda from a reset post-load config. Representative refit details are saved separately;they do not create another portfolio configuration.

One helper-fixture failure was repaired before the first research fit: ExtraTrees' parallel reduction could change last-bit scores byapproximately 7 e-18. Ordered-tree averaging is mathematically the same estimator and agrees with sklearn within 1 e-12;it removes scheduling-dependent reduction without rounding predictions or tuning any setting. The failed test log is retained. After the first economic run,the hybrid explanation fields were corrected: inherited control SHAP is now explicitly prefixed `control_`,andthe candidate blend stores its two actual percentile-score components plus its effective-score source. Native control SHAP is never presented as an additive explanation of a percentile blend. A full rerun preserved all 88 model hashes,all prediction values and all 24 wealth curves exactly;the original first run remains immutable. A pandas 3 report-export incompatibility was corrected using sorted group selection;its failed review trace is retained. No research fitting/backtest failure or model-performance-driven repair occurred. Native score CSV-preview differences are below 4.8 e-8;all decisions,gates andaccounting are checked independently.

## Decisions and remaining uncertainty

* C1: **REJECT** this specification as a replacement;negative ranking evidence andweak economic returns.
* C2: **KEEP — useful experimental comparator**,especially as a separately tested architectural comparison;no promotion based on earlier validation.
* C3: **RETAIN PROVISIONALLY** as a near-return/smaller-drawdown comparator;not a return winner orproof of lower overall risk.
* C4: **KEEP — useful experimental comparator**;this 24-month weighting does not justify replacingL 0 for the declared return objective.
* C5: **KEEP — useful experimental comparator**;limited active decisions,no overall improvement.
* C6: **KEEP — required gating/evidence infrastructure**;all-fallback output provides no learned-performance improvement.

No new best model or application default is selected. The six-candidate budget is complete. Repeated historical selection,only 35 outer monthly decisions,overlapping earlier annual validation blocks,price adjustment/identity limitations andconcentrated 2026 returns still limit inference. Thousands of stock rows do not provide thousands of independent market environments. The earlier external-price audit corroborated selected recent histories,not every new holding or the complete dataset. No certified total-return or future-performance claim follows from 159 passing software tests.

Next justified evaluation is a frozen comparison ofL 0,C3 andmomentum onnew reconciled completed outcomes. This batch does not justify expanding the search until a historically winning model appears. More comparisons remain exploratory unless new information or independent evidence supports them.

## Reproduce

From the repository root:

```sh
.venv/bin/python -m lab.six_candidates
.venv/bin/python -m lab.six_candidates_review artifacts/six_candidates/20261102T082222695054Z --previous-run artifacts/six_candidates/20261102T080738131004Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The first command creates a new timestamped run with the same six registered procedures;pass its printed path toreview thatnew run. The review uses saved prices and models andincludes two temporary verification refits;it does not fetch prices orcreate a new investment trial. Configurations,training fingerprints,weights,models,all candidate predictions,validation evidence,gates,SHAP/logit contributions,forest importance/dispersion,ledgers,concentration,source snapshots andhashes remain in the separate run. Logs,figures andtables are the regenerable report layer. Machine-readable study register: `EXPERIMENT_REGISTER.csv`;final source/report/test hashes: `REPRODUCIBILITY.json`.
