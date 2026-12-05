"""Deterministic diagnostics for both registered paper-transfer runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .exit_replay import RUN, schedules
from .paper_transfer import FROZEN


FIRST = Path('artifacts/paper_transfer/20261029T065516749312Z')
CORRECTED = Path('artifacts/paper_transfer/20261029T065829101106Z')
OUT = Path('reports/paper_transfer')
COLORS = {'frozen_A': '#2563eb', 'momentum': '#f97316', 'benchmark': '#64748b',
          'P0_equal_signal_ranks': '#14b8a6', 'P1_features': '#a855f7',
          'P2_objective': '#eab308', 'P3_deciles': '#ef4444'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify(root):
    m = json.loads((root / 'manifest.json').read_text())
    for name, expected in m['artifacts_sha256'].items():
        assert sha(root / name) == expected, (root, name)
    return len(m['artifacts_sha256'])


def wealth(path):
    return pd.read_csv(path, index_col=0, parse_dates=True).equity


def run():
    counts = {str(root): verify(root) for root in (RUN, FROZEN, FIRST, CORRECTED)}
    first_source_hash = json.loads((FIRST / 'manifest.json').read_text())['inputs_sha256'][
        '/Users/shihongwong/FYP BUILDING (Codex)/stock_relationship_lab/lab/paper_transfer.py']
    assert sha(OUT / 'source_first_pass.py') == first_source_hash
    counts['archived_first_pass_source'] = 1
    (OUT / 'source_hash_verification.json').write_text(json.dumps(counts, indent=2))
    metrics = []
    for label, root in [('span_approximation', FIRST), ('paper_alpha', CORRECTED)]:
        frame = pd.read_csv(root / 'metrics.csv')
        frame['run_type'] = label
        metrics.append(frame)
        for _, group in frame.groupby('variant'):
            ordered = group.sort_values('bps')
            assert ordered.terminal_wealth.diff().dropna().le(1e-10).all()
    combined = pd.concat(metrics, ignore_index=True)
    combined.to_csv(OUT / 'run_comparison.csv', index=False)
    check = pd.read_csv(CORRECTED / 'reconciliation.csv')
    assert len(check) == 16 and check.max_wealth_error.max() < 1e-9
    fits = pd.read_csv(CORRECTED / 'fits.csv', parse_dates=['cutoff', 'max_label_end'])
    assert len(fits) == 24 and fits.max_label_end.lt(fits.cutoff).all()
    validation = pd.read_csv(CORRECTED / 'validation.csv', parse_dates=['validation_max_label_end', 'outer_cutoff'])
    assert len(validation) == 6 and validation.validation_max_label_end.lt(validation.outer_cutoff).all()
    selected = {
        'frozen_A': wealth(FROZEN / 'ndx/lambdamart_10bps_daily.csv'),
        'momentum': wealth(FROZEN / 'ndx/momentum_matched_10bps_daily.csv'),
        'benchmark': wealth(FROZEN / 'ndx/benchmark_10bps_daily.csv'),
    }
    for name in COLORS:
        if name.startswith('P'):
            selected[name] = wealth(CORRECTED / name / '10bps_daily.csv')
    for curve in selected.values():
        assert curve.index.equals(selected['frozen_A'].index)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for name, curve in selected.items():
        ax.plot(curve.index, curve, label=name.replace('_', ' '), color=COLORS[name],
                linewidth=2 if name in ('frozen_A', 'momentum', 'P2_objective') else 1.5)
    ax.set(title='Nasdaq PIT: paper-inspired variants versus frozen controls (10 bps)',
           ylabel='Wealth from 1 initial unit', xlabel='Date')
    ax.grid(alpha=.2)
    ax.legend(ncol=2, fontsize=8)
    fig.tight_layout()
    folder = OUT / 'figures'
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / 'wealth_comparison.png', dpi=160)
    plt.close(fig)
    diag = pd.read_csv(CORRECTED / 'ranking_diagnostics.csv')
    means = diag[diag.grades.eq(5)].groupby('variant')[['ndcg10', 'rank_ic']].mean()
    means.to_csv(OUT / 'ranking_summary.csv')
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, metric in zip(axes, ['ndcg10', 'rank_ic']):
        vals = means[metric]
        ax.bar(vals.index, vals, color=[COLORS[x] for x in vals.index])
        ax.set_title('Mean NDCG@10, common five grades' if metric == 'ndcg10' else 'Mean monthly Rank IC')
        ax.tick_params(axis='x', labelrotation=28)
        ax.grid(axis='y', alpha=.2)
    fig.tight_layout()
    fig.savefig(folder / 'ranking_quality.png', dpi=160)
    plt.close(fig)
    controls = schedules(RUN / 'ndx')
    momentum = {d['decision']: set(d['top']) for d in controls['momentum_matched'][0][:-1]}
    frozen = {d['decision']: set(d['top']) for d in controls['lambdamart'][0][:-1]}
    overlap = []
    for name in [x for x in COLORS if x.startswith('P')]:
        rows = json.loads((CORRECTED / name / 'schedule.json').read_text())[:-1]
        for row in rows:
            date = pd.Timestamp(row['decision'])
            chosen = set(row['top'])
            overlap.append(dict(variant=name, decision=date, overlap_momentum=len(chosen & momentum[date]),
                                overlap_frozen_A=len(chosen & frozen[date])))
    pd.DataFrame(overlap).to_csv(OUT / 'overlap.csv', index=False)
    years = []
    for name, curve in selected.items():
        r = curve.pct_change(fill_method=None).fillna(curve.iloc[0] - 1)
        for year, group in r.groupby(r.index.year):
            years.append(dict(variant=name, calendar_year=int(year), sessions=len(group),
                              compounded_return=float((1 + group).prod() - 1),
                              partial_year=year in (2024, 2026)))
    pd.DataFrame(years).to_csv(OUT / 'calendar_year_returns.csv', index=False)
    print(json.dumps(counts, indent=2), flush=True)
    return OUT


if __name__ == '__main__':
    run()
