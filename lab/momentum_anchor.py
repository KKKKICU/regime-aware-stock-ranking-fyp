"""Train and replay a momentum-initialized LambdaMART on real PIT observations."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import traceback
import warnings

import numpy as np
import pandas as pd
import xgboost as xgb

from .engine import EvaluationError, decisions, ranking, simulate
from .exit_replay import RUN, load_events, reconcile_events
from .lseg import attribution_from_ledger, verify_snapshot
from .operational_research import membership
from .research import (COMPACT, diagnostics, fit_ranker, grade_targets, model_table,
                       prediction_schedule, split_history, summarize)


PLAN = Path('reports/momentum_anchor/PLAN.md')
FROZEN = Path('artifacts/exit_runs/20261014T195055331137Z')
MODES = ('M0_original_config', 'M1_momentum_anchor')
COSTS = (0, 5, 10, 25)
WINDOWS = {
    'legacy': ('2024-01-31', '2026-01-30'),
    'later': ('2026-01-30', '2026-09-30'),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str, allow_nan=False))


def momentum_prior(frame):
    """Centered contemporary ranks; target/outcome availability is irrelevant."""
    if frame.duplicated(['decision', 'ticker']).any():
        raise ValueError('duplicate monthly candidate')
    if not np.isfinite(frame.mom12_1).all():
        raise ValueError('missing decision-time momentum')
    rank = frame.groupby('decision').mom12_1.rank(method='average')
    count = frame.groupby('decision').mom12_1.transform('size')
    return (rank - (count + 1) / 2) / count


def mature_rows(table, cutoff):
    cutoff = pd.Timestamp(cutoff)
    train = table.loc[table.label_end.lt(cutoff) & table.target.notna()].copy()
    if train.empty:
        raise ValueError('no matured training observations')
    assert train.decision.lt(cutoff).all()
    assert np.isfinite(train[COMPACT + ['momentum_margin', 'target']]).all().all()
    return train.sort_values(['decision', 'ticker']).reset_index(drop=True)


def fit_pair(table, cutoff, folder, tag):
    train = mature_rows(table, cutoff)
    groups = train.groupby('decision', sort=True).size().to_numpy()
    grades = train.groupby('decision').target.transform(grade_targets).to_numpy()
    assert groups.sum() == len(train)
    original, seen = fit_ranker(train, dict(max_depth=3), cutoff)
    anchored = xgb.XGBRanker(**original.get_params())
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        anchored.fit(train[COMPACT], grades, group=groups,
                     base_margin=train.momentum_margin.to_numpy())
    seen += [str(w.message) for w in caught]
    if seen:
        raise ValueError(f'Fit warnings require investigation: {seen}')
    columns = ['decision', 'ticker', 'label_end', 'target', 'momentum_margin'] + COMPACT
    fingerprint = hashlib.sha256(pd.util.hash_pandas_object(
        train[columns], index=False).to_numpy().tobytes()).hexdigest()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    info, models = [], {}
    for mode, model in zip(MODES, (original, anchored)):
        path = folder / f'{tag}_{mode}.json'
        model.save_model(path)
        parameters = {key: ('NaN (library missing sentinel)' if isinstance(value, float)
                           and np.isnan(value) else value)
                      for key, value in model.get_params().items()}
        row = dict(tag=tag, mode=mode, cutoff=str(pd.Timestamp(cutoff)),
                   max_label_end=str(train.label_end.max()), rows=len(train),
                   monthly_groups=len(groups), group_sizes=groups.tolist(),
                   training_rows_sha256=fingerprint, model_sha256=sha(path),
                   model_path=str(path), params=parameters)
        models[mode] = model
        info.append(row)
    assert info[0]['params'] == info[1]['params']
    return models, info


def predict_frame(model, frame, mode):
    """Inference reads only frozen features and the contemporaneous prior."""
    if mode not in MODES:
        raise ValueError('unknown model mode')
    q = frame.copy()
    margin = q.momentum_margin.to_numpy() if mode == MODES[1] else None
    if not np.isfinite(q[COMPACT]).all().all():
        raise ValueError('nonfinite prediction features')
    if margin is not None and not np.isfinite(margin).all():
        raise ValueError('nonfinite momentum prior')
    scores = model.predict(q[COMPACT], base_margin=margin)
    matrix = xgb.DMatrix(q[COMPACT], base_margin=margin)
    pieces = model.get_booster().predict(matrix, pred_contribs=True)
    np.testing.assert_allclose(scores, pieces.sum(axis=1), rtol=0, atol=3e-6)
    q['model'] = mode
    q['prediction'] = scores
    q['base_margin'] = 0. if margin is None else margin
    q['learned_correction'] = scores - q.base_margin
    q['tree_bias'] = pieces[:, -1] - q.base_margin
    for i, feature in enumerate(COMPACT):
        q['contribution_' + feature] = pieces[:, i]
    return q


def rank_diagnostics(predictions):
    rows = []
    for (mode, date), group in predictions.groupby(['model', 'decision'], sort=True):
        row = diagnostics(group).iloc[0].to_dict()
        observed = group.dropna(subset=['target']).sort_values(
            ['target', 'ticker'], ascending=[False, True])
        predicted = group.sort_values(['prediction', 'ticker'], ascending=[False, True])
        winners = set(observed.head(10).ticker)
        row.update(candidates=len(group), missing_outcomes=int(group.target.isna().sum()),
                   later_best10_capture=len(set(predicted.head(10).ticker) & winners))
        rows.append(row)
    return pd.DataFrame(rows)


def build_panel(prices, members, folder):
    schedule = decisions(prices, start=str(members.start.date()),
                         end=str(members.end.date()), membership=members, benchmark='.SPX')
    table = model_table(prices, schedule, members, '.SPX', allow_missing_labels=True)
    old = pd.read_csv(RUN / 'ndx/monthly_feature_panel.csv.gz',
                      parse_dates=['decision', 'execution', 'label_end'])
    prior = table.loc[table.decision.le(old.decision.max()), old.columns]
    old['reason'] = old.reason.fillna('')
    pd.testing.assert_frame_equal(prior.reset_index(drop=True), old.reset_index(drop=True),
                                  check_dtype=False, rtol=1e-10, atol=1e-12)
    table['momentum_margin'] = momentum_prior(table)
    table.to_csv(folder / 'monthly_feature_panel.csv.gz', index=False, compression='gzip')
    write(folder / 'decision_schedule.json', schedule)
    return table, schedule


def train_predictions(table, folder):
    predictions, validations, fit_records = [], [], []
    live_models, live_info = None, None
    test = table.loc[table.decision.dt.year.ge(2024)]
    for year, block in test.groupby(test.decision.dt.year):
        first = block.decision.min()
        train, valid, _ = split_history(table, first)
        earlier, evidence = fit_pair(train, valid.decision.min(), folder / 'models',
                                     f'validation_{year}')
        full_valid = table.loc[table.decision.isin(valid.decision.unique())]
        for record in evidence:
            mode = record['mode']
            v = predict_frame(earlier[mode], full_valid, mode)
            measured = rank_diagnostics(v)
            validations.append(dict(year=int(year), mode=mode, outer_cutoff=str(first),
                train_max_label_end=record['max_label_end'],
                validation_start=str(valid.decision.min()),
                validation_max_label_end=str(full_valid.label_end.max()),
                train_groups=record['monthly_groups'], validation_groups=len(measured),
                ndcg10=float(measured.ndcg10.mean()), rank_ic=float(measured.rank_ic.mean()),
                missing_outcomes=int(measured.missing_outcomes.sum())))
        fit_records.extend(evidence)
        for date, group in block.groupby('decision', sort=True):
            if date == first or date.month in (4, 7, 10):
                live_models, live_info = fit_pair(table, date, folder / 'models',
                                                 f'outer_{date.year}_{date.month:02d}')
                fit_records.extend(live_info)
            for record in live_info:
                mode = record['mode']
                q = predict_frame(live_models[mode], group, mode)
                replay = xgb.XGBRanker()
                replay.load_model(record['model_path'])
                replayed = predict_frame(replay, group, mode)
                error = float(np.max(np.abs(q.prediction - replayed.prediction)))
                assert error < 1e-8
                q['model_id'] = record['tag']
                q['fit_cutoff'] = record['cutoff']
                q['max_training_label_end'] = record['max_label_end']
                q['reload_max_score_error'] = error
                predictions.append(q)
        print(f'Fitted both actual rankers for {year}, {block.decision.nunique()} decisions', flush=True)
    pred = pd.concat(predictions, ignore_index=True)
    pred['rank'] = pred.groupby(['model', 'decision']).prediction.rank(method='first', ascending=False).astype(int)
    pred['selected'] = pred['rank'].le(10)
    pred.to_csv(folder / 'predictions.csv.gz', index=False, compression='gzip')
    pd.DataFrame(validations).to_csv(folder / 'validation.csv', index=False)
    write(folder / 'fit_records.json', fit_records)
    return pred, live_models, live_info


def authenticity(prices, members, table, schedule, pred, models, records, folder):
    source = pd.read_csv(RUN / 'ndx/lambdamart/predictions.csv', parse_dates=['decision'])
    source = source.loc[source.model.eq('lambdamart')].sort_values(['decision', 'ticker'])
    control = pred.loc[pred.model.eq(MODES[0]) & pred.decision.dt.year.le(2025)].sort_values(['decision', 'ticker'])
    assert source[['decision', 'ticker']].reset_index(drop=True).equals(
        control[['decision', 'ticker']].reset_index(drop=True))
    control_error = float(np.max(np.abs(source.prediction.to_numpy() - control.prediction.to_numpy())))
    assert control_error < 1e-7
    first_later = table.loc[table.decision.dt.year.eq(2026), 'decision'].min()
    pending_date = schedule[-1]['decision']
    cases, checks = [], []
    for date in (pred.decision.min(), first_later, pending_date):
        computed = ranking(prices.loc[:date], date, members, '.SPX')
        with_future = ranking(prices, date, members, '.SPX')
        pd.testing.assert_frame_equal(computed[COMPACT], with_future[COMPACT], atol=1e-12, rtol=1e-10)
        if date != pending_date:
            expected = table.loc[table.decision.eq(date)].set_index('ticker').sort_index()
            pd.testing.assert_frame_equal(computed.sort_index()[COMPACT], expected[COMPACT], check_dtype=False,
                                          rtol=1e-10, atol=1e-12)
        else:
            q = computed.reset_index()
            q['decision'] = date
            q['momentum_margin'] = momentum_prior(q)
            for record in records:
                mode = record['mode']
                scored = predict_frame(models[mode], q, mode)
                fake_labels = q.assign(target=np.arange(len(q)) * 1000., label_end=pd.Timestamp('2099-12-31'))
                np.testing.assert_array_equal(scored.prediction,
                    predict_frame(models[mode], fake_labels, mode).prediction)
                scored['model_id'] = record['tag']
                scored['fit_cutoff'] = record['cutoff']
                scored['outcome_status'] = 'PENDING_INCOMPLETE_HOLDING_PERIOD'
                cases.append(scored)
        checks.append(dict(asof=str(date.date()), candidates=len(computed),
                           truncated_source_features_equal=True))
    pending = pd.concat(cases, ignore_index=True)
    pending['rank'] = pending.groupby('model').prediction.rank(method='first', ascending=False).astype(int)
    pending['selected'] = pending['rank'].le(10)
    pending.to_csv(folder / 'latest_pending_predictions.csv', index=False)
    first = pred.loc[pred.decision.eq(first_later)].copy()
    first['realized_rank_observed_only'] = first.groupby('model').target.rank(method='first', ascending=False)
    first.to_csv(folder / 'first_later_case.csv', index=False)
    result = dict(frozen_control_max_score_error=control_error, past_only_checks=checks,
                  pending_asof=str(pending_date.date()), pending_target_mutation_score_error=0.,
                  future_outcomes_used_for_prediction=False)
    write(folder / 'authenticity_checks.json', result)
    return result


def evaluate(prices, members, table, schedule, pred, events, folder):
    rows, failures, checks, concentration = [], [], [], []
    for window, (start, terminal) in WINDOWS.items():
        base = [d for d in schedule if pd.Timestamp(start) <= d['decision'] <= pd.Timestamp(terminal)]
        assert base[0]['decision'] == pd.Timestamp(start) and base[-1]['decision'] == pd.Timestamp(terminal)
        signals = table.loc[table.decision.isin([d['decision'] for d in base[:-1]])].copy()
        signals['model'] = 'momentum'
        signals['prediction'] = signals.mom12_1
        all_scores = pd.concat([pred, signals], ignore_index=True)
        for mode in (*MODES, 'momentum', 'benchmark'):
            selected = base if mode == 'benchmark' else prediction_schedule(base, all_scores, mode)
            path = folder / window / mode
            path.mkdir(parents=True)
            write(path / 'schedule.json', selected)
            for bps in COSTS:
                benchmark, _ = simulate(prices, base, bps, 'spy', membership=members, benchmark='.NDX')
                journal = []
                try:
                    daily, trades = simulate(prices, selected, bps,
                        'spy' if mode == 'benchmark' else 'top', membership=members,
                        benchmark='.NDX', exit_events=events, exit_journal=journal)
                except EvaluationError as exc:
                    failed = dict(window=window, model=mode, bps=bps, error=str(exc), status='BLOCKED')
                    match = re.search(r'\d{4}-\d{2}-\d{2}', str(exc))
                    date = getattr(exc, 'failure_date', None) or (match.group() if match else None)
                    if date:
                        prefix_prices = prices.loc[prices.index < pd.Timestamp(date)]
                        prefix_journal = []
                        prefix, trades = simulate(prefix_prices, selected, bps,
                            'spy' if mode == 'benchmark' else 'top', membership=members,
                            benchmark='.NDX', exit_events=events, exit_journal=prefix_journal)
                        if len(prefix):
                            check = reconcile_events(prices, prefix, trades, bps, events, prefix_journal)
                            checks.append(dict(window=window, model=mode, bps=bps, prefix=True, **check))
                            prefix.to_csv(path / f'prefix_{bps}bps_daily.csv')
                            trades.to_csv(path / f'prefix_{bps}bps_trades.csv', index=False)
                            write(path / f'prefix_{bps}bps_events.json', prefix_journal)
                            failed.update(last_verified_date=str(prefix.index[-1].date()),
                                          prefix_wealth=float(prefix.equity.iloc[-1]))
                    failures.append(failed)
                    print(window, mode, bps, 'BLOCKED', str(exc), flush=True)
                    continue
                check = reconcile_events(prices, daily, trades, bps, events, journal)
                checks.append(dict(window=window, model=mode, bps=bps, prefix=False, **check))
                result = summarize(daily, trades, benchmark, bps)
                result.update(window=window, model=mode, status='COMPLETE',
                    start=str(daily.index[0].date()), end=str(daily.index[-1].date()),
                    decision_months=len(base)-1)
                rows.append(result)
                daily.to_csv(path / f'{bps}bps_daily.csv')
                trades.to_csv(path / f'{bps}bps_trades.csv', index=False)
                write(path / f'{bps}bps_events.json', journal)
                if window == 'legacy' and mode == MODES[0]:
                    frozen = pd.read_csv(FROZEN / f'ndx/lambdamart_{bps}bps_daily.csv',
                                         index_col=0, parse_dates=True)
                    np.testing.assert_allclose(daily.equity, frozen.equity, rtol=0, atol=1e-10)
                if bps == 10:
                    attribution, totals = attribution_from_ledger(daily)
                    attribution.to_csv(path / 'security_contributions.csv')
                    positive = attribution.drop(index=['COST', 'CASH'], errors='ignore').wealth_contribution
                    positive = positive.loc[positive.gt(0)].sort_values(ascending=False)
                    for top in (1, 5, 10):
                        subtotal = float(positive.head(top).sum())
                        concentration.append(dict(window=window, model=mode, top=top,
                            positive_profit_share=subtotal / positive.sum() if len(positive) else 0.,
                            net_gain_share=subtotal / totals['net_gain'] if totals['net_gain'] else None,
                            names=';'.join(positive.head(top).index)))
                print(window, mode, bps, f'total={result["total"]:.3%}', flush=True)
    metrics = pd.DataFrame(rows)
    for _, group in metrics.groupby(['window', 'model']):
        assert group.sort_values('bps').terminal_wealth.diff().dropna().le(1e-10).all()
    metrics.to_csv(folder / 'metrics.csv', index=False)
    write(folder / 'failures.json', failures)
    pd.DataFrame(checks).to_csv(folder / 'reconciliation.csv', index=False)
    pd.DataFrame(concentration).to_csv(folder / 'concentration.csv', index=False)
    return len(failures)


def run():
    folder = Path('artifacts/momentum_anchor') / pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    folder.mkdir(parents=True)
    config = dict(experiment='MOMENTUM-ANCHOR-1', depth=3, features=COMPACT,
        margin='(average rank of mom12_1 - (N+1)/2) / N; full contemporaneous eligible group',
        windows=WINDOWS, costs=COSTS, seed=42, model_change='base_margin during training and prediction',
        dataset_id='66d5c0c2d8af723b0ad2', execution='monthly; next-session-close; equal Top10',
        return_convention='LSEG PriceClose plus reviewed exits; no dividend adjustment invented',
        git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        versions={name: importlib.metadata.version(name) for name in
                  ('xgboost', 'numpy', 'pandas', 'scikit-learn')})
    write(folder / 'config.json', config)
    inputs = [PLAN, Path(__file__), Path('lab/research.py'), Path('lab/engine.py'),
              Path('lab/exit_accounting.py'), Path('data/processed/security_exit_terms.json')]
    frozen = {str(p): sha(p) for root in (RUN, FROZEN) for p in root.rglob('*') if p.is_file()}
    registration = dict(registered_before_execution=True, inputs_sha256={str(p): sha(p) for p in inputs})
    write(folder / 'registration.json', registration)
    (folder / 'runner_source.py').write_text(Path(__file__).read_text())
    write(folder / 'frozen_hashes.json', frozen)
    manifest = dict(experiment=config['experiment'], status='RUNNING', config=config,
                    input_sha256=registration['inputs_sha256'])
    try:
        verify_snapshot(Path('data/lseg/snapshots') / config['dataset_id'])
        prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
        members = membership('ndx', prices)
        table, schedule = build_panel(prices, members, folder)
        test = table.loc[table.decision.dt.year.ge(2024)]
        assert test.decision.nunique() == 32
        assert test.loc[test.decision.dt.year.eq(2026)].decision.nunique() == 8
        pred, models, records = train_predictions(table, folder)
        control = test.copy()
        control['model'] = 'momentum'
        control['prediction'] = control.mom12_1
        rank_diagnostics(pd.concat([pred, control], ignore_index=True)).to_csv(
            folder / 'ranking_diagnostics.csv', index=False)
        authenticity(prices, members, table, schedule, pred, models, records, folder)
        _, events = load_events()
        failures = evaluate(prices, members, table, schedule, pred, events, folder)
        assert all(sha(path) == expected for path, expected in frozen.items())
        manifest.update(status='COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
                        source_outputs_unchanged=len(frozen), blocked_portfolio_cost_cases=failures)
    except Exception as exc:
        manifest.update(status='FAILED', error=repr(exc))
        (folder / 'failure.txt').write_text(traceback.format_exc())
        raise
    finally:
        manifest['artifacts_sha256'] = {str(p.relative_to(folder)): sha(p)
            for p in folder.rglob('*') if p.is_file() and p.name != 'manifest.json'}
        write(folder / 'manifest.json', manifest)
        print(folder, flush=True)
    return folder


if __name__ == '__main__':
    run()
