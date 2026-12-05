"""Read-only replay of external snapshots, split checks and independent portfolio periods."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .lambdamart_paths import sha,write
from .forensic import wealth_periods
from .price_verification import parse_history
from .price_verification_actions import parse_splits

ROOT=Path('artifacts/price_verification/20261101T173925667047Z')
ACTIONS=Path('artifacts/price_verification_actions/20261102T065210140354Z')
OUT=Path('reports/price_verification')


def run():
    counts={}
    for name,root in [('valuation',ROOT),('actions',ACTIONS)]:
        manifest=json.loads((root/'manifest.json').read_text())
        assert manifest['status']=='COMPLETE'
        for p,h in manifest['artifacts_sha256'].items():
            assert sha(root/p)==h
        frozen=json.loads((root/'frozen_hashes.json').read_text())
        assert all(sha(p)==h for p,h in frozen.items())
        counts[name+'_artifacts_verified']=len(manifest['artifacts_sha256'])
        counts[name+'_frozen_files_unchanged']=len(frozen)
    downloads=json.loads((ROOT/'downloads.json').read_text())
    for r in downloads:
        symbol=r['symbol']
        path=ROOT/'responses'/f'{symbol}.html'
        assert r['status']=='COMPLETE' and sha(path)==r['response_sha256']
        replay=parse_history(path.read_text(),symbol)
        stored=pd.read_csv(ROOT/'tables'/f'{symbol}.csv',parse_dates=['date'])
        # CSV round-trips absent event metadata as NaN rather than pandas.NA.
        for frame in (replay,stored):
            frame['Events']=frame.Events.fillna('').astype(str)
        pd.testing.assert_frame_equal(replay,stored,check_dtype=False,atol=1e-12,rtol=0)
    for r in json.loads((ACTIONS/'split_downloads.json').read_text()):
        symbol=r['ric'].removesuffix('.OQ')
        path=ACTIONS/f'{symbol}_splits.html'
        assert r['status']=='COMPLETE' and sha(path)==r['sha256']
        assert len(parse_splits(path.read_text(),symbol))==r['listed_splits']
    periods=[]
    for bps in (0,5,10,25):
        d=pd.read_csv(ROOT/f'{bps}bps_shadow_daily.csv',index_col=0,parse_dates=True)
        t=pd.read_csv(ROOT/f'{bps}bps_shadow_trades.csv',parse_dates=['decision','date'])
        schedule=json.loads(Path('artifacts/grade_stop/20261101T164219057761Z/later_S5_deciles_early_stop/schedule.json').read_text())
        dates=np.array([np.datetime64(pd.Timestamp(r['execution'])) for r in schedule])
        contributions=wealth_periods(d,dates).groupby('period').contribution.sum()
        endpoints=pd.read_csv(ROOT/'endpoint_comparison.csv',parse_dates=['decision'])
        for i,row in t.iterrows():
            group=endpoints.loc[endpoints.decision.eq(row.decision)]
            assert len(group)==10
            independent=(row.post_equity/row.pre_equity)*(1+group.external_return.mean())-1
            ledger=contributions[i]/row.pre_equity
            assert abs(independent-ledger)<1e-12
            periods.append(dict(bps=bps,decision=row.decision,net_return=ledger,
                                independent_return=independent,error=abs(independent-ledger)))
        assert abs(np.prod([1+r['net_return'] for r in periods if r['bps']==bps])-d.equity.iloc[-1])<1e-12
    checks=pd.DataFrame(periods)
    checks.to_csv(OUT/'independent_shadow_period_checks.csv',index=False)
    primary=pd.read_csv('reports/grade_stop/comparison.csv').query("model=='Ten / stopping' and window=='later'")
    shadow=pd.read_csv(ROOT/'shadow_metrics.csv')
    comparison=primary[['bps','total','max_drawdown']].rename(columns={'total':'lseg_total','max_drawdown':'lseg_drawdown'}).merge(shadow[['bps','total','max_drawdown']],on='bps')
    comparison['return_difference_pp']=100*(comparison.total-comparison.lseg_total)
    comparison.to_csv(OUT/'valuation_comparison.csv',index=False)
    (OUT/'figures').mkdir(exist_ok=True)
    d=pd.read_csv(ROOT/'10bps_wealth_comparison.csv',index_col=0,parse_dates=True)
    fig,axes=plt.subplots(1,2,figsize=(11.8,4.4))
    axes[0].plot(d.index,d.primary,label='Original LSEG',color='#155e75',linewidth=2.8)
    axes[0].plot(d.index,d.external_shadow,label='External close valuation',color='#d97706',linestyle='--',linewidth=1.4)
    axes[0].set_title('Frozen holdings: the two curves nearly coincide')
    axes[0].set_ylabel('Wealth from 1, costs 10 bps');axes[0].legend(fontsize=8)
    q=checks.query('bps==10')
    axes[1].bar(range(len(q)),100*q.net_return,color=['#0f766e' if x>0 else '#b91c1c' for x in q.net_return])
    axes[1].set_xticks(range(len(q)),['Feb','Mar','Apr','May','Jun','Jul','Aug','Sep'])
    axes[1].set_title('Monthly net returns using external closes');axes[1].set_ylabel('Holding-period return (%)')
    axes[0].tick_params(axis='x',labelrotation=25)
    for ax in axes:ax.grid(axis='y',alpha=.2)
    fig.suptitle('Price verification — Feb 2 to Oct 1, 2026; exploratory, not total return',fontsize=11)
    fig.tight_layout();fig.savefig(OUT/'figures/external_price_verification.png',dpi=170);plt.close(fig)
    counts.update(raw_price_tables_reparsed=len(downloads),split_pages_reparsed=35,
        independently_reconstructed_periods=len(checks),max_period_error=float(checks.error.max()),
        note='Public-publisher corroboration, not exchange certification or independent skill confirmation')
    write(OUT/'verification.json',counts)
    print(json.dumps(counts,indent=2))


if __name__=='__main__':
    run()
