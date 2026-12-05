"""Read-only native replay and matched four-cell accounting review."""
from __future__ import annotations
import argparse
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb
import openpyxl

from .grade_stop import ANCHOR, COMPACT, PREVIOUS, REFERENCE, RUN, SPEC, sha, write
from .lambdamart_paths_review import periods_from_ledger
from .objective_alignment import metrics

OUT=Path('reports/grade_stop')


def review(root):
    manifest=json.loads((root/'manifest.json').read_text())
    assert manifest['status']=='COMPLETE'
    for name,h in manifest['artifacts_sha256'].items():
        assert sha(root/name)==h,name
    frozen=json.loads((root/'frozen_hashes.json').read_text())
    assert all(sha(p)==h for p,h in frozen.items())
    table=pd.read_csv(root/'processed_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    original=pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',parse_dates=['decision','execution','label_end'])
    pd.testing.assert_frame_equal(table,original,check_dtype=False,rtol=1e-12,atol=1e-12)
    pred=pd.read_csv(root/'predictions.csv.gz',parse_dates=['decision','execution','label_end'])
    val=pd.read_csv(root/'validation_predictions.csv.gz',parse_dates=['decision','execution','label_end'])
    replays=[]
    native_outer=[]
    native_validation=[]
    for record in json.loads((root/'fit_records.json').read_text()):
        assert sha(record['path'])==record['model_sha256']
        assert pd.Timestamp(record['max_label_end'])<pd.Timestamp(record['cutoff'])
        model=xgb.XGBRanker()
        model.load_model(record['path'])
        assert model.get_booster().num_boosted_rounds()==record['selected_rounds']
        assert record['grade_count']==10 and record['representation']=='raw'
        assert model.get_params()['objective']=='rank:ndcg'
        # Reload does not restore arbitrary sklearn kwargs; inspect persisted native objective.
        objective=json.loads(model.get_booster().save_config())['learner']['objective']
        assert objective['lambdarank_param']['ndcg_exp_gain']=='1'
        group=(val if record['tag'].startswith('validation') else pred)
        group=group.loc[group.model_id.eq(record['tag'])].copy()
        assert not group.empty
        assert pd.to_datetime(group.fit_cutoff).le(group.decision).all()
        assert pd.to_datetime(group.max_training_label_end).lt(pd.to_datetime(group.fit_cutoff)).all()
        scores=model.predict(group[COMPACT])
        error=float(np.max(np.abs(scores-group.prediction)))
        assert error<1e-7
        np.testing.assert_array_equal(scores,model.predict(group.assign(target=999999.,later_winner=True)[COMPACT]))
        group['prediction']=scores
        (native_validation if record['tag'].startswith('validation') else native_outer).append(group)
        replays.append(dict(tag=record['tag'],rounds=record['selected_rounds'],rows=len(group),max_score_error=error))
    # Original common five-grade metrics, reconstructed from native scores (not rounded previews).
    computed=metrics(pd.concat(native_outer)).sort_values('decision').reset_index(drop=True)
    saved=pd.read_csv(root/'ranking_metrics.csv',parse_dates=['decision']).sort_values('decision').reset_index(drop=True)
    for column in ('exponential_ndcg10','linear_ndcg10','rank_ic','later_best10_capture'):
        np.testing.assert_allclose(computed[column],saved[column],rtol=0,atol=1e-12)
    years=json.loads((root/'annual_rounds.json').read_text())
    curves=json.loads((root/'inner_learning_curves.json').read_text())
    for year,info in years.items():
        model=xgb.XGBRanker()
        model.load_model(info['path'])
        assert sha(info['path'])==info['model_sha256']
        assert model.best_iteration+1==info['selected_rounds']==1+int(np.argmax(curves[year]['validation_1']['ndcg@10']))
        assert model.get_booster().num_boosted_rounds()==info['actual_built_rounds']
        assert info['inner_groups']>=60 and info['stopping_groups']==6 and info['grade_count']==10
        assert pd.Timestamp(info['inner_max_label_end'])<pd.Timestamp(info['stopping_start'])
        assert pd.Timestamp(info['stopping_max_label_end'])<pd.Timestamp(info['outer_validation_start'])
    intervals=pd.read_csv(RUN/'ndx/observed_membership_intervals.csv',parse_dates=['join','leave'])
    checks=[]
    periods=[]
    concentration=[]
    for window in ('legacy','later'):
        path=root/(window+'_'+SPEC['id'])
        for bps in (0,5,10,25):
            trades=pd.read_csv(path/f'{bps}bps_trades.csv',parse_dates=['decision'])
            for trade in trades.itertuples():
                group=pred.loc[pred.decision.eq(trade.decision)]
                expected=set(group.sort_values(['prediction','ticker'],ascending=[False,True]).head(10).ticker)
                active=set(intervals.loc[intervals['join'].le(trade.decision)&
                    (intervals.leave.isna()|intervals.leave.gt(trade.decision)),'ric'])
                weights=json.loads(trade.target_weights)
                assert set(weights)==expected and expected<=active
                assert all(abs(w-.1)<1e-12 for w in weights.values())
                checks.append(dict(window=window,bps=bps,decision=trade.decision))
        periods.extend([dict(window=window,**row) for row in periods_from_ledger(path)])
        concentration.extend([dict(window=window,**row) for row in json.loads((path/'concentration.json').read_text())])
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    case=pd.read_csv(root/'first_later_case.csv',parse_dates=['execution','label_end'])
    a,b=case.execution.iloc[0],case.label_end.iloc[0]
    observed=prices.loc[b,case.ticker].to_numpy()/prices.loc[a,case.ticker].to_numpy()-1
    np.testing.assert_allclose(observed,case.target+prices.at[b,'.SPX']/prices.at[a,'.SPX']-1,rtol=0,atol=1e-10)
    controls=pd.read_csv(REFERENCE/'metrics.csv').query("model=='G1_exponential'").assign(model='Five / fixed100')
    ten=pd.read_csv(PREVIOUS/'S1_deciles/metrics.csv').assign(model='Ten / fixed100')
    five_stop=pd.read_csv(PREVIOUS/'S2_early_stop/metrics.csv').assign(model='Five / stopping')
    new=pd.read_csv(root/'metrics.csv').assign(model='Ten / stopping')
    other=pd.read_csv(ANCHOR/'metrics.csv').query("model in ['momentum','benchmark']")
    comparison=pd.concat([controls,ten,five_stop,new,other],ignore_index=True)
    comparison.to_csv(OUT/'comparison.csv',index=False)
    pd.DataFrame(replays).to_csv(OUT/'native_replay.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'trade_selection_checks.csv',index=False)
    pd.DataFrame(periods).to_csv(OUT/'monthly_net_returns.csv',index=False)
    pd.DataFrame(concentration).to_csv(OUT/'concentration.csv',index=False)
    # Endpoint/source audit for every raw held close: no vendor adjustment is inferred.
    held=[]
    endpoint_checks=[]
    for window in ('legacy','later'):
        path=root/(window+'_'+SPEC['id'])
        trades=pd.read_csv(path/'10bps_trades.csv',parse_dates=['decision','date'])
        schedule=json.loads((path/'schedule.json').read_text())
        for i,trade in enumerate(trades.itertuples()):
            end=pd.Timestamp(schedule[i+1]['execution'])
            weights=json.loads(trade.target_weights)
            gross=sum(w*(prices.at[end,t]/prices.at[trade.date,t]-1) for t,w in weights.items())
            independent_net=(trade.post_equity/trade.pre_equity)*(1+gross)-1
            ledger_net=next(r['net_holding_return'] for r in periods
                            if r['window']==window and r['decision']==trade.decision)
            assert abs(independent_net-ledger_net)<1e-12
            endpoint_checks.append(dict(window=window,decision=trade.decision,start=trade.date,end=end,
                equal_weight_raw_price_return=gross,independent_net_return=independent_net,
                ledger_net_return=ledger_net,error=abs(independent_net-ledger_net)))
            for ticker in json.loads(trade.target_weights):
                values=prices.loc[trade.date:end,ticker]
                assert values.notna().all() and np.isfinite(values).all() and values.gt(0).all()
                held.append(dict(window=window,ticker=ticker,start=trade.date,end=end,
                                 start_close=values.iloc[0],end_close=values.iloc[-1],observations=len(values)))
    pd.DataFrame(held).to_csv(OUT/'held_price_checks.csv',index=False)
    pd.DataFrame(endpoint_checks).to_csv(OUT/'endpoint_return_checks.csv',index=False)
    # Independently trace all held endpoints back to imported vendor observations;
    # inspect original workbook cells for the four largest security-period gains.
    snapshot=Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
    requested={(r['ticker'],str(pd.Timestamp(r[k]).date())) for r in held for k in ('start','end')}
    db=sqlite3.connect(f'file:{snapshot/"staging.sqlite"}?mode=ro',uri=True)
    sources=[]
    for ticker,date in sorted(requested):
        found=pd.read_sql_query('SELECT market,ric,date,close,file,sheet,row,block FROM prices '
            'WHERE ric=? AND date=? AND in_requested_range=1 AND close IS NOT NULL',db,params=(ticker,date))
        assert len(found),(ticker,date)
        for row in found.to_dict('records'):
            assert abs(row['close']-prices.at[pd.Timestamp(date),ticker])<1e-9
            sources.append(row)
    db.close()
    source=pd.DataFrame(sources)
    source.to_csv(OUT/'source_endpoint_checks.csv',index=False)
    largest=sorted(held,key=lambda r:r['end_close']/r['start_close'],reverse=True)[:4]
    raw_keys={(r['ticker'],str(pd.Timestamp(r[k]).date())) for r in largest for k in ('start','end')}
    selected=[]
    for ticker,date in sorted(raw_keys):
        found=source.loc[source.ric.eq(ticker)&source.date.eq(date)]
        primary=found.loc[found.market.eq('ndx')]
        selected.append((primary if len(primary) else found).iloc[0].to_dict())
    raw_checks=[]
    for (file,sheet),group in pd.DataFrame(selected).groupby(['file','sheet']):
        book=openpyxl.load_workbook(snapshot/'raw'/file,read_only=True,data_only=True)
        wanted={int(k):v for k,v in group.groupby('row')}
        for number,cells in enumerate(book[sheet].iter_rows(values_only=True),1):
            if number in wanted:
                for row in wanted[number].to_dict('records'):
                    column=int(row['block'])+1
                    assert abs(float(cells[column])-row['close'])<1e-9
                    raw_checks.append(dict(ric=row['ric'],date=row['date'],file=file,sheet=sheet,
                        cell=openpyxl.utils.get_column_letter(column+1)+str(number),close=float(cells[column])))
            if number>=max(wanted):
                break
        book.close()
    pd.DataFrame(raw_checks).to_csv(OUT/'raw_workbook_checks.csv',index=False)
    (OUT/'figures').mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(12,4.7))
    paths={'Five / fixed100':lambda w:REFERENCE/f'{w}_G1_exponential',
           'Ten / fixed100':lambda w:PREVIOUS/'S1_deciles'/f'{w}_S1_deciles',
           'Five / stopping':lambda w:PREVIOUS/'S2_early_stop'/f'{w}_S2_early_stop',
           'Ten / stopping':lambda w:root/f'{w}_{SPEC["id"]}',
           'momentum':lambda w:ANCHOR/w/'momentum','benchmark':lambda w:ANCHOR/w/'benchmark'}
    for ax,window in zip(axes,('legacy','later')):
        for name,locate in paths.items():
            daily=pd.read_csv(locate(window)/'10bps_daily.csv',index_col=0,parse_dates=True)
            ax.plot(daily.index,daily.equity,label=name,linewidth=2 if name=='Ten / stopping' else 1.2)
        ax.set_title('Original 24 periods' if window=='legacy' else 'Later 8 periods (already inspected)')
        ax.set_ylabel('Wealth from 1; costs 10 bps')
        ax.tick_params(axis='x',labelrotation=25)
        ax.grid(alpha=.2)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT/'figures/four_cell_wealth.png',dpi=170)
    plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,3.8))
    for ax,(year,history) in zip(axes,curves.items()):
        for key,label in [('validation_0','Inner fitting'),('validation_1','Inner stopping')]:
            ax.plot(np.arange(len(history[key]['ndcg@10']))+1,history[key]['ndcg@10'],label=label)
        ax.axvline(years[year]['selected_rounds'],color='black',linestyle='--')
        ax.set_title(f'{year}: {years[year]["selected_rounds"]} selected trees')
        ax.set_xlabel('Boosted rounds')
        ax.set_ylabel('Native ten-grade NDCG@10')
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT/'figures/stopping_curves.png',dpi=170)
    plt.close(fig)
    reconciliation=pd.read_csv(root/'reconciliation.csv')
    verification=dict(run=str(root),artifacts_verified=len(manifest['artifacts_sha256']),
        frozen_files_unchanged=len(frozen),native_models_replayed=len(replays),
        selectors_replayed=len(years),max_native_score_error=max(r['max_score_error'] for r in replays),
        complete_ledgers=len(reconciliation),max_wealth_error=float(reconciliation.max_wealth_error.max()),
        trade_selection_checks=len(checks),period_returns_reconstructed=len(periods),
        held_security_periods_checked=len(held),raw_source_price_cells_checked=sum(r['observations'] for r in held))
    verification['independent_endpoint_period_checks']=len(endpoint_checks)
    verification.update(unique_staged_endpoints_verified=len(requested),
        staged_observations_verified=len(sources),raw_workbook_cells_verified=len(raw_checks))
    write(OUT/'verification.json',verification)
    print(json.dumps(verification,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run',type=Path)
    review(parser.parse_args().run)
