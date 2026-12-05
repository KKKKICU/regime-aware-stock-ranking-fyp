"""Independent verification and interpretation for an executed LSEG price study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from .data import ROOT,load,_digest
from .lseg import verify_snapshot,Membership,attribution_from_ledger,dump
from .research import reconcile,COMPACT
from .engine import _features_one,metrics
from .ui_data import runs_for_snapshot


def verify_and_report(run):
    run=Path(run).resolve();meta=json.loads((run/'manifest.json').read_text())
    snapshot=ROOT/'data/lseg/snapshots'/meta['dataset_id'];verify_snapshot(snapshot)
    for name,sha in meta['artifacts_sha256'].items():
        if _digest(run/name)!=sha:raise ValueError('Artifact hash mismatch: '+name)
    out=ROOT/'reports/pit'/('verified_'+run.name)
    if out.exists():
        from datetime import datetime,timezone
        out=out.with_name(out.name+'_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True)
    p=pd.read_csv(run/'price_close_panel.csv.gz',index_col=0,parse_dates=True)
    events=pd.read_csv(snapshot/'membership_events.csv',parse_dates=['date'])
    checks={};features=[];cost_checks=0;before_join=[];after_leave=[];fits=0
    for market in ['sp500','ndx']:
        folder=run/market
        intervals=pd.read_csv(folder/'observed_membership_intervals.csv',parse_dates=['join','leave'])
        m=Membership(intervals,intervals['join'].min(),'2026-10-01')
        schedule=json.loads((folder/'schedule.json').read_text())
        initial=m.members(m.start);ee=events[events.market==market]
        for d in schedule:
            date=pd.Timestamp(d['decision']);eligible=set(d['eligible'])
            if not eligible<=m.members(date):raise ValueError('Eligible outside interval')
            for s in eligible:
                earlier=ee[(ee.ric==s)&(ee.date<=date)].sort_values(['date','change'])
                if len(earlier) and earlier.iloc[-1]['change']=='Leaver':after_leave.append(dict(market=market,date=str(date),ric=s))
                joins=ee[(ee.ric==s)&(ee.change=='Joiner')]
                if s not in initial and len(joins) and date<joins.date.min():before_join.append(dict(market=market,date=str(date),ric=s))
        panel=pd.read_csv(folder/'monthly_feature_panel.csv.gz',parse_dates=['decision'])
        for date in [panel.decision.min(),panel.decision.unique()[len(panel.decision.unique())//2],panel.decision.max()]:
            g=panel[panel.decision==date].sort_values('ticker')
            for row in g.iloc[[0,len(g)//2,-1]].itertuples():
                one=_features_one(p.loc[:date],p.loc[:date,'.SPX'],row.ticker)
                error=max(abs(getattr(row,k)-one[k]) for k in COMPACT)
                if error>1e-10:raise ValueError('Independent feature mismatch')
                features.append(dict(market=market,date=str(date),ric=row.ticker,max_error=error))
        for dest in folder.iterdir():
            if not dest.is_dir():continue
            for file in dest.glob('*_daily.csv'):
                key=file.name.removesuffix('_daily.csv');bps=int(key.rsplit('_',1)[1].removesuffix('bps'))
                daily=pd.read_csv(file,index_col=0,parse_dates=True);trades=pd.read_csv(dest/(key+'_trades.csv'),parse_dates=['decision','date'])
                checks[f'{market}/{dest.name}/{key}']=reconcile(p,daily,trades,bps)
                for t in trades.itertuples():
                    if not (set(json.loads(t.target_weights))-{'CASH','.SPX','.NDX'})<=m.members(t.decision):raise ValueError('Nonmember allocation')
                if key.startswith('spy_'):
                    expected=p.at[daily.index[-1],'.SPX']/p.at[daily.index[0],'.SPX']/(1+bps/10000)
                    if abs(expected-daily.equity.iloc[-1])>1e-10:raise ValueError('Benchmark endpoint mismatch')
            for file in dest.glob('*_0bps_daily.csv'):
                prefix=file.name.removesuffix('_0bps_daily.csv')
                wealth=[pd.read_csv(dest/f'{prefix}_{bps}bps_daily.csv').equity.iloc[-1] for bps in [0,5,10,25]]
                if not all(a>=b-1e-10 for a,b in zip(wealth,wealth[1:])):raise ValueError('Cost monotonicity failure')
                cost_checks+=1
            fits_file=dest/'fits.json'
            if fits_file.exists():fits+=len(json.loads(fits_file.read_text()))
    if before_join or after_leave:raise ValueError('Source event boundary violation')
    report=dict(source_artifact_hashes='PASS',raw_processed_hashes='PASS',ledgers=len(checks),
        max_wealth_error=max(x['max_wealth_error'] for x in checks.values()),cost_monotonicity_cases=cost_checks,
        before_reported_join=before_join,after_reported_leave=after_leave,independent_feature_samples=features,
        saved_fits_with_reproduction_checks=fits,
        limitation='Boundary checks cover supplied events; they cannot certify absent events or provisional identity corrections')
    dump(out/'verification.json',report)
    _,old=load();old_runs=runs_for_snapshot(ROOT,old)
    d=pd.read_csv(old_runs['lambdamart']['path']/'lambdamart_10bps_daily.csv',index_col=0,parse_dates=True)
    old_attr,old_concentration=attribution_from_ledger(d);old_attr.to_csv(out/'old_full_lambdamart_attribution.csv');dump(out/'old_full_lambdamart_concentration.json',old_concentration)
    comparison=pd.read_csv(run/'comparison.csv')
    lines=['# Historical-universe price-return study','',f'Run: `{run.relative_to(ROOT)}`. Dataset: `{meta["dataset_id"]}`.',
        '', '## Interpretation first',
        'The supplied historical universe materially weakens the completed linear-model results. A full-period LambdaMART return is unavailable: its selected portfolios encounter missing exit prices. Training and predictions executed, but these failed ledgers cannot establish that the old advantage survives.',
        'This is an explicitly authorized price-return study. Dividends are omitted; split/corporate-action conventions are unverified. The original study uses adjusted total-return prices and a different opportunity set and training history. The comparison is descriptive, not a universe-only causal estimate.',
        '', '## S&P 500 and Nasdaq-100 results',
        '10 bps per traded stock dollar, initial wealth 1, final mark-to-market without liquidation. Model comparison windows: S&P 2023-02-01–2026-02-02; Nasdaq 2024-02-01–2026-02-02. The later starts preserve the 60 purged training + 12 validation month requirement.',
        '', '| Market | Strategy | Terminal wealth | CAGR | Volatility | Drawdown |','|---|---|---:|---:|---:|---:|']
    prefixes=['spy_10bps','universe_10bps','momentum_10bps','heuristic_10bps','fixed_10bps','adaptive_10bps','lambdamart_10bps','allocation_minimum_variance_10bps','exposure_target15_10bps']
    for market in ['sp500','ndx']:
        c=comparison[(comparison.dataset==market)&(comparison.stage!='baselines_full')]
        for prefix in prefixes:
            g=c[c.strategy==prefix]
            if g.empty:lines.append(f'| {market} | {prefix} | INCOMPLETE | — | — | — |')
            else:
                row=g.iloc[0];lines.append(f'| {market} | {prefix} | {row.terminal_wealth:.6f} | {row.cagr:.2%} | {row.annual_vol:.2%} | {row.max_drawdown:.2%} |')
    native=pd.read_csv(run/'ndx/ndx_10bps_daily.csv',index_col=0,parse_dates=True);nm=metrics(native)
    lines+=['',f'Native Nasdaq-100 price-index comparator: wealth {native.equity.iloc[-1]:.6f}, CAGR {nm["cagr"]:.2%}, volatility {nm["annual_vol"]:.2%}, drawdown {nm["max_drawdown"]:.2%}. The common SPX proxy is retained for features and excess-return targets; .NDX is an additional evaluation comparator. Index comparators assume the same entry cost, and are not literal investable ETF total returns.',
        '', '## Matched-period old results',
        'Old saved wealth paths are rebased over matching calendars, retaining their previously incurred trades; no new initial entry cost is invented. Old models retain their larger pre-2015 training history.',
        '', '| Matched window | Old strategy | Wealth | CAGR |','|---|---|---:|---:|']
    for market in ['sp500','ndx']:
        c=comparison[(comparison.dataset==f'old_fixed_sample_matched_{market}') & (comparison.stage.isin(['elastic','lambdamart']))].drop_duplicates('strategy')
        for row in c.itertuples():lines.append(f'| {market} | {row.strategy} | {row.terminal_wealth:.6f} | {row.cagr:.2%} |')
    lines+=['', '## Incomplete portfolios and LambdaMART investigation']
    for market in ['sp500','ndx']:
        for file in sorted((run/market).glob('*/portfolio_failures.json')):
            for failure in json.loads(file.read_text()):
                if failure['bps']==10:lines.append(f'- {market}/{file.parent.name}/{failure["strategy"]}: {failure["error"]}. No price fill or hypothetical recovery applied.')
        diag=pd.read_csv(run/market/'lambdamart/ranking_diagnostics.csv');g=diag[diag.model=='lambdamart']
        lines.append(f'- {market} LambdaMART average Rank IC {g.rank_ic.mean():.4f}, NDCG@10 {g.ndcg10.mean():.4f}. Diagnostics omit unobserved outcomes and do not replace a complete portfolio ledger.')
    lines += ['S&P LambdaMART selected SBNY.OQ^C23 at rank 4 on 2023-02-28; Nasdaq selected SPLK.OQ^C24 at rank 5 on 2024-02-29. Supplied action records provide no usable settlement for these failures. No conclusion that LambdaMART remains strong is justified.',
        '', '## Is performance concentrated?',
        f'Original 2018–2026 fixed-sample LambdaMART: {old_concentration["positive_contributors"]} positive and {old_concentration["negative_contributors"]} negative contributors. Top stock contributes {old_concentration["top_one_share_positive_profit"]:.2%} and top five {old_concentration["top_five_share_positive_profit"]:.2%} of positive additive wealth profit.',
        'Attribution includes costs and reconciles to terminal wealth minus one. This is contribution concentration along the realized path, not a rerun that excludes the winners.']
    for market in ['sp500','ndx']:
        for stage,prefix in [('elastic','adaptive'),('baselines_matched','momentum')]:
            f=run/market/stage/f'{prefix}_10bps_concentration.json'
            if f.exists():
                a=json.loads(f.read_text());lines.append(f'- {market} {prefix}: {a["positive_contributors"]} positive contributors; top one {a["top_one_share_positive_profit"]:.2%}, top five {a["top_five_share_positive_profit"]:.2%} of positive profit. See per-stock attribution CSVs.')
    lines+=['', '## Data reconstruction and limitations',
        '- Seven raw workbooks are copied and content hashed. Normalized staging retains file/sheet/row/block provenance. Actual formula SDate/EDate defines extraction range; sheet-year labels are not trusted.',
        '- Membership begins at 2015-12-31 for S&P and 2016-12-31 for Nasdaq. The Nasdaq 2015 export is NULL. Intervals are [join, leave); checkpoint updates apply on the observation date only. Every predecessor correction and checkpoint change is logged. Missing events between checkpoints remain uncertain.',
        '- Strict raw reconstruction found 21 S&P and 10 Nasdaq issues. Several snapshot RICs refer to successors or exchange aliases. Corrected observed-history membership is provisional, not certified complete. Permanent IDs and effective-dated identities remain unavailable.',
        '- S&P reference export covers only 380 identities, despite 764 membership RICs. Nasdaq contains 212 identities. S&P sector data is absent; Nasdaq sector labels lack observation dates and are not used as PIT features or constraints.',
        '- Stock price rows: 2,133,910 S&P and 577,218 Nasdaq. Out-of-query-range observations: 215,441 and 55,700, mostly repeated stale dates; they are excluded rather than assigned fabricated contemporary dates. Same-key duplicates collapse only when close values agree; invalid keys are quarantined.',
        '- All 5,877 requested benchmark total-return values are NULL. Only price-index levels are used. Liquidity remains omitted. No dividends, spin-off distributions, merger proceeds or delisting recoveries were invented.',
        '- Monthly model panels have 59,529 S&P rows (103 missing targets) and 10,988 Nasdaq rows (17 missing targets). Missing outcomes are not used to screen future predictions, but their absence can bias supervised fitting and reported ranking diagnostics.',
        '- Price availability, membership, feature completeness, ranking eligibility and observed execution availability are separate saved columns. A valid close alone cannot certify an executable trade, suspension state or market capacity.',
        '- Price return extremes are retained and inventoried. The original 2018 model start cannot be reproduced with these 2015-onward prices and later membership anchors. Historical research was already inspected; there is no untouched prospective holdout.',
        '', '## Verification',f'{len(checks)} stage portfolio ledgers independently reconciled here (plus four native Nasdaq cost scenarios in the run verification); maximum wealth error {report["max_wealth_error"]:.3g}. {cost_checks} cost-monotonicity cases passed; {fits} fitted models have saved reproduction checks. Eighteen independent feature samples reproduce the original formulas. No candidate appears before its reported first join (unless present in the anchor) or after a reported leave without re-entry.',
        'These checks establish internal consistency relative to supplied records, not completeness of events that the export omits.',
        '', '## Next justified action',
        'Resolve the missing exit valuations and absent membership/identity transitions before claiming full-universe performance or comparing LambdaMART wealth. Keep the completed price-return results and failed runs; do not retune models because results weakened.',
        '', '## Reproduction',
        'From the repository root:', '```sh',
        '.venv/bin/python research.py lseg-price --source /Users/shihongwong/Downloads/data',
        '.venv/bin/python research.py lseg-report --run artifacts/lseg_runs/<new_run_id>',
        '.venv/bin/python -m unittest discover -s tests -v',
        '.venv/bin/python -m streamlit run app.py', '```']
    (out/'REPORT.md').write_text('\n'.join(lines)+'\n');print(out,flush=True);return out
