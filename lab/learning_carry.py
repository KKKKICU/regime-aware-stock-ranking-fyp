"""Hypothetical previous-close carry for portfolio-valuation learning only."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .engine import EvaluationError, simulate
from .exit_replay import RUN, load_events, reconcile_events, schedules
from .lseg import verify_snapshot
from .portfolio_size_sensitivity import FROZEN, PLAN as SIZE_PLAN, SIZES, ordered_schedules
from .research import summarize


PLAN = Path('reports/learning_sensitivity/PLAN.md')
OUT_ROOT = Path('artifacts/learning_carry')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def carry_copy(original):
    """Stock-only past-close carry. Original and all leading gaps stay unchanged."""
    filled = original.copy()
    stocks = [name for name in original if not name.startswith('.')]
    valid = original[stocks].notna() & original[stocks].gt(0)
    if not original[stocks].where(valid).equals(original[stocks]):
        raise ValueError('Nonpositive observed stock close needs a separate data audit')
    filled[stocks] = original[stocks].ffill()
    mask = original[stocks].isna() & filled[stocks].notna()
    assert filled.index.equals(original.index) and filled.columns.equals(original.columns)
    assert filled.loc[:, [c for c in original if c.startswith('.')]].equals(
        original.loc[:, [c for c in original if c.startswith('.')]])
    assert filled[stocks].where(~mask).equals(original[stocks])
    return filled, mask


def used_stale_cells(original, filled, schedule, market, strategy, size):
    records = []
    for d, nxt in zip(schedule[:-1], schedule[1:]):
        sessions = original.loc[d['execution']:nxt['execution']].index
        for ric in d['top']:
            missing = original.loc[sessions, ric].isna() & filled.loc[sessions, ric].notna()
            for date in sessions[missing]:
                history = original.loc[:date, ric].dropna()
                assert not history.empty and history.index[-1] < date
                records.append(dict(market=market, strategy=strategy, top_n=size,
                                    decision=d['decision'], date=date, ric=ric,
                                    last_genuine_date=history.index[-1],
                                    last_genuine_close=float(history.iloc[-1]),
                                    carried_close=float(filled.at[date, ric]),
                                    stale_sessions=int(original.index.get_loc(date) -
                                                       original.index.get_loc(history.index[-1])),
                                    scheduled_entry=date == d['execution']))
    return records


def run():
    assert PLAN.is_file() and SIZE_PLAN.is_file()
    source = json.loads((RUN / 'manifest.json').read_text())
    verify_snapshot(Path('data/lseg/snapshots') / source['dataset_id'])
    original = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    filled, mask = carry_copy(original)
    _, events = load_events()
    out = OUT_ROOT / pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    filled.to_csv(out / 'price_close_panel_HYPOTHETICAL_STALE.csv.gz', compression='gzip')
    mask.sum().rename('filled_stock_sessions').loc[lambda x: x.gt(0)].to_csv(out / 'all_filled_stock_counts.csv')
    rows, failures, checks, uses = [], [], [], []
    inputs = [PLAN, Path(__file__), RUN / 'manifest.json', RUN / 'price_close_panel.csv.gz',
              Path('data/processed/security_exit_terms.json')]
    for market, sizes in SIZES.items():
        folder = RUN / market
        inputs += [folder / 'schedule.json', folder / 'monthly_feature_panel.csv.gz',
                   folder / 'lambdamart/predictions.csv']
        benchmark_name = '.NDX' if market == 'ndx' else '.SPX'
        base = schedules(folder)['lambdamart'][0]
        benchmark, _ = simulate(original, base, 10, 'spy', benchmark=benchmark_name)
        for strategy in ('lambdamart', 'momentum'):
            built, _ = ordered_schedules(folder, strategy, sizes)
            for size, schedule in built.items():
                key = f'{market}_{strategy}_top{size}_10bps'
                uses.extend(used_stale_cells(original, filled, schedule, market, strategy, size))
                journal = []
                try:
                    daily, trades = simulate(filled, schedule, 10, 'top', benchmark=benchmark_name,
                                             exit_events=events, exit_journal=journal)
                except EvaluationError as exc:
                    failures.append(dict(market=market, strategy=strategy, top_n=size,
                                         status='BLOCKED_IN_HYPOTHETICAL_SCENARIO', error=str(exc),
                                         first_failure_date=getattr(exc, 'failure_date', '')))
                    print(key, 'BLOCKED', str(exc), flush=True)
                    continue
                check = reconcile_events(filled, daily, trades, 10, events, journal)
                checks.append(dict(market=market, strategy=strategy, top_n=size, **check))
                result = summarize(daily, trades, benchmark, 10)
                rows.append(dict(market=market, strategy=strategy, top_n=size,
                                 status='HYPOTHETICAL_STALE_PRICE', **result))
                daily.to_csv(out / f'{key}_daily.csv')
                trades.to_csv(out / f'{key}_trades.csv', index=False)
                pd.DataFrame(journal).to_csv(out / f'{key}_events.csv', index=False)
                print(key, f'HYPOTHETICAL CAGR {result["cagr"]:.4%}', flush=True)
    pd.DataFrame(rows).to_csv(out / 'metrics_HYPOTHETICAL.csv', index=False)
    pd.DataFrame(failures).to_csv(out / 'failures.csv', index=False)
    pd.DataFrame(checks).to_csv(out / 'reconciliation.csv', index=False)
    pd.DataFrame(uses).drop_duplicates().to_csv(out / 'stale_cells_in_intended_holdings.csv', index=False)
    manifest = dict(experiment='LEARNING-CARRY-1', status='HYPOTHETICAL_ONLY',
                    price_rule='stock-only previous observed close carried across each missing session',
                    primary_results_unchanged=True, model_refit=False, costs_bps=10,
                    dataset=source['dataset_id'], return_convention=source['return_convention'],
                    inputs_sha256={str(p): sha(p) for p in inputs},
                    artifacts_sha256={str(p.relative_to(out)): sha(p) for p in out.iterdir() if p.is_file()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(out, flush=True)
    return out


if __name__ == '__main__':
    run()
