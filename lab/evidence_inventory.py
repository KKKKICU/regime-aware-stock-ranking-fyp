"""Build a reviewed presentation catalog from existing saved studies. Never fit/replay."""
from pathlib import Path
import json,subprocess
import pandas as pd
from .evidence_catalog import digest,scenario_key,comparison_frame,validate_catalog
from .lambdamart_paths import write
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/phase7a'
PIT='artifacts/lseg_runs/20261008T045750866811Z'
P2='artifacts/phase2/20261108T123253044687Z'
P3='artifacts/phase3/20261108T135314297444Z'
P4='artifacts/phase4/20261109T084436281497Z'
P5='artifacts/phase5/20261111T094838716260Z'
FI='artifacts/financial_information/20261112T052330989321Z'
FOLLOW='artifacts/reliability_followup/20261112T073324916000Z'


def asset(path,label,kind='document',**kw):
    p=ROOT/path
    if not p.is_file():raise FileNotFoundError(path)
    return dict(path=path,label=label,kind=kind,sha256=digest(p),**kw)


def commit_for(path):
    value=subprocess.check_output(['git','log','-1','--format=%H','--',path],cwd=ROOT,text=True).strip()
    if not value:raise ValueError('No committed source history: '+path)
    return value


def entry(sid,title,report,universe,models,category='Portfolio research',run=None,comparisons=(),resources=(),limitations=(),period='2023-11-01 → 2026-10-01',data=None,summary='',ledger='Saved complete scenarios',basis='LSEG PriceClose + explicit events; not certified total return',numeric='Reconciled'):
    if run and (ROOT/run/'manifest.json').is_file():
        state=json.loads((ROOT/run/'manifest.json').read_text()).get('status','')
        if state=='FAILED':raise ValueError('Failed run cannot represent completed study: '+run)
    docs=[asset(report,'Research report')]
    docs += [asset(p,label,k) for p,label,k in resources]
    if run:
        for filename,label in [('manifest.json','Saved run manifest'),('registration.json','Saved configuration and source registration'),('execution_manifest.json','Execution and source hashes'),('frozen_hashes.json','Frozen input hashes')]:
            if (ROOT/run/filename).is_file() and not any(d['path']==run+'/'+filename for d in docs):docs.append(asset(run+'/'+filename,label,'json'))
    study=dict(id=sid,title=title,category=category,source_commit=commit_for(report),source_commit_basis='Last committed revision of primary report;execution parent retained in run manifest',universe=universe,models=list(models),period=period,declared_calendar=period,data_versions=list(data or [run or PIT]),return_basis=basis,certified_total_return=False,summary=summary or title,
        assumptions={'selection':'Top 10 unless explicitly varied in saved register','schedule':'Monthly decisions;next XNYS session close unless the saved experiment declares a schedule variant','costs':'Actual traded-notional basis points;select saved scenario','weighting':'Equal target weights unless allocation/exposure is the declared experimental variable','cash':'Zero-yield cash in stock studies;separate ETF experiments retain their own conventions','confirmation':'Previously inspected historical dates;no untouched/prospective confirmation'},
        assessment=dict(numerical=numeric,ranking='Blocked' if category=='Portfolio research' else 'Not evaluated',ledger=ledger,economic='Blocked' if category=='Portfolio research' else 'Not evaluated',scope='Restricted exploratory' if 'cohort' in universe.lower() or 'sample' in universe.lower() else 'Exploratory' if category=='Portfolio research' else 'Data / numerical verification',prospective='Not started; no outcomes'),
        limitations=list(limitations) or ['Observed membership and security/adjustment conventions remain conditional.','Reconciliation and software tests do not establish predictive skill.'],resources=docs,comparisons=[],curves={})
    for p,label,kind,filters in comparisons:study['comparisons'].append(asset(p,label,kind,filters=filters))
    return study


def bind_curves(study,base):
    if not base:return
    basepath=ROOT/base
    for descriptor in study['comparisons']:
        if descriptor['kind']!='portfolio':continue
        q=comparison_frame(ROOT,study,descriptor)
        for r in q.to_dict('records'):
            prefix='' if r['status']=='COMPLETE' else 'prefix_';name=r['name'];bps=int(r['bps']);m=str(r['market']);scope=str(r['scope']);filename=f'{prefix}{bps}bps_daily.csv'
            choices=[basepath/m/name/filename,basepath/m/'portfolios'/name/filename,basepath/m/scope/name/filename]
            found={p for p in choices if p.is_file()}
            if len(found)==1:
                p=next(iter(found));study['curves'][r['scenario_key']]=asset(str(p.relative_to(ROOT)),'Saved wealth observations','curve',prefix=r['status']!='COMPLETE')


def build():
    studies=[]
    add=lambda s,base=None:(bind_curves(s,base),studies.append(s))
    add(entry('PIT-DEFAULT','Historical universe · existing application study','reports/pit/verified_20261008T045750866811Z_20261008T092325143539Z/REPORT.md','S&P 500 / Nasdaq-100 · observed historical membership',['Momentum','Heuristic','Elastic Net fixed/adaptive','LambdaMART','Minimum variance','Exposure adaptation'],run=PIT,comparisons=[(PIT+'/comparison.csv','Original saved comparisons; completion in stage table','diagnostic',{})],resources=[(PIT+'/stage_status.csv','Stage execution and blockers','table')],period='Original saved study calendar;see market configuration',summary='The current historical app pointer is preserved. Later studies do not replace it.',ledger='Complete scenarios and incomplete prefixes'))
    from .data import load
    from .ui_data import runs_for_snapshot
    _,legacy_manifest=load()
    legacy_runs=runs_for_snapshot(ROOT,legacy_manifest)
    legacy_tables=[]
    for stage,r in legacy_runs.items():
        metrics=r['path']/'metrics.csv'
        if metrics.exists():legacy_tables.append((str(metrics.relative_to(ROOT)),stage+' · original saved metrics (own calendar)','diagnostic',{}))
    add(entry('LEGACY-FIXED','Legacy fixed sample · preserved exploratory study','artifacts/runs/20261003T130726825367Z_report/REPORT.md','40 retrospectively selected survivor stocks + SPY',['Momentum','Heuristic','Elastic Net fixed/adaptive','LambdaMART','Minimum variance','Volatility target'],comparisons=legacy_tables,resources=[('reports/methodology/lambdamart_report_vs_code_audit.md','Approved report versus implementation','document')],category='Data & verification',period='2011–2026 baselines;2018–2026 learners;use original workspace for matched calendars',data=['data/snapshots/'+legacy_manifest['snapshot_id']]+[str(r['path'].relative_to(ROOT)) for r in legacy_runs.values()],basis='Yahoo adjusted-price research units;not a certified economic total-return series',summary='Survivor-sample results are archived separately from LSEG PIT studies. Tables have different calendars and are not a pooled comparison.',ledger='Saved complete scenarios',numeric='Reconciled'))
    for sid,folder,title in [('SIX-CANDIDATES','six_candidates','Six frozen candidate configurations'),('LEARNED-DOWNSIDE','learned_downside','Learned downside and individual-feature diagnostics'),('PORTFOLIO-PAYOFF','portfolio_payoff','Portfolio payoff versus missed upside')]:
        add(entry(sid,title,'reports/'+folder+'/RESULTS.md','PIT observed universes · each registered scope retained',['Frozen controls','Bounded saved experimental variants'],comparisons=[('reports/'+folder+'/comparison.csv','Saved comparisons with original scope and calendar','portfolio' if folder=='six_candidates' else 'diagnostic',{})],resources=[('reports/'+folder+'/PLAN.md','Predeclared conditions','document'),('reports/'+folder+'/REPRODUCIBILITY.json','Reproduction record','json')],period='Scope-specific historical calendars;actual dates shown per comparison',summary='Archived precursor research;previously inspected dates remain exploratory. No model is promoted.'))
    op='artifacts/operational_research/20261027T043105271005Z'
    add(entry('DAILY-RESEARCH','Daily observation · schedules and trajectory research',op+'/registration.json','Historical Nasdaq observations;no live feed',['Frozen LambdaMART','Momentum','Daily alerts','Descriptive trajectories'],run=op,category='Data & verification',comparisons=[(op+'/schedule_results.csv','Saved schedule scenarios','diagnostic',{}),(op+'/price_alerts.csv','Historical price-drop observations','diagnostic',{}),(op+'/trajectories.csv','Descriptive trailing trajectories','diagnostic',{})],resources=[(op+'/investigated_alerts.csv','Recorded explanations and evidence','table'),(op+'/execution_summary.json','Executed historical scope','json')],period='Archived historical observation dates;not daily live monitoring',summary='Alerts support investigation;news hypotheses are not demonstrated causes. Observation schedule and portfolio schedule are separate.',ledger='Complete scenarios and incomplete prefixes'))
    # Campaign register exposes all configuration/failure rows without treating them as a return leaderboard.
    add(entry('EXPERIMENT-LAB','Initial experimentation lab · configuration register','reports/experiments/FINAL_EXPERIMENTAL_INSIGHTS.md','S&P 500 / Nasdaq-100 historical samples',['Signals','Feature subsets','LambdaMART variants','Allocation/exposure controls'],category='Data & verification',run='artifacts/experiment_lab/20261016T162232871937Z',comparisons=[('reports/experiments/EXPERIMENT_REGISTER.csv','All registered configurations and failures','register',{})],resources=[('reports/experiments/EXPERIMENT_PLAN.md','Registered plan','document')],summary='80 registered entries are configurations,not stocks;fits and fee cases are not independent discoveries.',ledger='Complete scenarios and incomplete prefixes'))
    add(entry('PHASE2','Phase 2 · fixed learner comparison','reports/phase2/RESULTS.md','Broader observed PIT S&P 500 / Nasdaq-100 universe',['Momentum','Multi-momentum','Ridge','Logistic regression','Random forest','MLP','Frozen LambdaMART reference'],run=P2,comparisons=[(P2+'/comparison.csv','Saved model and baseline comparisons','portfolio',{})],resources=[(P2+'/registered_plan.md','Registered plan','document'),(P2+'/review_verification.json','Numerical/ledger verification','json')],summary='Fixed learner definitions on a common historical calendar. The LambdaMART reference differs from the five-grade financial pilot.'),P2)
    add(entry('PHASE3','Phase 3 · signals,allocation and exposure','reports/phase3/RESULTS.md','Broader observed PIT S&P 500 / Nasdaq-100 universe',['Momentum/Ridge/LambdaMART controls','Additional signals','Downside sizing','Market filters'],run=P3,comparisons=[('reports/phase3/comparison.csv','Saved primary experiments','portfolio',{})],resources=[(P3+'/registered_plan.md','Registered hypotheses','document'),('reports/phase3/REPRODUCIBILITY.json','Primary and follow-up source paths','json')],limitations=['Later Phase4 mathematics qualifies the E2 downside surrogate;do not present the earlier surrogate as exact semivariance.','Returns remain PriceClose/event and exploratory.'],summary='Keep selection,weighting and market exposure effects separate.'),P3)
    add(entry('PHASE4','Phase 4 · risk validation and defensive allocation','reports/phase4/RESULTS.md','Stock-universe studies;separate ETF-only and 2022 stress scopes',['Fixed selection controls','Exact downside','Risk matching','Defensive ETF controls'],run=P4,comparisons=[('reports/phase4/all_comparisons.csv','Saved risk/defensive comparisons','portfolio',{})],resources=[('reports/phase4/E2_VALIDATION.md','Exact downside mathematics','document'),('reports/phase4/REPRODUCIBILITY.json','Reproduction record','json')],basis='Stocks:PriceClose/events;ETF-only scopes:separate distribution-adjusted units. Never pool scopes.',summary='Scopes/periods remain separate;lower drawdown can sacrifice substantial upside.'),P4)
    add(entry('PHASE5','Phase 5 · bounded information and relationship discovery','reports/phase5/FINAL_PHASE5_REPORT.md','Broader PIT universes;separate stress/online scopes',['Ridge/LambdaMART controls','PCA relationships','Targets/transfer','Matured expert allocation'],run=P5,comparisons=[('reports/phase5/comparison.csv','Saved bounded experiments','portfolio',{})],resources=[('reports/phase5/ranking_comparison.csv','Conditional ranking diagnostics','table'),('reports/phase5/REPRODUCIBILITY.json','Reproduction record','json')],summary='Mixed transfer results and negative findings remain visible;no feature/model promoted.'),P5)
    add(entry('FINANCIAL-ORIGINAL','Financial information · original cohort','reports/financial_information/FINAL_RESEARCH_ASSESSMENT.md','Original raw-RIC cohort · 32 registrations per market',['Ridge','Five-grade G1 LambdaMART','Price/availability/financial information arms','Momentum/equal/index controls'],run=FI,comparisons=[('reports/financial_information/EXPERIMENT_REGISTER.csv','All original cost cases,including blocked paths','portfolio',{})],resources=[('reports/financial_information/REPRODUCIBILITY.md','Reproduction commands','document')],data=['data/financial_information/20261112T045125Z',FI],summary='Keep the original executed version. Later EA recovery is a separate overlay.',ledger='Complete scenarios and incomplete prefixes',limitations=['Small original cohort;not a full index.','WBA/EA block original saved paths;later recovery is not silently substituted.','PriceClose/legal-share units and economic return conventions remain conditional.']),FI)
    for sid,title,scope,cohort,base in [
        ('EA-ORIGINAL','EA exit overlay · original cohort','original_primary','Original raw-RIC cohort · 32 per market',FOLLOW+'/primary'),
        ('FINANCIAL-EXPANDED','Financial information · expanded raw cohort','expanded_primary','Expanded raw-RIC cohort · 48 per market',FOLLOW+'/expanded'),
        ('WBA-SENSITIVITY-ORIGINAL','WBA right-writeoff sensitivity · original cohort','original_right_writeoff_sensitivity','Original raw-RIC cohort · 32 per market',FOLLOW+'/wba_cash_only_right_writeoff'),
        ('WBA-SENSITIVITY-EXPANDED','WBA right-writeoff sensitivity · expanded cohort','expanded_right_writeoff_sensitivity','Expanded raw-RIC cohort · 48 per market',FOLLOW+'/expanded/wba_cash_only_right_writeoff')]:
        sensitivity='SENSITIVITY' in sid
        add(entry(sid,title,'reports/reliability_followup/FINAL_RESEARCH_ASSESSMENT.md',cohort,['Ridge','G1 LambdaMART','Information arms','Momentum/equal/index controls'],run=FOLLOW,comparisons=[('reports/reliability_followup/EXPERIMENT_REGISTER.csv','Saved cases in this cohort/scenario','portfolio',{'evidence_scope':scope})],resources=[('reports/reliability_followup/REPRODUCIBILITY.md','Reproduction commands','document'),('reports/phase6b/ECONOMIC_RETURN_AUDIT.md','Later economic-unit assessment','document')],data=['data/reliability_followup/20261112T072634Z',base],ledger='Saved complete scenarios' if sensitivity else 'Complete scenarios and incomplete prefixes',summary='SENSITIVITY ONLY:unvalued DAP rights omitted permanently;not primary consideration or certified terminal wealth.' if sensitivity else 'EA contractual terms recover stored-unit calculations;WBA primary paths stay incomplete.',limitations=['Expanded raw cohort has JCI/LILAK scope qualification;reconciled data did not retrain these weights.','WBA rights valuation and legal-share units remain unresolved.','Not comparable with the original cohort or full universe without a separate controlled design.']+(['Right omission is not a verified zero value or primary total consideration.'] if sensitivity else [])),base)
    add(entry('RQ3','Recommendation reliability · evidence and negative findings','reports/reliability_followup/RANKING_RELIABILITY.md','Original financial cohort · two markets',['Frozen Ridge/LambdaMART/momentum','Agreement','Rank margins','Update stability'],category='Reliability',run=FOLLOW,comparisons=[('reports/reliability_followup/ranking_reliability_results.csv','Saved reliability associations and uncertainty','diagnostic',{})],resources=[('reports/reliability_followup/RQ3_MEASUREMENT_ADDENDUM.md','Earlier-validation measurement protocol','document')],summary='Agreement sometimes relates to stable shortlists;it is not a probability of profit and does not robustly predict better returns.',ledger='Not evaluated',numeric='Reproduced'))
    add(entry('INTERPRETATION','Cohort generalisation · interpretation audit','reports/integrity_generalisation/FINDINGS.md','Original32 versus expanded48 · diagnostic comparison only',['Saved Ridge','Saved LambdaMART','Momentum'],category='Data & verification',comparisons=[('reports/integrity_generalisation/concentration.csv','Realised profit concentration','diagnostic',{}),('reports/integrity_generalisation/refit_uncertainty.csv','Refit stability associations','diagnostic',{})],resources=[('reports/integrity_generalisation/REPRODUCIBILITY.md','Reproduction commands','document')],summary='Concentration and cohort effects explain arithmetic,not causal removals or future winners.',ledger='Not evaluated',numeric='Reproduced'))
    for sid,title,report,table,label,run in [
      ('PHASE6','Phase 6 · reconciled historical-security data','reports/phase6/FINAL_REPORT.md','reports/phase6/cohort_summary.csv','Raw/proposed/admitted data coverage',None),
      ('PHASE6B','Phase 6B · economic return and unit audit','reports/phase6b/ECONOMIC_RETURN_AUDIT.md','reports/phase6b/experiment_validation_gates.csv','Economic validation gates',None),
      ('PHASE6C','Phase 6C · frozen-score reproducibility','reports/phase6c/FINAL_REPORT.md','reports/phase6c/frozen_inference_summary.csv','Numerical score agreement,not accuracy',json.loads((ROOT/'reports/phase6c/latest.json').read_text())['path'])]:
        extra=[(str(Path(report).parent/'REPRODUCIBILITY.md'),'Reproduction commands','document')]
        if sid=='PHASE6C':extra += [('reports/phase6c/LSEG_ACQUISITION_CHECKLIST.md','University data-acquisition checklist','document'),('reports/phase6c/verification.json','Numerical verification record','json')]
        add(entry(sid,title,report,'Reconciled/assessed source versions · no new trained model promoted',['Data/identity checks'] if sid!='PHASE6C' else ['Frozen Phase2 Ridge','Frozen L0 LambdaMART','Momentum'],category='Data & verification',run=run,comparisons=[(table,label,'diagnostic',{})],resources=extra,ledger='Not evaluated',numeric='Audited' if sid!='PHASE6C' else 'Reproduced',summary='No new economic predictive-performance or portfolio result. Passing software checks is not investment validation.',data=[json.loads((ROOT/'reports/phase6/latest.json').read_text())['dataset'],json.loads((ROOT/'reports/phase6b/latest.json').read_text())['path']]))
    add(entry('PRICE-CHECK','Independent publisher price corroboration','reports/price_verification/RESULTS.md','35 previously held Nasdaq securities · fixed holdings',['Frozen ten-grade/stopping LambdaMART holdings'],category='Data & verification',run='artifacts/price_verification/20261101T173925667047Z',comparisons=[('reports/price_verification/valuation_comparison.csv','Saved original-versus-external valuation sensitivity','diagnostic',{})],resources=[('reports/price_verification/verification.json','Quote/action verification scope','json')],period='2026-02-02 → 2026-10-01',summary='Another publisher corroborates frozen-holdings prices;feeds may be shared. Not an independently retrained strategy or full unit certificate.',ledger='Not evaluated',numeric='Audited'))
    add(entry('PROSPECTIVE','Prospective evaluation · not started','reports/phase6c/FINAL_REPORT.md','Future declared cohort;fresh reconciled inputs unavailable',['Frozen configuration required;no actual future predictions'],category='Prospective readiness',resources=[('reports/phase6c/PROSPECTIVE_READINESS.json','Latest saved readiness assessment','json'),('reports/phase4/PROSPECTIVE_PROTOCOL.json','Frozen prospective protocol','json')],period='Earliest planned decision 2026-11-30 / execution 2026-12-01',summary='Zero prospective outcomes. Historical replay is not prospective validation.',ledger='Not evaluated',numeric='Audited'))
    for study in studies:
        statuses={};fees=set()
        for descriptor in study['comparisons']:
            q=comparison_frame(ROOT,study,descriptor)
            if descriptor['kind']=='portfolio':
                for key,count in q.status.value_counts().items():statuses[key]=statuses.get(key,0)+int(count)
                fees.update(int(x) for x in q.bps.dropna())
        study['saved_portfolio_case_counts']=statuses
        study['saved_cost_scenarios_bps']=sorted(fees)
    obj=dict(schema='research-evidence-v1',assessment_date='2026-11-13',integration_parent='ad607b0',inventory_scope='Campaign-level entries;complete experiment registers retain individual configurations,blocked cases and cost scenarios. This is not a global strategy ranking.',studies=studies)
    validate_catalog(obj);write(OUT/'study_inventory.json',obj);write(OUT/'study_inventory.manifest.json',dict(inventory_sha256=digest(OUT/'study_inventory.json'),studies=len(studies),schema='research-evidence-v1'))
    print('CATALOG STUDIES',len(studies),'PINNED CURVES',sum(len(s['curves']) for s in studies));return obj

if __name__=='__main__':build()
