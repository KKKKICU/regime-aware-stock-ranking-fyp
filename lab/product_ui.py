"""Question-led product views over frozen, executed research evidence."""
from html import escape
from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .ui_data import STRATEGIES,series_frames,context_rows,holdings_table,changes_table,comparison_table
from .portfolio import risk_estimate,risk_from_covariance
from .engine import discover,returns

FEATURE_NAMES={'mom12_1':'12–1 month momentum','mom6':'Six-month return','mom1':'One-month return',
 'vol63':'63-session volatility','downside63':'Downside deviation','drawdown252':'Trailing drawdown',
 'beta126':'Sensitivity to SPY','idio126':'Residual volatility'}
PRIMARY=['Overview','Portfolio','Stocks','Performance','Risk','Strategies','Research']


def theme():
    light=st.session_state.get('appearance','Dark')=='Light'
    return dict(bg='#F5F7F8' if light else '#101316',surface='#FFFFFF' if light else '#191E23',
        text='#202B34' if light else '#E9EDF0',muted='#536270' if light else '#A7B2BE',
        line='#DCE1E6' if light else '#303840',accent='#276879' if light else '#78B9C7',
        positive='#247652' if light else '#77C5A1',negative='#AD3E47' if light else '#EC969A',
        warning='#795820' if light else '#D6B377',light=light)


def style():
    c=theme()
    st.html('''<style>
    :root {--ink:INK;--muted:MUTED;--surface:SURFACE;--line:LINE;--accent:ACCENT;--bg:BG;}
    .stApp,[data-testid="stHeader"] {background:var(--bg);color:var(--ink)}
    [data-testid="stSidebar"] {background:var(--surface);border-right:1px solid var(--line)}
    [data-testid="stMainBlockContainer"] {max-width:1440px;padding-top:4.5rem;padding-bottom:4rem}
    html,body,.stApp,button,input {font-family: -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
    h1 {font-size:2rem!important;font-weight:600!important;letter-spacing:-.025em;padding-top:.35rem!important}
    h2 {font-size:1.35rem!important;font-weight:600!important;letter-spacing:-.015em}
    h3 {font-size:1.05rem!important;font-weight:600!important}
    h1,h2,h3 {color:var(--ink)!important;text-wrap:balance}
    p {text-wrap:pretty} [data-testid="stCaptionContainer"] {color:var(--muted)!important;opacity:1!important}
    [data-testid="stMetricValue"] {font-size:1.75rem;font-weight:550}
    [data-testid="stMetricLabel"] {color:var(--muted)}
    [data-testid="stVerticalBlock"] {gap:1.2rem}
    [data-testid="stRadio"] label p,[data-testid="stSelectbox"] label p {color:var(--ink)}
    [data-testid="stButton"] button {border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:6px;transition:border-color 160ms ease-out,background 160ms ease-out}
    [data-testid="stButton"] button:hover {border-color:var(--accent)}
    button:focus-visible,a:focus-visible,input:focus-visible {outline:2px solid var(--accent)!important;outline-offset:3px}
    a {color:var(--accent)}
    .brand {color:var(--ink);font-size:1.15rem;font-weight:650;letter-spacing:-.025em;line-height:1.4}
    .brand-sub {font-size:.85rem;color:var(--muted);margin-top:.4rem}
    .context-strip {display:flex;gap:1.5rem;flex-wrap:wrap;padding:.7rem 0 1rem;border-bottom:1px solid var(--line);color:var(--muted);font-size:.85rem}
    .context-strip strong {color:var(--ink);font-weight:500}
    .notice {border:1px solid var(--line);border-radius:6px;padding:.9rem 1rem;color:WARNING;background:var(--surface);font-size:.9rem;line-height:1.6}
    .section-note {color:var(--muted);max-width:72ch;line-height:1.7}
    .table-scroll {overflow-x:auto;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
    table.product-table {border-collapse:collapse;width:100%;font-size:.9rem;line-height:1.5}
    .product-table th {font-size:.8rem;color:var(--muted);font-weight:500;text-align:left;padding:.8rem .7rem;white-space:nowrap;border-bottom:1px solid var(--line)}
    .product-table td {padding:.85rem .7rem;border-bottom:1px solid var(--line);vertical-align:top}
    .product-table tr:last-child td {border-bottom:0}
    .product-table tbody tr:hover {background:var(--surface)}
    .product-table .number {text-align:right;white-space:nowrap}
    .product-table td:first-child {font-weight:550;white-space:nowrap}
    .product-table .pos {color:POSITIVE}.product-table .neg {color:NEGATIVE}
    .small-note {font-size:.85rem;color:var(--muted);line-height:1.6;margin-top:.7rem}
    [data-baseweb="select"] > div {background:var(--surface);color:var(--ink);border-color:var(--line)}
    [data-baseweb="input"] {background:var(--surface);color:var(--ink)}
    [data-testid="stSidebar"] {color:var(--ink)}
    [data-testid="stAlert"] {background:var(--surface)!important;border:1px solid var(--line);color:var(--ink)}
    [data-testid="stMarkdownContainer"] {color:var(--ink)}
    [data-testid="stCaptionContainer"] [data-testid="stMarkdownContainer"] {color:var(--muted)}
    [data-testid="stWidgetLabel"] {color:var(--ink)}
    [data-testid="stTooltipIcon"], [data-testid="stSidebarCollapseButton"] button {color:var(--muted)!important}
    [data-testid="stMetricValue"] {color:var(--ink)}
    [data-testid="stSelectbox"] [role="group"], [data-testid="stSelectbox"] button, input[role="combobox"] {background:var(--surface)!important;color:var(--ink)!important;border-color:var(--line)!important}
    [role="listbox"],[role="option"] {background:var(--surface)!important;color:var(--ink)!important}
    [role="option"][data-focused="true"] {background:color-mix(in srgb,var(--accent) 15%,var(--surface))!important}
    button[data-variant="segmented_control"] {background:var(--surface);color:var(--ink);border-color:var(--line);min-height:40px}
    button[data-variant="segmented_control"][aria-checked="true"] {background:color-mix(in srgb,var(--accent) 15%,var(--surface));border-color:var(--accent)}
    [data-testid="stExpander"] details,[data-testid="stExpander"] summary {background:var(--surface);color:var(--ink)}
    @media(max-width:768px) {[data-testid="stMainBlockContainer"] {padding:4rem 1rem 3rem} h1{font-size:1.6rem!important} [data-testid="stHorizontalBlock"] {flex-wrap:wrap} [data-testid="stColumn"]{min-width:min(100%,270px)!important}.context-strip{gap:.5rem 1rem}.product-table td{padding:.7rem .5rem}}
    @media(prefers-reduced-motion:reduce) {*{transition:none!important;animation:none!important}}
    </style>'''.replace('WARNING',c['warning']).replace('POSITIVE',c['positive']).replace('NEGATIVE',c['negative']).replace('INK',c['text']).replace('MUTED',c['muted']).replace('SURFACE',c['surface']).replace('LINE',c['line']).replace('ACCENT',c['accent']).replace('BG',c['bg']))


def table(frame,formats=None,signed=()):
    """Semantic HTML table, responsive overflow, no canvas-only information."""
    if frame.empty:st.info('No observations are available for this selection.');return
    formats=formats or {};header=''.join(f'<th scope="col">{escape(str(c))}</th>' for c in frame)
    body=[]
    for _,row in frame.iterrows():
        cells=[]
        for col,v in row.items():
            numeric=isinstance(v,(float,int,np.number));cls='number' if numeric else ''
            if pd.isna(v):value='—'
            elif isinstance(v,(bool,np.bool_)):value='Yes' if v else 'No'
            elif col in formats:value=formats[col](v)
            elif numeric:value=f'{v:,.2f}'
            else:value=str(v)
            if col in signed and numeric and pd.notna(v):cls+=' pos' if v>0 else ' neg' if v<0 else ''
            cells.append(f'<td class="{cls}">{escape(value)}</td>')
        body.append('<tr>'+''.join(cells)+'</tr>')
    st.html('<div class="table-scroll"><table class="product-table"><thead><tr>'+header+'</tr></thead><tbody>'+''.join(body)+'</tbody></table></div>')


def pct(v):return f'{v:.1%}'
def signed_pct(v):return f'{v:+.1%}'
def date_text(v):return pd.Timestamp(v).strftime('%d %b %Y')


def chart(fig,height=330,ytitle=None):
    c=theme();fig.update_layout(template='plotly_white' if c['light'] else 'plotly_dark',height=height,
      paper_bgcolor=c['bg'],plot_bgcolor=c['bg'],font=dict(family='Arial, sans-serif',color=c['muted'],size=12),
      margin=dict(l=0,r=15,t=15,b=15),legend=dict(orientation='h',y=1.14,x=0),hovermode='x unified',
      xaxis=dict(showgrid=False),yaxis=dict(gridcolor=c['line'],zeroline=False,title=ytitle))
    st.plotly_chart(fig,theme=None,width='stretch',config={'displaylogo':False,'responsive':True,'modeBarButtonsToRemove':['lasso2d','select2d']})


def go_page(page,ticker=None,portfolio_section=None):
    st.session_state['page']=page
    if ticker is not None:st.session_state['stock']=ticker
    if portfolio_section is not None:st.session_state['portfolio_section']=portfolio_section


def link_button(label,page,ticker=None,portfolio_section=None,key=None):
    st.button(label,on_click=go_page,args=(page,ticker,portfolio_section),key=key,width='stretch')


def heading(title,subtitle):
    st.title(title);st.caption(subtitle)


def metrics_row(items):
    columns=st.columns(len(items))
    for col,(label,value,help_text) in zip(columns,items):col.metric(label,value,help=help_text)


def wealth_chart(runs,key,bps,include_baselines=False):
    keys=list(dict.fromkeys([key,'spy']+(['universe','momentum'] if include_baselines else [])))
    fig=go.Figure();c=theme();colors=[c['accent'],c['text'],'#7D8795','#8D9FAC']
    for i,k in enumerate(keys):
        d,_=series_frames(runs,k,bps)
        # An explicit starting observation shows entry cost relative to wealth 1.
        idx=pd.DatetimeIndex([d.index[0]-pd.Timedelta(days=1)]).append(d.index)
        fig.add_trace(go.Scatter(x=idx,y=[1.]+d.equity.tolist(),name=STRATEGIES[k][0],mode='lines',
            line=dict(color=colors[i],width=2.5 if k==key else 1.5,dash='solid' if i<2 else 'dot'),hovertemplate='%{y:.3f}<extra>%{fullData.name}</extra>'))
    chart(fig,ytitle='Wealth from initial 1')


def overview(c):
    heading('Your portfolio, with the evidence behind it.','A dated research allocation. Inspect the holdings, then follow each decision back to its inputs.')
    d=c['daily'];spy=c['spy'];trade=c['trade'];changes=c['changes'];m=c['metrics']
    st.html(f'<div class="notice">Research allocation · {escape(date_text(trade.date))}. No live holdings or prospective performance are recorded. The fixed stock sample carries survivorship limitations.</div>')
    st.caption(f"Evaluation: {date_text(d.index[0])}–{date_text(d.index[-1])}. The figures below describe the full saved strategy history.")
    metrics_row([('Saved portfolio',f"{len(c['holdings'][c['holdings'].Holding!='CASH'])} holdings",'Target allocation at the selected saved rebalance.'),
      ('Return over saved evaluation',pct(d.equity.iloc[-1]-1),'Net cumulative return over the displayed full evaluation period.'),
      ('SPY over the same period',pct(spy.equity.iloc[-1]-1),'Same dates, adjusted-price convention and selected costs.'),
      ('Annual volatility',pct(m.annual_vol),'Historical daily return variability, annualized. Not a future loss limit.')])
    a,b=st.columns([2.2,1])
    with a:
        st.subheader('Portfolio performance versus SPY');wealth_chart(c['runs'],c['key'],c['bps'])
        st.caption(f"{date_text(d.index[0])}–{date_text(d.index[-1])} · {c['bps']} bps on each stock dollar bought or sold · initial wealth 1")
        link_button('Explore performance','Performance',key='overview_performance')
    with b:
        st.subheader('Latest saved changes')
        for label in ['Entered','Exited']:
            names=changes.loc[changes.Change==label,'Holding'].tolist()
            st.markdown(f"**{label}**");st.write(', '.join(names) if names else 'None at this rebalance')
        st.markdown('**Trading impact**');st.write(f"{trade.traded_over_pre_equity:.1%} of pre-trade wealth traded.")
        link_button('Investigate changes','Portfolio',portfolio_section='Portfolio Changes',key='overview_changes')
        st.markdown('**Risk in context**');st.write(f"The saved strategy’s worst peak-to-trough loss was {abs(m.max_drawdown):.1%}. Losses could be larger in the future.")
        link_button('Inspect risk','Risk',key='overview_risk')
    st.subheader('Inside the allocation')
    show_holdings(c,limit=5)
    link_button('See the full portfolio','Portfolio',portfolio_section='Current Portfolio',key='overview_holdings')


def show_holdings(c,limit=None):
    h=c['holdings'].head(limit) if limit else c['holdings']
    cols=['Holding','Weight','Rank','Reason','Volatility','Rank_change']
    frame=h[cols].rename(columns={'Reason':'Selection reason','Volatility':'Trailing volatility','Rank_change':'Rank change'})
    table(frame,{'Weight':pct,'Rank':lambda x:f'{int(x)}','Trailing volatility':pct,'Rank change':lambda x:f'{int(x):+d}'},signed=['Rank change'])
    st.caption('Weights are post-cost targets at the selected execution, not today’s drifted holdings. Rank change compares saved decision dates; + means moved up. Volatility uses the prior 63 daily returns.')


def portfolio(c):
    section=st.segmented_control('Portfolio view',['Current Portfolio','Portfolio Changes'],default='Current Portfolio',key='portfolio_section',required=True)
    if section=='Portfolio Changes':return changes(c)
    heading('Current portfolio','The latest saved allocation by default. Choose an earlier rebalance in the sidebar to inspect its original decision.')
    metrics_row([('Decision after close',date_text(c['trade'].decision),'Signals use information available through this close.'),
       ('Executed at close',date_text(c['trade'].date),'Next exchange session close.'),
       ('Equity allocation',pct(1-json.loads(c['trade'].target_weights).get('CASH',0)),'Remaining allocation is zero-return cash.')])
    show_holdings(c)
    ticker=st.selectbox('Investigate a holding',c['holdings'].loc[c['holdings'].Holding!='CASH','Holding'],key='portfolio_stock')
    link_button('Why this stock?','Stocks',ticker=ticker,key='portfolio_investigate')
    if c['mode']!='Simple':
        st.subheader('Why these position sizes?')
        st.write('Positions follow the saved portfolio rule; ranking scores are not expected returns.')
        if c['key']=='allocation':st.write('Minimum variance uses trailing covariance, with every selected stock retained between 1% and 20%. No sector constraint is imposed.')
        elif c['key']=='exposure':st.write('Selected stocks have equal conditional weights. Overall equity exposure is limited by the registered 15% volatility target; residual cash earns zero.')
        elif c['key']=='spy':st.write('The benchmark holds SPY; no stock ranking is applied.')
        else:st.write('The selected securities receive equal target weights. Trades restore those weights after market drift and transaction costs.')
        if c['mode']=='Research':
            with st.expander('Saved allocation record'):st.json(c['trade'].to_dict())


def changes(c):
    heading('What changed in the portfolio?',f"Decision {date_text(c['trade'].decision)} · execution {date_text(c['trade'].date)}")
    t=c['trade'];frame=c['changes'];previous=c['previous']
    metrics_row([('Entered',str((frame.Change=='Entered').sum()),'New positive target allocations.'),('Exited',str((frame.Change=='Exited').sum()),'Previous target positions now at zero.'),
       ('Gross trading',pct(t.traded_over_pre_equity),'Actual stock buys plus sells divided by pre-trade portfolio value.'),
       ('Cost / pre-trade wealth',pct(t.cost/t.pre_equity),'Cost rate times actual traded stock notional.')])
    table(frame[['Holding','Change','Previous_target','New_target','Target_change']].rename(columns={
        'Previous_target':'Previous target','New_target':'New target','Target_change':'Change in weight'}),
        {x:pct for x in ['Previous target','New target']}|{'Change in weight':signed_pct},signed=['Change in weight'])
    st.subheader('What drove the changes?')
    now=c['scores'];before=context_rows(c['runs'],c['key'],previous.decision,c['prices']) if previous is not None else pd.DataFrame()
    explain=[]
    for _,row in frame[frame.Holding!='CASH'].iterrows():
        ticker=row.Holding;rank=now.at[ticker,'display_rank'] if ticker in now.index else np.nan
        oldrank=before.at[ticker,'display_rank'] if ticker in before.index else np.nan
        reason='Retained target; execution trades may restore weights after price drift.'
        if row.Change in ['Entered','Exited']:
            reason='Entered the saved selection.' if row.Change=='Entered' else 'Left the saved selection.'
            if pd.notna(rank):reason+=f' Rank moved from {int(oldrank) if pd.notna(oldrank) else "unavailable"} to {int(rank)}.'
        elif row.Change=='Resized':reason='The sizing/exposure rule changed its target while keeping the selection.'
        explain.append({'Holding':ticker,'Explanation':reason})
    table(pd.DataFrame(explain))
    if c['key'] in ['fixed','adaptive','lambdamart','allocation','exposure'] and previous is not None and not before.empty:
        a=set(before.get('model_id',[]));b=set(now.get('model_id',[]))
        st.info('The fitted model also changed between these decisions. Rank movement combines new observations and a refit; their causal effects are not separately identified.' if a!=b else 'The same fitted model scored both decisions. Inputs changed; no refit occurred between these saved scores.')
    if c['mode']!='Simple':
        st.subheader('Risk impact at the same decision date')
        if previous is None:st.info('No earlier allocation exists for this initial entry.')
        else:
            try:
                before_w=json.loads(previous.target_weights);after_w=json.loads(t.target_weights)
                union=list((set(before_w)|set(after_w))-{'CASH'})
                a=risk_estimate(c['prices'],before_w,t.decision,252,union=union)
                b=risk_estimate(c['prices'],after_w,t.decision,252,union=union)
                table(pd.DataFrame([{'Allocation':'Previous targets','Estimated volatility':a['volatility']},
                    {'Allocation':'New targets','Estimated volatility':b['volatility']}]),{'Estimated volatility':pct})
                st.caption('Same trailing sample and covariance estimate; compares target compositions, not drifted pre-trade weights. This is an estimate, not the subsequent realized outcome.')
            except (ValueError,RuntimeError) as exc:st.warning(f'Risk comparison unavailable: {exc}')
        with st.expander('Trades and drifted weights'):
            table(frame[['Holding','Pretrade_weight','New_target','Trade_value']],{'Pretrade_weight':pct,'New_target':pct,'Trade_value':lambda v:f'{v:+.6f}'},signed=['Trade_value'])
            st.caption('Trade values are in initial-wealth units. CASH is not a stock trade. Half-L1 stock-only turnover: '+f'{t.half_l1:.2%}.')


def stocks(c):
    scores=c['scores'];names=sorted(scores.index.tolist())
    if not names:st.info('No stock scores are stored for this decision.');return
    if st.session_state.get('stock') not in names:st.session_state['stock']=names[0]
    ticker=st.selectbox('Stock',names,key='stock')
    row=scores.loc[ticker];company=c['manifest']['reports'].get(ticker,{}).get('company') or ticker
    heading(f'{ticker} · Why this stock?',f'{company} · evidence at {date_text(c["trade"].decision)}')
    weight=json.loads(c['trade'].target_weights).get(ticker,0);rank=row.get('display_rank',np.nan)
    st.write('**Selected in this allocation**' if weight>0 else '**Not selected in this allocation**')
    from .ui_data import selection_reason
    tied=scores.score.notna().any() and scores.score.nunique()==1
    st.write(selection_reason(row,c['key'],tied))
    metrics_row([('Rank',f'{int(rank)} of {len(scores)}' if pd.notna(rank) else 'Not ranked','Relative score order; ticker resolves exact ties.'),
      ('Target weight',pct(weight),'Saved post-cost allocation.'),('Trailing volatility',pct(row.vol63) if 'vol63' in row else 'Unavailable','63 returns annualized; historical, not a forecast.')])
    if tied:st.warning('All scores are equal at this decision. Alphabetical tie-breaking determines the order; the model does not prefer these stocks.')
    a,b=st.columns([1.5,1])
    with a:
        st.subheader('What contributed to the selection?')
        if c['key']=='heuristic':
            parts=pd.Series({name.title():row[name]*w for name,w in [('momentum',.5),('trend',.2),('downside',.15),('volatility',.1),('drawdown',.05)]})
            caption='Weighted percentile components sum to the heuristic score. These fixed weights are assumptions, not learned optima.'
        elif any(str(k).startswith('contribution_') for k in row.index):
            parts=pd.Series({FEATURE_NAMES.get(k.removeprefix('contribution_'),k):v for k,v in row.items() if k.startswith('contribution_')})
            caption='Saved contributions plus the intercept reproduce the model score. These explain a prediction, not causality, confidence or position sizing.'
        else:parts=pd.Series(dtype=float);caption='This control has no fitted-model contribution decomposition.'
        if not parts.empty:
            parts=parts.sort_values();fig=go.Figure(go.Bar(x=parts.values,y=parts.index,orientation='h',marker_color=[theme()['positive'] if v>=0 else theme()['negative'] for v in parts]))
            chart(fig,height=330,ytitle=None);st.caption(caption)
        else:st.info(caption)
    with b:
        st.subheader('Signals at the decision')
        signal_rows=[{'Signal':label,'Value':row[f]} for f,label in FEATURE_NAMES.items() if f in row]
        signal=pd.DataFrame(signal_rows)
        if not signal.empty:
            signal['Value']=[f'{v:.2f}' if label=='Sensitivity to SPY' else pct(v) for label,v in signal.itertuples(index=False,name=None)]
            table(signal.head(4) if c['mode']=='Simple' else signal)
        else:st.write('Benchmark controls are not scored by stock-selection signals.')
    st.subheader('What happened after the decision?')
    trades=c['trades'];i=c['trade_index'];start=c['trade'].date;end=trades.iloc[i+1].date if i+1<len(trades) else c['daily'].index[-1]
    raw=c['prices'].loc[start:end,[ticker,'SPY']].copy() if ticker!='SPY' else c['prices'].loc[start:end,['SPY']].copy()
    if len(raw)>1 and raw.notna().all().all():
        outcome=raw.iloc[-1]/raw.iloc[0]-1
        table(pd.DataFrame([{'Security':s,'Holding-period return':v} for s,v in outcome.items()]),{'Holding-period return':signed_pct},signed=['Holding-period return'])
        st.caption(f'{date_text(start)}–{date_text(end)} · gross adjusted-price return, before portfolio trading costs. This outcome was not available at the decision.')
    else:st.info('A complete subsequent holding-period observation is not available.')
    if c['mode']!='Simple' and ticker!='SPY':
        with st.expander('Relationships with other sample stocks'):
            found=discover(returns(c['prices']),ticker,c['trade'].decision,126)
            if not found.empty:table(found[['ticker','pearson','market_adjusted']].head(8).rename(columns={'ticker':'Stock','pearson':'Correlation','market_adjusted':'SPY-adjusted correlation'}))
            st.caption('Trailing 126-session return associations across the sample; no business relationship or causality is implied.')
    if c['mode']=='Research':
        st.subheader('Technical model evidence')
        if 'model_id' in row:
            stage='lambdamart' if c['key']=='lambdamart' else 'elastic'
            fits=json.loads((c['runs'][stage]['path']/'fits.json').read_text());fit=next((x for x in fits if x['model_id']==row.model_id),None)
            if fit:
                st.write(f"Fit cutoff: **{date_text(fit['cutoff'])}** · latest matured label: **{date_text(fit['max_label_end'])}** · {fit.get('monthly_groups')} training months")
                with st.expander('Parameters, coefficients and preprocessing'):st.json(fit)
            if not parts.empty:st.write(f"Contribution sum {parts.sum():.8f} + intercept {row.intercept:.8f} = {parts.sum()+row.intercept:.8f}; saved score {row.score:.8f}.")
        else:st.write('This strategy uses fixed rules; no fitted coefficients or SHAP values apply.')
        with st.expander('Exact saved feature row'):st.json(row.to_dict())


def performance(c):
    heading('How did the portfolio perform?','Inspect returns alongside the benchmark, costs and periods of loss.')
    m=c['metrics'];metrics_row([('Cumulative return',pct(m.total),'Net return on initial wealth 1.'),('CAGR',pct(m.cagr),'Annualized compounded return over elapsed calendar time.'),
        ('Worst drawdown',pct(m.max_drawdown),'Largest peak-to-trough decline, including initial purchase costs.'),('Terminal wealth',f'{m.terminal_wealth:.3f}×','Ending wealth per initial unit.')])
    wealth_chart(c['runs'],c['key'],c['bps'],True)
    st.caption('All curves use the same evaluation dates. The starting point at wealth 1 is immediately before the first execution. This page describes the full saved evaluation; the sidebar rebalance selects decision evidence on Portfolio and Stocks.')
    _,stage,prefix,_=STRATEGIES[c['key']];folder=c['runs'][stage]['path'];key=f'{prefix}_{c["bps"]}bps'
    annual=pd.read_csv(folder/f'{key}_annual.csv');annual['Year']=annual.year.astype(str)
    annual.loc[annual.year.isin([c['daily'].index[0].year,c['daily'].index[-1].year]),'Year']+=' · partial'
    st.subheader('Annual outcomes')
    fig=go.Figure(go.Bar(x=annual.Year,y=annual.net_return,marker_color=[theme()['positive'] if x>=0 else theme()['negative'] for x in annual.net_return],hovertemplate='%{y:.1%}<extra></extra>'))
    fig.update_yaxes(tickformat='.0%');chart(fig,height=260,ytitle='Net return')
    if c['mode']!='Simple':
        rolling=pd.read_csv(folder/f'{key}_rolling.csv',index_col=0,parse_dates=True)
        st.subheader('Rolling one-year results')
        fig=go.Figure(go.Scatter(x=rolling.index,y=rolling.return_252,line=dict(color=theme()['accent']),name='252-session return'));fig.update_yaxes(tickformat='.0%');chart(fig,height=270,ytitle='Trailing return')
        st.caption('252 observed sessions; the first year has no complete rolling window.')
    st.subheader('Drawdown periods')
    episodes=pd.read_csv(folder/f'{key}_drawdowns.csv')
    if not episodes.empty:table(episodes[['peak_date','trough_date','depth','recovery_date','recovered']].rename(columns={'peak_date':'Peak','trough_date':'Trough','depth':'Loss','recovery_date':'Recovery','recovered':'Recovered'}),{'Loss':pct})
    st.download_button('Download daily performance',c['daily'].to_csv(),file_name=f'{c["key"]}_{c["bps"]}bps_daily.csv',mime='text/csv')


def risk(c):
    heading('How much risk did the portfolio take?','Historical risk describes what happened. It does not place a limit on future losses.')
    m=c['metrics'];metrics_row([('Annual volatility',pct(m.annual_vol),'How widely daily returns varied, scaled to a year.'),('Worst drawdown',pct(m.max_drawdown),'The largest loss from a previous peak.'),
       ('Sensitivity to SPY',f'{m.beta:.2f}×','Beta: historical return sensitivity to SPY. Not a fixed relationship.'),('Largest target holding',pct(m.mean_max_weight),'Average largest target allocation over the backtest; includes cash.')])
    d=c['daily'];wealth=pd.concat([pd.Series([1.],index=[d.index[0]-pd.Timedelta(days=1)]),d.equity]);dd=wealth/wealth.cummax()-1
    fig=go.Figure(go.Scatter(x=dd.index,y=dd,fill='tozeroy',line=dict(color=theme()['negative'],width=1.5),name='Drawdown'));fig.update_yaxes(tickformat='.0%');chart(fig,height=280,ytitle='Loss from peak')
    a,b=st.columns(2)
    with a:
        st.subheader('Concentration and trading')
        weights=json.loads(c['trade'].target_weights)
        st.write(f"At the selected rebalance, the three largest stock weights total **{sum(sorted([w for s,w in weights.items() if s!='CASH'],reverse=True)[:3]):.1%}**.")
        st.write(f"Average half-L1 stock turnover: **{m.mean_half_l1_stock_only:.1%}** per rebalance. Higher turnover usually increases cost drag.")
        st.caption('Half-L1 is half the sum of absolute target-minus-drifted stock weights; excludes cash. Actual cost uses traded notional instead.')
    with b:
        st.subheader('Observed stress periods')
        rows=[]
        for label,start,end in [('2020 market decline','2020-02-19','2020-03-23'),('2022 calendar year','2022-01-01','2022-12-31')]:
            sub=d.loc[start:end];prior=d.loc[d.index<sub.index[0]].equity.iloc[-1] if not sub.empty and (d.index<sub.index[0]).any() else 1.
            if not sub.empty:rows.append({'Period':label,'Portfolio return':sub.equity.iloc[-1]/prior-1,'First session':date_text(sub.index[0]),'Last session':date_text(sub.index[-1])})
        table(pd.DataFrame(rows),{'Portfolio return':signed_pct},signed=['Portfolio return'])
        st.caption('Actual saved strategy path during each window, including its decisions and costs.')
    st.subheader('Which holdings contribute to estimated risk?')
    try:
        r=risk_estimate(c['prices'],json.loads(c['trade'].target_weights),c['trade'].decision,252)
        frame=pd.DataFrame({'Holding':r['securities'],'Weight':r['weights'],'Risk share':r['shares']})
        table(frame.sort_values('Risk share',ascending=False),{'Weight':pct,'Risk share':pct})
        st.caption(f"Trailing covariance at {date_text(c['trade'].decision)} · {r['n']} complete returns · Ledoit–Wolf estimate. Risk shares sum to 100%; they are not capital weights. Cash has zero modeled variance.")
    except (ValueError,RuntimeError) as exc:st.warning(f'Risk attribution unavailable: {exc}')
    if c['mode']=='Research':
        with st.expander('Explore a hypothetical portfolio change'):
            st.caption('Separate hypothetical analysis. These edits do not change saved research allocations.')
            from .portfolio_ui import portfolio_view,scenario_view
            weights=portfolio_view(c['prices'],c['manifest'],c['trade'].decision,c['manifest']['passing'])
            scenario_view(c['prices'],c['manifest'],c['trade'].decision,c['manifest']['passing'],weights)


def strategies(c):
    heading('Compare strategies, not just returns.','A common period and cost convention make the tradeoffs visible. Display order is fixed, not a performance ranking.')
    frame=comparison_table(c['runs'],c['bps'])
    cols=['Strategy','cagr','annual_vol','max_drawdown','total_cost']
    if c['mode']!='Simple':cols+=['beta','mean_half_l1_stock_only']
    shown=frame[cols].rename(columns={'cagr':'CAGR','annual_vol':'Volatility','max_drawdown':'Max drawdown','total_cost':'Cumulative cost','beta':'Beta','mean_half_l1_stock_only':'Stock turnover'})
    table(shown,{'CAGR':pct,'Volatility':pct,'Max drawdown':pct,'Stock turnover':pct,'Cumulative cost':lambda v:f'{v:.4f}'})
    st.caption(f"{date_text(frame.Start.iloc[0])}–{date_text(frame.End.iloc[0])} · {c['bps']} bps · cumulative costs are in initial-wealth units, not percentages of ending wealth.")
    st.subheader('The evidence changes the conclusion')
    st.write('Quarterly linear-model refitting slightly trails fixed fitting. The nonlinear ranking model is provisionally interesting, but the sample is retrospective and model scores are not calibrated returns.')
    st.write('Risk-aware sizing and volatility-managed exposure reduce risk on fixed refitted-linear selections, while reducing compounded wealth. Neither meets the primary net-return objective in this experiment.')
    if c['mode']!='Simple':
        st.subheader('Return and risk together')
        fig=go.Figure(go.Scatter(x=frame.annual_vol,y=frame.cagr,mode='markers+text',text=frame.Strategy,textposition='top center',marker=dict(color=theme()['accent'],size=8),hovertemplate='Volatility %{x:.1%}<br>CAGR %{y:.1%}<extra></extra>'))
        fig.update_xaxes(title='Annual volatility',tickformat='.0%');fig.update_yaxes(tickformat='.0%');chart(fig,height=370,ytitle='CAGR')
        table(frame[['Strategy','Method']])
    st.download_button('Download matched comparison',frame.to_csv(index=False),file_name='strategy_comparison.csv',mime='text/csv')


def research(c):
    from .evidence_ui import entry_button
    entry_button()
    heading('Follow the result back to the evidence.','Executed experiments, model diagnostics and a traceable path to the dataset.')
    runs=c['runs'];verification=runs.get('verify',{}).get('manifest',{}).get('result',{})
    if verification:
        metrics_row([('Reconciled portfolios',str(verification['portfolios_reconciled']),'Saved independent verification run; not a count of UI tests.'),
          ('Maximum wealth difference',f"{verification['max_wealth_error']:.1e}",'Difference between independent reconstruction and saved ledgers.'),
          ('Prediction models checked',str(sum(v['models'] for v in verification['model_checks'].values())),'Saved models independently reproduced their scores.')])
    st.caption('These checks establish implementation evidence, not investment skill. Verification counts refer to the saved research run.')
    rows=[]
    for stage in ['audit','baselines','elastic','lambdamart','allocation','exposure']:
        if stage in runs:
            m=runs[stage]['manifest'];rows.append({'Experiment':stage.title(),'Run ID':runs[stage]['path'].name,'Execution':m['status'],'Recorded decision':m.get('result',{}).get('decision','Unavailable')})
    table(pd.DataFrame(rows))
    st.caption('The experiment register contains final interpretation: allocation and exposure are rejected as net-return improvements. Original run decisions are preserved as recorded.')
    if c['mode']=='Simple':
        st.info('Switch to Investor or Research view for diagnostics. The holdings, returns and costs stay the same.')
    else:
        st.subheader('Do the rankings agree with subsequent outcomes?')
        diagnostics=[]
        for stage in ['elastic','lambdamart']:
            if stage in runs:
                frame=pd.read_csv(runs[stage]['path']/'ranking_diagnostics.csv')
                if stage=='lambdamart':frame=frame[frame.model=='lambdamart']
                for model,g in frame.groupby('model'):
                    diagnostics.append({'Model':STRATEGIES[model][3],'Mean Rank IC':g.rank_ic.mean(),'Mean NDCG@10':g.ndcg10.mean(),'Months':len(g),'IC defined months':g.rank_ic.notna().sum()})
        table(pd.DataFrame(diagnostics),{'Months':lambda x:str(int(x)),'IC defined months':lambda x:str(int(x))})
        st.caption('Rank IC measures agreement between score order and later excess-return order. NDCG@10 measures how strongly the first ten scores prioritize higher outcome grades. Constant scores have undefined Rank IC; NDCG averages tied positions.')
    if c['mode']=='Research':
        st.subheader('Model and fitting evidence')
        stage=st.selectbox('Model family',['elastic','lambdamart'],format_func=lambda x:'Elastic Net' if x=='elastic' else 'LambdaMART')
        if stage in runs:
            fits=json.loads((runs[stage]['path']/'fits.json').read_text());selected=st.selectbox('Fitted model',[f['model_id'] for f in fits]);fit=next(f for f in fits if f['model_id']==selected)
            table(pd.DataFrame([{'Fit cutoff':fit['cutoff'],'Latest training label':fit['max_label_end'],'Training months':fit['monthly_groups'],'Rows':fit['rows']}]))
            if 'coef' in fit:
                table(pd.DataFrame({'Feature':fit['features'],'Coefficient':fit['coef'],'Training mean':fit['scaler_mean'],'Training scale':fit['scaler_scale']}))
                st.caption('Coefficients operate on standardized features. Zero coefficients produce tied scores; tie-breaking is arbitrary.')
            else:st.write('Stock Detail shows saved TreeSHAP contributions. Their sum plus the bias reproduces the ranking score; scores are not expected returns.')
            with st.expander('Full model configuration'):st.json(fit)
        with st.expander('Data lineage and source versions'):
            st.json({stage:{'run':r['path'].name,'snapshot':r['manifest']['snapshot_id'],'source_sha256':r['manifest']['source_sha256'],
                'processed_sha256':r['manifest']['processed_sha256'],'command':r['manifest']['command']} for stage,r in runs.items()})
    path=Path(c['root'])/'reports'/'EXPERIMENT_REGISTER.md'
    if path.exists():st.download_button('Download experiment register',path.read_text(),file_name='EXPERIMENT_REGISTER.md',mime='text/markdown')


def methodology(c):
    heading('Data & methodology','What the evidence covers, how it was produced, and where it stops.')
    m=c['manifest'];p=c['prices']
    table(pd.DataFrame([{'Item':'Dataset','Details':m['snapshot_id']},{'Item':'Price history','Details':f'{date_text(p.index[0])}–{date_text(p.index[-1])}'},
        {'Item':'Universe','Details':f'{len(m["passing"])} retrospectively selected stocks plus SPY'},
        {'Item':'Returns','Details':'Adjusted-close total-return units; dividends are not added twice'},
        {'Item':'Decisions and execution','Details':'Monthly after close; execute at next XNYS session close'},
        {'Item':'Costs','Details':'10 bps base, 5/25 sensitivity; applied to actual buys and sells'},
        {'Item':'Final valuation','Details':'Mark to market without forced liquidation; initial wealth 1'}]))
    st.subheader('The main limitation')
    st.write('This fixed sample is not the historical S&P 500 opportunity set. Historical ticker identities, departed constituents, mergers, spin-offs and delisting outcomes are not fully reconciled. Passing a price-history check establishes calculability, not index membership.')
    st.subheader('Signals and validation')
    st.write('Momentum, recent returns, volatility, downside deviation, trailing drawdown, sensitivity to SPY and residual volatility form the compact learned-model input set. Liquidity is omitted because historical price/volume conventions were not independently verified.')
    st.write('Learned transformations fit on training data only. Monthly groups stay together. Labels must mature before each fitting cutoff. Models tune on earlier validation blocks; quarterly refits retain the year’s selected settings.')
    st.subheader('Evidence status')
    st.write('Stages 0–5 executed on real exploratory data with accounting reconciliation. The history was previously inspected, so model-relative out-of-sample predictions are not an untouched research holdout. Stage 6 requires verified point-in-time fundamentals. No prospective paper portfolio exists.')
    if c['mode']!='Simple':
        with st.expander('Snapshot audit and hashes'):
            st.json({k:m[k] for k in ['snapshot_id','processed_sha256','raw_sha256','adjustment','calendar','versions']})
            table(pd.DataFrame([{'Stock':s,'First session':r['first'],'Last session':r['last'],'Missing sessions':r['missing_sessions'],'Warnings':'; '.join(r['warnings']) or 'None recorded'} for s,r in m['reports'].items()]))


def settings(c):
    heading('Settings / View Mode','Choose how much detail to see. Presentation settings do not change the underlying research.')
    st.subheader('View depth')
    st.write(f'Current view: **{c["mode"]}**. Use the View mode control in the sidebar to switch.')
    table(pd.DataFrame([{'View':'Simple','Shows':'Holdings, plain-language reasons, returns and key limitations'},
        {'View':'Investor','Shows':'Adds sizing, turnover, risk and comparative diagnostics'},
        {'View':'Research','Shows':'Adds fitted parameters, contributions, training cutoffs and lineage'}]))
    st.session_state['_appearance']=st.session_state.get('appearance','Dark')
    def change_appearance():
        st.session_state['appearance']=st.session_state['_appearance']
    st.radio('Appearance',['Dark','Light'],horizontal=True,key='_appearance',on_change=change_appearance)
    st.caption('Appearance and view depth apply to this app session. They do not alter saved artifacts.')
    st.subheader('Evaluation assumptions')
    st.write(f"The sidebar cost scenario is **{c['bps']} bps** per traded stock dollar. Changing it selects another executed scenario; it is separate from view depth.")
    st.write('The selected strategy is a research view, not a deployment choice. Transparent rules is the default because it preserves the original comparator, not because it is the best historical performer.')


VIEWS={'Overview':overview,'Portfolio':portfolio,'Stocks':stocks,'Performance':performance,'Risk':risk,'Strategies':strategies,'Research':research,'Data & Methodology':methodology,'Settings':settings}
