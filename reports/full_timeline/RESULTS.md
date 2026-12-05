# Full defensible timeline: the recent LambdaMART gain in context

**Executed every eligible out-of-sample month for the unchanged ten-grade/stopping procedure and all three existing comparison cells.** The matched test is2023-11-01–2026-10-01,35 monthly holding periods, with one initial capital allocation and no year/window resets. The ten-grade/stopping model returns40.39%CAGR, versus momentum54.70% andNDXprice28.51%. Its eight-period lead does not become a full-window lead. No hyperparameter,feature,cost,portfolio size or validation rule changed.

Run `artifacts/full_timeline/20261102T071827859828Z`. Registered plan `PLAN.md`. Both the earlier metadata-incomplete run and corrected rerun are preserved. This remains exploratory historical evidence,not an untouched holdout or certified total return.

## What “entire timeline” can honestly mean

| Data / stage | Available coverage | Role |
|---|---|---|
|Original prices|2015-01-02–2026-10-06|Observed source data;pre-membership feature history is permitted|
|Verified Nasdaq membership support|2016-12-31–2026-10-01|Do not extrapolate membership backwards|
|Existing complete-decision feature panel|2017-01-31–2026-08-31,116 cohorts|Point-in-time candidates and later outcomes,including18 missing target rows|
|Warmup-only decisions|First81 cohorts through2023-09-29|Insufficient earlier nested fitting/stopping/validation history for this exact procedure|
|Earliest feasible model decision|2023-10-31|67 outer training groups;60 purged inner fit groups,6 stopping groups,12 separate validation groups|
|Continuous model backtest|2023-11-01–2026-10-01|35 completed monthly holdings|
|Sep30 decision|ExecutesOct1;next full holding outcome absent|Remains pending,not a completed October return|

Every candidate start month was checked using existing chronological requirements before fitting. There is no selection of a favorable start from profits. Starting this model in2015 or2017 would require reducing its warmup, importing earlier verified data, or using later information; none was done. The request does not authorize presenting in-sample training returns as historical predictions.

The full feature timeline is used as it becomes available for learning,not discarded. There is simply no defensible prediction from this frozen learning procedure before its required history exists. A fixed100-tree cell can have a shorter history requirement alone; the four-cell economic comparison intentionally uses the common first date required by the ten-grade/stopping model.

## Matched results,10bps

| Strategy | Cumulative return | CAGR | Max drawdown | Annualized daily volatility |
|---|---:|---:|---:|---:|
|Five grades,fixed100|147.62%|36.48%|−39.91%|37.40%|
|Ten grades,fixed100|149.42%|36.81%|−37.40%|41.58%|
|Five grades,nested stopping|128.85%|32.84%|−31.77%|33.67%|
|**Ten grades,nested stopping**|**168.89%**|**40.39%**|**−40.78%**|**40.97%**|
|**Simple momentum**|**256.90%**|**54.70%**|**−39.17%**|**43.45%**|
|NDX price benchmark|107.78%|28.51%|−22.93%|20.55%|

The new combination has the highest return among these four model configurations on this window, but momentum remains ahead by88.01 cumulative percentage points. The model also has the largest maximum drawdown of the six matched comparators. The five-grade/stopping comparator has lower risk and lower return. No configuration was selected for deployment from these results.

![Continuous matched portfolio wealth](figures/focused_wealth.png)

The dotted date marks2026-02-02,the start of the previously reported eight-period window. All earlier capital remains invested across that date. The original earlier24-period6.89%CAGR and separate later89.54%cumulative results remain correct for their specified windows and are preserved; they are not replaced by this longer-window40.39%CAGR.

## Why the full result is so high, and where the gains occur

| Calendar segment | Ten-grade/stopping | Momentum | NDX price |
|---|---:|---:|---:|
|2023 Nov–Dec **partial**|19.58%|21.41%|14.62%|
|2024|2.69%|28.73%|24.88%|
|2025|18.52%|19.58%|20.17%|
|2026 throughOct1 **partial**|84.76%|90.95%|20.80%|

These are compounded calendar-segment returns from continuous daily wealth,not annualized partial years. The model lagged the benchmark in both complete calendar years. The added initial partial2023 period and the strong2026 rise materially lift its full-window CAGR. This is not evidence that it earns40% consistently each year.

The final eight holding periods contribute1.2693 units of the total1.6889-unit net profit from initial wealth1: **75.16%** of net profit. The preceding27 periods produce41.96%cumulative return. These amounts are computed using period-attributed ledger P&L; ordinary return percentages are not added together as wealth. Full2026 calendar P&L is1.2336 units;calendar and holding-window boundaries differ.

Within the continuous portfolio,the eight periods return**89.4157%** rather than the separately initialized89.5367%. AtFeb2,the ongoing portfolio starts with1.419577 units before trading. Its actual transition cost is0.163683% of capital,versus0.099900% for a fresh all-cash start. The small difference follows actual traded notional;no price,ranking,model or transaction-cost assumption changed. This check matters because stitching independently reset wealth curves would hide that boundary cost.

Across the complete matched window,the largest positive security contributors are MU,MRVL,SNDK,AMD,INTC. Top1/5/10 explain**17.19%/66.49%/104.05% of net profit**;their shares of positive security profits are11.18%/43.24%/67.66%. Values over100% of net profit reflect losing positions/costs offsetting gains. The later semiconductor-heavy rise is a major part of the result,not uniformly distributed model success.

![All four configurations and rolling results](figures/full_timeline.png)

Rolling252-session results also vary sharply: the model passes through negative/weak rolling returns before the2026 surge. Rolling returns are not independent trials. Complete annual,monthly,rolling andconcentration tables are saved beside this report;all cost cases and security ledgers remain in the run.

## What was fitted and what was reused

The frozen procedure retains actual XGBRanker rank:ndcg/exponential gain,the original eight raw features,depth3,learning rate0.05,seed42,regularization,monthly equalTop10,next-session-close execution,quarterly refits,reviewed exits and0/5/10/25bps. Ten training grades still use common FIVE grades for comparable evaluation diagnostics.

No previously completed2024–26 model was retrained for the extension: **44 saved outer models and all their prediction rows are reused unchanged**. Initial2023 training is the only new fitting:four validation refits,four outerOct31 models andtwo inner selectors,ten new model files. The fixed cells use100 trees;earlier six-month stopping chooses33 trees forfive grades and36 forten grades. Those models scoreOct/Nov/Dec2023. The original2024/25/26 choices remain45/1/5 and8/3/26 respectively. A later selected count or fitted model is never applied backwards to2023.

The separate12-month validation remains outside stopping selection. Earlier training max-label ends precede fit/stopping boundaries;native selector curves and actual deployed tree counts verify. Monthly candidates remain grouped;missing outcomes are excluded only from learning/observed-outcome diagnostics,not from eligibility or holdings based on later coverage.

## Longer history context and the unresolved baseline

NDX price benchmark alone completes the full supported schedule,**2017-02-01–2026-10-01**,at10bps: **491.36%cumulative,20.20%CAGR,max drawdown−35.56%**. This longer benchmark is context and must not be compared with the shorter model CAGR as matched evidence.

The full2017-onward momentum run was actually attempted at all four costs. It stops on**2018-12-21**,when the held price for**ESRX.OQ^L18 (Express Scripts)** disappears. At10bps its last verified wealth is1.2071857 onDec20;0.1227835 units remain exposed tothat security. This is a reconciled **prefix**,not a full-history return.

Existing supplied membership removes ESRX onDec21;last valid close is92.33 onDec20. The canonical evidence already records a possible48.75cash+.2434Cigna acquisition but keeps it disabled because effective phase,dated successor continuity and share-unit basis were not fully reconciled. Reinspection found no new defensible terms in the supplied dataset. The held position cannot simply be dropped at index leave,valued atzero,last-close liquidated,or skipped torestart in2019. Those would change economic assumptions. The case remains precisely documented in `reports/pit/security_exit_resolution.csv`,the disabled terms record,andthis run's failures/prefix ledgers.

This does **not** block the matched35-period momentum comparison or any of the four matched model portfolios. It blocks only the attempted longer baseline. Completing a decade-long learned-model test additionally needs earlier verified feature/membership/training history,not merely a fix forESRX.

## Validation, repairs and limitations

**153 tests pass**,including regression checks that the start derives from history rather than returns,outer60+12history alone cannot bypass the nested requirement,and a bad month after the start cannot be silently skipped.

Independent review:185 artifacts/1,797 frozen upstream files verified;48 outer native models replayed (44reused,4new);ten new model files have identical hashes across reruns;560 actual model trade-selection/membership/equal-weight checks;840 holding-period/cost return reconstructions;**28 complete ledgers plus4 blocked/reconciled prefixes**;maximum independent wealth error2.94e-14. Native score preview rounding error is at most4.35e-8. Original overlapping prediction values reproduce exactly.

The first execution completed economically but omitted benchmark start/end fields in its summary rows. Corrected that metadata and reran;all new model hashes and economic results remained identical. The first run/source snapshot/log is preserved. This was not a price,portfolio or model correction. No unresolved price was filled.

The external-price audit corroborated the recent selected histories;it did not independently certify all earlier data. Split-adjusted price units anddividend omissions remain documented;these are not total-returnclaims. Identity/action coverage,missing labels,repeated historical experimentation,concentration andlack of prospective evaluation still constrain inference. The three added2023 months are historical,not a new untouched confirmation set.

**Finding:** the strong recent result is real as a corroborated price-close backtest calculation,but it is concentrated in a particularly strong recent segment. Over the full defensible learning timeline,the modelbeats the matched price benchmark while losing to momentum,and its drawdown is larger. There is no evidence here of stable superiority over momentum.

Next justified action: keep these configurations frozen and evaluate on new reconciled completed outcomes. For a materially longer honest model history,obtain earlier point-in-time membership/features sufficient for the existing warmup. Resolve ESRX's successor/event/unit evidence if a full2017 momentum baseline is required;do not weaken accounting or shorten warmup merely to produce a full-looking curve.

## Reproduce

From the repository root:

```sh
.venv/bin/python -m lab.full_timeline
.venv/bin/python -m lab.full_timeline_review
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runner creates a new timestamped artifact set,reuses frozen2024–26 predictions/models and fits only the registered initial2023 extension. The review is pinned to the completed checkpoint above;its saved run paths are explicit incode. Original models/results andUIdefault are unchanged. Reproducibility hashes/versions: `REPRODUCIBILITY.json`.
