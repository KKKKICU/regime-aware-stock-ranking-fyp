"""Optional, read-only evidence workspace. Does not select the application's model."""
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from .evidence_catalog import load_catalog, resource_bytes, comparison_frame, curve_frame
from .product_ui import table, chart
from .research_labels import (RETURN_QUALIFICATION,E2_QUALIFICATION,ARCHIVE_QUALIFICATION,
    strategy_label,display_frame,has_proxy)


def open_library():
    st.session_state['evidence_workspace']=True


def close_library():
    st.session_state['evidence_workspace']=False


def entry_button():
    st.button('Browse saved research studies',on_click=open_library,key='research_library_entry')


def checked_table(root,study,descriptor):
    try:
        return comparison_frame(root,study,descriptor)
    except (OSError,ValueError,KeyError) as exc:
        st.warning(f'Evidence unavailable — {exc}. No substitute is shown.')
        return None


def render(root):
    st.sidebar.button('Return to portfolio workspace',on_click=close_library,width='stretch')
    st.sidebar.caption('Study selection here does not change the portfolio workspace.')
    st.title('Research evidence library')
    st.caption('Saved exploratory studies · no live trading · no prospective outcomes')
    try:
        catalog=load_catalog(root)
    except (OSError,ValueError,KeyError) as exc:
        st.error(f'Evidence inventory could not be verified: {exc}. Portfolio workspace remains available.');return
    studies={s['id']:s for s in catalog['studies']}
    options=list(studies)
    if st.session_state.get('evidence_study') not in options:st.session_state['evidence_study']='PHASE6C'
    sid=st.selectbox('Saved research study',options,format_func=lambda k:studies[k]['title'],key='evidence_study')
    s=studies[sid]
    st.subheader(s['title'])
    st.write(s['summary'])
    # These must precede results, including on small screens.
    st.write('**Universe:** '+s['universe'])
    st.write('**Saved period:** '+s['period'])
    st.write('**Return basis:** '+s['return_basis'])
    st.warning('Conditional research evidence. Numerical agreement and complete ledgers do not establish economically valid returns or predictive skill.')
    axes={'numerical':'Numerical evidence','ranking':'Economic ranking evaluation','ledger':'Portfolio completeness','economic':'Economic return validation','scope':'Research scope','prospective':'Prospective outcomes'}
    table(pd.DataFrame({'Evidence axis':list(axes.values()),'Recorded assessment':[s['assessment'][k] for k in axes]}))
    for limitation in s['limitations']:st.caption('Limitation: '+limitation)
    results,risk,sources=st.tabs(['Results & comparisons','Risk & explanations','Sources & reproduction'])
    frames=[]
    with results:
        st.caption('Matched portfolio tables enforce one study, market, scope, period and cost. Archive/source tables retain their original scope and are labelled separately.')
        if not s['comparisons']:st.info('No saved comparison table is registered. See source reports.')
        for i,d in enumerate(s['comparisons']):
            st.subheader(d['label'])
            q=checked_table(root,s,d)
            if q is None:continue
            if q.empty:st.info('No rows in this declared scope.');continue
            if has_proxy(q):st.info(E2_QUALIFICATION)
            if d['kind']=='portfolio':
                contexts=q.comparison_context.drop_duplicates().tolist()
                default_scope=next((j for j,c in enumerate(contexts) if ' · 10 bps · ' in c),0)
                context=st.selectbox('Comparison scope',contexts,index=default_scope,key=f'evidence_scope_{sid}_{i}',help='A scope fixes market, cohort, period, fee and return convention.')
                selected=q.loc[q.comparison_context.eq(context)].copy();frames.append(selected)
                blocked=selected.status.ne('COMPLETE').sum()
                st.caption(f'{len(selected)} saved scenarios · {blocked} incomplete / blocked. Missing full-period metrics remain blank. Values are stored-unit calculations.')
                cols=[c for c in ['name','calculation_status','start','end','bps','total','cagr','annual_vol','max_drawdown','rank_ic','ndcg10','total_cost','sum_gross_turnover','mean_target_hhi','mean_max_weight','mean_equity_exposure','error'] if c in selected]
                formats={c:'{:.2%}' for c in ['total','cagr','annual_vol','max_drawdown','mean_equity_exposure','mean_max_weight'] if c in cols}
                formats.update({c:'{:.4f}' for c in ['rank_ic','ndcg10','total_cost','sum_gross_turnover','mean_target_hhi'] if c in cols})
                table(display_frame(selected[cols]),{k:v.format for k,v in formats.items()})
                st.caption('total = cumulative return; annual_vol = annualised volatility; max_drawdown = worst peak-to-trough loss. total_cost is wealth units, not an annual fee; turnover is gross traded notional / wealth. HHI measures concentration.')
            else:
                st.info(ARCHIVE_QUALIFICATION)
                if any(c in q for c in ('total','cagr','terminal_wealth')):st.caption(RETURN_QUALIFICATION)
                if sid=='PHASE6C':st.info('Score-order agreement measures reproducibility, not prediction accuracy. No future outcome was evaluated.')
                if sid=='RQ3':st.info('Agreement and stability are not calibrated probabilities of investment success. Negative and mixed findings are retained.')
                if sid=='PIT-DEFAULT':st.info('This original summary omits failed-path rows. Inspect the stage execution table below and the existing portfolio workspace; it is not a complete ranking leaderboard.')
                st.dataframe(display_frame(q.head(200)),hide_index=True,width='stretch')
                st.caption(f'{len(q)} saved rows; first {min(200,len(q))} displayed. Download the complete source below.')
        if sid=='PROSPECTIVE':st.info('No timestamped prospective decision packet, trade or realised outcome is registered.')
    with risk:
        st.write('**Models / controls:** '+', '.join(s['models']))
        st.caption('Stock-level reasons and saved decision weights remain available in the existing Stocks and Portfolio pages. No synthetic SHAP or confidence scores have been added.')
        if frames:
            q=pd.concat(frames).drop_duplicates('scenario_key')
            keys=q.scenario_key.tolist()
            key=st.selectbox('Saved portfolio path',keys,format_func=lambda k:strategy_label(q.set_index('scenario_key').loc[k,'name']),key=f'evidence_path_{sid}')
            row=q.set_index('scenario_key').loc[key]
            descriptor=s.get('curves',{}).get(key)
            try:curve=curve_frame(root,s,key)
            except (OSError,ValueError,KeyError) as exc:st.warning(f'Wealth path unavailable — {exc}. No substitute is shown.');curve=None
            if curve is None:st.info('No unambiguous saved daily ledger is linked to this scenario. See the source report; no curve is reconstructed or borrowed.')
            else:
                prefix=bool(descriptor.get('prefix'))
                if prefix:st.warning('INCOMPLETE PATH: observations stop at the last saved valid valuation. This is not full-period performance; no missing exit or later wealth is filled.')
                st.caption(f"Actual saved observations: {curve.index.min().date()} → {curve.index.max().date()} · {len(curve)} sessions · {row.bps:g} bps · {strategy_label(row['name'])}")
                chart(go.Figure(go.Scatter(x=curve.index,y=curve.equity,name='Stored-unit wealth',mode='lines')),ytitle='Wealth from initial 1')
                chart(go.Figure(go.Scatter(x=curve.index,y=curve.display_drawdown,name='Drawdown',mode='lines')),ytitle='Drawdown (fraction)',height=260)
                contributions=[c for c in curve if c.startswith('contrib_') and c not in ('contrib_COST','contrib_CASH')]
                if contributions:
                    # Saved ledger attribution is additive wealth P&L, not sum of stock returns.
                    from .lseg import attribution_from_ledger
                    try:
                        attribution,concentration=attribution_from_ledger(curve)
                        totals=attribution.drop(index=['COST','CASH'],errors='ignore').wealth_contribution
                    except (AssertionError,ValueError) as exc:
                        st.warning('Saved contribution reconciliation failed; attribution is withheld.')
                        totals=pd.Series(dtype=float)
                    st.write('**Saved security contributions**')
                    st.caption('Additive stored-unit profit/loss from the saved ledger, including only this path. Ex-post attribution is not a rule for predicting winners.')
                    visible=pd.concat([totals.head(10),totals.tail(5)]).loc[lambda x:~x.index.duplicated()]
                    st.caption('Largest ten and smallest five security contributions; all contributions remain in the downloaded ledger.')
                    table(pd.DataFrame({'Security':list(visible.index),'Wealth contribution':visible.values}),{'Wealth contribution':'{:.4f}'.format})
                st.download_button('Download this saved ledger',resource_bytes(root,descriptor),file_name=sid+'_'+descriptor['path'].split('/')[-1],key=f'evidence_curve_{sid}')
        else:st.info('This entry is a diagnostic or source assessment, not a complete portfolio experiment. Its saved tables and reports provide the available explanations.')
        st.write('**Interpretation:** lower drawdown alone does not establish a better strategy. Compare returns, missed recoveries, exposure, costs and concentration on matched dates. Model agreement does not establish a probability of profit.')
    with sources:
        st.code(f"Study {sid}\nSource revision {s['source_commit']}\n{s['source_commit_basis']}",language=None)
        st.write('**Input / artifact versions**')
        for version in s['data_versions']:st.code(version,language=None)
        st.write('**Recorded experiment conventions**')
        for name,value in s['assumptions'].items():st.write(f'**{name.capitalize()}:** {value}')
        for i,d in enumerate(s['resources']+s['comparisons']):
            with st.expander(d['label']):
                st.code(d['path']+'\nSHA256 '+d['sha256'],language=None)
                try:content=resource_bytes(root,d)
                except (OSError,ValueError) as exc:st.warning(f'Evidence unavailable — {exc}');continue
                st.download_button('Download '+d['label'],content,file_name=d['path'].split('/')[-1],key=f'evidence_download_{sid}_{i}')
                if d['kind']=='table':
                    try:st.dataframe(pd.read_csv(__import__('io').BytesIO(content)).head(200),hide_index=True,width='stretch')
                    except (ValueError,pd.errors.ParserError) as exc:st.warning(str(exc))
                elif d['path'].endswith('.json'):
                    try:st.json(json.loads(content),expanded=False)
                    except ValueError:st.warning('Saved JSON could not be decoded.')
                elif d['path'].endswith('.md'):st.text(content.decode('utf-8')[:24000])
        st.caption('Downloads are verified against the inventory on every rerun. Missing or changed resources are not replaced. Source commits identify report revisions; run manifests retain execution provenance where available.')
