# SP500-TRANSFER-1 — frozen ten-grade/stopping specification on the S&P universe

Registered2026-11-02 before fitting or viewing S&P test results. User requests the S&P 500 cumulative-return test discussed immediately before this task. Primary candidate is the existing ten-grade/exponential-gain/nested-stopping LambdaMART procedure (L0),not another six-candidate search. Controls are simple12-to1momentum andtheSPXprice index. No model selection orparameter tuning from S&P outer results.

## Frozen methodology and interpretation

Retrain the frozen algorithm on strictly earlier S&P point-in-time cohorts;do not transfer fitted Nasdaq weights oritsselected annual tree counts. This tests the same learning PROCEDURE in the broader universe,not zero-shot prediction or an independent market holdout. Nasdaq/S&P overlap andboth histories have been inspected;results are exploratory. All prior datasets,models,results anddisabled exit terms remain unchanged.

Same8raw features,stock-minus-SPX holding target,actualXGBRanker rank:ndcg/exponential gain,ten monthly relevance grades,tie handling,depth3,rate0.05,seed42,regularization,hist/two threads. Same existing60+purged-training/12-month earlier-validation rule. Inside earlier training,last6matured monthly groups stop training,with at least60purged inner-fit groups,300cap/25patience,nativeNDCG10. Select best_iteration+1 annually from this inner block;refit full earlier training for independent validation;outer refits quarterly onall then-matured labels with annual count fixed. Original five-grade evaluation metrics remain comparable.

Predeclared matched decisionsOct31,2023–Aug31,2026;holdingsNov1,2023–Oct1,2026,35periods,one initial wealth allocation. Next-session-close execution,fully invested,long-only,equalTop10,no leverage,0/5/10/25bps actual traded-notional costs,reviewed enabled exits. No artificial early liquidation on membership leave,no carrying prices or invented proceeds. Keep missing target outcomes distinct from current eligibility. Sep30decision's full next outcome remains pending. Older2023bank failures remain separately blocked;using this same Nasdaq comparison window is fixed before S&P fitting,not chosen to escape a failed S&P result.

## Data processing and execution

Rebuild the S&P monthly schedule/features with existing `decisions`/`model_table` and original unfilled LSEG panel through existing supported membership endpoint. Prove all previously saved S&P feature/label rows throughDec2025 are unchanged. Save newly extended2026rows separately,including unknown labels andexact member/feature/price status. Pre-membership historical prices remain valid feature history;membership ischecked ondecision dates. The helper momentum_margin may be present for shared maturity checks,but isnot a model input orbase margin inthis ranker.

Execute original stopped ten-grade fitting procedure,all35cohorts,all4costs. Run both controls onexactly the same dates/costs. Missing held/transaction prices must halt primary wealth;save actualcapital through first failure,reconciledprefixes,securities andsource evidence. Do not skip an affected period,restartafterit,dropastock based on future availability,orchangeanexit assumption tomakea complete result.

Compare cumulative/CAGR/drawdown/volatility/turnover/costs,partial/full calendar years,continuous monthly attribution andtop1/5/10concentration. Separate S&P-universe portfolios from the S&P benchmark andNasdaq portfolio results. No total-return claim. Inspect strongorweak results before interpretation. Verify native models/SHAP,relevance groups,selection cutoffs,membership/Top10weights,source hashes,share/cash/event accounting andmonthlyreturn products. Full automated suite,regression tests for critical extension invariants,failedattempt evidence,status/register/reproduction andcommit.

All outputs under `artifacts/sp500_transfer/<UTC>/`;human reports under `reports/sp500_transfer`. If primary portfolio cannot complete from available defensible evidence,record the exactblocker andno full cumulative result. No sensitivity orchanged-rule portfolio isintroduced without separate labelling/registration.
