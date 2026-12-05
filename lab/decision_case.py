"""Read-only case study of a frozen monthly ranking and its later outcome."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .exit_replay import RUN


FROZEN = Path('artifacts/exit_runs/20261014T195055331137Z')
FEATURES = ['mom12_1', 'mom6', 'mom1', 'vol63', 'downside63',
            'drawdown252', 'beta126', 'idio126']


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(decision='2024-01-31', out=Path('reports/decision_case/2024-01-31')):
    decision = pd.Timestamp(decision)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    prediction_path = RUN / 'ndx/lambdamart/predictions.csv'
    price_path = RUN / 'price_close_panel.csv.gz'
    model_trade_path = FROZEN / 'ndx/lambdamart_10bps_trades.csv'
    momentum_trade_path = FROZEN / 'ndx/momentum_matched_10bps_trades.csv'
    manifest = json.loads((RUN / 'manifest.json').read_text())
    for path in (prediction_path, price_path):
        assert sha(path) == manifest['artifacts_sha256'][str(path.relative_to(RUN))]
    frozen_manifest = json.loads((FROZEN / 'manifest.json').read_text())
    for path in (model_trade_path, momentum_trade_path):
        assert sha(path) == frozen_manifest['artifacts_sha256'][str(path.relative_to(FROZEN))]

    predictions = pd.read_csv(prediction_path, parse_dates=['decision', 'execution', 'label_end'])
    q = predictions.loc[predictions.decision.eq(decision) & predictions.model.eq('lambdamart')].copy()
    if q.empty:
        raise ValueError(f'No frozen LambdaMART decision for {decision.date()}')
    assert q.ticker.is_unique and q.execution.nunique() == q.label_end.nunique() == 1
    execution, end = q.execution.iloc[0], q.label_end.iloc[0]
    prices = pd.read_csv(price_path, index_col=0, parse_dates=True)
    interval = prices.loc[execution:end]
    spx_return = float(interval['.SPX'].iloc[-1] / interval['.SPX'].iloc[0] - 1)
    ndx_return = float(interval['.NDX'].iloc[-1] / interval['.NDX'].iloc[0] - 1)
    gross = []
    for ticker in q.ticker:
        series = interval[ticker]
        gross.append(float(series.iloc[-1] / series.iloc[0] - 1) if series.notna().all() else np.nan)
    q['future_price_close_return'] = gross
    np.testing.assert_allclose(q.loc[q.target.notna(), 'future_price_close_return'] - spx_return,
                               q.loc[q.target.notna(), 'target'], rtol=0, atol=1e-10)
    assert q.future_price_close_return.notna().equals(q.target.notna())
    q['realized_rank'] = q.future_price_close_return.rank(ascending=False, method='first')
    q['momentum_rank'] = q.mom12_1.rank(ascending=False, method='first')
    q['model_top10'] = q['rank'].le(10)
    q['momentum_top10'] = q.momentum_rank.le(10)
    q['hindsight_top10'] = q.realized_rank.le(10)
    for path, column in [(model_trade_path, 'model_top10'), (momentum_trade_path, 'momentum_top10')]:
        trades = pd.read_csv(path, parse_dates=['decision', 'date'])
        trade = trades.loc[trades.decision.eq(decision)]
        assert len(trade) == 1 and trade.date.iloc[0] == execution
        held = set(json.loads(trade.target_weights.iloc[0])) - {'CASH'}
        assert held == set(q.loc[q[column], 'ticker'])
    columns = ['ticker', 'decision', 'execution', 'label_end', 'future_price_close_return',
               'target', 'realized_rank', 'rank', 'momentum_rank', 'prediction',
               'model_top10', 'momentum_top10', 'hindsight_top10'] + FEATURES + [
               'contribution_' + feature for feature in FEATURES]
    q.sort_values('realized_rank')[columns].to_csv(out / 'all_candidates.csv', index=False)
    q.loc[q.hindsight_top10].sort_values('realized_rank')[columns].to_csv(out / 'hindsight_top10.csv', index=False)

    actual = set(q.loc[q.hindsight_top10, 'ticker'])
    model = set(q.loc[q.model_top10, 'ticker'])
    momentum = set(q.loc[q.momentum_top10, 'ticker'])
    summary = dict(decision=str(decision.date()), execution=str(execution.date()),
                   label_end=str(end.date()), candidates=int(len(q)),
                   observed_outcomes=int(q.target.notna().sum()),
                   spx_price_close_return=spx_return, ndx_price_close_return=ndx_return,
                   model_overlap_count=len(actual & model), momentum_overlap_count=len(actual & momentum),
                   hindsight_mean_price_close_return=float(q.loc[q.hindsight_top10, 'future_price_close_return'].mean()),
                   model_mean_price_close_return=float(q.loc[q.model_top10, 'future_price_close_return'].mean()),
                   momentum_mean_price_close_return=float(q.loc[q.momentum_top10, 'future_price_close_return'].mean()),
                   model_rank_ic=float(q.prediction.corr(q.target, method='spearman')),
                   momentum_rank_ic=float(q.mom12_1.corr(q.target, method='spearman')),
                   source_sha256={str(p): sha(p) for p in (prediction_path, price_path, model_trade_path, momentum_trade_path)})
    (out / 'summary.json').write_text(json.dumps(summary, indent=2))

    observed = q.dropna(subset=['future_price_close_return'])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True)
    for ax, col, label in [(axes[0], 'rank', 'Frozen LambdaMART rank'),
                           (axes[1], 'momentum_rank', 'Simple momentum rank')]:
        ax.scatter(observed[col], observed.future_price_close_return * 100,
                   s=18, color='#94a3b8', alpha=.65, label='Eligible stock')
        own = 'model_top10' if col == 'rank' else 'momentum_top10'
        selected = observed.loc[observed[own]]
        ax.scatter(selected[col], selected.future_price_close_return * 100,
                   s=42, color='#2563eb', label='Selected at decision')
        winners = observed.loc[observed.hindsight_top10]
        ax.scatter(winners[col], winners.future_price_close_return * 100,
                   s=55, facecolors='none', edgecolors='#d97706', linewidths=1.6,
                   label='Later top 10 (hindsight)')
        ax.axvspan(0, 10.5, alpha=.07, color='#2563eb')
        ax.axhline(ndx_return * 100, color='#475569', linestyle='--', linewidth=1,
                   label='Nasdaq price benchmark')
        ax.set(xlabel=label + ' (1 = highest)', xlim=(0, len(q) + 1))
        ax.grid(alpha=.15)
    axes[0].set_ylabel('Next holding-period PriceClose return (%)')
    axes[0].legend(fontsize=7, loc='lower left')
    fig.suptitle(f'What was selected on {decision.date()}, and what happened by {end.date()}')
    fig.tight_layout()
    fig.savefig(out / 'ranking_vs_outcome.png', dpi=170)
    plt.close(fig)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--decision', default='2024-01-31')
    parser.add_argument('--out', type=Path, default=Path('reports/decision_case/2024-01-31'))
    args = parser.parse_args()
    print(json.dumps(run(args.decision, args.out), indent=2))
