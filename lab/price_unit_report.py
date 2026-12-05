"""Phase6C boundary, comparison eligibility and useful independent progress."""
from pathlib import Path
import json,os,importlib.util
import pandas as pd
from .price_unit_research import OUT,RUN,CACHE,FROZEN
from .lambdamart_paths import write,sha
from .phase2_report import markdown
from .price_evidence import ranking_gate


def report():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);v=json.loads((root/'verification.json').read_text())
    counts=pd.read_csv(root/'diagnostic_candidate_counts.csv');repro=pd.read_csv(root/'score_reproducibility.csv');features=pd.read_csv(root/'feature_invariance.csv');pair=pd.read_csv(root/'legacy_pair_validation.csv')
    aggregate=repro.groupby(['family','comparison']).agg(groups=('decision','size'),minimum_top10_overlap=('top10_overlap','min'),minimum_score_order_agreement=('score_order_spearman','min'),maximum_score_difference=('max_score_difference','max')).reset_index();aggregate.to_csv(OUT/'frozen_inference_summary.csv',index=False)
    for name in ('diagnostic_candidate_counts','feature_invariance','native_prediction_replay','legacy_pair_validation'):(OUT/(name+'.csv')).write_bytes((root/(name+'.csv')).read_bytes())
    data=Path(json.loads(Path('reports/phase6/latest.json').read_text())['dataset']);reg=pd.read_csv(data/'cohort_old_to_new.csv');inventory=[]
    for key,issue in [('GOOG.OQ','Ordinary/control;full adjustment metadata missing'),('MU.OQ','Cash-dividend convention/factor completeness'),('CRWD.OQ','Known4:1 split;do not multiply continuous shares twice'),('KLAC.OQ','Known10:1 split/dividend unit basis'),('JCI.N^I16','Old/current legal share and mixed-consideration mapping'),('LILAK.OQ^A18','ClassC legal terms known;old/new pricing scales unresolved'),('LILA.OQ^A18','Missing exact historical prices'),('EA.OQ^H26','Per-legal-share cash versus stored units'),('WBA.OQ^H25','Cash/right quantities and unvalued residual right')]:
        inventory.append(dict(ric=key,issue=issue,new_lseg_unadjusted_export=False,new_lseg_adjusted_pair=False,new_complete_applied_factor_ledger=False,portfolio_unit_certificate=False,source_evidence='PreservedPhase6B+new provider field documentation',status='UNRESOLVED_OR_PARTIALLY_CORROBORATED;NO_PRICE_CORRECTION'))
    pd.DataFrame(inventory).to_csv(OUT/'unresolved_price_unit_inventory.csv',index=False)
    evidence=[]
    for name,required,status,why in [
      ('Frozen model/input reproducibility','Identity/quotes/features/hash/chronology;no future outcome metric','VALID_WITHIN_NUMERICAL_SCOPE','8matchedgroups,constant scale/publisher precision checks;not economic skill'),
      ('Legacy Yahoo MSFT/SPY pair diagnostic','Existing separate-provider Close/AdjClose/dividend fields','VALID_WITHIN_PROVIDER_CONVENTION_SCOPE','Paired observations already present;not LSEG or as-traded legal shares'),
      ('Original32 financial pilot ranking comparison','A plus unchanged15candidate/Top10 gate','BLOCKED_SOURCE_COVERAGE','Only1S&P/3Nasdaq keys overlap cached independent histories;do not lower minimum'),
      ('Restricted cached35 predictive ranking comparison','Full A:identity/membership/inputs/economically supported labels/chronology','BLOCKED_ECONOMIC_LABEL_GATE','No complete per-event convention evidence;no RankIC/NDCG/error/return computed'),
      ('Original32 ranking comparison after university export','Same frozen scores/common valid labels/A and coverage','AWAITING_SOURCE_EVIDENCE','Label-specific exclusions independent of returns;later liquidation outside interval not blanket block'),
      ('Reconciled expanded48 S&P trained-model comparison','A/corrected training cohort and fixed protocol','AWAITING_SOURCE_EVIDENCE_AND_REFIT_JUSTIFICATION','Old currentJCI scope changed;do not call old weights retrained/corrected'),
      ('Any complete WBA-dependent portfolio comparison','B supported marks/legal quantities/residual asset valuation','BLOCKED','No contingent-right value or zero-writeoff primary substitute'),
      ('Other portfolio evaluation','B per-path execution/share/cash/action/mark/cost support','CONDITIONAL_OR_BLOCKED_BY_OWN_EVENTS','Not automatically blocked by unrelated WBA;need own complete evidence'),
      ('Financial-information comparison','A plus C approved dated issuer/availability/missingness controls','CONDITIONAL_PENDING_REQUIRED_SOURCES','Unresolved tracking joins staymissing;C not required forprice-only'),
      ('New prospective decisions','D fresh reconciled data/frozen configs/pre-outcome timestamps','BLOCKED_MISSING_FRESH_INPUTS','No packet/trade/outcome fabricated')]:evidence.append(dict(study=name,requirements=required,status=status,reason=why))
    pd.DataFrame(evidence).to_csv(OUT/'ranking_portfolio_eligibility.csv',index=False)
    # Demonstrate requirement separation as a guard check,not a market certificate.
    complete={k:True for k in ('identity_verified','membership_verified','features_available','label_convention_verified','label_quotes_verified','same_claim_verified','chronology_verified')}
    assert ranking_gate(dict(complete,label_start='2020-01-02',label_end='2020-02-03',unresolved_transition='2021-01-01'))==[]
    overlap=[]
    cached={x.stem+'.OQ' for x in (CACHE/'tables').glob('*.csv')}
    for market in ('sp500','ndx'):
        q=pd.read_csv(Path('artifacts/financial_information/20261112T052330989321Z')/market/'learning/ridge_A_price/predictions.csv.gz',usecols=['ticker','decision']);overlap.append(dict(market=market,original_registered=32,independently_cached_shared_keys=len(set(q.ticker)&cached),registered_minimum_candidates=15,registered_top=10,gate='INSUFFICIENT_SHARED_INDEPENDENT_COVERAGE'))
    pd.DataFrame(overlap).to_csv(OUT/'original_cohort_independent_overlap.csv',index=False)
    entry=pd.read_csv(data/'coverage_feasibility_inventory.csv');summary=entry.groupby(['market','cohort']).agg(unregistered_keys=('historical_key','nunique'),dead_ric_keys=('dead_ric','sum'),admitted_for_new_learning=('selected_for_data_collection','sum')).reset_index();summary.to_csv(OUT/'entry_cohort_feasibility.csv',index=False)
    # Availability check reveals names/presence only,never credential values or .env contents.
    try:sdk=importlib.util.find_spec('lseg') is not None
    except (ModuleNotFoundError,ValueError):sdk=False
    credential_names=[k for k in os.environ if any(t in k.upper() for t in ('LSEG','EIKON','REFINITIV'))]
    write(OUT/'local_access_boundary.json',dict(lseg_sdk_detected=sdk,matching_environment_variable_names=credential_names,authenticated_provider_session_verified=False,provider_price_api_calls=0,meaning='No claim that user lacks university access;manual export required under available session evidence'))
    prior=json.loads(Path('reports/phase6b/PROSPECTIVE_READINESS.json').read_text());write(OUT/'PROSPECTIVE_READINESS.json',dict(assessment_utc=pd.Timestamp.now(tz='UTC').isoformat(),status='NOT_STARTED_INPUT_DATA_MISSING',latest_verified_prices=prior['stock_price_latest'],membership_support=prior['membership_supported_through'],earliest_protocol_decision=prior['existing_protocol_decision'],earliest_protocol_execution=prior['existing_protocol_execution'],new_predictions=0,new_trades=0,new_prospective_outcomes=0,source_refresh_spec='LSEG_ACQUISITION_CHECKLIST.md;lastcompletedXNYS only',historical_score_replay_is_prospective=False))
    gaps=pd.DataFrame([
      ('Ranking system implementation','Working;real frozen Ridge/LambdaMART and chronological groups','Currentdiagnostics verify numerical repeatability,not new predictive skill'),
      ('Risk/portfolio decision support','Implemented with many historical experiments','Economic marks/terminal rights and independently held-out validation incomplete'),
      ('Recommendation reliability/RQ3','Earlier negative/mixed evidence preserved','Agreement/stability are not calibrated success probabilities;new precision checks do not overturn RQ3'),
      ('Historical generalisation','PIT observed membership implemented;laterentrycohorts notSECregistered','Newfirstentry study optional after data gates;do not broaden to pass failedNasdaqgate'),
      ('Streamlit integration','Saved older PIT/operational evidence;defaults frozen','Couldlater expose alreadyvalidated gates/provenance separately fromstrategy promotion;no UI changes here'),
      ('Prospective confirmation','Protocol exists;no newdecision/outcome packets','Needs actual freshsources and realtimestamps;historical replay is not prospective')],columns=['component','current_evidence','remaining_gap']);gaps.to_csv(OUT/'IR_UI_RESEARCH_GAPS.csv',index=False)
    report=f'''# Phase6C — price units,ranking eligibility and bounded progress

Starting verified clean HEAD 6977895. No IR/default/model choice change. No model fits,new stock-price downloads,performance-metric comparison or portfolio backtest. New artifact run `{root}`. Source evidence and numerical diagnostics are distinct from economic performance certification.

## What was newly learned

The [newly retrieved LSEG corporate-actions guide](https://developers.lseg.com/en/article-catalog/article/workspace-corporate-actions-content-set-guide) distinguishes full event-factor history from its latest-split legacy field and separates capital-change versus pricing-only factors. The [quote-currency example](https://community.developers.lseg.com/discussion/104228/tr-closeprice-currency-conversion-does-not-work) documents the price-specific currency companion. These primary documents improve the acquisition specification;they do not supply new observations for our securities.

**A pricing-only adjustment need not change legal share quantity.** Consequently,a reciprocal price factor is not automatically a legal-share certificate. Phase6B's strict adapter already requires independent unit evidence;no false certificate was issued. The new paired-price validator explicitly returns no certified legal quantity,even when price reconstruction matches. It rejects missing/duplicate events,mixed vintage/currency and unconfirmed/rescinded applied-history rows. Its tested fixtures are algebra/schema cases,not invented market data.

No new LSEG adjusted/unadjusted pairs or complete applied-factor histories were found locally. Existing seven exports and their original formulas lack these requested paired fields/factor records. WBA was not researched again. Phase6B's separate ClassC legal correction remains disabled;no price or corporate-action accounting output was fabricated. LiLAC's known19.89→13.6651 boundary cannot be cured by selecting a convenient ratio. A vendor market/exdate and legal-distribution date can differ without either being wrong.

## What actually ran without retraining

We replayed the saved Phase 2 Ridge (alpha 10) and frozen L0 LambdaMART (ten grades and earlier-validation stopping) at four existing 2026 decisions in both markets. This is NOT a rerun of the smaller financial 32/48-cohort models and NOT a new economic ranking comparison. Frozen parameters/weights and eight features remain unchanged. The independent cached universe was originally selected by a prior LambdaMART holdings audit:it is ex-post/model-selected,not an unbiased opportunity sample.

{markdown(counts)}

Every admitted numerical diagnostic row has253 complete positive trailing source and cached publisher quotes,all within display-cent tolerance. Source features match saved features,model hashes verify,and training labels ended before each model cutoff≤decision. Native Ridge and LambdaMART predictions reproduce exactly across {v['native_prediction_rows']} rows in {v['native_groups']} market-month groups. The benchmark input remains the original source SPX;publishers may share feeds. No target values were read into this driver or written to diagnostic outputs.

We then recomputed inputs using the cached publisher's rounding and an independent constant scaling(stock×7,index×0.125). These are temporary diagnostic matrices,not new default data. Because these features use returns/ratios,a constant unit scaling should cancel. It did:largest feature difference {v['max_rescale_feature_error']:.3g}. There are {v['numerical_score_comparisons']} method/input group comparisons,not that many independent model discoveries.

{markdown(aggregate)}

Every Top10 within the matched restricted candidate set remained unchanged in these tested groups;this is not a claim about the original full-opportunity portfolio Top10;LambdaMART scores were identical even with publisher rounding. Thus those two numerical effects do not explain weak ranking behavior in these groups. This does NOT rule out event-dependent rebasing,wrong labels,training issues or poor predictive information. No RankIC,NDCG,forecast-error or investment-return table was generated without the economic-label gate. Ranking stability is not accuracy,recommendation confidence or a calibrated probability.

## Paired observations:available versus missing

{markdown(pair)}

The existing legacy Yahoo cache genuinely contains both Close and AdjClose,and 94 cash-dividend observations across these two instruments. Their daily adjustment-ratio identities were checked,not injected into LSEG. Yahoo Close may itself already be split-adjusted;calling it certified as-traded is unsupported. This is a labelled other-provider convention diagnostic only,not a substitute source or a repaired LSEG dataset. Its limited pair evidence does not certify terminal cash conversion or all corporate actions.

For LSEG cases,the unadjusted/adjusted paired status remains NOT_AVAILABLE. Original PriceClose,exports requested corporate descriptions/exdates,and primary legal terms are not a complete applied-factor table. See the unresolved inventory and separate acquisition CSVs. Absolute unit uncertainty does not necessarily affect within-segment return features(as the scale test shows),but unknown event-dependent changes can affect labels and terminal cash/share accounting.

## Ranking versus portfolio eligibility

{markdown(pd.DataFrame(evidence))}

A later unresolved liquidation is not required to score a separately valid earlier label. The new row gate tests this explicitly;an unresolved transition within a target interval still blocks unsupported outcomes. A requires exact identity,membership,available features,interpretable same-claim labels,quote support and chronology. B independently requires execution/marks,legal quantities/actions/cashflows/costs. C applies only when financial information is used. D requires fresh inputs and real pre-outcome timestamps. No gate was waived or converted from conditional toPASS merely to obtain a result.

The original 32 financial cohorts overlap the independent cache by only 1 S&P / 3 Nasdaq keys. We did not lower the registered 15-candidate minimum,buy fewer stocks or declare a 3-name comparison meaningful forTop10. The broader frozen-model numerical check was independently justified by source reproducibility,not by returns. Neither full-index generalisation nor a corrected48cohort performance claim follows from it. Refitting old weights on the corrected48cohort remains a separate future decision after source gates.

## Other useful work and stopping boundary

The source-derived entry inventory remains a data-feasibility list,not a newly admitted training cohort:

{markdown(summary)}

Failed/inactive identities stay visible;no Nasdaq breadth threshold was lowered. IR/UI gap assessment is in `IR_UI_RESEARCH_GAPS.csv`:the implementation objectives have substantial existing evidence,but economic-return and untouched/prospective validation remain incomplete. Prior negative RQ3 findings are unchanged. No dashboard changes were necessary for validation,so defaults and screens were preserved.

Prospective evaluation remains NOT_STARTED_INPUT_DATA_MISSING,with no packet/trade/outcome created. The prior snapshot endsOctober 6 prices / October 1 membership;the existing earliest protocol remainsNovember 30 decision / December 1 execution. No verified authenticated LSEG session was available in this execution context;this is not a claim that the university lacks an entitlement. No login bypass or authenticated price-API call was attempted.

## Exact next task

**Stop repeating unit searches now.** Use `LSEG_ACQUISITION_CHECKLIST.md`,`exact_field_requests.csv` and the 11-RIC,date-bounded request table through university access. Preserve actual outputs,missing responses and adjustment vintage. The key full-factor request differs materially from the legacy field;the checklist also separates prices,dividends,legal shares and organisation versus instrument identities.

To unlock a useful frozen ranking comparison after the bounded check,an optional unchanged 32-security S&P export list is supplied. Existing models need no identity-driven refit for that original cohort. First validate common labels with source-based exclusions and originalbreadth/Top10 assumptions;an unresolved WBA terminal interval need not block earlier or unrelated valid labels. Do not exclude a security/date because its return is poor. Report source-selection bias and unknown-label coverage. A portfolio comparison remains separately gated;do not omit its failing equal-cohort control to force completion.

If university exports cannot supply the required evidence,the defensible result is the completed numerical/source assessment and explicit evaluation boundary—not invented continuity or another settings search. No final FYP/model selection is made. Reproduction,tests,old hash checks and source records are retained beside this report.
'''
    (OUT/'FINAL_REPORT.md').write_text(report.rstrip()+'\n');print(root,flush=True)

if __name__=='__main__':report()
