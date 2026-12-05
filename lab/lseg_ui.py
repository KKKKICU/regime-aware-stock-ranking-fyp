"""Historical-universe evidence in the existing product shell."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from .data import _digest
from .product_ui import PRIMARY,table,chart,theme,date_text,pct,settings
from .ui_data import changes_table,selection_reason

OPTIONS={
 'heuristic':('Transparent rules','baselines_matched','heuristic'),
 'momentum':('Momentum','baselines_matched','momentum'),
 'universe':('Equal-weight eligible universe','baselines_matched','universe'),
 'fixed':('Fixed linear model','elastic','fixed'),
 'adaptive':('Refitted linear model','elastic','adaptive'),
 'lambdamart':('Nonlinear ranking','lambdamart','lambdamart'),
 'allocation':('Risk-aware sizing','allocation','allocation_minimum_variance'),
 'exposure':('Volatility-managed','exposure','exposure_target15'),
 'benchmark':('S&P 500 price index','baselines_matched','spy')}

@st.cache_data(show_spinner=False)
def read_evidence(path,sha):
    path=Path(path)
    if _digest(path)!=sha:raise ValueError(f'Evidence hash mismatch: {path.name}')
    return pd.read_csv(path)


def render(root,market):
    pointer=json.loads((root/'data/lseg/latest_price_study.json').read_text());run=root/pointer['path']
    manifest=json.loads((run/'manifest.json').read_text());folder=run/market
    def read(relative):
        path=run/relative
        return read_evidence(str(path),manifest['artifacts_sha256'][str(relative)])
    config=json.loads((folder/'configuration.json').read_text())
    with st.sidebar:
        choice=st.selectbox('Research strategy',list(OPTIONS),format_func=lambda k:OPTIONS[k][0],key='lseg_strategy')
        bps=st.selectbox('Trading cost scenario',[5,10,25],index=1,key='lseg_bps',format_func=lambda v:f'{v} bps per traded dollar')
        schedule=json.loads((folder/'schedule.json').read_text())
        dates=[d['decision'] for d in schedule[:-1] if pd.Timestamp(d['decision']).year>=config['test_start_year']]
        decision=st.selectbox('Saved decision',dates,index=len(dates)-1,format_func=date_text,key='lseg_decision')
        st.segmented_control('View mode',['Simple','Investor','Research'],key='mode',required=True)
        st.button('Data & Methodology',on_click=lambda:st.session_state.update(lseg_page='Data & Methodology'),width='stretch')
        st.button('Settings',on_click=lambda:st.session_state.update(lseg_page='Settings'),width='stretch')
        st.caption('LSEG price-return study · provisional membership · not live')
    st.session_state.setdefault('lseg_page','Overview')
    st.session_state['lseg_navigation']=st.session_state.lseg_page if st.session_state.lseg_page in PRIMARY else None
    def navigate():
        if st.session_state.lseg_navigation:st.session_state['lseg_page']=st.session_state.lseg_navigation
    st.segmented_control('Primary navigation',PRIMARY,key='lseg_navigation',on_change=navigate,label_visibility='collapsed',width='stretch',wrap=True)
    page=st.session_state.lseg_page;label,stage,prefix=OPTIONS[choice];base=Path(market)/stage
    st.caption(f"{'S&P 500' if market=='sp500' else 'Nasdaq-100'} · {label} · decision {date_text(decision)}")
    st.warning('Price-return study: dividends are omitted and corporate-action adjustments are unverified. Membership uses dated snapshots/events with disclosed identity corrections and event gaps. These results are provisional.')
    trade_path=folder/stage/f'{prefix}_{bps}bps_trades.csv';daily_path=folder/stage/f'{prefix}_{bps}bps_daily.csv'
    daily=read(base/daily_path.name) if daily_path.exists() else None
    trades=read(base/trade_path.name) if trade_path.exists() else None
    selected=None;previous=None
    if trades is not None:
        match=trades.index[pd.to_datetime(trades.decision)==pd.Timestamp(decision)]
        if len(match):
            i=match[0];selected=trades.loc[i];previous=trades.iloc[i-1] if i else None
    failure_path=folder/stage/'portfolio_failures.json'
    failures=json.loads(failure_path.read_text()) if failure_path.exists() else []
    failure=next((x['error'] for x in failures if x['strategy']==prefix and x['bps']==bps),None)
    if daily is None and page not in ['Data & Methodology','Settings']:
        st.error('No completed portfolio ledger for this strategy. '+(failure or 'Inspect Research for the recorded stage failure.'))
    def scores_at(date):
        model='adaptive' if choice in ['allocation','exposure'] else choice
        predstage='lambdamart' if model=='lambdamart' else 'elastic'
        predpath=folder/predstage/'predictions.csv'
        if model in ['fixed','adaptive','lambdamart'] and predpath.exists():
            rows=read(Path(market)/predstage/'predictions.csv')
            return rows[(rows.model==model)&(pd.to_datetime(rows.decision)==pd.Timestamp(date))].copy()
        rows=read(Path(market)/'monthly_feature_panel.csv.gz')
        rows=rows[pd.to_datetime(rows.decision)==pd.Timestamp(date)].copy()
        rows['prediction']=rows.mom12_1 if choice=='momentum' else rows.score
        rows=rows.sort_values(['prediction','ticker'],ascending=[False,True])
        rows['rank']=range(1,len(rows)+1)
        return rows
    def holdings():
        if selected is None:
            st.info('No executed allocation is available for this selection. Rankings do not establish an executed portfolio.');return
        weights=json.loads(selected.target_weights)
        current=scores_at(decision).set_index('ticker')
        prior=scores_at(previous.decision).set_index('ticker') if previous is not None else pd.DataFrame()
        rows=[]
        for ric,w in weights.items():
            score=current.loc[ric] if ric in current.index else None
            rank=score['rank'] if score is not None and choice not in ['benchmark','universe'] else None
            change=prior.at[ric,'rank']-rank if rank is not None and ric in prior.index else None
            reason='Zero-return cash' if ric=='CASH' else 'Index price comparator' if choice=='benchmark' else 'Eligible universe member' if choice=='universe' else 'Top-ten saved ranking'
            if score is not None and choice not in ['benchmark','universe']:
                reason=selection_reason(score,choice,tied=current.prediction.nunique()==1)
            rows.append(dict(Holding=ric,Weight=w,Rank=rank,Reason=reason,
                Volatility=score.vol63 if score is not None else None,Rank_change=change))
        table(pd.DataFrame(rows).rename(columns={'Rank_change':'Rank change'}),{'Weight':pct,'Volatility':pct,'Rank':lambda v:str(int(v)),'Rank change':lambda v:f'{int(v):+d}'})
        st.caption(f'Post-cost targets executed {date_text(selected.date)}. Historical research allocation, not current live holdings.')
    def wealth():
        if daily is None:return
        fig=go.Figure(go.Scatter(x=daily.date,y=daily.equity,name=label,line=dict(color=theme()['accent'])))
        benchmark_path=folder/stage/f'spy_{bps}bps_daily.csv'
        if benchmark_path.exists():
            b=read(base/benchmark_path.name);fig.add_trace(go.Scatter(x=b.date,y=b.equity,name='S&P 500 price index',line=dict(color=theme()['muted'])))
        if market=='ndx':
            b=read(Path(market)/f'ndx_{bps}bps_daily.csv');fig.add_trace(go.Scatter(x=b.date,y=b.equity,name='Nasdaq-100 price index'))
        chart(fig,ytitle='Wealth from initial 1')
        st.caption(f'{date_text(daily.date.iloc[0])}–{date_text(daily.date.iloc[-1])}; full saved evaluation, separate from selected decision.')
    if page=='Overview':
        st.title('Historical portfolio, with its evidence.')
        if daily is not None:
            metrics=read(base/'metrics.csv');row=metrics[metrics.iloc[:,0]==f'{prefix}_{bps}bps'].iloc[0]
            cols=st.columns(3)
            for col,title,value in zip(cols,['Net price return','Annual volatility','Maximum drawdown'],[row.total,row.annual_vol,row.max_drawdown]):col.metric(title,pct(value))
        wealth();st.subheader('Saved allocation');holdings()
        st.button('Inspect historical universe',on_click=lambda:st.session_state.update(lseg_page='Portfolio',lseg_portfolio='Historical universe'))
    elif page=='Portfolio':
        st.title('Portfolio and historical opportunity set')
        section=st.segmented_control('Portfolio view',['Current Portfolio','Portfolio Changes','Historical universe'],default='Current Portfolio',key='lseg_portfolio',required=True)
        if section=='Current Portfolio':holdings()
        elif section=='Portfolio Changes':
            if selected is not None:table(changes_table(selected,previous))
        else:
            universe=read(Path(market)/'monthly_eligibility.csv.gz')
            rows=universe[pd.to_datetime(universe.decision)==pd.Timestamp(decision)]
            st.write(f"{int(rows.index_member.sum())} reconstructed members; {int(rows.ranking_eligible.sum())} ranking candidates with complete trailing features.")
            only=st.checkbox('Show members only',value=True)
            visible=rows.loc[rows.index_member if only else rows.index.notna()].drop(columns='decision').copy()
            search=st.text_input('Find a RIC',key='lseg_universe_search')
            if search:visible=visible[visible.ric.str.contains(search.upper(),regex=False)]
            page_number=st.selectbox('Table page',range(1,max(1,(len(visible)+24)//25)+1),key='lseg_universe_page')
            st.caption(f'{len(visible)} matching securities · 25 per page')
            visible['tradeability']='Unverified'
            visible=visible.rename(columns={'ric':'Stock / RIC','index_member':'Index member','price_available':'Close available',
                'feature_history_complete':'Complete feature history','ranking_eligible':'Ranking eligible','execution_price_available':'Execution close observed','tradeability':'Tradeability'})
            table(visible.iloc[(page_number-1)*25:page_number*25])
            st.caption('Execution-price availability is an outcome check, not a decision-date eligibility filter. Membership and price history alone do not certify tradeability.')
    elif page=='Stocks':
        st.title('Why this stock?')
        if choice=='benchmark':
            st.info('The index benchmark is not a ranked stock. Inspect Performance for its price path.');return
        rows=scores_at(decision)
        if rows.empty:st.info('No saved ranking rows for this selection.');return
        rows=rows.sort_values(['rank','ticker']);ticker=st.selectbox('Stock / RIC',rows.ticker.tolist(),key='lseg_stock')
        row=rows[rows.ticker==ticker].iloc[0]
        st.subheader(ticker);st.write(f"Rank {int(row['rank'])} of {len(rows)}. Score {row.prediction:.5f}.")
        st.write(selection_reason(row,choice,tied=rows.prediction.nunique()==1))
        if choice=='heuristic':
            weights={'momentum':.5,'trend':.2,'downside':.15,'volatility':.1,'drawdown':.05}
            pieces=pd.Series({key:row[key]*weight for key,weight in weights.items()}).sort_values()
            chart(go.Figure(go.Bar(x=pieces.values,y=pieces.index,orientation='h')),height=270)
            st.caption('Exact weighted percentile components of the unchanged heuristic score.')
        if rows.prediction.nunique()==1:st.warning('All scores are tied. Selection uses alphabetical RIC order, not learned discrimination.')
        if selected is not None:st.write('Executed weight: '+pct(json.loads(selected.target_weights).get(ticker,0)))
        else:st.caption('A ranking is available, but this strategy has no complete executed ledger.')
        cols=[x for x in rows if x.startswith('contribution_')]
        if cols:
            values=pd.Series({x.removeprefix('contribution_'):row[x] for x in cols}).sort_values()
            chart(go.Figure(go.Bar(x=values.values,y=values.index,orientation='h')),height=330,ytitle=None)
            st.caption('Saved fitted-score contributions. These explain the prediction, not causality or a guaranteed return.')
        from .research import COMPACT
        table(pd.DataFrame({'Signal':COMPACT,'Value':[row[x] for x in COMPACT]}))
        st.write('Following holding-period excess price return versus S&P 500 price index: '+(pct(row.target) if pd.notna(row.target) else 'Unavailable — missing outcome observations.'))
        if st.session_state['mode']=='Research':table(rows)
    elif page=='Performance':
        st.title('Performance after assumed trading costs');wealth()
        if daily is not None:
            for suffix,title in [('annual','Annual returns'),('drawdowns','Drawdown periods')]:
                path=folder/stage/f'{prefix}_{bps}bps_{suffix}.csv'
                if path.exists():st.subheader(title);table(read(base/path.name))
            path=folder/stage/f'{prefix}_{bps}bps_rolling.csv'
            if path.exists():
                rolling=read(base/path.name);chart(go.Figure(go.Scatter(x=rolling.iloc[:,0],y=rolling.return_252,name='252-session price return')),ytitle='Trailing return')
    elif page=='Risk':
        st.title('Risk and concentration')
        if daily is not None:
            m=read(base/'metrics.csv');row=m[m.iloc[:,0]==f'{prefix}_{bps}bps'].iloc[0]
            names={'annual_vol':'Annual volatility','max_drawdown':'Largest peak-to-trough loss','beta':'Sensitivity to S&P price index','mean_target_hhi':'Average concentration (HHI)','sum_gross_turnover':'Total gross traded turnover'}
            table(pd.DataFrame([{'Measure':label,'Value':row[k]} for k,label in names.items()]))
            st.write(f"The saved strategy lost as much as {abs(row.max_drawdown):.1%} from a previous peak. Missing corporate-action cash flows limit interpretation.")
            if selected is not None and choice!='benchmark' and st.session_state['mode']!='Simple':
                from .allocation import trailing_covariance
                import numpy as np
                prices=read(Path('price_close_panel.csv.gz'));prices=prices.set_index(pd.to_datetime(prices.iloc[:,0])).iloc[:,1:]
                targets=json.loads(selected.target_weights);names=[x for x in targets if x!='CASH']
                cov,evidence=trailing_covariance(prices,names,decision);w=np.array([targets[x] for x in names]);variance=w@cov@w
                st.subheader('Risk contribution at the saved decision')
                if variance>0:table(pd.DataFrame({'Stock / RIC':names,'Share of estimated variance':w*(cov@w)/variance}),{'Share of estimated variance':pct})
                st.caption('Trailing 252-return shrinkage covariance, using only prices available at the decision. Cash has zero modelled risk; this is an estimate, not realized future risk.')
            path=folder/stage/f'{prefix}_{bps}bps_worst_sessions.csv'
            if path.exists():st.subheader('Worst observed sessions');table(read(base/path.name))
    elif page=='Strategies':
        st.title('Strategy comparison')
        comparison=read(Path('comparison.csv'));rows=comparison[comparison.dataset==market]
        st.caption('10 bps scenarios. Compare evaluation dates as well as return, risk and execution status. Failed portfolios are shown separately below.')
        table(rows[['stage','strategy','start','end','terminal_wealth','cagr','annual_vol','max_drawdown']],{x:pct for x in ['cagr','annual_vol','max_drawdown']})
        st.subheader('Old fixed sample on the matched calendar period')
        st.warning('Old results use adjusted total-return inputs and more training history. New results use price closes and a provisional historical universe. This is not a universe-only causal comparison.')
        table(comparison[comparison.dataset==f'old_fixed_sample_matched_{market}'][['strategy','start','end','terminal_wealth','cagr','annual_vol','max_drawdown']])
        for path in folder.glob('*/portfolio_failures.json'):
            st.subheader(path.parent.name+' — incomplete portfolios');table(pd.DataFrame(json.loads(path.read_text())))
    elif page=='Research':
        st.title('Research evidence and attribution')
        operational_pointer=root/'data/processed/latest_operational_research.json'
        if operational_pointer.exists():
            operational_run=root/json.loads(operational_pointer.read_text())['path']
            operational_manifest=operational_run/'manifest.json'
            if operational_manifest.exists():
                hashes=json.loads(operational_manifest.read_text())['artifacts_sha256']
                def operational_csv(name):
                    path=operational_run/name
                    return read_evidence(str(path),hashes[name])
                summary_path=operational_run/'execution_summary.json'
                if _digest(summary_path)!=hashes['execution_summary.json']:
                    raise ValueError('Operational summary evidence hash mismatch')
                summary=json.loads(summary_path.read_text())
                observed=next(x for x in summary['data'] if x['market']==market)
                with st.expander('Daily observation and review alerts',expanded=True):
                    st.write(f"Last supported membership and monitoring close: {observed['monitor_asof']}. Latest supplied price close: {observed['latest_price']}. Historical file import; no live feed or automatic trading.")
                    coverage=operational_csv('daily_coverage.csv');coverage=coverage[coverage.market==market]
                    if len(coverage):
                        last=coverage.iloc[-1]
                        st.write(f"{int(last.valid_adjacent_closes)} of {int(last.members)} members have adjacent valid closes at the latest supported close.")
                    alerts=operational_csv('price_alerts.csv');alerts=alerts[alerts.market==market].sort_values('decision_close',ascending=False)
                    st.caption('Alert candidates: close drop at least 5% and at least 3 percentage points below the S&P 500 price index. The alert does not establish a cause or trigger an order.')
                    table(alerts[['decision_close','ric','price_return','benchmark_excess','evidence_status','review_status']].head(25),{'price_return':pct,'benchmark_excess':pct})
                    investigation=operational_run/'investigated_alerts.csv'
                    if investigation.exists() and 'investigated_alerts.csv' in hashes:
                        cases=operational_csv('investigated_alerts.csv');cases=cases[cases.market==market]
                        if len(cases):st.subheader('Reviewed source evidence');table(cases)
                with st.expander('Decision and rebalance schedule comparison'):
                    if market=='ndx':
                        st.caption('Nasdaq historical study only. Saved monthly rankings; monthly or quarterly execution at the next supplied close. Same frozen model, portfolio size, cost scenarios and endpoint. Exploratory schedule analysis.')
                        results=operational_csv('schedule_results.csv')
                        table(results[['strategy','rebalance_frequency','cost_bps','cagr','max_drawdown','sum_gross_turnover','total_cost']],{'cagr':pct,'max_drawdown':pct})
                    else:
                        st.info('No S&P 500 schedule comparison was executed. Original S&P LambdaMART remains blocked by unresolved exits.')
                with st.expander('Stock trajectory and return relationships'):
                    trajectory=operational_csv('trajectories.csv');trajectory=trajectory[trajectory.market==market]
                    st.caption('Price patterns are descriptive. Slowing price momentum is not a forecast of business growth or a price ceiling.')
                    table(trajectory[['ric','return63','return126','change_in_63_return','price_momentum_slowing_flag','near_flat_126_price_flag']].head(25),{'return63':pct,'return126':pct,'change_in_63_return':pct})
                    st.write(f"Exploratory return groups: {observed['groups']} across {observed['assets']} stocks with complete history. Prior/recent adjusted Rand index: {observed['prior_recent_adjusted_rand']:.2f}.")
        table(read(Path('stage_status.csv')).query('market == @market'))
        st.write(f"At least 60 purged training months and 12 validation months; first test year {config['test_start_year']}. Hyperparameter grids, portfolio size and costs are unchanged.")
        attr=folder/stage/f'{prefix}_10bps_attribution.csv'
        if attr.exists():
            st.subheader('Where did the profit come from?');table(read(base/attr.name).head(25))
            st.json(json.loads((folder/stage/f'{prefix}_10bps_concentration.json').read_text()))
        for name in ['ranking_diagnostics.csv','fits.json','independent_model_check.json']:
            path=folder/stage/name
            if path.exists():
                with st.expander(name.replace('_',' ')):
                    if name.endswith('.csv'):table(read(base/name))
                    else:st.json(json.loads(path.read_text()))
        st.caption('Attribution is additive profit on the realized path, not a counterfactual strategy with winners removed.')
    elif page=='Data & Methodology':
        st.title('Data coverage and limitations')
        st.write(manifest['return_convention'])
        st.write('RICs retain dead-security suffixes. Exact-RIC overlapping exports are checked; conflicts are quarantined. Prices are never forward-filled. Missing labels are excluded only after maturity from training, while predictions retain all decision-date candidates.')
        st.write('Historical names identify several predecessor RICs. Dated checkpoints update membership only on their own dates. Missing changes between snapshots remain unresolved, so this is not a certified survivorship-bias-free universe.')
        st.json(config)
        with st.expander('Membership corrections and dated evidence updates'):st.json(json.loads((folder/'membership_reconciliation.json').read_text()))
        with st.expander('Input hashes and run configuration'):st.json(manifest)
        st.download_button('Download monthly eligibility audit',(folder/'monthly_eligibility.csv.gz').read_bytes(),file_name=f'{market}_monthly_eligibility.csv.gz')
        st.download_button('Download monthly feature panel',(folder/'monthly_feature_panel.csv.gz').read_bytes(),file_name=f'{market}_monthly_features.csv.gz')
    elif page=='Settings':settings({'mode':st.session_state['mode'],'bps':bps})
    st.caption('Historical price-return research · provisional identity/membership reconciliation · no live portfolio')
