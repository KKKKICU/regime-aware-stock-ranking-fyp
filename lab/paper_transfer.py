"""Separate paper-inspired momentum/ranking ablation on frozen PIT candidates."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import ndcg_score
from xgboost import XGBRanker

from .engine import EvaluationError, simulate
from .exit_replay import RUN, load_events, reconcile_events, schedules
from .lseg import Membership, attribution_from_ledger, verify_snapshot
from .research import split_history, summarize


PLAN = Path('reports/paper_transfer/PLAN_ALPHA_CORRECTION.md')
EXPERIMENT_ID = 'PAPER-TRANSFER-1B'
FROZEN = Path('artifacts/exit_runs/20261014T195055331137Z')
OUT_ROOT = Path('artifacts/paper_transfer')
HORIZONS = (63, 126, 252)
PAIRS = ((8, 24), (16, 48), (32, 96))
LAGS = (0, 21, 63, 126, 252)
CORE = [f'raw{h}' for h in HORIZONS] + [f'norm{h}' for h in HORIZONS]
MACD = [f'macd{s}_{l}_lag{lag}' for s, l in PAIRS for lag in LAGS]
FEATURES = CORE + MACD + ['macd_composite']
VARIANTS = {
    'P1_features': ('rank:ndcg', 5),
    'P2_objective': ('rank:pairwise', 5),
    'P3_deciles': ('rank:pairwise', 10),
}
TREE_PARAMS = dict(n_estimators=80, learning_rate=.1, max_depth=2,
                   tree_method='hist', n_jobs=2, random_state=42,
                   min_child_weight=1., subsample=1., colsample_bytree=1.,
                   reg_lambda=1., ndcg_exp_gain=False)
COSTS = (0, 5, 10, 25)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reset_ewm(series, span, kind='mean', one_over_s=False):
    """Begin a new EWM after every missing observation; no implicit gap carry."""
    segments = series.isna().cumsum()
    def one(part):
        ew = (part.ewm(alpha=1 / span, adjust=False, min_periods=span) if one_over_s
              else part.ewm(span=span, adjust=False, min_periods=span))
        return ew.mean() if kind == 'mean' else ew.std()
    return series.groupby(segments, sort=False).transform(one)


def security_features(price):
    """Past-only paper-inspired signals for one security; undefined values stay NaN."""
    s = price.where(price.gt(0))
    out = pd.DataFrame(index=s.index)
    daily = s.pct_change(fill_method=None)
    sigma = reset_ewm(daily, 63, 'std')
    sigma = sigma.where(daily.notna().rolling(63, min_periods=63).sum().eq(63))
    for horizon in HORIZONS:
        observed = s.notna().rolling(horizon + 1, min_periods=horizon + 1).sum().eq(horizon + 1)
        raw = (s / s.shift(horizon) - 1).where(observed)
        out[f'raw{horizon}'] = raw
        out[f'norm{horizon}'] = (raw / (sigma * np.sqrt(horizon))).where(sigma.gt(0))
    current = []
    price_sd = s.rolling(63, min_periods=63).std()
    for short, long in PAIRS:
        fast, slow = reset_ewm(s, short, one_over_s=True), reset_ewm(s, long, one_over_s=True)
        xi = ((fast - slow) / price_sd).where(price_sd.gt(0))
        scale = xi.rolling(252, min_periods=252).std()
        z = (xi / scale).where(scale.gt(0))
        for lag in LAGS:
            out[f'macd{short}_{long}_lag{lag}'] = z.shift(lag)
        current.append(z)
    out['macd_composite'] = sum(current)
    return out[FEATURES]


def build_feature_panel(original, prices):
    assert not original.duplicated(['decision', 'ticker']).any()
    panel = original.copy()
    for name in FEATURES:
        panel[name] = np.nan
    missing_names = sorted(set(panel.ticker) - set(prices))
    if missing_names:
        raise ValueError(f'PIT candidates absent from price panel: {missing_names}')
    for ticker, group in panel.groupby('ticker', sort=True):
        feature = security_features(prices[ticker])
        selected = feature.reindex(group.decision)
        if not selected.index.equals(pd.DatetimeIndex(group.decision)):
            raise AssertionError('decision-index mismatch')
        panel.loc[group.index, FEATURES] = selected.to_numpy()
    assert panel[['decision', 'ticker', 'target']].equals(original[['decision', 'ticker', 'target']])
    return panel


def labels(values, grade_count):
    if grade_count not in (5, 10):
        raise ValueError('unregistered grade count')
    return np.minimum(grade_count - 1,
                      np.floor((values.rank(method='average') - 1) * grade_count / len(values))).astype(int)


def rank_metrics(frame, grade_count):
    rows = []
    for decision, group in frame.groupby('decision'):
        observed = group.dropna(subset=['target'])
        if len(observed) < 2:
            continue
        grade = labels(observed.target, grade_count)
        score = observed.prediction
        rows.append(dict(decision=decision, grades=grade_count, observed=len(observed),
                         missing_outcomes=len(group) - len(observed),
                         ndcg10=float(ndcg_score([grade.to_numpy()], [score.to_numpy()],
                                                 k=10, ignore_ties=False)),
                         rank_ic=float(score.corr(observed.target, method='spearman'))))
    return pd.DataFrame(rows)


def fit_model(train, objective, grade_count, boundary):
    data = train.dropna(subset=['target']).sort_values(['decision', 'ticker'])
    assert data.label_end.max() < pd.Timestamp(boundary)
    groups = data.groupby('decision', sort=True).size().to_numpy()
    y = data.groupby('decision').target.transform(lambda x: labels(x, grade_count)).to_numpy()
    assert len(y) == groups.sum() and np.isfinite(y).all()
    model = XGBRanker(objective=objective, eval_metric='ndcg', **TREE_PARAMS)
    model.fit(data[FEATURES], y, group=groups)
    return model, dict(rows=len(data), groups=len(groups), max_label_end=str(data.label_end.max()),
                       label_min=int(y.min()), label_max=int(y.max()))


def transparent_scores(panel):
    q = panel.copy()
    if q[CORE].isna().any().any():
        raise ValueError('transparent control requires all six core signals')
    source = CORE + [f'macd{s}_{l}_lag0' for s, l in PAIRS]
    ranks = q.groupby('decision')[source].rank(pct=True, method='average')
    q['prediction'] = ranks.mean(axis=1, skipna=True)
    q['model'] = 'P0_equal_signal_ranks'
    if q.prediction.isna().any():
        raise ValueError('undefined transparent score')
    return q


def model_predictions(panel, name, objective, grade_count, folder):
    predictions, validations, fits = [], [], []
    test = panel[panel.decision.dt.year.between(2024, 2025)]
    for year, block in test.groupby(test.decision.dt.year):
        first = block.decision.min()
        train, valid, _ = split_history(panel, first)
        vmodel, vinfo = fit_model(train, objective, grade_count, valid.decision.min())
        checked = valid.copy()
        checked['prediction'] = vmodel.predict(checked[FEATURES])
        vm = rank_metrics(checked, grade_count)
        validations.append(dict(year=int(year), name=name, objective=objective,
                                grades=grade_count, train_groups=vinfo['groups'],
                                validation_groups=valid.decision.nunique(),
                                train_max_label_end=vinfo['max_label_end'],
                                validation_start=str(valid.decision.min()),
                                validation_max_label_end=str(valid.label_end.max()),
                                outer_cutoff=str(first), validation_ndcg10=float(vm.ndcg10.mean()),
                                validation_rank_ic=float(vm.rank_ic.mean())))
        for date, group in block.groupby('decision', sort=True):
            if date == first or date.month in (4, 7, 10):
                mature = panel[panel.label_end.lt(date) & panel.target.notna()]
                model, info = fit_model(mature, objective, grade_count, date)
                ident = f'{name}_{date.year}_{date.month:02d}'
                path = folder / f'{ident}.json'
                model.save_model(path)
                info.update(model_id=ident, cutoff=str(date), path=str(path),
                            model_sha256=digest(path), objective=objective, grades=grade_count)
                fits.append(info)
            q = group.copy()
            q['prediction'] = model.predict(q[FEATURES])
            reloaded = XGBRanker()
            reloaded.load_model(folder / f'{ident}.json')
            err = np.max(np.abs(q.prediction - reloaded.predict(q[FEATURES])))
            assert err < 1e-8
            q['model'] = name
            q['model_id'] = ident
            predictions.append(q)
    return pd.concat(predictions, ignore_index=True), validations, fits


def ranking_schedule(predictions, original_schedule):
    by_date = {date: group.sort_values(['prediction', 'ticker'], ascending=[False, True]).ticker.tolist()
               for date, group in predictions.groupby('decision')}
    result = []
    for decision in original_schedule[:-1]:
        ordered = by_date[decision['decision']]
        assert len(ordered) == len(set(ordered))
        assert set(ordered) == set(decision['eligible'])
        result.append(dict(decision, top=ordered[:10]))
    result.append(dict(original_schedule[-1]))
    return result


def run():
    source = json.loads((RUN / 'manifest.json').read_text())
    verify_snapshot(Path('data/lseg/snapshots') / source['dataset_id'])
    for root in (RUN, FROZEN):
        manifest = json.loads((root / 'manifest.json').read_text())
        for item, expected in manifest['artifacts_sha256'].items():
            assert digest(root / item) == expected, item
    prices = pd.read_csv(RUN / 'price_close_panel.csv.gz', index_col=0, parse_dates=True)
    original = pd.read_csv(RUN / 'ndx/monthly_feature_panel.csv.gz', parse_dates=['decision', 'execution', 'label_end'])
    original_schedule = schedules(RUN / 'ndx')['lambdamart'][0]
    panel = build_feature_panel(original, prices)
    test = panel[panel.decision.dt.year.between(2024, 2025)]
    assert test.decision.nunique() == 24 and len(FEATURES) == 22
    out = OUT_ROOT / pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    (out / 'models').mkdir()
    panel.to_csv(out / 'paper_feature_panel.csv.gz', index=False, compression='gzip')
    panel.groupby('decision')[FEATURES].apply(lambda x: x.notna().mean().mean()).rename('mean_feature_coverage').to_csv(out / 'feature_coverage_by_month.csv')
    _, events = load_events()
    intervals = pd.read_csv(RUN / 'ndx/observed_membership_intervals.csv')
    membership = Membership(intervals, pd.to_datetime(intervals['join']).min(), prices.index[-1])
    variants = {'P0_equal_signal_ranks': transparent_scores(test)}
    validations, fits, results, failures, checks, diagnostic_rows, concentration = [], [], [], [], [], [], []
    for name, (objective, grades) in VARIANTS.items():
        q, v, f = model_predictions(panel, name, objective, grades, out / 'models')
        variants[name] = q
        validations.extend(v)
        fits.extend(f)
    controls = pd.read_csv(FROZEN / 'metrics.csv')
    controls = controls[controls.market.eq('ndx') & controls.strategy.isin(['lambdamart', 'momentum_matched', 'benchmark'])]
    controls.to_csv(out / 'frozen_controls.csv', index=False)
    for name, q in variants.items():
        folder = out / name
        folder.mkdir()
        q = q.sort_values(['decision', 'prediction', 'ticker'], ascending=[True, False, True])
        q['rank'] = q.groupby('decision').cumcount() + 1
        q.to_csv(folder / 'predictions.csv.gz', index=False, compression='gzip')
        for grades in (5, 10):
            d = rank_metrics(q, grades)
            d['variant'] = name
            diagnostic_rows.append(d)
        schedule = ranking_schedule(q, original_schedule)
        (folder / 'schedule.json').write_text(json.dumps(schedule, indent=2, default=str))
        for bps in COSTS:
            benchmark, _ = simulate(prices, original_schedule, bps, 'spy', benchmark='.NDX')
            frozen_benchmark = pd.read_csv(FROZEN / 'ndx' / f'benchmark_{bps}bps_daily.csv', index_col=0, parse_dates=True)
            np.testing.assert_allclose(benchmark.equity, frozen_benchmark.equity, rtol=0, atol=1e-10)
            journal = []
            try:
                daily, trades = simulate(prices, schedule, bps, 'top', membership=membership,
                                         benchmark='.NDX', exit_events=events, exit_journal=journal)
            except EvaluationError as exc:
                failures.append(dict(variant=name, bps=bps, status='BLOCKED', error=str(exc),
                                     failure_date=getattr(exc, 'failure_date', '')))
                continue
            check = reconcile_events(prices, daily, trades, bps, events, journal)
            checks.append(dict(variant=name, bps=bps, **check))
            result = summarize(daily, trades, benchmark, bps)
            results.append(dict(variant=name, status='EXPLORATORY_COMPLETE', **result))
            daily.to_csv(folder / f'{bps}bps_daily.csv')
            trades.to_csv(folder / f'{bps}bps_trades.csv', index=False)
            pd.DataFrame(journal).to_csv(folder / f'{bps}bps_events.csv', index=False)
            if bps == 10:
                attribution, summary = attribution_from_ledger(daily)
                attribution.to_csv(folder / 'security_contributions.csv')
                positive = attribution.drop(index=['CASH', 'COST'], errors='ignore').wealth_contribution
                positive = positive[positive.gt(0)].sort_values(ascending=False)
                for top in (1, 5, 10):
                    subtotal = float(positive.head(top).sum())
                    concentration.append(dict(variant=name, top=top, positive_profit_share=subtotal / positive.sum(),
                                              net_gain_share=subtotal / summary['net_gain'] if summary['net_gain'] else np.nan,
                                              names=';'.join(positive.head(top).index)))
            print(name, bps, f'CAGR={result["cagr"]:.4%}', flush=True)
    pd.DataFrame(validations).to_csv(out / 'validation.csv', index=False)
    pd.DataFrame(fits).to_csv(out / 'fits.csv', index=False)
    pd.DataFrame(results).to_csv(out / 'metrics.csv', index=False)
    pd.DataFrame(failures).to_csv(out / 'failures.csv', index=False)
    pd.DataFrame(checks).to_csv(out / 'reconciliation.csv', index=False)
    pd.concat(diagnostic_rows).to_csv(out / 'ranking_diagnostics.csv', index=False)
    pd.DataFrame(concentration).to_csv(out / 'concentration.csv', index=False)
    (out / 'config.json').write_text(json.dumps(dict(experiment=EXPERIMENT_ID,
        features=FEATURES, variants=VARIANTS, tree_params=TREE_PARAMS, costs=COSTS,
        macd_ema_alpha='1/S',
        original_candidate_set=True, return_convention=source['return_convention']), indent=2))
    inputs = [PLAN, Path('reports/paper_transfer/PLAN.md'), Path(__file__), RUN / 'manifest.json', RUN / 'price_close_panel.csv.gz',
              RUN / 'ndx/monthly_feature_panel.csv.gz', RUN / 'ndx/schedule.json',
              FROZEN / 'manifest.json', Path('data/processed/security_exit_terms.json')]
    manifest = dict(experiment=EXPERIMENT_ID, status='EXPLORATORY', model_refit=True,
                    frozen_A_unchanged=True, registered_plan_sha256=digest(PLAN),
                    dataset_id=source['dataset_id'], source_return_convention=source['return_convention'],
                    inputs_sha256={str(x): digest(x) for x in inputs},
                    artifacts_sha256={str(x.relative_to(out)): digest(x) for x in out.rglob('*') if x.is_file()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(out, flush=True)
    return out


if __name__ == '__main__':
    run()
