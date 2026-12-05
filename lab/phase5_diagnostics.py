"""Descriptive post-execution diagnostics; never select features or policies."""
from pathlib import Path
import argparse
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .phase5 import OUT,COMPACT,REL
from .lambdamart_paths import write,sha

def run(root,stress):
    root=Path(root);stress=Path(stress);state_rows=[];source_hashes={};pairs=[]
    fig,axes=plt.subplots(1,2,figsize=(14,6))
    for market,ax in zip(('sp500','ndx'),axes):
        p=root/market/'relationship_panel.csv.gz';q=pd.read_csv(p,parse_dates=['decision','label_end'])
        first=pd.read_csv(root/market/'learning/relations/predictions.csv.gz',usecols=['decision']).decision.min();q=q.loc[q.label_end.lt(pd.Timestamp(first))&q.target.notna()]
        corr=q[COMPACT+REL].corr(method='spearman');corr.to_csv(OUT/f'{market}_earlier_feature_correlations.csv')
        ax.imshow(corr,vmin=-1,vmax=1,cmap='coolwarm');ax.set_xticks(range(len(corr)),corr.columns,rotation=90,fontsize=7);ax.set_yticks(range(len(corr)),corr.index,fontsize=7);ax.set_title(market+' earlier matured inputs')
        for a in REL:
            for b in COMPACT:pairs.append(dict(market=market,new_feature=a,original_feature=b,earlier_spearman=float(corr.at[a,b])))
        statefile=Path('artifacts/phase3/20261108T135314297444Z')/market/'market_states.csv';source_hashes[str(statefile)]=sha(statefile);states=pd.read_csv(statefile,index_col=0,parse_dates=True)
        for file in OUT.glob(market+'_*_ranking.csv'):
            name=file.name[len(market)+1:-len('_ranking.csv')];ranking=pd.read_csv(file,parse_dates=['decision']);observed=states.return63.reindex(pd.DatetimeIndex(ranking.decision));assert observed.notna().all();ranking['native_trend']=np.where(observed.to_numpy()>=0,'nonnegative','negative')
            for state,g in ranking.groupby('native_trend'):state_rows.append(dict(market=market,strategy=name,state=state,months=len(g),mean_rank_ic=float(g.rank_ic.mean()),exponential_ndcg10=float(g.exponential_ndcg10.mean()),interpretation='descriptive,previously declared zero-sign state;no training/selection'))
    fig.suptitle('Earlier-data feature correlations;no feature removal or outcome selection');fig.tight_layout();fig.savefig(OUT/'figures/earlier_correlations.png',dpi=140);plt.close(fig)
    pd.DataFrame(pairs).to_csv(OUT/'relationship_redundancy.csv',index=False);pd.DataFrame(state_rows).to_csv(OUT/'state_comparison.csv',index=False)
    fig,axes=plt.subplots(2,2,figsize=(12,7),sharex='col')
    for market,j in [('sp500',0),('ndx',1)]:
        for name in ('equal','capped_erc','factor3','full_lw'):
            d=pd.read_csv(stress/market/'stress2022'/('momentum_'+name)/'10bps_daily.csv',index_col=0,parse_dates=True);axes[0,j].plot(d.index,d.equity,label=name);axes[1,j].plot(d.index,d.equity/d.equity.cummax().clip(lower=1)-1)
        axes[0,j].set_title(market+'2022momentum,same selections');axes[0,j].legend(fontsize=8);axes[0,j].set_ylabel('Wealth');axes[1,j].set_ylabel('Drawdown')
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'figures/stress_allocations.png',dpi=140);plt.close(fig)
    write(OUT/'diagnostic_sources.json',dict(sources=source_hashes,rule='native trailing63return sign,zero threshold already used in prior work',status='post-execution description only;no selected policy'))
    print('DIAGNOSTICS_COMPLETE',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('stress',type=Path);a=p.parse_args();run(a.run,a.stress)
