"""Consolidate all registered Phase5 outcomes without selecting a final model."""
from pathlib import Path
import argparse,json,platform,importlib.metadata
import joblib
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase5 import OUT,RUN,P2,COMPACT,REL
from .phase5_sec import at_date,FEATURES
from .phase2_report import markdown
from .phase3_review import monthly_returns
from .lseg import attribution_from_ledger
from .lambdamart_paths import sha,write,metrics

CASE=Path('data/phase5_sec_cases/20261111_source_audit');SAMPLE=Path('data/phase5_sec/20261111T094206482254Z')

def report(root,stress):
    root=Path(root);stress=Path(stress);(OUT/'figures').mkdir(exist_ok=True)
    new=pd.read_csv(root/'comparison.csv');ss=pd.read_csv(stress/'comparison.csv');allrows=pd.concat([new,ss],ignore_index=True)
    allrows.to_csv(OUT/'comparison.csv',index=False);q=allrows.loc[allrows.bps.eq(10)].copy()
    for key in ('total','cagr','annual_vol','max_drawdown','mean_cash_fraction'):q[key]*=100
    ranking=[];importance=[];contribution=[];uncertainty=[];periods={};cohorts=[];annual=[];period_evidence=[];forecast=[]
    for market in ('sp500','ndx'):
        for name in ('relations','centered','native','transfer','P2_RIDGE','frozen_L0','momentum'):
            folder=root/market/'learning'/name;file=folder/'predictions.csv.gz'
            if not file.exists():file=P2/market/name/'predictions.csv.gz'
            if not file.exists():continue
            pred=pd.read_csv(file,parse_dates=['decision','execution','label_end'],float_precision='round_trip');pred['model']=name
            d=metrics(pred);ranking.append(dict(market=market,strategy=name,rank_ic=float(d.rank_ic.mean()),linear_ndcg10=float(d.linear_ndcg10.mean()),exponential_ndcg10=float(d.exponential_ndcg10.mean()),later_best10_capture=float(d.later_best10_capture.mean()),monthly_groups=len(d),unknown_outcomes=int(pred.target.isna().sum())))
            d.to_csv(OUT/f'{market}_{name}_ranking.csv',index=False)
            if name not in ('frozen_L0','momentum'):
                for date,g in pred.groupby('decision'):
                    y=g['fit_target'] if 'fit_target' in g else g.target;known=y.notna();observed=y.loc[known].to_numpy();v=g.loc[known,'prediction'].to_numpy()
                    ids=g.model_id.unique();assert len(ids)==1;prior=joblib.load(ids[0])['mean']
                    forecast.append(dict(market=market,strategy=name,decision=date,rows=int(known.sum()),mse=float(np.mean((v-observed)**2)),prior_mse=float(np.mean((prior-observed)**2)),
                        target='stock-minus-NDX' if name=='native' else 'cross-section-centered stock-minus-SPX' if name=='centered' else 'stock-minus-SPX',interpretation='evaluate own declared learning target;different targets not common-MSE comparison'))
            if (folder/'fit_records.json').exists():
                for fit in json.loads((folder/'fit_records.json').read_text()):
                    if fit['kind']!='outer':continue
                    model=joblib.load(fit['path'])
                    for f,v in zip(fit['features'],model['model'].coef_*model['sd']):importance.append(dict(market=market,strategy=name,cutoff=fit['cutoff'],feature=f,standardized_target_unit_coefficient=float(v)))
            if name=='transfer':
                tr=pd.read_csv(root/market/'transfer_training_panel.csv.gz');cohorts.append(dict(market=market,training_unique=len(set(tr.ticker)),test_unique=pred.ticker.nunique(),issuer_overlap=len(set(tr.ticker)&set(pred.ticker)),interpretation='not unseen-company generalization;no contemporaneous Nasdaq member in training rows'))
        for scope in ('financial','allocation','online'):
            for folder in sorted((root/market/scope).glob('*')):
                if not folder.is_dir():continue
                daily=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True);trades=pd.read_csv(folder/'10bps_trades.csv',parse_dates=['date'])
                base=json.loads((folder/'base_schedule.json').read_text())
                for x in base:
                    for k in ('decision','execution'):x[k]=pd.Timestamp(x[k])
                pp=pd.DataFrame(monthly_returns(daily,trades,base));pr=pp.set_index('end').net_return;periods[market,scope,folder.name]=pr
                order=trades.set_index('date');profits=[]
                for record in pp.to_dict('records'):
                    capital=float(order.loc[record['start'],'pre_equity']);profit=capital*record['net_return'];profits.append(profit)
                    period_evidence.append(dict(market=market,scope=scope,strategy=folder.name,**record,capital=capital,wealth_profit=profit))
                assert abs(sum(profits)-(daily.equity.iloc[-1]-1))<1e-9
                previous=daily.equity.shift(1).fillna(1.)
                for year,g in daily.groupby(daily.index.year):annual.append(dict(market=market,scope=scope,strategy=folder.name,year=int(year),start=str(g.index[0].date()),end=str(g.index[-1].date()),net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)))
                att,summary=attribution_from_ledger(daily);att.to_csv(OUT/f'{market}_{scope}_{folder.name}_attribution.csv')
                stock=att.drop(['CASH','COST'],errors='ignore').wealth_contribution;positive=stock[stock>0].sort_values(ascending=False)
                for n in (1,5,10):contribution.append(dict(market=market,scope=scope,strategy=folder.name,top=n,names=';'.join(positive.head(n).index),positive_profit_share=float(positive.head(n).sum()/positive.sum()),net_gain_share=float(positive.head(n).sum()/summary['net_gain'])))
    pd.DataFrame(forecast).to_csv(OUT/'forecast_errors.csv',index=False)
    pd.DataFrame(forecast).groupby(['market','strategy','target'])[['mse','prior_mse']].mean().reset_index().to_csv(OUT/'forecast_error_summary.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False);pd.DataFrame(period_evidence).to_csv(OUT/'period_returns.csv',index=False)
    pd.DataFrame(ranking).to_csv(OUT/'ranking_comparison.csv',index=False);pd.DataFrame(importance).to_csv(OUT/'feature_coefficients.csv',index=False);pd.DataFrame(contribution).to_csv(OUT/'concentration.csv',index=False);pd.DataFrame(cohorts).to_csv(OUT/'transfer_overlap.csv',index=False)
    pairs=[]
    for (market,scope,name),v in periods.items():
        control='P2_RIDGE' if scope=='financial' else name.split('_capped_erc')[0].split('_factor3')[0].split('_full_lw')[0] if scope=='allocation' else 'static_mix'
        key=(market,'financial',control) if scope=='allocation' else (market,scope,control)
        if key not in periods or name==control:continue
        a,b=v.align(periods[key],join='inner');delta=(a-b).to_numpy();rng=np.random.default_rng(42);n=len(delta);k=int(np.ceil(n/3));starts=rng.integers(0,n,size=(1000,k));idx=((starts[:,:,None]+np.arange(3))%n).reshape(1000,-1)[:,:n];boot=delta[idx].mean(axis=1)
        uncertainty.append(dict(market=market,scope=scope,strategy=name,control=control,periods=n,mean_monthly_difference=float(delta.mean()),ci_low=float(np.quantile(boot,.025)),ci_high=float(np.quantile(boot,.975)),block_length=3,seed=42,status='descriptive repeated-history paired interval;not selection-adjusted'))
    pd.DataFrame(uncertainty).to_csv(OUT/'paired_uncertainty.csv',index=False)
    # Add inherited simple risk controls, keeping experiment scope visible.
    old=pd.read_csv('artifacts/phase3/20261108T135314297444Z/comparison.csv');old=old.loc[old.bps.eq(10)&old.scope.eq('recent')&old.strategy.isin(['frozen_L0_fixed50','momentum_fixed50'])]
    oldstress=pd.read_csv('artifacts/phase3_followup/20261108T140215672528Z/comparison.csv');oldstress=oldstress.loc[oldstress.bps.eq(10)&oldstress.strategy.eq('momentum_fixed50')]
    controls=pd.concat([old,oldstress],ignore_index=True);controls.to_csv(OUT/'inherited_fixed50_controls.csv',index=False)
    for col in ('total','cagr','annual_vol','max_drawdown'):controls[col]*=100
    caseaudit=json.loads((CASE/'case_audit.json').read_text());sample=pd.read_csv(SAMPLE/'registered_sample.csv');sourcecases=[]
    for name in ('apple','splunk','alphabet'):
        facts=pd.read_csv(CASE/f'{name}_annual_facts.csv.gz',parse_dates=['end','available'])
        for date in pd.date_range('2016-01-31','2026-09-30',freq='ME'):
            values,evidence=at_date(facts,date);sourcecases.append(dict(issuer=name,decision=date,**values,**evidence))
    sourcecases=pd.DataFrame(sourcecases);sourcecases.to_csv(OUT/'issuer_asof_features.csv',index=False)
    # Registered financial-case ledger, including blocked source-dependent hypotheses.
    register=allrows.copy();register['hypothesis']=register.apply(lambda r:'B1' if r.strategy=='native' else 'B2' if r.strategy=='centered' else 'C1' if r.strategy=='relations' else 'C2' if r.strategy=='transfer' else 'E1' if 'capped_erc' in r.strategy else 'E2' if any(x in r.strategy for x in ('factor3','full_lw')) else 'D1' if r.scope=='online' else 'CONTROL',axis=1)
    register['case_id']=register.apply(lambda r:f"P5/{r.market}/{r.scope}/{r.strategy}/{int(r.bps)}",axis=1);register['run']=register.scope.map(lambda x:str(stress) if x=='stress2022' else str(root));register['seed']=42
    register['configuration']='registered plan plus per-case schedules/weight evidence and per-learner fit records'
    register['features']=register.strategy.map(lambda name:';'.join(COMPACT+REL) if name=='relations' else ';'.join(COMPACT) if name in ['centered','native','transfer','P2_RIDGE'] else 'frozen expert/signal selections;no new supervised inputs')
    register['target']=register.strategy.map(lambda name:'stock-minus-NDX' if name=='native' else 'within-month-centered stock-minus-SPX' if name=='centered' else 'stock-minus-SPX' if name in ['relations','transfer','P2_RIDGE'] else 'no new stock target')
    register['model_artifacts']=register.apply(lambda r:str(root/r.market/'learning'/r.strategy/'fit_records.json') if r.strategy in ['relations','centered','native','transfer'] else 'frozen upstream records or risk/expert decision evidence',axis=1)
    register['plan_sha256']=sha(OUT/'PLAN.md');register['price_sha256']=sha(RUN/'price_close_panel.csv.gz');register['return_convention']='LSEG PriceClose plus canonical events,not certified totalreturn';register['decision']='KEEP exploratory comparison;no promotion'
    blocked=pd.DataFrame([dict(case_id='P5/'+x,hypothesis=x,strategy='SEC_annual_'+model,status='BLOCKED_BEFORE_FIT',error='official ticker/CIK mapping403;registered sample identity/coverage gate not passed',run=str(SAMPLE),decision='DEPENDENT_ON_DATA') for x,model in [('A1','Ridge'),('A2','LambdaMART')]])
    pd.concat([register,blocked],ignore_index=True).to_csv(OUT/'EXPERIMENT_REGISTER.csv',index=False)
    inventory=[('A1/A2','Annual fundamentals','Promising but dependent on missing data','Actual three-issuer facts;sample mapping403;nofundamentals backtest'),('A_macro','Vintage macro','Promising but dependent on missing data','FREDAPI400 missingkey;no revisedseries substituted'),('B1','Native benchmark regression','Executed','Same candidates/features;rankgrade invariance verified'),('B2','Within-month centered target','Executed','Training labels only;not futureinput'),('C1','Latent relationship predictors','Executed','Past126returns;rotation-invariant4features'),('C2','Cross-universe training','Executed','Exclude contemporaneous Nasdaq rows fromSP training'),('D1','Online capital among experts','Executed','12maturedperiods;staticmix andindividualcontrols'),('E1','Capped ERC','Executed','Convexriskbudget thenboundedprojection;notexactparityaftercap'),('E2','Factor covariance','Executed','Fixed3factors;fullLW matchedriskestimatorcontrol'),('Prior','Buffers/TopK/ES/regime grids','Already adequately tested','Do notrepeat withoutnewhypothesis'),('Deep','Transformers/RL/graphnets','Weakly justified','Insufficientindependentperiods;no newrepresentation justification'),('News','Broad sentiment','Promising but dependent on missing data','No historicalidentity/timestamp/coveragepanel'),('A3','Growth maturity','Partially feasible','As-ofannual trajectories only;no priceceiling/businesslimit inference')]
    inv=pd.DataFrame(inventory,columns=['id','candidate','classification','evidence']);inv.to_csv(OUT/'CANDIDATE_INVENTORY.csv',index=False)
    # Authentic figures; no synthetic curves or interpolated missing source values.
    for market in ('sp500','ndx'):
        fig,ax=plt.subplots(2,1,figsize=(10,7),sharex=True)
        names=['P2_RIDGE','relations','centered','momentum']+(['native','transfer'] if market=='ndx' else [])
        for name in names:
            d=pd.read_csv(root/market/'financial'/name/'10bps_daily.csv',index_col=0,parse_dates=True);ax[0].plot(d.index,d.equity,label=name);ax[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
        ax[0].set_title(f'{market}: price-derived learning pilots,10bps');ax[0].set_ylabel('Wealth');ax[1].set_ylabel('Drawdown');ax[0].legend(ncol=3,fontsize=8);fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_learning.png',dpi=140);plt.close(fig)
        fig,ax=plt.subplots(2,1,figsize=(10,7),sharex=True)
        for name in ('static_mix','online_mix','momentum','momentum_fixed50'):
            d=pd.read_csv(root/market/'online'/name/'10bps_daily.csv',index_col=0,parse_dates=True);ax[0].plot(d.index,d.equity,label=name);ax[1].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
        ax[0].set_title(f'{market}:22matched later holdings,aggregate net trades,10bps');ax[0].legend(fontsize=8);ax[0].set_ylabel('Wealth');ax[1].set_ylabel('Drawdown');fig.tight_layout();fig.savefig(OUT/'figures'/f'{market}_online.png',dpi=140);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for market,ax in zip(('sp500','ndx'),axes):
        z=q.loc[q.market.eq(market)&q.scope.eq('allocation')&q.strategy.str.startswith('frozen_L0')].copy()
        eq=q.loc[q.market.eq(market)&q.scope.eq('financial')&q.strategy.eq('frozen_L0')].copy();eq['strategy']='frozen_L0_equal'
        original=pd.read_csv('artifacts/phase3/20261108T135314297444Z/comparison.csv');original=original.loc[original.market.eq(market)&original.bps.eq(10)&original.strategy.eq('frozen_L0_E2_semivariance')].copy();original['max_drawdown']*=100;original['cagr']*=100;original['strategy']='frozen_L0_original_E2'
        z=pd.concat([z,eq,original],ignore_index=True);ax.scatter(-z.max_drawdown,z.cagr);ax.margins(x=.25,y=.2)
        for r in z.itertuples():ax.annotate(r.strategy.replace('frozen_L0_',''),(-r.max_drawdown,r.cagr),fontsize=8)
        ax.set(title=market,xlabel='Maximum drawdown magnitude (%)',ylabel='CAGR (%)')
    fig.suptitle('Allocation sensitivity on identical LambdaMART selections;10bps');fig.tight_layout();fig.savefig(OUT/'figures/allocation_tradeoffs.png',dpi=140);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,4))
    for market in ('sp500','ndx'):
        z=pd.DataFrame(ranking).loc[lambda x:x.market.eq(market)].set_index('strategy');ax.plot(z.index,z.rank_ic,marker='o',label=market)
    ax.axhline(0,color='gray',lw=.7);ax.set(ylabel='Mean monthly Rank IC',title='Common original target diagnostics;35inspected monthly groups');ax.legend();fig.tight_layout();fig.savefig(OUT/'figures/ranking.png',dpi=140);plt.close(fig)
    imp=pd.DataFrame(importance);z=imp.loc[imp.strategy.eq('relations')].groupby(['market','feature']).standardized_target_unit_coefficient.apply(lambda x:x.abs().mean()).unstack(0)
    ax=z.plot.barh(figsize=(9,6),title='Relation-model absolute standardized coefficients;associational');ax.set_xlabel('Mean absolute target-unit coefficient');plt.tight_layout();plt.savefig(OUT/'figures/coefficients.png',dpi=140);plt.close()
    fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True)
    for name,g in sourcecases.groupby('issuer'):
        axes[0].plot(g.decision,g.annual_revenue_growth,label=name);axes[1].plot(g.decision,g.annual_net_margin,label=name)
    axes[0].set(title='SEC annual facts known by date;source cases only,no investment results',ylabel='Annual revenue growth');axes[1].set_ylabel('Annual net margin');axes[0].legend();fig.tight_layout();fig.savefig(OUT/'figures/sec_asof_trajectories.png',dpi=140);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));z=sample.assign(dead=sample.ric.str.contains('\\^')).groupby(['market','dead']).size().unstack(fill_value=0);z.plot.bar(stacked=True,ax=ax);ax.set(title='Registered source sample;all mappings blocked before integration',ylabel='Requested issuer/RIC records');ax.legend(['No dead suffix','Dead suffix']);fig.tight_layout();fig.savefig(OUT/'figures/source_sample.png',dpi=140);plt.close(fig)
    cols=['market','scope','strategy','total','cagr','annual_vol','max_drawdown','sharpe_zero_rf','sum_gross_turnover']
    verification=json.loads((OUT/'verification.json').read_text())
    text='''# Phase 5 — autonomous exploratory research,2026-11-11

## Status and scope

Seven distinct registered hypotheses executed;two fundamental-model hypotheses remain
BLOCKED_BEFORE_FIT. Main108financial cost cases and24stress cases complete. No model,
source history,app default orofficialIR replaced. Sources/primary literature/candidates
were reviewed before outcomes;allsettings registered. No finalmodel/architecture is
selected. All stock history remains exploratory and repeatedly inspected.

## New source information,not a fabricated feature experiment

Actual SEC endpoints returned200for Apple facts andSplunk/Alphabet/Signature submissions.
Annual parser inspected240Apple,122Splunk,141Alphabet selected fact rows;Signature has
zero usable annual facts in these responses. These are facts acrossfields/accessions,
not thatmany fiscalyears. Example asof2020-12-31:Apple annual revenuegrowth5.51%,margin20.91%;
Splunk revenuegrowth30.83%but no accepted NetIncomeLoss margin underour strict tag rule.
Missing is not evidence ofzero profitability. Alphabet issuerhistory starts2016here;
no invented Google-toAlphabet permanentidentity mapping isbackfilled.

The public bulk ticker/CIK mapping request returned403. It was not retried via proxies,
host substitutions orscraping current survivors. The64record first-snapshot sample
(including dead/renamed cases) was registered before mapping success. Its mapping gate
failed;therefore no broad SEC stock-month panel andNO fundamental ML improvement claim.
FRED vintage endpoints returned400requiring anAPIkey;no current revisedmacro history
was substituted. Two new providerfamilies only. Data/API availability is not the same
as a usable historical security-level dataset. See DATA_FEASIBILITY.md andsourcearchives.

## Main learning comparisons

Nov1,2023–Oct1,2026,35holdings,equalTop10,nextclose,10bps. Return/CAGR/vol/DD columns are
percentages. LSEGPriceClose+canonical events;dividends omitted,share adjustment basis
provisional. These are not certified totalreturns orcomparison with aninvestable fund.

'''+markdown(q.loc[q.scope.eq('financial'),cols])+'''

Relationfeatures raise Nasdaq Ridge CAGR38.31→46.00%,but reduceS&P39.86→29.64%.
They do not beat momentum57.18%S&P/54.70%Nasdaq. PCA describes common variation,not
causal business peers ornew fundamental information. The numerical relationship panel
is useful;actionable/durable predictive relationships are not established.

Centering the target gives28.47%S&P/40.60%Nasdaq;nativeNDX-relative regression37.16%
versus SPX-relative38.31%. Changing the benchmark doesnot improve ordering by definition:
five andten relevance grades are EXACTLY invariant onall116supported Nasdaq groups.
Thus fitting a differently named LambdaMART onidentical grades would be a duplicate
experiment. A common month shift can change a pooled regression,so its test isdistinct.

Training on earlier S&P-ex-Nasdaq rows transfers poorly:Nasdaq CAGR23.64%versus38.31%
native-trained Ridge. Historical issuer overlap is documented,so this is not an
unseen-company orindependent-market claim. Market-level changes and residual feature
relationships neednot transfer. More data froma different population is not automatically
better. Modelmetrics all use common original labels;native target isnever silently
substituted into older results.

'''+markdown(pd.DataFrame(ranking))+'''

## Portfolio risk and2022 transfer

'''+markdown(q.loc[q.scope.isin(['allocation','stress2022']),cols])+'''

Three-factor covariance helps Nasdaq L0:46.24%CAGR/28.65%DD versus equal40.39%/40.78%,
but S&P22.15%/33.18%versus25.71%/33.50%. Nasdaq fullLW44.11%/28.80%shows muchofthe
improvement is allocation itself,not uniquely a latent-factor discovery. OriginalE2
Nasdaq48.18%/30.70%remains a separate comparator,not replaced. Neither dominates all
risk/return dimensions. CappedERC isexact parity only BEFORE projection;postcap budgets
andindividual riskshares are saved. No statement thatweightconcentration mustfall.

In2022Nasdaq,factor sizing reducesloss35.60→26.09%,but fixed50loses18.98%. InS&P,
fullmomentum+1.69%becomes−3.38%factor/−6.82%fullLW;ERC+0.11%. Lower maximumloss isnot
learned crash prediction. New riskestimators are not perfectly matched onfuturevolatility;
fixed50andoldcontrols help expose return/exposure trade-offs,not prove causalalpha.

'''+markdown(controls[['market','scope','strategy','total','cagr','annual_vol','max_drawdown']])+'''

Broad-market gates can miss concentrated stock-specific losses:the marketindexand
actualselectedbasket aredifferent exposures. Thisphase records relationship common-
variance share andselectedportfolio riskbudgets;it doesnot infer that the nextloss was
predictable. Phase4persistent alarms,ES costs andmissedrecoveries remain relevant;
we didnot repeat those grids orcall a different allocation a crashforecast.

## Earlier-only adaptive strategy capital

'''+markdown(q.loc[q.scope.eq('online'),cols])+'''

These22matched holdings startafter12MATUREDexpertfeedback periods;freshcapital1for
ALLarms. They are not the35period results. Onlinemix42.33%S&P/53.72%Nasdaq CAGR trails
staticmix42.54%/54.57%. All decisions useearlier10bps expertreturns;the actualportfolio
pays its owncosts onaggregate nettrades. Mixedportfolios canhold upto30stocks;this is
capitalallocation,not a claim animprovedTop10ranker. No exposure/crashprediction layer.
Staticdiversification,not learned timing,accounts forany improvement overindividual
weaker experts. The strongest isolatedmomentum remains competitive orbetter onreturn.

## Concentration,uncertainty andnegative findings

Alltop1/5/10positive andnet-gain contribution shares,names,pairedmonthly comparisons,
calendar variation,costs,drawdown recovery andriskcontributions are saved. Net-gain
shares canexceed100%whenotherpositions lose;no counterfactualstock deletion orcompounding
error. Paired1000resample circularblock intervals(length3,seed42)are descriptive,not
selection-adjusted orindependentconfirmation. Only35recent/12stress/22adaptiveperiods,
relatedstocks,sharedmarkets andmany previous experimentslimitstrongconclusions.

No missing stock price was filled,new sourceyield invented,missingexit priced atzero,
price universefiltered forfutureoutcomes,orfailedperiod skipped. The existing BIIB
longer2022–23 valuation block isnot repaired. No L0stress backcast isfabricated. Source
403/400,strict taxonomy gaps andpartialidentity coverage remain explicit. New historical
filings do not create anuntouched evaluationwindow. Passingtests/replays supports
implementation correctness,not investment skill.

## Validation andresources

'''+json.dumps(verification,indent=2)+'''

All96saved fits independently reproduce weightednormal-equation coefficients and
trainingfingerprints;all96predictiongroups reproduce. PCA usesrunnerSVD andindependent
Gram eigenreview.492allocationchecks includePSD,bounds andoptimality.132share/cash/cost/
eventledgers and3600orderchecks reconcile;44expertbudgets respect strictmaturity.
All6stress equalweight controls match prior savedpaths. Originalupstream hashes pass.
Latestfullsuite count/log:tests.log. TwoCPUthreads,no installed packages;actualfitRSS,
fitseconds andparameter/modelhashes remain in fitrecords. ModelpeakRSS isprocess-level,
not whole-machine measurement. Sourcecases/rawresponses are~14MB,not a newfullmarketdata
warehouse. Report-import,calendar-range andNaN-metadata export attempts are preserved;
allwere sourceaudit/reporting issues,not unexplained financial outcome replacements.

## Research opportunities,not finalisation

Mostworthwhile:obtain a dated historical issuer mapping for the registered source sample;
then test annual information with matched missingness-only controls using thesame model.
A newdata sourcewould address anunansweredinformation hypothesis,not guarantee return.
Relationship/covariance studies merit frozen tracking acrossnewreconciled outcomes,
with transfer instability andcosts retained. Keep targetbenchmark invariance as a
methodological finding;avoid duplicate rankertraining underconstantmonthly targetshifts.

Do not repeat largerTopK,buffer/regime/ES grids,deepmodels orhyperparameter hunts to
chase inspectedreturns. Do notselect a finalmodel orrewrite officialobjectives here.
The evidence keeps comparative ranking/risk decision-support research feasible,while
leaving a fundamentals extension anopen,data-dependent opportunity. A majorpivot is
neither mandated norruledout;its feasibility must beassessed onactualnewdata andscope,
not whetherthisphase's bestbacktestlooks attractive. IR deviations(PCA,ERC,onlineunion
portfolio,newtargets,andfuturefundamentals)mustremain documented proposals until the
finalacademicdesign isagreed.

## Reproduction

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_sec audit-cases data/phase5_sec_cases/20261111_source_audit
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5 run
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_stress
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_review MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_report MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m lab.phase5_diagnostics MAIN_RUN STRESS_RUN
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 .venv/bin/python -m unittest discover -s tests
.venv/bin/python -m streamlit run app.py
```

Runners create new isolated paths. ReplaceMAIN_RUN/STRESS_RUN with printed paths.
Currentverified paths:'''+str(root)+''' and '''+str(stress)+'''. Sourceacquisition isoptional;
`phase5_sec acquire` archives anew boundedofficialrequest andmayremain403blocked.
No credentials,livefeeds,scheduledautomation orrealmoneytrading areintroduced.
'''
    (OUT/'RESULTS.md').write_text(text.rstrip()+'\n')
    source_text='''# Phase5 data feasibility — actual access versus documentation

Two providerfamilies:SEC EDGAR andFederalReserveFRED/ALFRED. Actualresponse URLs,status,
bytes,timestamps andhashes: sources/access.json anddata/phase5_sec*/downloads*.json.

SEC publiccompanyfacts/submissions succeed foridentifiedcases. Financialcoverage from
acceptedselectedannual facts:Apple2009–2026,Splunk2013–2023,Alphabet2016–2026;Signature
zero usableannualfacts. Differentfiscalyears,USDonly,annual330–400dayflows,no quarterly
synthesis;instantassets/liabilities matchyearend. Fourinformationfeatures derived only
from earliermatchedaccessions. Form10-K/A allowed;lateramendments excluded until known.
Availability ismax(filingday,acceptanceday)+two completeXNYSsessions,not assumedintraday
UTC/ETexactclock. Missingacceptance records areexcluded. Fact/submissiondate conflicts,
conflicting samekeyvalues andmissingtags arequarantined/missing,not silentlyfilled.

Theofficialticker-mapURL returned403,so the64record predefined first-snapshot sample
hasNOaccepted universe-level CIKjoin inthisrun. Sampleincludesdead/renamedRICs;nofilter
bycurrentticker success orfuturepriceavailability. Threeissuer cases are NOT a substitute
survivor investmentuniverse. Whole-universe usablefundamental stock-month coverage is
NOTESTABLISHED,notclaimedzeroactualsourcecoverage. No fundamentals modelwasfitted.
Name-supported mappings inreusablecode are research-only,not certifiedpermanent IDs;
fullsecurity/issuer/date reconciliation remains aprerequisite.

FRED vintage observations/vintagedates both returned400becauseAPIkeymissing. Key/terms
were notinvented,no paidservice oraccount setup,no revisedhistory substituted. Historical
LSEGfundamentals productaccess isDOCUMENTATIONONLY;suppliedsevenworkbooks contain no
annualfinancialstatementdata. No universityentitlement wasassumed. Treasuryyieldquotes
are not realizedcashreturns. No macrofeatures integrated.

SECdataarepubliclyaccessible withoutAPIkey,subject tofairaccess. That doesnotautomatically
license allunderlyingfilingcontent for unrestricted redistribution. ExistingLSEGexports
remain subject touniversity/providerpermissions. Source/rawarchives supportlocalacademic
audit;no publication/deployment oflicensedmarketdata performed. CPU2threads,smallserial
case downloads;the blocked fullsample avoids anunboundeduniverse crawl.

Sourcegate statuses:A1/A2BLOCKED_BEFORE_FIT;issuer-level annualpreprocessingEXECUTED;
FREDmacroBLOCKED_KEY. Pipeline/publication/identity/unit tests andsourcecases are real.
To proceed:valid dated issuer mapping for the preregistered sample,actual availability
coverage thenearlier-only source normalization/missingness controls,not currentratios
or newestcompany facts assignedbackward. Valuation/per-sharedata specificallydeferred
because historicalshare-unit/corporate-action conventions areunverified.
'''
    (OUT/'DATA_FEASIBILITY.md').write_text(source_text.rstrip()+'\n')
    exploration='''# Phase5 research exploration

Candidate inventory andclassification follow;each executablehypothesis isregistered in
PLAN.md. Existingreassessment/IR andPhase2–4 evidence were inspected. Sevennewdistinct
questions wereexecuted,not anexhaustivemodelsearch;cost/universe/window replicas are not
independentdiscoveries. A1/A2remainblocked. No finalarchitecture/model isselected.

'''+markdown(inv)+'''

## Literature interpretation

- [Gu,Kelly,Xiu](https://www.nber.org/papers/w25398):characteristic/context information
  motivates new inputs;their broadasset-pricing results are notperformancepromises here.
- [SECAPI](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
  and[ALFRED](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html):documented
  availability is distinct fromour actual mapping/key gates andpublic-release times.
- [Statisticalriskfactors](https://www.nber.org/system/files/working_papers/w6098/w6098.pdf):
  covariance structure canmatter evenwithoutreturnprediction;fixed3PCA isourspecified
  estimator,not an exactpaperreplication orassertion ofthreeeconomiccauses.
- [Spinu convexriskbudgeting](https://optimization-online.org/wp-content/uploads/2013/10/4089.pdf)
  and[MOSEK derivation](https://docs.mosek.com/portfolio-cookbook/risk_parity.html):motivate
  equalrisk budgets;ourboxprojection isexplicitlycappedERC,not exactconstrainedriskparity.
- [Helmboldetal](https://www.schapire.net/papers/HelmboldScSiWa98.pdf) and
  [Cover](https://isl.stanford.edu/~cover/papers/universal_portfolios.pdf):past-onlycapital
  adaptation motivatesD1,butrolling12expertlogwealthweights/aggregatecosts is aproject
  adaptation,not theiralgorithmor asymptoticguarantee transplanted to22observations.

Officialdocumentation/abstracts were consulted;no claim ofreading every fullpaper or
replicatingtheirpublishednumbers. Newhypotheses must have ownregisteredcontrols.
Returnclassification/downside/risknormalizedtargets andmomentumanchor corrections have
alreadybeen studied;they were not relabelled asnewPhase5models. New sequence/NLP/graph
complexity lacks botha justifiedinformationrepresentation andindependentperiod count.

## Learning formulations

Existingcontinuousrelative regression usesMSE;native/centeredlabel variants keepit while
altering commonmonthcomponent. Monthlyrankers useNDCGgrades andtheirbenchmark invariance
isverified. Prior probability-outperformance useslogloss/AUC/calibration;prior downside
labels andrisknormalizedtargets remaincomparators,not freshresults. PCAinputs change
representation,not loss;transferchanges trainingpopulation. E1/E2 usecovariance/risk
objectives,no stock-return prediction. D1 learnscapitalpreferences frommaturedexpert
returns,notfuturestates. Decisions andevaluations areseparateforranking,weights,exposure
anddefensiveassets. DefensiveETFstudy remainsPhase4;not repeated asnewinformation.
'''
    (OUT/'RESEARCH_EXPLORATION.md').write_text(exploration.rstrip()+'\n')
    write(OUT/'REPRODUCIBILITY.json',dict(run=str(root),stress=str(stress),parent='8fb0624',verification=verification,
        environment=dict(python=platform.python_version(),packages={x:importlib.metadata.version(x) for x in ['numpy','pandas','scipy','scikit-learn','xgboost','matplotlib']},cpu_threads=2),
        sources={str(p):sha(p) for p in [*Path('lab').glob('phase5*.py'),Path('tests/test_phase5.py')]},
        raw_sources={str(p):sha(p) for folder in [CASE,SAMPLE,OUT/'sources'] for p in folder.rglob('*') if p.is_file()},
        manifests={str(p):sha(p) for p in [root/'manifest.json',stress/'manifest.json']},
        inherited_report_inputs={str(p):sha(p) for p in [Path('artifacts/phase3/20261108T135314297444Z/comparison.csv'),Path('artifacts/phase3_followup/20261108T140215672528Z/comparison.csv')]},
        project_records={str(p):sha(p) for p in [Path('PROJECT_STATUS.md'),Path('reports/EXPERIMENT_REGISTER.md')]},
        reports={str(p):sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='REPRODUCIBILITY.json'}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('stress',type=Path);a=p.parse_args();report(a.run,a.stress)
