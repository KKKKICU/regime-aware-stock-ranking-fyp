"""Independent replay and individual-feature/period/loss diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .learned_downside import (SOURCE,CONTROL,OUT,HEADS,FEATURES,COMPACT,FIRST,forecast_metrics,
    allocation_exposure,choose_head,selections)
from .exit_replay import RUN,load_events,reconcile_events
from .portfolio_risk import load_schedule,episodes
from .operational_research import membership
from .lambdamart_paths import sha,write


def read(path):
    return pd.read_csv(path,parse_dates=['decision','execution','label_end'],float_precision='round_trip')


def review(root):
    manifest=json.loads((root/'manifest.json').read_text());assert manifest['status']=='COMPLETE'
    assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    frozen=json.loads((root/'frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in frozen.items())
    table=read(root/'panel.csv.gz');prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    members=membership('sp500',prices);_,events=load_events()
    known=table[table.target.notna()]
    for date,g in known.groupby('decision'):
        direct=prices.loc[g.label_end.iloc[0],g.ticker].to_numpy()/prices.loc[g.execution.iloc[0],g.ticker].to_numpy()-1
        np.testing.assert_allclose(direct,g.absolute_return,rtol=0,atol=1e-10)
        np.testing.assert_array_equal(direct<-.1,g.loss_label.astype(bool))
    assert table.loc[table.target.isna(),'loss_label'].isna().all()
    state_checks=[]
    for date,g in table.groupby('decision'):
        names=members.members(date);history=prices.loc[:date]
        available=[s for s in sorted(names) if s in prices]
        h=history[available].tail(200);v=h.to_numpy();good=np.isfinite(v).all(axis=0)&(v>0).all(axis=0)
        breadth=float(np.mean(v[-1,good]>np.mean(v[:,good],axis=0)))
        assert abs(breadth-g.breadth200.iloc[0])<1e-12
        assert int(g.breadth_observed.iloc[0])==int(good.sum())
        assert int(g.breadth_missing.iloc[0])==len(names)-good.sum()
        b=history['.SPX'].tail(253).to_numpy();r=b[-63:]/b[-64:-1]-1
        expected=[b[-1]/b[-64]-1,r.std(ddof=1)*np.sqrt(252),-(b/np.maximum.accumulate(b)-1).min()]
        np.testing.assert_allclose(expected,g[['market_return63','market_vol63','market_drawdown252']].iloc[0],rtol=0,atol=1e-12)
        state_checks.append(dict(decision=date,breadth=breadth,observed=int(good.sum()),missing=int(len(names)-good.sum())))
    val=read(root/'validation_predictions.csv.gz');pred=read(root/'predictions.csv.gz')
    records=json.loads((root/'fit_records.json').read_text());replays=[]
    for record in records:
        cutoff=pd.Timestamp(record['cutoff']);train=table[table.label_end.lt(cutoff)&table.loss_label.notna()].sort_values(['decision','ticker']).reset_index(drop=True)
        assert len(train)==record['rows'] and train.decision.nunique()==record['groups']
        features=record['features'];assert features==FEATURES[record['head']]
        columns=['decision','ticker','label_end','loss_label']+features
        digest=hashlib.sha256(pd.util.hash_pandas_object(train[columns],index=False).to_numpy().tobytes()).hexdigest()
        assert digest==record['training_sha256'];assert str(train.label_end.max())==record['max_label_end']
        assert sha(record['path'])==record['model_sha256'];model=joblib.load(record['path'])
        weights=1/train.groupby('decision').decision.transform('size').to_numpy();weights/=weights.sum()
        mean=np.average(train[features],axis=0,weights=weights)
        variance=np.average((train[features]-mean)**2,axis=0,weights=weights)
        np.testing.assert_allclose(model['scale'].mean_,mean,rtol=0,atol=1e-12)
        np.testing.assert_allclose(model['scale'].var_,variance,rtol=1e-12,atol=1e-12)
        np.testing.assert_allclose(model['logistic'].coef_[0],record['coefficients'],rtol=0,atol=0)
        assert abs(np.average(train.loss_label,weights=weights)-record['prior'])<1e-12
        frame=(val if record['tag'].startswith('validation') else pred)
        frame=frame[frame['head'].eq(record['head'])&frame.tag.eq(record['tag'])]
        joined=frame.merge(table[['decision','ticker']+features],on=['decision','ticker'],validate='one_to_one')
        score=model.predict_proba(joined[features])[:,1]
        error=float(np.max(abs(score-joined.probability)))
        assert error<1e-12
        polluted=joined.assign(loss_label=99.,target=999.,label_end=pd.Timestamp('2099-01-01'))
        np.testing.assert_array_equal(score,model.predict_proba(polluted[features])[:,1])
        replays.append(dict(head=record['head'],tag=record['tag'],rows=len(train),score_rows=len(frame),max_error=error))
    selected_val=read(root/'selected_validation.csv.gz');selected=read(root/'selected_predictions.csv.gz')
    gates=json.loads((root/'annual_gates.json').read_text());gate_checks=[]
    for strategy in gates:
        for year,gate in gates[strategy].items():
            g=selected_val[selected_val.strategy.eq(strategy)&selected_val.validation_year.eq(int(year))&selected_val['head'].isin(HEADS)]
            assert g.label_end.max()<pd.Timestamp(int(year),10,31) if int(year)==2023 else g.label_end.max()<pd.Timestamp(int(year),1,31)
            expected=choose_head(g)
            assert expected==gate
            gate_checks.append(dict(strategy=strategy,year=year,head=gate['head'],active=gate['active'],fixed_exposure=gate['fixed_exposure']))
    # Selected identities must come from frozen ranking outputs, not observed losses.
    val_scores=read(SOURCE/'validation_predictions.csv.gz')
    for strategy in gates:
        base=load_schedule(SOURCE/strategy/'schedule.json');expected_val,expected_outer=selections(table,val_scores,base,strategy)
        a=selected_val[selected_val.strategy.eq(strategy)][['validation_year','decision','ticker']].drop_duplicates().sort_values(['validation_year','decision','ticker']).reset_index(drop=True)
        b=expected_val[['validation_year','decision','ticker']].sort_values(['validation_year','decision','ticker']).reset_index(drop=True)
        pd.testing.assert_frame_equal(a,b,check_dtype=False)
        a=selected[selected.strategy.eq(strategy)][['decision','ticker']].drop_duplicates().sort_values(['decision','ticker']).reset_index(drop=True)
        b=expected_outer.sort_values(['decision','ticker']).reset_index(drop=True);pd.testing.assert_frame_equal(a,b,check_dtype=False)
    decisions=pd.read_csv(root/'allocation_decisions.csv',parse_dates=['decision']);ledger_checks=[];allocation_checks=[];opportunities=[];annual=[]
    for strategy in gates:
        base=load_schedule(SOURCE/strategy/'schedule.json')
        for policy in ['learned','earlier_fixed']:
            folder=root/f'{strategy}_{policy}';schedule=load_schedule(folder/'schedule.json')
            for row,original in zip(schedule[:-1],base[:-1]):
                assert row['top']==original['top'] and row['decision']==original['decision'] and row['execution']==original['execution']
                d=row['decision'];gate=gates[strategy][str(d.year)]
                if gate['active']:
                    q=selected[selected.strategy.eq(strategy)&selected.decision.eq(d)&selected['head'].eq(gate['head'])];assert len(q)==10
                    amount=allocation_exposure(q.probability.mean(),q.prior.iloc[0]) if policy=='learned' else gate['fixed_exposure']
                else:amount=1.
                assert abs(row['variant_weights']['CASH']-(1-amount))<1e-12
                for s in row['top']:assert abs(row['variant_weights'][s]-amount/10)<1e-12
                allocation_checks.append(dict(strategy=strategy,policy=policy,decision=d,exposure=amount))
            for bps in [0,5,10,25]:
                daily=pd.read_csv(folder/f'{bps}bps_daily.csv',index_col=0,parse_dates=True,float_precision='round_trip')
                trades=pd.read_csv(folder/f'{bps}bps_trades.csv',float_precision='round_trip')
                journal=json.loads((folder/f'{bps}bps_events.json').read_text())
                ch=reconcile_events(prices,daily,trades,bps,events,journal);ledger_checks.append(dict(strategy=strategy,policy=policy,bps=bps,**ch))
                assert (daily.cash>=-1e-12).all() and (daily.cash<=daily.equity+1e-12).all()
                if bps==10:
                    previous=daily.equity.shift().fillna(1.)
                    for year,g in daily.groupby(daily.index.year):annual.append(dict(strategy=strategy,policy=policy,year=year,net_return=float(g.equity.iloc[-1]/previous.loc[g.index[0]]-1)))
            # Gross, fixed selected-holdings opportunity at each execution interval.
            for a,b in zip(schedule[:-1],schedule[1:]):
                returns=prices.loc[b['execution'],a['top']]/prices.loc[a['execution'],a['top']]-1
                gross=float(returns.mean());e=1-a['variant_weights']['CASH'];avoided=(e-1)*gross
                opportunities.append(dict(strategy=strategy,policy=policy,decision=a['decision'],start=a['execution'],end=b['execution'],
                    exposure=e,full_equity_gross_return=gross,overlay_gross_return=e*gross,
                    avoided_loss=max(avoided,0.),missed_gain=max(-avoided,0.),cash=e==0,negative_period=gross<0,
                    restored=False))
    opportunity=pd.DataFrame(opportunities).sort_values(['strategy','policy','decision'])
    opportunity['restored']=opportunity.groupby(['strategy','policy']).exposure.diff().gt(1e-12)
    # Forecast and single-feature diagnostics are descriptive; no winner drives a policy.
    metric_rows=[];calibration=[];monthly=[]
    for scope,frame in [('universe',pred),('SP500_L0',selected[selected.strategy.eq('SP500_L0')]),('momentum',selected[selected.strategy.eq('momentum')])]:
        for head,g in frame.groupby('head'):
            metric_rows.append(dict(scope=scope,head=head,period='all',**forecast_metrics(g)))
            for year,yearly in g.groupby(g.decision.dt.year):metric_rows.append(dict(scope=scope,head=head,period=str(year),**forecast_metrics(yearly)))
            for date,group in g.groupby('decision'):monthly.append(dict(scope=scope,head=head,decision=date,**forecast_metrics(group)))
            q=g.dropna(subset=['loss_label']).copy();q['bin']=pd.cut(q.probability,[0,.05,.1,.2,.4,.6,.8,1],include_lowest=True)
            for bin_,group in q.groupby('bin',observed=True):calibration.append(dict(scope=scope,head=head,bin=str(bin_),n=len(group),forecast=float(group.probability.mean()),observed=float(group.loss_label.mean())))
    ic=[]
    for date,g in table.groupby('decision'):
        for feature in COMPACT:
            q=g[[feature,'target','loss_label']].dropna()
            ic.append(dict(decision=date,feature=feature,n=len(q),rank_ic=q[feature].corr(q.target,method='spearman'),
                loss_rank_association=q[feature].corr(q.loss_label,method='spearman') if q.loss_label.nunique()==2 else np.nan,
                phase='outer' if date>=FIRST else 'earlier',year=date.year,
                trend='positive' if g.market_return63.iloc[0]>=0 else 'negative'))
    ic=pd.DataFrame(ic);summaries=[]
    for keys,g in ic.groupby(['phase','feature']):summaries.append(dict(phase=keys[0],feature=keys[1],period='all',months=len(g),mean_rank_ic=g.rank_ic.mean(),positive_ic_fraction=g.rank_ic.gt(0).mean(),mean_loss_association=g.loss_rank_association.mean()))
    for keys,g in ic.groupby(['phase','feature','trend']):summaries.append(dict(phase=keys[0],feature=keys[1],period=keys[2],months=len(g),mean_rank_ic=g.rank_ic.mean(),positive_ic_fraction=g.rank_ic.gt(0).mean(),mean_loss_association=g.loss_rank_association.mean()))
    for keys,g in ic.groupby(['phase','feature','year']):summaries.append(dict(phase=keys[0],feature=keys[1],period=str(keys[2]),months=len(g),mean_rank_ic=g.rank_ic.mean(),positive_ic_fraction=g.rank_ic.gt(0).mean(),mean_loss_association=g.loss_rank_association.mean()))
    # Compare original losses at the same dates, not just two unrelated maxima.
    originals={s:pd.read_csv(SOURCE/s/'10bps_daily.csv',index_col=0,parse_dates=True) for s in gates}
    paired=pd.DataFrame({s:d.net_return for s,d in originals.items()})
    paired['both_negative']=(paired.SP500_L0<0)&(paired.momentum<0)
    path_summary=dict(daily_return_correlation=float(paired.SP500_L0.corr(paired.momentum)),
        both_negative_days=int(paired.both_negative.sum()),lambda_negative_days=int(paired.SP500_L0.lt(0).sum()),
        momentum_negative_days=int(paired.momentum.lt(0).sum()),episodes={s:episodes(d) for s,d in originals.items()})
    for s,info in path_summary['episodes'].items():
        a=pd.Timestamp(info['peak']);b=pd.Timestamp(info['trough'])
        info['same_interval_returns']={t:float(d.at[b,'equity']/d.at[a,'equity']-1) for t,d in originals.items()}
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(metric_rows).to_csv(OUT/'forecast_metrics.csv',index=False);pd.DataFrame(monthly).to_csv(OUT/'monthly_forecasts.csv',index=False)
    # Validation and outer single-feature ranks are audit tables, not policy selectors.
    ranks=[]
    for phase,frame,year_column in [('earlier_validation',val,'validation_year'),('outer',pred,None)]:
        singles=frame[frame['head'].str.startswith('single_')].copy()
        singles['year']=singles[year_column] if year_column else singles.decision.dt.year
        for (year,head),group in singles.groupby(['year','head']):
            ranks.append(dict(phase=phase,year=int(year),feature=head.removeprefix('single_'),**forecast_metrics(group)))
    ranks=pd.DataFrame(ranks);ranks['descriptive_brier_rank']=ranks.groupby(['phase','year']).brier.rank(method='min')
    ranks.to_csv(OUT/'single_feature_year_ranks.csv',index=False)
    aggregate=[]
    for scope in ['SP500_L0','momentum']:
        for head in HEADS:
            g=pd.DataFrame(monthly);g=g[g.scope.eq(scope)&g['head'].eq(head)].sort_values('decision')
            aggregate.append(dict(strategy=scope,head=head,months=len(g),
                fraction_correlation=float(g.mean_probability.corr(g.observed_fraction)),
                fraction_rmse=float(np.sqrt(np.mean((g.mean_probability-g.observed_fraction)**2)))))
    pd.DataFrame(aggregate).to_csv(OUT/'portfolio_fraction_forecasts.csv',index=False)
    pd.DataFrame(calibration).to_csv(OUT/'calibration.csv',index=False);ic.to_csv(OUT/'feature_monthly.csv',index=False)
    pd.DataFrame(summaries).to_csv(OUT/'feature_periods.csv',index=False);opportunity.to_csv(OUT/'cash_opportunities.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False);paired.to_csv(OUT/'original_loss_overlap.csv')
    write(OUT/'original_path_comparison.json',path_summary)
    pd.DataFrame(replays).to_csv(OUT/'model_replays.csv',index=False);pd.DataFrame(state_checks).to_csv(OUT/'breadth_checks.csv',index=False)
    pd.DataFrame(gate_checks).to_csv(OUT/'gate_checks.csv',index=False);pd.DataFrame(allocation_checks).to_csv(OUT/'allocation_checks.csv',index=False)
    comparison=pd.read_csv(root/'comparison.csv');comparison.to_csv(OUT/'comparison.csv',index=False)
    summary=dict(run=str(root),model_replays=len(replays),observed_labels=len(known),unknown_labels=int(table.loss_label.isna().sum()),
        state_checks=len(state_checks),gate_checks=len(gate_checks),allocation_checks=len(allocation_checks),
        complete_ledgers=len(ledger_checks),max_wealth_error=max(r['max_wealth_error'] for r in ledger_checks),
        max_score_error=max(r['max_error'] for r in replays),frozen_files_verified=len(frozen))
    write(OUT/'verification.json',summary)
    (OUT/'figures').mkdir(exist_ok=True);fig,axes=plt.subplots(2,2,figsize=(14,8),sharex='col')
    for col,strategy in enumerate(gates):
        series=[('original',SOURCE/strategy),('fixed50',CONTROL/f'{strategy}_fixed50'),('vol20',CONTROL/f'{strategy}_vol20'),('learned',root/f'{strategy}_learned'),('earlier_fixed',root/f'{strategy}_earlier_fixed')]
        for label,folder in series:
            d=pd.read_csv(folder/'10bps_daily.csv',index_col=0,parse_dates=True)
            axes[0,col].plot(d.index,d.equity,label=label,lw=1.4)
        g=decisions[decisions.strategy.eq(strategy)&decisions.policy.eq('learned')]
        axes[1,col].step(g.decision,100*g.exposure,where='post',label='Decision target equity (%)')
        axes[0,col].set_title(strategy);axes[0,col].set_ylabel('Wealth from 1; 10 bps');axes[0,col].legend(fontsize=8)
        axes[1,col].set_ylabel('Target equity (%)');axes[1,col].set_ylim(-3,103)
        for ax in axes[:,col]:ax.grid(alpha=.2)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'figures/wealth_exposure.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,5));q=ic.pivot(index='decision',columns='feature',values='rank_ic').rolling(12,min_periods=6).mean()
    # Realized IC is unavailable at the original decision; plot when its outcome matures.
    ends=table.groupby('decision').label_end.max()
    q.index=pd.DatetimeIndex(ends.reindex(q.index).to_numpy())
    for feature in COMPACT:ax.plot(q.index,q[feature],label=feature,lw=1.2)
    ax.axhline(0,color='gray',ls='--');ax.set_ylabel('Trailing 12-month mean Rank IC');ax.set_xlabel('Outcome-availability date; retrospective diagnostics');ax.set_title('Individual signals: descriptive, not portfolio switch rules')
    ax.legend(ncol=4,fontsize=8);ax.grid(alpha=.2);fig.tight_layout();fig.savefig(OUT/'figures/feature_time.png',dpi=150);plt.close(fig)
    print(json.dumps(summary,indent=2));print(pd.DataFrame(gate_checks).to_string(index=False));print(comparison[comparison.bps.eq(10)][['strategy','policy','total','cagr','max_drawdown']].to_string(index=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();review(a.run)
