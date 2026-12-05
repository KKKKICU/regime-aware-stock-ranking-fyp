"""Independent full-timeline native replay, trade checks and continuous wealth analysis."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import xgboost as xgb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .full_timeline import CELLS,COMBINED,ANCHOR,eligibility
from .lambdamart_paths import COMPACT,sha,write
from .exit_replay import RUN
from .forensic import wealth_periods

ROOT=Path('artifacts/full_timeline/20261102T071827859828Z')
INITIAL=Path('artifacts/full_timeline/20261102T071521919191Z')
OUT=Path('reports/full_timeline')


def run():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    assert manifest['status']=='COMPLETE_WITH_BLOCKED_PORTFOLIOS'
    assert all(sha(ROOT/p)==h for p,h in manifest['artifacts_sha256'].items())
    frozen=json.loads((ROOT/'frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in frozen.items())
    table=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    coverage,first=eligibility(table)
    assert first==pd.Timestamp('2023-10-31') and coverage.feasible.sum()==35
    intervals=pd.read_csv(RUN/'ndx/observed_membership_intervals.csv',parse_dates=['join','leave'])
    replay=[];checks=[];annual=[];periods=[];concentration=[];reconciliation=[]
    deterministic=[]
    for spec in CELLS:
        path=ROOT/spec['id']
        pred=pd.read_csv(path/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
        assert pred.decision.nunique()==35
        old=pd.read_csv(spec['source']/'predictions.csv.gz',parse_dates=['decision'])
        old=old.loc[old.model.eq(spec['old_id'])].sort_values(['decision','ticker'])
        overlap=pred.loc[pred.decision.ge(old.decision.min())].sort_values(['decision','ticker'])
        assert list(zip(old.decision,old.ticker))==list(zip(overlap.decision,overlap.ticker))
        np.testing.assert_array_equal(old.prediction,overlap.prediction)
        records=json.loads((path/'fit_records.json').read_text())
        if spec['stopping']:
            choice=json.loads((path/'annual_rounds.json').read_text())['2023']
            curve=json.loads((path/'initial_stopping_curves.json').read_text())
            selector=xgb.XGBRanker();selector.load_model(choice['path'])
            assert sha(choice['path'])==choice['model_sha256']
            assert selector.best_iteration+1==choice['selected_rounds']==1+int(np.argmax(curve['validation_1']['ndcg@10']))
            assert choice['inner_groups']>=60 and choice['stopping_groups']==6
            assert pd.Timestamp(choice['inner_max_label_end'])<pd.Timestamp(choice['stopping_start'])
            assert pd.Timestamp(choice['stopping_max_label_end'])<pd.Timestamp(choice['outer_validation_start'])
        for record in records:
            assert sha(record['path'])==record['model_sha256']
            assert pd.Timestamp(record['max_label_end'])<pd.Timestamp(record['cutoff'])
            model=xgb.XGBRanker();model.load_model(record['path'])
            assert model.get_booster().num_boosted_rounds()==record['selected_rounds']
            group=pred.loc[pred.model_id.eq(record['tag'])]
            if not len(group):continue
            assert pd.to_datetime(group.max_training_label_end).lt(pd.to_datetime(group.fit_cutoff)).all()
            assert pd.to_datetime(group.fit_cutoff).le(group.decision).all()
            actual=model.predict(group[COMPACT])
            error=float(np.max(np.abs(actual-group.prediction)))
            assert error<1e-7
            replay.append(dict(model=spec['id'],tag=record['tag'],reused=record['reused'],
                rows=len(group),rounds=record['selected_rounds'],max_score_error=error))
        for model_path in (path/'models').glob('*.json'):
            previous=INITIAL/spec['id']/'models'/model_path.name
            assert sha(model_path)==sha(previous)
            deterministic.append(str(model_path))
        for bps in (0,5,10,25):
            trades=pd.read_csv(ROOT/f'matched_{spec["id"]}'/f'{bps}bps_trades.csv',parse_dates=['decision'])
            assert len(trades)==35 and abs(trades.pre_equity.iloc[0]-1)<1e-12
            for trade in trades.itertuples():
                q=pred.loc[pred.decision.eq(trade.decision)]
                expected=set(q.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                weights=json.loads(trade.target_weights)
                active=set(intervals.loc[intervals['join'].le(trade.decision)&
                    (intervals.leave.isna()|intervals.leave.gt(trade.decision)),'ric'])
                assert set(weights)==expected and expected<=active
                assert all(abs(v-.1)<1e-12 for v in weights.values())
                checks.append(dict(model=spec['id'],bps=bps,decision=trade.decision))
        con=json.loads((ROOT/f'matched_{spec["id"]}/concentration.json').read_text())
        concentration.extend([dict(strategy=spec['id'],**r) for r in con])
    # Actual continuous wealth, including initial cost; calendar years are not separate restarts.
    for strategy in [s['id'] for s in CELLS]+['momentum','benchmark']:
        path=ROOT/('matched_'+strategy)
        schedule=json.loads((path/'schedule.json').read_text())
        dates=np.array([np.datetime64(pd.Timestamp(r['execution'])) for r in schedule])
        for bps in (0,5,10,25):
            daily=pd.read_csv(path/f'{bps}bps_daily.csv',index_col=0,parse_dates=True)
            trades=pd.read_csv(path/f'{bps}bps_trades.csv',parse_dates=['decision','date'])
            assert abs((1+daily.net_return).prod()-daily.equity.iloc[-1])<1e-10
            previous=daily.equity.shift(1).fillna(1.)
            dollars=daily.equity-previous
            for year,block in daily.groupby(daily.index.year):
                annual.append(dict(strategy=strategy,bps=bps,year=year,start=block.index[0],end=block.index[-1],
                    net_return=float((1+block.net_return).prod()-1),
                    wealth_contribution=float(dollars.loc[block.index].sum()),
                    partial_year=bool(year in (2023,2026))))
            attribution=wealth_periods(daily,dates).groupby('period').contribution.sum()
            rows=[]
            for i in range(len(schedule)-1):
                date=pd.Timestamp(schedule[i]['execution'])
                trade=trades.loc[trades.date.eq(date)]
                capital=float(trade.pre_equity.iloc[0]) if len(trade) else float(daily.at[date,'equity'])
                rows.append(dict(strategy=strategy,bps=bps,period=i,decision=schedule[i]['decision'],
                    start=date,end=pd.Timestamp(schedule[i+1]['execution']),
                    net_return=float(attribution.get(i,0.)/capital),
                    wealth_contribution=float(attribution.get(i,0.))))
            assert abs(np.prod([1+r['net_return'] for r in rows])-daily.equity.iloc[-1])<1e-9
            periods.extend(rows)
        reconciliation.extend([dict(strategy=strategy,**r) for r in json.loads((path/'reconciliation.json').read_text())])
    # Full benchmark context; blocked momentum is a prefix, never a complete decade-long curve.
    for name in ('full_baselines_benchmark','full_baselines_momentum'):
        reconciliation.extend([dict(strategy=name,**r) for r in json.loads((ROOT/name/'reconciliation.json').read_text())])
    failures=json.loads((ROOT/'failures.json').read_text())
    assert len(failures)==4 and {r['date'] for r in failures}=={'2018-12-21'}
    pd.DataFrame(replay).to_csv(OUT/'native_replay.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'trade_selection_checks.csv',index=False)
    pd.DataFrame(annual).to_csv(OUT/'annual_returns.csv',index=False)
    p=pd.DataFrame(periods)
    p.to_csv(OUT/'monthly_returns.csv',index=False)
    pd.DataFrame(concentration).to_csv(OUT/'concentration.csv',index=False)
    selected=p.query("strategy=='ten_stopping' and bps==10")
    recent=selected.loc[pd.to_datetime(selected.decision).ge(pd.Timestamp('2026-01-30'))]
    net=selected.wealth_contribution.sum()
    breakdown=dict(full_net_gain=float(net),late_eight_period_net_return=float((1+recent.net_return).prod()-1),
        late_eight_period_wealth_contribution=float(recent.wealth_contribution.sum()),
        late_eight_share_of_full_net_gain=float(recent.wealth_contribution.sum()/net),
        pre_late_net_return=float((1+selected.loc[~selected.index.isin(recent.index),'net_return']).prod()-1))
    write(OUT/'recent_contribution.json',breakdown)
    (OUT/'figures').mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(12.5,4.8))
    colors={'five_fixed':'#64748b','ten_fixed':'#7c3aed','five_stopping':'#0891b2',
            'ten_stopping':'#2563eb','momentum':'#d97706','benchmark':'#475569'}
    for strategy,color in colors.items():
        daily=pd.read_csv(ROOT/f'matched_{strategy}/10bps_daily.csv',index_col=0,parse_dates=True)
        axes[0].plot(daily.index,daily.equity,label=strategy.replace('_',' '),color=color,
                     linewidth=2.4 if strategy=='ten_stopping' else 1.3)
        axes[1].plot(daily.index,daily.equity/daily.equity.shift(252)-1,color=color)
    axes[0].axvline(pd.Timestamp('2026-02-02'),linestyle=':',color='black',alpha=.5)
    axes[0].set_title('Maximum matched history: one continuous portfolio')
    axes[0].set_ylabel('Wealth from 1; costs10bps');axes[0].legend(fontsize=7)
    axes[1].set_title('Rolling252-session return');axes[1].set_ylabel('Return');axes[1].axhline(0,color='black',linewidth=.5)
    for ax in axes:ax.grid(alpha=.2);ax.tick_params(axis='x',labelrotation=25)
    fig.tight_layout();fig.savefig(OUT/'figures/full_timeline.png',dpi=170);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10.5,4.6))
    for strategy in ('ten_stopping','momentum','benchmark'):
        d=pd.read_csv(ROOT/f'matched_{strategy}/10bps_daily.csv',index_col=0,parse_dates=True)
        label={'ten_stopping':'LambdaMART: ten grades + stopping','momentum':'Simple momentum','benchmark':'NDX price benchmark'}[strategy]
        ax.plot(d.index,d.equity,label=label,color=colors[strategy],linewidth=2.)
    ax.axvline(pd.Timestamp('2026-02-02'),linestyle=':',color='#64748b')
    ax.set_title('All defensible model-test periods: Nov 1, 2023 to Oct 1, 2026')
    ax.set_ylabel('Wealth from 1; costs10bps; no capital resets')
    ax.legend(fontsize=9);ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(OUT/'figures/focused_wealth.png',dpi=170);plt.close(fig)
    a=pd.DataFrame(annual).query("bps==10 and strategy in ['ten_stopping','momentum','benchmark']")
    pivot=a.pivot(index='year',columns='strategy',values='net_return')
    ax=(100*pivot).plot.bar(figsize=(9,4.2),color=['#475569','#d97706','#2563eb'])
    ax.set_ylabel('Calendar return (%)');ax.set_title('2023 Nov–Dec and2026 Jan–Oct1 are PARTIAL years; costs10bps')
    ax.tick_params(axis='x',labelrotation=0);ax.grid(axis='y',alpha=.2)
    ax.figure.tight_layout();ax.figure.savefig(OUT/'figures/annual_returns.png',dpi=170);plt.close(ax.figure)
    # Rolling data is saved, not just plotted.
    rolling=[]
    for strategy in colors:
        d=pd.read_csv(ROOT/f'matched_{strategy}/10bps_daily.csv',index_col=0,parse_dates=True)
        rolling.append(pd.DataFrame(dict(date=d.index,strategy=strategy,
            return252=d.equity/d.equity.shift(252)-1,
            drawdown=d.equity/np.maximum.accumulate(np.r_[1.,d.equity.to_numpy()])[1:]-1)))
    pd.concat(rolling).to_csv(OUT/'rolling_results.csv',index=False)
    verification=dict(run=str(ROOT),artifacts_verified=len(manifest['artifacts_sha256']),
        frozen_files_unchanged=len(frozen),native_outer_models_replayed=len(replay),
        old_outer_models_reused=sum(r['reused'] for r in replay),new_2023_model_files_identical_on_rerun=len(deterministic),
        max_native_score_error=max(r['max_score_error'] for r in replay),actual_trade_selection_checks=len(checks),
        period_return_reconstructions=len(periods),complete_ledgers=sum(not r.get('prefix',False) for r in reconciliation),
        blocked_reconciled_prefixes=sum(r.get('prefix',False) for r in reconciliation),
        max_wealth_error=max(r['max_wealth_error'] for r in reconciliation),warmup_decisions=int((~coverage.feasible).sum()),
        matched_decisions=35,full_baseline_decisions=116)
    write(OUT/'verification.json',verification)
    print(json.dumps(verification,indent=2));print(json.dumps(breakdown,indent=2))


if __name__=='__main__':
    run()
