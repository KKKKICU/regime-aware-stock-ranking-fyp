"""Study-specific gates, economic dependency inventory and diagnostic reports."""
from pathlib import Path
import json
import pandas as pd
from bs4 import BeautifulSoup
from .economic_units import study_status
from .economic_audit import OUT,RUN,PRIOR,SAMPLE
from .lambdamart_paths import sha,write
from .phase2_report import markdown


def report():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);v=json.loads((root/'verification.json').read_text());rows=[]
    specs=[
      ('Stored SPX/NDX source-observation comparison',['benchmark'],dict(benchmark='PASS'),'Source index levels aligned exactly;not executable index trades or total returns'),
      ('Reconciled historical source/feature diagnostics',['A'],dict(A='CONDITIONAL'),'Dated source-key/membership checks pass;full source/return-event convention not certified'),
      ('Prior eight-period external-price corroboration',['A','B','benchmark'],dict(A='CONDITIONAL',B='CONDITIONAL',benchmark='PASS'),'Saved quote/ledger corroboration within scoped price proxy;not full economic or skill certification'),
      ('Reconciled expanded S&P price-only matched comparison',['A','B','benchmark'],dict(A='CONDITIONAL',B='BLOCKED',benchmark='PASS'),'WBA equal-cohort residual right and legal-share action factors;C issuer gate not required'),
      ('Reconciled S&P financial-value versus availability controls',['A','B','C','benchmark'],dict(A='CONDITIONAL',B='BLOCKED',C='CONDITIONAL',benchmark='PASS'),'Approved as-of joins plus explicit missingness can be studied conditionally;accounting blocks complete comparison'),
      ('Whole-issuer financials for LiLAC tracking claim',['C'],dict(C='BLOCKED'),'Whole-Liberty-Global ratios not approved for the tracked economic claim'),
      ('Reconciled Nasdaq extension',['A','B','C','coverage'],dict(A='CONDITIONAL',B='AWAITING_EVIDENCE',C='CONDITIONAL',coverage='BLOCKED'),'Original breadth7<8 and dead-issuer mapping2/5 remain failed;no fit'),
      ('LiLAC contractual-class correction',['terms'],dict(terms='PASS'),'Class C→Class C1:1 legal terms only,with dated corroboration;no executable conversion'),
      ('LiLAC economic conversion',['B'],dict(B='BLOCKED'),'Predecessor/successor share-unit factors unverified;naive price boundary is not a verified loss'),
      ('WBA primary total-path valuation',['B'],dict(B='BLOCKED'),'Known11.45USD+one unvalued DAPright per legal share;portfolio legal-unit quantity and residual value unresolved'),
      ('New prospective investment decisions',['A','B','D'],dict(A='CONDITIONAL',B='BLOCKED',D='AWAITING_EVIDENCE'),'Fresh reconciled prices/membership/actions and pre-outcome decision packets absent')]
    for name,required,evidence,reason in specs:
        rows.append(dict(study=name,required_gates=','.join(required),**{g:evidence.get(g,'NOT_REQUIRED') for g in ('A','B','C','D','benchmark','coverage','terms')},status=study_status(required,evidence),reason=reason))
    gates=pd.DataFrame(rows);gates.to_csv(OUT/'experiment_validation_gates.csv',index=False)
    dependencies=[
      ('Historical membership/candidates','Phase6 source map and observed/admitted membership;exact registered rows','JCI historical row corrected;LILAK oldclassC recovered;DD/HST/LUMN/LILA scope remains conditional/quarantined','Observed intervals and snapshot bounds;unknown event gaps remain;financial CIK failure alone does not remove price candidates'),
      ('Price/features','LSEG price panel and Phase6 exact feature subsets','CRWD/KLAC split-scaled history;LiLAC successor is on an unverified different scale','No raw-price claim or new adjustment;future rebasing may cancel within segments but not necessarily across an exit'),
      ('Training labels','Existing next-execution stock-minus-SPX price targets','Known discontinuities flagged inPhase6;LiLAC/JCI cross-security values not certified','No filled terminal label or future-outcome candidate filter;target convention not total return'),
      ('Execution/valuation','Normalized units,ExitBook,canonical events and separate EAoverlay','Price-unit versus legal-share consideration;WBA residual right;missing LILA','Existing cash/stock terms are per legal share;need unit factors when converting;old algebra can reconcile under incorrect economic units'),
      ('SEC financial joins','Dated issuer_associations and release-aware annual facts','DIS,LiLAC,QVC,Ventures remain incomplete;JCIboundedoldCIKonly','C applies to financial arms,not price-only;unresolved facts staymissing with availability controls'),
      ('Benchmark','Raw benchmark source and stored .SPX/.NDX','Both price indices,not dividend-reinvested index variants;index level not a security fill','Price-proxy benchmark comparison only;no ETF/total return substitution')]
    pd.DataFrame(dependencies,columns=['dependency','actual_input','material_issue','requirement']).to_csv(OUT/'dependency_inventory.csv',index=False)
    original=json.loads(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json').read_text());local=[]
    for name,h in original['raw_sha256'].items():
        p=Path('/Users/shihongwong/Downloads/data')/name
        local.append(dict(file=str(p),exists=p.exists(),sha256=sha(p) if p.exists() else None,same_as_imported=p.exists() and sha(p)==h))
    write(OUT/'local_source_inventory.json',local)
    p=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    ready=dict(observed_at=pd.Timestamp.now(tz='UTC').isoformat(),status='NOT_STARTED_INPUT_DATA_MISSING',stock_price_latest=str(p.index.max().date()),membership_supported_through='2026-10-01',existing_protocol_decision='2026-11-30',existing_protocol_execution='2026-12-01',local_exports_unchanged=all(x['same_as_imported'] for x in local),requirements=['Actual fresh prices through decision with explicit return/currency/unit metadata','Dated membership and corporate actions through decision','Frozen model/config/input hashes, mature training labels and features','Actual timestamped predictions before next-session execution and outcomes','No retrospective replacement of decisions'],predictions_created=0,trades_created=0,prospective_outcomes=0)
    write(OUT/'PROSPECTIVE_READINESS.json',ready)
    for name in ('unit_classification.csv','transition_unit_boundaries.csv','split_double_count_diagnostics.csv','cached_price_comparison.csv','benchmark_alignment.csv','portfolio_path_inventory.csv','wba_entitlement_unit_review.csv','cached_issuer_dividend_evidence.csv','lilac_class_c_terms_correction.json','lilac_activation_check.json'):(OUT/name).write_bytes((root/name).read_bytes())
    # Quantify actual previously executed holdings across known splits without inferring new-cohort holdings.
    exposures=[];inventory=pd.read_csv(root/'portfolio_path_inventory.csv')
    for r in inventory.loc[inventory.bps.eq(10)].itertuples():
        label=r.scope;base=PRIOR/{'original_primary':'primary','expanded_primary':'expanded','original_right_writeoff_sensitivity':'wba_cash_only_right_writeoff','expanded_right_writeoff_sensitivity':'expanded/wba_cash_only_right_writeoff'}[label];folder=base/r.market/'portfolios'/r.strategy;prefix='prefix_' if r.saved_arithmetic_status!='COMPLETE' else ''
        daily=pd.read_csv(folder/(prefix+'10bps_daily.csv'),index_col=0,parse_dates=True);trades=pd.read_csv(folder/(prefix+'10bps_trades.csv'),parse_dates=['date'])
        for ric,day in [('CRWD.OQ','2026-07-02'),('KLAC.OQ','2026-06-12')]:
            earlier=trades.loc[trades.date<pd.Timestamp(day)];observed=daily.index.min()<=pd.Timestamp(day)<=daily.index.max();held=bool(len(earlier) and ric in json.loads(earlier.iloc[-1].post_stock_values)) if observed else None
            exposures.append(dict(case_id=r.case_id,ric=ric,split_date=day,actual_path_covers_date=observed,held_entering_session=held,scope='Prior raw-RIC ledger;no new reconciled holdings inferred'))
    pd.DataFrame(exposures).to_csv(OUT/'split_holding_exposures.csv',index=False)
    trans=pd.read_csv(root/'transition_unit_boundaries.csv');splits=pd.read_csv(root/'split_double_count_diagnostics.csv');align=pd.read_csv(root/'benchmark_alignment.csv');quotes=pd.read_csv(root/'cached_price_comparison.csv');units=pd.read_csv(root/'unit_classification.csv')
    audit=f'''# Economic return audit — Phase6B

Parent verified **b08fd68**, clean tree. New economic evidence version: `{root}`. This is exploratory verification,not a final FYP/model decision. Old prices,features,targets,models,ledgers,canonical events,IR and application defaults remain unchanged. No fits or new strategy backtests.

## Main conclusion

**The small reconciled-S&P comparison is not yet executable under its registered gates.** This conclusion does not depend on unresolved SEC mappings alone: price-only arms do not require financial issuer coverage. The equal-cohort control still encounters WBA's unvalued residual right; forced cash/stock events require conversion between stored price units and legal shares. Dataset-wide label/action conventions remain incompletely certified. A financially incomplete path has not been made complete by the new identity layer.

## 1. What the price field means

The [LSEG developer answer](https://community.developers.lseg.com/discussion/19679) describes PriceClose as corporate-action adjusted. [Further provider guidance](https://community.developers.lseg.com/discussion/comment/29040/) says treatment depends on market and regular cash dividends are generally excluded. [The parameter guidance](https://community.developers.lseg.com/discussion/121346/query-prices-adjustes-and-unadjusted-for-time-series/p1) distinguishes PriceClose from ClosePrice's Adjusted option. These are provider guidance,not a batch-level adjustment certificate. We do not change fields or request a different source silently.

The stored exports request `TR.PriceClose`,not a total-return index or a dated applied-factor table. CRWD/KLAC provide concrete split-adjusted observations. Therefore **uniformly unadjusted literal closes is disproved**. Exact full-history split/dividend/rights/demerger factors and currency/share-unit metadata remain unavailable. It would also be unsupported to call every security a dividend-adjusted series,or to infer a mixture of raw/dividend-adjusted returns merely from different price scales. The defensible classification is corporate-action-adjusted price histories with event-specific unit uncertainty;ordinary cash dividends are not assumed reinvested.

{markdown(units[['ric','observations','first_valid','last_valid','return_classification']])}

## 2. Why double counting matters

Let k be **stored ledger units per legal share**. A legal share is worth k×stored price. For cash C and legal stock ratio r,the equivalent stored-unit event is cash C/k_pre and successor ratio r×k_successor/k_pre. Existing normalized-share ledger arithmetic does not establish either k automatically.

For a four-for-one split already represented by continuous prices,k_pre/k_post=4 and the stored-unit share ratio is1—not4. Applying another multiplication creates an artificial gain. This audit executes invariant/unit tests and checks the real stored boundaries without adding a split event.

{markdown(splits)}

Dividends raise the same unit issue: a per-legal-share cash dividend cannot automatically be credited per normalized unit. Existing issuer dividend evidence and nine old held-event annotations are retained. Optional empty publisher event cells do not prove absence. No dividend was inserted or silently discarded from a claimed total-return series: these remain explicitly PriceClose/event studies. No ex-dividend close move is treated as proof of a particular cash adjustment because market movements also affect it.

## 3. LiLAC: legal contradiction corrected,execution still blocked

The supplied December 12 announcement is forward-looking;its full two pages were inspected. The independently archived SEC annual/plan filings and the [issuer cost-basis history](https://www.libertyglobal.com/investors/share-information/share-cost-basis/) corroborate completion/distribution December 29,2017 afterclose,one corresponding-class share,and first post-distribution trading January 2,2018. Class C holders receive Class C successor shares. Old deferred shares were transferred away;this is not a permission to retain both old and new economic claims.

The versioned correction explicitly replaces the vendor Class A description for Class C in legal-terms evidence only. January 2 can be a valid market/ex-date rather than the legal distribution date;the date difference alone is not classified as a source error. Raw source row and all old ledgers are preserved. The successor price column exists,but its first stored mark is13.665065 versus19.89 for the predecessor's final mark. Naive1:1 conversion produces−31.30%. That is **not a verified economic loss**,nor a reason to fit an adjustment factor to eliminate it. The later standalone rights action is a plausible source of historical rebasing,but its full applied factor sequence is not established. Identical tickers/one-for-one legal terms do not prove equal stored-unit scales.

{markdown(trans)}

The new strict adapter refuses actual LiLAC activation because unit certificates are missing. It cannot default either factor to1,select a later convenient price,fill a missing quote,substitute Class A or splice the two histories. Legal conversion/delivery timing remains distinct from a simulated mark. No tracking-stock whole-issuer financial join was added. LILA Class A exact-price history remains unavailable in the reconciled panel.

## 4. Other material issues,prioritised

1. **Material terminal-unit events:** LiLAC and JCI expose different predecessor/successor scales. Old-JCI's legal cash/stock terms are supported,but using current stored successor marks without scale evidence gives another unverified boundary (about −7.21%). This is diagnostic arithmetic,not a measured loss. EA's cash consideration is supported,but applying per legal share cash to normalized positions also needs the old price-unit basis.
2. **WBA:**11.45USD cash plus one DAPright per legal share is established. No new payment lead was supplied,so no repeated search was undertaken. Prior recorded normalized units/cash/right quantities remain unchanged;the new review explicitly does not certify their absolute legal-share scaling. Rights have no fabricated value or future payment. Earlier permanent-writeoff sensitivities remain sensitivities.
3. **Splits/ordinary distributions:** sampled continuous split prices must not receive duplicate share multiplication. No cash-dividend reinvestment is claimed. Evidence is scoped to dates/securities,not exhaustive event coverage.
4. **Predecessor/exchange gaps:** DD/HST/LUMN and missing LILA remain Phase6 limitations. They affect different candidate,feature,identity or accounting stages;they are not interchangeable with CIK missingness.

The issue-priority inventory counts actual saved 10bps paths containing each security,not just intended holdings. LiLAC and old JCI are historical/predecessor-label problems;they are not asserted to be held in the recent reconciled S&P test. WBA in the equal-cohort control is an immediate comparison blocker.

## 5. Existing paths and benchmarks

All 147 previous cost cases are inventoried:117 saved scenario-complete calculations and30 blocked primary prefixes. The 117include separately labelled right-writeoff sensitivities;they are not 117economically certified portfolios or independent discoveries. Six existing original/expanded S&P price-model/momentum10bps ledgers were independently reconciled again;maximum wealth discrepancy {v['maximum_ledger_error']:.3g}. This verifies arithmetic under their stored-unit assumptions,not legal-share correctness. Actual split exposures are separately recorded from saved orders;no new corrected-cohort selections are inferred.

Five cached public histories provide{int(quotes.common_cached_dates.sum())}matching-date checks within displayed-cent tolerance over the earlier audit window. Publishers may share feeds. No new stock-price download or data replacement occurred. Previous independent35-security/action manifests are also hash checked in the review. Endpoints and costs are not magically certified by source-price agreement.

{markdown(align)}

NDX's provider methodology distinguishes price NDX from dividend-reinvesting XNDX. SPX is a price-index source here;the S&P primary FAQ was found through indexed evidence,but direct retrieval returned403 and was not bypassed. An index level is a benchmark proxy,not an actual tradeable ETF fill. Neither series makes a PriceClose/event strategy a certified total-return backtest.

## 6. Study-specific gates

A=ranking-data identity/membership/features/label convention/temporal integrity. B=execution prices,share units,corporate actions,valuation/cash flows. C=issuer scope,dated release-aware financial facts and missingness. D=fresh sources,frozen inputs/predictions and real pre-outcome timestamps. Benchmark and numeric coverage checks remain explicit. NOT_REQUIRED is different from PASS.

{markdown(gates)}

A non-required C failure cannot block an otherwise valid price-only study. Conversely,a valid source/member row cannot pass B. Financial arms can retain unapproved issuers with missing facts under matched availability controls;that is not permission to assign whole-issuer ratios to a tracking claim. All gates required by a study must pass before execution. No gate was lowered to produce new results.

## 7. Prospective status and next concrete task

Prospective status remains **NOT_STARTED_INPUT_DATA_MISSING**. Current local vendor exports still match their original hashes;stock data endOctober 6 and supported membership endsOctober 1. The existing earliest protocol date remainsNovember 30 decision/December 1 execution. No new prediction packet,trade or prospective outcome was created.

The next useful development input is a **bounded same-vintage unit reconciliation export**: paired as-traded/unadjusted ClosePrice and the stored PriceClose basis,all dated applied corporate-action factors (including rights/demergers),quote currencies and price/share-unit metadata. Start with old/new LiLAC and old/new JCI around the transitions and subsequent rebasing events;EA cash-unit basis and WBA rights remain separate. Use CRWD/KLAC as split controls. Provider guidance names ClosePrice(Adjusted=0) and adjustment-factor fields,but a last returned factor is not a complete ledger. We have not assumed such an export/API credential exists. If the original adjustment vintage cannot be reproduced,preserve both versions and document an observed bridge;an EDate cutoff alone does not prove an earlier adjustment vintage.

Then create independently evidenced unit certificates and test a narrow event conversion before considering the frozen matched price-only cohort comparison. If the required evidence cannot be obtained,the honest outcome remains blocked economic comparisons plus conditional price-proxy research. Do not remove inconvenient securities,force a fixed-factor guess,retune models or use observed returns to choose a mapping.

## Reproduction and preservation

See `REPRODUCIBILITY.md`,`verification.json`,the immutable data version manifest and test/review logs. The declaration preceded new quote/accounting diagnostics. One source-helper import needed PYTHONPATH;the project environment lacked pypdf,so the bundled runtime supplied extraction without modifying dependencies. The first inventory's sensitivity directory mapping and dividend annotation abbreviation were corrected before final validation;superseded outputs remain labelled. The strict unit layer is opt-in for new work;legacy engine/defaults and all old results remain intact.
'''
    (OUT/'ECONOMIC_RETURN_AUDIT.md').write_text(audit.rstrip()+'\n')
    (OUT/'CORPORATE_ACTION_SHARE_UNITS.md').write_text('# Corporate actions and share-unit validation\n\n'+audit.split('## 2. Why double counting matters\n',1)[1].split('## 5. Existing paths and benchmarks',1)[0].rstrip()+'\n')
    print(root,'gates',len(gates),flush=True)

if __name__=='__main__':report()
