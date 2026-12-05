"""Read-only review of economic-unit diagnostics and preserved original evidence."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .economic_audit import OUT,PRICE,ACTIONS,SAMPLE
from .economic_units import study_status
from .lambdamart_paths import sha,write


def review():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);m=json.loads((root/'manifest.json').read_text());sources=json.loads((root/'source_hashes.json').read_text())
    assert all(sha(root/p)==h for p,h in m['artifacts_sha256'].items())
    assert all(sha(p)==h for p,h in sources.items())
    old=json.loads(Path('artifacts/interpretation/20261113T061714063477Z/frozen_hashes.json').read_text());assert all(sha(p)==h for p,h in old.items())
    ident=Path(json.loads(Path('reports/phase6/latest.json').read_text())['dataset']);im=json.loads((ident/'manifest.json').read_text());assert all(sha(ident/p)==h for p,h in im['artifacts_sha256'].items())
    external=0
    for f in (PRICE,ACTIONS):
        x=json.loads((f/'manifest.json').read_text());assert all(sha(f/p)==h for p,h in x['artifacts_sha256'].items());external+=len(x['artifacts_sha256'])
    splits=pd.read_csv(root/'split_double_count_diagnostics.csv');np.testing.assert_allclose(splits.stored_post/splits.stored_pre-1,splits.stored_price_return,atol=1e-14,rtol=0);np.testing.assert_allclose(splits.legal_split_ratio*splits.stored_post/splits.stored_pre-1,splits.wrong_extra_share_multiplication_return,atol=1e-13,rtol=0)
    t=json.loads((root/'lilac_class_c_terms_correction.json').read_text());assert not t['enabled'] and t['stock_ratio']==1 and t['successor_class']==t['predecessor_class']=='C';assert t['predecessor_factor'] is t['successor_factor'] is None
    b=pd.read_csv(root/'transition_unit_boundaries.csv');np.testing.assert_allclose((b.contractual_cash+b.contractual_ratio*b.stored_post)/b.stored_pre-1,b.naive_unverified_k1_mark_change,atol=1e-14,rtol=0);assert not b.conversion_enabled.any()
    inv=pd.read_csv(root/'portfolio_path_inventory.csv');assert len(inv)==147 and inv.trade_file_found.all() and inv.case_id.is_unique
    assert inv.saved_arithmetic_status.eq('COMPLETE').sum()==117 and inv.saved_arithmetic_status.eq('BLOCKED').sum()==30
    q=pd.read_csv(root/'cached_price_comparison.csv');assert q.within_display_cent_tolerance.all() and int(q.common_cached_dates.sum())==840
    e=pd.read_csv(root/'existing_ledger_reconciliation.csv');assert len(e)==6 and e.max_wealth_error.max()<1e-9
    w=pd.read_csv(root/'wba_entitlement_unit_review.csv');assert w.new_certified_cash_total.isna().all() and w.new_certified_rights_total.isna().all() and not w.stored_units_are_legal_shares_verified.any();assert w.legal_cash_per_share.eq(11.45).all() and w.rights_per_legal_share.eq(1.).all()
    gate=pd.read_csv(OUT/'experiment_validation_gates.csv')
    for r in gate.to_dict('records'):assert study_status(r['required_gates'].split(','),r)==r['status']
    price=gate.loc[gate.study.eq('Reconciled expanded S&P price-only matched comparison')].iloc[0];assert price.C=='NOT_REQUIRED' and price.status=='BLOCKED'
    readiness=json.loads((OUT/'PROSPECTIVE_READINESS.json').read_text());assert readiness['predictions_created']==readiness['trades_created']==readiness['prospective_outcomes']==0
    # Prioritize by observed old 10bps capital paths, not intended future holdings or returns.
    priorities=[];cases=inv.loc[inv.bps.eq(10)]
    for ric in SAMPLE:
        held=cases.sample_held.fillna('').map(lambda s:ric in s.split(';'))
        priorities.append(dict(ric=ric,prior_10bps_cases_held=int(held.sum()),source_case_denominator=len(cases),new_reconciled_holdings_known=False,issue='TERMINAL_LEGAL_UNIT_OR_RESIDUAL' if ric in ('EA.OQ^H26','WBA.OQ^H25') else 'HISTORICAL_TRANSITION_OR_MISSING' if ric in ('JCI.N^I16','LILAK.OQ^A18','LILA.OQ^A18') else 'SPLIT_OR_DIVIDEND_PRICE_BASIS',interpretation='Counts of saved strategy/scenario paths,not independent discoveries or new-cohort exposures'))
    pd.DataFrame(priorities).to_csv(OUT/'issue_priority_inventory.csv',index=False)
    result=dict(data_version=str(root),old_frozen_hashes_verified=len(old),phase6_data_hashes_verified=len(im['artifacts_sha256']),existing_external_hashes_verified=external,source_dependency_hashes=len(sources),cached_quote_checks=840,existing_portfolio_paths=147,existing_ledger_reconciliations=6,max_ledger_error=float(e.max_wealth_error.max()),lilac_legal_terms_verified=True,lilac_executable=False,comparison_permitted=False,new_model_fits=0,new_financial_backtests=0,status='VERIFIED_DIAGNOSTICS_GATES_STILL_INCOMPLETE')
    write(OUT/'verification.json',result);print(json.dumps(result,indent=2));return result

if __name__=='__main__':review()
