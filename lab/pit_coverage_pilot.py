"""Local read-only Phase6 validation pilot; no fitting, prediction or backtest.

Only counts/statuses/hashes and monthly aggregates leave the local source reader.
Uses existing reconstruction and feature/label functions, not another pipeline.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from tools.run_review_task import sha
from .historical_identity import (resolve_source, reconstruct_membership, active_members,
    label_within_security, resolve_dated_relationship, security_id)
from .engine import feature_frame
from .research import COMPACT, split_history
from .price_evidence import ranking_gate

ROOT=Path(__file__).resolve().parents[1]
SNAP=ROOT/'data/lseg/snapshots/66d5c0c2d8af723b0ad2'
HIST=ROOT/'data/historical_security/v1/3d26b58ab056199bc30e'
RUN=ROOT/'artifacts/lseg_runs/20261008T045750866811Z'
SOURCE=Path('/Users/shihongwong/Downloads/data')

def read(path, dates=()):
    return pd.read_csv(path,parse_dates=list(dates),float_precision='round_trip')

def source_records(snapshot=SNAP,source=SOURCE):
    """Compare original cached membership cells to each retained import row locally."""
    ss=read(snapshot/'membership_snapshots.csv');ev=read(snapshot/'membership_events.csv')
    checked=0;null_named=0;empty_base=0
    for file,rows in pd.concat([ss.assign(event=False),ev.assign(event=True)]).groupby('file'):
        book=load_workbook(source/file,read_only=True,data_only=True)
        try:
            for sn,g in rows.groupby('sheet'):
                cells={n:r for n,r in enumerate(book[sn].iter_rows(values_only=True),1)}
                for r in g.itertuples():
                    x=cells[r.row]
                    if r.event:
                        assert str(pd.Timestamp(x[1]).date())==r.date and x[2]==r.ric and x[3]==r.name and x[4]==r.change
                    else:assert x[1]==r.ric and x[2]==r.name
                    checked+=1
            if file.startswith('NASDAQ'):
                empty_base=int(book['NDX_01_BASE_2015']['B4'].value=='NULL')
                null_named=sum(r[1]=='NULL' and r[2] not in (None,'NULL') for r in book['NDX_08_CHECKPOINT_2026'].iter_rows(min_row=4,values_only=True))
        finally:book.close()
    assert empty_base==1 and null_named==5,'Known source limitations changed;investigate rather than reset expectations'
    return dict(verified_retained_rows=checked,snapshot_rows=len(ss),event_rows=len(ev),ndx_missing_2015_base=True,ndx_2026_named_rows_without_ric=null_named)

def validate(output):
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():raise ValueError('Refuse to overwrite pilot evidence')
    inputs={}
    def pin(p):
        p=Path(p);inputs[str(p)]=sha(p)
    imported=json.loads((SNAP/'manifest.json').read_text())
    for name,h in imported['raw_sha256'].items():
        assert sha(SOURCE/name)==h and sha(SNAP/'raw'/name)==h
        pin(SOURCE/name);pin(SNAP/'raw'/name)
    for name,h in imported['processed_sha256'].items():assert sha(SNAP/name)==h;pin(SNAP/name)
    pin(SNAP/'manifest.json')
    manifest=json.loads((HIST/'manifest.json').read_text());pin(HIST/'manifest.json')
    for name,h in manifest['artifacts_sha256'].items():assert sha(HIST/name)==h;pin(HIST/name)
    # Prior uncommitted inventory is an existing result, not part of this builder diff.
    for p in (ROOT/'reports/workbook_inventory_20261114').rglob('*'):
        if p.is_file():pin(p)
    source=source_records()
    mapped=read(HIST/'source_identity_map.csv');rules=read(HIST/'reviewed_rules.csv').to_dict('records')
    collisions={(m,str(pd.Timestamp(d).date()),ric) for (m,d,ric),n in mapped.groupby(['market','date','ric']).name.nunique().items() if n>1}
    for r in mapped.to_dict('records'):
        actual=resolve_source(r,rules,collisions)
        for k in ('proposed_key','status','admitted','evidence_id'):assert actual[k]==r[k],f'Source identity mismatch:{k}'
    # Dated claim matching is distinct from the raw alias string and from prices.
    relationships=read(HIST/'dated_security_relationships.csv',('valid_from','valid_to'))
    old=relationships.loc[relationships.historical_key.eq('JCI.N^I16') & relationships.admitted].iloc[0]
    a=resolve_dated_relationship(relationships,old.market,old.raw_ric,old.source_name,old.valid_from)
    assert a==security_id('JCI.N^I16')
    assert resolve_dated_relationship(relationships,old.market,old.raw_ric,old.source_name,old.valid_from-pd.Timedelta(days=1)) is None
    assert resolve_dated_relationship(relationships,old.market,old.raw_ric,old.source_name,old.valid_to) is None
    events=read(SNAP/'membership_events.csv');aliases=json.loads((HIST/'event_alias_proposals.json').read_text())
    reg=read(HIST/'cohort_old_to_new.csv');coverage=[];markets={};prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip');pin(RUN/'price_close_panel.csv.gz')
    for market in ('sp500','ndx'):
        intervals,issues=reconstruct_membership(mapped.loc[mapped.market.eq(market)],events.loc[events.market.eq(market)],'2026-10-01',[a for a in aliases if a['market']==market])
        stored=read(HIST/f'{market}_observed_membership.csv',('join','leave'))
        pd.testing.assert_frame_equal(intervals,stored,check_dtype=False)
        stored_issues=read(HIST/f'{market}_membership_issues.csv',('date',))
        pd.testing.assert_frame_equal(issues,stored_issues,check_dtype=False)
        admitted=read(HIST/f'{market}_admitted_membership.csv',('join','leave'))
        boundaries=0
        prejoin=0
        for ric,g in intervals.groupby('ric'):
            assert ric not in active_members(intervals,g['join'].min()-pd.Timedelta(days=1))
            prejoin+=1
        for r in intervals.itertuples():
            assert r.ric in active_members(intervals,r.join)
            if pd.notna(r.leave):assert r.ric not in active_members(intervals,r.leave)
            boundaries+=1+int(pd.notna(r.leave))
        qreg=reg.loc[reg.market.eq(market)]
        checked_rows=0;unknown=0
        for scope in ('original','combined'):
            for layer in ('raw','proposed','admitted'):
                panel=read(HIST/f'{market}_{scope}_{layer}_price_panel.csv.gz',('decision','label_end'))
                assert not panel.duplicated(['decision','ticker']).any()
                assert np.isfinite(panel[COMPACT].to_numpy()).all()
                if layer!='raw':
                    allowed=admitted if layer=='admitted' else intervals
                    for day,g in panel.groupby('decision'):assert set(g.ticker)<=active_members(allowed,day)
                for day,g in panel.groupby('decision'):
                    ext=set(qreg.loc[qreg.cohort.eq('extension'),'ric' if layer=='raw' else 'proposed_key'])
                    coverage.append(dict(market=market,scope=scope,layer=layer,decision=day,candidates=len(g),known_targets=int(g.target.notna().sum()),extension_candidates=int(g.ticker.isin(ext).sum())))
                checked_rows+=len(panel);unknown+=int(panel.target.isna().sum())
        panel=read(HIST/f'{market}_combined_admitted_price_panel.csv.gz',('decision','label_end'))
        feature_rows=0;missing_controls=0
        for day in (panel.decision.min(),panel.decision.max()):
            g=panel.loc[panel.decision.eq(day)].set_index('ticker');names=set(g.index)
            frame=feature_frame(prices,day,benchmark='.SPX',candidates=names)
            assert names<=set(frame.index)
            np.testing.assert_allclose(frame.loc[g.index,COMPACT],g[COMPACT],rtol=1e-12,atol=1e-12)
            changed=prices.copy();changed.loc[changed.index>day]*=1000
            pd.testing.assert_frame_equal(frame,feature_frame(changed,day,benchmark='.SPX',candidates=names))
            missing=prices.copy();ric=sorted(names)[0];missing.at[prices.loc[:day].index[-2],ric]=np.nan
            assert ric not in feature_frame(missing,day,benchmark='.SPX',candidates=names).index
            feature_rows+=len(g);missing_controls+=1
        train,valid,available=split_history(panel,panel.decision.max())
        assert train.label_end.max()<valid.decision.min() and valid.label_end.max()<panel.decision.max()
        assert available.target.notna().all()
        markets[market]=dict(intervals=len(intervals),boundary_assertions=boundaries,prejoin_assertions=prejoin,unresolved_membership_issues=len(issues),panel_rows_checked=checked_rows,unknown_targets_retained_across_views=unknown,feature_rows_reproduced=feature_rows,missing_feature_negative_controls=missing_controls,train_groups=train.decision.nunique(),validation_groups=valid.decision.nunique(),mature_known_rows=len(available))
    q=pd.DataFrame(coverage).sort_values(['market','scope','layer','decision']).reset_index(drop=True)
    expected=read(HIST/'monthly_coverage.csv',('decision',)).sort_values(['market','scope','layer','decision']).reset_index(drop=True)
    pd.testing.assert_frame_equal(q,expected,check_dtype=False)
    q.to_csv(output.parent/'monthly_coverage.csv',index=False)
    assert label_within_security('2016-08-31','2016-09-02',['2016-09-06'])
    assert not label_within_security('2016-08-31','2016-09-30',['2016-09-06'])
    assert not label_within_security('2016-08-31',pd.NaT,[])
    # Do not infer these evidence booleans from a complete feature vector.
    evidence=dict(identity_verified=False,membership_verified=False,features_available=True,
        label_convention_verified=False,label_quotes_verified=False,same_claim_verified=False,chronology_verified=True,
        label_start='2026-08-03',label_end='2026-09-01')
    blocked=ranking_gate(evidence);assert 'label_convention_verified' in blocked
    assert all(sha(p)==h for p,h in inputs.items()),'Protected input changed'
    result=dict(mechanical_status='PASS',scientific_readiness='BLOCKED',source_records=source,
        identity_rows_reproduced=len(mapped),monthly_coverage_rows=len(q),markets=markets,
        ranking_blockers=blocked,protected_inputs_sha256=inputs,
        fits=0,predictions=0,backtests=0,downloads=0,
        limitations=['Observed membership remains provisional;five NULL Nasdaq identifiers are not confirmed departures.',
            'Exact dated identity admission is not permanent-ID or legal price/share continuity certification.',
            'TR.PriceClose return/adjustment convention and complete economic labels remain unsupported.',
            'Unknown targets are retained in coverage;this pilot is not a predictive-performance comparison.'])
    output.write_text(json.dumps(result,indent=2,default=lambda x:int(x) if isinstance(x,np.integer) else str(x))+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('protected_inputs_sha256','markets')},default=str))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True);args=parser.parse_args();validate(args.output)
