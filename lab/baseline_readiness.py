"""Phase8 source/readiness gate. Never downloads prices,fits models or promotes a study."""
from pathlib import Path
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import hashlib,json,importlib.metadata as md
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/phase8'
IR_EXPECTED={
'sp500_stocks.csv':'050d68270459f64c78270b43516d560ebeedc7853a1df69c062978838513df80',
'sp500_companies.csv':'8e3433d0bbf4d3ca5bc644143c31497708ca06e065d273972e4725294ee7fbd7'}


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ranking_gate(evidence):
    """Scope-specific requirements;legal terminal liquidation is a separate portfolio gate."""
    required=('immutable_source','usage_scope_supported','population_declared','identities_supported',
        'return_convention_supported','benchmark_compatible','chronology_coverage','candidate_coverage','scope_authorised')
    return [name for name in required if evidence.get(name) is not True]


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    # Explicit known-location inspection;absence here is not a whole-computer assertion.
    roots=[ROOT,Path('/Users/shihongwong/Downloads'),Path('/Users/shihongwong/FPY'),Path('/Users/shihongwong/Documents'),Path('/Users/shihongwong/Desktop'),Path('/Users/shihongwong/.cache/kagglehub/datasets/darkmatternet')]
    import os,zipfile
    found=[];archive_checks=[]
    for root in roots:
        if not root.exists():continue
        for directory,dirs,files in os.walk(root):
            if len(Path(directory).relative_to(root).parts)>=5:dirs[:]=[]
            dirs[:]=[d for d in dirs if not d.startswith('.') and d not in ('node_modules','artifacts','.venv')]
            for name in files:
                if name in IR_EXPECTED or name=='CHAPTER_3_ANALYSIS_NOTEBOOK.ipynb':
                    p=Path(directory)/name;h=digest(p);found.append(dict(path=str(p),file=name,sha256=h,bytes=p.stat().st_size,original_match=h==IR_EXPECTED.get(name)))
    for archive in [ROOT.parent/'FYP BUILDING (Codex).zip',Path.home()/'Downloads/drive-download-20261021T163026Z-1-001.zip',Path.home()/'Downloads/reports.zip']:
        if archive.is_file():
            with zipfile.ZipFile(archive) as z:
                names=z.namelist();matches=[n for n in names if Path(n).name in IR_EXPECTED or Path(n).name=='CHAPTER_3_ANALYSIS_NOTEBOOK.ipynb']
                archive_checks.append(dict(path=str(archive),bytes=archive.stat().st_size,entries=len(names),matching_member_names=matches,method='ZIPdirectory only;no extraction/no hash claim for uninspected nested archives'))
    supplied={r['file'] for r in found if r['original_match']}
    from .data import load,current
    p,manifest=load(ROOT/'data');folder=current(ROOT/'data');raw_checks=[]
    for ticker in p:
        raw=folder/'raw'/f'{ticker}.csv';q=pd.read_csv(raw,index_col=0,parse_dates=True);q.index=pd.to_datetime(q.index).tz_localize(None)
        ratio=q['Adj Close']/q.Close;expected=1/(1-q.Dividends/q.Close.shift(1));err=(ratio/ratio.shift(1)-expected).abs()
        raw_checks.append(dict(ticker=ticker,rows=len(q),first=str(q.index.min().date()),last=str(q.index.max().date()),required_columns_present={'Adj Close','Close','Dividends','Stock Splits'}<=set(q),interior_missing=int(q.loc[q['Adj Close'].first_valid_index():,'Adj Close'].isna().sum()),dividends=int(q.Dividends.ne(0).sum()),splits=int(q['Stock Splits'].ne(0).sum()),max_provider_dividend_factor_residual=float(err.max()),raw_sha256=digest(raw),interpretation='Provider-internal adjustment identity only;does not independently validate special distributions or legal identity'))
    pd.DataFrame(raw_checks).to_csv(OUT/'yahoo_source_checks.csv',index=False)
    lsegdir=ROOT/'data/lseg/snapshots/66d5c0c2d8af723b0ad2'
    lsegmeta=json.loads((lsegdir/'manifest.json').read_text())
    lseg_hashes={name:(lsegdir/'raw'/name).is_file() and digest(lsegdir/'raw'/name)==value for name,value in lsegmeta['raw_sha256'].items()}
    a=dict(immutable_source=len(supplied)==2,usage_scope_supported=None,population_declared=None,identities_supported=None,return_convention_supported=None,benchmark_compatible=None,chronology_coverage=None,candidate_coverage=None,scope_authorised=True)
    b=dict(immutable_source=all(lseg_hashes.values()),usage_scope_supported=None,population_declared=True,identities_supported=None,return_convention_supported=None,benchmark_compatible=True,chronology_coverage=True,candidate_coverage=True,scope_authorised=True)
    c=dict(immutable_source=True,usage_scope_supported=None,population_declared=True,identities_supported=None,return_convention_supported=None,benchmark_compatible=True,chronology_coverage=True,candidate_coverage=True,scope_authorised=None)
    # Unknown is null and unmet,not disproven. Keep reasons explicit.
    candidates={name:dict(gates=value,unmet=ranking_gate(value),ranking_enabled=not ranking_gate(value),portfolio_enabled=False) for name,value in [('A_original_IR',a),('B_frozen_LSEG',b),('C_Yahoo_fixed40_candidate',c)]}
    result=dict(schema='baseline-readiness-v1',checked_utc=datetime.now(timezone.utc).isoformat(),local_date=str(datetime.now(ZoneInfo('Asia/Kuala_Lumpur')).date()),original_expected_hashes=IR_EXPECTED,search_roots=[str(r) for r in roots],search_depth=5,archive_directory_checks=archive_checks,original_files_found=found,missing_original=[name for name in IR_EXPECTED if name not in supplied],lseg_original_hashes_match=lseg_hashes,notebook_recovered=any(r['file']=='CHAPTER_3_ANALYSIS_NOTEBOOK.ipynb' for r in found),candidates=candidates,
        yahoo=dict(snapshot=manifest['snapshot_id'],processed_sha256=manifest['processed_sha256'],raw_bundle_sha256=manifest['raw_sha256'],securities=len(p.columns)-1,benchmark='SPY',sessions=len(p),first=str(p.index.min().date()),last=str(p.index.max().date()),min_stock_observations=int(p.drop(columns='SPY').notna().sum().min()),return_basis='Provider adjusted-close units;not independently certified total returns',source_rule='Previously registered retrospective40-stock configuration;not the original306formation cohort'),baseline_executed=False,model_fits=0,prices_downloaded=0,judgement='No new economically supported ranking/portfolio baseline authorised by the available source evidence;existing numerical references remain executable',versions={n:md.version(n) for n in ['numpy','pandas','scikit-learn','xgboost','streamlit','yfinance']})
    (OUT/'DATASET_GATE_RESULTS.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result

if __name__=='__main__':run()
