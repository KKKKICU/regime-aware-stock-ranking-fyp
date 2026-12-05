"""Read-only product adapters. Match runs to the actual snapshot; never choose by return."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .engine import ranking

STRATEGIES={
    'heuristic':('Transparent rules','elastic','heuristic','Fixed momentum–risk heuristic'),
    'momentum':('Momentum','elastic','momentum','12-to-1-month momentum'),
    'fixed':('Fixed linear model','elastic','fixed','Elastic Net · annual fixed fit'),
    'adaptive':('Refitted linear model','elastic','adaptive','Elastic Net · quarterly refit'),
    'lambdamart':('Nonlinear ranking','lambdamart','lambdamart','LambdaMART · quarterly refit'),
    'allocation':('Risk-aware sizing','allocation','allocation_minimum_variance','Same refitted-linear selections · constrained minimum variance'),
    'exposure':('Volatility-managed','exposure','exposure_target15','Same refitted-linear selections · 15% volatility target'),
    'universe':('Equal-weight universe','elastic','universe','All calculable sample stocks · equal weight'),
    'spy':('SPY benchmark','elastic','spy','SPY total-return control'),
}


def runs_for_snapshot(root,manifest):
    """Latest COMPLETE per stage, matched by snapshot and both content hashes."""
    found={}
    for path in sorted((Path(root)/'artifacts'/'runs').glob('*/manifest.json')):
        try:m=json.loads(path.read_text())
        except (OSError,ValueError):continue
        if m.get('status')!='COMPLETE':continue
        if any(m.get(k)!=manifest.get(k) for k in ['snapshot_id','processed_sha256','raw_sha256']):continue
        found[m['stage']]={'path':path.parent,'manifest':m}
    return found


def strategy_files(runs,key,bps=10):
    _,stage,prefix,_=STRATEGIES[key]
    if stage not in runs:return None
    folder=runs[stage]['path']
    paths={name:folder/f'{prefix}_{bps}bps_{name}.csv' for name in ['daily','trades']}
    if not all(p.exists() for p in paths.values()):return None
    return paths


def read_csv(path):
    return pd.read_csv(path)


def series_frames(runs,key,bps=10):
    paths=strategy_files(runs,key,bps)
    if paths is None:raise ValueError('No completed, snapshot-matched results for this strategy.')
    daily=pd.read_csv(paths['daily'],index_col=0,parse_dates=True)
    trades=pd.read_csv(paths['trades'],parse_dates=['decision','date'])
    return daily,trades


def context_rows(runs,key,decision,prices):
    """All eligible scores at a saved decision, including arbitrary score ties."""
    decision=pd.Timestamp(decision)
    model_key='adaptive' if key in ['allocation','exposure'] else key
    if model_key in ['fixed','adaptive','lambdamart']:
        stage='lambdamart' if model_key=='lambdamart' else 'elastic'
        path=runs[stage]['path']/'predictions.csv'
        rows=pd.read_csv(path,parse_dates=['decision','execution','label_end'])
        rows=rows.loc[(rows.model==model_key)&(rows.decision==decision)].copy()
        rows=rows.sort_values(['prediction','ticker'],ascending=[False,True]).set_index('ticker')
        rows['score']=rows.prediction
    elif model_key=='spy':
        rows=pd.DataFrame(index=pd.Index(['SPY'],name='ticker'));rows['score']=np.nan
        rows['vol63']=prices.loc[:decision,'SPY'].pct_change(fill_method=None).tail(63).std()*np.sqrt(252)
    else:
        rows=ranking(prices,decision).copy()
        if model_key=='momentum':
            rows['score']=rows.mom12_1;rows=rows.sort_values(['score','ticker'],ascending=[False,True])
        elif model_key=='universe':rows['score']=np.nan;rows=rows.sort_index()
    rows['display_rank']=range(1,len(rows)+1)
    if model_key in ['spy','universe']:rows['display_rank']=np.nan
    return rows


def selection_reason(row,key,tied=False):
    if key=='spy':return 'Broad-market benchmark exposure'
    if key=='universe':return 'Included in the complete-feature sample; not a selection signal'
    if tied:return 'Equal model scores; alphabetical tie-break determines the order'
    if key=='momentum':return 'Among the highest 12-to-1-month momentum scores'
    if key=='heuristic':
        parts={name:row.get(name,0)*w for name,w in [('momentum',.5),('trend',.2),('downside',.15),('volatility',.1),('drawdown',.05)]}
        label={'momentum':'Momentum','trend':'Trend','downside':'Downside stability','volatility':'Lower volatility','drawdown':'Smaller drawdowns'}
        best=sorted(parts,key=parts.get,reverse=True)[:2]
        return ' + '.join(label[n] for n in best)
    parts={k.removeprefix('contribution_'):v for k,v in row.items() if k.startswith('contribution_') and pd.notna(v)}
    if not parts:return 'Selected by its saved relative model score'
    names={'mom12_1':'12–1 momentum','mom6':'Six-month return','mom1':'One-month return','vol63':'Volatility','downside63':'Downside deviation','drawdown252':'Drawdown','beta126':'Market sensitivity','idio126':'Residual volatility'}
    best=max(parts,key=parts.get)
    return f"{names.get(best,best)} {'supports' if parts[best]>0 else 'least reduces'} the model score"


def holdings_table(runs,key,trade,previous,prices):
    rows=context_rows(runs,key,trade.decision,prices)
    old=context_rows(runs,key,previous.decision,prices) if previous is not None else pd.DataFrame()
    weights=json.loads(trade.target_weights);tied=rows.score.notna().any() and rows.score.nunique()==1
    records=[]
    for ticker,weight in weights.items():
        if weight<=0:continue
        if ticker=='CASH':
            records.append(dict(Holding=ticker,Weight=weight,Rank=np.nan,Reason='Uninvested balance; zero return assumed',Volatility=np.nan,Rank_change=np.nan));continue
        row=rows.loc[ticker] if ticker in rows.index else pd.Series(dtype=float)
        change=old.at[ticker,'display_rank']-row.get('display_rank',np.nan) if ticker in old.index else np.nan
        records.append(dict(Holding=ticker,Weight=weight,Rank=row.get('display_rank',np.nan),
            Reason=selection_reason(row,key,tied),Volatility=row.get('vol63',np.nan),Rank_change=change))
    return pd.DataFrame(records).sort_values(['Rank','Holding'],na_position='last'),rows


def changes_table(trade,previous):
    target=json.loads(trade.target_weights);prior=json.loads(previous.target_weights) if previous is not None else {}
    old=json.loads(trade.pre_stock_values);new=json.loads(trade.post_stock_values)
    records=[]
    for ticker in sorted(set(target)|set(prior)):
        a=prior.get(ticker,0);b=target.get(ticker,0)
        if a==0 and b==0:continue
        action='Entered' if a==0 else 'Exited' if b==0 else 'Resized' if abs(a-b)>1e-10 else 'Retained'
        drifted=(old.get(ticker,0)/trade.pre_equity) if ticker!='CASH' else 1-sum(old.values())/trade.pre_equity
        records.append(dict(Holding=ticker,Change=action,Previous_target=a,New_target=b,Target_change=b-a,
            Pretrade_weight=drifted,Trade_value=new.get(ticker,0)-old.get(ticker,0) if ticker!='CASH' else np.nan))
    return pd.DataFrame(records)


def comparison_table(runs,bps=10):
    rows=[]
    for key,(label,stage,prefix,method) in STRATEGIES.items():
        if strategy_files(runs,key,bps) is None:continue
        metrics=pd.read_csv(runs[stage]['path']/'metrics.csv',index_col=0).loc[f'{prefix}_{bps}bps']
        d,_=series_frames(runs,key,bps)
        rows.append(dict(Strategy=label,Method=method,key=key,Start=d.index[0],End=d.index[-1],**metrics.to_dict()))
    out=pd.DataFrame(rows)
    if not out.empty and (out.Start.nunique()!=1 or out.End.nunique()!=1):
        raise ValueError('Strategy periods do not match. Rerun comparisons on common dates.')
    return out
