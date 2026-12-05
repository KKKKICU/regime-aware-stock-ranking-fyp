"""Streamlit views. All computations use the immutable loaded snapshot, not network calls."""
from __future__ import annotations
import pandas as pd
import plotly.express as px
import streamlit as st
from .portfolio import (CASH,EXAMPLE,validate_weights,normalise_weights,change_weights,
                        risk_estimate,concentration,downside,replay,monthly_attribution,compare,market_checks)
from .engine import EvaluationError,ranking,returns
from .data import sessions

METHOD_VERSION='portfolio-2026-10-01-1'

@st.cache_data(show_spinner=False)
def cached_risk(snapshot,method,asof,items,window,estimator,_prices):
    return risk_estimate(_prices,dict(items),asof,window,estimator)

@st.cache_data(show_spinner=False)
def cached_compare(snapshot,method,asof,before,after,window,estimator,bps,value,_prices):
    return compare(_prices,dict(before),dict(after),asof,window,bps,value,estimator)

def editor(prices,names,asof):
    st.subheader('Illustrative holdings')
    st.caption('Example only, not an investment recommendation. Enter percentages; cash earns 0% nominal return.')
    default=pd.DataFrame([{'Ticker':s,'Weight (%)':w*100} for s,w in EXAMPLE.items()])
    raw=st.data_editor(default,num_rows='dynamic',hide_index=True,key='holdings_editor',
                       column_config={'Ticker':st.column_config.SelectboxColumn(options=sorted(names+[CASH]),required=True),
                                      'Weight (%)':st.column_config.NumberColumn(min_value=0.,max_value=100.,step=1.)})
    rows=list(raw[['Ticker','Weight (%)']].itertuples(index=False,name=None))
    if st.button('Normalise entered weights to 100%'):
        try:
            corrected=normalise_weights([(s,w) for s,w in rows])
            st.info('Normalised proposal: '+', '.join(f'{s} {w:.1%}' for s,w in corrected)+'. Enter these weights to apply it.')
        except ValueError as exc:st.error(str(exc))
    try:return validate_weights([(s,w/100 if w is not None else w) for s,w in rows],names)
    except (ValueError,TypeError) as exc:st.error(f'Allocation unavailable: {exc}');return None

def _risk_table(r):
    return pd.DataFrame({'Ticker':r['securities'],'Capital weight (%)':r['weights']*100,
                         'Volatility contribution (percentage points)':r['components']*100,
                         'Risk share (%)':r['shares']*100})

def _metric_table(result):
    vals=[('Estimated annual volatility',result['before']['volatility'],result['after']['volatility']),
          ('Largest stock weight',result['before_concentration']['largest'],result['after_concentration']['largest']),
          ('Top-three stock weight',result['before_concentration']['top_three'],result['after_concentration']['top_three']),
          ('Replay maximum drawdown',result['before_downside']['max_drawdown'],result['after_downside']['max_drawdown']),
          ('Replay expected shortfall (signed)',result['before_downside']['expected_shortfall_signed'],result['after_downside']['expected_shortfall_signed'])]
    return pd.DataFrame([{'Measure':label,'Before (%)':a*100,'Proposed (%)':b*100,
                          'Change (percentage points)':(b-a)*100} for label,a,b in vals])

def _episodes(loss):
    return pd.DataFrame([{'Peak':e['peak_date'].date(),'Trough':e['trough_date'].date(),
                          'Depth (%)':100*e['depth'],
                          'Recovery':str(e['recovery_date'].date()) if e['recovered'] else 'Ongoing',
                          'Underwater sessions':e['underwater_sessions'],'Calendar days':e['calendar_days']}
                         for e in loss['episodes']])

def _loss_view(result):
    loss=downside(result['daily'])
    a,b,c=st.columns(3)
    a.metric('Replay total return',f"{loss['total']:.1%}")
    b.metric('Maximum drawdown',f"{loss['max_drawdown']:.1%}")
    c.metric('Daily 95% expected shortfall',f"{loss['expected_shortfall_signed']:.2%}")
    st.caption(f"Expected shortfall is the mean of the worst {loss['es_k']} of {loss['es_n']} daily returns, signed. Historical replay from {result['first'].date()} to {result['last'].date()}; starting weights drift, with entry cost and no later trading. Past outcomes do not predict a future loss limit.")
    st.plotly_chart(px.line(result['daily'].equity,title='Hypothetical buy-and-hold equity; initial wealth 1'),width='stretch')
    st.plotly_chart(px.line(loss['drawdown']*100,title='Drawdown (%)'),width='stretch')
    st.dataframe(_episodes(loss),hide_index=True)
    st.write({'Annualised return':loss['annualised'],'Annualised daily volatility':loss['annual_vol'],
              'Worst daily return':loss['worst_daily'],'Worst complete calendar month':loss['worst_month'],
              'Current drawdown':loss['current_drawdown'],'Longest underwater sessions':loss['longest_underwater_sessions']})
    st.subheader('Return attribution')
    month=monthly_attribution(result)
    st.dataframe(month.reset_index().tail(24),hide_index=True)
    last=month.iloc[-1].drop(labels=['start','end','return_net'])
    st.plotly_chart(px.bar(last.reset_index().rename(columns={'index':'Source',month.index[-1]:'Contribution'}),
                           x='Source',y=last.name,title='Last observed month: contribution to net return'),width='stretch')
    period=result['period_attribution']
    st.write('Period contribution (% of initial wealth):',{s:100*v for s,v in period.items()})
    st.write('Illustrative period P&L (USD):',{s:result['value']*v for s,v in period.items()})
    st.caption('Holding price P&L and entry cost divided by beginning wealth. Daily and monthly contributions reconcile exactly to net equity changes; an incomplete final month is marked by its observed end date.')

def _stress_view(prices,weights,asof):
    st.subheader('Predefined historical stress windows')
    available=prices.loc[:pd.Timestamp(asof)].index
    if available.empty:return
    windows=[('2020 decline','2020-02-19','2020-03-23'),('2022 calendar interval','2022-01-03','2022-12-30')]
    end_year=available[-1].year-1
    windows += [(f'{year} calendar year',f'{year}-01-01',f'{year}-12-31') for year in range(end_year-4,end_year+1)]
    rows=[]
    for label,start,end in windows:
        idx=available[(available>=pd.Timestamp(start))&(available<=pd.Timestamp(end))]
        if len(idx)<2 or idx[-1]<sessions(start,end)[-1]:
            rows.append(dict(Window=label,Status='unavailable: not complete in snapshot'));continue
        try:
            trial=replay(prices,weights,idx[0],idx[-1],bps=10)
            loss=downside(trial['daily'])
            rows.append(dict(Window=label,Status='available: hypothetical buy-and-hold replay',
                             First=str(idx[0].date()),Last=str(idx[-1].date()),Sessions=len(idx),
                             **{'Net return (%)':loss['total']*100,'Maximum drawdown (%)':loss['max_drawdown']*100}))
        except (ValueError,EvaluationError) as exc:
            rows.append(dict(Window=label,Status=f'unavailable: {exc}'))
    st.dataframe(pd.DataFrame(rows),hide_index=True)
    st.caption('Each interval applies today’s specified weights at its first observed close; it does not reconstruct a portfolio selected then. The listed first and last sessions are the actual dates used.')

def portfolio_view(prices,manifest,asof,names,sectors=None):
    weights=editor(prices,names,asof)
    if weights is None:return None
    value=st.number_input('Illustrative portfolio value (USD)',min_value=1.,value=10000.,step=1000.)
    st.caption(f"Snapshot {manifest['snapshot_id']} · as of {asof} · adjusted-close daily returns · historical estimate, not a forecast")
    window=st.selectbox('Risk window (exchange sessions)',[252,126],key='portfolio_window')
    estimator=st.selectbox('Covariance estimator',['Ledoit-Wolf','sample'],key='cov_estimator')
    try:
        r=cached_risk(manifest['snapshot_id'],METHOD_VERSION,str(asof),tuple(sorted(weights.items())),window,estimator,prices)
    except (ValueError,EvaluationError,KeyError) as exc:
        st.warning(f'Risk estimate unavailable: {exc}');return weights
    concentration_summary=concentration(weights,sectors)
    biggest=_risk_table(r).sort_values('Risk share (%)',ascending=False).iloc[0]
    a,b,c=st.columns(3)
    a.metric('Estimated annual volatility',f"{r['volatility']:.1%}")
    b.metric('Largest risk contributor',f"{biggest['Ticker']} · {biggest['Risk share (%)']:.1f}%")
    c.metric('Top-three capital weight',f"{concentration_summary['top_three']:.1%}")
    st.write(f"Historical estimate from {r['n']} shared returns, {r['excluded_dates']} excluded sessions in the {window}-session window ({r['window_start'].date()}–{r['window_end'].date()}). {biggest['Ticker']} contributes {biggest['Risk share (%)']:.1f}% of estimated volatility under {estimator}; this share may be negative for hedging holdings and is not a future guarantee.")
    table=_risk_table(r);st.dataframe(table,hide_index=True)
    display=table.melt(id_vars='Ticker',value_vars=['Capital weight (%)','Risk share (%)'],var_name='Measure',value_name='Percent')
    st.plotly_chart(px.bar(display,y='Ticker',x='Percent',color='Measure',barmode='group',orientation='h',title='Capital allocation and modelled risk share'),width='stretch')
    held=[s for s in weights if s!=CASH]
    st.plotly_chart(px.imshow(returns(prices.loc[:pd.Timestamp(asof),held]).tail(window).corr(),
                               zmin=-1,zmax=1,color_continuous_scale='RdBu_r',title='Selected holdings: daily return correlation'),width='stretch')
    with st.expander('Concentration and estimator/window sensitivity'):
        st.write({'Largest stock':concentration_summary['largest'],'Top three':concentration_summary['top_three'],
                  'Cash':concentration_summary['cash'],'HHI including cash bucket':concentration_summary['hhi'],
                  'Effective holdings by weight':concentration_summary['effective_count'],
                  'Current sector hints (not historical classifications)':concentration_summary['sector_weights']})
        rows=[]
        for n in (126,252):
            for model in ('Ledoit-Wolf','sample'):
                try:
                    t=cached_risk(manifest['snapshot_id'],METHOD_VERSION,str(asof),tuple(sorted(weights.items())),n,model,prices)
                    rows.append(dict(window=n,estimator=model,annual_vol=t['volatility'],common_observations=t['n'],excluded=t['excluded_dates']))
                except (ValueError,EvaluationError,KeyError) as exc:rows.append(dict(window=n,estimator=model,status=str(exc)))
        st.dataframe(pd.DataFrame(rows),hide_index=True)
    if st.checkbox('Show historical replay and downside',value=False):
        try:_loss_view(replay(prices,weights,r['sample_dates'][0],r['sample_dates'][-1],bps=10,value=value))
        except (ValueError,EvaluationError) as exc:st.warning(f'Replay unavailable: {exc}')
    if st.checkbox('Show predefined stress windows',value=False):_stress_view(prices,weights,asof)
    with st.expander('Market sensitivity verification (independent OLS check)'):
        checks=market_checks(prices,[s for s in ['AAPL','NVDA','CVX','XOM','MSFT'] if s in names],asof,126)
        st.dataframe(checks,hide_index=True)
        st.caption('Intercept and slope use common stock/SPY dates. The comparator independently fits least squares. An individual beta does not explain pair residual correlation.')
    return weights

def scenario_view(prices,manifest,asof,names,weights,sectors=None):
    if weights is None:st.warning('Enter a valid current portfolio first.');return
    st.subheader('Hypothetical change')
    action=st.selectbox('Action',['add','remove','replace','reweight'])
    held=[s for s in weights if s!=CASH]; available=[s for s in names if s not in weights]
    if action=='add' and not available:st.warning('No available candidates.');return
    ticker=st.selectbox('Holding to change' if action!='add' else 'Candidate stock',available if action=='add' else held)
    replacement=st.selectbox('Replacement',available) if action=='replace' and available else None
    if action=='replace' and replacement is None:st.warning('No replacement available.');return
    amount=st.number_input('Proposed weight (%)',min_value=0.,max_value=100.,value=10.,step=1.)/100 if action in ('add','reweight') else None
    if action=='add':
        method=st.selectbox('Fund from',['proportional','one_holding','cash'])
        source=st.selectbox('Funding holding',held) if method=='one_holding' else None
    elif action=='remove':method=st.selectbox('Send proceeds to',['proportional','cash']);source=None
    elif action=='reweight':
        method=st.selectbox('Offset weight change against',['cash','one_holding'])
        source=st.selectbox('Offset holding',[s for s in held if s!=ticker]) if method=='one_holding' and len(held)>1 else None
    else:method=None;source=None
    try:
        proposal=change_weights(weights,action,ticker,amount,method,source,replacement)
        proposal=validate_weights(list(proposal.items()),names)
    except (ValueError,AssertionError) as exc:st.warning(f'Change unavailable: {exc}');return
    st.dataframe(pd.DataFrame([{'Ticker':s,'Before (%)':weights.get(s,0)*100,'Proposed (%)':proposal.get(s,0)*100}
                               for s in sorted(set(weights)|set(proposal))]),hide_index=True)
    window=st.selectbox('Common risk window',[252,126],key='compare_window')
    estimator=st.selectbox('Covariance',['Ledoit-Wolf','sample'],key='compare_estimator')
    bps=st.selectbox('Cost per traded notional (basis points)',[10,5,25])
    value=st.number_input('Illustrative portfolio value for trade amounts (USD)',min_value=1.,value=10000.,key='scenario_value')
    try:
        result=cached_compare(manifest['snapshot_id'],METHOD_VERSION,str(asof),tuple(sorted(weights.items())),
                              tuple(sorted(proposal.items())),window,estimator,bps,value,prices)
    except (ValueError,EvaluationError,KeyError) as exc:st.warning(f'Comparison unavailable: {exc}');return
    st.caption(f"Same snapshot and {result['before']['n']} common complete return observations for both portfolios; {result['before']['excluded_dates']} of {window} sessions excluded. Historical replays start and end on the same dates.")
    st.dataframe(_metric_table(result),hide_index=True)
    if sectors:
        old_groups=concentration(weights,sectors)['sector_weights']
        new_groups=concentration(proposal,sectors)['sector_weights']
        st.caption('Sector hints are current and approximate, not verified historical classifications.')
        st.dataframe(pd.DataFrame([{'Sector hint':s,'Before (%)':old_groups.get(s,0)*100,
                                   'Proposed (%)':new_groups.get(s,0)*100,
                                   'Change (percentage points)':(new_groups.get(s,0)-old_groups.get(s,0))*100}
                                  for s in sorted(set(old_groups)|set(new_groups))]),hide_index=True)
    old=_risk_table(result['before']).rename(columns={'Risk share (%)':'Before risk share (%)'})
    new=_risk_table(result['after']).rename(columns={'Risk share (%)':'Proposed risk share (%)'})
    st.dataframe(old[['Ticker','Before risk share (%)']].merge(new[['Ticker','Proposed risk share (%)']],on='Ticker'),hide_index=True)
    t=result['trades'];st.write({'Estimated purchases (USD)':t['buys'],'Estimated sales (USD)':t['sells'],
                                'Estimated cost (USD)':t['cost'],'Total traded/pretrade wealth':t['gross_turnover'],
                                'Half absolute stock-weight change':t['half_l1']})
    delta=100*(result['after']['volatility']-result['before']['volatility'])
    st.write(f"Hypothetical scenario: estimated annual volatility changes by {delta:+.2f} percentage points and historical replay drawdown by {100*(result['after_downside']['max_drawdown']-result['before_downside']['max_drawdown']):+.2f} percentage points. The proposed one-time trade costs about USD {t['cost']:.2f} at {bps} basis points per purchase and sale dollar. These estimates are conditional on this sample and chosen weights.")
    st.plotly_chart(px.line(pd.DataFrame({'Before':result['before_replay']['daily'].equity,
                                          'Proposed':result['after_replay']['daily'].equity}),title='Same-date historical replay, no later rebalance; excludes proposed trade cost'),width='stretch')
    with st.expander('Sector hints and downside episodes'):
        st.write('Current sector labels are approximate; no historical sector inference.')
        st.dataframe(_episodes(result['before_downside']),hide_index=True)
        st.dataframe(_episodes(result['after_downside']),hide_index=True)
