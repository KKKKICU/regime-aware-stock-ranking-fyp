"""Validation-first LambdaMART gain ablation; genuine fits, frozen PIT data."""
from __future__ import annotations

import importlib.metadata
import json
from pathlib import Path
import subprocess
import traceback
import warnings

import numpy as np
import pandas as pd
from sklearn.metrics import ndcg_score
import xgboost as xgb

from .engine import ranking
from .exit_replay import RUN, load_events
from .experiment_lab import evaluate
from .lseg import verify_snapshot
from .momentum_anchor import FROZEN, WINDOWS, mature_rows, sha, write
from .operational_research import membership
from .research import COMPACT, fit_ranker, grade_targets, prediction_schedule, split_history


SOURCE = Path('artifacts/momentum_anchor/20261101T100324115767Z')
PLAN = Path('reports/objective_alignment/PLAN.md')
PDF = Path('/Users/shihongwong/FPY/Final Year Project Investigation Report (Wong Shi Hong TP071359).pdf')
MODES = ('G0_linear', 'G1_exponential')


def metric_values(grades, scores):
    grades = np.asarray(grades)
    scores = np.asarray(scores)
    if not np.isfinite(grades).all() or not np.isfinite(scores).all():
        raise ValueError('nonfinite ranking metric input')
    return dict(linear_ndcg10=float(ndcg_score([grades], [scores], k=10, ignore_ties=False)),
                exponential_ndcg10=float(ndcg_score([np.exp2(grades)-1], [scores], k=10, ignore_ties=False)))


def metrics(predictions):
    rows = []
    for (mode, date), group in predictions.groupby(['model', 'decision'], sort=True):
        observed = group.dropna(subset=['target'])
        grades = grade_targets(observed.target)
        actual = set(observed.sort_values(['target', 'ticker'], ascending=[False, True]).head(10).ticker)
        selected = set(group.sort_values(['prediction', 'ticker'], ascending=[False, True]).head(10).ticker)
        rows.append(dict(model=mode, decision=date, candidates=len(group),
            missing_outcomes=int(group.target.isna().sum()),
            rank_ic=float(observed.prediction.corr(observed.target, method='spearman')),
            later_best10_capture=len(actual & selected), **metric_values(grades, observed.prediction)))
    return pd.DataFrame(rows)


def fit_twins(table, cutoff, folder, tag):
    train = mature_rows(table, cutoff)
    linear, seen = fit_ranker(train, dict(max_depth=3), cutoff)
    exponential = xgb.XGBRanker(**(linear.get_params() | dict(ndcg_exp_gain=True)))
    groups = train.groupby('decision', sort=True).size().to_numpy()
    labels = train.groupby('decision').target.transform(grade_targets).to_numpy()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        exponential.fit(train[COMPACT], labels, group=groups)
    seen += [str(item.message) for item in caught]
    if seen:
        raise ValueError(f'Fit warnings: {seen}')
    models, records = {}, []
    fingerprint = pd.util.hash_pandas_object(
        train[['decision', 'ticker', 'label_end', 'target'] + COMPACT], index=False).to_numpy().tobytes()
    import hashlib
    for mode, model, gain in zip(MODES, (linear, exponential), (False, True)):
        path = folder / f'{tag}_{mode}.json'
        model.save_model(path)
        native = json.loads(model.get_booster().save_config())['learner']['objective']
        assert native['name'] == 'rank:ndcg'
        assert native['lambdarank_param']['ndcg_exp_gain'] == str(int(gain))
        params = {key: ('NaN (missing sentinel)' if isinstance(value, float) and np.isnan(value) else value)
                  for key, value in model.get_params().items()}
        records.append(dict(model=mode, tag=tag, cutoff=str(pd.Timestamp(cutoff)),
            max_label_end=str(train.label_end.max()), rows=len(train), groups=len(groups),
            group_sizes=groups.tolist(), training_sha256=hashlib.sha256(fingerprint).hexdigest(),
            model_path=str(path), model_sha256=sha(path), params=params, native_objective=native))
        models[mode] = model
    changed = {key for key in records[0]['params']
               if records[0]['params'][key] != records[1]['params'][key]}
    assert changed == {'ndcg_exp_gain'}
    assert records[0]['training_sha256'] == records[1]['training_sha256']
    return models, records


def predict(model, frame, mode, record):
    q = frame.copy()
    values = model.predict(q[COMPACT])
    pieces = model.get_booster().predict(xgb.DMatrix(q[COMPACT]), pred_contribs=True)
    np.testing.assert_allclose(values, pieces.sum(axis=1), rtol=0, atol=3e-6)
    reloaded = xgb.XGBRanker()
    reloaded.load_model(record['model_path'])
    np.testing.assert_array_equal(values, reloaded.predict(q[COMPACT]))
    q['model'] = mode
    q['prediction'] = values
    q['model_id'] = record['tag']
    q['fit_cutoff'] = record['cutoff']
    q['max_training_label_end'] = record['max_label_end']
    q['bias'] = pieces[:, -1]
    for i, feature in enumerate(COMPACT):
        q['contribution_' + feature] = pieces[:, i]
    return q


def validation_screen(frame):
    paired = frame.pivot(index='year', columns='model', values='exponential_ndcg10')
    if list(paired.index) != [2024, 2025, 2026] or set(paired.columns) != set(MODES):
        raise ValueError('all three predeclared paired validation folds are required')
    delta = paired[MODES[1]] - paired[MODES[0]]
    ic = frame.groupby('model').rank_ic.mean()
    conditions = dict(two_of_three_wins=bool(delta.gt(0).sum() >= 2),
                      positive_mean_gain=bool(delta.mean() > 0),
                      nonlower_mean_rank_ic=bool(ic[MODES[1]] >= ic[MODES[0]]))
    return dict(passed=all(conditions.values()), conditions=conditions,
                paired_ndcg_difference={str(year): float(value) for year, value in delta.items()},
                mean_ndcg_difference=float(delta.mean()),
                mean_rank_ic_difference=float(ic[MODES[1]]-ic[MODES[0]]),
                significance_claim=False)


def audit_target(table, prices, folder):
    rows = []
    for date, group in table.loc[table.decision.dt.year.ge(2024)].groupby('decision'):
        q = group.dropna(subset=['target']).copy()
        grades = grade_targets(q.target)
        a, b = q.execution.iloc[0], q.label_end.iloc[0]
        ndx_return = prices.at[b, '.NDX'] / prices.at[a, '.NDX'] - 1
        spx_return = prices.at[b, '.SPX'] / prices.at[a, '.SPX'] - 1
        stock_return = q.target + spx_return
        np.testing.assert_array_equal(q.target.rank().to_numpy(),
                                      (stock_return-ndx_return).rank().to_numpy())
        high = q.loc[grades.eq(4), 'target']
        rows.append(dict(decision=date, candidates=len(group), observed=len(q),
            missing_labels=int(group.target.isna().sum()), highest_grade_names=len(high),
            same_grade_top_pair_count=len(high)*(len(high)-1)//2,
            highest_grade_return_spread=float(high.max()-high.min()),
            benchmark_subtraction_preserves_ranks=True))
    pd.DataFrame(rows).to_csv(folder / 'target_audit.csv', index=False)


def run():
    folder = Path('artifacts/objective_alignment') / pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    folder.mkdir(parents=True)
    (folder / 'models').mkdir()
    frozen = {str(p): sha(p) for root in (RUN, FROZEN, SOURCE) for p in root.rglob('*') if p.is_file()}
    dependencies = [PLAN, Path(__file__), PDF, Path('lab/research.py'), Path('lab/engine.py'),
                    Path('lab/experiment_lab.py'), Path('data/processed/security_exit_terms.json')]
    config = dict(experiment='OBJECTIVE-ALIGNMENT-1', source_run=str(SOURCE), change='ndcg_exp_gain only',
        models=MODES, features=COMPACT, windows=WINDOWS, costs=[0, 5, 10, 25], depth=3,
        trees=100, learning_rate=.05, seed=42, return_convention='PriceClose plus reviewed exits',
        code_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        versions={name: importlib.metadata.version(name) for name in ('xgboost','pandas','numpy','scikit-learn')})
    write(folder / 'config.json', config)
    write(folder / 'frozen_hashes.json', frozen)
    write(folder / 'registration.json', dict(before_training=True, inputs_sha256={str(p):sha(p) for p in dependencies}))
    (folder / 'runner_source.py').write_text(Path(__file__).read_text())
    manifest = dict(experiment=config['experiment'], status='RUNNING', config=config)
    try:
        verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
        source_manifest = json.loads((SOURCE / 'manifest.json').read_text())
        for name, expected in source_manifest['artifacts_sha256'].items():
            assert sha(SOURCE / name) == expected
        prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
        table = pd.read_csv(SOURCE / 'monthly_feature_panel.csv.gz',
                            parse_dates=['decision', 'execution', 'label_end'])
        schedule = json.loads((SOURCE / 'decision_schedule.json').read_text())
        for row in schedule:
            for field in ('decision','execution'):
                row[field] = pd.Timestamp(row[field])
        members = membership('ndx', prices)
        audit_target(table, prices, folder)
        test = table.loc[table.decision.dt.year.ge(2024)]
        validation, validation_predictions, records = [], [], []
        for year, block in test.groupby(test.decision.dt.year):
            cutoff = block.decision.min()
            train, valid, _ = split_history(table, cutoff)
            both, evidence = fit_twins(train, valid.decision.min(), folder / 'models', f'validation_{year}')
            full_valid = table.loc[table.decision.isin(valid.decision)]
            for record in evidence:
                mode = record['model']
                scored = predict(both[mode], full_valid, mode, record)
                validation_predictions.append(scored.assign(validation_year=year))
                measured = metrics(scored)
                validation.append(dict(year=int(year), model=mode,
                    exponential_ndcg10=float(measured.exponential_ndcg10.mean()),
                    linear_ndcg10=float(measured.linear_ndcg10.mean()),
                    rank_ic=float(measured.rank_ic.mean()), validation_months=len(measured),
                    missing_labels=int(measured.missing_outcomes.sum()),
                    train_max_label_end=record['max_label_end'],
                    validation_start=str(valid.decision.min()),
                    validation_max_label_end=str(full_valid.label_end.max()), outer_cutoff=str(cutoff)))
            records.extend(evidence)
        v = pd.DataFrame(validation)
        v.to_csv(folder / 'validation.csv', index=False)
        pd.concat(validation_predictions).to_csv(folder / 'validation_predictions.csv.gz', index=False, compression='gzip')
        screen = validation_screen(v)
        write(folder / 'validation_screen.json', screen)
        print('Earlier validation screen:', json.dumps(screen), flush=True)
        predictions, latest_models, latest_records = [], None, None
        for date, group in test.groupby('decision', sort=True):
            if date.month in (1,4,7,10):
                latest_models, latest_records = fit_twins(table, date, folder / 'models', f'outer_{date.year}_{date.month:02d}')
                records.extend(latest_records)
            assert latest_models is not None
            for record in latest_records:
                predictions.append(predict(latest_models[record['model']], group, record['model'], record))
        pred = pd.concat(predictions, ignore_index=True)
        pred['rank'] = pred.groupby(['model', 'decision']).prediction.rank(method='first', ascending=False).astype(int)
        pred['selected'] = pred['rank'].le(10)
        pred.to_csv(folder / 'predictions.csv.gz', index=False, compression='gzip')
        control = test.copy()
        control['model'] = 'momentum'
        control['prediction'] = control.mom12_1
        metrics(pd.concat([pred, control], ignore_index=True)).to_csv(folder / 'ranking_metrics.csv', index=False)
        write(folder / 'fit_records.json', records)
        original = pd.read_csv(SOURCE / 'predictions.csv.gz', parse_dates=['decision'])
        one = original.loc[original.model.eq('M0_original_config')].sort_values(['decision', 'ticker'])
        two = pred.loc[pred.model.eq(MODES[0])].sort_values(['decision', 'ticker'])
        error = float(np.max(np.abs(one.prediction.to_numpy()-two.prediction.to_numpy())))
        assert error < 1e-7
        _, events = load_events()
        all_metrics, all_checks, failures = [], [], []
        for window, (start, end) in WINDOWS.items():
            base = [row for row in schedule if pd.Timestamp(start) <= row['decision'] <= pd.Timestamp(end)]
            for mode in MODES:
                q = pred.loc[pred.model.eq(mode) & pred.decision.isin([d['decision'] for d in base[:-1]])]
                chosen = prediction_schedule(base, q, mode)
                config = dict(id=f'{window}_{mode}', family='OBJECTIVE', name=mode, market='ndx', weighting='equal')
                path = folder / config['id']
                path.mkdir()
                write(path / 'schedule.json', chosen)
                evaluate(folder, config, q, chosen, prices, members, events)
                if (path / 'metrics.csv').exists():
                    m = pd.read_csv(path / 'metrics.csv').assign(window=window, model=mode)
                    all_metrics.append(m)
                    if mode == MODES[0]:
                        for bps in m.bps:
                            actual = pd.read_csv(path / f'{bps}bps_daily.csv', index_col=0, parse_dates=True)
                            expected = pd.read_csv(SOURCE / window / 'M0_original_config' / f'{bps}bps_daily.csv', index_col=0, parse_dates=True)
                            np.testing.assert_allclose(actual.equity, expected.equity, rtol=0, atol=1e-10)
                all_checks.extend([dict(window=window, model=mode, **r)
                    for r in json.loads((path / 'reconciliation.json').read_text())])
                failures.extend([dict(window=window, model=mode, **r)
                    for r in json.loads((path / 'failures.json').read_text())])
                print(window, mode, (path / 'status.json').read_text(), flush=True)
        pd.concat(all_metrics, ignore_index=True).to_csv(folder / 'metrics.csv', index=False)
        controls = pd.read_csv(SOURCE / 'metrics.csv')
        controls.loc[controls.model.isin(['momentum','benchmark'])].to_csv(folder / 'frozen_control_metrics.csv', index=False)
        pd.DataFrame(all_checks).to_csv(folder / 'reconciliation.csv', index=False)
        write(folder / 'failures.json', failures)
        first = pred.loc[pred.decision.eq(test.loc[test.decision.dt.year.eq(2026), 'decision'].min())].copy()
        first['later_observed_rank'] = first.groupby('model').target.rank(method='first', ascending=False)
        first.to_csv(folder / 'first_later_case.csv', index=False)
        pending_date = schedule[-1]['decision']
        pending = ranking(prices.loc[:pending_date], pending_date, members, '.SPX').reset_index()
        pending['decision'] = pending_date
        pending_rows = []
        for record in latest_records:
            mode = record['model']
            scored = predict(latest_models[mode], pending, mode, record)
            polluted = predict(latest_models[mode], pending.assign(target=9999., label_end=pd.Timestamp('2099-01-01')), mode, record)
            np.testing.assert_array_equal(scored.prediction, polluted.prediction)
            scored['outcome_status'] = 'PENDING_INCOMPLETE_HOLDING_PERIOD'
            pending_rows.append(scored)
        pd.concat(pending_rows, ignore_index=True).to_csv(folder / 'pending_predictions.csv', index=False)
        assert all(sha(name) == expected for name, expected in frozen.items())
        manifest.update(status='COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
            original_score_max_error=error, validation_screen=screen,
            frozen_files_unchanged=len(frozen), failed_cost_cases=len(failures))
    except Exception as exc:
        manifest.update(status='FAILED', error=repr(exc))
        (folder / 'failure.txt').write_text(traceback.format_exc())
        raise
    finally:
        manifest['artifacts_sha256'] = {str(p.relative_to(folder)):sha(p)
            for p in folder.rglob('*') if p.is_file() and p.name != 'manifest.json'}
        write(folder / 'manifest.json', manifest)
        print(folder, flush=True)
    return folder


if __name__ == '__main__':
    run()
