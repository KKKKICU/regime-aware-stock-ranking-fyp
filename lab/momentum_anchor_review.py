"""Independent saved-model, ledger-period and raw-cell review; no model fitting."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
import xgboost as xgb

from .exit_replay import RUN
from .forensic import wealth_periods
from .momentum_anchor import COMPACT, MODES, momentum_prior, sha, write


EXPERIMENT = Path('artifacts/momentum_anchor/20261101T100324115767Z')
OUT = Path('reports/momentum_anchor')
COLORS = {MODES[0]: '#2563eb', MODES[1]: '#0d9488',
          'momentum': '#d97706', 'benchmark': '#64748b'}


def replay_real_case(root, prices):
    case = pd.read_csv(root / 'first_later_case.csv',
        parse_dates=['decision', 'execution', 'label_end', 'fit_cutoff', 'max_training_label_end'])
    records = json.loads((root / 'fit_records.json').read_text())
    rows = []
    for mode, group in case.groupby('model'):
        record = next(r for r in records if r['tag'] == group.model_id.iloc[0] and r['mode'] == mode)
        assert pd.Timestamp(record['max_label_end']) < pd.Timestamp(record['cutoff']) == group.decision.iloc[0]
        model = xgb.XGBRanker()
        model.load_model(record['model_path'])
        prior = momentum_prior(group).to_numpy() if mode == MODES[1] else None
        scores = model.predict(group[COMPACT], base_margin=prior)
        error = float(np.max(np.abs(scores - group.prediction)))
        assert error < 1e-7
        changed = group.copy()
        changed.loc[:, COMPACT] = group[COMPACT].to_numpy()[::-1]
        altered_prior = momentum_prior(changed).to_numpy() if mode == MODES[1] else None
        delta = float(np.max(np.abs(scores - model.predict(changed[COMPACT], base_margin=altered_prior))))
        assert delta > 1e-4
        trees = [json.loads(tree) for tree in model.get_booster().get_dump(dump_format='json')]
        def splits(node):
            return (1 + sum(splits(c) for c in node['children'])) if 'children' in node else 0
        split_count = sum(splits(tree) for tree in trees)
        assert len(trees) == 100 and split_count > 0
        rows.append(dict(model=mode, case=str(group.decision.iloc[0].date()), candidates=len(group),
            actual_native_model_trees=len(trees), learned_tree_splits=split_count,
            native_replay_max_score_error=error, feature_permutation_max_score_change=delta,
            training_rows=record['rows'], training_months=record['monthly_groups'],
            max_training_label_end=record['max_label_end']))
    anchored = case.loc[case.model.eq(MODES[1])].copy()
    start, end = anchored.execution.iloc[0], anchored.label_end.iloc[0]
    spx_return = prices.at[end, '.SPX'] / prices.at[start, '.SPX'] - 1
    anchored['future_price_close_return'] = anchored.target + spx_return
    for row in anchored.itertuples():
        if pd.notna(row.target):
            series = prices.loc[start:end, row.ticker]
            assert series.notna().all()
            assert abs(series.iloc[-1] / series.iloc[0] - 1 - row.future_price_close_return) < 1e-10
    anchored.sort_values('rank').to_csv(OUT / 'first_later_case_all_candidates.csv', index=False)
    top = anchored.loc[anchored.selected].sort_values('rank')
    top.to_csv(OUT / 'first_later_case_top10.csv', index=False)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    positions = np.arange(len(top))
    axes[0].barh(positions - .17, top.base_margin, height=.3,
                 color='#2563eb', label='Decision-time momentum prior')
    axes[0].barh(positions + .17, top.learned_correction, height=.3,
                 color='#0d9488', label='Learned tree correction')
    axes[0].scatter(top.prediction, positions, color='#111827', marker='|', s=85,
                    label='Final score = prior + correction', zorder=3)
    axes[0].axvline(0, color='#475569', linewidth=1)
    axes[0].set_yticks(positions, top.ticker)
    axes[0].invert_yaxis()
    axes[0].set_xlabel('Ranking score units (not a return forecast)')
    axes[0].legend(fontsize=8, loc='lower right')
    axes[1].barh(positions, top.future_price_close_return * 100,
                 color=['#15803d' if x >= 0 else '#b91c1c' for x in top.future_price_close_return])
    axes[1].axvline(0, color='#475569', linewidth=1)
    axes[1].set_xlabel('Later observed PriceClose return (%)')
    axes[0].set_title('Actual M1 selections: prior plus fitted corrections')
    axes[1].set_title('What happened afterward, including losses')
    fig.suptitle(f'Decision {anchored.decision.iloc[0].date()}: hold {start.date()} to {end.date()}')
    fig.tight_layout()
    fig.savefig(OUT / 'figures/first_real_case.png', dpi=170)
    plt.close(fig)
    write(OUT / 'real_case_native_replay.json', rows)


def review_periods(root):
    rows = []
    predictions = pd.read_csv(root / 'predictions.csv.gz', parse_dates=['decision'])
    intervals = pd.read_csv(RUN / 'ndx/observed_membership_intervals.csv',
                            parse_dates=['join', 'leave'])
    for window in ('legacy', 'later'):
        for mode in COLORS:
            folder = root / window / mode
            daily = pd.read_csv(folder / '10bps_daily.csv', index_col=0, parse_dates=True)
            trades = pd.read_csv(folder / '10bps_trades.csv', parse_dates=['decision', 'date'])
            schedule = json.loads((folder / 'schedule.json').read_text())
            executions = np.array([np.datetime64(pd.Timestamp(d['execution'])) for d in schedule])
            parts = wealth_periods(daily, executions).groupby('period').contribution.sum()
            values = []
            for i, trade in trades.iterrows():
                weights = json.loads(trade.target_weights)
                if mode == 'benchmark':
                    assert weights == {'.NDX': 1.}
                else:
                    q = predictions.loc[predictions.decision.eq(trade.decision) &
                                        predictions.model.eq(MODES[0] if mode == 'momentum' else mode)]
                    key = 'mom12_1' if mode == 'momentum' else 'prediction'
                    expected = set(q.sort_values([key, 'ticker'], ascending=[False, True]).head(10).ticker)
                    active = intervals.loc[intervals['join'].le(trade.decision) &
                        (intervals.leave.isna() | intervals.leave.gt(trade.decision)), 'ric']
                    assert set(weights) == expected and expected <= set(active)
                    assert len(weights) == 10 and all(abs(v - .1) < 1e-12 for v in weights.values())
                value = float(parts.get(i, 0.) / trade.pre_equity)
                values.append(value)
                rows.append(dict(window=window, model=mode, decision=trade.decision,
                                 start=trade.date, end=executions[i+1],
                                 net_holding_return=value, wealth_contribution=float(parts.get(i, 0.))))
            assert abs(np.prod(1 + np.array(values)) - daily.equity.iloc[-1]) < 1e-9
    pd.DataFrame(rows).to_csv(OUT / 'monthly_net_results.csv', index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, window in zip(axes, ('legacy', 'later')):
        for mode, color in COLORS.items():
            daily = pd.read_csv(root / window / mode / '10bps_daily.csv', index_col=0, parse_dates=True)
            ax.plot(daily.index, daily.equity, label=mode.replace('_', ' '), color=color)
        ax.set_title('Previously inspected 24 months' if window == 'legacy' else 'Eight additional completed holding periods')
        ax.set_ylabel('Wealth from 1 unit, costs 10 bps')
        ax.grid(alpha=.2)
        ax.tick_params(axis='x', labelrotation=25)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / 'figures/wealth_comparison.png', dpi=170)
    plt.close(fig)
    return len(rows)


def verify_source_moves(root, prices):
    requested, moves = set(), []
    for mode in (*MODES, 'momentum'):
        trades = pd.read_csv(root / 'later' / mode / '10bps_trades.csv', parse_dates=['date'])
        for i, trade in trades.iterrows():
            start = trade.date
            end = trades.date.iloc[i+1] if i+1 < len(trades) else pd.Timestamp('2026-10-01')
            for ric in json.loads(trade.target_weights):
                if ric == 'CASH':
                    continue
                requested.update(((ric, str(start.date())), (ric, str(end.date()))))
                series = prices.loc[start:end, ric]
                for j in range(1, len(series)):
                    change = series.iloc[j] / series.iloc[j-1] - 1
                    if abs(change) > .15:
                        a, b = series.index[j-1], series.index[j]
                        moves.append(dict(model=mode, ric=ric, prior_date=str(a.date()), date=str(b.date()),
                            prior_price=float(series.iloc[j-1]), close=float(series.iloc[j]),
                            price_close_return=float(change)))
                        requested.update(((ric, str(a.date())), (ric, str(b.date()))))
    snapshot = Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
    db = sqlite3.connect(f'file:{snapshot / "staging.sqlite"}?mode=ro', uri=True)
    records = []
    for ric, date in sorted(requested):
        source = pd.read_sql_query('SELECT market,ric,date,close,file,sheet,row,block FROM prices '
            'WHERE ric=? AND date=? AND in_requested_range=1 AND close IS NOT NULL',
            db, params=(ric, date))
        assert len(source), (ric, date)
        expected = float(prices.at[pd.Timestamp(date), ric])
        for item in source.to_dict('records'):
            assert abs(item['close'] - expected) < 1e-9, item
            records.append(dict(item, panel_close=expected, max_error=abs(item['close'] - expected)))
    db.close()
    verified = pd.DataFrame(records)
    verified.to_csv(OUT / 'source_observation_checks.csv', index=False)
    pd.DataFrame(moves).to_csv(OUT / 'held_moves_over_15pct.csv', index=False)
    largest = pd.DataFrame(moves).drop_duplicates(['ric', 'date'])
    largest = largest.loc[largest.price_close_return.abs().nlargest(4).index]
    raw_keys = set()
    for item in largest.itertuples():
        raw_keys.update(((item.ric, item.prior_date), (item.ric, item.date)))
    raw_keys.add(('MU.OQ', '2026-05-26'))
    selected = []
    for ric, date in sorted(raw_keys):
        q = verified.loc[verified.ric.eq(ric) & verified.date.eq(date)]
        primary = q.loc[q.market.eq('ndx')]
        selected.append((primary if len(primary) else q).iloc[0].to_dict())
    checked = []
    lookup = pd.DataFrame(selected)
    for (file, sheet), group in lookup.groupby(['file', 'sheet']):
        book = openpyxl.load_workbook(snapshot / 'raw' / file, read_only=True, data_only=True)
        rows = {int(k): v for k, v in group.groupby('row')}
        for number, cells in enumerate(book[sheet].iter_rows(values_only=True), 1):
            if number in rows:
                for item in rows[number].to_dict('records'):
                    col = int(item['block']) + 1
                    actual = cells[col]
                    assert actual is not None and abs(float(actual) - item['panel_close']) < 1e-9
                    checked.append(dict(ric=item['ric'], date=item['date'], file=file, sheet=sheet,
                        cell=openpyxl.utils.get_column_letter(col+1) + str(number),
                        raw_cell=float(actual), processed_price=item['panel_close'], error=0.))
            if number >= max(rows):
                break
        book.close()
    pd.DataFrame(checked).to_csv(OUT / 'raw_workbook_cell_checks.csv', index=False)
    return dict(staged_observations_verified=len(verified), unique_ric_dates=len(requested),
                raw_workbook_cells_verified=len(checked), held_large_move_rows=len(moves),
                return_adjustment_certified=False)


def run(root=EXPERIMENT):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'figures').mkdir(exist_ok=True)
    manifest = json.loads((root / 'manifest.json').read_text())
    assert manifest['status'] == 'COMPLETE'
    for name, expected in manifest['artifacts_sha256'].items():
        assert sha(root / name) == expected, name
    frozen = json.loads((root / 'frozen_hashes.json').read_text())
    assert all(sha(path) == expected for path, expected in frozen.items())
    prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    replay_real_case(root, prices)
    period_checks = review_periods(root)
    source_checks = verify_source_moves(root, prices)
    write(OUT / 'review_verification.json', dict(run=str(root),
        saved_run_artifacts_verified=len(manifest['artifacts_sha256']),
        frozen_files_unchanged=len(frozen), period_return_and_trade_selection_checks=period_checks,
        **source_checks))
    print(json.dumps(source_checks, indent=2))


if __name__ == '__main__':
    run()
