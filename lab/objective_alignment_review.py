"""Read-only independent review of the objective-gain experiment."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb

from .exit_replay import RUN
from .forensic import wealth_periods
from .momentum_anchor import sha, write
from .objective_alignment import COMPACT, MODES, SOURCE


ROOT = Path('artifacts/objective_alignment/20261101T121544054497Z')
OUT = Path('reports/objective_alignment')
COLORS = {MODES[0]:'#2563eb', MODES[1]:'#0d9488', 'momentum':'#d97706', 'benchmark':'#64748b'}


def run():
    (OUT / 'figures').mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    assert manifest['status'] == 'COMPLETE'
    for name, expected in manifest['artifacts_sha256'].items():
        assert sha(ROOT / name) == expected
    frozen = json.loads((ROOT / 'frozen_hashes.json').read_text())
    assert all(sha(path) == expected for path, expected in frozen.items())
    pred = pd.read_csv(ROOT / 'predictions.csv.gz',
        parse_dates=['decision','execution','label_end','fit_cutoff','max_training_label_end'])
    records = json.loads((ROOT / 'fit_records.json').read_text())
    replay_rows = []
    for (mode, tag), group in pred.groupby(['model','model_id']):
        record = next(r for r in records if r['model']==mode and r['tag']==tag)
        model = xgb.XGBRanker()
        model.load_model(record['model_path'])
        native = json.loads(model.get_booster().save_config())['learner']['objective']['lambdarank_param']
        assert native['ndcg_exp_gain'] == ('1' if mode==MODES[1] else '0')
        assert group.max_training_label_end.lt(group.fit_cutoff).all()
        assert group.fit_cutoff.le(group.decision).all()
        values = model.predict(group[COMPACT])
        error = float(np.max(np.abs(values-group.prediction)))
        assert error < 1e-7
        polluted = group.assign(target=9999., future_winner=True)
        np.testing.assert_array_equal(values, model.predict(polluted[COMPACT]))
        replay_rows.append(dict(model=mode, tag=tag, rows=len(group),
            native_gain=native['ndcg_exp_gain'], max_score_error=error,
            max_label_end=record['max_label_end'], cutoff=record['cutoff']))
    write(OUT / 'native_model_replay.json', replay_rows)
    intervals = pd.read_csv(RUN / 'ndx/observed_membership_intervals.csv', parse_dates=['join','leave'])
    periods, checked_trades = [], 0
    for window in ('legacy','later'):
        for mode in MODES:
            path = ROOT / f'{window}_{mode}'
            for bps in (0,5,10,25):
                trades = pd.read_csv(path / f'{bps}bps_trades.csv', parse_dates=['decision','date'])
                for trade in trades.itertuples():
                    q = pred.loc[pred.model.eq(mode) & pred.decision.eq(trade.decision)]
                    actual = json.loads(trade.target_weights)
                    expected = set(q.sort_values(['prediction','ticker'], ascending=[False,True]).head(10).ticker)
                    allowed = set(intervals.loc[intervals['join'].le(trade.decision) &
                        (intervals.leave.isna() | intervals.leave.gt(trade.decision)), 'ric'])
                    assert set(actual)==expected and expected<=allowed
                    assert all(abs(value-.1)<1e-12 for value in actual.values())
                    checked_trades += 1
                daily = pd.read_csv(path / f'{bps}bps_daily.csv', index_col=0, parse_dates=True)
                assert abs((1+daily.net_return).prod()-daily.equity.iloc[-1]) < 1e-9
                if bps==10:
                    schedule = json.loads((path / 'schedule.json').read_text())
                    dates = np.array([np.datetime64(pd.Timestamp(row['execution'])) for row in schedule])
                    parts = wealth_periods(daily, dates).groupby('period').contribution.sum()
                    returns = []
                    for i, trade in trades.iterrows():
                        value = float(parts.get(i,0.)/trade.pre_equity)
                        returns.append(value)
                        periods.append(dict(window=window, model=mode, decision=trade.decision,
                            start=trade.date, end=dates[i+1], net_holding_return=value))
                    assert abs(np.prod(1+np.array(returns))-daily.equity.iloc[-1]) < 1e-9
    pd.DataFrame(periods).to_csv(OUT / 'monthly_net_returns.csv', index=False)
    val = pd.read_csv(ROOT / 'validation.csv')
    fig, ax = plt.subplots(figsize=(8.5,4))
    for mode in MODES:
        group = val.loc[val.model.eq(mode)]
        ax.plot(group.year.astype(str), group.exponential_ndcg10, marker='o',
                label=mode.replace('_',' '), color=COLORS[mode])
    ax.set(xlabel='Outer year (validation occurs earlier)', ylabel='Common exponential NDCG@10',
           title='Same evaluation metric, earlier chronological validation')
    ax.grid(alpha=.2)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / 'figures/earlier_validation.png', dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(1,2,figsize=(12,4.6),sharey=True)
    for ax, window in zip(axes,('legacy','later')):
        for mode, color in COLORS.items():
            path = ROOT / f'{window}_{mode}' if mode in MODES else SOURCE / window / mode
            daily = pd.read_csv(path / '10bps_daily.csv', index_col=0, parse_dates=True)
            ax.plot(daily.index, daily.equity, label=mode.replace('_',' '), color=color)
        ax.set_title('Previously inspected 24 decisions' if window=='legacy' else 'Previously inspected 8 later decisions')
        ax.set_ylabel('Wealth from 1 unit, costs 10 bps')
        ax.grid(alpha=.2)
        ax.tick_params(axis='x', labelrotation=25)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / 'figures/wealth_comparison.png', dpi=170)
    plt.close(fig)
    prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    case = pd.read_csv(ROOT / 'first_later_case.csv', parse_dates=['execution','label_end'])
    a,b = case.execution.iloc[0],case.label_end.iloc[0]
    benchmark = prices.at[b,'.SPX']/prices.at[a,'.SPX']-1
    case['future_price_close_return'] = case.target+benchmark
    for mode, group in case.groupby('model'):
        expected = prices.loc[b,group.ticker].to_numpy()/prices.loc[a,group.ticker].to_numpy()-1
        np.testing.assert_allclose(expected,group.future_price_close_return,rtol=0,atol=1e-10)
    case.to_csv(OUT / 'first_real_case.csv',index=False)
    write(OUT / 'verification.json',dict(saved_artifacts_verified=len(manifest['artifacts_sha256']),
        frozen_files_unchanged=len(frozen),native_outer_models_replayed=len(replay_rows),
        max_native_score_error=max(row['max_score_error'] for row in replay_rows),
        actual_trade_selection_checks=checked_trades,period_returns_reconstructed=len(periods),
        validation_screen=manifest['validation_screen']))
    print((OUT / 'verification.json').read_text())


if __name__=='__main__':
    run()
