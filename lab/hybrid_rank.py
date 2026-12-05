"""Exploratory rank blends from saved PIT scores; the frozen model is never fit."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from .engine import EvaluationError, block_interval, simulate
from .exit_replay import RUN, load_events, reconcile_events
from .lseg import Membership, attribution_from_ledger, verify_snapshot
from .research import diagnostics, summarize
from .security_exits import frozen_schedules

BASE = Path('artifacts/exit_runs/20261014T195055331137Z')
MULTI = Path('artifacts/experiment_lab/20261016T162232871937Z/ndx_B_multi_momentum_2c5472c9')
SNAPSHOT = Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2')
POINTER = Path('data/processed/latest_hybrid_rank.json')
PLAN = Path('reports/hybrid/PLAN.md')
VARIANTS = ('lambdamart_plus_mom12_1', 'lambdamart_plus_multi_momentum')
COSTS = (0, 5, 10, 25)
CONFIG = {
    'id': 'HYBRID-RANK-1', 'market': 'ndx', 'blend_weight_lambdamart': .5,
    'variants': list(VARIANTS), 'cost_bps': list(COSTS), 'top_n': 10,
    'ranking': 'within-decision percentile; higher is better; exact-RIC ascending tie break',
    'decision_frequency': 'saved monthly', 'execution': 'next supplied exchange close',
    'model_refit': False, 'validation': 'exploratory inspected period; no untouched confirmation',
    'return_convention': 'LSEG PriceClose plus reviewed exits; no certified total returns',
}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str))

def get_run():
    return Path(json.loads(POINTER.read_text())['path'])

def frozen_inputs():
    inputs = [PLAN, RUN/'manifest.json', RUN/'price_close_panel.csv.gz',
              RUN/'ndx/schedule.json', RUN/'ndx/monthly_feature_panel.csv.gz',
              RUN/'ndx/lambdamart/predictions.csv', RUN/'ndx/observed_membership_intervals.csv',
              Path('data/processed/security_exit_terms.json'),
              MULTI/'schedule.json', MULTI/'metrics.csv']
    for name in ('lambdamart', 'momentum_matched', 'benchmark'):
        for bps in COSTS:
            inputs.append(BASE/f'ndx/{name}_{bps}bps_daily.csv')
    return inputs

def register():
    if POINTER.exists():
        raise ValueError('Hybrid study already registered; resume or archive it before a new study')
    verify_snapshot(SNAPSHOT)
    frozen = {str(p): sha(p) for p in frozen_inputs()}
    out = Path('artifacts/hybrid_rank')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    save(out/'config.json', CONFIG)
    save(out/'frozen_inputs.json', frozen)
    save(out/'registration.json', {
        'git': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'plan_sha256': sha(PLAN), 'runner_sha256': sha(__file__),
        'registered_before_returns': True,
    })
    save(POINTER, {'path': str(out)})
    print('REGISTERED', out, flush=True)
    return out

def percentile(values):
    """Average ties, same cross section and orientation for every input score."""
    if values.isna().any() or not np.isfinite(values).all():
        raise ValueError('Nonfinite decision score')
    return values.rank(pct=True, method='average')

def score_decision(group):
    """Scores depend only on saved decision-date predictions/features, never target."""
    g = group.copy()
    assert g.ticker.is_unique and g.decision.nunique() == 1
    m = percentile(g.prediction)
    one = percentile(g.mom12_1)
    composite = g[['mom12_1', 'mom6', 'mom1']].rank(pct=True, method='average').mean(axis=1)
    three = percentile(composite)
    return {
        VARIANTS[0]: (m+one)/2,
        VARIANTS[1]: (m+three)/2,
    }, pd.DataFrame({'ticker': g.ticker, 'lambdamart_percentile': m,
                     'mom12_1_percentile': one, 'multi_momentum_percentile': three}, index=g.index)

def schedules_and_scores():
    sources = frozen_schedules(RUN/'ndx')
    original = sources['lambdamart'][0]
    momentum = sources['momentum_matched'][0]
    multi = json.loads((MULTI/'schedule.json').read_text())
    pred = pd.read_csv(RUN/'ndx/lambdamart/predictions.csv', parse_dates=['decision', 'execution', 'label_end'])
    pred = pred[pred.model.eq('lambdamart')]
    assert len(original) == len(momentum) == len(multi) == 25
    assert pred[['decision', 'ticker']].duplicated().sum() == 0
    schedules = {v: [] for v in VARIANTS}
    score_rows = []
    overlaps = []
    for i, decision in enumerate(original[:-1]):
        date = decision['decision']
        g = pred[pred.decision.eq(date)].copy()
        assert set(g.ticker) == set(decision['eligible']) == set(momentum[i]['eligible']) == set(multi[i]['eligible'])
        assert g.sort_values(['prediction', 'ticker'], ascending=[False, True]).ticker.head(10).tolist() == decision['top']
        assert g.sort_values(['mom12_1', 'ticker'], ascending=[False, True]).ticker.head(10).tolist() == momentum[i]['top']
        composite = g[['mom12_1', 'mom6', 'mom1']].rank(pct=True, method='average').mean(axis=1)
        g['composite'] = composite
        assert g.sort_values(['composite', 'ticker'], ascending=[False, True]).ticker.head(10).tolist() == multi[i]['top']
        variants, components = score_decision(g)
        for name, values in variants.items():
            g['hybrid_score'] = values
            top = g.sort_values(['hybrid_score', 'ticker'], ascending=[False, True]).ticker.head(10).tolist()
            schedules[name].append(dict(decision, top=top))
            s = g[['decision', 'execution', 'label_end', 'ticker', 'target', 'hybrid_score']].copy()
            s = s.rename(columns={'hybrid_score': 'prediction'})
            s['model'] = name
            s['rank'] = s.prediction.rank(method='min', ascending=False).astype(int)
            s['selected'] = s.ticker.isin(top)
            s = s.join(components.drop(columns='ticker'))
            score_rows.append(s)
            overlaps.append(dict(variant=name, decision=str(date.date()),
                                 vs_lambdamart=len(set(top)&set(decision['top'])),
                                 vs_momentum=len(set(top)&set(momentum[i]['top'])),
                                 vs_multi_momentum=len(set(top)&set(multi[i]['top']))))
    for name in VARIANTS:
        schedules[name].append(original[-1])  # Same endpoint; final row is never an order.
    return schedules, pd.concat(score_rows, ignore_index=True), pd.DataFrame(overlaps)

def period_comparisons(out, schedules):
    """Descriptive matched holding-period contrasts; never select a variant."""
    dates = pd.to_datetime([d['execution'] for d in schedules[VARIANTS[0]]])
    paths = {
        VARIANTS[0]: out/VARIANTS[0]/'10bps_daily.csv',
        VARIANTS[1]: out/VARIANTS[1]/'10bps_daily.csv',
        'lambdamart': BASE/'ndx/lambdamart_10bps_daily.csv',
        'momentum_matched': BASE/'ndx/momentum_matched_10bps_daily.csv',
        'benchmark': BASE/'ndx/benchmark_10bps_daily.csv',
        'multi_momentum': MULTI/'10bps_daily.csv',
    }
    returns = {}
    for name, path in paths.items():
        daily = pd.read_csv(path, index_col=0, parse_dates=True)
        wealth = daily.loc[dates, 'equity'].to_numpy()
        assert len(wealth) == 25 and np.isfinite(wealth).all() and (wealth > 0).all()
        returns[name] = wealth[1:]/wealth[:-1]-1
    contrasts = []
    splits = []
    for name in VARIANTS:
        x = returns[name]
        splits.append(dict(variant=name, first12=float(np.prod(1+x[:12])-1),
                           last12=float(np.prod(1+x[12:])-1), positive_periods=int((x > 0).sum()),
                           note='execution-close periods; initial entry cost precedes first period'))
        for control in ('lambdamart', 'momentum_matched', 'multi_momentum', 'benchmark'):
            gap = x-returns[control]
            low, high = block_interval(gap, block=6, reps=2000, seed=42)
            contrasts.append(dict(variant=name, control=control, mean_period_difference=float(gap.mean()),
                                  ci_low=float(low), ci_high=float(high), periods=len(gap),
                                  block=6, resamples=2000, seed=42,
                                  interpretation='descriptive; inspected historical period'))
    pd.DataFrame(contrasts).to_csv(out/'period_comparisons.csv', index=False)
    pd.DataFrame(splits).to_csv(out/'period_splits.csv', index=False)

def evaluate():
    out = get_run()
    assert json.loads((out/'config.json').read_text()) == CONFIG
    frozen = json.loads((out/'frozen_inputs.json').read_text())
    assert all(sha(p) == digest for p, digest in frozen.items()), 'Frozen input changed'
    verify_snapshot(SNAPSHOT)
    prices = pd.read_csv(RUN/'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    intervals = pd.read_csv(RUN/'ndx/observed_membership_intervals.csv')
    membership = Membership(intervals, pd.to_datetime(intervals['join']).min(), pd.Timestamp('2026-10-01')).require_valid()
    _, events = load_events()
    schedules, scores, overlaps = schedules_and_scores()
    scores.to_csv(out/'scores.csv', index=False)
    overlaps.to_csv(out/'overlaps.csv', index=False)
    diagnostics(scores).to_csv(out/'ranking_diagnostics.csv', index=False)
    metrics = []
    checks = []
    failures = []
    concentration = []
    for name, schedule in schedules.items():
        folder = out/name
        folder.mkdir(exist_ok=True)
        save(folder/'schedule.json', schedule)
        for d in schedule:
            if not set(d['top']) | set(d['eligible']) <= membership.members(d['decision']):
                raise ValueError('Nonmember in registered schedule')
        for bps in COSTS:
            journal = []
            try:
                daily, trades = simulate(prices, schedule, bps, 'top', membership=membership,
                                         benchmark='.NDX', exit_events=events, exit_journal=journal)
            except EvaluationError as exc:
                match = re.search(r'\d{4}-\d{2}-\d{2}', str(exc))
                failure_date = getattr(exc, 'failure_date', None) or (match.group() if match else None)
                failure = dict(variant=name, bps=bps, status='BLOCKED', error=str(exc),
                               first_unpriced_date=failure_date,
                               last_verified_equity=getattr(exc, 'last_verified_equity', None))
                if failure_date:
                    prefix = prices.loc[prices.index < pd.Timestamp(failure_date)]
                    if len(prefix) and prefix.index[-1] >= schedule[0]['execution']:
                        prefix_journal = []
                        pre, pre_trades = simulate(prefix, schedule, bps, 'top', membership=membership,
                                                   benchmark='.NDX', exit_events=events,
                                                   exit_journal=prefix_journal)
                        checked = reconcile_events(prices, pre, pre_trades, bps, events, prefix_journal)
                        assert abs(pre.equity.iloc[-1]-failure['last_verified_equity']) < 1e-9
                        pre.to_csv(folder/f'{bps}bps_prefix_daily.csv')
                        pre_trades.to_csv(folder/f'{bps}bps_prefix_trades.csv', index=False)
                        failure.update(prefix_end=str(pre.index[-1].date()), prefix_equity=float(pre.equity.iloc[-1]))
                        checks.append(dict(variant=name, bps=bps, prefix=True, **checked))
                failures.append(failure)
                continue
            checked = reconcile_events(prices, daily, trades, bps, events, journal)
            checks.append(dict(variant=name, bps=bps, prefix=False, **checked))
            benchmark, _ = simulate(prices, schedule, bps, 'spy', membership=membership, benchmark='.NDX')
            saved_benchmark = pd.read_csv(BASE/f'ndx/benchmark_{bps}bps_daily.csv')
            assert np.allclose(benchmark.equity.to_numpy(), saved_benchmark.equity.to_numpy(), rtol=0, atol=1e-12)
            result = summarize(daily, trades, benchmark, bps)
            metrics.append(dict(variant=name, status='COMPLETE',
                                start=str(daily.index[0].date()), end=str(daily.index[-1].date()), **result))
            daily.to_csv(folder/f'{bps}bps_daily.csv')
            trades.to_csv(folder/f'{bps}bps_trades.csv', index=False)
            save(folder/f'{bps}bps_events.json', journal)
            if bps == 10:
                attr, summary = attribution_from_ledger(daily)
                attr.to_csv(folder/'10bps_attribution.csv')
                gains = attr.drop(index=['CASH', 'COST'], errors='ignore').wealth_contribution
                positives = gains[gains > 0].sort_values(ascending=False)
                for top in (1, 5, 10):
                    value = float(positives.head(top).sum())
                    concentration.append(dict(variant=name, top=top, contribution=value,
                                              positive_profit_share=value/positives.sum(),
                                              net_gain_share=value/summary['net_gain'] if summary['net_gain'] else None,
                                              names=';'.join(positives.head(top).index)))
        print('EVALUATED', name, flush=True)
    pd.DataFrame(metrics).to_csv(out/'metrics.csv', index=False)
    pd.DataFrame(checks).to_csv(out/'reconciliation.csv', index=False)
    pd.DataFrame(failures).to_csv(out/'failures.csv', index=False)
    pd.DataFrame(concentration).to_csv(out/'concentration.csv', index=False)
    if all((out/name/'10bps_daily.csv').exists() for name in VARIANTS):
        period_comparisons(out, schedules)
    assert all(sha(p) == digest for p, digest in frozen.items()), 'Frozen input changed after run'
    summary = dict(complete_scenarios=len(metrics), blocked_scenarios=len(failures),
                   accounting_checks=len(checks), max_wealth_error=max(x['max_wealth_error'] for x in checks),
                   frozen_input_files_unchanged=len(frozen), model_refit=False,
                   prediction_control_months=24, momentum_control_months=24, multi_control_months=24)
    save(out/'execution_summary.json', summary)
    print('EXECUTED', out, summary, flush=True)
    return out

def verify():
    out = get_run()
    manifest = json.loads((out/'manifest.json').read_text())
    assert sha(__file__) == manifest['runner_sha256']
    assert sha('reports/hybrid/RESULTS.md') == manifest['report_sha256']
    assert sha('reports/hybrid/REGISTER.csv') == manifest['hybrid_register_sha256']
    assert sha(MULTI/'10bps_daily.csv') == manifest['comparison_source_sha256']
    assert all(sha(p) == h for p, h in json.loads((out/'frozen_inputs.json').read_text()).items())
    assert all(sha(out/p) == h for p, h in manifest['artifacts_sha256'].items())
    summary = json.loads((out/'execution_summary.json').read_text())
    assert summary['complete_scenarios'] == len(COSTS)*len(VARIANTS)
    assert summary['blocked_scenarios'] == 0
    assert summary['accounting_checks'] == len(COSTS)*len(VARIANTS)
    assert summary['max_wealth_error'] < 1e-9
    print('VERIFIED', out, summary, flush=True)
    return out

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('register', 'run', 'verify'))
    action = parser.parse_args().action
    register() if action == 'register' else evaluate() if action == 'run' else verify()
