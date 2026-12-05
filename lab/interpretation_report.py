"""Readable diagnostic tables/figures; no new strategy or model training."""
from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .interpretation import OUT
from .phase2_report import markdown
from .lambdamart_paths import write,sha,seal

def report():
    root=Path(json.loads((OUT/'latest.json').read_text())['path']);(OUT/'figures').mkdir(exist_ok=True)
    tables=['path_decomposition_triple','paired_cohort_decomposition','training_grade_changes','concentration','ranking_and_risk','refit_uncertainty','annual_alignment_summary','annual_carry_summary','entry_cohort_summary','registered_coverage_failures','cohort_identity_scope_conflicts','scope_conflict_selected_months','existing_information_metrics']
    for name in tables:(OUT/(name+'.csv')).write_bytes((root/(name+'.csv')).read_bytes())
    path=pd.read_csv(root/'path_decomposition_triple.csv');fig,ax=plt.subplots(figsize=(8,4));x=np.arange(len(path));w=.24
    for i,(col,label,color) in enumerate([('opportunity','Candidate opportunities','#879ca9'),('refit','Expanded refit at expanded candidates','#367e88'),('total','Total selected-target difference','#bf9650')]):ax.bar(x+(i-1)*w,path[col]*100,w,label=label,color=color)
    ax.set_xticks(x,path.family);ax.axhline(0,color='#777',lw=1);ax.set_ylabel('Mean monthly relative-return difference\n(percentage points)');ax.set_title('Saved-score diagnostic: 35 matched months\nNot net wealth, causal attribution or a new backtest');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'figures/cohort_decomposition.png',dpi=150);plt.close(fig)
    coverage=pd.read_csv(root/'universe_coverage.csv',parse_dates=['decision']);fig,ax=plt.subplots(figsize=(9,4))
    for market,g in coverage.groupby('market'):ax.plot(g.decision,100*g.registered_rankable/g.price_feature_eligible,label=market)
    ax.set_ylabel('Registered raw-RIC share\nof full rankable population (%)');ax.set_title('First-snapshot cohort coverage is not full-universe coverage\nRaw-RIC crosswalk conflicts reported separately');ax.legend();fig.tight_layout();fig.savefig(OUT/'figures/cohort_coverage.png',dpi=150);plt.close(fig)
    v=pd.read_csv(root/'refit_uncertainty.csv');z=v.loc[v.outcome.eq('next_recommendation_overlap')];fig,ax=plt.subplots(figsize=(9,4));y=np.arange(len(z));ax.errorbar(z.estimate,y,xerr=np.vstack([z.estimate-z.low,z.high-z.estimate]),fmt='o',capsize=3,color='#397e8c');ax.set_yticks(y,z.cohort+' / '+z.family,fontsize=8);ax.axvline(0,color='#888',lw=1);ax.set_xlabel('Spearman correlation; descriptive stationary-6 interval');ax.set_title('Refit stability versus next-shortlist stability\nExpanded cohort has unresolved source-key scope; no calibration claim');fig.tight_layout();fig.savefig(OUT/'figures/refit_uncertainty.png',dpi=150);plt.close(fig)
    content = ('# Executed diagnostic tables\n\nNo fitting or financial backtest was added. Every historical result remains exploratory. Source-key conflicts qualify expanded-cohort interpretation.\n\n'+''.join('## '+name.replace('_',' ')+'\n\n'+markdown(pd.read_csv(root/(name+'.csv')))+'\n\n' for name in tables))
    (OUT/'DIAGNOSTIC_TABLES.md').write_text(content.rstrip()+'\n')
    (root/'reporter.py').write_bytes(Path(__file__).read_bytes());print('REPORT TABLES',len(tables),flush=True)

if __name__=='__main__':report()
