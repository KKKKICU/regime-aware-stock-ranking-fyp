"""Replay frozen PIT rankings at pre-registered portfolio sizes, without refitting."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .engine import EvaluationError, simulate
from .exit_replay import RUN, load_events, reconcile_events, schedules
from .lseg import verify_snapshot
from .research import grade_targets, summarize


PLAN = Path('reports/portfolio_size/PLAN.md')
FROZEN = Path('artifacts/exit_runs/20261014T195055331137Z')
SIZES = {'ndx': (10, 20), 'sp500': (10, 20, 50)}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ordered_schedules(folder, strategy, sizes):
    frozen = schedules(folder)
    original = frozen['lambdamart'][0]
    if strategy == 'lambdamart':
        frame = pd.read_csv(folder / 'lambdamart/predictions.csv', parse_dates=['decision'])
        frame = frame[frame.model.eq('lambdamart')]
        score = 'prediction'
        control = original
    else:
        frame = pd.read_csv(folder / 'monthly_feature_panel.csv.gz', parse_dates=['decision'])
        score = 'mom12_1'
        control = frozen['momentum_matched'][0]
    by_date = {date: g.sort_values([score, 'ticker'], ascending=[False, True]).ticker.tolist()
               for date, g in frame.groupby('decision')}
    built = {size: [] for size in sizes}
    coverage = []
    for d, expected in zip(original[:-1], control[:-1]):
        ranking = by_date[d['decision']]
        assert set(ranking) == set(d['eligible']) and len(ranking) == len(set(ranking))
        assert ranking[:10] == expected['top'], (strategy, d['decision'])
        assert len(ranking) >= max(sizes)
        coverage.append(dict(decision=d['decision'], eligible_count=len(ranking),
                             index_member_count=len(d['index_members'])))
        for size in sizes:
            chosen = ranking[:size]
            assert set(chosen) <= set(d['eligible'])
            assert chosen[:10] == ranking[:10]
            built[size].append(dict(d, top=chosen))
    for size in sizes:
        built[size].append(dict(original[-1]))
    return built, pd.DataFrame(coverage)


def observed_rank_diagnostics(folder, strategy, sizes):
    """Descriptive score quality where a matured outcome exists; never fill labels."""
    from sklearn.metrics import ndcg_score
    if strategy == 'lambdamart':
        frame = pd.read_csv(folder / 'lambdamart/predictions.csv', parse_dates=['decision'])
        frame = frame[frame.model.eq('lambdamart')]
        score = 'prediction'
    else:
        frame = pd.read_csv(folder / 'monthly_feature_panel.csv.gz', parse_dates=['decision'])
        first = pd.read_csv(folder / 'lambdamart/predictions.csv', usecols=['decision']).decision.min()
        frame = frame[frame.decision.ge(pd.Timestamp(first))]
        score = 'mom12_1'
    rows = []
    for decision, group in frame.groupby('decision'):
        observed = group.dropna(subset=['target'])
        grades = grade_targets(observed.target)
        for size in sizes:
            rows.append(dict(decision=decision, strategy=strategy, cutoff=size,
                             observed=len(observed), missing_outcomes=len(group) - len(observed),
                             ndcg=float(ndcg_score([grades.to_numpy()], [observed[score].to_numpy()],
                                                   k=size, ignore_ties=False)),
                             rank_ic=float(observed[score].corr(observed.target, method='spearman'))))
    return pd.DataFrame(rows)


def run():
    plan_hash = digest(PLAN)
    manifest = json.loads((RUN / 'manifest.json').read_text())
    verify_snapshot(Path('data/lseg/snapshots') / manifest['dataset_id'])
    prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    _, events = load_events()
    out = Path('artifacts/portfolio_size') / pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = [PLAN, Path(__file__), RUN / 'manifest.json', RUN / 'price_close_panel.csv.gz',
              Path('data/processed/security_exit_terms.json')]
    results = []
    failures = []
    checks = []
    coverages = []
    rank_diagnostics = []
    for market, sizes in SIZES.items():
        folder = RUN / market
        inputs += [folder / 'schedule.json', folder / 'monthly_feature_panel.csv.gz',
                   folder / 'lambdamart/predictions.csv']
        benchmark_name = '.NDX' if market == 'ndx' else '.SPX'
        benchmark_schedule = schedules(folder)['lambdamart'][0]
        benchmark, _ = simulate(prices, benchmark_schedule, 10, 'spy', benchmark=benchmark_name)
        frozen_benchmark = pd.read_csv(FROZEN / market / 'benchmark_10bps_daily.csv', index_col=0, parse_dates=True)
        np.testing.assert_allclose(benchmark.equity, frozen_benchmark.equity, rtol=0, atol=1e-10)
        for strategy in ('lambdamart', 'momentum'):
            built, coverage = ordered_schedules(folder, strategy, sizes)
            quality = observed_rank_diagnostics(folder, strategy, sizes)
            quality.insert(0, 'market', market)
            rank_diagnostics.append(quality)
            coverage.insert(0, 'market', market)
            coverage.insert(1, 'strategy', strategy)
            coverages.append(coverage)
            for size, schedule in built.items():
                name = f'{market}_{strategy}_top{size}_10bps'
                journal = []
                try:
                    daily, trades = simulate(prices, schedule, 10, 'top', benchmark=benchmark_name,
                                             exit_events=events, exit_journal=journal)
                except EvaluationError as exc:
                    first = pd.Timestamp(getattr(exc, 'failure_date', str(exc).split()[0]))
                    remaining = sum(d['execution'] <= first for d in schedule[:-1])
                    failures.append(dict(market=market, strategy=strategy, top_n=size,
                                         status='BLOCKED_NO_SUBSTITUTION', first_failure_date=str(first.date()),
                                         error=str(exc), blocked_securities=getattr(exc, 'blocked_securities', []),
                                         completed_decisions_before_failure=remaining - 1,
                                         affected_decisions=len(schedule) - remaining,
                                         intended_decisions=len(schedule) - 1))
                    print(name, 'BLOCKED', str(exc), flush=True)
                    continue
                check = reconcile_events(prices, daily, trades, 10, events, journal)
                checks.append(dict(market=market, strategy=strategy, top_n=size, **check))
                if size == 10 and (FROZEN / market / f'{strategy if strategy == "lambdamart" else "momentum_matched"}_10bps_daily.csv').exists():
                    frozen_path = FROZEN / market / f'{strategy if strategy == "lambdamart" else "momentum_matched"}_10bps_daily.csv'
                    frozen = pd.read_csv(frozen_path, index_col=0, parse_dates=True)
                    np.testing.assert_allclose(daily.equity, frozen.equity, rtol=0, atol=1e-10)
                m = summarize(daily, trades, benchmark, 10)
                results.append(dict(market=market, strategy=strategy, top_n=size, status='COMPLETE', **m))
                daily.to_csv(out / f'{name}_daily.csv')
                trades.to_csv(out / f'{name}_trades.csv', index=False)
                pd.DataFrame(journal).to_csv(out / f'{name}_events.csv', index=False)
                print(name, 'COMPLETE', f'CAGR {m["cagr"]:.4%}', flush=True)
    pd.DataFrame(results).to_csv(out / 'metrics.csv', index=False)
    pd.DataFrame(failures).to_csv(out / 'failures.csv', index=False)
    pd.DataFrame(checks).to_csv(out / 'reconciliation.csv', index=False)
    pd.concat(coverages).to_csv(out / 'candidate_coverage.csv', index=False)
    pd.concat(rank_diagnostics).to_csv(out / 'ranking_diagnostics.csv', index=False)
    provenance = dict(experiment='PORTFOLIO-SIZE-1', plan_sha256=plan_hash,
                      dataset_id=manifest['dataset_id'], model_refit=False, cost_bps=10,
                      sizes=SIZES, frozen_run=str(RUN), reviewed_events=str(FROZEN),
                      return_convention=manifest['return_convention'],
                      inputs_sha256={str(p): digest(p) for p in inputs},
                      artifacts_sha256={str(p.relative_to(out)): digest(p) for p in out.iterdir() if p.is_file()})
    (out / 'manifest.json').write_text(json.dumps(provenance, indent=2))
    print(out, flush=True)
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
