# S&P 500 constituent test: frozen LambdaMART procedure

**The requested S&P-universe test completes.** Retraining the frozen ten-grade/nested-stopping LambdaMART on earlier historical S&P 500 cohorts produces **+94.88% cumulative return** over **November 1,2023–October 1,2026**,after10bps transaction costs. The S&P 500 price-index comparator returns **+80.72%** andsame-universe simple momentum **+273.80%**. The model beats the price benchmark onreturn in this window,with substantially larger risk,andtrails momentum.

Run: `artifacts/sp500_transfer/20261102T091258362359Z`. Registered plan: `PLAN.md`. This is the S&P 500 stock-selection result,not the previous+168.89% Nasdaq-stock result. Both use the same35 completed holding periods. This is an exploratory price-close/reviewed-event backtest,not certified total return or proof of future outperformance.

## Matched results,10bps

| Strategy | Cumulative return | Terminal wealth from1 | CAGR | Max drawdown | Annualized daily volatility | Beta versusSPX |
|---|---:|---:|---:|---:|---:|---:|
|**LambdaMART selecting historical S&P stocks**|**94.88%**|**1.9488**|**25.71%**|**−33.50%**|36.97%|1.67|
|Momentum selecting historical S&P stocks|273.80%|3.7380|57.18%|−36.75%|42.35%|1.90|
|S&P 500 price-index benchmark|80.72%|1.8072|22.50%|−18.90%|15.02%|1.00|

The model's cumulative advantage is14.15percentage points,with maximum drawdown14.60points worse than the benchmark. A higher raw return with beta1.67 does not establish positive risk-adjusted alpha. The benchmark is the suppliedSPXprice series with the same assumed traded-notional costs,not SPY total return or an actual executable index instrument.

![S&P stock portfolios andprice benchmark](figures/sp500_wealth.png)

## What was preserved andwhat was retrained

The only main research change is the universe andits earlier training observations. This retrains the **same frozen learning specification**,not the exact fitted Nasdaq trees. It is not zero-shot transfer. Annual tree counts legitimately depend on earlier S&P data;no S&P outer return isused to choose them.

Preserved: actualXGBRanker `rank:ndcg`,exponential gain,ten tie-preserving monthly training grades,the original8raw features,depth3,learning rate0.05,seed42,original regularization,topk10,hist/two threads. Same strict label maturity,expanding historical training,60+purged earlier training/12-month validation,additional six-month stopping block with at least60inner fitting groups,300-tree cap/25patience. Same quarterly refits,monthly equalTop10,100% exposure,long-only,no leverage,next-session-close execution,0/5/10/25bps actual traded-notional costs andreviewed enabled exits. No additional feature,target tuning,news,price filling ornew security-exit assumption.

| Decision year | Earlier-data-selected trees |
|---|---:|
|2023 initialOctober block|5|
|2024|35|
|2025|21|
|2026|13|

Four selector models,four independent earlier-validation refits and12outer quarterly fits are saved:20native model files. The annual counts are selected before the separate12-month validation isscored. Validation iscompleted andrecorded before outer inference. All16validation/outer fits andfourselectors are independently checked.

## Dataset andpanel extension

The existing unfilled LSEG price snapshot andS&P membership intervals were reused. Rebuilding with the original feature/label functions reproduces **all59,529 saved rows throughDecember2025**. The separate extended panel adds **3,988rows**,giving63,517security-month rows across128cohorts,January2016–August2026. It retains108unknown targets. These are excluded from fitting/observed-outcome metrics,not converted tozero orremoved fromcurrent eligibility based onfuture availability.

The outer test scores **17,390candidate rows across35decisions**,including16unknown later targets,representing547distinct candidateRICs over the whole test window. Candidate count varies with historical membership andfeature availability. Existing pre-index-entry prices areused only as legitimate trailing feature history;membership ischecked atdecision dates. A helper momentum-margin column supports shared maturity checks but isnot a model feature orbase margin. Native models contain exactly the original eight feature names.

No historical data,model,price,disabled exit record orprevious result was overwritten. The source convention remains PriceClose,with only event-specific evidence about adjustment units. Complete dividend/split/currency/dated identity metadata remain uncertified. No dividend adjustment was invented. The prior external audit corroborated some recent selected Nasdaq histories;it isnot certification of every new S&P selection.

The same dates were registered before S&P fitting to match the Nasdaq comparison. OlderSignature Bank/First Republic failures are outside this particular window andremain unresolved in their original historical ledgers;this test doesnot repair orerase them. No new held/execution-price failure occurs in the requested window,andnone ofthese selected paths requires an economic exit event. Current completion must not be described as a completed full-history S&P backtest.

## Yearly behaviour andconcentration

| Calendar segment | LambdaMART | Momentum | SPXprice |
|---|---:|---:|---:|
|2023 Nov–Dec,**partial**|38.79%|20.43%|12.44%|
|2024|−16.70%|24.53%|23.31%|
|2025|18.98%|26.33%|16.39%|
|2026 throughOct1,**partial**|41.67%|97.29%|11.99%|

Partial years are cumulative segment returns,not annualized figures. The model loses substantially while the market rises in2024. Its full-period benchmark advantage should not be mistaken for consistent yearly superiority.

The first two holding periods were examined from raw endpoints. The initial portfolio includesBAX,BIO,ENPH,FMC,ILMN,PODD,RVTY,SEDG,TECH,VFC. InNov1–Dec1,ENPH/PODD/VFC rise approximately38.82%/39.55%/38.09% onthe supplied closes;all ten returns,andthe next period's holdings,are recoverable from the saved predictions/trades/source panel. Reversal/rebound exposure is a description of the observed selections,not a proven causal explanation or a post-hoc rule.

Top1/5/10positive contributors explain **17.50%/62.95%/96.75% of model net profit**. Top5names areSMCI,AMD,MU,MCHP,KLAC. Their shares ofpositive security profit are9.27%/33.35%/51.26%,respectively;the net denominator includes offsetting losses/costs. The result remains concentrated. Momentum's top5MU,SNDK,STX,WDC,PLTR explain61.96%ofits net gain. These attribution shares do not equal returns of a hypothetical strategy that removes orretains those names.

Observed common-five-grade mean outerRankIC is0.03263,exponentialNDCG10 .41407,andlater-best10capture1.09names/month. These are not classification accuracy percentages. Around49stocks share the highest ten-grade training label while only10are bought;this limitation ismeasured andretained. No grade count orportfolio size waschanged after seeing the S&P result. Different universe sizes make rawdiagnostics imperfectly comparable across markets.

## Costs

| Costs | Model cumulative | Momentum cumulative | SPXprice cumulative |
|---|---:|---:|---:|
|0bps,diagnostic|103.34%|282.50%|80.90%|
|5bps|99.06%|278.12%|80.81%|
|10bps,primary|94.88%|273.80%|80.72%|
|25bps|82.84%|261.12%|80.45%|

The model's return advantage over the benchmark narrows toabout2.39cumulative percentage points at25bps. Costs are charged toactual stock trades fromdrifted holdings,including the initial purchase. All years/windows retain capital continuously;there isno reset around2026 orafter losses. Final wealth is marked atOct1withoutforced liquidation.

## Independent validation andrepairs

The pre-change suite passes159tests. The final suite,including panel/metadata regressions,isrecorded in `tests.log`. Review verifies:

* all59,529overlapping panel rows;
* all63,409observed labels recomputed fromoriginal stock/SPX execution-to-label endpoints;
*144scalar feature checks using the separate single-stock feature implementation;
*16native model score replays and16exact training fingerprints,strict fitting/maturity boundaries,SHAP additivity andinference independence fromfuture target fields;
*4nested selectors,minimum60inner groups,six stopping groups,best-iteration/curve agreement andactual deployed tree counts;
*280actual model/momentumtrade selections,equalweights andmembership checks;
*420holding-period/cost return products AND420independent raw-endpoint net-return calculations;
*all12complete ledgers independently reconciled,maxwealth error7.33e-15,no blocked prefixes;
*all90run artifacts and2,288frozen RESEARCH files unchanged.

Two review-only issues were corrected andthe affected review rerun;failed traces remain. First,pandas'default CSV reader changed some rebuiltfloat64 feature values in their last bits,causing strict training fingerprints tofail. Round-trip parsing restores the exact original values andall16fingerprints. No fitting,price,score orreturn waschanged.

Second,the inherited frozen list included a macOS `.DS_Store` file whose Finder folder-view bytes changed during work. The audit now excludes only that exact filename fromRESEARCH hashes;it still checks every other file strictly,including hidden research files. Expected/current desktop hashes are retained in `excluded_desktop_metadata.json`. No data/model file waschanged toforcea hash match,andoriginal manifests werenot rewritten. New runner registrations apply the same narrow exclusion. Some older frozen runners still record desktop metadata andcan falsely fail ifFinder changes it;their original evidence remains preserved. This is a provenance-handling issue,not a financial-data discrepancy.

The actual research fitting/backtest run completed onitsfirst execution. Review fixes do not require retuning orrerunning numerical learning. The run's original source snapshot andfinal code hashes distinguish the executed version fromlater audit/provenance repairs.

## Interpretation andnext action

**Finding:** the frozen procedure has a positive price-benchmark comparison inthis S&P window,+94.88%versus+80.72%,butsubstantially trails same-universe momentum andtakes greater risk thanSPX. It also performs materially differently from the Nasdaq-stock result (+168.89%overthesame dates). The broader universe isnot an automatic route tobetter model performance. It overlaps Nasdaq stocks andthe same market history,soit isnot independent confirmation.

**Decision: KEEP — useful experimental comparator.** No new best model orapplication default isselected. Older bank exits,adjustment conventions,missing outcomes,dated identities,overlapping market exposure andalready-inspected history remain limitations. The Sep30decision is saved as pending;the supplied snapshot doesnot contain itscomplete nextholding period. No prospective/live performance claim ismade.

Next justified evaluation is a frozen comparison onnew reconciled completed outcomes. The S&P result doesnot authorize retuning torecapture the higher Nasdaq return. Extending the older S&P primary history stillrequires resolving the existing bank exit evidence separately.

## Files andreproduction

Processed panel,allcandidate predictions/SHAP,validation,stopping curves,models,weights/trades,ledgers,concentration,config/source snapshots andhashes: `artifacts/sp500_transfer/20261102T091258362359Z`.

Report tables include `comparison.csv`,`annual_returns.csv`,`monthly_returns.csv`,`concentration.csv`,`native_replay.csv`,`scalar_feature_checks.csv`,`independent_endpoint_checks.csv`,`first_real_case.csv`,`verification.json` andthefigure above. Global status/register andreproduction records areupdated separately;all previous artifacts remain.

```sh
.venv/bin/python -m lab.sp500_transfer
.venv/bin/python -m lab.sp500_transfer_review artifacts/sp500_transfer/20261102T091258362359Z
.venv/bin/python -m unittest discover -s tests
.venv/bin/streamlit run app.py
```

The runner creates aNEWtimestamped run using the same registered procedure;pass itsprintedpath tothe reviewer fornew executions. The review reads saved data/models anddoesnot fit a newmodel orfetch a substitute price source. The existing Streamlit default remains unchanged. See `REPRODUCIBILITY.json` forfinal source/report/test hashes andenvironment versions.

Validation checkpoint: **164 tests passed** in the complete suite; see `tests.log`.
