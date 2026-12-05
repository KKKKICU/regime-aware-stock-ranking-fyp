"""Evidence-based Phase4 consolidation; no model fitting or strategy selection."""
import json,platform,importlib.metadata
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase4 import OUT,SOURCE,P2,RUN
from .phase2_report import markdown
from .lambdamart_paths import sha,write,seal
from .lseg import attribution_from_ledger

def report(root,verification):
    # Reconstruct actual frozen ranking decisions and every inherited trade target.
    from .operational_research import membership
    from .phase4_review import read
    prices_for_checks=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    # Independent first-order checks on saved new weights; no optimizer refit.
    from scipy.optimize import linprog
    weight_checks=[]
    for folder in sorted(root.glob('*/stock/*')):
        evidence=json.loads((folder/'weight_evidence.json').read_text())
        schedules=json.loads((folder/'10bps_schedule.json').read_text())[:-1]
        market=folder.parent.parent.name
        selector='frozen_L0' if folder.name.startswith('frozen_L0_') else 'momentum'
        method=folder.name[len(selector)+1:]
        old=json.loads((SOURCE/market/'allocation'/(selector+'_E2_semivariance')/'10bps_schedule.json').read_text())[:-1]
        old_by={x['decision']:x for x in old}
        for e,row in zip(evidence,schedules):
            names=e['names'];w=np.array(e['conditional_weights']);n=len(w)
            date=pd.Timestamp(e['decision']);p=prices_for_checks.loc[:date,names].tail(253).to_numpy()
            assert len(p)==253 and np.isfinite(p).all()
            r=p[1:]/p[:-1]-1;cov=np.cov(r,rowvar=False,ddof=1)
            exposure=e['exposure'];target=row['variant_weights'];gap=None
            assert 0<=exposure<=1+1e-12 and abs(w.sum()-1)<1e-9
            assert max(abs(target[x]-exposure*w[i]) for i,x in enumerate(names))<1e-12
            assert abs(target.get('CASH',0)-(1-exposure))<1e-12
            if method in ('short126','cap15','exact_portfolio'):
                cap=.15 if method=='cap15' else .2
                assert w.min()>=.01-1e-9 and w.max()<=cap+1e-9
                if method=='exact_portfolio':
                    scale=np.mean(r*r);grad=2*r.T@np.minimum(r@w,0)/len(r)/scale
                    obj=np.mean(np.minimum(r@w,0)**2);equalobj=np.mean(np.minimum(r@np.full(n,1/n),0)**2)
                    assert obj<=equalobj+1e-12
                else:
                    z=np.minimum(r[-126:] if method=='short126' else r,0);q=z.T@z/len(z);grad=2*q@w/np.trace(q)
                lp=linprog(grad,A_eq=np.ones((1,n)),b_eq=[1],bounds=[(.01,cap)]*n,method='highs')
                assert lp.success;gap=float(grad@(w-lp.x));assert gap<2e-6
            elif method in ('ew_riskmatch','e2_riskmatch'):
                ow=old_by[e['decision']]['variant_weights'];ew=np.array([ow[x] for x in names]);equal=np.full(n,1/n)
                a=float(np.sqrt(equal@cov@equal)*np.sqrt(252));b=float(np.sqrt(ew@cov@ew)*np.sqrt(252))
                assert abs(np.sqrt(w@cov@w)*np.sqrt(252)*exposure-min(a,b))<1e-10
            else:
                basket=r@w
                if method=='vol20':risk=float(np.std(basket,ddof=1)*np.sqrt(252));budget=.2
                elif method=='downside14':risk=float(np.sqrt(np.mean(np.minimum(basket[-63:],0)**2))*np.sqrt(252));budget=.2/np.sqrt(2)
                else:
                    cutoff=np.sort(basket)[int(np.ceil(.05*len(basket)))-1];risk=max(0.,float(-basket[basket<=cutoff].mean()));budget=.02
                assert abs(exposure-(min(1.,budget/risk) if risk else 1.))<1e-10
            weight_checks.append(dict(market=market,selector=selector,method=method,decision=date,stationarity_gap=gap,exposure=exposure))
    pd.DataFrame(weight_checks).to_csv(OUT/'new_weight_checks.csv',index=False)
    verification['new_independent_weight_checks']=len(weight_checks)
    inherited=[]
    for market in ('sp500','ndx'):
        members=membership(market,prices_for_checks)
        for selector in ('frozen_L0','momentum'):
            predictions=read(P2/market/selector/'predictions.csv.gz')
            for allocation,folder in [('E2',SOURCE/market/'allocation'/(selector+'_E2_semivariance')),('EW',SOURCE/market/'recent'/(selector+'_full'))]:
                schedule=json.loads((folder/'10bps_schedule.json').read_text());by={pd.Timestamp(r['decision']):r for r in schedule[:-1]}
                for bps in (0,10,25):
                    for trade in read(folder/f'{bps}bps_trades.csv').itertuples():
                        q=predictions.loc[predictions.decision.eq(trade.decision)]
                        selected=set(q.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                        target=json.loads(trade.target_weights);expected=by[trade.decision]['variant_weights']
                        assert set(target)-{'CASH'}==selected and selected<=members.members(trade.decision)
                        for s,w in target.items():assert abs(w-expected.get(s,0))<1e-12
                        inherited.append(dict(market=market,selector=selector,allocation=allocation,bps=bps,decision=trade.decision))
    pd.DataFrame(inherited).to_csv(OUT/'phase3_selection_target_checks.csv',index=False)
    verification['phase3_actual_selection_target_checks']=len(inherited)
    write(OUT/'verification.json',verification)
    new=pd.read_csv(OUT/'comparison.csv');old=pd.read_csv(SOURCE/'comparison.csv')
    controls=old.loc[old.scope.eq('recent')&old.strategy.str.endswith(('_full','_fixed50'))&old.bps.isin([0,10,25])]
    e2=old.loc[old.scope.eq('allocation')&old.strategy.str.endswith('_E2_semivariance')&old.bps.isin([0,10,25])]
    combined=pd.concat([new.assign(origin='PHASE4'),controls.assign(origin='PHASE3_FROZEN'),e2.assign(origin='PHASE3_FROZEN')],ignore_index=True)
    combined.to_csv(OUT/'all_comparisons.csv',index=False)
    q=combined.loc[combined.bps.eq(10)].copy()
    for c in ['total','cagr','annual_vol','max_drawdown','mean_cash_fraction']:q[c]*=100
    cols=['market','strategy','total','cagr','annual_vol','max_drawdown','sharpe_zero_rf','mean_cash_fraction']
    matrix=pd.read_csv(OUT/'phase3_weight_risks.csv');means=matrix.groupby(['market','selector','allocation'])[['vol','downside63','es95','hhi','beta252_native','max_variance_share','proxy_negative_moment','actual_downside_moment']].mean().reset_index()
    means.to_csv(OUT/'E2_risk_summary.csv',index=False)
    effect=pd.read_csv(OUT/'period_weight_effects.csv');dominance=[]
    for (market,selector),g in effect.groupby(['market','selector']):
        v=g.wealth_profit_difference;dominance.append(dict(market=market,selector=selector,wealth_gap=float(v.sum()),positive_periods=int(v.gt(0).sum()),
            negative_periods=int(v.lt(0).sum()),top5_absolute_period_share=float(v.abs().nlargest(5).sum()/v.abs().sum()),
            mean_gross_period_difference=float(g.gross_difference.mean()),mean_relative_cost_effect=float(g.relative_cost_effect.mean())))
    dominance=pd.DataFrame(dominance);dominance.to_csv(OUT/'period_concentration.csv',index=False)
    wealth=[];stocknames=[]
    for market in ('sp500','ndx'):
        for selector in ('frozen_L0','momentum'):
            data={}
            for name,folder in [('E2',SOURCE/market/'allocation'/(selector+'_E2_semivariance')),('EW',SOURCE/market/'recent'/(selector+'_full'))]:
                d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True);data[name]=attribution_from_ledger(d)[0].wealth_contribution
            a=pd.concat(data,axis=1).fillna(0);a['gap']=a.E2-a.EW
            assert abs(a.gap.sum()-dominance.loc[dominance.market.eq(market)&dominance.selector.eq(selector),'wealth_gap'].iloc[0])<1e-9
            for ric,row in a.iterrows():wealth.append(dict(market=market,selector=selector,ric=ric,equal_contribution=row.EW,e2_contribution=row.E2,wealth_gap_contribution=row.gap))
            names=a.drop(['COST','CASH'],errors='ignore').sort_values('gap');stocknames.append(dict(market=market,selector=selector,
                largest_positive=';'.join(names.tail(5).sort_values('gap',ascending=False).index),largest_negative=';'.join(names.head(5).index)))
    pd.DataFrame(wealth).to_csv(OUT/'wealth_gap_attribution.csv',index=False);pd.DataFrame(stocknames).to_csv(OUT/'E2_difference_contributors.csv',index=False)
    # Compare observed ETF distribution-adjusted proxies to explicit cash-flow ratios.
    conventions=[]
    for ticker in ('SGOV','SHY','IEF','GLD','XLU','SPY'):
        d=json.loads((OUT/'source_feasibility'/(ticker+'.json')).read_text())['chart']['result'][0];tz=d['meta']['exchangeTimezoneName']
        idx=pd.to_datetime(d['timestamp'],unit='s',utc=True).tz_convert(tz).normalize().tz_localize(None)
        close=pd.Series(d['indicators']['quote'][0]['close'],index=idx);adj=pd.Series(d['indicators']['adjclose'][0]['adjclose'],index=idx);div=pd.Series(0.,index=idx)
        for event in d.get('events',{}).get('dividends',{}).values():div.loc[pd.Timestamp(event['date'],unit='s',tz='UTC').tz_convert(tz).normalize().tz_localize(None)]=event['amount']
        cash_return=(close+div)/close.shift(1)-1;proxy=adj.pct_change(fill_method=None)
        conventions.append(dict(ticker=ticker,max_daily_cash_vs_proxy_difference=float((cash_return-proxy).abs().max()),
            explicit_cash_ratio_wealth=float((1+cash_return.dropna()).prod()),proxy_wealth=float(adj.iloc[-1]/adj.iloc[0]),
            interpretation='cash-flow-ratio convention diagnostic,not an extra portfolio trial; split-unit basis follows provider'))
    pd.DataFrame(conventions).to_csv(OUT/'ETF_reinvestment_conventions.csv',index=False)
    # Independent assets never silently enter stock result comparisons.
    registry=new.copy();registry['case_id']=registry.apply(lambda r:f"P4/{r.market}/{r.scope}/{r.strategy}/{int(r.bps)}",axis=1)
    registry['hypothesis']=registry.strategy;registry['config_evidence']=str(root/'registered_plan.md')
    registry['validation']='fixed rules; trailing inputs; inspected history; no fit/tuning'
    registry['return_convention']=np.where(registry.market.eq('etf'),'Yahoo distribution-adjusted return-unit proxy','LSEG PriceClose plus canonical exits')
    registry['decision']='KEEP exploratory comparison; no promotion';registry.to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False)
    prospective=dict(status='NOT_STARTED_INPUT_DATA_MISSING',frozen_date='2026-11-09',earliest_information_date='2026-11-30',earliest_execution_date='2026-12-01',
        procedures=['frozen LambdaMART equal','original E2 LambdaMART','equal momentum control'],
        requirements=['updated PIT membership and corporate actions','stock prices/return conventions through decision','real timestamped predictions before execution','mature subsequent outcomes'],
        restrictions=['no backdating','no retuning from outcomes','no automatic live trades','no claim current protocol is a prospective result'],
        source_sha256={str(p):sha(p) for p in [Path('lab/phase4.py'),Path('lab/lambdamart_paths.py')]})
    write(OUT/'PROSPECTIVE_PROTOCOL.json',prospective)
    # Plots show every prescribed sensitivity,not a selected winning configuration.
    (OUT/'figures').mkdir(exist_ok=True)
    for market in ('sp500','ndx'):
        fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
        paths=[('EW',SOURCE/market/'recent/frozen_L0_full'),('E2',SOURCE/market/'allocation/frozen_L0_E2_semivariance')]
        paths +=[(name,root/market/'stock'/('frozen_L0_'+name)) for name in ['short126','cap15','exact_portfolio','e2_es2']]
        for label,path in paths:
            d=pd.read_csv(path/'10bps_daily.csv',index_col=0,parse_dates=True);axes[0].plot(d.index,d.equity,label=label);axes[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
        axes[0].set_title(f'{market} frozen LambdaMART: allocation/risk sensitivity,10bps PriceClose');axes[0].set_ylabel('Wealth');axes[1].set_ylabel('Drawdown');axes[0].legend(ncol=3,fontsize=8)
        fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_allocation.png',dpi=140);plt.close(fig)
    for scope in ('recent','stress2022'):
        fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
        for name in ('FULL_SPY','CASH','SGOV','SHY','IEF','GLD','XLU'):
            d=pd.read_csv(root/'etf'/scope/('SPY_'+name)/'10bps_daily.csv',index_col=0,parse_dates=True)
            axes[0].plot(d.index,d.equity,label=name);axes[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
        axes[0].set_title(f'ETF-only {scope}: 100%SPY or50/50,10bps provider-adjusted proxy');axes[0].set_ylabel('Wealth');axes[1].set_ylabel('Drawdown');axes[0].legend(ncol=4,fontsize=8)
        fig.tight_layout();fig.savefig(OUT/'figures'/f'etf_{scope}.png',dpi=140);plt.close(fig)
    exposure=q.loc[q.market.ne('etf')&q.strategy.str.contains('vol20|downside14|es2|fixed50')]
    recovery=q.loc[q.market.ne('etf')&q.strategy.isin(['frozen_L0_full','frozen_L0_fixed50','frozen_L0_E2_semivariance','frozen_L0_es2','frozen_L0_e2_es2']),['market','strategy','longest_underwater_sessions','drawdown_trough','recovery_date']]
    text='''# Phase 4: portfolio risk, defensive assets and validation — 2026-11-09

## Scope and evidence status

Existing rankings/models/defaults are unchanged. No model was trained or tuned.
Phase3 artifacts were hash-verified; independent financial recomputation focuses
on E2/EW,not a claim that every original model fit was retrained. New prescribed
sensitivities,exact-objective,risk-matched,monthly risk-budget and ETF-only cases
were executed. All historical stock outcomes remain exploratory and inspected.

## Main findings from the executed evidence

At 10bps, original E2 raises frozen LambdaMART CAGR from25.71%to29.59% in S&P
and40.39%to48.18% in Nasdaq. It lowers forecast volatility,beta and tail loss,
but INCREASES weight HHI (S&P .100→.163;Nasdaq .100→.165) and maximum individual
variance contribution. This is a different covariance/risk exposure,not improved
stock ranking or improved diversification by concentration measures.

The benefit is not invariant. With126returns,S&P LambdaMART CAGR falls to23.19%;
the15%cap gives32.88%,but that is sensitivity evidence,not a selected replacement.
The exact PORTFOLIO downside objective gives25.55%S&P and48.26%Nasdaq:the S&P
advantage vanishes relative to equal25.71%,while Nasdaq remains similar to original
E2. The surrogate-versus-basket distinction is economically material.

After ex-ante volatility matching,E2 still has higher LambdaMART return in both
markets. Yet S&P matched EW has smaller realized drawdown29.50%than E2's31.83%.
There is no uniform risk superiority. Momentum's E2 underperformance is partly
lower ex-ante risk,but persists in Nasdaq even after matching. Costs erode E2's
relative period returns in all four contexts;they do not explain the sign reversal.

E2's LambdaMART relative gains are positive in22/35S&P and19/35Nasdaq periods;
top5absolute period differences account for37.2%/38.5%. Contributions are spread
beyond one month,but still concentrated and regime-dependent. In S&P,MRNA/AMD/VST
are large positive contributors to the E2–EW wealth gap;SMCI/SNDK/MU are large
negative ones. Nasdaq positive names includeAMAT/AVGO/INTC;negativeMU/SNDK/LRCX.
These are retrospective contribution identities,not causal explanations or signals.

Monthly ES controls reduce LambdaMART drawdown to19.75%S&P/20.07%Nasdaq,but CAGR
falls to8.49%/14.55%. Combining E2+ES gives20.61%/18.00%drawdown and13.39%/19.38%CAGR.
That trade-off must be compared with the simpler fixed50control,not presented as
learned loss anticipation. The warnings frequently stay on:all34monthly S&P E2
snapshots alarm under each threshold,onlyone precedes the defined next21-session
loss. High recall here is low specificity,not a demonstrated crash-warning system.

In separate ETF-only2022holding-year tests,50SPY/50SGOV loses8.90%versus9.57%
with zero-interestcash;50IEF loses16.08%. In recent history,gold performs strongly,
but its2022drawdown18.20%is larger than cash12.79%. Defensive assets do not provide
a universal safety improvement,and recent gold strength is not an asset-selection rule.

## Verified mathematical interpretation of E2

Original E2 minimizes mean((sum_i w_i min(r_i,0))^2),a negative-stock-comoment
surrogate. Actual portfolio downside minimizes mean(min(sum_i w_i r_i,0)^2).
For long-only weights the former upper-bounds the latter;they are not equivalent.
Opposing+10%/-10%stock returns can produce zero portfolio loss while the surrogate
still penalizes negative components. This is a terminology/objective distinction,
not evidence that the saved accounting results were false. Original E2 is preserved.

Raw return matrices,box feasibility and first-order optimality were independently
checked. Direct sum((wE2-wEW)*economic_stock_return) reproduces every zero-cost
period return difference,including documented cash exits. Net cost effects and
additive wealth differences are separate,not percentages improperly summed into CAGR.

'''+markdown(dominance)+'''

This table's wealth gap is E2 terminal wealth minus EW,from initial capital1.
Top-five absolute-period share measures concentration of absolute differences,
not a counterfactual deletion experiment. Negative values are preserved for momentum.
Actual security wealth differences including COST sum to the total wealth gap.

'''+markdown(pd.DataFrame(stocknames))+'''

## Why weighting changes outcomes

'''+markdown(means)+'''

HHI,vol,beta,risk-share and tail changes distinguish concentration from covariance
exposure. The underlying names and unweighted correlations do not change at a given
decision;the weights do. Lower realized loss does not establish less concentration
or predictive skill. The stock_weight_effects and wealth_gap_attribution tables
identify overweight/underweight winners and losers without erasing difficult periods.
phase3_annual and concentration tables retain calendar variation and top1/5/10 shares.
They describe mechanisms in this sample,not economic causes or future advantage.

## Parameter,objective and cost sensitivity

Percent columns:total,CAGR,volatility,drawdown,cash fraction. Sharpe uses zero RF.
Stock rows use Nov1,2023–Oct1,2026,35holdings,unchanged Top10,next-close,zero cash yield.

'''+markdown(q.loc[q.market.ne('etf')&~q.strategy.str.contains('riskmatch|vol20|downside14|es2|fixed50'),cols])+'''

All0/10/25bps cases are in all_comparisons.csv. Short126 and cap15 are prescribed
sensitivity checks,not new parameters selected from final profit. Exact_portfolio
tests the actual basket downside objective under the same bounds. No favorable
variant replaces original E2. Across0/10/25bps,the original E2 minus EW CAGR
advantage stays positive for LambdaMART (S&P4.28/3.87/3.29percentage points;
Nasdaq8.14/7.79/7.28),and negative for momentum(S&P−8.11/−8.50/−9.07;
Nasdaq−17.64/−17.85/−18.17). The sign is cost-robust within these settings,
not parameter-robust or independently confirmed. Results beyond this window are NOT established.

## Matching a known risk proxy

'''+markdown(q.loc[q.strategy.str.contains('riskmatch'),cols])+'''

Both allocations are scaled down to the smaller contemporaneous252-return estimated
volatility;neither receives leverage. This matches the ex-ante estimator at each
decision,not realized future risk. Residual realized volatility,beta,turnover or
concentration differences remain. Do not claim causal alpha or perfectly matched risk.

## Portfolio-specific risk and integrated decisions

'''+markdown(exposure[cols])+'''

These new controllers rebalance MONTHLY,sharing frequency and selections. Vol20 is
the transparent comparator;downside targets20%/sqrt2 and empiricalES95 budget2%of
daily loss. The ES estimate has about13tail observations,not a calibrated tail forecast.
Daily monitoring is diagnostic only;it does not secretly add intra-month trades.
E2_ES2 is the sole predeclared integrated allocation/exposure test,not a combination
chosen after finding the best Phase4 components. No market gate or ranking change
is added. Full/fixed50 and prior daily-vol policies remain distinct controls.

'''+markdown(recovery)+'''

Recovery_date is recovery of that strategy's own maximum-drawdown peak;longest
underwater_sessions may belong to a different episode. S&P ES cuts the maximum
loss but extends its longest underwater spell to599sessions versus387EW/281E2.
Nasdaq ES444versus321EW/146E2. Lower maximum loss does not imply faster recovery,
and these do not measure recovery of the same dollar peak across strategies.

warning_diagnostics.csv evaluates threshold alarms at monthly decision snapshots
against subsequent21-session actual strategy losses below10%. Daily overlapping
observations are not independent trials. Frequent alarms before a loss are not useful
prediction if they also occur before many gains. Undefined precision/recall remain
missing. The actual daily held units,cash,events,conditional concentrations and risk
shares are reconstructed in daily_portfolio_risk.csv using trailing prices only.
Historical sectors/industries are still unavailable with valid effective dates.

## Defensive feasibility and ETF-only comparisons

Six authentic Yahoo chart snapshots succeeded,2021-01-04–2026-11-06,USD,all required
exchange sessions present. Observed distribution records reconcile with adjustment
factor changes within1e-5;GLD has no distributions in this snapshot. SGOV's latest
close agrees with the official issuer's100.49 quote. This spot check and internal
consistency are not full independent historical certification.

All ETF results use provider distribution-adjusted RETURN UNITS. Dividends are implicit,
never added twice. Explicit cash-flow ratio versus provider-adjustment diagnostics
are saved in ETF_reinvestment_conventions.csv;back-adjustment is not an exact physical
DRIP/tax/settlement simulator. Split units follow the provider;no duplicate split
multiplier. Funds' expense effects are already in prices. Taxes and reinvestment
commissions are excluded. Asset-level2022returns were viewed during feasibility;
all five defensive assets were retained,not picked by subsequent portfolio performance.

'''+markdown(q.loc[q.market.eq('etf'),['scope',*cols[1:]]])+'''

SPY_FULL_SPY is100%SPY;other rows are50%SPY plus50%named asset or zero-interest cash,
monthly rebalanced. Stress holding-year endpoints Jan3,2022–Jan3,2023 are not exactly
Jan1–Dec31. Recent endpoints match the stock study but RETURN CONVENTIONS DO NOT.
The cash-fraction column measures literal CASH only;bond/gold ETF sleeves are not
equity exposure despite a zero CASH entry. These ETF-only comparisons cannot show that LSEG price-only stocks beat an investable
total-return fund. Bonds,gold and defensive equities are not assumed safe havens.
Treasury yield quotes are not realized cash returns;no yield was invented as interest.

## Data repair and validity boundaries

Biogen's official June9,2023 notice states Nasdaq halted trading. The archived Yahoo
record reports flat OHLC308.88,matching June8,with volume8100. That does not certify
a normally executable closing price. The LSEG gap must not be silently overwritten
with that vendor mark or a fabricated sale. Its longer2022–23 momentum path stays
blocked;no period is skipped. The issuer notice was readable through web access,
while direct archive download returned403;that failure is retained. No access bypass.

No stock dividends,total-return adjustment certification,dated identity or missing
terminal recovery is invented. New ETF availability does not repair the complete
stock universe or historical labels. Broader membership,return and exit limitations
remain. No pristine holdout was identified and the newly downloaded November ETF
observations are not independent stock-model validation. The prospective protocol is
frozen but NOT STARTED:updated stock/member/action data and timestamped future
predictions are needed before any prospective outcome can be reported.

## Verification

'''+json.dumps(verification,indent=2)+'''

All new ledgers and focused old E2/EW ledgers reconcile shares,cash,costs and events.
Future-price isolation,objective distinction,convex optimizer feasibility,tail
contribution sums and ETF distribution gates have regression tests. Test count and
execution logs are in tests.log. No model,source snapshot,prior artifact or application
default is changed. Passing tests supports implementation correctness,not investing skill.
The first review finished financial checks but stopped because the report module was
not yet present. Its trace is preserved;reporting resumed from verified artifacts
without repeating completed experiments or modifying returns.

## Academic claims and decision

Supported:descriptive within-window comparisons,verified objective/accounting mechanics,
observed sensitivity,contribution/risk changes,and provider-convention defensive
comparisons. Unsupported:optimal portfolios,causal explanations,certified stock total
returns,learned crash prediction,universal safe havens or independent confirmation.
Original E2 remains a comparator;no sensitivity or integrated winner is promoted.
Further work must prioritize new reconciled outcomes and return/identity/tradeability
evidence rather than another final-window search. The prospective protocol separates
ranking,weighting and exposure and forbids backdated predictions.

Sources supporting conventions/evidence,not strategy performance:
- [SGOV issuer facts and latestclose](https://www.ishares.com/us/products/314116/ishares-0-3-month-treasury-bond-etf-fund).
- [SPY issuer pricing and distributions](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy).
- [Treasury bill yield methodology](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_bill_rates).
- [Biogen June9 trading-halt notice](https://investors.biogen.com/node/26871/pdf).

## Reproduction

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase4 run
.venv/bin/python -m lab.phase4 review RUN_PATH
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests
.venv/bin/python -m streamlit run app.py
```

The runner reads the archived source snapshots;it does not redownload or silently
revise prices. It prints a fresh isolated path. The reviewer does not fit models.
Current run:`'''+str(root)+'''`. Sources,configs,all outcomes/failures,data hashes,
figures and environment/provenance are preserved. Application defaults remain unchanged.
'''
    (OUT/'RESULTS.md').write_text(text)
    (OUT/'RISK_AND_DEFENSIVE.md').write_text(('## Portfolio-specific risk and integrated decisions\n'+text.split('## Portfolio-specific risk and integrated decisions\n',1)[1].split('## Data repair and validity boundaries',1)[0]).rstrip()+'\n')
    (OUT/'E2_VALIDATION.md').write_text((text.split('## Scope and evidence status',1)[0]+'## Scope and evidence status'+text.split('## Scope and evidence status',1)[1].split('## Portfolio-specific risk and integrated decisions',1)[0]).rstrip()+'\n')
    if not (root/'execution_manifest.json').exists():(root/'execution_manifest.json').write_bytes((root/'manifest.json').read_bytes())
    write(root/'review_verification.json',verification);seal(root,'COMPLETE_REVIEWED',verification=verification)
    environment=dict(python=platform.python_version(),platform=platform.platform(),thread_budget=2,
        packages={name:importlib.metadata.version(name) for name in ('numpy','pandas','scipy','scikit-learn','xgboost','matplotlib','streamlit')})
    write(OUT/'REPRODUCIBILITY.json',dict(run=str(root),verification=verification,parent='fe311e0',environment=environment,
        project_records={str(p):sha(p) for p in [Path('PROJECT_STATUS.md'),Path('reports/EXPERIMENT_REGISTER.md')]},
        manifest_sha256=sha(root/'manifest.json'),sources={str(p):sha(p) for p in [*Path('lab').glob('phase4*.py'),Path('tests/test_phase4.py')]},
        reports={str(p):sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='REPRODUCIBILITY.json'}))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args()
    m=json.loads((a.run/'manifest.json').read_text());assert all(sha(a.run/f)==h for f,h in m['artifacts_sha256'].items())
    frozen=json.loads((a.run/'frozen_hashes.json').read_text());assert all(sha(f)==h for f,h in frozen.items())
    v=json.loads((OUT/'verification.json').read_text());assert v['run']==str(a.run)
    report(a.run,v)
