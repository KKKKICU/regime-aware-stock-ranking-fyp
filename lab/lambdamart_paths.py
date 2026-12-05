"""Four registered LambdaMART tests, with isolated controls and past-only choices."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import traceback
import warnings

import numpy as np
import pandas as pd
import xgboost as xgb

from .engine import ranking
from .exit_replay import RUN, load_events
from .experiment_lab import evaluate
from .lseg import verify_snapshot
from .momentum_anchor import FROZEN, WINDOWS, mature_rows, predict_frame, sha, write
from .objective_alignment import SOURCE as ANCHOR, metrics
from .operational_research import membership
from .research import COMPACT, grade_targets, prediction_schedule, split_history


REFERENCE = Path('artifacts/objective_alignment/20261101T121544054497Z')
PLAN = Path('reports/lambdamart_paths/PLAN.md')
POLICIES = ('prior_only', 'half_correction', 'full_correction', 'margin_gate')
STAGES = (
    dict(id='S1_deciles', grades=10, representation='raw'),
    dict(id='S2_early_stop', grades=5, representation='raw'),
    dict(id='S3_relative_features', grades=5, representation='relative'),
)


def parameters(rounds=100):
    records = json.loads((REFERENCE / 'fit_records.json').read_text())
    params = next(r['params'] for r in records if r['model']=='G1_exponential').copy()
    if isinstance(params.get('missing'), str):
        params['missing'] = np.nan
    params.update(n_estimators=int(rounds), early_stopping_rounds=None, eval_metric=None)
    return params


def add_relative_features(table):
    if table.duplicated(['decision','ticker']).any():
        raise ValueError('duplicate candidate')
    q = table.copy()
    ranked = q.groupby('decision')[COMPACT].rank(method='average', pct=True)
    for feature in COMPACT:
        q['relative_' + feature] = ranked[feature]
    return q


def matrix(frame, representation):
    if representation=='raw':
        result = frame[COMPACT]
    elif representation=='relative':
        result = frame[['relative_'+f for f in COMPACT]].rename(
            columns={'relative_'+f:f for f in COMPACT})
    else:
        raise ValueError('unknown feature representation')
    if not np.isfinite(result).all().all():
        raise ValueError('nonfinite model input')
    return result


def grades(values, count):
    if count==5:
        return grade_targets(values)
    if count!=10:
        raise ValueError('unregistered relevance count')
    return np.minimum(9, np.floor((values.rank(method='average')-1)*10/len(values))).astype(int)


def grouped_labels(frame, count):
    groups = frame.groupby('decision', sort=True).size().to_numpy()
    labels = frame.groupby('decision').target.transform(lambda x:grades(x,count)).to_numpy()
    assert groups.sum()==len(labels)
    return groups, labels


def fit_fixed(table, cutoff, folder, tag, spec, rounds):
    train = mature_rows(table, cutoff)
    x = matrix(train, spec['representation'])
    groups, labels = grouped_labels(train, spec['grades'])
    model = xgb.XGBRanker(**parameters(rounds))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        model.fit(x, labels, group=groups)
    if caught:
        raise ValueError([str(w.message) for w in caught])
    path = folder / f'{tag}.json'
    model.save_model(path)
    fingerprint = pd.concat([train[['decision','ticker','label_end','target']].reset_index(drop=True),
                             x.reset_index(drop=True)], axis=1)
    record = dict(model=spec['id'], tag=tag, path=str(path), model_sha256=sha(path),
        cutoff=str(pd.Timestamp(cutoff)), max_label_end=str(train.label_end.max()),
        rows=len(train), groups=len(groups), grade_count=spec['grades'],
        representation=spec['representation'], selected_rounds=int(rounds),
        training_sha256=hashlib.sha256(pd.util.hash_pandas_object(
            fingerprint,index=False).to_numpy().tobytes()).hexdigest(),
        native_objective=json.loads(model.get_booster().save_config())['learner']['objective'])
    return model, record


def score(model, frame, record):
    q = frame.copy()
    x = matrix(q, record['representation'])
    values = model.predict(x)
    pieces = model.get_booster().predict(xgb.DMatrix(x), pred_contribs=True)
    np.testing.assert_allclose(values, pieces.sum(axis=1), rtol=0, atol=3e-6)
    reloaded = xgb.XGBRanker()
    reloaded.load_model(record['path'])
    np.testing.assert_array_equal(values, reloaded.predict(x))
    q['prediction'] = values
    q['model'] = record['model']
    q['model_id'] = record['tag']
    q['fit_cutoff'] = record['cutoff']
    q['max_training_label_end'] = record['max_label_end']
    q['bias'] = pieces[:,-1]
    for i, feature in enumerate(COMPACT):
        q['contribution_'+feature] = pieces[:,i]
    return q


def stopping_split(train, validation_start):
    available = mature_rows(train, validation_start)
    dates = sorted(available.decision.unique())
    if len(dates)<67:
        raise ValueError('not enough groups for nested stopping while preserving60 fitting groups')
    stop_dates = dates[-6:]
    boundary = pd.Timestamp(stop_dates[0])
    inner = available.loc[available.decision.lt(boundary) & available.label_end.lt(boundary)]
    stopping = available.loc[available.decision.isin(stop_dates)]
    if inner.decision.nunique()<60:
        raise ValueError('fewer than60 purged inner training groups')
    assert inner.label_end.max()<stopping.decision.min()
    assert stopping.label_end.max()<pd.Timestamp(validation_start)
    return inner, stopping


def select_rounds(train, validation_start, folder, year):
    inner, stopping = stopping_split(train, validation_start)
    tg, ty = grouped_labels(inner,5)
    vg, vy = grouped_labels(stopping,5)
    params = parameters(300) | dict(early_stopping_rounds=25,eval_metric='ndcg@10')
    model = xgb.XGBRanker(**params)
    model.fit(inner[COMPACT],ty,group=tg,
        eval_set=[(inner[COMPACT],ty),(stopping[COMPACT],vy)],
        eval_group=[tg,vg],verbose=False)
    history = model.evals_result()
    chosen = int(model.best_iteration)+1
    values = history['validation_1']['ndcg@10']
    assert chosen==int(np.argmax(values))+1
    path = folder / f'inner_stopping_{year}.json'
    model.save_model(path)
    record = dict(year=int(year), selected_rounds=chosen,
        actual_built_rounds=model.get_booster().num_boosted_rounds(),cap=300,patience=25,
        best_score=float(model.best_score),inner_groups=inner.decision.nunique(),
        inner_max_label_end=str(inner.label_end.max()),stopping_groups=stopping.decision.nunique(),
        stopping_start=str(stopping.decision.min()),stopping_max_label_end=str(stopping.label_end.max()),
        outer_validation_start=str(pd.Timestamp(validation_start)),path=str(path),
        model_sha256=sha(path),purpose='inner stopping selection only; not deployed for inference')
    return chosen,record,history


def validation_row(scored, year, record, full_valid, outer_cutoff):
    d = metrics(scored)
    return dict(year=int(year),model=record['model'],
        exponential_ndcg10=float(d.exponential_ndcg10.mean()),
        linear_ndcg10=float(d.linear_ndcg10.mean()),rank_ic=float(d.rank_ic.mean()),
        later_best10_capture=float(d.later_best10_capture.mean()),
        missing_labels=int(d.missing_outcomes.sum()),train_max_label_end=record['max_label_end'],
        validation_start=str(full_valid.decision.min()),
        validation_max_label_end=str(full_valid.label_end.max()),outer_cutoff=str(outer_cutoff))


def advancement(candidate, reference):
    left = candidate.set_index('year').sort_index()
    right = reference.set_index('year').sort_index()
    assert list(left.index)==list(right.index)==[2024,2025,2026]
    delta = left.exponential_ndcg10-right.exponential_ndcg10
    ic = float(left.rank_ic.mean()-right.rank_ic.mean())
    conditions = dict(two_of_three_wins=bool(delta.gt(0).sum()>=2),
                      positive_mean_gain=bool(delta.mean()>0),nonlower_mean_rank_ic=ic>=0)
    return dict(passed=all(conditions.values()),conditions=conditions,
        mean_exponential_ndcg_gain=float(delta.mean()),mean_rank_ic_gain=ic,
        fold_differences={str(k):float(v) for k,v in delta.items()},significance_claim=False)


def evaluate_stage(stage_folder, spec, predictions, schedule, prices, members, events):
    results,checks,failures = [],[],[]
    for window,(start,end) in WINDOWS.items():
        base = [d for d in schedule if pd.Timestamp(start)<=d['decision']<=pd.Timestamp(end)]
        q = predictions.loc[predictions.decision.isin([d['decision'] for d in base[:-1]])]
        chosen = prediction_schedule(base,q,spec['id'])
        config = dict(id=window+'_'+spec['id'],family='LAMBDA_PATHS',
                      name=spec['id'],market='ndx',weighting='equal')
        path = stage_folder/config['id']
        path.mkdir()
        write(path/'schedule.json',chosen)
        evaluate(stage_folder,config,q,chosen,prices,members,events)
        if (path/'metrics.csv').exists():
            results.append(pd.read_csv(path/'metrics.csv').assign(window=window,model=spec['id']))
        checks.extend([dict(window=window,model=spec['id'],**r)
            for r in json.loads((path/'reconciliation.json').read_text())])
        failures.extend([dict(window=window,model=spec['id'],**r)
            for r in json.loads((path/'failures.json').read_text())])
    if results:
        pd.concat(results,ignore_index=True).to_csv(stage_folder/'metrics.csv',index=False)
    pd.DataFrame(checks).to_csv(stage_folder/'reconciliation.csv',index=False)
    write(stage_folder/'failures.json',failures)
    return len(failures)


def seal(folder, status, **extra):
    write(folder/'manifest.json',dict(status=status,**extra,
        artifacts_sha256={str(p.relative_to(folder)):sha(p) for p in folder.rglob('*')
                          if p.is_file() and p!=folder/'manifest.json'}))


def fixed_stage(root, spec, table, schedule, prices, members, events, reference_validation):
    folder = root/spec['id']
    folder.mkdir()
    (folder/'models').mkdir()
    records,validation,predictions,selected,curves = [],[],[],{},{}
    validation_predictions = []
    test = table.loc[table.decision.dt.year.ge(2024)]
    for year,block in test.groupby(test.decision.dt.year):
        cutoff = block.decision.min()
        train,valid,_ = split_history(table,cutoff)
        full_valid = table.loc[table.decision.isin(valid.decision)]
        rounds = 100
        if spec['id']=='S2_early_stop':
            rounds,choice,history = select_rounds(train,valid.decision.min(),folder/'models',year)
            selected[str(year)] = choice
            curves[str(year)] = history
        else:
            selected[str(year)] = dict(selected_rounds=100,selection='fixed in registration')
        model,record = fit_fixed(train,valid.decision.min(),folder/'models',f'validation_{year}',spec,rounds)
        records.append(record)
        scored = score(model,full_valid,record)
        validation_predictions.append(scored.assign(validation_year=year))
        validation.append(validation_row(scored,year,record,full_valid,cutoff))
    v = pd.DataFrame(validation)
    v.to_csv(folder/'validation.csv',index=False)
    pd.concat(validation_predictions).to_csv(folder/'validation_predictions.csv.gz',index=False,compression='gzip')
    write(folder/'annual_rounds.json',selected)
    if curves:
        write(folder/'inner_learning_curves.json',curves)
    screen = advancement(v,reference_validation)
    write(folder/'advancement_screen.json',screen)
    print(spec['id'],'earlier validation',json.dumps(screen),flush=True)
    latest_model,latest_record = None,None
    for date,group in test.groupby('decision',sort=True):
        if date.month in (1,4,7,10):
            rounds = selected[str(date.year)]['selected_rounds']
            latest_model,latest_record = fit_fixed(table,date,folder/'models',
                f'outer_{date.year}_{date.month:02d}',spec,rounds)
            records.append(latest_record)
        predictions.append(score(latest_model,group,latest_record))
    pred = pd.concat(predictions,ignore_index=True)
    pred['rank'] = pred.groupby('decision').prediction.rank(method='first',ascending=False).astype(int)
    pred['selected'] = pred['rank'].le(10)
    pred.to_csv(folder/'predictions.csv.gz',index=False,compression='gzip')
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
    write(folder/'fit_records.json',records)
    case = pred.loc[pred.decision.eq(test.loc[test.decision.dt.year.eq(2026),'decision'].min())].copy()
    case['later_observed_rank'] = case.target.rank(method='first',ascending=False)
    case.to_csv(folder/'first_later_case.csv',index=False)
    pending_date = schedule[-1]['decision']
    pending = ranking(prices.loc[:pending_date],pending_date,members,'.SPX').reset_index()
    pending['decision'] = pending_date
    pending = add_relative_features(pending)
    pending_scored = score(latest_model,pending,latest_record)
    np.testing.assert_array_equal(pending_scored.prediction,
        score(latest_model,pending.assign(target=9999.,label_end=pd.Timestamp('2099-01-01')),latest_record).prediction)
    pending_scored.assign(outcome_status='PENDING_INCOMPLETE_HOLDING_PERIOD').to_csv(
        folder/'pending_predictions.csv',index=False)
    failures = evaluate_stage(folder,spec,pred,schedule,prices,members,events)
    seal(folder,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
         spec=spec,advancement=screen,failed_cost_cases=failures)
    return folder


def confidence(group):
    values = group.sort_values(['prediction','ticker'],ascending=[False,True])
    if len(values)<11:
        raise ValueError('need11 candidates for boundary gap')
    iqr = float(values.prediction.quantile(.75)-values.prediction.quantile(.25))
    gap = float(values.prediction.iloc[9]-values.prediction.iloc[10])
    normalized = gap/iqr if iqr>1e-12 else 0.
    momentum = set(values.sort_values(['mom12_1','ticker'],ascending=[False,True]).head(10).ticker)
    return dict(normalized_gap=normalized,overlap_with_momentum=len(set(values.head(10).ticker)&momentum))


def apply_trust(frame, policy, threshold):
    if policy not in POLICIES:
        raise ValueError('unknown trust policy')
    frames = []
    for date,group in frame.groupby('decision',sort=True):
        q = group.copy()
        info = confidence(q)
        strength = {'prior_only':0.,'half_correction':.5,'full_correction':1.}.get(policy)
        if policy=='margin_gate':
            strength = float(info['normalized_gap']>threshold)
        q['anchor_prediction'] = q.prediction
        q['prediction'] = (q.prediction if strength==1 else q.base_margin if strength==0
                           else q.base_margin+strength*q.learned_correction)
        q['selected_policy'] = policy
        q['correction_strength'] = strength
        q['reliability_high_margin'] = info['normalized_gap']>threshold
        q['normalized_gap'] = info['normalized_gap']
        q['overlap_with_momentum'] = info['overlap_with_momentum']
        q['margin_threshold'] = threshold
        frames.append(q)
    return pd.concat(frames,ignore_index=True)


def fit_trust_policy(validation, outer_cutoff):
    if validation.empty or not validation.label_end.lt(pd.Timestamp(outer_cutoff)).all():
        raise ValueError('trust fitting requires strictly matured earlier outcomes')
    if validation.decision.nunique()!=12:
        raise ValueError('trust fitting requires12 validation groups')
    gaps = [confidence(g)['normalized_gap'] for _,g in validation.groupby('decision')]
    threshold = float(np.median(gaps))
    attempts = []
    for policy in POLICIES:
        q = apply_trust(validation,policy,threshold)
        q['model'] = policy
        d = metrics(q)
        attempts.append(dict(policy=policy,exponential_ndcg10=float(d.exponential_ndcg10.mean()),
                             linear_ndcg10=float(d.linear_ndcg10.mean()),rank_ic=float(d.rank_ic.mean())))
    winner = max(range(len(attempts)),key=lambda i:attempts[i]['exponential_ndcg10'])
    return dict(policy=attempts[winner]['policy'],threshold=threshold,attempts=attempts,
        validation_max_label_end=str(validation.label_end.max()),outer_cutoff=str(pd.Timestamp(outer_cutoff)),
        validation_groups=12,selection_metric='common five-grade exponential NDCG10',
        selection_validation_is_independent=False)


def trust_stage(root, table, schedule, prices, members, events):
    folder = root/'S4_correction_trust'
    folder.mkdir()
    underlying_records = json.loads((ANCHOR/'fit_records.json').read_text())
    source = pd.read_csv(ANCHOR/'predictions.csv.gz',
        parse_dates=['decision','execution','label_end','fit_cutoff','max_training_label_end'])
    source = source.loc[source.model.eq('M1_momentum_anchor')].copy()
    selected,all_attempts,validation_scored,outer,source_checks = {},[],[],[],[]
    for year,block in source.groupby(source.decision.dt.year):
        cutoff = block.decision.min()
        _,valid,_ = split_history(table,cutoff)
        full_valid = table.loc[table.decision.isin(valid.decision)]
        record = next(r for r in underlying_records
                      if r['mode']=='M1_momentum_anchor' and r['tag']==f'validation_{year}')
        assert pd.Timestamp(record['max_label_end'])<full_valid.decision.min()
        model = xgb.XGBRanker()
        model.load_model(record['model_path'])
        v = predict_frame(model,full_valid,'M1_momentum_anchor')
        info = fit_trust_policy(v,cutoff)
        selected[str(year)] = info
        all_attempts.extend([dict(year=int(year),**r) for r in info['attempts']])
        q = apply_trust(v,info['policy'],info['threshold'])
        q['model'] = 'S4_correction_trust'
        validation_scored.append(q.assign(validation_year=year))
        scored = apply_trust(block,info['policy'],info['threshold'])
        scored['gate_fit_cutoff'] = cutoff
        scored['gate_validation_max_label_end'] = info['validation_max_label_end']
        scored['model'] = 'S4_correction_trust'
        outer.append(scored)
        source_checks.append(dict(year=int(year),native_validation_model=record['model_path'],
            native_model_sha256=sha(record['model_path']),max_fit_label=record['max_label_end'],
            validation_start=str(full_valid.decision.min()),outer_cutoff=str(cutoff)))
    write(folder/'annual_trust_policies.json',selected)
    write(folder/'native_validation_replay.json',source_checks)
    pd.DataFrame(all_attempts).to_csv(folder/'policy_validation_attempts.csv',index=False)
    pd.concat(validation_scored).to_csv(folder/'validation_predictions.csv.gz',index=False,compression='gzip')
    pred = pd.concat(outer,ignore_index=True)
    pred['rank'] = pred.groupby('decision').prediction.rank(method='first',ascending=False).astype(int)
    pred['selected'] = pred['rank'].le(10)
    pred.to_csv(folder/'predictions.csv.gz',index=False,compression='gzip')
    metrics(pred).to_csv(folder/'ranking_metrics.csv',index=False)
    first = pred.loc[pred.decision.eq(source.loc[source.decision.dt.year.eq(2026),'decision'].min())].copy()
    first['later_observed_rank'] = first.target.rank(method='first',ascending=False)
    first.to_csv(folder/'first_later_case.csv',index=False)
    pending = pd.read_csv(ANCHOR/'latest_pending_predictions.csv',parse_dates=['decision'])
    pending = pending.loc[pending.model.eq('M1_momentum_anchor')]
    info = selected[str(pending.decision.iloc[0].year)]
    apply_trust(pending,info['policy'],info['threshold']).assign(
        model='S4_correction_trust',gate_fit_cutoff=info['outer_cutoff'],
        gate_validation_max_label_end=info['validation_max_label_end']).to_csv(
            folder/'pending_predictions.csv',index=False)
    full_anchor_diagnostics = metrics(source)
    strata = []
    for date,g in source.groupby('decision'):
        info = selected[str(date.year)]
        d = full_anchor_diagnostics.loc[full_anchor_diagnostics.decision.eq(date)].iloc[0]
        flags = confidence(g)
        strata.append(dict(decision=date,normalized_gap=flags['normalized_gap'],
            overlap_with_momentum=flags['overlap_with_momentum'],
            earlier_threshold=info['threshold'],high_margin=flags['normalized_gap']>info['threshold'],
            full_anchor_exponential_ndcg10=float(d.exponential_ndcg10),
            full_anchor_rank_ic=float(d.rank_ic),candidates=len(g),
            missing_outcomes=int(g.target.isna().sum())))
    pd.DataFrame(strata).to_csv(folder/'reliability_by_decision.csv',index=False)
    failures = evaluate_stage(folder,dict(id='S4_correction_trust'),pred,schedule,prices,members,events)
    seal(folder,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failures else 'COMPLETE',
        policies=selected,failed_cost_cases=failures,
        interpretation='validation-selected shrinkage; not calibrated confidence or proof of ranker superiority')
    return folder


def run():
    root = Path('artifacts/lambdamart_paths')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ')
    root.mkdir(parents=True)
    frozen = {str(p):sha(p) for base in (RUN,FROZEN,ANCHOR,REFERENCE)
              for p in base.rglob('*') if p.is_file()}
    write(root/'frozen_hashes.json',frozen)
    config = dict(study='LAMBDAMART-PATHS-1',stages=STAGES,policies=POLICIES,windows=WINDOWS,
        return_convention='PriceClose plus reviewed exits; adjustments unverified',seed=42,
        code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        versions={n:importlib.metadata.version(n) for n in ('xgboost','numpy','pandas','scikit-learn')})
    write(root/'config.json',config)
    inputs = [PLAN,Path(__file__),Path('lab/experiment_lab.py'),Path('lab/research.py'),
              Path('lab/engine.py'),Path('data/processed/security_exit_terms.json')]
    write(root/'registration.json',dict(before_training=True,inputs_sha256={str(p):sha(p) for p in inputs}))
    (root/'runner_source.py').write_text(Path(__file__).read_text())
    completed = []
    try:
        verify_snapshot(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2'))
        for base in (ANCHOR,REFERENCE):
            manifest = json.loads((base/'manifest.json').read_text())
            assert all(sha(base/n)==v for n,v in manifest['artifacts_sha256'].items())
        table = pd.read_csv(ANCHOR/'monthly_feature_panel.csv.gz',
                            parse_dates=['decision','execution','label_end'])
        table = add_relative_features(table)
        table.to_csv(root/'processed_panel.csv.gz',index=False,compression='gzip')
        schedule = json.loads((ANCHOR/'decision_schedule.json').read_text())
        for row in schedule:
            for field in ('decision','execution'):
                row[field] = pd.Timestamp(row[field])
        prices = pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
        members = membership('ndx',prices)
        _,events = load_events()
        reference_validation = pd.read_csv(REFERENCE/'validation.csv')
        reference_validation = reference_validation.loc[reference_validation.model.eq('G1_exponential')]
        reference_validation.to_csv(root/'reference_validation.csv',index=False)
        for spec in STAGES:
            print('BEGIN',spec['id'],flush=True)
            folder = fixed_stage(root,spec,table,schedule,prices,members,events,reference_validation)
            stage_manifest = json.loads((folder/'manifest.json').read_text())
            assert all(sha(folder/p)==h for p,h in stage_manifest['artifacts_sha256'].items())
            assert all(sha(p)==h for p,h in frozen.items())
            completed.append(str(folder))
            print('COMPLETE',spec['id'],flush=True)
        print('BEGIN S4_correction_trust',flush=True)
        folder = trust_stage(root,table,schedule,prices,members,events)
        completed.append(str(folder))
        assert all(sha(p)==h for p,h in frozen.items())
        failed_cases = sum(len(json.loads((Path(path)/'failures.json').read_text())) for path in completed)
        seal(root,'COMPLETE_WITH_BLOCKED_PORTFOLIOS' if failed_cases else 'COMPLETE',
             completed_stages=completed,frozen_files_unchanged=len(frozen),
             failed_cost_cases=failed_cases)
    except Exception as exc:
        (root/'failure.txt').write_text(traceback.format_exc())
        seal(root,'FAILED',error=repr(exc),completed_stages=completed)
        raise
    finally:
        print(root,flush=True)
    return root


if __name__=='__main__':
    run()
