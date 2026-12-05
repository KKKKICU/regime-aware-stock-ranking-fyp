"""Figures of completed results only; no refits or synthetic incomplete curves."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .continuation_report import pointer

def run():
    a,b=pointer('exit_replay'),pointer('availability_run');out=Path('reports/figures/comparison');out.mkdir(parents=True,exist_ok=True)
    series={}
    for label,path in [('Frozen LambdaMART A',a/'ndx/lambdamart_10bps_daily.csv'),('Availability B',b/'ndx/B_10bps_daily.csv'),('Momentum',a/'ndx/momentum_matched_10bps_daily.csv'),('NDX price benchmark',a/'ndx/benchmark_10bps_daily.csv'),('Fixed Elastic Net',a/'ndx/fixed_10bps_daily.csv')]:series[label]=pd.read_csv(path,index_col=0,parse_dates=True).equity
    frame=pd.DataFrame(series)
    for name,values,title,ylabel in [('wealth',frame,'Nasdaq completed matched-period portfolios','Wealth from 1'),('drawdown',frame/frame.cummax().clip(lower=1)-1,'Nasdaq drawdowns','Drawdown')]:
        fig,ax=plt.subplots(figsize=(10,5));values.plot(ax=ax,lw=1.4);ax.set(title=title,ylabel=ylabel,xlabel='Date');ax.grid(alpha=.2);fig.text(.02,.015,'10 bps. Price-close/event-accounting evidence; adjustments provisional. S&P incomplete, no curve fabricated.',fontsize=8);fig.tight_layout(rect=(0,.05,1,1));fig.savefig(out/f'{name}.png',dpi=180);fig.savefig(out/f'{name}.svg');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    for ax,folder,prefix,title in [(axes[0],a,'lambdamart','Frozen A'),(axes[1],b,'B','Availability B')]:
        x=pd.read_csv(folder/f'ndx/{prefix}_10bps_attribution.csv',index_col=0).wealth_contribution.drop(['COST','CASH'],errors='ignore').sort_values();q=pd.concat([x.head(5),x.tail(5)]);q.plot.barh(ax=ax,color=['#a44' if v<0 else '#287d83' for v in q]);ax.set(title=title,xlabel='Contribution in initial wealth units');ax.grid(axis='x',alpha=.2)
    fig.suptitle('Nasdaq largest positive and negative security contributions');fig.tight_layout();fig.savefig(out/'security_contributions.png',dpi=180);fig.savefig(out/'security_contributions.svg');plt.close(fig)
    print(out)
if __name__=='__main__':run()
