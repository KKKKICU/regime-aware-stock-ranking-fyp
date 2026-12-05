"""Registered missing cell: ten training grades plus nested earlier stopping."""
from __future__ import annotations

import importlib.metadata
import json
from pathlib import Path
import subprocess
import traceback

import numpy as np
import pandas as pd
import xgboost as xgb

from .engine import ranking
from .lambdamart_paths import (ANCHOR, COMPACT, FROZEN, REFERENCE, RUN, WINDOWS,
    advancement, evaluate_stage, fit_fixed, grouped_labels, load_events, membership,
    metrics, score, seal, sha, split_history, stopping_split, parameters, write)
from .lseg import verify_snapshot

PREVIOUS = Path('artifacts/lambdamart_paths/20261101T154216847642Z')
PLAN = Path('reports/grade_stop/PLAN.md')
SPEC = dict(id='S5_deciles_early_stop', grades=10, representation='raw')


def select_ten_rounds(train, validation_start, folder, year):
    """Same frozen inner split/cap/patience; ten grades in BOTH fit and stop."""
    inner, stopping = stopping_split(train, validation_start)
    tg, ty = grouped_labels(inner, 10)
    vg, vy = grouped_labels(stopping, 10)
    model = xgb.XGBRanker(**(parameters(300) |
        dict(early_stopping_rounds=25, eval_metric='ndcg@10')))
    model.fit(inner[COMPACT], ty, group=tg,
        eval_set=[(inner[COMPACT], ty), (stopping[COMPACT], vy)],
        eval_group=[tg, vg], verbose=False)
    history = model.evals_result()
    chosen = int(model.best_iteration) + 1
    assert chosen == int(np.argmax(history['validation_1']['ndcg@10'])) + 1
    path = folder / f'inner_stopping_{year}.json'
    model.save_model(path)
    info = dict(year=int(year), grade_count=10, selected_rounds=chosen,
        actual_built_rounds=model.get_booster().num_boosted_rounds(), cap=300, patience=25,
        best_score=float(model.best_score), inner_groups=inner.decision.nunique(),
        inner_max_label_end=str(inner.label_end.max()), stopping_groups=stopping.decision.nunique(),
        stopping_start=str(stopping.decision.min()), stopping_max_label_end=str(stopping.label_end.max()),
        outer_validation_start=str(pd.Timestamp(validation_start)), path=str(path),
        model_sha256=sha(path), purpose='inner stopping selection only; not deployed for inference')
    return chosen, info, history


def fit_and_evaluate(root, table, schedule, prices, members, events):
    from .lambdamart_paths import validation_row
    models = root/'models'
    models.mkdir()
    records, validation, validation_predictions, predictions, choices, curves = [], [], [], [], {}, {}
    test = table.loc[table.decision.dt.year.ge(2024)]
    # Complete all earlier validation before scoring either outer window.
    for year, block in test.groupby(test.decision.dt.year):
        cutoff = block.decision.min()
        train, valid, _ = split_history(table, cutoff)
        full_valid = table.loc[table.decision.isin(valid.decision)]
        rounds, choice, history = select_ten_rounds(train, valid.decision.min(), models, year)
        choices[str(year)], curves[str(year)] = choice, history
        model, record = fit_fixed(train, valid.decision.min(), models, f'validation_{year}', SPEC, rounds)
        records.append(record)
        scored = score(model, full_valid, record)
        validation_predictions.append(scored.assign(validation_year=year))
        validation.append(validation_row(scored, year, record, full_valid, cutoff))
    v = pd.DataFrame(validation)
    v.to_csv(root/'validation.csv', index=False)
    pd.concat(validation_predictions).to_csv(root/'validation_predictions.csv.gz', index=False)
    write(root/'annual_rounds.json', choices)
    write(root/'inner_learning_curves.json', curves)
    screens = {name:advancement(v, pd.read_csv(PREVIOUS/name/'validation.csv'))
               for name in ('S1_deciles', 'S2_early_stop')}
    write(root/'advancement_screens.json', screens)
    print('Earlier validation:', json.dumps(screens), flush=True)
    for date, group in test.groupby('decision', sort=True):
        if date.month in (1, 4, 7, 10):
            model, record = fit_fixed(table, date, models, f'outer_{date.year}_{date.month:02d}',
                                     SPEC, choices[str(date.year)]['selected_rounds'])
            records.append(record)
        predictions.append(score(model, group, record))
    pred = pd.concat(predictions, ignore_index=True)
    pred['rank'] = pred.groupby('decision').prediction.rank(method='first', ascending=False).astype(int)
    pred['selected'] = pred['rank'].le(10)
    pred.to_csv(root/'predictions.csv.gz', index=False)
    metrics(pred).to_csv(root/'ranking_metrics.csv', index=False)
    write(root/'fit_records.json', records)
    case = pred.loc[pred.decision.eq(test.loc[test.decision.dt.year.eq(2026), 'decision'].min())].copy()
    case['later_observed_rank'] = case.target.rank(method='first', ascending=False)
    case.to_csv(root/'first_later_case.csv', index=False)
    pending_date = schedule[-1]['decision']
    pending = ranking(prices.loc[:pending_date], pending_date, members, '.SPX').reset_index()
    pending['decision'] = pending_date
    pending_scored = score(model, pending, record)
    np.testing.assert_array_equal(pending_scored.prediction,
        score(model, pending.assign(target=9999., label_end=pd.Timestamp('2099-01-01')), record).prediction)
    pending_scored.assign(outcome_status='PENDING_INCOMPLETE_HOLDING_PERIOD').to_csv(
        root/'pending_predictions.csv', index=False)
    return evaluate_stage(root, SPEC, pred, schedule, prices, members, events)


def run():
    root = Path('artifacts/grade_stop')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen = {str(p):sha(p) for base in (RUN,FROZEN,ANCHOR,REFERENCE,PREVIOUS)
              for p in base.rglob('*') if p.is_file()}
    write(root/'frozen_hashes.json', frozen)
    write(root/'config.json', dict(study='GRADE-STOP-1', spec=SPEC, windows=WINDOWS,
        cap=300, patience=25, stopping_groups=6, evaluation_grades=5,
        return_convention='PriceClose plus reviewed exits; adjustments unverified',
        code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        versions={n:importlib.metadata.version(n) for n in ('xgboost','numpy','pandas','scikit-learn')}))
    sources = [PLAN,Path(__file__),Path('lab/lambdamart_paths.py'),Path('lab/engine.py'),
               Path('lab/research.py'),Path('lab/experiment_lab.py'),
               Path('data/processed/security_exit_terms.json')]
    write(root/'registration.json',dict(before_training=True,inputs_sha256={str(p):sha(p) for p in sources}))
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    try:
        verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
        for base in (ANCHOR,REFERENCE,PREVIOUS):
            manifest = json.loads((base/'manifest.json').read_text())
            assert all(sha(base/n)==h for n,h in manifest['artifacts_sha256'].items())
        table = pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',
                            parse_dates=['decision','execution','label_end'])
        table.to_csv(root/'processed_panel.csv.gz',index=False)
        schedule = json.loads((ANCHOR/'decision_schedule.json').read_text())
        for row in schedule:
            for key in ('decision','execution'):
                row[key] = pd.Timestamp(row[key])
        prices = pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        _,events = load_events()
        failures = fit_and_evaluate(root,table,schedule,prices,membership('ndx',prices),events)
        assert all(sha(p)==h for p,h in frozen.items())
        seal(root,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
             failed_cost_cases=failures,frozen_files_unchanged=len(frozen))
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc())
        seal(root,'FAILED',error=repr(exc))
        raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':
    run()
