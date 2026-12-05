"""Independent hash, arithmetic and inference-scope verification for Phase6C."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .price_unit_research import OUT
from .lambdamart_paths import sha,write


def review():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);manifest=json.loads((root/'manifest.json').read_text());frozen=json.loads((root/'frozen_inputs.json').read_text())
    assert all(sha(root/p)==h for p,h in manifest['artifacts_sha256'].items())
    assert all(sha(p)==h for p,h in frozen.items())
    old=json.loads(Path('artifacts/interpretation/20261113T061714063477Z/frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in old.items())
    prior=[]
    for marker,key in [('reports/phase6/latest.json','dataset'),('reports/phase6b/latest.json','path')]:
        folder=Path(json.loads(Path(marker).read_text())[key]);m=json.loads((folder/'manifest.json').read_text());assert all(sha(folder/p)==h for p,h in m['artifacts_sha256'].items());prior.append(dict(folder=str(folder),artifacts=len(m['artifacts_sha256'])))
    native=pd.read_csv(root/'native_prediction_replay.csv');assert len(native)==8 and native.ridge_error.eq(0).all() and native.ranker_error.eq(0).all() and native.training_labels_mature.all()
    candidates=pd.read_csv(root/'diagnostic_candidate_counts.csv');assert candidates.qualified.ge(15).all()
    coverage=pd.read_csv(root/'row_source_coverage.csv');assert len(coverage)==232 and coverage.qualified_for_numerical_diagnostic.all() and coverage.maximum_quote_difference.le(.00501).all()
    scores=pd.read_csv(root/'diagnostic_scores.csv');assert not {'target','actual_return','rank_ic','ndcg','realised_return'}&set(scores)
    result=pd.read_csv(root/'score_reproducibility.csv');assert len(result)==48 and result.top10_overlap.eq(10).all()
    for (market,day,family),g in scores.groupby(['market','decision','family']):
        source=g.loc[g.input_view.eq('source_rebuilt')].set_index('ticker').value
        for view in ('publisher_rounded','constant_rescaled'):
            alt=g.loc[g.input_view.eq(view)].set_index('ticker').value;assert set(source.index)==set(alt.index)
            row=result.loc[result.market.eq(market)&result.decision.eq(day)&result.family.eq(family)&result.comparison.eq(view)].iloc[0]
            actual=len(set(source.sort_values(ascending=False).head(10).index)&set(alt.sort_values(ascending=False).head(10).index));assert actual==row.top10_overlap
    feat=pd.read_csv(root/'feature_invariance.csv');assert feat.max_constant_scale_feature_error.max()<1e-10 and feat.max_source_vs_saved.max()<1e-10
    pair=pd.read_csv(root/'legacy_pair_validation.csv');assert pair.max_dividend_factor_identity_error.max()<1e-4
    assert len(pd.read_csv(root/'legacy_provider_paired_observations.csv'))==94
    spec=pd.read_csv(OUT/'exact_field_requests.csv');assert 'TR.CAAdjustmentFactor' in set(spec.field) and 'TR.CAAdjustmentType' in set(spec.field)
    assert 'TR.AdjmtFactorAdjustmentFactor' not in set(spec.field)
    requests=pd.read_csv(OUT/'bounded_security_date_requests.csv');assert len(requests)==11 and not requests.substitution_allowed.any()
    optional=pd.read_csv(OUT/'original32_sp500_ranking_export_universe.csv');assert len(optional)==32 and optional.admitted.all()
    template=json.loads((OUT/'paired_import_coverage_template.json').read_text());assert len(template)==32 and all(r['complete_history'] is False for r in template.values())
    matrix=pd.read_csv(OUT/'ranking_portfolio_eligibility.csv');assert matrix.loc[matrix.study.str.contains('predictive ranking'),'status'].eq('BLOCKED_ECONOMIC_LABEL_GATE').all()
    readiness=json.loads((OUT/'PROSPECTIVE_READINESS.json').read_text());assert readiness['new_predictions']==readiness['new_trades']==readiness['new_prospective_outcomes']==0
    source=json.loads(Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2/manifest.json').read_text());local=[]
    for name,h in source['raw_sha256'].items():
        p=Path('/Users/shihongwong/Downloads/data')/name;local.append(dict(path=str(p),exists=p.exists(),unchanged=p.exists() and sha(p)==h))
    assert all(x['unchanged'] for x in local);write(OUT/'local_workbook_checks.json',local)
    # Prior run preserved with explicit source override; numerical files should be unchanged.
    previous=[]
    for folder in sorted(root.parent.iterdir()):
        if folder==root or not (folder/'superseded_schema_record.json').exists():continue
        meta=json.loads((folder/'superseded_schema_record.json').read_text());hashes=json.loads((folder/'frozen_inputs.json').read_text())
        for path,h in hashes.items():assert sha(folder/meta['source_override'][path] if path in meta['source_override'] else path)==h
        files=[p for p in root.glob('*.csv')];assert all(sha(p)==sha(folder/p.name) for p in files);previous.append(dict(folder=str(folder),exact_numerical_files=len(files)))
    summary=dict(run=str(root),model_fits=0,performance_metrics=0,new_backtests=0,native_prediction_rows=int(native.ridge_rows.sum()+native.lambdamart_rows.sum()),native_groups=8,matched_source_rows=232,complete_stock_session_checks=232*253,score_view_comparisons=48,old_inputs_verified=len(old),current_run_dependencies=len(frozen),prior_version_hash_checks=prior,workbooks_unchanged=7,legacy_auxiliary_pairs=94,new_lseg_price_pairs=0,new_primary_document_requests=2,source_schema_replay=previous,scope='Numerical reproducibility and import-contract checks only;no economic skill/portfolio performance certificate')
    write(OUT/'verification.json',summary);print(json.dumps(summary,indent=2));return summary

if __name__=='__main__':review()
