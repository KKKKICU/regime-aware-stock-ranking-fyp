"""Descriptive, reproducible research evidence; no production transformations."""
import hashlib,json,sqlite3,subprocess,sys,platform
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .exit_replay import RUN
from .research import COMPACT,grade_targets,split_history

ROOT=Path(__file__).resolve().parents[1]

def table(frame):
    f=frame.copy().fillna('unavailable')
    return '| '+' | '.join(map(str,f.columns))+' |\n|'+'|'.join(['---']*len(f.columns))+'|\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/') for v in row)+' |' for row in f.itertuples(index=False,name=None))

def prepare():
    import os,importlib.metadata
    os.chdir(ROOT)
    a=Path(json.loads(Path('data/processed/latest_exit_replay.json').read_text())['path']);b=Path(json.loads(Path('data/processed/latest_availability_run.json').read_text())['path'])
    out=Path('artifacts/eda_runs')/pd.Timestamp.now(tz='UTC').strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    figs=Path('reports/figures/eda');figs.mkdir(parents=True,exist_ok=True)
    snapshot=Path('data/lseg/snapshots/66d5c0c2d8af723b0ad2');raw=json.loads((snapshot/'manifest.json').read_text())
    provenance=dict(timestamp=str(pd.Timestamp.now(tz='UTC')),git=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),working_tree=subprocess.check_output(['git','status','--short'],text=True),python=platform.python_version(),packages={k:importlib.metadata.version(k) for k in ['pandas','numpy','xgboost','scikit-learn','matplotlib','nbformat','nbclient']},raw_sha256=raw['raw_sha256'],dataset=raw['dataset_id'],frozen_run=str(RUN),exit_run=str(a),availability_run=str(b))
    (out/'provenance.json').write_text(json.dumps(provenance,indent=2))
    prices=pd.read_csv(RUN/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    panels={m:pd.read_csv(b/m/'availability_panel.csv.gz',parse_dates=['decision','execution','label_end','first_price_date','index_membership_start','index_membership_end']) for m in ['sp500','ndx']}
    c=dict(a=a,b=b,out=out,figs=figs,snapshot=snapshot,raw=raw,provenance=provenance,prices=prices,panels=panels,tables={})
    plt.rcParams.update({'figure.figsize':(10,4.8),'figure.dpi':120,'savefig.dpi':180,'axes.spines.top':False,'axes.spines.right':False,'font.size':10,'axes.grid':True,'grid.alpha':.18})
    return c

def save(c,name,df):
    df.to_csv(c['out']/f'{name}.csv',index=False);c['tables'][name]=df;return df

def figure(c,name,title,caption):
    fig=plt.gcf();fig.suptitle(title,fontsize=13);fig.tight_layout(rect=(0,.08,1,.94));fig.text(.02,.015,caption,fontsize=8,wrap=True)
    fig.savefig(c['figs']/f'{name}.png');fig.savefig(c['figs']/f'{name}.svg');plt.close(fig)

def sources(c):
    rows=[]
    for file,sheets in c['raw']['sheets'].items():
        for sheet,info in sheets.items():rows.append(dict(file=file,sheet=sheet,rows=info['rows'],columns=info['columns'],hash=c['raw']['raw_sha256'][file],fields_and_requested_dates=json.dumps(info.get('formulas',{})),state='raw immutable workbook / normalized staging',limitation='PriceClose adjustment unverified; reference effective dates incomplete'))
    save(c,'source_inventory',pd.DataFrame(rows))
    con=sqlite3.connect(c['snapshot']/'staging.sqlite');raw=[]
    save(c,'schema',pd.concat([pd.read_sql_query(f'pragma table_info({t})',con).assign(table=t) for t in ['prices','reference','benchmark']],ignore_index=True))
    for m in c['panels']:
        q=pd.read_sql_query("select count(*) rows,count(distinct ric) rics,min(date) first_date,max(date) last_date,sum(date is null) null_dates,sum(close is null) missing_close,sum(close<=0) nonpositive_close,sum(volume=0) zero_volume,sum(capitalization is null) missing_capitalization from prices where market=?",con,params=[m]).iloc[0].to_dict()
        q['market']=m;aud=json.loads(Path(f'reports/pit/audit_rerun/{m}/audit.json').read_text());q.update({k:v for k,v in aud.items() if isinstance(v,(int,float))});raw.append(q)
    con.close();return save(c,'raw_quality',pd.DataFrame(raw))

def membership(c):
    fig,axes=plt.subplots(1,2);dur=[];events=[];checks=[]
    for ax,(m,panel) in zip(axes,c['panels'].items()):
        cov=pd.read_csv(c['b']/m/'coverage.csv',parse_dates=['decision']);ax.plot(cov.decision,cov.members);ax.set(title=m,ylabel='Observed members',xlabel='Decision date')
        ints=pd.read_csv(RUN/m/'observed_membership_intervals.csv',parse_dates=['join','leave']);d=(ints.leave.fillna(c['prices'].index[-1])-ints['join']).dt.days;dur.extend([dict(market=m,days=x) for x in d])
        for kind in ['join','leave']:
            counts=ints[kind].dropna().dt.year.value_counts().sort_index()
            events.extend(dict(market=m,kind=kind,year=int(y),count=int(n)) for y,n in counts.items())
        for x in json.loads(Path(f'reports/pit/audit_rerun/{m}/checkpoints.json').read_text()):checks.append(dict(market=m,**x))
    figure(c,'historical_members','Historical index membership','Decision-date reconstructed membership; checkpoint corrections are not backdated.')
    e=save(c,'joins_leaves',pd.DataFrame(events));fig,axes=plt.subplots(1,2)
    for ax,m in zip(axes,c['panels']):e[e.market==m].pivot(index='year',columns='kind',values='count').plot.bar(ax=ax);ax.set(title=m,ylabel='Observed interval boundaries')
    figure(c,'joins_leaves','Membership joins and leaves','Anchor constituents count as interval starts; these are not all new admissions.')
    d=save(c,'durations',pd.DataFrame(dur));fig,axes=plt.subplots(1,2)
    for ax,m in zip(axes,c['panels']):ax.hist(d[d.market==m].days/365.25,bins=20);ax.set(title=m,xlabel='Observed spell (years)',ylabel='Spells')
    figure(c,'membership_duration','Observed membership durations','Open spells are right-censored at the dataset end, not completed lifetimes.')
    return save(c,'checkpoints',pd.DataFrame(checks))

def coverage(c):
    rows=[];p=c['prices'];fig,axes=plt.subplots(1,2)
    for ax,m in zip(axes,c['panels']):
        ints=pd.read_csv(RUN/m/'observed_membership_intervals.csv',parse_dates=['join','leave'])
        for ric,g in ints.groupby('ric'):
            x=p[ric] if ric in p else pd.Series(np.nan,index=p.index);valid=x.notna()&x.gt(0);inside=pd.Series(False,index=p.index)
            for r in g.itertuples():inside|=(p.index>=r.join)&(p.index<(r.leave if pd.notna(r.leave) else p.index[-1]+pd.Timedelta(days=1)))
            mask=(~valid)&inside;longest=int(mask.groupby((mask!=mask.shift()).cumsum()).sum().max()) if len(mask) else 0
            rows.append(dict(market=m,ric=ric,first_price=x[valid].index.min(),last_price=x[valid].index.max(),observations=int(valid.sum()),membership_sessions=int(inside.sum()),observed_member_sessions=int((valid&inside).sum()),missing_member_sessions=int(mask.sum()),longest_missing_member_run=longest,post_last_leave_observations=int((valid&(p.index>=g.leave.max())).sum()) if g.leave.notna().all() else None))
        vals=[r['observations'] for r in rows if r['market']==m];ax.hist(vals,bins=25);ax.set(title=m,xlabel='Valid price observations',ylabel='RICs')
    figure(c,'price_coverage','Price history coverage by security','No interpolation or terminal-price forward fill; zero observations remain visible.')
    frame=save(c,'price_coverage',pd.DataFrame(rows))
    fig,axes=plt.subplots(1,2)
    for ax,(m,panel) in zip(axes,c['panels'].items()):
        cov=pd.read_csv(c['b']/m/'coverage.csv',parse_dates=['decision']);cov.set_index('decision')[['members','current_price','rankable_A','rankable_B']].plot(ax=ax);ax.set(title=m,ylabel='Stock count')
    figure(c,'coverage_over_time','Membership, prices and rankability','Any missing price, short history and model eligibility remain separate states.')
    return frame

def features(c):
    rows=[];fig,axes=plt.subplots(1,2)
    for ax,(m,p) in zip(axes,c['panels'].items()):
        missing=p[COMPACT].isna().mean();ax.barh(COMPACT,missing*100);ax.set(title=m,xlabel='Missing member-months (%)')
        summary=p[COMPACT].describe(percentiles=[.01,.5,.99]).T.reset_index(names='feature');summary['market']=m;summary['missing']=p[COMPACT].isna().sum().values;rows.append(summary)
    figure(c,'feature_missingness','Feature availability across all member-months','Full feature-specific windows required; complete-case A itself has no predictor NaNs.')
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    for ax,(m,p) in zip(axes,c['panels'].items()):
        corr=p[COMPACT].corr(method='spearman');im=ax.imshow(corr,vmin=-1,vmax=1,cmap='RdBu_r');ax.set_xticks(range(8),COMPACT,rotation=65,ha='right');ax.set_yticks(range(8),COMPACT);ax.set_title(m);fig.colorbar(im,ax=ax,shrink=.7)
    figure(c,'feature_correlation','Pairwise Spearman feature correlation','Pairwise observed rows; overlapping horizons imply dependence, not future leakage.')
    fig,axes=plt.subplots(2,4,figsize=(13,7))
    for ax,f in zip(axes.flat,COMPACT):
        for m,p in c['panels'].items():ax.hist(p[f].dropna(),bins=50,histtype='step',label=m,density=True)
        ax.set(title=f,ylabel='Density')
    axes.flat[0].legend();figure(c,'feature_distributions','Original feature distributions','Unclipped values; no data-dependent feature selection or winsorisation applied.')
    return save(c,'feature_summary',pd.concat(rows,ignore_index=True))

def targets(c):
    fig,axes=plt.subplots(1,2);counts=[];disp=[];examples=[]
    for ax,(m,p) in zip(axes,c['panels'].items()):
        x=p[p.rankable_A&p.target.notna()].copy();x['grade']=x.groupby('decision').target.transform(grade_targets)
        gs=x.groupby(['decision','grade']).size().unstack(fill_value=0);gs.sum().plot.bar(ax=ax);ax.set(title=m,xlabel='Relevance grade',ylabel='Stock-month labels')
        counts.append(gs.reset_index().assign(market=m));disp.append(x.groupby('decision').target.agg(['std','count','nunique']).reset_index().assign(market=m))
        e=x[x.decision==x.decision.min()].head(12)[['decision','execution','label_end','ticker','target','grade']].copy();e['market']=m
        e['benchmark_return']=[c['prices'].at[b,'.SPX']/c['prices'].at[a,'.SPX']-1 for a,b in zip(e.execution,e.label_end)];e['stock_return']=e.target+e.benchmark_return;examples.append(e)
    figure(c,'relevance_grades','Five ordered within-month relevance grades','Average-rank ties; labels describe realized outcomes and are not model inputs.')
    save(c,'grade_counts',pd.concat(counts,ignore_index=True));save(c,'label_dispersion',pd.concat(disp,ignore_index=True));ex=save(c,'target_example',pd.concat(examples,ignore_index=True))
    fig,axes=plt.subplots(1,2)
    daily=c['prices'].pct_change(fill_method=None).stack().dropna();axes[0].hist(daily,bins=120);axes[0].set(xlabel='Daily price-close return',ylabel='Observations',yscale='log')
    for m,p in c['panels'].items():axes[1].hist(p.target.dropna(),bins=100,histtype='step',label=m)
    axes[1].set(xlabel='Monthly benchmark-relative target',ylabel='Observations',yscale='log');axes[1].legend()
    figure(c,'return_distributions','Return distributions including extreme tails','Log count axis; dividends excluded, adjustments unverified. No forward fill or tail trimming.')
    save(c,'extreme_daily_returns',daily.sort_values().iloc[np.r_[0:30,len(daily)-30:len(daily)]].reset_index().set_axis(['date','ric','return'],axis=1))
    return ex

def readiness(c):
    rows=[];fig,axes=plt.subplots(1,2)
    for ax,m in zip(axes,c['panels']):
        cv=pd.read_csv(c['b']/m/'coverage.csv');vals=cv[['members','current_price','complete_eight','rankable_A','rankable_B']].sum();vals.plot.barh(ax=ax);ax.set(title=m,xlabel='Stock-months (all panel dates)')
        rows.append(dict(market=m,**vals.to_dict()))
    figure(c,'eligibility_funnel','Historical membership to model eligibility','B is an alternative branch, not an extra A filter. Execution is checked after selection.')
    fig,axes=plt.subplots(1,2)
    for ax,m in zip(axes,c['panels']):
        cv=pd.read_csv(c['b']/m/'coverage.csv',parse_dates=['decision']);ax.plot(cv.decision,cv.rankable_B-cv.rankable_A,label='Additional B rankable');ax.plot(cv.decision,cv.short_observed_history,label='Short observed history');ax.legend(fontsize=8);ax.set(title=m,ylabel='Stock-month count')
    figure(c,'newcomer_coverage','Availability-aware coverage','Provider-first-price date is not a verified IPO date. Pre-entry history was already used in A.')
    exits=pd.read_csv('data/processed/security_exit_master.csv');fig,axes=plt.subplots(1,2,figsize=(13,6))
    for ax,m in zip(axes,c['panels']):exits[exits['index']==m].groupby(['exit_type','resolved']).size().unstack(fill_value=0).plot.barh(ax=ax,stacked=True);ax.set(title=m,xlabel='Affected security-periods');ax.legend(title='Period resolved',fontsize=8)
    figure(c,'exit_resolution','Event resolution by mechanism','Counts are unique affected periods, not securities; unresolved quotes never become assumed proceeds.')
    save(c,'coverage_totals',pd.DataFrame(rows))
    issues=[('Membership','Provisional','Provisional','31 original transition/checkpoint issues; no backdating'),('Prices','Provisional','Provisional','Missing RICs/gaps; TR.PriceClose adjustment not certified'),('Benchmarks','Price-only ready','Price-only ready','SPX labels; native SPX/NDX comparisons; no total-return claim'),('Identity','Incomplete','Undated','No effective-dated permanent IDs; no name-based merges'),('Corporate actions','Partial','Partial','Reviewed terms; unit/adjustment basis provisional'),('Features A','Computed','Computed','Strict complete cases; pre-entry history permitted'),('Labels','Partial','Partial','Missing matured outcomes excluded; outcome availability bias remains'),('Exit accounting','Blocked','Lambda complete','SBNY/FRC; Nasdaq universe/heuristic AZN successor absent'),('Monthly ranking groups','Verified','Verified','Five within-month grades; chronological maturity checks'),('Availability B','Computed; ledger blocked','Computed; ledger complete','Native NaN + indicators; unknown short-history causes')]
    return save(c,'model_readiness',pd.DataFrame(issues,columns=['component','sp500','ndx','remaining_issue']))

def fold(c):
    rows=[];fig,ax=plt.subplots()
    for i,(m,p) in enumerate(c['panels'].items()):
        cutoff=pd.Timestamp('2023-01-31' if m=='sp500' else '2024-01-31');t=p[p.rankable_A&p.target.notna()];tr,va,_=split_history(t,cutoff)
        for j,(name,g) in enumerate([('train',tr),('validation',va)]):
            assert g.label_end.max()<cutoff
            rows.append(dict(market=m,part=name,start=g.decision.min(),end=g.decision.max(),max_label_end=g.label_end.max(),cutoff=cutoff,groups=g.decision.nunique(),rows=len(g)))
            ax.plot([g.decision.min(),g.decision.max()],[i+j*.2]*2,lw=8,label=m+' '+name)
        ax.scatter(cutoff,i+.1,marker='|',s=250,color='black')
    ax.legend(fontsize=8);ax.set(yticks=[],xlabel='Decision date');figure(c,'validation_timeline','First chronological training/validation folds','Black tick = test cutoff; all fitting labels mature strictly earlier. No random row split.')
    return save(c,'folds',pd.DataFrame(rows))

def finish(c):
    quality=c['tables']['raw_quality'];cv=c['tables']['coverage_totals'];ready=c['tables']['model_readiness']
    headings=['Data sources','Historical-universe reconstruction','Data quality','Price coverage','Identity and corporate actions','Return convention','Feature construction','Target construction','Newcomer/history coverage','Leakage controls','Model readiness','Unresolved limitations']
    texts=['Seven immutable LSEG workbooks; source_inventory.csv preserves formulas, dates, fields, sheet sizes and hashes. Legacy Yahoo adjusted-price artifacts remain separate.', '[join, leave) eligibility; checkpoint discrepancies are corrected only when observed. Anchor starts and right-censored durations are explicitly labelled.',table(quality), 'price_coverage.csv records first/last, member-session coverage, longest missing run and post-leave observations. Missing dates are never interpolated.', 'Canonical register: 65 of 120 affected periods can be valued under reviewed terms; 55 remain unresolved. Undated sectors cannot support PIT sector attribution.', 'Observed evidence is TR.PriceClose plus explicit documented event consideration. No dividends invented; split/adjustment and share-unit conventions remain provisional.', 'Reusable availability.partial_features and engine.feature_frame remain authoritative. All A rows and eight features reproduce exactly within tolerance. Correlation is descriptive, not a feature-selection rule.', 'Execution-close to next execution-close stock minus SPX price return. Monthly average-rank quintiles 0–4; missing outcomes excluded only from fitting/diagnostics, not prediction eligibility.',table(cv)+'\nNo exclusions recovered by a pre-entry-history fix (already correct). B adds 327 S&P and 64 Nasdaq rankable member-months; provider-short histories do not establish IPO status.', 'Chronological 60+12-month split, strict label maturity, quarterly refits. Fold chart and tests document boundaries. Native missing defaults are persisted in tree JSON.',table(ready),'Interpretation: PIT membership reduces fixed-survivor selection bias but does not solve terminal return, missing-label, identity, or adjustment bias. Short Nasdaq test period and unfinished RQ2/RQ3 prohibit broad reliability claims.']
    body='# Data preprocessing and EDA — executed evidence\n\nGenerated from saved immutable inputs; no model refits or cleaning decisions in this notebook. Figures use full distributions unless explicitly noted.\n\n'
    for h,t in zip(headings,texts):body+='## '+h+'\n\n'+t+'\n\n'
    body+='## Approved-report relationship\n\nFixed-survivor proposed design → broader LSEG PIT implementation → development-stage bias-control improvement after data became available. Proposed action gate → explicit reviewed event engine with unresolved cases retained. Complete-case A → separately registered B robustness; no retrospective rewrite of the report. See methodology/lambdamart_report_vs_code_audit.md for material non-equivalences.\n'
    Path('reports/data_preprocessing_and_eda_summary.md').write_text(body)
    files=list(c['out'].glob('*.csv'))+list(c['figs'].glob('*'))+[Path('lab/eda.py'),Path('reports/data_preprocessing_and_eda_summary.md')]
    (c['out']/'manifest.json').write_text(json.dumps(dict(**c['provenance'],artifacts_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}),indent=2))
    Path('data/processed/latest_eda_run.json').write_text(json.dumps({'path':str(c['out'])},indent=2));return str(c['out'])

def audit_examples(c):
    """Decision-time construction examples and separate ex-post execution checks."""
    from .availability import partial_features
    rows=[];examples=[];benchmark=[];p=c['prices']
    for m,panel in c['panels'].items():
        date=panel.decision.iloc[len(panel)//2];g=panel[panel.decision==date];f=partial_features(p,date,g.ticker.tolist()).reindex(g.ticker)
        np.testing.assert_allclose(f[COMPACT],g[COMPACT],rtol=1e-11,atol=1e-11,equal_nan=True)
        examples.append(dict(market=m,decision=date,rows=len(g),feature_values_recomputed=len(g)*8,passed=True))
        for exp,path in [('A',RUN/m/'lambdamart/predictions.csv'),('B',c['b']/m/'predictions.csv.gz')]:
            pred=pd.read_csv(path,parse_dates=['decision','execution','label_end']);pred=pred[pred.model.eq('lambdamart')] if exp=='A' else pred
            for d,x in pred.groupby('decision'):
                members=panel[panel.decision==d];chosen=x[x.selected];entry=0;valued=0
                for r in chosen.itertuples():
                    entry+=int(pd.notna(p.at[r.execution,r.ticker]) and p.at[r.execution,r.ticker]>0)
                    vals=p.loc[r.execution:r.label_end,r.ticker];valued+=int(vals.notna().all() and vals.gt(0).all())
                rows.append(dict(market=m,experiment=exp,decision=d,members=len(members),current_price=int(members.price_available.sum()),complete_A=int(members.rankable_A.sum()),rankable=len(x),selected=len(chosen),observed_entry=entry,raw_entire_period_quotes=valued,note='Ex-post diagnostic only; no outcome screens predictions. Event layer can resolve raw quote loss.'))
        benchmark.append(dict(market=m,first=p.index.min(),last=p.index.max(),SPX_missing=int(p['.SPX'].isna().sum()),NDX_missing=int(p['.NDX'].isna().sum()),note='Normalized joint price panel; original audit may count sessions outside supplied benchmark window'))
    save(c,'construction_examples',pd.DataFrame(examples));save(c,'benchmark_alignment',pd.DataFrame(benchmark));funnel=save(c,'execution_funnel',pd.DataFrame(rows))
    q=funnel.groupby(['market','experiment'])[['selected','observed_entry','raw_entire_period_quotes']].sum();fig,ax=plt.subplots();q.plot.bar(ax=ax);ax.set(ylabel='Scheduled stock-periods',xlabel='Market / experiment');figure(c,'execution_funnel','Selection versus observed execution and holding-period quotes','Intended schedule counts after first ledger failure are not executed trades; event corrections are separate.')
    master=pd.read_csv('data/processed/security_exit_master.csv');display=master[master.RIC.isin(['SPLK.OQ^C24','SBNY.OQ^C23','FRC.N^E23','AZN.OQ^B26','BIIB.OQ'])]
    save(c,'event_examples',display)
    fig,axes=plt.subplots(1,2)
    for ax,ric,start,end in zip(axes,['SPLK.OQ^C24','SBNY.OQ^C23'],['2024-03-01','2023-03-01'],['2024-04-01','2023-04-03']):
        ax.plot(p.loc[start:end,ric],marker='.',label='Observed PriceClose');ax.set(title=ric,ylabel='PriceClose',xlabel='Date');ax.tick_params(axis='x',rotation=25)
    axes[0].axhline(157,color='orange',ls='--',label='Documented $157 consideration');axes[0].legend(fontsize=8)
    figure(c,'event_price_examples','Observed prices and economic exits','Splunk cash event is separately booked; Signature missing quotes are not forward-filled or valued at zero.')
    return funnel
