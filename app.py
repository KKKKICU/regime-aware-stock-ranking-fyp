"""Read-only, question-led research product. Run with python -m streamlit run app.py."""
from pathlib import Path
from html import escape
import streamlit as st
import pandas as pd
from lab.data import load
from lab.ui_data import (STRATEGIES,runs_for_snapshot,strategy_files,series_frames,holdings_table,changes_table)
from lab.product_ui import PRIMARY,VIEWS,style,go_page,date_text

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='Stock Relationship Lab',page_icon=':material/query_stats:',layout='wide',initial_sidebar_state='auto')
for key,value in [('mode','Investor'),('appearance','Dark'),('page','Overview'),('portfolio_section','Current Portfolio')]:
    st.session_state.setdefault(key,value)
style()
from lab.research_labels import RETURN_QUALIFICATION
st.caption(RETURN_QUALIFICATION)

with st.sidebar:
    st.html('<div class="brand">Stock Relationship Lab</div><div class="brand-sub">Portfolio research, explained.</div>')
    st.caption('Saved research workspace')
    datasets=['Fixed sample (exploratory)']
    if (ROOT/'data/lseg/latest_price_study.json').exists():datasets=['S&P 500 historical','Nasdaq-100 historical']+datasets
    dataset=st.selectbox('Dataset',datasets,key='dataset')

from lab.evidence_ui import open_library, render as render_evidence
st.sidebar.button('Research evidence library',on_click=open_library,key='open_evidence',width='stretch')
if st.session_state.get('evidence_workspace',False):
    render_evidence(ROOT)
    st.stop()

if dataset!='Fixed sample (exploratory)':
    from lab.lseg_ui import render
    try:render(ROOT,'sp500' if dataset=='S&P 500 historical' else 'ndx')
    except (OSError,ValueError,KeyError) as exc:st.error(f'Historical evidence could not be verified: {exc}')
    st.stop()

try:
    prices,manifest=load()
except (OSError,ValueError,KeyError) as exc:
    st.error(f'Snapshot integrity failure: {exc}');st.stop()
if prices is None:
    st.title('Your research workspace')
    st.error('No usable real-data snapshot. Import verified data before inspecting portfolio evidence. No market analysis is shown.')
    st.code('.venv/bin/python cli.py import-csv /path/to/verified/csvs',language='bash');st.stop()
runs=runs_for_snapshot(ROOT,manifest)
available=[k for k in STRATEGIES if strategy_files(runs,k,10) is not None]
if not available:
    st.title('Research evidence is not available for this snapshot')
    st.info('The price snapshot is available, but no completed, matching portfolio run exists. Results from another dataset are not substituted.')
    st.caption(f"Snapshot {manifest['snapshot_id']} · {date_text(prices.index[-1])}")
    st.code('.venv/bin/python research.py audit\n.venv/bin/python research.py baselines\n.venv/bin/python research.py elastic',language='bash')
    st.stop()
with st.sidebar:
    st.selectbox('Research strategy',available,format_func=lambda k:STRATEGIES[k][0],key='strategy',help='Select an executed research scenario. No strategy is deployed.')
    strategy=st.session_state.strategy
    bps=st.selectbox('Trading cost scenario',[5,10,25],index=1,format_func=lambda v:f'{v} bps per traded dollar',key='bps')
try:daily,trades=series_frames(runs,strategy,bps)
except (OSError,ValueError) as exc:st.error(f'Saved evidence unavailable: {exc}');st.stop()
with st.sidebar:
    dates=trades.decision.tolist()
    # Dates are common across strategies, so switching strategy retains decision context.
    if st.session_state.get('decision') not in dates:st.session_state['decision']=dates[-1]
    decision=st.selectbox('Saved decision',dates,format_func=date_text,key='decision',help='After-close signal date. Portfolio and stock pages show this saved decision; performance shows the full evaluation.')
    st.divider()
    st.segmented_control('View mode',['Simple','Investor','Research'],key='mode',required=True,width='stretch')
    st.caption('Same evidence. Different depth.')
    st.divider()
    st.button('Data & Methodology',on_click=go_page,args=('Data & Methodology',),width='stretch')
    st.button('Settings',on_click=go_page,args=('Settings',),width='stretch')
    st.caption(f"Prices through {date_text(prices.index[-1])}\n\nFixed exploratory sample · not live")

# Page state and navigation state are separate so secondary pages never become primary tabs.
if st.session_state.page in PRIMARY:st.session_state['primary_nav']=st.session_state.page
else:st.session_state['primary_nav']=None

def navigate():
    if st.session_state.primary_nav:st.session_state['page']=st.session_state.primary_nav

st.segmented_control('Primary navigation',PRIMARY,key='primary_nav',on_change=navigate,selection_mode='single',label_visibility='collapsed',width='stretch',wrap=True)
i=trades.index[trades.decision==decision][0];trade=trades.loc[i];previous=trades.iloc[i-1] if i else None
try:
    holdings,scores=holdings_table(runs,strategy,trade,previous,prices)
    spy,_=series_frames(runs,'spy',bps)
    _,stage,prefix,_=STRATEGIES[strategy]
    metrics=pd.read_csv(runs[stage]['path']/'metrics.csv',index_col=0).loc[f'{prefix}_{bps}bps']
except (OSError,KeyError,ValueError) as exc:
    st.error(f'Evidence could not be linked: {exc}. No substitute values are shown.');st.stop()
st.html(f'<div class="context-strip"><span><strong>{escape(STRATEGIES[strategy][0])}</strong></span><span>Decision <strong>{escape(date_text(trade.decision))}</strong></span><span>Execution <strong>{escape(date_text(trade.date))}</strong></span><span>Saved research · {escape(st.session_state.mode)} view</span></div>')
c=dict(root=ROOT,prices=prices,manifest=manifest,runs=runs,key=strategy,bps=bps,daily=daily,spy=spy,trades=trades,trade=trade,
    previous=previous,trade_index=i,holdings=holdings,scores=scores,changes=changes_table(trade,previous),metrics=metrics,mode=st.session_state.mode)
VIEWS[st.session_state.page](c)
st.divider()
st.caption('Exploratory historical evidence · fixed retrospective stock sample · no live portfolio or guarantee of future returns')
